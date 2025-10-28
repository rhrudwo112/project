// services/api.ts
// ë°±ì—”ë“œ API í˜¸ì¶œì„ ìœ„í•œ í´ë¼ì´ì–¸íŠ¸ (ìµœì¢… ìˆ˜ì • ë²„ì „)

// íƒ€ìž… ì •ì˜ (ë°±ì—”ë“œ API ì‘ë‹µ íƒ€ìž…)
export interface UploadResponse {
  dataset_id: string;
  name: string;
  file_path: string;
  row_count: number;
  column_count: number;
  columns: string[];
  created_at: string;
  basic_stats?: {
    [key: string]: {
      mean?: number;
      median?: number;
      std?: number;
      min?: number;
      max?: number;
      count?: number;
      unique?: number;
    };
  };
  preview?: any[][];
}

export interface TaskRecommendation {
  task_type: string;
  confidence_score: number;
  reasoning: string;
  priority: number;
  data_characteristics?: {
    seasonality?: boolean;
    trend_strength?: number;
    stationarity?: boolean;
  };
}

export interface TaskRecommendationResponse {
  recommendations: TaskRecommendation[];
  top_recommendation: string;
  rag_context?: any[];
}

export interface InsightRecommendation {
  insight_id: string;
  title: string;
  description: string;
  confidence_score: number;
  priority: number;
  columns_used?: string[];
  analysis_method?: string;
}

export interface InsightRecommendationResponse {
  insights: InsightRecommendation[];
  top_insights: string[];
  overall_strategy?: string;
  reasoning?: string[];
  rag_context?: any[];
}

export interface PreprocessingRecommendationResponse {
  preprocessing_plans: any[];
  recommended_plan_ids: string[];
  rag_context?: any[];
}

export interface FineTuningJob {
  job_id: string;
  status: string;
  created_at: string;
}

export interface FineTuningStatus {
  job_id: string;
  status: string;
  progress: number;
  current_epoch?: number;
  total_epochs?: number;
  metrics?: any;
  error?: string;
}

export interface ForecastResult {
  result_id: string;
  predictions: number[];
  confidence_intervals?: any;
  metrics?: any;
}

export interface ClassificationResult {
  result_id: string;
  predictions: string[];
  probabilities?: number[][];
  metrics?: any;
}

export interface AnomalyResult {
  result_id: string;
  anomaly_scores: number[];
  anomalies: number[];
  metrics?: any;
}

// í™˜ê²½ ë³€ìˆ˜ì—ì„œ API URL ê°€ì ¸ì˜¤ê¸° (ê¸°ë³¸ê°’: localhost:8011)
const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8011/api/v1";

// ìž„ì‹œ user_id ìƒì„± (ì‹¤ì œë¡œëŠ” ë¡œê·¸ì¸ í›„ ë°›ì•„ì•¼ í•¨)
const generateUserId = (): string => {
  // ë¡œì»¬ìŠ¤í† ë¦¬ì§€ì—ì„œ user_id í™•ì¸
  let userId = localStorage.getItem('user_id');
  
  if (!userId) {
    // UUID v4 ìƒì„±
    userId = 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
      const r = Math.random() * 16 | 0;
      const v = c === 'x' ? r : (r & 0x3 | 0x8);
      return v.toString(16);
    });
    localStorage.setItem('user_id', userId);
  }
  
  return userId;
};

/**
 * API í´ë¼ì´ì–¸íŠ¸ í´ëž˜ìŠ¤
 * ëª¨ë“  ë°±ì—”ë“œ API í˜¸ì¶œì„ ë‹´ë‹¹
 */
class ApiClient {
  private baseURL: string;

  constructor(baseURL: string) {
    this.baseURL = baseURL;
  }

