// pages/ResultsPage.tsx
// Step 7: 최종 결과 종합 대시보드

import { useState, useEffect } from 'react';
import { api } from '../services/api';

interface ResultsPageProps {
  sessionId: string;
  resultIds: string[];
}

interface InsightData {
  insight_id: string;
  summary: string;
  detailed_insights: any[];
  visualizations: string[];
  recommendations: any[];
  confidence_score: number;
}

export function ResultsPage({ sessionId, resultIds }: ResultsPageProps) {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [insightData, setInsightData] = useState<InsightData | null>(null);
  const [downloadFormat, setDownloadFormat] = useState<'pdf' | 'html' | 'pptx'>('pdf');

  // 종합 인사이트 생성
  useEffect(() => {
    const generateInsights = async () => {
      try {
        setIsLoading(true);
        setError(null);

        console.log('📊 Generating comprehensive insights...');
        console.log('Session ID:', sessionId);
        console.log('Result IDs:', resultIds);

        const insights = await api.generateInsights(
          sessionId,
          resultIds,
          'executive'
        );

        console.log('✅ Insights generated:', insights);
        setInsightData(insights);
      } catch (err: any) {
        console.error('❌ Failed to generate insights:', err);
        setError(err.message || '인사이트 생성 실패');
      } finally {
        setIsLoading(false);
      }
    };

    if (sessionId && resultIds.length > 0) {
      generateInsights();
    }
  }, [sessionId, resultIds]);

  // 보고서 다운로드
  const handleDownload = async () => {
    if (!insightData) return;

    try {
      const blob = await api.downloadInsightReport(
        insightData.insight_id,
        downloadFormat
      );

      // 다운로드 트리거
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `SAMP_Report_${Date.now()}.${downloadFormat}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err: any) {
      console.error('❌ Download failed:', err);
      setError(err.message || '보고서 다운로드 실패');
    }
  };

  // 새 분석 시작
  const handleNewAnalysis = () => {
    window.location.href = '/'; // 처음으로 돌아가기
  };

  // 로딩 중
  if (isLoading) {
    return (
      <div className="max-w-4xl mx-auto p-8">
        <div className="text-center py-12">
          <div className="inline-block w-16 h-16 border-4 border-purple-600 border-t-transparent rounded-full animate-spin mb-4"></div>
          <h2 className="text-2xl font-bold text-white mb-2">
            종합 인사이트 생성 중...
          </h2>
          <p className="text-gray-400">
            모든 분석 결과를 종합하고 있습니다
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

  if (!insightData) {
    return null;
  }

  return (
    <div className="max-w-6xl mx-auto p-8">
      {/* 헤더 */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white mb-2">
          Step 7: 최종 결과
        </h1>
        <p className="text-gray-400">
          AI가 분석한 모든 결과의 종합 인사이트입니다
        </p>
      </div>

      {/* 완료 배너 */}
      <div className="bg-gradient-to-r from-green-900/20 to-blue-900/20 border border-green-800/50 rounded-lg p-8 text-center mb-8">
        <div className="text-6xl mb-4">🎉</div>
        <h2 className="text-3xl font-bold text-white mb-3">
          분석 완료!
        </h2>
        <p className="text-gray-300 mb-2">
          AI 모델 학습과 분석이 성공적으로 완료되었습니다
        </p>
        <div className="inline-flex items-center gap-2 bg-green-900/30 border border-green-800 rounded-lg px-4 py-2 mt-4">
          <span className="text-green-400 font-semibold">신뢰도</span>
          <span className="text-2xl font-bold text-green-300">
            {Math.round(insightData.confidence_score * 100)}%
          </span>
        </div>
      </div>

      {/* 한 줄 요약 */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 mb-6">
        <h3 className="text-lg font-semibold text-white mb-3">
          ✨ 핵심 요약
        </h3>
        <p className="text-gray-300 text-lg leading-relaxed">
          {insightData.summary}
        </p>
      </div>

      {/* 상세 인사이트 */}
      {insightData.detailed_insights && insightData.detailed_insights.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 mb-6">
          <h3 className="text-lg font-semibold text-white mb-4">
            📝 상세 분석
          </h3>
          <div className="space-y-4">
            {insightData.detailed_insights.map((insight, index) => (
              <div
                key={index}
                className="bg-gray-800 border border-gray-700 rounded-lg p-4"
              >
                <h4 className="font-semibold text-purple-300 mb-2">
                  {insight.title || `인사이트 ${index + 1}`}
                </h4>
                <p className="text-gray-300 text-sm leading-relaxed">
                  {insight.description || insight.content}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 추천 사항 */}
      {insightData.recommendations && insightData.recommendations.length > 0 && (
        <div className="bg-gradient-to-r from-blue-900/20 to-purple-900/20 border border-blue-800/50 rounded-lg p-6 mb-6">
          <h3 className="text-lg font-semibold text-blue-300 mb-4">
            💡 비즈니스 추천 사항
          </h3>
          <div className="space-y-3">
            {insightData.recommendations.map((rec, index) => (
              <div key={index} className="flex items-start gap-3">
                <div className="flex-shrink-0 w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-bold">
                  {index + 1}
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    {rec.priority && (
                      <span
                        className={`text-xs px-2 py-1 rounded ${
                          rec.priority === '높음'
                            ? 'bg-red-900/30 text-red-300 border border-red-800'
                            : rec.priority === '중간'
                            ? 'bg-orange-900/30 text-orange-300 border border-orange-800'
                            : 'bg-blue-900/30 text-blue-300 border border-blue-800'
                        }`}
                      >
                        {rec.priority}
                      </span>
                    )}
                    <span className="text-white font-semibold">
                      {rec.title}
                    </span>
                  </div>
                  <p className="text-gray-300 text-sm">
                    {rec.description}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 시각화 */}
      {insightData.visualizations && insightData.visualizations.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 mb-6">
          <h3 className="text-lg font-semibold text-white mb-4">
            📈 시각화
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {insightData.visualizations.map((viz, index) => (
              <div
                key={index}
                className="bg-gray-800 border border-gray-700 rounded-lg p-4 aspect-video flex items-center justify-center"
              >
                <p className="text-gray-400">시각화 #{index + 1}</p>
                {/* TODO: Plotly 차트 렌더링 */}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 보고서 다운로드 */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 mb-8">
        <h3 className="text-lg font-semibold text-white mb-4">
          📥 보고서 다운로드
        </h3>
        <div className="flex items-center gap-4">
          <select
            value={downloadFormat}
            onChange={(e) => setDownloadFormat(e.target.value as any)}
            className="flex-1 bg-gray-800 border border-gray-700 text-white rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-purple-600"
          >
            <option value="pdf">PDF</option>
            <option value="html">HTML</option>
            <option value="pptx">PowerPoint</option>
          </select>
          <button
            onClick={handleDownload}
            className="px-8 py-3 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white font-semibold rounded-lg transition-all"
          >
            다운로드
          </button>
        </div>
      </div>

      {/* 액션 버튼 */}
      <div className="flex justify-center gap-4">
        <button
          onClick={handleNewAnalysis}
          className="px-8 py-3 bg-gradient-to-r from-green-600 to-blue-600 hover:from-green-700 hover:to-blue-700 text-white font-semibold rounded-lg transition-all"
        >
          🔄 새 분석 시작
        </button>
      </div>

      {/* 분석 정보 */}
      <div className="mt-8 text-center text-gray-500 text-sm">
        <p>분석 ID: {insightData.insight_id}</p>
        <p>생성 시간: {new Date().toLocaleString('ko-KR')}</p>
      </div>
    </div>
  );
}
