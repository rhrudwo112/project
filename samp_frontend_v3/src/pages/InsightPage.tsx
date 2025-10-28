// pages/InsightPage.tsx
// Step 3: AI가 추천하는 비즈니스 인사이트 확인 및 선택 (최대 3개)

import { useState, useEffect } from 'react';
import { Lightbulb, Loader2, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';
import type { InsightRecommendationResponse } from '../services/api';

interface InsightPageProps {
  datasetId: string;
  selectedTask: string;
  onNext: (selectedInsights: string[]) => void;
}

/**
 * InsightPage 컴포넌트
 * AI가 분석한 비즈니스 인사이트를 표시하고 사용자가 선택
 */
export function InsightPage({ datasetId, selectedTask, onNext }: InsightPageProps) {
  // ===== State 관리 =====
  const [isLoading, setIsLoading] = useState(true);
  const [insights, setInsights] = useState<InsightRecommendationResponse | null>(null);
  const [selectedInsights, setSelectedInsights] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  /**
   * 컴포넌트 마운트 시 인사이트 추천 요청
   */
  useEffect(() => {
    loadInsights();
  }, [datasetId, selectedTask]);

  /**
   * 백엔드에서 인사이트 추천 가져오기
   */
  const loadInsights = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await api.recommendInsights(datasetId, selectedTask);
      setInsights(response);
      
      // 자동 선택 제거 - 사용자가 직접 선택하도록
      setSelectedInsights([]);

      console.log('인사이트 추천 결과:', response);
      console.log('📝 각 인사이트의 ID:', response.insights.map(i => ({
        id: i.insight_id,
        title: i.title,
        type: typeof i.insight_id
      })));
    } catch (err) {
      console.error('인사이트 추천 실패:', err);
      setError(
        err instanceof Error ? err.message : '인사이트 추천을 가져오는데 실패했습니다.'
      );
    } finally {
      setIsLoading(false);
    }
  };

  /**
   * 인사이트 선택/해제 토글
   */
  const toggleInsight = (insightId: string) => {
    console.log('🔘 toggleInsight 호출됨:', insightId);
    console.log('현재 선택된 인사이트:', selectedInsights);
    
    setSelectedInsights((prev) => {
      console.log('이전 상태:', prev);
      
      if (prev.includes(insightId)) {
        // 이미 선택된 경우 제거
        const newState = prev.filter((id) => id !== insightId);
        console.log('✅ 제거 후:', newState);
        return newState;
      } else if (prev.length < 3) {
        // 최대 3개까지 선택 가능
        const newState = [...prev, insightId];
        console.log('✅ 추가 후:', newState);
        return newState;
      } else {
        // 3개 초과 시 경고
        alert('최대 3개까지 선택 가능합니다.');
        console.log('⚠️ 3개 초과');
        return prev;
      }
    });
  };

  /**
   * 다음 단계로 이동
   */
  const handleNext = () => {
    if (selectedInsights.length > 0) {
      onNext(selectedInsights);
    }
  };

  // 로딩 중
  if (isLoading) {
    return (
      <div className="max-w-6xl mx-auto p-8">
        <div className="flex flex-col items-center justify-center py-20">
          <Loader2 className="w-12 h-12 text-purple-500 animate-spin mb-4" />
          <p className="text-gray-400">AI가 인사이트를 분석하고 있습니다...</p>
        </div>
      </div>
    );
  }

  // 에러 발생
  if (error) {
    return (
      <div className="max-w-6xl mx-auto p-8">
        <div className="card border-red-800 bg-red-900/10">
          <p className="text-red-300">{error}</p>
          <button className="btn-secondary mt-4" onClick={loadInsights}>
            다시 시도
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto p-8">
      {/* 헤더 */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">AI 인사이트</h1>
        <p className="text-gray-400">
          데이터에서 발견한 주요 패턴과 인사이트를 확인하세요 (최대 3개 선택)
        </p>
      </div>

      {/* 선택 카운터 */}
      <div className="mb-6 flex items-center gap-3">
        <span className="text-sm text-gray-400">
          선택됨: {selectedInsights.length} / 3
        </span>
        <div className="flex gap-1">
          {[1, 2, 3].map((i) => (
            <div
              key={i}
              className={`w-2 h-2 rounded-full ${
                i <= selectedInsights.length ? 'bg-purple-600' : 'bg-gray-700'
              }`}
            />
          ))}
        </div>
      </div>

      {/* 전체 전략 */}
      {insights?.overall_strategy && (
        <div className="card mb-6 border-purple-800 bg-purple-900/10">
          <div className="flex items-start gap-3">
            <Lightbulb className="w-6 h-6 text-purple-400 flex-shrink-0 mt-1" />
            <div>
              <h3 className="text-lg font-semibold text-white mb-2">
                종합 전략
              </h3>
              <p className="text-gray-300">{insights.overall_strategy}</p>
            </div>
          </div>
        </div>
      )}

      {/* 인사이트 카드들 */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
        {insights?.insights
          .sort((a, b) => a.priority - b.priority)
          .map((insight) => {
            const isSelected = selectedInsights.includes(insight.insight_id);
            
            // 디버깅: 각 카드의 선택 상태 확인
            if (insight.priority === 1) {
              console.log(`카드 "${insight.title}":`, {
                insight_id: insight.insight_id,
                isSelected,
                selectedInsights,
                includes: selectedInsights.includes(insight.insight_id)
              });
            }

            return (
              <div
                key={insight.insight_id}
                className={`
                  card cursor-pointer transition-all duration-200 h-full flex flex-col
                  ${
                    isSelected
                      ? 'border-purple-600 bg-purple-900/10 ring-2 ring-purple-600'
                      : 'hover:border-gray-700'
                  }
                `}
                onClick={() => toggleInsight(insight.insight_id)}
              >
                {/* 헤더 */}
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-2">
                    {/* 우선순위 배지 */}
                    <span
                      className={`
                      px-2 py-1 rounded text-xs font-medium
                      ${
                        insight.priority === 1
                          ? 'bg-green-900 text-green-300'
                          : insight.priority === 2
                          ? 'bg-orange-900 text-orange-300'
                          : 'bg-gray-800 text-gray-400'
                      }
                    `}
                    >
                      우선순위 {insight.priority}
                    </span>
                  </div>

                  {/* 선택 체크 */}
                  {isSelected && (
                    <CheckCircle2 className="w-5 h-5 text-purple-400" />
                  )}
                </div>

                {/* 제목 */}
                <h3 className="text-lg font-semibold text-white mb-2">
                  {insight.title}
                </h3>

                {/* 설명 */}
                <p className="text-sm text-gray-400 mb-4 flex-1">
                  {insight.description}
                </p>

                {/* 신뢰도 */}
                <div className="mb-3">
                  <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                    <span>신뢰도</span>
                    <span>{(insight.confidence_score * 100).toFixed(0)}%</span>
                  </div>
                  <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-purple-600 to-blue-600"
                      style={{ width: `${insight.confidence_score * 100}%` }}
                    />
                  </div>
                </div>

                {/* 사용된 컬럼 */}
                {insight.columns_used && insight.columns_used.length > 0 && (
                  <div className="pt-3 border-t border-gray-800">
                    <p className="text-xs text-gray-500 mb-2">사용된 컬럼:</p>
                    <div className="flex flex-wrap gap-1">
                      {insight.columns_used.slice(0, 3).map((col, idx) => (
                        <span
                          key={idx}
                          className="text-xs px-2 py-1 bg-gray-800 text-gray-400 rounded"
                        >
                          {col}
                        </span>
                      ))}
                      {insight.columns_used.length > 3 && (
                        <span className="text-xs px-2 py-1 text-gray-500">
                          +{insight.columns_used.length - 3}
                        </span>
                      )}
                    </div>
                  </div>
                )}

                {/* 분석 방법 */}
                {insight.analysis_method && (
                  <div className="mt-2 text-xs text-gray-500">
                    분석: {insight.analysis_method}
                  </div>
                )}
              </div>
            );
          })}
      </div>

      {/* 추천 이유 */}
      {insights?.reasoning && Array.isArray(insights.reasoning) && insights.reasoning.length > 0 && (
        <div className="card mb-8 bg-gray-900/50">
          <h3 className="text-sm font-semibold text-white mb-3">
            AI 추천 이유
          </h3>
          <ul className="space-y-2">
            {insights.reasoning.map((reason: string, idx: number) => (
              <li key={idx} className="text-sm text-gray-400 flex items-start gap-2">
                <span className="text-purple-400 mt-1">•</span>
                <span>{reason}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* 다음 단계 버튼 */}
      <div className="flex gap-4">
        <button
          className="btn-primary flex-1"
          onClick={handleNext}
          disabled={selectedInsights.length === 0}
        >
          다음 단계: 데이터 정리 ({selectedInsights.length}개 선택됨) →
        </button>
      </div>
    </div>
  );
}