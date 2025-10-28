// pages/FineTuningPage.tsx
// Step 5: AI 학습 (Fine-tuning) 페이지

import { useState, useEffect } from 'react';
import { api } from '../services/api';
import type { FineTuningJob, FineTuningStatus } from '../types/index';

interface FineTuningPageProps {
  datasetId: string;
  selectedTask: string;
  selectedInsights: string[];
  selectedPreprocessingPlans: string[];
  onNext: (finetuneJobId: string) => void;
}

export function FineTuningPage({
  datasetId,
  selectedTask,
  selectedInsights,
  selectedPreprocessingPlans,
  onNext,
}: FineTuningPageProps) {
  const [isInitializing, setIsInitializing] = useState(false);
  const [isTraining, setIsTraining] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [finetuneJob, setFinetuneJob] = useState<FineTuningJob | null>(null);
  const [status, setStatus] = useState<FineTuningStatus | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [preprocessedDataIds, setPreprocessedDataIds] = useState<string[]>([]);

  // 1단계: 분석 세션 초기화 + 전처리 실행
  const initializeAndPreprocess = async () => {
    try {
      setIsInitializing(true);
      setError(null);

      console.log('🎯 Step 1: Initializing analysis session...');
      const sessionData = await api.initializeAnalysis(datasetId);
      const newSessionId = sessionData.session_id;
      setSessionId(newSessionId);
      console.log('✅ Session created:', newSessionId);

      console.log('🔧 Step 2: Executing preprocessing...');
      const preprocessResult = await api.executePreprocessing(
        newSessionId,
        selectedPreprocessingPlans
      );
      console.log('✅ Preprocessing completed:', preprocessResult);

      // job_id 저장
      const jobId = preprocessResult.job_id;

      // 전처리 완료 대기 (polling)
      let jobComplete = false;
      let attempts = 0;
      const maxAttempts = 60; // 최대 5분 (5초 x 60)

      while (!jobComplete && attempts < maxAttempts) {
        await new Promise((resolve) => setTimeout(resolve, 5000)); // 5초 대기
        
        const jobStatus = await api.getJobStatus(jobId);
        console.log(`📊 Job status (attempt ${attempts + 1}):`, jobStatus.status);

        if (jobStatus.status === 'completed') {
          jobComplete = true;
          // preprocessed_data_ids 추출
          if (jobStatus.result?.preprocessed_data_ids) {
            setPreprocessedDataIds(jobStatus.result.preprocessed_data_ids);
            console.log('✅ Preprocessed data IDs:', jobStatus.result.preprocessed_data_ids);
          }
        } else if (jobStatus.status === 'failed') {
          throw new Error(jobStatus.error || '전처리 실행 실패');
        }

        attempts++;
      }

      if (!jobComplete) {
        throw new Error('전처리 작업이 시간 초과되었습니다');
      }

    } catch (err: any) {
      console.error('❌ Initialization/Preprocessing failed:', err);
      setError(err.message || '초기화 또는 전처리 중 오류가 발생했습니다');
    } finally {
      setIsInitializing(false);
    }
  };

  // 2단계: Fine-tuning 시작
  const startTraining = async () => {
    if (preprocessedDataIds.length === 0) {
      setError('전처리된 데이터가 없습니다');
      return;
    }

    try {
      setIsTraining(true);
      setError(null);

      console.log('🚀 Starting fine-tuning...');
      console.log('Preprocessed Data IDs:', preprocessedDataIds);
      console.log('Task Type:', selectedTask);

      // Task 파라미터 설정
      const taskParams: any = {};
      if (selectedTask === 'forecasting') {
        taskParams.forecast_horizon = 192; // 기본값
      } else if (selectedTask === 'classification') {
        taskParams.num_classes = 2; // 기본값
      } else if (selectedTask === 'anomaly_detection') {
        taskParams.sensitivity = 0.5; // 기본값
      }

      const job = await api.startFineTuning(
        preprocessedDataIds,
        selectedTask as 'forecasting' | 'classification' | 'anomaly_detection',
        taskParams
      );

      console.log('✅ Fine-tuning job started:', job);
      setFinetuneJob(job);

      // 상태 polling 시작
      pollTrainingStatus(job.finetune_job_id);
    } catch (err: any) {
      console.error('❌ Failed to start fine-tuning:', err);
      setError(err.message || 'Fine-tuning 시작 실패');
      setIsTraining(false);
    }
  };

  // Fine-tuning 상태 polling
  const pollTrainingStatus = async (jobId: string) => {
    const pollInterval = setInterval(async () => {
      try {
        const currentStatus = await api.getFineTuningStatus(jobId);
        console.log('📊 Training status:', currentStatus);
        setStatus(currentStatus);

        if (currentStatus.status === 'completed') {
          clearInterval(pollInterval);
          setIsTraining(false);
          console.log('✅ Training completed!');
          // 자동으로 다음 단계로 (5초 후)
          setTimeout(() => {
            onNext(jobId);
          }, 5000);
        } else if (currentStatus.status === 'failed') {
          clearInterval(pollInterval);
          setIsTraining(false);
          setError(currentStatus.error || 'Fine-tuning 실패');
        }
      } catch (err: any) {
        console.error('❌ Failed to fetch training status:', err);
        clearInterval(pollInterval);
        setIsTraining(false);
        setError(err.message || '상태 조회 실패');
      }
    }, 5000); // 5초마다 polling
  };

  // 초기 로드 시 전처리 자동 시작
  useEffect(() => {
    initializeAndPreprocess();
  }, []);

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

  // 초기화 중
  if (isInitializing) {
    return (
      <div className="max-w-4xl mx-auto p-8">
        <div className="text-center py-12">
          <div className="inline-block w-16 h-16 border-4 border-purple-600 border-t-transparent rounded-full animate-spin mb-4"></div>
          <h2 className="text-2xl font-bold text-white mb-2">
            데이터 전처리 중...
          </h2>
          <p className="text-gray-400">
            선택한 전처리 방법을 적용하고 있습니다
          </p>
        </div>
      </div>
    );
  }

  // 학습 시작 대기 중
  if (!finetuneJob && preprocessedDataIds.length > 0) {
    return (
      <div className="max-w-4xl mx-auto p-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-white mb-2">
            Step 5: AI 학습
          </h1>
          <p className="text-gray-400">
            전처리가 완료되었습니다. AI 모델 학습을 시작하세요
          </p>
        </div>

        <div className="bg-gradient-to-r from-purple-900/20 to-blue-900/20 border border-purple-800/50 rounded-lg p-8 text-center mb-6">
          <div className="text-6xl mb-4">🎯</div>
          <h2 className="text-2xl font-bold text-white mb-3">
            전처리 완료!
          </h2>
          <p className="text-gray-300 mb-2">
            {preprocessedDataIds.length}개의 데이터셋이 준비되었습니다
          </p>
          <p className="text-gray-400 text-sm">
            MOMENT 모델을 사용한 Fine-tuning이 진행됩니다 (약 10-30분 소요)
          </p>
        </div>

        <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 mb-6">
          <h3 className="text-lg font-semibold text-white mb-4">📋 학습 설정</h3>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-gray-400">분석 태스크</span>
              <span className="text-white font-semibold">{selectedTask}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">선택된 인사이트</span>
              <span className="text-white font-semibold">{selectedInsights.length}개</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">전처리 플랜</span>
              <span className="text-white font-semibold">{selectedPreprocessingPlans.length}개</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">학습 에포크</span>
              <span className="text-white font-semibold">100 epochs</span>
            </div>
          </div>
        </div>

        <button
          onClick={startTraining}
          disabled={isTraining}
          className="w-full py-4 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white font-semibold rounded-lg transition-all"
        >
          🚀 AI 학습 시작
        </button>
      </div>
    );
  }

  // 학습 진행 중
  if (isTraining && status) {
    const progress = status.progress || 0;
    const currentEpoch = status.current_epoch || 0;
    const totalEpochs = status.total_epochs || 100;

    // 예상 남은 시간 계산
    const etaMinutes = status.eta_seconds ? Math.ceil(status.eta_seconds / 60) : null;

    return (
      <div className="max-w-4xl mx-auto p-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-white mb-2">
            Step 5: AI 학습 진행 중
          </h1>
          <p className="text-gray-400">
            MOMENT 모델이 데이터를 학습하고 있습니다...
          </p>
        </div>

        {/* 진행률 */}
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-8 mb-6">
          <div className="flex justify-between items-center mb-4">
            <span className="text-xl font-bold text-white">
              {progress.toFixed(1)}%
            </span>
            <span className="text-gray-400">
              {currentEpoch} / {totalEpochs} epochs
            </span>
          </div>

          {/* 프로그레스 바 */}
          <div className="relative w-full h-4 bg-gray-800 rounded-full overflow-hidden mb-4">
            <div
              className="absolute top-0 left-0 h-full bg-gradient-to-r from-purple-600 to-blue-600 transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>

          {etaMinutes && (
            <p className="text-center text-gray-400 text-sm">
              ⏱️ 예상 남은 시간: 약 {etaMinutes}분
            </p>
          )}
        </div>

        {/* 학습 메트릭 */}
        {status.metrics && (
          <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 mb-6">
            <h3 className="text-lg font-semibold text-white mb-4">📊 학습 메트릭</h3>
            <div className="grid grid-cols-3 gap-4">
              <div className="bg-gray-800 rounded-lg p-4">
                <div className="text-sm text-gray-400 mb-1">Train Loss</div>
                <div className="text-2xl font-bold text-white">
                  {status.metrics.train_loss?.toFixed(4) || 'N/A'}
                </div>
              </div>
              <div className="bg-gray-800 rounded-lg p-4">
                <div className="text-sm text-gray-400 mb-1">Val Loss</div>
                <div className="text-2xl font-bold text-white">
                  {status.metrics.val_loss?.toFixed(4) || 'N/A'}
                </div>
              </div>
              <div className="bg-gray-800 rounded-lg p-4">
                <div className="text-sm text-gray-400 mb-1">Current Metric</div>
                <div className="text-2xl font-bold text-white">
                  {status.metrics.current_metric?.toFixed(4) || 'N/A'}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* 학습 정보 */}
        <div className="bg-gradient-to-r from-purple-900/20 to-blue-900/20 border border-purple-800/50 rounded-lg p-6">
          <h3 className="text-lg font-semibold text-purple-300 mb-3">
            💡 학습 중 안내
          </h3>
          <ul className="space-y-2 text-gray-300">
            <li>• 학습은 백그라운드에서 진행되며, 페이지를 벗어나도 계속됩니다</li>
            <li>• 약 10-30분 소요되며, GPU 상태에 따라 달라질 수 있습니다</li>
            <li>• 학습 완료 시 자동으로 다음 단계로 이동합니다</li>
          </ul>
        </div>
      </div>
    );
  }

  return null;
}
