"""
pytest 설정 및 공통 픽스처
"""

import pytest
import asyncio
from typing import AsyncGenerator, Generator
from httpx import AsyncClient
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.core.security import SecurityUtils


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """이벤트 루프 픽스처"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def test_client() -> TestClient:
    """동기 테스트 클라이언트"""
    return TestClient(app)


@pytest.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """비동기 테스트 클라이언트"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.fixture
def test_user_token() -> str:
    """테스트용 JWT 토큰"""
    test_user_data = {
        "user_id": "test_user_123",
        "email": "test@example.com"
    }
    return SecurityUtils.create_access_token(test_user_data)


@pytest.fixture
def auth_headers(test_user_token: str) -> dict:
    """인증 헤더"""
    return {
        "Authorization": f"Bearer {test_user_token}",
        "Content-Type": "application/json"
    }


@pytest.fixture
def sample_dataset_metadata() -> dict:
    """샘플 데이터셋 메타데이터"""
    return {
        "name": "Test Dataset",
        "domain": "finance",
        "frequency": "daily",
        "description": "테스트용 데이터셋"
    }


@pytest.fixture
def sample_csv_data() -> bytes:
    """샘플 CSV 데이터"""
    csv_content = """date,value
2024-01-01,100.5
2024-01-02,102.3
2024-01-03,99.8
2024-01-04,101.2
2024-01-05,103.5
"""
    return csv_content.encode('utf-8')


@pytest.fixture
def sample_analysis_request() -> dict:
    """샘플 분석 요청"""
    return {
        "dataset_id": "test_dataset_123",
        "analysis_type": "forecasting"
    }


@pytest.fixture
def sample_preprocessing_scenario() -> dict:
    """샘플 전처리 시나리오"""
    return {
        "scenario_id": "scenario_1",
        "name": "기본 전처리",
        "pipeline": [
            {
                "step": "missing_value_imputation",
                "params": {"method": "linear"}
            },
            {
                "step": "normalization",
                "params": {"method": "minmax"}
            }
        ],
        "confidence_score": 0.85
    }


@pytest.fixture
def sample_forecast_request() -> dict:
    """샘플 예측 요청"""
    return {
        "preprocessed_data_id": "preprocessed_123",
        "horizon": 30,
        "confidence_level": 0.95,
        "include_intervals": True
    }


# 환경 변수 오버라이드
@pytest.fixture(autouse=True)
def override_settings():
    """테스트용 설정 오버라이드"""
    original_env = settings.ENVIRONMENT
    settings.ENVIRONMENT = "testing"

    yield

    settings.ENVIRONMENT = original_env
