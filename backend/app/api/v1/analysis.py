"""
분석 API 엔드포인트
데이터 분석 초기화, 전처리 옵션 생성, 작업 상태 조회를 처리합니다.
"""

from fastapi import APIRouter, Depends, Request, BackgroundTasks
import uuid
from datetime import datetime
from io import BytesIO
import pandas as pd
from typing import Optional
from urllib.parse import urlparse, unquote

from ...models.dto import (
    AnalysisInitRequest,
    AnalysisInitResponse,
    PreprocessingOptionsRequest,
    PreprocessingOptionsResponse,
    PreprocessingRequest,
    JobStatusResponse,
    PreprocessingScenario,
    RAGValidation,
    JobStatus
)
from ...core.security import get_current_user_id
from ...core.exceptions import DataNotFoundException, ServiceException, DataValidationException

router = APIRouter()


# ===== Helper Functions =====

async def _load_dataset_from_storage(
    firebase_service,
    file_url: str,
    filename: str
) -> pd.DataFrame:
    """
    Firebase Storage에서 데이터셋 파일을 로드합니다.

    Args:
        firebase_service: Firebase 서비스 인스턴스
        file_url: 파일 경로
        filename: 파일명 (확장자 확인용)

    Returns:
        pd.DataFrame: 로드된 데이터프레임

    Raises:
        DataValidationException: 파일 로드 실패
    """
    try:
        # Firebase Storage에서 파일 다운로드
        print(f"\n{'='*60}")
        print(f"📂 파일 로드 시작")
        print(f"{'='*60}")
        print(f"파일명: {filename}")
        print(f"파일 URL: {file_url[:100]}...")

        file_content = await firebase_service.download_file(file_url)
        file_size_mb = len(file_content) / (1024 * 1024)
        print(f"✅ 파일 다운로드 완료: {file_size_mb:.2f} MB")

        # 파일 형식에 따라 파싱
        if filename.endswith('.csv'):
            print(f"📊 CSV 파일 파싱 시작...")

            # 여러 인코딩 시도
            encodings = ['utf-8', 'cp949', 'euc-kr', 'latin1', 'utf-8-sig']
            df = None
            last_error = None

            for encoding in encodings:
                try:
                    print(f"  🔍 인코딩 시도: {encoding}")
                    df = pd.read_csv(BytesIO(file_content), encoding=encoding)
                    print(f"  ✅ {encoding} 성공!")
                    break
                except UnicodeDecodeError as e:
                    print(f"  ❌ {encoding} 실패: {str(e)[:100]}")
                    last_error = e
                    continue
                except Exception as e:
                    print(f"  ❌ {encoding} 예외: {str(e)[:100]}")
                    last_error = e
                    # 파싱 에러는 인코딩 문제가 아니므로 중단
                    if not isinstance(e, UnicodeDecodeError):
                        break

            if df is None:
                raise DataValidationException(
                    message="CSV 파일 인코딩을 인식할 수 없습니다",
                    details={
                        "filename": filename,
                        "tried_encodings": encodings,
                        "last_error": str(last_error)
                    }
                )

        elif filename.endswith(('.xlsx', '.xls')):
            print(f"📊 Excel 파일 파싱 시작...")
            try:
                df = pd.read_excel(
                    BytesIO(file_content),
                    engine='openpyxl',
                    sheet_name=0  # 첫 번째 시트
                )
                print(f"  ✅ Excel 파일 파싱 성공 (첫 번째 시트)")
            except Exception as e:
                print(f"  ❌ Excel 파일 파싱 실패: {str(e)}")
                raise
        else:
            print(f"❌ 지원하지 않는 파일 형식: {filename}")
            raise DataValidationException(
                message="지원하지 않는 파일 형식입니다",
                details={"filename": filename}
            )

        # 데이터프레임 검증
        if df.empty:
            print(f"❌ 파일에 데이터가 없습니다")
            raise DataValidationException(
                message="파일에 데이터가 없습니다",
                details={"filename": filename}
            )

        # 데이터프레임 정보 출력
        print(f"✅ 파일 파싱 완료:")
        print(f"  - 행 개수: {len(df)}")
        print(f"  - 열 개수: {len(df.columns)}")
        print(f"  - 컬럼명: {df.columns.tolist()[:10]}")  # 처음 10개만
        if len(df.columns) > 10:
            print(f"  - (... 총 {len(df.columns)}개 컬럼)")
        print(f"  - 메모리 사용량: {df.memory_usage(deep=True).sum() / (1024*1024):.2f} MB")
        print(f"{'='*60}\n")

        return df

    except pd.errors.ParserError as e:
        print(f"\n❌ Pandas ParserError:")
        print(f"  - 파일명: {filename}")
        print(f"  - 에러: {str(e)}")
        print(f"{'='*60}\n")
        raise DataValidationException(
            message="파일 파싱 중 오류가 발생했습니다",
            details={"error": str(e), "filename": filename, "error_type": "ParserError"}
        )
    except DataValidationException:
        # 이미 처리된 DataValidationException은 그대로 전달
        raise
    except Exception as e:
        print(f"\n❌ 예상치 못한 에러:")
        print(f"  - 파일명: {filename}")
        print(f"  - 에러 타입: {type(e).__name__}")
        print(f"  - 에러 메시지: {str(e)}")
        import traceback
        print(f"  - Stack trace:")
        print(traceback.format_exc())
        print(f"{'='*60}\n")
        raise DataValidationException(
            message="파일 로드 중 오류가 발생했습니다",
            details={"error": str(e), "filename": filename, "error_type": type(e).__name__}
        )


