"""
데이터베이스 서비스
Firebase Firestore를 관리합니다.
"""

from typing import Any, Dict, Optional, List
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, firestore, storage

from .base_service import BaseService
from ..core.config import settings
from ..core.exceptions import ServiceException
from ..models.schemas import User, Dataset, AnalysisSession, ModelResult, Insight, PreprocessedDataset


class FirebaseService(BaseService):
    """Firebase Firestore 서비스"""

    def __init__(self):
        super().__init__()
        self.db = None
        self.bucket = None

    async def initialize(self) -> None:
        """Firebase 초기화"""
        try:
            # Firebase Admin SDK 초기화
            if not firebase_admin._apps:
                # 서비스 계정 파일이 있는 경우
                try:
                    cred = credentials.Certificate(settings.FIREBASE_SERVICE_ACCOUNT_PATH)
                    firebase_admin.initialize_app(cred, {
                        'storageBucket': settings.FIREBASE_STORAGE_BUCKET
                    })
                except FileNotFoundError:
                    # 환경 변수로 초기화 (프로덕션)
                    firebase_admin.initialize_app()

            # Firestore 클라이언트 초기화 (기본 데이터베이스 사용)
            self.db = firestore.client()
            self.bucket = storage.bucket()

            self._initialized = True
            self._log_info("Firebase 서비스가 초기화되었습니다")

        except Exception as e:
            self._log_error(f"Firebase 초기화 실패: {str(e)}")
            # Firebase 없이도 동작 가능하도록 경고만 출력
            self._log_warning("Firebase 없이 로컬 모드로 실행됩니다")
            self._initialized = True

    async def health_check(self) -> Dict[str, Any]:
        """헬스 체크"""
        if not self.db:
            return {
                "status": "unhealthy",
                "details": "Firebase가 초기화되지 않았습니다 (로컬 모드)"
            }

        try:
            # 간단한 읽기 테스트
            test_ref = self.db.collection('_health_check').document('test')
            test_ref.set({'timestamp': datetime.utcnow()})
            test_ref.delete()

            return {
                "status": "healthy",
                "details": {"project_id": settings.FIREBASE_PROJECT_ID}
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "details": {"error": str(e)}
            }

    async def shutdown(self) -> None:
        """서비스 종료"""
        self.db = None
        self.bucket = None
        self._initialized = False
        self._log_info("Firebase 서비스가 종료되었습니다")

    # ===== User 관련 메서드 =====

    async def create_user(self, user: User) -> str:
        """사용자 생성"""
        try:
            if not self.db:
                raise ServiceException("Firebase가 초기화되지 않았습니다")

            user_ref = self.db.collection('users').document(user.user_id)
            user_ref.set(user.model_dump())

            self._log_info(f"사용자 생성: {user.user_id}")
            return user.user_id

        except Exception as e:
            self._log_error(f"사용자 생성 실패: {str(e)}")
            raise ServiceException(f"사용자 생성 중 오류 발생: {str(e)}")

    async def get_user(self, user_id: str) -> Optional[User]:
        """사용자 조회"""
        try:
            if not self.db:
                return None

            user_ref = self.db.collection('users').document(user_id)
            doc = user_ref.get()

            if not doc.exists:
                return None

            return User(**doc.to_dict())

        except Exception as e:
            self._log_error(f"사용자 조회 실패: {str(e)}")
            return None

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """이메일로 사용자 조회"""
        try:
            if not self.db:
                return None

            users_ref = self.db.collection('users')
            query = users_ref.where('email', '==', email).limit(1)
            docs = query.stream()

            for doc in docs:
                return User(**doc.to_dict())

            return None

        except Exception as e:
            self._log_error(f"사용자 조회 실패: {str(e)}")
            return None

    async def update_user_login(self, user_id: str) -> None:
        """사용자 마지막 로그인 시간 업데이트"""
        try:
            if not self.db:
                return

            user_ref = self.db.collection('users').document(user_id)
            user_ref.update({'last_login': datetime.utcnow()})

        except Exception as e:
            self._log_error(f"로그인 시간 업데이트 실패: {str(e)}")

    # ===== Dataset 관련 메서드 =====

    async def create_dataset(self, dataset: Dataset) -> str:
        """데이터셋 생성"""
        try:
            if not self.db:
                raise ServiceException("Firebase가 초기화되지 않았습니다")

            dataset_ref = self.db.collection('datasets').document(dataset.dataset_id)
            dataset_ref.set(dataset.model_dump())

            self._log_info(f"데이터셋 생성: {dataset.dataset_id}")
            return dataset.dataset_id

        except Exception as e:
            self._log_error(f"데이터셋 생성 실패: {str(e)}")
            raise ServiceException(f"데이터셋 생성 중 오류 발생: {str(e)}")

    async def get_dataset(self, dataset_id: str) -> Optional[Dataset]:
        """데이터셋 조회"""
        try:
            if not self.db:
                return None

            dataset_ref = self.db.collection('datasets').document(dataset_id)
            doc = dataset_ref.get()

            if not doc.exists:
                return None

            return Dataset(**doc.to_dict())

        except Exception as e:
            self._log_error(f"데이터셋 조회 실패: {str(e)}")
            return None

    async def get_preprocessed_dataset(
        self, preprocessed_dataset_id: str
    ) -> Optional[PreprocessedDataset]:
        """
        전처리된 데이터셋 조회

        Args:
            preprocessed_dataset_id: 전처리 데이터셋 ID

        Returns:
            PreprocessedDataset 또는 None
        """
        try:
            if not self.db:
                self._log_warning("Firebase가 초기화되지 않았습니다")
                return None

            doc_ref = self.db.collection('preprocessed_datasets').document(preprocessed_dataset_id)
            doc = doc_ref.get()

            if not doc.exists:
                self._log_warning(f"전처리 데이터셋을 찾을 수 없습니다: {preprocessed_dataset_id}")
                return None

            data = doc.to_dict()
            preprocessed_dataset = PreprocessedDataset(**data)

            self._log_info(f"전처리 데이터셋 조회 성공: {preprocessed_dataset.dataset_name}")
            return preprocessed_dataset

        except Exception as e:
            self._log_error(f"전처리 데이터셋 조회 실패: {str(e)}")
            return None

    async def get_user_datasets(
        self,
        user_id: str,
        limit: int = 20,
        offset: int = 0
    ) -> List[Dataset]:
        """
        사용자의 데이터셋 목록 조회

        Args:
            user_id: 사용자 ID
            limit: 반환할 최대 개수
            offset: 오프셋

        Returns:
            List[Dataset]: 데이터셋 목록
        """
        try:
            if not self.db:
                self._log_warning("Firebase가 초기화되지 않았습니다 (빈 목록 반환)")
                return []

            # Firestore 쿼리: user_id로 필터링
            datasets_ref = self.db.collection('datasets')
            query = datasets_ref.where('user_id', '==', user_id).limit(limit).offset(offset)
            docs = query.stream()

            datasets = []
            for doc in docs:
                try:
                    dataset_data = doc.to_dict()
                    dataset = Dataset(**dataset_data)
                    datasets.append(dataset)
                except Exception as parse_error:
                    self._log_error(f"데이터셋 파싱 실패 (ID: {doc.id}): {str(parse_error)}")
                    continue

            self._log_info(f"사용자 {user_id}의 데이터셋 {len(datasets)}개 조회")
            return datasets

        except Exception as e:
            self._log_error(f"사용자 데이터셋 목록 조회 실패: {str(e)}")
            return []

    async def delete_dataset(self, dataset_id: str) -> bool:
        """데이터셋 삭제"""
        try:
            if not self.db:
                return False

            dataset_ref = self.db.collection('datasets').document(dataset_id)
            dataset_ref.delete()

            self._log_info(f"데이터셋 삭제: {dataset_id}")
            return True

        except Exception as e:
            self._log_error(f"데이터셋 삭제 실패: {str(e)}")
            return False

    # ===== Firebase Storage 관련 메서드 =====

    async def upload_file(
        self,
        file_content: bytes,
        destination_path: str,
        content_type: str = 'application/octet-stream'
    ) -> str:
        """
        파일을 Firebase Storage에 업로드

        Args:
            file_content: 파일 내용 (바이트)
            destination_path: 저장 경로 (예: datasets/uuid/file.csv)
            content_type: 파일 타입

        Returns:
            str: 업로드된 파일의 공개 URL
        """
        try:
            if not self.bucket:
                # Firebase가 없으면 로컬 저장
                return await self._save_file_locally(file_content, destination_path)

            # Firebase Storage에 업로드
            blob = self.bucket.blob(destination_path)
            blob.upload_from_string(file_content, content_type=content_type)

            # 공개 URL 생성 (7일간 유효)
            blob.make_public()
            url = blob.public_url

            self._log_info(f"파일 업로드 완료: {destination_path}")
            return url

        except Exception as e:
            self._log_error(f"파일 업로드 실패: {str(e)}")
            # 실패 시 로컬 저장으로 폴백
            return await self._save_file_locally(file_content, destination_path)

    async def download_file(self, file_path: str) -> bytes:
        """
        Firebase Storage에서 파일 다운로드

        Args:
            file_path: 파일 경로 (전체 URL 또는 상대 경로)

        Returns:
            bytes: 파일 내용
        """
        try:
            if not self.bucket:
                # Firebase가 없으면 로컬 읽기
                return await self._read_file_locally(file_path)

            # URL 파싱: 전체 URL이면 상대 경로 추출
            relative_path = file_path

            if file_path.startswith('https://') or file_path.startswith('http://'):
                # 전체 URL에서 상대 경로 추출
                from urllib.parse import urlparse, unquote

                parsed = urlparse(file_path)
                # Path 디코딩 및 앞쪽 슬래시 제거
                decoded_path = unquote(parsed.path).lstrip('/')

                # 버킷명이 경로에 포함되어 있을 수 있으므로 제거
                # 패턴 1: /버킷명/경로 → 경로만 추출
                # 패턴 2: /경로 → 경로 사용
                bucket_name = settings.FIREBASE_STORAGE_BUCKET
                if decoded_path.startswith(bucket_name + '/'):
                    relative_path = decoded_path[len(bucket_name) + 1:]
                elif decoded_path.startswith(bucket_name.replace('.appspot.com', '') + '/'):
                    # 버킷명에서 .appspot.com 제거한 형태
                    short_bucket = bucket_name.replace('.appspot.com', '').replace('.firebasestorage.app', '')
                    if decoded_path.startswith(short_bucket + '/'):
                        relative_path = decoded_path[len(short_bucket) + 1:]
                    else:
                        relative_path = decoded_path
                else:
                    relative_path = decoded_path

                self._log_info(f"URL 파싱: {file_path} → {relative_path}")

            blob = self.bucket.blob(relative_path)
            content = blob.download_as_bytes()

            self._log_info(f"파일 다운로드 완료: {relative_path}")
            return content

        except Exception as e:
            self._log_error(f"파일 다운로드 실패: {str(e)}")
            # 실패 시 로컬 읽기 시도
            return await self._read_file_locally(file_path)

    async def delete_file(self, file_path: str) -> bool:
        """
        Firebase Storage에서 파일 삭제

        Args:
            file_path: 파일 경로

        Returns:
            bool: 성공 여부
        """
        try:
            if not self.bucket:
                return await self._delete_file_locally(file_path)

            blob = self.bucket.blob(file_path)
            blob.delete()

            self._log_info(f"파일 삭제 완료: {file_path}")
            return True

        except Exception as e:
            self._log_error(f"파일 삭제 실패: {str(e)}")
            return False

    # ===== 로컬 파일 시스템 폴백 =====

    async def _save_file_locally(self, file_content: bytes, file_path: str) -> str:
        """로컬 파일 시스템에 저장"""
        import os
        from pathlib import Path

        # 로컬 저장 경로
        local_storage_path = Path("./local_storage")
        local_storage_path.mkdir(parents=True, exist_ok=True)

        full_path = local_storage_path / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)

        # 파일 저장
        with open(full_path, 'wb') as f:
            f.write(file_content)

        self._log_info(f"로컬 파일 저장: {full_path}")
        return f"/local_storage/{file_path}"

    async def _read_file_locally(self, file_path: str) -> bytes:
        """로컬 파일 시스템에서 읽기"""
        from pathlib import Path

        local_storage_path = Path("./local_storage")
        full_path = local_storage_path / file_path.lstrip("/local_storage/")

        if not full_path.exists():
            raise FileNotFoundError(f"파일을 찾을 수 없습니다: {file_path}")

        with open(full_path, 'rb') as f:
            content = f.read()

        return content

    async def _delete_file_locally(self, file_path: str) -> bool:
        """로컬 파일 시스템에서 삭제"""
        from pathlib import Path
        import os

        local_storage_path = Path("./local_storage")
        full_path = local_storage_path / file_path.lstrip("/local_storage/")

        if full_path.exists():
            os.remove(full_path)
            self._log_info(f"로컬 파일 삭제: {full_path}")
            return True

    # ===== AI Agent Recommendations 관련 메서드 =====

    async def save_agent_recommendation(self, recommendation: 'AgentRecommendation') -> str:
        """AI Agent 추천 저장"""
        try:
            if not self.db:
                raise ServiceException("Firebase가 초기화되지 않았습니다")

            rec_ref = self.db.collection('agent_recommendations').document(recommendation.recommendation_id)
            rec_ref.set(recommendation.model_dump())

            self._log_info(f"Agent 추천 저장: {recommendation.recommendation_id}")
            return recommendation.recommendation_id

        except Exception as e:
            self._log_error(f"Agent 추천 저장 실패: {str(e)}")
            raise ServiceException(f"Agent 추천 저장 중 오류 발생: {str(e)}")

    async def get_agent_recommendation(self, recommendation_id: str) -> Optional['AgentRecommendation']:
        """AI Agent 추천 조회"""
        try:
            if not self.db:
                return None

            from ..models.schemas import AgentRecommendation

            rec_ref = self.db.collection('agent_recommendations').document(recommendation_id)
            doc = rec_ref.get()

            if not doc.exists:
                return None

            return AgentRecommendation(**doc.to_dict())

        except Exception as e:
            self._log_error(f"Agent 추천 조회 실패: {str(e)}")
            return None

    async def get_latest_insight_recommendation(
        self,
        user_id: str,
        dataset_id: str,
        task_type: str
    ) -> Optional[List[Dict[str, Any]]]:
        """
        최근 Insight 추천 결과 조회

        Composite Index를 활용한 최적화된 쿼리를 사용합니다.
        Index 구성: user_id (ASC) + dataset_id (ASC) + selected_task_type (ASC) + created_at (DESC)

        Args:
            user_id: 사용자 ID
            dataset_id: 데이터셋 ID
            task_type: 태스크 타입 (예: "forecasting", "classification")

        Returns:
            insight_recommendations 리스트 또는 None
            - 각 insight는 category, description, metrics, confidence 포함

        Example:
            >>> insight_recs = await fb_service.get_latest_insight_recommendation(
            ...     user_id="user123",
            ...     dataset_id="dataset456",
            ...     task_type="forecasting"
            ... )
            >>> if insight_recs:
            ...     for ins in insight_recs:
            ...         print(f"{ins['category']}: {ins['description']}")
        """
        try:
            if not self.db:
                self._log_warning("Firebase가 초기화되지 않았습니다")
                return None

            self._log_info(f"최근 Insight 추천 조회: user_id={user_id[:8]}..., dataset_id={dataset_id[:8]}..., task_type={task_type}")

            # Composite Index를 활용한 최적화된 쿼리
            recommendations_ref = self.db.collection('agent_recommendations') \
                .where('user_id', '==', user_id) \
                .where('dataset_id', '==', dataset_id) \
                .where('selected_task_type', '==', task_type) \
                .order_by('created_at', direction=firestore.Query.DESCENDING) \
                .limit(1)

            docs = list(recommendations_ref.stream())

            if not docs:
                self._log_info("최근 Insight 추천 결과를 찾을 수 없습니다")
                return None

            # 첫 번째 문서 (가장 최근) 조회
            doc = docs[0]
            if not doc.exists:
                self._log_warning("문서가 존재하지 않습니다")
                return None

            rec_data = doc.to_dict()
            insight_recs = rec_data.get('insight_recommendations', [])

            if not insight_recs:
                self._log_info("insight_recommendations 필드가 비어있습니다")
                return None

            self._log_info(f"Insight 추천 결과 발견: {len(insight_recs)}개 인사이트")
            return insight_recs

        except Exception as e:
            self._log_error(f"Insight 추천 조회 실패: {str(e)}")
            return None

    async def get_latest_preprocessing_pipelines(
        self,
        user_id: str,
        dataset_id: str,
        task_type: str
    ) -> Optional[List[Dict[str, Any]]]:
        """
        최근 Preprocessing 파이프라인 추천 결과 조회

        Composite Index를 활용한 최적화된 쿼리를 사용합니다.
        Index 구성: user_id (ASC) + dataset_id (ASC) + selected_task_type (ASC) + created_at (DESC)

        Args:
            user_id: 사용자 ID
            dataset_id: 데이터셋 ID
            task_type: 태스크 타입 (예: "forecasting", "classification")

        Returns:
            preprocessing_pipelines 리스트 또는 None
            - 각 pipeline은 pipeline_id, pipeline_name, steps, confidence 포함

        Example:
            >>> pipelines = await fb_service.get_latest_preprocessing_pipelines(
            ...     user_id="user123",
            ...     dataset_id="dataset456",
            ...     task_type="forecasting"
            ... )
            >>> if pipelines:
            ...     for p in pipelines:
            ...         print(f"{p['pipeline_name']}: {p['confidence']}")
        """
        try:
            if not self.db:
                self._log_warning("Firebase가 초기화되지 않았습니다")
                return None

            self._log_info(f"최근 Preprocessing 추천 조회: user_id={user_id[:8]}..., dataset_id={dataset_id[:8]}..., task_type={task_type}")

            # Composite Index를 활용한 최적화된 쿼리
            recommendations_ref = self.db.collection('agent_recommendations') \
                .where('user_id', '==', user_id) \
                .where('dataset_id', '==', dataset_id) \
                .where('selected_task_type', '==', task_type) \
                .order_by('created_at', direction=firestore.Query.DESCENDING) \
                .limit(1)

            docs = list(recommendations_ref.stream())

            if not docs:
                self._log_info("최근 Preprocessing 추천 결과를 찾을 수 없습니다")
                return None

            # 첫 번째 문서 (가장 최근) 조회
            doc = docs[0]
            if not doc.exists:
                self._log_warning("문서가 존재하지 않습니다")
                return None

            rec_data = doc.to_dict()
            preprocessing_pipelines = rec_data.get('preprocessing_pipelines', [])

            if not preprocessing_pipelines:
                self._log_info("preprocessing_pipelines 필드가 비어있습니다")
                return None

            self._log_info(f"Preprocessing 추천 결과 발견: {len(preprocessing_pipelines)}개 파이프라인")
            return preprocessing_pipelines

        except Exception as e:
            self._log_error(f"Preprocessing 추천 조회 실패: {str(e)}")
            return None

    # ===== Fine-tuned Models 관련 메서드 =====

    async def save_finetuned_model(self, model: 'FineTunedModel') -> str:
        """Fine-tuned 모델 저장"""
        try:
            if not self.db:
                raise ServiceException("Firebase가 초기화되지 않았습니다")

            model_ref = self.db.collection('finetuned_models').document(model.finetuned_model_id)
            model_ref.set(model.model_dump())

            self._log_info(f"Fine-tuned 모델 저장: {model.finetuned_model_id}")
            return model.finetuned_model_id

        except Exception as e:
            self._log_error(f"Fine-tuned 모델 저장 실패: {str(e)}")
            raise ServiceException(f"Fine-tuned 모델 저장 중 오류 발생: {str(e)}")

    async def get_finetuned_model(self, model_id: str) -> Optional['FineTunedModel']:
        """Fine-tuned 모델 조회"""
        try:
            if not self.db:
                return None

            from ..models.schemas import FineTunedModel

            model_ref = self.db.collection('finetuned_models').document(model_id)
            doc = model_ref.get()

            if not doc.exists:
                return None

            return FineTunedModel(**doc.to_dict())

        except Exception as e:
            self._log_error(f"Fine-tuned 모델 조회 실패: {str(e)}")
            return None

    async def get_all_finetuned_models(self, user_id: Optional[str] = None) -> List['FineTunedModel']:
        """사용자의 모든 Fine-tuned 모델 조회

        Args:
            user_id: 사용자 ID (None이면 전체 조회)

        Returns:
            List[FineTunedModel]: 모델 목록
        """
        try:
            if not self.db:
                return []

            from ..models.schemas import FineTunedModel

            # 전체 모델 조회 (TODO: user_id 필터링 추가 필요)
            models_ref = self.db.collection('finetuned_models')

            # user_id가 제공된 경우 필터링
            if user_id:
                models_ref = models_ref.where('user_id', '==', user_id)

            # 생성일 기준 내림차순 정렬
            models_ref = models_ref.order_by('created_at', direction='DESCENDING')

            docs = models_ref.stream()

            models = []
            for doc in docs:
                try:
                    model = FineTunedModel(**doc.to_dict())
                    models.append(model)
                except Exception as e:
                    self._log_warning(f"모델 파싱 실패 (ID: {doc.id}): {str(e)}")
                    continue

            self._log_info(f"Fine-tuned 모델 목록 조회 완료: {len(models)}개")
            return models

        except Exception as e:
            self._log_error(f"Fine-tuned 모델 목록 조회 실패: {str(e)}")
            return []

    async def update_finetuned_model(self, model_id: str, updates: Dict[str, Any]) -> bool:
        """Fine-tuned 모델 업데이트"""
        try:
            if not self.db:
                raise ServiceException("Firebase가 초기화되지 않았습니다")

            model_ref = self.db.collection('finetuned_models').document(model_id)
            updates["updated_at"] = datetime.utcnow()
            model_ref.update(updates)

            self._log_info(f"Fine-tuned 모델 업데이트: {model_id}")
            return True

        except Exception as e:
            self._log_error(f"Fine-tuned 모델 업데이트 실패: {str(e)}")
            return False

    # ===== Training Jobs 관련 메서드 (Firestore 작업 관리) =====

    async def save_training_job(self, job: 'TrainingJob') -> str:
        """학습 작업 저장"""
        try:
            if not self.db:
                raise ServiceException("Firebase가 초기화되지 않았습니다")

            job_ref = self.db.collection('training_jobs').document(job.job_id)
            job_ref.set(job.model_dump())

            self._log_info(f"학습 작업 저장: {job.job_id}")
            return job.job_id

        except Exception as e:
            self._log_error(f"학습 작업 저장 실패: {str(e)}")
            raise ServiceException(f"학습 작업 저장 중 오류 발생: {str(e)}")

    async def get_training_job(self, job_id: str) -> Optional['TrainingJob']:
        """학습 작업 조회"""
        try:
            if not self.db:
                return None

            from ..models.schemas import TrainingJob

            job_ref = self.db.collection('training_jobs').document(job_id)
            doc = job_ref.get()

            if not doc.exists:
                return None

            return TrainingJob(**doc.to_dict())

        except Exception as e:
            self._log_error(f"학습 작업 조회 실패: {str(e)}")
            return None

    async def update_training_job(self, job_id: str, updates: Dict[str, Any]) -> bool:
        """학습 작업 업데이트"""
        try:
            if not self.db:
                raise ServiceException("Firebase가 초기화되지 않았습니다")

            job_ref = self.db.collection('training_jobs').document(job_id)
            updates["updated_at"] = datetime.utcnow()
            job_ref.update(updates)

            return True

        except Exception as e:
            self._log_error(f"학습 작업 업데이트 실패: {str(e)}")
            return False

        return False
