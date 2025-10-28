---
description: RAG 기반 시계열 분석 플랫폼 개발 가이드 (v2.2.0)
---

# 🚀 시계열 RAG 분석 플랫폼 - 개발 가이드 v2.2.0

> **최신 업데이트** (2025-10-26): 전체 문서화 완료, API 클라이언트 리팩토링, ChromaDB 헬스 체크 최적화

이 문서는 시계열 RAG 분석 플랫폼 개발 시 참조해야 할 **핵심 가이드**입니다.

---

## 📋 프로젝트 개요

### 🎯 핵심 목표

**Zero-Configuration 시계열 분석**: 사용자가 CSV 파일만 업로드하면 AI가 자동으로 분석 완료

- ✅ **완전 자동화**: 데이터 업로드 → 분석 → 모델 학습 → 결과 도출
- ✅ **AI 기반**: 3개 에이전트가 Task/Insight/전처리 자동 추천
- ✅ **실전 학습**: MOMENT Foundation Model을 GPU로 Fine-tuning
- ✅ **지식 재사용**: RAG 시스템으로 과거 사례 학습 및 재활용

### 📊 시스템 버전

| 버전 | 날짜 | 주요 변경사항 |
|------|------|---------------|
| **v2.2.0** | 2025-10-26 | 전체 문서화 완료, API 클라이언트 리팩토링, ChromaDB 헬스 체크 최적화 |
| v2.1.0 | 2025-10-26 | GPU 메모리 최적화, LLM 검증 대시보드, 실제 메트릭 |
| v2.0.6 | 2025-10-25 | MOMENT Fine-tuning 실제 구현 |
| v2.0.3 | 2025-10-24 | 전처리 실행 안정화 |

---

## 🏗️ 아키텍처 개요

### 시스템 레이어

```
┌──────────────────────────────────┐
│  Frontend (Streamlit)            │  → 7-Step Workflow
├──────────────────────────────────┤
│  Backend (FastAPI)               │  → REST API
│  ├─ LLM Service (GPT-4o-mini)   │
│  ├─ MOMENT Service (Fine-tuning)│
│  ├─ RAG Service (ChromaDB)      │
│  ├─ Firebase Service            │
│  └─ 3 AI Agents                 │
├──────────────────────────────────┤
│  Storage Layer                   │
│  ├─ Firebase (데이터 + 모델)    │
│  ├─ Firestore (메타데이터)      │
│  └─ ChromaDB (벡터 저장소)       │
└──────────────────────────────────┘
```

### 7단계 워크플로우

```
1️⃣ Data Upload → Firebase Storage + EDA
2️⃣ Task Recommendation → AI 에이전트 (Forecasting/Classification/Anomaly)
3️⃣ Insight Recommendation → 비즈니스 인사이트 1~3개 도출
4️⃣ Preprocessing → 미리보기 → 승인 → 실행
5️⃣ MOMENT Fine-tuning → GPU 학습 (PyTorch)
6️⃣ Inference → 인사이트 검증 + LLM 대시보드
7️⃣ Results → 학습 메트릭 + 비즈니스 추천
```

---

## 🛠️ 기술 스택

### Backend Core
```python
FastAPI 0.104.1         # 비동기 API
PyTorch 2.1.0+cu121     # ML Framework (GPU)
MOMENT-1-base           # Foundation Model
GPT-4o-mini             # LLM (OpenAI)
ChromaDB 0.4.18         # Vector DB
Firebase Admin 6.3.0    # Cloud Storage + DB
```

### 주요 라이브러리
```python
momentfm==0.1.2         # MOMENT Fine-tuning
pydantic==2.5.0         # Type Validation
loguru                  # Logging
streamlit==1.28.2       # Frontend
plotly==5.18.0          # Visualization
```

---

## 📁 디렉토리 구조

