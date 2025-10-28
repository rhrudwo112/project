# SAMP Frontend - Smart AI Model Platform

## 📋 개요

SAMP는 초보자를 위한 스마트 AI 모델 플랫폼입니다. 코딩 없이 CSV 파일만 업로드하면 AI가 자동으로 최적의 분석 방법을 추천하고, MOMENT 모델을 활용한 고성능 예측 모델을 생성합니다.

## 🎯 주요 기능

### 7단계 워크플로우
1. **데이터 업로드**: CSV 파일 업로드 및 기본 통계 확인
2. **분석 방법 선택**: AI가 추천하는 최적의 태스크 선택
3. **인사이트 확인**: 데이터에서 발견된 핵심 인사이트 확인
4. **데이터 정리**: AI가 추천한 전처리 방법 적용
5. **AI 학습**: MOMENT 모델 Fine-tuning (100 Epochs)
6. **결과 분석**: 예측/분류/이상치 탐지 결과 확인
7. **최종 결과**: 종합 인사이트 및 보고서 다운로드

### 인증 시스템
- 회원가입/로그인
- JWT 토큰 기반 인증
- Protected Routes

## 🚀 설치 및 실행

### 1. 의존성 설치

```bash
npm install
```

### 2. 환경 변수 설정

`.env.example`을 복사하여 `.env` 파일 생성:

```bash
cp .env.example .env
```

`.env` 파일 내용:
```
VITE_API_URL=http://localhost:8011/api/v1
VITE_DEV_MODE=true
```

### 3. 개발 서버 실행

```bash
npm run dev
```

개발 서버가 `http://localhost:5173`에서 실행됩니다.

### 4. 프로덕션 빌드

```bash
npm run build
```

빌드된 파일은 `dist/` 디렉토리에 생성됩니다.

## 📁 프로젝트 구조

```
/
├── src/
│   ├── components/
│   │   └── Sidebar.tsx           # 워크플로우 사이드바
│   ├── pages/
│   │   ├── LandingPage.tsx       # 홈화면
│   │   ├── LoginPage.tsx         # 로그인
│   │   ├── RegisterPage.tsx      # 회원가입
│   │   ├── UploadPage.tsx        # Step 1: 데이터 업로드
│   │   ├── TaskPage.tsx          # Step 2: 분석 방법 선택
│   │   ├── InsightPage.tsx       # Step 3: 인사이트 확인
│   │   ├── PreprocessingPage.tsx # Step 4: 데이터 정리
│   │   ├── FineTuningPage.tsx    # Step 5: AI 학습
│   │   ├── InferencePage.tsx     # Step 6: 결과 분석
│   │   └── ResultsPage.tsx       # Step 7: 최종 결과
│   ├── services/
│   │   └── api.ts                # API 클라이언트
│   ├── types/
│   │   └── index.ts              # TypeScript 타입 정의
│   ├── App.tsx                   # 메인 앱 (라우팅 포함)
│   └── main.tsx                  # 엔트리 포인트
├── package.json
├── tsconfig.json
├── vite.config.ts
└── tailwind.config.js
```

## 🔌 백엔드 연동

### API Base URL

기본값: `http://localhost:8011/api/v1`

환경 변수로 변경 가능:
```bash
VITE_API_URL=https://your-backend-api.com/api/v1
```

### 주요 엔드포인트

#### 인증
- `POST /auth/register` - 회원가입
- `POST /auth/login` - 로그인
- `POST /auth/refresh` - 토큰 갱신

#### 데이터 관리
- `POST /data/upload` - 데이터 업로드
- `GET /data/{dataset_id}` - 데이터셋 조회
- `DELETE /data/{dataset_id}` - 데이터셋 삭제

#### AI 에이전트
- `POST /agents/recommend-task` - 태스크 추천
- `POST /agents/recommend-insights` - 인사이트 추천
- `POST /agents/recommend-preprocessing` - 전처리 추천

#### Fine-tuning
- `POST /moment/finetune` - Fine-tuning 시작
- `GET /moment/finetune/{job_id}/status` - 상태 조회

#### 추론
- `POST /moment/forecast` - 예측
- `POST /moment/classify` - 분류
- `POST /moment/detect-anomalies` - 이상치 탐지

## 🎨 디자인 시스템

### 다크 테마 색상

```css
/* 배경 */
--bg-primary: #000000;
--bg-secondary: #0a0a0a;
--bg-card: #1f1f1f;

/* 액센트 */
--accent-purple: #8b5cf6;
--accent-blue: #3b82f6;
--accent-green: #10b981;

/* 텍스트 */
--text-primary: #ffffff;
--text-secondary: #d1d5db;
--text-tertiary: #9ca3af;
```

## 🛠 기술 스택

- **React 19** - UI 라이브러리
- **TypeScript** - 타입 안전성
- **Vite** - 빌드 도구
- **Tailwind CSS v4** - 스타일링
- **React Router v7** - 라우팅
- **Recharts** - 차트 라이브러리
- **Lucide React** - 아이콘

## 📝 개발 가이드

### 새로운 페이지 추가

1. `src/pages/` 에 새 파일 생성
2. `App.tsx`에 라우트 추가
3. 필요시 `Sidebar.tsx`에 단계 추가

### API 호출 추가

`services/api.ts`의 `ApiClient` 클래스에 메서드 추가:

```typescript
async yourNewEndpoint(params: any): Promise<Response> {
  return this.post('/your-endpoint', params);
}
```

### 타입 추가

`types/index.ts`에 인터페이스 정의:

```typescript
export interface YourNewType {
  id: string;
  name: string;
  // ...
}
```

## 🐛 트러블슈팅

### CORS 오류

백엔드 서버에서 CORS 설정 확인:

```python
# FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### API 연결 실패

1. 백엔드 서버가 실행 중인지 확인
2. `.env` 파일의 `VITE_API_URL` 확인
3. 브라우저 콘솔에서 네트워크 탭 확인

### 빌드 오류

```bash
# node_modules 삭제 후 재설치
rm -rf node_modules package-lock.json
npm install
```

## 📄 라이선스

MIT License

## 🤝 기여

이슈나 Pull Request를 환영합니다!

---

**Made with ❤️ for AI Beginners**
