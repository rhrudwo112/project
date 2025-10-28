"""
데이터 전송 객체 (DTO) 정의 모듈
API 요청/응답 스키마를 정의합니다.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, validator, field_validator


# ===== Enums =====

class AnalysisType(str, Enum):
    """분석 타입"""
    FORECASTING = "forecasting"
    ANOMALY_DETECTION = "anomaly_detection"
    CLASSIFICATION = "classification"
    CLUSTERING = "clustering"


class DataFrequency(str, Enum):
    """데이터 빈도"""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class Domain(str, Enum):
    """도메인"""
    FINANCE = "finance"
    HEALTHCARE = "healthcare"
    MANUFACTURING = "manufacturing"
    RETAIL = "retail"
    ENERGY = "energy"
    TRANSPORTATION = "transportation"
    OTHER = "other"


class JobStatus(str, Enum):
    """작업 상태"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class InsightType(str, Enum):
    """인사이트 타입"""
    EXECUTIVE = "executive"
    TECHNICAL = "technical"
    OPERATIONAL = "operational"


class TaskType(str, Enum):
    """분석 과제 타입 (새로운 아키텍처)"""
    FORECASTING = "forecasting"
    ANOMALY_DETECTION = "anomaly_detection"
    CLASSIFICATION = "classification"
    TREND_ANALYSIS = "trend_analysis"
    PATTERN_RECOGNITION = "pattern_recognition"


class TrainingStatus(str, Enum):
    """Fine-tuning 학습 상태"""
    PENDING = "pending"
    TRAINING = "training"
    COMPLETED = "completed"
    FAILED = "failed"


# ===== 인증 관련 DTO =====

class UserRegisterRequest(BaseModel):
    """사용자 등록 요청"""
    email: str = Field(..., description="이메일 주소")
    password: str = Field(..., min_length=8, description="비밀번호 (최소 8자)")
    organization: Optional[str] = Field(None, description="조직명")

    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        """이메일 형식 검증"""
        if '@' not in v:
            raise ValueError('유효한 이메일 주소를 입력하세요')
        return v.lower()


class UserLoginRequest(BaseModel):
    """사용자 로그인 요청"""
    email: str = Field(..., description="이메일 주소")
    password: str = Field(..., description="비밀번호")


class TokenRefreshRequest(BaseModel):
    """토큰 갱신 요청"""
    refresh_token: str = Field(..., description="리프레시 토큰")


class AuthResponse(BaseModel):
    """인증 응답"""
    user_id: str = Field(..., description="사용자 ID")
    access_token: str = Field(..., description="액세스 토큰")
    refresh_token: str = Field(..., description="리프레시 토큰")
    token_type: str = Field(default="bearer", description="토큰 타입")


class TokenRefreshResponse(BaseModel):
    """토큰 갱신 응답"""
    access_token: str = Field(..., description="새로운 액세스 토큰")
    token_type: str = Field(default="bearer", description="토큰 타입")


# ===== 데이터 관리 DTO =====

class DataUploadRequest(BaseModel):
    """데이터 업로드 요청 메타데이터 (간소화 버전)"""
    name: str = Field(..., min_length=1, max_length=100, description="데이터셋 이름")
    # 모든 메타데이터는 LLM이 자동 분석하므로 제거됨
    # domain, frequency, description, date_column, target_column은 LLM이 자동 탐지


class BasicStats(BaseModel):
    """기본 통계"""
    rows: int = Field(..., description="행 개수")
    columns: int = Field(..., description="열 개수")
    date_range: Optional[Dict[str, str]] = Field(None, description="날짜 범위")
    missing_ratio: float = Field(..., description="결측치 비율")