```
timeseries-rag-platform/
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   │   ├── auth.py
│   │   │   ├── data.py
│   │   │   ├── agents.py          # 3개 AI 에이전트 API
│   │   │   ├── preprocessing.py
│   │   │   ├── models.py          # Fine-tuning API
│   │   │   ├── inference.py       # 인사이트 검증 API
│   │   │   ├── moment.py
│   │   │   ├── rag.py
│   │   │   └── insights.py
│   │   ├── core/
│   │   │   ├── config.py          # 설정 (GPU 최적화)
│   │   │   ├── security.py
│   │   │   └── exceptions.py
│   │   ├── data/
│   │   │   └── moment_dataset.py  # 3개 Task별 Dataset 클래스
│   │   ├── services/
│   │   │   ├── base_service.py
│   │   │   ├── llm_service.py      # LLM 대시보드 생성
│   │   │   ├── moment_service.py   # Fine-tuning + GPU 최적화
│   │   │   ├── rag_service.py
│   │   │   ├── firebase_service.py
│   │   │   ├── finetuning_service.py  # 실제 학습 메트릭
│   │   │   ├── preprocessing_service.py
│   │   │   └── agents/
│   │   │       ├── task_agent.py
│   │   │       ├── insight_agent.py
│   │   │       └── preprocessing_agent.py
│   │   ├── repositories/
│   │   │   └── agent_repository.py  # AgentRecommendation 조회
│   │   ├── models/
│   │   │   ├── dto.py              # Request/Response 모델
│   │   │   └── schemas.py          # Firestore 스키마
│   │   └── main.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── app.py
│   ├── pages/
│   │   ├── 1_📤_DataUpload.py
│   │   ├── 2_🤖_TaskRecommendation.py
│   │   ├── 3_💡_InsightRecommendation.py
│   │   ├── 4_🔧_PreprocessingAgent.py
│   │   ├── 5_🎯_PreprocessingExecution.py
│   │   ├── 6_🚀_FineTuning.py
│   │   └── 7_📈_Results.py         # LLM 대시보드
│   ├── utils/
│   │   ├── api_client.py           # 중앙화된 API 클라이언트 ⭐ v2.2.0
│   │   └── ui_helpers.py
│   └── components/
├── finetuned_models/               # Fine-tuned 모델 저장소
│   └── {model_id}/
│       ├── checkpoint_best.pth
│       ├── config.json
│       └── metrics.json
├── data/
│   └── chromadb/                   # ChromaDB Persistent 저장소
├── docs/                           # 프로젝트 문서 ⭐ v2.2.0
│   ├── API_REFERENCE.md            # API 명세서 (~1000줄)
│   ├── DATABASE_SCHEMA.md          # DB 스키마 설계 (~670줄)
│   └── INTERFACES.md               # 컴포넌트 인터페이스 (~580줄)
├── docker-compose.yml              # GPU 지원 + 메모리 설정
├── README.md                       # 프로젝트 개요 (~430줄) ⭐ v2.2.0
├── ARCHITECTURE.md                 # 상세 아키텍처 (~800줄) ⭐ v2.2.0
└── .claude/commands/start.md       # 현재 문서
```

---

## 🔑 핵심 컴포넌트

### 1. AI 에이전트 시스템 (3개)

#### Task Recommendation Agent
```python
# backend/app/services/agents/task_agent.py

class TaskRecommendationAgent:
    """
    시계열 데이터에 최적의 Task 추천

    Process:
    1. RAG: 유사 데이터셋 검색 (ChromaDB)
    2. LLM: Few-shot Learning으로 Task 추천
    3. Confidence Scoring (0.0~1.0)

    Output:
    - Forecasting (시계열 예측)
    - Classification (패턴 분류)
    - Anomaly Detection (이상치 탐지)
    """
```

#### Insight Recommendation Agent
```python
# backend/app/services/agents/insight_agent.py

class InsightRecommendationAgent:
    """
    데이터 패턴 분석 후 비즈니스 인사이트 도출

    Process:
    1. 데이터 패턴 분석 (Seasonality, Trend, Anomaly)
    2. RAG: 유사 인사이트 사례 검색
    3. LLM: Chain-of-Thought Reasoning으로 1~3개 생성

    Output:
    - Category: 인사이트 주제
    - Description: 상세 설명
    - Metrics: 관련 지표
    - Confidence: 신뢰도
    """
```

