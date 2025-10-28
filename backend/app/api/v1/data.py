"""
데이터 관리 API 엔드포인트
시계열 데이터 업로드, 조회, 삭제를 처리합니다.
"""

from fastapi import APIRouter, Depends, File, UploadFile, Form, Request, HTTPException, status
from typing import Optional
import pandas as pd
import uuid
from datetime import datetime
from io import BytesIO

from ...models.dto import (
    DataUploadRequest,
    DataUploadResponse,
    BasicStats,
    DatasetInfo
)
from ...models.schemas import (
    Dataset,
    DatasetMetadata,
    DatasetStatistics,
    EmbeddingMetadata,
    DateRange,
    DatasetStatus
)
from ...core.security import get_current_user_id
from ...core.exceptions import (
    DataUploadException,
    DataNotFoundException,
    DataValidationException
)

router = APIRouter()


@router.post("/upload", response_model=DataUploadResponse)
async def upload_data(
    request: Request,
    file: UploadFile = File(..., description="CSV 또는 Excel 파일"),
    name: str = Form(..., description="데이터셋 이름"),
    # user_id: str = Depends(get_current_user_id)
    user_id: str = "75c1dcb7-e8af-432b-a171-a654b377c9e6"
):
    """
    시계열 데이터 업로드 (완전 자동화)

    CSV 또는 Excel 파일을 업로드하면 LLM이 자동으로 모든 메타데이터를 분석합니다:
    - 도메인, 빈도, 날짜/타겟 컬럼 자동 탐지
    - 계절성, 트렌드, 이상치, 상관관계 심층 분석

    Args:
        file: 업로드할 파일
        name: 데이터셋 이름 (사용자가 지정한 이름)
        user_id: 현재 사용자 ID

    Returns:
        DataUploadResponse: 업로드 결과 및 LLM 심층 분석 결과

    Raises:
        DataUploadException: 파일 업로드 또는 파싱 실패 시
    """    
    firebase_service = request.app.state.firebase_service
    embedding_service = request.app.state.embedding_service
    rag_service = request.app.state.rag_service
    llm_service = request.app.state.llm_service
    
    try:
        # 파일 크기 검증
        contents = await file.read()
        file_size_mb = len(contents) / (1024 * 1024)

        if file_size_mb > request.app.state.settings.MAX_UPLOAD_SIZE_MB:
            raise DataUploadException(
                message=f"파일 크기가 너무 큽니다 (최대 {request.app.state.settings.MAX_UPLOAD_SIZE_MB}MB)",
                details={"file_size_mb": file_size_mb}
            )

        # 파일 형식 확인 및 데이터 로드
        df = await _parse_uploaded_file(file.filename, contents)

        # ===== LLM 전체 데이터셋 심층 분석 (새 기능) =====
        print(f"🔍 LLM 전체 데이터셋 심층 분석 시작...")
        analysis_result = await llm_service.analyze_full_dataset(
            data=df,
            max_rows_for_analysis=10000  # 대용량 데이터 샘플링
        )

        # 분석 결과에서 메타데이터 추출
        detected_domain = analysis_result.get("domain", "other")
        detected_frequency = analysis_result.get("frequency", "daily")
        detected_description = analysis_result.get("description", "")
        detected_date_column = analysis_result.get("date_column")
        detected_target_column = analysis_result.get("target_column")
        analysis_confidence = analysis_result.get("confidence", 0.0)

        print(f"✅ LLM 분석 완료:")
        print(f"  ├─ 도메인: {detected_domain}")
        print(f"  ├─ 빈도: {detected_frequency}")
        print(f"  ├─ 날짜 컬럼: {detected_date_column}")
        print(f"  ├─ 타겟 컬럼: {detected_target_column}")
        print(f"  ├─ 계절성: {analysis_result.get('has_seasonality')}")
        print(f"  ├─ 트렌드: {analysis_result.get('trend_direction')}")
        print(f"  ├─ 이상치: {analysis_result.get('outlier_count')}개")
        print(f"  └─ 신뢰도: {analysis_confidence}")

        # 최종 컬럼 결정 (탐지된 값 사용)
        final_date_column = detected_date_column
        final_target_column = detected_target_column

        # 데이터 검증
        _validate_dataframe(df, final_date_column, final_target_column)

        # ===== 심층 분석 결과를 AdvancedAnalysis 객체로 변환 =====
        from ...models.schemas import AdvancedAnalysis

        advanced_analysis = AdvancedAnalysis(
            has_seasonality=analysis_result.get("has_seasonality", False),
            seasonality_period=analysis_result.get("seasonality_period"),
            seasonality_strength=analysis_result.get("seasonality_strength"),
            trend_direction=analysis_result.get("trend_direction", "flat"),
            trend_coefficient=analysis_result.get("trend_coefficient"),
            stationarity=analysis_result.get("stationarity", False),
            adf_pvalue=analysis_result.get("adf_pvalue"),
            outlier_count=analysis_result.get("outlier_count", 0),
            outlier_ratio=analysis_result.get("outlier_ratio", 0.0),
            outlier_method=analysis_result.get("outlier_method", "iqr"),
            autocorr_lag1=analysis_result.get("autocorr_lag1"),
            autocorr_lag7=analysis_result.get("autocorr_lag7"),
            autocorr_significant_lags=analysis_result.get("autocorr_significant_lags", []),
            column_correlations=analysis_result.get("column_correlations", {}),
            highly_correlated_pairs=analysis_result.get("highly_correlated_pairs", []),
            complexity=analysis_result.get("complexity", "moderate"),
            data_quality=analysis_result.get("data_quality", "moderate"),
            volatility=analysis_result.get("volatility"),
            skewness=analysis_result.get("skewness"),
            kurtosis=analysis_result.get("kurtosis")
        )

        # 기본 통계 계산 (탐지된 날짜 컬럼 + 심층 분석 포함)
        stats = _calculate_statistics(df, final_date_column, advanced_analysis)

        # 데이터셋 ID 생성
        dataset_id = str(uuid.uuid4())

        # 파일 저장 (Firebase Storage 또는 로컬)
        file_url = await _save_file(
            firebase_service,
            dataset_id,
            file.filename,
            contents
        )

        # 메타데이터 생성 (LLM 분석 결과 사용)
        metadata = DatasetMetadata(
            name=name,
            description=detected_description,  # LLM 생성
            domain=detected_domain,            # LLM 감지
            frequency=detected_frequency,      # LLM 감지
            columns=df.columns.tolist(),
            date_column=final_date_column,
            target_column=final_target_column
        )

        # ===== 임베딩 생성 및 RAG 저장 =====
        print(f"📊 데이터셋 임베딩 생성 시작: {dataset_id}")

        # 1. 데이터셋 임베딩 생성 (LLM 분석 결과 사용)
        embedding_metadata_dict = {
            "name": name,
            "description": detected_description,  # LLM 생성
            "domain": detected_domain,
            "frequency": detected_frequency,
            "columns": df.columns.tolist(),
            "date_column": final_date_column,
            "target_column": final_target_column
        }

        combined_embedding, embedding_meta = await embedding_service.create_dataset_embedding(
            data=df,
            metadata=embedding_metadata_dict
        )

        # 2. 샘플 데이터 생성
        import numpy as np
        sample_ratio = request.app.state.settings.RAG_SAMPLE_DATA_RATIO
        max_rows = request.app.state.settings.RAG_SAMPLE_DATA_MAX_ROWS
        sample_size = min(int(len(df) * sample_ratio), max_rows)

        sample_data_json = []
        if sample_size > 0:
            # 대표성 있는 샘플 추출 (앞/중간/뒤에서 균등하게)
            indices = np.linspace(0, len(df) - 1, sample_size, dtype=int)
            sample_df = df.iloc[indices]

            # 샘플 데이터를 JSON으로 변환 (NaN 처리)
            sample_data_json = sample_df.replace({pd.NA: None, np.nan: None}).to_dict(orient='records')

            print(f"📊 샘플 데이터 생성: {sample_size}개 행 ({sample_ratio*100:.1f}%)")

        # 3. 데이터셋 요약 텍스트 생성 (ChromaDB document, 샘플 데이터 포함)
        summary_parts = []
        summary_parts.append(f"데이터셋: {name}")
        summary_parts.append(f"도메인: {detected_domain}")
        if detected_description:
            summary_parts.append(f"설명: {detected_description}")
        summary_parts.append(f"행 개수: {stats.row_count:,}개")
        summary_parts.append(f"열 개수: {stats.column_count}개")
        summary_parts.append(f"컬럼: {', '.join(df.columns.tolist()[:10])}")
        summary_parts.append(f"결측치 비율: {stats.missing_ratio:.2%}")
        summary_parts.append(f"데이터 빈도: {detected_frequency}")

        # 샘플 데이터 요약 추가
        if sample_size > 0:
            summary_parts.append(f"\n=== 샘플 데이터 ({sample_size}개 행, 전체의 {sample_ratio*100:.1f}%) ===")
            summary_parts.append(f"컬럼: {list(sample_df.columns)}")
            summary_parts.append(f"첫 5행 예시:")
            summary_parts.append(sample_df.head(5).to_string(max_rows=5, max_cols=10))

        dataset_summary = "\n".join(summary_parts)

        # 4. ChromaDB 메타데이터 (샘플 데이터 정보 추가)
        chroma_metadata = {
            "dataset_id": dataset_id,
            "user_id": user_id,
            "domain": detected_domain,
            "frequency": detected_frequency,
            "row_count": stats.row_count,
            "column_count": stats.column_count,
            "missing_ratio": stats.missing_ratio,
            "has_date_column": final_date_column is not None,
            "sample_size": sample_size,
            "sample_ratio": sample_ratio,
            "has_sample_data": sample_size > 0,
            "created_at": datetime.utcnow().isoformat()
        }

        # 5. ChromaDB에 저장 (샘플 데이터 포함)
        await rag_service.index_dataset(
            dataset_id=dataset_id,
            embedding=combined_embedding,
            document=dataset_summary,
            metadata=chroma_metadata,
            sample_data=sample_data_json
        )

        print(f"✅ 데이터셋 임베딩 생성 및 저장 완료: {dataset_id}")

        # 임베딩 메타데이터 생성
        embedding_metadata_obj = EmbeddingMetadata(
            has_embedding=True,
            embedding_dimension=len(combined_embedding),
            embedding_method=embedding_meta.get("embedding_method", "text+stats"),
            text_embedding_dim=embedding_meta.get("text_embedding_dim"),
            stats_embedding_dim=embedding_meta.get("stats_embedding_dim"),
            chromadb_indexed=True,
            chromadb_collection="time_series_patterns",
            embedding_created_at=datetime.utcnow()
        )

        # 데이터셋 객체 생성 (임베딩 메타데이터 포함)
        dataset = Dataset(
            dataset_id=dataset_id,
            user_id=user_id,
            file_url=file_url,
            metadata=metadata,
            statistics=stats,
            embedding_metadata=embedding_metadata_obj,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            status=DatasetStatus.READY
        )

        # Firebase에 저장 (임베딩 메타데이터 포함)
        await firebase_service.create_dataset(dataset)

        # 응답 생성
        basic_stats = BasicStats(
            rows=stats.row_count,
            columns=stats.column_count,
            date_range={
                "start": stats.date_range.start.isoformat() if stats.date_range else None,
                "end": stats.date_range.end.isoformat() if stats.date_range else None
            } if stats.date_range else None,
            missing_ratio=stats.missing_ratio
        )

        return DataUploadResponse(
            dataset_id=dataset_id,
            file_url=file_url,
            basic_stats=basic_stats,
            message="데이터 업로드 및 LLM 심층 분석이 완료되었습니다",
            status="success",
            # LLM 자동 탐지 결과
            detected_domain=detected_domain,
            detected_frequency=detected_frequency,
            detected_description=detected_description,
            detected_date_column=detected_date_column,
            detected_target_column=detected_target_column,
            # 심층 분석 결과 (요약)
            has_seasonality=analysis_result.get("has_seasonality"),
            seasonality_period=analysis_result.get("seasonality_period"),
            trend_direction=analysis_result.get("trend_direction"),
            outlier_count=analysis_result.get("outlier_count"),
            data_quality=analysis_result.get("data_quality"),
            complexity=analysis_result.get("complexity"),
            analysis_confidence=analysis_confidence
        )

    except DataUploadException:
        # DataUploadException은 그대로 re-raise (메시지 보존)
        raise
    except DataValidationException:
        # DataValidationException도 그대로 re-raise
        raise
    except Exception as e:
        # 예상하지 못한 에러만 래핑
        raise DataUploadException(
            message=f"데이터 업로드 실패: {type(e).__name__}",
            details={
                "error_type": type(e).__name__,
                "error": str(e)
            }
        )


