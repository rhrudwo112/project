"""
MOMENT 모델 서비스 인터페이스 및 구현
MOMENT Foundation Model을 사용한 시계열 예측, 분류, 이상치 탐지 등을 처리합니다.
"""

from abc import abstractmethod
from typing import Any, Dict, Optional, Callable
import pandas as pd
import numpy as np
import torch
from torch.utils.data import DataLoader
from torch.optim.lr_scheduler import OneCycleLR
import asyncio

from .base_service import BaseService
from ..core.config import settings
from ..core.exceptions import MOMENTServiceException
from ..models.dto import TaskType


class MOMENTServiceInterface(BaseService):
    """MOMENT 모델 서비스 인터페이스"""

    @abstractmethod
    async def forecast(
        self,
        data: pd.DataFrame,
        horizon: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        시계열 예측

        Args:
            data: 시계열 데이터
            horizon: 예측 기간
            **kwargs: 추가 파라미터

        Returns:
            Dict: 예측 결과
        """
        pass

    @abstractmethod
    async def classify(
        self,
        data: pd.DataFrame,
        num_classes: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        시계열 분류

        Args:
            data: 시계열 데이터
            num_classes: 클래스 개수
            **kwargs: 추가 파라미터

        Returns:
            Dict: 분류 결과
        """
        pass

    @abstractmethod
    async def detect_anomalies(
        self,
        data: pd.DataFrame,
        sensitivity: float = 0.5,
        **kwargs
    ) -> Dict[str, Any]:
        """
        이상치 탐지

        Args:
            data: 시계열 데이터
            sensitivity: 탐지 민감도 (0.1-0.9)
            **kwargs: 추가 파라미터

        Returns:
            Dict: 이상치 탐지 결과
        """
        pass

    @abstractmethod
    async def generate_embeddings(
        self,
        data: pd.DataFrame,
        **kwargs
    ) -> np.ndarray:
        """
        임베딩 생성

        Args:
            data: 시계열 데이터
            **kwargs: 추가 파라미터

        Returns:
            np.ndarray: 임베딩 벡터
        """
        pass


class MOMENTService(MOMENTServiceInterface):
    """MOMENT 모델 서비스 구현"""

    def __init__(self):
        super().__init__()
        self.model = None
        self.device = None

    async def initialize(self) -> None:
        """MOMENT 모델 로드 및 초기화"""
        try:
            # 디바이스 설정
            self.device = torch.device(
                settings.MOMENT_DEVICE
                if settings.MOMENT_DEVICE == "cuda" and torch.cuda.is_available()
                else "cpu"
            )

            self._log_info(f"디바이스 설정: {self.device}")

            # MOMENT 모델 로드 시도
            try:
                # momentfm 라이브러리 직접 사용
                from momentfm import MOMENTPipeline

                self._log_info(f"MOMENT 모델 로딩 시작: {settings.MOMENT_MODEL_PATH}")

                # MOMENT Pipeline 로드 (reconstruction task)
                self.model = MOMENTPipeline.from_pretrained(
                    settings.MOMENT_MODEL_PATH,
                    model_kwargs={'task_name': 'reconstruction'}
                )

                # 모델 초기화
                self.model.init()

                # 디바이스로 이동 및 평가 모드 설정
                self.model.to(self.device)

                self._log_info("✅ MOMENT 모델 로드 완료 (MOMENTPipeline)")

            except ImportError:
                # momentfm 라이브러리가 없는 경우
                self._log_warning("momentfm 라이브러리가 설치되지 않았습니다. 더미 모드로 전환합니다.")
                self.model = "MOMENT_DUMMY_MODE"
                self._log_info("더미 모드로 실행됩니다. 실제 예측 대신 통계 기반 예측을 사용합니다.")

            except Exception as model_error:
                # MOMENT 모델 로드 실패 시 폴백 모드
                self._log_warning(
                    f"MOMENT 모델 로드 실패, 더미 모드로 전환: {str(model_error)}"
                )
                self.model = "MOMENT_DUMMY_MODE"
                self._log_info(
                    "더미 모드로 실행됩니다. 실제 예측 대신 통계 기반 예측을 사용합니다."
                )

            self._initialized = True
            self._log_info("MOMENT 서비스가 초기화되었습니다")

        except Exception as e:
            self._log_error(f"MOMENT 서비스 초기화 실패: {str(e)}")
            raise MOMENTServiceException(
                message="MOMENT 서비스 초기화에 실패했습니다",
                details={"error": str(e)}
            )

    async def health_check(self) -> Dict[str, Any]:
        """헬스 체크"""
        try:
            if not self.model:
                return {
                    "status": "unhealthy",
                    "details": "모델이 로드되지 않았습니다"
                }

            return {
                "status": "healthy",
                "details": {
                    "model": settings.MOMENT_MODEL_PATH,
                    "device": str(self.device),
                    "cuda_available": torch.cuda.is_available()
                }
            }

        except Exception as e:
            self._log_error(f"헬스 체크 실패: {str(e)}")
            return {
                "status": "unhealthy",
                "details": {"error": str(e)}
            }

    async def shutdown(self) -> None:
        """서비스 종료"""
        if self.model:
            # GPU 메모리 해제
            if self.device and self.device.type == "cuda":
                torch.cuda.empty_cache()

        self.model = None
        self.device = None
        self._initialized = False
        self._log_info("MOMENT 서비스가 종료되었습니다")

    async def forecast(
        self,
        data: pd.DataFrame,
        horizon: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        시계열 예측 수행

        MOMENT 모델을 사용하여 미래 값을 예측합니다.
        """
        try:
            confidence_level = kwargs.get("confidence_level", 0.95)

            # 데이터 전처리
            processed_data = self._preprocess_data(data)

            # MOMENT 모델 추론
            if isinstance(self.model, str):
                # 더미 모드: 통계 기반 예측
                predictions = self._generate_dummy_forecast(data, horizon)
                self._log_info("더미 모드로 예측 수행 (통계 기반)")
            else:
                # 실제 MOMENT 모델 추론
                try:
                    with torch.no_grad():
                        # 데이터를 텐서로 변환
                        input_tensor = self._prepare_input_tensor(processed_data)

                        # MOMENT 모델 추론
                        # 모델 API에 따라 조정 필요
                        outputs = self.model(
                            input_tensor,
                            task_name="forecasting",
                            forecast_horizon=horizon
                        )

                        # 결과 추출
                        predictions = outputs.forecasts.cpu().numpy().flatten()

                    self._log_info("실제 MOMENT 모델로 예측 수행")

                except Exception as model_error:
                    self._log_warning(
                        f"MOMENT 모델 추론 실패, 통계 기반 예측으로 폴백: {str(model_error)}"
                    )
                    predictions = self._generate_dummy_forecast(data, horizon)

            # 신뢰 구간 계산
            confidence_intervals = self._calculate_confidence_intervals(
                predictions,
                confidence_level
            )

            # 평가 지표 계산 (검증 데이터가 있는 경우)
            metrics = self._calculate_forecast_metrics(data, predictions)

            result = {
                "predictions": predictions.tolist(),
                "confidence_intervals": confidence_intervals,
                "metrics": metrics,
                "horizon": horizon,
                "model": settings.MOMENT_MODEL_PATH
            }

            self._log_info(f"예측 완료: horizon={horizon}")
            return result

        except Exception as e:
            self._log_error(f"예측 실패: {str(e)}")
            raise MOMENTServiceException(
                message="예측 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    async def classify(
        self,
        data: pd.DataFrame,
        num_classes: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        시계열 분류 수행

        시계열 데이터를 사전 정의된 클래스로 분류합니다.
        """
        try:
            class_labels = kwargs.get("class_labels", [f"Class_{i}" for i in range(num_classes)])

            # 데이터 전처리
            processed_data = self._preprocess_data(data)

            # MOMENT 모델 추론
            # TODO: 실제 MOMENT 모델 추론 코드
            # with torch.no_grad():
            #     logits = self.model.classify(processed_data, num_classes=num_classes)
            #     predictions = torch.argmax(logits, dim=-1)
            #     probabilities = torch.softmax(logits, dim=-1)

            # 임시: 더미 분류 결과 생성
            predictions, probabilities = self._generate_dummy_classification(
                len(data),
                num_classes
            )

            result = {
                "predictions": predictions.tolist(),
                "probabilities": probabilities.tolist(),
                "class_labels": class_labels,
                "num_classes": num_classes
            }

            self._log_info(f"분류 완료: {num_classes}개 클래스")
            return result

        except Exception as e:
            self._log_error(f"분류 실패: {str(e)}")
            raise MOMENTServiceException(
                message="분류 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    async def detect_anomalies(
        self,
        data: pd.DataFrame,
        sensitivity: float = 0.5,
        **kwargs
    ) -> Dict[str, Any]:
        """
        이상치 탐지 수행

        시계열에서 비정상적인 패턴을 탐지합니다.
        """
        try:
            # 데이터 전처리
            processed_data = self._preprocess_data(data)

            # MOMENT 모델 추론
            # TODO: 실제 MOMENT 모델 추론 코드
            # with torch.no_grad():
            #     anomaly_scores = self.model.detect_anomalies(processed_data)

            # 임시: 더미 이상치 점수 생성
            anomaly_scores = self._generate_dummy_anomaly_scores(len(data), sensitivity)

            # 임계값 계산 (민감도 기반)
            threshold = self._calculate_anomaly_threshold(anomaly_scores, sensitivity)

            # 이상치 식별
            anomalies = []
            for idx, score in enumerate(anomaly_scores):
                if score > threshold:
                    anomalies.append({
                        "index": idx,
                        "timestamp": data.index[idx] if hasattr(data.index, '__getitem__') else idx,
                        "score": float(score),
                        "type": "point"  # point, contextual, collective
                    })

            result = {
                "anomalies": anomalies,
                "total_anomalies": len(anomalies),
                "anomaly_rate": len(anomalies) / len(data) if len(data) > 0 else 0,
                "threshold": float(threshold),
                "sensitivity": sensitivity
            }

            self._log_info(f"이상치 탐지 완료: {len(anomalies)}개 발견")
            return result

        except Exception as e:
            self._log_error(f"이상치 탐지 실패: {str(e)}")
            raise MOMENTServiceException(
                message="이상치 탐지 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    async def generate_embeddings(
        self,
        data: pd.DataFrame,
        **kwargs
    ) -> np.ndarray:
        """
        임베딩 생성

        시계열 데이터의 벡터 표현을 생성합니다.
        """
        try:
            # 데이터 전처리
            processed_data = self._preprocess_data(data)

            # MOMENT 모델 추론
            # TODO: 실제 MOMENT 모델 추론 코드
            # with torch.no_grad():
            #     embeddings = self.model.embed(processed_data)

            # 임시: 더미 임베딩 생성
            embeddings = self._generate_dummy_embeddings(len(data))

            self._log_info(f"임베딩 생성 완료: shape={embeddings.shape}")
            return embeddings

        except Exception as e:
            self._log_error(f"임베딩 생성 실패: {str(e)}")
            raise MOMENTServiceException(
                message="임베딩 생성 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    # ===== 헬퍼 메서드 =====

    def _preprocess_data(self, data: pd.DataFrame) -> np.ndarray:
        """데이터 전처리"""
        if isinstance(data, pd.DataFrame):
            # 숫자 컬럼만 추출
            numeric_data = data.select_dtypes(include=[np.number]).values
            return numeric_data
        return np.array(data)

    def _prepare_input_tensor(self, data: np.ndarray) -> torch.Tensor:
        """
        MOMENT 모델 입력용 텐서 준비

        Args:
            data: numpy 배열 형태의 시계열 데이터

        Returns:
            torch.Tensor: 모델 입력 텐서
        """
        # 데이터 형태 확인 및 조정
        if data.ndim == 1:
            data = data.reshape(-1, 1)

        # PyTorch 텐서로 변환
        tensor = torch.FloatTensor(data).to(self.device)

        # MOMENT 모델이 요구하는 형태로 조정 (batch, seq_len, features)
        if tensor.ndim == 2:
            tensor = tensor.unsqueeze(0)  # batch 차원 추가

        return tensor

    def _generate_dummy_forecast(self, data: pd.DataFrame, horizon: int) -> np.ndarray:
        """더미 예측 생성 (개발/테스트용)"""
        # 마지막 값 기반 단순 예측
        if len(data) > 0:
            last_values = data.iloc[-10:].values.flatten() if len(data) >= 10 else data.values.flatten()
            mean_val = np.mean(last_values)
            std_val = np.std(last_values)
            predictions = np.random.normal(mean_val, std_val * 0.1, horizon)
        else:
            predictions = np.zeros(horizon)

        return predictions

    def _calculate_confidence_intervals(
        self,
        predictions: np.ndarray,
        confidence_level: float
    ) -> Dict[str, list]:
        """신뢰 구간 계산"""
        # 간단한 신뢰 구간 계산 (실제로는 모델의 불확실성 추정 사용)
        std = np.std(predictions) * 0.1
        z_score = 1.96 if confidence_level == 0.95 else 2.576  # 95% or 99%

        lower = predictions - z_score * std
        upper = predictions + z_score * std

        return {
            "lower": lower.tolist(),
            "upper": upper.tolist()
        }

    def _calculate_forecast_metrics(
        self,
        data: pd.DataFrame,
        predictions: np.ndarray
    ) -> Dict[str, float]:
        """예측 평가 지표 계산"""
        # TODO: 실제 검증 데이터와 비교하여 지표 계산
        return {
            "mae": 0.0,
            "rmse": 0.0,
            "mape": 0.0
        }

    def _generate_dummy_classification(
        self,
        num_samples: int,
        num_classes: int
    ) -> tuple:
        """더미 분류 결과 생성"""
        predictions = np.random.randint(0, num_classes, num_samples)
        probabilities = np.random.dirichlet(np.ones(num_classes), num_samples)
        return predictions, probabilities

    def _generate_dummy_anomaly_scores(
        self,
        num_samples: int,
        sensitivity: float
    ) -> np.ndarray:
        """더미 이상치 점수 생성"""
        # 대부분 낮은 점수, 일부 높은 점수
        base_scores = np.random.beta(2, 5, num_samples)
        # 민감도에 따라 이상치 비율 조정
        num_anomalies = int(num_samples * (1 - sensitivity) * 0.1)
        anomaly_indices = np.random.choice(num_samples, num_anomalies, replace=False)
        base_scores[anomaly_indices] = np.random.uniform(0.7, 1.0, num_anomalies)
        return base_scores

    def _calculate_anomaly_threshold(
        self,
        scores: np.ndarray,
        sensitivity: float
    ) -> float:
        """이상치 임계값 계산"""
        # 민감도 기반 임계값 (높을수록 엄격)
        percentile = 100 - (sensitivity * 10)
        threshold = np.percentile(scores, percentile)
        return threshold

    def _generate_dummy_embeddings(self, num_samples: int) -> np.ndarray:
        """더미 임베딩 생성"""
        embedding_dim = 256  # MOMENT 모델의 임베딩 차원
        embeddings = np.random.randn(num_samples, embedding_dim).astype(np.float32)
        # L2 정규화
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        embeddings = embeddings / (norms + 1e-8)
        return embeddings

    # ===== Fine-tuning 메서드 =====

    async def load_finetunable_model(
        self,
        task_type: TaskType,
        forecast_horizon: Optional[int] = None,
        num_classes: Optional[int] = None,
        freeze_encoder: bool = True,
        freeze_embedder: bool = True
    ):
        """
        Fine-tuning용 MOMENT 모델 로드

        Args:
            task_type: Task 타입
            forecast_horizon: 예측 기간 (Forecasting용)
            num_classes: 클래스 개수 (Classification용)
            freeze_encoder: Encoder 동결 여부
            freeze_embedder: Embedder 동결 여부

        Returns:
            MOMENTPipeline: Fine-tuning 가능한 MOMENT 모델
        """
        try:
            # momentfm 라이브러리 임포트 시도
            try:
                from momentfm import MOMENTPipeline
            except ImportError:
                self._log_warning("momentfm 라이브러리가 설치되지 않았습니다. 더미 모드로 실행합니다.")
                return None

            # Task별 모델 설정
            if task_type == TaskType.FORECASTING:
                if forecast_horizon is None:
                    forecast_horizon = 192

                model_kwargs = {
                    'task_name': 'forecasting',
                    'forecast_horizon': forecast_horizon,
                    'head_dropout': 0.1,
                    'weight_decay': 0,
                    'freeze_encoder': freeze_encoder,
                    'freeze_embedder': freeze_embedder,
                    'freeze_head': False  # 헤드만 학습
                }

            elif task_type == TaskType.CLASSIFICATION:
                if num_classes is None:
                    raise ValueError("Classification task에는 num_classes가 필요합니다")

                model_kwargs = {
                    'task_name': 'classification',
                    'num_class': num_classes,
                    'freeze_encoder': freeze_encoder,
                    'freeze_embedder': freeze_embedder
                }

            elif task_type == TaskType.ANOMALY_DETECTION:
                model_kwargs = {
                    'task_name': 'reconstruction',
                    'freeze_encoder': freeze_encoder,
                    'freeze_embedder': freeze_embedder
                }

            else:
                raise ValueError(f"지원하지 않는 Task 타입: {task_type}")

            # MOMENT 모델 로드
            self._log_info(f"MOMENT 모델 로딩 시작: {settings.MOMENT_MODEL_PATH}")
            model = MOMENTPipeline.from_pretrained(
                settings.MOMENT_MODEL_PATH,
                model_kwargs=model_kwargs
            )

            # 모델 초기화 (MOMENT 필수 단계)
            model.init()

            # 디바이스로 이동
            model.to(self.device)

            # Gradient Checkpointing 활성화 (메모리 최적화)
            if settings.FINETUNING_GRADIENT_CHECKPOINTING and hasattr(model, 'model'):
                if hasattr(model.model, 'gradient_checkpointing_enable'):
                    model.model.gradient_checkpointing_enable()
                    self._log_info("✅ Gradient Checkpointing 활성화")

            self._log_info(f"✅ Fine-tuning용 MOMENT 모델 로드 완료 (Task: {task_type.value})")
            self._log_info(f"  ├─ Freeze Encoder: {freeze_encoder}, Freeze Embedder: {freeze_embedder}")
            self._log_info(f"  └─ Gradient Checkpointing: {settings.FINETUNING_GRADIENT_CHECKPOINTING}")
            return model

        except Exception as e:
            self._log_error(f"Fine-tuning 모델 로드 실패: {str(e)}")
            raise MOMENTServiceException(
                message="Fine-tuning 모델 로드 실패",
                details={"error": str(e)}
            )

    async def finetune_forecasting(
        self,
        train_loader: DataLoader,
        val_loader: DataLoader,
        forecast_horizon: int,
        epochs: int = 10,
        learning_rate: float = 1e-4,
        progress_callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Forecasting Fine-tuning 실행

        Args:
            train_loader: 학습 DataLoader
            val_loader: 검증 DataLoader
            forecast_horizon: 예측 기간
            epochs: Epoch 수
            learning_rate: 학습률
            progress_callback: 진행률 콜백 함수 (epoch, metrics)

        Returns:
            Dict: 학습 결과
                - model: 학습된 모델
                - train_losses: 학습 손실 리스트
                - val_losses: 검증 손실 리스트
                - best_epoch: 최적 epoch
                - best_val_loss: 최적 검증 손실
        """
        try:
            self._log_info(f"🚀 Forecasting Fine-tuning 시작 (Epochs: {epochs})")

            # 모델 로드
            model = await self.load_finetunable_model(
                task_type=TaskType.FORECASTING,
                forecast_horizon=forecast_horizon,
                freeze_encoder=True,
                freeze_embedder=True
            )

            if model is None:
                # Dummy 모드
                self._log_warning("Dummy 모드로 Fine-tuning 시뮬레이션")
                return await self._dummy_finetuning(epochs, progress_callback)

            model.train()

            # Optimizer 및 Scheduler 설정
            optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
            criterion = torch.nn.MSELoss()
            scaler = torch.cuda.amp.GradScaler() if self.device.type == 'cuda' else None

            total_steps = len(train_loader) * epochs
            scheduler = OneCycleLR(
                optimizer,
                max_lr=learning_rate,
                total_steps=total_steps,
                pct_start=0.3
            )

            # 학습 히스토리
            train_losses = []
            val_losses = []
            best_val_loss = float('inf')
            best_epoch = 0

            # 학습 루프
            for epoch in range(1, epochs + 1):
                # Training
                model.train()
                epoch_train_loss = 0.0

                for batch_idx, (timeseries, forecast, input_mask) in enumerate(train_loader):
                    timeseries = timeseries.float().to(self.device)
                    forecast = forecast.float().to(self.device)

                    # MOMENT 형식: input_mask는 (batch_size, seq_len) 형식이어야 함
                    # Dataset에서 (batch_size, 1, seq_len) 또는 (batch_size, n_channels, seq_len)로 반환되므로
                    # 채널 차원을 squeeze하여 (batch_size, seq_len)로 변환
                    if input_mask.ndim == 3:
                        input_mask = input_mask.squeeze(1)  # (batch_size, seq_len)
                    input_mask = input_mask.bool().to(self.device)

                    optimizer.zero_grad(set_to_none=True)

                    # Mixed-precision training
                    if scaler:
                        with torch.cuda.amp.autocast():
                            output = model(x_enc=timeseries, input_mask=input_mask)
                            # output.forecast: (batch_size, 1, forecast_horizon) → (batch_size, forecast_horizon)
                            predictions = output.forecast.squeeze(1)
                            loss = criterion(predictions, forecast)

                        scaler.scale(loss).backward()
                        scaler.unscale_(optimizer)
                        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
                        scaler.step(optimizer)
                        scaler.update()
                    else:
                        output = model(x_enc=timeseries, input_mask=input_mask)
                        # output.forecast: (batch_size, 1, forecast_horizon) → (batch_size, forecast_horizon)
                        predictions = output.forecast.squeeze(1)
                        loss = criterion(predictions, forecast)
                        loss.backward()
                        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
                        optimizer.step()

                    scheduler.step()
                    epoch_train_loss += loss.item()

                avg_train_loss = epoch_train_loss / len(train_loader)
                train_losses.append(avg_train_loss)

                # Validation
                model.eval()
                epoch_val_loss = 0.0

                with torch.no_grad():
                    for timeseries, forecast, input_mask in val_loader:
                        timeseries = timeseries.float().to(self.device)
                        forecast = forecast.float().to(self.device)

                        # MOMENT 형식: input_mask는 (batch_size, seq_len)
                        if input_mask.ndim == 3:
                            input_mask = input_mask.squeeze(1)
                        input_mask = input_mask.bool().to(self.device)

                        output = model(x_enc=timeseries, input_mask=input_mask)
                        # output.forecast: (batch_size, 1, forecast_horizon) → (batch_size, forecast_horizon)
                        predictions = output.forecast.squeeze(1)
                        loss = criterion(predictions, forecast)
                        epoch_val_loss += loss.item()

                avg_val_loss = epoch_val_loss / len(val_loader)
                val_losses.append(avg_val_loss)

                # Best model 추적
                if avg_val_loss < best_val_loss:
                    best_val_loss = avg_val_loss
                    best_epoch = epoch

                self._log_info(
                    f"  Epoch {epoch}/{epochs} - "
                    f"Train Loss: {avg_train_loss:.4f}, Val Loss: {avg_val_loss:.4f}"
                )

                # 콜백 호출
                if progress_callback:
                    await progress_callback(epoch, {
                        'train_loss': avg_train_loss,
                        'val_loss': avg_val_loss,
                        'learning_rate': scheduler.get_last_lr()[0]
                    })

                # GPU 메모리 정리 (메모리 누수 방지)
                if self.device.type == 'cuda' and epoch % 5 == 0:
                    torch.cuda.empty_cache()
                    self._log_info(f"  └─ GPU 메모리 정리 완료")

            self._log_info(f"✅ Forecasting Fine-tuning 완료 (Best Epoch: {best_epoch})")

            return {
                'model': model,
                'train_losses': train_losses,
                'val_losses': val_losses,
                'best_epoch': best_epoch,
                'best_val_loss': best_val_loss
            }

        except Exception as e:
            self._log_error(f"Forecasting Fine-tuning 실패: {str(e)}")
            raise MOMENTServiceException(
                message="Forecasting Fine-tuning 실패",
                details={"error": str(e)}
            )

    async def finetune_classification(
        self,
        train_loader: DataLoader,
        val_loader: DataLoader,
        num_classes: int,
        epochs: int = 10,
        learning_rate: float = 1e-4,
        progress_callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Classification Fine-tuning 실행

        Args:
            train_loader: 학습 DataLoader
            val_loader: 검증 DataLoader
            num_classes: 클래스 개수
            epochs: Epoch 수
            learning_rate: 학습률
            progress_callback: 진행률 콜백 함수

        Returns:
            Dict: 학습 결과
        """
        try:
            self._log_info(f"🚀 Classification Fine-tuning 시작 (Epochs: {epochs})")

            # 모델 로드
            model = await self.load_finetunable_model(
                task_type=TaskType.CLASSIFICATION,
                num_classes=num_classes,
                freeze_encoder=True,
                freeze_embedder=True
            )

            if model is None:
                return await self._dummy_finetuning(epochs, progress_callback)

            model.train()

            # Optimizer 및 Scheduler 설정
            optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
            criterion = torch.nn.CrossEntropyLoss()
            scaler = torch.cuda.amp.GradScaler() if self.device.type == 'cuda' else None

            total_steps = len(train_loader) * epochs
            scheduler = OneCycleLR(
                optimizer,
                max_lr=learning_rate,
                total_steps=total_steps,
                pct_start=0.3
            )

            # 학습 히스토리
            train_losses = []
            val_losses = []
            train_accs = []
            val_accs = []
            best_val_acc = 0.0
            best_epoch = 0

            # 학습 루프
            for epoch in range(1, epochs + 1):
                # Training
                model.train()
                epoch_train_loss = 0.0
                correct = 0
                total = 0

                for timeseries, labels, input_mask in train_loader:
                    timeseries = timeseries.float().to(self.device)
                    labels = labels.long().squeeze(-1).to(self.device)

                    # MOMENT 형식: input_mask는 (batch_size, seq_len)
                    # Classification은 multivariate이므로 (batch_size, n_channels, seq_len)을
                    # (batch_size, seq_len)로 변환 (첫 번째 채널 기준)
                    if input_mask.ndim == 3:
                        input_mask = input_mask[:, 0, :]  # (batch_size, seq_len)
                    input_mask = input_mask.bool().to(self.device)

                    optimizer.zero_grad(set_to_none=True)

                    if scaler:
                        with torch.cuda.amp.autocast():
                            output = model(x_enc=timeseries, input_mask=input_mask)
                            loss = criterion(output.logits, labels)

                        scaler.scale(loss).backward()
                        scaler.unscale_(optimizer)
                        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
                        scaler.step(optimizer)
                        scaler.update()
                    else:
                        output = model(x_enc=timeseries, input_mask=input_mask)
                        loss = criterion(output.logits, labels)
                        loss.backward()
                        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
                        optimizer.step()

                    scheduler.step()
                    epoch_train_loss += loss.item()

                    # Accuracy 계산
                    _, predicted = torch.max(output.logits, 1)
                    total += labels.size(0)
                    correct += (predicted == labels).sum().item()

                avg_train_loss = epoch_train_loss / len(train_loader)
                train_acc = 100 * correct / total
                train_losses.append(avg_train_loss)
                train_accs.append(train_acc)

                # Validation
                model.eval()
                epoch_val_loss = 0.0
                correct = 0
                total = 0

                with torch.no_grad():
                    for timeseries, labels, input_mask in val_loader:
                        timeseries = timeseries.float().to(self.device)
                        labels = labels.long().squeeze(-1).to(self.device)

                        # MOMENT 형식: input_mask는 (batch_size, seq_len)
                        # Classification은 multivariate이므로 (batch_size, n_channels, seq_len)을
                        # (batch_size, seq_len)로 변환 (첫 번째 채널 기준)
                        if input_mask.ndim == 3:
                            input_mask = input_mask[:, 0, :]  # (batch_size, seq_len)
                        input_mask = input_mask.bool().to(self.device)

                        output = model(x_enc=timeseries, input_mask=input_mask)
                        loss = criterion(output.logits, labels)
                        epoch_val_loss += loss.item()

                        _, predicted = torch.max(output.logits, 1)
                        total += labels.size(0)
                        correct += (predicted == labels).sum().item()

                avg_val_loss = epoch_val_loss / len(val_loader)
                val_acc = 100 * correct / total
                val_losses.append(avg_val_loss)
                val_accs.append(val_acc)

                if val_acc > best_val_acc:
                    best_val_acc = val_acc
                    best_epoch = epoch

                self._log_info(
                    f"  Epoch {epoch}/{epochs} - "
                    f"Train Loss: {avg_train_loss:.4f}, Train Acc: {train_acc:.2f}%, "
                    f"Val Loss: {avg_val_loss:.4f}, Val Acc: {val_acc:.2f}%"
                )

                if progress_callback:
                    await progress_callback(epoch, {
                        'train_loss': avg_train_loss,
                        'val_loss': avg_val_loss,
                        'train_acc': train_acc,
                        'val_acc': val_acc,
                        'learning_rate': scheduler.get_last_lr()[0]
                    })

            self._log_info(f"✅ Classification Fine-tuning 완료 (Best Epoch: {best_epoch})")

            return {
                'model': model,
                'train_losses': train_losses,
                'val_losses': val_losses,
                'train_accs': train_accs,
                'val_accs': val_accs,
                'best_epoch': best_epoch,
                'best_val_acc': best_val_acc
            }

        except Exception as e:
            self._log_error(f"Classification Fine-tuning 실패: {str(e)}")
            raise MOMENTServiceException(
                message="Classification Fine-tuning 실패",
                details={"error": str(e)}
            )

    async def finetune_anomaly_detection(
        self,
        train_loader: DataLoader,
        val_loader: DataLoader,
        epochs: int = 10,
        learning_rate: float = 1e-4,
        progress_callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Anomaly Detection Fine-tuning 실행

        Args:
            train_loader: 학습 DataLoader
            val_loader: 검증 DataLoader
            epochs: Epoch 수
            learning_rate: 학습률
            progress_callback: 진행률 콜백 함수

        Returns:
            Dict: 학습 결과
        """
        try:
            self._log_info(f"🚀 Anomaly Detection Fine-tuning 시작 (Epochs: {epochs})")

            # 모델 로드
            model = await self.load_finetunable_model(
                task_type=TaskType.ANOMALY_DETECTION,
                freeze_encoder=True,
                freeze_embedder=True
            )

            if model is None:
                return await self._dummy_finetuning(epochs, progress_callback)

            model.train()

            # Optimizer 및 Scheduler 설정
            optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
            criterion = torch.nn.MSELoss()  # Reconstruction loss
            scaler = torch.cuda.amp.GradScaler() if self.device.type == 'cuda' else None

            total_steps = len(train_loader) * epochs
            scheduler = OneCycleLR(
                optimizer,
                max_lr=learning_rate,
                total_steps=total_steps,
                pct_start=0.3
            )

            # 학습 히스토리
            train_losses = []
            val_losses = []
            best_val_loss = float('inf')
            best_epoch = 0

            # 학습 루프
            for epoch in range(1, epochs + 1):
                # Training
                model.train()
                epoch_train_loss = 0.0

                for timeseries, target, input_mask in train_loader:
                    timeseries = timeseries.float().to(self.device)
                    target = target.float().to(self.device)

                    # MOMENT 형식: input_mask는 (batch_size, seq_len)
                    # Anomaly는 univariate이므로 (batch_size, 1, seq_len)을
                    # (batch_size, seq_len)로 변환
                    if input_mask.ndim == 3:
                        input_mask = input_mask.squeeze(1)  # (batch_size, seq_len)
                    input_mask = input_mask.bool().to(self.device)

                    optimizer.zero_grad(set_to_none=True)

                    if scaler:
                        with torch.cuda.amp.autocast():
                            output = model(x_enc=timeseries, input_mask=input_mask)
                            loss = criterion(output.reconstruction, target)

                        scaler.scale(loss).backward()
                        scaler.unscale_(optimizer)
                        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
                        scaler.step(optimizer)
                        scaler.update()
                    else:
                        output = model(x_enc=timeseries, input_mask=input_mask)
                        loss = criterion(output.reconstruction, target)
                        loss.backward()
                        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
                        optimizer.step()

                    scheduler.step()
                    epoch_train_loss += loss.item()

                avg_train_loss = epoch_train_loss / len(train_loader)
                train_losses.append(avg_train_loss)

                # Validation
                model.eval()
                epoch_val_loss = 0.0

                with torch.no_grad():
                    for timeseries, target, input_mask in val_loader:
                        timeseries = timeseries.float().to(self.device)
                        target = target.float().to(self.device)

                        # MOMENT 형식: input_mask는 (batch_size, seq_len)
                        # Anomaly는 univariate이므로 (batch_size, 1, seq_len)을
                        # (batch_size, seq_len)로 변환
                        if input_mask.ndim == 3:
                            input_mask = input_mask.squeeze(1)  # (batch_size, seq_len)
                        input_mask = input_mask.bool().to(self.device)

                        output = model(x_enc=timeseries, input_mask=input_mask)
                        loss = criterion(output.reconstruction, target)
                        epoch_val_loss += loss.item()

                avg_val_loss = epoch_val_loss / len(val_loader)
                val_losses.append(avg_val_loss)

                if avg_val_loss < best_val_loss:
                    best_val_loss = avg_val_loss
                    best_epoch = epoch

                self._log_info(
                    f"  Epoch {epoch}/{epochs} - "
                    f"Train Loss: {avg_train_loss:.4f}, Val Loss: {avg_val_loss:.4f}"
                )

                if progress_callback:
                    await progress_callback(epoch, {
                        'train_loss': avg_train_loss,
                        'val_loss': avg_val_loss,
                        'learning_rate': scheduler.get_last_lr()[0]
                    })

            self._log_info(f"✅ Anomaly Detection Fine-tuning 완료 (Best Epoch: {best_epoch})")

            return {
                'model': model,
                'train_losses': train_losses,
                'val_losses': val_losses,
                'best_epoch': best_epoch,
                'best_val_loss': best_val_loss
            }

        except Exception as e:
            self._log_error(f"Anomaly Detection Fine-tuning 실패: {str(e)}")
            raise MOMENTServiceException(
                message="Anomaly Detection Fine-tuning 실패",
                details={"error": str(e)}
            )

    async def _dummy_finetuning(
        self,
        epochs: int,
        progress_callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """Dummy Fine-tuning (momentfm 라이브러리 없을 때)"""
        self._log_warning("⚠️ Dummy 모드로 Fine-tuning 시뮬레이션")

        train_losses = []
        val_losses = []

        for epoch in range(1, epochs + 1):
            # Mock loss 감소
            train_loss = 1.0 - (epoch / epochs) * 0.7
            val_loss = train_loss + 0.05

            train_losses.append(train_loss)
            val_losses.append(val_loss)

            if progress_callback:
                await progress_callback(epoch, {
                    'train_loss': train_loss,
                    'val_loss': val_loss,
                    'learning_rate': 1e-4
                })

            # 약간의 지연
            await asyncio.sleep(0.1)

        return {
            'model': None,
            'train_losses': train_losses,
            'val_losses': val_losses,
            'best_epoch': epochs,
            'best_val_loss': val_losses[-1]
        }
