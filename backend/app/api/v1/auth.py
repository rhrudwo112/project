"""
인증 API 엔드포인트
사용자 등록, 로그인, 토큰 갱신을 처리합니다.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from datetime import datetime
import uuid

from ...models.dto import (
    UserRegisterRequest,
    UserLoginRequest,
    TokenRefreshRequest,
    AuthResponse,
    TokenRefreshResponse
)
from ...models.schemas import User, APIUsage, SubscriptionTier
from ...core.security import SecurityUtils, verify_refresh_token, get_current_user_id
from ...core.exceptions import (
    AuthenticationException,
    DataValidationException
)

router = APIRouter()


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: Request,
    user_request: UserRegisterRequest
):
    """
    사용자 등록

    새로운 사용자를 등록하고 JWT 토큰을 발급합니다.

    Args:
        user_request: 사용자 등록 요청 데이터

    Returns:
        AuthResponse: 사용자 ID 및 JWT 토큰

    Raises:
        DataValidationException: 이미 존재하는 이메일인 경우
    """
    firebase_service = request.app.state.firebase_service

    # 이메일 중복 확인
    existing_user = await firebase_service.get_user_by_email(user_request.email)
    if existing_user:
        raise DataValidationException(
            message="이미 사용 중인 이메일입니다",
            details={"email": user_request.email}
        )

    # 비밀번호 해싱
    hashed_password = SecurityUtils.hash_password(user_request.password)

    # 새 사용자 생성
    user_id = str(uuid.uuid4())
    new_user = User(
        user_id=user_id,
        email=user_request.email,
        hashed_password=hashed_password,
        organization=user_request.organization,
        created_at=datetime.utcnow(),
        subscription_tier=SubscriptionTier.FREE,
        api_usage=APIUsage()
    )

    # Firebase에 저장
    await firebase_service.create_user(new_user)

    # JWT 토큰 생성
    token_data = {
        "user_id": user_id,
        "email": user_request.email
    }

    access_token = SecurityUtils.create_access_token(token_data)
    refresh_token = SecurityUtils.create_refresh_token(token_data)

    return AuthResponse(
        user_id=user_id,
        access_token=access_token,
        refresh_token=refresh_token
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    request: Request,
    login_request: UserLoginRequest
):
    """
    사용자 로그인

    이메일과 비밀번호로 인증하고 JWT 토큰을 발급합니다.

    Args:
        login_request: 로그인 요청 데이터

    Returns:
        AuthResponse: 사용자 ID 및 JWT 토큰

    Raises:
        AuthenticationException: 인증 실패 시
    """
    firebase_service = request.app.state.firebase_service

    # 사용자 조회
    user = await firebase_service.get_user_by_email(login_request.email)
    if not user:
        raise AuthenticationException(
            message="이메일 또는 비밀번호가 올바르지 않습니다"
        )

    # 비밀번호 검증
    if not SecurityUtils.verify_password(login_request.password, user.hashed_password):
        raise AuthenticationException(
            message="이메일 또는 비밀번호가 올바르지 않습니다"
        )

    # 활성 사용자 확인
    if not user.is_active:
        raise AuthenticationException(
            message="비활성화된 계정입니다"
        )

    # 마지막 로그인 시간 업데이트
    await firebase_service.update_user_login(user.user_id)

    # JWT 토큰 생성
    token_data = {
        "user_id": user.user_id,
        "email": user.email
    }

    access_token = SecurityUtils.create_access_token(token_data)
    refresh_token = SecurityUtils.create_refresh_token(token_data)

    return AuthResponse(
        user_id=user.user_id,
        access_token=access_token,
        refresh_token=refresh_token
    )


@router.post("/refresh", response_model=TokenRefreshResponse)
async def refresh_token(
    payload: dict = Depends(verify_refresh_token)
):
    """
    토큰 갱신

    리프레시 토큰을 사용하여 새로운 액세스 토큰을 발급합니다.

    Args:
        payload: 검증된 리프레시 토큰 페이로드 (의존성 주입)

    Returns:
        TokenRefreshResponse: 새로운 액세스 토큰

    Raises:
        AuthenticationException: 토큰 검증 실패 시
    """
    # 토큰 데이터 추출
    user_id = payload.get("user_id")
    email = payload.get("email")

    if not user_id or not email:
        raise AuthenticationException(
            message="유효하지 않은 토큰입니다"
        )

    # 새 액세스 토큰 생성
    token_data = {
        "user_id": user_id,
        "email": email
    }

    access_token = SecurityUtils.create_access_token(token_data)

    return TokenRefreshResponse(
        access_token=access_token
    )


@router.get("/me")
async def get_current_user_info(
    request: Request,
    user_id: str = Depends(get_current_user_id)
):
    """
    현재 사용자 정보 조회

    JWT 토큰으로 인증된 사용자의 정보를 반환합니다.

    Args:
        user_id: 현재 사용자 ID (의존성 주입)

    Returns:
        Dict: 사용자 정보

    Raises:
        AuthenticationException: 사용자를 찾을 수 없는 경우
    """
    firebase_service = request.app.state.firebase_service

    user = await firebase_service.get_user(user_id)
    if not user:
        raise AuthenticationException(
            message="사용자를 찾을 수 없습니다"
        )

    # 민감한 정보 제외하고 반환
    return {
        "user_id": user.user_id,
        "email": user.email,
        "organization": user.organization,
        "subscription_tier": user.subscription_tier,
        "api_usage": user.api_usage.model_dump(),
        "created_at": user.created_at.isoformat(),
        "last_login": user.last_login.isoformat() if user.last_login else None
    }