class DataUploadResponse(BaseModel):
    """데이터 업로드 응답 (LLM 심층 분석 포함)"""
    dataset_id: str = Field(..., description="데이터셋 ID")
    file_url: str = Field(..., description="파일 URL")
    basic_stats: BasicStats = Field(..., description="기본 통계")
    message: str = Field(default="데이터 업로드가 완료되었습니다", description="응답 메시지")
    status: str = Field(default="success", description="상태")

    # LLM 자동 탐지 결과
    detected_domain: Optional[str] = Field(None, description="LLM이 감지한 도메인")
    detected_frequency: Optional[str] = Field(None, description="LLM이 감지한 데이터 빈도")
    detected_description: Optional[str] = Field(None, description="LLM이 생성한 데이터셋 설명")
    detected_date_column: Optional[str] = Field(None, description="LLM이 탐지한 날짜 컬럼")
    detected_target_column: Optional[str] = Field(None, description="LLM이 탐지한 타겟 컬럼")

    # 심층 분석 결과 (요약)
    has_seasonality: Optional[bool] = Field(None, description="계절성 존재 여부")
    seasonality_period: Optional[int] = Field(None, description="계절성 주기")
    trend_direction: Optional[str] = Field(None, description="트렌드 방향")
    outlier_count: Optional[int] = Field(None, description="이상치 개수")
    data_quality: Optional[str] = Field(None, description="데이터 품질 (low/moderate/high)")
    complexity: Optional[str] = Field(None, description="복잡도 (low/moderate/high)")

    analysis_confidence: Optional[float] = Field(None, description="전체 분석 신뢰도 (0.0-1.0)")


class DatasetInfo(BaseModel):
    """데이터셋 정보 (API 응답용)"""
    dataset_id: str = Field(..., description="데이터셋 ID")
    name: str = Field(..., description="데이터셋 이름")
    description: Optional[str] = Field(None, description="데이터셋 설명")
    domain: str = Field(..., description="도메인")
    frequency: str = Field(..., description="데이터 빈도")
    file_url: Optional[str] = Field(None, description="파일 URL (선택)")
    row_count: int = Field(..., description="행 개수")
    column_count: int = Field(..., description="열 개수")
    missing_ratio: float = Field(default=0.0, description="결측치 비율")
    date_range: Optional[Dict[str, Any]] = Field(None, description="날짜 범위")
    status: str = Field(..., description="데이터셋 상태")
    created_at: datetime = Field(..., description="생성 시각")
    updated_at: datetime = Field(..., description="수정 시각")


# ===== 분석 관련 DTO =====

class AnalysisInitRequest(BaseModel):
    """분석 초기화 요청"""
    dataset_id: str = Field(..., description="데이터셋 ID")
    analysis_type: AnalysisType = Field(..., description="분석 타입")
    custom_prompt: Optional[str] = Field(None, max_length=1000, description="커스텀 프롬프트")
    parameters: Optional[Dict[str, Any]] = Field(None, description="추가 파라미터")


class PatternInfo(BaseModel):
    """패턴 정보"""
    type: str = Field(..., description="패턴 타입")
    description: str = Field(..., description="패턴 설명")
    confidence: float = Field(..., ge=0.0, le=1.0, description="신뢰도")


class RAGReference(BaseModel):
    """RAG 참조 정보"""
    case_id: str = Field(..., description="케이스 ID (dataset_id)")
    domain: Optional[str] = Field(None, description="도메인")
    similarity_score: float = Field(..., ge=-1.0, le=1.0, description="유사도 점수 (코사인 유사도: -1~1)")
    description: str = Field(..., description="케이스 설명")
    insights: List[str] = Field(default_factory=list, description="인사이트 목록")


class AnalysisInitResponse(BaseModel):
    """분석 초기화 응답"""
    session_id: str = Field(..., description="세션 ID")
    initial_insights: Dict[str, Any] = Field(..., description="초기 인사이트")
    rag_references: List[RAGReference] = Field(default_factory=list, description="RAG 참조")
    quality_score: float = Field(..., ge=0.0, le=1.0, description="품질 점수")
    recommendations: List[str] = Field(default_factory=list, description="추천 사항")


# ===== 전처리 관련 DTO =====

class PreprocessingOptionsRequest(BaseModel):
    """전처리 옵션 생성 요청"""
    session_id: str = Field(..., description="세션 ID")
    dataset_id: str = Field(..., description="데이터셋 ID")


class RAGValidation(BaseModel):
    """RAG 검증 정보"""
    success_rate: float = Field(..., ge=0.0, le=1.0, description="성공률")
    similar_cases: int = Field(..., ge=0, description="유사 케이스 수")


class PreprocessingScenario(BaseModel):
    """전처리 시나리오"""
    scenario_id: str = Field(..., description="시나리오 ID")
    name: str = Field(..., description="시나리오 이름")
    description: str = Field(..., description="시나리오 설명")
    pipeline: List[Dict[str, Any]] = Field(..., description="전처리 파이프라인")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="신뢰도 점수")
    rag_validation: RAGValidation = Field(..., description="RAG 검증")
    preview_stats: Optional[Dict[str, Any]] = Field(None, description="미리보기 통계")