#### Preprocessing Recommendation Agent
```python
# backend/app/services/agents/preprocessing_agent.py

class PreprocessingRecommendationAgent:
    """
    인사이트별 최적 전처리 파이프라인 생성

    Process:
    1. 인사이트 기반 템플릿 선택
    2. RAG: 유사 파이프라인 검색
    3. LLM: 파이프라인 최적화

    Output:
    - Pipeline Steps (순서 보장)
    - Parameters (각 단계별 파라미터)
    - Preview Data (미리보기용)
    """
```

### 2. MOMENT Fine-tuning 시스템

#### Dataset 클래스 (Task별)
```python
# backend/app/data/moment_dataset.py

class ForecastingDataset(Dataset):
    """
    Forecasting용 PyTorch Dataset

    Features:
    - Sliding Window (context_length=512)
    - Forecast Horizon (default=192)
    - Input Mask (결측치 처리)

    Returns:
    - timeseries: (batch, 1, context_length)
    - forecast: (batch, forecast_horizon)
    - input_mask: (batch, 1, context_length)
    """
```

#### Fine-tuning Service
```python
# backend/app/services/moment_service.py

async def finetune_forecasting(
    self,
    train_loader: DataLoader,
    val_loader: DataLoader,
    forecast_horizon: int,
    epochs: int = 100,
    learning_rate: float = 1e-4,
    progress_callback: Optional[Callable] = None
) -> Dict:
    """
    GPU 최적화된 Forecasting Fine-tuning

    최적화 기법 (v2.1.0):
    ✅ Batch Size = 8 (메모리 75% 절감)
    ✅ Gradient Checkpointing (메모리 50% 절감)
    ✅ Freeze Encoder/Embedder (파라미터 60% 감소)
    ✅ Mixed-precision Training (AMP)
    ✅ Gradient Clipping (max_norm=5.0)
    ✅ OneCycleLR Scheduler
    ✅ 5 epoch마다 GPU 캐시 정리

    Progress Callback:
    - Firestore에 실시간 진행률 업데이트
    - Epoch, Train Loss, Val Loss, Learning Rate
    """
```

### 3. LLM 검증 대시보드 (v2.1.0)

```python
# backend/app/services/llm_service.py

async def generate_insight_dashboard(
    self,
    insight_info: Dict,
    predictions: List[float],
    metrics: Dict,
    model_info: Dict
) -> Dict:
    """
    LLM 기반 인사이트 검증 대시보드 생성

    Input:
    - insight_info: 선택된 인사이트 정보
    - predictions: 모델 예측값
    - metrics: 실제 학습 메트릭 (train_loss, val_loss, ...)
    - model_info: 모델 설정

    LLM Prompt 구조:
    1. 인사이트 주제 분석
    2. 학습 성능 평가 (Train/Val Loss 언급)
    3. 예측 결과 해석
    4. 비즈니스 추천 생성

    Output:
    - summary: 한 줄 요약
    - analysis: 3-5 문단 상세 분석 (Markdown)
    - recommendations: 비즈니스 추천 사항 (List[str])
    - chart_config: Plotly 차트 JSON
    """
```

### 4. RAG 시스템

```python
# backend/app/services/rag_service.py

class RAGService:
    """
    ChromaDB 기반 RAG (Retrieval-Augmented Generation)

    5개 컬렉션:
    1. time_series_patterns: 시계열 패턴 사례
    2. preprocessing_pipelines: 전처리 파이프라인
    3. business_insights: 비즈니스 인사이트
    4. anomaly_patterns: 이상치 패턴
    5. finetuned_models: Fine-tuned 모델 메타데이터

    Embedding:
    - OpenAI text-embedding-3-small (1536-dim)
    - 코사인 유사도 검색
    - Threshold: 0.7
    """
```

---

## 🎯 개발 원칙

### 1. 코드 품질

