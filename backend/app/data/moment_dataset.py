"""
MOMENT 모델용 PyTorch Dataset 클래스
Task별로 데이터를 MOMENT 입력 형태로 변환합니다.
"""

import pandas as pd
import numpy as np
import torch
from torch.utils.data import Dataset
from typing import Tuple, Optional, List
from pathlib import Path


class MOMENTForecastingDataset(Dataset):
    """
    MOMENT Forecasting용 Dataset

    시계열 데이터를 (input_sequence, forecast_target) 쌍으로 변환합니다.

    Args:
        data_path: CSV 파일 경로
        context_length: 입력 시퀀스 길이 (기본값: 512)
        forecast_horizon: 예측 기간 (기본값: 192)
        target_column: 타겟 컬럼명 (None이면 첫 번째 숫자 컬럼)
        split: 'train' 또는 'val'
        train_ratio: 학습 데이터 비율 (기본값: 0.8)
    """

    def __init__(
        self,
        data_path: str,
        context_length: int = 512,
        forecast_horizon: int = 192,
        target_column: Optional[str] = None,
        split: str = "train",
        train_ratio: float = 0.8
    ):
        self.context_length = context_length
        self.forecast_horizon = forecast_horizon
        self.split = split

        # 데이터 로드
        df = pd.read_csv(data_path)

        # 타겟 컬럼 선택
        if target_column and target_column in df.columns:
            data = df[target_column].values
        else:
            # 첫 번째 숫자 컬럼 사용
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) == 0:
                raise ValueError("숫자 컬럼을 찾을 수 없습니다")
            data = df[numeric_cols[0]].values

        # NaN 처리 (선형 보간)
        if np.isnan(data).any():
            data = pd.Series(data).interpolate(method='linear').fillna(method='bfill').fillna(method='ffill').values

        # 정규화 (평균 0, 표준편차 1)
        self.mean = np.mean(data)
        self.std = np.std(data)
        if self.std == 0:
            self.std = 1.0
        data = (data - self.mean) / self.std

        # Train/Val split
        total_length = len(data)
        split_idx = int(total_length * train_ratio)

        if split == "train":
            self.data = data[:split_idx]
        else:
            self.data = data[split_idx:]

        # 윈도우 개수 계산
        self.num_windows = len(self.data) - context_length - forecast_horizon + 1

        if self.num_windows <= 0:
            raise ValueError(
                f"데이터 길이({len(self.data)})가 너무 짧습니다. "
                f"최소 {context_length + forecast_horizon}개 필요합니다."
            )

    def __len__(self) -> int:
        return self.num_windows

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Returns:
            timeseries: (1, context_length) - 입력 시퀀스 [n_channels, seq_len]
            forecast: (forecast_horizon,) - 예측 타겟
            input_mask: (1, context_length) - 입력 마스크 (1=유효, 0=결측)
        """
        # 입력 시퀀스 추출
        start_idx = idx
        end_idx = start_idx + self.context_length
        timeseries = self.data[start_idx:end_idx]

        # 예측 타겟 추출
        forecast_start = end_idx
        forecast_end = forecast_start + self.forecast_horizon
        forecast = self.data[forecast_start:forecast_end]

        # 텐서 변환 - MOMENT 형식: (n_channels, seq_len)
        timeseries = torch.FloatTensor(timeseries).unsqueeze(0)  # (1, context_length)
        forecast = torch.FloatTensor(forecast)  # (forecast_horizon,)
        input_mask = torch.ones_like(timeseries)  # (1, context_length)

        return timeseries, forecast, input_mask

    def denormalize(self, data: np.ndarray) -> np.ndarray:
        """정규화 해제"""
        return data * self.std + self.mean


class MOMENTClassificationDataset(Dataset):
    """
    MOMENT Classification용 Dataset

    시계열 데이터와 라벨을 MOMENT 입력 형태로 변환합니다.

    Args:
        data_path: CSV 파일 경로
        label_column: 라벨 컬럼명
        sequence_length: 시퀀스 길이 (기본값: 512)
        target_columns: 사용할 컬럼 리스트 (None이면 라벨 제외 모든 숫자 컬럼)
        split: 'train' 또는 'val'
        train_ratio: 학습 데이터 비율 (기본값: 0.8)
    """

    def __init__(
        self,
        data_path: str,
        label_column: str,
        sequence_length: int = 512,
        target_columns: Optional[List[str]] = None,
        split: str = "train",
        train_ratio: float = 0.8
    ):
        self.sequence_length = sequence_length
        self.split = split

        # 데이터 로드
        df = pd.read_csv(data_path)

        if label_column not in df.columns:
            raise ValueError(f"라벨 컬럼 '{label_column}'을 찾을 수 없습니다")

        # 라벨 추출 및 인코딩
        labels = df[label_column].values
        self.unique_labels = sorted(np.unique(labels))
        self.label_to_idx = {label: idx for idx, label in enumerate(self.unique_labels)}
        self.num_classes = len(self.unique_labels)
        encoded_labels = np.array([self.label_to_idx[label] for label in labels])

        # 특징 컬럼 선택
        if target_columns:
            feature_cols = [col for col in target_columns if col in df.columns]
        else:
            feature_cols = [col for col in df.select_dtypes(include=[np.number]).columns
                           if col != label_column]

        if len(feature_cols) == 0:
            raise ValueError("사용할 특징 컬럼이 없습니다")

        data = df[feature_cols].values

        # NaN 처리
        if np.isnan(data).any():
            data = pd.DataFrame(data).interpolate(method='linear').fillna(method='bfill').fillna(method='ffill').values

        # 정규화 (각 특징별로)
        self.mean = np.mean(data, axis=0)
        self.std = np.std(data, axis=0)
        self.std[self.std == 0] = 1.0
        data = (data - self.mean) / self.std

        # Train/Val split
        total_samples = len(data) // sequence_length
        split_idx = int(total_samples * train_ratio)

        if split == "train":
            data = data[:split_idx * sequence_length]
            encoded_labels = encoded_labels[:split_idx * sequence_length]
        else:
            data = data[split_idx * sequence_length:]
            encoded_labels = encoded_labels[split_idx * sequence_length:]

        # 시퀀스로 재구성
        self.num_samples = len(data) // sequence_length
        self.data = data[:self.num_samples * sequence_length].reshape(
            self.num_samples, sequence_length, -1
        )

        # 라벨은 시퀀스당 하나 (majority voting)
        self.labels = []
        for i in range(self.num_samples):
            start_idx = i * sequence_length
            end_idx = start_idx + sequence_length
            seq_labels = encoded_labels[start_idx:end_idx]
            # 가장 빈번한 라벨 선택
            majority_label = np.bincount(seq_labels).argmax()
            self.labels.append(majority_label)
        self.labels = np.array(self.labels)

        self.n_channels = self.data.shape[2]

    def __len__(self) -> int:
        return self.num_samples

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Returns:
            timeseries: (n_channels, sequence_length) - MOMENT 형식
            label: (1,) - 클래스 인덱스
            input_mask: (n_channels, sequence_length)
        """
        # (sequence_length, n_channels) -> (n_channels, sequence_length)로 transpose
        timeseries = torch.FloatTensor(self.data[idx]).T  # (n_channels, sequence_length)
        label = torch.LongTensor([self.labels[idx]])  # (1,)
        input_mask = torch.ones_like(timeseries)  # (n_channels, sequence_length)

        return timeseries, label, input_mask


