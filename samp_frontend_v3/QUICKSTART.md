# 🚀 SAMP Frontend 빠른 시작 가이드

## 📦 다운로드

**[SAMP_Frontend_Complete.zip 다운로드](computer:///mnt/user-data/outputs/SAMP_Frontend_Complete.zip)** (54KB)

---

## 💾 설치 및 실행 (3분 완성!)

### 1. ZIP 파일 압축 해제
```bash
unzip SAMP_Frontend_Complete.zip -d samp-frontend
cd samp-frontend
```

### 2. 환경 변수 설정
```bash
cp .env.example .env
```

`.env` 파일 내용:
```
VITE_API_URL=http://localhost:8011/api/v1
```

### 3. 의존성 설치
```bash
npm install
```

### 4. 개발 서버 실행
```bash
npm run dev
```

### 5. 브라우저 열기
```
http://localhost:5173
```

---

## 📁 프로젝트 구조

```
samp-frontend/
├── index.html              # HTML 엔트리 포인트
├── package.json            # 의존성
├── vite.config.ts          # Vite 설정
├── tsconfig.json           # TypeScript 설정
├── tailwind.config.js      # Tailwind CSS 설정
├── postcss.config.js       # PostCSS 설정
├── .env                    # 환경 변수
│
└── src/
    ├── main.tsx            # React 엔트리 포인트
    ├── App.tsx             # 메인 라우팅
    ├── index.css           # 글로벌 스타일
    │
    ├── components/
    │   └── Sidebar.tsx     # 사이드바
    │
    ├── pages/
    │   ├── LandingPage.tsx       # 홈화면
    │   ├── LoginPage.tsx         # 로그인
    │   ├── RegisterPage.tsx      # 회원가입
    │   ├── UploadPage.tsx        # Step 1
    │   ├── TaskPage.tsx          # Step 2
    │   ├── InsightPage.tsx       # Step 3
    │   ├── PreprocessingPage.tsx # Step 4
    │   ├── FineTuningPage.tsx    # Step 5
    │   ├── InferencePage.tsx     # Step 6
    │   └── ResultsPage.tsx       # Step 7
    │
    ├── services/
    │   └── api.ts          # API 클라이언트
    │
    └── types/
        └── index.ts        # TypeScript 타입
```

---

## 🔧 백엔드 연결 확인

### 백엔드가 실행 중인지 확인
```bash
curl http://localhost:8011/api/v1/health
```

### 응답이 없다면?
1. 백엔드 서버를 먼저 실행하세요
2. 포트 번호를 확인하세요 (8011인지?)
3. `.env` 파일의 `VITE_API_URL` 확인

---

## 🐛 문제 해결

### 1. "Cannot find module" 에러
```bash
rm -rf node_modules package-lock.json
npm install
```

### 2. 화면이 로딩만 되고 안 뜸
- **F12** 눌러서 콘솔 에러 확인
- 브라우저 콘솔에서 빨간색 에러 메시지 확인
- `npm run dev` 터미널에서 에러 확인

### 3. CORS 에러
백엔드에서 CORS 설정 확인:
```python
# FastAPI
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 4. 빌드 에러
```bash
npm run build
```
에러 메시지 확인 후 해당 파일 수정

---

## 🎯 테스트 방법

### 1. 홈화면 확인
```
http://localhost:5173
```
"SAMP" 로고와 "시작하기" 버튼이 보여야 함

### 2. 회원가입
```
http://localhost:5173/register
```
이메일, 비밀번호 입력 → 회원가입

### 3. 로그인
```
http://localhost:5173/login
```
이메일, 비밀번호 입력 → 로그인

### 4. 대시보드
```
http://localhost:5173/dashboard
```
Step 1 페이지로 자동 이동

### 5. 전체 워크플로우 테스트
1. CSV 파일 업로드
2. 태스크 선택
3. 인사이트 선택
4. 전처리 플랜 선택
5. Fine-tuning 시작
6. 추론 결과 확인
7. 최종 보고서 다운로드

---

## 📚 추가 문서

- **[README.md](./README.md)** - 상세 설명
- **[IMPLEMENTATION_GUIDE.md](./IMPLEMENTATION_GUIDE.md)** - 구현 가이드
- **[SUMMARY.md](./SUMMARY.md)** - 전체 요약

---

## ✅ 체크리스트

실행 전 확인:
- [ ] Node.js 18+ 설치됨
- [ ] 백엔드 서버 실행 중 (http://localhost:8011)
- [ ] `.env` 파일 생성됨
- [ ] `npm install` 완료
- [ ] `npm run dev` 실행 중

---

## 🎉 성공!

`http://localhost:5173`에서 SAMP 홈화면이 보이면 성공입니다!

**문제가 있다면 F12 키를 눌러 콘솔을 확인하고, 에러 메시지를 알려주세요!**

---

**Made with ❤️ by Claude**
