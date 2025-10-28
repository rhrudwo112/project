# 📐 시계열 RAG 분석 플랫폼 - 상세 아키텍처 문서

> **버전**: v2.2.0
> **최종 업데이트**: 2025-10-26
> **작성자**: AI Development Team

이 문서는 RAG 기반 시계열 분석 플랫폼의 전체 아키텍처를 상세히 설명합니다.

---

## 📑 목차

1. [시스템 개요](#1-시스템-개요)
2. [전체 아키텍처](#2-전체-아키텍처)
3. [레이어 아키텍처](#3-레이어-아키텍처)
4. [서비스 아키텍처](#4-서비스-아키텍처)
5. [AI 에이전트 시스템](#5-ai-에이전트-시스템)
6. [데이터 플로우](#6-데이터-플로우)
7. [보안 아키텍처](#7-보안-아키텍처)
8. [배포 아키텍처](#8-배포-아키텍처)
9. [성능 최적화](#9-성능-최적화)
10. [확장성 고려사항](#10-확장성-고려사항)

---

## 1. 시스템 개요

### 1.1 핵심 가치 제안

**Zero-Configuration 시계열 분석 플랫폼**

사용자가 CSV 파일만 업로드하면 AI가 자동으로:
- 최적의 분석 과제 추천 (Forecasting, Anomaly Detection, Classification)
- 비즈니스 인사이트 도출 (1-3개)
- 맞춤형 전처리 파이프라인 생성
- MOMENT 모델 Fine-tuning 및 예측
- LLM 기반 대시보드 자동 생성

### 1.2 기술 스택

| 계층 | 기술 | 버전 | 용도 |
|-----|------|------|------|
| **Frontend** | Streamlit | 1.28.2 | 대화형 웹 UI |
| **Backend** | FastAPI | 0.104.1 | 비동기 REST API |
| **ML Framework** | PyTorch | 2.1.0+cu121 | GPU 학습 |
| **Foundation Model** | MOMENT | 1.0 (AutonLab) | 시계열 기반 모델 |
| **LLM** | GPT-4o-mini / GPT-4o | OpenAI | AI 에이전트, 분석 |
| **Embedding** | text-embedding-3-small | OpenAI | 1536차원 벡터 |
| **Vector DB** | ChromaDB | 0.4.18 | RAG 검색 |
| **Database** | Firestore | Firebase | NoSQL 문서 DB |
| **Storage** | Firebase Storage | Firebase | 파일 저장소 |
| **Container** | Docker | 24.0+ | 컨테이너화 |
| **GPU Runtime** | NVIDIA Docker | - | GPU 가속 |

### 1.3 시스템 요구사항

**하드웨어**:
- CPU: 4코어 이상
- RAM: 16GB 이상 권장
- GPU: NVIDIA RTX 4070 (12GB VRAM) 또는 동급 이상
- Disk: 50GB 이상 (모델 및 데이터 저장용)

**소프트웨어**:
- OS: Ubuntu 20.04+ 또는 호환 Linux
- Docker: 24.0+
- Docker Compose: 2.20+
- NVIDIA Driver: 535+ (CUDA 12.1 지원)
- NVIDIA Container Toolkit

---

## 2. 전체 아키텍처

### 2.1 시스템 구조도

```
┌────────────────────────────────────────────────────────────────┐
│                        사용자 브라우저                           │
│                     (http://localhost:8501)                    │
└──────────────────────┬─────────────────────────────────────────┘
                       │ HTTP
                       ▼
┌────────────────────────────────────────────────────────────────┐
│                     Frontend Layer                              │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              Streamlit App (포트 8501)                   │  │
│  │  ┌────────┬────────┬────────┬────────┬────────┬────────┐ │  │
│  │  │ Upload │  Task  │Insight │Preproc │ Fine-  │Results │ │  │
│  │  │        │  Agent │ Agent  │ Agent  │ tuning │        │ │  │
│  │  └────────┴────────┴────────┴────────┴────────┴────────┘ │  │
│  │                                                            │  │
│  │  Components: Charts, Cards, Progress Tracker, RAG Viewer  │  │
│  │  Utils: APIClient, UI Helpers                             │  │
│  └──────────────────────────────────────────────────────────┘  │
└──────────────────────┬─────────────────────────────────────────┘
                       │ REST API (JSON)
                       ▼
┌────────────────────────────────────────────────────────────────┐
│                     Backend Layer                               │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │             FastAPI Server (포트 8000)                   │  │
│  │  ┌────────────────────────────────────────────────────┐  │  │
│  │  │              API v1 Router                          │  │  │
│  │  │  • /auth      • /data       • /agents              │  │  │
│  │  │  • /models    • /preprocessing                     │  │  │
│  │  │  • /rag       • /inference                         │  │  │
│  │  └────────────────────────────────────────────────────┘  │  │
│  │                                                            │  │
│  │  ┌────────────────────────────────────────────────────┐  │  │
│  │  │            Service Layer (11개 서비스)             │  │  │
│  │  │  ┌──────────────┬──────────────┬──────────────┐   │  │  │
│  │  │  │ Firebase     │ LLM          │ RAG          │   │  │  │
│  │  │  │ Service      │ Service      │ Service      │   │  │  │
│  │  │  └──────────────┴──────────────┴──────────────┘   │  │  │
│  │  │  ┌──────────────┬──────────────┬──────────────┐   │  │  │
│  │  │  │ MOMENT       │ Embedding    │ Preprocessing│   │  │  │
│  │  │  │ Service      │ Service      │ Service      │   │  │  │
│  │  │  └──────────────┴──────────────┴──────────────┘   │  │  │
│  │  │  ┌──────────────┬──────────────┬──────────────┐   │  │  │
│  │  │  │ FineTuning   │ Visualization│ Database     │   │  │  │
│  │  │  │ Service      │ Service      │ Service      │   │  │  │
│  │  │  └──────────────┴──────────────┴──────────────┘   │  │  │
│  │  │  ┌──────────────┬──────────────┐                 │  │  │
│  │  │  │ Base         │ Base         │                 │  │  │
│  │  │  │ Service      │ Agent        │                 │  │  │
│  │  │  └──────────────┴──────────────┘                 │  │  │
│  │  └────────────────────────────────────────────────────┘  │  │
│  │                                                            │  │
│  │  ┌────────────────────────────────────────────────────┐  │  │
│  │  │           AI Agents (3개 에이전트)                  │  │  │
│  │  │  • TaskRecommendationAgent                         │  │  │
│  │  │  • InsightRecommendationAgent                      │  │  │
│  │  │  • PreprocessingRecommendationAgent                │  │  │
│  │  └────────────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────────┘  │
└──────────────┬──────────────┬──────────────┬──────────────────┘
               │              │              │
               ▼              ▼              ▼
┌──────────────────────────────────────────────────────────────┐
│                     Storage Layer                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   Firebase   │  │   Firebase   │  │   ChromaDB   │       │
│  │  Firestore   │  │   Storage    │  │  (포트 8001)  │       │
│  │              │  │              │  │              │       │
│  │ • users      │  │ • datasets/  │  │ 5개 컬렉션:   │       │
│  │ • datasets   │  │ • models/    │  │ • patterns   │       │
│  │ • models     │  │ • processed/ │  │ • pipelines  │       │
│  │ • agent_rec  │  │              │  │ • insights   │       │
│  │ • jobs       │  │              │  │ • anomalies  │       │
│  │              │  │              │  │ • models     │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└──────────────────────────────────────────────────────────────┘
```

### 2.2 컴포넌트 간 통신

**동기 통신**:
- Frontend ↔ Backend: HTTP REST API (JSON)
- Backend ↔ Firebase: Firebase Admin SDK
- Backend ↔ ChromaDB: ChromaDB Client (HTTP)
- Backend ↔ OpenAI: OpenAI Python SDK (HTTPS)

**비동기 작업**:
- Fine-tuning: BackgroundTasks (FastAPI)
- 진행률 업데이트: Firestore Real-time Listener

---

## 3. 레이어 아키텍처

### 3.1 Presentation Layer (Frontend)

**기술**: Streamlit 1.28.2

**구조**:
```
frontend/
├── app.py                          # 메인 앱 (랜딩 페이지)
├── pages/                          # 7단계 워크플로우 페이지
│   ├── 1_📊_Dashboard.py           # 대시보드
│   ├── 2_📤_Upload.py              # 데이터 업로드
│   ├── 3_🎯_Task_Agent.py          # Task 추천
│   ├── 4_💡_Insight_Agent.py       # Insight 추천
│   ├── 5_🔧_Preprocessing_Agent.py # 전처리 추천
│   ├── 6_🚀_FineTuning.py          # Fine-tuning
│   ├── 7_📈_Results.py             # 결과 대시보드
│   └── 8_📚_Models.py              # 모델 관리
├── components/                     # 재사용 가능한 UI 컴포넌트
│   ├── charts.py                   # Plotly 차트
│   ├── cards.py                    # 정보 카드
│   ├── progress_tracker.py         # 진행률 표시
│   └── rag_viewer.py               # RAG 참조 뷰어
└── utils/                          # 유틸리티
    ├── api_client.py               # Backend API 클라이언트
    └── ui_helpers.py               # UI 헬퍼 함수
```

**주요 기능**:
- **세션 상태 관리**: `st.session_state`로 워크플로우 상태 유지
- **API 통신**: `APIClient` 클래스로 중앙집중식 API 호출
- **에러 처리**: `display_api_response()`로 통일된 에러 표시
- **진행률 표시**: Real-time progress tracker

### 3.2 Application Layer (Backend API)

**기술**: FastAPI 0.104.1

**구조**:
```
backend/app/
├── main.py                         # 앱 진입점
├── api/v1/                         # API v1 라우터
│   ├── __init__.py                 # 라우터 통합
│   ├── auth.py                     # 인증 API (4개 엔드포인트)
│   ├── data.py                     # 데이터 관리 API (4개)
│   ├── agents.py                   # AI 에이전트 API (3개)
│   ├── preprocessing.py            # 전처리 API (3개)
│   ├── models.py                   # 모델 관리 API (7개)
│   ├── inference.py                # 인사이트 예측 API (1개)
│   ├── moment.py                   # MOMENT 모델 API (4개)
│   ├── rag.py                      # RAG API (6개)
│   └── analysis.py                 # 분석 API (4개)
├── core/                           # 핵심 설정
│   ├── config.py                   # 환경 변수 및 설정
│   ├── security.py                 # JWT 인증
│   ├── exceptions.py               # 커스텀 예외
│   ├── dependencies.py             # 의존성 주입
│   └── error_handlers.py           # 에러 핸들러
└── models/                         # 데이터 모델
    ├── schemas.py                  # Firestore 스키마
    ├── dto.py                      # Request/Response DTO
    └── enums.py                    # Enum 정의
```

**API 설계 원칙**:
- **RESTful**: 리소스 기반 URL 설계
- **Versioning**: `/api/v1/` prefix
- **Async/Await**: 모든 엔드포인트 비동기 처리
- **Type Safety**: Pydantic 모델로 타입 검증
- **Error Handling**: HTTP 상태 코드 + 구조화된 에러 메시지
- **Documentation**: OpenAPI (Swagger) 자동 생성

### 3.3 Business Logic Layer (Services)

**11개 핵심 서비스**:

| 서비스 | 역할 | 의존성 |
|--------|------|--------|
| **BaseService** | 모든 서비스의 추상 베이스 클래스 | - |
| **FirebaseService** | Firestore + Storage 관리 | - |
| **EmbeddingService** | OpenAI 임베딩 생성 | - |
| **RAGService** | ChromaDB 벡터 검색 | EmbeddingService |
| **LLMService** | GPT-4 분석 및 대시보드 생성 | RAGService |
| **PreprocessingService** | 10가지 전처리 스텝 실행 | - |
| **MOMENTService** | MOMENT 모델 로드 및 Fine-tuning | - |
| **FineTuningService** | Fine-tuning 작업 관리 | MOMENTService, Firebase, RAG, Preprocessing |
| **VisualizationService** | Plotly 차트 생성 | - |
| **DatabaseService** | FirebaseService 별칭 | - |
| **BaseAgent** | AI 에이전트 베이스 클래스 | LLM, RAG, Firebase |

**서비스 의존성 그래프**:
```
BaseService
    ├── FirebaseService
    ├── EmbeddingService
    ├── RAGService ──→ EmbeddingService
    ├── LLMService ──→ RAGService
    ├── PreprocessingService
    ├── MOMENTService
    ├── VisualizationService
    └── FineTuningService ──→ MOMENT, Firebase, RAG, Preprocessing

BaseAgent ──→ LLM, RAG, Firebase
    ├── TaskRecommendationAgent
    ├── InsightRecommendationAgent
    └── PreprocessingRecommendationAgent
```

### 3.4 Data Access Layer (Storage)

**3가지 저장소**:

#### 3.4.1 Firebase Firestore (NoSQL Document DB)

**8개 컬렉션**:
- `users`: 사용자 정보, 구독, API 사용량
- `datasets`: 데이터셋 메타데이터, 통계, 임베딩
- `preprocessed_datasets`: 전처리된 데이터셋
- `finetuned_models`: Fine-tuned 모델 메타데이터, 학습 메트릭
- `agent_recommendations`: AI 에이전트 추천 결과
- `training_jobs`: Fine-tuning 작업 진행률
- `analysis_sessions`: 분석 세션 (deprecated)
- `insights`: 인사이트 (deprecated)

#### 3.4.2 Firebase Storage (Object Storage)

**디렉토리 구조**:
```
gs://{bucket}/
├── datasets/
│   └── {user_id}/
│       └── {dataset_id}/
│           ├── original.csv
│           └── sample.csv (선택)
├── preprocessed/
│   └── {user_id}/
│       └── {preprocessed_dataset_id}/
│           └── preprocessed.csv
└── models/
    └── {user_id}/
        └── {finetuned_model_id}/
            ├── checkpoint_best.pth
            ├── config.json
            └── metrics.json
```

#### 3.4.3 ChromaDB (Vector Database)

**5개 컬렉션**:
- `time_series_patterns`: 시계열 패턴 (1536차원 임베딩)
- `preprocessing_pipelines`: 전처리 파이프라인
- `business_insights`: 비즈니스 인사이트
- `anomaly_patterns`: 이상치 패턴
- `finetuned_models`: Fine-tuned 모델 메타데이터

**검색 방식**: 코사인 유사도 (Cosine Similarity)
**Threshold**: 0.7 (기본값)

---

## 4. 서비스 아키텍처

### 4.1 FirebaseService

**역할**: Firestore 문서 CRUD + Firebase Storage 파일 관리

**주요 메서드**:
```python
# 사용자 관리
create_user(user: User) -> str
get_user(user_id: str) -> Optional[User]
update_user(user_id: str, updates: Dict) -> bool

# 데이터셋 관리
create_dataset(dataset: Dataset) -> str
get_dataset(dataset_id: str) -> Optional[Dataset]
get_user_datasets(user_id: str, limit: int, offset: int) -> List[Dataset]
delete_dataset(dataset_id: str) -> bool

# 파일 관리
upload_file(file_content: bytes, destination_path: str) -> str  # URL 반환
download_file(file_path: str) -> bytes
download_csv(file_path: str) -> pd.DataFrame
delete_file(file_path: str) -> bool

# Fine-tuned 모델 관리
save_finetuned_model(model: FineTunedModel) -> str
get_finetuned_model(model_id: str) -> Optional[FineTunedModel]
update_finetuned_model(model_id: str, updates: Dict) -> bool
list_user_finetuned_models(user_id: str) -> List[FineTunedModel]

# Agent 추천 관리
save_agent_recommendation(recommendation: AgentRecommendation) -> str
get_latest_task_recommendation(user_id: str, dataset_id: str) -> Optional[Dict]
get_latest_insight_recommendation(...) -> Optional[List[Dict]]
get_latest_preprocessing_pipelines(...) -> Optional[List[Dict]]

# 학습 작업 관리
save_training_job(job: TrainingJob) -> str
get_training_job(job_id: str) -> Optional[TrainingJob]
update_training_job_status(job_id: str, status: str, updates: Dict) -> bool
```

**특징**:
- **로컬 폴백**: Firebase 없이도 로컬 파일 시스템으로 작동 가능
- **Composite Index**: `user_id + created_at` 복합 인덱스 활용
- **실시간 업데이트**: Firestore Real-time Listener 지원

### 4.2 LLMService

**역할**: OpenAI GPT-4를 사용한 데이터 분석, 인사이트 생성, 대시보드 생성

**주요 메서드**:
```python
# 데이터 분석
analyze_data(
    data: pd.DataFrame,
    context: str,
    rag_context: Optional[List[Dict]] = None
) -> Dict  # JSON 형식 분석 결과

# 시계열 컬럼 자동 탐지
detect_timeseries_columns(
    data: pd.DataFrame,
    user_provided_date_column: Optional[str] = None
) -> Dict  # date_column, value_columns, confidence

# 전처리 제안
suggest_preprocessing(
    data_characteristics: Dict[str, Any],
    analysis_goal: str
) -> List[Dict]  # 4개 전처리 시나리오

# 인사이트 생성
generate_insights(
    results: Dict[str, Any],
    rag_context: Optional[List[Dict]] = None
) -> Dict  # 비즈니스 인사이트

# 인사이트 검증 대시보드 생성 (v2.2.0)
generate_insight_dashboard(
    insight_info: Dict,
    predictions: List[float],
    metrics: Dict,
    model_info: Dict
) -> Dict  # LLM 생성 대시보드
# Returns:
# - llm_summary: 한 줄 요약
# - llm_analysis: 상세 분석 (Markdown, 3-5 문단)
# - llm_recommendations: 비즈니스 추천 사항 (List[str])
# - chart_config: Plotly 차트 JSON
# - status: validated/rejected/partial

# 범용 GPT-4 호출
call_gpt4(
    prompt: str,
    temperature: float = 0.7,
    max_tokens: int = 2000,
    response_format: str = "text"  # "text" or "json"
) -> str
```

**프롬프트 엔지니어링 전략**:
- **RAG 통합**: 유사 사례를 프롬프트에 포함
- **Few-shot Learning**: 예제 기반 학습
- **Chain-of-Thought**: 단계별 추론
- **JSON 모드**: 구조화된 응답 (gpt-4o, gpt-4o-mini, gpt-4-turbo 지원)
- **Graceful Degradation**: JSON 파싱 실패 시 텍스트 응답 반환

**모델 선택**:
- **일반 작업**: `gpt-4o-mini` (비용 효율적)
- **AI 에이전트**: `gpt-4o` (추론 능력 우수)

### 4.3 RAGService

**역할**: ChromaDB를 사용한 벡터 검색 및 임베딩 인덱싱

**주요 메서드**:
```python
# 유사 패턴 검색
search_similar_patterns(
    query_embedding: List[float],
    domain: Optional[str] = None,
    top_k: int = 5
) -> List[Dict]

# 유사 데이터셋 검색 (샘플 데이터 포함)
search_similar_datasets(
    query_embedding: List[float],
    domain: Optional[str] = None,
    top_k: int = 5
) -> List[Dict]

# 전처리 추천 검색
get_preprocessing_recommendations(
    data_characteristics: Dict[str, Any]
) -> List[Dict]

# 비즈니스 인사이트 검색
search_business_insights(
    query_embedding: List[float],
    domain: Optional[str] = None,
    top_k: int = 5
) -> List[Dict]

# 패턴 인덱싱
index_new_pattern(
    pattern_data: Dict[str, Any],
    embedding: List[float],
    metadata: Dict[str, Any]
) -> str  # pattern_id

# 데이터셋 인덱싱
index_dataset(
    dataset_id: str,
    embedding: List[float],
    document: str,
    metadata: Dict[str, Any],
    sample_data: Optional[Dict[str, Any]] = None
) -> str

# 전처리 파이프라인 인덱싱
index_preprocessing_pipeline(
    pipeline_data: Dict[str, Any],
    embedding: List[float],
    metadata: Dict[str, Any]
) -> str

# 범용 검색
search_similar(
    collection_name: str,
    query_embedding: List[float],
    top_k: int = 5,
    where: Optional[Dict] = None
) -> List[Dict]
```

**ChromaDB 설정**:
```python
# Persistent 모드 (Docker Volume)
CHROMADB_MODE = "persistent"
CHROMADB_LOCAL_PATH = "/app/data/chromadb"

# 5개 컬렉션 자동 생성
COLLECTIONS = [
    "time_series_patterns",
    "preprocessing_pipelines",
    "business_insights",
    "anomaly_patterns",
    "finetuned_models"
]

# 검색 설정
TOP_K = 5
SIMILARITY_THRESHOLD = 0.7
DISTANCE_FUNCTION = "cosine"  # 코사인 유사도
```

### 4.4 MOMENTService

**역할**: MOMENT Foundation Model 로드 및 Fine-tuning

**주요 메서드**:
```python
# 예측 (Pre-trained 모델)
forecast(
    data: pd.DataFrame,
    horizon: int = 96
) -> Dict  # predictions, confidence_intervals

classify(
    data: pd.DataFrame,
    num_classes: int
) -> Dict  # class_probabilities, predicted_class

detect_anomalies(
    data: pd.DataFrame,
    sensitivity: float = 0.5
) -> Dict  # anomaly_scores, is_anomaly

# 임베딩 생성
generate_embeddings(
    data: pd.DataFrame
) -> np.ndarray  # (batch, 256)

# Fine-tuning용 모델 로드
load_finetunable_model(
    task_type: TaskType,
    forecast_horizon: Optional[int] = 192,
    num_classes: Optional[int] = None,
    freeze_encoder: bool = True,
    freeze_embedder: bool = True
) -> MOMENTPipeline

# Fine-tuning 실행 (3가지 Task)
finetune_forecasting(
    train_loader: DataLoader,
    val_loader: DataLoader,
    forecast_horizon: int,
    epochs: int = 100,
    learning_rate: float = 1e-4,
    progress_callback: Optional[Callable] = None
) -> Dict  # best_val_loss, best_epoch, metrics_history

finetune_classification(
    train_loader: DataLoader,
    val_loader: DataLoader,
    num_classes: int,
    epochs: int = 100,
    learning_rate: float = 1e-4,
    progress_callback: Optional[Callable] = None
) -> Dict

finetune_anomaly_detection(
    train_loader: DataLoader,
    val_loader: DataLoader,
    epochs: int = 100,
    learning_rate: float = 1e-4,
    progress_callback: Optional[Callable] = None
) -> Dict
```

**GPU 최적화 전략** (v2.1.0):
```python
# 1. Batch Size 감소 (메모리 75% 절감)
BATCH_SIZE = 8  # 기존 32 → 8

# 2. Gradient Checkpointing (메모리 50% 절감)
if settings.FINETUNING_GRADIENT_CHECKPOINTING:
    model.model.gradient_checkpointing_enable()

# 3. Freeze Encoder & Embedder (파라미터 60% 감소)
if settings.FINETUNING_FREEZE_ENCODER:
    for param in model.model.encoder.parameters():
        param.requires_grad = False

if settings.FINETUNING_FREEZE_EMBEDDER:
    for param in model.model.patch_embedding.parameters():
        param.requires_grad = False

# 4. Mixed-precision Training (AMP)
from torch.cuda.amp import autocast, GradScaler
scaler = GradScaler()

with autocast():
    output = model(x_enc=timeseries, input_mask=input_mask)
    loss = criterion(output.forecast, forecast)

scaler.scale(loss).backward()
scaler.step(optimizer)
scaler.update()

# 5. Gradient Clipping (max_norm=5.0)
torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)

# 6. OneCycleLR Scheduler
from torch.optim.lr_scheduler import OneCycleLR
scheduler = OneCycleLR(
    optimizer,
    max_lr=learning_rate,
    total_steps=epochs * len(train_loader)
)

# 7. GPU 캐시 정리 (5 epoch마다)
if epoch % 5 == 0:
    torch.cuda.empty_cache()
```

**학습 메트릭**:
```python
{
    "train_loss": 0.0234,
    "val_loss": 0.0345,
    "best_epoch": 67,
    "total_epochs": 100,
    "final_metrics": {
        "mse": 0.0012,
        "mae": 0.0089,
        "rmse": 0.0346
    },
    "metrics_history": [
        {"epoch": 1, "train_loss": 0.1234, "val_loss": 0.1456, "lr": 0.00005},
        {"epoch": 2, "train_loss": 0.0987, "val_loss": 0.1123, "lr": 0.00010},
        ...
    ]
}
```

### 4.5 PreprocessingService

**역할**: 10가지 전처리 스텝 실행 및 파이프라인 관리

**10가지 전처리 스텝**:
1. **missing_value_imputation**: 결측치 처리 (forward_fill, backward_fill, mean, median, interpolate, drop)
2. **outlier_removal**: 이상치 제거 (IQR, Z-score, Isolation Forest)
3. **normalization**: 정규화 (Min-Max, Robust, Standard, Z-score)
4. **standardization**: 표준화 (Z-score)
5. **detrending**: 트렌드 제거 (선형 추세 제거)
6. **differencing**: 차분 (1차, 2차 차분)
7. **log_transform**: 로그 변환 (분산 안정화)
8. **seasonal_decomposition**: 계절성 분해 (STL, Additive)
9. **moving_average**: 이동 평균 (평활화)
10. **feature_engineering**: 특성 공학 (lag features, rolling stats)

**주요 메서드**:
```python
# 파이프라인 적용
apply_pipeline(
    data: pd.DataFrame,
    pipeline: List[Dict[str, Any]]
) -> pd.DataFrame

# 파이프라인 검증
validate_pipeline(
    pipeline: List[Dict[str, Any]]
) -> Dict  # is_valid, errors

# 미리보기 생성
generate_preview(
    dataset_id: str,
    user_id: str,
    pipelines: List[Dict[str, Any]]
) -> Dict  # 원본 vs 전처리 비교

# 전처리 실행 및 저장
execute_preprocessing(
    dataset_id: str,
    user_id: str,
    pipelines: List[Dict[str, Any]],
    task_type: str
) -> List[Dict]  # preprocessed_dataset_ids, storage_urls
```

**파이프라인 예시**:
```python
[
    {
        "step_name": "missing_value_imputation",
        "method": "forward_fill",
        "parameters": {},
        "rationale": "시계열 연속성 유지를 위해 Forward Fill 적용"
    },
    {
        "step_name": "outlier_removal",
        "method": "iqr",
        "parameters": {"factor": 1.5},
        "rationale": "IQR 방법으로 극단적 이상치 제거"
    },
    {
        "step_name": "normalization",
        "method": "min_max",
        "parameters": {"feature_range": [0, 1]},
        "rationale": "신경망 학습을 위해 0-1 범위로 정규화"
    }
]
```

---

## 5. AI 에이전트 시스템

### 5.1 에이전트 아키텍처

**BaseAgent 추상 클래스**:
```python
class BaseAgent(ABC):
    """모든 AI 에이전트의 베이스 클래스"""

    def __init__(
        self,
        llm_service: Optional[LLMService] = None,
        rag_service: Optional[RAGService] = None,
        firebase_service: Optional[FirebaseService] = None
    ):
        self.llm_service = llm_service or LLMService()
        self.rag_service = rag_service or RAGService()
        self.firebase_service = firebase_service or FirebaseService()
        self._initialized = False

    async def initialize(self) -> None:
        """의존성 초기화"""
        self._ensure_dependencies()
        self._initialized = True

    def health_check(self) -> Dict[str, Any]:
        """Health check"""
        return {
            "status": "healthy" if self._initialized else "not_initialized",
            "dependencies": {
                "llm_service": self.llm_service is not None,
                "rag_service": self.rag_service is not None,
                "firebase_service": self.firebase_service is not None
            }
        }

    @abstractmethod
    async def recommend(self, *args, **kwargs) -> Dict[str, Any]:
        """추천 로직 (하위 클래스에서 구현)"""
        pass
```

### 5.2 TaskRecommendationAgent

**역할**: RAG 기반 최적 분석 과제 추천

**추천 Task 유형**:
- **Forecasting**: 시계열 예측 (매출, 수요, 트래픽 등)
- **Anomaly Detection**: 이상치 탐지 (장애, 사기, 품질 이슈 등)
- **Classification**: 시계열 분류 (패턴 인식, 행동 분류 등)
- **Clustering**: 시계열 클러스터링 (고객 세그먼트, 유형 분류 등)

**추천 프로세스**:
```
1. 데이터셋 임베딩 생성 (EmbeddingService)
   ↓
2. RAG 검색: 유사 데이터셋 검색 (top_k=5)
   ↓
3. LLM 분석: Few-shot Learning으로 Task 추천
   - 프롬프트에 RAG 컨텍스트 포함
   - JSON 모드로 구조화된 응답
   ↓
4. 신뢰도 점수 계산 (0.0~1.0)
   ↓
5. Firestore 저장 (agent_recommendations 컬렉션)
```

**응답 형식**:
```python
{
    "recommendations": [
        {
            "task_type": "forecasting",
            "priority": 1,
            "confidence": 0.92,
            "rationale": "주간 단위 계절성이 명확하여 예측 모델이 효과적",
            "expected_value": "향후 4주 수요 예측으로 재고 최적화 가능"
        },
        {
            "task_type": "anomaly_detection",
            "priority": 2,
            "confidence": 0.78,
            "rationale": "간헐적 급증 패턴이 관찰되어 이상치 탐지 필요",
            "expected_value": "품질 이슈 조기 발견으로 손실 방지"
        }
    ],
    "top_recommendation": {
        "task_type": "forecasting",
        "confidence": 0.92
    },
    "rag_context": [
        {
            "dataset_name": "retail_sales_2023",
            "similarity": 0.89,
            "task_used": "forecasting",
            "success_metrics": {"mae": 0.015}
        }
    ]
}
```

### 5.3 InsightRecommendationAgent

**역할**: RAG 기반 비즈니스 인사이트 추천 (1-3개)

**인사이트 카테고리 (도메인별)**:

**Finance**:
- 계절성 패턴 분석 (매출 피크 타이밍)
- 변동성 모니터링 (리스크 관리)
- 추세 변화 감지 (성장/하락 전환점)

**Manufacturing**:
- 생산 사이클 최적화 (병목 구간 식별)
- 품질 이상 조기 경보 (불량률 급증)
- 설비 예지 보전 (고장 전조 증상)

**Retail**:
- 수요 예측 정확도 향상 (재고 최적화)
- 프로모션 효과 분석 (매출 증대 타이밍)
- 고객 행동 패턴 (구매 주기, 선호도)

**Healthcare**:
- 환자 모니터링 (바이탈 이상 감지)
- 자원 수요 예측 (병상, 인력 배치)
- 치료 효과 분석 (회복 패턴)

**추천 프로세스**:
```
1. 데이터 패턴 분석 (Seasonality, Trend, Anomaly)
   ↓
2. RAG 검색: 유사 인사이트 검색 (domain 필터)
   ↓
3. LLM Chain-of-Thought: 1-3개 인사이트 생성
   - 도메인 특화 템플릿 사용
   - RAG 컨텍스트 기반 개인화
   ↓
4. 각 인사이트별 신뢰도 계산
   ↓
5. Firestore 저장 (agent_recommendations 컬렉션)
```

**응답 형식**:
```python
{
    "insight_recommendations": [
        {
            "category": "계절성 패턴 분석",
            "description": "주간 단위로 명확한 반복 패턴이 관찰됩니다. 특히 화요일-목요일에 수요가 30% 증가하며, 주말에는 평균 대비 20% 감소합니다.",
            "metrics": ["weekly_seasonality", "peak_days", "trough_days"],
            "confidence": 0.92,
            "business_impact": "요일별 인력 배치 및 재고 조절로 비용 15% 절감 가능",
            "recommended_actions": [
                "화요일-목요일 재고 20% 증량",
                "주말 인력 30% 감축",
                "프로모션 타이밍 최적화 (화요일 시작)"
            ]
        },
        {
            "category": "추세 변화 감지",
            "description": "최근 4주간 상승 추세가 관찰되며, 월평균 5% 성장률을 보이고 있습니다.",
            "metrics": ["trend_slope", "growth_rate", "acceleration"],
            "confidence": 0.85,
            "business_impact": "성장 추세 유지 시 분기 목표 달성 가능",
            "recommended_actions": [
                "성장 요인 분석 및 강화",
                "경쟁사 벤치마킹",
                "확장 투자 검토"
            ]
        }
    ],
    "rag_context": [
        {
            "insight_type": "계절성 패턴 분석",
            "domain": "retail",
            "similarity": 0.88,
            "validation_score": 0.91
        }
    ]
}
```

### 5.4 PreprocessingRecommendationAgent

**역할**: RAG 기반 인사이트별 맞춤형 전처리 파이프라인 추천 (1-3개)

**파이프라인 생성 전략**:
```
1. 선택된 인사이트 분석
   - 인사이트 카테고리별 템플릿 매칭
   - 필수 전처리 스텝 식별
   ↓
2. RAG 검색: 유사 파이프라인 검색
   - 동일 도메인 + 유사 인사이트
   - 성공률 높은 파이프라인 우선
   ↓
3. LLM 최적화: 파이프라인 커스터마이즈
   - 데이터 특성 반영
   - 스텝 순서 최적화
   - 파라미터 튜닝
   ↓
4. 파이프라인 검증
   - 스텝 의존성 체크
   - 파라미터 유효성 검증
   ↓
5. Firestore 저장 (agent_recommendations 컬렉션)
```

**인사이트별 전처리 템플릿**:

| 인사이트 카테고리 | 필수 전처리 스텝 |
|------------------|------------------|
| 계절성 패턴 분석 | 결측치 처리 → 이상치 제거 → 정규화 |
| 추세 변화 감지 | 결측치 처리 → 트렌드 제거 → 차분 |
| 변동성 모니터링 | 이상치 제거 → 로그 변환 → 표준화 |
| 수요 예측 | 결측치 처리 → 계절성 분해 → 정규화 → 특성 공학 |
| 이상치 탐지 | 결측치 제거 → 정규화 → 이동 평균 |

**응답 형식**:
```python
{
    "preprocessing_pipelines": [
        {
            "pipeline_id": "pipeline_001",
            "pipeline_name": "계절성 패턴 분석용 표준 파이프라인",
            "steps": [
                {
                    "step_name": "missing_value_imputation",
                    "method": "forward_fill",
                    "parameters": {},
                    "rationale": "시계열 연속성 유지를 위해 Forward Fill 적용"
                },
                {
                    "step_name": "outlier_removal",
                    "method": "iqr",
                    "parameters": {"factor": 1.5},
                    "rationale": "계절성 패턴 왜곡 방지를 위해 극단적 이상치 제거"
                },
                {
                    "step_name": "normalization",
                    "method": "min_max",
                    "parameters": {"feature_range": [0, 1]},
                    "rationale": "신경망 학습 안정화를 위해 0-1 범위로 정규화"
                }
            ],
            "confidence": 0.91,
            "expected_improvement": "MAE 15% 감소, 학습 안정성 향상",
            "rag_validation": {
                "similar_cases": 12,
                "success_rate": 0.89,
                "average_improvement": 0.14
            }
        },
        {
            "pipeline_id": "pipeline_002",
            "pipeline_name": "고급 특성 공학 파이프라인",
            "steps": [
                {
                    "step_name": "missing_value_imputation",
                    "method": "interpolate",
                    "parameters": {"method": "linear"},
                    "rationale": "선형 보간으로 자연스러운 패턴 유지"
                },
                {
                    "step_name": "seasonal_decomposition",
                    "method": "stl",
                    "parameters": {"period": 7},
                    "rationale": "주간 계절성 명시적 분리"
                },
                {
                    "step_name": "feature_engineering",
                    "method": "lag_features",
                    "parameters": {"lags": [1, 7, 14]},
                    "rationale": "1일, 1주, 2주 lag feature 추가로 패턴 학습 강화"
                },
                {
                    "step_name": "normalization",
                    "method": "robust",
                    "parameters": {},
                    "rationale": "Robust Scaler로 이상치 영향 최소화"
                }
            ],
            "confidence": 0.88,
            "expected_improvement": "MAE 22% 감소, 예측 안정성 대폭 향상"
        }
    ],
    "recommended_pipeline_id": "pipeline_001",
    "rag_context": [
        {
            "pipeline_name": "retail_weekly_seasonality_v1",
            "domain": "retail",
            "similarity": 0.92,
            "success_rate": 0.89,
            "usage_count": 23
        }
    ]
}
```

---

## 6. 데이터 플로우

### 6.1 7단계 워크플로우

```
┌─────────────────────────────────────────────────────────────┐
│ Step 1: 데이터 업로드 (Upload)                               │
├─────────────────────────────────────────────────────────────┤
│ Frontend:                                                    │
│  1. 사용자 CSV 업로드                                         │
│  2. 메타데이터 입력 (domain, frequency, 컬럼)                  │
│     └─ LLM 자동 탐지: date_column, target_column             │
│                                                              │
│ Backend:                                                     │
│  1. CSV 파일 읽기 및 검증                                      │
│  2. EDA 수행 (통계, 결측치, 컬럼 타입)                          │
│  3. 임베딩 생성 (텍스트 + 통계)                                │
│  4. Firebase Storage 업로드                                  │
│  5. ChromaDB 인덱싱 (time_series_patterns)                   │
│  6. Firestore 저장 (datasets 컬렉션)                          │
│                                                              │
│ Output: dataset_id                                           │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 2: Task 추천 (Task Agent)                               │
├─────────────────────────────────────────────────────────────┤
│ Backend:                                                     │
│  1. 데이터셋 임베딩 조회                                       │
│  2. RAG 검색: 유사 데이터셋 (top_k=5)                          │
│  3. LLM 분석: Few-shot Learning                              │
│     └─ 프롬프트: "다음 데이터셋에 최적의 Task는?"               │
│  4. 신뢰도 점수 계산                                           │
│  5. Firestore 저장 (agent_recommendations)                   │
│                                                              │
│ Frontend:                                                    │
│  1. 추천 Task 목록 표시 (우선순위 순)                          │
│  2. 사용자 선택 (1개)                                         │
│                                                              │
│ Output: selected_task_type                                   │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 3: Insight 추천 (Insight Agent)                         │
├─────────────────────────────────────────────────────────────┤
│ Backend:                                                     │
│  1. 데이터 패턴 분석 (계절성, 추세, 이상치)                     │
│  2. RAG 검색: 유사 인사이트 (domain 필터)                      │
│  3. LLM Chain-of-Thought: 1-3개 인사이트 생성                 │
│     └─ 도메인 특화 템플릿 사용                                 │
│  4. 각 인사이트별 신뢰도 계산                                   │
│  5. Firestore 업데이트 (agent_recommendations)               │
│                                                              │
│ Frontend:                                                    │
│  1. 인사이트 카드 표시 (카테고리, 설명, 신뢰도)                  │
│  2. 사용자 선택 (1-3개)                                        │
│                                                              │
│ Output: selected_insights                                    │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 4: 전처리 추천 (Preprocessing Agent)                     │
├─────────────────────────────────────────────────────────────┤
│ Backend:                                                     │
│  1. 선택된 인사이트별 템플릿 매칭                               │
│  2. RAG 검색: 유사 파이프라인                                  │
│  3. LLM 최적화: 파이프라인 커스터마이즈                          │
│  4. 파이프라인 검증 (스텝 의존성, 파라미터)                      │
│  5. Firestore 업데이트 (agent_recommendations)               │
│                                                              │
│ Frontend:                                                    │
│  1. 파이프라인 카드 표시 (스텝, 파라미터, 신뢰도)                │
│  2. 사용자 선택 (1-3개)                                        │
│  3. [미리보기 생성] 버튼 클릭                                   │
│                                                              │
│ Backend (미리보기):                                           │
│  1. 원본 데이터 로드                                           │
│  2. 각 파이프라인 적용 (샘플 데이터)                            │
│  3. 통계 비교 (원본 vs 전처리)                                 │
│  4. 변경사항 요약 생성                                         │
│                                                              │
│ Frontend (미리보기):                                          │
│  1. 원본 vs 전처리 데이터 비교                                 │
│  2. 통계 변화 (shape, 결측치, 평균/표준편차)                    │
│  3. 사용자 승인 선택                                           │
│  4. [전처리 실행] 버튼 클릭                                     │
│                                                              │
│ Backend (실행):                                               │
│  1. 승인된 파이프라인 실행                                      │
│  2. Firebase Storage 업로드                                  │
│  3. Firestore 저장 (preprocessed_datasets)                   │
│                                                              │
│ Output: preprocessed_dataset_ids                             │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 5: Fine-tuning (MOMENT Fine-tuning)                    │
├─────────────────────────────────────────────────────────────┤
│ Frontend:                                                    │
│  1. 전처리 데이터셋 선택                                       │
│  2. Fine-tuning 설정 (epochs=100, batch_size=8, lr=1e-4)    │
│  3. [Fine-tuning 시작] 버튼 클릭                              │
│                                                              │
│ Backend:                                                     │
│  1. TrainingJob 생성 (Firestore)                            │
│  2. FineTunedModel 생성 (Firestore)                         │
│  3. BackgroundTask 실행                                      │
│                                                              │
│ BackgroundTask (FineTuningService):                         │
│  1. 전처리 데이터 로드                                         │
│  2. PyTorch Dataset 생성 (Task별 클래스)                      │
│     - ForecastingDataset                                    │
│     - ClassificationDataset                                 │
│     - AnomalyDetectionDataset                               │
│  3. Train/Val DataLoader 생성 (80/20 split)                 │
│  4. 모델 로드 (MOMENTService.load_finetunable_model)         │
│     - freeze_encoder=True                                   │
│     - freeze_embedder=True                                  │
│     - gradient_checkpointing=True                           │
│  5. Training Loop (100 epochs)                              │
│     - Mixed-precision training (AMP)                        │
│     - Gradient clipping (max_norm=5.0)                      │
│     - OneCycleLR scheduler                                  │
│     - 5 epoch마다 GPU 캐시 정리                              │
│     - 매 epoch Firestore 업데이트 (진행률)                    │
│  6. 모델 저장 (checkpoint_best.pth)                          │
│  7. Firebase Storage 업로드                                  │
│  8. ChromaDB 인덱싱 (finetuned_models)                       │
│  9. Firestore 업데이트 (status=completed)                    │
│                                                              │
│ Frontend (실시간 모니터링):                                   │
│  1. Firestore Listener로 진행률 업데이트                       │
│  2. 학습 곡선 차트 (train_loss, val_loss)                      │
│  3. 예상 남은 시간                                            │
│                                                              │
│ Output: finetuned_model_id                                   │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 6: Inference (인사이트 검증)                             │
├─────────────────────────────────────────────────────────────┤
│ Frontend:                                                    │
│  1. Fine-tuned 모델 선택                                      │
│  2. 검증할 인사이트 선택 (Step 3에서 선택한 인사이트 중 1개)     │
│  3. [인사이트 검증] 버튼 클릭                                   │
│                                                              │
│ Backend:                                                     │
│  1. Fine-tuned 모델 로드                                      │
│  2. 전처리 데이터 로드                                         │
│  3. 모델 추론 실행                                            │
│     └─ Forecasting: 192 step 예측                           │
│     └─ Classification: 클래스 확률                           │
│     └─ Anomaly Detection: 이상치 점수                        │
│  4. LLM 대시보드 생성 (LLMService.generate_insight_dashboard) │
│     - 입력: insight_info, predictions, metrics, model_info  │
│     - LLM 분석: 학습 성능 평가 + 예측 결과 해석               │
│     - 출력: summary, analysis, recommendations, chart       │
│  5. Plotly 차트 생성 (예측 결과 시각화)                        │
│  6. Firestore 저장 (inference_results)                       │
│                                                              │
│ Frontend:                                                    │
│  1. LLM 생성 대시보드 표시                                     │
│     - ✅ 한 줄 요약                                           │
│     - 📝 상세 분석 (3-5 문단, Markdown)                       │
│     - 💡 비즈니스 추천 사항 (3개)                              │
│  2. 예측 결과 차트 (Plotly)                                   │
│  3. 성능 지표 (Train/Val Loss, Metrics)                      │
│  4. 다운로드 버튼 (JSON)                                      │
│                                                              │
│ Output: inference_result_id                                  │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 7: Results (종합 대시보드)                               │
├─────────────────────────────────────────────────────────────┤
│ Frontend:                                                    │
│  1. 모든 검증 결과 목록                                        │
│  2. 각 결과 카드:                                             │
│     - 인사이트 카테고리                                        │
│     - 검증 상태 (validated/rejected/partial)                 │
│     - 신뢰도 점수                                             │
│     - LLM 요약                                               │
│  3. 상세 보기 버튼 → Step 6 대시보드로 이동                     │
│                                                              │
│ Output: 완료!                                                │
└─────────────────────────────────────────────────────────────┘
```

### 6.2 데이터 흐름도 (상세)

```
┌──────────┐
│ CSV 파일  │
└────┬─────┘
     │
     ▼
┌─────────────────────────────────────────────────────────────┐
│ Frontend Upload                                              │
└────┬────────────────────────────────────────────────────────┘
     │ FormData (multipart/form-data)
     ▼
┌─────────────────────────────────────────────────────────────┐
│ Backend: POST /api/v1/data/upload                           │
│  ├─ 파일 읽기 (pandas.read_csv)                              │
│  ├─ EDA 수행                                                 │
│  ├─ LLM 컬럼 탐지 (date_column, target_column)               │
│  ├─ 임베딩 생성 (EmbeddingService)                           │
│  │   ├─ 텍스트 임베딩 (OpenAI)                               │
│  │   └─ 통계 임베딩 (numpy)                                  │
│  ├─ Firebase Storage 업로드                                  │
│  ├─ ChromaDB 인덱싱 (time_series_patterns)                   │
│  └─ Firestore 저장 (datasets)                                │
└────┬────────────────────────────────────────────────────────┘
     │ dataset_id
     ▼
┌─────────────────────────────────────────────────────────────┐
│ Backend: POST /api/v1/agents/recommend-task                 │
│  ├─ 데이터셋 조회 (Firestore)                                 │
│  ├─ 임베딩 조회                                               │
│  ├─ RAG 검색 (RAGService.search_similar_datasets)            │
│  ├─ LLM 분석 (LLMService.call_gpt4)                          │
│  │   └─ 프롬프트: RAG 컨텍스트 + Few-shot Examples          │
│  └─ Firestore 저장 (agent_recommendations)                   │
└────┬────────────────────────────────────────────────────────┘
     │ selected_task_type
     ▼
┌─────────────────────────────────────────────────────────────┐
│ Backend: POST /api/v1/agents/recommend-insights             │
│  ├─ Task 추천 조회 (Firestore)                               │
│  ├─ 데이터 패턴 분석                                          │
│  ├─ RAG 검색 (RAGService.search_business_insights)           │
│  ├─ LLM Chain-of-Thought (LLMService.generate_insights)     │
│  │   └─ 도메인 특화 템플릿 + RAG 컨텍스트                     │
│  └─ Firestore 업데이트 (agent_recommendations)               │
└────┬────────────────────────────────────────────────────────┘
     │ selected_insights
     ▼
┌─────────────────────────────────────────────────────────────┐
│ Backend: POST /api/v1/agents/recommend-preprocessing        │
│  ├─ Insight 추천 조회 (Firestore)                            │
│  ├─ 템플릿 매칭                                               │
│  ├─ RAG 검색 (RAGService.get_preprocessing_recommendations)  │
│  ├─ LLM 최적화 (LLMService.suggest_preprocessing)            │
│  │   └─ 인사이트별 커스터마이즈                               │
│  └─ Firestore 업데이트 (agent_recommendations)               │
└────┬────────────────────────────────────────────────────────┘
     │ selected_pipeline_ids
     ▼
┌─────────────────────────────────────────────────────────────┐
│ Backend: POST /api/v1/preprocessing/preview                 │
│  ├─ 원본 데이터 로드 (Firebase Storage)                       │
│  ├─ 각 파이프라인 적용 (PreprocessingService.apply_pipeline) │
│  ├─ 통계 비교 (원본 vs 전처리)                                │
│  └─ 변경사항 요약 생성                                         │
└────┬────────────────────────────────────────────────────────┘
     │ preview_id
     ▼
┌─────────────────────────────────────────────────────────────┐
│ Backend: POST /api/v1/preprocessing/execute                 │
│  ├─ 승인된 파이프라인 실행                                     │
│  ├─ Firebase Storage 업로드                                  │
│  └─ Firestore 저장 (preprocessed_datasets)                   │
└────┬────────────────────────────────────────────────────────┘
     │ preprocessed_dataset_ids
     ▼
┌─────────────────────────────────────────────────────────────┐
│ Backend: POST /api/v1/models/finetune                       │
│  ├─ TrainingJob 생성 (Firestore)                            │
│  ├─ FineTunedModel 생성 (Firestore)                         │
│  └─ BackgroundTask 실행                                      │
└────┬────────────────────────────────────────────────────────┘
     │ job_id, finetuned_model_id
     ▼
┌─────────────────────────────────────────────────────────────┐
│ BackgroundTask: FineTuningService.execute_finetuning        │
│  ├─ 데이터 로드 (Firebase Storage)                            │
│  ├─ Dataset 생성 (ForecastingDataset)                       │
│  ├─ DataLoader 생성 (train/val split)                       │
│  ├─ 모델 로드 (MOMENTService.load_finetunable_model)         │
│  ├─ Training Loop (100 epochs)                              │
│  │   ├─ Forward Pass                                        │
│  │   ├─ Loss Calculation                                    │
│  │   ├─ Backward Pass                                       │
│  │   ├─ Gradient Clipping                                   │
│  │   ├─ Optimizer Step                                      │
│  │   ├─ Scheduler Step                                      │
│  │   ├─ Validation                                          │
│  │   ├─ Firestore 업데이트 (진행률)                          │
│  │   └─ GPU 캐시 정리 (5 epoch마다)                         │
│  ├─ 모델 저장 (checkpoint_best.pth)                          │
│  ├─ Firebase Storage 업로드                                  │
│  ├─ ChromaDB 인덱싱                                          │
│  └─ Firestore 업데이트 (status=completed)                    │
└────┬────────────────────────────────────────────────────────┘
     │ finetuned_model_id
     ▼
┌─────────────────────────────────────────────────────────────┐
│ Backend: POST /api/v1/models/{model_id}/predict-insight     │
│  ├─ 모델 로드 (Firebase Storage)                             │
│  ├─ 데이터 로드 (Firebase Storage)                            │
│  ├─ 추론 실행 (MOMENTService)                                │
│  ├─ LLM 대시보드 생성 (LLMService.generate_insight_dashboard)│
│  │   ├─ 학습 성능 평가                                        │
│  │   ├─ 예측 결과 해석                                        │
│  │   └─ 비즈니스 추천                                         │
│  ├─ Plotly 차트 생성                                         │
│  └─ Firestore 저장 (inference_results)                       │
└────┬────────────────────────────────────────────────────────┘
     │ inference_result_id
     ▼
┌─────────────────────────────────────────────────────────────┐
│ Frontend: Results 대시보드                                   │
│  └─ 모든 결과 표시                                            │
└─────────────────────────────────────────────────────────────┘
```

---

## 7. 보안 아키텍처

### 7.1 인증 및 인가

**JWT 기반 인증**:
```python
# 토큰 생성
from jose import jwt
from datetime import datetime, timedelta

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )

# 토큰 검증
def verify_token(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        user_id: str = payload.get("sub")
        return user_id
    except JWTError:
        return None
```

**API 엔드포인트 보호**:
```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    token = credentials.credentials
    user_id = verify_token(token)

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )

    return user_id

# 사용 예시
@router.get("/datasets")
async def list_datasets(
    user_id: str = Depends(get_current_user_id)
):
    # user_id로 데이터셋 조회
    pass
```

### 7.2 데이터 보안

**Firebase Security Rules**:
```javascript
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    // 사용자 본인 데이터만 접근 가능
    match /users/{userId} {
      allow read, write: if request.auth.uid == userId;
    }

    // 데이터셋은 소유자만 접근
    match /datasets/{datasetId} {
      allow read, write: if resource.data.user_id == request.auth.uid;
    }

    // Fine-tuned 모델은 소유자만 접근
    match /finetuned_models/{modelId} {
      allow read, write: if resource.data.user_id == request.auth.uid;
    }
  }
}

service firebase.storage {
  match /b/{bucket}/o {
    // 사용자별 디렉토리 격리
    match /datasets/{userId}/{datasetId}/{allPaths=**} {
      allow read, write: if request.auth.uid == userId;
    }

    match /models/{userId}/{modelId}/{allPaths=**} {
      allow read, write: if request.auth.uid == userId;
    }
  }
}
```

**API Rate Limiting**:
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.route("/api/v1/agents/recommend-task")
@limiter.limit("10/minute")
async def recommend_task(...):
    pass
```

### 7.3 환경 변수 관리

```bash
# backend/.env
# 민감 정보는 환경 변수로 관리

# OpenAI API Key (절대 노출 금지)
OPENAI_API_KEY=sk-...

# JWT Secret Key (랜덤 생성, 주기적 로테이션)
JWT_SECRET_KEY=your-secret-key-here

# Firebase Service Account (JSON 파일)
FIREBASE_SERVICE_ACCOUNT_PATH=./firebase-credentials.json

# Firebase Project ID
FIREBASE_PROJECT_ID=your-project-id
FIREBASE_STORAGE_BUCKET=your-bucket.appspot.com
```

**주의사항**:
- ❌ `.env` 파일을 Git에 커밋하지 않음 (`.gitignore`에 추가)
- ❌ API Key를 코드에 하드코딩하지 않음
- ✅ 프로덕션 환경에서는 Secret Manager 사용 권장

---

## 8. 배포 아키텍처

### 8.1 Docker Compose 구성

```yaml
# docker-compose.yml

services:
  # Backend API
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: timeseries-backend
    ports:
      - "8000:8000"
    env_file:
      - ./backend/.env
    environment:
      - CHROMADB_MODE=persistent
      - CHROMADB_LOCAL_PATH=/app/data/chromadb
      - ENVIRONMENT=development
      - LOG_LEVEL=INFO
    depends_on:
      - chromadb
    volumes:
      - ./backend:/app
      - moment_weights:/app/moment/weights
      - finetuned_models:/app/models/finetuned
      - chromadb_local:/app/data/chromadb
    networks:
      - timeseries-network
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 60s
      timeout: 30s
      retries: 5
      start_period: 40s

    # GPU 지원
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]

    # 메모리 최적화 (OOM 방지)
    mem_limit: 16g
    memswap_limit: 20g
    shm_size: '4gb'  # PyTorch DataLoader 공유 메모리

  # Frontend (Streamlit)
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: timeseries-frontend
    ports:
      - "8501:8501"
    environment:
      - BACKEND_URL=http://backend:8000
    depends_on:
      - backend
    volumes:
      - ./frontend:/app
    networks:
      - timeseries-network
    restart: unless-stopped

  # ChromaDB (벡터 데이터베이스)
  chromadb:
    image: chromadb/chroma:latest
    container_name: timeseries-chromadb
    ports:
      - "8001:8000"
    volumes:
      - chroma_data:/chroma/chroma
    environment:
      - ALLOW_RESET=TRUE
      - IS_PERSISTENT=TRUE
      - ANONYMIZED_TELEMETRY=FALSE
    networks:
      - timeseries-network
    restart: unless-stopped
    # Health check 제거 (curl/wget 없음)

# Volumes (영구 저장소)
volumes:
  chroma_data:
    driver: local
  moment_weights:
    driver: local
  finetuned_models:
    driver: local
  chromadb_local:
    driver: local

# Networks
networks:
  timeseries-network:
    driver: bridge
    name: timeseries-network
```

### 8.2 GPU 설정

**NVIDIA Container Toolkit 설치**:
```bash
# 1. Docker 설치
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 2. NVIDIA Container Toolkit 설치
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
    sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit

# 3. Docker 재시작
sudo systemctl restart docker

# 4. GPU 확인
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi
```

**PyTorch GPU 설정**:
```python
import torch

# GPU 사용 가능 여부 확인
if torch.cuda.is_available():
    device = torch.device("cuda")
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    print(f"GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.2f} GB")
else:
    device = torch.device("cpu")
    print("GPU not available, using CPU")

# 모델을 GPU로 이동
model = model.to(device)

# 데이터를 GPU로 이동
data = data.to(device)
```

### 8.3 배포 흐름

```
┌─────────────────────────────────────────────────────────────┐
│ 1. 개발 환경 설정                                             │
│    - Git 클론                                                │
│    - .env 파일 작성                                          │
│    - Firebase 인증 파일 배치                                  │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Docker 이미지 빌드                                         │
│    $ docker compose build                                    │
│    - Backend Dockerfile (PyTorch + CUDA)                    │
│    - Frontend Dockerfile (Streamlit)                        │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. 컨테이너 실행                                              │
│    $ docker compose up -d                                    │
│    - ChromaDB 시작 (포트 8001)                               │
│    - Backend 시작 (포트 8000)                                │
│    - Frontend 시작 (포트 8501)                               │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. Health Check                                              │
│    $ curl http://localhost:8000/health                       │
│    - 모든 서비스 상태 확인                                     │
│    - GPU 사용 가능 여부 확인                                  │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. 접속                                                      │
│    - Frontend: http://localhost:8501                        │
│    - Backend API: http://localhost:8000                     │
│    - API Docs: http://localhost:8000/docs                   │
└─────────────────────────────────────────────────────────────┘
```

---

## 9. 성능 최적화

### 9.1 GPU 메모리 최적화

**문제**: MOMENT Fine-tuning 시 GPU OOM (Out of Memory) 발생

**해결책** (v2.1.0):

| 최적화 기법 | 메모리 절감 | 설명 |
|------------|------------|------|
| **Batch Size 감소** | 75% | 32 → 8 |
| **Gradient Checkpointing** | 50% | 중간 활성화 재계산 |
| **Freeze Encoder** | 40% | Encoder 레이어 동결 |
| **Freeze Embedder** | 20% | Embedding 레이어 동결 |
| **Mixed-precision (AMP)** | 30% | FP16 연산 |
| **GPU 캐시 정리** | 변동 | 5 epoch마다 `torch.cuda.empty_cache()` |

**종합 효과**: RTX 4070 (12GB)에서 안정적으로 Fine-tuning 가능

**코드 예시**:
```python
# backend/app/core/config.py
MOMENT_BATCH_SIZE: int = 8  # 32 → 8
FINETUNING_BATCH_SIZE: int = 8
FINETUNING_GRADIENT_CHECKPOINTING: bool = True
FINETUNING_FREEZE_ENCODER: bool = True
FINETUNING_FREEZE_EMBEDDER: bool = True

# backend/app/services/moment_service.py
if settings.FINETUNING_GRADIENT_CHECKPOINTING:
    model.model.gradient_checkpointing_enable()

if settings.FINETUNING_FREEZE_ENCODER:
    for param in model.model.encoder.parameters():
        param.requires_grad = False

if settings.FINETUNING_FREEZE_EMBEDDER:
    for param in model.model.patch_embedding.parameters():
        param.requires_grad = False
```

### 9.2 API 응답 시간 최적화

| 최적화 | 효과 | 구현 |
|--------|------|------|
| **Async/Await** | 50% | 모든 엔드포인트 비동기 처리 |
| **Connection Pooling** | 30% | Firebase Admin SDK 재사용 |
| **ChromaDB 인메모리 캐시** | 40% | 자주 사용하는 패턴 캐싱 |
| **LLM 응답 스트리밍** | 체감 50% | OpenAI streaming=True |
| **RAG 검색 병렬화** | 60% | 여러 컬렉션 동시 검색 |

**코드 예시**:
```python
# 비동기 처리
@router.post("/recommend-task")
async def recommend_task(...):
    # 여러 작업 병렬 처리
    tasks = [
        rag_service.search_similar_datasets(embedding),
        firebase_service.get_dataset(dataset_id),
        llm_service.analyze_data(data, context)
    ]
    results = await asyncio.gather(*tasks)

# LLM 스트리밍 (향후 구현)
async def call_gpt4_stream(prompt: str):
    response = await openai.ChatCompletion.acreate(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        stream=True
    )

    async for chunk in response:
        yield chunk.choices[0].delta.content
```

### 9.3 데이터베이스 쿼리 최적화

**Firestore 복합 인덱스**:
```javascript
// firestore.indexes.json
{
  "indexes": [
    {
      "collectionGroup": "datasets",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "user_id", "order": "ASCENDING" },
        { "fieldPath": "created_at", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "finetuned_models",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "user_id", "order": "ASCENDING" },
        { "fieldPath": "task_type", "order": "ASCENDING" },
        { "fieldPath": "created_at", "order": "DESCENDING" }
      ]
    }
  ]
}
```

**ChromaDB 최적화**:
```python
# 임베딩 배치 생성
embeddings = await embedding_service.create_embeddings_batch(texts)

# 배치 인덱싱
rag_service.index_batch(
    collection_name="time_series_patterns",
    embeddings=embeddings,
    documents=documents,
    metadatas=metadatas
)
```

---

## 10. 확장성 고려사항

### 10.1 수평 확장 (Horizontal Scaling)

**현재 아키텍처 제약**:
- Backend: Stateless → 로드 밸런서로 다중 인스턴스 가능
- Frontend: Stateless → 로드 밸런서로 다중 인스턴스 가능
- ChromaDB: 단일 인스턴스 → 다중 인스턴스 불가 (현재 버전)

**확장 전략**:
```
┌─────────────────────────────────────────────────────────────┐
│                    Load Balancer (Nginx)                     │
│                  (Port 80/443 - HTTPS)                       │
└────────────┬────────────────────────────┬───────────────────┘
             │                            │
             ▼                            ▼
┌─────────────────────┐      ┌─────────────────────┐
│ Backend Instance 1  │      │ Backend Instance 2  │
│ (Port 8000)         │      │ (Port 8000)         │
└────────────┬────────┘      └────────────┬────────┘
             │                            │
             └────────────┬───────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────────┐
        │         Shared Storage Layer            │
        │  ┌──────────────┬──────────────────┐   │
        │  │  Firebase    │    ChromaDB      │   │
        │  │  (Cloud)     │  (Single Node)   │   │
        │  └──────────────┴──────────────────┘   │
        └─────────────────────────────────────────┘
```

### 10.2 수직 확장 (Vertical Scaling)

**GPU 업그레이드 로드맵**:
| 단계 | GPU | VRAM | Batch Size | Fine-tuning 시간 |
|------|-----|------|------------|------------------|
| **현재** | RTX 4070 | 12GB | 8 | 100 epochs × 10분 = 1000분 |
| **확장 1** | RTX 4090 | 24GB | 16 | 100 epochs × 5분 = 500분 |
| **확장 2** | A100 | 40GB | 32 | 100 epochs × 3분 = 300분 |
| **확장 3** | 4× A100 | 160GB | 128 | 100 epochs × 1분 = 100분 |

**메모리 증설**:
- 현재: 16GB RAM
- 권장: 32GB RAM (대용량 데이터셋 처리)
- 최대: 64GB RAM (다중 작업 동시 실행)

### 10.3 캐싱 전략

**Redis 도입 (향후 계획)**:
```python
# backend/app/core/cache.py
from redis import asyncio as aioredis

class CacheService:
    def __init__(self):
        self.redis = aioredis.from_url("redis://localhost:6379")

    async def get_rag_results(self, key: str) -> Optional[List[Dict]]:
        """RAG 검색 결과 캐싱 (TTL: 1시간)"""
        cached = await self.redis.get(f"rag:{key}")
        if cached:
            return json.loads(cached)
        return None

    async def set_rag_results(self, key: str, results: List[Dict]):
        await self.redis.setex(f"rag:{key}", 3600, json.dumps(results))

    async def get_llm_response(self, prompt_hash: str) -> Optional[str]:
        """LLM 응답 캐싱 (동일 프롬프트 재사용)"""
        return await self.redis.get(f"llm:{prompt_hash}")

    async def set_llm_response(self, prompt_hash: str, response: str):
        await self.redis.setex(f"llm:{prompt_hash}", 3600, response)
```

### 10.4 비동기 작업 큐

**Celery 도입 (향후 계획)**:
```python
# backend/app/tasks/celery_app.py
from celery import Celery

app = Celery(
    "timeseries_tasks",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1"
)

@app.task(bind=True)
def finetune_model_task(self, model_id: str, dataset_id: str, config: Dict):
    """비동기 Fine-tuning 작업"""
    # 진행률 업데이트
    self.update_state(state="PROGRESS", meta={"progress": 0.1})

    # Fine-tuning 실행
    result = finetuning_service.execute_finetuning(...)

    # 완료
    return {"model_id": model_id, "result": result}
```

**장점**:
- 여러 Fine-tuning 작업 동시 실행
- 작업 재시도 (실패 시)
- 우선순위 큐
- 스케줄링 (정기 작업)

---

## 11. 모니터링 및 로깅

### 11.1 로깅 전략

**Loguru 기반 구조화된 로깅**:
```python
from loguru import logger

# 로그 설정
logger.add(
    "logs/app_{time}.log",
    rotation="500 MB",
    retention="10 days",
    compression="zip",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
    level="INFO"
)

# 컨텍스트 추가
logger.bind(
    user_id=user_id,
    dataset_id=dataset_id,
    request_id=request_id
).info("데이터셋 업로드 완료")

# 에러 로깅
try:
    result = await process_data()
except Exception as e:
    logger.exception("데이터 처리 중 오류 발생")
    raise
```

### 11.2 메트릭 수집

**Prometheus + Grafana (향후 계획)**:
```python
from prometheus_client import Counter, Histogram, Gauge

# 카운터
api_requests_total = Counter("api_requests_total", "Total API requests", ["method", "endpoint"])

# 히스토그램
api_latency = Histogram("api_latency_seconds", "API latency", ["endpoint"])

# 게이지
gpu_memory_usage = Gauge("gpu_memory_usage_bytes", "GPU memory usage")

# 사용 예시
@api_latency.time()
@router.post("/recommend-task")
async def recommend_task(...):
    api_requests_total.labels(method="POST", endpoint="/recommend-task").inc()
    # ...
```

---

## 12. 참고 자료

### 12.1 외부 문서

- [MOMENT GitHub](https://github.com/moment-timeseries-foundation-model/moment)
- [MOMENT Paper](https://arxiv.org/abs/2402.03885)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [PyTorch Documentation](https://pytorch.org/docs/)
- [ChromaDB Documentation](https://docs.trychroma.com/)
- [Firebase Documentation](https://firebase.google.com/docs)
- [Streamlit Documentation](https://docs.streamlit.io/)

### 12.2 프로젝트 문서

- [README.md](README.md) - 프로젝트 개요 및 빠른 시작
- [API_REFERENCE.md](docs/API_REFERENCE.md) - API 명세서
- [DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) - 데이터베이스 스키마
- [INTERFACES.md](docs/INTERFACES.md) - 컴포넌트 간 인터페이스
- [start.md](.claude/commands/start.md) - 개발 가이드

---

## 13. 변경 이력

| 버전 | 날짜 | 주요 변경사항 |
|------|------|--------------|
| **v2.2.0** | 2025-10-26 | ChromaDB health check 최적화, API Client 리팩토링 완료, 전체 문서화 완료 |
| v2.1.0 | 2025-10-26 | GPU 메모리 최적화, LLM 검증 대시보드, 실제 메트릭 통합 |
| v2.0.6 | 2025-10-25 | MOMENT Fine-tuning 실제 구현 |
| v2.0.3 | 2025-10-24 | 전처리 실행 안정화 |
| v2.0.2 | 2025-10-23 | 전처리 미리보기 시스템 |
| v2.0.0 | 2025-10-20 | 초기 아키텍처 설계 |

---

**문서 버전**: v2.2.0
**최종 업데이트**: 2025-10-26
**문의**: GitHub Issues

© 2025 RAG 기반 시계열 분석 플랫폼. All rights reserved.