@router.get("/{dataset_id}", response_model=DatasetInfo)
async def get_dataset(
    request: Request,
    dataset_id: str,
    user_id: str = Depends(get_current_user_id)
):
    """
    데이터셋 정보 조회

    데이터셋 ID로 상세 정보를 조회합니다.

    Args:
        dataset_id: 데이터셋 ID
        user_id: 현재 사용자 ID

    Returns:
        DatasetInfo: 데이터셋 정보

    Raises:
        DataNotFoundException: 데이터셋을 찾을 수 없는 경우
    """
    firebase_service = request.app.state.firebase_service

    # 데이터셋 조회
    dataset = await firebase_service.get_dataset(dataset_id)
    if not dataset:
        raise DataNotFoundException(
            message="데이터셋을 찾을 수 없습니다",
            details={"dataset_id": dataset_id}
        )

    # 권한 확인
    if dataset.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="데이터셋에 접근할 권한이 없습니다"
        )

    # 응답 생성
    return DatasetInfo(
        dataset_id=dataset.dataset_id,
        name=dataset.metadata.name,
        description=dataset.metadata.description,
        domain=dataset.metadata.domain,
        frequency=dataset.metadata.frequency,
        file_url=dataset.file_url,
        stats=dataset.statistics.model_dump(),
        created_at=dataset.created_at,
        updated_at=dataset.updated_at
    )


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(
    request: Request,
    dataset_id: str,
    user_id: str = Depends(get_current_user_id)
):
    """
    데이터셋 삭제

    데이터셋과 관련된 모든 데이터를 삭제합니다:
    - Firebase Storage 파일
    - ChromaDB 임베딩
    - Firestore 메타데이터

    Args:
        dataset_id: 데이터셋 ID
        user_id: 현재 사용자 ID

    Raises:
        DataNotFoundException: 데이터셋을 찾을 수 없는 경우
    """
    firebase_service = request.app.state.firebase_service
    rag_service = request.app.state.rag_service

    # 데이터셋 조회
    dataset = await firebase_service.get_dataset(dataset_id)
    if not dataset:
        raise DataNotFoundException(
            message="데이터셋을 찾을 수 없습니다",
            details={"dataset_id": dataset_id}
        )

    # 권한 확인
    if dataset.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="데이터셋을 삭제할 권한이 없습니다"
        )

    deletion_errors = []

    # 1. Firebase Storage 파일 삭제
    if dataset.file_url:
        try:
            # URL에서 파일 경로 추출
            from ...core.config import settings
            file_path = None

            # Firebase Storage URL 형식 확인
            if dataset.file_url.startswith(settings.FIREBASE_STORAGE_URL_PREFIX):
                # https://storage.googleapis.com/bucket-name/path/to/file
                bucket_and_path = dataset.file_url.replace(settings.FIREBASE_STORAGE_URL_PREFIX, '')
                # bucket-name 이후 경로 추출 (첫 번째 '/' 이후)
                if '/' in bucket_and_path:
                    file_path = bucket_and_path.split('/', 1)[1]
            elif dataset.file_url.startswith('http'):
                # 기타 HTTP URL (로컬 스토리지 등)
                print(f"⚠️ HTTP URL이지만 Firebase Storage URL이 아님: {dataset.file_url}")
            else:
                # 상대 경로 또는 로컬 경로
                file_path = dataset.file_url

            if file_path:
                deleted = await firebase_service.delete_file(file_path)
                if deleted:
                    print(f"✅ Firebase Storage 파일 삭제 완료: {file_path}")
                else:
                    print(f"⚠️ Firebase Storage 파일 삭제 실패 (파일이 없거나 로컬 저장): {file_path}")
        except Exception as e:
            error_msg = f"Firebase Storage 파일 삭제 중 오류: {str(e)}"
            print(f"❌ {error_msg}")
            deletion_errors.append(error_msg)

    # 2. ChromaDB 임베딩 삭제
    try:
        if rag_service:
            await rag_service.delete_dataset(dataset_id)
            print(f"✅ ChromaDB 임베딩 삭제 완료: {dataset_id}")
    except Exception as e:
        error_msg = f"ChromaDB 임베딩 삭제 중 오류: {str(e)}"
        print(f"❌ {error_msg}")
        deletion_errors.append(error_msg)

    # 3. Firestore 메타데이터 삭제
    try:
        await firebase_service.delete_dataset(dataset_id)
        print(f"✅ Firestore 메타데이터 삭제 완료: {dataset_id}")
    except Exception as e:
        error_msg = f"Firestore 메타데이터 삭제 중 오류: {str(e)}"
        print(f"❌ {error_msg}")
        deletion_errors.append(error_msg)
        # Firestore 삭제는 중요하므로 실패 시 예외 발생
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"데이터셋 메타데이터 삭제 실패: {str(e)}"
        )

    # 삭제 중 발생한 경고 로깅 (치명적이지 않은 오류)
    if deletion_errors:
        print(f"⚠️ 데이터셋 삭제 중 일부 오류 발생 (총 {len(deletion_errors)}개):")
        for error in deletion_errors:
            print(f"  - {error}")

    return None


