"""
의존성 주입 헬퍼 모듈
FastAPI 엔드포인트에서 사용되는 서비스 의존성을 관리합니다.
"""

from typing import TypeVar, Callable, Optional
from fastapi import HTTPException, Request, status

# 제네릭 타입 변수
T = TypeVar('T')


def create_service_dependency(
    service_getter: Callable[[Request], T],
    service_name: str
) -> Callable[[Request], T]:
    """
    서비스 의존성 팩토리 함수

    모든 API 파일에서 반복되는 서비스 의존성 주입 코드를 통합합니다.

    Args:
        service_getter: Request에서 서비스를 가져오는 함수
        service_name: 서비스 이름 (에러 메시지용)

    Returns:
        의존성 함수

    Example:
        ```python
        # 기존 방식 (중복)
        def get_firebase_service(request: Request) -> FirebaseService:
            service = request.app.state.firebase_service
            if service is None:
                raise HTTPException(503, "Firebase가 초기화되지 않았습니다")
            return service

        # 새로운 방식 (통합)
        get_firebase_service = create_service_dependency(
            lambda req: req.app.state.firebase_service,
            "FirebaseService"
        )
        ```
    """
    def get_service(request: Request) -> T:
        service = service_getter(request)
        if service is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"{service_name}가 초기화되지 않았습니다"
            )
        return service

    return get_service


# ===== 자주 사용되는 서비스 의존성 =====

def get_firebase_service(request: Request):
    """Firebase 서비스 의존성"""
    service = request.app.state.firebase_service
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="FirebaseService가 초기화되지 않았습니다"
        )
    return service


def get_llm_service(request: Request):
    """LLM 서비스 의존성"""
    service = request.app.state.llm_service
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LLMService가 초기화되지 않았습니다"
        )
    return service


def get_rag_service(request: Request):
    """RAG 서비스 의존성"""
    service = request.app.state.rag_service
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="RAGService가 초기화되지 않았습니다"
        )
    return service


def get_moment_service(request: Request):
    """MOMENT 서비스 의존성"""
    service = request.app.state.moment_service
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MOMENTService가 초기화되지 않았습니다"
        )
    return service


def get_embedding_service(request: Request):
    """Embedding 서비스 의존성"""
    service = request.app.state.embedding_service
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="EmbeddingService가 초기화되지 않았습니다"
        )
    return service


def get_preprocessing_service(request: Request):
    """Preprocessing 서비스 의존성"""
    service = request.app.state.preprocessing_service
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="PreprocessingService가 초기화되지 않았습니다"
        )
    return service


def get_visualization_service(request: Request):
    """Visualization 서비스 의존성"""
    service = request.app.state.visualization_service
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="VisualizationService가 초기화되지 않았습니다"
        )
    return service


def get_task_agent(request: Request):
    """Task Recommendation Agent 의존성"""
    agent = request.app.state.task_agent
    if agent is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TaskRecommendationAgent가 초기화되지 않았습니다"
        )
    return agent


def get_insight_agent(request: Request):
    """Insight Recommendation Agent 의존성"""
    agent = request.app.state.insight_agent
    if agent is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="InsightRecommendationAgent가 초기화되지 않았습니다"
        )
    return agent


def get_preprocessing_agent(request: Request):
    """Preprocessing Recommendation Agent 의존성"""
    agent = request.app.state.preprocessing_agent
    if agent is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="PreprocessingRecommendationAgent가 초기화되지 않았습니다"
        )
    return agent


def get_finetuning_service(request: Request):
    """Fine-tuning 서비스 의존성"""
    service = request.app.state.finetuning_service
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="FineTuningService가 초기화되지 않았습니다"
        )
    return service


def get_redis_service(request: Request):
    """Redis 서비스 의존성 (선택적)"""
    # Redis는 선택적 서비스이므로 None을 허용
    return getattr(request.app.state, 'redis_service', None)


def get_settings(request: Request):
    """Settings 의존성"""
    settings = request.app.state.settings
    if settings is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Settings가 초기화되지 않았습니다"
        )
    return settings
