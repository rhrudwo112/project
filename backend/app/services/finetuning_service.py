"""
Fine-tuning Service
MOMENT 모델 Fine-tuning 서비스 (100 epochs 고정)
"""

from typing import Any, Dict, List, Optional
from datetime import datetime
from pathlib import Path
import uuid
import json
import asyncio

from .base_service import BaseService
from ..core.config import settings
from ..core.exceptions import ServiceException, DataNotFoundException
from ..models.dto import (
    FineTuningRequest,
    FineTuningResponse,
    FineTuningStatusResponse,
    TrainingStatus,
    TaskType,
    TrainingMetrics
)
from ..models.schemas import (
    FineTunedModel,
    FineTuningConfig,
    TrainingMetricsRecord,
    TrainingJob
)


class FineTuningServiceInterface(BaseService):
    """Fine-tuning Service 인터페이스"""

    async def start_finetuning(
        self,
        preprocessed_dataset_id: str,
        task_type: TaskType,
        config: FineTuningRequest,
        background_tasks: Any = None
    ) -> FineTuningResponse:
        """
        MOMENT Fine-tuning 시작 (100 epochs 고정)

        Args:
            preprocessed_dataset_id: 전처리된 데이터셋 ID
            task_type: 분석 과제 타입
            config: Fine-tuning 설정
            background_tasks: FastAPI BackgroundTasks 인스턴스

        Returns:
            FineTuningResponse: Fine-tuning 응답 (job_id, model_id 포함)
        """
        pass

    async def get_training_status(
        self,
        job_id: str
    ) -> FineTuningStatusResponse:
        """
        Fine-tuning 진행 상태 조회

        Args:
            job_id: 학습 작업 ID

        Returns:
            FineTuningStatusResponse: 학습 상태 응답
        """
        pass


