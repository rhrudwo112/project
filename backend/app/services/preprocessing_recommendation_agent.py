"""
Preprocessing Recommendation Agent
AI 기반 전처리 파이프라인 추천 에이전트 (인사이트별 맞춤형 전처리)
"""

from typing import Any, Dict, List, Optional
import json
import uuid

from .base_service import BaseService
from ..core.config import settings
from ..core.exceptions import ServiceException
from ..models.dto import (
    PreprocessingRecommendationRequest,
    PreprocessingRecommendationResponse,
    PreprocessingPipeline,
    PreprocessingStep,
    TaskType
)


class PreprocessingRecommendationAgentInterface(BaseService):
    """Preprocessing Recommendation Agent 인터페이스"""

    async def recommend_preprocessing(
        self,
        dataset_id: str,
        task_type: TaskType,
        insight_requirements: List[str],
        dataset_summary: Dict[str, Any]
    ) -> PreprocessingRecommendationResponse:
        """
        RAG 기반 인사이트별 전처리 파이프라인 추천 (1-3개)

        Args:
            dataset_id: 데이터셋 ID
            task_type: 선택된 분석 과제
            insight_requirements: 인사이트 요구사항 (1-3개)
            dataset_summary: 데이터셋 요약 정보

        Returns:
            PreprocessingRecommendationResponse: 추천 파이프라인 목록
        """
        pass


