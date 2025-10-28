"""
데이터베이스 스키마 모델 정의
Firestore 문서 구조를 Python 클래스로 정의합니다.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


# ===== Enums =====

class SubscriptionTier(str, Enum):
    """구독 티어"""
    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class DatasetStatus(str, Enum):
    """데이터셋 상태"""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class SessionStatus(str, Enum):
    """세션 상태"""
    INITIALIZED = "initialized"
    PREPROCESSING = "preprocessing"
    MODELING = "modeling"
    COMPLETED = "completed"
    FAILED = "failed"


class ModelType(str, Enum):
    """모델 타입"""
    FORECAST = "forecast"
    CLASSIFICATION = "classification"
    ANOMALY = "anomaly"
    EMBEDDING = "embedding"


# ===== User Collection =====

class APIUsage(BaseModel):
    """API 사용량 정보"""
    monthly_quota: int = Field(default=1000, description="월간 할당량")
    used: int = Field(default=0, description="사용량")
    reset_date: datetime = Field(default_factory=datetime.utcnow, description="리셋 날짜")


class User(BaseModel):
    """사용자 모델"""
    user_id: str = Field(..., description="사용자 ID (Primary Key)")
    email: str = Field(..., description="이메일 주소")
    hashed_password: str = Field(..., description="해시된 비밀번호")
    organization: Optional[str] = Field(None, description="조직명")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")
    last_login: Optional[datetime] = Field(None, description="마지막 로그인 시각")
    subscription_tier: SubscriptionTier = Field(default=SubscriptionTier.FREE, description="구독 티어")
    api_usage: APIUsage = Field(default_factory=APIUsage, description="API 사용량")
    is_active: bool = Field(default=True, description="활성화 여부")


# ===== Dataset Collection =====

class DatasetMetadata(BaseModel):
    """데이터셋 메타데이터"""
    name: str = Field(..., description="데이터셋 이름")
    description: Optional[str] = Field(None, description="데이터셋 설명")
    domain: str = Field(..., description="도메인")
    frequency: str = Field(..., description="데이터 빈도")
    columns: List[str] = Field(default_factory=list, description="컬럼 목록")
    date_column: Optional[str] = Field(None, description="날짜 컬럼")
    target_column: Optional[str] = Field(None, description="타겟 컬럼")


class DateRange(BaseModel):
    """날짜 범위"""
    start: datetime = Field(..., description="시작 날짜")
    end: datetime = Field(..., description="종료 날짜")


class AdvancedAnalysis(BaseModel):
    """LLM 기반 심층 분석 결과"""
    # 시계열 패턴
    has_seasonality: bool = Field(default=False, description="계절성 존재 여부")
    seasonality_period: Optional[int] = Field(None, description="계절성 주기 (예: 7=주간)")
    seasonality_strength: Optional[float] = Field(None, description="계절성 강도 (0.0-1.0)")

    trend_direction: str = Field(default="flat", description="트렌드 방향 (upward/downward/flat)")
    trend_coefficient: Optional[float] = Field(None, description="트렌드 계수")

    stationarity: bool = Field(default=False, description="정상성 (ADF test)")
    adf_pvalue: Optional[float] = Field(None, description="ADF test p-value")

    # 이상치 분석
    outlier_count: int = Field(default=0, description="이상치 개수")
    outlier_ratio: float = Field(default=0.0, description="이상치 비율")
    outlier_method: str = Field(default="iqr", description="이상치 탐지 방법")

    # 자기상관 (Autocorrelation)
    autocorr_lag1: Optional[float] = Field(None, description="Lag 1 자기상관")
    autocorr_lag7: Optional[float] = Field(None, description="Lag 7 자기상관")
    autocorr_significant_lags: List[int] = Field(default_factory=list, description="유의미한 자기상관 lag")

    # 다변량 분석
    column_correlations: Dict[str, float] = Field(default_factory=dict, description="주요 컬럼 간 상관관계")
    highly_correlated_pairs: List[Dict[str, Any]] = Field(default_factory=list, description="강한 상관관계 쌍")

    # 데이터 품질
    complexity: str = Field(default="moderate", description="복잡도 (low/moderate/high)")
    data_quality: str = Field(default="moderate", description="데이터 품질 (low/moderate/high)")

    # 추가 통계
    volatility: Optional[float] = Field(None, description="변동성 (표준편차/평균)")
    skewness: Optional[float] = Field(None, description="왜도")
    kurtosis: Optional[float] = Field(None, description="첨도")


class DatasetStatistics(BaseModel):
    """데이터셋 통계"""
    row_count: int = Field(..., description="행 개수")
    column_count: int = Field(..., description="열 개수")
    date_range: Optional[DateRange] = Field(None, description="날짜 범위")
    missing_ratio: float = Field(default=0.0, description="결측치 비율")
    basic_stats: Dict[str, Any] = Field(default_factory=dict, description="기본 통계")

    # 심층 분석 결과 추가
    advanced_analysis: Optional[AdvancedAnalysis] = Field(None, description="LLM 기반 심층 분석 결과")


class EmbeddingMetadata(BaseModel):
    """임베딩 메타데이터"""
    has_embedding: bool = Field(default=False, description="임베딩 존재 여부")
    embedding_dimension: Optional[int] = Field(None, description="임베딩 차원")
    embedding_method: Optional[str] = Field(None, description="임베딩 생성 방법")
    text_embedding_dim: Optional[int] = Field(None, description="텍스트 임베딩 차원")
    stats_embedding_dim: Optional[int] = Field(None, description="통계 임베딩 차원")
    chromadb_indexed: bool = Field(default=False, description="ChromaDB 인덱싱 여부")
    chromadb_collection: Optional[str] = Field(None, description="ChromaDB 컬렉션명")
    embedding_created_at: Optional[datetime] = Field(None, description="임베딩 생성 시각")


class Dataset(BaseModel):
    """데이터셋 모델"""
    dataset_id: str = Field(..., description="데이터셋 ID (Primary Key)")
    user_id: str = Field(..., description="사용자 ID (Foreign Key)")
    file_url: str = Field(..., description="파일 URL (Firebase Storage)")
    metadata: DatasetMetadata = Field(..., description="메타데이터")
    statistics: DatasetStatistics = Field(..., description="통계 정보")
    embedding_metadata: Optional[EmbeddingMetadata] = Field(None, description="임베딩 메타데이터")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="수정 시각")
    status: DatasetStatus = Field(default=DatasetStatus.UPLOADED, description="상태")


# ===== Analysis Session Collection =====

class Pattern(BaseModel):
    """패턴 정보"""
    type: str = Field(..., description="패턴 타입")
    description: str = Field(..., description="패턴 설명")
    confidence: float = Field(..., description="신뢰도")
    characteristics: Dict[str, Any] = Field(default_factory=dict, description="특성")


class InitialInsights(BaseModel):
    """초기 인사이트"""
    patterns: List[Pattern] = Field(default_factory=list, description="패턴 목록")
    quality_score: float = Field(..., description="품질 점수")
    llm_analysis: str = Field(default="", description="LLM 분석 결과")
    rag_references: List[str] = Field(default_factory=list, description="RAG 참조 ID 목록")


class PipelineStep(BaseModel):
    """파이프라인 스텝"""
    step: str = Field(..., description="스텝 이름")
    params: Dict[str, Any] = Field(default_factory=dict, description="파라미터")


class RAGValidationInfo(BaseModel):
    """RAG 검증 정보"""
    success_rate: float = Field(..., description="성공률")
    similar_cases: int = Field(..., description="유사 케이스 수")
    reference_ids: List[str] = Field(default_factory=list, description="참조 ID 목록")


class PreprocessingScenario(BaseModel):
    """전처리 시나리오"""
    scenario_id: str = Field(..., description="시나리오 ID")
    session_id: str = Field(..., description="세션 ID")
    name: str = Field(..., description="시나리오 이름")
    description: str = Field(..., description="시나리오 설명")
    pipeline: List[PipelineStep] = Field(default_factory=list, description="파이프라인")
    confidence_score: float = Field(..., description="신뢰도 점수")
    rag_validation: RAGValidationInfo = Field(..., description="RAG 검증")
    processed_data_url: Optional[str] = Field(None, description="처리된 데이터 URL")
    statistics: Optional[Dict[str, Any]] = Field(None, description="통계")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")


class AnalysisSession(BaseModel):
    """분석 세션 모델"""
    session_id: str = Field(..., description="세션 ID (Primary Key)")
    dataset_id: str = Field(..., description="데이터셋 ID (Foreign Key)")
    user_id: str = Field(..., description="사용자 ID (Foreign Key)")
    analysis_type: str = Field(..., description="분석 타입")
    initial_insights: InitialInsights = Field(..., description="초기 인사이트")
    preprocessing_scenarios: List[PreprocessingScenario] = Field(default_factory=list, description="전처리 시나리오")
    selected_scenarios: List[str] = Field(default_factory=list, description="선택된 시나리오 ID")
    status: SessionStatus = Field(default=SessionStatus.INITIALIZED, description="상태")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="수정 시각")


# ===== Model Results Collection =====

class ModelResults(BaseModel):
    """모델 결과"""
    predictions: Optional[List[Any]] = Field(None, description="예측값")
    metrics: Optional[Dict[str, float]] = Field(None, description="평가 지표")
    visualizations: Optional[List[str]] = Field(None, description="시각화 URL")


class PerformanceMetrics(BaseModel):
    """성능 지표"""
    accuracy: Optional[float] = Field(None, description="정확도")
    mae: Optional[float] = Field(None, description="MAE")
    rmse: Optional[float] = Field(None, description="RMSE")
    f1_score: Optional[float] = Field(None, description="F1 Score")
    execution_time: float = Field(..., description="실행 시간 (초)")


class ModelResult(BaseModel):
    """모델 결과 모델"""
    result_id: str = Field(..., description="결과 ID (Primary Key)")
    session_id: str = Field(..., description="세션 ID (Foreign Key)")
    scenario_id: str = Field(..., description="시나리오 ID (Foreign Key)")
    inference_type: ModelType = Field(..., description="추론 타입")
    inference_params: Dict[str, Any] = Field(default_factory=dict, description="추론 파라미터")
    results: ModelResults = Field(..., description="결과")
    performance_metrics: PerformanceMetrics = Field(..., description="성능 지표")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")

    model_config = {"protected_namespaces": ()}


# ===== Insights Collection =====

class DetailedInsightItem(BaseModel):
    """상세 인사이트 항목"""
    category: str = Field(..., description="카테고리")
    finding: str = Field(..., description="발견 사항")
    confidence: float = Field(..., description="신뢰도")
    evidence: List[str] = Field(default_factory=list, description="근거")


class RecommendationItem(BaseModel):
    """추천 항목"""
    action: str = Field(..., description="액션")
    priority: str = Field(..., description="우선순위")
    expected_impact: str = Field(..., description="예상 임팩트")
    implementation_steps: List[str] = Field(default_factory=list, description="구현 단계")


class RAGEnrichments(BaseModel):
    """RAG 보강 정보"""
    similar_cases: List[str] = Field(default_factory=list, description="유사 케이스")
    industry_benchmarks: Dict[str, Any] = Field(default_factory=dict, description="산업 벤치마크")
    best_practices: List[str] = Field(default_factory=list, description="모범 사례")


class InsightFeedback(BaseModel):
    """인사이트 피드백"""
    rating: int = Field(..., ge=1, le=5, description="평점 (1-5)")
    useful_insights: List[str] = Field(default_factory=list, description="유용한 인사이트")
    applied_recommendations: List[str] = Field(default_factory=list, description="적용된 추천 사항")
    feedback_date: datetime = Field(default_factory=datetime.utcnow, description="피드백 날짜")


class Insight(BaseModel):
    """인사이트 모델"""
    insight_id: str = Field(..., description="인사이트 ID (Primary Key)")
    session_id: str = Field(..., description="세션 ID (Foreign Key)")
    user_id: str = Field(..., description="사용자 ID (Foreign Key)")
    type: str = Field(..., description="인사이트 타입")
    summary: str = Field(..., description="요약")
    detailed_insights: List[DetailedInsightItem] = Field(default_factory=list, description="상세 인사이트")
    recommendations: List[RecommendationItem] = Field(default_factory=list, description="추천 사항")
    rag_enrichments: RAGEnrichments = Field(default_factory=RAGEnrichments, description="RAG 보강")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")
    feedback: Optional[InsightFeedback] = Field(None, description="피드백")


# ===== ChromaDB Metadata Schemas =====

class TimeSeriesPatternMetadata(BaseModel):
    """시계열 패턴 메타데이터 (ChromaDB)"""
    pattern_type: str = Field(..., description="패턴 타입")
    domain: str = Field(..., description="도메인")
    frequency: str = Field(..., description="빈도")
    dataset_id: str = Field(..., description="데이터셋 ID")
    session_id: str = Field(..., description="세션 ID")
    quality_score: float = Field(..., description="품질 점수")
    characteristics: Dict[str, Any] = Field(default_factory=dict, description="특성")
    preprocessing_applied: List[str] = Field(default_factory=list, description="적용된 전처리")
    inference_performance: Dict[str, float] = Field(default_factory=dict, description="추론 성능")
    created_at: str = Field(..., description="생성 시각 (ISO 형식)")

    model_config = {"protected_namespaces": ()}


class PreprocessingPipelineMetadata(BaseModel):
    """전처리 파이프라인 메타데이터 (ChromaDB)"""
    pipeline_name: str = Field(..., description="파이프라인 이름")
    steps: List[str] = Field(default_factory=list, description="스텝 목록")
    input_characteristics: Dict[str, Any] = Field(default_factory=dict, description="입력 특성")
    output_improvement: Dict[str, float] = Field(default_factory=dict, description="출력 개선")
    domain: str = Field(..., description="도메인")
    success_rate: float = Field(..., description="성공률")
    usage_count: int = Field(default=0, description="사용 횟수")
    created_at: str = Field(..., description="생성 시각 (ISO 형식)")


class BusinessInsightMetadata(BaseModel):
    """비즈니스 인사이트 메타데이터 (ChromaDB)"""
    domain: str = Field(..., description="도메인")
    insight_type: str = Field(..., description="인사이트 타입")
    pattern_context: Dict[str, Any] = Field(default_factory=dict, description="패턴 컨텍스트")
    business_impact: Dict[str, Any] = Field(default_factory=dict, description="비즈니스 임팩트")
    recommendations: List[str] = Field(default_factory=list, description="추천 사항")
    validated: bool = Field(default=False, description="검증 여부")
    feedback_score: Optional[float] = Field(None, description="피드백 점수")
    created_at: str = Field(..., description="생성 시각 (ISO 형식)")


class AnomalyPatternMetadata(BaseModel):
    """이상 패턴 메타데이터 (ChromaDB)"""
    anomaly_type: str = Field(..., description="이상 타입")
    domain: str = Field(..., description="도메인")
    severity: str = Field(..., description="심각도")
    pattern_signature: Dict[str, Any] = Field(default_factory=dict, description="패턴 시그니처")
    detection_method: str = Field(..., description="탐지 방법")
    false_positive_rate: float = Field(..., description="오탐률")
    business_context: str = Field(..., description="비즈니스 컨텍스트")
    mitigation_strategies: List[str] = Field(default_factory=list, description="완화 전략")
    created_at: str = Field(..., description="생성 시각 (ISO 형식)")


class FineTunedModelMetadata(BaseModel):
    """Fine-tuned 모델 메타데이터 (ChromaDB - 5번째 컬렉션)"""
    model_config = {"protected_namespaces": ()}

    finetuned_model_id: str = Field(..., description="Fine-tuned 모델 ID")
    model_name: str = Field(..., description="모델 이름")
    task_type: str = Field(..., description="분석 과제 타입")
    base_model: str = Field(default="MOMENT-1-base", description="기본 모델")

    # 학습 정보
    dataset_id: str = Field(..., description="학습 데이터셋 ID")
    domain: str = Field(..., description="도메인")
    epochs: int = Field(..., description="학습 에포크")

    # 성능 지표
    performance_metrics: Dict[str, float] = Field(default_factory=dict, description="성능 지표")
    best_val_loss: Optional[float] = Field(None, description="최고 검증 손실")

    # 하이퍼파라미터
    hyperparameters: Dict[str, Any] = Field(default_factory=dict, description="하이퍼파라미터")

    # 메타 정보
    description: Optional[str] = Field(None, description="모델 설명")
    tags: List[str] = Field(default_factory=list, description="태그")
    storage_path: str = Field(..., description="모델 저장 경로")
    created_at: str = Field(..., description="생성 시각 (ISO 형식)")

    # 사용 통계
    inference_count: int = Field(default=0, description="추론 횟수")
    average_inference_time: Optional[float] = Field(None, description="평균 추론 시간 (초)")


# ===== 새로운 아키텍처 Firestore 스키마 =====

# --- AI Agent Recommendations Collection ---

class TaskRecommendationRecord(BaseModel):
    """Task 추천 기록"""
    task_type: str = Field(..., description="추천된 과제 타입")
    priority: int = Field(..., description="우선순위")
    confidence: float = Field(..., description="신뢰도")
    rationale: str = Field(..., description="추천 근거")
    expected_value: str = Field(..., description="예상 비즈니스 가치")


class InsightRecommendationRecord(BaseModel):
    """Insight 추천 기록"""
    category: str = Field(..., description="인사이트 카테고리")
    description: str = Field(..., description="인사이트 설명")
    metrics: List[str] = Field(default_factory=list, description="관련 지표")
    confidence: float = Field(..., description="신뢰도")


class PreprocessingPipelineRecord(BaseModel):
    """Preprocessing 파이프라인 추천 기록"""
    pipeline_id: str = Field(..., description="파이프라인 ID")
    pipeline_name: str = Field(..., description="파이프라인 이름")
    steps: List[Dict[str, Any]] = Field(default_factory=list, description="전처리 단계")
    confidence: float = Field(..., description="신뢰도")
    expected_improvement: str = Field(..., description="예상 개선 효과")


class AgentRecommendation(BaseModel):
    """AI Agent 추천 모델"""
    recommendation_id: str = Field(..., description="추천 ID (Primary Key)")
    embedding_id: str = Field(..., description="임베딩 ID (Foreign Key)")
    user_id: str = Field(..., description="사용자 ID (Foreign Key)")
    dataset_id: str = Field(..., description="데이터셋 ID (Foreign Key)")

    # Task Agent 결과
    task_recommendations: List[TaskRecommendationRecord] = Field(default_factory=list, description="Task 추천 목록")
    selected_task_type: Optional[str] = Field(None, description="사용자가 선택한 과제 타입")

    # Insight Agent 결과
    insight_recommendations: List[InsightRecommendationRecord] = Field(default_factory=list, description="Insight 추천 목록")
    selected_insights: List[str] = Field(default_factory=list, description="사용자가 선택한 인사이트")

    # Preprocessing Agent 결과
    preprocessing_pipelines: List[PreprocessingPipelineRecord] = Field(default_factory=list, description="전처리 파이프라인 목록")
    selected_pipeline_id: Optional[str] = Field(None, description="사용자가 선택한 파이프라인 ID")

    # RAG 컨텍스트
    rag_contexts: Dict[str, List[Dict[str, Any]]] = Field(default_factory=dict, description="각 Agent의 RAG 컨텍스트")

    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="수정 시각")


# --- Fine-tuned Models Collection ---

class FineTuningConfig(BaseModel):
    """Fine-tuning 설정"""
    base_model: str = Field(default="MOMENT-1-base", description="기본 모델")
    task_type: str = Field(..., description="분석 과제 타입")
    epochs: int = Field(default=10, description="학습 에포크")
    batch_size: int = Field(default=32, description="배치 크기")
    learning_rate: float = Field(default=1e-4, description="학습률")
    validation_split: float = Field(default=0.2, description="검증 데이터 비율")
    optimizer: str = Field(default="AdamW", description="옵티마이저")
    scheduler: Optional[str] = Field(None, description="스케줄러")


class TrainingMetricsRecord(BaseModel):
    """학습 메트릭 기록"""
    epoch: int = Field(..., description="에포크 번호")
    train_loss: float = Field(..., description="학습 손실")
    val_loss: Optional[float] = Field(None, description="검증 손실")
    learning_rate: float = Field(..., description="학습률")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="타임스탬프")


class FineTunedModel(BaseModel):
    """Fine-tuned 모델"""
    # Pydantic v2: model_ protected namespace 회피
    finetuned_model_id: str = Field(..., description="Fine-tuned 모델 ID (Primary Key)")
    user_id: str = Field(..., description="사용자 ID (Foreign Key)")
    dataset_id: str = Field(..., description="원본 데이터셋 ID (Foreign Key)")
    preprocessed_dataset_id: str = Field(..., description="전처리된 데이터셋 ID (Foreign Key)")
    embedding_id: Optional[str] = Field(None, description="임베딩 ID (Foreign Key)")

    config: FineTuningConfig = Field(..., description="Fine-tuning 설정")

    # 학습 상태
    status: str = Field(default="pending", description="학습 상태 (pending/training/completed/failed)")
    current_epoch: int = Field(default=0, description="현재 에포크")
    total_epochs: int = Field(default=10, description="전체 에포크")
    progress: float = Field(default=0.0, description="진행률 (0.0-1.0)")

    # 학습 메트릭
    metrics_history: List[TrainingMetricsRecord] = Field(default_factory=list, description="메트릭 히스토리")
    best_val_loss: Optional[float] = Field(None, description="최고 검증 손실")
    best_epoch: Optional[int] = Field(None, description="최고 성능 에포크")

    # 모델 저장 경로
    model_storage_path: Optional[str] = Field(None, description="모델 저장 경로 (Firebase Storage)")
    checkpoint_paths: List[str] = Field(default_factory=list, description="체크포인트 경로 목록")

    # 성능 평가
    final_metrics: Optional[Dict[str, float]] = Field(None, description="최종 평가 지표")

    # 시간 정보
    training_started_at: Optional[datetime] = Field(None, description="학습 시작 시각")
    training_completed_at: Optional[datetime] = Field(None, description="학습 완료 시각")
    estimated_time_remaining: Optional[int] = Field(None, description="예상 남은 시간 (초)")

    # 에러 정보
    error_message: Optional[str] = Field(None, description="에러 메시지 (실패 시)")

    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="수정 시각")

    model_config = {"protected_namespaces": ()}


# --- Training Jobs Collection (Firestore 작업 관리) ---

class TrainingJob(BaseModel):
    """학습 작업 (Firestore 작업 상태 관리)"""
    job_id: str = Field(..., description="작업 ID (Primary Key)")
    # Pydantic v2: model_ protected namespace 회피
    finetuned_model_id: str = Field(..., description="Fine-tuned 모델 ID (Foreign Key)")
    user_id: str = Field(..., description="사용자 ID (Foreign Key)")
    job_type: str = Field(default="finetuning", description="작업 타입")

    # 작업 상태
    status: str = Field(default="pending", description="작업 상태")
    progress: float = Field(default=0.0, description="진행률")
    current_step: Optional[str] = Field(None, description="현재 단계")

    # 작업 결과
    result: Optional[Dict[str, Any]] = Field(None, description="작업 결과")
    error: Optional[str] = Field(None, description="에러 메시지")

    # 시간 정보
    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")
    started_at: Optional[datetime] = Field(None, description="시작 시각")
    completed_at: Optional[datetime] = Field(None, description="완료 시각")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="수정 시각")
    ttl: int = Field(default=7200, description="TTL (초, 기본 2시간)")


# --- Model Inference Results Collection ---

class InferenceResult(BaseModel):
    """모델 추론 결과"""
    inference_id: str = Field(..., description="추론 ID (Primary Key)")
    # Pydantic v2: model_ protected namespace 회피
    finetuned_model_id: str = Field(..., description="Fine-tuned 모델 ID (Foreign Key)")
    user_id: str = Field(..., description="사용자 ID (Foreign Key)")
    input_data_id: str = Field(..., description="입력 데이터 ID")

    task_type: str = Field(..., description="분석 과제 타입")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="추론 파라미터")

    # 추론 결과
    predictions: List[Any] = Field(default_factory=list, description="예측 결과")
    confidence_scores: Optional[List[float]] = Field(None, description="신뢰도 점수")

    # 평가 지표
    metrics: Optional[Dict[str, float]] = Field(None, description="평가 지표")

    # 시각화
    visualization_urls: List[str] = Field(default_factory=list, description="시각화 URL 목록")

    # 시간 정보
    inference_time: float = Field(..., description="추론 시간 (초)")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")

    status: str = Field(default="completed", description="상태")


# ===== Preprocessed Dataset Collection =====

class PreprocessedDataset(BaseModel):
    """전처리된 데이터셋 모델"""
    preprocessed_dataset_id: str = Field(..., description="전처리 데이터셋 ID (Primary Key)")
    dataset_id: str = Field(..., description="원본 데이터셋 ID (Foreign Key)")
    user_id: str = Field(..., description="사용자 ID (Foreign Key)")

    # 데이터셋 정보
    dataset_name: str = Field(..., description="데이터셋 이름")
    task_type: str = Field(..., description="분석 과제 타입")
    pipeline_id: Optional[str] = Field(None, description="사용된 파이프라인 ID")
    pipeline_name: Optional[str] = Field(None, description="파이프라인 이름")

    # Storage 정보
    storage_url: str = Field(..., description="Firebase Storage URL (gs://...)")
    file_size: Optional[int] = Field(None, description="파일 크기 (bytes)")

    # 통계 정보
    row_count: int = Field(..., description="행 개수")
    column_count: int = Field(..., description="열 개수")
    columns: List[str] = Field(default_factory=list, description="컬럼 목록")

    # 전처리 정보
    preprocessing_steps: List[Dict[str, Any]] = Field(default_factory=list, description="전처리 단계")
    processing_time: Optional[float] = Field(None, description="처리 시간 (초)")

    # 시간 정보
    created_at: datetime = Field(default_factory=datetime.utcnow, description="생성 시각")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="수정 시각")

    # 상태
    status: str = Field(default="completed", description="상태")
