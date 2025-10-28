# SAMP Frontend 구현 가이드

## 🎯 구현 완료 현황

### ✅ 완료된 기능

#### 페이지 (11개)
1. **LandingPage.tsx** - 홈화면/마케팅 페이지
2. **LoginPage.tsx** - 로그인
3. **RegisterPage.tsx** - 회원가입
4. **UploadPage.tsx** - Step 1: 데이터 업로드
5. **TaskPage.tsx** - Step 2: 분석 방법 선택
6. **InsightPage.tsx** - Step 3: 인사이트 확인
7. **PreprocessingPage.tsx** - Step 4: 데이터 정리 ⭐ NEW
8. **FineTuningPage.tsx** - Step 5: AI 학습 ⭐ NEW
9. **InferencePage.tsx** - Step 6: 결과 분석 ⭐ NEW
10. **ResultsPage.tsx** - Step 7: 최종 결과 ⭐ NEW

#### 컴포넌트
- **Sidebar.tsx** - 7단계 진행 상황 표시 사이드바

#### 서비스
- **api.ts** - 백엔드 API 클라이언트 (35개 엔드포인트)

#### 타입
- **types/index.ts** - TypeScript 타입 정의

#### 라우팅
- **App.tsx** - React Router 기반 라우팅
  - Public Routes: `/`, `/login`, `/register`
  - Protected Route: `/dashboard`

## 🔧 백엔드 API 연동 상세

### 1. 인증 (Authentication)

#### 회원가입
```typescript
// POST /api/v1/auth/register
const response = await api.register(email, password, organization);
// Response: { user_id, access_token, refresh_token }
```

#### 로그인
```typescript
// POST /api/v1/auth/login
const response = await api.login(email, password);
// Response: { access_token, refresh_token }
```

### 2. Step 1: 데이터 업로드

```typescript
// POST /api/v1/data/upload
const response = await api.uploadDataset(file, datasetName);
// FormData: { user_id, file, name }
// Response: { dataset_id, name, row_count, column_count, ... }
```

**중요**: 
- `user_id`는 localStorage에서 자동으로 가져옴
- 파일은 `multipart/form-data`로 전송
- Content-Type은 자동 설정됨

### 3. Step 2: 태스크 추천

```typescript
// POST /api/v1/agents/recommend-task
const response = await api.recommendTask(datasetId);
// Request: { dataset_id }
// Response: { recommendations: [], top_recommendation }
```

### 4. Step 3: 인사이트 추천

```typescript
// POST /api/v1/agents/recommend-insights
const response = await api.recommendInsights(datasetId, selectedTask);
// Request: { dataset_id, task_type }
// Response: { insights: [], top_insights: [], overall_strategy }
```

### 5. Step 4: 전처리 추천

```typescript
// POST /api/v1/agents/recommend-preprocessing
const response = await api.recommendPreprocessing(
  datasetId,
  selectedTask,
  selectedInsights
);
// Request: { dataset_id, task_type, selected_insights: [] }
// Response: { preprocessing_plans: [], recommended_plan_ids: [] }
```

### 6. Step 5: Fine-tuning

#### 세션 초기화
```typescript
// POST /api/v1/analysis/initialize
const sessionData = await api.initializeAnalysis(datasetId);
// Response: { session_id }
```

#### 전처리 실행
```typescript
// POST /api/v1/analysis/preprocess
const result = await api.executePreprocessing(
  sessionId,
  preprocessingPlanIds
);
// Response: { job_id, status }
```

#### Job 상태 확인 (Polling)
```typescript
// GET /api/v1/analysis/job/{job_id}/status
const status = await api.getJobStatus(jobId);
// Response: { status, result: { preprocessed_data_ids: [] } }
```

#### Fine-tuning 시작
```typescript
// POST /api/v1/moment/finetune
const job = await api.startFineTuning(
  preprocessedDataIds,
  taskType,
  taskParams
);
// Response: { finetune_job_id, status, epochs, estimated_time }
```

#### Fine-tuning 상태 확인 (Polling)
```typescript
// GET /api/v1/moment/finetune/{job_id}/status
const status = await api.getFineTuningStatus(jobId);
// Response: { 
//   job_id, status, progress, 
//   current_epoch, total_epochs, 
//   metrics: { train_loss, val_loss }
// }
```

### 7. Step 6: 추론 (Inference)

#### 모델 저장
```typescript
// POST /api/v1/models/save
const model = await api.saveModel(finetuneJobId, modelName, description);
// Response: { model_id, saved_path }
```

#### 예측 (Forecasting)
```typescript
// POST /api/v1/moment/forecast
const result = await api.forecast(
  preprocessedDataId,
  horizon,
  modelId
);
// Response: { forecast_id, predictions: [], metrics: { mae, rmse, mape } }
```

#### 분류 (Classification)
```typescript
// POST /api/v1/moment/classify
const result = await api.classify(
  preprocessedDataId,
  numClasses,
  modelId
);
// Response: { classification_id, predictions: [], probabilities: [] }
```

#### 이상치 탐지 (Anomaly Detection)
```typescript
// POST /api/v1/moment/detect-anomalies
const result = await api.detectAnomalies(
  preprocessedDataId,
  sensitivity,
  modelId
);
// Response: { anomaly_id, anomalies: [], summary: {} }
```

### 8. Step 7: 최종 결과

#### 인사이트 생성
```typescript
// POST /api/v1/insights/generate
const insights = await api.generateInsights(
  sessionId,
  resultIds,
  'executive' // or 'technical', 'operational'
);
// Response: {
//   insight_id, summary, detailed_insights: [],
//   recommendations: [], visualizations: []
// }
```

#### 보고서 다운로드
```typescript
// GET /api/v1/insights/{insight_id}/report?format={format}
const blob = await api.downloadInsightReport(insightId, 'pdf');
// format: 'pdf' | 'html' | 'pptx'
```

## 🚨 중요 구현 사항

### 1. Polling 패턴

Fine-tuning과 전처리는 시간이 오래 걸리므로 Polling 패턴 사용:

```typescript
const pollTrainingStatus = async (jobId: string) => {
  const pollInterval = setInterval(async () => {
    try {
      const status = await api.getFineTuningStatus(jobId);
      
      if (status.status === 'completed') {
        clearInterval(pollInterval);
        // 완료 처리
      } else if (status.status === 'failed') {
        clearInterval(pollInterval);
        // 에러 처리
      }
    } catch (error) {
      clearInterval(pollInterval);
      // 에러 처리
    }
  }, 5000); // 5초마다 확인
};
```

### 2. 에러 처리

모든 API 호출은 try-catch로 감싸기:

```typescript
try {
  const response = await api.someEndpoint(params);
  // 성공 처리
} catch (err: any) {
  console.error('❌ Error:', err);
  setError(err.message || '오류가 발생했습니다');
}
```

### 3. 로딩 상태

모든 비동기 작업에 로딩 상태 표시:

```typescript
const [isLoading, setIsLoading] = useState(false);

const fetchData = async () => {
  setIsLoading(true);
  try {
    // API 호출
  } finally {
    setIsLoading(false);
  }
};
```

### 4. 인증 토큰 관리

```typescript
// 로그인 시 저장
localStorage.setItem('access_token', response.access_token);
localStorage.setItem('refresh_token', response.refresh_token);

// Protected Route에서 확인
const isAuthenticated = !!localStorage.getItem('access_token');
```

### 5. User ID 관리

```typescript
// api.ts에서 자동 생성 및 관리
const generateUserId = (): string => {
  let userId = localStorage.getItem('user_id');
  if (!userId) {
    userId = 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, ...);
    localStorage.setItem('user_id', userId);
  }
  return userId;
};
```

## 🐛 알려진 이슈 및 해결 방법

### Issue 1: CORS 오류

**증상**: API 호출 시 CORS 에러 발생