class FineTuningService(FineTuningServiceInterface):
    """Fine-tuning Service 구현"""

    def __init__(
        self,
        moment_service: Optional['MOMENTService'] = None,
        firebase_service: Optional['FirebaseService'] = None,
        rag_service: Optional['RAGService'] = None,
        preprocessing_service: Optional['PreprocessingService'] = None
    ):
        super().__init__()
        # 의존성 주입: 주입받은 인스턴스 사용 (싱글톤 패턴)
        self.moment_service = moment_service
        self.firebase_service = firebase_service
        self.rag_service = rag_service
        self.preprocessing_service = preprocessing_service
        self.model_storage_path = Path("./finetuned_models")

    async def initialize(self) -> None:
        """서비스 초기화"""
        try:
            self._log_info("🚀 Fine-tuning Service 초기화 시작")

            # 주입받지 못한 의존성만 생성 (Fallback)
            if self.moment_service is None:
                from .moment_service import MOMENTService
                self.moment_service = MOMENTService()
                self._log_warning("⚠️ MOMENTService가 주입되지 않아 새 인스턴스 생성")

            if self.firebase_service is None:
                from .database_service import FirebaseService
                self.firebase_service = FirebaseService()
                self._log_warning("⚠️ FirebaseService가 주입되지 않아 새 인스턴스 생성")

            if self.rag_service is None:
                from .rag_service import RAGService
                self.rag_service = RAGService()
                self._log_warning("⚠️ RAGService가 주입되지 않아 새 인스턴스 생성")

            if self.preprocessing_service is None:
                from .preprocessing_service import PreprocessingService
                self.preprocessing_service = PreprocessingService()
                self._log_warning("⚠️ PreprocessingService가 주입되지 않아 새 인스턴스 생성")

            # 주입받지 못한 서비스만 초기화
            if not self.moment_service.is_initialized:
                await self.moment_service.initialize()

            if not self.firebase_service.is_initialized:
                await self.firebase_service.initialize()

            if not self.rag_service.is_initialized:
                await self.rag_service.initialize()

            if not self.preprocessing_service.is_initialized:
                await self.preprocessing_service.initialize()

            # 모델 저장 디렉토리 생성
            self.model_storage_path.mkdir(parents=True, exist_ok=True)

            self._initialized = True
            self._log_info("✅ Fine-tuning Service 초기화 완료")

        except Exception as e:
            self._log_error(f"Fine-tuning Service 초기화 실패: {str(e)}")
            raise ServiceException(f"Fine-tuning Service 초기화 실패: {str(e)}")

    async def health_check(self) -> Dict[str, Any]:
        """헬스 체크"""
        try:
            is_healthy = (
                self._initialized and
                self.moment_service is not None and
                self.firebase_service is not None and
                self.rag_service is not None and
                self.model_storage_path.exists()
            )

            return {
                "status": "healthy" if is_healthy else "unhealthy",
                "service": "FineTuningService",
                "initialized": self._initialized,
                "model_storage": str(self.model_storage_path),
                "dependencies": {
                    "moment_service": self.moment_service is not None,
                    "firebase_service": self.firebase_service is not None,
                    "rag_service": self.rag_service is not None
                }
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "service": "FineTuningService",
                "error": str(e)
            }

    async def shutdown(self) -> None:
        """서비스 종료"""
        try:
            self._log_info("🛑 Fine-tuning Service 종료 중...")

            self.moment_service = None
            self.firebase_service = None
            self.rag_service = None
            self.preprocessing_service = None

            self._initialized = False
            self._log_info("✅ Fine-tuning Service 종료 완료")

        except Exception as e:
            self._log_error(f"Fine-tuning Service 종료 실패: {str(e)}")

    async def start_finetuning(
        self,
        preprocessed_dataset_id: str,
        task_type: TaskType,
        config: FineTuningRequest,
        background_tasks: Any = None
    ) -> FineTuningResponse:
        """
        MOMENT Fine-tuning 시작 (100 epochs 고정)

        Args:
            preprocessed_dataset_id: 전처리된 데이터셋 ID
            task_type: 분석 과제 타입
            config: Fine-tuning 설정
            background_tasks: FastAPI BackgroundTasks 인스턴스

        Returns:
            FineTuningResponse: Fine-tuning 응답 (job_id, model_id 포함)
        """
        try:
            self._log_info(f"🎯 Fine-tuning 시작 - task: {task_type}, dataset: {preprocessed_dataset_id}")

            # 1. 전처리 데이터셋 조회하여 원본 dataset_id 추출
            preprocessed_ds = await self.firebase_service.get_preprocessed_dataset(preprocessed_dataset_id)

            if not preprocessed_ds:
                raise DataNotFoundException(
                    message=f"전처리 데이터셋을 찾을 수 없습니다: {preprocessed_dataset_id}"
                )

            # ✅ 원본 데이터셋 ID 추출
            original_dataset_id = preprocessed_ds.dataset_id
            self._log_info(f"  ├─ 원본 데이터셋 ID: {original_dataset_id}")

            # 2. job_id, finetuned_model_id 생성
            job_id = str(uuid.uuid4())
            finetuned_model_id = str(uuid.uuid4())

            # 3. FineTuningConfig 생성 (v2.0.5: epochs 변경 가능하도록 수정)
            ft_config = FineTuningConfig(
                base_model="MOMENT-1-base",
                task_type=task_type.value,
                epochs=config.epochs or 10,
                batch_size=config.batch_size or 32,
                learning_rate=config.learning_rate or 1e-4,
                validation_split=config.train_ratio or 0.8,
                optimizer="AdamW",
                scheduler=None
            )

            # 4. FineTunedModel 초기 상태로 Firestore 저장
            finetuned_model = FineTunedModel(
                finetuned_model_id=finetuned_model_id,  # model_id → finetuned_model_id
                user_id="system",  # 실제로는 요청자 ID 사용
                dataset_id=original_dataset_id,  # ✅ 원본 데이터셋 ID 사용
                preprocessed_dataset_id=preprocessed_dataset_id,
                embedding_id=None,
                config=ft_config,
                status=TrainingStatus.PENDING.value,
                current_epoch=0,
                total_epochs=config.epochs or 10,
                progress=0.0,
                metrics_history=[],
                best_val_loss=None,
                best_epoch=None,
                model_storage_path=None,
                checkpoint_paths=[],
                final_metrics=None,
                training_started_at=None,
                training_completed_at=None,
                estimated_time_remaining=None,
                error_message=None,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )

            await self.firebase_service.save_finetuned_model(finetuned_model)

            # 4. TrainingJob Firestore 저장
            training_job = TrainingJob(
                job_id=job_id,
                finetuned_model_id=finetuned_model_id,  # ✅ 필드명도 finetuned_model_id로 변경
                user_id="system",
                job_type="finetuning",
                status=TrainingStatus.PENDING.value,
                progress=0.0,
                current_step=None,
                result=None,
                error=None,
                created_at=datetime.utcnow(),
                started_at=None,
                completed_at=None,
                updated_at=datetime.utcnow(),
                ttl=7200
            )

            await self.firebase_service.save_training_job(training_job)

            # 5. config_dict 생성 (Task별 파라미터 포함)
            config_dict = {
                # 공통 학습 파라미터
                "epochs": config.epochs or settings.FINETUNING_EPOCHS,
                "batch_size": config.batch_size or settings.FINETUNING_BATCH_SIZE,  # GPU 최적화된 배치 사이즈
                "learning_rate": config.learning_rate or settings.FINETUNING_LEARNING_RATE,
                "train_ratio": config.train_ratio or 0.8,

                # Task별 파라미터
                "context_length": config.context_length or 512,
                "forecast_horizon": config.forecast_horizon or 192,
                "num_classes": config.num_classes,
                "label_column": config.label_column,
                "mask_ratio": config.mask_ratio or 0.0,

                # 공통 옵션
                "target_column": config.target_column,
                "target_columns": config.target_columns,

                # 메모리 최적화 옵션
                "freeze_encoder": settings.FINETUNING_FREEZE_ENCODER,
                "freeze_embedder": settings.FINETUNING_FREEZE_EMBEDDER,
                "gradient_checkpointing": settings.FINETUNING_GRADIENT_CHECKPOINTING,
            }

            # 6. BackgroundTasks에 학습 작업 추가
            if background_tasks is not None:
                background_tasks.add_task(
                    self.execute_finetuning,
                    job_id=job_id,
                    finetuned_model_id=finetuned_model_id,  # model_id → finetuned_model_id
                    dataset_id=preprocessed_dataset_id,
                    task_type=task_type,
                    config_dict=config_dict
                )
                self._log_info(f"✅ BackgroundTasks에 학습 작업 추가 완료")
            else:
                self._log_warning(f"⚠️ BackgroundTasks가 제공되지 않았습니다. 수동으로 execute_finetuning을 호출하세요.")

            # 7. FineTuningResponse 생성
            response = FineTuningResponse(
                model_id=finetuned_model_id,  # model_id → finetuned_model_id
                job_id=job_id,
                status=TrainingStatus.PENDING,
                created_at=datetime.utcnow()
            )

            self._log_info(f"✅ Fine-tuning 작업 생성 완료 - job_id: {job_id}, model_id: {finetuned_model_id}")

            return response

        except Exception as e:
            self._log_error(f"Fine-tuning 시작 실패: {str(e)}")
            raise ServiceException(f"Fine-tuning 시작 실패: {str(e)}")

    async def execute_finetuning(
        self,
        job_id: str,
        finetuned_model_id: str,  # model_id → finetuned_model_id
        dataset_id: str,
        task_type: TaskType,
        config_dict: Dict[str, Any]
    ):
        """
        Fine-tuning 백그라운드 실행 (FastAPI BackgroundTasks에서 호출)

        Args:
            job_id: 작업 ID
            finetuned_model_id: Fine-tuned 모델 ID
            dataset_id: 전처리된 데이터셋 ID
            task_type: 분석 과제 타입
            config_dict: Fine-tuning 설정 (dict)
        """
        try:
            self._log_info(f"🔄 Fine-tuning 백그라운드 실행 시작 - job_id: {job_id}")

            # 1. Firestore 상태 업데이트: training
            await self.firebase_service.update_training_job(job_id, {
                "status": TrainingStatus.TRAINING.value,
                "started_at": datetime.utcnow(),
                "current_step": "전처리 데이터 다운로드 중"
            })

            await self.firebase_service.update_finetuned_model(finetuned_model_id, {
                "status": TrainingStatus.TRAINING.value,
                "training_started_at": datetime.utcnow()
            })

            # 2. 전처리된 데이터 다운로드 (Firebase Storage → 로컬)
            from ..utils.data_loader import download_preprocessed_data, create_moment_dataloaders

            self._log_info(f"  ├─ 전처리 데이터 다운로드 시작: {dataset_id}")
            data_path = await download_preprocessed_data(
                self.firebase_service,
                dataset_id,
                local_dir=str(self.model_storage_path / "temp_data")
            )
            self._log_info(f"  ├─ 데이터 다운로드 완료: {data_path}")

            # 3. Firestore 상태 업데이트
            await self.firebase_service.update_training_job(job_id, {
                "current_step": "MOMENT Dataset 생성 중"
            })

            # 4. MOMENT DataLoader 생성
            self._log_info(f"  ├─ MOMENT DataLoader 생성 시작")
            train_loader, val_loader = await create_moment_dataloaders(
                data_path=data_path,
                task_type=task_type,
                config=config_dict,
                batch_size=config_dict.get('batch_size', 32),
                num_workers=0  # Docker 환경에서는 0
            )
            self._log_info(f"  ├─ DataLoader 생성 완료 (Train: {len(train_loader)}, Val: {len(val_loader)})")

            # 5. Firestore 상태 업데이트
            await self.firebase_service.update_training_job(job_id, {
                "current_step": f"MOMENT Fine-tuning 시작 ({task_type.value})"
            })

            # 6. Task별 Fine-tuning 실행
            epochs = config_dict.get('epochs', 10)  # 기본값 10 epochs
            learning_rate = config_dict.get('learning_rate', 1e-4)

            # 진행률 콜백 함수 정의
            async def progress_callback(epoch: int, metrics: Dict[str, Any]):
                await self._update_training_progress_callback(
                    job_id, finetuned_model_id, epoch, metrics, config_dict
                )

            if task_type == TaskType.FORECASTING:
                self._log_info(f"  ├─ Forecasting Fine-tuning 시작")
                results = await self.moment_service.finetune_forecasting(
                    train_loader=train_loader,
                    val_loader=val_loader,
                    forecast_horizon=config_dict.get('forecast_horizon', 192),
                    epochs=epochs,
                    learning_rate=learning_rate,
                    progress_callback=progress_callback
                )

            elif task_type == TaskType.CLASSIFICATION:
                self._log_info(f"  ├─ Classification Fine-tuning 시작")
                num_classes = config_dict.get('num_classes')
                if num_classes is None:
                    raise ValueError("Classification task에는 num_classes가 필요합니다")

                results = await self.moment_service.finetune_classification(
                    train_loader=train_loader,
                    val_loader=val_loader,
                    num_classes=num_classes,
                    epochs=epochs,
                    learning_rate=learning_rate,
                    progress_callback=progress_callback
                )

            elif task_type == TaskType.ANOMALY_DETECTION:
                self._log_info(f"  ├─ Anomaly Detection Fine-tuning 시작")
                results = await self.moment_service.finetune_anomaly_detection(
                    train_loader=train_loader,
                    val_loader=val_loader,
                    epochs=epochs,
                    learning_rate=learning_rate,
                    progress_callback=progress_callback
                )

            else:
                raise ValueError(f"지원하지 않는 Task 타입: {task_type}")

            self._log_info(f"  ├─ Fine-tuning 완료 (Best Epoch: {results.get('best_epoch', 'N/A')})")

            # 7. Firestore 상태 업데이트
            await self.firebase_service.update_training_job(job_id, {
                "current_step": "모델 저장 중"
            })

            # 8. PyTorch 모델 저장 (로컬)
            if results.get('model') is not None:
                model_path = await self._save_pytorch_model(
                    results['model'],
                    finetuned_model_id,
                    task_type,
                    results
                )
                self._log_info(f"  ├─ PyTorch 모델 저장 완료: {model_path}")
            else:
                # Dummy 모드인 경우
                model_path = await self._save_model_locally(finetuned_model_id, config_dict)
                self._log_info(f"  ├─ Dummy 모델 메타데이터 저장 완료: {model_path}")

            # 9. ChromaDB 메타데이터 인덱싱
            await self.firebase_service.update_training_job(job_id, {
                "current_step": "ChromaDB 인덱싱 중"
            })

            await self._index_model_to_chromadb(
                finetuned_model_id=finetuned_model_id,
                task_type=task_type,
                results=results,
                config=config_dict
            )
            self._log_info(f"  ├─ ChromaDB 메타데이터 인덱싱 완료")

            # 10. Firestore 완료 상태 업데이트
            final_train_loss = results.get('train_losses', [1.0])[-1]
            final_val_loss = results.get('val_losses', [1.0])[-1]

            await self._mark_training_completed(
                job_id, finetuned_model_id, model_path,
                final_train_loss, final_val_loss
            )

            self._log_info(f"✅ Fine-tuning 백그라운드 실행 완료 - job_id: {job_id}")

        except Exception as e:
            self._log_error(f"❌ Fine-tuning 백그라운드 실행 실패: {str(e)}")
            import traceback
            traceback.print_exc()
            await self._mark_training_failed(job_id, finetuned_model_id, str(e))

    async def get_training_status(
        self,
        job_id: str
    ) -> FineTuningStatusResponse:
        """
        Fine-tuning 진행 상태 조회

        Args:
            job_id: 학습 작업 ID

        Returns:
            FineTuningStatusResponse: 학습 상태 응답
        """
        try:
            self._log_info(f"🔍 학습 상태 조회 - job_id: {job_id}")

            # 1. Firestore에서 TrainingJob 조회
            training_job = await self.firebase_service.get_training_job(job_id)

            if not training_job:
                raise ServiceException(f"학습 작업을 찾을 수 없습니다: {job_id}")

            # 2. FineTunedModel 조회 (메트릭 히스토리)
            finetuned_model_id = training_job.finetuned_model_id  # ✅ model_id → finetuned_model_id
            finetuned_model = await self.firebase_service.get_finetuned_model(finetuned_model_id)

            if not finetuned_model:
                raise ServiceException(f"모델을 찾을 수 없습니다: {finetuned_model_id}")

            # 3. FineTuningStatusResponse 생성
            response = FineTuningStatusResponse(
                job_id=job_id,
                model_id=finetuned_model_id,
                status=TrainingStatus(finetuned_model.status),
                current_epoch=finetuned_model.current_epoch,
                total_epochs=finetuned_model.total_epochs,
                progress=finetuned_model.progress,
                metrics=[
                    TrainingMetrics(
                        epoch=m.epoch,
                        train_loss=m.train_loss,
                        val_loss=m.val_loss,
                        learning_rate=m.learning_rate,
                        timestamp=m.timestamp
                    )
                    for m in finetuned_model.metrics_history
                ],
                estimated_time_remaining=finetuned_model.estimated_time_remaining,
                error=finetuned_model.error_message
            )

            return response

        except Exception as e:
            self._log_error(f"학습 상태 조회 실패: {str(e)}")
            raise ServiceException(f"학습 상태 조회 실패: {str(e)}")

    # ===== 내부 헬퍼 메서드 =====

    async def _train_one_epoch_mock(
        self,
        epoch: int,
        total_epochs: int
    ) -> tuple[float, float]:
        """
        1 epoch 학습 (Mock 구현)

        Returns:
            tuple: (train_loss, val_loss)
        """
        # Mock 학습: epoch이 증가할수록 loss 감소
        train_loss = 1.0 - (epoch / total_epochs) * 0.7 + 0.1  # 1.0 → 0.4
        val_loss = train_loss + 0.05  # validation loss는 약간 더 높음

        # 약간의 지연 시뮬레이션
        await asyncio.sleep(0.1)

        return train_loss, val_loss

    async def _update_training_progress(
        self,
        job_id: str,
        finetuned_model_id: str,
        epoch: int,
        train_loss: float,
        val_loss: float,
        config: Dict[str, Any]
    ):
        """
        Firestore 진행률 업데이트 (10 epoch마다)

        Args:
            job_id: 작업 ID
            finetuned_model_id: Fine-tuned 모델 ID
            epoch: 현재 epoch
            train_loss: 학습 손실
            val_loss: 검증 손실
            config: 설정
        """
        try:
            # TrainingJob 업데이트
            await self.firebase_service.update_training_job(job_id, {
                "status": TrainingStatus.TRAINING.value,
                "progress": epoch / 100.0,
                "current_step": f"Epoch {epoch}/100"
            })

            # FineTunedModel 메트릭 히스토리 추가
            metric_record = TrainingMetricsRecord(
                epoch=epoch,
                train_loss=train_loss,
                val_loss=val_loss,
                learning_rate=config.get("learning_rate", 1e-4),
                timestamp=datetime.utcnow()
            )

            # Firestore ArrayUnion은 dict로 변환 필요
            await self.firebase_service.update_finetuned_model(finetuned_model_id, {
                "current_epoch": epoch,
                "progress": epoch / 100.0,
                "best_val_loss": val_loss if epoch == 10 else None,  # 첫 업데이트
                "best_epoch": epoch if epoch == 10 else None
            })

        except Exception as e:
            self._log_warning(f"진행률 업데이트 실패: {str(e)}")

    async def _save_model_locally(
        self,
        finetuned_model_id: str,
        config: Dict[str, Any]
    ) -> str:
        """
        로컬 모델 저장

        Args:
            finetuned_model_id: Fine-tuned 모델 ID
            config: 설정

        Returns:
            str: 모델 저장 경로
        """
        try:
            # 디렉토리 생성
            model_dir = self.model_storage_path / finetuned_model_id
            model_dir.mkdir(parents=True, exist_ok=True)

            # 모델 경로 (실제로는 torch.save 사용)
            model_path = model_dir / "model.pth"
            # torch.save(model.state_dict(), model_path)

            # 설정 저장
            config_path = model_dir / "config.json"
            with open(config_path, 'w') as f:
                json.dump(config, f, indent=2, default=str)

            # 메타데이터 저장
            metadata_path = model_dir / "metadata.json"
            metadata = {
                "model_id": finetuned_model_id,
                "created_at": datetime.utcnow().isoformat(),
                "epochs": 100,
                "task_type": config.get("task_type", "unknown")
            }
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)

            return str(model_path)

        except Exception as e:
            self._log_error(f"모델 로컬 저장 실패: {str(e)}")
            raise ServiceException(f"모델 로컬 저장 실패: {str(e)}")

    async def _mark_training_completed(
        self,
        job_id: str,
        finetuned_model_id: str,
        model_path: str,
        final_train_loss: float,
        final_val_loss: float
    ):
        """
        학습 완료 상태 업데이트

        Args:
            job_id: 작업 ID
            finetuned_model_id: Fine-tuned 모델 ID
            model_path: 모델 저장 경로
            final_train_loss: 최종 학습 손실
            final_val_loss: 최종 검증 손실
        """
        try:
            # TrainingJob 완료
            await self.firebase_service.update_training_job(job_id, {
                "status": TrainingStatus.COMPLETED.value,
                "progress": 1.0,
                "completed_at": datetime.utcnow(),
                "result": {
                    "model_id": finetuned_model_id,
                    "model_path": model_path,
                    "final_train_loss": final_train_loss,
                    "final_val_loss": final_val_loss
                }
            })

            # FineTunedModel 완료
            await self.firebase_service.update_finetuned_model(finetuned_model_id, {
                "status": TrainingStatus.COMPLETED.value,
                "progress": 1.0,
                "model_storage_path": model_path,
                "final_metrics": {
                    "train_loss": final_train_loss,
                    "val_loss": final_val_loss
                },
                "training_completed_at": datetime.utcnow()
            })

            self._log_info(f"학습 완료 상태 업데이트 완료 - job_id: {job_id}")

        except Exception as e:
            self._log_error(f"완료 상태 업데이트 실패: {str(e)}")

    async def _mark_training_failed(
        self,
        job_id: str,
        finetuned_model_id: str,
        error_message: str
    ):
        """
        학습 실패 상태 업데이트

        Args:
            job_id: 작업 ID
            finetuned_model_id: Fine-tuned 모델 ID
            error_message: 에러 메시지
        """
        try:
            # TrainingJob 실패
            await self.firebase_service.update_training_job(job_id, {
                "status": TrainingStatus.FAILED.value,
                "error": error_message,
                "completed_at": datetime.utcnow()
            })

            # FineTunedModel 실패
            await self.firebase_service.update_finetuned_model(finetuned_model_id, {
                "status": TrainingStatus.FAILED.value,
                "error_message": error_message
            })

            self._log_error(f"학습 실패 상태 업데이트 완료 - job_id: {job_id}")

        except Exception as e:
            self._log_error(f"실패 상태 업데이트 실패: {str(e)}")

    # ===== 신규 헬퍼 메서드 (Phase 3) =====

    async def _save_pytorch_model(
        self,
        model: Any,
        finetuned_model_id: str,
        task_type: TaskType,
        results: Dict[str, Any]
    ) -> str:
        """
        PyTorch 모델 저장 (torch.save 사용)

        Args:
            model: MOMENT 모델
            finetuned_model_id: Fine-tuned 모델 ID
            task_type: Task 타입
            results: Fine-tuning 결과

        Returns:
            str: 모델 저장 경로
        """
        try:
            import torch

            # 디렉토리 생성
            model_dir = self.model_storage_path / finetuned_model_id
            model_dir.mkdir(parents=True, exist_ok=True)

            # 1. 모델 가중치 저장
            model_path = model_dir / "model.pth"
            torch.save(model.state_dict(), model_path)
            self._log_info(f"    ├─ 모델 가중치 저장: {model_path}")

            # 2. 설정 저장
            config_path = model_dir / "config.json"
            config = {
                "model_id": finetuned_model_id,
                "task_type": task_type.value,
                "created_at": datetime.utcnow().isoformat(),
                "best_epoch": results.get('best_epoch'),
                "train_losses": results.get('train_losses', []),
                "val_losses": results.get('val_losses', []),
                "best_val_loss": results.get('best_val_loss'),
                "best_val_acc": results.get('best_val_acc')  # Classification용
            }
            with open(config_path, 'w') as f:
                json.dump(config, f, indent=2, default=str)
            self._log_info(f"    ├─ 설정 저장: {config_path}")

            # 3. 메타데이터 저장
            metadata_path = model_dir / "metadata.json"
            metadata = {
                "model_id": finetuned_model_id,
                "task_type": task_type.value,
                "model_type": "MOMENT-1-base",
                "created_at": datetime.utcnow().isoformat(),
                "metrics": {
                    "best_epoch": results.get('best_epoch'),
                    "final_train_loss": results.get('train_losses', [])[-1] if results.get('train_losses') else None,
                    "final_val_loss": results.get('val_losses', [])[-1] if results.get('val_losses') else None
                }
            }
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            self._log_info(f"    ├─ 메타데이터 저장: {metadata_path}")

            return str(model_path)

        except Exception as e:
            self._log_error(f"PyTorch 모델 저장 실패: {str(e)}")
            raise ServiceException(f"PyTorch 모델 저장 실패: {str(e)}")

    async def _index_model_to_chromadb(
        self,
        finetuned_model_id: str,
        task_type: TaskType,
        results: Dict[str, Any],
        config: Dict[str, Any]
    ):
        """
        ChromaDB에 모델 메타데이터 인덱싱

        Args:
            finetuned_model_id: Fine-tuned 모델 ID
            task_type: Task 타입
            results: Fine-tuning 결과
            config: Fine-tuning 설정
        """
        try:
            # 메타데이터 구성
            metadata = {
                "model_id": finetuned_model_id,
                "task_type": task_type.value,
                "epochs": config.get('epochs', 10),
                "learning_rate": config.get('learning_rate', 1e-4),
                "batch_size": config.get('batch_size', 32),
                "best_epoch": results.get('best_epoch', 0),
                "final_train_loss": results.get('train_losses', [1.0])[-1] if results.get('train_losses') else 1.0,
                "final_val_loss": results.get('val_losses', [1.0])[-1] if results.get('val_losses') else 1.0,
                "created_at": datetime.utcnow().isoformat()
            }

            # Task별 추가 메타데이터
            if task_type == TaskType.FORECASTING:
                metadata['forecast_horizon'] = config.get('forecast_horizon', 192)
            elif task_type == TaskType.CLASSIFICATION:
                metadata['num_classes'] = config.get('num_classes')
                metadata['best_val_acc'] = results.get('best_val_acc', 0.0)

            # 텍스트 설명 생성 (임베딩용)
            description = f"""
            Fine-tuned MOMENT model for {task_type.value}.
            Model ID: {model_id}
            Best Epoch: {metadata['best_epoch']}
            Final Train Loss: {metadata['final_train_loss']:.4f}
            Final Val Loss: {metadata['final_val_loss']:.4f}
            """

            # ChromaDB 컬렉션에 추가
            collection_name = "finetuned_models"

            # RAG Service 사용하여 인덱싱
            if self.rag_service and self.rag_service.is_initialized:
                # 텍스트 임베딩 생성 후 저장
                await self.rag_service.index_document(
                    collection_name=collection_name,
                    document_id=finetuned_model_id,
                    text=description.strip(),
                    metadata=metadata
                )
                self._log_info(f"    ├─ ChromaDB 인덱싱 완료: {collection_name}/{finetuned_model_id}")
            else:
                self._log_warning(f"    ├─ RAG Service가 초기화되지 않아 ChromaDB 인덱싱 건너뜀")

        except Exception as e:
            # 인덱싱 실패는 치명적이지 않으므로 경고만 출력
            self._log_warning(f"ChromaDB 인덱싱 실패 (계속 진행): {str(e)}")

    async def _update_training_progress_callback(
        self,
        job_id: str,
        finetuned_model_id: str,
        epoch: int,
        metrics: Dict[str, Any],
        config: Dict[str, Any]
    ):
        """
        Fine-tuning 진행률 콜백 함수 (실시간 Firestore 업데이트)

        Args:
            job_id: 작업 ID
            finetuned_model_id: Fine-tuned 모델 ID
            epoch: 현재 epoch
            metrics: 메트릭 (train_loss, val_loss, etc.)
            config: 설정
        """
        try:
            total_epochs = config.get('epochs', 10)
            progress = epoch / total_epochs

            # TrainingJob 업데이트
            await self.firebase_service.update_training_job(job_id, {
                "status": TrainingStatus.TRAINING.value,
                "progress": progress,
                "current_step": f"Epoch {epoch}/{total_epochs}"
            })

            # FineTunedModel 업데이트
            update_data = {
                "current_epoch": epoch,
                "progress": progress,
                "updated_at": datetime.utcnow()
            }

            # Best 모델 추적
            if 'val_loss' in metrics:
                update_data['best_val_loss'] = metrics['val_loss']
                update_data['best_epoch'] = epoch

            if 'val_acc' in metrics:
                update_data['best_val_acc'] = metrics['val_acc']

            await self.firebase_service.update_finetuned_model(finetuned_model_id, update_data)

            # 매 epoch 로그 출력 (실시간 모니터링용)
            self._log_info(
                f"Epoch {epoch}/{total_epochs} - "
                f"Train Loss: {metrics.get('train_loss', 0):.4f}, "
                f"Val Loss: {metrics.get('val_loss', 0):.4f}, "
                f"Progress: {progress*100:.1f}%"
            )

        except Exception as e:
            # 콜백 실패는 치명적이지 않으므로 경고만 출력
            self._log_warning(f"진행률 업데이트 실패 (계속 진행): {str(e)}")