```python
# ✅ Good: Type Hints + Async + Docstring
async def process_data(
    dataset_id: str,
    options: Dict[str, Any]
) -> ProcessedDataset:
    """
    데이터셋 전처리 실행

    Args:
        dataset_id: 데이터셋 ID
        options: 전처리 옵션

    Returns:
        ProcessedDataset: 전처리된 데이터셋

    Raises:
        DataNotFoundException: 데이터셋이 없을 경우
    """
    pass
```

### 2. 에러 핸들링

```python
# backend/app/core/exceptions.py

class MOMENTServiceException(Exception):
    """MOMENT 서비스 관련 예외"""

    def __init__(
        self,
        message: str,
        details: Dict[str, Any] = None
    ):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)
```

### 3. 로깅 전략

```python
from loguru import logger

# ✅ 구조화된 로깅 (한글)
logger.info(f"✅ Fine-tuning 완료 - model_id: {model_id}")
logger.warning(f"⚠️ GPU 메모리 부족 - 현재 사용량: {usage}GB")
logger.error(f"❌ 모델 로드 실패: {str(e)}")

# ✅ 컨텍스트 추가
logger.bind(
    model_id=model_id,
    task_type="forecasting",
    epoch=epoch
).info("Epoch 완료")
```

---

## 🚀 주요 API 엔드포인트

### 1. Fine-tuning 시작

```http
POST /api/v1/models/finetune
Content-Type: application/json

Request:
{
  "preprocessed_dataset_id": "uuid",
  "task_type": "forecasting",
  "config": {
    "epochs": 100,
    "batch_size": 8,               // GPU 최적화
    "learning_rate": 0.0001,
    "context_length": 512,
    "forecast_horizon": 192
  }
}

Response:
{
  "model_id": "uuid",
  "job_id": "uuid",
  "status": "queued",
  "message": "학습 작업이 시작되었습니다"
}
```

### 2. 인사이트 검증 (v2.1.0)

```http
POST /api/v1/models/{model_id}/predict-insight
Content-Type: application/json

Request:
{
  "insight_category": "계절성 패턴 분석",
  "dataset_id": "optional-uuid"
}

Response:
{
  "prediction_id": "uuid",
  "insight_category": "계절성 패턴 분석",
  "status": "validated",

  // LLM 생성 콘텐츠
  "llm_summary": "계절성 패턴이 명확하게 관찰되며...",
  "llm_analysis": "## 모델 학습 성능 평가\n\n...",
  "llm_recommendations": [
    "계절별 재고 관리 전략 수립",
    "성수기 대비 인력 배치 계획",
    "프로모션 타이밍 최적화"
  ],

  // 실제 데이터
  "predictions": [0.123, 0.456, ...],
  "confidence_score": 0.88,
  "metrics": {
    "train_loss": 0.0234,
    "val_loss": 0.0345,
    "best_epoch": 67,
    "total_epochs": 100,
    "pred_mean": 25.3,
    "pred_std": 3.2
  },

  // Plotly 차트
  "chart_config": {
    "data": [...],
    "layout": {...}
  }
}
```

---

## 🔧 환경 변수 설정

```env
# backend/.env

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini

# Firebase
FIREBASE_PROJECT_ID=your-project-id
FIREBASE_STORAGE_BUCKET=your-bucket.appspot.com
FIREBASE_SERVICE_ACCOUNT_PATH=./firebase-credentials.json

# JWT
JWT_SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# MOMENT (GPU 최적화 v2.1.0)
MOMENT_DEVICE=cuda
MOMENT_BATCH_SIZE=8                      # 32 → 8 (메모리 최적화)
MOMENT_MAX_SEQUENCE_LENGTH=512

# Fine-tuning (GPU 최적화 v2.1.0)
FINETUNING_EPOCHS=100
FINETUNING_BATCH_SIZE=8                  # 32 → 8
FINETUNING_LEARNING_RATE=0.0001
FINETUNING_GRADIENT_CHECKPOINTING=True   # ⭐ 신규
FINETUNING_FREEZE_ENCODER=True           # ⭐ 신규
FINETUNING_FREEZE_EMBEDDER=True          # ⭐ 신규

# ChromaDB
CHROMADB_MODE=persistent
CHROMADB_LOCAL_PATH=./data/chromadb
CHROMADB_ANONYMIZED_TELEMETRY=False

# Logging
LOG_LEVEL=INFO
ENVIRONMENT=development
```

