"""
보안 관련 유틸리티 모듈
JWT 토큰 생성/검증, 비밀번호 해싱 등을 처리합니다.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .config import settings


# 비밀번호 해싱 컨텍스트
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTP Bearer 토큰 스키마
security = HTTPBearer()


class SecurityUtils:
    """보안 유틸리티 클래스"""

    @staticmethod
    def hash_password(password: str) -> str:
        """비밀번호 해싱"""
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """비밀번호 검증"""
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def create_access_token(
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        액세스 토큰 생성

        Args:
            data: 토큰에 포함할 데이터 (user_id, email 등)
            expires_delta: 만료 시간 (기본값: 설정에서 가져옴)

        Returns:
            JWT 액세스 토큰
        """
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
            )

        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access"
        })

        encoded_jwt = jwt.encode(
            to_encode,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )

        return encoded_jwt

    @staticmethod
    def create_refresh_token(
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        리프레시 토큰 생성

        Args:
            data: 토큰에 포함할 데이터
            expires_delta: 만료 시간 (기본값: 설정에서 가져옴)

        Returns:
            JWT 리프레시 토큰
        """
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                days=settings.REFRESH_TOKEN_EXPIRE_DAYS
            )

        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh"
        })

        encoded_jwt = jwt.encode(
            to_encode,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )

        return encoded_jwt

    @staticmethod
    def decode_token(token: str) -> Dict[str, Any]:
        """
        토큰 디코딩 및 검증

        Args:
            token: JWT 토큰

        Returns:
            토큰 페이로드

        Raises:
            HTTPException: 토큰이 유효하지 않은 경우
        """
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )
            return payload

        except JWTError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="토큰을 검증할 수 없습니다",
                headers={"WWW-Authenticate": "Bearer"},
            )

    @staticmethod
    def verify_token_type(payload: Dict[str, Any], expected_type: str) -> bool:
        """
        토큰 타입 검증

        Args:
            payload: 토큰 페이로드
            expected_type: 예상 토큰 타입 ('access' 또는 'refresh')

        Returns:
            검증 성공 여부
        """
        token_type = payload.get("type")
        return token_type == expected_type


# 의존성 주입용 함수들

async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    """
    현재 사용자 ID 추출 (의존성 주입용)

    Args:
        credentials: HTTP Bearer 인증 정보

    Returns:
        사용자 ID

    Raises:
        HTTPException: 인증 실패 시
    """
    token = credentials.credentials
    payload = SecurityUtils.decode_token(token)

    # 액세스 토큰인지 확인
    if not SecurityUtils.verify_token_type(payload, "access"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="액세스 토큰이 필요합니다",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("user_id")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="토큰에 사용자 정보가 없습니다",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user_id


async def verify_refresh_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """
    리프레시 토큰 검증 (의존성 주입용)

    Args:
        credentials: HTTP Bearer 인증 정보

    Returns:
        토큰 페이로드

    Raises:
        HTTPException: 검증 실패 시
    """
    token = credentials.credentials
    payload = SecurityUtils.decode_token(token)

    # 리프레시 토큰인지 확인
    if not SecurityUtils.verify_token_type(payload, "refresh"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="리프레시 토큰이 필요합니다",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload


# API Key 검증 (향후 확장용)
class APIKeyValidator:
    """API Key 검증 클래스"""

    @staticmethod
    async def validate_api_key(api_key: str) -> bool:
        """
        API Key 검증

        Args:
            api_key: API 키

        Returns:
            검증 성공 여부
        """
        # TODO: 실제 API Key 검증 로직 구현
        return True
