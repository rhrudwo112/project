// pages/LandingPage.tsx
// 홈화면 - 랜딩 페이지

import { useNavigate } from 'react-router-dom';

export function LandingPage() {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-black">
      {/* 네비게이션 */}
      <nav className="border-b border-gray-800">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="text-2xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
                SAMP
              </div>
              <div className="text-sm text-gray-400">
                Smart AI Model Platform
              </div>
            </div>
            <div className="flex items-center gap-4">
              <button
                onClick={() => navigate('/login')}
                className="px-6 py-2 text-gray-300 hover:text-white transition-colors"
              >
                로그인
              </button>
              <button
                onClick={() => navigate('/register')}
                className="px-6 py-2 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white rounded-lg font-semibold transition-all"
              >
                시작하기
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* 히어로 섹션 */}
      <section className="max-w-7xl mx-auto px-6 py-24">
        <div className="text-center mb-16">
          <h1 className="text-6xl font-bold text-white mb-6">
            누구나 쉽게 사용하는
            <br />
            <span className="bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
              AI 시계열 분석 플랫폼
            </span>
          </h1>
          <p className="text-xl text-gray-400 mb-8 max-w-2xl mx-auto">
            코딩 없이 CSV 파일만 업로드하면 AI가 자동으로 최적의 분석 방법을 추천하고,
            <br />
            MOMENT 모델을 활용한 고성능 예측 모델을 생성합니다
          </p>
          <button
            onClick={() => navigate('/register')}
            className="px-10 py-4 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white text-lg rounded-lg font-semibold transition-all shadow-lg"
          >
            무료로 시작하기 →
          </button>
        </div>

        {/* 통계 */}
        <div className="grid grid-cols-3 gap-8 max-w-4xl mx-auto">
          <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 text-center">
            <div className="text-4xl font-bold text-purple-400 mb-2">7</div>
            <div className="text-gray-400">단계로 완성</div>
          </div>
          <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 text-center">
            <div className="text-4xl font-bold text-blue-400 mb-2">100</div>
            <div className="text-gray-400">Epochs 학습</div>
          </div>
          <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 text-center">
            <div className="text-4xl font-bold text-green-400 mb-2">0</div>
            <div className="text-gray-400">코딩 필요 없음</div>
          </div>
        </div>
      </section>

      {/* 기능 소개 */}
      <section className="bg-gray-950 border-t border-gray-800 py-24">
        <div className="max-w-7xl mx-auto px-6">
          <h2 className="text-4xl font-bold text-white text-center mb-16">
            7단계로 완성하는 AI 분석
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {/* Step 1 */}
            <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 hover:border-purple-600 transition-colors">
              <div className="w-12 h-12 bg-purple-600 rounded-lg flex items-center justify-center text-white font-bold text-xl mb-4">
                1
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">데이터 업로드</h3>
              <p className="text-gray-400">
                CSV 파일을 업로드하면 자동으로 데이터 특성을 분석합니다
              </p>
            </div>

            {/* Step 2 */}
            <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 hover:border-purple-600 transition-colors">
              <div className="w-12 h-12 bg-purple-600 rounded-lg flex items-center justify-center text-white font-bold text-xl mb-4">
                2
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">분석 방법 선택</h3>
              <p className="text-gray-400">
                AI가 데이터에 가장 적합한 태스크를 자동으로 추천합니다
              </p>
            </div>

            {/* Step 3 */}
            <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 hover:border-purple-600 transition-colors">
              <div className="w-12 h-12 bg-purple-600 rounded-lg flex items-center justify-center text-white font-bold text-xl mb-4">
                3
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">인사이트 확인</h3>
              <p className="text-gray-400">
                데이터에서 발견된 핵심 인사이트를 확인하고 선택합니다
              </p>
            </div>

            {/* Step 4 */}
            <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 hover:border-purple-600 transition-colors">
              <div className="w-12 h-12 bg-blue-600 rounded-lg flex items-center justify-center text-white font-bold text-xl mb-4">
                4
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">데이터 정리</h3>
              <p className="text-gray-400">
                AI가 추천한 최적의 전처리 방법을 자동으로 적용합니다
              </p>
            </div>

            {/* Step 5 */}
            <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 hover:border-purple-600 transition-colors">
              <div className="w-12 h-12 bg-blue-600 rounded-lg flex items-center justify-center text-white font-bold text-xl mb-4">
                5
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">AI 학습</h3>
              <p className="text-gray-400">
                MOMENT 모델이 100 Epochs 동안 데이터를 학습합니다
              </p>
            </div>

            {/* Step 6 */}
            <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 hover:border-purple-600 transition-colors">
              <div className="w-12 h-12 bg-blue-600 rounded-lg flex items-center justify-center text-white font-bold text-xl mb-4">
                6
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">결과 분석</h3>
              <p className="text-gray-400">
                학습된 모델로 예측/분류/이상치를 탐지하고 결과를 확인합니다
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* CTA 섹션 */}
      <section className="max-w-7xl mx-auto px-6 py-24">
        <div className="bg-gradient-to-r from-purple-900/20 to-blue-900/20 border border-purple-800/50 rounded-2xl p-12 text-center">
          <h2 className="text-4xl font-bold text-white mb-4">
            지금 바로 시작하세요
          </h2>
          <p className="text-xl text-gray-300 mb-8">
            복잡한 설정 없이 5분 안에 첫 AI 모델을 만들어보세요
          </p>
          <button
            onClick={() => navigate('/register')}
            className="px-10 py-4 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white text-lg rounded-lg font-semibold transition-all shadow-lg"
          >
            무료로 시작하기 →
          </button>
        </div>
      </section>

      {/* 푸터 */}
      <footer className="border-t border-gray-800 py-8">
        <div className="max-w-7xl mx-auto px-6">
          <div className="flex items-center justify-between">
            <div className="text-gray-400 text-sm">
              © 2025 SAMP. All rights reserved.
            </div>
            <div className="flex items-center gap-6 text-gray-400 text-sm">
              <a href="#" className="hover:text-white transition-colors">
                이용약관
              </a>
              <a href="#" className="hover:text-white transition-colors">
                개인정보처리방침
              </a>
              <a href="#" className="hover:text-white transition-colors">
                문의하기
              </a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