class MOMENTAnomalyDataset(Dataset):
    """
    MOMENT Anomaly Detection용 Dataset

    Reconstruction 기반 이상치 탐지를 위한 데이터셋입니다.

    Args:
        data_path: CSV 파일 경로
        sequence_length: 시퀀스 길이 (기본값: 512)
        target_column: 타겟 컬럼명 (None이면 첫 번째 숫자 컬럼)
        split: 'train' 또는 'val'
        train_ratio: 학습 데이터 비율 (기본값: 0.8)
        mask_ratio: Masking 비율 (기본값: 0.0, 0이면 마스킹 없음)
    """

    def __init__(
        self,
        data_path: str,
        sequence_length: int = 512,
        target_column: Optional[str] = None,
        split: str = "train",
        train_ratio: float = 0.8,
        mask_ratio: float = 0.0
    ):
        self.sequence_length = sequence_length
        self.split = split
        self.mask_ratio = mask_ratio

        # 데이터 로드
        df = pd.read_csv(data_path)

        # 타겟 컬럼 선택
        if target_column and target_column in df.columns:
            data = df[target_column].values
        else:
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) == 0:
                raise ValueError("숫자 컬럼을 찾을 수 없습니다")
            data = df[numeric_cols[0]].values

        # NaN 처리
        if np.isnan(data).any():
            data = pd.Series(data).interpolate(method='linear').fillna(method='bfill').fillna(method='ffill').values

        # 정규화
        self.mean = np.mean(data)
        self.std = np.std(data)
        if self.std == 0:
            self.std = 1.0
        data = (data - self.mean) / self.std

        # Train/Val split
        total_length = len(data)
        split_idx = int(total_length * train_ratio)

        if split == "train":
            self.data = data[:split_idx]
        else:
            self.data = data[split_idx:]

        # 윈도우 개수 계산
        self.num_windows = len(self.data) - sequence_length + 1

        if self.num_windows <= 0:
            raise ValueError(
                f"데이터 길이({len(self.data)})가 너무 짧습니다. "
                f"최소 {sequence_length}개 필요합니다."
            )

    def __len__(self) -> int:
        return self.num_windows

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Returns:
            timeseries: (1, sequence_length) - MOMENT 형식 [n_channels, seq_len]
            target: (1, sequence_length) - Reconstruction 타겟 (원본 시퀀스)
            input_mask: (1, sequence_length)
        """
        # 시퀀스 추출
        start_idx = idx
        end_idx = start_idx + self.sequence_length
        sequence = self.data[start_idx:end_idx]

        # 텐서 변환 - MOMENT 형식: (n_channels, seq_len)
        timeseries = torch.FloatTensor(sequence).unsqueeze(0)  # (1, sequence_length)
        target = timeseries.clone()  # Reconstruction 타겟은 원본 시퀀스
        input_mask = torch.ones_like(timeseries)  # (1, sequence_length)

        # Random masking (훈련 시에만)
        if self.split == "train" and self.mask_ratio > 0:
            # (1, sequence_length)에서 마스킹
            mask_indices = torch.rand(1, self.sequence_length) < self.mask_ratio
            input_mask[mask_indices] = 0

        return timeseries, target, input_mask

    def denormalize(self, data: np.ndarray) -> np.ndarray:
        """정규화 해제"""
        return data * self.std + self.mean