---

## 📊 데이터베이스 스키마

### Firestore 컬렉션

#### 1. `datasets`
```json
{
  "dataset_id": "uuid",
  "user_id": "user_uuid",
  "name": "temperature_data.csv",
  "storage_path": "datasets/uuid/original.csv",
  "created_at": "2025-10-26T12:00:00Z",
  "eda_summary": {
    "shape": [10000, 5],
    "columns": ["timestamp", "temperature", ...],
    "statistics": {...}
  },
  "selected_task": "forecasting"
}
```

#### 2. `finetuned_models` (v2.1.0 확장)
```json
{
  "finetuned_model_id": "uuid",
  "user_id": "user_uuid",
  "dataset_id": "original_dataset_uuid",
  "preprocessed_dataset_id": "preproc_uuid",
  "task_type": "forecasting",
  "status": "completed",

  "config": {
    "epochs": 100,
    "batch_size": 8,
    "learning_rate": 0.0001,
    "forecast_horizon": 192
  },

  "metrics_history": [
    {
      "epoch": 1,
      "train_loss": 0.1234,
      "val_loss": 0.1456,
      "learning_rate": 0.00005
    },
    ...
  ],

  "final_metrics": {
    "train_loss": 0.0234,
    "val_loss": 0.0345,
    "mse": 0.0012,
    "mae": 0.0089
  },

  "best_epoch": 67,
  "best_val_loss": 0.0345,
  "total_epochs": 100,

  "storage_path": "models/uuid/checkpoint_best.pth",
  "created_at": "2025-10-26T12:00:00Z",
  "updated_at": "2025-10-26T16:30:00Z"
}
```

#### 3. `agent_recommendations`
```json
{
  "recommendation_id": "uuid",
  "dataset_id": "dataset_uuid",
  "agent_type": "insight",
  "recommendations": [
    {
      "category": "계절성 패턴 분석",
      "description": "주간 단위 반복 패턴 관찰",
      "confidence": 0.92,
      "metrics": ["mean", "std", "seasonality"]
    }
  ],
  "selected_insights": ["계절성 패턴 분석"],
  "created_at": "2025-10-26T12:00:00Z"
}
```

---

## 🎓 학습 가이드

### 1. MOMENT Fine-tuning 전체 흐름

```python
# Step 1: 데이터 준비
preprocessed_data = await firebase.download_csv(preprocessed_dataset_id)

# Step 2: Dataset 생성
from backend.app.data.moment_dataset import ForecastingDataset

dataset = ForecastingDataset(
    data=preprocessed_data,
    context_length=512,
    forecast_horizon=192,
    target_column='temperature'
)

# Step 3: DataLoader 생성 (Train/Val split)
train_loader, val_loader = create_dataloaders(
    dataset,
    batch_size=8,
    train_ratio=0.8
)

# Step 4: 모델 로드
model = await moment_service.load_finetunable_model(
    task_type=TaskType.FORECASTING,
    forecast_horizon=192,
    freeze_encoder=True,
    freeze_embedder=True
)

# Step 5: Gradient Checkpointing 활성화
if settings.FINETUNING_GRADIENT_CHECKPOINTING:
    model.model.gradient_checkpointing_enable()

# Step 6: Training Loop
optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)
criterion = torch.nn.MSELoss()
scaler = torch.cuda.amp.GradScaler()  # Mixed-precision

for epoch in range(1, epochs + 1):
    # Training
    model.train()
    for timeseries, forecast, input_mask in train_loader:
        with torch.cuda.amp.autocast():
            output = model(x_enc=timeseries, input_mask=input_mask)
            loss = criterion(output.forecast.squeeze(1), forecast)

        scaler.scale(loss).backward()
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
        scaler.step(optimizer)
        scaler.update()

    # Validation
    model.eval()
    with torch.no_grad():
        # ... validation loop

    # Progress Callback (Firestore 업데이트)
    await progress_callback(epoch, {
        'train_loss': avg_train_loss,
        'val_loss': avg_val_loss
    })

    # GPU 메모리 정리 (5 epoch마다)
    if epoch % 5 == 0:
        torch.cuda.empty_cache()

# Step 7: 모델 저장
torch.save(model.state_dict(), 'checkpoint_best.pth')
```

