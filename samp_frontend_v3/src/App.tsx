// App.tsx
// 메인 애플리케이션 - 7단계 워크플로우 관리 + 라우팅

import { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Sidebar } from './components/Sidebar';
import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { UploadPage } from './pages/UploadPage';
import { TaskPage } from './pages/TaskPage';
import { InsightPage } from './pages/InsightPage';
import { PreprocessingPage } from './pages/PreprocessingPage';
import { FineTuningPage } from './pages/FineTuningPage';
import { InferencePage } from './pages/InferencePage';
import { ResultsPage } from './pages/ResultsPage';
import type { WorkflowState } from './types/index';

/**
 * 대시보드 컴포넌트 (인증 후 메인 워크플로우)
 */
function Dashboard() {
  // ===== 워크플로우 상태 관리 =====
  const [workflow, setWorkflow] = useState<WorkflowState>({
    currentStep: 1,
    datasetId: null,
    selectedTask: null,
    selectedInsights: [],
    selectedPreprocessingPlans: [],
    finetuneJobId: null,
    modelId: null,
  });

  const [sessionId, setSessionId] = useState<string | null>(null);
  const [resultIds, setResultIds] = useState<string[]>([]);

  /**
   * Step 1 완료: 데이터 업로드
   */
  const handleUploadComplete = (datasetId: string) => {
    setWorkflow((prev) => ({
      ...prev,
      datasetId,
      currentStep: 2,
    }));
  };

  /**
   * Step 2 완료: 태스크 선택
   */
  const handleTaskSelected = (taskType: string) => {
    setWorkflow((prev) => ({
      ...prev,
      selectedTask: taskType,
      currentStep: 3,
    }));
  };

  /**
   * Step 3 완료: 인사이트 선택
   */
  const handleInsightsSelected = (insightIds: string[]) => {
    setWorkflow((prev) => ({
      ...prev,
      selectedInsights: insightIds,
      currentStep: 4,
    }));
  };

  /**
   * Step 4 완료: 전처리 플랜 선택
   */
  const handlePreprocessingSelected = (planIds: string[]) => {
    setWorkflow((prev) => ({
      ...prev,
      selectedPreprocessingPlans: planIds,
      currentStep: 5,
    }));
  };

  /**
   * Step 5 완료: Fine-tuning
   */
  const handleFineTuningComplete = (jobId: string) => {
    setWorkflow((prev) => ({
      ...prev,
      finetuneJobId: jobId,
      currentStep: 6,
    }));
  };

  /**
   * Step 6 완료: Inference
   */
  const handleInferenceComplete = (resultIdList: string[]) => {
    setResultIds(resultIdList);
    setWorkflow((prev) => ({
      ...prev,
      currentStep: 7,
    }));
  };

  /**
   * 이전 단계로 이동
   */
  const goBack = () => {
    setWorkflow((prev) => ({
      ...prev,
      currentStep: Math.max(1, prev.currentStep - 1),
    }));
  };

  /**
   * 현재 단계에 따라 적절한 페이지 렌더링
   */
  const renderCurrentStep = () => {
    switch (workflow.currentStep) {
      case 1:
        return <UploadPage onNext={handleUploadComplete} />;

      case 2:
        return workflow.datasetId ? (
          <TaskPage
            datasetId={workflow.datasetId}
            onNext={handleTaskSelected}
          />
        ) : null;

      case 3:
        return workflow.datasetId && workflow.selectedTask ? (
          <InsightPage
            datasetId={workflow.datasetId}
            selectedTask={workflow.selectedTask}
            onNext={handleInsightsSelected}
          />
        ) : null;

      case 4:
        return workflow.datasetId &&
          workflow.selectedTask &&
          workflow.selectedInsights.length > 0 ? (
          <PreprocessingPage
            datasetId={workflow.datasetId}
            selectedTask={workflow.selectedTask}
            selectedInsights={workflow.selectedInsights}
            onNext={handlePreprocessingSelected}
          />
        ) : null;

      case 5:
        return workflow.datasetId &&
          workflow.selectedTask &&
          workflow.selectedInsights.length > 0 &&
          workflow.selectedPreprocessingPlans.length > 0 ? (
          <FineTuningPage
            datasetId={workflow.datasetId}
            selectedTask={workflow.selectedTask}
            selectedInsights={workflow.selectedInsights}
            selectedPreprocessingPlans={workflow.selectedPreprocessingPlans}
            onNext={handleFineTuningComplete}
          />
        ) : null;

      case 6:
        return workflow.finetuneJobId && workflow.selectedTask ? (
          <InferencePage
            finetuneJobId={workflow.finetuneJobId}
            selectedTask={workflow.selectedTask}
            onNext={handleInferenceComplete}
          />
        ) : null;

      case 7:
        return sessionId && resultIds.length > 0 ? (
          <ResultsPage sessionId={sessionId} resultIds={resultIds} />
        ) : (
          <div className="max-w-4xl mx-auto p-8">
            <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 text-center">
              <h2 className="text-2xl font-bold text-white mb-4">
                결과를 불러오는 중...
              </h2>
              <p className="text-gray-400">
                잠시만 기다려주세요
              </p>
            </div>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="flex min-h-screen bg-black">
      {/* 사이드바 */}
      <Sidebar currentStep={workflow.currentStep} />

      {/* 메인 콘텐츠 */}
      <main className="flex-1 overflow-y-auto">
        {renderCurrentStep()}
      </main>

      {/* 개발 모드 디버깅 정보 */}
      {import.meta.env.DEV && (
        <div className="fixed bottom-4 right-4 bg-gray-900 border border-gray-800 rounded-lg p-4 text-xs text-gray-400 max-w-xs">
          <div className="font-semibold text-purple-400 mb-2">Debug Info</div>
          <div>Step: {workflow.currentStep}</div>
          <div>Dataset: {workflow.datasetId?.substring(0, 8) || 'None'}</div>
          <div>Task: {workflow.selectedTask || 'None'}</div>
          <div>Insights: {workflow.selectedInsights.length}</div>
          <div>Plans: {workflow.selectedPreprocessingPlans.length}</div>
          <div>Job: {workflow.finetuneJobId?.substring(0, 8) || 'None'}</div>
        </div>
      )}
    </div>
  );
}

/**
 * 인증 확인 컴포넌트
 */
function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = !!localStorage.getItem('access_token');

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}

/**
 * 메인 App 컴포넌트
 */
function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* 공개 페이지 */}
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        {/* 인증 필요 페이지 */}
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <Dashboard />
            </ProtectedRoute>
          }
        />

        {/* 404 - 기본 페이지로 리다이렉트 */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