@router.get("/", response_model=list[DatasetInfo])
async def list_datasets(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    limit: int = 20,
    offset: int = 0
):
    """
    사용자의 데이터셋 목록 조회

    현재 사용자가 소유한 데이터셋 목록을 반환합니다.

    Args:
        user_id: 현재 사용자 ID
        limit: 반환할 최대 개수
        offset: 오프셋

    Returns:
        List[DatasetInfo]: 데이터셋 목록
    """
    firebase_service = request.app.state.firebase_service

    try:
        # Firestore에서 사용자의 데이터셋 목록 조회
        datasets = await firebase_service.get_user_datasets(user_id, limit, offset)

        # Dataset 모델을 DatasetInfo DTO로 변환
        dataset_infos = []
        for dataset in datasets:
            # date_range 변환 (DateRange 객체 → Dict 또는 None)
            date_range_dict = None
            if dataset.statistics.date_range:
                date_range_dict = {
                    "start": dataset.statistics.date_range.start,
                    "end": dataset.statistics.date_range.end
                }

            dataset_info = DatasetInfo(
                dataset_id=dataset.dataset_id,
                name=dataset.metadata.name,
                description=dataset.metadata.description,
                domain=dataset.metadata.domain,
                frequency=dataset.metadata.frequency,
                file_url=dataset.file_url,
                row_count=dataset.statistics.row_count,
                column_count=dataset.statistics.column_count,
                missing_ratio=dataset.statistics.missing_ratio,
                date_range=date_range_dict,
                status=dataset.status.value if hasattr(dataset.status, 'value') else dataset.status,
                created_at=dataset.created_at,
                updated_at=dataset.updated_at
            )
            dataset_infos.append(dataset_info)

        return dataset_infos

    except Exception as e:
        # 에러 로깅 후 빈 목록 반환 (프론트엔드에 친화적)
        print(f"❌ 데이터셋 목록 조회 중 오류: {str(e)}")
        import traceback
        traceback.print_exc()
        return []


