// pages/InferencePage.tsx
// Step 6: 결과 분석 (Inference) 페이지

import { useState, useEffect } from 'react';
import { api } from '../services/api';

interface InferencePageProps {
  finetuneJobId: string;
  selectedTask: string;
  onNext: (resultIds: string[]) => void;
}

interface InferenceResult {
  result_id: string;
  task_type: string;
  predictions?: number[];
  metrics?: any;
  summary?: string;
  visualizations?: any[];
}

export function InferencePage({
  finetuneJobId,
  selectedTask,
  onNext,
}: InferencePageProps) {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<InferenceResult[]>([]);
  const [modelId, setModelId] = useState<string | null>(null);

  // Fine-tuning 완료 확인 후 추론 시작
  useEffect(() => {
    const checkAndInfer = async () => {
      try {
        setIsLoading(true);
        setError(null);

        console.log('🔍 Checking fine-tuning status...');
        const status = await api.getFineTuningStatus(finetuneJobId);

        if (status.status !== 'completed') {
          throw new Error('Fine-tuning이 아직 완료되지 않았습니다');
        }

        console.log('✅ Fine-tuning completed, starting inference...');

        // 모델 저장
        console.log('💾 Saving model...');
        const saveResult = await api.saveModel(
          finetuneJobId,
          `model_${Date.now()}`,
          `Fine-tuned model for ${selectedTask}`
        );
        setModelId(saveResult.model_id);
        console.log('✅ Model saved:', saveResult.model_id);

        // 추론 실행 (task type에 따라)
        console.log('🚀 Running inference...');
        let inferenceResult: InferenceResult;

        if (selectedTask === 'forecasting') {
          const forecastResult = await api.forecast(
            'preprocessed_data_id', // TODO: 실제 preprocessed_data_id 사용
            192, // forecast horizon
            saveResult.model_id
          );
          inferenceResult = {
            result_id: forecastResult.forecast_id,
            task_type: 'forecasting',
            predictions: forecastResult.predictions,
            metrics: forecastResult.metrics,
          };
        } else if (selectedTask === 'classification') {
          const classifyResult = await api.classify(
            'preprocessed_data_id',
            2, // num_classes
            saveResult.model_id
          );
          inferenceResult = {
            result_id: classifyResult.classification_id,
            task_type: 'classification',
            predictions: classifyResult.predictions as any,
            metrics: classifyResult,
          };
        } else {
          // anomaly_detection
          const anomalyResult = await api.detectAnomalies(
            'preprocessed_data_id',
            0.5, // sensitivity
            saveResult.model_id
          );
          inferenceResult = {
            result_id: anomalyResult.anomaly_id,
            task_type: 'anomaly_detection',
            metrics: anomalyResult.summary,
          };
        }

        console.log('✅ Inference completed:', inferenceResult);
        setResults([inferenceResult]);
      } catch (err: any) {
        console.error('❌ Inference failed:', err);
        setError(err.message || '추론 중 오류가 발생했습니다');
      } finally {
        setIsLoading(false);
      }
    };

    checkAndInfer();
  }, [finetuneJobId, selectedTask]);

  // 다음 단계로
  const handleNext = () => {
    const resultIds = results.map((r) => r.result_id);
    onNext(resultIds);
  };

  // 로딩 중
  if (isLoading) {
    return (
      <div className="max-w-4xl mx-auto p-8">
        <div className="text-center py-12">
          <div className="inline-block w-16 h-16 border-4 border-purple-600 border-t-transparent rounded-full animate-spin mb-4"></div>
          <h2 className="text-2xl font-bold text-white mb-2">
            AI 모델 분석 중...
          </h2>
          <p className="text-gray-400">
            학습된 모델로 데이터를 분석하고 있습니다
          </p>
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
          <p className="text-gray-300 mb-4">{error}</p>
          <button
            className="px-6 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg"
            onClick={() => window.location.reload()}
          >
            다시 시도
          </button>
        </div>
      </div>
    );
  }

  // 결과 표시
  if (results.length === 0) {
    return null;
  }

  const result = results[0];

  return (
    <div className="max-w-6xl mx-auto p-8">
      {/* 헤더 */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white mb-2">
          Step 6: 결과 분석
        </h1>
        <p className="text-gray-400">
          AI 모델이 분석한 결과를 확인하세요
        </p>
      </div>

      {/* 모델 정보 */}
      <div className="bg-gradient-to-r from-purple-900/20 to-blue-900/20 border border-purple-800/50 rounded-lg p-6 mb-6">
        <h3 className="text-lg font-semibold text-purple-300 mb-3">
          ✨ 분석 완료!
        </h3>
        <div className="space-y-2">
          <div className="flex justify-between">
            <span className="text-gray-400">모델 ID</span>
            <code className="text-white bg-gray-900 px-2 py-1 rounded text-sm">
              {modelId?.substring(0, 8)}
            </code>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-400">분석 유형</span>
            <span className="text-white font-semibold">{selectedTask}</span>
          </div>
        </div>
      </div>

      {/* Forecasting 결과 */}
      {result.task_type === 'forecasting' && result.predictions && (
        <div className="space-y-6">
          {/* 메트릭 */}
          {result.metrics && (
            <div className="bg-gray-900 border border-gray-800 rounded-lg p-6">
              <h3 className="text-lg font-semibold text-white mb-4">📊 성능 지표</h3>
              <div className="grid grid-cols-3 gap-4">
                <div className="bg-gray-800 rounded-lg p-4">
                  <div className="text-sm text-gray-400 mb-1">MAE</div>
                  <div className="text-2xl font-bold text-white">
                    {result.metrics.mae?.toFixed(4) || 'N/A'}
                  </div>
                </div>
                <div className="bg-gray-800 rounded-lg p-4">
                  <div className="text-sm text-gray-400 mb-1">RMSE</div>
                  <div className="text-2xl font-bold text-white">
                    {result.metrics.rmse?.toFixed(4) || 'N/A'}
                  </div>
                </div>
                <div className="bg-gray-800 rounded-lg p-4">
                  <div className="text-sm text-gray-400 mb-1">MAPE</div>
                  <div className="text-2xl font-bold text-white">
                    {result.metrics.mape?.toFixed(2)}%
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* 예측 결과 */}
          <div className="bg-gray-900 border border-gray-800 rounded-lg p-6">
            <h3 className="text-lg font-semibold text-white mb-4">🔮 예측 결과</h3>
            <div className="bg-gray-800 rounded-lg p-4 max-h-64 overflow-y-auto">
              <pre className="text-sm text-gray-300">
                {JSON.stringify(result.predictions.slice(0, 20), null, 2)}
              </pre>
              {result.predictions.length > 20 && (
                <p className="text-gray-400 text-sm mt-2">
                  ... 외 {result.predictions.length - 20}개
                </p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Classification 결과 */}
      {result.task_type === 'classification' && result.predictions && (
        <div className="space-y-6">
          <div className="bg-gray-900 border border-gray-800 rounded-lg p-6">
            <h3 className="text-lg font-semibold text-white mb-4">🎯 분류 결과</h3>
            <div className="bg-gray-800 rounded-lg p-4 max-h-64 overflow-y-auto">
              <pre className="text-sm text-gray-300">
                {JSON.stringify(result.predictions.slice(0, 20), null, 2)}
              </pre>
            </div>
          </div>
        </div>
      )}

      {/* Anomaly Detection 결과 */}
      {result.task_type === 'anomaly_detection' && result.metrics && (
        <div className="space-y-6">
          <div className="bg-gray-900 border border-gray-800 rounded-lg p-6">
            <h3 className="text-lg font-semibold text-white mb-4">🚨 이상치 탐지 결과</h3>
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-gray-800 rounded-lg p-4">
                <div className="text-sm text-gray-400 mb-1">총 이상치</div>
                <div className="text-2xl font-bold text-orange-400">
                  {result.metrics.total_anomalies || 0}개
                </div>
              </div>
              <div className="bg-gray-800 rounded-lg p-4">
                <div className="text-sm text-gray-400 mb-1">이상치 비율</div>
                <div className="text-2xl font-bold text-orange-400">
                  {result.metrics.anomaly_rate?.toFixed(2)}%
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 요약 */}
      {result.summary && (
        <div className="bg-gradient-to-r from-green-900/20 to-blue-900/20 border border-green-800/50 rounded-lg p-6">
          <h3 className="text-lg font-semibold text-green-300 mb-3">
            📝 핵심 요약
          </h3>
          <p className="text-gray-300 leading-relaxed">{result.summary}</p>
        </div>
      )}

      {/* 액션 버튼 */}
      <div className="flex justify-end gap-4 mt-8">
        <button
          onClick={handleNext}
          className="px-8 py-3 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white font-semibold rounded-lg transition-all"
        >
          다음 단계: 최종 결과 →
        </button>
      </div>
    </div>
  );
}