class PreprocessingOptionsResponse(BaseModel):
    """전처리 옵션 응답"""
    scenarios: List[PreprocessingScenario] = Field(..., description="시나리오 목록")
    recommended_count: int = Field(..., description="추천 시나리오 개수")


class PreprocessingRequest(BaseModel):
    """전처리 실행 요청"""
    session_id: str = Field(..., description="세션 ID")
    dataset_id: str = Field(..., description="데이터셋 ID")
    selected_scenarios: List[str] = Field(..., min_length=1, max_length=4, description="선택된 시나리오 ID 목록")
    scenarios_data: Optional[Dict[str, Any]] = Field(None, description="시나리오 전체 정보 (Redis 없을 때 사용)")
    custom_params: Optional[Dict[str, Any]] = Field(None, description="커스텀 파라미터")


class JobStatusResponse(BaseModel):
    """작업 상태 응답"""
    job_id: str = Field(..., description="작업 ID")
    status: JobStatus = Field(..., description="작업 상태")
    progress: float = Field(..., ge=0.0, le=1.0, description="진행률")
    results: Optional[Dict[str, Any]] = Field(None, description="결과 (완료 시)")
    error: Optional[str] = Field(None, description="에러 메시지 (실패 시)")
    estimated_time: Optional[int] = Field(None, description="예상 소요 시간 (초)")


# ===== MOMENT 모델 DTO =====

class ForecastRequest(BaseModel):
    """예측 요청"""
    preprocessed_data_id: str = Field(..., description="전처리된 데이터 ID")
    horizon: int = Field(..., gt=0, le=365, description="예측 기간")
    confidence_level: float = Field(0.95, ge=0.8, le=0.99, description="신뢰 수준")
    include_intervals: bool = Field(True, description="신뢰 구간 포함 여부")


class ForecastResponse(BaseModel):
    """예측 응답"""
    forecast_id: str = Field(..., description="예측 ID")
    predictions: List[float] = Field(..., description="예측값")
    timestamps: List[datetime] = Field(..., description="타임스탬프")
    confidence_intervals: Optional[Dict[str, List[float]]] = Field(None, description="신뢰 구간")
    metrics: Dict[str, float] = Field(..., description="평가 지표")
    visualization_url: Optional[str] = Field(None, description="시각화 URL")


class ClassificationRequest(BaseModel):
    """분류 요청"""
    preprocessed_data_id: str = Field(..., description="전처리된 데이터 ID")
    num_classes: int = Field(..., gt=1, description="클래스 개수")
    class_labels: Optional[List[str]] = Field(None, description="클래스 레이블")


class AnomalyDetectionRequest(BaseModel):
    """이상치 탐지 요청"""
    preprocessed_data_id: str = Field(..., description="전처리된 데이터 ID")
    sensitivity: float = Field(0.5, ge=0.1, le=0.9, description="민감도")


class AnomalyInfo(BaseModel):
    """이상치 정보"""
    index: int = Field(..., description="인덱스")
    timestamp: datetime = Field(..., description="타임스탬프")
    score: float = Field(..., description="이상치 점수")
    type: str = Field(..., description="이상치 타입")


class AnomalyDetectionResponse(BaseModel):
    """이상치 탐지 응답"""
    anomaly_id: str = Field(..., description="이상치 탐지 ID")
    anomalies: List[AnomalyInfo] = Field(..., description="이상치 목록")
    total_anomalies: int = Field(..., description="전체 이상치 개수")
    anomaly_rate: float = Field(..., description="이상치 비율")


# ===== 인사이트 관련 DTO =====

class InsightGenerationRequest(BaseModel):
    """인사이트 생성 요청"""
    session_id: str = Field(..., description="세션 ID")
    result_ids: List[str] = Field(..., min_length=1, description="결과 ID 목록")
    insight_type: InsightType = Field(..., description="인사이트 타입")


class DetailedInsight(BaseModel):
    """상세 인사이트"""
    category: str = Field(..., description="카테고리")
    finding: str = Field(..., description="발견 사항")
    confidence: float = Field(..., ge=0.0, le=1.0, description="신뢰도")
    evidence: List[str] = Field(default_factory=list, description="근거")


