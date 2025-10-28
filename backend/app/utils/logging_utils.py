"""
로깅 유틸리티 모듈
구조화된 로깅을 위한 헬퍼 함수들
"""

from typing import Any, Dict, Optional
from loguru import logger
import time
from functools import wraps


def log_function_call(
    log_level: str = "INFO",
    log_args: bool = False,
    log_result: bool = False
):
    """
    함수 호출 로깅 데코레이터

    Args:
        log_level: 로그 레벨 ("DEBUG", "INFO", "WARNING", "ERROR")
        log_args: 함수 인자를 로깅할지 여부
        log_result: 함수 결과를 로깅할지 여부

    Example:
        ```python
        @log_function_call(log_args=True, log_result=True)
        async def process_data(data_id: str):
            ...
        ```
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            func_name = func.__qualname__
            start_time = time.time()

            log_msg = f"[{func_name}] 호출"
            if log_args:
                log_msg += f" - args: {args}, kwargs: {kwargs}"

            logger.log(log_level, log_msg)

            try:
                result = await func(*args, **kwargs)
                elapsed = time.time() - start_time

                log_msg = f"[{func_name}] 완료 ({elapsed:.2f}초)"
                if log_result:
                    log_msg += f" - result: {result}"

                logger.log(log_level, log_msg)
                return result

            except Exception as e:
                elapsed = time.time() - start_time
                logger.error(f"[{func_name}] 실패 ({elapsed:.2f}초): {str(e)}")
                raise

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            func_name = func.__qualname__
            start_time = time.time()

            log_msg = f"[{func_name}] 호출"
            if log_args:
                log_msg += f" - args: {args}, kwargs: {kwargs}"

            logger.log(log_level, log_msg)

            try:
                result = func(*args, **kwargs)
                elapsed = time.time() - start_time

                log_msg = f"[{func_name}] 완료 ({elapsed:.2f}초)"
                if log_result:
                    log_msg += f" - result: {result}"

                logger.log(log_level, log_msg)
                return result

            except Exception as e:
                elapsed = time.time() - start_time
                logger.error(f"[{func_name}] 실패 ({elapsed:.2f}초): {str(e)}")
                raise

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


class StructuredLogger:
    """
    구조화된 로깅을 위한 헬퍼 클래스

    Example:
        ```python
        log = StructuredLogger("DataService")
        log.info("데이터 처리 시작", dataset_id="abc123", row_count=1000)
        log.error("처리 실패", error="Connection timeout", dataset_id="abc123")
        ```
    """

    def __init__(self, service_name: str):
        """
        Args:
            service_name: 서비스 이름 (로그에 포함됨)
        """
        self.service_name = service_name

    def _format_message(
        self,
        message: str,
        extra: Optional[Dict[str, Any]] = None
    ) -> str:
        """로그 메시지 포맷팅"""
        formatted = f"[{self.service_name}] {message}"
        if extra:
            extra_str = ", ".join([f"{k}={v}" for k, v in extra.items()])
            formatted += f" | {extra_str}"
        return formatted

    def debug(self, message: str, **kwargs):
        """디버그 로그"""
        logger.debug(self._format_message(message, kwargs))

    def info(self, message: str, **kwargs):
        """정보 로그"""
        logger.info(self._format_message(message, kwargs))

    def warning(self, message: str, **kwargs):
        """경고 로그"""
        logger.warning(self._format_message(message, kwargs))

    def error(self, message: str, **kwargs):
        """에러 로그"""
        logger.error(self._format_message(message, kwargs))

    def critical(self, message: str, **kwargs):
        """치명적 에러 로그"""
        logger.critical(self._format_message(message, kwargs))

    def log_operation(
        self,
        operation_name: str,
        status: str = "started",
        **kwargs
    ):
        """
        작업 로깅 (시작/완료/실패)

        Args:
            operation_name: 작업 이름
            status: 작업 상태 ("started", "completed", "failed")
            **kwargs: 추가 컨텍스트 정보
        """
        if status == "started":
            self.info(f"{operation_name} 시작", **kwargs)
        elif status == "completed":
            self.info(f"{operation_name} 완료", **kwargs)
        elif status == "failed":
            self.error(f"{operation_name} 실패", **kwargs)
        else:
            self.info(f"{operation_name}: {status}", **kwargs)


class PerformanceLogger:
    """
    성능 측정 및 로깅을 위한 컨텍스트 매니저

    Example:
        ```python
        with PerformanceLogger("데이터 처리"):
            # 시간이 오래 걸리는 작업
            process_data()
        # 자동으로 소요 시간 로깅
        ```
    """

    def __init__(
        self,
        operation_name: str,
        log_level: str = "INFO",
        threshold_seconds: Optional[float] = None
    ):
        """
        Args:
            operation_name: 작업 이름
            log_level: 로그 레벨
            threshold_seconds: 임계값 (초과 시에만 로깅, None이면 항상 로깅)
        """
        self.operation_name = operation_name
        self.log_level = log_level
        self.threshold_seconds = threshold_seconds
        self.start_time = None

    def __enter__(self):
        self.start_time = time.time()
        logger.log(self.log_level, f"[{self.operation_name}] 시작")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = time.time() - self.start_time

        # 임계값 체크
        should_log = (
            self.threshold_seconds is None or
            elapsed > self.threshold_seconds
        )

        if should_log:
            if exc_type is None:
                logger.log(
                    self.log_level,
                    f"[{self.operation_name}] 완료 - 소요 시간: {elapsed:.2f}초"
                )
            else:
                logger.error(
                    f"[{self.operation_name}] 실패 - 소요 시간: {elapsed:.2f}초, "
                    f"에러: {exc_val}"
                )


def log_api_request(
    endpoint: str,
    method: str,
    user_id: Optional[str] = None,
    **kwargs
):
    """
    API 요청 로깅

    Args:
        endpoint: API 엔드포인트
        method: HTTP 메서드
        user_id: 사용자 ID (선택)
        **kwargs: 추가 컨텍스트 정보
    """
    context = {
        "endpoint": endpoint,
        "method": method,
        "user_id": user_id,
        **kwargs
    }
    context_str = ", ".join([f"{k}={v}" for k, v in context.items() if v is not None])
    logger.info(f"API 요청: {context_str}")


def log_api_response(
    endpoint: str,
    method: str,
    status_code: int,
    elapsed_seconds: float,
    **kwargs
):
    """
    API 응답 로깅

    Args:
        endpoint: API 엔드포인트
        method: HTTP 메서드
        status_code: HTTP 상태 코드
        elapsed_seconds: 처리 시간 (초)
        **kwargs: 추가 컨텍스트 정보
    """
    context = {
        "endpoint": endpoint,
        "method": method,
        "status_code": status_code,
        "elapsed": f"{elapsed_seconds:.2f}s",
        **kwargs
    }
    context_str = ", ".join([f"{k}={v}" for k, v in context.items()])

    if status_code >= 500:
        logger.error(f"API 응답 (서버 에러): {context_str}")
    elif status_code >= 400:
        logger.warning(f"API 응답 (클라이언트 에러): {context_str}")
    else:
        logger.info(f"API 응답: {context_str}")


def log_service_event(
    service_name: str,
    event_type: str,
    details: Optional[Dict[str, Any]] = None
):
    """
    서비스 이벤트 로깅

    Args:
        service_name: 서비스 이름
        event_type: 이벤트 타입 (예: "initialized", "shutdown", "error")
        details: 추가 상세 정보
    """
    msg = f"[{service_name}] {event_type}"
    if details:
        details_str = ", ".join([f"{k}={v}" for k, v in details.items()])
        msg += f" | {details_str}"

    if event_type in ["error", "failed", "shutdown_error"]:
        logger.error(msg)
    elif event_type in ["warning", "degraded"]:
        logger.warning(msg)
    else:
        logger.info(msg)
