"""
Base Agent 모듈
모든 AI Agent의 공통 기능을 제공하는 추상 베이스 클래스
"""

from abc import abstractmethod
from typing import Any, Dict, Optional, TYPE_CHECKING

from .base_service import BaseService
from ..core.exceptions import ServiceException

if TYPE_CHECKING:
    from .llm_service import LLMService
    from .rag_service import RAGService
    from .database_service import FirebaseService


class BaseAgent(BaseService):
    """
    AI Agent의 베이스 클래스

    모든 Recommendation Agent가 공유하는 공통 기능을 제공합니다:
    - 의존성 주입 및 Fallback 초기화
    - Health Check
    - Shutdown 로직

    Attributes:
        llm_service: LLM 서비스 인스턴스
        rag_service: RAG 서비스 인스턴스
        firebase_service: Firebase 서비스 인스턴스
    """

    def __init__(
        self,
        llm_service: Optional['LLMService'] = None,
        rag_service: Optional['RAGService'] = None,
        firebase_service: Optional['FirebaseService'] = None
    ):
        """
        Args:
            llm_service: LLM 서비스 (선택)
            rag_service: RAG 서비스 (선택)
            firebase_service: Firebase 서비스 (선택)
        """
        super().__init__()
        # 의존성 주입: 주입받은 인스턴스 사용 (싱글톤 패턴)
        self.llm_service = llm_service
        self.rag_service = rag_service
        self.firebase_service = firebase_service

    @property
    @abstractmethod
    def agent_name(self) -> str:
        """Agent 이름 (서브클래스에서 구현)"""
        pass

    async def initialize(self) -> None:
        """
        서비스 초기화

        주입받지 못한 의존성은 Fallback으로 새로 생성합니다.
        """
        try:
            self._log_info(f"🚀 {self.agent_name} 초기화 시작")

            # 주입받지 못한 의존성만 생성 (Fallback)
            if self.llm_service is None:
                from .llm_service import LLMService
                self.llm_service = LLMService()
                self._log_warning("⚠️ LLMService가 주입되지 않아 새 인스턴스 생성")

            if self.rag_service is None:
                from .rag_service import RAGService
                self.rag_service = RAGService()
                self._log_warning("⚠️ RAGService가 주입되지 않아 새 인스턴스 생성")

            if self.firebase_service is None:
                from .database_service import FirebaseService
                self.firebase_service = FirebaseService()
                self._log_warning("⚠️ FirebaseService가 주입되지 않아 새 인스턴스 생성")

            # 주입받지 못한 서비스만 초기화
            if not self.llm_service.is_initialized:
                await self.llm_service.initialize()

            if not self.rag_service.is_initialized:
                await self.rag_service.initialize()

            if not self.firebase_service.is_initialized:
                await self.firebase_service.initialize()

            self._initialized = True
            self._log_info(f"✅ {self.agent_name} 초기화 완료")

        except Exception as e:
            self._log_error(f"{self.agent_name} 초기화 실패: {str(e)}")
            raise ServiceException(f"{self.agent_name} 초기화 실패: {str(e)}")

    async def health_check(self) -> Dict[str, Any]:
        """
        헬스 체크

        Agent와 의존성 서비스의 상태를 확인합니다.
        """
        try:
            is_healthy = (
                self._initialized and
                self.llm_service is not None and
                self.rag_service is not None and
                self.firebase_service is not None
            )

            return {
                "status": "healthy" if is_healthy else "unhealthy",
                "service": self.agent_name,
                "initialized": self._initialized,
                "dependencies": {
                    "llm_service": self.llm_service is not None,
                    "rag_service": self.rag_service is not None,
                    "firebase_service": self.firebase_service is not None
                }
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "service": self.agent_name,
                "error": str(e)
            }

    async def shutdown(self) -> None:
        """
        서비스 종료

        필요한 경우 리소스 정리를 수행합니다.
        """
        self._log_info(f"🛑 {self.agent_name} 종료 중...")
        self._initialized = False
        self._log_info(f"✅ {self.agent_name} 종료 완료")

    async def _ensure_dependencies(self) -> None:
        """
        의존성 확인

        모든 필수 의존성이 초기화되었는지 확인합니다.

        Raises:
            ServiceException: 의존성이 초기화되지 않은 경우
        """
        if not self._initialized:
            raise ServiceException(
                f"{self.agent_name}가 초기화되지 않았습니다. initialize()를 먼저 호출하세요."
            )

        if self.llm_service is None or not self.llm_service.is_initialized:
            raise ServiceException("LLMService가 초기화되지 않았습니다")

        if self.rag_service is None or not self.rag_service.is_initialized:
            raise ServiceException("RAGService가 초기화되지 않았습니다")

        if self.firebase_service is None or not self.firebase_service.is_initialized:
            raise ServiceException("FirebaseService가 초기화되지 않았습니다")
