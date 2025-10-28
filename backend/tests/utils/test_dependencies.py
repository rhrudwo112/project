"""
의존성 주입 및 서비스 초기화 테스트
app/core/dependencies.py 모듈의 get_* 함수들을 테스트합니다.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from fastapi import Request

from app.core.dependencies import (
    get_firebase_service,
    get_llm_service,
    get_embedding_service,
    get_rag_service,
    get_moment_service,
    get_preprocessing_service,
    get_visualization_service,
    get_task_agent,
    get_preprocessing_agent,
    get_insight_agent,
    get_finetuning_service
)


class TestDependencyInjection:
    """의존성 주입 함수 테스트"""

    @pytest.fixture
    def mock_request(self):
        """Mock Request 객체 생성"""
        request = Mock(spec=Request)
        request.app.state.firebase_service = Mock()
        request.app.state.llm_service = Mock()
        request.app.state.embedding_service = Mock()
        request.app.state.rag_service = Mock()
        request.app.state.moment_service = Mock()
        request.app.state.preprocessing_service = Mock()
        request.app.state.visualization_service = Mock()
        request.app.state.task_agent = Mock()
        request.app.state.preprocessing_agent = Mock()
        request.app.state.insight_agent = Mock()
        request.app.state.finetuning_service = Mock()
        return request

    def test_get_firebase_service(self, mock_request):
        """Firebase 서비스 의존성 주입 테스트"""
        # Act
        service = get_firebase_service(mock_request)

        # Assert
        assert service is not None
        assert service == mock_request.app.state.firebase_service

    def test_get_llm_service(self, mock_request):
        """LLM 서비스 의존성 주입 테스트"""
        # Act
        service = get_llm_service(mock_request)

        # Assert
        assert service is not None
        assert service == mock_request.app.state.llm_service

    def test_get_embedding_service(self, mock_request):
        """임베딩 서비스 의존성 주입 테스트"""
        # Act
        service = get_embedding_service(mock_request)

        # Assert
        assert service is not None
        assert service == mock_request.app.state.embedding_service

    def test_get_rag_service(self, mock_request):
        """RAG 서비스 의존성 주입 테스트"""
        # Act
        service = get_rag_service(mock_request)

        # Assert
        assert service is not None
        assert service == mock_request.app.state.rag_service

    def test_get_moment_service(self, mock_request):
        """MOMENT 서비스 의존성 주입 테스트"""
        # Act
        service = get_moment_service(mock_request)

        # Assert
        assert service is not None
        assert service == mock_request.app.state.moment_service

    def test_get_preprocessing_service(self, mock_request):
        """전처리 서비스 의존성 주입 테스트"""
        # Act
        service = get_preprocessing_service(mock_request)

        # Assert
        assert service is not None
        assert service == mock_request.app.state.preprocessing_service

    def test_get_visualization_service(self, mock_request):
        """시각화 서비스 의존성 주입 테스트"""
        # Act
        service = get_visualization_service(mock_request)

        # Assert
        assert service is not None
        assert service == mock_request.app.state.visualization_service

    def test_get_task_agent(self, mock_request):
        """Task Agent 의존성 주입 테스트"""
        # Act
        agent = get_task_agent(mock_request)

        # Assert
        assert agent is not None
        assert agent == mock_request.app.state.task_agent

    def test_get_preprocessing_agent(self, mock_request):
        """Preprocessing Agent 의존성 주입 테스트"""
        # Act
        agent = get_preprocessing_agent(mock_request)

        # Assert
        assert agent is not None
        assert agent == mock_request.app.state.preprocessing_agent

    def test_get_insight_agent(self, mock_request):
        """Insight Agent 의존성 주입 테스트"""
        # Act
        agent = get_insight_agent(mock_request)

        # Assert
        assert agent is not None
        assert agent == mock_request.app.state.insight_agent

    def test_get_finetuning_service(self, mock_request):
        """Fine-tuning 서비스 의존성 주입 테스트"""
        # Act
        service = get_finetuning_service(mock_request)

        # Assert
        assert service is not None
        assert service == mock_request.app.state.finetuning_service

    def test_missing_service_attribute(self):
        """서비스가 app.state에 없을 때 AttributeError 발생 테스트"""
        # Arrange
        request = Mock(spec=Request)
        request.app.state = Mock(spec=[])  # 빈 state

        # Act & Assert
        with pytest.raises(AttributeError):
            get_firebase_service(request)


class TestServiceInitialization:
    """서비스 초기화 통합 테스트"""

    def test_all_services_have_getter(self):
        """모든 핵심 서비스에 대한 getter 함수 존재 확인"""
        # 필수 getter 함수 목록
        required_getters = [
            'get_firebase_service',
            'get_llm_service',
            'get_embedding_service',
            'get_rag_service',
            'get_moment_service',
            'get_preprocessing_service',
            'get_visualization_service',
            'get_task_agent',
            'get_preprocessing_agent',
            'get_insight_agent',
            'get_finetuning_service'
        ]

        # dependencies 모듈에서 함수 가져오기
        from app.core import dependencies

        for getter_name in required_getters:
            assert hasattr(dependencies, getter_name), f"{getter_name} 함수가 dependencies 모듈에 없습니다"
            getter_func = getattr(dependencies, getter_name)
            assert callable(getter_func), f"{getter_name}이(가) 호출 가능한 함수가 아닙니다"
