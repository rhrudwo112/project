"""
데이터 관리 API 테스트
"""

import pytest
from fastapi.testclient import TestClient
from io import BytesIO


class TestDataAPI:
    """데이터 API 테스트 클래스"""

    def test_upload_csv_success(
        self,
        test_client: TestClient,
        auth_headers: dict,
        sample_csv_data: bytes
    ):
        """CSV 파일 업로드 성공 테스트"""
        files = {
            "file": ("test_data.csv", BytesIO(sample_csv_data), "text/csv")
        }
        data = {
            "name": "Test Dataset",
            "domain": "finance",
            "frequency": "daily"
        }

        response = test_client.post(
            "/api/v1/data/upload",
            headers={"Authorization": auth_headers["Authorization"]},
            files=files,
            data=data
        )

        assert response.status_code == 200
        result = response.json()
        assert "dataset_id" in result
        assert result["status"] == "uploaded"

    def test_upload_without_auth(
        self,
        test_client: TestClient,
        sample_csv_data: bytes
    ):
        """인증 없이 업로드 시도"""
        files = {
            "file": ("test_data.csv", BytesIO(sample_csv_data), "text/csv")
        }
        data = {
            "name": "Test Dataset",
            "domain": "finance",
            "frequency": "daily"
        }

        response = test_client.post(
            "/api/v1/data/upload",
            files=files,
            data=data
        )

        assert response.status_code == 401

    def test_upload_invalid_file_type(
        self,
        test_client: TestClient,
        auth_headers: dict
    ):
        """잘못된 파일 형식 업로드 테스트"""
        invalid_data = b"This is not a valid CSV or Excel file"
        files = {
            "file": ("test_data.txt", BytesIO(invalid_data), "text/plain")
        }
        data = {
            "name": "Invalid Dataset",
            "domain": "finance",
            "frequency": "daily"
        }

        response = test_client.post(
            "/api/v1/data/upload",
            headers={"Authorization": auth_headers["Authorization"]},
            files=files,
            data=data
        )

        assert response.status_code in [400, 422]

    def test_upload_empty_file(
        self,
        test_client: TestClient,
        auth_headers: dict
    ):
        """빈 파일 업로드 테스트"""
        files = {
            "file": ("empty.csv", BytesIO(b""), "text/csv")
        }
        data = {
            "name": "Empty Dataset",
            "domain": "finance",
            "frequency": "daily"
        }

        response = test_client.post(
            "/api/v1/data/upload",
            headers={"Authorization": auth_headers["Authorization"]},
            files=files,
            data=data
        )

        assert response.status_code in [400, 422]

    def test_get_dataset_list(
        self,
        test_client: TestClient,
        auth_headers: dict
    ):
        """데이터셋 목록 조회 테스트"""
        response = test_client.get(
            "/api/v1/data/",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_get_dataset_by_id(
        self,
        test_client: TestClient,
        auth_headers: dict,
        sample_csv_data: bytes
    ):
        """특정 데이터셋 조회 테스트"""
        # 먼저 데이터셋 업로드
        files = {
            "file": ("test_data.csv", BytesIO(sample_csv_data), "text/csv")
        }
        data = {
            "name": "Test Dataset for Get",
            "domain": "finance",
            "frequency": "daily"
        }

        upload_response = test_client.post(
            "/api/v1/data/upload",
            headers={"Authorization": auth_headers["Authorization"]},
            files=files,
            data=data
        )

        dataset_id = upload_response.json()["dataset_id"]

        # 데이터셋 조회
        response = test_client.get(
            f"/api/v1/data/{dataset_id}",
            headers=auth_headers
        )

        assert response.status_code == 200
        result = response.json()
        assert result["dataset_id"] == dataset_id

    def test_get_nonexistent_dataset(
        self,
        test_client: TestClient,
        auth_headers: dict
    ):
        """존재하지 않는 데이터셋 조회"""
        response = test_client.get(
            "/api/v1/data/nonexistent_id_123",
            headers=auth_headers
        )

        assert response.status_code == 404

    def test_delete_dataset(
        self,
        test_client: TestClient,
        auth_headers: dict,
        sample_csv_data: bytes
    ):
        """데이터셋 삭제 테스트"""
        # 먼저 데이터셋 업로드
        files = {
            "file": ("test_data.csv", BytesIO(sample_csv_data), "text/csv")
        }
        data = {
            "name": "Test Dataset for Delete",
            "domain": "finance",
            "frequency": "daily"
        }

        upload_response = test_client.post(
            "/api/v1/data/upload",
            headers={"Authorization": auth_headers["Authorization"]},
            files=files,
            data=data
        )

        dataset_id = upload_response.json()["dataset_id"]

        # 데이터셋 삭제
        response = test_client.delete(
            f"/api/v1/data/{dataset_id}",
            headers=auth_headers
        )

        assert response.status_code == 200

        # 삭제된 데이터셋 조회 시도
        get_response = test_client.get(
            f"/api/v1/data/{dataset_id}",
            headers=auth_headers
        )
        assert get_response.status_code == 404

    def test_delete_dataset_without_auth(
        self,
        test_client: TestClient
    ):
        """인증 없이 데이터셋 삭제 시도"""
        response = test_client.delete("/api/v1/data/some_dataset_id")

        assert response.status_code == 401
