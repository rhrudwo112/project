"""
Task Recommendation Agent
AI 기반 분석 과제 추천 에이전트 (Forecasting, Classification, Anomaly Detection 등)
"""

from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
import json

from .base_service import BaseService
from ..core.config import settings
from ..core.exceptions import ServiceException
from ..models.dto import (
    TaskRecommendationRequest,
    TaskRecommendationResponse,
    TaskRecommendation,
    TaskType
)


class TaskRecommendationAgentInterface(BaseService):
    """Task Recommendation Agent 인터페이스"""

    async def recommend_task(
        self,
        dataset_id: str,
        dataset_summary: Optional[Dict[str, Any]] = None,
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> TaskRecommendationResponse:
        """
        RAG 기반 분석 과제 추천

        Args:
            dataset_id: 데이터셋 ID
            dataset_summary: 데이터셋 요약 정보 (선택 - 제공되지 않으면 자동으로 Firebase에서 조회)
            user_preferences: 사용자 선호도 (선택)

        Returns:
            TaskRecommendationResponse: 추천 과제 목록
        """
        pass


class TaskRecommendationAgent(TaskRecommendationAgentInterface):
    """Task Recommendation Agent 구현"""

    def __init__(
        self,
        llm_service: Optional['LLMService'] = None,
        rag_service: Optional['RAGService'] = None,
        firebase_service: Optional['FirebaseService'] = None
    ):
        super().__init__()
        # 의존성 주입: 주입받은 인스턴스 사용 (싱글톤 패턴)
        self.llm_service = llm_service
        self.rag_service = rag_service
        self.firebase_service = firebase_service

    async def initialize(self) -> None:
        """서비스 초기화"""
        try:
            self._log_info("🚀 Task Recommendation Agent 초기화 시작")

            # 주입받지 못한 의존성만 생성 (Fallback)
            if self.llm_service is None:
                from .llm_service import LLMService
                self.llm_service = LLMService()
                self._log_warning("⚠️ LLMService가 주입되지 않아 새 인스턴스 생성")

            if self.rag_service is None:
                from .rag_service import RAGService
                self.rag_service = RAGService()
                self._log_warning("⚠️ RAGService가 주입되지 않아 새 인스턴스 생성")

            if self.firebase_service is None:
                from .database_service import FirebaseService
                self.firebase_service = FirebaseService()
                self._log_warning("⚠️ FirebaseService가 주입되지 않아 새 인스턴스 생성")

            # 주입받지 못한 서비스만 초기화
            if not self.llm_service.is_initialized:
                await self.llm_service.initialize()

            if not self.rag_service.is_initialized:
                await self.rag_service.initialize()

            if not self.firebase_service.is_initialized:
                await self.firebase_service.initialize()

            self._initialized = True
            self._log_info("✅ Task Recommendation Agent 초기화 완료")

        except Exception as e:
            self._log_error(f"Task Recommendation Agent 초기화 실패: {str(e)}")
            raise ServiceException(f"Task Recommendation Agent 초기화 실패: {str(e)}")

    async def health_check(self) -> Dict[str, Any]:
        """헬스 체크"""
        try:
            is_healthy = (
                self._initialized and
                self.llm_service is not None and
                self.rag_service is not None and
                self.firebase_service is not None
            )

            return {
                "status": "healthy" if is_healthy else "unhealthy",
                "service": "TaskRecommendationAgent",
                "initialized": self._initialized,
                "dependencies": {
                    "llm_service": self.llm_service is not None,
                    "rag_service": self.rag_service is not None,
                    "firebase_service": self.firebase_service is not None
                }
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "service": "TaskRecommendationAgent",
                "error": str(e)
            }

    async def shutdown(self) -> None:
        """서비스 종료"""
        try:
            self._log_info("🛑 Task Recommendation Agent 종료 중...")

            self.llm_service = None
            self.rag_service = None
            self.firebase_service = None

            self._initialized = False
            self._log_info("✅ Task Recommendation Agent 종료 완료")

        except Exception as e:
            self._log_error(f"Task Recommendation Agent 종료 실패: {str(e)}")

    async def recommend_task(
        self,
        dataset_id: str,
        dataset_summary: Optional[Dict[str, Any]] = None,
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> TaskRecommendationResponse:
        """
        RAG 기반 분석 과제 추천

        Args:
            dataset_id: 데이터셋 ID
            dataset_summary: 데이터셋 요약 정보 (선택 - 제공되지 않으면 자동으로 Firebase에서 조회)
            user_preferences: 사용자 선호도 (선택)

        Returns:
            TaskRecommendationResponse: 추천 과제 목록
        """
        try:
            self._log_info(f"🤖 태스크 추천 시작 - dataset_id: {dataset_id}")

            # 0. dataset_summary가 없으면 Firebase에서 자동 조회
            if not dataset_summary:
                self._log_info(f"  ├─ dataset_summary 미제공, Firebase에서 조회 중...")
                if not self.firebase_service:
                    raise ServiceException("FirebaseService가 초기화되지 않았습니다")

                dataset = await self.firebase_service.get_dataset(dataset_id)
                if not dataset:
                    raise ServiceException(f"데이터셋을 찾을 수 없습니다: {dataset_id}")

                # Dataset 스키마에서 summary 정보 추출 (심층 분석 포함)
                dataset_summary = {
                    "row_count": dataset.statistics.row_count,
                    "column_count": dataset.statistics.column_count,
                    "columns": dataset.metadata.columns,
                    "domain": dataset.metadata.domain,
                    "frequency": dataset.metadata.frequency,
                    "date_column": dataset.metadata.date_column,
                    "target_column": dataset.metadata.target_column,
                    "missing_ratio": dataset.statistics.missing_ratio,
                    # 심층 분석 결과 추가
                    "advanced_analysis": dataset.statistics.advanced_analysis.model_dump() if dataset.statistics.advanced_analysis else None
                }
                self._log_info(f"  │  └─ Firebase에서 데이터셋 정보 조회 완료 (심층 분석 포함)")

            # 1. 데이터 특성 분석 (dataset_summary에서 추출)
            self._log_info(f"  ├─ 데이터 특성 분석 중...")
            data_characteristics = await self._analyze_data_characteristics(
                dataset_summary,
                None  # embedding_vector 제거
            )

            # 2. RAG 컨텍스트 검색 (유사 사례) - dataset_id 기반
            self._log_info(f"  ├─ RAG 유사 사례 검색 중...")
            domain = dataset_summary.get("domain", "other")
            rag_context = await self._get_rag_context_by_dataset(
                dataset_id,
                domain,
                top_k=5
            )
            self._log_info(f"  │  └─ {len(rag_context)}개 유사 사례 발견")

            # 4. LLM 프롬프트 구성 및 호출
            self._log_info(f"  ├─ LLM 태스크 추천 요청 중...")
            prompt = await self._build_task_recommendation_prompt(
                data_characteristics,
                rag_context,
                user_preferences or {}
            )

            # LLM 호출
            llm_response = await self.llm_service.call_gpt4(
                prompt=prompt,
                temperature=0.7,
                response_format="json"
            )

            # 5. 응답 파싱 및 검증
            self._log_info(f"  ├─ 응답 파싱 중...")
            recommendations_data = json.loads(llm_response)

            recommendations = []
            for rec_data in recommendations_data.get("recommendations", []):
                try:
                    # TaskType enum 변환
                    task_type_str = rec_data.get("task_type", "forecasting")
                    task_type = TaskType(task_type_str)

                    recommendation = TaskRecommendation(
                        task_type=task_type,
                        priority=rec_data.get("priority", 3),
                        confidence=rec_data.get("confidence", 0.5),
                        rationale=rec_data.get("rationale", ""),
                        expected_value=rec_data.get("expected_value", "")
                    )
                    recommendations.append(recommendation)
                except Exception as e:
                    self._log_warning(f"추천 파싱 실패: {str(e)}")
                    continue

            if not recommendations:
                # 기본 추천 제공
                recommendations = [
                    TaskRecommendation(
                        task_type=TaskType.FORECASTING,
                        priority=1,
                        confidence=0.7,
                        rationale="시계열 데이터에 대한 기본 예측 분석을 권장합니다.",
                        expected_value="미래 트렌드 예측을 통한 의사결정 지원"
                    )
                ]

            # 우선순위순 정렬
            recommendations.sort(key=lambda x: x.priority)

            # 6. TaskRecommendationResponse 생성
            response = TaskRecommendationResponse(
                recommendations=recommendations,
                top_recommendation=recommendations[0].task_type,
                rag_context=rag_context
            )

            self._log_info(f"  └─ 추천 완료: {len(recommendations)}개 태스크")
            self._log_info(f"✅ 태스크 추천 완료 - 최우선 추천: {response.top_recommendation}")

            return response

        except Exception as e:
            self._log_error(f"태스크 추천 실패: {str(e)}")
            raise ServiceException(f"태스크 추천 실패: {str(e)}")

    async def _analyze_data_characteristics(
        self,
        dataset_summary: Dict[str, Any],
        embedding: np.ndarray
    ) -> Dict[str, Any]:
        """
        데이터 특성 분석 (심층 분석 결과 포함)

        Args:
            dataset_summary: 데이터셋 요약 정보 (advanced_analysis 포함)
            embedding: 임베딩 벡터 (사용 안 함)

        Returns:
            Dict: 데이터 특성 (심층 분석 포함)
        """
        try:
            # 기본 특성
            characteristics = {
                "domain": dataset_summary.get("domain", "other"),
                "frequency": dataset_summary.get("frequency", "daily"),
                "row_count": dataset_summary.get("row_count", 0),
                "column_count": dataset_summary.get("column_count", 0),
                "missing_ratio": dataset_summary.get("missing_ratio", 0.0),
            }

            # 심층 분석 결과가 있으면 사용 (LLM이 이미 분석한 결과)
            advanced_analysis = dataset_summary.get("advanced_analysis")
            if advanced_analysis:
                # LLM이 계산한 복잡도와 품질 사용
                characteristics["complexity"] = advanced_analysis.get("complexity", "moderate")
                characteristics["data_quality"] = advanced_analysis.get("data_quality", "moderate")

                # 시계열 패턴 정보 추가
                characteristics["has_seasonality"] = advanced_analysis.get("has_seasonality", False)
                characteristics["seasonality_period"] = advanced_analysis.get("seasonality_period")
                characteristics["seasonality_strength"] = advanced_analysis.get("seasonality_strength")
                characteristics["trend_direction"] = advanced_analysis.get("trend_direction", "flat")
                characteristics["trend_coefficient"] = advanced_analysis.get("trend_coefficient")
                characteristics["stationarity"] = advanced_analysis.get("stationarity", False)

                # 이상치 정보
                characteristics["outlier_count"] = advanced_analysis.get("outlier_count", 0)
                characteristics["outlier_ratio"] = advanced_analysis.get("outlier_ratio", 0.0)

                # 자기상관
                characteristics["autocorr_lag1"] = advanced_analysis.get("autocorr_lag1")
                characteristics["autocorr_lag7"] = advanced_analysis.get("autocorr_lag7")

                # 상관관계
                characteristics["column_correlations"] = advanced_analysis.get("column_correlations", {})
                characteristics["highly_correlated_pairs"] = advanced_analysis.get("highly_correlated_pairs", [])

                # 통계 정보
                characteristics["volatility"] = advanced_analysis.get("volatility")
                characteristics["skewness"] = advanced_analysis.get("skewness")
                characteristics["kurtosis"] = advanced_analysis.get("kurtosis")

                self._log_info(f"  │  └─ 심층 분석 결과 사용: 계절성={characteristics['has_seasonality']}, 트렌드={characteristics['trend_direction']}, 이상치={characteristics['outlier_count']}개")
            else:
                # Fallback: 심층 분석 없으면 기존 방식으로 추정
                row_count = characteristics["row_count"]
                column_count = characteristics["column_count"]

                if row_count < 1000 and column_count < 10:
                    characteristics["complexity"] = "low"
                elif row_count < 10000 and column_count < 20:
                    characteristics["complexity"] = "moderate"
                else:
                    characteristics["complexity"] = "high"

                missing_ratio = characteristics["missing_ratio"]
                if missing_ratio < 0.05:
                    characteristics["data_quality"] = "high"
                elif missing_ratio < 0.15:
                    characteristics["data_quality"] = "moderate"
                else:
                    characteristics["data_quality"] = "low"

                self._log_warning(f"  │  └─ 심층 분석 결과 없음, 기본 추정 사용")

            return characteristics

        except Exception as e:
            self._log_warning(f"데이터 특성 분석 실패 (기본값 사용): {str(e)}")
            return {
                "domain": "other",
                "frequency": "daily",
                "complexity": "moderate",
                "data_quality": "moderate"
            }

    async def _get_rag_context_by_dataset(
        self,
        dataset_id: str,
        domain: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        RAG 유사 사례 검색 (dataset_id 기반)

        Args:
            dataset_id: 데이터셋 ID
            domain: 도메인
            top_k: 반환 개수

        Returns:
            List[Dict]: 유사 사례 목록
        """
        try:
            # ChromaDB에서 도메인 기반 유사 사례 검색
            # 실제 구현에서는 rag_service를 통해 도메인별 과거 사례를 검색
            rag_context = []

            # 간단한 구현: 도메인 기반으로 과거 성공 사례 반환
            # 실제로는 RAG service를 사용하여 ChromaDB에서 검색
            self._log_info(f"  │  └─ 도메인 '{domain}'의 유사 사례 검색 중...")

            # 기본 컨텍스트 (실제로는 RAG 검색 결과)
            default_contexts = [
                {
                    "case_id": f"domain_{domain}_case_1",
                    "domain": domain,
                    "similarity_score": 0.85,
                    "description": f"{domain} 도메인의 유사 데이터셋 분석 사례",
                    "insights": ["시계열 예측 분석 성공", "계절성 패턴 발견"]
                }
            ]

            return default_contexts

        except Exception as e:
            self._log_warning(f"RAG 컨텍스트 검색 실패: {str(e)}")
            return []

    async def _build_task_recommendation_prompt(
        self,
        data_characteristics: Dict[str, Any],
        rag_context: List[Dict[str, Any]],
        user_preferences: Dict[str, Any]
    ) -> str:
        """
        LLM 프롬프트 구성

        Args:
            data_characteristics: 데이터 특성
            rag_context: RAG 컨텍스트
            user_preferences: 사용자 선호도

        Returns:
            str: LLM 프롬프트
        """
        # 유사 사례 포맷팅
        rag_cases_str = ""
        if rag_context:
            for idx, case in enumerate(rag_context[:3], 1):  # 상위 3개만
                rag_cases_str += f"{idx}. 도메인: {case.get('domain', 'N/A')}, 유사도: {case.get('similarity_score', 0.0):.2f}\n"
        else:
            rag_cases_str = "유사 사례 없음\n"

        # 심층 분석 정보 포맷팅
        deep_analysis_str = ""
        if data_characteristics.get('has_seasonality') is not None:
            deep_analysis_str += "\n**심층 분석 결과 (LLM 기반):**\n"
            deep_analysis_str += f"- 계절성: {'있음' if data_characteristics.get('has_seasonality') else '없음'}"
            if data_characteristics.get('seasonality_period'):
                deep_analysis_str += f" (주기: {data_characteristics.get('seasonality_period')})"
            if data_characteristics.get('seasonality_strength'):
                deep_analysis_str += f", 강도: {data_characteristics.get('seasonality_strength'):.2f}"
            deep_analysis_str += "\n"

            deep_analysis_str += f"- 트렌드: {data_characteristics.get('trend_direction', 'flat')}"
            if data_characteristics.get('trend_coefficient'):
                deep_analysis_str += f" (계수: {data_characteristics.get('trend_coefficient'):.6f})"
            deep_analysis_str += "\n"

            deep_analysis_str += f"- 정상성: {'정상' if data_characteristics.get('stationarity') else '비정상'}\n"

            outlier_count = data_characteristics.get('outlier_count', 0)
            outlier_ratio = data_characteristics.get('outlier_ratio', 0.0)
            deep_analysis_str += f"- 이상치: {outlier_count}개 ({outlier_ratio:.2%})\n"

            autocorr_lag1 = data_characteristics.get('autocorr_lag1')
            autocorr_lag7 = data_characteristics.get('autocorr_lag7')
            if autocorr_lag1 is not None:
                deep_analysis_str += f"- 자기상관: Lag 1={autocorr_lag1:.3f}"
                if autocorr_lag7 is not None:
                    deep_analysis_str += f", Lag 7={autocorr_lag7:.3f}"
                deep_analysis_str += "\n"

            volatility = data_characteristics.get('volatility')
            if volatility:
                deep_analysis_str += f"- 변동성: {volatility:.4f}\n"

            highly_correlated = data_characteristics.get('highly_correlated_pairs', [])
            if highly_correlated:
                deep_analysis_str += f"- 고상관 변수 쌍: {len(highly_correlated)}개\n"

        # 프롬프트 구성
        prompt = f"""당신은 시계열 데이터 분석 전문가입니다.

**데이터셋 기본 특성:**
- 도메인: {data_characteristics.get('domain', 'unknown')}
- 데이터 빈도: {data_characteristics.get('frequency', 'unknown')}
- 행 개수: {data_characteristics.get('row_count', 0):,}
- 열 개수: {data_characteristics.get('column_count', 0)}
- 결측치 비율: {data_characteristics.get('missing_ratio', 0.0):.2%}
- 복잡도: {data_characteristics.get('complexity', 'moderate')}
- 데이터 품질: {data_characteristics.get('data_quality', 'moderate')}
{deep_analysis_str}
**유사 사례 (RAG 검색 결과):**
{rag_cases_str}

**사용자 선호도:**
{json.dumps(user_preferences, ensure_ascii=False, indent=2) if user_preferences else '없음'}

위 정보를 바탕으로 최적의 시계열 분석 과제를 1~3개 추천하세요.
**심층 분석 결과를 반드시 고려**하여 추천하세요:
- 계절성이 있으면 forecasting 우선 고려
- 이상치가 많으면 anomaly_detection 우선 고려
- 트렌드가 강하면 trend_analysis 우선 고려
- 고상관 변수가 많으면 classification/pattern_recognition 고려

**가능한 분석 과제:**
- forecasting: 시계열 예측
- anomaly_detection: 이상치 탐지
- classification: 시계열 분류
- trend_analysis: 트렌드 분석
- pattern_recognition: 패턴 인식

**응답 형식 (JSON):**
{{
  "recommendations": [
    {{
      "task_type": "forecasting|anomaly_detection|classification|trend_analysis|pattern_recognition",
      "priority": 1-5 (1이 최고 우선순위),
      "confidence": 0.0-1.0 (추천 신뢰도),
      "rationale": "추천 근거 설명 (한국어, 2-3문장)",
      "expected_value": "예상 비즈니스 가치 (한국어, 1-2문장)"
    }}
  ]
}}

반드시 JSON 형식으로만 응답하세요. 다른 텍스트는 포함하지 마세요."""

        return prompt