### 2. LLM 프롬프트 엔지니어링

```python
prompt = f"""
당신은 시계열 데이터 분석 및 비즈니스 인사이트 전문가입니다.

다음 정보를 바탕으로 최종 분석 대시보드를 작성하세요:

## 인사이트 주제
- 카테고리: {insight_category}
- 설명: {insight_description}

## 실제 학습 성능 지표 (MOMENT Fine-tuning 결과)
- **Training Loss**: {train_loss}
- **Validation Loss**: {val_loss}
- **Best Epoch**: {best_epoch} / {total_epochs}

## 예측 결과 통계
- 예측값 평균: {pred_mean}
- 예측값 표준편차: {pred_std}

---

다음 형식으로 응답하세요 (정확히 마커를 사용하세요):

### 1. 한 줄 요약
[SUMMARY_START]
[인사이트 주제를 한 문장으로 요약]
[SUMMARY_END]

### 2. 상세 분석 (3-5 문단, 마크다운 형식)
[ANALYSIS_START]
**반드시 다음 내용을 포함하세요:**
1. **모델 학습 성능 평가**: Training Loss와 Validation Loss를 구체적으로 언급
2. **인사이트 주제와의 연결**: 선택된 인사이트가 예측 결과에 나타나는지 분석
3. **예측 결과 해석**: 통계적 특성을 비즈니스 관점에서 해석
4. **신뢰성 평가**: 모델 성능 지표를 바탕으로 신뢰성 평가
[ANALYSIS_END]

### 3. 비즈니스 추천 사항 (3개)
[RECOMMENDATIONS_START]
1. [실행 가능한 추천 사항 1]
2. [실행 가능한 추천 사항 2]
3. [실행 가능한 추천 사항 3]
[RECOMMENDATIONS_END]
"""
```

---

## 🐛 트러블슈팅

### 1. GPU 메모리 부족 (OOM)

**증상**: `CUDA out of memory` 또는 `exit code 137`

**해결**:
```bash
# 1. Batch Size 줄이기
FINETUNING_BATCH_SIZE=4  # 8 → 4

# 2. Gradient Checkpointing 확인
FINETUNING_GRADIENT_CHECKPOINTING=True

# 3. Docker 메모리 확인
docker stats timeseries-backend
```

### 2. Firebase 업로드 실패

**증상**: `403 Forbidden`

**해결**:
```bash
# Firebase 인증 파일 확인
ls -la backend/firebase-credentials.json

# Storage 규칙 확인 (Firebase Console)
# allow read, write: if request.auth != null;
```

### 3. ChromaDB 초기화 오류

**증상**: `Failed to send telemetry event`

**해결**: 무해한 경고, 무시 가능
```env
CHROMADB_ANONYMIZED_TELEMETRY=False
```

---

## 📚 참고 문서

### 필수 프로젝트 문서 (v2.2.0)
- [README.md](../../README.md) - 프로젝트 개요 및 빠른 시작
- [ARCHITECTURE.md](../../ARCHITECTURE.md) - 상세 시스템 아키텍처 (~800줄)
- [docs/API_REFERENCE.md](../../docs/API_REFERENCE.md) - API 명세서 (~1000줄)
- [docs/DATABASE_SCHEMA.md](../../docs/DATABASE_SCHEMA.md) - 데이터베이스 스키마 설계 (~670줄)
- [docs/INTERFACES.md](../../docs/INTERFACES.md) - 컴포넌트 간 인터페이스 정의 (~580줄)

