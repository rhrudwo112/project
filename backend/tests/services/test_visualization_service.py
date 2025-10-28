"""
시각화 서비스 테스트
"""

import pytest
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from app.services.visualization_service import VisualizationService


@pytest.fixture
def visualization_service():
    """시각화 서비스 인스턴스"""
    return VisualizationService()


@pytest.fixture
def sample_time_series_df():
    """샘플 시계열 데이터프레임"""
    dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
    values = np.random.randn(100).cumsum() + 100

    return pd.DataFrame({
        'date': dates,
        'value': values
    })


class TestVisualizationService:
    """시각화 서비스 테스트 클래스"""

    @pytest.mark.asyncio
    async def test_service_initialization(self, visualization_service):
        """서비스 초기화 테스트"""
        await visualization_service.initialize()

        health = await visualization_service.health_check()
        assert health["status"] == "healthy"

        await visualization_service.shutdown()

    @pytest.mark.asyncio
    async def test_plot_time_series(
        self,
        visualization_service,
        sample_time_series_df
    ):
        """시계열 플롯 생성 테스트"""
        await visualization_service.initialize()

        fig = await visualization_service.plot_time_series(
            sample_time_series_df,
            date_column='date',
            value_columns=['value'],
            title="테스트 시계열"
        )

        assert isinstance(fig, go.Figure)
        assert len(fig.data) == 1  # 1개의 trace

        await visualization_service.shutdown()

    @pytest.mark.asyncio
    async def test_plot_forecast_with_confidence(
        self,
        visualization_service
    ):
        """예측 플롯 생성 테스트"""
        await visualization_service.initialize()

        historical_dates = pd.date_range(start='2024-01-01', periods=50, freq='D')
        historical_values = list(np.random.randn(50).cumsum() + 100)

        forecast_dates = pd.date_range(start='2024-02-20', periods=30, freq='D')
        forecast_values = list(np.random.randn(30).cumsum() + 105)

        confidence_intervals = [(v - 2, v + 2) for v in forecast_values]

        fig = await visualization_service.plot_forecast_with_confidence(
            historical_dates=list(historical_dates),
            historical_values=historical_values,
            forecast_dates=list(forecast_dates),
            forecast_values=forecast_values,
            confidence_intervals=confidence_intervals
        )

        assert isinstance(fig, go.Figure)
        assert len(fig.data) == 3  # 실제값, 예측값, 신뢰구간

        await visualization_service.shutdown()

    @pytest.mark.asyncio
    async def test_plot_anomalies(
        self,
        visualization_service,
        sample_time_series_df
    ):
        """이상치 플롯 생성 테스트"""
        await visualization_service.initialize()

        # 이상치 플래그 추가
        sample_time_series_df['is_anomaly'] = False
        sample_time_series_df.loc[10, 'is_anomaly'] = True
        sample_time_series_df.loc[50, 'is_anomaly'] = True

        fig = await visualization_service.plot_anomalies(
            sample_time_series_df,
            date_column='date',
            value_column='value',
            anomaly_column='is_anomaly'
        )

        assert isinstance(fig, go.Figure)
        assert len(fig.data) == 2  # 정상, 이상치

        await visualization_service.shutdown()

    @pytest.mark.asyncio
    async def test_plot_distribution(
        self,
        visualization_service,
        sample_time_series_df
    ):
        """분포 플롯 생성 테스트"""
        await visualization_service.initialize()

        fig = await visualization_service.plot_distribution(
            sample_time_series_df,
            column='value'
        )

        assert isinstance(fig, go.Figure)
        assert len(fig.data) >= 1  # 최소 1개 trace

        await visualization_service.shutdown()

    @pytest.mark.asyncio
    async def test_plot_correlation_matrix(
        self,
        visualization_service
    ):
        """상관관계 행렬 플롯 테스트"""
        await visualization_service.initialize()

        # 다중 컬럼 데이터 생성
        df = pd.DataFrame({
            'col1': np.random.randn(100),
            'col2': np.random.randn(100),
            'col3': np.random.randn(100)
        })

        fig = await visualization_service.plot_correlation_matrix(df)

        assert isinstance(fig, go.Figure)

        await visualization_service.shutdown()

    @pytest.mark.asyncio
    async def test_plot_multiple_scenarios(
        self,
        visualization_service
    ):
        """다중 시나리오 비교 플롯 테스트"""
        await visualization_service.initialize()

        dates = pd.date_range(start='2024-01-01', periods=50, freq='D')

        scenarios = {
            "시나리오 1": pd.DataFrame({
                'date': dates,
                'value': np.random.randn(50).cumsum() + 100
            }),
            "시나리오 2": pd.DataFrame({
                'date': dates,
                'value': np.random.randn(50).cumsum() + 105
            })
        }

        fig = await visualization_service.plot_multiple_scenarios(
            scenarios,
            date_column='date',
            value_column='value'
        )

        assert isinstance(fig, go.Figure)
        assert len(fig.data) == 2  # 2개 시나리오

        await visualization_service.shutdown()

    @pytest.mark.asyncio
    async def test_fig_to_html(
        self,
        visualization_service,
        sample_time_series_df
    ):
        """Figure를 HTML로 변환 테스트"""
        await visualization_service.initialize()

        fig = await visualization_service.plot_time_series(
            sample_time_series_df,
            date_column='date',
            value_columns=['value']
        )

        html_str = await visualization_service.fig_to_html(fig)

        assert isinstance(html_str, str)
        assert len(html_str) > 0
        assert '<div' in html_str  # HTML 태그 포함

        await visualization_service.shutdown()

    @pytest.mark.asyncio
    async def test_create_analysis_dashboard(
        self,
        visualization_service,
        sample_time_series_df
    ):
        """분석 대시보드 생성 테스트"""
        await visualization_service.initialize()

        dashboard = await visualization_service.create_analysis_dashboard(
            sample_time_series_df,
            date_column='date',
            value_columns=['value']
        )

        assert isinstance(dashboard, dict)
        assert "time_series" in dashboard
        assert "distribution_value" in dashboard

        # 모든 플롯이 Figure 객체여야 함
        for key, fig in dashboard.items():
            assert isinstance(fig, go.Figure)

        await visualization_service.shutdown()
