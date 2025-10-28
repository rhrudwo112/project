# Component Interfaces

**시계열 RAG 분석 플랫폼의 컴포넌트 간 인터페이스 정의 문서**

버전: 2.2.0
최종 수정: 2025-10-26

---

## 목차

1. [개요](#개요)
2. [Frontend ↔ Backend 인터페이스](#frontend--backend-인터페이스)
3. [Backend 서비스 인터페이스](#backend-서비스-인터페이스)
4. [Backend ↔ Storage 인터페이스](#backend--storage-인터페이스)
5. [DTO 및 스키마 매핑](#dto-및-스키마-매핑)
6. [이벤트 및 콜백 인터페이스](#이벤트-및-콜백-인터페이스)
7. [에러 핸들링 인터페이스](#에러-핸들링-인터페이스)

---

## 개요

이 문서는 시계열 RAG 분석 플랫폼의 모든 컴포넌트 간 인터페이스를 정의합니다.

### 인터페이스 계층 구조

```
┌────────────────────────────────────────────────────────────┐
│                    Frontend (Streamlit)                    │
│                    APIClient (Python)                      │
└────────────────────┬───────────────────────────────────────┘
                     │ HTTP/JSON (REST API)
                     │
┌────────────────────▼───────────────────────────────────────┐
│                  Backend (FastAPI)                         │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              API Router Layer                        │  │
│  │  (Auth, Data, Agents, Preprocessing, Models, RAG)   │  │
│  └────────┬─────────────────────────────────────────────┘  │
│           │                                                 │
│  ┌────────▼─────────────────────────────────────────────┐  │
│  │            Service Layer                             │  │
│  │  - FirebaseService                                   │  │
│  │  - EmbeddingService                                  │  │
│  │  - RAGService                                        │  │
│  │  - LLMService                                        │  │
│  │  - PreprocessingService                              │  │
│  │  - MOMENTService                                     │  │
│  │  - FineTuningService                                 │  │
│  │  - VisualizationService                              │  │
│  │  - AI Agents (Task, Insight, Preprocessing)         │  │
│  └────────┬─────────────────────────────────────────────┘  │
└───────────┼─────────────────────────────────────────────────┘
            │
            │ Python SDK / API
            │
┌───────────▼───────────────┬─────────────────┬──────────────┐
│   Firebase (Firestore)    │ Firebase Storage│  ChromaDB    │
│   - Metadata              │ - Files         │  - Vectors   │
└───────────────────────────┴─────────────────┴──────────────┘
```

### 인터페이스 원칙

1. **명확한 계약**: 모든 인터페이스는 입력/출력 타입이 명확하게 정의됨
2. **일관성**: 유사한 작업은 유사한 인터페이스 패턴 사용
3. **버전 관리**: API 엔드포인트는 `/api/v1` 프리픽스로 버전 관리
4. **에러 처리**: 표준화된 에러 응답 형식
5. **비동기 지원**: 장시간 작업(Fine-tuning 등)은 Job 패턴 사용

---

## Frontend ↔ Backend 인터페이스

Frontend는 `APIClient` 클래스를 통해 Backend와 통신합니다.

### APIClient 클래스

**위치**: `frontend/utils/api_client.py`

```python
class APIClient:
    """백엔드 API 클라이언트"""

    def __init__(self, base_url: Optional[str] = None):
        """
        Args:
            base_url: 백엔드 서버 URL (기본값: http://localhost:8000)
        """
        self.base_url = base_url or os.getenv("BACKEND_URL", "http://localhost:8000")
        self.timeout = 30  # 기본 타임아웃 30초

    def _get_headers(self) -> Dict[str, str]:
        """인증 헤더 생성 (JWT Bearer Token)"""

    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        """응답 처리 및 에러 핸들링"""
```

### 표준 응답 형식

모든 API 응답은 다음 형식을 따릅니다:

**성공 응답**:
```python
{
    "success": True,
    "data": {...},           # 실제 응답 데이터
    "status_code": 200       # HTTP 상태 코드
}
```

**에러 응답**:
```python
{
    "success": False,
    "error": "에러 메시지",
    "status_code": 400,      # HTTP 상태 코드
    "data": {...}            # 추가 에러 정보 (optional)
}
```

### 1. 인증 인터페이스

#### 회원가입

**Frontend Method**:
```python
def register(
    self,
    email: str,
    password: str,
    organization: Optional[str] = None
) -> Dict[str, Any]:
    """회원가입"""
```

**Backend Endpoint**:
```
POST /api/v1/auth/register
Content-Type: application/json

Request Body:
{
    "email": "user@example.com",
    "password": "securepassword",
    "organization": "Acme Corp"  // optional
}

Response (201 Created):
{
    "access_token": "eyJ...",
    "token_type": "bearer",
    "user": {
        "user_id": "uuid",
        "email": "user@example.com",
        "organization": "Acme Corp",
        "created_at": "2025-01-15T10:30:00Z"
    }
}
```

#### 로그인

**Frontend Method**:
```python
def login(self, email: str, password: str) -> Dict[str, Any]:
    """로그인"""
```

**Backend Endpoint**:
```
POST /api/v1/auth/login
Content-Type: application/json

Request Body:
{
    "email": "user@example.com",
    "password": "securepassword"
}

Response (200 OK):
{
    "access_token": "eyJ...",
    "token_type": "bearer",
    "user": {
        "user_id": "uuid",
        "email": "user@example.com"
    }
}
```

#### 사용자 정보 조회

**Frontend Method**:
```python
def get_user_info(self) -> Dict[str, Any]:
    """현재 로그인한 사용자 정보 조회"""
```

**Backend Endpoint**:
```
GET /api/v1/auth/me
Authorization: Bearer {access_token}

Response (200 OK):
{
    "user_id": "uuid",
    "email": "user@example.com",
    "organization": "Acme Corp",
    "created_at": "2025-01-15T10:30:00Z",
    "api_usage": {
        "daily_requests": 45,
        "total_datasets_uploaded": 12
    }
}
```

---

### 2. 데이터 관리 인터페이스

#### 데이터셋 업로드

**Frontend Method**:
```python
def upload_dataset(
    self,
    file,                    # Streamlit UploadedFile
    metadata: Dict[str, Any]
) -> Dict[str, Any]:
    """데이터셋 업로드"""
```

**Backend Endpoint**:
```
POST /api/v1/data/upload
Content-Type: multipart/form-data
Authorization: Bearer {access_token}

Request (multipart/form-data):
- file: <binary file data>
- name: "Sales Data 2024"
- domain: "retail"
- frequency: "daily"
- description: "Monthly sales data"  // optional
- date_column: "date"                // optional
- target_column: "sales"             // optional

Response (200 OK):
{
    "dataset_id": "uuid",
    "file_url": "gs://...",
    "basic_stats": {
        "rows": 10000,
        "columns": 5,
        "missing_ratio": 0.02,
        "date_range": {
            "start": "2024-01-01T00:00:00Z",
            "end": "2024-12-31T23:59:59Z"
        }
    },
    "status": "ready"
}
```

#### 데이터셋 목록 조회

**Frontend Method**:
```python
def list_datasets(
    self,
    limit: int = 100,
    offset: int = 0
) -> Dict[str, Any]:
    """데이터셋 목록 조회"""
```

**Backend Endpoint**:
```
GET /api/v1/data/?limit=100&offset=0
Authorization: Bearer {access_token}

Response (200 OK):
[
    {
        "dataset_id": "uuid",
        "name": "Sales Data 2024",
        "domain": "retail",
        "frequency": "daily",
        "row_count": 10000,
        "column_count": 5,
        "created_at": "2025-01-15T10:30:00Z",
        "status": "ready"
    },
    ...
]
```

#### 데이터셋 상세 조회

**Frontend Method**:
```python
def get_dataset(self, dataset_id: str) -> Dict[str, Any]:
    """데이터셋 상세 정보 조회"""
```

**Backend Endpoint**:
```
GET /api/v1/data/{dataset_id}
Authorization: Bearer {access_token}

Response (200 OK):
{
    "dataset_id": "uuid",
    "name": "Sales Data 2024",
    "domain": "retail",
    "frequency": "daily",
    "columns": ["date", "store_id", "sales", "inventory"],
    "basic_stats": {
        "row_count": 10000,
        "column_count": 5,
        "missing_ratio": 0.02
    },
    "file_url": "gs://...",
    "created_at": "2025-01-15T10:30:00Z"
}
```

#### 데이터셋 삭제

**Frontend Method**:
```python
def delete_dataset(self, dataset_id: str) -> Dict[str, Any]:
    """데이터셋 삭제"""
```

**Backend Endpoint**:
```
DELETE /api/v1/data/{dataset_id}
Authorization: Bearer {access_token}

Response (204 No Content):
{
    "success": True,
    "data": null,
    "status_code": 204
}
```

---

### 3. AI 에이전트 인터페이스

#### Task 추천

**Frontend Method**:
```python
def recommend_task(
    self,
    dataset_id: str,
    use_rag: bool = True
) -> Dict[str, Any]:
    """분석 태스크 추천"""
```

**Backend Endpoint**:
```
POST /api/v1/agents/recommend-task
Content-Type: application/json
Authorization: Bearer {access_token}

Request Body:
{
    "dataset_id": "uuid",
    "use_rag": true
}

Response (200 OK):
{
    "recommended_tasks": ["forecasting", "anomaly_detection"],
    "reasoning": "데이터는 일별 시계열 패턴을 보이며...",
    "confidence_scores": {
        "forecasting": 0.92,
        "anomaly_detection": 0.78,
        "classification": 0.45
    },
    "rag_context": [
        {
            "pattern_id": "pattern-123",
            "similarity_score": 0.89,
            "description": "Similar retail sales pattern..."
        }
    ]
}
```

#### Insight 추천

**Frontend Method**:
```python
def recommend_insights(
    self,
    dataset_id: str,
    task_type: str,
    use_rag: bool = True
) -> Dict[str, Any]:
    """인사이트 추천"""
```

**Backend Endpoint**:
```
POST /api/v1/agents/recommend-insights
Content-Type: application/json
Authorization: Bearer {access_token}

Request Body:
{
    "dataset_id": "uuid",
    "task_type": "forecasting",
    "use_rag": true
}

Response (200 OK):
{
    "insights": [
        {
            "insight_id": "uuid",
            "category": "seasonality",
            "title": "Weekly sales pattern detected",
            "description": "Strong weekly seasonality with peaks on weekends",
            "importance": "high",
            "validation_query": "Test for weekly seasonality using autocorrelation"
        },
        {
            "insight_id": "uuid",
            "category": "trend",
            "title": "Upward trend in Q4",
            "description": "Sales show consistent upward trend in Q4",
            "importance": "medium"
        }
    ],
    "reasoning": "Based on statistical analysis and RAG context...",
    "rag_context": [...]
}
```

#### Preprocessing 추천

**Frontend Method**:
```python
def recommend_preprocessing(
    self,
    dataset_id: str,
    task_type: str,
    selected_insights: List[str],
    use_rag: bool = True
) -> Dict[str, Any]:
    """전처리 파이프라인 추천"""
```

**Backend Endpoint**:
```
POST /api/v1/agents/recommend-preprocessing
Content-Type: application/json
Authorization: Bearer {access_token}

Request Body:
{
    "dataset_id": "uuid",
    "task_type": "forecasting",
    "selected_insights": ["insight-uuid-1", "insight-uuid-2"],
    "use_rag": true
}

Response (200 OK):
{
    "pipelines": [
        {
            "pipeline_id": "uuid",
            "step_name": "fill_missing",
            "description": "Linear interpolation for missing values",
            "parameters": {
                "method": "linear_interpolation"
            },
            "recommended_order": 1,
            "reasoning": "Dataset has 2% missing values..."
        },
        {
            "pipeline_id": "uuid",
            "step_name": "normalize",
            "description": "Z-score normalization",
            "parameters": {
                "method": "z_score"
            },
            "recommended_order": 2,
            "reasoning": "Wide range of values requires normalization..."
        }
    ],
    "rag_context": [...]
}
```

---

### 4. 전처리 인터페이스

#### 전처리 미리보기 생성

**Frontend Method**:
```python
def generate_preprocessing_preview(
    self,
    dataset_id: str,
    task_type: str,
    pipeline_ids: List[str]
) -> Dict[str, Any]:
    """전처리 미리보기 생성"""
```

**Backend Endpoint**:
```
POST /api/v1/preprocessing/preview
Content-Type: application/json
Authorization: Bearer {access_token}

Request Body:
{
    "dataset_id": "uuid",
    "task_type": "forecasting",
    "pipeline_ids": ["pipeline-uuid-1", "pipeline-uuid-2"]
}

Response (200 OK):
{
    "preview_id": "uuid",
    "original_preview": {
        "head": [...],  // First 10 rows
        "stats": {
            "row_count": 10000,
            "missing_ratio": 0.02
        }
    },
    "preprocessed_preview": {
        "head": [...],
        "stats": {
            "row_count": 10000,
            "missing_ratio": 0.0
        }
    },
    "changes": {
        "missing_filled": 200,
        "outliers_removed": 5
    }
}
```

#### 전처리 실행

**Frontend Method**:
```python
def execute_preprocessing(
    self,
    preview_id: str,
    dataset_id: str,
    task_type: str,
    approved_pipeline_ids: List[str]
) -> Dict[str, Any]:
    """전처리 실행"""
```

**Backend Endpoint**:
```
POST /api/v1/preprocessing/execute
Content-Type: application/json
Authorization: Bearer {access_token}

Request Body:
{
    "preview_id": "uuid",
    "dataset_id": "uuid",
    "task_type": "forecasting",
    "approved_pipeline_ids": ["pipeline-uuid-1", "pipeline-uuid-2"]
}

Response (200 OK):
{
    "job_id": "uuid",
    "preprocessed_dataset_id": "uuid",
    "status": "processing"
}
```

---

### 5. Fine-tuning 및 모델 인터페이스

#### Fine-tuning 시작

**Frontend Method**:
```python
def start_finetuning(
    self,
    preprocessed_dataset_id: str,
    task_type: str,
    task_params: Optional[Dict] = None
) -> Dict[str, Any]:
    """Fine-tuning 시작"""
```

**Backend Endpoint**:
```
POST /api/v1/models/finetune
Content-Type: application/json
Authorization: Bearer {access_token}

Request Body:
{
    "preprocessed_dataset_id": "uuid",
    "task_type": "forecasting",
    "forecast_horizon": 30,  // Task params flattened to top level
    "epochs": 100,
    "learning_rate": 0.0001
}

Response (202 Accepted):
{
    "job_id": "uuid",
    "model_id": "uuid",
    "status": "pending"
}
```

#### Fine-tuning 상태 조회

**Frontend Method**:
```python
def get_finetuning_status(self, job_id: str) -> Dict[str, Any]:
    """Fine-tuning 상태 조회"""
```

**Backend Endpoint**:
```
GET /api/v1/models/finetune/{job_id}/status
Authorization: Bearer {access_token}

Response (200 OK):
{
    "job_id": "uuid",
    "status": "training",  // pending, training, completed, failed
    "progress": 65,        // 0-100
    "current_epoch": 65,
    "total_epochs": 100,
    "current_metrics": {
        "train_loss": 0.068,
        "val_loss": 0.075,
        "estimated_remaining_seconds": 1260
    },
    "gpu_info": {
        "device": "cuda:0",
        "memory_allocated_mb": 8500,
        "utilization_percent": 92
    }
}
```

#### 모델 목록 조회

**Frontend Method**:
```python
def list_models(
    self,
    limit: int = 100,
    offset: int = 0
) -> Dict[str, Any]:
    """Fine-tuned 모델 목록 조회"""
```

**Backend Endpoint**:
```
GET /api/v1/models/?limit=100&offset=0
Authorization: Bearer {access_token}

Response (200 OK):
[
    {
        "model_id": "uuid",
        "name": "Sales Forecasting Model - Q1 2025",
        "task_type": "forecasting",
        "created_at": "2025-01-17T08:00:00Z",
        "status": "completed",
        "performance": {
            "mse": 0.0023,
            "mae": 0.038
        }
    },
    ...
]
```

#### 모델 상세 조회

**Frontend Method**:
```python
def get_model(self, model_id: str) -> Dict[str, Any]:
    """모델 상세 조회"""
```

**Backend Endpoint**:
```
GET /api/v1/models/{model_id}
Authorization: Bearer {access_token}

Response (200 OK):
{
    "model_id": "uuid",
    "name": "Sales Forecasting Model",
    "task_type": "forecasting",
    "preprocessed_dataset_id": "uuid",
    "training_config": {
        "epochs": 100,
        "learning_rate": 0.0001,
        "batch_size": 8
    },
    "training_metrics": {
        "final_train_loss": 0.045,
        "final_val_loss": 0.052,
        "best_epoch": 87,
        "performance": {
            "mse": 0.0023,
            "mae": 0.038
        },
        "history": [...]
    },
    "model_checkpoint_url": "gs://...",
    "created_at": "2025-01-17T08:00:00Z",
    "completed_at": "2025-01-17T09:00:00Z"
}
```

#### 인사이트 검증 예측

**Frontend Method**:
```python
def predict_insight(
    self,
    model_id: str,
    insight_category: str
) -> Dict[str, Any]:
    """인사이트 검증을 위한 모델 예측"""
```

**Backend Endpoint**:
```
POST /api/v1/models/{model_id}/predict-insight
Content-Type: application/json
Authorization: Bearer {access_token}

Request Body:
{
    "insight_category": "seasonality"
}

Response (200 OK):
{
    "predictions": [...],  // Model predictions
    "insight_category": "seasonality",
    "llm_dashboard": {
        "summary": "The model successfully captured weekly seasonality...",
        "analysis": "Prediction accuracy is high during peak periods...",
        "recommendations": [
            "Consider using SARIMA for better seasonality modeling",
            "Monitor prediction errors during holiday periods"
        ],
        "chart_config": {
            "type": "line",
            "title": "Seasonality Validation",
            "x_label": "Time",
            "y_label": "Value"
        }
    }
}
```

---

### 6. RAG 인터페이스

#### RAG 통계 조회

**Frontend Method**:
```python
def get_rag_stats(self) -> Dict[str, Any]:
    """RAG 지식베이스 통계 조회"""
```

**Backend Endpoint**:
```
GET /api/v1/rag/stats
Authorization: Bearer {access_token}

Response (200 OK):
{
    "collections": {
        "time_series_patterns": 150,
        "preprocessing_pipelines": 85,
        "business_insights": 120,
        "anomaly_patterns": 60,
        "finetuned_models": 45
    },
    "total_documents": 460
}
```

---

## Backend 서비스 인터페이스

Backend 서비스 계층의 주요 인터페이스입니다.

### 1. FirebaseService

**위치**: `backend/app/services/firebase_service.py`

```python
class FirebaseService(BaseService):
    """Firebase (Firestore + Storage) 통합 서비스"""

    # ===== Firestore 메서드 =====

    async def create_document(
        self,
        collection_name: str,
        document_data: Dict[str, Any],
        document_id: Optional[str] = None
    ) -> str:
        """
        Firestore 문서 생성

        Args:
            collection_name: 컬렉션 이름 ("users", "datasets", etc.)
            document_data: 저장할 데이터
            document_id: 문서 ID (None이면 자동 생성)

        Returns:
            str: 생성된 문서 ID
        """

    async def get_document(
        self,
        collection_name: str,
        document_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Firestore 문서 조회

        Args:
            collection_name: 컬렉션 이름
            document_id: 문서 ID

        Returns:
            Optional[Dict]: 문서 데이터 (없으면 None)
        """

    async def update_document(
        self,
        collection_name: str,
        document_id: str,
        update_data: Dict[str, Any]
    ) -> None:
        """Firestore 문서 업데이트"""

    async def delete_document(
        self,
        collection_name: str,
        document_id: str
    ) -> None:
        """Firestore 문서 삭제"""

    async def query_documents(
        self,
        collection_name: str,
        filters: Optional[List[Tuple[str, str, Any]]] = None,
        order_by: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Firestore 쿼리

        Args:
            collection_name: 컬렉션 이름
            filters: 필터 조건 [("field", "==", value), ...]
            order_by: 정렬 필드
            limit: 최대 결과 수

        Returns:
            List[Dict]: 문서 목록
        """

    # ===== Firebase Storage 메서드 =====

    async def upload_file(
        self,
        file_content: bytes,
        destination_path: str,
        content_type: Optional[str] = None
    ) -> str:
        """
        Firebase Storage에 파일 업로드

        Args:
            file_content: 파일 바이너리 데이터
            destination_path: 저장 경로 (e.g., "datasets/{user_id}/{dataset_id}/original.csv")
            content_type: MIME 타입

        Returns:
            str: 파일 URL (gs://...)
        """

    async def download_file(
        self,
        source_path: str
    ) -> bytes:
        """
        Firebase Storage에서 파일 다운로드

        Args:
            source_path: 파일 경로

        Returns:
            bytes: 파일 바이너리 데이터
        """

    async def delete_file(
        self,
        file_path: str
    ) -> None:
        """Firebase Storage 파일 삭제"""

    async def get_signed_url(
        self,
        file_path: str,
        expiration_minutes: int = 60
    ) -> str:
        """
        Signed URL 생성 (임시 다운로드 링크)

        Args:
            file_path: 파일 경로
            expiration_minutes: 만료 시간 (분)

        Returns:
            str: Signed URL
        """
```

---

### 2. EmbeddingService

**위치**: `backend/app/services/embedding_service.py`

```python
class EmbeddingService(BaseService):
    """OpenAI 임베딩 생성 서비스"""

    async def generate_embedding(
        self,
        text: str,
        model: str = "text-embedding-3-small"
    ) -> List[float]:
        """
        텍스트를 벡터 임베딩으로 변환

        Args:
            text: 임베딩할 텍스트
            model: OpenAI 임베딩 모델명

        Returns:
            List[float]: 1536-dim 임베딩 벡터
        """

    async def generate_batch_embeddings(
        self,
        texts: List[str],
        model: str = "text-embedding-3-small"
    ) -> List[List[float]]:
        """
        여러 텍스트를 한 번에 임베딩

        Args:
            texts: 임베딩할 텍스트 목록
            model: OpenAI 임베딩 모델명

        Returns:
            List[List[float]]: 임베딩 벡터 목록
        """

    async def generate_dataset_embedding(
        self,
        dataset_metadata: Dict[str, Any],
        sample_data: Optional[pd.DataFrame] = None
    ) -> List[float]:
        """
        데이터셋 메타데이터와 샘플 데이터를 결합하여 임베딩 생성

        Args:
            dataset_metadata: 데이터셋 메타데이터 (domain, frequency, stats)
            sample_data: 샘플 데이터프레임 (옵션)

        Returns:
            List[float]: 데이터셋 임베딩
        """
```

---

### 3. RAGService

**위치**: `backend/app/services/rag_service.py`

```python
class RAGService(BaseService):
    """ChromaDB 기반 RAG 서비스"""

    async def index_document(
        self,
        collection_name: str,
        document_id: str,
        embedding: List[float],
        metadata: Dict[str, Any],
        document_text: Optional[str] = None
    ) -> None:
        """
        ChromaDB에 문서 인덱싱

        Args:
            collection_name: 컬렉션 이름
            document_id: 문서 ID
            embedding: 임베딩 벡터
            metadata: 메타데이터
            document_text: 원본 텍스트 (옵션)
        """

    async def search_similar(
        self,
        collection_name: str,
        query_embedding: List[float],
        top_k: int = 5,
        metadata_filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        유사도 검색

        Args:
            collection_name: 컬렉션 이름
            query_embedding: 쿼리 임베딩
            top_k: 반환할 결과 수
            metadata_filters: 메타데이터 필터 (e.g., {"domain": "finance"})

        Returns:
            List[Dict]: 검색 결과
            [
                {
                    "id": "doc-123",
                    "similarity_score": 0.89,
                    "metadata": {...},
                    "document": "..."  // if available
                },
                ...
            ]
        """

    async def delete_document(
        self,
        collection_name: str,
        document_id: str
    ) -> None:
        """ChromaDB 문서 삭제"""

    async def get_collection_stats(
        self,
        collection_name: str
    ) -> Dict[str, Any]:
        """
        컬렉션 통계 조회

        Returns:
            Dict: {"count": 150, "collection_name": "..."}
        """
```

---

### 4. LLMService

**위치**: `backend/app/services/llm_service.py`

```python
class LLMService(BaseService):
    """OpenAI LLM 서비스"""

    async def generate_completion(
        self,
        prompt: str,
        model: str = "gpt-4o",
        temperature: float = 0.7,
        max_tokens: int = 2500,
        response_format: Optional[Dict] = None
    ) -> str:
        """
        LLM completion 생성

        Args:
            prompt: 프롬프트
            model: OpenAI 모델명
            temperature: 생성 온도 (0.0~2.0)
            max_tokens: 최대 토큰 수
            response_format: 응답 형식 ({"type": "json_object"} for JSON mode)

        Returns:
            str: LLM 응답 텍스트
        """

    async def generate_json_completion(
        self,
        prompt: str,
        model: str = "gpt-4o",
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """
        JSON 형식 LLM completion 생성

        Args:
            prompt: 프롬프트 (JSON 형식 요청 포함)
            model: OpenAI 모델명
            temperature: 생성 온도

        Returns:
            Dict: 파싱된 JSON 응답
        """

    async def generate_with_retry(
        self,
        prompt: str,
        max_retries: int = 3,
        **kwargs
    ) -> str:
        """
        재시도 로직이 포함된 LLM 호출

        Args:
            prompt: 프롬프트
            max_retries: 최대 재시도 횟수
            **kwargs: generate_completion 파라미터

        Returns:
            str: LLM 응답
        """
```

---

### 5. PreprocessingService

**위치**: `backend/app/services/preprocessing_service.py`

```python
class PreprocessingService(BaseService):
    """데이터 전처리 서비스"""

    async def apply_pipeline(
        self,
        df: pd.DataFrame,
        pipeline_config: Dict[str, Any]
    ) -> pd.DataFrame:
        """
        전처리 파이프라인 적용

        Args:
            df: 원본 데이터프레임
            pipeline_config: 파이프라인 설정
            {
                "steps": [
                    {"name": "fill_missing", "params": {"method": "linear"}},
                    {"name": "normalize", "params": {"method": "z_score"}}
                ]
            }

        Returns:
            pd.DataFrame: 전처리된 데이터프레임
        """

    async def fill_missing(
        self,
        df: pd.DataFrame,
        method: str = "linear",
        **kwargs
    ) -> pd.DataFrame:
        """결측치 처리"""

    async def normalize(
        self,
        df: pd.DataFrame,
        method: str = "z_score",
        columns: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """데이터 정규화"""

    async def remove_outliers(
        self,
        df: pd.DataFrame,
        method: str = "zscore",
        threshold: float = 3.0,
        columns: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """이상치 제거"""

    async def generate_preview(
        self,
        original_df: pd.DataFrame,
        preprocessed_df: pd.DataFrame,
        preview_rows: int = 10
    ) -> Dict[str, Any]:
        """
        전처리 전후 미리보기 생성

        Returns:
            Dict: {
                "original_preview": {"head": [...], "stats": {...}},
                "preprocessed_preview": {"head": [...], "stats": {...}},
                "changes": {"missing_filled": 200, ...}
            }
        """
```

---

### 6. MOMENTService

**위치**: `backend/app/services/moment_service.py`

```python
class MOMENTService(BaseService):
    """MOMENT 모델 (사전학습 모델) 서비스"""

    async def load_pretrained_model(
        self,
        model_path: str = "AutonLab/MOMENT-1-base"
    ) -> None:
        """사전학습된 MOMENT 모델 로드"""

    async def forecast(
        self,
        time_series_data: np.ndarray,
        forecast_horizon: int = 192,
        context_length: int = 512
    ) -> np.ndarray:
        """
        시계열 예측 (사전학습 모델)

        Args:
            time_series_data: 입력 시계열 (shape: [batch, context_length, channels])
            forecast_horizon: 예측 기간
            context_length: 컨텍스트 길이

        Returns:
            np.ndarray: 예측 값 (shape: [batch, forecast_horizon, channels])
        """

    async def classify(
        self,
        time_series_data: np.ndarray,
        num_classes: int
    ) -> np.ndarray:
        """
        시계열 분류 (사전학습 모델)

        Args:
            time_series_data: 입력 시계열
            num_classes: 클래스 수

        Returns:
            np.ndarray: 클래스 확률 (shape: [batch, num_classes])
        """

    async def detect_anomalies(
        self,
        time_series_data: np.ndarray
    ) -> np.ndarray:
        """
        이상 탐지 (사전학습 모델)

        Args:
            time_series_data: 입력 시계열

        Returns:
            np.ndarray: 이상 점수 (shape: [batch, sequence_length])
        """

    async def get_embeddings(
        self,
        time_series_data: np.ndarray
    ) -> np.ndarray:
        """
        시계열 임베딩 생성

        Args:
            time_series_data: 입력 시계열

        Returns:
            np.ndarray: 임베딩 벡터 (shape: [batch, embedding_dim])
        """
```

---

### 7. FineTuningService

**위치**: `backend/app/services/finetuning_service.py`

```python
class FineTuningService(BaseService):
    """MOMENT 모델 Fine-tuning 서비스"""

    async def start_finetuning_job(
        self,
        preprocessed_dataset_id: str,
        task_type: str,
        task_params: Dict[str, Any],
        training_config: Dict[str, Any]
    ) -> Tuple[str, str]:
        """
        Fine-tuning 작업 시작 (비동기)

        Args:
            preprocessed_dataset_id: 전처리 데이터셋 ID
            task_type: "forecasting", "classification", "anomaly_detection"
            task_params: 태스크별 파라미터
            training_config: 학습 설정

        Returns:
            Tuple[str, str]: (job_id, model_id)
        """

    async def get_job_status(
        self,
        job_id: str
    ) -> Dict[str, Any]:
        """
        Fine-tuning 작업 상태 조회

        Returns:
            Dict: {
                "status": "training",
                "progress": 65,
                "current_epoch": 65,
                "current_metrics": {...},
                "gpu_info": {...}
            }
        """

    async def train_epoch(
        self,
        model: torch.nn.Module,
        train_loader: torch.utils.data.DataLoader,
        optimizer: torch.optim.Optimizer,
        criterion: torch.nn.Module
    ) -> Dict[str, float]:
        """
        1 에폭 학습

        Returns:
            Dict: {"train_loss": 0.05, "epoch_time": 36.5}
        """

    async def validate(
        self,
        model: torch.nn.Module,
        val_loader: torch.utils.data.DataLoader,
        criterion: torch.nn.Module
    ) -> Dict[str, float]:
        """
        검증

        Returns:
            Dict: {"val_loss": 0.06, "metrics": {...}}
        """

    async def save_checkpoint(
        self,
        model: torch.nn.Module,
        epoch: int,
        metrics: Dict[str, float],
        model_id: str
    ) -> str:
        """
        체크포인트 저장

        Returns:
            str: Firebase Storage URL
        """
```

---

### 8. AI Agent 인터페이스

#### BaseAgent

**위치**: `backend/app/agents/base_agent.py`

```python
class BaseAgent(ABC):
    """AI 에이전트 베이스 클래스"""

    def __init__(
        self,
        llm_service: LLMService,
        rag_service: RAGService,
        embedding_service: EmbeddingService
    ):
        """에이전트 초기화"""

    @abstractmethod
    async def recommend(
        self,
        dataset_id: str,
        use_rag: bool = True,
        **kwargs
    ) -> Dict[str, Any]:
        """
        추천 수행 (하위 클래스에서 구현)

        Args:
            dataset_id: 데이터셋 ID
            use_rag: RAG 사용 여부
            **kwargs: 에이전트별 추가 파라미터

        Returns:
            Dict: 추천 결과
        """

    async def _retrieve_rag_context(
        self,
        query_embedding: List[float],
        collection_name: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """RAG 컨텍스트 검색"""

    async def _generate_llm_response(
        self,
        prompt: str,
        response_format: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """LLM 응답 생성"""
```

#### TaskRecommendationAgent

**위치**: `backend/app/agents/task_recommendation_agent.py`

```python
class TaskRecommendationAgent(BaseAgent):
    """분석 태스크 추천 에이전트"""

    async def recommend(
        self,
        dataset_id: str,
        use_rag: bool = True
    ) -> Dict[str, Any]:
        """
        데이터셋에 적합한 분석 태스크 추천

        Returns:
            Dict: {
                "recommended_tasks": ["forecasting", "anomaly_detection"],
                "reasoning": "...",
                "confidence_scores": {...},
                "rag_context": [...]
            }
        """
```

#### InsightRecommendationAgent

**위치**: `backend/app/agents/insight_recommendation_agent.py`

```python
class InsightRecommendationAgent(BaseAgent):
    """비즈니스 인사이트 추천 에이전트"""

    async def recommend(
        self,
        dataset_id: str,
        task_type: str,
        use_rag: bool = True
    ) -> Dict[str, Any]:
        """
        비즈니스 인사이트 추천 (1-3개)

        Returns:
            Dict: {
                "insights": [
                    {
                        "insight_id": "uuid",
                        "category": "seasonality",
                        "title": "...",
                        "description": "...",
                        "importance": "high"
                    },
                    ...
                ],
                "reasoning": "...",
                "rag_context": [...]
            }
        """
```

#### PreprocessingRecommendationAgent

**위치**: `backend/app/agents/preprocessing_recommendation_agent.py`

```python
class PreprocessingRecommendationAgent(BaseAgent):
    """전처리 파이프라인 추천 에이전트"""

    async def recommend(
        self,
        dataset_id: str,
        task_type: str,
        selected_insights: List[str],
        use_rag: bool = True
    ) -> Dict[str, Any]:
        """
        전처리 파이프라인 추천

        Returns:
            Dict: {
                "pipelines": [
                    {
                        "pipeline_id": "uuid",
                        "step_name": "fill_missing",
                        "description": "...",
                        "parameters": {...},
                        "recommended_order": 1,
                        "reasoning": "..."
                    },
                    ...
                ],
                "rag_context": [...]
            }
        """
```

---

## Backend ↔ Storage 인터페이스

### Firebase Admin SDK

**Python SDK**: `firebase-admin==6.3.0`

**초기화**:
```python
import firebase_admin
from firebase_admin import credentials, firestore, storage

# 서비스 계정 키로 초기화
cred = credentials.Certificate("./firebase-credentials.json")
firebase_admin.initialize_app(cred, {
    'storageBucket': 'timeseries-rag-platform.appspot.com'
})

# Firestore 클라이언트
db = firestore.client()

# Storage 클라이언트
bucket = storage.bucket()
```

### ChromaDB Client

**Python SDK**: `chromadb==0.4.22`

**초기화**:
```python
import chromadb

# Persistent 모드 (로컬)
client = chromadb.PersistentClient(
    path="./data/chromadb",
    settings=chromadb.config.Settings(
        anonymized_telemetry=False,
        allow_reset=True
    )
)

# 컬렉션 가져오기
collection = client.get_or_create_collection(
    name="time_series_patterns",
    metadata={"hnsw:space": "cosine"}
)
```

---

## DTO 및 스키마 매핑

### Pydantic Schemas

**위치**: `backend/app/schemas/`

#### AuthSchemas

```python
from pydantic import BaseModel, EmailStr

class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str
    organization: Optional[str] = None

class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]

class UserResponse(BaseModel):
    user_id: str
    email: str
    organization: Optional[str]
    created_at: str
    api_usage: Dict[str, Any]
```

#### DataSchemas

```python
class DatasetUploadRequest(BaseModel):
    name: str
    domain: str
    frequency: str
    description: Optional[str] = None
    date_column: Optional[str] = None
    target_column: Optional[str] = None

class DatasetResponse(BaseModel):
    dataset_id: str
    name: str
    domain: str
    frequency: str
    row_count: int
    column_count: int
    file_url: str
    basic_stats: Dict[str, Any]
    created_at: str
    status: str
```

#### AgentSchemas

```python
class TaskRecommendationRequest(BaseModel):
    dataset_id: str
    use_rag: bool = True

class TaskRecommendationResponse(BaseModel):
    recommended_tasks: List[str]
    reasoning: str
    confidence_scores: Dict[str, float]
    rag_context: List[Dict[str, Any]]

class InsightRecommendationRequest(BaseModel):
    dataset_id: str
    task_type: str
    use_rag: bool = True

class InsightRecommendationResponse(BaseModel):
    insights: List[Dict[str, Any]]
    reasoning: str
    rag_context: List[Dict[str, Any]]
```

#### ModelSchemas

```python
class FineTuningRequest(BaseModel):
    preprocessed_dataset_id: str
    task_type: str
    forecast_horizon: Optional[int] = None
    num_classes: Optional[int] = None
    epochs: int = 100
    learning_rate: float = 0.0001

class FineTuningStatusResponse(BaseModel):
    job_id: str
    status: str  # pending, training, completed, failed
    progress: int
    current_epoch: int
    total_epochs: int
    current_metrics: Dict[str, float]
    gpu_info: Optional[Dict[str, Any]]

class ModelResponse(BaseModel):
    model_id: str
    name: str
    task_type: str
    training_config: Dict[str, Any]
    training_metrics: Dict[str, Any]
    model_checkpoint_url: str
    created_at: str
    status: str
```

---

## 이벤트 및 콜백 인터페이스

### Training Progress Callback

Fine-tuning 중 진행 상태를 Firestore에 업데이트하는 콜백:

```python
class TrainingProgressCallback:
    """학습 진행 상태 콜백"""

    def __init__(self, job_id: str, firebase_service: FirebaseService):
        self.job_id = job_id
        self.firebase = firebase_service

    async def on_epoch_end(
        self,
        epoch: int,
        metrics: Dict[str, float],
        gpu_info: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        에폭 종료 시 호출

        Args:
            epoch: 현재 에폭 번호
            metrics: {"train_loss": 0.05, "val_loss": 0.06}
            gpu_info: GPU 사용량 정보
        """
        await self.firebase.update_document(
            "training_jobs",
            self.job_id,
            {
                "current_epoch": epoch,
                "progress": int((epoch / 100) * 100),
                "current_metrics": metrics,
                "gpu_info": gpu_info,
                "updated_at": firestore.SERVER_TIMESTAMP
            }
        )

    async def on_training_complete(
        self,
        final_metrics: Dict[str, float]
    ) -> None:
        """학습 완료 시 호출"""
        await self.firebase.update_document(
            "training_jobs",
            self.job_id,
            {
                "status": "completed",
                "progress": 100,
                "current_metrics": final_metrics,
                "completed_at": firestore.SERVER_TIMESTAMP
            }
        )

    async def on_training_error(
        self,
        error_message: str,
        traceback: str
    ) -> None:
        """학습 에러 시 호출"""
        await self.firebase.update_document(
            "training_jobs",
            self.job_id,
            {
                "status": "failed",
                "error_message": error_message,
                "error_traceback": traceback,
                "updated_at": firestore.SERVER_TIMESTAMP
            }
        )
```

---

## 에러 핸들링 인터페이스

### 표준 에러 응답

**FastAPI HTTPException**:

```python
from fastapi import HTTPException, status

# 400 Bad Request
raise HTTPException(
    status_code=status.HTTP_400_BAD_REQUEST,
    detail="Invalid dataset format"
)

# 401 Unauthorized
raise HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid credentials",
    headers={"WWW-Authenticate": "Bearer"}
)

# 404 Not Found
raise HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail=f"Dataset {dataset_id} not found"
)

# 500 Internal Server Error
raise HTTPException(
    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    detail="Unexpected error occurred"
)
```

### 커스텀 에러 클래스

**위치**: `backend/app/core/exceptions.py`

```python
class DatasetNotFoundError(Exception):
    """데이터셋을 찾을 수 없음"""
    pass

class PreprocessingError(Exception):
    """전처리 중 에러 발생"""
    pass

class FineTuningError(Exception):
    """Fine-tuning 중 에러 발생"""
    pass

class RAGSearchError(Exception):
    """RAG 검색 중 에러 발생"""
    pass
```

### 에러 핸들러

```python
from fastapi import Request
from fastapi.responses import JSONResponse

@app.exception_handler(DatasetNotFoundError)
async def dataset_not_found_handler(request: Request, exc: DatasetNotFoundError):
    return JSONResponse(
        status_code=404,
        content={
            "success": False,
            "error": str(exc),
            "status_code": 404
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "status_code": 500
        }
    )
```

---

## 마무리

이 문서는 시계열 RAG 분석 플랫폼의 모든 컴포넌트 간 인터페이스를 상세히 정의합니다.

**관련 문서**:
- [ARCHITECTURE.md](../ARCHITECTURE.md): 시스템 아키텍처
- [API_REFERENCE.md](./API_REFERENCE.md): API 명세서
- [DATABASE_SCHEMA.md](./DATABASE_SCHEMA.md): 데이터베이스 스키마

**업데이트 이력**:
- 2025-10-26 (v2.2.0): 초기 작성 완료

**문의**:
인터페이스 관련 질문은 백엔드 개발팀에 문의하세요.
