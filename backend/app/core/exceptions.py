"""
커스텀 예외 및 예외 핸들러 모듈
애플리케이션 전반에서 사용되는 예외를 정의하고 처리합니다.
"""

from typing import Any, Dict, Optional
from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from datetime import datetime
import traceback
import uuid


class BaseAPIException(HTTPException):
    """기본 API 예외 클래스"""

    def __init__(
        self,
        status_code: int,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        error_code: Optional[str] = None
    ):
        self.status_code = status_code
        self.message = message
        self.details = details or {}
        self.error_code = error_code or "API_ERROR"
        super().__init__(status_code=status_code, detail=message)


# 인증 관련 예외

class AuthenticationException(BaseAPIException):
    """인증 실패 예외"""

    def __init__(self, message: str = "인증에 실패했습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            message=message,
            details=details,
            error_code="AUTH_FAILED"
        )


class AuthorizationException(BaseAPIException):
    """권한 없음 예외"""

    def __init__(self, message: str = "접근 권한이 없습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            message=message,
            details=details,
            error_code="FORBIDDEN"
        )


class TokenExpiredException(BaseAPIException):
    """토큰 만료 예외"""

    def __init__(self, message: str = "토큰이 만료되었습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            message=message,
            details=details,
            error_code="TOKEN_EXPIRED"
        )


# 데이터 관련 예외

class DataNotFoundException(BaseAPIException):
    """데이터를 찾을 수 없음 예외"""

    def __init__(self, message: str = "요청한 데이터를 찾을 수 없습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            message=message,
            details=details,
            error_code="DATA_NOT_FOUND"
        )


class DataValidationException(BaseAPIException):
    """데이터 검증 실패 예외"""

    def __init__(self, message: str = "데이터 검증에 실패했습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            message=message,
            details=details,
            error_code="VALIDATION_ERROR"
        )


class DataUploadException(BaseAPIException):
    """데이터 업로드 실패 예외"""

    def __init__(self, message: str = "데이터 업로드에 실패했습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            message=message,
            details=details,
            error_code="UPLOAD_FAILED"
        )


# 서비스 관련 예외

class ServiceException(BaseAPIException):
    """서비스 처리 실패 예외"""

    def __init__(self, message: str = "서비스 처리 중 오류가 발생했습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message=message,
            details=details,
            error_code="SERVICE_ERROR"
        )


