"""
Enum 정의 모듈
반복적으로 사용되는 문자열 리터럴을 Enum으로 관리하여 타입 안전성을 보장합니다.
"""

from enum import Enum


# ===== 전처리 관련 Enums =====

class ImputationMethod(str, Enum):
    """결측치 처리 방법"""
    FORWARD_FILL = "forward_fill"
    BACKWARD_FILL = "backward_fill"
    MEAN = "mean"
    MEDIAN = "median"
    INTERPOLATE = "interpolate"
    DROP = "drop"


class OutlierMethod(str, Enum):
    """이상치 탐지 방법"""
    IQR = "iqr"
    ZSCORE = "zscore"
    ISOLATION_FOREST = "isolation_forest"


class NormalizationMethod(str, Enum):
    """정규화 방법"""
    MIN_MAX = "min_max"
    ROBUST = "robust"
    STANDARD = "standard"
    Z_SCORE = "z_score"


class ResamplingFrequency(str, Enum):
    """리샘플링 빈도"""
    HOURLY = "H"
    DAILY = "D"
    WEEKLY = "W"
    MONTHLY = "M"
    QUARTERLY = "Q"
    YEARLY = "Y"


# ===== RAG 관련 Enums =====

class RAGCollectionName(str, Enum):
    """ChromaDB 컬렉션 이름"""
    TIME_SERIES_PATTERNS = "time_series_patterns"
    PREPROCESSING_PIPELINES = "preprocessing_pipelines"
    BUSINESS_INSIGHTS = "business_insights"
    ANOMALY_PATTERNS = "anomaly_patterns"
    FINETUNED_MODELS = "finetuned_models"


# ===== 응답 형식 Enums =====

class ResponseFormat(str, Enum):
    """API 응답 형식"""
    JSON = "json"
    TEXT = "text"
    STREAM = "stream"


class ExportFormat(str, Enum):
    """파일 내보내기 형식"""
    CSV = "csv"
    EXCEL = "excel"
    JSON = "json"
    PDF = "pdf"
    HTML = "html"
    PPTX = "pptx"


# ===== 작업 관련 Enums =====

class TaskType(str, Enum):
    """분석 작업 타입"""
    FORECASTING = "forecasting"
    ANOMALY_DETECTION = "anomaly_detection"
    CLASSIFICATION = "classification"
    CLUSTERING = "clustering"


class TaskPriority(str, Enum):
    """작업 우선순위"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# ===== 데이터 관련 Enums =====

class DatasetStatus(str, Enum):
    """데이터셋 상태"""
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    ARCHIVED = "archived"


class ModelStatus(str, Enum):
    """모델 상태"""
    PENDING = "pending"
    TRAINING = "training"
    COMPLETED = "completed"
    FAILED = "failed"


# ===== 로깅 관련 Enums =====

class LogLevel(str, Enum):
    """로그 레벨"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


# ===== 환경 관련 Enums =====

class Environment(str, Enum):
    """실행 환경"""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TEST = "test"
