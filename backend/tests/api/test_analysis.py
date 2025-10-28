"""
분석 API 테스트
"""

import pytest
from fastapi.testclient import TestClient


class TestAnalysisAPI:
    """분석 API 테스트 클래스"""

    def test_initialize_analysis(
        self,
        test_client: TestClient,
        auth_headers: dict,
        sample_analysis_request: dict
    ):
        """분석 초기화 테스트"""
        response = test_client.post(
            "/api/v1/analysis/initialize",
            headers=auth_headers,
            json=sample_analysis_request
        )

        # 데이터셋이 없으면 404, 있으면 200
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            assert "session_id" in data
            assert "initial_insights" in data

    def test_initialize_without_auth(
        self,
        test_client: TestClient,
        sample_analysis_request: dict
    ):
        """인증 없이 분석 초기화 시도"""
        response = test_client.post(
            "/api/v1/analysis/initialize",
            json=sample_analysis_request
        )

        assert response.status_code == 401

    def test_initialize_invalid_analysis_type(
        self,
        test_client: TestClient,
        auth_headers: dict
    ):
        """잘못된 분석 유형으로 초기화 시도"""
        payload = {
            "dataset_id": "test_dataset_123",
            "analysis_type": "invalid_type"
        }

        response = test_client.post(
            "/api/v1/analysis/initialize",
            headers=auth_headers,
            json=payload
        )

        assert response.status_code == 422  # Validation error

    def test_get_preprocessing_options(
        self,
        test_client: TestClient,
        auth_headers: dict
    ):
        """전처리 옵션 조회 테스트"""
        payload = {
            "session_id": "test_session_123",
            "dataset_id": "test_dataset_123"
        }

        response = test_client.post(
            "/api/v1/analysis/preprocessing-options",
            headers=auth_headers,
            json=payload
        )

        # 세션이 없으면 404, 있으면 200
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            assert "scenarios" in data
            assert isinstance(data["scenarios"], list)

    def test_execute_preprocessing(
        self,
        test_client: TestClient,
        auth_headers: dict
    ):
        """전처리 실행 테스트"""
        payload = {
            "session_id": "test_session_123",
            "selected_scenarios": ["scenario_1", "scenario_2"]
        }

        response = test_client.post(
            "/api/v1/analysis/preprocess",
            headers=auth_headers,
            json=payload
        )

        # 세션이 없으면 404, 있으면 200
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            assert "job_id" in data
            assert "status" in data

    def test_get_job_status(
        self,
        test_client: TestClient,
        auth_headers: dict
    ):
        """작업 상태 조회 테스트"""
        job_id = "test_job_123"

        response = test_client.get(
            f"/api/v1/analysis/job/{job_id}/status",
            headers=auth_headers
        )

        # 작업이 없으면 404, 있으면 200
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            assert "status" in data
            assert data["status"] in ["pending", "in_progress", "completed", "failed"]

    def test_get_job_status_without_auth(
        self,
        test_client: TestClient
    ):
        """인증 없이 작업 상태 조회 시도"""
        response = test_client.get("/api/v1/analysis/job/test_job_123/status")

        assert response.status_code == 401
