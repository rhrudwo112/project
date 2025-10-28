"""
애플리케이션 설정 관리 모듈
환경 변수를 로드하고 앱 전반에 걸쳐 사용되는 설정을 관리합니다.
"""

from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """애플리케이션 설정 클래스"""

    # API 설정
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "시계열 RAG 분석 플랫폼"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "MOMENT 모델과 RAG를 활용한 지능형 시계열 데이터 분석 플랫폼"

    # 서버 설정
    FASTAPI_HOST: str = "0.0.0.0"
    FASTAPI_PORT: int = 8000
    FASTAPI_RELOAD: bool = True

    # CORS 설정
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:8501", "http://localhost:3000","http://192.168.83.1:8001","http://192.168.83.1:3000","http://192.168.80.1:8001","http://192.168.80.1:3000"]
    )
    CORS_ALLOW_CREDENTIALS: bool = True

    # JWT 보안 설정
    JWT_SECRET_KEY: str = Field(..., description="JWT 시크릿 키")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # OpenAI API
    OPENAI_API_KEY: str = Field(..., description="OpenAI API 키")
    OPENAI_MODEL: str = Field(
        default="gpt-4o-mini",
        description="일반 LLM 작업용 OpenAI 모델명 (비용 효율적)"
    )

    # Firebase 설정
    FIREBASE_PROJECT_ID: str = Field(..., description="Firebase 프로젝트 ID")
    FIREBASE_API_KEY: Optional[str] = None
    FIREBASE_STORAGE_BUCKET: str = Field(..., description="Firebase Storage 버킷")
    FIREBASE_SERVICE_ACCOUNT_PATH: str = Field(
        default="./firebase-credentials.json",
        description="Firebase 서비스 계정 JSON 파일 경로"
    )

    # ChromaDB 설정 (로컬 Persistent 모드 - 아키텍처 2.0 기준)
    CHROMADB_MODE: str = Field(
        default="persistent",
        description="ChromaDB 모드 (persistent 로컬 모드 사용)"
    )
    CHROMADB_LOCAL_PATH: str = Field(
        default="./data/chromadb",
        description="ChromaDB 로컬 저장 경로"
    )
    CHROMADB_LOCAL_PERSIST: bool = Field(
        default=True,
        description="ChromaDB 데이터 영구 저장 여부"
    )
    CHROMADB_ANONYMIZED_TELEMETRY: bool = Field(
        default=False,
        description="ChromaDB 텔레메트리 비활성화"
    )

    # Rate Limiting
    RATE_LIMIT_PER_HOUR: int = 100
    MAX_UPLOAD_SIZE_MB: int = 100

    # MOMENT 모델 설정
    MOMENT_MODEL_PATH: str = "AutonLab/MOMENT-1-base"
    MOMENT_DEVICE: str = "cuda"  # cuda 또는 cpu
    MOMENT_MAX_SEQUENCE_LENGTH: int = 512
    MOMENT_BATCH_SIZE: int = 8  # GPU 메모리 최적화 (RTX 4070 12GB 기준)

    # RAG 설정
    EMBEDDING_MODEL: str = "text-embedding-3-small"  # OpenAI 임베딩 모델
    EMBEDDING_DIMENSION: int = 1536  # text-embedding-3-small 차원
    RAG_TOP_K: int = 5
    RAG_SIMILARITY_THRESHOLD: float = 0.7
    RAG_SAMPLE_DATA_RATIO: float = Field(
        default=0.1,
        ge=0.0,
        le=1.0,
        description="ChromaDB에 저장할 샘플 데이터 비율 (0.0~1.0)"
    )
    RAG_SAMPLE_DATA_MAX_ROWS: int = Field(
        default=100,
        ge=0,
        description="ChromaDB에 저장할 최대 샘플 행 수"
    )

    # AI Agents 설정
    AGENT_LLM_MODEL: str = "gpt-4o"  # Agent용 고급 모델 (추론 능력 우수)
    AGENT_LLM_TEMPERATURE: float = 0.7
    AGENT_LLM_MAX_TOKENS: int = 2500
    AGENT_RAG_TOP_K: int = 5  # 에이전트별 RAG 검색 개수

    # Fine-tuning 설정
    FINETUNING_BASE_MODEL: str = "AutonLab/MOMENT-1-base"
    FINETUNING_EPOCHS: int = 100  # 고정값
    FINETUNING_LEARNING_RATE: float = 1e-4
    FINETUNING_BATCH_SIZE: int = 8  # GPU 메모리 최적화 (RTX 4070 12GB 기준)
    FINETUNING_MODEL_SAVE_PATH: str = "./finetuned_models"
    FINETUNING_CHECKPOINT_INTERVAL: int = 10  # 에폭마다 체크포인트 저장
    FINETUNING_COLLECTION: str = "finetuned_models_metadata"

    # Fine-tuning 메모리 최적화 설정
    FINETUNING_GRADIENT_CHECKPOINTING: bool = True  # Gradient checkpointing 활성화
    FINETUNING_FREEZE_ENCODER: bool = True  # Encoder 동결
    FINETUNING_FREEZE_EMBEDDER: bool = True  # Embedder 동결

    # MOMENT 기본값 설정
    MOMENT_CONTEXT_LENGTH: int = 512
    MOMENT_FORECAST_HORIZON: int = 192

    # Embedding 가중치 설정
    EMBEDDING_TEXT_WEIGHT: float = 0.7
    EMBEDDING_STATS_WEIGHT: float = 0.3

    # LLM 파라미터 설정
    LLM_DEFAULT_TEMPERATURE: float = 0.7
    LLM_CONFIDENCE_THRESHOLD: float = 0.7

    # 데이터 미리보기 설정
    PREVIEW_SAMPLE_SIZE: int = 10
    DATA_HEAD_SIZE: int = 5

    # 이상치 탐지 Z-score 임계값
    ZSCORE_THRESHOLD: float = 3.0

    # IQR 이상치 탐지 factor
    IQR_FACTOR: float = 1.5

    # Firebase Storage URL
    FIREBASE_STORAGE_URL_PREFIX: str = "https://storage.googleapis.com/"

    # 로깅 설정
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_FILE_PATH: str = "./logs/app.log"

    # 모니터링 (선택사항)
    SENTRY_DSN: Optional[str] = None
    SENTRY_ENVIRONMENT: str = "development"

    # 환경 설정
    ENVIRONMENT: str = "development"  # development, staging, production

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """CORS origins 파싱 (문자열 또는 리스트)"""
        if isinstance(v, str):
            # JSON 배열 형식인 경우 그대로 반환 (Pydantic이 자동 파싱)
            if v.startswith("["):
                return v
            # 쉼표로 구분된 문자열인 경우 리스트로 변환
            return [origin.strip() for origin in v.split(",")]
        return v

    @field_validator("MOMENT_DEVICE", mode="after")
    @classmethod
    def validate_device(cls, v):
        """MOMENT 디바이스 검증"""
        if v not in ["cuda", "cpu"]:
            raise ValueError("MOMENT_DEVICE는 'cuda' 또는 'cpu'여야 합니다")
        return v

    @property
    def is_production(self) -> bool:
        """프로덕션 환경 여부"""
        return self.ENVIRONMENT == "production"

    @property
    def is_development(self) -> bool:
        """개발 환경 여부"""
        return self.ENVIRONMENT == "development"


# 설정 인스턴스 생성 (싱글톤)
settings = Settings()