  /**
   * ê³µí†µ HTTP ìš”ì²­ ë©”ì„œë“œ
   */
  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${this.baseURL}${endpoint}`;

    try {
      const response = await fetch(url, {
        ...options,
        headers: {
          'Content-Type': 'application/json',
          ...options.headers,
        },
      });

      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: "ìš”ì²­ ì‹¤íŒ¨" }));
        console.error("âŒ API Error Details:", {
          url,
          status: response.status,
          statusText: response.statusText,
          error
        });
        throw new Error(error.detail || JSON.stringify(error) || "ìš”ì²­ ì‹¤íŒ¨");
      }

      return await response.json();
    } catch (error) {
      console.error("API Error:", error);
      throw error;
    }
  }

  // ============= GET ìš”ì²­ =============
  async get<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, { method: 'GET' });
  }

  // ============= POST ìš”ì²­ =============
  async post<T>(endpoint: string, data?: any): Promise<T> {
    return this.request<T>(endpoint, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  // ============= DELETE ìš”ì²­ =============
  async delete<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, { method: 'DELETE' });
  }

  // ============= íŒŒì¼ ì—…ë¡œë“œ (ìµœì¢… ìˆ˜ì •) =============
  async uploadDataset(
    file: File,
    datasetName?: string
  ): Promise<UploadResponse> {
    const formData = new FormData();
    
    // 1. user_id ì¶”ê°€ (í•„ìˆ˜!)
    const userId = generateUserId();
    formData.append("user_id", userId);
    
    // 2. file ì¶”ê°€ (í•„ìˆ˜!)
    formData.append("file", file);
    
    // 3. name ì¶”ê°€ (í•„ìˆ˜!)
    const name = datasetName || file.name.replace(/\.csv$/i, '');
    formData.append("name", name);

    const url = `${this.baseURL}/data/upload`;
    
    console.log("ðŸš€ Uploading dataset...");
    console.log("ðŸ‘¤ User ID:", userId);
    console.log("ðŸ“„ File:", file.name, file.size, "bytes");
    console.log("ðŸ·ï¸ Name:", name);
    
    try {
      const response = await fetch(url, {
        method: 'POST',
        body: formData,
        // Content-Type ìžë™ ì„¤ì • (multipart/form-data)
      });

      console.log("ðŸ“¥ Response status:", response.status);

      if (!response.ok) {
        const error = await response.json().catch(() => ({ 
          detail: `íŒŒì¼ ì—…ë¡œë“œ ì‹¤íŒ¨: ${response.status}` 
        }));
        console.error("âŒ Upload error:", error);
        throw new Error(error.detail || 'íŒŒì¼ ì—…ë¡œë“œ ì‹¤íŒ¨');
      }

      const data = await response.json();
      console.log("âœ… Upload successful:", data);
      return data;
    } catch (error) {
      console.error("ðŸ’¥ Upload Error:", error);
      throw error;
    }
  }

  /**
   * ë°ì´í„°ì…‹ ì •ë³´ ì¡°íšŒ
   * GET /api/v1/data/{dataset_id}
   */
  async getDataset(datasetId: string): Promise<any> {
    return this.get(`/data/${datasetId}`);
  }

  /**
   * ë°ì´í„°ì…‹ ì‚­ì œ
   * DELETE /api/v1/data/{dataset_id}
   */
  async deleteDataset(datasetId: string): Promise<void> {
    return this.delete(`/data/${datasetId}`);
  }

  // ===== Step 2: íƒœìŠ¤í¬ ì¶”ì²œ =====
  
  /**
   * AI íƒœìŠ¤í¬ ì¶”ì²œ ìš”ì²­
   * POST /api/v1/agents/recommend-task
   */
  async recommendTask(datasetId: string): Promise<TaskRecommendationResponse> {
    return this.post<TaskRecommendationResponse>(
      '/agents/recommend-task',
      { dataset_id: datasetId }
    );
  }

  // ===== Step 3: ì¸ì‚¬ì´íŠ¸ ì¶”ì²œ =====
  
  /**
   * AI ì¸ì‚¬ì´íŠ¸ ì¶”ì²œ ìš”ì²­
   * POST /api/v1/agents/recommend-insights
   */
  async recommendInsights(
    datasetId: string,
    selectedTask: string
  ): Promise<InsightRecommendationResponse> {
    return this.post<InsightRecommendationResponse>(
      '/agents/recommend-insights',
      {
        dataset_id: datasetId,
        task_type: selectedTask,  // selected_taskê°€ ì•„ë‹ˆë¼ task_type!
      }
    );
  }

  // ===== Step 4: ì „ì²˜ë¦¬ ì¶”ì²œ =====
  
  /**
   * AI ì „ì²˜ë¦¬ ì¶”ì²œ ìš”ì²­
   * POST /api/v1/agents/recommend-preprocessing
   */
  async recommendPreprocessing(
    datasetId: string,
    selectedTask: string,
    selectedInsights: string[]
  ): Promise<PreprocessingRecommendationResponse> {
    return this.post<PreprocessingRecommendationResponse>(
      '/agents/recommend-preprocessing',
      {
        dataset_id: datasetId,
        task_type: selectedTask,  // selected_taskê°€ ì•„ë‹ˆë¼ task_type!
        selected_insights: selectedInsights,
      }
    );
  }

  /**
   * ë¶„ì„ ì„¸ì…˜ ì´ˆê¸°í™”
   * POST /api/v1/analysis/initialize
   */
  async initializeAnalysis(datasetId: string): Promise<any> {
    return this.post('/analysis/initialize', {
      dataset_id: datasetId,
    });
  }

  /**
   * ì „ì²˜ë¦¬ ì‹¤í–‰
   * POST /api/v1/analysis/preprocess
   */
  async executePreprocessing(
    sessionId: string,
    preprocessingPlanIds: string[]
  ): Promise<any> {
    return this.post('/analysis/preprocess', {
      session_id: sessionId,
      preprocessing_plan_ids: preprocessingPlanIds,
    });
  }

  /**
   * ìž‘ì—… ìƒíƒœ ì¡°íšŒ
   * GET /api/v1/analysis/job/{job_id}/status
   */
  async getJobStatus(jobId: string): Promise<any> {
    return this.get(`/analysis/job/${jobId}/status`);
  }

  // ===== Step 5: Fine-tuning =====
  
  /**
   * MOMENT ëª¨ë¸ Fine-tuning ì‹œìž‘ (100 Epochs)
   * POST /api/v1/moment/finetune
   */
  async startFineTuning(
    preprocessedDataIds: string[],
    taskType: 'forecasting' | 'classification' | 'anomaly_detection',
    taskParams?: {
      forecast_horizon?: number;
      num_classes?: number;
      class_labels?: string[];
      sensitivity?: number;
    }
  ): Promise<FineTuningJob> {
    return this.post<FineTuningJob>('/moment/finetune', {
      preprocessed_data_ids: preprocessedDataIds,
      task_type: taskType,
      task_params: taskParams,
    });
  }

  /**
   * Fine-tuning ìƒíƒœ ì¡°íšŒ
   * GET /api/v1/moment/finetune/{job_id}/status
   */
  async getFineTuningStatus(jobId: string): Promise<FineTuningStatus> {
    return this.get<FineTuningStatus>(
      `/moment/finetune/${jobId}/status`
    );
  }

  // ===== Step 6: ì¶”ë¡  =====
  
  /**
   * ì˜ˆì¸¡ ìˆ˜í–‰ (Forecasting)
   * POST /api/v1/moment/forecast
   */
  async forecast(
    preprocessedDataId: string,
    horizon: number,
    modelId?: string,
    confidenceLevel: number = 0.95
  ): Promise<ForecastResult> {
    return this.post<ForecastResult>('/moment/forecast', {
      model_id: modelId,
      preprocessed_data_id: preprocessedDataId,
      horizon: horizon,
      confidence_level: confidenceLevel,
    });
  }

  /**
   * ë¶„ë¥˜ ìˆ˜í–‰ (Classification)
   * POST /api/v1/moment/classify
   */
  async classify(
    preprocessedDataId: string,
    numClasses: number,
    modelId?: string
  ): Promise<ClassificationResult> {
    return this.post<ClassificationResult>('/moment/classify', {
      model_id: modelId,
      preprocessed_data_id: preprocessedDataId,
      num_classes: numClasses,
    });
  }

  /**
   * ì´ìƒì¹˜ íƒì§€ (Anomaly Detection)
   * POST /api/v1/moment/detect-anomalies
   */
  async detectAnomalies(
    preprocessedDataId: string,
    sensitivity: number = 0.5,
    modelId?: string
  ): Promise<AnomalyResult> {
    return this.post<AnomalyResult>(
      '/moment/detect-anomalies',
      {
        model_id: modelId,
        preprocessed_data_id: preprocessedDataId,
        sensitivity: sensitivity,
      }
    );
  }

  // ===== Step 7: ì¸ì‚¬ì´íŠ¸ ìƒì„± =====
  
  /**
   * ì¢…í•© ì¸ì‚¬ì´íŠ¸ ìƒì„±
   * POST /api/v1/insights/generate
   */
  async generateInsights(
    sessionId: string,
    resultIds: string[],
    insightType: 'executive' | 'technical' | 'operational' = 'executive'
  ): Promise<any> {
    return this.post('/insights/generate', {
      session_id: sessionId,
      result_ids: resultIds,
      insight_type: insightType,
    });
  }

  /**
   * ì¸ì‚¬ì´íŠ¸ ë³´ê³ ì„œ ë‹¤ìš´ë¡œë“œ
   * GET /api/v1/insights/{insight_id}/report?format={format}
   */
  async downloadInsightReport(
    insightId: string,
    format: 'pdf' | 'html' | 'pptx' = 'pdf'
  ): Promise<Blob> {
    const url = `${this.baseURL}/insights/${insightId}/report?format=${format}`;
    const response = await fetch(url);
    
    if (!response.ok) {
      throw new Error('ë³´ê³ ì„œ ë‹¤ìš´ë¡œë“œ ì‹¤íŒ¨');
    }
    
    return await response.blob();
  }

  // ===== ëª¨ë¸ ê´€ë¦¬ =====
  
  /**
   * Fine-tuned ëª¨ë¸ ì €ìž¥ ë° ë©”íƒ€ë°ì´í„° ë“±ë¡
   * POST /api/v1/models/save
   */
  async saveModel(
    finetuneJobId: string,
    modelName: string,
    description?: string
  ): Promise<any> {
    return this.post('/models/save', {
      finetune_job_id: finetuneJobId,
      model_name: modelName,
      description: description,
    });
  }

  /**
   * ì €ìž¥ëœ ëª¨ë¸ ì •ë³´ ì¡°íšŒ
   * GET /api/v1/models/{model_id}
   */
  async getModel(modelId: string): Promise<any> {
    return this.get(`/models/${modelId}`);
  }

  /**
   * ìœ ì‚¬ ëª¨ë¸ ê²€ìƒ‰ (ChromaDB ê¸°ë°˜)
   * GET /api/v1/models/search
   */
  async searchModels(
    datasetCharacteristics: any,
    taskType?: string,
    topK: number = 5
  ): Promise<any> {
    return this.post('/models/search', {
      dataset_characteristics: datasetCharacteristics,
      task_type: taskType,
      top_k: topK,
    });
  }

  /**
   * ì €ìž¥ëœ ëª¨ë¸ ì‚­ì œ
   * DELETE /api/v1/models/{model_id}
   */
  async deleteModel(modelId: string): Promise<void> {
    return this.delete(`/models/${modelId}`);
  }

  // ===== RAG ì„œë¹„ìŠ¤ =====
  
  /**
   * íŒ¨í„´ ê²€ìƒ‰
   * POST /api/v1/rag/search-patterns
   */
  async searchPatterns(
    query: string,
    filters?: any,
    topK: number = 5
  ): Promise<any> {
    return this.post('/rag/search-patterns', {
      query: query,
      filters: filters,
      top_k: topK,
    });
  }

  /**
   * RAG í†µê³„
   * GET /api/v1/rag/stats
   */
  async getRagStats(): Promise<any> {
    return this.get('/rag/stats');
  }

  // ===== ì¸ì¦ =====
  
  /**
   * ì‚¬ìš©ìž ë“±ë¡
   * POST /api/v1/auth/register
   */
  async register(
    email: string,
    password: string,
    organization?: string
  ): Promise<any> {
    return this.post('/auth/register', {
      email,
      password,
      organization,
    });
  }

  /**
   * ë¡œê·¸ì¸
   * POST /api/v1/auth/login
   */
  async login(email: string, password: string): Promise<any> {
    return this.post('/auth/login', {
      email,
      password,
    });
  }

  /**
   * í† í° ê°±ì‹ 
   * POST /api/v1/auth/refresh
   */
  async refreshToken(refreshToken: string): Promise<any> {
    return this.post('/auth/refresh', {
      refresh_token: refreshToken,
    });
  }

  // ===== í—¬ìŠ¤ ì²´í¬ =====
  
  /**
   * API ì„œë²„ ìƒíƒœ í™•ì¸
   * GET /api/v1/health
   */
  async healthCheck(): Promise<any> {
    return this.get('/health');
  }
}

// API í´ë¼ì´ì–¸íŠ¸ ì¸ìŠ¤í„´ìŠ¤ ë‚´ë³´ë‚´ê¸°
export const api = new ApiClient(API_BASE_URL);