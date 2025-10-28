// types/index.ts
// 백엔드 API 응답 타입 정의

// ============= Step 1: 데이터 업로드 =============
export interface UploadResponse {
  dataset_id: string;          // 데이터셋 고유 ID
  file_url: string;            // 파일 URL
  basic_stats: {
    rows: number;              // 행 수
    columns: number;           // 컬럼 수
    date_range: {
      start: string;
      end: string;
    };
    missing_ratio: number;     // 빈 값 비율
  };
  preview?: any[];             // 미리보기 데이터
}

// ============= Step 2: 태스크 추천 =============
export interface TaskRecommendation {
  task_type: 'forecasting' | 'classification' | 'anomaly_detection';
  priority: number;             // 1-3
  confidence_score: number;     // 0-1
  reasoning: string;
  data_characteristics: {
    seasonality: boolean;
    trend_strength: number;
    stationarity: boolean;
    pattern_complexity: string;
  };
  rag_context?: {
    similar_cases: any[];
    success_rate: number;
  };
}

export interface TaskRecommendationResponse {
  recommendations: TaskRecommendation[];
  suggested_task: string;
}

// ============= Step 3: 인사이트 추천 =============
export interface Insight {
  insight_id: string;
  priority: number;             // 1-3
  title: string;
  description: string;
  columns_used: string[];
  analysis_method: string;
  expected_value: string;
  confidence_score: number;     // 0-1
}

export interface InsightRecommendationResponse {
  insights: Insight[];
  avoid_insights: string[];
  overall_strategy: string;
  reasoning: string[];
}

// ============= Step 4: 전처리 추천 =============
export interface PreprocessingStep {
  step: string;
  method: string;
  params: Record<string, any>;
  reason: string;
}

export interface PreprocessingPlan {
  plan_id: string;
  insight_id: string;
  insight_name: string;
  pipeline_steps: PreprocessingStep[];
  preview_stats: Record<string, any>;
  estimated_improvement: number;
}

export interface PreprocessingRecommendationResponse {
  preprocessing_plans: PreprocessingPlan[];
  overall_reasoning: string;
}

// ============= Step 5: Fine-tuning =============
export interface FineTuningJob {
  finetune_job_id: string;
  status: 'started' | 'training' | 'completed' | 'failed';
  epochs: number;
  estimated_time: number;       // 초 단위
  task_type: string;
}

export interface FineTuningStatus {
  job_id: string;
  status: 'training' | 'completed' | 'failed';
  current_epoch: number;
  total_epochs: number;
  progress: number;             // 0-100
  metrics?: {
    train_loss: number;
    val_loss: number;
    current_metric: number;
  };
  eta_seconds?: number;
}

// ============= Step 6: 추론 결과 =============
export interface ForecastResult {
  forecast_id: string;
  predictions: number[];
  confidence_intervals: Record<string, any>;
  metrics: {
    mae: number;
    rmse: number;
    mape: number;
  };
  model_used: string;
}

export interface ClassificationResult {
  classification_id: string;
  predictions: number[];
  probabilities: number[][];
  confusion_matrix: number[][];
  model_used: string;
}

export interface AnomalyResult {
  anomaly_id: string;
  anomalies: Array<{
    index: number;
    timestamp: string;
    score: number;
    type: string;
  }>;
  summary: {
    total_anomalies: number;
    anomaly_rate: number;
  };
  model_used: string;
}

// ============= 공통 =============
export interface ApiError {
  detail: string;
}

export interface WorkflowState {
  currentStep: number;           // 1-7
  datasetId: string | null;
  selectedTask: string | null;
  selectedInsights: string[];
  selectedPreprocessingPlans: string[];
  finetuneJobId: string | null;
  modelId: string | null;
}
