"""
Insight Recommendation Agent
AI 기반 비즈니스 인사이트 추천 에이전트 (1-3개 인사이트 생성)
"""

from typing import Any, Dict, List, Optional
import json

from .base_service import BaseService
from ..core.config import settings
from ..core.exceptions import ServiceException
from ..models.dto import (
    InsightRecommendationRequest,
    InsightRecommendationResponse,
    InsightRecommendation,
    TaskType
)


# 도메인별 인사이트 템플릿
INSIGHT_TEMPLATES = {
    "finance": {
        "forecasting": ["수익 예측", "비용 절감 기회", "리스크 관리", "현금 흐름 예측"],
        "anomaly_detection": ["사기 탐지", "이상 거래 감지", "리스크 알림", "컴플라이언스 위반 탐지"],
        "classification": ["고객 세분화", "신용 등급 분류", "거래 유형 분류"],
        "trend_analysis": ["시장 트렌드 분석", "투자 기회 발견", "경쟁사 분석"],
        "pattern_recognition": ["거래 패턴 인식", "시장 주기 패턴", "고객 행동 패턴"]
    },
    "manufacturing": {
        "forecasting": ["수요 예측", "재고 최적화", "생산 계획", "설비 유지보수 예측"],
        "anomaly_detection": ["설비 고장 예측", "품질 이상 탐지", "공정 이상 감지"],
        "classification": ["제품 품질 분류", "공정 상태 분류", "설비 상태 분류"],
        "trend_analysis": ["생산성 트렌드", "품질 트렌드", "비용 트렌드"],
        "pattern_recognition": ["생산 패턴 인식", "설비 가동 패턴", "품질 변동 패턴"]
    },
    "retail": {
        "forecasting": ["판매 예측", "재고 수요 예측", "고객 구매 예측"],
        "anomaly_detection": ["재고 이상 탐지", "판매 급변 감지", "가격 이상 탐지"],
        "classification": ["고객 구매 패턴 분류", "상품 카테고리 분류"],
        "trend_analysis": ["판매 트렌드 분석", "고객 선호도 트렌드", "시즌별 트렌드"],
        "pattern_recognition": ["구매 패턴 인식", "방문 패턴 인식", "프로모션 효과 패턴"]
    },
    "healthcare": {
        "forecasting": ["환자 수요 예측", "자원 소요 예측", "질병 발생 예측"],
        "anomaly_detection": ["의료 이상 탐지", "약물 부작용 탐지", "환자 상태 급변 감지"],
        "classification": ["질병 분류", "환자 위험도 분류", "치료 반응 분류"],
        "trend_analysis": ["질병 트렌드 분석", "치료 효과 트렌드", "비용 트렌드"],
        "pattern_recognition": ["증상 패턴 인식", "치료 반응 패턴", "재발 패턴"]
    },
    "energy": {
        "forecasting": ["에너지 소비 예측", "발전량 예측", "수요 부하 예측"],
        "anomaly_detection": ["설비 이상 탐지", "에너지 낭비 탐지", "장애 예측"],
        "classification": ["소비 패턴 분류", "부하 유형 분류"],
        "trend_analysis": ["소비 트렌드 분석", "효율성 트렌드", "비용 트렌드"],
        "pattern_recognition": ["사용 패턴 인식", "피크 타임 패턴", "계절 패턴"]
    },
    "transportation": {
        "forecasting": ["교통량 예측", "배송 시간 예측", "수요 예측"],
        "anomaly_detection": ["교통 이상 탐지", "지연 감지", "사고 예측"],
        "classification": ["교통 상황 분류", "배송 우선순위 분류"],
        "trend_analysis": ["교통 트렌드 분석", "효율성 트렌드", "비용 트렌드"],
        "pattern_recognition": ["혼잡 패턴 인식", "배송 경로 패턴", "시간대별 패턴"]
    },
    "other": {
        "forecasting": ["미래 값 예측", "트렌드 예측", "수요 예측"],
        "anomaly_detection": ["이상 패턴 탐지", "급변 감지"],
        "classification": ["데이터 분류", "패턴 분류"],
        "trend_analysis": ["트렌드 분석", "변화 추세 분석"],
        "pattern_recognition": ["패턴 인식", "주기 패턴 인식"]
    }
}