class Recommendation(BaseModel):
    """추천 사항"""
    action: str = Field(..., description="액션")
    priority: str = Field(..., description="우선순위 (high/medium/low)")
    expected_impact: str = Field(..., description="예상 임팩트")
    implementation_steps: List[str] = Field(default_factory=list, description="구현 단계")


class InsightResponse(BaseModel):
    """인사이트 응답"""
    insight_id: str = Field(..., description="인사이트 ID")
    summary: str = Field(..., description="요약")
    detailed_insights: List[DetailedInsight] = Field(..., description="상세 인사이트")
    visualizations: List[str] = Field(default_factory=list, description="시각화 URL 목록")
    recommendations: List[Recommendation] = Field(default_factory=list, description="추천 사항")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="신뢰도 점수")
    rag_enrichments: Dict[str, Any] = Field(default_factory=dict, description="RAG 보강 정보")


# ===== 에러 응답 DTO =====

class ErrorResponse(BaseModel):
    """에러 응답"""
    error: str = Field(..., description="에러 코드")
    message: str = Field(..., description="에러 메시지")
    details: Optional[Dict[str, Any]] = Field(None, description="상세 정보")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="타임스탬프")
    request_id: Optional[str] = Field(None, description="요청 ID")
    path: Optional[str] = Field(None, description="요청 경로")


# ===== 새로운 아키텍처 DTO =====

# --- AI Agent DTOs ---

class TaskRecommendationRequest(BaseModel):
    """Task 추천 Agent 요청"""
    dataset_id: str = Field(..., description="데이터셋 ID")
    dataset_summary: Optional[Dict[str, Any]] = Field(None, description="데이터셋 요약 정보 (선택)")
    user_preferences: Optional[Dict[str, Any]] = Field(None, description="사용자 선호도")


class TaskRecommendation(BaseModel):
    """추천된 분석 과제"""
    task_type: TaskType = Field(..., description="과제 타입")
    priority: int = Field(..., ge=1, le=5, description="우선순위 (1=최고)")
    confidence: float = Field(..., ge=0.0, le=1.0, description="신뢰도")
    rationale: str = Field(..., description="추천 근거")
    expected_value: str = Field(..., description="예상 비즈니스 가치")


class TaskRecommendationResponse(BaseModel):
    """Task 추천 Agent 응답"""
    recommendations: List[TaskRecommendation] = Field(..., description="추천 과제 목록")
    top_recommendation: TaskType = Field(..., description="최우선 추천 과제")
    rag_context: List[Dict[str, Any]] = Field(default_factory=list, description="RAG 컨텍스트")


class InsightRecommendationRequest(BaseModel):
    """Insight 추천 Agent 요청"""
    dataset_id: str = Field(..., description="데이터셋 ID")
    task_type: TaskType = Field(..., description="선택된 분석 과제")
    dataset_summary: Optional[Dict[str, Any]] = Field(None, description="데이터셋 요약 정보 (선택, 없으면 자동 조회)")


class InsightRecommendation(BaseModel):
    """추천된 인사이트"""
    category: str = Field(..., description="인사이트 카테고리")
    description: str = Field(..., description="인사이트 설명")
    metrics: List[str] = Field(..., description="관련 지표")
    confidence: float = Field(..., ge=0.0, le=1.0, description="신뢰도")


class InsightRecommendationResponse(BaseModel):
    """Insight 추천 Agent 응답"""
    insights: List[InsightRecommendation] = Field(..., description="추천 인사이트 목록")
    recommended_count: int = Field(..., ge=1, le=3, description="추천 개수 (1-3개)")
    rag_context: List[Dict[str, Any]] = Field(default_factory=list, description="RAG 컨텍스트")


class CustomInsightRequest(BaseModel):
    """사용자 직접 입력 인사이트 요청"""
    dataset_id: str = Field(..., description="데이터셋 ID")
    task_type: TaskType = Field(..., description="선택된 분석 과제")
    user_input: str = Field(..., min_length=10, max_length=500, description="사용자가 입력한 인사이트 (10-500자)")
    dataset_summary: Optional[Dict[str, Any]] = Field(None, description="데이터셋 요약 정보 (선택)")


class CustomInsightValidationResponse(BaseModel):
    """사용자 입력 인사이트 검증 응답"""
    original_input: str = Field(..., description="원본 사용자 입력")
    validated_insight: InsightRecommendation = Field(..., description="LLM이 검증/구체화한 인사이트")
    validation_notes: str = Field(..., description="검증 노트 (LLM 피드백)")
    is_valid: bool = Field(..., description="유효성 여부")
    suggested_improvements: List[str] = Field(default_factory=list, description="개선 제안")


