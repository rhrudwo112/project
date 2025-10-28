"""
인증 API 테스트
"""

import pytest
from fastapi.testclient import TestClient


class TestAuthAPI:
    """인증 API 테스트 클래스"""

    def test_register_success(self, test_client: TestClient):
        """회원가입 성공 테스트"""
        payload = {
            "email": "newuser@example.com",
            "password": "SecurePass123!",
            "username": "newuser"
        }

        response = test_client.post("/api/v1/auth/register", json=payload)

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    def test_register_duplicate_email(self, test_client: TestClient):
        """중복 이메일 회원가입 실패 테스트"""
        payload = {
            "email": "duplicate@example.com",
            "password": "SecurePass123!",
            "username": "user1"
        }

        # 첫 번째 회원가입
        response1 = test_client.post("/api/v1/auth/register", json=payload)
        assert response1.status_code == 200

        # 두 번째 회원가입 (중복)
        response2 = test_client.post("/api/v1/auth/register", json=payload)
        assert response2.status_code in [400, 409]  # Bad Request or Conflict

    def test_register_invalid_email(self, test_client: TestClient):
        """잘못된 이메일 형식 테스트"""
        payload = {
            "email": "invalid-email",
            "password": "SecurePass123!",
            "username": "user"
        }

        response = test_client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 422  # Validation error

    def test_register_weak_password(self, test_client: TestClient):
        """약한 비밀번호 테스트"""
        payload = {
            "email": "user@example.com",
            "password": "123",  # 너무 짧음
            "username": "user"
        }

        response = test_client.post("/api/v1/auth/register", json=payload)
        # Pydantic 검증 또는 비즈니스 로직 검증
        assert response.status_code in [400, 422]

    def test_login_success(self, test_client: TestClient):
        """로그인 성공 테스트"""
        # 먼저 회원가입
        register_payload = {
            "email": "logintest@example.com",
            "password": "SecurePass123!",
            "username": "loginuser"
        }
        test_client.post("/api/v1/auth/register", json=register_payload)

        # 로그인
        login_payload = {
            "email": "logintest@example.com",
            "password": "SecurePass123!"
        }
        response = test_client.post("/api/v1/auth/login", json=login_payload)

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    def test_login_wrong_password(self, test_client: TestClient):
        """잘못된 비밀번호로 로그인 실패 테스트"""
        # 먼저 회원가입
        register_payload = {
            "email": "wrongpass@example.com",
            "password": "CorrectPass123!",
            "username": "user"
        }
        test_client.post("/api/v1/auth/register", json=register_payload)

        # 잘못된 비밀번호로 로그인
        login_payload = {
            "email": "wrongpass@example.com",
            "password": "WrongPass123!"
        }
        response = test_client.post("/api/v1/auth/login", json=login_payload)

        assert response.status_code == 401  # Unauthorized

    def test_login_nonexistent_user(self, test_client: TestClient):
        """존재하지 않는 사용자 로그인 테스트"""
        login_payload = {
            "email": "nonexistent@example.com",
            "password": "SomePass123!"
        }
        response = test_client.post("/api/v1/auth/login", json=login_payload)

        assert response.status_code == 401

    def test_refresh_token(self, test_client: TestClient):
        """토큰 갱신 테스트"""
        # 회원가입 및 로그인
        register_payload = {
            "email": "refreshtest@example.com",
            "password": "SecurePass123!",
            "username": "refreshuser"
        }
        response = test_client.post("/api/v1/auth/register", json=register_payload)
        tokens = response.json()

        # 토큰 갱신
        refresh_payload = {
            "refresh_token": tokens["refresh_token"]
        }
        response = test_client.post("/api/v1/auth/refresh", json=refresh_payload)

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data

    def test_get_current_user(self, test_client: TestClient, auth_headers: dict):
        """현재 사용자 정보 조회 테스트"""
        response = test_client.get("/api/v1/auth/me", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert "user_id" in data
        assert "email" in data

    def test_get_current_user_without_token(self, test_client: TestClient):
        """토큰 없이 사용자 정보 조회 시도"""
        response = test_client.get("/api/v1/auth/me")

        assert response.status_code == 401  # Unauthorized