async def _get_scenarios_from_session(
    redis_service,
    session_id: str
) -> dict:
    """
    Redis 세션에서 저장된 전처리 시나리오 정보를 가져옵니다.

    Args:
        redis_service: Redis 서비스 인스턴스
        session_id: 세션 ID

    Returns:
        dict: 시나리오 ID를 키로 하는 시나리오 정보 딕셔너리

    Raises:
        DataNotFoundException: 시나리오를 찾을 수 없는 경우
    """
    try:
        # 세션에서 시나리오 정보 조회
        scenarios_key = f"scenarios:{session_id}"
        scenarios_data = await redis_service.get_session(scenarios_key)

        if not scenarios_data:
            raise DataNotFoundException(
                message="저장된 전처리 시나리오를 찾을 수 없습니다",
                details={"session_id": session_id}
            )

        return scenarios_data

    except Exception as e:
        raise ServiceException(
            message="시나리오 조회 중 오류가 발생했습니다",
            details={"error": str(e)}
        )


async def _save_processed_data(
    firebase_service,
    user_id: str,
    dataset_id: str,
    scenario_id: str,
    scenario_name: str,
    processed_df: pd.DataFrame
) -> dict:
    """
    전처리된 데이터를 Firebase Storage에 저장합니다.

    Args:
        firebase_service: Firebase 서비스 인스턴스
        user_id: 사용자 ID
        dataset_id: 원본 데이터셋 ID
        scenario_id: 시나리오 ID
        scenario_name: 시나리오 이름
        processed_df: 전처리된 데이터프레임

    Returns:
        dict: 저장된 파일 정보 (file_url, row_count, column_count)

    Raises:
        ServiceException: 파일 저장 실패
    """
    try:
        # CSV로 변환
        csv_buffer = BytesIO()
        processed_df.to_csv(csv_buffer, index=False, encoding='utf-8')
        csv_buffer.seek(0)

        # 파일명 생성
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        filename = f"preprocessed_{dataset_id}_{scenario_id[:8]}_{timestamp}.csv"

        # Firebase Storage에 업로드
        file_path = f"users/{user_id}/processed/{filename}"
        file_url = await firebase_service.upload_file(
            file_path=file_path,
            file_data=csv_buffer.getvalue(),
            content_type="text/csv"
        )

        return {
            "file_url": file_url,
            "filename": filename,
            "scenario_name": scenario_name,
            "row_count": len(processed_df),
            "column_count": len(processed_df.columns)
        }

    except Exception as e:
        raise ServiceException(
            message="전처리 데이터 저장 중 오류가 발생했습니다",
            details={"error": str(e), "scenario_id": scenario_id}
        )