# ===== 헬퍼 함수 =====

async def _parse_uploaded_file(filename: str, contents: bytes) -> pd.DataFrame:
    """업로드된 파일 파싱"""
    try:
        if filename.endswith('.csv'):
            df = pd.read_csv(BytesIO(contents))
        elif filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(BytesIO(contents), engine='openpyxl')
        elif filename.endswith('.json'):
            df = pd.read_json(BytesIO(contents))
        else:
            raise DataUploadException(
                message="지원하지 않는 파일 형식입니다",
                details={"filename": filename}
            )

        return df

    except DataUploadException:
        # 이미 DataUploadException이면 그대로 re-raise
        raise
    except ImportError as e:
        # openpyxl 등 라이브러리 누락
        raise DataUploadException(
            message="파일 파싱에 필요한 라이브러리가 설치되지 않았습니다",
            details={
                "error_type": "ImportError",
                "error": str(e),
                "solution": "pip install openpyxl 명령을 실행하세요"
            }
        )
    except Exception as e:
        # 구체적인 에러 정보 포함
        raise DataUploadException(
            message=f"파일 파싱 실패: {type(e).__name__}",
            details={
                "error_type": type(e).__name__,
                "error": str(e),
                "filename": filename,
                "file_size_kb": len(contents) / 1024
            }
        )


