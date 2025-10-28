"""
에러 핸들링 유틸리티 모듈
API 엔드포인트에서 사용되는 일관된 에러 처리를 제공합니다.
"""

from functools import wraps
from typing import Callable, Any
from fastapi import HTTPException
from loguru import logger

from ..core.exceptions import ServiceException, DataNotFoundException, DataValidationException


def handle_api_errors(operation_name: str):
    """
    API 엔드포인트 에러 처리 데코레이터

    모든 API 엔드포인트에서 반복되는 try-except 패턴을 통합합니다.
    - HTTPException: 그대로 재발생 (FastAPI가 처리)
    - ServiceException: 400 에러로 변환
    - DataNotFoundException: 404 에러로 변환
    - DataValidationException: 422 에러로 변환
    - 기타 Exception: 500 에러로 변환

    Args:
        operation_name: 작업 이름 (에러 로그 및 메시지에 사용)

    Example:
        ```python
        # 기존 방식 (중복)
        @router.post("/upload")
        async def upload_data(...):
            try:
                # business logic
            except HTTPException:
                raise
            except ServiceException as e:
                logger.error(f"Upload failed: {e}")
                raise HTTPException(400, e.message)
            except Exception as e:
                logger.error(f"Error: {e}", exc_info=True)
                raise HTTPException(500, "Internal error")

        # 새로운 방식 (통합)
        @router.post("/upload")
        @handle_api_errors("데이터 업로드")
        async def upload_data(...):
            # Error handling 코드 제거 가능
            # business logic만 작성
        ```
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            try:
                return await func(*args, **kwargs)
            except HTTPException:
                # HTTPException은 그대로 재발생 (FastAPI가 처리)
                raise
            except DataNotFoundException as e:
                logger.warning(f"[{operation_name}] 데이터 없음: {e.message}")
                raise HTTPException(
                    status_code=404,
                    detail=e.message or f"{operation_name} 중 데이터를 찾을 수 없습니다"
                )
            except DataValidationException as e:
                logger.warning(f"[{operation_name}] 검증 실패: {e.message}")
                raise HTTPException(
                    status_code=422,
                    detail=e.message or f"{operation_name} 중 데이터 검증에 실패했습니다"
                )
            except ServiceException as e:
                logger.error(f"[{operation_name}] 서비스 에러: {e.message}")
                raise HTTPException(
                    status_code=400,
                    detail=e.message or f"{operation_name} 중 서비스 오류가 발생했습니다"
                )
            except Exception as e:
                logger.error(f"[{operation_name}] 예상치 못한 에러: {str(e)}", exc_info=True)
                raise HTTPException(
                    status_code=500,
                    detail=f"{operation_name} 중 예상치 못한 오류가 발생했습니다"
                )

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except HTTPException:
                raise
            except DataNotFoundException as e:
                logger.warning(f"[{operation_name}] 데이터 없음: {e.message}")
                raise HTTPException(
                    status_code=404,
                    detail=e.message or f"{operation_name} 중 데이터를 찾을 수 없습니다"
                )
            except DataValidationException as e:
                logger.warning(f"[{operation_name}] 검증 실패: {e.message}")
                raise HTTPException(
                    status_code=422,
                    detail=e.message or f"{operation_name} 중 데이터 검증에 실패했습니다"
                )
            except ServiceException as e:
                logger.error(f"[{operation_name}] 서비스 에러: {e.message}")
                raise HTTPException(
                    status_code=400,
                    detail=e.message or f"{operation_name} 중 서비스 오류가 발생했습니다"
                )
            except Exception as e:
                logger.error(f"[{operation_name}] 예상치 못한 에러: {str(e)}", exc_info=True)
                raise HTTPException(
                    status_code=500,
                    detail=f"{operation_name} 중 예상치 못한 오류가 발생했습니다"
                )

        # async 함수인지 확인
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


def handle_service_errors(service_name: str, reraise: bool = False):
    """
    서비스 레이어 에러 처리 데코레이터

    서비스 메서드에서 발생하는 에러를 ServiceException으로 래핑합니다.

    Args:
        service_name: 서비스 이름 (에러 로그에 사용)
        reraise: True인 경우 원본 Exception을 재발생, False인 경우 ServiceException으로 래핑

    Example:
        ```python
        @handle_service_errors("FirebaseService")
        async def get_dataset(self, dataset_id: str) -> Dataset:
            # 에러 발생 시 자동으로 로깅 및 ServiceException으로 변환
            ...
        ```
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            try:
                return await func(*args, **kwargs)
            except ServiceException:
                # ServiceException은 그대로 재발생
                raise
            except Exception as e:
                logger.error(f"[{service_name}] {func.__name__} 실패: {str(e)}", exc_info=True)
                if reraise:
                    raise
                else:
                    raise ServiceException(
                        message=f"{service_name} 작업 실패: {func.__name__}",
                        details={"error": str(e), "error_type": type(e).__name__}
                    )

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except ServiceException:
                raise
            except Exception as e:
                logger.error(f"[{service_name}] {func.__name__} 실패: {str(e)}", exc_info=True)
                if reraise:
                    raise
                else:
                    raise ServiceException(
                        message=f"{service_name} 작업 실패: {func.__name__}",
                        details={"error": str(e), "error_type": type(e).__name__}
                    )

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


def log_execution_time(operation_name: str):
    """
    함수 실행 시간 로깅 데코레이터

    Args:
        operation_name: 작업 이름

    Example:
        ```python
        @log_execution_time("데이터 전처리")
        async def preprocess_data(...):
            ...
        ```
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            import time
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                elapsed = time.time() - start_time
                logger.info(f"[{operation_name}] 완료 - 소요 시간: {elapsed:.2f}초")
                return result
            except Exception as e:
                elapsed = time.time() - start_time
                logger.error(f"[{operation_name}] 실패 - 소요 시간: {elapsed:.2f}초")
                raise

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            import time
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                elapsed = time.time() - start_time
                logger.info(f"[{operation_name}] 완료 - 소요 시간: {elapsed:.2f}초")
                return result
            except Exception as e:
                elapsed = time.time() - start_time
                logger.error(f"[{operation_name}] 실패 - 소요 시간: {elapsed:.2f}초")
                raise

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator
