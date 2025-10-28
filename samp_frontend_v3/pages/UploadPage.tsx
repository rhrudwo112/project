// pages/UploadPage.tsx
// Step 1: CSV 파일을 업로드하고 기본 통계 확인

import { useState } from 'react';
import { Upload, FileText, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';
import type { UploadResponse } from '../services/api';

interface UploadPageProps {
  onNext: (datasetId: string) => void; // 다음 단계로 이동
}

/**
 * UploadPage 컴포넌트
 * CSV 파일 업로드 및 기본 통계 표시
 */
export function UploadPage({ onNext }: UploadPageProps) {
  // ===== State 관리 =====
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadData, setUploadData] = useState<UploadResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  /**
   * 파일 선택 핸들러
   */
  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = event.target.files?.[0];
    
    if (!selectedFile) return;

    // CSV 파일인지 확인
    if (!selectedFile.name.endsWith('.csv')) {
      setError('CSV 파일만 업로드 가능합니다.');
      return;
    }

    // 파일 크기 확인 (100MB)
    const maxSize = 100 * 1024 * 1024; // 100MB
    if (selectedFile.size > maxSize) {
      setError('파일 크기는 100MB를 초과할 수 없습니다.');
      return;
    }

    setFile(selectedFile);
    setError(null);
  };

  /**
   * 파일 업로드 실행
   */
  const handleUpload = async () => {
    if (!file) return;

    setIsUploading(true);
    setError(null);
    setUploadProgress(0);

    // 진행률 시뮬레이션 (실제 업로드 진행률은 백엔드에서 지원 필요)
    const progressInterval = setInterval(() => {
      setUploadProgress((prev) => {
        if (prev >= 90) return prev;
        return prev + 10;
      });
    }, 200);

    try {
      // 백엔드 API 호출
      const response = await api.uploadDataset(file, file.name.replace(/\.csv$/i, ''));

      setUploadProgress(100);
      setUploadData(response);
      
      console.log('✅ 업로드 성공:', response);
      console.log('📊 데이터 구조 확인:', {
        dataset_id: response?.dataset_id,
        name: response?.name,
        row_count: response?.row_count,
        column_count: response?.column_count,
        columns_length: response?.columns?.length,
        has_basic_stats: !!response?.basic_stats,
        has_preview: !!response?.preview
      });
    } catch (err) {
      console.error('업로드 실패:', err);
      setError(
        err instanceof Error ? err.message : '파일 업로드에 실패했습니다.'
      );
    } finally {
      clearInterval(progressInterval);
      setIsUploading(false);
    }
  };

  /**
   * 드래그 앤 드롭 핸들러
   */
  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    const droppedFile = e.dataTransfer.files[0];
    
    if (droppedFile && droppedFile.name.endsWith('.csv')) {
      setFile(droppedFile);
      setError(null);
    } else {
      setError('CSV 파일만 업로드 가능합니다.');
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-8">
      {/* 헤더 */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">데이터 업로드</h1>
        <p className="text-gray-400">
          CSV 파일을 업로드하면 AI가 자동으로 데이터를 분석합니다
        </p>
      </div>

      {/* 파일 선택 영역 */}
      {!uploadData && (
        <div className="card mb-6">
          <div
            className={`
              border-2 border-dashed rounded-lg p-12 text-center
              transition-colors duration-200
              ${
                file
                  ? 'border-purple-600 bg-purple-900/10'
                  : 'border-gray-700 hover:border-gray-600'
              }
            `}
            onDragOver={handleDragOver}
            onDrop={handleDrop}
          >
            <input
              type="file"
              id="file-upload"
              className="hidden"
              accept=".csv"
              onChange={handleFileSelect}
              disabled={isUploading}
            />
            
            <label htmlFor="file-upload" className="cursor-pointer">
              <Upload className="w-12 h-12 mx-auto mb-4 text-gray-500" />
              
              {file ? (
                <div className="space-y-2">
                  <div className="flex items-center justify-center gap-2">
                    <FileText className="w-5 h-5 text-purple-500" />
                    <span className="text-white font-medium">{file.name}</span>
                  </div>
                  <p className="text-sm text-gray-400">
                    {(file.size / 1024 / 1024).toFixed(2)} MB
                  </p>
                </div>
              ) : (
                <>
                  <p className="text-lg text-gray-300 mb-2">
                    파일을 드래그하거나 클릭해서 선택하세요
                  </p>
                  <p className="text-sm text-gray-500">
                    CSV 파일만 지원 (최대 100MB)
                  </p>
                </>
              )}
            </label>
          </div>

          {/* 에러 메시지 */}
          {error && (
            <div className="mt-4 p-4 bg-red-900/20 border border-red-800 rounded-lg">
              <p className="text-red-300 text-sm">{error}</p>
            </div>
          )}

          {/* 업로드 버튼 */}
          {file && !isUploading && (
            <button
              className="btn-primary w-full mt-4"
              onClick={handleUpload}
            >
              업로드 시작
            </button>
          )}

          {/* 업로드 진행률 */}
          {isUploading && (
            <div className="mt-4 space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-gray-400">업로드 중...</span>
                <span className="text-white">{uploadProgress}%</span>
              </div>
              <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-purple-600 to-blue-600 transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}
        </div>
      )}

      {/* 업로드 완료 후 통계 표시 */}
      {uploadData && uploadData.dataset_id && (
        <div className="space-y-6">
          {/* 성공 메시지 */}
          <div className="card border-green-800 bg-green-900/10">
            <div className="flex items-center gap-3">
              <CheckCircle2 className="w-6 h-6 text-green-500" />
              <div>
                <h3 className="text-lg font-semibold text-white">
                  업로드 완료!
                </h3>
                <p className="text-sm text-gray-400">
                  데이터 분석이 완료되었습니다
                </p>
              </div>
            </div>
          </div>

          {/* 통계 카드 */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="card text-center">
              <div className="text-3xl font-bold text-purple-500 mb-2">
                {uploadData && typeof uploadData.row_count === 'number' 
                  ? uploadData.row_count.toLocaleString() 
                  : '0'}
              </div>
              <div className="text-sm text-gray-400">행</div>
            </div>

            <div className="card text-center">
              <div className="text-3xl font-bold text-blue-500 mb-2">
                {uploadData && typeof uploadData.column_count === 'number' 
                  ? uploadData.column_count 
                  : '0'}
              </div>
              <div className="text-sm text-gray-400">컬럼</div>
            </div>

            <div className="card text-center">
              <div className="text-3xl font-bold text-orange-500 mb-2">
                {uploadData && uploadData.basic_stats 
                  ? Object.keys(uploadData.basic_stats).length 
                  : 0}
              </div>
              <div className="text-sm text-gray-400">통계 정보</div>
            </div>

            <div className="card text-center">
              <div className="text-3xl font-bold text-green-500 mb-2">
                {uploadData && Array.isArray(uploadData.columns) 
                  ? uploadData.columns.length 
                  : 0}
              </div>
              <div className="text-sm text-gray-400">컬럼 수</div>
            </div>
          </div>

          {/* 데이터 미리보기 */}
          {uploadData && Array.isArray(uploadData.preview) && uploadData.preview.length > 0 && (
            <div className="card">
              <h3 className="text-lg font-semibold mb-4">데이터 미리보기</h3>
              <div className="overflow-x-auto custom-scrollbar">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-gray-800">
                      {uploadData && Array.isArray(uploadData.columns) 
                        ? uploadData.columns.map((col: string) => (
                            <th
                              key={col}
                              className="px-4 py-2 text-left text-gray-400 font-medium"
                            >
                              {col}
                            </th>
                          ))
                        : null}
                    </tr>
                  </thead>
                  <tbody>
                    {uploadData && Array.isArray(uploadData.preview) 
                      ? uploadData.preview.slice(0, 5).map((row: any, idx: number) => (
                      <tr key={idx} className="border-b border-gray-800/50">
                        {(Array.isArray(row) ? row : Object.values(row)).map((value: any, colIdx: number) => (
                          <td key={colIdx} className="px-4 py-2 text-gray-300">
                            {String(value)}
                          </td>
                        ))}
                      </tr>
                    ))
                    : null}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* 다음 단계 버튼 */}
          <button
            className="btn-primary w-full"
            onClick={() => onNext(uploadData.dataset_id)}
          >
            다음 단계: 분석 방법 선택 →
          </button>
        </div>
      )}
    </div>
  );
}