def _validate_dataframe(
    df: pd.DataFrame,
    date_column: Optional[str],
    target_column: Optional[str]
):
    """데이터프레임 검증"""
    if df.empty:
        raise DataValidationException(
            message="파일에 데이터가 없습니다"
        )

    if len(df) < 10:
        raise DataValidationException(
            message="데이터가 너무 적습니다 (최소 10행 필요)",
            details={"rows": len(df)}
        )

    if date_column and date_column not in df.columns:
        raise DataValidationException(
            message=f"날짜 컬럼 '{date_column}'을 찾을 수 없습니다",
            details={"available_columns": df.columns.tolist()}
        )

    if target_column and target_column not in df.columns:
        raise DataValidationException(
            message=f"타겟 컬럼 '{target_column}'을 찾을 수 없습니다",
            details={"available_columns": df.columns.tolist()}
        )


def _calculate_statistics(
    df: pd.DataFrame,
    date_column: Optional[str],
    advanced_analysis = None
) -> DatasetStatistics:
    """기본 통계 계산 (심층 분석 포함)"""
    # 결측치 비율
    missing_ratio = df.isnull().sum().sum() / (df.shape[0] * df.shape[1])

    # 날짜 범위
    date_range = None
    if date_column and date_column in df.columns:
        try:
            df[date_column] = pd.to_datetime(df[date_column])
            date_range = DateRange(
                start=df[date_column].min(),
                end=df[date_column].max()
            )
        except:
            pass

    # 기본 통계
    basic_stats = df.describe().to_dict() if len(df) > 0 else {}

    return DatasetStatistics(
        row_count=len(df),
        column_count=len(df.columns),
        date_range=date_range,
        missing_ratio=float(missing_ratio),
        basic_stats=basic_stats,
        advanced_analysis=advanced_analysis  # 심층 분석 결과 포함
    )


async def _save_file(
    firebase_service,
    dataset_id: str,
    filename: str,
    contents: bytes
) -> str:
    """
    파일 저장 (Firebase Storage 또는 로컬)

    Args:
        firebase_service: Firebase 서비스 인스턴스
        dataset_id: 데이터셋 ID
        filename: 원본 파일명
        contents: 파일 내용

    Returns:
        str: 저장된 파일 URL
    """
    # 저장 경로 생성
    destination_path = f"datasets/{dataset_id}/{filename}"

    # 파일 타입 추측
    content_type = "application/octet-stream"
    if filename.endswith('.csv'):
        content_type = "text/csv"
    elif filename.endswith(('.xlsx', '.xls')):
        content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    elif filename.endswith('.json'):
        content_type = "application/json"

    # Firebase Storage에 업로드 (실패 시 자동으로 로컬 저장)
    file_url = await firebase_service.upload_file(
        file_content=contents,
        destination_path=destination_path,
        content_type=content_type
    )

    return file_url