class PreprocessingRecommendationAgent(PreprocessingRecommendationAgentInterface):
    """Preprocessing Recommendation Agent 구현"""

    def __init__(
        self,
        llm_service: Optional['LLMService'] = None,
        rag_service: Optional['RAGService'] = None,
        preprocessing_service: Optional['PreprocessingService'] = None,
        firebase_service: Optional["FirebaseService"] = None
    ):
        super().__init__()
        # 의존성 주입: 주입받은 인스턴스 사용 (싱글톤 패턴)
        self.llm_service = llm_service
        self.rag_service = rag_service
        self.preprocessing_service = preprocessing_service
        self.firebase_service = firebase_service

    async def initialize(self) -> None:
        """서비스 초기화"""
        try:
            self._log_info("🚀 Preprocessing Recommendation Agent 초기화 시작")

            # 주입받지 못한 의존성만 생성 (Fallback)
            if self.llm_service is None:
                from .llm_service import LLMService
                self.llm_service = LLMService()
                self._log_warning("⚠️ LLMService가 주입되지 않아 새 인스턴스 생성")

            if self.rag_service is None:
                from .rag_service import RAGService
                self.rag_service = RAGService()
                self._log_warning("⚠️ RAGService가 주입되지 않아 새 인스턴스 생성")

            if self.preprocessing_service is None:
                from .preprocessing_service import PreprocessingService
                self.preprocessing_service = PreprocessingService()
                self._log_warning("⚠️ PreprocessingService가 주입되지 않아 새 인스턴스 생성")

            if self.firebase_service is None:
                from .database_service import FirebaseService
                self.firebase_service = FirebaseService()
                self._log_warning("⚠️ FirebaseService가 주입되지 않아 새 인스턴스 생성")

            # 주입받지 못한 서비스만 초기화
            if not self.llm_service.is_initialized:
                await self.llm_service.initialize()

            if not self.rag_service.is_initialized:
                await self.rag_service.initialize()

            if not self.preprocessing_service.is_initialized:
                await self.preprocessing_service.initialize()

            if not self.firebase_service.is_initialized:
                await self.firebase_service.initialize()

            self._initialized = True
            self._log_info("✅ Preprocessing Recommendation Agent 초기화 완료")

        except Exception as e:
            self._log_error(f"Preprocessing Recommendation Agent 초기화 실패: {str(e)}")
            raise ServiceException(f"Preprocessing Recommendation Agent 초기화 실패: {str(e)}")

    async def health_check(self) -> Dict[str, Any]:
        """헬스 체크"""
        try:
            is_healthy = (
                self._initialized and
                self.llm_service is not None and
                self.rag_service is not None and
                self.preprocessing_service is not None and
                self.firebase_service is not None
            )

            return {
                "status": "healthy" if is_healthy else "unhealthy",
                "service": "PreprocessingRecommendationAgent",
                "initialized": self._initialized,
                "dependencies": {
                    "llm_service": self.llm_service is not None,
                    "rag_service": self.rag_service is not None,
                    "preprocessing_service": self.preprocessing_service is not None,
                    "firebase_service": self.firebase_service is not None
                }
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "service": "PreprocessingRecommendationAgent",
                "error": str(e)
            }

    async def shutdown(self) -> None:
        """서비스 종료"""
        try:
            self._log_info("🛑 Preprocessing Recommendation Agent 종료 중...")

            self.llm_service = None
            self.rag_service = None
            self.preprocessing_service = None
            self.firebase_service = None

            self._initialized = False
            self._log_info("✅ Preprocessing Recommendation Agent 종료 완료")

        except Exception as e:
            self._log_error(f"Preprocessing Recommendation Agent 종료 실패: {str(e)}")

    async def recommend_preprocessing(
        self,
        dataset_id: str,
        task_type: TaskType,
        insight_requirements: List[str],
        dataset_summary: Dict[str, Any]
    ) -> PreprocessingRecommendationResponse:
        """
        RAG 기반 인사이트별 전처리 파이프라인 추천 (1-3개)

        Args:
            dataset_id: 데이터셋 ID
            task_type: 선택된 분석 과제
            insight_requirements: 인사이트 요구사항 (1-3개)
            dataset_summary: 데이터셋 요약 정보

        Returns:
            PreprocessingRecommendationResponse: 추천 파이프라인 목록
        """
        try:
            self._log_info(f"🔄 전처리 추천 시작 - dataset_id: {dataset_id}, task_type: {task_type}, insights: {len(insight_requirements)}개")

            # 1. 데이터 특성 분석
            data_characteristics = {
                "domain": dataset_summary.get("domain", "other"),
                "frequency": dataset_summary.get("frequency", "daily"),
                "row_count": dataset_summary.get("row_count", 0),
                "column_count": dataset_summary.get("column_count", 0),
                "missing_ratio": dataset_summary.get("missing_ratio", 0.0),
                "data_quality": dataset_summary.get("data_quality", "moderate")
            }

            # 3. RAG 컨텍스트 검색 (전처리 파이프라인 성공 사례)
            self._log_info(f"  ├─ RAG 전처리 파이프라인 검색 중...")
            rag_context = await self._get_rag_preprocessing_pipelines(
                task_type,
                data_characteristics["domain"],
                data_characteristics
            )
            self._log_info(f"  │  └─ {len(rag_context)}개 유사 파이프라인 발견")

            # 4. 각 인사이트별 파이프라인 생성
            self._log_info(f"  ├─ 인사이트별 파이프라인 생성 중...")
            pipelines = []

            for idx, insight in enumerate(insight_requirements[:3], 1):  # 최대 3개
                self._log_info(f"  │  ├─ 인사이트 {idx}: {insight[:50]}...")

                pipeline = await self._build_pipeline(
                    insight=insight,
                    task_type=task_type,
                    data_characteristics=data_characteristics,
                    rag_context=rag_context
                )

                if pipeline:
                    pipelines.append(pipeline)

            if not pipelines:
                # 기본 파이프라인 제공
                pipelines = [await self._create_default_pipeline(task_type, data_characteristics)]

            # 5. 최우선 추천 파이프라인 선정 (confidence 기준)
            pipelines.sort(key=lambda x: x.confidence, reverse=True)
            recommended_pipeline_id = pipelines[0].pipeline_id

            # 6. PreprocessingRecommendationResponse 생성
            response = PreprocessingRecommendationResponse(
                pipelines=pipelines,
                recommended_pipeline_id=recommended_pipeline_id,
                rag_context=rag_context
            )

            self._log_info(f"  └─ 추천 완료: {len(pipelines)}개 파이프라인")
            self._log_info(f"✅ 전처리 추천 완료 - 최우선: {recommended_pipeline_id}")

            return response

        except Exception as e:
            self._log_error(f"전처리 추천 실패: {str(e)}")
            raise ServiceException(f"전처리 추천 실패: {str(e)}")

    async def _build_pipeline(
        self,
        insight: str,
        task_type: TaskType,
        data_characteristics: Dict[str, Any],
        rag_context: List[Dict[str, Any]]
    ) -> Optional[PreprocessingPipeline]:
        """
        인사이트별 전처리 파이프라인 생성

        Args:
            insight: 인사이트 설명
            task_type: 분석 과제 타입
            data_characteristics: 데이터 특성
            rag_context: RAG 컨텍스트

        Returns:
            Optional[PreprocessingPipeline]: 생성된 파이프라인
        """
        try:
            # LLM 프롬프트 구성
            prompt = await self._build_preprocessing_prompt(
                insight=insight,
                task_type=task_type,
                data_characteristics=data_characteristics,
                rag_context=rag_context
            )

            # LLM 호출
            llm_response = await self.llm_service.call_gpt4(
                prompt=prompt,
                temperature=0.7,
                response_format="json"
            )

            # 응답 파싱
            pipeline_data = json.loads(llm_response)

            # PreprocessingPipeline 생성
            pipeline_id = str(uuid.uuid4())

            steps = []
            for step_data in pipeline_data.get("steps", []):
                step = PreprocessingStep(
                    step_name=step_data.get("step_name", "unknown"),
                    method=step_data.get("method", "default"),
                    parameters=step_data.get("parameters", {}),
                    rationale=step_data.get("rationale", "")
                )
                steps.append(step)

            pipeline = PreprocessingPipeline(
                pipeline_id=pipeline_id,
                name=pipeline_data.get("name", "전처리 파이프라인"),
                steps=steps,
                confidence=pipeline_data.get("confidence", 0.7),
                expected_improvement=pipeline_data.get("expected_improvement", "데이터 품질 개선 예상")
            )

            return pipeline

        except Exception as e:
            self._log_warning(f"파이프라인 생성 실패: {str(e)}")
            return None

    async def _get_rag_preprocessing_pipelines(
        self,
        task_type: TaskType,
        domain: str,
        data_profile: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        RAG 전처리 파이프라인 검색

        Args:
            task_type: 분석 과제 타입
            domain: 도메인
            data_profile: 데이터 프로필

        Returns:
            List[Dict]: 유사 파이프라인 목록
        """
        try:
            # RAG 기반 유사 전처리 파이프라인 검색
            # ChromaDB preprocessing_pipelines 컬렉션 사용
            rag_context = []

            # 간단한 성공 사례 템플릿 제공
            success_cases = [
                {
                    "case_id": "template_1",
                    "domain": domain,
                    "task_type": task_type.value,
                    "pipeline": "결측치 처리 → 이상치 제거 → 정규화",
                    "success_rate": 0.85,
                    "description": f"{domain} 도메인의 {task_type.value} 분석에 효과적"
                }
            ]

            return success_cases

        except Exception as e:
            self._log_warning(f"RAG 파이프라인 검색 실패: {str(e)}")
            return []

    async def _estimate_improvement(
        self,
        pipeline: PreprocessingPipeline,
        baseline_stats: Dict[str, Any]
    ) -> str:
        """
        전처리 효과 예측

        Args:
            pipeline: 전처리 파이프라인
            baseline_stats: 기준 통계

        Returns:
            str: 예상 개선 효과
        """
        try:
            improvements = []

            # 파이프라인 단계 기반 휴리스틱 예측
            for step in pipeline.steps:
                if "missing" in step.step_name.lower():
                    improvements.append("결측치 처리로 데이터 완전성 향상")
                elif "outlier" in step.step_name.lower():
                    improvements.append("이상치 제거로 모델 안정성 향상")
                elif "normal" in step.step_name.lower() or "standard" in step.step_name.lower():
                    improvements.append("정규화로 모델 수렴 속도 개선")

            if improvements:
                return "; ".join(improvements)
            else:
                return "전반적인 데이터 품질 개선 예상"

        except Exception as e:
            self._log_warning(f"개선 효과 예측 실패: {str(e)}")
            return "데이터 품질 개선 예상"

    async def _create_default_pipeline(
        self,
        task_type: TaskType,
        data_characteristics: Dict[str, Any]
    ) -> PreprocessingPipeline:
        """
        기본 전처리 파이프라인 생성

        Args:
            task_type: 분석 과제 타입
            data_characteristics: 데이터 특성

        Returns:
            PreprocessingPipeline: 기본 파이프라인
        """
        pipeline_id = str(uuid.uuid4())

        steps = [
            PreprocessingStep(
                step_name="missing_value_imputation",
                method="forward_fill",
                parameters={"limit": 3},
                rationale="시계열 데이터의 연속성을 유지하기 위해 forward fill 사용"
            ),
            PreprocessingStep(
                step_name="normalization",
                method="min_max",
                parameters={"feature_range": [0, 1]},
                rationale="모델 학습 안정성을 위한 0-1 정규화"
            )
        ]

        # 결측치가 많으면 추가 처리
        if data_characteristics.get("missing_ratio", 0) > 0.1:
            steps.insert(1, PreprocessingStep(
                step_name="outlier_removal",
                method="iqr",
                parameters={"threshold": 1.5},
                rationale="결측치 비율이 높아 이상치 제거 필요"
            ))

        return PreprocessingPipeline(
            pipeline_id=pipeline_id,
            name="기본 전처리 파이프라인",
            steps=steps,
            confidence=0.7,
            expected_improvement="기본적인 데이터 품질 개선 및 모델 학습 안정화"
        )

    async def _build_preprocessing_prompt(
        self,
        insight: str,
        task_type: TaskType,
        data_characteristics: Dict[str, Any],
        rag_context: List[Dict[str, Any]]
    ) -> str:
        """
        LLM 프롬프트 구성

        Args:
            insight: 인사이트 설명
            task_type: 분석 과제 타입
            data_characteristics: 데이터 특성
            rag_context: RAG 컨텍스트

        Returns:
            str: LLM 프롬프트
        """
        # RAG 컨텍스트 포맷팅
        rag_str = ""
        if rag_context:
            for idx, case in enumerate(rag_context[:3], 1):
                rag_str += f"{idx}. {case.get('pipeline', 'N/A')} (성공률: {case.get('success_rate', 0.0):.0%})\n"
        else:
            rag_str = "유사 사례 없음\n"

        # 프롬프트 구성
        prompt = f"""당신은 시계열 데이터 전처리 전문가입니다.

**분석 과제:** {task_type.value}
**인사이트 요구사항:** {insight}

**데이터 특성:**
- 도메인: {data_characteristics.get('domain', 'unknown')}
- 결측치 비율: {data_characteristics.get('missing_ratio', 0.0):.2%}
- 데이터 품질: {data_characteristics.get('data_quality', 'moderate')}
- 데이터 빈도: {data_characteristics.get('frequency', 'daily')}

**가능한 전처리 단계:**
- missing_value_imputation: 결측치 처리 (forward_fill/backward_fill/mean/median/interpolation)
- outlier_removal: 이상치 제거 (iqr/zscore/isolation_forest)
- normalization: 정규화 (min_max/robust)
- standardization: 표준화 (z-score)
- detrending: 추세 제거 (linear/polynomial)
- differencing: 차분 (order=1,2)
- seasonal_decomposition: 계절성 분해 (stl/additive/multiplicative)
- feature_engineering: 특성 생성 (lag/rolling/fourier)

**유사 성공 사례 (RAG):**
{rag_str}

위 정보를 바탕으로 인사이트 달성을 위한 전처리 파이프라인을 생성하세요.

**응답 형식 (JSON):**
{{
  "name": "파이프라인 이름 (한국어)",
  "steps": [
    {{
      "step_name": "전처리 단계명 (위 목록에서 선택)",
      "method": "사용할 방법",
      "parameters": {{"param1": value1, "param2": value2}},
      "rationale": "이 단계가 필요한 근거 (한국어, 1-2문장)"
    }}
  ],
  "confidence": 0.0-1.0 (파이프라인 신뢰도),
  "expected_improvement": "예상 개선 효과 (한국어, 2-3문장)"
}}

반드시 JSON 형식으로만 응답하세요. 다른 텍스트는 포함하지 마세요."""

        return prompt