async def _execute_preprocessing_job(
    job_id: str,
    session_id: str,
    dataset_id: str,
    selected_scenarios: list,
    firebase_service,
    redis_service,
    preprocessing_service
):
    """
    백그라운드 전처리 작업을 실행합니다.

    Args:
        job_id: 작업 ID
        session_id: 세션 ID
        dataset_id: 데이터셋 ID
        selected_scenarios: 선택된 시나리오 ID 리스트
        firebase_service: Firebase 서비스 인스턴스
        redis_service: Redis 서비스 인스턴스
        preprocessing_service: 전처리 서비스 인스턴스
    """
    try:
        # 1. 작업 시작 - 상태 업데이트
        await redis_service.update_job_status(
            job_id,
            status=JobStatus.PROCESSING,
            progress=0.1
        )

        # 2. 데이터셋 로드
        dataset = await firebase_service.get_dataset(dataset_id)
        if not dataset:
            raise DataNotFoundException(
                message="데이터셋을 찾을 수 없습니다",
                details={"dataset_id": dataset_id}
            )

        df = await _load_dataset_from_storage(
            firebase_service,
            dataset.file_url,
            dataset.metadata.name
        )

        await redis_service.update_job_status(job_id, progress=0.2)

        # 3. 저장된 시나리오 정보 가져오기
        scenarios_data = await _get_scenarios_from_session(redis_service, session_id)

        await redis_service.update_job_status(job_id, progress=0.3)

        # 4. 선택된 시나리오들 실행
        results = []
        total_scenarios = len(selected_scenarios)

        for idx, scenario_id in enumerate(selected_scenarios):
            # 시나리오 정보 조회
            scenario = scenarios_data.get(scenario_id)
            if not scenario:
                print(f"시나리오를 찾을 수 없습니다: {scenario_id}")
                continue

            # 진행률 업데이트
            base_progress = 0.3 + (idx / total_scenarios) * 0.6
            await redis_service.update_job_status(job_id, progress=base_progress)

            # 전처리 파이프라인 실행
            pipeline = scenario.get('pipeline', [])
            processed_df = await preprocessing_service.apply_pipeline(df.copy(), pipeline)

            # 중간 진행률 업데이트
            mid_progress = base_progress + (0.3 / total_scenarios)
            await redis_service.update_job_status(job_id, progress=mid_progress)

            # 전처리된 데이터 저장
            saved_file_info = await _save_processed_data(
                firebase_service=firebase_service,
                user_id=dataset.user_id,
                dataset_id=dataset_id,
                scenario_id=scenario_id,
                scenario_name=scenario.get('name', f'시나리오 {idx + 1}'),
                processed_df=processed_df
            )

            results.append({
                "scenario_id": scenario_id,
                "scenario_name": scenario.get('name'),
                "file_url": saved_file_info['file_url'],
                "filename": saved_file_info['filename'],
                "row_count": saved_file_info['row_count'],
                "column_count": saved_file_info['column_count']
            })

        # 5. 작업 완료 - 최종 상태 업데이트
        await redis_service.update_job_status(
            job_id,
            status=JobStatus.COMPLETED,
            progress=1.0,
            result={
                "processed_datasets": results,
                "total_scenarios": len(results),
                "completed_at": datetime.utcnow().isoformat()
            }
        )

    except Exception as e:
        # 에러 발생 시 작업 실패 처리
        print(f"전처리 작업 실패 (job_id: {job_id}): {str(e)}")
        await redis_service.update_job_status(
            job_id,
            status=JobStatus.FAILED,
            error=str(e)
        )


