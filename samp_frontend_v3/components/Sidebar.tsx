// components/Sidebar.tsx
// 워크플로우 사이드바 - 7단계 진행 상황 표시

interface SidebarProps {
  currentStep: number;
}

const steps = [
  { number: 1, title: '데이터 업로드', icon: '📤' },
  { number: 2, title: '분석 방법 선택', icon: '🎯' },
  { number: 3, title: '인사이트 확인', icon: '💡' },
  { number: 4, title: '데이터 정리', icon: '🔧' },
  { number: 5, title: 'AI 학습', icon: '🚀' },
  { number: 6, title: '결과 분석', icon: '📊' },
  { number: 7, title: '최종 결과', icon: '🎉' },
];

export function Sidebar({ currentStep }: SidebarProps) {
  return (
    <aside className="w-80 bg-gray-950 border-r border-gray-800 flex flex-col">
      {/* 로고 */}
      <div className="p-6 border-b border-gray-800">
        <div className="flex items-center gap-2 mb-1">
          <div className="text-2xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
            SAMP
          </div>
        </div>
        <p className="text-xs text-gray-500">Smart AI Model Platform</p>
      </div>

      {/* 진행 단계 */}
      <div className="flex-1 p-6 overflow-y-auto">
        <div className="space-y-2">
          {steps.map((step, index) => {
            const isActive = currentStep === step.number;
            const isCompleted = currentStep > step.number;
            const isPending = currentStep < step.number;

            return (
              <div
                key={step.number}
                className={`relative flex items-center gap-3 p-3 rounded-lg transition-all ${
                  isActive
                    ? 'bg-gradient-to-r from-purple-900/30 to-blue-900/30 border border-purple-600'
                    : isCompleted
                    ? 'bg-gray-900 border border-gray-800'
                    : 'bg-gray-900/50 border border-gray-800/50'
                }`}
              >
                {/* 아이콘 */}
                <div
                  className={`flex-shrink-0 w-10 h-10 rounded-lg flex items-center justify-center font-bold ${
                    isActive
                      ? 'bg-gradient-to-r from-purple-600 to-blue-600 text-white'
                      : isCompleted
                      ? 'bg-green-600 text-white'
                      : 'bg-gray-800 text-gray-500'
                  }`}
                >
                  {isCompleted ? '✓' : step.icon}
                </div>

                {/* 텍스트 */}
                <div className="flex-1">
                  <div
                    className={`text-xs font-semibold mb-0.5 ${
                      isActive
                        ? 'text-purple-400'
                        : isCompleted
                        ? 'text-green-400'
                        : 'text-gray-500'
                    }`}
                  >
                    Step {step.number}
                  </div>
                  <div
                    className={`text-sm font-medium ${
                      isActive
                        ? 'text-white'
                        : isCompleted
                        ? 'text-gray-300'
                        : 'text-gray-500'
                    }`}
                  >
                    {step.title}
                  </div>
                </div>

                {/* 활성 인디케이터 */}
                {isActive && (
                  <div className="absolute -left-6 top-1/2 -translate-y-1/2 w-1 h-8 bg-gradient-to-b from-purple-600 to-blue-600 rounded-r" />
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* 하단 정보 */}
      <div className="p-6 border-t border-gray-800">
        <div className="bg-gray-900 rounded-lg p-4">
          <div className="flex items-center gap-2 mb-2">
            <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
            <span className="text-sm text-gray-400">진행 중</span>
          </div>
          <div className="text-xs text-gray-500">
            Step {currentStep} / 7
          </div>
          <div className="mt-2 bg-gray-800 rounded-full h-2 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-purple-600 to-blue-600 transition-all duration-500"
              style={{ width: `${(currentStep / 7) * 100}%` }}
            />
          </div>
        </div>
      </div>
    </aside>
  );
}
