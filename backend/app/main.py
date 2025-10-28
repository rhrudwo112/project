"""
FastAPI 메인 애플리케이션
모든 라우터를 등록하고 미들웨어를 설정합니다.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import time

from .core.config import settings
from .core.exceptions import register_exception_handlers
from .services.llm_service import LLMService
from .services.rag_service import RAGService
from .services.moment_service import MOMENTService
from .services.database_service import FirebaseService
from .services.visualization_service import VisualizationService
from .services.embedding_service import EmbeddingService
from .services.preprocessing_service import PreprocessingService
from .services.task_recommendation_agent import TaskRecommendationAgent
from .services.insight_recommendation_agent import InsightRecommendationAgent
from .services.preprocessing_recommendation_agent import PreprocessingRecommendationAgent
from .services.finetuning_service import FineTuningService

# API 라우터 임포트
from .api.v1 import auth, data, analysis, moment, rag
from .api.v1 import agents, models, preprocessing, inference

# ===== 서비스 인스턴스 생성 (의존성 주입 패턴) =====

# Step 1: 기본 서비스 생성 (의존성 없음)
firebase_service = FirebaseService()
llm_service = LLMService()
embedding_service = EmbeddingService()
visualization_service = VisualizationService()
moment_service = MOMENTService()
preprocessing_service = PreprocessingService(firebase_service=firebase_service)

# Step 2: RAG 서비스 생성 (EmbeddingService 의존성은 나중에 주입)
rag_service = RAGService()

# Step 3: 의존성 주입하여 복합 서비스 생성 (싱글톤 패턴 - 중복 초기화 방지!)
task_agent = TaskRecommendationAgent(
    llm_service=llm_service,
    rag_service=rag_service,
    firebase_service=firebase_service
)

insight_agent = InsightRecommendationAgent(
    llm_service=llm_service,
    rag_service=rag_service,
    firebase_service=firebase_service
)

preprocessing_agent = PreprocessingRecommendationAgent(
    llm_service=llm_service,
    rag_service=rag_service,
    preprocessing_service=preprocessing_service,
    firebase_service=firebase_service
)

finetuning_service = FineTuningService(
    moment_service=moment_service,
    firebase_service=firebase_service,
    rag_service=rag_service,
    preprocessing_service=preprocessing_service
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    애플리케이션 라이프사이클 관리
    시작 시 서비스 초기화, 종료 시 정리
    """
    # 시작 시
    print("🚀 애플리케이션을 시작합니다...")

    try:
        # 서비스 초기화 (embedding_service는 rag_service보다 먼저)
        await firebase_service.initialize()
        await llm_service.initialize()
        await embedding_service.initialize()
        await rag_service.initialize()
        await moment_service.initialize()
        await visualization_service.initialize()
        await preprocessing_service.initialize()

        # 새로운 서비스 초기화
        await task_agent.initialize()
        await insight_agent.initialize()
        await preprocessing_agent.initialize()
        await finetuning_service.initialize()

        # RAGService에 EmbeddingService 주입 (순환 의존성 방지)
        rag_service.set_embedding_service(embedding_service)

        print("✅ 모든 서비스가 초기화되었습니다")

    except Exception as e:
        print(f"❌ 서비스 초기화 실패: {str(e)}")
        raise

    # 애플리케이션 실행 상태 저장
    app.state.firebase_service = firebase_service
    app.state.llm_service = llm_service
    app.state.rag_service = rag_service
    app.state.moment_service = moment_service
    app.state.visualization_service = visualization_service
    app.state.embedding_service = embedding_service
    app.state.preprocessing_service = preprocessing_service
    app.state.task_agent = task_agent
    app.state.insight_agent = insight_agent
    app.state.preprocessing_agent = preprocessing_agent
    app.state.finetuning_service = finetuning_service
    app.state.settings = settings

    yield

    # 종료 시
    print("🛑 애플리케이션을 종료합니다...")

    await firebase_service.shutdown()
    await llm_service.shutdown()
    await rag_service.shutdown()
    await moment_service.shutdown()
    await visualization_service.shutdown()
    await embedding_service.shutdown()
    await preprocessing_service.shutdown()
    await task_agent.shutdown()
    await insight_agent.shutdown()
    await preprocessing_agent.shutdown()
    await finetuning_service.shutdown()

    print("✅ 모든 서비스가 정리되었습니다")


# FastAPI 애플리케이션 생성
app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.DESCRIPTION,
    version=settings.VERSION,
    lifespan=lifespan
)


# ===== CORS 미들웨어 설정 =====
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite 기본 포트
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# # 소은 변경: 우리가 위에서 만든 origins 리스트를 직접 사용
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=origins,  # ★ 이 줄만 변경
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# ===== 요청 로깅 미들웨어 =====

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """
    모든 HTTP 요청을 로깅합니다
    """
    start_time = time.time()

    # 요청 정보 로깅
    print(f"📥 {request.method} {request.url.path}")

    try:
        response = await call_next(request)
        process_time = time.time() - start_time

        # 응답 정보 로깅
        print(f"📤 {request.method} {request.url.path} - {response.status_code} - {process_time:.3f}초")

        # 응답 헤더에 처리 시간 추가
        response.headers["X-Process-Time"] = str(process_time)

        return response

    except Exception as e:
        process_time = time.time() - start_time
        print(f"❌ {request.method} {request.url.path} - 에러 - {process_time:.3f}초: {str(e)}")
        raise


# ===== 예외 핸들러 등록 =====

register_exception_handlers(app)


# ===== 라우터 등록 =====

