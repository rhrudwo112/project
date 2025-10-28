# Database Schema Design

**시계열 RAG 분석 플랫폼의 데이터베이스 스키마 설계 문서**

버전: 2.2.0
최종 수정: 2025-10-26

---

## 목차

1. [개요](#개요)
2. [데이터베이스 아키텍처](#데이터베이스-아키텍처)
3. [Firestore Collections](#firestore-collections)
4. [Firebase Storage 구조](#firebase-storage-구조)
5. [ChromaDB Collections](#chromadb-collections)
6. [ER Diagram](#er-diagram)
7. [인덱싱 전략](#인덱싱-전략)
8. [데이터 흐름](#데이터-흐름)
9. [백업 및 복구](#백업-및-복구)

---

## 개요

시계열 RAG 분석 플랫폼은 세 가지 주요 스토리지 시스템을 사용합니다:

### 스토리지 시스템 구성

| 시스템 | 역할 | 용도 | 특징 |
|--------|------|------|------|
| **Firestore** | 메타데이터 저장소 | 사용자, 데이터셋, 모델, 작업 정보 | NoSQL, 실시간 동기화, 쿼리 최적화 |
| **Firebase Storage** | 파일 저장소 | 원본 데이터셋, 전처리 데이터, 모델 체크포인트 | 대용량 파일, CDN, 접근 제어 |
| **ChromaDB** | 벡터 데이터베이스 | 시계열 패턴, 전처리 파이프라인, 인사이트 임베딩 | 유사도 검색, RAG, 실시간 인덱싱 |

### 설계 원칙

1. **분리된 관심사**: 메타데이터(Firestore), 파일(Storage), 벡터(ChromaDB)를 명확히 분리
2. **스케일러빌리티**: 각 시스템이 독립적으로 확장 가능
3. **일관성**: Firestore를 중심으로 모든 리소스 상태 관리
4. **보안**: 사용자별 데이터 격리, 접근 제어 규칙
5. **효율성**: 쿼리 패턴에 최적화된 인덱스 설계

---

## 데이터베이스 아키텍처

```
┌─────────────────────────────────────────────────────────────────┐
│                      Application Layer                          │
│  (FastAPI Backend + Streamlit Frontend)                         │
└────────────┬────────────────────┬────────────────┬──────────────┘
             │                    │                │
             │                    │                │
    ┌────────▼────────┐  ┌────────▼────────┐  ┌───▼──────────────┐
    │   Firestore     │  │ Firebase Storage│  │    ChromaDB      │
    │  (Metadata DB)  │  │  (File Storage) │  │  (Vector DB)     │
    ├─────────────────┤  ├─────────────────┤  ├──────────────────┤
    │ • users         │  │ • datasets/     │  │ • time_series_   │
    │ • datasets      │  │ • preprocessed/ │  │   patterns       │
    │ • preprocessed_ │  │ • models/       │  │ • preprocessing_ │
    │   datasets      │  │                 │  │   pipelines      │
    │ • finetuned_    │  │                 │  │ • business_      │
    │   models        │  │                 │  │   insights       │
    │ • agent_        │  │                 │  │ • anomaly_       │
    │   recommendations│ │                 │  │   patterns       │
    │ • training_jobs │  │                 │  │ • finetuned_     │
    │                 │  │                 │  │   models         │
    └─────────────────┘  └─────────────────┘  └──────────────────┘
```

### 데이터 연결 관계

```
User (users)
  │
  ├─► Dataset (datasets) ──► Firebase Storage: /datasets/{user_id}/{dataset_id}/
  │     │                     ChromaDB: time_series_patterns
  │     │
  │     ├─► Agent Recommendations (agent_recommendations)
  │     │     └─► ChromaDB: preprocessing_pipelines, business_insights
  │     │
  │     └─► Preprocessed Dataset (preprocessed_datasets)
  │           │
  │           ├─► Firebase Storage: /preprocessed/{user_id}/{preprocessed_dataset_id}/
  │           │
  │           └─► Fine-tuned Model (finetuned_models)
  │                 │
  │                 ├─► Training Job (training_jobs)
  │                 ├─► Firebase Storage: /models/{user_id}/{model_id}/
  │                 └─► ChromaDB: finetuned_models
  │
  └─► API Usage Tracking (within users collection)
```

---

## Firestore Collections

### 1. `users` Collection

사용자 계정 정보 및 인증 데이터

**문서 ID**: `{user_id}` (UUID)

**스키마**:

```typescript
{
  user_id: string,              // UUID (문서 ID와 동일)
  email: string,                // 이메일 (고유, 인덱스)
  hashed_password: string,      // bcrypt 해시
  organization?: string,        // 조직명 (옵션)

  // 메타데이터
  created_at: Timestamp,        // 계정 생성일
  updated_at: Timestamp,        // 마지막 업데이트
  last_login?: Timestamp,       // 마지막 로그인

  // 구독 정보 (선택사항)
  subscription_tier?: string,   // "free", "pro", "enterprise"
  subscription_expires_at?: Timestamp,

  // API 사용량 추적
  api_usage: {
    daily_requests: number,     // 오늘 API 요청 수
    last_reset: Timestamp,      // 마지막 리셋 시간
    total_datasets_uploaded: number,
    total_models_trained: number
  },

  // 설정
  preferences?: {
    default_rag_enabled: boolean,
    default_task_type?: string,
    notification_email?: boolean
  }
}
```

**인덱스**:
- `email` (ASC) - 로그인 쿼리
- `created_at` (DESC) - 최신 사용자 조회
- `subscription_tier` (ASC), `created_at` (DESC) - 구독별 사용자 목록

**예제**:
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "hashed_password": "$2b$12$...",
  "organization": "Acme Corp",
  "created_at": "2025-01-15T10:30:00Z",
  "updated_at": "2025-01-20T14:22:00Z",
  "last_login": "2025-01-20T14:22:00Z",
  "subscription_tier": "pro",
  "api_usage": {
    "daily_requests": 45,
    "last_reset": "2025-01-20T00:00:00Z",
    "total_datasets_uploaded": 12,
    "total_models_trained": 5
  },
  "preferences": {
    "default_rag_enabled": true
  }
}
```

---

### 2. `datasets` Collection

업로드된 원본 데이터셋 메타데이터

**문서 ID**: `{dataset_id}` (UUID)

**스키마**:

```typescript
{
  dataset_id: string,           // UUID (문서 ID와 동일)
  user_id: string,              // 소유자 (외래키, 인덱스)

  // 기본 정보
  name: string,                 // 데이터셋 이름
  description?: string,         // 설명
  domain: string,               // "finance", "healthcare", "retail", etc.
  frequency: string,            // "daily", "hourly", "minute", etc.

  // 파일 정보
  file_url: string,             // Firebase Storage URL
  file_name: string,            // 원본 파일명
  file_size: number,            // 바이트 단위
  file_type: string,            // "csv", "xlsx", "json"

  // 데이터 구조
  columns: string[],            // 컬럼명 목록
  date_column?: string,         // 날짜/시간 컬럼명
  target_column?: string,       // 타겟 컬럼명

  // 통계 정보
  basic_stats: {
    row_count: number,          // 행 수
    column_count: number,       // 열 수
    missing_ratio: number,      // 결측치 비율 (0.0~1.0)
    date_range?: {
      start: string,            // ISO 8601 문자열
      end: string
    },
    numeric_columns: number,    // 숫자형 컬럼 수
    categorical_columns: number // 범주형 컬럼 수
  },

  // 임베딩 (RAG용)
  embedding?: number[],         // 1536-dim (text-embedding-3-small)
  embedding_metadata?: {
    model: string,              // "text-embedding-3-small"
    generated_at: Timestamp
  },

  // 타임스탬프
  created_at: Timestamp,
  updated_at: Timestamp,

  // 상태
  status: string,               // "uploaded", "processing", "ready", "error"
  error_message?: string        // 에러 시 메시지
}
```

**인덱스**:
- `user_id` (ASC), `created_at` (DESC) - 사용자별 데이터셋 목록
- `domain` (ASC), `created_at` (DESC) - 도메인별 데이터셋
- `status` (ASC) - 상태별 필터링

**예제**:
```json
{
  "dataset_id": "a1b2c3d4-e5f6-4a1b-8c9d-0e1f2a3b4c5d",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Sales Data 2024",
  "description": "Monthly sales data for retail stores",
  "domain": "retail",
  "frequency": "daily",
  "file_url": "gs://timeseries-rag.appspot.com/datasets/550e8400.../sales_2024.csv",
  "file_name": "sales_2024.csv",
  "file_size": 1048576,
  "file_type": "csv",
  "columns": ["date", "store_id", "sales", "inventory", "promotions"],
  "date_column": "date",
  "target_column": "sales",
  "basic_stats": {
    "row_count": 10000,
    "column_count": 5,
    "missing_ratio": 0.02,
    "date_range": {
      "start": "2024-01-01T00:00:00Z",
      "end": "2024-12-31T23:59:59Z"
    },
    "numeric_columns": 3,
    "categorical_columns": 1
  },
  "embedding": [0.012, -0.034, 0.056, ...],
  "embedding_metadata": {
    "model": "text-embedding-3-small",
    "generated_at": "2025-01-15T10:35:00Z"
  },
  "created_at": "2025-01-15T10:30:00Z",
  "updated_at": "2025-01-15T10:35:00Z",
  "status": "ready"
}
```

---

### 3. `preprocessed_datasets` Collection

전처리된 데이터셋 메타데이터

**문서 ID**: `{preprocessed_dataset_id}` (UUID)

**스키마**:

```typescript
{
  preprocessed_dataset_id: string,  // UUID (문서 ID와 동일)
  user_id: string,                  // 소유자 (인덱스)
  original_dataset_id: string,      // 원본 데이터셋 ID (인덱스)

  // 기본 정보
  name: string,                     // 전처리 데이터셋 이름
  task_type: string,                // "forecasting", "anomaly_detection", "classification"

  // 전처리 파이프라인
  applied_pipelines: Array<{
    pipeline_id: string,            // 파이프라인 ID
    step_name: string,              // "normalize", "fill_missing", etc.
    parameters: object,             // 파이프라인별 파라미터
    execution_order: number         // 실행 순서
  }>,

  // 파일 정보
  file_url: string,                 // Firebase Storage URL
  file_size: number,

  // 통계 비교 (원본 vs 전처리)
  stats_comparison: {
    original: {
      row_count: number,
      missing_ratio: number
    },
    preprocessed: {
      row_count: number,
      missing_ratio: number
    },
    changes: {
      rows_added: number,
      rows_removed: number,
      missing_filled: number
    }
  },

  // 타임스탬프
  created_at: Timestamp,
  updated_at: Timestamp,

  // 상태
  status: string,                   // "processing", "completed", "failed"
  error_message?: string
}
```

**인덱스**:
- `user_id` (ASC), `created_at` (DESC)
- `original_dataset_id` (ASC)
- `task_type` (ASC), `created_at` (DESC)

**예제**:
```json
{
  "preprocessed_dataset_id": "b2c3d4e5-f6a7-4b2c-9d0e-1f2a3b4c5d6e",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "original_dataset_id": "a1b2c3d4-e5f6-4a1b-8c9d-0e1f2a3b4c5d",
  "name": "Sales Data 2024 - Preprocessed for Forecasting",
  "task_type": "forecasting",
  "applied_pipelines": [
    {
      "pipeline_id": "pipe-001",
      "step_name": "fill_missing",
      "parameters": {"method": "linear_interpolation"},
      "execution_order": 1
    },
    {
      "pipeline_id": "pipe-002",
      "step_name": "normalize",
      "parameters": {"method": "z_score"},
      "execution_order": 2
    }
  ],
  "file_url": "gs://timeseries-rag.../preprocessed/.../preprocessed_sales.csv",
  "file_size": 1100000,
  "stats_comparison": {
    "original": {
      "row_count": 10000,
      "missing_ratio": 0.02
    },
    "preprocessed": {
      "row_count": 10000,
      "missing_ratio": 0.0
    },
    "changes": {
      "rows_added": 0,
      "rows_removed": 0,
      "missing_filled": 200
    }
  },
  "created_at": "2025-01-16T09:20:00Z",
  "updated_at": "2025-01-16T09:25:00Z",
  "status": "completed"
}
```

---

### 4. `finetuned_models` Collection

Fine-tuned MOMENT 모델 메타데이터

**문서 ID**: `{model_id}` (UUID)

**스키마**:

```typescript
{
  model_id: string,                 // UUID (문서 ID와 동일)
  user_id: string,                  // 소유자 (인덱스)
  preprocessed_dataset_id: string,  // 전처리 데이터셋 ID (인덱스)

  // 기본 정보
  name: string,                     // 모델 이름
  task_type: string,                // "forecasting", "classification", "anomaly_detection"
  base_model: string,               // "AutonLab/MOMENT-1-base"

  // Task별 파라미터
  task_params: {
    forecast_horizon?: number,      // Forecasting: 예측 기간
    num_classes?: number,           // Classification: 클래스 수
    context_length?: number,        // 입력 시퀀스 길이
    custom_params?: object          // 태스크별 추가 파라미터
  },

  // 학습 설정
  training_config: {
    epochs: number,                 // 100 (고정)
    learning_rate: number,          // 1e-4
    batch_size: number,             // 8
    optimizer: string,              // "AdamW"
    gradient_checkpointing: boolean,
    freeze_encoder: boolean,
    freeze_embedder: boolean
  },

  // 학습 메트릭
  training_metrics: {
    final_train_loss: number,
    final_val_loss: number,
    best_epoch: number,
    training_time_seconds: number,

    // Task별 성능 메트릭
    performance: {
      // Forecasting
      mse?: number,
      mae?: number,
      rmse?: number,

      // Classification
      accuracy?: number,
      f1_score?: number,

      // Anomaly Detection
      precision?: number,
      recall?: number,
      auc?: number
    },

    // 에폭별 히스토리
    history: Array<{
      epoch: number,
      train_loss: number,
      val_loss: number,
      metrics?: object
    }>
  },

  // 모델 파일
  model_checkpoint_url: string,     // Firebase Storage URL
  model_size_mb: number,

  // 임베딩 (RAG용)
  embedding?: number[],             // 1536-dim
  embedding_metadata?: {
    model: string,
    generated_at: Timestamp
  },

  // 타임스탬프
  created_at: Timestamp,
  updated_at: Timestamp,
  completed_at?: Timestamp,

  // 상태
  status: string,                   // "pending", "training", "completed", "failed"
  error_message?: string
}
```

**인덱스**:
- `user_id` (ASC), `created_at` (DESC)
- `task_type` (ASC), `created_at` (DESC)
- `status` (ASC)
- `preprocessed_dataset_id` (ASC)

**예제**:
```json
{
  "model_id": "c3d4e5f6-a7b8-4c3d-0e1f-2a3b4c5d6e7f",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "preprocessed_dataset_id": "b2c3d4e5-f6a7-4b2c-9d0e-1f2a3b4c5d6e",
  "name": "Sales Forecasting Model - Q1 2025",
  "task_type": "forecasting",
  "base_model": "AutonLab/MOMENT-1-base",
  "task_params": {
    "forecast_horizon": 30,
    "context_length": 512
  },
  "training_config": {
    "epochs": 100,
    "learning_rate": 0.0001,
    "batch_size": 8,
    "optimizer": "AdamW",
    "gradient_checkpointing": true,
    "freeze_encoder": true,
    "freeze_embedder": true
  },
  "training_metrics": {
    "final_train_loss": 0.045,
    "final_val_loss": 0.052,
    "best_epoch": 87,
    "training_time_seconds": 3600,
    "performance": {
      "mse": 0.0023,
      "mae": 0.038,
      "rmse": 0.048
    },
    "history": [
      {"epoch": 1, "train_loss": 0.25, "val_loss": 0.28},
      {"epoch": 2, "train_loss": 0.18, "val_loss": 0.21},
      "..."
    ]
  },
  "model_checkpoint_url": "gs://timeseries-rag.../models/.../checkpoint_epoch_87.pt",
  "model_size_mb": 450.5,
  "embedding": [0.023, -0.045, 0.067, ...],
  "created_at": "2025-01-17T08:00:00Z",
  "updated_at": "2025-01-17T09:00:00Z",
  "completed_at": "2025-01-17T09:00:00Z",
  "status": "completed"
}
```

---

### 5. `agent_recommendations` Collection

AI 에이전트의 추천 결과 (Task, Insight, Preprocessing)

**문서 ID**: `{recommendation_id}` (UUID)

**스키마**:

```typescript
{
  recommendation_id: string,        // UUID (문서 ID와 동일)
  user_id: string,                  // 소유자 (인덱스)
  dataset_id: string,               // 데이터셋 ID (인덱스)

  // 에이전트 타입
  agent_type: string,               // "task", "insight", "preprocessing"

  // Task Recommendation (agent_type === "task")
  task_recommendation?: {
    recommended_tasks: string[],    // ["forecasting", "anomaly_detection"]
    reasoning: string,              // LLM 추론 과정
    confidence_scores: {
      [task_type: string]: number   // 0.0~1.0
    },
    rag_context: Array<{
      pattern_id: string,
      similarity_score: number,
      source: string
    }>
  },

  // Insight Recommendation (agent_type === "insight")
  insight_recommendation?: {
    task_type: string,              // "forecasting", etc.
    insights: Array<{
      insight_id: string,           // UUID
      category: string,             // "trend", "seasonality", "outlier"
      title: string,
      description: string,
      importance: string,           // "high", "medium", "low"
      validation_query?: string     // LLM이 생성한 검증 쿼리
    }>,
    reasoning: string,
    rag_context: Array<{
      insight_id: string,
      similarity_score: number
    }>
  },

  // Preprocessing Recommendation (agent_type === "preprocessing")
  preprocessing_recommendation?: {
    task_type: string,
    selected_insights: string[],    // insight_id 목록
    pipelines: Array<{
      pipeline_id: string,          // UUID
      step_name: string,            // "normalize", "fill_missing", etc.
      description: string,
      parameters: object,
      recommended_order: number,
      reasoning: string
    }>,
    rag_context: Array<{
      pipeline_id: string,
      similarity_score: number,
      success_rate?: number
    }>
  },

  // 공통 필드
  use_rag: boolean,                 // RAG 사용 여부
  llm_model: string,                // "gpt-4o"

  // 타임스탬프
  created_at: Timestamp,

  // 사용자 피드백 (선택사항)
  user_feedback?: {
    rating: number,                 // 1~5
    comment?: string,
    selected_items: string[],       // 사용자가 선택한 항목
    feedback_at: Timestamp
  }
}
```

**인덱스**:
- `user_id` (ASC), `created_at` (DESC)
- `dataset_id` (ASC), `agent_type` (ASC)
- `agent_type` (ASC), `created_at` (DESC)

**예제**:
```json
{
  "recommendation_id": "d4e5f6a7-b8c9-4d5e-1f2a-3b4c5d6e7f8a",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "dataset_id": "a1b2c3d4-e5f6-4a1b-8c9d-0e1f2a3b4c5d",
  "agent_type": "task",
  "task_recommendation": {
    "recommended_tasks": ["forecasting", "anomaly_detection"],
    "reasoning": "The dataset shows clear temporal patterns with daily frequency...",
    "confidence_scores": {
      "forecasting": 0.92,
      "anomaly_detection": 0.78,
      "classification": 0.45
    },
    "rag_context": [
      {
        "pattern_id": "pattern-123",
        "similarity_score": 0.89,
        "source": "time_series_patterns"
      }
    ]
  },
  "use_rag": true,
  "llm_model": "gpt-4o",
  "created_at": "2025-01-15T11:00:00Z"
}
```

---

### 6. `training_jobs` Collection

Fine-tuning 작업 진행 상태 추적

**문서 ID**: `{job_id}` (UUID)

**스키마**:

```typescript
{
  job_id: string,                   // UUID (문서 ID와 동일)
  user_id: string,                  // 소유자 (인덱스)
  model_id: string,                 // 모델 ID (인덱스)
  preprocessed_dataset_id: string,

  // 작업 정보
  task_type: string,                // "forecasting", etc.

  // 실시간 진행 상태
  status: string,                   // "pending", "training", "completed", "failed"
  progress: number,                 // 0~100
  current_epoch: number,
  total_epochs: number,             // 100

  // 실시간 메트릭
  current_metrics: {
    train_loss: number,
    val_loss: number,
    epoch_time_seconds: number,
    estimated_remaining_seconds: number
  },

  // GPU 리소스 정보
  gpu_info?: {
    device: string,                 // "cuda:0"
    gpu_name: string,               // "NVIDIA RTX 4070"
    memory_allocated_mb: number,
    memory_reserved_mb: number,
    utilization_percent: number
  },

  // 타임스탬프
  created_at: Timestamp,
  started_at?: Timestamp,
  completed_at?: Timestamp,
  updated_at: Timestamp,            // 마지막 진행 상태 업데이트

  // 에러 정보
  error_message?: string,
  error_traceback?: string
}
```

**인덱스**:
- `user_id` (ASC), `created_at` (DESC)
- `model_id` (ASC)
- `status` (ASC), `created_at` (DESC)

**예제**:
```json
{
  "job_id": "e5f6a7b8-c9d0-4e5f-2a3b-4c5d6e7f8a9b",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "model_id": "c3d4e5f6-a7b8-4c3d-0e1f-2a3b4c5d6e7f",
  "preprocessed_dataset_id": "b2c3d4e5-f6a7-4b2c-9d0e-1f2a3b4c5d6e",
  "task_type": "forecasting",
  "status": "training",
  "progress": 65,
  "current_epoch": 65,
  "total_epochs": 100,
  "current_metrics": {
    "train_loss": 0.068,
    "val_loss": 0.075,
    "epoch_time_seconds": 36,
    "estimated_remaining_seconds": 1260
  },
  "gpu_info": {
    "device": "cuda:0",
    "gpu_name": "NVIDIA RTX 4070",
    "memory_allocated_mb": 8500,
    "memory_reserved_mb": 9200,
    "utilization_percent": 92
  },
  "created_at": "2025-01-17T08:00:00Z",
  "started_at": "2025-01-17T08:01:00Z",
  "updated_at": "2025-01-17T08:40:00Z"
}
```

---

### 7. Deprecated Collections

다음 컬렉션들은 이전 버전에서 사용되었으나 현재는 사용되지 않습니다:

- **`analysis_sessions`**: 분석 세션 추적 (v1.x)
- **`insights`**: 인사이트 저장 (v1.x, 현재는 `agent_recommendations`에 통합)

---

## Firebase Storage 구조

Firebase Storage는 대용량 파일(데이터셋, 전처리 데이터, 모델 체크포인트)을 저장합니다.

### 디렉토리 구조

```
gs://timeseries-rag-platform.appspot.com/
│
├── datasets/                           # 원본 데이터셋
│   └── {user_id}/
│       └── {dataset_id}/
│           ├── original.csv            # 원본 파일
│           ├── metadata.json           # 추가 메타데이터 (옵션)
│           └── preview.png             # 데이터 미리보기 이미지 (옵션)
│
├── preprocessed/                       # 전처리된 데이터셋
│   └── {user_id}/
│       └── {preprocessed_dataset_id}/
│           ├── preprocessed.csv        # 전처리 데이터
│           ├── pipeline_config.json    # 전처리 파이프라인 설정
│           └── comparison.json         # 원본 vs 전처리 비교 통계
│
└── models/                             # Fine-tuned 모델
    └── {user_id}/
        └── {model_id}/
            ├── checkpoint_epoch_87.pt  # 최고 성능 체크포인트
            ├── final_model.pt          # 최종 모델
            ├── training_config.json    # 학습 설정
            ├── training_history.json   # 에폭별 메트릭
            └── model_card.md           # 모델 카드 (옵션)
```

### 접근 제어 규칙

Firebase Storage Security Rules:

```javascript
rules_version = '2';
service firebase.storage {
  match /b/{bucket}/o {
    // 인증된 사용자만 접근 가능
    match /{allPaths=**} {
      allow read, write: if request.auth != null;
    }

    // 데이터셋: 소유자만 읽기/쓰기
    match /datasets/{userId}/{datasetId}/{allPaths=**} {
      allow read, write: if request.auth.uid == userId;
    }

    // 전처리 데이터: 소유자만 읽기/쓰기
    match /preprocessed/{userId}/{preprocessedId}/{allPaths=**} {
      allow read, write: if request.auth.uid == userId;
    }

    // 모델: 소유자만 읽기/쓰기
    match /models/{userId}/{modelId}/{allPaths=**} {
      allow read, write: if request.auth.uid == userId;
    }
  }
}
```

### 파일 명명 규칙

| 파일 타입 | 명명 규칙 | 예시 |
|----------|----------|------|
| 원본 데이터셋 | `original.{ext}` | `original.csv` |
| 전처리 데이터 | `preprocessed.{ext}` | `preprocessed.csv` |
| 모델 체크포인트 | `checkpoint_epoch_{epoch}.pt` | `checkpoint_epoch_87.pt` |
| 최종 모델 | `final_model.pt` | `final_model.pt` |
| 설정 파일 | `{config_type}_config.json` | `training_config.json` |

---

## ChromaDB Collections

ChromaDB는 RAG(Retrieval-Augmented Generation)를 위한 벡터 검색을 제공합니다.

### Collection 개요

| Collection | 문서 수 (예상) | 임베딩 차원 | 용도 |
|------------|---------------|------------|------|
| `time_series_patterns` | ~150 | 1536 | 시계열 패턴 검색 (Task 추천) |
| `preprocessing_pipelines` | ~85 | 1536 | 전처리 파이프라인 추천 |
| `business_insights` | ~120 | 1536 | 비즈니스 인사이트 추천 |
| `anomaly_patterns` | ~60 | 1536 | 이상 패턴 검색 |
| `finetuned_models` | ~45 | 1536 | 유사 모델 검색 |

### 1. `time_series_patterns` Collection

시계열 데이터 패턴을 저장하여 Task 추천에 활용

**메타데이터 스키마**:

```typescript
{
  pattern_id: string,               // UUID
  dataset_id?: string,              // 연결된 데이터셋 (사용자 업로드 시)

  // 패턴 정보
  domain: string,                   // "finance", "healthcare", etc.
  frequency: string,                // "daily", "hourly", etc.
  pattern_type: string,             // "trend", "seasonality", "cyclical"

  // 데이터 특성
  characteristics: {
    row_count: number,
    column_count: number,
    missing_ratio: number,
    seasonality_detected: boolean,
    trend_detected: boolean,
    stationarity: boolean
  },

  // 성공 사례
  successful_tasks: string[],       // ["forecasting", "anomaly_detection"]
  task_performance: {
    [task_type: string]: {
      mse?: number,
      accuracy?: number,
      success_rate: number          // 0.0~1.0
    }
  },

  // 텍스트 설명 (임베딩 소스)
  description: string,              // LLM이 생성한 패턴 설명

  // 메타데이터
  source: string,                   // "user_upload", "seed_data", "external"
  created_at: string,               // ISO 8601
  updated_at: string
}
```

**임베딩 소스**:
```
description + JSON.stringify(characteristics) + domain + frequency
```

**예제 문서**:
```json
{
  "id": "pattern-001",
  "embedding": [0.012, -0.034, 0.056, ...],
  "metadata": {
    "pattern_id": "pattern-001",
    "domain": "finance",
    "frequency": "daily",
    "pattern_type": "trend_seasonality",
    "characteristics": {
      "row_count": 10000,
      "column_count": 5,
      "missing_ratio": 0.02,
      "seasonality_detected": true,
      "trend_detected": true,
      "stationarity": false
    },
    "successful_tasks": ["forecasting", "anomaly_detection"],
    "task_performance": {
      "forecasting": {
        "mse": 0.0023,
        "success_rate": 0.92
      }
    },
    "description": "Daily financial time series with strong weekly seasonality...",
    "source": "user_upload",
    "created_at": "2025-01-15T10:35:00Z"
  }
}
```

---

### 2. `preprocessing_pipelines` Collection

전처리 파이프라인 추천을 위한 컬렉션

**메타데이터 스키마**:

```typescript
{
  pipeline_id: string,              // UUID

  // 파이프라인 정보
  step_name: string,                // "normalize", "fill_missing", etc.
  description: string,

  // 적용 조건
  applicable_to: {
    task_types: string[],           // ["forecasting", "classification"]
    data_conditions: {
      missing_ratio_range?: [number, number],
      row_count_range?: [number, number],
      requires_normalization?: boolean
    }
  },

  // 파라미터
  default_parameters: object,
  parameter_options: Array<{
    param_name: string,
    param_type: string,
    default_value: any,
    description: string
  }>,

  // 성능 통계
  usage_stats: {
    total_uses: number,
    success_rate: number,            // 0.0~1.0
    average_improvement: number      // 성능 개선율
  },

  // 종속성
  requires_pipelines?: string[],    // 선행 파이프라인
  conflicts_with?: string[],        // 충돌 파이프라인

  // 메타데이터
  source: string,
  created_at: string,
  updated_at: string
}
```

**임베딩 소스**:
```
step_name + description + JSON.stringify(applicable_to)
```

**예제 문서**:
```json
{
  "id": "pipeline-001",
  "embedding": [0.023, -0.045, 0.067, ...],
  "metadata": {
    "pipeline_id": "pipeline-001",
    "step_name": "fill_missing",
    "description": "Fill missing values using linear interpolation for time series data",
    "applicable_to": {
      "task_types": ["forecasting", "classification"],
      "data_conditions": {
        "missing_ratio_range": [0.01, 0.3]
      }
    },
    "default_parameters": {
      "method": "linear_interpolation",
      "limit": null
    },
    "usage_stats": {
      "total_uses": 450,
      "success_rate": 0.87,
      "average_improvement": 0.12
    },
    "source": "seed_data",
    "created_at": "2025-01-01T00:00:00Z"
  }
}
```

---

### 3. `business_insights` Collection

비즈니스 인사이트 추천을 위한 컬렉션

**메타데이터 스키마**:

```typescript
{
  insight_id: string,               // UUID

  // 인사이트 정보
  category: string,                 // "trend", "seasonality", "outlier", "correlation"
  title: string,
  description: string,

  // 적용 조건
  applicable_to: {
    domains: string[],              // ["finance", "retail"]
    task_types: string[],
    data_characteristics: {
      requires_seasonality?: boolean,
      requires_trend?: boolean,
      min_row_count?: number
    }
  },

  // 검증 방법
  validation_method: string,        // "statistical_test", "model_prediction", "visual"
  validation_query?: string,        // LLM이 생성하는 검증용 쿼리

  // 중요도
  importance: string,               // "high", "medium", "low"

  // 사용 통계
  usage_stats: {
    total_uses: number,
    user_rating_avg: number,        // 1.0~5.0
    validation_success_rate: number
  },

  // 메타데이터
  source: string,
  created_at: string,
  updated_at: string
}
```

**임베딩 소스**:
```
category + title + description + JSON.stringify(applicable_to)
```

**예제 문서**:
```json
{
  "id": "insight-001",
  "embedding": [0.034, -0.056, 0.078, ...],
  "metadata": {
    "insight_id": "insight-001",
    "category": "seasonality",
    "title": "Weekly sales pattern detected",
    "description": "Strong weekly seasonality with peaks on weekends, suitable for SARIMA modeling",
    "applicable_to": {
      "domains": ["retail", "ecommerce"],
      "task_types": ["forecasting"],
      "data_characteristics": {
        "requires_seasonality": true,
        "min_row_count": 100
      }
    },
    "validation_method": "statistical_test",
    "validation_query": "Test for weekly seasonality using autocorrelation",
    "importance": "high",
    "usage_stats": {
      "total_uses": 320,
      "user_rating_avg": 4.5,
      "validation_success_rate": 0.89
    },
    "source": "seed_data",
    "created_at": "2025-01-01T00:00:00Z"
  }
}
```

---

### 4. `anomaly_patterns` Collection

이상 패턴 검색을 위한 컬렉션

**메타데이터 스키마**:

```typescript
{
  anomaly_id: string,               // UUID

  // 이상 패턴 정보
  anomaly_type: string,             // "point", "contextual", "collective"
  description: string,

  // 탐지 방법
  detection_methods: string[],      // ["z_score", "isolation_forest", "lstm_autoencoder"]
  recommended_threshold: number,

  // 적용 조건
  applicable_to: {
    domains: string[],
    data_characteristics: {
      frequency?: string,
      min_row_count?: number
    }
  },

  // 성능 통계
  performance: {
    precision: number,
    recall: number,
    f1_score: number,
    false_positive_rate: number
  },

  // 메타데이터
  source: string,
  created_at: string
}
```

---

### 5. `finetuned_models` Collection

유사 모델 검색을 위한 컬렉션 (Firestore 모델의 벡터 복제)

**메타데이터 스키마**:

```typescript
{
  model_id: string,                 // UUID (Firestore model_id와 동일)
  user_id: string,

  // 모델 정보
  name: string,
  task_type: string,

  // 데이터 특성
  dataset_characteristics: {
    domain: string,
    frequency: string,
    row_count: number,
    column_count: number
  },

  // 성능 메트릭
  performance: {
    mse?: number,
    mae?: number,
    accuracy?: number,
    f1_score?: number
  },

  // 학습 정보
  training_config: {
    epochs: number,
    learning_rate: number
  },

  // 메타데이터
  created_at: string,
  firestore_doc_id: string          // Firestore 문서 참조
}
```

**임베딩 소스**:
```
name + task_type + JSON.stringify(dataset_characteristics) + domain
```

---

## ER Diagram

Firestore 컬렉션 간의 관계를 나타내는 ER 다이어그램:

```
┌──────────────────────┐
│       users          │
│──────────────────────│
│ user_id (PK)         │
│ email (UNIQUE)       │
│ hashed_password      │
│ organization         │
│ created_at           │
│ api_usage            │
└──────┬───────────────┘
       │
       │ 1:N
       ├─────────────────────────────────────────────────────┐
       │                                                     │
       │                                                     │
┌──────▼────────────────┐                       ┌───────────▼──────────────┐
│     datasets          │                       │  agent_recommendations   │
│───────────────────────│                       │──────────────────────────│
│ dataset_id (PK)       │                       │ recommendation_id (PK)   │
│ user_id (FK)          │◄──────────────────────┤ user_id (FK)             │
│ name                  │           1:N         │ dataset_id (FK)          │
│ domain                │                       │ agent_type               │
│ frequency             │                       │ task_recommendation      │
│ file_url              │                       │ insight_recommendation   │
│ columns               │                       │ preprocessing_rec        │
│ basic_stats           │                       └──────────────────────────┘
│ embedding             │
└──────┬────────────────┘
       │
       │ 1:N
       │
┌──────▼───────────────────┐
│ preprocessed_datasets    │
│──────────────────────────│
│ preprocessed_dataset_id  │
│   (PK)                   │
│ user_id (FK)             │
│ original_dataset_id (FK) │
│ task_type                │
│ applied_pipelines        │
│ file_url                 │
│ stats_comparison         │
└──────┬───────────────────┘
       │
       │ 1:N
       │
┌──────▼──────────────┐
│  finetuned_models   │
│─────────────────────│
│ model_id (PK)       │
│ user_id (FK)        │
│ preprocessed_       │
│   dataset_id (FK)   │
│ task_type           │
│ task_params         │
│ training_config     │
│ training_metrics    │
│ model_checkpoint_url│
│ embedding           │
└──────┬──────────────┘
       │
       │ 1:1
       │
┌──────▼──────────────┐
│   training_jobs     │
│─────────────────────│
│ job_id (PK)         │
│ user_id (FK)        │
│ model_id (FK)       │
│ preprocessed_       │
│   dataset_id (FK)   │
│ status              │
│ progress            │
│ current_epoch       │
│ current_metrics     │
│ gpu_info            │
└─────────────────────┘
```

**관계 설명**:

1. **users → datasets (1:N)**: 한 사용자가 여러 데이터셋 업로드
2. **users → agent_recommendations (1:N)**: 한 사용자가 여러 추천 받음
3. **datasets → agent_recommendations (1:N)**: 한 데이터셋에 대해 여러 추천
4. **datasets → preprocessed_datasets (1:N)**: 한 데이터셋을 여러 방식으로 전처리 가능
5. **preprocessed_datasets → finetuned_models (1:N)**: 한 전처리 데이터로 여러 모델 학습 가능
6. **finetuned_models → training_jobs (1:1)**: 한 모델당 하나의 학습 작업

---

## 인덱싱 전략

### Firestore 복합 인덱스

Firestore는 단일 필드 인덱스를 자동 생성하지만, 복합 쿼리를 위해서는 수동 인덱스 생성이 필요합니다.

**필수 복합 인덱스**:

```yaml
# firestore.indexes.json

indexes:
  # 사용자별 데이터셋 목록 (최신순)
  - collectionGroup: datasets
    queryScope: COLLECTION
    fields:
      - fieldPath: user_id
        order: ASCENDING
      - fieldPath: created_at
        order: DESCENDING

  # 도메인별 데이터셋 목록 (최신순)
  - collectionGroup: datasets
    queryScope: COLLECTION
    fields:
      - fieldPath: domain
        order: ASCENDING
      - fieldPath: created_at
        order: DESCENDING

  # 사용자별 모델 목록 (최신순)
  - collectionGroup: finetuned_models
    queryScope: COLLECTION
    fields:
      - fieldPath: user_id
        order: ASCENDING
      - fieldPath: created_at
        order: DESCENDING

  # 태스크 타입별 모델 목록 (최신순)
  - collectionGroup: finetuned_models
    queryScope: COLLECTION
    fields:
      - fieldPath: task_type
        order: ASCENDING
      - fieldPath: created_at
        order: DESCENDING

  # 사용자별 학습 작업 상태 조회
  - collectionGroup: training_jobs
    queryScope: COLLECTION
    fields:
      - fieldPath: user_id
        order: ASCENDING
      - fieldPath: status
        order: ASCENDING
      - fieldPath: created_at
        order: DESCENDING

  # 데이터셋별 에이전트 추천 조회
  - collectionGroup: agent_recommendations
    queryScope: COLLECTION
    fields:
      - fieldPath: dataset_id
        order: ASCENDING
      - fieldPath: agent_type
        order: ASCENDING
```

### ChromaDB 인덱싱

ChromaDB는 자동으로 HNSW(Hierarchical Navigable Small World) 인덱스를 생성합니다.

**설정**:
```python
# backend/app/services/rag_service.py

collection = chromadb_client.get_or_create_collection(
    name="time_series_patterns",
    embedding_function=None,  # 수동 임베딩
    metadata={
        "hnsw:space": "cosine",           # 코사인 유사도
        "hnsw:construction_ef": 200,      # 인덱스 구축 품질
        "hnsw:search_ef": 100,            # 검색 품질
        "hnsw:M": 16                      # 연결 수 (메모리 vs 속도)
    }
)
```

---

## 데이터 흐름

### 1. 데이터셋 업로드 흐름

```
User Upload (CSV/Excel/JSON)
    │
    ├─► Firebase Storage: /datasets/{user_id}/{dataset_id}/original.csv
    │
    ├─► Firestore: datasets 컬렉션에 메타데이터 저장
    │     └─ basic_stats 계산 (row_count, missing_ratio, etc.)
    │
    └─► ChromaDB: time_series_patterns 컬렉션에 임베딩 저장
          └─ 임베딩 소스: domain + frequency + description + stats
```

### 2. AI 에이전트 추천 흐름

```
User selects dataset
    │
    ├─► Task Recommendation Agent
    │     ├─ ChromaDB: time_series_patterns 검색 (RAG)
    │     ├─ LLM (GPT-4o): 추천 태스크 생성
    │     └─ Firestore: agent_recommendations 저장
    │
    ├─► Insight Recommendation Agent
    │     ├─ ChromaDB: business_insights 검색 (RAG)
    │     ├─ LLM (GPT-4o): 1-3개 인사이트 생성
    │     └─ Firestore: agent_recommendations 저장
    │
    └─► Preprocessing Recommendation Agent
          ├─ ChromaDB: preprocessing_pipelines 검색 (RAG)
          ├─ LLM (GPT-4o): 파이프라인 조합 생성
          └─ Firestore: agent_recommendations 저장
```

### 3. Fine-tuning 흐름

```
User approves preprocessing
    │
    ├─► Preprocessing Execution
    │     ├─ 원본 데이터 로드 (Firebase Storage)
    │     ├─ 파이프라인 적용 (10단계)
    │     ├─ Firebase Storage: /preprocessed/{user_id}/...
    │     └─ Firestore: preprocessed_datasets 저장
    │
    └─► Fine-tuning Job Start
          ├─ Firestore: training_jobs 생성 (status: pending)
          ├─ Firestore: finetuned_models 생성 (status: training)
          │
          ├─► GPU Training Loop (100 epochs)
          │     ├─ Firestore: training_jobs 업데이트 (progress, metrics)
          │     └─ 체크포인트 저장 (Firebase Storage)
          │
          ├─► Training Complete
          │     ├─ Firestore: finetuned_models 업데이트 (status: completed)
          │     ├─ Firestore: training_jobs 업데이트 (status: completed)
          │     ├─ Firebase Storage: 최종 모델 저장
          │     └─ ChromaDB: finetuned_models 임베딩 저장
          │
          └─► Model Ready for Inference
```

### 4. 인사이트 검증 흐름

```
User selects insight to validate
    │
    ├─► Model Inference
    │     ├─ Firestore: finetuned_models 조회
    │     ├─ Firebase Storage: 모델 체크포인트 로드
    │     ├─ MOMENT 모델: 예측 수행
    │     └─ 예측 결과 생성
    │
    └─► LLM Dashboard Generation
          ├─ LLM (GPT-4o): 예측 결과 분석
          ├─ 대시보드 JSON 생성 (summary, analysis, chart_config)
          └─ Frontend: Plotly 차트 렌더링
```

---

## 백업 및 복구

### Firestore 백업

**자동 백업** (Firebase Console 설정):
- 일일 자동 백업 활성화
- 보관 기간: 30일
- 백업 위치: `gs://timeseries-rag-backup/firestore/`

**수동 백업** (gcloud CLI):
```bash
gcloud firestore export gs://timeseries-rag-backup/firestore/manual-$(date +%Y%m%d)
```

**복구**:
```bash
gcloud firestore import gs://timeseries-rag-backup/firestore/manual-20250126
```

### Firebase Storage 백업

**자동 백업** (Cloud Scheduler + Cloud Functions):
- 주간 자동 백업 (매주 일요일 03:00 UTC)
- gsutil을 사용한 증분 백업
- 백업 위치: `gs://timeseries-rag-backup/storage/`

**수동 백업**:
```bash
gsutil -m rsync -r gs://timeseries-rag-platform.appspot.com/ \
                  gs://timeseries-rag-backup/storage/manual-$(date +%Y%m%d)/
```

### ChromaDB 백업

**수동 백업** (로컬 persistent 모드):
```bash
# ChromaDB 데이터 디렉토리 전체 백업
tar -czf chromadb-backup-$(date +%Y%m%d).tar.gz ./data/chromadb/
```

**Docker Volume 백업**:
```bash
docker run --rm \
  -v timeseries-rag-platform_chroma_data:/data \
  -v $(pwd)/backups:/backup \
  alpine tar -czf /backup/chromadb-$(date +%Y%m%d).tar.gz -C /data .
```

**복구**:
```bash
# Docker Volume 복구
docker run --rm \
  -v timeseries-rag-platform_chroma_data:/data \
  -v $(pwd)/backups:/backup \
  alpine sh -c "cd /data && tar -xzf /backup/chromadb-20250126.tar.gz"
```

### 백업 스케줄

| 시스템 | 백업 주기 | 보관 기간 | 방법 |
|--------|----------|----------|------|
| Firestore | 일일 | 30일 | 자동 (Firebase) |
| Firebase Storage | 주간 | 90일 | 자동 (Cloud Scheduler) |
| ChromaDB | 주간 | 30일 | 수동 (Docker Volume) |

---

## 마무리

이 문서는 시계열 RAG 분석 플랫폼의 데이터베이스 스키마 설계를 상세히 설명합니다.

**관련 문서**:
- [ARCHITECTURE.md](../ARCHITECTURE.md): 시스템 아키텍처
- [API_REFERENCE.md](./API_REFERENCE.md): API 명세서
- [INTERFACES.md](./INTERFACES.md): 컴포넌트 간 인터페이스

**업데이트 이력**:
- 2025-10-26 (v2.2.0): 초기 작성 완료

**문의**:
데이터베이스 스키마 관련 질문은 백엔드 개발팀에 문의하세요.