class ConfirmCustomInsightRequest(BaseModel):
    """사용자 입력 인사이트 확인 요청"""
    dataset_id: str = Field(..., description="데이터셋 ID")
    task_type: TaskType = Field(..., description="선택된 분석 과제")
    confirmed_insight: InsightRecommendation = Field(..., description="사용자가 확인한 인사이트")
    dataset_summary: Optional[Dict[str, Any]] = Field(None, description="데이터셋 요약 정보 (선택)")


class SaveSelectedInsightsRequest(BaseModel):
    """선택된 인사이트 저장 요청 (ChromaDB + Firestore)"""
    dataset_id: str = Field(..., description="데이터셋 ID")
    task_type: TaskType = Field(..., description="선택된 분석 과제")
    selected_insights: List[InsightRecommendation] = Field(..., min_length=1, max_length=3, description="선택된 인사이트 (1-3개)")
    dataset_summary: Optional[Dict[str, Any]] = Field(None, description="데이터셋 요약 정보 (선택)")


class SaveSelectedInsightsResponse(BaseModel):
    """선택된 인사이트 저장 응답"""
    saved_count: int = Field(..., description="저장된 인사이트 개수")
    insight_ids: List[str] = Field(..., description="저장된 인사이트 ID 목록")
    message: str = Field(..., description="응답 메시지")


class PreprocessingRecommendationRequest(BaseModel):
    """Preprocessing 추천 Agent 요청"""
    dataset_id: str = Field(..., description="데이터셋 ID")
    task_type: TaskType = Field(..., description="선택된 분석 과제")
    selected_insights: List[str] = Field(..., description="선택된 인사이트 ID 목록")
    insight_requirements: Optional[List[str]] = Field(None, description="인사이트 요구사항 (선택, 없으면 자동 조회)")
    dataset_summary: Optional[Dict[str, Any]] = Field(None, description="데이터셋 요약 정보 (선택, 없으면 자동 조회)")


class PreprocessingStep(BaseModel):
    """전처리 단계"""
    step_name: str = Field(..., description="단계 이름")
    method: str = Field(..., description="전처리 방법")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="파라미터")
    rationale: str = Field(..., description="근거")


class PreprocessingPipeline(BaseModel):
    """전처리 파이프라인"""
    pipeline_id: str = Field(..., description="파이프라인 ID")
    name: str = Field(..., description="파이프라인 이름")
    steps: List[PreprocessingStep] = Field(..., description="전처리 단계 목록")
    confidence: float = Field(..., ge=0.0, le=1.0, description="신뢰도")
    expected_improvement: str = Field(..., description="예상 개선 효과")


class PreprocessingRecommendationResponse(BaseModel):
    """Preprocessing 추천 Agent 응답"""
    pipelines: List[PreprocessingPipeline] = Field(..., description="추천 파이프라인 (1-3개)")
    recommended_pipeline_id: str = Field(..., description="최우선 추천 파이프라인 ID")
    rag_context: List[Dict[str, Any]] = Field(default_factory=list, description="RAG 컨텍스트")


class SavePreprocessingPipelineRequest(BaseModel):
    """전처리 파이프라인 저장 요청 (ChromaDB + Firestore)"""
    dataset_id: str = Field(..., description="데이터셋 ID")
    task_type: TaskType = Field(..., description="분석 과제")
    selected_pipeline: PreprocessingPipeline = Field(..., description="선택된 파이프라인")
    dataset_summary: Optional[Dict[str, Any]] = Field(None, description="데이터셋 요약 (advanced_analysis 포함)")
    execution_success: bool = Field(True, description="실행 성공 여부")
    processing_time: float = Field(0.0, ge=0.0, description="처리 시간(초)")


class SavePreprocessingPipelineResponse(BaseModel):
    """전처리 파이프라인 저장 응답"""
    saved_count: int = Field(..., description="저장된 파이프라인 개수")
    pipeline_id: str = Field(..., description="저장된 파이프라인 ID")
    message: str = Field(..., description="응답 메시지")


# --- Fine-tuning DTOs ---

