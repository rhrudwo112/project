// pages/PreprocessingPage.tsx
// Step 4: 데이터 전처리 페이지

import { useState, useEffect } from 'react';
import { api } from '../services/api';
import type { 
  PreprocessingRecommendationResponse, 
  PreprocessingPlan 
} from '../types/index';

interface PreprocessingPageProps {
  datasetId: string;
  selectedTask: string;
  selectedInsights: string[];
  onNext: (preprocessingPlanIds: string[]) => void;
}

export function PreprocessingPage({
  datasetId,
  selectedTask,
  selectedInsights,
  onNext,
}: PreprocessingPageProps) {
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [recommendationData, setRecommendationData] = useState<PreprocessingRecommendationResponse | null>(null);
  const [selectedPlans, setSelectedPlans] = useState<string[]>([]);

  // 전처리 추천 받기
  useEffect(() => {
    const fetchRecommendations = async () => {
      try {
        setIsLoading(true);
        setError(null);

        console.log('🔧 Fetching preprocessing recommendations...');
        console.log('Dataset ID:', datasetId);
        console.log('Selected Task:', selectedTask);
        console.log('Selected Insights:', selectedInsights);

        const response = await api.recommendPreprocessing(
          datasetId,
          selectedTask,
          selectedInsights
        );

        console.log('✅ Preprocessing recommendations:', response);
        setRecommendationData(response);

        // 기본적으로 모든 플랜 선택
        const allPlanIds = response.preprocessing_plans.map((plan) => plan.plan_id);
        setSelectedPlans(allPlanIds);
      } catch (err: any) {
        console.error('❌ Failed to fetch preprocessing recommendations:', err);
        setError(err.message || '전처리 추천을 가져오는데 실패했습니다');
      } finally {
        setIsLoading(false);
      }
    };

    fetchRecommendations();
  }, [datasetId, selectedTask, selectedInsights]);

  // 플랜 선택/해제
  const togglePlan = (planId: string) => {
    setSelectedPlans((prev) =>
      prev.includes(planId)
        ? prev.filter((id) => id !== planId)
        : [...prev, planId]
    );
  };

  // 다음 단계로
  const handleNext = () => {
    if (selectedPlans.length === 0) {
      setError('최소 1개 이상의 전처리 플랜을 선택해주세요');
      return;
    }
    onNext(selectedPlans);
  };

  // 로딩 중
  if (isLoading) {
    return (
      <div className="max-w-6xl mx-auto p-8">
        <div className="text-center py-12">
          <div className="inline-block w-16 h-16 border-4 border-purple-600 border-t-transparent rounded-full animate-spin mb-4"></div>
          <p className="text-gray-400">AI가 최적의 전처리 방법을 추천하고 있습니다...</p>
        </div>
      </div>
    );
  }

  // 에러 발생
  if (error) {
    return (
      <div className="max-w-4xl mx-auto p-8">
        <div className="bg-red-900/20 border border-red-800 rounded-lg p-6 text-center">
          <div className="text-red-400 text-xl mb-2">⚠️ 오류 발생</div>
          <p className="text-gray-300">{error}</p>
          <button
            className="mt-4 px-6 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg"
            onClick={() => window.location.reload()}
          >
            다시 시도
          </button>
        </div>
      </div>
    );
  }

  if (!recommendationData) {
    return null;
  }

  return (
    <div className="max-w-6xl mx-auto p-8">
      {/* 헤더 */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white mb-2">
          Step 4: 데이터 정리
        </h1>
        <p className="text-gray-400">
          AI가 추천한 전처리 방법을 확인하고 선택하세요
        </p>
      </div>

      {/* 전체 전략 */}
      {recommendationData.overall_reasoning && (
        <div className="bg-gradient-to-r from-purple-900/20 to-blue-900/20 border border-purple-800/50 rounded-lg p-6 mb-6">
          <h3 className="text-lg font-semibold text-purple-300 mb-3">
            📋 전체 전처리 전략
          </h3>
          <p className="text-gray-300 leading-relaxed">
            {recommendationData.overall_reasoning}
          </p>
        </div>
      )}

      {/* 전처리 플랜 목록 */}
      <div className="space-y-4 mb-8">
        {recommendationData.preprocessing_plans.map((plan: PreprocessingPlan) => (
          <div
            key={plan.plan_id}
            className={`bg-gray-900 border rounded-lg p-6 cursor-pointer transition-all ${
              selectedPlans.includes(plan.plan_id)
                ? 'border-purple-600 ring-2 ring-purple-600/50'
                : 'border-gray-800 hover:border-gray-700'
            }`}
            onClick={() => togglePlan(plan.plan_id)}
          >
            {/* 플랜 헤더 */}
            <div className="flex items-start justify-between mb-4">
              <div className="flex-1">
                <div className="flex items-center gap-3 mb-2">
                  <input
                    type="checkbox"
                    checked={selectedPlans.includes(plan.plan_id)}
                    onChange={() => togglePlan(plan.plan_id)}
                    className="w-5 h-5 rounded border-gray-700 bg-gray-800 text-purple-600 focus:ring-purple-600"
                    onClick={(e) => e.stopPropagation()}
                  />
                  <h3 className="text-xl font-semibold text-white">
                    {plan.insight_name}
                  </h3>
                </div>
              </div>

              {/* 개선 예상치 */}
              <div className="bg-green-900/30 border border-green-800 rounded-lg px-4 py-2">
                <div className="text-xs text-green-300 mb-1">예상 개선</div>
                <div className="text-lg font-bold text-green-400">
                  +{Math.round(plan.estimated_improvement * 100)}%
                </div>
              </div>
            </div>

            {/* 전처리 단계들 */}
            <div className="space-y-3">
              {plan.pipeline_steps.map((step, index) => (
                <div
                  key={index}
                  className="bg-gray-800/50 border border-gray-700 rounded-lg p-4"
                >
                  <div className="flex items-start gap-3">
                    <div className="flex-shrink-0 w-8 h-8 bg-purple-600 text-white rounded-full flex items-center justify-center font-bold">
                      {index + 1}
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <span className="text-white font-semibold">{step.step}</span>
                        <span className="text-sm text-gray-400">→</span>
                        <code className="text-sm bg-gray-900 px-2 py-1 rounded text-blue-400">
                          {step.method}
                        </code>
                      </div>
                      <p className="text-sm text-gray-400 mb-2">{step.reason}</p>
                      
                      {/* 파라미터 */}
                      {Object.keys(step.params).length > 0 && (
                        <div className="flex flex-wrap gap-2 mt-2">
                          {Object.entries(step.params).map(([key, value]) => (
                            <span
                              key={key}
                              className="text-xs bg-gray-900 border border-gray-700 px-2 py-1 rounded text-gray-300"
                            >
                              {key}: <span className="text-purple-400">{String(value)}</span>
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* 미리보기 통계 */}
            {plan.preview_stats && Object.keys(plan.preview_stats).length > 0 && (
              <div className="mt-4 pt-4 border-t border-gray-800">
                <div className="text-sm text-gray-400 mb-2">📊 미리보기 통계</div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {Object.entries(plan.preview_stats).map(([key, value]) => (
                    <div key={key} className="bg-gray-800 rounded-lg p-3">
                      <div className="text-xs text-gray-400 mb-1">{key}</div>
                      <div className="text-white font-semibold">
                        {typeof value === 'number' ? value.toFixed(2) : String(value)}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* 선택된 플랜 수 */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 mb-6">
        <div className="flex items-center justify-between">
          <span className="text-gray-400">
            선택된 전처리 플랜: <span className="text-white font-semibold">{selectedPlans.length}</span>개
          </span>
          {selectedPlans.length === 0 && (
            <span className="text-orange-400 text-sm">
              ⚠️ 최소 1개 이상 선택해주세요
            </span>
          )}
        </div>
      </div>

      {/* 액션 버튼 */}
      <div className="flex justify-end gap-4">
        <button
          onClick={handleNext}
          disabled={selectedPlans.length === 0}
          className={`px-8 py-3 rounded-lg font-semibold transition-all ${
            selectedPlans.length === 0
              ? 'bg-gray-800 text-gray-500 cursor-not-allowed'
              : 'bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white'
          }`}
        >
          다음 단계: AI 학습 →
        </button>
      </div>
    </div>
  );
}
