"""
데이터 로더 헬퍼 함수
Firebase Storage에서 전처리 데이터를 다운로드하고 MOMENT Dataset을 생성합니다.
"""

import os
import tempfile
from pathlib import Path
from typing import Tuple, Optional, Dict, Any
import asyncio
from torch.utils.data import DataLoader

from ..data.moment_dataset import (
    MOMENTForecastingDataset,
    MOMENTClassificationDataset,
    MOMENTAnomalyDataset
)
from ..models.dto import TaskType


async def download_preprocessed_data(
    firebase_service: Any,
    preprocessed_dataset_id: str,
    local_dir: Optional[str] = None
) -> str:
    """
    Firebase Storage에서 전처리된 데이터를 다운로드합니다.

    Args:
        firebase_service: FirebaseService 인스턴스
        preprocessed_dataset_id: 전처리 데이터셋 ID
        local_dir: 로컬 저장 디렉토리 (None이면 임시 디렉토리 사용)

    Returns:
        str: 다운로드된 CSV 파일 경로
    """
    try:
        # Firestore에서 메타데이터 조회
        dataset_doc = firebase_service.db.collection('preprocessed_datasets').document(preprocessed_dataset_id).get()

        if not dataset_doc.exists:
            raise ValueError(f"전처리 데이터셋을 찾을 수 없습니다: {preprocessed_dataset_id}")

        dataset_data = dataset_doc.to_dict()
        storage_url = dataset_data.get('storage_url')

        if not storage_url:
            raise ValueError(f"Storage URL이 없습니다: {preprocessed_dataset_id}")

        # Firebase Storage에서 파일 다운로드
        # storage_url 형태: gs://bucket-name/path/to/file.csv
        if storage_url.startswith('gs://'):
            # gs:// URL에서 bucket과 blob path 추출
            parts = storage_url.replace('gs://', '').split('/', 1)
            if len(parts) != 2:
                raise ValueError(f"잘못된 Storage URL: {storage_url}")

            blob_path = parts[1]

            # 로컬 저장 경로 설정
            if local_dir is None:
                local_dir = tempfile.mkdtemp(prefix="moment_data_")
            else:
                os.makedirs(local_dir, exist_ok=True)

            local_path = os.path.join(local_dir, f"{preprocessed_dataset_id}.csv")

            # Firebase Storage에서 다운로드
            bucket = firebase_service.bucket
            blob = bucket.blob(blob_path)

            # 비동기 다운로드 (동기 함수를 executor로 실행)
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, blob.download_to_filename, local_path)

            print(f"✅ 데이터 다운로드 완료: {local_path}")
            return local_path

        else:
            # HTTP(S) URL인 경우 (향후 확장)
            raise ValueError(f"지원하지 않는 URL 형식: {storage_url}")

    except Exception as e:
        print(f"❌ 데이터 다운로드 실패: {str(e)}")
        raise


async def create_moment_dataloaders(
    data_path: str,
    task_type: TaskType,
    config: Dict[str, Any],
    batch_size: int = 32,
    num_workers: int = 0
) -> Tuple[DataLoader, DataLoader]:
    """
    Task별 MOMENT DataLoader 생성

    Args:
        data_path: CSV 파일 경로
        task_type: Task 타입 (forecasting/classification/anomaly_detection)
        config: Task별 설정
            - forecasting: context_length, forecast_horizon, target_column
            - classification: sequence_length, label_column, target_columns
            - anomaly_detection: sequence_length, target_column, mask_ratio
        batch_size: 배치 크기
        num_workers: DataLoader worker 개수

    Returns:
        Tuple[DataLoader, DataLoader]: (train_loader, val_loader)
    """
    try:
        if task_type == TaskType.FORECASTING:
            # Forecasting Dataset
            train_dataset = MOMENTForecastingDataset(
                data_path=data_path,
                context_length=config.get('context_length', 512),
                forecast_horizon=config.get('forecast_horizon', 192),
                target_column=config.get('target_column'),
                split="train",
                train_ratio=config.get('train_ratio', 0.8)
            )

            val_dataset = MOMENTForecastingDataset(
                data_path=data_path,
                context_length=config.get('context_length', 512),
                forecast_horizon=config.get('forecast_horizon', 192),
                target_column=config.get('target_column'),
                split="val",
                train_ratio=config.get('train_ratio', 0.8)
            )

        elif task_type == TaskType.CLASSIFICATION:
            # Classification Dataset
            label_column = config.get('label_column')
            if not label_column:
                raise ValueError("Classification task에는 label_column이 필요합니다")

            train_dataset = MOMENTClassificationDataset(
                data_path=data_path,
                label_column=label_column,
                sequence_length=config.get('sequence_length', 512),
                target_columns=config.get('target_columns'),
                split="train",
                train_ratio=config.get('train_ratio', 0.8)
            )

            val_dataset = MOMENTClassificationDataset(
                data_path=data_path,
                label_column=label_column,
                sequence_length=config.get('sequence_length', 512),
                target_columns=config.get('target_columns'),
                split="val",
                train_ratio=config.get('train_ratio', 0.8)
            )

        elif task_type == TaskType.ANOMALY_DETECTION:
            # Anomaly Detection Dataset
            train_dataset = MOMENTAnomalyDataset(
                data_path=data_path,
                sequence_length=config.get('sequence_length', 512),
                target_column=config.get('target_column'),
                split="train",
                train_ratio=config.get('train_ratio', 0.8),
                mask_ratio=config.get('mask_ratio', 0.0)
            )

            val_dataset = MOMENTAnomalyDataset(
                data_path=data_path,
                sequence_length=config.get('sequence_length', 512),
                target_column=config.get('target_column'),
                split="val",
                train_ratio=config.get('train_ratio', 0.8),
                mask_ratio=0.0  # Validation에서는 masking 없음
            )

        else:
            raise ValueError(f"지원하지 않는 Task 타입: {task_type}")

        # DataLoader 생성
        train_loader = DataLoader(
            train_dataset,
            batch_size=batch_size,
            shuffle=True,
            num_workers=num_workers,
            pin_memory=True if num_workers > 0 else False
        )

        val_loader = DataLoader(
            val_dataset,
            batch_size=batch_size,
            shuffle=False,
            num_workers=num_workers,
            pin_memory=True if num_workers > 0 else False
        )

        print(f"✅ DataLoader 생성 완료:")
        print(f"   - Task: {task_type.value}")
        print(f"   - Train samples: {len(train_dataset)}")
        print(f"   - Val samples: {len(val_dataset)}")
        print(f"   - Batch size: {batch_size}")

        return train_loader, val_loader

    except Exception as e:
        print(f"❌ DataLoader 생성 실패: {str(e)}")
        raise