class FineTuningRequest(BaseModel):
    """Fine-tuning 요청"""
    preprocessed_dataset_id: str = Field(..., description="전처리된 데이터셋 ID")
    task_type: TaskType = Field(..., description="분석 과제 타입")

    # 공통 학습 파라미터
    epochs: int = Field(10, ge=1, le=100, description="학습 에포크 (기본값: 10)")
    batch_size: Optional[int] = Field(32, ge=1, le=128, description="배치 크기")
    learning_rate: Optional[float] = Field(1e-4, gt=0, description="학습률")
    train_ratio: Optional[float] = Field(0.8, ge=0.5, le=0.9, description="학습 데이터 비율 (기본값: 0.8)")

    # Task별 파라미터
    # Forecasting용
    context_length: int = Field(512, ge=64, le=1024, description="입력 시퀀스 길이 (기본값: 512)")
    forecast_horizon: Optional[int] = Field(192, ge=1, le=720, description="예측 기간 (Forecasting용)")

    # Classification용
    num_classes: Optional[int] = Field(None, ge=2, description="클래스 개수 (Classification용, 필수)")
    label_column: Optional[str] = Field(None, description="라벨 컬럼명 (Classification용, 필수)")

    # Anomaly Detection용
    mask_ratio: Optional[float] = Field(0.0, ge=0.0, le=0.5, description="Masking 비율 (Anomaly Detection용)")

    # 공통 옵션
    target_column: Optional[str] = Field(None, description="타겟 컬럼명 (없으면 첫 번째 숫자 컬럼 사용)")
    target_columns: Optional[List[str]] = Field(None, description="타겟 컬럼 리스트 (다변량 시계열용)")

    @field_validator('num_classes')
    @classmethod
    def validate_num_classes_for_classification(cls, v, info):
        """Classification task에서는 num_classes 필수"""
        task_type = info.data.get('task_type')
        if task_type == TaskType.CLASSIFICATION and v is None:
            raise ValueError("Classification task에는 num_classes가 필수입니다")
        return v

    @field_validator('label_column')
    @classmethod
    def validate_label_column_for_classification(cls, v, info):
        """Classification task에서는 label_column 필수"""
        task_type = info.data.get('task_type')
        if task_type == TaskType.CLASSIFICATION and not v:
            raise ValueError("Classification task에는 label_column이 필수입니다")
        return v


class TrainingMetrics(BaseModel):
    """학습 메트릭"""
    epoch: int = Field(..., description="현재 에포크")
    train_loss: float = Field(..., description="학습 손실")
    val_loss: Optional[float] = Field(None, description="검증 손실")
    learning_rate: float = Field(..., description="현재 학습률")
    timestamp: datetime = Field(..., description="타임스탬프")


class FineTuningResponse(BaseModel):
    """Fine-tuning 응답"""
    model_config = {"protected_namespaces": ()}

    model_id: str = Field(..., description="Fine-tuned 모델 ID")
    job_id: str = Field(..., description="학습 작업 ID")
    status: TrainingStatus = Field(..., description="학습 상태")
    created_at: datetime = Field(..., description="생성 시각")


class FineTuningStatusRequest(BaseModel):
    """Fine-tuning 상태 조회 요청"""
    job_id: str = Field(..., description="학습 작업 ID")


class FineTuningStatusResponse(BaseModel):
    """Fine-tuning 상태 응답"""
    model_config = {"protected_namespaces": ()}

    job_id: str = Field(..., description="학습 작업 ID")
    model_id: str = Field(..., description="모델 ID")
    status: TrainingStatus = Field(..., description="학습 상태")
    current_epoch: int = Field(..., description="현재 에포크")
    total_epochs: int = Field(default=10, description="전체 에포크")
    progress: float = Field(..., ge=0.0, le=1.0, description="진행률")
    metrics: List[TrainingMetrics] = Field(default_factory=list, description="학습 메트릭 히스토리")
    estimated_time_remaining: Optional[int] = Field(None, description="예상 남은 시간 (초)")
    error: Optional[str] = Field(None, description="에러 메시지 (실패 시)")


class ModelInferenceRequest(BaseModel):
    """Fine-tuned 모델 추론 요청"""
    model_config = {"protected_namespaces": ()}

    model_id: str = Field(..., description="Fine-tuned 모델 ID")
    input_data_id: str = Field(..., description="입력 데이터 ID")
    task_type: TaskType = Field(..., description="분석 과제 타입")
    parameters: Optional[Dict[str, Any]] = Field(None, description="추론 파라미터")


