"""
기본 서비스 인터페이스 모듈
모든 서비스가 상속받는 추상 베이스 클래스를 정의합니다.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict
from loguru import logger


class BaseService(ABC):
    """모든 서비스의 기본 인터페이스"""

    def __init__(self):
        """서비스 초기화"""
        self.logger = logger
        self._initialized = False

    @abstractmethod
    async def initialize(self) -> None:
        """
        서비스 초기화
        연결, 리소스 로딩 등을 수행합니다.
        """
        pass

    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """
        헬스 체크

        Returns:
            Dict: 헬스 체크 결과
                - status: 'healthy' | 'unhealthy'
                - details: 상세 정보
        """
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """
        서비스 종료
        리소스 정리, 연결 종료 등을 수행합니다.
        """
        pass

    def _log_info(self, message: str, **kwargs) -> None:
        """정보 로그 기록"""
        self.logger.info(f"[{self.__class__.__name__}] {message}", **kwargs)

    def _log_error(self, message: str, **kwargs) -> None:
        """에러 로그 기록"""
        self.logger.error(f"[{self.__class__.__name__}] {message}", **kwargs)

    def _log_warning(self, message: str, **kwargs) -> None:
        """경고 로그 기록"""
        self.logger.warning(f"[{self.__class__.__name__}] {message}", **kwargs)

    def _log_debug(self, message: str, **kwargs) -> None:
        """디버그 로그 기록"""
        self.logger.debug(f"[{self.__class__.__name__}] {message}", **kwargs)

    @property
    def is_initialized(self) -> bool:
        """초기화 여부 확인"""
        return self._initialized
