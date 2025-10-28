"""
시각화 서비스
차트 및 그래프 생성, 이미지 저장을 처리합니다.
"""

from typing import Dict, List, Optional, Any, Tuple
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import io
import base64
from datetime import datetime

from .base_service import BaseService
from ..core.config import settings
from ..core.exceptions import ServiceException


class VisualizationService(BaseService):
    """시각화 서비스"""

    def __init__(self):
        super().__init__()

    async def initialize(self) -> None:
        """서비스 초기화"""
        self._initialized = True
        self._log_info("시각화 서비스가 초기화되었습니다")

    async def health_check(self) -> Dict[str, Any]:
        """헬스 체크"""
        return {
            "status": "healthy",
            "details": "시각화 서비스 정상"
        }

    async def shutdown(self) -> None:
        """서비스 종료"""
        self._initialized = False
        self._log_info("시각화 서비스가 종료되었습니다")

    # ===== 시계열 시각화 =====

    async def plot_time_series(
        self,
        df: pd.DataFrame,
        date_column: str,
        value_columns: List[str],
        title: str = "시계열 데이터",
        **kwargs
    ) -> go.Figure:
        """
        시계열 데이터 플롯

        Args:
            df: 데이터프레임
            date_column: 날짜 컬럼
            value_columns: 값 컬럼 목록
            title: 제목
            **kwargs: 추가 옵션

        Returns:
            Plotly Figure 객체
        """
        try:
            fig = go.Figure()

            for col in value_columns:
                fig.add_trace(go.Scatter(
                    x=df[date_column],
                    y=df[col],
                    mode='lines+markers',
                    name=col,
                    line=dict(width=2),
                    marker=dict(size=4)
                ))

            fig.update_layout(
                title=title,
                xaxis_title="날짜",
                yaxis_title="값",
                hovermode='x unified',
                template="plotly_white",
                height=kwargs.get('height', 500),
                showlegend=True
            )

            self._log_info(f"시계열 플롯 생성 완료: {title}")
            return fig

        except Exception as e:
            self._log_error(f"시계열 플롯 생성 실패: {str(e)}")
            raise ServiceException(f"시계열 플롯 생성 중 오류 발생: {str(e)}")

    async def plot_forecast_with_confidence(
        self,
        historical_dates: List,
        historical_values: List[float],
        forecast_dates: List,
        forecast_values: List[float],
        confidence_intervals: Optional[List[Tuple[float, float]]] = None,
        title: str = "예측 결과"
    ) -> go.Figure:
        """
        신뢰 구간을 포함한 예측 플롯

        Args:
            historical_dates: 과거 날짜
            historical_values: 과거 값
            forecast_dates: 예측 날짜
            forecast_values: 예측 값
            confidence_intervals: 신뢰 구간 [(lower, upper), ...]
            title: 제목

        Returns:
            Plotly Figure 객체
        """
        try:
            fig = go.Figure()

            # 과거 데이터
            fig.add_trace(go.Scatter(
                x=historical_dates,
                y=historical_values,
                mode='lines',
                name='실제값',
                line=dict(color='blue', width=2)
            ))

            # 예측 데이터
            fig.add_trace(go.Scatter(
                x=forecast_dates,
                y=forecast_values,
                mode='lines+markers',
                name='예측값',
                line=dict(color='red', width=2, dash='dash'),
                marker=dict(size=6)
            ))

            # 신뢰 구간
            if confidence_intervals:
                lower_bounds = [ci[0] for ci in confidence_intervals]
                upper_bounds = [ci[1] for ci in confidence_intervals]

                fig.add_trace(go.Scatter(
                    x=forecast_dates + forecast_dates[::-1],
                    y=upper_bounds + lower_bounds[::-1],
                    fill='toself',
                    fillcolor='rgba(255, 0, 0, 0.2)',
                    line=dict(color='rgba(255,255,255,0)'),
                    name='신뢰 구간',
                    showlegend=True
                ))

            fig.update_layout(
                title=title,
                xaxis_title="날짜",
                yaxis_title="값",
                hovermode='x unified',
                template="plotly_white",
                height=500
            )

            self._log_info(f"예측 플롯 생성 완료: {title}")
            return fig

        except Exception as e:
            self._log_error(f"예측 플롯 생성 실패: {str(e)}")
            raise ServiceException(f"예측 플롯 생성 중 오류 발생: {str(e)}")

    async def plot_anomalies(
        self,
        df: pd.DataFrame,
        date_column: str,
        value_column: str,
        anomaly_column: str,
        title: str = "이상치 탐지"
    ) -> go.Figure:
        """
        이상치 탐지 결과 플롯

        Args:
            df: 데이터프레임
            date_column: 날짜 컬럼
            value_column: 값 컬럼
            anomaly_column: 이상치 플래그 컬럼 (True/False)
            title: 제목

        Returns:
            Plotly Figure 객체
        """
        try:
            fig = go.Figure()

            # 정상 데이터
            normal_data = df[~df[anomaly_column]]
            fig.add_trace(go.Scatter(
                x=normal_data[date_column],
                y=normal_data[value_column],
                mode='markers',
                name='정상',
                marker=dict(color='green', size=6, opacity=0.7)
            ))

            # 이상치
            anomaly_data = df[df[anomaly_column]]
            fig.add_trace(go.Scatter(
                x=anomaly_data[date_column],
                y=anomaly_data[value_column],
                mode='markers',
                name='이상치',
                marker=dict(color='red', size=12, symbol='x')
            ))

            fig.update_layout(
                title=title,
                xaxis_title="날짜",
                yaxis_title="값",
                hovermode='x unified',
                template="plotly_white",
                height=500
            )

            self._log_info(f"이상치 플롯 생성 완료: {title}")
            return fig

        except Exception as e:
            self._log_error(f"이상치 플롯 생성 실패: {str(e)}")
            raise ServiceException(f"이상치 플롯 생성 중 오류 발생: {str(e)}")

    # ===== 통계 시각화 =====

    async def plot_distribution(
        self,
        df: pd.DataFrame,
        column: str,
        title: str = "분포"
    ) -> go.Figure:
        """
        데이터 분포 플롯 (히스토그램 + KDE)

        Args:
            df: 데이터프레임
            column: 컬럼명
            title: 제목

        Returns:
            Plotly Figure 객체
        """
        try:
            fig = go.Figure()

            # 히스토그램
            fig.add_trace(go.Histogram(
                x=df[column],
                name='분포',
                nbinsx=30,
                marker=dict(color='skyblue', line=dict(color='black', width=1))
            ))

            fig.update_layout(
                title=f"{title}: {column}",
                xaxis_title=column,
                yaxis_title="빈도",
                template="plotly_white",
                height=400,
                bargap=0.1
            )

            self._log_info(f"분포 플롯 생성 완료: {column}")
            return fig

        except Exception as e:
            self._log_error(f"분포 플롯 생성 실패: {str(e)}")
            raise ServiceException(f"분포 플롯 생성 중 오류 발생: {str(e)}")

    async def plot_correlation_matrix(
        self,
        df: pd.DataFrame,
        columns: Optional[List[str]] = None,
        title: str = "상관관계 행렬"
    ) -> go.Figure:
        """
        상관관계 행렬 히트맵

        Args:
            df: 데이터프레임
            columns: 컬럼 목록 (None이면 모든 숫자 컬럼)
            title: 제목

        Returns:
            Plotly Figure 객체
        """
        try:
            # 숫자 컬럼만 선택
            if columns:
                numeric_df = df[columns]
            else:
                numeric_df = df.select_dtypes(include=[np.number])

            # 상관계수 계산
            corr_matrix = numeric_df.corr()

            fig = go.Figure(data=go.Heatmap(
                z=corr_matrix.values,
                x=corr_matrix.columns,
                y=corr_matrix.columns,
                colorscale='RdBu',
                zmid=0,
                text=corr_matrix.values,
                texttemplate='%{text:.2f}',
                textfont={"size": 10},
                colorbar=dict(title="상관계수")
            ))

            fig.update_layout(
                title=title,
                template="plotly_white",
                height=600,
                width=700
            )

            self._log_info(f"상관관계 행렬 생성 완료")
            return fig

        except Exception as e:
            self._log_error(f"상관관계 행렬 생성 실패: {str(e)}")
            raise ServiceException(f"상관관계 행렬 생성 중 오류 발생: {str(e)}")

    async def plot_seasonal_decomposition(
        self,
        df: pd.DataFrame,
        date_column: str,
        value_column: str,
        title: str = "계절성 분해"
    ) -> go.Figure:
        """
        계절성 분해 플롯 (추세, 계절성, 잔차)

        Args:
            df: 데이터프레임
            date_column: 날짜 컬럼
            value_column: 값 컬럼
            title: 제목

        Returns:
            Plotly Figure 객체
        """
        try:
            from statsmodels.tsa.seasonal import seasonal_decompose

            # 시계열 데이터 준비
            ts = df.set_index(date_column)[value_column]

            # 계절성 분해
            decomposition = seasonal_decompose(ts, model='additive', period=7)

            # 서브플롯 생성
            fig = make_subplots(
                rows=4, cols=1,
                subplot_titles=('원본 데이터', '추세', '계절성', '잔차'),
                vertical_spacing=0.08
            )

            # 원본 데이터
            fig.add_trace(
                go.Scatter(x=ts.index, y=ts.values, mode='lines', name='원본'),
                row=1, col=1
            )

            # 추세
            fig.add_trace(
                go.Scatter(x=decomposition.trend.index, y=decomposition.trend.values, mode='lines', name='추세'),
                row=2, col=1
            )

            # 계절성
            fig.add_trace(
                go.Scatter(x=decomposition.seasonal.index, y=decomposition.seasonal.values, mode='lines', name='계절성'),
                row=3, col=1
            )

            # 잔차
            fig.add_trace(
                go.Scatter(x=decomposition.resid.index, y=decomposition.resid.values, mode='lines', name='잔차'),
                row=4, col=1
            )

            fig.update_layout(
                title=title,
                height=800,
                showlegend=False,
                template="plotly_white"
            )

            self._log_info(f"계절성 분해 플롯 생성 완료")
            return fig

        except Exception as e:
            self._log_error(f"계절성 분해 플롯 생성 실패: {str(e)}")
            raise ServiceException(f"계절성 분해 플롯 생성 중 오류 발생: {str(e)}")

    # ===== 비교 시각화 =====

    async def plot_multiple_scenarios(
        self,
        scenarios: Dict[str, pd.DataFrame],
        date_column: str,
        value_column: str,
        title: str = "시나리오 비교"
    ) -> go.Figure:
        """
        여러 시나리오 비교 플롯

        Args:
            scenarios: {시나리오명: 데이터프레임} 딕셔너리
            date_column: 날짜 컬럼
            value_column: 값 컬럼
            title: 제목

        Returns:
            Plotly Figure 객체
        """
        try:
            fig = go.Figure()

            colors = px.colors.qualitative.Plotly

            for idx, (scenario_name, df) in enumerate(scenarios.items()):
                fig.add_trace(go.Scatter(
                    x=df[date_column],
                    y=df[value_column],
                    mode='lines',
                    name=scenario_name,
                    line=dict(width=2, color=colors[idx % len(colors)])
                ))

            fig.update_layout(
                title=title,
                xaxis_title="날짜",
                yaxis_title="값",
                hovermode='x unified',
                template="plotly_white",
                height=500,
                showlegend=True
            )

            self._log_info(f"시나리오 비교 플롯 생성 완료: {len(scenarios)}개 시나리오")
            return fig

        except Exception as e:
            self._log_error(f"시나리오 비교 플롯 생성 실패: {str(e)}")
            raise ServiceException(f"시나리오 비교 플롯 생성 중 오류 발생: {str(e)}")

    # ===== 이미지 변환 =====

    async def fig_to_base64(self, fig: go.Figure, format: str = "png") -> str:
        """
        Plotly Figure를 Base64 문자열로 변환

        Args:
            fig: Plotly Figure 객체
            format: 이미지 형식 (png, jpg, svg)

        Returns:
            Base64 인코딩된 이미지 문자열
        """
        try:
            # 이미지로 변환
            img_bytes = fig.to_image(format=format)

            # Base64 인코딩
            img_base64 = base64.b64encode(img_bytes).decode('utf-8')

            return f"data:image/{format};base64,{img_base64}"

        except Exception as e:
            self._log_error(f"이미지 변환 실패: {str(e)}")
            raise ServiceException(f"이미지 변환 중 오류 발생: {str(e)}")

    async def fig_to_html(self, fig: go.Figure, include_plotlyjs: bool = True) -> str:
        """
        Plotly Figure를 HTML 문자열로 변환

        Args:
            fig: Plotly Figure 객체
            include_plotlyjs: Plotly.js 포함 여부

        Returns:
            HTML 문자열
        """
        try:
            html_str = fig.to_html(
                include_plotlyjs=include_plotlyjs,
                config={'responsive': True}
            )

            return html_str

        except Exception as e:
            self._log_error(f"HTML 변환 실패: {str(e)}")
            raise ServiceException(f"HTML 변환 중 오류 발생: {str(e)}")

    # ===== 대시보드 생성 =====

    async def create_analysis_dashboard(
        self,
        df: pd.DataFrame,
        date_column: str,
        value_columns: List[str],
        **kwargs
    ) -> Dict[str, go.Figure]:
        """
        종합 분석 대시보드 생성

        Args:
            df: 데이터프레임
            date_column: 날짜 컬럼
            value_columns: 값 컬럼 목록
            **kwargs: 추가 옵션

        Returns:
            {플롯명: Figure} 딕셔너리
        """
        try:
            dashboard = {}

            # 1. 시계열 플롯
            dashboard["time_series"] = await self.plot_time_series(
                df, date_column, value_columns, title="시계열 데이터"
            )

            # 2. 분포 플롯
            for col in value_columns:
                dashboard[f"distribution_{col}"] = await self.plot_distribution(
                    df, col, title=f"{col} 분포"
                )

            # 3. 상관관계 행렬
            if len(value_columns) > 1:
                dashboard["correlation"] = await self.plot_correlation_matrix(
                    df, value_columns, title="상관관계 행렬"
                )

            self._log_info(f"대시보드 생성 완료: {len(dashboard)}개 플롯")
            return dashboard

        except Exception as e:
            self._log_error(f"대시보드 생성 실패: {str(e)}")
            raise ServiceException(f"대시보드 생성 중 오류 발생: {str(e)}")