class ModelInferenceResponse(BaseModel):
    """Fine-tuned 모델 추론 응답"""
    model_config = {"protected_namespaces": ()}

    inference_id: str = Field(..., description="추론 ID")
    model_id: str = Field(..., description="모델 ID")
    task_type: TaskType = Field(..., description="과제 타입")
    predictions: List[Any] = Field(..., description="예측 결과")
    confidence_scores: Optional[List[float]] = Field(None, description="신뢰도 점수")
    metrics: Optional[Dict[str, float]] = Field(None, description="평가 지표")
    created_at: datetime = Field(..., description="생성 시각")


# --- Model 관리 DTOs ---

class ModelSaveRequest(BaseModel):
    """Fine-tuned 모델 저장 요청"""
    model_config = {"protected_namespaces": ()}

    model_id: str = Field(..., description="모델 ID")
    model_name: str = Field(..., min_length=1, max_length=100, description="모델 이름")
    task_type: TaskType = Field(..., description="분석 과제 타입")
    dataset_id: str = Field(..., description="학습에 사용된 데이터셋 ID")
    performance_metrics: Dict[str, float] = Field(..., description="성능 지표")
    hyperparameters: Dict[str, Any] = Field(..., description="하이퍼파라미터")
    description: Optional[str] = Field(None, max_length=500, description="모델 설명")
    tags: Optional[List[str]] = Field(default_factory=list, description="태그")


class ModelSaveResponse(BaseModel):
    """Fine-tuned 모델 저장 응답"""
    model_config = {"protected_namespaces": ()}

    model_id: str = Field(..., description="모델 ID")
    storage_path: str = Field(..., description="모델 저장 경로")
    chromadb_indexed: bool = Field(..., description="ChromaDB 인덱싱 여부")
    message: str = Field(default="모델이 성공적으로 저장되었습니다", description="응답 메시지")


class ModelInfo(BaseModel):
    """모델 정보"""
    model_config = {"protected_namespaces": ()}

    model_id: str = Field(..., description="모델 ID")
    model_name: str = Field(..., description="모델 이름")
    task_type: TaskType = Field(..., description="분석 과제 타입")
    dataset_id: str = Field(..., description="학습 데이터셋 ID")
    performance_metrics: Dict[str, float] = Field(..., description="성능 지표")
    hyperparameters: Dict[str, Any] = Field(..., description="하이퍼파라미터")
    description: Optional[str] = Field(None, description="모델 설명")
    tags: List[str] = Field(default_factory=list, description="태그")
    created_at: datetime = Field(..., description="생성 시각")
    storage_path: str = Field(..., description="저장 경로")


class ModelSearchRequest(BaseModel):
    """모델 검색 요청"""
    model_config = {"protected_namespaces": ()}

    query: Optional[str] = Field(None, description="검색 쿼리")
    task_type: Optional[TaskType] = Field(None, description="과제 타입 필터")
    min_performance: Optional[float] = Field(None, ge=0.0, le=1.0, description="최소 성능 점수")
    tags: Optional[List[str]] = Field(None, description="태그 필터")
    top_k: int = Field(5, ge=1, le=20, description="검색 결과 개수")


class ModelSearchResponse(BaseModel):
    """모델 검색 응답"""
    model_config = {"protected_namespaces": ()}

    models: List[ModelInfo] = Field(..., description="검색된 모델 목록")
    total_count: int = Field(..., description="전체 검색 결과 개수")


# --- Dashboard DTOs ---

class DashboardRequest(BaseModel):
    """대시보드 요청"""
    model_config = {"protected_namespaces": ()}

    model_id: str = Field(..., description="Fine-tuned 모델 ID")
    inference_id: Optional[str] = Field(None, description="추론 ID (선택)")


class DashboardResponse(BaseModel):
    """대시보드 응답"""
    # Pydantic v2: model_ protected namespace 회피
    finetuned_model_summary: Dict[str, Any] = Field(..., description="Fine-tuned 모델 요약")
    inference_results: Optional[Dict[str, Any]] = Field(None, description="추론 결과")
    visualizations: List[str] = Field(default_factory=list, description="시각화 URL 목록")
    insights: List[DetailedInsight] = Field(default_factory=list, description="인사이트")
    recommendations: List[Recommendation] = Field(default_factory=list, description="추천 사항")
    performance_metrics: Dict[str, float] = Field(..., description="성능 지표")


# --- Preprocessing Execution DTOs ---

