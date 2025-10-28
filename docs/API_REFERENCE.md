# 📡 API Reference - RAG 기반 시계열 분석 플랫폼

> **버전**: v2.2.0
> **Base URL**: `http://localhost:8000`
> **API Prefix**: `/api/v1`

이 문서는 RAG 기반 시계열 분석 플랫폼의 모든 REST API 엔드포인트를 상세히 설명합니다.

---

## 📑 목차

1. [개요](#1-개요)
2. [인증 (Authentication)](#2-인증-authentication)
3. [데이터 관리 (Data Management)](#3-데이터-관리-data-management)
4. [AI 에이전트 (AI Agents)](#4-ai-에이전트-ai-agents)
5. [전처리 (Preprocessing)](#5-전처리-preprocessing)
6. [모델 관리 (Model Management)](#6-모델-관리-model-management)
7. [인사이트 예측 (Inference)](#7-인사이트-예측-inference)
8. [RAG (Retrieval-Augmented Generation)](#8-rag-retrieval-augmented-generation)
9. [MOMENT 모델 (Pre-trained)](#9-moment-모델-pre-trained)
10. [에러 코드](#10-에러-코드)

---

## 1. 개요

### 1.1 Base URL

```
개발 환경: http://localhost:8000
프로덕션: https://your-domain.com
API Prefix: /api/v1
```

### 1.2 인증 방식

**JWT Bearer Token**:
```http
Authorization: Bearer <your_jwt_token>
```

### 1.3 공통 헤더

```http
Content-Type: application/json
Authorization: Bearer <jwt_token>
```

### 1.4 응답 형식

**성공 응답**:
```json
{
  "success": true,
  "data": { ... },
  "message": "작업이 성공적으로 완료되었습니다"
}
```

**에러 응답**:
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "데이터 검증에 실패했습니다",
    "details": {
      "field": "email",
      "reason": "유효하지 않은 이메일 형식입니다"
    }
  }
}
```

### 1.5 API 문서

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 2. 인증 (Authentication)

### 2.1 사용자 등록

**Endpoint**: `POST /api/v1/auth/register`

**설명**: 새로운 사용자를 등록합니다.

**인증 필요**: ❌

**Request Body**:
```json
{
  "email": "user@example.com",
  "password": "secure_password123",
  "organization": "Company Name"  // 선택
}
```

**Response** (201 Created):
```json
{
  "user_id": "user_uuid_here",
  "email": "user@example.com",
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800  // 30분 (초)
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "secure_password123",
    "organization": "Company Name"
  }'
```

---

### 2.2 로그인

**Endpoint**: `POST /api/v1/auth/login`

**설명**: 이메일과 비밀번호로 로그인합니다.

**인증 필요**: ❌

**Request Body**:
```json
{
  "email": "user@example.com",
  "password": "secure_password123"
}
```

**Response** (200 OK):
```json
{
  "user_id": "user_uuid_here",
  "email": "user@example.com",
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "secure_password123"
  }'
```

---

### 2.3 토큰 갱신

**Endpoint**: `POST /api/v1/auth/refresh`

**설명**: Refresh Token으로 새로운 Access Token을 발급받습니다.

**인증 필요**: ❌

**Request Body**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

---

### 2.4 현재 사용자 정보 조회

**Endpoint**: `GET /api/v1/auth/me`

**설명**: 현재 로그인한 사용자의 정보를 조회합니다.

**인증 필요**: ✅

**Request Headers**:
```http
Authorization: Bearer <access_token>
```

**Response** (200 OK):
```json
{
  "user_id": "user_uuid_here",
  "email": "user@example.com",
  "organization": "Company Name",
  "subscription_tier": "free",
  "api_usage": {
    "monthly_quota": 1000,
    "used": 123,
    "reset_date": "2025-11-01T00:00:00Z"
  },
  "created_at": "2025-10-01T12:00:00Z",
  "last_login": "2025-10-26T14:30:00Z"
}
```

**cURL 예시**:
```bash
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"
```

---

## 3. 데이터 관리 (Data Management)

### 3.1 데이터 업로드

**Endpoint**: `POST /api/v1/data/upload`

**설명**: CSV/Excel 파일을 업로드하고 EDA, 임베딩 생성, RAG 인덱싱을 수행합니다.

**인증 필요**: ✅

**Request** (multipart/form-data):
```http
Content-Type: multipart/form-data

file: <csv_file>  // required
name: "temperature_data"  // required
description: "Daily temperature readings"  // optional
domain: "manufacturing"  // required (finance, retail, healthcare, etc.)
frequency: "daily"  // required (hourly, daily, weekly, monthly, etc.)
date_column: "timestamp"  // optional (LLM이 자동 탐지)
target_column: "temperature"  // optional (LLM이 자동 탐지)
```

**Response** (201 Created):
```json
{
  "dataset_id": "dataset_uuid_here",
  "name": "temperature_data",
  "metadata": {
    "name": "temperature_data",
    "description": "Daily temperature readings",
    "domain": "manufacturing",
    "frequency": "daily",
    "columns": ["timestamp", "temperature", "humidity"],
    "date_column": "timestamp",  // LLM 자동 탐지
    "target_column": "temperature"  // LLM 자동 탐지
  },
  "statistics": {
    "row_count": 10000,
    "column_count": 3,
    "date_range": {
      "start": "2023-01-01T00:00:00Z",
      "end": "2023-12-31T23:59:59Z"
    },
    "missing_ratio": 0.02,
    "basic_stats": {
      "temperature": {
        "mean": 25.3,
        "std": 3.2,
        "min": 15.0,
        "max": 35.0
      }
    }
  },
  "embedding_metadata": {
    "has_embedding": true,
    "embedding_dimension": 1536,
    "embedding_method": "text+stats",
    "chromadb_indexed": true,
    "chromadb_collection": "time_series_patterns"
  },
  "file_url": "gs://bucket/datasets/user_id/dataset_id/original.csv",
  "created_at": "2025-10-26T14:30:00Z",
  "status": "ready"
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/data/upload \
  -H "Authorization: Bearer <access_token>" \
  -F "file=@temperature_data.csv" \
  -F "name=temperature_data" \
  -F "description=Daily temperature readings" \
  -F "domain=manufacturing" \
  -F "frequency=daily" \
  -F "date_column=timestamp" \
  -F "target_column=temperature"
```

---

### 3.2 데이터셋 목록 조회

**Endpoint**: `GET /api/v1/data/`

**설명**: 사용자의 모든 데이터셋 목록을 조회합니다.

**인증 필요**: ✅

**Query Parameters**:
```
limit: 10  // optional, default=10
offset: 0  // optional, default=0
```

**Response** (200 OK):
```json
{
  "datasets": [
    {
      "dataset_id": "dataset_uuid_1",
      "name": "temperature_data",
      "domain": "manufacturing",
      "frequency": "daily",
      "row_count": 10000,
      "column_count": 3,
      "created_at": "2025-10-26T14:30:00Z",
      "status": "ready"
    },
    {
      "dataset_id": "dataset_uuid_2",
      "name": "sales_data",
      "domain": "retail",
      "frequency": "daily",
      "row_count": 5000,
      "column_count": 5,
      "created_at": "2025-10-25T10:00:00Z",
      "status": "ready"
    }
  ],
  "total": 2,
  "limit": 10,
  "offset": 0
}
```

**cURL 예시**:
```bash
curl -X GET "http://localhost:8000/api/v1/data/?limit=10&offset=0" \
  -H "Authorization: Bearer <access_token>"
```

---

### 3.3 데이터셋 상세 조회

**Endpoint**: `GET /api/v1/data/{dataset_id}`

**설명**: 특정 데이터셋의 상세 정보를 조회합니다.

**인증 필요**: ✅

**Path Parameters**:
```
dataset_id: string (required)
```

**Response** (200 OK):
```json
{
  "dataset_id": "dataset_uuid_here",
  "user_id": "user_uuid_here",
  "name": "temperature_data",
  "metadata": {
    "name": "temperature_data",
    "description": "Daily temperature readings",
    "domain": "manufacturing",
    "frequency": "daily",
    "columns": ["timestamp", "temperature", "humidity"],
    "date_column": "timestamp",
    "target_column": "temperature"
  },
  "statistics": {
    "row_count": 10000,
    "column_count": 3,
    "date_range": {
      "start": "2023-01-01T00:00:00Z",
      "end": "2023-12-31T23:59:59Z"
    },
    "missing_ratio": 0.02,
    "basic_stats": {
      "temperature": {
        "mean": 25.3,
        "std": 3.2,
        "min": 15.0,
        "max": 35.0,
        "25%": 22.5,
        "50%": 25.0,
        "75%": 28.0
      }
    }
  },
  "embedding_metadata": {
    "has_embedding": true,
    "embedding_dimension": 1536,
    "embedding_method": "text+stats",
    "chromadb_indexed": true,
    "chromadb_collection": "time_series_patterns",
    "embedding_created_at": "2025-10-26T14:30:05Z"
  },
  "file_url": "gs://bucket/datasets/user_id/dataset_id/original.csv",
  "created_at": "2025-10-26T14:30:00Z",
  "updated_at": "2025-10-26T14:30:05Z",
  "status": "ready"
}
```

**cURL 예시**:
```bash
curl -X GET http://localhost:8000/api/v1/data/dataset_uuid_here \
  -H "Authorization: Bearer <access_token>"
```

---

### 3.4 데이터셋 삭제

**Endpoint**: `DELETE /api/v1/data/{dataset_id}`

**설명**: 데이터셋을 삭제합니다 (Firestore, Firebase Storage, ChromaDB).

**인증 필요**: ✅

**Path Parameters**:
```
dataset_id: string (required)
```

**Response** (204 No Content)

**cURL 예시**:
```bash
curl -X DELETE http://localhost:8000/api/v1/data/dataset_uuid_here \
  -H "Authorization: Bearer <access_token>"
```

---

## 4. AI 에이전트 (AI Agents)

### 4.1 Task 추천

**Endpoint**: `POST /api/v1/agents/recommend-task`

**설명**: RAG 기반으로 최적의 시계열 분석 과제를 추천합니다.

**인증 필요**: ✅

**Request Body**:
```json
{
  "dataset_id": "dataset_uuid_here",
  "use_rag": true  // optional, default=true
}
```

**Response** (200 OK):
```json
{
  "dataset_id": "dataset_uuid_here",
  "recommendations": [
    {
      "task_type": "forecasting",
      "priority": 1,
      "confidence": 0.92,
      "rationale": "주간 단위 계절성이 명확하여 예측 모델이 효과적입니다.",
      "expected_value": "향후 4주 수요 예측으로 재고 최적화 가능"
    },
    {
      "task_type": "anomaly_detection",
      "priority": 2,
      "confidence": 0.78,
      "rationale": "간헐적 급증 패턴이 관찰되어 이상치 탐지가 필요합니다.",
      "expected_value": "품질 이슈 조기 발견으로 손실 방지"
    },
    {
      "task_type": "classification",
      "priority": 3,
      "confidence": 0.65,
      "rationale": "여러 패턴 유형이 혼재되어 분류가 유용할 수 있습니다.",
      "expected_value": "패턴별 대응 전략 수립"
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
      "success_metrics": {
        "mae": 0.015,
        "rmse": 0.023
      }
    }
  ],
  "created_at": "2025-10-26T14:35:00Z"
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/agents/recommend-task \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "dataset_uuid_here",
    "use_rag": true
  }'
```

---

### 4.2 Insight 추천

**Endpoint**: `POST /api/v1/agents/recommend-insights`

**설명**: RAG 기반으로 비즈니스 인사이트 1-3개를 추천합니다.

**인증 필요**: ✅

**Request Body**:
```json
{
  "dataset_id": "dataset_uuid_here",
  "task_type": "forecasting",  // required
  "use_rag": true  // optional, default=true
}
```

**Response** (200 OK):
```json
{
  "dataset_id": "dataset_uuid_here",
  "task_type": "forecasting",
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
  ],
  "created_at": "2025-10-26T14:40:00Z"
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/agents/recommend-insights \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "dataset_uuid_here",
    "task_type": "forecasting",
    "use_rag": true
  }'
```

---

### 4.3 전처리 파이프라인 추천

**Endpoint**: `POST /api/v1/agents/recommend-preprocessing`

**설명**: RAG 기반으로 인사이트별 맞춤형 전처리 파이프라인 1-3개를 추천합니다.

**인증 필요**: ✅

**Request Body**:
```json
{
  "dataset_id": "dataset_uuid_here",
  "task_type": "forecasting",  // required
  "selected_insights": [  // required
    "계절성 패턴 분석",
    "추세 변화 감지"
  ],
  "use_rag": true  // optional, default=true
}
```

**Response** (200 OK):
```json
{
  "dataset_id": "dataset_uuid_here",
  "task_type": "forecasting",
  "selected_insights": [
    "계절성 패턴 분석",
    "추세 변화 감지"
  ],
  "pipelines": [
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
          "parameters": {
            "factor": 1.5
          },
          "rationale": "계절성 패턴 왜곡 방지를 위해 극단적 이상치 제거"
        },
        {
          "step_name": "normalization",
          "method": "min_max",
          "parameters": {
            "feature_range": [0, 1]
          },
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
          "parameters": {
            "method": "linear"
          },
          "rationale": "선형 보간으로 자연스러운 패턴 유지"
        },
        {
          "step_name": "seasonal_decomposition",
          "method": "stl",
          "parameters": {
            "period": 7
          },
          "rationale": "주간 계절성 명시적 분리"
        },
        {
          "step_name": "feature_engineering",
          "method": "lag_features",
          "parameters": {
            "lags": [1, 7, 14]
          },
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
  ],
  "created_at": "2025-10-26T14:45:00Z"
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/agents/recommend-preprocessing \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "dataset_uuid_here",
    "task_type": "forecasting",
    "selected_insights": [
      "계절성 패턴 분석",
      "추세 변화 감지"
    ],
    "use_rag": true
  }'
```

---

## 5. 전처리 (Preprocessing)

### 5.1 전처리 미리보기 생성

**Endpoint**: `POST /api/v1/preprocessing/preview`

**설명**: 선택한 파이프라인을 적용한 미리보기를 생성합니다 (원본 vs 전처리 비교).

**인증 필요**: ✅

**Request Body**:
```json
{
  "dataset_id": "dataset_uuid_here",
  "task_type": "forecasting",
  "pipeline_ids": [
    "pipeline_001",
    "pipeline_002"
  ]
}
```

**Response** (200 OK):
```json
{
  "preview_id": "preview_uuid_here",
  "dataset_id": "dataset_uuid_here",
  "task_type": "forecasting",
  "overall_changes": "2개 파이프라인에 대한 전처리 미리보기가 생성되었습니다. 결측치 처리, 이상치 제거, 정규화가 적용되었습니다.",
  "recommendation": "pipeline_001을 추천합니다. 계절성 패턴 보존과 학습 안정성 측면에서 가장 균형잡혀 있습니다.",
  "pipelines_preview": [
    {
      "pipeline_id": "pipeline_001",
      "pipeline_name": "계절성 패턴 분석용 표준 파이프라인",
      "changes_summary": "결측치 200개 처리 (Forward Fill), 이상치 15개 제거 (IQR), Min-Max 정규화 적용",
      "original_sample": [
        {
          "timestamp": "2023-01-01 00:00:00",
          "temperature": 25.3,
          "humidity": 60.2
        },
        {
          "timestamp": "2023-01-01 01:00:00",
          "temperature": null,
          "humidity": 61.0
        }
        // ... (상위 10행)
      ],
      "processed_sample": [
        {
          "timestamp": "2023-01-01 00:00:00",
          "temperature": 0.523,
          "humidity": 0.602
        },
        {
          "timestamp": "2023-01-01 01:00:00",
          "temperature": 0.523,
          "humidity": 0.610
        }
        // ... (상위 10행)
      ],
      "statistics_comparison": {
        "shape": {
          "original": [10000, 3],
          "processed": [9985, 3],
          "change": {
            "rows": -15,
            "columns": 0
          }
        },
        "missing_values": {
          "original": 200,
          "processed": 0,
          "change": -200
        },
        "numeric_columns": {
          "temperature": {
            "mean": {
              "original": 25.3,
              "processed": 0.523,
              "change": -24.777
            },
            "std": {
              "original": 3.2,
              "processed": 0.128,
              "change": -3.072
            },
            "min": {
              "original": 15.0,
              "processed": 0.0,
              "change": -15.0
            },
            "max": {
              "original": 35.0,
              "processed": 1.0,
              "change": -34.0
            }
          },
          "humidity": {
            "mean": {
              "original": 62.5,
              "processed": 0.625,
              "change": -61.875
            }
          }
        }
      }
    },
    {
      "pipeline_id": "pipeline_002",
      "pipeline_name": "고급 특성 공학 파이프라인",
      "changes_summary": "결측치 200개 보간, 계절성 분해 완료, Lag Features 추가 (3개), Robust 정규화 적용",
      // ... 유사 구조
    }
  ],
  "created_at": "2025-10-26T14:50:00Z"
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/preprocessing/preview \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "dataset_uuid_here",
    "task_type": "forecasting",
    "pipeline_ids": ["pipeline_001", "pipeline_002"]
  }'
```

---

### 5.2 전처리 실행

**Endpoint**: `POST /api/v1/preprocessing/execute`

**설명**: 승인된 파이프라인을 실제로 실행하고 Firebase Storage에 저장합니다.

**인증 필요**: ✅

**Request Body**:
```json
{
  "preview_id": "preview_uuid_here",
  "dataset_id": "dataset_uuid_here",
  "task_type": "forecasting",
  "approved_pipeline_ids": [
    "pipeline_001"
  ]
}
```

**Response** (200 OK):
```json
{
  "job_id": "job_uuid_here",
  "status": "completed",
  "total_processing_time": 12.5,
  "processed_datasets": [
    {
      "preprocessed_dataset_id": "preprocessed_uuid_1",
      "pipeline_id": "pipeline_001",
      "pipeline_name": "계절성 패턴 분석용 표준 파이프라인",
      "row_count": 9985,
      "column_count": 3,
      "file_size": 524288,
      "file_url": "gs://bucket/preprocessed/user_id/preprocessed_uuid_1/preprocessed.csv",
      "processing_time": 12.5,
      "created_at": "2025-10-26T14:55:00Z"
    }
  ],
  "created_at": "2025-10-26T14:55:00Z"
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/preprocessing/execute \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "preview_id": "preview_uuid_here",
    "dataset_id": "dataset_uuid_here",
    "task_type": "forecasting",
    "approved_pipeline_ids": ["pipeline_001"]
  }'
```

---

### 5.3 전처리 작업 상태 조회

**Endpoint**: `GET /api/v1/preprocessing/status/{job_id}`

**설명**: 전처리 작업의 진행 상태를 조회합니다.

**인증 필요**: ✅

**Path Parameters**:
```
job_id: string (required)
```

**Response** (200 OK):
```json
{
  "job_id": "job_uuid_here",
  "status": "completed",  // pending, processing, completed, failed
  "progress": 1.0,
  "current_step": "정규화 완료",
  "total_steps": 3,
  "elapsed_time": 12.5,
  "created_at": "2025-10-26T14:55:00Z",
  "completed_at": "2025-10-26T14:55:12Z"
}
```

**cURL 예시**:
```bash
curl -X GET http://localhost:8000/api/v1/preprocessing/status/job_uuid_here \
  -H "Authorization: Bearer <access_token>"
```

---

## 6. 모델 관리 (Model Management)

### 6.1 Fine-tuning 시작

**Endpoint**: `POST /api/v1/models/finetune`

**설명**: MOMENT 모델 Fine-tuning을 시작합니다 (GPU 학습, 100 epochs).

**인증 필요**: ✅

**Request Body**:
```json
{
  "preprocessed_dataset_id": "preprocessed_uuid_here",
  "task_type": "forecasting",  // required
  "config": {
    "epochs": 100,  // optional, default=100
    "batch_size": 8,  // optional, default=8
    "learning_rate": 0.0001,  // optional, default=0.0001
    "context_length": 512,  // optional, default=512
    "forecast_horizon": 192,  // required for forecasting
    "num_classes": null,  // required for classification
    "gradient_checkpointing": true,  // optional, default=true
    "freeze_encoder": true,  // optional, default=true
    "freeze_embedder": true  // optional, default=true
  }
}
```

**Response** (202 Accepted):
```json
{
  "finetuned_model_id": "model_uuid_here",
  "job_id": "job_uuid_here",
  "status": "queued",
  "message": "Fine-tuning 작업이 시작되었습니다. 100 epochs 학습 예상 시간: 약 1000분",
  "config": {
    "epochs": 100,
    "batch_size": 8,
    "learning_rate": 0.0001,
    "context_length": 512,
    "forecast_horizon": 192
  },
  "created_at": "2025-10-26T15:00:00Z"
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/models/finetune \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "preprocessed_dataset_id": "preprocessed_uuid_here",
    "task_type": "forecasting",
    "config": {
      "epochs": 100,
      "batch_size": 8,
      "learning_rate": 0.0001,
      "forecast_horizon": 192
    }
  }'
```

---

### 6.2 Fine-tuning 상태 조회

**Endpoint**: `GET /api/v1/models/finetune/{job_id}/status`

**설명**: Fine-tuning 작업의 실시간 진행 상태를 조회합니다.

**인증 필요**: ✅

**Path Parameters**:
```
job_id: string (required)
```

**Response** (200 OK):
```json
{
  "job_id": "job_uuid_here",
  "finetuned_model_id": "model_uuid_here",
  "status": "training",  // queued, training, completed, failed
  "progress": 0.67,
  "current_epoch": 67,
  "total_epochs": 100,
  "metrics_history": [
    {
      "epoch": 1,
      "train_loss": 0.1234,
      "val_loss": 0.1456,
      "learning_rate": 0.00005
    },
    {
      "epoch": 2,
      "train_loss": 0.0987,
      "val_loss": 0.1123,
      "learning_rate": 0.00010
    },
    // ... (최근 10개 epoch만 반환)
    {
      "epoch": 67,
      "train_loss": 0.0234,
      "val_loss": 0.0345,
      "learning_rate": 0.00008
    }
  ],
  "best_val_loss": 0.0345,
  "best_epoch": 67,
  "estimated_time_remaining": 1980,  // 초
  "training_started_at": "2025-10-26T15:00:30Z",
  "last_updated": "2025-10-26T21:30:00Z"
}
```

**cURL 예시**:
```bash
curl -X GET http://localhost:8000/api/v1/models/finetune/job_uuid_here/status \
  -H "Authorization: Bearer <access_token>"
```

---

### 6.3 모델 목록 조회

**Endpoint**: `GET /api/v1/models/`

**설명**: 사용자의 모든 Fine-tuned 모델 목록을 조회합니다.

**인증 필요**: ✅

**Query Parameters**:
```
limit: 10  // optional, default=10
offset: 0  // optional, default=0
task_type: forecasting  // optional (forecasting, classification, anomaly_detection)
```

**Response** (200 OK):
```json
{
  "models": [
    {
      "finetuned_model_id": "model_uuid_1",
      "task_type": "forecasting",
      "status": "completed",
      "best_val_loss": 0.0345,
      "best_epoch": 67,
      "total_epochs": 100,
      "dataset_name": "temperature_data",
      "preprocessed_dataset_id": "preprocessed_uuid_1",
      "created_at": "2025-10-26T15:00:00Z",
      "training_completed_at": "2025-10-27T07:40:00Z"
    },
    {
      "finetuned_model_id": "model_uuid_2",
      "task_type": "forecasting",
      "status": "training",
      "current_epoch": 45,
      "total_epochs": 100,
      "progress": 0.45,
      "dataset_name": "sales_data",
      "created_at": "2025-10-26T14:00:00Z"
    }
  ],
  "total": 2,
  "limit": 10,
  "offset": 0
}
```

**cURL 예시**:
```bash
curl -X GET "http://localhost:8000/api/v1/models/?task_type=forecasting&limit=10" \
  -H "Authorization: Bearer <access_token>"
```

---

### 6.4 모델 상세 조회

**Endpoint**: `GET /api/v1/models/{model_id}`

**설명**: Fine-tuned 모델의 상세 정보를 조회합니다.

**인증 필요**: ✅

**Path Parameters**:
```
model_id: string (required)
```

**Response** (200 OK):
```json
{
  "finetuned_model_id": "model_uuid_here",
  "user_id": "user_uuid_here",
  "dataset_id": "dataset_uuid_here",
  "preprocessed_dataset_id": "preprocessed_uuid_here",
  "task_type": "forecasting",
  "status": "completed",
  "config": {
    "base_model": "MOMENT-1-base",
    "task_type": "forecasting",
    "epochs": 100,
    "batch_size": 8,
    "learning_rate": 0.0001,
    "context_length": 512,
    "forecast_horizon": 192,
    "gradient_checkpointing": true,
    "freeze_encoder": true,
    "freeze_embedder": true
  },
  "current_epoch": 100,
  "total_epochs": 100,
  "progress": 1.0,
  "metrics_history": [
    // ... (전체 히스토리)
  ],
  "best_val_loss": 0.0345,
  "best_epoch": 67,
  "final_metrics": {
    "train_loss": 0.0234,
    "val_loss": 0.0345,
    "mse": 0.0012,
    "mae": 0.0089,
    "rmse": 0.0346
  },
  "model_storage_path": "gs://bucket/models/user_id/model_id/checkpoint_best.pth",
  "checkpoint_paths": [
    "gs://bucket/models/user_id/model_id/checkpoint_best.pth"
  ],
  "training_started_at": "2025-10-26T15:00:30Z",
  "training_completed_at": "2025-10-27T07:40:00Z",
  "created_at": "2025-10-26T15:00:00Z",
  "updated_at": "2025-10-27T07:40:00Z"
}
```

**cURL 예시**:
```bash
curl -X GET http://localhost:8000/api/v1/models/model_uuid_here \
  -H "Authorization: Bearer <access_token>"
```

---

### 6.5 모델 삭제

**Endpoint**: `DELETE /api/v1/models/{model_id}`

**설명**: Fine-tuned 모델을 삭제합니다 (Firestore, Firebase Storage, ChromaDB).

**인증 필요**: ✅

**Path Parameters**:
```
model_id: string (required)
```

**Response** (200 OK):
```json
{
  "message": "모델이 성공적으로 삭제되었습니다",
  "deleted_model_id": "model_uuid_here"
}
```

**cURL 예시**:
```bash
curl -X DELETE http://localhost:8000/api/v1/models/model_uuid_here \
  -H "Authorization: Bearer <access_token>"
```

---

### 6.6 유사 모델 검색

**Endpoint**: `POST /api/v1/models/search-similar`

**설명**: RAG 기반으로 유사한 Fine-tuned 모델을 검색합니다.

**인증 필요**: ✅

**Request Body**:
```json
{
  "dataset_characteristics": {
    "domain": "retail",
    "frequency": "daily",
    "row_count": 10000,
    "columns": ["timestamp", "sales", "promotion"]
  },
  "task_type": "forecasting",
  "top_k": 5
}
```

**Response** (200 OK):
```json
{
  "similar_models": [
    {
      "finetuned_model_id": "model_uuid_1",
      "model_name": "retail_sales_forecaster_v2",
      "similarity": 0.94,
      "task_type": "forecasting",
      "domain": "retail",
      "best_val_loss": 0.0234,
      "performance_metrics": {
        "mae": 0.015,
        "rmse": 0.023
      },
      "description": "일일 판매량 예측 모델 (계절성 강화)"
    },
    {
      "finetuned_model_id": "model_uuid_2",
      "model_name": "retail_demand_predictor",
      "similarity": 0.89,
      "task_type": "forecasting",
      "domain": "retail",
      "best_val_loss": 0.0345,
      "performance_metrics": {
        "mae": 0.018,
        "rmse": 0.028
      },
      "description": "수요 예측 모델 (프로모션 효과 반영)"
    }
  ],
  "total": 2
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/models/search-similar \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_characteristics": {
      "domain": "retail",
      "frequency": "daily",
      "row_count": 10000
    },
    "task_type": "forecasting",
    "top_k": 5
  }'
```

---

## 7. 인사이트 예측 (Inference)

### 7.1 인사이트 검증 (LLM 대시보드 생성)

**Endpoint**: `POST /api/v1/models/{model_id}/predict-insight`

**설명**: Fine-tuned 모델로 인사이트를 검증하고 LLM 대시보드를 생성합니다.

**인증 필요**: ✅

**Path Parameters**:
```
model_id: string (required)
```

**Request Body**:
```json
{
  "insight_category": "계절성 패턴 분석",  // required
  "dataset_id": "dataset_uuid_here"  // optional
}
```

**Response** (200 OK):
```json
{
  "prediction_id": "prediction_uuid_here",
  "finetuned_model_id": "model_uuid_here",
  "insight_category": "계절성 패턴 분석",
  "status": "validated",  // validated, rejected, partial

  // LLM 생성 콘텐츠
  "llm_summary": "계절성 패턴이 명확하게 관찰되며, 모델이 주간 단위 반복 패턴을 학습했습니다. Val Loss 0.0345로 안정적인 성능을 보입니다.",

  "llm_analysis": "## 모델 학습 성능 평가\n\n모델은 100 에포크 중 67 에포크에서 최고 성능을 달성했습니다. **Training Loss**: 0.0234, **Validation Loss**: 0.0345로, 과적합 없이 안정적으로 학습되었습니다.\n\n## 인사이트 검증 결과\n\n선택된 \"계절성 패턴 분석\" 인사이트가 예측 결과에 명확히 나타납니다. 향후 192 스텝 예측에서 주간 단위 반복 패턴이 유지되며, 화요일-목요일에 수요가 평균 대비 30% 증가하는 패턴을 정확히 포착했습니다.\n\n## 예측 결과 해석\n\n예측값의 평균은 25.3, 표준편차는 3.2로, 원본 데이터의 통계적 특성을 잘 반영하고 있습니다. 주간 계절성 외에도 일간 변동성이 적절히 모델링되어 있어, 실무에 바로 활용 가능한 수준입니다.\n\n## 신뢰성 평가\n\nVal Loss 0.0345는 동일 도메인의 다른 모델 대비 상위 10% 수준입니다. 예측 신뢰도는 88%로 평가됩니다.",

  "llm_recommendations": [
    "화요일-목요일 재고를 평균 대비 20% 증량하여 수요 급증에 대비하세요",
    "주말 인력을 30% 감축하여 인건비를 절감하세요",
    "프로모션 시작일을 화요일로 설정하여 효과를 극대화하세요"
  ],

  // 실제 예측 데이터
  "predictions": [
    25.3, 26.1, 27.8, 28.5, 27.2, 24.9, 23.1,
    25.5, 26.3, 28.1, 28.7, 27.5, 25.1, 23.4
    // ... (192개 예측값)
  ],

  "confidence_score": 0.88,

  "metrics": {
    "train_loss": 0.0234,
    "val_loss": 0.0345,
    "best_epoch": 67,
    "total_epochs": 100,
    "pred_mean": 25.3,
    "pred_std": 3.2,
    "pred_min": 15.2,
    "pred_max": 34.8,
    "mse": 0.0012,
    "mae": 0.0089,
    "rmse": 0.0346
  },

  // Plotly 차트 JSON
  "chart_config": {
    "data": [
      {
        "type": "scatter",
        "mode": "lines+markers",
        "name": "예측값",
        "x": ["2025-11-01", "2025-11-02", "..."],
        "y": [25.3, 26.1, 27.8, "..."],
        "line": {
          "color": "blue",
          "width": 2
        }
      },
      {
        "type": "scatter",
        "mode": "lines",
        "name": "신뢰 구간 (상한)",
        "x": ["2025-11-01", "2025-11-02", "..."],
        "y": [28.5, 29.3, 31.0, "..."],
        "line": {
          "color": "lightblue",
          "width": 1,
          "dash": "dash"
        },
        "fill": "tonexty"
      }
    ],
    "layout": {
      "title": "계절성 패턴 분석 - 향후 192 스텝 예측",
      "xaxis": {
        "title": "날짜"
      },
      "yaxis": {
        "title": "예측값"
      }
    }
  },

  "created_at": "2025-10-27T08:00:00Z"
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/models/model_uuid_here/predict-insight \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "insight_category": "계절성 패턴 분석",
    "dataset_id": "dataset_uuid_here"
  }'
```

---

## 8. RAG (Retrieval-Augmented Generation)

### 8.1 유사 패턴 검색

**Endpoint**: `POST /api/v1/rag/search`

**설명**: 임베딩으로 유사한 시계열 패턴을 검색합니다.

**인증 필요**: ✅

**Request Body**:
```json
{
  "query_embedding": [0.123, 0.456, 0.789, "...", 1536개],  // required
  "collection_name": "time_series_patterns",  // optional, default="time_series_patterns"
  "top_k": 5,  // optional, default=5
  "where": {  // optional
    "domain": "retail"
  }
}
```

**Response** (200 OK):
```json
{
  "results": [
    {
      "id": "pattern_uuid_1",
      "similarity": 0.94,
      "document": "일일 판매량 데이터, 주간 계절성 명확",
      "metadata": {
        "pattern_type": "weekly_seasonality",
        "domain": "retail",
        "frequency": "daily",
        "quality_score": 0.91,
        "dataset_id": "dataset_uuid_1"
      }
    },
    {
      "id": "pattern_uuid_2",
      "similarity": 0.89,
      "document": "매출 데이터, 프로모션 효과 포함",
      "metadata": {
        "pattern_type": "weekly_seasonality_with_promotion",
        "domain": "retail",
        "frequency": "daily",
        "quality_score": 0.88,
        "dataset_id": "dataset_uuid_2"
      }
    }
  ],
  "total": 2
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/rag/search \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "query_embedding": [0.123, 0.456, "..."],
    "collection_name": "time_series_patterns",
    "top_k": 5,
    "where": {"domain": "retail"}
  }'
```

---

### 8.2 패턴 인덱싱

**Endpoint**: `POST /api/v1/rag/index`

**설명**: 새로운 패턴을 ChromaDB에 인덱싱합니다.

**인증 필요**: ✅

**Request Body**:
```json
{
  "embedding": [0.123, 0.456, 0.789, "...", 1536개],  // required
  "document": "일일 판매량 데이터, 주간 계절성 명확",  // required
  "metadata": {  // required
    "pattern_type": "weekly_seasonality",
    "domain": "retail",
    "frequency": "daily",
    "quality_score": 0.91,
    "dataset_id": "dataset_uuid_here"
  },
  "collection_name": "time_series_patterns"  // optional, default="time_series_patterns"
}
```

**Response** (201 Created):
```json
{
  "id": "pattern_uuid_here",
  "collection_name": "time_series_patterns",
  "message": "패턴이 성공적으로 인덱싱되었습니다",
  "created_at": "2025-10-27T08:10:00Z"
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/rag/index \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "embedding": [0.123, 0.456, "..."],
    "document": "일일 판매량 데이터, 주간 계절성 명확",
    "metadata": {
      "pattern_type": "weekly_seasonality",
      "domain": "retail",
      "frequency": "daily",
      "quality_score": 0.91,
      "dataset_id": "dataset_uuid_here"
    }
  }'
```

---

### 8.3 RAG 통계 조회

**Endpoint**: `GET /api/v1/rag/stats`

**설명**: ChromaDB의 통계 정보를 조회합니다.

**인증 필요**: ✅

**Response** (200 OK):
```json
{
  "collections": [
    {
      "name": "time_series_patterns",
      "count": 1245
    },
    {
      "name": "preprocessing_pipelines",
      "count": 567
    },
    {
      "name": "business_insights",
      "count": 892
    },
    {
      "name": "anomaly_patterns",
      "count": 234
    },
    {
      "name": "finetuned_models",
      "count": 123
    }
  ],
  "total_documents": 3061,
  "embedding_dimension": 1536,
  "last_updated": "2025-10-27T08:10:00Z"
}
```

**cURL 예시**:
```bash
curl -X GET http://localhost:8000/api/v1/rag/stats \
  -H "Authorization: Bearer <access_token>"
```

---

## 9. MOMENT 모델 (Pre-trained)

### 9.1 시계열 예측

**Endpoint**: `POST /api/v1/moment/forecast`

**설명**: Pre-trained MOMENT 모델로 시계열 예측을 수행합니다 (Fine-tuning 없이).

**인증 필요**: ✅

**Request Body**:
```json
{
  "dataset_id": "dataset_uuid_here",  // required
  "horizon": 96  // optional, default=96
}
```

**Response** (200 OK):
```json
{
  "predictions": [25.3, 26.1, 27.8, "...", 96개],
  "confidence_intervals": {
    "lower": [23.1, 23.8, 25.2, "...", 96개],
    "upper": [27.5, 28.4, 30.4, "...", 96개]
  },
  "horizon": 96,
  "created_at": "2025-10-27T08:15:00Z"
}
```

**cURL 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/moment/forecast \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "dataset_uuid_here",
    "horizon": 96
  }'
```

---

### 9.2 시계열 분류

**Endpoint**: `POST /api/v1/moment/classify`

**설명**: Pre-trained MOMENT 모델로 시계열 분류를 수행합니다.

**인증 필요**: ✅

**Request Body**:
```json
{
  "dataset_id": "dataset_uuid_here",  // required
  "num_classes": 3  // required
}
```

**Response** (200 OK):
```json
{
  "predicted_class": 1,
  "class_probabilities": [0.15, 0.72, 0.13],
  "confidence": 0.72,
  "created_at": "2025-10-27T08:20:00Z"
}
```

---

### 9.3 이상치 탐지

**Endpoint**: `POST /api/v1/moment/detect-anomalies`

**설명**: Pre-trained MOMENT 모델로 이상치를 탐지합니다.

**인증 필요**: ✅

**Request Body**:
```json
{
  "dataset_id": "dataset_uuid_here",  // required
  "sensitivity": 0.5  // optional, default=0.5 (0.0~1.0)
}
```

**Response** (200 OK):
```json
{
  "anomaly_scores": [0.12, 0.15, 0.89, 0.92, 0.11, "..."],
  "is_anomaly": [false, false, true, true, false, "..."],
  "threshold": 0.7,
  "anomaly_count": 234,
  "anomaly_ratio": 0.0234,
  "created_at": "2025-10-27T08:25:00Z"
}
```

---

### 9.4 임베딩 생성

**Endpoint**: `POST /api/v1/moment/embeddings`

**설명**: MOMENT 모델로 시계열 임베딩을 생성합니다.

**인증 필요**: ✅

**Request Body**:
```json
{
  "dataset_id": "dataset_uuid_here"  // required
}
```

**Response** (200 OK):
```json
{
  "embeddings": [
    [0.123, 0.456, 0.789, "...", 256개],
    [0.234, 0.567, 0.890, "...", 256개]
    // ... (batch개)
  ],
  "embedding_dimension": 256,
  "batch_size": 32,
  "created_at": "2025-10-27T08:30:00Z"
}
```

---

## 10. 에러 코드

### 10.1 HTTP 상태 코드

| 코드 | 이름 | 설명 |
|------|------|------|
| **200** | OK | 요청 성공 |
| **201** | Created | 리소스 생성 성공 |
| **202** | Accepted | 요청 수락 (비동기 처리) |
| **204** | No Content | 요청 성공, 응답 본문 없음 |
| **400** | Bad Request | 잘못된 요청 (검증 실패) |
| **401** | Unauthorized | 인증 실패 (토큰 없음/만료) |
| **403** | Forbidden | 권한 없음 |
| **404** | Not Found | 리소스 없음 |
| **422** | Unprocessable Entity | 처리 불가능한 엔티티 |
| **500** | Internal Server Error | 서버 내부 오류 |
| **503** | Service Unavailable | 서비스 이용 불가 |

### 10.2 커스텀 에러 코드

| 에러 코드 | 설명 | HTTP 상태 |
|----------|------|-----------|
| `VALIDATION_ERROR` | 데이터 검증 실패 | 400 |
| `AUTHENTICATION_ERROR` | 인증 실패 | 401 |
| `AUTHORIZATION_ERROR` | 권한 없음 | 403 |
| `DATA_NOT_FOUND` | 데이터 없음 | 404 |
| `DATA_UPLOAD_ERROR` | 데이터 업로드 실패 | 400 |
| `SERVICE_ERROR` | 서비스 오류 | 500 |
| `LLM_SERVICE_ERROR` | LLM 서비스 오류 | 500 |
| `RAG_SERVICE_ERROR` | RAG 서비스 오류 | 500 |
| `MOMENT_SERVICE_ERROR` | MOMENT 서비스 오류 | 500 |
| `FIREBASE_ERROR` | Firebase 오류 | 500 |
| `PREPROCESSING_ERROR` | 전처리 오류 | 400 |
| `FINETUNING_ERROR` | Fine-tuning 오류 | 500 |

### 10.3 에러 응답 예시

**400 Bad Request**:
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "데이터 검증에 실패했습니다",
    "details": {
      "field": "email",
      "reason": "유효하지 않은 이메일 형식입니다"
    }
  }
}
```

**401 Unauthorized**:
```json
{
  "success": false,
  "error": {
    "code": "AUTHENTICATION_ERROR",
    "message": "인증에 실패했습니다",
    "details": {
      "reason": "JWT 토큰이 만료되었습니다"
    }
  }
}
```

**404 Not Found**:
```json
{
  "success": false,
  "error": {
    "code": "DATA_NOT_FOUND",
    "message": "데이터를 찾을 수 없습니다",
    "details": {
      "dataset_id": "dataset_uuid_here",
      "reason": "해당 ID의 데이터셋이 존재하지 않습니다"
    }
  }
}
```

**500 Internal Server Error**:
```json
{
  "success": false,
  "error": {
    "code": "SERVICE_ERROR",
    "message": "서버 내부 오류가 발생했습니다",
    "details": {
      "service": "LLMService",
      "reason": "OpenAI API 호출 실패"
    }
  }
}
```

---

## 11. Rate Limiting

**제한**:
- **Free Tier**: 100 requests/hour
- **Pro Tier**: 1000 requests/hour
- **Enterprise Tier**: Unlimited

**헤더**:
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 87
X-RateLimit-Reset: 1698345600
```

**초과 시 응답** (429 Too Many Requests):
```json
{
  "success": false,
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "요청 한도를 초과했습니다",
    "details": {
      "limit": 100,
      "reset_at": "2025-10-27T09:00:00Z"
    }
  }
}
```

---

## 12. 참고 자료

- **OpenAPI Spec**: http://localhost:8000/openapi.json
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **GitHub**: https://github.com/your-org/timeseries-rag-platform
- **Documentation**: [README.md](../README.md), [ARCHITECTURE.md](../ARCHITECTURE.md)

---

**문서 버전**: v2.2.0
**최종 업데이트**: 2025-10-26
**문의**: GitHub Issues

© 2025 RAG 기반 시계열 분석 플랫폼. All rights reserved.
