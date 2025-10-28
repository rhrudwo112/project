"""
전처리 서비스 테스트
"""

import pytest
import pandas as pd
import numpy as np
from app.services.preprocessing_service import PreprocessingService


@pytest.fixture
def preprocessing_service():
    """전처리 서비스 인스턴스"""
    return PreprocessingService()


@pytest.fixture
def sample_dataframe():
    """샘플 데이터프레임"""
    dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
    values = np.random.randn(100).cumsum() + 100

    # 일부 결측치 추가
    values[10] = np.nan
    values[50] = np.nan

    # 일부 이상치 추가
    values[20] = values[20] * 10

    df = pd.DataFrame({
        'date': dates,
        'value': values
    })

    return df


class TestPreprocessingService:
    """전처리 서비스 테스트 클래스"""

    @pytest.mark.asyncio
    async def test_service_initialization(self, preprocessing_service):
        """서비스 초기화 테스트"""
        await preprocessing_service.initialize()

        health = await preprocessing_service.health_check()
        assert health["status"] == "healthy"

        await preprocessing_service.shutdown()

    @pytest.mark.asyncio
    async def test_impute_missing_values_linear(
        self,
        preprocessing_service,
        sample_dataframe
    ):
        """선형 보간법 결측치 처리 테스트"""
        await preprocessing_service.initialize()

        result = await preprocessing_service.impute_missing_values(
            sample_dataframe,
            method="linear"
        )

        # 결측치가 없어야 함
        assert result['value'].isna().sum() == 0

        await preprocessing_service.shutdown()

    @pytest.mark.asyncio
    async def test_impute_missing_values_forward_fill(
        self,
        preprocessing_service,
        sample_dataframe
    ):
        """전방 채우기 결측치 처리 테스트"""
        await preprocessing_service.initialize()

        result = await preprocessing_service.impute_missing_values(
            sample_dataframe,
            method="forward_fill"
        )

        # 결측치가 없어야 함
        assert result['value'].isna().sum() == 0

        await preprocessing_service.shutdown()

    @pytest.mark.asyncio
    async def test_remove_outliers(
        self,
        preprocessing_service,
        sample_dataframe
    ):
        """이상치 제거 테스트"""
        await preprocessing_service.initialize()

        original_count = len(sample_dataframe)

        result = await preprocessing_service.remove_outliers(
            sample_dataframe,
            method="zscore",
            threshold=3.0
        )

        # 이상치가 제거되어 행 수가 줄어야 함
        assert len(result) < original_count

        await preprocessing_service.shutdown()

    @pytest.mark.asyncio
    async def test_normalize_data(
        self,
        preprocessing_service,
        sample_dataframe
    ):
        """데이터 정규화 테스트"""
        await preprocessing_service.initialize()

        result = await preprocessing_service.normalize(
            sample_dataframe,
            method="minmax"
        )

        # MinMax 정규화: 값이 0과 1 사이여야 함
        assert result['value'].min() >= 0.0
        assert result['value'].max() <= 1.0

        await preprocessing_service.shutdown()

    @pytest.mark.asyncio
    async def test_standardize_data(
        self,
        preprocessing_service,
        sample_dataframe
    ):
        """데이터 표준화 테스트"""
        await preprocessing_service.initialize()

        result = await preprocessing_service.standardize(
            sample_dataframe
        )

        # 표준화: 평균 ~0, 표준편차 ~1
        mean = result['value'].mean()
        std = result['value'].std()

        assert abs(mean) < 0.1  # 평균이 거의 0
        assert abs(std - 1.0) < 0.1  # 표준편차가 거의 1

        await preprocessing_service.shutdown()

    @pytest.mark.asyncio
    async def test_detrend_data(
        self,
        preprocessing_service,
        sample_dataframe
    ):
        """추세 제거 테스트"""
        await preprocessing_service.initialize()

        result = await preprocessing_service.detrend(
            sample_dataframe,
            method="linear"
        )

        # 추세 제거 후 값이 원본과 달라야 함
        assert not result['value'].equals(sample_dataframe['value'])

        await preprocessing_service.shutdown()

    @pytest.mark.asyncio
    async def test_apply_differencing(
        self,
        preprocessing_service,
        sample_dataframe
    ):
        """차분 테스트"""
        await preprocessing_service.initialize()

        result = await preprocessing_service.apply_differencing(
            sample_dataframe,
            order=1
        )

        # 차분 후 행 수가 1 줄어야 함
        assert len(result) == len(sample_dataframe) - 1

        await preprocessing_service.shutdown()

    @pytest.mark.asyncio
    async def test_log_transform(
        self,
        preprocessing_service,
        sample_dataframe
    ):
        """로그 변환 테스트"""
        await preprocessing_service.initialize()

        # 양수 값만 있는 데이터 생성
        positive_df = sample_dataframe.copy()
        positive_df['value'] = abs(positive_df['value']) + 1

        result = await preprocessing_service.log_transform(
            positive_df
        )

        # 로그 변환 후 값이 원본과 달라야 함
        assert not result['value'].equals(positive_df['value'])

        await preprocessing_service.shutdown()

    @pytest.mark.asyncio
    async def test_moving_average(
        self,
        preprocessing_service,
        sample_dataframe
    ):
        """이동 평균 테스트"""
        await preprocessing_service.initialize()

        result = await preprocessing_service.moving_average(
            sample_dataframe,
            window=7
        )

        # 이동 평균은 원본보다 부드러워야 함 (변동성 감소)
        original_std = sample_dataframe['value'].std()
        smoothed_std = result['value'].std()

        assert smoothed_std < original_std

        await preprocessing_service.shutdown()

    @pytest.mark.asyncio
    async def test_generate_preprocessing_scenarios(
        self,
        preprocessing_service,
        sample_dataframe
    ):
        """전처리 시나리오 생성 테스트"""
        await preprocessing_service.initialize()

        metadata = {
            "domain": "finance",
            "frequency": "daily",
            "has_missing": True,
            "has_outliers": True,
            "trend": "increasing"
        }

        scenarios = await preprocessing_service.generate_preprocessing_scenarios(
            sample_dataframe,
            metadata
        )

        # 4개의 시나리오가 생성되어야 함
        assert len(scenarios) == 4

        # 각 시나리오는 필수 필드를 포함해야 함
        for scenario in scenarios:
            assert "scenario_id" in scenario
            assert "name" in scenario
            assert "pipeline" in scenario
            assert "confidence_score" in scenario

        await preprocessing_service.shutdown()

    @pytest.mark.asyncio
    async def test_execute_pipeline(
        self,
        preprocessing_service,
        sample_dataframe
    ):
        """파이프라인 실행 테스트"""
        await preprocessing_service.initialize()

        pipeline = [
            {
                "step": "missing_value_imputation",
                "params": {"method": "linear"}
            },
            {
                "step": "normalization",
                "params": {"method": "minmax"}
            }
        ]

        result = await preprocessing_service.execute_pipeline(
            sample_dataframe,
            pipeline
        )

        # 결측치가 없어야 함
        assert result['value'].isna().sum() == 0

        # 정규화되어 0-1 사이 값
        assert result['value'].min() >= 0.0
        assert result['value'].max() <= 1.0

        await preprocessing_service.shutdown()