class PreprocessingPreviewRequest(BaseModel):
    """전처리 미리보기 요청"""
    dataset_id: str = Field(..., description="데이터셋 ID")
    task_type: str = Field(..., description="태스크 타입 (예: forecasting, classification)")
    pipeline_ids: List[str] = Field(..., min_length=1, max_length=3, description="선택된 파이프라인 ID 목록 (1-3개)")


class DatasetComparison(BaseModel):
    """데이터셋 비교 결과"""
    pipeline_id: str = Field(..., description="파이프라인 ID")
    pipeline_name: str = Field(..., description="파이프라인 이름")
    original_sample: List[Dict[str, Any]] = Field(..., description="원본 데이터 샘플 (head 10) - 딕셔너리 리스트")
    processed_sample: List[Dict[str, Any]] = Field(..., description="전처리 데이터 샘플 (head 10) - 딕셔너리 리스트")
    statistics_comparison: Dict[str, Any] = Field(..., description="통계 비교")
    changes_summary: str = Field(..., description="변경 사항 요약")


class PreprocessingPreviewResponse(BaseModel):
    """전처리 미리보기 응답"""
    preview_id: str = Field(..., description="미리보기 ID")
    pipelines_preview: List[DatasetComparison] = Field(..., description="파이프라인별 미리보기 목록")
    overall_changes: str = Field(..., description="전체 변경 사항 요약")
    recommendation: str = Field(..., description="전처리 추천 이유")


class PreprocessingExecuteRequest(BaseModel):
    """전처리 실행 요청"""
    preview_id: str = Field(..., description="미리보기 ID (승인 확인용)")
    dataset_id: str = Field(..., description="데이터셋 ID")
    task_type: str = Field(..., description="태스크 타입 (예: forecasting, classification)")
    approved_pipeline_ids: List[str] = Field(..., min_length=1, max_length=3, description="승인된 파이프라인 ID 목록")


class ProcessedDatasetInfo(BaseModel):
    """전처리된 데이터셋 정보"""
    preprocessed_dataset_id: str = Field(..., description="전처리 데이터셋 ID")
    pipeline_id: str = Field(..., description="사용된 파이프라인 ID")
    pipeline_name: str = Field(..., description="파이프라인 이름")
    file_url: str = Field(..., description="Firebase Storage URL")
    row_count: int = Field(..., description="행 개수")
    column_count: int = Field(..., description="열 개수")
    file_size: int = Field(..., description="파일 크기 (bytes)")
    processing_time: float = Field(..., description="처리 시간 (초)")


class PreprocessingExecuteResponse(BaseModel):
    """전처리 실행 응답"""
    job_id: str = Field(..., description="작업 ID")
    processed_datasets: List[ProcessedDatasetInfo] = Field(..., description="전처리된 데이터셋 목록")
    status: str = Field(default="completed", description="작업 상태")
    total_processing_time: float = Field(..., description="총 처리 시간 (초)")


# ===== Insight Prediction DTO =====

class InsightPredictionRequest(BaseModel):
    """인사이트 기반 예측 요청"""
    insight_category: str = Field(..., description="검증할 인사이트 카테고리")
    dataset_id: Optional[str] = Field(None, description="예측할 데이터셋 ID (없으면 학습 데이터 사용)")


class InsightPredictionResponse(BaseModel):
    """인사이트 기반 예측 응답 (LLM 생성 대시보드 포함)"""
    prediction_id: str = Field(..., description="예측 ID")
    insight_category: str = Field(..., description="인사이트 카테고리")
    status: str = Field(..., description="검증 상태 (validated/rejected/partial)")

    # LLM 생성 대시보드 정보
    llm_summary: str = Field(..., description="LLM이 생성한 한 줄 요약")
    llm_analysis: str = Field(..., description="LLM이 작성한 상세 분석 (마크다운)")
    llm_recommendations: List[str] = Field(default_factory=list, description="LLM 추천 사항 목록")

    # 예측 데이터
    predictions: List[float] = Field(default_factory=list, description="예측값 배열")
    confidence_score: float = Field(..., description="예측 신뢰도 (0.0-1.0)")
    metrics: Dict[str, float] = Field(default_factory=dict, description="평가 지표 (MSE, MAE 등)")

    # 시각화
    chart_config: Optional[Dict[str, Any]] = Field(None, description="Plotly chart JSON 설정")

    # 메타데이터
    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")
