# 🚀 RAG 기반 시계열 분석 플랫폼

> **Zero-Configuration 시계열 분석**: CSV 파일만 업로드하면 AI가 모든 것을 자동화합니다

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.1.0-red.svg)](https://pytorch.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**시계열 RAG 분석 플랫폼**은 MOMENT Foundation Model과 RAG(Retrieval-Augmented Generation)를 결합하여 시계열 데이터 분석을 완전 자동화하는 지능형 플랫폼입니다.

---

## ✨ 주요 특징

### 🤖 **완전 자동화 AI 워크플로우**
- **Task 추천**: AI가 최적의 분석 과제 제안 (Forecasting, Anomaly Detection, Classification)
- **Insight 추천**: 비즈니스 인사이트 1-3개 자동 도출
- **전처리 파이프라인**: 맞춤형 전처리 10단계 자동 생성
- **Fine-tuning**: MOMENT 모델 자동 학습 (GPU 가속)
- **LLM 대시보드**: 예측 결과 자동 해석 및 비즈니스 추천

### 🧠 **RAG 기반 지식 재사용**
- ChromaDB 벡터 검색으로 유사 사례 학습
- 과거 성공 패턴을 새로운 데이터에 적용
- 5개 컬렉션: 패턴, 파이프라인, 인사이트, 이상치, 모델

### ⚡ **GPU 최적화 Fine-tuning**
- MOMENT Foundation Model (AutonLab)
- Batch Size=8, Gradient Checkpointing, Freeze Layers
- RTX 4070 (12GB VRAM)에서 안정적 실행
- 100 epochs 학습 + 실시간 진행률 추적

### 🎯 **7단계 직관적 워크플로우**
1. **데이터 업로드** → LLM 자동 컬럼 탐지
2. **Task 추천** → AI가 분석 과제 제안
3. **Insight 추천** → 비즈니스 인사이트 도출
4. **전처리 파이프라인** → 미리보기 → 승인 → 실행
5. **Fine-tuning** → GPU 학습 (100 epochs)
6. **Inference** → 인사이트 검증 + LLM 대시보드
7. **Results** → 종합 대시보드

---

## 📊 데모

### 1. 데이터 업로드
```
CSV 파일 업로드 → AI가 자동으로:
✅ 날짜 컬럼 탐지 (LLM)
✅ 타겟 컬럼 탐지 (LLM)
✅ EDA 수행 (통계, 결측치, 패턴)
✅ 임베딩 생성 (텍스트 + 통계)
✅ ChromaDB 인덱싱
```

### 2. AI 에이전트 추천
```
Task Agent: "이 데이터는 Forecasting이 최적입니다 (신뢰도: 92%)"
Insight Agent: "주간 단위 계절성 패턴 발견"
Preprocessing Agent: "결측치 처리 → 이상치 제거 → 정규화 파이프라인 추천"
```

### 3. Fine-tuning 및 예측
```
Fine-tuning: 100 epochs × 10분 = 1000분
→ Best Val Loss: 0.0345 (Epoch 67)

Inference: 192 step 예측
→ LLM 대시보드:
   ✅ 한 줄 요약: "계절성 패턴이 명확하게 관찰되며..."
   📝 상세 분석 (3-5 문단, Markdown)
   💡 비즈니스 추천 사항 (3개)
   📈 Plotly 차트 (인터랙티브)
```

---

## 🛠️ 기술 스택

### Backend
- **Framework**: FastAPI 0.104.1 (비동기 REST API)
- **ML**: PyTorch 2.1.0+cu121, MOMENT-1-base
- **LLM**: OpenAI GPT-4o-mini / GPT-4o
- **Vector DB**: ChromaDB 0.4.18 (RAG)
- **Database**: Firebase (Firestore + Storage)
- **Embedding**: text-embedding-3-small (1536-dim)

### Frontend
- **Framework**: Streamlit 1.28.2
- **Visualization**: Plotly 5.18.0
- **Components**: Cards, Progress Tracker, RAG Viewer

### Infrastructure
- **Container**: Docker + Docker Compose
- **GPU**: NVIDIA Docker (CUDA 12.1)
- **Memory**: 16GB RAM, 4GB shared memory
- **Storage**: Firebase Storage + Docker Volumes

---

## 🚀 빠른 시작

### 사전 요구사항

1. **Hardware**:
   - CPU: 4코어 이상
   - RAM: 16GB 이상 권장
   - GPU: NVIDIA RTX 4070 (12GB) 또는 동급
   - Disk: 50GB 이상

2. **Software**:
   - Docker 24.0+
   - Docker Compose 2.20+
   - NVIDIA Driver 535+ (CUDA 12.1)
   - NVIDIA Container Toolkit

### 설치 및 실행

#### 1. 저장소 클론
```bash
git clone https://github.com/your-org/timeseries-rag-platform.git
cd timeseries-rag-platform
```

#### 2. 환경 변수 설정
```bash
# backend/.env 파일 생성
cp backend/.env.example backend/.env

# 필수 환경 변수 설정
vi backend/.env
```

**backend/.env**:
```env
# OpenAI API
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-4o-mini
AGENT_LLM_MODEL=gpt-4o

# Firebase
FIREBASE_PROJECT_ID=your-project-id
FIREBASE_STORAGE_BUCKET=your-bucket.appspot.com
FIREBASE_SERVICE_ACCOUNT_PATH=./firebase-credentials.json

# JWT
JWT_SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# MOMENT (GPU 최적화)
MOMENT_DEVICE=cuda
MOMENT_BATCH_SIZE=8

# Fine-tuning (GPU 최적화)
FINETUNING_EPOCHS=100
FINETUNING_BATCH_SIZE=8
FINETUNING_LEARNING_RATE=0.0001
FINETUNING_GRADIENT_CHECKPOINTING=True
FINETUNING_FREEZE_ENCODER=True
FINETUNING_FREEZE_EMBEDDER=True

# ChromaDB
CHROMADB_MODE=persistent
CHROMADB_LOCAL_PATH=./data/chromadb
CHROMADB_ANONYMIZED_TELEMETRY=False

# Logging
LOG_LEVEL=INFO
ENVIRONMENT=development
```

#### 3. Firebase 인증 파일 배치
```bash
# Firebase Console에서 서비스 계정 JSON 다운로드
# backend/ 폴더에 firebase-credentials.json 저장
cp /path/to/firebase-credentials.json backend/
```

#### 4. Docker Compose 실행
```bash
# 이미지 빌드 및 컨테이너 실행
docker compose up -d

# 로그 확인
docker compose logs -f backend

# 또는 모든 서비스 로그
docker compose logs -f
```

#### 5. Health Check
```bash
# Backend Health Check
curl http://localhost:8000/health

# 응답 예시
{
  "status": "healthy",
  "services": {
    "firebase": {"status": "healthy", ...},
    "llm": {"status": "healthy", ...},
    "rag": {"status": "healthy", "collections": 5},
    "moment": {"status": "healthy", "device": "cuda"},
    ...
  }
}
```

#### 6. 접속
- **Frontend**: http://localhost:8501
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs (Swagger UI)
- **API Redoc**: http://localhost:8000/redoc (ReDoc)

---

## 📁 프로젝트 구조

```
timeseries-rag-platform/
├── backend/                        # Backend (FastAPI)
│   ├── app/
│   │   ├── api/v1/                 # API 라우터 (9개 파일)
│   │   │   ├── auth.py             # 인증 API
│   │   │   ├── data.py             # 데이터 관리 API
│   │   │   ├── agents.py           # AI 에이전트 API
│   │   │   ├── preprocessing.py    # 전처리 API
│   │   │   ├── models.py           # Fine-tuning API
│   │   │   ├── inference.py        # 인사이트 예측 API
│   │   │   ├── moment.py           # MOMENT 모델 API
│   │   │   ├── rag.py              # RAG API
│   │   │   └── analysis.py         # 분석 API (deprecated)
│   │   ├── core/                   # 핵심 설정
│   │   │   ├── config.py           # 환경 변수
│   │   │   ├── security.py         # JWT 인증
│   │   │   ├── exceptions.py       # 커스텀 예외
│   │   │   ├── dependencies.py     # 의존성 주입
│   │   │   └── error_handlers.py   # 에러 핸들러
│   │   ├── services/               # 비즈니스 로직 (11개 서비스)
│   │   │   ├── base_service.py     # 베이스 서비스
│   │   │   ├── database_service.py # Firebase 서비스
│   │   │   ├── llm_service.py      # LLM 서비스 (GPT-4)
│   │   │   ├── rag_service.py      # RAG 서비스 (ChromaDB)
│   │   │   ├── embedding_service.py # 임베딩 서비스
│   │   │   ├── preprocessing_service.py # 전처리 서비스
│   │   │   ├── moment_service.py   # MOMENT 서비스
│   │   │   ├── finetuning_service.py # Fine-tuning 서비스
│   │   │   ├── visualization_service.py # 시각화 서비스
│   │   │   ├── base_agent.py       # 에이전트 베이스
│   │   │   ├── task_recommendation_agent.py # Task Agent
│   │   │   ├── insight_recommendation_agent.py # Insight Agent
│   │   │   └── preprocessing_recommendation_agent.py # Preprocessing Agent
│   │   ├── models/                 # 데이터 모델
│   │   │   ├── schemas.py          # Firestore 스키마
│   │   │   ├── dto.py              # Request/Response DTO
│   │   │   └── enums.py            # Enum 정의
│   │   ├── data/                   # PyTorch Dataset 클래스
│   │   │   └── moment_dataset.py   # 3개 Task별 Dataset
│   │   ├── repositories/           # 데이터 접근 계층
│   │   │   └── agent_repository.py # Agent 추천 조회
│   │   ├── utils/                  # 유틸리티
│   │   │   ├── data_loader.py      # 데이터 로더
│   │   │   ├── prompt_builder.py   # 프롬프트 생성
│   │   │   ├── pipeline_helpers.py # 파이프라인 헬퍼
│   │   │   ├── permissions.py      # 권한 관리
│   │   │   └── logging_utils.py    # 로깅 유틸
│   │   └── main.py                 # 앱 진입점
│   ├── tests/                      # 테스트
│   │   ├── api/                    # API 테스트
│   │   ├── services/               # 서비스 테스트
│   │   └── utils/                  # 유틸 테스트
│   ├── requirements.txt            # Python 의존성
│   ├── Dockerfile                  # Backend Dockerfile
│   └── .env                        # 환경 변수 (gitignore)
├── frontend/                       # Frontend (Streamlit)
│   ├── app.py                      # 메인 앱 (랜딩)
│   ├── pages/                      # 7단계 워크플로우
│   │   ├── 1_📊_Dashboard.py       # 대시보드
│   │   ├── 2_📤_Upload.py          # 데이터 업로드
│   │   ├── 3_🎯_Task_Agent.py      # Task 추천
│   │   ├── 4_💡_Insight_Agent.py   # Insight 추천
│   │   ├── 5_🔧_Preprocessing_Agent.py # 전처리
│   │   ├── 6_🚀_FineTuning.py      # Fine-tuning
│   │   ├── 7_📈_Results.py         # 결과 대시보드
│   │   └── 8_📚_Models.py          # 모델 관리
│   ├── components/                 # UI 컴포넌트
│   │   ├── charts.py               # Plotly 차트
│   │   ├── cards.py                # 정보 카드
│   │   ├── progress_tracker.py     # 진행률 표시
│   │   └── rag_viewer.py           # RAG 참조 뷰어
│   ├── utils/                      # 유틸리티
│   │   ├── api_client.py           # Backend API 클라이언트
│   │   └── ui_helpers.py           # UI 헬퍼 함수
│   ├── requirements.txt            # Python 의존성
│   └── Dockerfile                  # Frontend Dockerfile
├── docs/                           # 문서 (신규)
│   ├── API_REFERENCE.md            # API 명세서
│   ├── DATABASE_SCHEMA.md          # DB 스키마
│   └── INTERFACES.md               # 인터페이스 정의
├── finetuned_models/               # Fine-tuned 모델 저장소 (Volume)
├── data/
│   └── chromadb/                   # ChromaDB Persistent 저장소 (Volume)
├── .claude/commands/
│   └── start.md                    # 개발 가이드
├── docker-compose.yml              # Docker Compose 설정
├── ARCHITECTURE.md                 # 상세 아키텍처 (신규)
├── README.md                       # 현재 문서 (신규)
├── LICENSE                         # 라이센스
└── .gitignore                      # Git ignore
```

---

## 📖 7단계 워크플로우 설명

### Step 1: 데이터 업로드 📤
**목적**: CSV 파일 업로드 및 EDA

**사용자 작업**:
1. CSV 파일 선택
2. 메타데이터 입력 (domain, frequency)
3. 날짜/타겟 컬럼 지정 (또는 LLM 자동 탐지)

**AI 자동화**:
- ✅ LLM이 날짜/타겟 컬럼 자동 탐지
- ✅ EDA 수행 (통계, 결측치, 패턴)
- ✅ 임베딩 생성 (텍스트 + 통계)
- ✅ ChromaDB 인덱싱
- ✅ Firebase Storage 업로드

**출력**: `dataset_id`

---

### Step 2: Task 추천 🎯
**목적**: AI가 최적의 분석 과제 추천

**AI 자동화**:
1. RAG 검색: 유사 데이터셋 검색 (top_k=5)
2. LLM 분석: Few-shot Learning으로 Task 추천
3. 신뢰도 점수 계산 (0.0~1.0)

**추천 Task**:
- **Forecasting**: 시계열 예측 (매출, 수요, 트래픽)
- **Anomaly Detection**: 이상치 탐지 (장애, 사기)
- **Classification**: 시계열 분류 (패턴 인식)
- **Clustering**: 시계열 클러스터링 (세그먼트)

**사용자 작업**: 추천된 Task 중 1개 선택

**출력**: `selected_task_type`

---

### Step 3: Insight 추천 💡
**목적**: 비즈니스 인사이트 1-3개 도출

**AI 자동화**:
1. 데이터 패턴 분석 (계절성, 추세, 이상치)
2. RAG 검색: 유사 인사이트 검색 (domain 필터)
3. LLM Chain-of-Thought: 도메인 특화 인사이트 생성

**인사이트 예시**:
- **계절성 패턴 분석**: "주간 단위로 명확한 반복 패턴 관찰"
- **추세 변화 감지**: "최근 4주간 상승 추세, 월평균 5% 성장"
- **변동성 모니터링**: "야간 시간대 변동성 2배 증가"

**사용자 작업**: 인사이트 1-3개 선택

**출력**: `selected_insights`

---

### Step 4: 전처리 파이프라인 🔧
**목적**: 인사이트별 맞춤형 전처리 파이프라인 생성

**AI 자동화**:
1. 인사이트별 템플릿 매칭
2. RAG 검색: 유사 파이프라인 검색
3. LLM 최적화: 파이프라인 커스터마이즈

**10가지 전처리 스텝**:
- `missing_value_imputation` (결측치 처리)
- `outlier_removal` (이상치 제거)
- `normalization` (정규화)
- `standardization` (표준화)
- `detrending` (트렌드 제거)
- `differencing` (차분)
- `log_transform` (로그 변환)
- `seasonal_decomposition` (계절성 분해)
- `moving_average` (이동 평균)
- `feature_engineering` (특성 공학)

**사용자 작업**:
1. 추천된 파이프라인 1-3개 선택
2. [미리보기 생성] 클릭 → 원본 vs 전처리 비교
3. 승인할 파이프라인 선택
4. [전처리 실행] 클릭

**출력**: `preprocessed_dataset_ids`

---

### Step 5: Fine-tuning 🚀
**목적**: MOMENT 모델 Fine-tuning (GPU 가속)

**사용자 작업**:
1. 전처리 데이터셋 선택
2. Fine-tuning 설정 (epochs=100, batch_size=8, lr=1e-4)
3. [Fine-tuning 시작] 클릭

**AI 자동화**:
1. PyTorch Dataset 생성 (Task별 클래스)
2. Train/Val DataLoader 생성 (80/20 split)
3. 모델 로드 (freeze_encoder=True, gradient_checkpointing=True)
4. Training Loop (100 epochs)
   - Mixed-precision training (AMP)
   - Gradient clipping (max_norm=5.0)
   - OneCycleLR scheduler
   - 5 epoch마다 GPU 캐시 정리
   - 매 epoch Firestore 업데이트 (진행률)
5. 모델 저장 (checkpoint_best.pth)
6. Firebase Storage 업로드
7. ChromaDB 인덱싱

**실시간 모니터링**:
- 진행률 (0-100%)
- 학습 곡선 (train_loss, val_loss)
- 예상 남은 시간

**출력**: `finetuned_model_id`

---

### Step 6: Inference (인사이트 검증) 📈
**목적**: Fine-tuned 모델로 인사이트 검증

**사용자 작업**:
1. Fine-tuned 모델 선택
2. 검증할 인사이트 선택 (Step 3에서 선택한 인사이트 중 1개)
3. [인사이트 검증] 클릭

**AI 자동화**:
1. Fine-tuned 모델 로드
2. 전처리 데이터 로드
3. 모델 추론 실행
   - Forecasting: 192 step 예측
   - Classification: 클래스 확률
   - Anomaly Detection: 이상치 점수
4. **LLM 대시보드 생성** (핵심 기능!)
   - 입력: insight_info, predictions, metrics, model_info
   - LLM 분석: 학습 성능 평가 + 예측 결과 해석
   - 출력: summary, analysis, recommendations, chart
5. Plotly 차트 생성 (예측 결과 시각화)
6. Firestore 저장

**LLM 대시보드 예시**:
```
✅ 한 줄 요약:
"계절성 패턴이 명확하게 관찰되며, 모델이 주간 단위 반복 패턴을 학습했습니다."

📝 상세 분석 (3-5 문단, Markdown):
## 모델 학습 성능 평가
Training Loss: 0.0234, Validation Loss: 0.0345
Best Epoch: 67/100

모델은 67 에포크에서 최고 성능을 달성했으며...

## 인사이트 검증 결과
선택된 "계절성 패턴 분석" 인사이트가 예측 결과에 명확히 나타납니다...

## 예측 결과 해석
향후 192 step 예측에서 주간 단위 반복 패턴이 유지됩니다...

💡 비즈니스 추천 사항:
1. 화요일-목요일 재고 20% 증량
2. 주말 인력 30% 감축
3. 프로모션 타이밍 최적화 (화요일 시작)

📈 Plotly 차트 (인터랙티브)
[예측 결과 시각화]

📊 성능 지표:
- Train Loss: 0.0234
- Val Loss: 0.0345
- Best Epoch: 67 / 100
- Pred Mean: 25.3
- Pred Std: 3.2
```

**출력**: `inference_result_id`

---

### Step 7: Results (종합 대시보드) 📊
**목적**: 모든 검증 결과 종합

**표시 정보**:
- 모든 검증 결과 목록
- 각 결과 카드:
  - 인사이트 카테고리
  - 검증 상태 (validated/rejected/partial)
  - 신뢰도 점수
  - LLM 요약
- 상세 보기 버튼 → Step 6 대시보드로 이동

---

## 🔧 주요 설정

### GPU 최적화 설정
```env
# backend/.env

# MOMENT 모델 설정
MOMENT_DEVICE=cuda
MOMENT_BATCH_SIZE=8  # 32 → 8 (메모리 75% 절감)
MOMENT_MAX_SEQUENCE_LENGTH=512

# Fine-tuning 설정 (GPU 최적화)
FINETUNING_EPOCHS=100
FINETUNING_BATCH_SIZE=8
FINETUNING_LEARNING_RATE=0.0001

# GPU 최적화 기법
FINETUNING_GRADIENT_CHECKPOINTING=True  # 메모리 50% 절감
FINETUNING_FREEZE_ENCODER=True          # 파라미터 40% 감소
FINETUNING_FREEZE_EMBEDDER=True         # 파라미터 20% 감소
```

### LLM 모델 설정
```env
# OpenAI 모델
OPENAI_MODEL=gpt-4o-mini          # 일반 작업 (비용 효율적)
AGENT_LLM_MODEL=gpt-4o            # AI 에이전트 (추론 능력 우수)
EMBEDDING_MODEL=text-embedding-3-small  # 임베딩 (1536-dim)

# API Key
OPENAI_API_KEY=sk-your-api-key-here
```

### ChromaDB 설정
```env
# ChromaDB 모드
CHROMADB_MODE=persistent
CHROMADB_LOCAL_PATH=./data/chromadb

# 텔레메트리 비활성화
CHROMADB_ANONYMIZED_TELEMETRY=False

# RAG 검색 설정
RAG_TOP_K=5
RAG_SIMILARITY_THRESHOLD=0.7
```

---

## 📚 문서

프로젝트의 상세 문서는 다음 위치에 있습니다:

- **[ARCHITECTURE.md](ARCHITECTURE.md)** - 상세 아키텍처 문서 (~800줄)
  - 시스템 개요, 레이어 아키텍처, 서비스 아키텍처
  - AI 에이전트 시스템, 데이터 플로우
  - 보안, 배포, 성능 최적화, 확장성

- **[docs/API_REFERENCE.md](docs/API_REFERENCE.md)** - API 명세서 (~1000줄)
  - 전체 API 엔드포인트 (35개)
  - Request/Response 예시
  - 에러 코드 및 처리

- **[docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md)** - DB 스키마 (~600줄)
  - Firestore 컬렉션 (8개)
  - Firebase Storage 구조
  - ChromaDB 컬렉션 (5개)

- **[docs/INTERFACES.md](docs/INTERFACES.md)** - 인터페이스 정의 (~500줄)
  - Frontend ↔ Backend 인터페이스
  - Backend 서비스 간 인터페이스
  - DTO/Schema 매핑

- **[.claude/commands/start.md](.claude/commands/start.md)** - 개발 가이드 (~900줄)
  - 프로젝트 개요, 기술 스택
  - 핵심 컴포넌트, 개발 원칙
  - 트러블슈팅, 체크리스트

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

# 4. GPU 메모리 확인
nvidia-smi
```

### 2. Firebase 업로드 실패

**증상**: `403 Forbidden`

**해결**:
```bash
# Firebase 인증 파일 확인
ls -la backend/firebase-credentials.json

# Firebase Console에서 Storage 규칙 확인:
# allow read, write: if request.auth != null;
```

### 3. ChromaDB 초기화 오류

**증상**: `Failed to send telemetry event`

**해결**: 무해한 경고, 무시 가능
```env
CHROMADB_ANONYMIZED_TELEMETRY=False
```

### 4. 포트 충돌

**증상**: `Address already in use`

**해결**:
```bash
# 사용 중인 포트 확인
sudo lsof -i :8000  # Backend
sudo lsof -i :8501  # Frontend
sudo lsof -i :8001  # ChromaDB

# 프로세스 종료
sudo kill -9 <PID>

# 또는 Docker Compose 재시작
docker compose down
docker compose up -d
```

---

## 🧪 테스트

### Backend 테스트 실행
```bash
# 전체 테스트
docker compose exec backend pytest

# 특정 테스트
docker compose exec backend pytest tests/api/test_auth.py

# 커버리지 확인
docker compose exec backend pytest --cov=app --cov-report=html
```

### 테스트 구조
```
backend/tests/
├── api/                # API 테스트
│   ├── test_auth.py    # 인증 API 테스트
│   ├── test_data.py    # 데이터 API 테스트
│   └── test_analysis.py # 분석 API 테스트
├── services/           # 서비스 테스트
│   ├── test_preprocessing_service.py
│   └── test_visualization_service.py
└── utils/              # 유틸 테스트
    ├── test_permissions.py
    ├── test_pipeline_helpers.py
    └── test_prompt_builder.py
```

---

## 🤝 기여

프로젝트에 기여하고 싶으신가요? 환영합니다!

### 기여 방법

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### 코딩 스타일

- **Type Hints**: 모든 함수에 타입 힌트 적용
- **Docstring**: Google Style Docstring
- **Async/Await**: 비동기 함수 사용
- **에러 처리**: 구조화된 예외 처리
- **로깅**: loguru 사용, 한글 로그 메시지

**예시**:
```python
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
    logger.info(f"✅ 데이터 전처리 시작 - dataset_id: {dataset_id}")
    # ...
```

---

## 📄 라이센스

이 프로젝트는 MIT 라이센스 하에 배포됩니다. 자세한 내용은 [LICENSE](LICENSE) 파일을 참조하세요.

---

## 🙏 감사의 말

이 프로젝트는 다음 오픈소스 프로젝트를 사용합니다:

- **[MOMENT](https://github.com/moment-timeseries-foundation-model/moment)** - 시계열 Foundation Model
- **[FastAPI](https://fastapi.tiangolo.com/)** - 현대적인 웹 프레임워크
- **[PyTorch](https://pytorch.org/)** - 딥러닝 프레임워크
- **[ChromaDB](https://www.trychroma.com/)** - 벡터 데이터베이스
- **[Streamlit](https://streamlit.io/)** - 빠른 웹 앱 개발
- **[OpenAI](https://openai.com/)** - LLM 및 임베딩 API

---

## 📞 문의

- **GitHub Issues**: [Issues 페이지](https://github.com/your-org/timeseries-rag-platform/issues)
- **Email**: your-email@example.com
- **Discord**: [Discord 서버](https://discord.gg/your-server)

---

**⭐ 이 프로젝트가 유용하셨다면 Star를 눌러주세요!**

© 2025 RAG 기반 시계열 분석 플랫폼. All rights reserved.
