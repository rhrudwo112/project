// pages/TaskPage.tsx
// Step 2: AI가 추천하는 분석 태스크 중 하나 선택

import { useState, useEffect } from 'react';
import { TrendingUp, BarChart3, AlertTriangle, Loader2, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import type { TaskRecommendationResponse } from '../services/api';

interface TaskPageProps {
  datasetId: string;
  onNext: (taskType: string) => void;
}

// 태스크 타입별 아이콘 매핑
const TASK_ICONS = {
  forecasting: TrendingUp,
  classification: BarChart3,
  anomaly_detection: AlertTriangle,
};

// 태스크 타입별 한글 이름
const TASK_NAMES = {
  forecasting: '시계열 예측',
  classification: '분류 예측',
  anomaly_detection: '이상치 탐지',
};

// 태스크 타입별 설명
const TASK_DESCRIPTIONS = {
  forecasting: '미래 값을 예측합니다 (예: 매출, 주가, 기온 등)',
  classification: '카테고리로 분류합니다 (예: 고객 이탈, 제품 분류 등)',
  anomaly_detection: '비정상적인 패턴을 찾습니다 (예: 이상 거래, 장비 고장 등)',
};

/**
 * TaskPage 컴포넌트
 * AI가 데이터를 분석하여 적합한 태스크를 추천
 */
export function TaskPage({ datasetId, onNext }: TaskPageProps) {
  // ===== State 관리 =====
  const [isLoading, setIsLoading] = useState(true);
  const [recommendations, setRecommendations] = useState<TaskRecommendationResponse | null>(null);
  const [selectedTask, setSelectedTask] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  /**
   * 컴포넌트 마운트 시 태스크 추천 요청
   */
  useEffect(() => {
    loadRecommendations();
  }, [datasetId]);

  /**
   * 백엔드에서 태스크 추천 가져오기
   */
  const loadRecommendations = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await api.recommendTask(datasetId);
      setRecommendations(response);
      
      // 가장 우선순위 높은 태스크 자동 선택
      if (response.recommendations.length > 0) {
        setSelectedTask(response.recommendations[0].task_type);
      }

      console.log('태스크 추천 결과:', response);
    } catch (err) {
      console.error('태스크 추천 실패:', err);
      setError(
        err instanceof Error ? err.message : '태스크 추천을 가져오는데 실패했습니다.'
      );
    } finally {
      setIsLoading(false);
    }
  };

  /**
   * 다음 단계로 이동
   */
  const handleNext = () => {
    if (selectedTask) {
      onNext(selectedTask);
    }
  };

  // 로딩 중
  if (isLoading) {
    return (
      <div className="max-w-4xl mx-auto p-8">
        <div className="flex flex-col items-center justify-center py-20">
          <Loader2 className="w-12 h-12 text-purple-500 animate-spin mb-4" />
          <p className="text-gray-400">AI가 데이터를 분석하고 있습니다...</p>
        </div>
      </div>
    );
  }

  // 에러 발생
  if (error) {
    return (
      <div className="max-w-4xl mx-auto p-8">
        <div className="bg-red-900/10 border border-red-800 rounded-lg p-6">
          <p className="text-red-300">{error}</p>
          <button 
            className="mt-4 px-4 py-2 bg-gray-800 text-white rounded-lg hover:bg-gray-700 transition-colors"
            onClick={loadRecommendations}
          >
            다시 시도
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto p-8">
      {/* 헤더 */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2 text-white">분석 방법 선택</h1>
        <p className="text-gray-400">
          AI가 데이터를 분석하여 가장 적합한 분석 방법을 추천합니다
        </p>
      </div>

      {/* AI 추천 배지 */}
      {recommendations && recommendations.top_recommendation && (
        <div className="mb-6 flex items-center gap-2 text-sm">
          <Sparkles className="w-4 h-4 text-purple-400" />
          <span className="text-purple-400 font-medium">
            AI 추천: {TASK_NAMES[recommendations.top_recommendation as keyof typeof TASK_NAMES]}
          </span>
        </div>
      )}

      {/* 태스크 카드들 */}
      <div className="space-y-4 mb-8">
        {recommendations?.recommendations
          .sort((a, b) => a.priority - b.priority)
          .map((task) => {
            const Icon = TASK_ICONS[task.task_type as keyof typeof TASK_ICONS] || BarChart3;
            const isSelected = selectedTask === task.task_type;
            const isRecommended = task.task_type === recommendations.top_recommendation;

            return (
              <div
                key={task.task_type}
                className={`
                  bg-gray-900 border rounded-lg p-6 cursor-pointer transition-all duration-200
                  ${
                    isSelected
                      ? 'border-purple-600 bg-purple-900/10 ring-2 ring-purple-600'
                      : 'border-gray-800 hover:border-gray-700'
                  }
                `}
                onClick={() => setSelectedTask(task.task_type)}
              >
                <div className="flex items-start gap-4">
                  {/* 아이콘 */}
                  <div
                    className={`
                    p-3 rounded-lg
                    ${isSelected ? 'bg-purple-600' : 'bg-gray-800'}
                  `}
                  >
                    <Icon
                      className={`w-6 h-6 ${
                        isSelected ? 'text-white' : 'text-gray-400'
                      }`}
                    />
                  </div>

                  {/* 내용 */}
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-2">
                      <h3 className="text-lg font-semibold text-white">
                        {TASK_NAMES[task.task_type as keyof typeof TASK_NAMES]}
                      </h3>
                      
                      {/* 추천 배지 */}
                      {isRecommended && (
                        <span className="px-2 py-1 text-xs bg-green-900/30 text-green-300 rounded">
                          AI 추천
                        </span>
                      )}
                      
                      {/* 우선순위 */}
                      <span className="text-xs text-gray-500">
                        우선순위 {task.priority}
                      </span>
                    </div>

                    <p className="text-gray-400 text-sm mb-3">
                      {TASK_DESCRIPTIONS[task.task_type as keyof typeof TASK_DESCRIPTIONS]}
                    </p>

                    {/* 신뢰도 */}
                    <div className="flex items-center gap-3 mb-3">
                      <span className="text-xs text-gray-500">적합도:</span>
                      <div className="flex-1 h-2 bg-gray-800 rounded-full overflow-hidden max-w-xs">
                        <div
                          className="h-full bg-gradient-to-r from-purple-600 to-blue-600"
                          style={{ width: `${task.confidence_score * 100}%` }}
                        />
                      </div>
                      <span className="text-sm font-medium text-white">
                        {(task.confidence_score * 100).toFixed(0)}%
                      </span>
                    </div>

                    {/* AI 분석 이유 */}
                    <div className="bg-gray-900/50 p-3 rounded-lg">
                      <p className="text-sm text-gray-400">
                        <span className="text-purple-400 font-medium">AI 분석: </span>
                        {task.reasoning}
                      </p>
                    </div>

                    {/* 데이터 특성 */}
                    {task.data_characteristics && (
                      <div className="mt-3 flex flex-wrap gap-2">
                        {task.data_characteristics.seasonality && (
                          <span className="text-xs px-2 py-1 bg-blue-900/30 text-blue-300 rounded">
                            계절성
                          </span>
                        )}
                        {task.data_characteristics.trend_strength !== undefined && 
                         task.data_characteristics.trend_strength > 0.5 && (
                          <span className="text-xs px-2 py-1 bg-green-900/30 text-green-300 rounded">
                            강한 추세
                          </span>
                        )}
                        {task.data_characteristics.stationarity && (
                          <span className="text-xs px-2 py-1 bg-purple-900/30 text-purple-300 rounded">
                            정상성
                          </span>
                        )}
                      </div>
                    )}
                  </div>

                  {/* 선택 표시 */}
                  <div>
                    <div
                      className={`
                      w-6 h-6 rounded-full border-2 flex items-center justify-center
                      ${
                        isSelected
                          ? 'border-purple-600 bg-purple-600'
                          : 'border-gray-600'
                      }
                    `}
                    >
                      {isSelected && (
                        <div className="w-2 h-2 bg-white rounded-full" />
                      )}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
      </div>

      {/* 다음 단계 버튼 */}
      <div className="flex gap-4">
        <button
          className={`
            flex-1 px-6 py-3 rounded-lg font-semibold transition-all
            ${
              selectedTask
                ? 'bg-gradient-to-r from-purple-600 to-blue-600 text-white hover:shadow-lg hover:shadow-purple-500/50'
                : 'bg-gray-800 text-gray-500 cursor-not-allowed'
            }
          `}
          onClick={handleNext}
          disabled={!selectedTask}
        >
          다음 단계: AI 인사이트 확인 →
        </button>
      </div>
    </div>
  );
}