class LLMServiceException(ServiceException):
    """LLM 서비스 예외"""

    def __init__(self, message: str = "LLM 서비스 오류가 발생했습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, details=details)
        self.error_code = "LLM_SERVICE_ERROR"


class RAGServiceException(ServiceException):
    """RAG 서비스 예외"""

    def __init__(self, message: str = "RAG 서비스 오류가 발생했습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, details=details)
        self.error_code = "RAG_SERVICE_ERROR"


class MOMENTServiceException(ServiceException):
    """MOMENT 모델 서비스 예외"""

    def __init__(self, message: str = "MOMENT 모델 처리 중 오류가 발생했습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, details=details)
        self.error_code = "MOMENT_SERVICE_ERROR"


class FineTuningException(ServiceException):
    """Fine-tuning 서비스 예외"""

    def __init__(self, message: str = "Fine-tuning 중 오류가 발생했습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, details=details)
        self.error_code = "FINETUNING_ERROR"


class ModelNotFoundException(BaseAPIException):
    """모델을 찾을 수 없음 예외"""

    def __init__(self, message: str = "요청한 모델을 찾을 수 없습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            message=message,
            details=details,
            error_code="MODEL_NOT_FOUND"
        )


class AgentServiceException(ServiceException):
    """AI Agent 서비스 예외"""

    def __init__(self, message: str = "AI Agent 처리 중 오류가 발생했습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, details=details)
        self.error_code = "AGENT_SERVICE_ERROR"


# Rate Limiting 예외

class RateLimitException(BaseAPIException):
    """Rate Limit 초과 예외"""

    def __init__(self, message: str = "요청 한도를 초과했습니다", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            message=message,
            details=details,
            error_code="RATE_LIMIT_EXCEEDED"
        )


# 예외 핸들러

async def base_api_exception_handler(request: Request, exc: BaseAPIException) -> JSONResponse:
    """
    BaseAPIException 핸들러

    Args:
        request: FastAPI Request 객체
        exc: BaseAPIException 인스턴스

    Returns:
        JSONResponse
    """
    request_id = str(uuid.uuid4())

    # 상세 로깅 (모든 API 예외에 대해)
    print(f"\n{'='*60}")
    print(f"❌ API Exception ({exc.status_code})")
    print(f"{'='*60}")
    print(f"Request ID: {request_id}")
    print(f"URL: {request.method} {request.url.path}")
    print(f"Error Code: {exc.error_code}")
    print(f"Message: {exc.message}")
    if exc.details:
        print(f"Details:")
        for key, value in exc.details.items():
            print(f"  - {key}: {value}")
    print(f"{'='*60}\n")

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "message": exc.message,
            "details": exc.details,
            "timestamp": datetime.utcnow().isoformat(),
            "request_id": request_id,
            "path": str(request.url)
        }
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """
    Pydantic 검증 오류 핸들러

    Args:
        request: FastAPI Request 객체
        exc: RequestValidationError 인스턴스

    Returns:
        JSONResponse
    """
    request_id = str(uuid.uuid4())

    # 검증 오류 상세 정보 추출
    errors = []

    # 상세 로깅 (422 에러 디버깅용)
    print(f"\n{'='*60}")
    print(f"❌ 422 Validation Error")
    print(f"{'='*60}")
    print(f"Request ID: {request_id}")
    print(f"URL: {request.method} {request.url.path}")
    print(f"Errors:")

    for error in exc.errors():
        field_path = " → ".join(str(loc) for loc in error["loc"])
        error_detail = {
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        }

        # 추가 정보가 있으면 포함
        if "input" in error:
            error_detail["input"] = error["input"]
        if "ctx" in error:
            error_detail["context"] = error["ctx"]

        errors.append(error_detail)

        # 로그 출력
        print(f"  - Field: {field_path}")
        print(f"    Type: {error['type']}")
        print(f"    Message: {error['msg']}")
        if "input" in error:
            print(f"    Input: {error['input']}")
        if "ctx" in error:
            print(f"    Context: {error['ctx']}")

    print(f"{'='*60}\n")

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "VALIDATION_ERROR",
            "message": "입력 데이터 검증에 실패했습니다",
            "details": {"validation_errors": errors},
            "timestamp": datetime.utcnow().isoformat(),
            "request_id": request_id,
            "path": str(request.url)
        }
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    일반 예외 핸들러 (예상하지 못한 오류)

    Args:
        request: FastAPI Request 객체
        exc: Exception 인스턴스

    Returns:
        JSONResponse
    """
    request_id = str(uuid.uuid4())

    # 에러 로그 기록 (프로덕션에서는 Sentry 등으로 전송)
    error_traceback = traceback.format_exc()
    print(f"[ERROR] Request ID: {request_id}")
    print(f"[ERROR] Path: {request.url}")
    print(f"[ERROR] Exception: {str(exc)}")
    print(f"[ERROR] Traceback:\n{error_traceback}")

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "message": "서버 내부 오류가 발생했습니다",
            "details": {
                "error_type": type(exc).__name__,
                # 프로덕션에서는 상세 오류 메시지를 숨김
                "error_message": str(exc) if request.app.state.settings.is_development else None
            },
            "timestamp": datetime.utcnow().isoformat(),
            "request_id": request_id,
            "path": str(request.url)
        }
    )


def register_exception_handlers(app):
    """
    예외 핸들러 등록

    Args:
        app: FastAPI 애플리케이션 인스턴스
    """
    app.add_exception_handler(BaseAPIException, base_api_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
