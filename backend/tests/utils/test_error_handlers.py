"""
에러 핸들링 데코레이터 테스트
app/core/error_handlers.py 모듈의 에러 처리 데코레이터들을 테스트합니다.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock
from fastapi import HTTPException

from app.core.error_handlers import (
    handle_api_errors,
    handle_service_errors,
    log_execution_time
)
from app.core.exceptions import (
    ServiceException,
    DataNotFoundException,
    DataValidationException
)


class TestHandleApiErrors:
    """API 에러 처리 데코레이터 테스트"""

    @pytest.mark.asyncio
    async def test_async_function_success(self):
        """비동기 함수 정상 실행 테스트"""
        # Arrange
        @handle_api_errors("테스트 작업")
        async def test_func():
            return {"status": "success"}

        # Act
        result = await test_func()

        # Assert
        assert result == {"status": "success"}

    def test_sync_function_success(self):
        """동기 함수 정상 실행 테스트"""
        # Arrange
        @handle_api_errors("테스트 작업")
        def test_func():
            return {"status": "success"}

        # Act
        result = test_func()

        # Assert
        assert result == {"status": "success"}

    @pytest.mark.asyncio
    async def test_http_exception_passthrough(self):
        """HTTPException은 그대로 재발생 테스트"""
        # Arrange
        @handle_api_errors("테스트 작업")
        async def test_func():
            raise HTTPException(status_code=400, detail="Original error")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await test_func()

        assert exc_info.value.status_code == 400
        assert exc_info.value.detail == "Original error"

    @pytest.mark.asyncio
    async def test_data_not_found_exception(self):
        """DataNotFoundException을 404로 변환 테스트"""
        # Arrange
        @handle_api_errors("데이터 조회")
        async def test_func():
            raise DataNotFoundException(message="데이터를 찾을 수 없습니다")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await test_func()

        assert exc_info.value.status_code == 404
        assert "데이터를 찾을 수 없습니다" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_data_validation_exception(self):
        """DataValidationException을 422로 변환 테스트"""
        # Arrange
        @handle_api_errors("데이터 검증")
        async def test_func():
            raise DataValidationException(message="유효하지 않은 데이터")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await test_func()

        assert exc_info.value.status_code == 422
        assert "유효하지 않은 데이터" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_service_exception(self):
        """ServiceException은 HTTPException 서브클래스이므로 그대로 재발생 테스트"""
        # Arrange
        @handle_api_errors("서비스 작업")
        async def test_func():
            raise ServiceException(message="서비스 오류 발생")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await test_func()

        # ServiceException은 HTTPException을 상속하므로 그대로 재발생됨 (500)
        assert exc_info.value.status_code == 500
        assert "서비스 오류 발생" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_generic_exception(self):
        """일반 Exception을 500으로 변환 테스트"""
        # Arrange
        @handle_api_errors("일반 작업")
        async def test_func():
            raise ValueError("예상치 못한 오류")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await test_func()

        assert exc_info.value.status_code == 500
        assert "일반 작업 중 예상치 못한 오류가 발생했습니다" in exc_info.value.detail

    def test_sync_function_exception(self):
        """동기 함수의 예외 처리 테스트"""
        # Arrange
        @handle_api_errors("동기 작업")
        def test_func():
            raise ValueError("동기 함수 오류")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            test_func()

        assert exc_info.value.status_code == 500

    @pytest.mark.asyncio
    async def test_custom_operation_name_in_error(self):
        """작업 이름이 에러 메시지에 포함되는지 테스트"""
        # Arrange
        @handle_api_errors("커스텀 작업명")
        async def test_func():
            raise ValueError("오류")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await test_func()

        assert "커스텀 작업명" in exc_info.value.detail


class TestHandleServiceErrors:
    """서비스 레이어 에러 처리 데코레이터 테스트"""

    @pytest.mark.asyncio
    async def test_async_service_success(self):
        """비동기 서비스 함수 정상 실행 테스트"""
        # Arrange
        @handle_service_errors("TestService")
        async def service_func():
            return {"data": "test"}

        # Act
        result = await service_func()

        # Assert
        assert result == {"data": "test"}

    @pytest.mark.asyncio
    async def test_service_exception_passthrough(self):
        """ServiceException은 그대로 재발생 테스트"""
        # Arrange
        @handle_service_errors("TestService")
        async def service_func():
            raise ServiceException("원본 서비스 오류")

        # Act & Assert
        with pytest.raises(ServiceException) as exc_info:
            await service_func()

        assert "원본 서비스 오류" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_generic_exception_wrapped(self):
        """일반 Exception을 ServiceException으로 래핑 테스트"""
        # Arrange
        @handle_service_errors("TestService", reraise=False)
        async def service_func():
            raise ValueError("일반 오류")

        # Act & Assert
        with pytest.raises(ServiceException) as exc_info:
            await service_func()

        assert "TestService 작업 실패" in exc_info.value.message

    @pytest.mark.asyncio
    async def test_reraise_option_true(self):
        """reraise=True일 때 원본 예외 재발생 테스트"""
        # Arrange
        @handle_service_errors("TestService", reraise=True)
        async def service_func():
            raise ValueError("원본 오류")

        # Act & Assert
        with pytest.raises(ValueError) as exc_info:
            await service_func()

        assert "원본 오류" in str(exc_info.value)

    def test_sync_service_function(self):
        """동기 서비스 함수 테스트"""
        # Arrange
        @handle_service_errors("SyncService")
        def service_func():
            return "sync result"

        # Act
        result = service_func()

        # Assert
        assert result == "sync result"

    def test_sync_service_exception(self):
        """동기 서비스 함수 예외 처리 테스트"""
        # Arrange
        @handle_service_errors("SyncService", reraise=False)
        def service_func():
            raise RuntimeError("동기 오류")

        # Act & Assert
        with pytest.raises(ServiceException):
            service_func()


class TestLogExecutionTime:
    """실행 시간 로깅 데코레이터 테스트"""

    @pytest.mark.asyncio
    async def test_async_function_logs_time(self):
        """비동기 함수 실행 시간 로깅 테스트"""
        # Arrange
        @log_execution_time("비동기 작업")
        async def test_func():
            await asyncio.sleep(0.01)
            return "done"

        # Act
        result = await test_func()

        # Assert
        assert result == "done"

    def test_sync_function_logs_time(self):
        """동기 함수 실행 시간 로깅 테스트"""
        # Arrange
        @log_execution_time("동기 작업")
        def test_func():
            import time
            time.sleep(0.01)
            return "done"

        # Act
        result = test_func()

        # Assert
        assert result == "done"

    @pytest.mark.asyncio
    async def test_async_function_with_exception(self):
        """비동기 함수 예외 발생 시 로깅 테스트"""
        # Arrange
        @log_execution_time("실패 작업")
        async def test_func():
            raise ValueError("테스트 오류")

        # Act & Assert
        with pytest.raises(ValueError):
            await test_func()

    def test_sync_function_with_exception(self):
        """동기 함수 예외 발생 시 로깅 테스트"""
        # Arrange
        @log_execution_time("실패 작업")
        def test_func():
            raise ValueError("동기 오류")

        # Act & Assert
        with pytest.raises(ValueError):
            test_func()


class TestDecoratorComposition:
    """데코레이터 조합 테스트"""

    @pytest.mark.asyncio
    async def test_multiple_decorators(self):
        """여러 데코레이터를 함께 사용하는 테스트"""
        # Arrange
        @handle_api_errors("복합 작업")
        @log_execution_time("복합 작업")
        async def test_func():
            return {"result": "success"}

        # Act
        result = await test_func()

        # Assert
        assert result == {"result": "success"}

    @pytest.mark.asyncio
    async def test_decorators_with_exception(self):
        """데코레이터 조합에서 예외 처리 테스트"""
        # Arrange
        @handle_api_errors("복합 작업")
        @log_execution_time("복합 작업")
        async def test_func():
            raise DataNotFoundException(message="데이터 없음")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await test_func()

        assert exc_info.value.status_code == 404