### MOMENT 관련 문서
- [MOMENT GitHub](https://github.com/moment-timeseries-foundation-model/moment)
- [MOMENT Tutorials](https://github.com/moment-timeseries-foundation-model/moment/tree/main/tutorials)

### 외부 기술 문서
- [FastAPI](https://fastapi.tiangolo.com/)
- [PyTorch](https://pytorch.org/docs/)
- [ChromaDB](https://docs.trychroma.com/)
- [Streamlit](https://docs.streamlit.io/)

---

## ✅ 체크리스트

개발 시작 전 확인사항:

### 이해도
- [ ] 7단계 워크플로우 숙지
- [ ] 3개 AI 에이전트 역할 이해
- [ ] MOMENT Fine-tuning 프로세스 이해
- [ ] GPU 메모리 최적화 기법 이해 (v2.1.0)
- [ ] LLM 검증 대시보드 구조 이해 (v2.1.0)
- [ ] RAG 시스템 동작 원리 이해
- [ ] Firestore 스키마 구조 파악

### 환경 설정
- [ ] Docker + NVIDIA Runtime 설치 확인
- [ ] GPU 드라이버 확인 (`nvidia-smi`)
- [ ] .env 파일 설정 완료
- [ ] Firebase 인증 파일 배치
- [ ] OpenAI API 키 설정

### 코드 품질
- [ ] Type Hints 적용 원칙 숙지
- [ ] Async/Await 패턴 이해
- [ ] 에러 핸들링 전략 이해
- [ ] 한글 로깅 원칙 숙지

---

## 🚀 빠른 시작

```bash
# 1. 환경 변수 설정
cp backend/.env.example backend/.env
# .env 파일 편집

# 2. Firebase 인증 파일 배치
cp /path/to/firebase-credentials.json backend/

# 3. Docker Compose 실행
docker compose up -d

# 4. 로그 확인
docker compose logs -f backend

# 5. Health Check
curl http://localhost:8000/health

# 6. Frontend 접속
open http://localhost:8501
```

---

## 📝 v2.2.0 주요 변경사항

### 1. 전체 문서화 완료
- **README.md**: 프로젝트 소개, 빠른 시작 가이드, 트러블슈팅 (~430줄)
- **ARCHITECTURE.md**: 상세 시스템 아키텍처, 서비스 설계, 7단계 워크플로우 (~800줄)
- **docs/API_REFERENCE.md**: 35+ API 엔드포인트 전체 명세서 (~1000줄)
- **docs/DATABASE_SCHEMA.md**: Firestore/Storage/ChromaDB 스키마 설계 (~670줄)
- **docs/INTERFACES.md**: Frontend↔Backend, 서비스 간 인터페이스 정의 (~580줄)

### 2. Frontend API 클라이언트 리팩토링
- **중앙화된 APIClient**: 모든 페이지에서 `utils/api_client.py` 사용
- **표준화된 에러 핸들링**: 일관된 응답 형식 (`success`, `data`, `error`, `status_code`)
- **신규 메서드 추가**:
  - `generate_preprocessing_preview()`: 전처리 미리보기 생성
  - `execute_preprocessing()`: 전처리 실행
  - `predict_insight()`: 인사이트 검증 예측

### 3. Docker Compose 최적화
- **ChromaDB 헬스 체크 제거**: 불필요한 경고 메시지 제거
- **Backend 헬스 체크로 통합**: `/health` 엔드포인트에서 모든 서비스 상태 확인
- **간소화된 컨테이너 관리**: 더 깔끔한 상태 표시

### 4. 버그 수정
- **전처리 미리보기 생성 오류 수정**: `requests` 모듈 누락 해결
- **인사이트 검증 결과 오류 수정**: `json` 모듈 누락 해결
- **API 클라이언트 일관성 개선**: 모든 페이지에서 동일한 패턴 사용

---

**문서 버전**: v2.2.0
**최종 업데이트**: 2025-10-26
**문의**: GitHub Issues

**항상 프로젝트 문서(README.md, ARCHITECTURE.md, API_REFERENCE.md 등)를 참조하여 일관성 있는 코드를 작성하세요.**