class InsightRecommendationAgentInterface(BaseService):
    """Insight Recommendation Agent 인터페이스"""

    async def recommend_insights(
        self,
        dataset_id: str,
        task_type: TaskType,
        dataset_summary: Dict[str, Any]
    ) -> InsightRecommendationResponse:
        """
        RAG 기반 비즈니스 인사이트 추천 (1-3개)

        Args:
            dataset_id: 데이터셋 ID
            task_type: 선택된 분석 과제
            dataset_summary: 데이터셋 요약 정보

        Returns:
            InsightRecommendationResponse: 추천 인사이트 목록
        """
        pass


class InsightRecommendationAgent(InsightRecommendationAgentInterface):
    """Insight Recommendation Agent 구현"""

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
            self._log_info("🚀 Insight Recommendation Agent 초기화 시작")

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
            self._log_info("✅ Insight Recommendation Agent 초기화 완료")

        except Exception as e:
            self._log_error(f"Insight Recommendation Agent 초기화 실패: {str(e)}")
            raise ServiceException(f"Insight Recommendation Agent 초기화 실패: {str(e)}")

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
                "service": "InsightRecommendationAgent",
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
                "service": "InsightRecommendationAgent",
                "error": str(e)
            }

    async def shutdown(self) -> None:
        """서비스 종료"""
        try:
            self._log_info("🛑 Insight Recommendation Agent 종료 중...")

            self.llm_service = None
            self.rag_service = None
            self.firebase_service = None

            self._initialized = False
            self._log_info("✅ Insight Recommendation Agent 종료 완료")

        except Exception as e:
            self._log_error(f"Insight Recommendation Agent 종료 실패: {str(e)}")

    async def recommend_insights(
        self,
        dataset_id: str,
        task_type: TaskType,
        dataset_summary: Dict[str, Any]
    ) -> InsightRecommendationResponse:
        """
        RAG 기반 비즈니스 인사이트 추천 (1-3개)

        Args:
            dataset_id: 데이터셋 ID
            task_type: 선택된 분석 과제
            dataset_summary: 데이터셋 요약 정보

        Returns:
            InsightRecommendationResponse: 추천 인사이트 목록
        """
        try:
            self._log_info(f"💡 인사이트 추천 시작 - dataset_id: {dataset_id}, task_type: {task_type}")

            # 1. 도메인별 인사이트 템플릿 로드
            self._log_info(f"  ├─ 도메인별 인사이트 템플릿 로드 중...")
            domain = dataset_summary.get("domain", "other")
            templates = await self._get_domain_insight_templates(domain, task_type)

            # 2. RAG 컨텍스트 검색 (business_insights 컬렉션) - dataset_id + 데이터 특성 기반
            self._log_info(f"  ├─ RAG 비즈니스 인사이트 검색 중...")
            rag_context = await self._get_rag_business_insights_by_dataset(
                dataset_id,
                domain,
                task_type,
                dataset_summary  # advanced_analysis 포함
            )
            self._log_info(f"  │  └─ {len(rag_context)}개 유사 인사이트 발견")

            # 4. LLM 프롬프트 구성 및 호출
            self._log_info(f"  ├─ LLM 인사이트 추천 요청 중...")
            prompt = await self._build_insight_recommendation_prompt(
                task_type,
                domain,
                dataset_summary,
                templates,
                rag_context
            )

            # LLM 호출
            llm_response = await self.llm_service.call_gpt4(
                prompt=prompt,
                temperature=0.7,
                response_format="json"
            )

            # 5. 응답 파싱 및 검증
            self._log_info(f"  ├─ 응답 파싱 중...")
            insights_data = json.loads(llm_response)

            insights = []
            for insight_data in insights_data.get("insights", []):
                try:
                    insight = InsightRecommendation(
                        category=insight_data.get("category", "일반"),
                        description=insight_data.get("description", ""),
                        metrics=insight_data.get("metrics", []),
                        confidence=insight_data.get("confidence", 0.5)
                    )
                    insights.append(insight)
                except Exception as e:
                    self._log_warning(f"인사이트 파싱 실패: {str(e)}")
                    continue

            # 6. 인사이트 실현 가능성 검증
            self._log_info(f"  ├─ 인사이트 실현 가능성 검증 중...")
            insights = await self._validate_insights(insights, dataset_summary)

            # 추천 개수 제한 (1-3개)
            recommended_count = min(len(insights), 3)
            insights = insights[:recommended_count]

            if not insights:
                # 기본 인사이트 제공
                insights = [
                    InsightRecommendation(
                        category="기본 분석",
                        description=f"{task_type.value} 분석을 통한 데이터 패턴 파악",
                        metrics=["기본 통계", "트렌드"],
                        confidence=0.7
                    )
                ]
                recommended_count = 1

            # 7. InsightRecommendationResponse 생성
            response = InsightRecommendationResponse(
                insights=insights,
                recommended_count=recommended_count,
                rag_context=rag_context
            )

            self._log_info(f"  └─ 추천 완료: {recommended_count}개 인사이트")
            self._log_info(f"✅ 인사이트 추천 완료")

            return response

        except Exception as e:
            self._log_error(f"인사이트 추천 실패: {str(e)}")
            raise ServiceException(f"인사이트 추천 실패: {str(e)}")

    async def _get_domain_insight_templates(
        self,
        domain: str,
        task_type: TaskType
    ) -> List[str]:
        """
        도메인별 인사이트 템플릿 조회

        Args:
            domain: 도메인
            task_type: 분석 과제 타입

        Returns:
            List[str]: 인사이트 템플릿 목록
        """
        try:
            domain_templates = INSIGHT_TEMPLATES.get(domain, INSIGHT_TEMPLATES["other"])
            task_templates = domain_templates.get(task_type.value, [])

            return task_templates if task_templates else ["일반 분석 인사이트"]

        except Exception as e:
            self._log_warning(f"템플릿 조회 실패: {str(e)}")
            return ["일반 분석 인사이트"]

    async def _get_rag_business_insights_by_dataset(
        self,
        dataset_id: str,
        domain: str,
        task_type: TaskType,
        dataset_summary: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        RAG 비즈니스 인사이트 검색 (dataset_id + 데이터 특성 기반)

        Args:
            dataset_id: 데이터셋 ID
            domain: 도메인
            task_type: 분석 과제 타입
            dataset_summary: 데이터셋 요약 정보 (advanced_analysis 포함)

        Returns:
            List[Dict]: 유사 인사이트 목록
        """
        try:
            # ChromaDB business_insights 컬렉션 검색
            self._log_info(f"  │  └─ 도메인 '{domain}', 태스크 '{task_type.value}'의 유사 인사이트 검색 중...")

            # 검색 쿼리 텍스트 생성 (데이터 특성 포함)
            advanced_analysis = dataset_summary.get("advanced_analysis", {})
            query_text = f"""
도메인: {domain}
분석 과제: {task_type.value}
데이터 빈도: {dataset_summary.get('frequency', 'unknown')}
계절성: {advanced_analysis.get('has_seasonality', False)}
트렌드: {advanced_analysis.get('trend_direction', 'flat')}
이상치: {advanced_analysis.get('outlier_count', 0)}개
            """.strip()

            # Embedding Service로 쿼리 임베딩 생성
            if self.llm_service and hasattr(self.llm_service, 'embedding_service'):
                try:
                    from ..services.embedding_service import EmbeddingService
                    embedding_service: EmbeddingService = self.llm_service.embedding_service

                    if embedding_service:
                        query_embedding = await embedding_service.create_text_embedding(query_text)

                        # RAG Service로 유사 인사이트 검색
                        rag_insights = await self.rag_service.search_business_insights(
                            query_embedding=query_embedding,
                            domain=domain,
                            task_type=task_type.value,
                            top_k=5
                        )

                        if rag_insights:
                            self._log_info(f"  │     └─ ChromaDB에서 {len(rag_insights)}개 유사 인사이트 발견")
                            return rag_insights
                except Exception as e:
                    self._log_warning(f"RAG 검색 실패, 기본 컨텍스트 사용: {str(e)}")

            # RAG 검색 실패 시 기본 컨텍스트 반환
            default_contexts = [
                {
                    "insight_id": f"{domain}_{task_type.value}_default",
                    "domain": domain,
                    "similarity_score": 0.5,
                    "metadata": {
                        "domain": domain,
                        "task_type": task_type.value
                    },
                    "content": f"{domain} 도메인의 {task_type.value} 분석을 통한 비즈니스 가치 창출"
                }
            ]

            return default_contexts

        except Exception as e:
            self._log_warning(f"RAG 인사이트 검색 실패: {str(e)}")
            return []

    async def _validate_insights(
        self,
        insights: List[InsightRecommendation],
        dataset_summary: Dict[str, Any]
    ) -> List[InsightRecommendation]:
        """
        인사이트 실현 가능성 검증

        Args:
            insights: 인사이트 목록
            dataset_summary: 데이터셋 요약 정보

        Returns:
            List[InsightRecommendation]: 검증된 인사이트 목록
        """
        try:
            validated_insights = []

            for insight in insights:
                # 간단한 검증: confidence 기반 필터링
                if insight.confidence >= 0.3:  # 최소 신뢰도 30%
                    validated_insights.append(insight)

            # confidence 내림차순 정렬
            validated_insights.sort(key=lambda x: x.confidence, reverse=True)

            return validated_insights

        except Exception as e:
            self._log_warning(f"인사이트 검증 실패: {str(e)}")
            return insights

    async def _build_insight_recommendation_prompt(
        self,
        task_type: TaskType,
        domain: str,
        dataset_summary: Dict[str, Any],
        templates: List[str],
        rag_context: List[Dict[str, Any]]
    ) -> str:
        """
        LLM 프롬프트 구성

        Args:
            task_type: 분석 과제 타입
            domain: 도메인
            dataset_summary: 데이터셋 요약 정보
            templates: 인사이트 템플릿
            rag_context: RAG 컨텍스트

        Returns:
            str: LLM 프롬프트
        """
        # 템플릿 포맷팅
        templates_str = "\n".join([f"- {t}" for t in templates])

        # RAG 컨텍스트 포맷팅
        rag_str = ""
        if rag_context:
            for idx, case in enumerate(rag_context[:3], 1):
                metadata = case.get('metadata', {})
                content = case.get('content', 'N/A')
                rag_str += f"{idx}. 도메인: {metadata.get('domain', 'N/A')}, 유사도: {case.get('similarity_score', 0.0):.2f}\n"
                rag_str += f"   인사이트: {content}\n"
        else:
            rag_str = "유사 사례 없음\n"

        # advanced_analysis 추출 및 포맷팅
        advanced_analysis = dataset_summary.get("advanced_analysis", {})
        deep_analysis_str = ""
        if advanced_analysis:
            deep_analysis_str = f"""
**심층 분석 결과 (통계적 근거):**
- 복잡도: {advanced_analysis.get('complexity', 'moderate')}
- 데이터 품질: {advanced_analysis.get('data_quality', 'moderate')}
- 계절성: {'있음' if advanced_analysis.get('has_seasonality', False) else '없음'}
  * 주기: {advanced_analysis.get('seasonality_period', 'N/A')}
  * 강도: {advanced_analysis.get('seasonality_strength', 'N/A')}
- 트렌드: {advanced_analysis.get('trend_direction', 'flat')} (계수: {advanced_analysis.get('trend_coefficient', 'N/A')})
- 정상성: {'정상' if advanced_analysis.get('stationarity', False) else '비정상'}
- 이상치: {advanced_analysis.get('outlier_count', 0)}개 ({advanced_analysis.get('outlier_ratio', 0.0):.2%})
- 자기상관 (lag1): {advanced_analysis.get('autocorr_lag1', 'N/A')}
- 자기상관 (lag7): {advanced_analysis.get('autocorr_lag7', 'N/A')}
- 변동성: {advanced_analysis.get('volatility', 'N/A')}
- 왜도: {advanced_analysis.get('skewness', 'N/A')}
- 첨도: {advanced_analysis.get('kurtosis', 'N/A')}
- 고상관 변수: {len(advanced_analysis.get('highly_correlated_pairs', []))}쌍
"""

        # 프롬프트 구성
        prompt = f"""당신은 시계열 데이터 분석 비즈니스 인사이트 전문가입니다.

**선택된 분석 과제:** {task_type.value}
**도메인:** {domain}

**데이터셋 기본 정보:**
- 행 개수: {dataset_summary.get('row_count', 0):,}
- 열 개수: {dataset_summary.get('column_count', 0)}
- 데이터 빈도: {dataset_summary.get('frequency', 'unknown')}
- 결측치 비율: {dataset_summary.get('missing_ratio', 0.0):.2%}
{deep_analysis_str}
**도메인별 인사이트 템플릿 (참고용):**
{templates_str}

**유사 성공 사례 (이전 사용자 선택):**
{rag_str}

위 정보를 바탕으로 **심층 분석 결과를 반드시 활용하여** 구체적이고 실현 가능한 비즈니스 인사이트를 1-3개 추천하세요.

**추천 가이드라인:**
- 계절성이 있으면 → 계절 패턴 기반 인사이트 우선 고려
- 이상치가 많으면 → 품질 개선, 이상 탐지 관련 인사이트
- 트렌드가 강하면 → 장기 추세 예측, 변화 대응 인사이트
- 고상관 변수가 있으면 → 변수 간 관계 활용 인사이트
- 구체적인 수치를 포함하여 설명 (예: "1052개 이상치 발견, 품질 관리 강화로 불량률 15% 감소 가능")

**응답 형식 (JSON):**
{{
  "insights": [
    {{
      "category": "카테고리명 (예: 계절 수요 예측, 품질 이상 조기 감지 등)",
      "description": "인사이트 상세 설명 (한국어, 2-3문장, 구체적 수치 포함)",
      "metrics": ["관련 지표1", "관련 지표2", ...],
      "confidence": 0.0-1.0 (심층 분석 근거 기반 신뢰도)
    }}
  ]
}}

반드시 JSON 형식으로만 응답하세요. 다른 텍스트는 포함하지 마세요."""

        return prompt

    async def save_selected_insights(
        self,
        dataset_id: str,
        task_type: TaskType,
        selected_insights: List[InsightRecommendation],
        dataset_summary: Dict[str, Any],
        user_id: str
    ) -> List[str]:
        """
        선택된 인사이트를 ChromaDB에 저장

        Args:
            dataset_id: 데이터셋 ID
            task_type: 선택된 분석 과제
            selected_insights: 선택된 인사이트 목록 (1-3개)
            dataset_summary: 데이터셋 요약 정보 (advanced_analysis 포함)
            user_id: 사용자 ID

        Returns:
            List[str]: 저장된 인사이트 ID 목록
        """
        try:
            import uuid
            from datetime import datetime

            self._log_info(f"💾 선택된 인사이트 ChromaDB 저장 시작 - dataset_id: {dataset_id}, count: {len(selected_insights)}")

            saved_ids = []
            advanced_analysis = dataset_summary.get("advanced_analysis", {})
            domain = dataset_summary.get("domain", "other")

            for idx, insight in enumerate(selected_insights, 1):
                try:
                    # 고유 ID 생성
                    insight_id = f"{dataset_id}_insight_{idx}_{uuid.uuid4().hex[:8]}"

                    # 메타데이터 구성 (ChromaDB는 단순 타입만 지원)
                    metadata = {
                        "insight_id": insight_id,
                        "dataset_id": dataset_id,
                        "user_id": user_id,
                        "domain": domain,
                        "task_type": task_type.value,
                        "category": insight.category,
                        "confidence": insight.confidence,
                        "created_at": datetime.utcnow().isoformat(),
                        # 데이터셋 특성
                        "row_count": dataset_summary.get("row_count", 0),
                        "column_count": dataset_summary.get("column_count", 0),
                        "frequency": dataset_summary.get("frequency", "unknown"),
                        "missing_ratio": dataset_summary.get("missing_ratio", 0.0),
                        # 심층 분석 주요 필드 (단순 타입만)
                        "has_seasonality": advanced_analysis.get("has_seasonality", False),
                        "seasonality_period": str(advanced_analysis.get("seasonality_period", "N/A")),
                        "trend_direction": advanced_analysis.get("trend_direction", "flat"),
                        "outlier_count": advanced_analysis.get("outlier_count", 0),
                        "outlier_ratio": advanced_analysis.get("outlier_ratio", 0.0),
                        "complexity": advanced_analysis.get("complexity", "moderate"),
                        "data_quality": advanced_analysis.get("data_quality", "moderate"),
                    }

                    # 인사이트 설명 텍스트 (embedding 대상)
                    insight_text = insight.description

                    # Embedding Service로 임베딩 생성
                    if self.llm_service and hasattr(self.llm_service, 'embedding_service'):
                        embedding_service = self.llm_service.embedding_service
                        if embedding_service:
                            embedding = await embedding_service.create_text_embedding(insight_text)

                            # RAG Service로 ChromaDB에 저장
                            saved_id = await self.rag_service.index_business_insight(
                                insight_id=insight_id,
                                insight_description=insight_text,
                                embedding=embedding,
                                metadata=metadata
                            )

                            saved_ids.append(saved_id)
                            self._log_info(f"  ├─ 인사이트 {idx} 저장 완료: {saved_id}")
                        else:
                            self._log_warning(f"  ├─ EmbeddingService 없음, 인사이트 {idx} 저장 건너뜀")
                    else:
                        self._log_warning(f"  ├─ LLMService 없음, 인사이트 {idx} 저장 건너뜀")

                except Exception as e:
                    self._log_error(f"  ├─ 인사이트 {idx} 저장 실패: {str(e)}")
                    continue

            self._log_info(f"✅ ChromaDB 저장 완료: {len(saved_ids)}/{len(selected_insights)}개 성공")
            return saved_ids

        except Exception as e:
            self._log_error(f"인사이트 저장 실패: {str(e)}")
            return []

    async def validate_custom_insight(
        self,
        user_input: str,
        dataset_id: str,
        task_type: TaskType,
        dataset_summary: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        사용자 직접 입력 인사이트 검증 및 구체화

        Args:
            user_input: 사용자가 입력한 인사이트 텍스트
            dataset_id: 데이터셋 ID
            task_type: 선택된 분석 과제
            dataset_summary: 데이터셋 요약 정보

        Returns:
            Dict: 검증 결과
                - validated_insight: InsightRecommendation
                - validation_notes: str
                - is_valid: bool
                - suggested_improvements: List[str]
        """
        try:
            self._log_info(f"🔍 사용자 입력 인사이트 검증 시작 - user_input: '{user_input[:50]}...'")

            domain = dataset_summary.get("domain", "other")
            advanced_analysis = dataset_summary.get("advanced_analysis", {})

            # LLM 프롬프트 구성
            prompt = f"""당신은 시계열 데이터 분석 전문가입니다.

사용자가 다음과 같은 인사이트를 입력했습니다:
"{user_input}"

**데이터셋 정보:**
- 도메인: {domain}
- 분석 과제: {task_type.value}
- 행 개수: {dataset_summary.get('row_count', 0):,}
- 데이터 빈도: {dataset_summary.get('frequency', 'unknown')}
- 계절성: {advanced_analysis.get('has_seasonality', False)}
- 트렌드: {advanced_analysis.get('trend_direction', 'flat')}
- 이상치: {advanced_analysis.get('outlier_count', 0)}개

위 데이터셋 특성을 고려하여 사용자 입력을 **검증하고 구체화**하세요.

**검증 항목:**
1. 입력이 데이터셋과 관련이 있는가?
2. 선택된 분석 과제({task_type.value})와 연관성이 있는가?
3. 실현 가능한 인사이트인가?
4. 구체성이 충분한가? (개선 필요시 제안)

**응답 형식 (JSON):**
{{
  "is_valid": true/false,
  "validated_insight": {{
    "category": "구체화된 카테고리명",
    "description": "구체화된 인사이트 설명 (2-3문장, 데이터 특성 반영)",
    "metrics": ["관련 지표1", "관련 지표2"],
    "confidence": 0.0-1.0
  }},
  "validation_notes": "검증 결과 설명",
  "suggested_improvements": ["개선 제안1", "개선 제안2"] (없으면 빈 배열)
}}

반드시 JSON 형식으로만 응답하세요."""

            # LLM 호출
            llm_response = await self.llm_service.call_gpt4(
                prompt=prompt,
                temperature=0.3,
                response_format="json"
            )

            # 응답 파싱
            validation_result = json.loads(llm_response)

            self._log_info(f"✅ 검증 완료 - is_valid: {validation_result.get('is_valid', False)}")

            return validation_result

        except Exception as e:
            self._log_error(f"인사이트 검증 실패: {str(e)}")
            raise ServiceException(f"인사이트 검증 실패: {str(e)}")