@router.post("/initialize", response_model=AnalysisInitResponse)
async def initialize_analysis(
    request: Request,
    analysis_request: AnalysisInitRequest,
    user_id: str = Depends(get_current_user_id)
):
    """
    분석 초기화

    데이터셋을 분석하고 초기 인사이트를 생성합니다.

    Args:
        analysis_request: 분석 초기화 요청
        user_id: 현재 사용자 ID

    Returns:
        AnalysisInitResponse: 세션 ID 및 초기 인사이트

    Raises:
        DataNotFoundException: 데이터셋을 찾을 수 없는 경우
    """
    firebase_service = request.app.state.firebase_service
    llm_service = request.app.state.llm_service
    rag_service = request.app.state.rag_service
    embedding_service = request.app.state.embedding_service

    # 데이터셋 조회
    dataset = await firebase_service.get_dataset(analysis_request.dataset_id)
    if not dataset:
        raise DataNotFoundException(
            message="데이터셋을 찾을 수 없습니다",
            details={"dataset_id": analysis_request.dataset_id}
        )

    # 권한 확인
    if dataset.user_id != user_id:
        raise ServiceException("데이터셋에 접근할 권한이 없습니다")

    # URL에서 실제 파일명 추출
    parsed_url = urlparse(dataset.file_url)
    actual_filename = unquote(parsed_url.path.split('/')[-1])
    print(f"📁 파일명 추출: {dataset.metadata.name} → {actual_filename}")

    # 실제 파일 로드
    df = await _load_dataset_from_storage(
        firebase_service,
        dataset.file_url,
        actual_filename  # URL에서 추출한 실제 파일명 사용
    )

    # 확장된 분석 컨텍스트 생성
    context = {
        "dataset_id": dataset.dataset_id,
        "name": dataset.metadata.name,
        "description": dataset.metadata.description,
        "domain": dataset.metadata.domain,
        "analysis_type": analysis_request.analysis_type,
        "frequency": dataset.metadata.frequency,
        # 전체 컬럼 정보
        "column_names": df.columns.tolist(),
        "column_dtypes": df.dtypes.astype(str).to_dict(),
        "date_column": dataset.metadata.date_column,
        "target_column": dataset.metadata.target_column,
        # 전체 통계 정보
        "row_count": len(df),
        "column_count": len(df.columns),
        "missing_values": df.isnull().sum().to_dict(),
        "missing_ratio": dataset.statistics.missing_ratio,
        "basic_stats": dataset.statistics.basic_stats,
        # 데이터 샘플
        "data_sample": df.head(5).to_dict(orient='records')
    }

    # RAG에서 유사 패턴 검색 (LLM 분석 전에 수행)
    similar_patterns = []
    rag_context_for_llm = None
    try:
        print(f"🔍 RAG 검색 시작...")

        # 현재 데이터셋의 요약 텍스트 생성
        dataset_summary = f"""
도메인: {dataset.metadata.domain}
분석 유형: {analysis_request.analysis_type}
데이터 크기: {len(df)} 행 x {len(df.columns)} 열
빈도: {dataset.metadata.frequency}
컬럼: {', '.join(df.columns.tolist()[:10])}
결측치 비율: {dataset.statistics.missing_ratio:.2%}
        """.strip()
        print(f"  - 데이터셋 요약 생성 완료")

        # 쿼리 임베딩 생성
        print(f"  - 임베딩 생성 중...")
        query_embedding = await embedding_service.create_text_embedding(dataset_summary)
        print(f"  - 임베딩 생성 완료: 차원={len(query_embedding) if query_embedding else 0}")

        # 유사 데이터셋 검색
        print(f"  - ChromaDB 검색 중...")
        rag_results = await rag_service.search_similar_datasets(
            query_embedding=query_embedding,
            domain=dataset.metadata.domain,
            top_k=5
        )
        print(f"  - ChromaDB 검색 완료: {len(rag_results) if rag_results else 0}개 결과")

        # RAG 참조 포맷팅 (응답용 + LLM용)
        if rag_results and len(rag_results) > 0:
            print(f"✅ RAG 검색 성공: {len(rag_results)}개 유사 데이터셋 발견")
            for result in rag_results:
                # 샘플 데이터 추출
                sample_data = result.get('sample_data', [])
                sample_preview = ""
                if sample_data and len(sample_data) > 0:
                    # 샘플 데이터 미리보기 (최대 3개 행)
                    sample_preview = f"\n\n[샘플 데이터 {len(sample_data)}행]:\n"
                    for idx, row in enumerate(sample_data[:3], 1):
                        sample_preview += f"{idx}. {row}\n"
                    if len(sample_data) > 3:
                        sample_preview += f"... (총 {len(sample_data)}행)\n"

                similar_patterns.append({
                    "case_id": result.get('dataset_id', 'N/A'),
                    "domain": result.get('metadata', {}).get('domain', 'N/A'),
                    "similarity_score": result.get('similarity_score', 0.0),
                    "description": (result.get('summary', '')[:200] + "..." + sample_preview) if len(result.get('summary', '')) > 200 else (result.get('summary', '') + sample_preview),
                    "insights": []
                })

            # LLM에 전달할 RAG 컨텍스트 (similar_patterns 재사용)
            rag_context_for_llm = similar_patterns
        else:
            print(f"⚠️ RAG 검색 결과 없음 (ChromaDB가 비어있거나 유사 데이터셋 없음)")

    except Exception as e:
        # RAG 검색 실패해도 분석은 계속 진행
        print(f"RAG 검색 실패 (무시됨): {str(e)}")

    # LLM으로 데이터 분석 (RAG 컨텍스트 포함)
    try:
        analysis_result = await llm_service.analyze_data(df, context, rag_context=rag_context_for_llm)
        print(f"✅ LLM 분석 완료 - keys: {list(analysis_result.keys())}")
    except Exception as e:
        print(f"❌ LLM 분석 실패: {str(e)}")
        print(f"⚠️ Fallback: 기본 분석 결과 사용")

        # Fallback: 기본 분석 결과 생성
        analysis_result = {
            "quality_score": 0.5,
            "patterns": [],
            "data_characteristics": {
                "completeness": f"총 {len(df)}개 행, 결측치 {dataset.statistics.missing_ratio:.2%}",
                "consistency": "자동 분석 불가",
                "timeliness": "자동 분석 불가",
                "quality_issues": [f"LLM 분석 오류: {str(e)[:100]}"]
            },
            "recommendations": [
                "OpenAI API 키를 확인하세요",
                "데이터의 결측치를 처리하세요",
                "이상치를 확인하세요"
            ],
            "business_impact": {
                "summary": "자동 분석 실패 - 수동 확인 필요",
                "opportunities": [],
                "risks": ["자동 분석 불가"],
                "action_items": ["데이터를 수동으로 확인하세요"]
            }
        }

    # 세션 ID 생성
    session_id = str(uuid.uuid4())

    # Redis에 세션 저장 (선택적 - Redis 없어도 분석 가능)
    redis_service = request.app.state.redis_service
    try:
        if redis_service.client:
            await redis_service.set_session(
                session_id,
                {
                    "dataset_id": dataset.dataset_id,
                    "user_id": user_id,
                    "analysis_type": analysis_request.analysis_type,
                    "created_at": datetime.utcnow().isoformat()
                },
                ttl=3600  # 1시간
            )
            print(f"✅ Redis 세션 저장 완료 (session_id: {session_id})")
        else:
            print(f"⚠️ Redis 없음 - 세션을 메모리에만 유지 (session_id: {session_id})")
    except Exception as e:
        print(f"⚠️ Redis 세션 저장 실패 (무시됨): {str(e)}")

    # 응답 생성 전 검증
    print(f"📦 응답 생성 중:")
    print(f"  - session_id: {session_id}")
    print(f"  - quality_score: {analysis_result.get('quality_score', 'N/A')}")
    print(f"  - recommendations: {len(analysis_result.get('recommendations', []))}개")
    print(f"  - rag_references: {len(similar_patterns)}개")

    # 응답 생성 (LLM 실제 분석 결과 사용)
    try:
        print(f"🔍 응답 데이터 상세:")
        print(f"  - similar_patterns 타입: {type(similar_patterns)}")
        if similar_patterns:
            print(f"  - similar_patterns[0] keys: {list(similar_patterns[0].keys())}")
            print(f"  - similar_patterns[0] 내용: {similar_patterns[0]}")

        response = AnalysisInitResponse(
            session_id=session_id,
            initial_insights=analysis_result,
            rag_references=similar_patterns,
            quality_score=analysis_result.get("quality_score", 0.5),
            recommendations=analysis_result.get("recommendations", [])
        )
        print(f"✅ AnalysisInitResponse 생성 성공")
        return response
    except Exception as e:
        print(f"❌ AnalysisInitResponse 생성 실패: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()

        # 에러 정보 출력
        print(f"🔍 에러 분석:")
        print(f"  - analysis_result: {analysis_result}")
        print(f"  - similar_patterns: {similar_patterns}")

        raise


@router.post("/preprocessing-options", response_model=PreprocessingOptionsResponse)
async def get_preprocessing_options(
    request: Request,
    options_request: PreprocessingOptionsRequest,
    user_id: str = Depends(get_current_user_id)
):
    """
    전처리 옵션 생성

    데이터 특성에 맞는 여러 전처리 시나리오를 제안합니다.

    Args:
        options_request: 전처리 옵션 요청
        user_id: 현재 사용자 ID

    Returns:
        PreprocessingOptionsResponse: 전처리 시나리오 목록

    Raises:
        DataNotFoundException: 세션 또는 데이터셋을 찾을 수 없는 경우
    """
    redis_service = request.app.state.redis_service
    firebase_service = request.app.state.firebase_service
    llm_service = request.app.state.llm_service
    rag_service = request.app.state.rag_service

    # 세션 확인 (Redis 선택적 사용)
    session_data = None
    try:
        if redis_service.client:
            session_data = await redis_service.get_session(options_request.session_id)
    except Exception as e:
        print(f"⚠️ Redis 세션 조회 실패 (무시됨): {str(e)}")

    # Redis에 세션이 없어도 진행 (dataset_id로 처리 가능)
    if not session_data:
        print(f"⚠️ Redis 세션 없음 - 기본값으로 진행 (session_id: {options_request.session_id})")
        session_data = {
            "dataset_id": options_request.dataset_id,
            "analysis_type": "forecasting"  # 기본값
        }

    # 데이터셋 조회
    dataset = await firebase_service.get_dataset(options_request.dataset_id)
    if not dataset:
        raise DataNotFoundException(
            message="데이터셋을 찾을 수 없습니다"
        )

    # 데이터 특성 추출
    data_characteristics = {
        "shape": (dataset.statistics.row_count, dataset.statistics.column_count),
        "missing_ratio": dataset.statistics.missing_ratio,
        "domain": dataset.metadata.domain,
        "frequency": dataset.metadata.frequency,
        "basic_stats": dataset.statistics.basic_stats
    }

    # LLM으로 전처리 제안 생성
    analysis_goal = session_data.get("analysis_type", "forecasting")
    llm_scenarios = await llm_service.suggest_preprocessing(
        data_characteristics,
        analysis_goal
    )

    # RAG에서 유사한 전처리 파이프라인 검색
    rag_recommendations = await rag_service.get_preprocessing_recommendations(
        data_characteristics
    )

    # RAG 추천 결과에서 성공률 계산
    success_rate = 0.0
    if rag_recommendations:
        # 유사도 0.7 이상을 성공으로 간주
        successful_cases = [r for r in rag_recommendations if r.get('similarity_score', 0) >= 0.7]
        success_rate = len(successful_cases) / len(rag_recommendations) if rag_recommendations else 0.0

    # 시나리오 생성 및 Redis에 저장
    scenarios = []
    scenarios_dict = {}  # Redis에 저장할 시나리오 정보

    for idx, llm_scenario in enumerate(llm_scenarios[:4], 1):
        scenario_id = str(uuid.uuid4())
        scenario = PreprocessingScenario(
            scenario_id=scenario_id,
            name=llm_scenario.get("name", f"시나리오 {idx}"),
            description=llm_scenario.get("description", ""),
            pipeline=llm_scenario.get("pipeline", []),
            confidence_score=llm_scenario.get("confidence_score", 0.8),
            rag_validation=RAGValidation(
                success_rate=success_rate,  # 실제 계산된 성공률
                similar_cases=len(rag_recommendations)  # 실제 유사 사례 수
            )
        )
        scenarios.append(scenario)

        # Redis 저장용 딕셔너리 (scenario_id를 키로)
        scenarios_dict[scenario_id] = {
            "name": scenario.name,
            "description": scenario.description,
            "pipeline": scenario.pipeline,
            "confidence_score": scenario.confidence_score
        }

    # Redis에 시나리오 정보 저장 (선택적 - Redis 없어도 시나리오 생성 가능)
    scenarios_key = f"scenarios:{options_request.session_id}"
    try:
        if redis_service.client:
            await redis_service.set_session(
                scenarios_key,
                scenarios_dict,
                ttl=3600  # 1시간
            )
            print(f"✅ Redis 시나리오 저장 완료 (key: {scenarios_key})")
        else:
            print(f"⚠️ Redis 없음 - 시나리오를 메모리에만 유지")
    except Exception as e:
        print(f"⚠️ Redis 시나리오 저장 실패 (무시됨): {str(e)}")

    return PreprocessingOptionsResponse(
        scenarios=scenarios,
        recommended_count=min(2, len(scenarios))
    )


async def _execute_preprocessing_sync(
    dataset_id: str,
    selected_scenarios: list,
    scenarios_data: dict,
    firebase_service,
    preprocessing_service
) -> dict:
    """
    Redis 없이 동기적으로 전처리 작업을 실행합니다.

    Args:
        dataset_id: 데이터셋 ID
        selected_scenarios: 선택된 시나리오 ID 리스트
        scenarios_data: 시나리오 전체 정보 딕셔너리
        firebase_service: Firebase 서비스 인스턴스
        preprocessing_service: 전처리 서비스 인스턴스

    Returns:
        dict: 전처리 결과

    Raises:
        DataNotFoundException: 데이터셋을 찾을 수 없는 경우
        ServiceException: 전처리 실패
    """
    try:
        print(f"\n{'='*60}")
        print(f"🔧 동기 전처리 실행 시작 (Redis 없음)")
        print(f"{'='*60}")
        print(f"데이터셋 ID: {dataset_id}")
        print(f"선택된 시나리오: {selected_scenarios}")

        # 1. 데이터셋 로드
        dataset = await firebase_service.get_dataset(dataset_id)
        if not dataset:
            raise DataNotFoundException(
                message="데이터셋을 찾을 수 없습니다",
                details={"dataset_id": dataset_id}
            )

        # URL에서 실제 파일명 추출
        from urllib.parse import urlparse, unquote
        parsed_url = urlparse(dataset.file_url)
        actual_filename = unquote(parsed_url.path.split('/')[-1])

        df = await _load_dataset_from_storage(
            firebase_service,
            dataset.file_url,
            actual_filename
        )
        print(f"✅ 데이터셋 로드 완료: {len(df)} 행, {len(df.columns)} 열")

        # 2. 선택된 시나리오들 실행
        results = []
        total_scenarios = len(selected_scenarios)

        for idx, scenario_id in enumerate(selected_scenarios):
            print(f"\n{'='*60}")
            print(f"🔄 시나리오 {idx + 1}/{total_scenarios} 실행 중...")
            print(f"{'='*60}")

            # 시나리오 정보 조회
            scenario = scenarios_data.get(scenario_id)
            if not scenario:
                print(f"⚠️ 시나리오를 찾을 수 없습니다: {scenario_id}")
                continue

            print(f"시나리오 이름: {scenario.get('name', '알 수 없음')}")

            # 전처리 파이프라인 실행
            pipeline = scenario.get('pipeline', [])
            print(f"파이프라인 단계: {len(pipeline)}개")

            processed_df = await preprocessing_service.apply_pipeline(df.copy(), pipeline)
            print(f"✅ 전처리 완료: {len(processed_df)} 행, {len(processed_df.columns)} 열")

            # 전처리된 데이터 저장
            saved_file_info = await _save_processed_data(
                firebase_service=firebase_service,
                user_id=dataset.user_id,
                dataset_id=dataset_id,
                scenario_id=scenario_id,
                scenario_name=scenario.get('name', f'시나리오 {idx + 1}'),
                processed_df=processed_df
            )
            print(f"✅ 파일 저장 완료: {saved_file_info['filename']}")

            results.append({
                "scenario_id": scenario_id,
                "scenario_name": scenario.get('name'),
                "file_url": saved_file_info['file_url'],
                "filename": saved_file_info['filename'],
                "row_count": saved_file_info['row_count'],
                "column_count": saved_file_info['column_count']
            })

        print(f"\n{'='*60}")
        print(f"✅ 모든 전처리 완료: {len(results)}개 시나리오")
        print(f"{'='*60}\n")

        return {
            "processed_datasets": results,
            "total_scenarios": len(results),
            "completed_at": datetime.utcnow().isoformat()
        }

    except Exception as e:
        print(f"❌ 동기 전처리 실패: {str(e)}")
        raise ServiceException(
            message="전처리 중 오류가 발생했습니다",
            details={"error": str(e)}
        )


@router.post("/preprocess", response_model=JobStatusResponse)
async def start_preprocessing(
    request: Request,
    preprocess_request: PreprocessingRequest,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user_id)
):
    """
    전처리 실행

    선택된 전처리 시나리오를 실행합니다.
    - Redis 사용 가능: 백그라운드에서 비동기 실행
    - Redis 사용 불가: 동기적으로 즉시 실행

    Args:
        preprocess_request: 전처리 요청
        background_tasks: FastAPI 백그라운드 태스크
        user_id: 현재 사용자 ID

    Returns:
        JobStatusResponse: 작업 ID 및 상태

    Raises:
        DataNotFoundException: 데이터셋을 찾을 수 없는 경우
        DataValidationException: 필수 데이터가 누락된 경우
    """
    redis_service = request.app.state.redis_service
    firebase_service = request.app.state.firebase_service
    preprocessing_service = request.app.state.preprocessing_service

    # dataset_id 추출 (요청에서 직접)
    dataset_id = preprocess_request.dataset_id

    if not dataset_id:
        raise DataValidationException(
            message="데이터셋 ID를 찾을 수 없습니다",
            details={"session_id": preprocess_request.session_id}
        )

    # Redis 사용 가능 여부 확인
    has_redis = redis_service.client is not None

    print(f"\n{'='*60}")
    print(f"🔧 전처리 실행 모드: {'Redis 백그라운드' if has_redis else '동기 실행'}")
    print(f"{'='*60}")

    # ===== Redis 사용 가능: 백그라운드 비동기 실행 =====
    if has_redis:
        print(f"✅ Redis 사용 가능 - 백그라운드 작업으로 실행")

        # 세션 확인
        session_data = None
        try:
            session_data = await redis_service.get_session(preprocess_request.session_id)
        except Exception as e:
            print(f"⚠️ Redis 세션 조회 실패: {str(e)}")

        # 작업 ID 생성
        job_id = str(uuid.uuid4())

        # 작업 정보 저장
        job_data = {
            "job_id": job_id,
            "type": "preprocessing",
            "session_id": preprocess_request.session_id,
            "dataset_id": dataset_id,
            "selected_scenarios": preprocess_request.selected_scenarios,
            "status": JobStatus.PENDING,
            "progress": 0.0,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }

        try:
            await redis_service.set_job(job_id, job_data, ttl=7200)  # 2시간
            print(f"✅ Redis 작업 정보 저장 완료 (job_id: {job_id})")
        except Exception as e:
            print(f"❌ Redis 작업 정보 저장 실패: {str(e)}")
            raise ServiceException(f"작업 정보 저장 실패: {str(e)}")

        # 백그라운드 태스크 시작
        background_tasks.add_task(
            _execute_preprocessing_job,
            job_id=job_id,
            session_id=preprocess_request.session_id,
            dataset_id=dataset_id,
            selected_scenarios=preprocess_request.selected_scenarios,
            firebase_service=firebase_service,
            redis_service=redis_service,
            preprocessing_service=preprocessing_service
        )

        return JobStatusResponse(
            job_id=job_id,
            status=JobStatus.PENDING,
            progress=0.0,
            results=None,
            estimated_time=60  # 60초 예상
        )

    # ===== Redis 사용 불가: 동기 즉시 실행 =====
    else:
        print(f"⚠️ Redis 없음 - 동기 실행으로 즉시 처리")

        # scenarios_data 확인
        if not preprocess_request.scenarios_data:
            raise DataValidationException(
                message="Redis가 없을 때는 scenarios_data가 필요합니다",
                details={"session_id": preprocess_request.session_id}
            )

        # 동기 실행
        try:
            result = await _execute_preprocessing_sync(
                dataset_id=dataset_id,
                selected_scenarios=preprocess_request.selected_scenarios,
                scenarios_data=preprocess_request.scenarios_data,
                firebase_service=firebase_service,
                preprocessing_service=preprocessing_service
            )

            # 즉시 완료 상태로 반환
            job_id = str(uuid.uuid4())
            return JobStatusResponse(
                job_id=job_id,
                status=JobStatus.COMPLETED,
                progress=1.0,
                results=result,
                estimated_time=0
            )

        except Exception as e:
            print(f"❌ 동기 전처리 실패: {str(e)}")
            job_id = str(uuid.uuid4())
            return JobStatusResponse(
                job_id=job_id,
                status=JobStatus.FAILED,
                progress=0.0,
                results=None,
                error=str(e),
                estimated_time=0
            )