**해결**:
```python
# FastAPI backend
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Issue 2: 파일 업로드 실패

**증상**: FormData 전송 시 400 Bad Request

**해결**:
- `user_id` 필드 필수 확인
- `name` 필드 필수 확인
- Content-Type은 자동 설정되므로 수동 설정 금지

```typescript
const formData = new FormData();
formData.append("user_id", userId);
formData.append("file", file);
formData.append("name", name);
// Content-Type 헤더 설정 금지!
```

### Issue 3: Fine-tuning 시간 초과

**증상**: Fine-tuning이 너무 오래 걸림

**해결**:
- Polling 간격 조정 (5초 → 10초)
- 최대 대기 시간 설정
- 백그라운드 실행 안내 메시지 표시

### Issue 4: React Router 404

**증상**: 새로고침 시 404 에러

**해결**:
```javascript
// vite.config.ts
export default defineConfig({
  // ...
  server: {
    historyApiFallback: true,
  },
});
```

## 📝 추가 구현이 필요한 사항

### 1. InferencePage - preprocessed_data_id 전달

현재 하드코딩된 부분을 실제 데이터로 교체:

```typescript
// 현재 (InferencePage.tsx)
const preprocessedDataId = 'preprocessed_data_id'; // TODO

// 개선 방안
// FineTuningPage에서 preprocessedDataIds를 App.tsx로 전달
// App.tsx에서 InferencePage로 props 전달
```

### 2. ResultsPage - sessionId 전달

```typescript
// FineTuningPage에서 sessionId를 App.tsx로 전달
const [sessionId, setSessionId] = useState<string | null>(null);

// App.tsx
<ResultsPage sessionId={sessionId} resultIds={resultIds} />
```

### 3. 시각화 컴포넌트

Plotly 차트 렌더링 추가 필요:

```typescript
// ResultsPage.tsx
import Plot from 'react-plotly.js';

{insightData.visualizations.map((viz, index) => (
  <Plot
    key={index}
    data={viz.data}
    layout={viz.layout}
  />
))}
```

### 4. 토큰 갱신 (Refresh Token)

```typescript
// api.ts에 인터셉터 추가
if (response.status === 401) {
  const refreshToken = localStorage.getItem('refresh_token');
  const newTokens = await api.refreshToken(refreshToken);
  localStorage.setItem('access_token', newTokens.access_token);
  // 원래 요청 재시도
}
```

## 🎨 디자인 개선 제안

현재는 기본 Tailwind 스타일만 적용되어 있습니다. 추후 개선 시:

1. **애니메이션 추가**
   - Framer Motion 사용
   - 페이지 전환 애니메이션
   - 프로그레스 바 애니메이션

2. **차트 라이브러리 통합**
   - Recharts 활용
   - 실시간 업데이트 차트

3. **반응형 개선**
   - 모바일 최적화
   - 태블릿 레이아웃

4. **접근성 개선**
   - ARIA 라벨 추가
   - 키보드 네비게이션

## 🧪 테스트 가이드

### 전체 워크플로우 테스트

1. **회원가입/로그인**
   - `/register` → 회원가입
   - `/login` → 로그인
   - 토큰 저장 확인

2. **Step 1: 업로드**
   - CSV 파일 선택
   - 업로드 진행률 확인
   - 통계 표시 확인

3. **Step 2: 태스크**
   - AI 추천 확인
   - 태스크 선택

4. **Step 3: 인사이트**
   - 인사이트 목록 확인
   - 복수 선택

5. **Step 4: 전처리**
   - 전처리 플랜 확인
   - 선택 및 다음

6. **Step 5: Fine-tuning**
   - 초기화 대기
   - 학습 시작
   - 프로그레스 확인
   - 완료 후 자동 이동

7. **Step 6: 추론**
   - 모델 저장 확인
   - 추론 결과 확인

8. **Step 7: 결과**
   - 종합 인사이트 확인
   - 보고서 다운로드

### API 테스트

브라우저 콘솔에서:

```javascript
// API 연결 확인
await api.healthCheck();

// 개별 엔드포인트 테스트
const response = await api.uploadDataset(file, 'test');
console.log(response);
```

## 📞 문의 및 지원

구현 중 문제가 발생하면:

1. 브라우저 콘솔 확인 (F12)
2. 네트워크 탭에서 API 응답 확인
3. 백엔드 로그 확인
4. README.md의 트러블슈팅 섹션 참조

---

**구현 완료된 모든 파일은 `/mnt/user-data/outputs/` 디렉토리에 있습니다.**
