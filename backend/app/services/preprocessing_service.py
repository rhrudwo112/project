"""
전처리 서비스
시계열 데이터 전처리 파이프라인을 관리하고 실행합니다.
"""

from abc import abstractmethod
from typing import Any, Dict, List, Optional
import pandas as pd
import numpy as np
import uuid
import io
from datetime import datetime
from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler
from sklearn.impute import SimpleImputer

from .base_service import BaseService
from ..core.exceptions import ServiceException
from ..models.enums import ImputationMethod, OutlierMethod, NormalizationMethod


class PreprocessingServiceInterface(BaseService):
    """전처리 서비스 인터페이스"""

    @abstractmethod
    async def apply_pipeline(
        self,
        data: pd.DataFrame,
        pipeline: List[Dict[str, Any]]
    ) -> pd.DataFrame:
        """파이프라인 적용"""
        pass

    @abstractmethod
    async def validate_pipeline(
        self,
        pipeline: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """파이프라인 검증"""
        pass

    @abstractmethod
    async def generate_scenarios(
        self,
        data: pd.DataFrame,
        num_scenarios: int = 4
    ) -> List[Dict[str, Any]]:
        """시나리오 생성"""
        pass


class PreprocessingService(PreprocessingServiceInterface):
    """전처리 서비스 구현"""

    def __init__(self, firebase_service=None):
        super().__init__()
        self.firebase_service = firebase_service
        self.available_steps = {
            # 기존 10개
            'missing_value_imputation': self._impute_missing_values,
            'outlier_removal': self._remove_outliers,
            'normalization': self._normalize,
            'standardization': self._standardize,
            'detrending': self._detrend,
            'differencing': self._difference,
            'log_transform': self._log_transform,
            'seasonal_decomposition': self._seasonal_decompose,
            'moving_average': self._moving_average,
            'feature_engineering': self._engineer_features,
            # 신규 15개
            'autocorrelation_removal': self._remove_autocorrelation,
            'stl_decomposition': self._stl_decompose,
            'exponential_smoothing': self._exponential_smooth,
            'wavelet_denoising': self._wavelet_denoise,
            'isolation_forest_outlier': self._isolation_forest_outlier,
            'local_outlier_factor': self._local_outlier_factor,
            'quantile_transform': self._quantile_transform,
            'power_transform': self._power_transform,
            'robust_scaling': self._robust_scale,
            'polynomial_features': self._polynomial_features,
            'fourier_features': self._fourier_features,
            'lag_features': self._lag_features,
            'rolling_features': self._rolling_features,
            'variance_thresholding': self._variance_threshold,
            'high_correlation_removal': self._remove_high_correlation,
            'knn_imputation': self._knn_impute,
            'iterative_imputation': self._iterative_impute,
            'adf_stationarity': self._adf_stationarity,
            'seasonal_differencing': self._seasonal_difference,
            'trend_polynomial_removal': self._remove_polynomial_trend
        }

    async def initialize(self) -> None:
        """서비스 초기화"""
        self._initialized = True
        self._log_info("전처리 서비스가 초기화되었습니다")

    async def health_check(self) -> Dict[str, Any]:
        """헬스 체크"""
        return {
            "status": "healthy",
            "details": {
                "available_steps": len(self.available_steps),
                "steps": list(self.available_steps.keys())
            }
        }

    async def shutdown(self) -> None:
        """서비스 종료"""
        self._initialized = False
        self._log_info("전처리 서비스가 종료되었습니다")

    async def apply_pipeline(
        self,
        data: pd.DataFrame,
        pipeline: List[Dict[str, Any]]
    ) -> pd.DataFrame:
        """
        전처리 파이프라인 적용

        Args:
            data: 원본 데이터프레임
            pipeline: 전처리 스텝 목록

        Returns:
            pd.DataFrame: 전처리된 데이터프레임
        """
        try:
            df = data.copy()

            for step_config in pipeline:
                # PreprocessingStep DTO 구조: step_name, method, parameters, rationale
                # 또는 dict 형태: {'step': 'name', 'params': {...}} (하위 호환성)
                step_name = step_config.get('step_name') or step_config.get('step')
                params = step_config.get('parameters') or step_config.get('params', {})

                if not step_name:
                    self._log_warning(f"스텝 이름이 없습니다: {step_config}")
                    continue

                if step_name not in self.available_steps:
                    self._log_warning(f"알 수 없는 전처리 스텝: {step_name}")
                    continue

                self._log_info(f"전처리 스텝 실행: {step_name}")

                # 스텝 함수 실행
                df = self.available_steps[step_name](df, **params)

            self._log_info(f"전처리 완료: {len(pipeline)}개 스텝 적용")
            return df

        except Exception as e:
            self._log_error(f"파이프라인 적용 실패: {str(e)}")
            raise ServiceException(
                message="전처리 파이프라인 적용 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    async def validate_pipeline(
        self,
        pipeline: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        파이프라인 검증

        Args:
            pipeline: 전처리 스텝 목록

        Returns:
            Dict: 검증 결과
        """
        is_valid = True
        errors = []

        for idx, step_config in enumerate(pipeline):
            step_name = step_config.get('step')

            if not step_name:
                is_valid = False
                errors.append({
                    "index": idx,
                    "error": "스텝 이름이 없습니다"
                })
                continue

            if step_name not in self.available_steps:
                is_valid = False
                errors.append({
                    "index": idx,
                    "step": step_name,
                    "error": f"알 수 없는 전처리 스텝입니다"
                })

        return {
            "is_valid": is_valid,
            "total_steps": len(pipeline),
            "errors": errors
        }

    async def generate_scenarios(
        self,
        data: pd.DataFrame,
        num_scenarios: int = 4
    ) -> List[Dict[str, Any]]:
        """
        전처리 시나리오 생성

        데이터 특성에 맞는 여러 전처리 시나리오를 자동 생성합니다.

        Args:
            data: 원본 데이터프레임
            num_scenarios: 생성할 시나리오 개수

        Returns:
            List[Dict]: 전처리 시나리오 목록
        """
        scenarios = []

        # 시나리오 1: 최소 전처리 (결측치만 처리)
        scenarios.append({
            "name": "기본 전처리",
            "description": "결측치 처리와 정규화만 수행합니다",
            "pipeline": [
                {"step": "missing_value_imputation", "params": {"method": "forward_fill"}},
                {"step": "normalization", "params": {"method": "min_max"}}
            ],
            "confidence_score": 0.9
        })

        # 시나리오 2: 표준 전처리
        scenarios.append({
            "name": "표준 전처리",
            "description": "결측치, 이상치 처리 및 표준화를 수행합니다",
            "pipeline": [
                {"step": "missing_value_imputation", "params": {"method": "mean"}},
                {"step": "outlier_removal", "params": {"method": "iqr", "factor": 1.5}},
                {"step": "standardization", "params": {}}
            ],
            "confidence_score": 0.85
        })

        # 시나리오 3: 고급 전처리 (트렌드 제거)
        scenarios.append({
            "name": "고급 전처리 (트렌드 제거)",
            "description": "트렌드 제거 및 차분을 포함한 고급 전처리입니다",
            "pipeline": [
                {"step": "missing_value_imputation", "params": {"method": "interpolate"}},
                {"step": "detrending", "params": {"method": "linear"}},
                {"step": "differencing", "params": {"order": 1}},
                {"step": "standardization", "params": {}}
            ],
            "confidence_score": 0.80
        })

        # 시나리오 4: 계절성 분해
        scenarios.append({
            "name": "계절성 분석",
            "description": "계절성 분해를 포함한 전처리입니다",
            "pipeline": [
                {"step": "missing_value_imputation", "params": {"method": "median"}},
                {"step": "seasonal_decomposition", "params": {"period": 12}},
                {"step": "normalization", "params": {"method": "robust"}}
            ],
            "confidence_score": 0.75
        })

        return scenarios[:num_scenarios]

    async def generate_preview(
        self,
        dataset_id: str,
        user_id: str,
        pipelines: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        전처리 파이프라인 미리보기 생성

        Args:
            dataset_id: 데이터셋 ID
            user_id: 사용자 ID
            pipelines: 미리보기할 파이프라인 목록

        Returns:
            Dict: 미리보기 결과 (preview_id, comparisons, overall_changes, recommendation)
        """
        try:
            self._log_info(f"전처리 미리보기 시작: dataset_id={dataset_id[:20]}..., pipelines={len(pipelines)}개")

            # 1. 원본 데이터셋 로드
            original_df = await self._load_dataset(dataset_id, user_id)
            if original_df is None or original_df.empty:
                raise ServiceException(
                    message="데이터셋을 로드할 수 없습니다",
                    details={"dataset_id": dataset_id}
                )

            self._log_info(f"원본 데이터 로드 완료: shape={original_df.shape}")

            # 2. 각 파이프라인별 미리보기 생성
            previews = []
            for pipeline_data in pipelines:
                pipeline_id = pipeline_data.get('pipeline_id', str(uuid.uuid4()))
                pipeline_name = pipeline_data.get('pipeline_name', pipeline_data.get('name', 'Unknown'))
                steps = pipeline_data.get('steps', [])

                self._log_info(f"파이프라인 '{pipeline_name}' 미리보기 생성 중...")

                # 파이프라인 적용
                processed_df = await self.apply_pipeline(original_df, steps)

                # 통계 비교
                stats_comparison = self._compare_statistics(original_df, processed_df)

                # 변경 사항 요약
                changes_summary = self._generate_changes_summary(
                    original_df,
                    processed_df,
                    pipeline_data
                )

                # 샘플 데이터 추출 (head 10)
                # NaN/Inf 값을 JSON 호환 형식으로 변환
                original_sample = self._sanitize_for_json(
                    original_df.head(10).to_dict(orient='records')
                )
                processed_sample = self._sanitize_for_json(
                    processed_df.head(10).to_dict(orient='records')
                )

                previews.append({
                    'pipeline_id': pipeline_id,
                    'pipeline_name': pipeline_name,
                    'original_sample': original_sample,
                    'processed_sample': processed_sample,
                    'statistics_comparison': stats_comparison,
                    'changes_summary': changes_summary
                })

                self._log_info(f"파이프라인 '{pipeline_name}' 미리보기 완료")

            # 3. 전체 변경 사항 요약
            overall_changes = self._generate_overall_summary(previews)

            # 4. 추천 이유
            recommendation = self._generate_recommendation_text(pipelines)

            # 5. 미리보기 ID 생성
            preview_id = f"preview_{dataset_id}_{int(datetime.utcnow().timestamp())}"

            result = {
                'preview_id': preview_id,
                'pipelines_preview': previews,
                'overall_changes': overall_changes,
                'recommendation': recommendation
            }

            self._log_info(f"전처리 미리보기 생성 완료: preview_id={preview_id}")
            return result

        except Exception as e:
            self._log_error(f"전처리 미리보기 생성 실패: {str(e)}")
            raise ServiceException(
                message="전처리 미리보기 생성 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    async def execute_preprocessing(
        self,
        dataset_id: str,
        user_id: str,
        pipelines: List[Dict[str, Any]],
        task_type: str = "forecasting"
    ) -> List[Dict[str, Any]]:
        """
        전처리 실행 및 결과 저장

        Args:
            dataset_id: 원본 데이터셋 ID
            user_id: 사용자 ID
            pipelines: 실행할 파이프라인 목록
            task_type: 분석 과제 타입 (기본값: forecasting)

        Returns:
            List[Dict]: 전처리된 데이터셋 정보 목록
        """
        try:
            self._log_info(f"전처리 실행 시작: dataset_id={dataset_id[:20]}..., pipelines={len(pipelines)}개")

            # 원본 데이터셋 정보 조회 (Firestore)
            original_dataset = None
            dataset_name = "Unknown Dataset"
            if self.firebase_service and self.firebase_service.db:
                try:
                    dataset_doc = self.firebase_service.db.collection('datasets').document(dataset_id).get()
                    if dataset_doc.exists:
                        original_dataset = dataset_doc.to_dict()
                        dataset_name = original_dataset.get('name', original_dataset.get('filename', 'Unknown Dataset'))
                        self._log_info(f"원본 데이터셋 정보 조회 완료: {dataset_name}")
                except Exception as e:
                    self._log_warning(f"원본 데이터셋 정보 조회 실패 (계속 진행): {str(e)}")

            # 원본 데이터셋 로드
            original_df = await self._load_dataset(dataset_id, user_id)
            if original_df is None or original_df.empty:
                raise ServiceException(
                    message="데이터셋을 로드할 수 없습니다",
                    details={"dataset_id": dataset_id}
                )

            processed_datasets = []

            for pipeline_data in pipelines:
                pipeline_id = pipeline_data.get('pipeline_id', str(uuid.uuid4()))
                pipeline_name = pipeline_data.get('pipeline_name', pipeline_data.get('name', 'Unknown'))
                steps = pipeline_data.get('steps', [])

                start_time = datetime.utcnow()
                self._log_info(f"파이프라인 '{pipeline_name}' 실행 중...")

                # 파이프라인 적용
                processed_df = await self.apply_pipeline(original_df, steps)

                # 처리 시간 계산
                processing_time = (datetime.utcnow() - start_time).total_seconds()

                # 전처리된 데이터셋 저장
                preprocessed_dataset_id = f"{dataset_id}_preprocessed_{pipeline_id}"

                # CSV로 변환
                csv_buffer = io.StringIO()
                processed_df.to_csv(csv_buffer, index=False)
                csv_content = csv_buffer.getvalue()

                # Firebase Storage에 업로드
                file_path = f"datasets/{user_id}/{preprocessed_dataset_id}.csv"

                file_url = await self.firebase_service.upload_file(
                    file_content=csv_content.encode('utf-8'),
                    destination_path=file_path,
                    content_type='text/csv'
                )

                # 파일 크기 계산
                file_size = len(csv_content.encode('utf-8'))

                processed_info = {
                    'preprocessed_dataset_id': preprocessed_dataset_id,
                    'pipeline_id': pipeline_id,
                    'pipeline_name': pipeline_name,
                    'file_url': file_url,
                    'row_count': len(processed_df),
                    'column_count': len(processed_df.columns),
                    'file_size': file_size,
                    'processing_time': processing_time
                }

                processed_datasets.append(processed_info)

                # Firestore에 전처리 결과 메타데이터 저장 (PreprocessedDataset 스키마에 맞춤)
                if self.firebase_service and self.firebase_service.db:
                    try:
                        from firebase_admin import firestore

                        # gs:// 형식으로 storage_url 생성
                        from ..core.config import settings
                        storage_url = file_url
                        if file_url.startswith(settings.FIREBASE_STORAGE_URL_PREFIX):
                            # https://storage.googleapis.com/bucket/path -> gs://bucket/path
                            bucket_and_path = file_url.replace(settings.FIREBASE_STORAGE_URL_PREFIX, '')
                            storage_url = f"gs://{bucket_and_path}"

                        # 전처리 스텝 정보 생성
                        preprocessing_steps = [
                            {
                                'step_name': step.get('type', 'unknown'),
                                'parameters': step.get('config', {})
                            }
                            for step in steps
                        ]

                        # PreprocessedDataset 스키마에 맞춘 문서 생성
                        self.firebase_service.db.collection('preprocessed_datasets').document(
                            preprocessed_dataset_id
                        ).set({
                            # 필수 필드
                            'preprocessed_dataset_id': preprocessed_dataset_id,
                            'dataset_id': dataset_id,  # original_dataset_id → dataset_id
                            'user_id': user_id,
                            'dataset_name': dataset_name,  # 추가
                            'task_type': task_type,  # 추가
                            'storage_url': storage_url,  # file_url → storage_url (gs:// 형식)
                            'row_count': len(processed_df),
                            'column_count': len(processed_df.columns),
                            'columns': processed_df.columns.tolist(),  # 추가
                            'preprocessing_steps': preprocessing_steps,  # 추가

                            # 선택 필드
                            'pipeline_id': pipeline_id,
                            'pipeline_name': pipeline_name,
                            'file_size': file_size,
                            'processing_time': processing_time,
                            'created_at': firestore.SERVER_TIMESTAMP,
                            'updated_at': firestore.SERVER_TIMESTAMP,
                            'status': 'completed'
                        })

                        self._log_info(f"Firestore에 전처리 메타데이터 저장 완료: {preprocessed_dataset_id}")
                    except Exception as e:
                        self._log_warning(f"Firestore 메타데이터 저장 실패 (계속 진행): {str(e)}")

                self._log_info(f"파이프라인 '{pipeline_name}' 실행 완료 (처리시간: {processing_time:.2f}초)")

            self._log_info(f"전처리 실행 완료: {len(processed_datasets)}개 데이터셋 생성")
            return processed_datasets

        except Exception as e:
            self._log_error(f"전처리 실행 실패: {str(e)}")
            raise ServiceException(
                message="전처리 실행 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    async def _load_dataset(
        self,
        dataset_id: str,
        user_id: str
    ) -> Optional[pd.DataFrame]:
        """
        Firebase Storage에서 데이터셋 로드

        Args:
            dataset_id: 데이터셋 ID
            user_id: 사용자 ID

        Returns:
            pd.DataFrame: 로드된 데이터프레임
        """
        try:
            if not self.firebase_service:
                self._log_error("Firebase 서비스가 초기화되지 않았습니다")
                return None

            # Firestore에서 데이터셋 정보 조회
            dataset = await self.firebase_service.get_dataset(dataset_id)
            if not dataset:
                self._log_error(f"데이터셋을 찾을 수 없습니다: {dataset_id}")
                return None

            # file_url에서 데이터 로드
            file_url = dataset.file_url

            # Firebase Storage를 통해 파일 다운로드
            file_content = await self.firebase_service.download_file(file_url)

            # CSV 파싱
            df = pd.read_csv(io.StringIO(file_content.decode('utf-8')))

            self._log_info(f"데이터셋 로드 완료: {dataset_id[:20]}..., shape={df.shape}")
            return df

        except Exception as e:
            self._log_error(f"데이터셋 로드 실패: {str(e)}")
            return None

    def _sanitize_for_json(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        JSON 직렬화를 위해 NaN/Inf 값을 처리

        Args:
            data: 딕셔너리 리스트

        Returns:
            JSON 호환 딕셔너리 리스트 (NaN/Inf → null)
        """
        import math

        def clean_value(val):
            """단일 값 정리"""
            if isinstance(val, float):
                if math.isnan(val):
                    return None  # NaN → null
                elif math.isinf(val):
                    return None  # Inf/-Inf → null
            return val

        # 모든 값 정리
        cleaned_data = []
        for row in data:
            cleaned_row = {
                key: clean_value(value)
                for key, value in row.items()
            }
            cleaned_data.append(cleaned_row)

        return cleaned_data

    def _compare_statistics(
        self,
        original: pd.DataFrame,
        processed: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        원본과 전처리 데이터의 통계 비교

        Args:
            original: 원본 데이터프레임
            processed: 전처리된 데이터프레임

        Returns:
            Dict: 통계 비교 결과
        """
        comparison = {
            'shape': {
                'original': list(original.shape),
                'processed': list(processed.shape),
                'change': {
                    'rows': processed.shape[0] - original.shape[0],
                    'columns': processed.shape[1] - original.shape[1]
                }
            },
            'missing_values': {
                'original': int(original.isnull().sum().sum()),
                'processed': int(processed.isnull().sum().sum()),
                'change': int(processed.isnull().sum().sum() - original.isnull().sum().sum())
            },
            'numeric_columns': {}
        }

        # 숫자형 컬럼 통계 비교
        numeric_cols = original.select_dtypes(include=[np.number]).columns
        common_cols = [col for col in numeric_cols if col in processed.columns]

        for col in common_cols[:5]:  # 최대 5개 컬럼만
            comparison['numeric_columns'][col] = {
                'mean': {
                    'original': float(original[col].mean()) if not original[col].isnull().all() else 0.0,
                    'processed': float(processed[col].mean()) if not processed[col].isnull().all() else 0.0
                },
                'std': {
                    'original': float(original[col].std()) if not original[col].isnull().all() else 0.0,
                    'processed': float(processed[col].std()) if not processed[col].isnull().all() else 0.0
                },
                'min': {
                    'original': float(original[col].min()) if not original[col].isnull().all() else 0.0,
                    'processed': float(processed[col].min()) if not processed[col].isnull().all() else 0.0
                },
                'max': {
                    'original': float(original[col].max()) if not original[col].isnull().all() else 0.0,
                    'processed': float(processed[col].max()) if not processed[col].isnull().all() else 0.0
                }
            }

        return comparison

    def _generate_changes_summary(
        self,
        original: pd.DataFrame,
        processed: pd.DataFrame,
        pipeline: Dict[str, Any]
    ) -> str:
        """
        전처리 변경 사항의 요약 텍스트 생성

        Args:
            original: 원본 데이터프레임
            processed: 전처리된 데이터프레임
            pipeline: 파이프라인 정보

        Returns:
            str: 변경 사항 요약
        """
        pipeline_name = pipeline.get('pipeline_name', pipeline.get('name', 'Unknown'))
        steps = pipeline.get('steps', [])

        summary_parts = [f"**{pipeline_name}** 전처리 결과:"]

        # 형태 변화
        if original.shape != processed.shape:
            summary_parts.append(
                f"- 데이터 형태: {original.shape} → {processed.shape}"
            )

        # 결측치 변화
        original_nulls = original.isnull().sum().sum()
        processed_nulls = processed.isnull().sum().sum()
        if original_nulls != processed_nulls:
            summary_parts.append(
                f"- 결측치: {original_nulls}개 → {processed_nulls}개 "
                f"({'감소' if processed_nulls < original_nulls else '증가'} {abs(processed_nulls - original_nulls)}개)"
            )

        # 적용된 전처리 스텝
        if steps:
            step_names = [step.get('step_name', step.get('step', 'Unknown')) for step in steps[:3]]
            summary_parts.append(
                f"- 적용된 스텝: {', '.join(step_names)}" +
                (f" 외 {len(steps) - 3}개" if len(steps) > 3 else "")
            )

        return '\n'.join(summary_parts)

    def _generate_overall_summary(self, previews: List[Dict[str, Any]]) -> str:
        """
        전체 미리보기의 종합 요약

        Args:
            previews: 파이프라인별 미리보기 목록

        Returns:
            str: 전체 변경 사항 요약
        """
        summary = f"총 {len(previews)}개의 전처리 파이프라인을 비교할 수 있습니다.\n\n"

        for idx, preview in enumerate(previews, 1):
            pipeline_name = preview.get('pipeline_name', 'Unknown')
            stats = preview.get('statistics_comparison', {})

            shape_change = stats.get('shape', {}).get('change', {})
            missing_change = stats.get('missing_values', {}).get('change', 0)

            summary += f"{idx}. **{pipeline_name}**\n"
            summary += f"   - 행 변화: {shape_change.get('rows', 0):+d}, 열 변화: {shape_change.get('columns', 0):+d}\n"
            summary += f"   - 결측치 변화: {missing_change:+d}개\n\n"

        summary += "각 파이프라인의 상세 비교 결과를 확인하고 승인할 파이프라인을 선택하세요."

        return summary

    def _generate_recommendation_text(self, pipelines: List[Dict[str, Any]]) -> str:
        """
        전처리 추천 이유 텍스트 생성

        Args:
            pipelines: 파이프라인 목록

        Returns:
            str: 추천 이유
        """
        if not pipelines:
            return "전처리 파이프라인이 제공되지 않았습니다."

        reasons = [
            "LLM과 RAG가 분석한 결과, 다음과 같은 이유로 이 전처리 파이프라인을 추천합니다:",
            "",
            "1. **데이터 품질 개선**: 결측치와 이상치를 처리하여 모델 학습 안정성을 향상시킵니다.",
            "2. **특성 스케일 정규화**: 다양한 범위의 값을 정규화하여 모델 수렴 속도를 높입니다.",
            "3. **유사 케이스 참조**: RAG 데이터베이스의 성공 사례를 기반으로 최적화된 전처리 방법을 적용합니다.",
            "",
            f"총 {len(pipelines)}개의 파이프라인 중 데이터셋 특성에 가장 적합한 방법을 선택하시기 바랍니다."
        ]

        return '\n'.join(reasons)

    # ===== 전처리 스텝 함수들 =====

    def _impute_missing_values(
        self,
        df: pd.DataFrame,
        method: str = ImputationMethod.FORWARD_FILL.value,
        **kwargs
    ) -> pd.DataFrame:
        """결측치 처리"""
        df = df.copy()

        if method == ImputationMethod.FORWARD_FILL.value:
            df = df.ffill()
        elif method == ImputationMethod.BACKWARD_FILL.value:
            df = df.bfill()
        elif method == ImputationMethod.MEAN.value:
            df = df.fillna(df.mean())
        elif method == ImputationMethod.MEDIAN.value:
            df = df.fillna(df.median())
        elif method == ImputationMethod.INTERPOLATE.value:
            df = df.interpolate(method='linear')
        else:
            df = df.fillna(0)

        return df

    def _remove_outliers(
        self,
        df: pd.DataFrame,
        method: str = OutlierMethod.IQR.value,
        factor: float = 1.5,
        **kwargs
    ) -> pd.DataFrame:
        """이상치 제거"""
        df = df.copy()

        if method == OutlierMethod.IQR.value:
            # IQR 방법
            for col in df.select_dtypes(include=[np.number]).columns:
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - factor * IQR
                upper_bound = Q3 + factor * IQR

                # 이상치를 경계값으로 대체
                df[col] = df[col].clip(lower=lower_bound, upper=upper_bound)

        elif method == OutlierMethod.ZSCORE.value:
            # Z-score 방법
            from ..core.config import settings
            for col in df.select_dtypes(include=[np.number]).columns:
                z_scores = np.abs((df[col] - df[col].mean()) / df[col].std())
                df = df[z_scores < settings.ZSCORE_THRESHOLD]

        return df

    def _normalize(
        self,
        df: pd.DataFrame,
        method: str = NormalizationMethod.MIN_MAX.value,
        **kwargs
    ) -> pd.DataFrame:
        """정규화"""
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if method == NormalizationMethod.MIN_MAX.value:
            scaler = MinMaxScaler()
        elif method == NormalizationMethod.ROBUST.value:
            scaler = RobustScaler()
        elif method == NormalizationMethod.STANDARD.value:
            scaler = StandardScaler()
        else:
            scaler = MinMaxScaler()

        df[numeric_cols] = scaler.fit_transform(df[numeric_cols])

        return df

    def _standardize(self, df: pd.DataFrame, **kwargs) -> pd.DataFrame:
        """표준화 (Z-score)"""
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        scaler = StandardScaler()
        df[numeric_cols] = scaler.fit_transform(df[numeric_cols])

        return df

    def _detrend(
        self,
        df: pd.DataFrame,
        method: str = "linear",
        **kwargs
    ) -> pd.DataFrame:
        """트렌드 제거"""
        df = df.copy()

        for col in df.select_dtypes(include=[np.number]).columns:
            if method == "linear":
                # 선형 트렌드 제거
                x = np.arange(len(df))
                coeffs = np.polyfit(x, df[col].fillna(df[col].mean()), 1)
                trend = coeffs[0] * x + coeffs[1]
                df[col] = df[col] - trend

        return df

    def _difference(
        self,
        df: pd.DataFrame,
        order: int = 1,
        **kwargs
    ) -> pd.DataFrame:
        """차분 (시계열 정상성 확보)"""
        df = df.copy()

        # 숫자 컬럼만 선택 (다른 전처리 함수들과 일관성 유지)
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        # 숫자 컬럼에만 차분 적용
        for _ in range(order):
            df[numeric_cols] = df[numeric_cols].diff()

        # 결측치 제거 (첫 번째 행은 NaN이 됨)
        df = df.dropna()

        return df

    def _log_transform(self, df: pd.DataFrame, **kwargs) -> pd.DataFrame:
        """로그 변환"""
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            # 양수 값만 로그 변환
            if (df[col] > 0).all():
                df[col] = np.log(df[col])

        return df

    def _seasonal_decompose(
        self,
        df: pd.DataFrame,
        period: int = 12,
        **kwargs
    ) -> pd.DataFrame:
        """계절성 분해"""
        # TODO: statsmodels를 사용한 계절성 분해
        # 현재는 간단한 이동평균으로 대체
        return self._moving_average(df, window=period)

    def _moving_average(
        self,
        df: pd.DataFrame,
        window: int = 7,
        **kwargs
    ) -> pd.DataFrame:
        """이동평균"""
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            df[col] = df[col].rolling(window=window, min_periods=1).mean()

        return df

    def _engineer_features(
        self,
        df: pd.DataFrame,
        **kwargs
    ) -> pd.DataFrame:
        """피처 엔지니어링"""
        df = df.copy()

        # 시간 기반 피처 추가 (날짜 컬럼이 있는 경우)
        date_cols = df.select_dtypes(include=['datetime64']).columns
        if len(date_cols) > 0:
            date_col = date_cols[0]
            df['year'] = df[date_col].dt.year
            df['month'] = df[date_col].dt.month
            df['day'] = df[date_col].dt.day
            df['day_of_week'] = df[date_col].dt.dayofweek

        # 롤링 통계 추가
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            df[f'{col}_rolling_mean_7'] = df[col].rolling(window=7, min_periods=1).mean()
            df[f'{col}_rolling_std_7'] = df[col].rolling(window=7, min_periods=1).std()

        return df

    # ===== 신규 전처리 함수 15개 =====

    def _remove_autocorrelation(
        self,
        df: pd.DataFrame,
        max_lag: int = 7,
        **kwargs
    ) -> pd.DataFrame:
        """자기상관 제거 (ACF 기반 차분)"""
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        # 차분을 통한 자기상관 감소
        for col in numeric_cols:
            df[col] = df[col].diff()

        return df.dropna()

    def _stl_decompose(
        self,
        df: pd.DataFrame,
        period: int = 12,
        **kwargs
    ) -> pd.DataFrame:
        """STL 계절성 분해 (Seasonal-Trend decomposition using Loess)"""
        try:
            from statsmodels.tsa.seasonal import STL
            df = df.copy()
            numeric_cols = df.select_dtypes(include=[np.number]).columns

            for col in numeric_cols:
                if len(df) > 2 * period:
                    # 결측치 처리
                    series = df[col].fillna(method='ffill').fillna(method='bfill')
                    stl = STL(series, period=period, robust=True)
                    result = stl.fit()
                    # 계절성 제거 (트렌드 + 잔차만 유지)
                    df[col] = result.trend + result.resid

            return df
        except Exception as e:
            self._log_warning(f"STL 분해 실패: {str(e)}, 이동평균으로 대체")
            return self._moving_average(df, window=period)

    def _exponential_smooth(
        self,
        df: pd.DataFrame,
        alpha: float = 0.3,
        **kwargs
    ) -> pd.DataFrame:
        """지수 평활법"""
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            df[col] = df[col].ewm(alpha=alpha, adjust=False).mean()

        return df

    def _wavelet_denoise(
        self,
        df: pd.DataFrame,
        wavelet: str = 'db4',
        level: int = 1,
        **kwargs
    ) -> pd.DataFrame:
        """웨이블릿 디노이징 (노이즈 제거)"""
        try:
            import pywt
            df = df.copy()
            numeric_cols = df.select_dtypes(include=[np.number]).columns

            for col in numeric_cols:
                # 결측치 처리
                series = df[col].fillna(method='ffill').fillna(method='bfill')
                # 웨이블릿 변환
                coeffs = pywt.wavedec(series, wavelet, level=level)
                # 임계값 설정 (MAD 방법)
                sigma = np.median(np.abs(coeffs[-1])) / 0.6745
                threshold = sigma * np.sqrt(2 * np.log(len(series)))
                # 소프트 임계값 적용
                coeffs_thresh = [pywt.threshold(c, threshold, mode='soft') for c in coeffs]
                # 역변환
                df[col] = pywt.waverec(coeffs_thresh, wavelet)[:len(df)]

            return df
        except ImportError:
            self._log_warning("pywt 패키지 없음, 이동평균으로 대체")
            return self._moving_average(df, window=7)
        except Exception as e:
            self._log_warning(f"웨이블릿 디노이징 실패: {str(e)}, 원본 반환")
            return df

    def _isolation_forest_outlier(
        self,
        df: pd.DataFrame,
        contamination: float = 0.05,
        **kwargs
    ) -> pd.DataFrame:
        """Isolation Forest 이상치 제거"""
        from sklearn.ensemble import IsolationForest
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(numeric_cols) > 0 and len(df) > 10:
            # 결측치 처리
            df_filled = df[numeric_cols].fillna(df[numeric_cols].mean())
            # Isolation Forest
            iso_forest = IsolationForest(
                contamination=contamination,
                random_state=42,
                n_estimators=100
            )
            predictions = iso_forest.fit_predict(df_filled)
            # 정상 데이터만 유지
            df = df[predictions == 1].reset_index(drop=True)

        return df

    def _local_outlier_factor(
        self,
        df: pd.DataFrame,
        n_neighbors: int = 20,
        contamination: float = 0.05,
        **kwargs
    ) -> pd.DataFrame:
        """LOF (Local Outlier Factor) 이상치 제거"""
        from sklearn.neighbors import LocalOutlierFactor
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(numeric_cols) > 0 and len(df) > 10:
            # 결측치 처리
            df_filled = df[numeric_cols].fillna(df[numeric_cols].mean())
            # LOF
            lof = LocalOutlierFactor(
                n_neighbors=min(n_neighbors, len(df) - 1),
                contamination=contamination
            )
            predictions = lof.fit_predict(df_filled)
            # 정상 데이터만 유지
            df = df[predictions == 1].reset_index(drop=True)

        return df

    def _quantile_transform(
        self,
        df: pd.DataFrame,
        output_distribution: str = 'uniform',
        **kwargs
    ) -> pd.DataFrame:
        """분위수 변환 (왜도 감소)"""
        from sklearn.preprocessing import QuantileTransformer
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(numeric_cols) > 0:
            transformer = QuantileTransformer(
                output_distribution=output_distribution,
                random_state=42
            )
            df[numeric_cols] = transformer.fit_transform(df[numeric_cols].fillna(0))

        return df

    def _power_transform(
        self,
        df: pd.DataFrame,
        method: str = 'yeo-johnson',
        **kwargs
    ) -> pd.DataFrame:
        """Box-Cox/Yeo-Johnson 변환 (정규 분포화)"""
        from sklearn.preprocessing import PowerTransformer
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(numeric_cols) > 0:
            transformer = PowerTransformer(method=method, standardize=True)
            df[numeric_cols] = transformer.fit_transform(df[numeric_cols].fillna(0))

        return df

    def _robust_scale(
        self,
        df: pd.DataFrame,
        **kwargs
    ) -> pd.DataFrame:
        """Robust Scaler (IQR 기반, 이상치에 강건)"""
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(numeric_cols) > 0:
            scaler = RobustScaler()
            df[numeric_cols] = scaler.fit_transform(df[numeric_cols].fillna(0))

        return df

    def _polynomial_features(
        self,
        df: pd.DataFrame,
        degree: int = 2,
        **kwargs
    ) -> pd.DataFrame:
        """다항식 특성 생성 (비선형 관계 포착)"""
        from sklearn.preprocessing import PolynomialFeatures
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(numeric_cols) > 0 and len(numeric_cols) <= 5:  # 너무 많은 특성 생성 방지
            poly = PolynomialFeatures(degree=degree, include_bias=False)
            poly_features = poly.fit_transform(df[numeric_cols].fillna(0))
            # 새로운 특성명 생성
            feature_names = poly.get_feature_names_out(numeric_cols)
            # 원본 데이터프레임에 추가
            for idx, name in enumerate(feature_names):
                if name not in numeric_cols:  # 원본 컬럼 제외
                    df[name] = poly_features[:, idx]

        return df

    def _fourier_features(
        self,
        df: pd.DataFrame,
        period: int = 12,
        n_terms: int = 3,
        **kwargs
    ) -> pd.DataFrame:
        """푸리에 변환 특성 (주기성 패턴 포착)"""
        df = df.copy()
        n = len(df)

        for k in range(1, n_terms + 1):
            df[f'sin_{k}'] = np.sin(2 * np.pi * k * np.arange(n) / period)
            df[f'cos_{k}'] = np.cos(2 * np.pi * k * np.arange(n) / period)

        return df

    def _lag_features(
        self,
        df: pd.DataFrame,
        lags: list = None,
        **kwargs
    ) -> pd.DataFrame:
        """시차 특성 생성"""
        if lags is None:
            lags = [1, 7, 30]

        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            for lag in lags:
                if lag < len(df):
                    df[f'{col}_lag_{lag}'] = df[col].shift(lag)

        return df.dropna()

    def _rolling_features(
        self,
        df: pd.DataFrame,
        windows: list = None,
        **kwargs
    ) -> pd.DataFrame:
        """롤링 통계 특성"""
        if windows is None:
            windows = [7, 14, 30]

        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            for window in windows:
                if window < len(df):
                    df[f'{col}_rolling_mean_{window}'] = df[col].rolling(window=window, min_periods=1).mean()
                    df[f'{col}_rolling_std_{window}'] = df[col].rolling(window=window, min_periods=1).std()
                    df[f'{col}_rolling_min_{window}'] = df[col].rolling(window=window, min_periods=1).min()
                    df[f'{col}_rolling_max_{window}'] = df[col].rolling(window=window, min_periods=1).max()

        return df

    def _variance_threshold(
        self,
        df: pd.DataFrame,
        threshold: float = 0.01,
        **kwargs
    ) -> pd.DataFrame:
        """저분산 특성 제거"""
        from sklearn.feature_selection import VarianceThreshold
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(numeric_cols) > 0:
            selector = VarianceThreshold(threshold=threshold)
            df_selected = selector.fit_transform(df[numeric_cols].fillna(0))
            # 선택된 컬럼만 유지
            selected_cols = numeric_cols[selector.get_support()]
            df = df[list(selected_cols)]

        return df

    def _remove_high_correlation(
        self,
        df: pd.DataFrame,
        threshold: float = 0.95,
        **kwargs
    ) -> pd.DataFrame:
        """고상관 특성 제거 (다중공선성 감소)"""
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(numeric_cols) > 1:
            # 상관계수 행렬
            corr_matrix = df[numeric_cols].corr().abs()
            # 상삼각 행렬 (대각선 포함)
            upper_triangle = corr_matrix.where(
                np.triu(np.ones(corr_matrix.shape), k=1).astype(bool)
            )
            # 고상관 컬럼 찾기
            to_drop = [column for column in upper_triangle.columns
                      if any(upper_triangle[column] > threshold)]
            # 제거
            df = df.drop(columns=to_drop)

        return df

    def _knn_impute(
        self,
        df: pd.DataFrame,
        n_neighbors: int = 5,
        **kwargs
    ) -> pd.DataFrame:
        """K-NN 결측치 보간"""
        from sklearn.impute import KNNImputer
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(numeric_cols) > 0 and df[numeric_cols].isnull().any().any():
            imputer = KNNImputer(n_neighbors=n_neighbors)
            df[numeric_cols] = imputer.fit_transform(df[numeric_cols])

        return df

    def _iterative_impute(
        self,
        df: pd.DataFrame,
        max_iter: int = 10,
        **kwargs
    ) -> pd.DataFrame:
        """반복적 보간 (MICE)"""
        from sklearn.experimental import enable_iterative_imputer
        from sklearn.impute import IterativeImputer
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(numeric_cols) > 0 and df[numeric_cols].isnull().any().any():
            imputer = IterativeImputer(max_iter=max_iter, random_state=42)
            df[numeric_cols] = imputer.fit_transform(df[numeric_cols])

        return df

    def _adf_stationarity(
        self,
        df: pd.DataFrame,
        alpha: float = 0.05,
        max_diff: int = 2,
        **kwargs
    ) -> pd.DataFrame:
        """ADF 테스트 기반 정상성 확보"""
        try:
            from statsmodels.tsa.stattools import adfuller
            df = df.copy()
            numeric_cols = df.select_dtypes(include=[np.number]).columns

            for col in numeric_cols:
                series = df[col].dropna()
                if len(series) > 10:
                    # ADF 테스트
                    for d in range(max_diff + 1):
                        if d > 0:
                            series = series.diff().dropna()
                        result = adfuller(series)
                        p_value = result[1]
                        # 정상성 확보되면 중단
                        if p_value < alpha:
                            break
                    df[col] = series

            return df.dropna()
        except ImportError:
            self._log_warning("statsmodels 패키지 없음, 단순 차분 적용")
            return self._difference(df, order=1)
        except Exception as e:
            self._log_warning(f"ADF 테스트 실패: {str(e)}, 단순 차분 적용")
            return self._difference(df, order=1)

    def _seasonal_difference(
        self,
        df: pd.DataFrame,
        period: int = 12,
        **kwargs
    ) -> pd.DataFrame:
        """계절 차분"""
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            if len(df) > period:
                df[col] = df[col].diff(period)

        return df.dropna()

    def _remove_polynomial_trend(
        self,
        df: pd.DataFrame,
        degree: int = 2,
        **kwargs
    ) -> pd.DataFrame:
        """다항식 트렌드 제거"""
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            x = np.arange(len(df))
            y = df[col].fillna(df[col].mean())
            # 다항식 피팅
            coeffs = np.polyfit(x, y, degree)
            trend = np.polyval(coeffs, x)
            # 트렌드 제거
            df[col] = y - trend

        return df