@router.get("/job/{job_id}/status", response_model=JobStatusResponse)
async def get_job_status(
    request: Request,
    job_id: str,
    user_id: str = Depends(get_current_user_id)
):
    """
    작업 상태 조회

    백그라운드 작업의 진행 상태를 확인합니다.

    Args:
        job_id: 작업 ID
        user_id: 현재 사용자 ID

    Returns:
        JobStatusResponse: 작업 상태 및 결과

    Raises:
        DataNotFoundException: 작업을 찾을 수 없는 경우
    """
    redis_service = request.app.state.redis_service

    # Redis 필수 체크 (작업 상태 조회는 Redis 필수)
    if not redis_service.client:
        raise ServiceException(
            "작업 상태 조회는 Redis가 필요합니다. Redis를 시작하거나 docker-compose를 사용하세요."
        )

    # 작업 정보 조회
    job_data = None
    try:
        job_data = await redis_service.get_job(job_id)
    except Exception as e:
        print(f"⚠️ Redis 작업 정보 조회 실패: {str(e)}")

    if not job_data:
        raise DataNotFoundException(
            message="작업을 찾을 수 없습니다",
            details={"job_id": job_id}
        )

    return JobStatusResponse(
        job_id=job_id,
        status=job_data.get("status", JobStatus.PENDING),
        progress=job_data.get("progress", 0.0),
        results=job_data.get("result"),
        error=job_data.get("error")
    )