app.include_router(auth.router, prefix=f"{settings.API_V1_PREFIX}/auth", tags=["인증"])
app.include_router(data.router, prefix=f"{settings.API_V1_PREFIX}/data", tags=["데이터 관리"])
app.include_router(analysis.router, prefix=f"{settings.API_V1_PREFIX}/analysis", tags=["분석"])
app.include_router(moment.router, prefix=f"{settings.API_V1_PREFIX}/moment", tags=["MOMENT 모델"])
app.include_router(rag.router, prefix=f"{settings.API_V1_PREFIX}/rag", tags=["RAG"])

# 새로운 API 라우터 등록
app.include_router(agents.router, prefix=settings.API_V1_PREFIX, tags=["AI Agents"])
app.include_router(models.router, prefix=settings.API_V1_PREFIX, tags=["Fine-tuned Models"])
app.include_router(preprocessing.router, prefix=settings.API_V1_PREFIX, tags=["Preprocessing"])
app.include_router(inference.router, prefix=settings.API_V1_PREFIX, tags=["Inference"])

# 새로운 라우터에 서비스 인스턴스 주입
agents.task_agent = task_agent
agents.insight_agent = insight_agent
agents.preprocessing_agent = preprocessing_agent
agents.firebase_service = firebase_service

models.finetuning_service = finetuning_service
models.firebase_service = firebase_service

preprocessing.preprocessing_service_instance = preprocessing_service

# Inference 라우터에 서비스 주입
inference.set_services(firebase_service, moment_service, llm_service)


# ===== 기본 엔드포인트 =====

@app.get("/", tags=["루트"])
async def root():
    """
    루트 엔드포인트
    API 정보를 반환합니다.
    """
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "description": settings.DESCRIPTION,
        "docs_url": "/docs",
        "health_url": "/health"
    }


@app.get("/health", tags=["헬스체크"])
async def health_check(request: Request):
    """
    헬스 체크 엔드포인트
    모든 서비스의 상태를 확인합니다.
    """
    # 서비스 상태 확인
    firebase_health = await request.app.state.firebase_service.health_check()
    llm_health = await request.app.state.llm_service.health_check()
    rag_health = await request.app.state.rag_service.health_check()
    moment_health = await request.app.state.moment_service.health_check()
    visualization_health = await request.app.state.visualization_service.health_check()
    embedding_health = await request.app.state.embedding_service.health_check()
    preprocessing_health = await request.app.state.preprocessing_service.health_check()
    task_agent_health = await request.app.state.task_agent.health_check()
    insight_agent_health = await request.app.state.insight_agent.health_check()
    preprocessing_agent_health = await request.app.state.preprocessing_agent.health_check()
    finetuning_health = await request.app.state.finetuning_service.health_check()

    # 전체 상태 판단
    all_healthy = all([
        firebase_health["status"] == "healthy",
        llm_health["status"] == "healthy",
        rag_health["status"] == "healthy",
        moment_health["status"] == "healthy",
        visualization_health["status"] == "healthy",
        embedding_health["status"] == "healthy",
        preprocessing_health["status"] == "healthy",
        task_agent_health["status"] == "healthy",
        insight_agent_health["status"] == "healthy",
        preprocessing_agent_health["status"] == "healthy",
        finetuning_health["status"] == "healthy"
    ])

    return {
        "status": "healthy" if all_healthy else "unhealthy",
        "services": {
            "firebase": firebase_health,
            "llm": llm_health,
            "rag": rag_health,
            "moment": moment_health,
            "visualization": visualization_health,
            "embedding": embedding_health,
            "preprocessing": preprocessing_health,
            "task_agent": task_agent_health,
            "insight_agent": insight_agent_health,
            "preprocessing_agent": preprocessing_agent_health,
            "finetuning": finetuning_health
        },
        "environment": settings.ENVIRONMENT,
        "version": settings.VERSION
    }
    
# # v1 경로에서도 헬스 체크 노출 (프론트 기본 베이스가 /api/v1 이라서 소은 수정)
# @app.get(f"{settings.API_V1_PREFIX}/health", tags=["헬스체크"])
# async def health_check_v1(request: Request):
#     return await health_check(request)


@app.get("/api/v1/info", tags=["정보"])
async def api_info():
    """
    API 정보 엔드포인트
    """
    return {
        "api_version": "v1",
        "project": settings.PROJECT_NAME,
        "features": [
            "시계열 데이터 업로드",
            "자동 데이터 분석",
            "RAG 기반 인사이트",
            "MOMENT 모델 예측",
            "다중 전처리 시나리오",
            "비즈니스 인사이트 생성"
        ],
        "models": {
            "llm": "GPT-4 Turbo",
            "embedding": settings.EMBEDDING_MODEL,
            "timeseries": settings.MOMENT_MODEL_PATH
        }
    }


# ===== 개발 모드 전용 엔드포인트 =====

if settings.is_development:

    @app.get("/debug/config", tags=["디버그"])
    async def debug_config():
        """
        설정 정보 확인 (개발 모드 전용)
        """
        return {
            "environment": settings.ENVIRONMENT,
            "api_prefix": settings.API_V1_PREFIX,
            "cors_origins": settings.CORS_ORIGINS,
            "chromadb_url": settings.chromadb_url,
            "moment_device": settings.MOMENT_DEVICE,
            "log_level": settings.LOG_LEVEL
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.FASTAPI_HOST,
        port=settings.FASTAPI_PORT,
        reload=settings.FASTAPI_RELOAD,
        log_level=settings.LOG_LEVEL.lower()
    )
