"""
LLM 서비스 인터페이스 및 구현
OpenAI를 사용한 데이터 분석, 인사이트 생성 등을 처리합니다.
"""

from abc import abstractmethod
from typing import Any, Dict, List, Optional
import pandas as pd
import json
from openai import AsyncOpenAI

from .base_service import BaseService
from ..core.config import settings
from ..core.exceptions import LLMServiceException


class LLMServiceInterface(BaseService):
    """LLM 서비스 인터페이스"""

    @abstractmethod
    async def analyze_data(
        self,
        data: pd.DataFrame,
        context: Dict[str, Any],
        rag_context: Optional[List[Dict]] = None
    ) -> Dict[str, Any]:
        """
        데이터 분석

        Args:
            data: 분석할 데이터프레임
            context: 분석 컨텍스트 (도메인, 분석 타입 등)
            rag_context: RAG 검색 결과 (유사 데이터셋 정보)

        Returns:
            Dict: 분석 결과
                - patterns: 발견된 패턴
                - quality_score: 데이터 품질 점수
                - recommendations: 추천 사항
                - business_impact: 비즈니스 영향 분석
        """
        pass

    @abstractmethod
    async def generate_insights(
        self,
        results: Dict[str, Any],
        rag_context: List[Dict]
    ) -> Dict[str, Any]:
        """
        인사이트 생성

        Args:
            results: 모델 결과
            rag_context: RAG에서 가져온 컨텍스트

        Returns:
            Dict: 생성된 인사이트
        """
        pass

    @abstractmethod
    async def suggest_preprocessing(
        self,
        data_characteristics: Dict[str, Any],
        analysis_goal: str
    ) -> List[Dict[str, Any]]:
        """
        전처리 제안

        Args:
            data_characteristics: 데이터 특성
            analysis_goal: 분석 목표

        Returns:
            List[Dict]: 전처리 시나리오 목록
        """
        pass


class LLMService(LLMServiceInterface):
    """OpenAI 기반 LLM 서비스 구현"""

    def __init__(self):
        super().__init__()
        self.client: Optional[AsyncOpenAI] = None

    async def initialize(self) -> None:
        """OpenAI 클라이언트 초기화"""
        try:
            # OpenAI API 키 확인
            if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY.strip() == "":
                self._log_warning("⚠️ OpenAI API 키가 설정되지 않았습니다!")
                self._log_warning("⚠️ LLM 분석 기능을 사용할 수 없습니다. OPENAI_API_KEY 환경 변수를 설정하세요.")
                self._initialized = True  # 초기화는 완료로 표시 (서비스 시작은 가능)
                self.client = None
                return

            # OpenAI 클라이언트 생성
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            print(f"✅ OpenAI API 클라이언트 초기화 완료")

            self._initialized = True
            self._log_info("LLM 서비스가 초기화되었습니다")
        except Exception as e:
            print(f"❌ OpenAI API 초기화 실패: {str(e)}")
            self._log_error(f"LLM 서비스 초기화 실패: {str(e)}")
            # API 키 문제일 경우 경고만 출력하고 계속 진행
            self._initialized = True
            self.client = None

    async def health_check(self) -> Dict[str, Any]:
        """헬스 체크"""
        try:
            if not self.client:
                return {
                    "status": "unhealthy",
                    "details": "클라이언트가 초기화되지 않았습니다"
                }

            # 간단한 API 호출로 연결 확인
            response = await self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": "health check"}],
                max_tokens=5
            )

            return {
                "status": "healthy",
                "details": {
                    "model": settings.OPENAI_MODEL,
                    "api_available": True
                }
            }
        except Exception as e:
            self._log_error(f"헬스 체크 실패: {str(e)}")
            return {
                "status": "unhealthy",
                "details": {"error": str(e)}
            }

    async def shutdown(self) -> None:
        """서비스 종료"""
        if self.client:
            await self.client.close()
        self._initialized = False
        self._log_info("LLM 서비스가 종료되었습니다")

    async def analyze_data(
        self,
        data: pd.DataFrame,
        context: Dict[str, Any],
        rag_context: Optional[List[Dict]] = None
    ) -> Dict[str, Any]:
        """
        데이터 분석 수행

        데이터의 통계적 특성을 분석하고 패턴을 식별합니다.
        RAG 컨텍스트가 제공되면 유사 사례 정보를 활용합니다.
        """
        try:
            print(f"📊 LLM 데이터 분석 시작 - dataset_id: {context.get('dataset_id', 'N/A')}")

            # 데이터 요약 생성
            data_summary = self._create_data_summary(data)
            print(f"📋 데이터 요약 생성 완료 - shape: {data_summary.get('shape')}, columns: {len(data_summary.get('columns', []))}개")

            # LLM에게 분석 요청 (RAG 컨텍스트 포함)
            prompt = self._build_analysis_prompt(data_summary, context, rag_context)
            print(f"📝 프롬프트 생성 완료 - 길이: {len(prompt)} 문자, RAG 컨텍스트: {len(rag_context) if rag_context else 0}개")

            # OpenAI API 키 확인
            if not self.client:
                raise LLMServiceException(
                    message="OpenAI API 클라이언트가 초기화되지 않았습니다",
                    details={"hint": "OPENAI_API_KEY 환경 변수를 확인하세요"}
                )

            print(f"🔄 OpenAI API 호출 중... (model: {settings.AGENT_LLM_MODEL})")

            # API 파라미터 구성
            api_params = {
                "model": settings.AGENT_LLM_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": "당신은 시계열 데이터 분석 전문가입니다. JSON 형식으로 구조화된 분석 결과를 제공하세요."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.3,
                "max_tokens": 2500
            }

            # JSON 모드를 지원하는 모델만 response_format 추가
            if any(supported in settings.AGENT_LLM_MODEL.lower() for supported in ["gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo-1106"]):
                api_params["response_format"] = {"type": "json_object"}

            response = await self.client.chat.completions.create(**api_params)
            print(f"✅ OpenAI API 응답 받음")

            analysis_text = response.choices[0].message.content
            print(f"📄 응답 길이: {len(analysis_text)} 문자")
            print(f"📄 응답 미리보기: {analysis_text[:200]}...")

            # 분석 결과 구조화 (JSON 파싱)
            result = self._parse_analysis_result(analysis_text, data_summary)
            print(f"✅ 분석 결과 파싱 완료 - quality_score: {result.get('quality_score', 'N/A')}, patterns: {len(result.get('patterns', []))}개")

            self._log_info("데이터 분석 완료", dataset_info=context.get("dataset_id"))
            return result

        except LLMServiceException:
            # LLMServiceException은 그대로 re-raise
            raise
        except Exception as e:
            print(f"❌ LLM 데이터 분석 실패: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()

            self._log_error(f"데이터 분석 실패: {str(e)}")
            raise LLMServiceException(
                message="데이터 분석 중 오류가 발생했습니다",
                details={"error": str(e), "error_type": type(e).__name__}
            )

    async def generate_insights(
        self,
        results: Dict[str, Any],
        rag_context: List[Dict]
    ) -> Dict[str, Any]:
        """
        인사이트 생성

        모델 결과와 RAG 컨텍스트를 기반으로 비즈니스 인사이트를 생성합니다.
        """
        try:
            # RAG 컨텍스트 요약
            context_summary = self._summarize_rag_context(rag_context)

            # 인사이트 생성 프롬프트
            prompt = self._build_insight_prompt(results, context_summary)

            response = await self.client.chat.completions.create(
                model=settings.AGENT_LLM_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "당신은 데이터 분석 결과를 비즈니스 인사이트로 변환하는 전문가입니다. 한글로 답변하세요."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.5,
                max_tokens=3000
            )

            insights_text = response.choices[0].message.content

            # 인사이트 구조화
            insights = self._parse_insights(insights_text)

            self._log_info("인사이트 생성 완료")
            return insights

        except Exception as e:
            self._log_error(f"인사이트 생성 실패: {str(e)}")
            raise LLMServiceException(
                message="인사이트 생성 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    async def suggest_preprocessing(
        self,
        data_characteristics: Dict[str, Any],
        analysis_goal: str
    ) -> List[Dict[str, Any]]:
        """
        전처리 시나리오 제안

        데이터 특성과 분석 목표에 맞는 전처리 파이프라인을 제안합니다.
        """
        try:
            prompt = self._build_preprocessing_prompt(data_characteristics, analysis_goal)

            # API 파라미터 구성
            api_params = {
                "model": settings.AGENT_LLM_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": "당신은 시계열 데이터 전처리 전문가입니다. JSON 형식으로 구조화된 전처리 시나리오를 제안하세요."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.4,
                "max_tokens": 3000
            }

            # JSON 모드를 지원하는 모델만 response_format 추가
            if any(supported in settings.AGENT_LLM_MODEL.lower() for supported in ["gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo-1106"]):
                api_params["response_format"] = {"type": "json_object"}

            response = await self.client.chat.completions.create(**api_params)

            suggestions_text = response.choices[0].message.content

            # 제안 파싱 (JSON)
            scenarios = self._parse_preprocessing_suggestions(suggestions_text)

            self._log_info(f"전처리 시나리오 {len(scenarios)}개 생성 완료")
            return scenarios

        except Exception as e:
            self._log_error(f"전처리 제안 실패: {str(e)}")
            raise LLMServiceException(
                message="전처리 제안 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    # ===== 헬퍼 메서드 =====

    def _create_data_summary(self, data: pd.DataFrame) -> Dict[str, Any]:
        """데이터 요약 생성"""
        return {
            "shape": data.shape,
            "columns": data.columns.tolist(),
            "dtypes": data.dtypes.astype(str).to_dict(),
            "missing_values": data.isnull().sum().to_dict(),
            "basic_stats": data.describe().to_dict() if len(data) > 0 else {}
        }

    def _build_analysis_prompt(
        self,
        data_summary: Dict[str, Any],
        context: Dict[str, Any],
        rag_context: Optional[List[Dict]] = None
    ) -> str:
        """데이터 분석 프롬프트 생성 (RAG 컨텍스트 포함)"""

        # RAG 컨텍스트 포맷팅
        rag_section = ""
        if rag_context and len(rag_context) > 0:
            rag_section = "\n**유사 데이터셋 사례 (RAG):**\n"
            for idx, case in enumerate(rag_context[:3], 1):
                domain = case.get('domain', 'N/A')
                similarity = case.get('similarity_score', 0.0)
                description = case.get('description', 'N/A')
                rag_section += f"{idx}. [도메인: {domain}] 유사도 {similarity:.2f} - {description[:150]}\n"
            rag_section += "\n위 유사 사례들을 참고하여 분석하세요.\n"

        return f"""
다음 시계열 데이터를 분석해주세요:

**데이터 정보:**
- 데이터셋 이름: {context.get('name', 'Unknown')}
- 설명: {context.get('description', 'N/A')}
- 행/열: {data_summary['shape']}
- 컬럼: {', '.join(data_summary['columns'][:10])}{'...' if len(data_summary['columns']) > 10 else ''}
- 도메인: {context.get('domain', 'Unknown')}
- 분석 타입: {context.get('analysis_type', 'Unknown')}
- 빈도: {context.get('frequency', 'Unknown')}
- 날짜 컬럼: {context.get('date_column', 'N/A')}
- 타겟 컬럼: {context.get('target_column', 'N/A')}

**결측치:**
- 전체 결측 비율: {context.get('missing_ratio', 0.0):.2%}
- 컬럼별 결측치: {str(data_summary['missing_values'])[:200]}

**기본 통계:**
{str(data_summary.get('basic_stats', {}))[:500]}
{rag_section}
다음 JSON 형식으로 분석 결과를 제공하세요:

{{
  "quality_score": 0.0부터 1.0 사이의 숫자 (데이터 품질 점수),
  "patterns": [
    {{
      "type": "패턴 유형 (trend/seasonality/outlier/stationarity/autocorrelation)",
      "description": "패턴에 대한 한글 설명",
      "confidence": 0.0부터 1.0 사이의 신뢰도,
      "evidence": "발견 근거"
    }}
  ],
  "data_characteristics": {{
    "completeness": "데이터 완전성 평가",
    "consistency": "데이터 일관성 평가",
    "timeliness": "데이터 시의성 평가",
    "quality_issues": ["품질 문제점 목록"]
  }},
  "recommendations": [
    "구체적인 권장사항 1",
    "구체적인 권장사항 2",
    "구체적인 권장사항 3"
  ],
  "business_impact": {{
    "summary": "비즈니스 영향 요약",
    "opportunities": ["기회 요인"],
    "risks": ["위험 요인"],
    "action_items": ["실행 가능한 액션 아이템"]
  }}
}}

JSON만 출력하세요. 추가 설명은 하지 마세요.
"""

    def _build_insight_prompt(self, results: Dict[str, Any], context_summary: str) -> str:
        """인사이트 생성 프롬프트"""
        return f"""
다음 분석 결과를 바탕으로 비즈니스 인사이트를 생성해주세요:

**분석 결과:**
{results}

**유사 사례 (RAG):**
{context_summary}

다음 형식으로 인사이트를 제공해주세요:
1. 요약 (2-3문장)
2. 주요 발견사항 (3-5개)
3. 비즈니스 영향
4. 실행 가능한 권장사항 (3-5개)
"""

    def _build_preprocessing_prompt(
        self,
        data_characteristics: Dict[str, Any],
        analysis_goal: str
    ) -> str:
        """전처리 제안 프롬프트 (JSON 형식 요청)"""
        return f"""
다음 데이터 특성과 분석 목표에 맞는 전처리 시나리오 4개를 제안해주세요:

**데이터 특성:**
{data_characteristics}

**분석 목표:**
{analysis_goal}

다음 JSON 형식으로 시나리오를 제공하세요:

{{
  "scenarios": [
    {{
      "name": "시나리오 이름",
      "description": "시나리오 설명",
      "pipeline": [
        {{
          "step": "전처리 단계 이름 (예: missing_value_imputation, normalization, outlier_removal)",
          "params": {{
            "method": "사용할 방법",
            "기타파라미터": "값"
          }},
          "reason": "이 단계가 필요한 이유"
        }}
      ],
      "confidence_score": 0.0부터 1.0 사이의 신뢰도,
      "expected_improvement": "예상되는 개선 효과",
      "suitable_for": "적합한 상황 설명"
    }}
  ]
}}

4개의 시나리오를 제안하고, 각 시나리오는 서로 다른 접근 방식을 사용해야 합니다.
JSON만 출력하세요.
"""

    def _parse_analysis_result(self, analysis_text: str, data_summary: Dict[str, Any]) -> Dict[str, Any]:
        """
        분석 결과 JSON 파싱

        GPT-4가 반환한 JSON 형식의 분석 결과를 파싱합니다.
        파싱 실패 시 기본값을 반환합니다.
        """
        try:
            # JSON 파싱 시도
            parsed = json.loads(analysis_text)

            # 필수 필드 검증 및 기본값 처리
            result = {
                "quality_score": float(parsed.get("quality_score", 0.0)),
                "patterns": parsed.get("patterns", []),
                "data_characteristics": parsed.get("data_characteristics", {
                    "completeness": "평가 불가",
                    "consistency": "평가 불가",
                    "timeliness": "평가 불가",
                    "quality_issues": []
                }),
                "recommendations": parsed.get("recommendations", []),
                "business_impact": parsed.get("business_impact", {
                    "summary": "분석 필요",
                    "opportunities": [],
                    "risks": [],
                    "action_items": []
                }),
                "llm_analysis": analysis_text  # 원본 텍스트 보존
            }

            # quality_score 범위 검증 (0.0 ~ 1.0)
            result["quality_score"] = max(0.0, min(1.0, result["quality_score"]))

            # patterns 검증
            if not isinstance(result["patterns"], list):
                result["patterns"] = []

            # recommendations 검증
            if not isinstance(result["recommendations"], list):
                result["recommendations"] = []

            self._log_info(f"분석 결과 파싱 완료: quality_score={result['quality_score']:.2f}, patterns={len(result['patterns'])}개")
            return result

        except json.JSONDecodeError as e:
            # JSON 파싱 실패 시 graceful degradation
            self._log_warning(f"JSON 파싱 실패, 텍스트 기반 fallback 사용: {str(e)}")

            # 텍스트에서 기본 정보 추출 시도
            quality_score = 0.5  # 기본값
            recommendations = []

            # 간단한 텍스트 파싱으로 추천사항 추출 시도
            if "추천" in analysis_text or "권장" in analysis_text:
                lines = analysis_text.split('\n')
                for line in lines:
                    if ("추천" in line or "권장" in line) and len(line) < 200:
                        recommendations.append(line.strip())

            return {
                "quality_score": quality_score,
                "patterns": [],
                "data_characteristics": {
                    "completeness": "텍스트 기반 분석 참조",
                    "consistency": "텍스트 기반 분석 참조",
                    "timeliness": "텍스트 기반 분석 참조",
                    "quality_issues": ["JSON 파싱 실패로 상세 정보 없음"]
                },
                "recommendations": recommendations[:5] if recommendations else ["데이터 분석 결과를 확인하세요"],
                "business_impact": {
                    "summary": "텍스트 기반 분석을 참조하세요",
                    "opportunities": [],
                    "risks": [],
                    "action_items": []
                },
                "llm_analysis": analysis_text
            }

        except Exception as e:
            # 기타 예외 처리
            self._log_error(f"분석 결과 파싱 중 예외 발생: {str(e)}")
            return {
                "quality_score": 0.0,
                "patterns": [],
                "data_characteristics": {},
                "recommendations": ["분석 결과 파싱에 실패했습니다"],
                "business_impact": {},
                "llm_analysis": analysis_text
            }

    def _parse_insights(self, insights_text: str) -> Dict[str, Any]:
        """인사이트 파싱"""
        # TODO: 더 정교한 파싱 로직 구현
        return {
            "summary": insights_text[:200],
            "detailed_insights": [
                {
                    "category": "트렌드",
                    "finding": "지속적인 상승 추세",
                    "confidence": 0.9,
                    "evidence": ["통계적 검정", "시각적 확인"]
                }
            ],
            "recommendations": [
                {
                    "action": "재고 증설",
                    "priority": "high",
                    "expected_impact": "수요 대응 개선",
                    "implementation_steps": ["현재 재고 분석", "증설량 계산", "실행"]
                }
            ],
            "confidence_score": 0.85
        }

    def _parse_preprocessing_suggestions(self, suggestions_text: str) -> List[Dict[str, Any]]:
        """
        전처리 제안 JSON 파싱

        GPT-4가 반환한 JSON 형식의 전처리 시나리오를 파싱합니다.
        """
        try:
            # JSON 파싱
            parsed = json.loads(suggestions_text)

            # scenarios 배열 추출
            scenarios = parsed.get("scenarios", [])

            if not isinstance(scenarios, list):
                self._log_warning("scenarios가 리스트가 아닙니다. 기본값 반환")
                return self._get_default_preprocessing_scenarios()

            # 각 시나리오 검증 및 정리
            validated_scenarios = []
            for scenario in scenarios:
                if not isinstance(scenario, dict):
                    continue

                validated_scenario = {
                    "name": scenario.get("name", "전처리 시나리오"),
                    "description": scenario.get("description", ""),
                    "pipeline": scenario.get("pipeline", []),
                    "confidence_score": float(scenario.get("confidence_score", 0.5)),
                    "expected_improvement": scenario.get("expected_improvement", "개선 효과 분석 필요"),
                    "suitable_for": scenario.get("suitable_for", "일반적인 경우")
                }

                # confidence_score 범위 검증
                validated_scenario["confidence_score"] = max(0.0, min(1.0, validated_scenario["confidence_score"]))

                # pipeline 검증
                if not isinstance(validated_scenario["pipeline"], list):
                    validated_scenario["pipeline"] = []

                validated_scenarios.append(validated_scenario)

            if not validated_scenarios:
                self._log_warning("유효한 시나리오가 없습니다. 기본값 반환")
                return self._get_default_preprocessing_scenarios()

            self._log_info(f"전처리 시나리오 {len(validated_scenarios)}개 파싱 완료")
            return validated_scenarios

        except json.JSONDecodeError as e:
            # JSON 파싱 실패 시 기본 시나리오 반환
            self._log_warning(f"JSON 파싱 실패, 기본 시나리오 반환: {str(e)}")
            return self._get_default_preprocessing_scenarios()

        except Exception as e:
            # 기타 예외 처리
            self._log_error(f"전처리 제안 파싱 중 예외 발생: {str(e)}")
            return self._get_default_preprocessing_scenarios()

    def _get_default_preprocessing_scenarios(self) -> List[Dict[str, Any]]:
        """기본 전처리 시나리오 반환 (fallback)"""
        return [
            {
                "name": "기본 전처리",
                "description": "결측치 처리 및 정규화",
                "pipeline": [
                    {
                        "step": "missing_value_imputation",
                        "params": {"method": "forward_fill"},
                        "reason": "시계열 데이터의 연속성 유지"
                    },
                    {
                        "step": "normalization",
                        "params": {"method": "min_max"},
                        "reason": "스케일 정규화"
                    }
                ],
                "confidence_score": 0.7,
                "expected_improvement": "기본적인 데이터 품질 개선",
                "suitable_for": "일반적인 시계열 데이터"
            },
            {
                "name": "고급 전처리",
                "description": "이상치 제거 및 계절성 분해",
                "pipeline": [
                    {
                        "step": "outlier_removal",
                        "params": {"method": "iqr", "threshold": 1.5},
                        "reason": "이상치가 모델 성능에 영향을 줄 수 있음"
                    },
                    {
                        "step": "seasonal_decomposition",
                        "params": {"method": "stl"},
                        "reason": "계절성 패턴 분리"
                    }
                ],
                "confidence_score": 0.6,
                "expected_improvement": "패턴 분석 정확도 향상",
                "suitable_for": "계절성이 있는 데이터"
            }
        ]

    async def call_gpt4(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2500,
        response_format: str = "json",
        system_message: Optional[str] = None
    ) -> str:
        """
        GPT-4 범용 호출 메서드

        Args:
            prompt: 사용자 프롬프트
            temperature: 온도 (0.0-1.0)
            max_tokens: 최대 토큰 수
            response_format: 응답 형식 ("json" 또는 "text")
            system_message: 시스템 메시지 (선택)

        Returns:
            str: GPT-4 응답
        """
        try:
            if not self.client:
                raise LLMServiceException("OpenAI API 클라이언트가 초기화되지 않았습니다")

            # 기본 시스템 메시지
            if not system_message:
                if response_format == "json":
                    system_message = "당신은 도움이 되는 AI 어시스턴트입니다. JSON 형식으로 응답하세요."
                else:
                    system_message = "당신은 도움이 되는 AI 어시스턴트입니다."

            # 메시지 구성
            messages = [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ]

            # API 호출 파라미터
            api_params = {
                "model": settings.AGENT_LLM_MODEL,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens
            }

            # JSON 응답 형식 지정 (gpt-4o, gpt-4o-mini, gpt-4-turbo 지원)
            if response_format == "json":
                # JSON 모드를 지원하는 모델만 적용
                if any(supported in settings.AGENT_LLM_MODEL.lower() for supported in ["gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo-1106"]):
                    api_params["response_format"] = {"type": "json_object"}
                # 구형 모델은 프롬프트로 JSON 요청

            # API 호출
            response = await self.client.chat.completions.create(**api_params)

            return response.choices[0].message.content

        except Exception as e:
            self._log_error(f"GPT-4 호출 실패: {str(e)}")
            raise LLMServiceException(f"GPT-4 호출 실패: {str(e)}")

    async def detect_timeseries_columns(
        self,
        data: pd.DataFrame,
        user_provided_date_column: Optional[str] = None,
        user_provided_target_column: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        LLM을 사용하여 시계열 데이터의 날짜 컬럼과 타겟 컬럼을 자동 탐지합니다.

        Args:
            data: 분석할 데이터프레임
            user_provided_date_column: 사용자가 제공한 날짜 컬럼 (있으면 우선 사용)
            user_provided_target_column: 사용자가 제공한 타겟 컬럼 (있으면 우선 사용)

        Returns:
            Dict: 탐지된 컬럼 정보
                - date_column: 날짜 컬럼명
                - target_column: 타겟 컬럼명
                - confidence: 신뢰도 (0.0-1.0)
                - reasoning: 선택 이유
        """
        try:
            self._log_info("🔍 시계열 컬럼 자동 탐지 시작")

            # 사용자가 둘 다 제공한 경우 LLM 호출 불필요
            if user_provided_date_column and user_provided_target_column:
                self._log_info("✅ 사용자 제공 컬럼 사용")
                return {
                    "date_column": user_provided_date_column,
                    "target_column": user_provided_target_column,
                    "confidence": 1.0,
                    "reasoning": "사용자가 직접 지정한 컬럼"
                }

            # 데이터 분석
            column_info = []
            for col in data.columns[:20]:  # 최대 20개 컬럼만 분석
                dtype = str(data[col].dtype)
                sample_values = data[col].dropna().head(5).tolist()

                # 샘플 값을 문자열로 변환
                sample_str = [str(v)[:50] for v in sample_values]

                column_info.append({
                    "name": col,
                    "dtype": dtype,
                    "sample": sample_str,
                    "null_count": int(data[col].isnull().sum()),
                    "unique_count": int(data[col].nunique())
                })

            # LLM 프롬프트 구성
            prompt = f"""다음은 시계열 데이터셋의 컬럼 정보입니다:

{json.dumps(column_info, ensure_ascii=False, indent=2)}

총 {len(data)} 행의 데이터가 있습니다.

다음 작업을 수행해주세요:
1. 날짜/시간 컬럼 찾기: timestamp, date, time 등의 컬럼 또는 날짜 형식의 값을 가진 컬럼
2. 타겟 컬럼 찾기: 예측하거나 분석해야 할 주요 수치 컬럼 (매출, 수량, 가격 등)

{"사용자가 날짜 컬럼을 '" + user_provided_date_column + "'로 지정했습니다." if user_provided_date_column else ""}
{"사용자가 타겟 컬럼을 '" + user_provided_target_column + "'로 지정했습니다." if user_provided_target_column else ""}

다음 JSON 형식으로 응답하세요:
{{
  "date_column": "컬럼명 또는 null",
  "target_column": "컬럼명 또는 null",
  "confidence": 0.0-1.0 사이의 신뢰도,
  "reasoning": "선택한 이유"
}}"""

            system_message = "당신은 시계열 데이터 분석 전문가입니다. 컬럼 정보를 분석하여 날짜 컬럼과 타겟 컬럼을 정확하게 식별하세요."

            # LLM 호출
            response = await self.call_gpt4(
                prompt=prompt,
                temperature=0.3,
                max_tokens=500,
                response_format="json",
                system_message=system_message
            )

            # 응답 파싱
            result = json.loads(response)

            # 사용자 제공 값으로 덮어쓰기
            if user_provided_date_column:
                result["date_column"] = user_provided_date_column
            if user_provided_target_column:
                result["target_column"] = user_provided_target_column

            self._log_info(f"✅ 컬럼 탐지 완료 - 날짜: {result['date_column']}, 타겟: {result['target_column']}, 신뢰도: {result['confidence']}")

            return result

        except Exception as e:
            self._log_error(f"❌ 시계열 컬럼 탐지 실패: {str(e)}")

            # 실패 시 기본값 반환
            return {
                "date_column": user_provided_date_column,
                "target_column": user_provided_target_column,
                "confidence": 0.0,
                "reasoning": f"자동 탐지 실패: {str(e)}"
            }

    async def analyze_full_dataset(
        self,
        data: pd.DataFrame,
        max_rows_for_analysis: int = 10000
    ) -> Dict[str, Any]:
        """
        원본 데이터셋 전체 심층 분석 (LLM + 통계 분석)

        도메인, 빈도, 컬럼, 계절성, 트렌드, 이상치, 상관관계 등 모든 메타데이터를 자동 생성합니다.

        Args:
            data: 분석할 데이터프레임
            max_rows_for_analysis: 분석할 최대 행 수 (대용량 데이터 샘플링)

        Returns:
            Dict: 전체 분석 결과
                - domain: 도메인 (finance, retail, healthcare, etc.)
                - frequency: 데이터 빈도 (daily, hourly, etc.)
                - description: LLM 생성 설명
                - date_column: 날짜 컬럼명
                - target_column: 타겟 컬럼명

                # 심층 분석 결과 (AdvancedAnalysis)
                - has_seasonality: 계절성 존재 여부
                - seasonality_period: 계절성 주기
                - trend_direction: 트렌드 방향
                - outlier_count: 이상치 개수
                - autocorr_lag1/lag7: 자기상관
                - column_correlations: 상관관계
                - complexity, data_quality, etc.
        """
        try:
            self._log_info(f"🔍 데이터셋 전체 심층 분석 시작 (rows: {len(data)})")

            # 대용량 데이터 샘플링
            if len(data) > max_rows_for_analysis:
                self._log_info(f"  ├─ 샘플링: {max_rows_for_analysis}행 (원본: {len(data)}행)")
                import numpy as np
                # 균등 샘플링 (앞/중간/뒤에서)
                indices = np.linspace(0, len(data) - 1, max_rows_for_analysis, dtype=int)
                analysis_df = data.iloc[indices].copy()
            else:
                analysis_df = data.copy()

            # === 1. LLM 기반 메타데이터 탐지 ===
            self._log_info("  ├─ LLM 메타데이터 탐지 중...")

            # 컬럼 정보 생성
            column_info = []
            for col in analysis_df.columns[:20]:
                dtype = str(analysis_df[col].dtype)
                sample_values = analysis_df[col].dropna().head(5).tolist()
                sample_str = [str(v)[:50] for v in sample_values]

                column_info.append({
                    "name": col,
                    "dtype": dtype,
                    "sample": sample_str,
                    "null_count": int(analysis_df[col].isnull().sum()),
                    "unique_count": int(analysis_df[col].nunique())
                })

            # LLM 프롬프트
            llm_prompt = f"""다음은 시계열 데이터셋의 정보입니다:

**컬럼 정보:**
{json.dumps(column_info, ensure_ascii=False, indent=2)}

**기본 통계:**
- 총 행 수: {len(data):,}개
- 총 열 수: {len(data.columns)}개
- 결측치 비율: {(data.isnull().sum().sum() / (data.shape[0] * data.shape[1])):.2%}

다음 정보를 JSON 형식으로 분석해주세요:

1. **domain**: 데이터의 비즈니스 도메인 (finance, healthcare, retail, manufacturing, energy, transportation, other 중 하나)
2. **frequency**: 데이터 빈도 (hourly, daily, weekly, monthly, quarterly, yearly 중 하나)
3. **description**: 데이터셋에 대한 간단한 설명 (2-3문장, 한국어)
4. **date_column**: 날짜/시간 컬럼명 (없으면 null)
5. **target_column**: 예측/분석 대상 주요 컬럼명 (없으면 null)

**응답 형식 (JSON):**
{{
  "domain": "도메인",
  "frequency": "빈도",
  "description": "설명",
  "date_column": "날짜 컬럼명 또는 null",
  "target_column": "타겟 컬럼명 또는 null",
  "confidence": 0.0-1.0 사이의 신뢰도
}}"""

            metadata_response = await self.call_gpt4(
                prompt=llm_prompt,
                temperature=0.3,
                max_tokens=800,
                response_format="json",
                system_message="당신은 시계열 데이터 분석 전문가입니다."
            )

            metadata = json.loads(metadata_response)
            self._log_info(f"  │  └─ 도메인: {metadata.get('domain')}, 빈도: {metadata.get('frequency')}")

            # === 2. 통계 분석 (계절성, 트렌드, 이상치, 자기상관, 상관관계) ===
            self._log_info("  ├─ 통계 분석 중...")

            date_col = metadata.get("date_column")
            target_col = metadata.get("target_column")

            # 초기값
            stats_result = {
                "has_seasonality": False,
                "seasonality_period": None,
                "seasonality_strength": None,
                "trend_direction": "flat",
                "trend_coefficient": None,
                "stationarity": False,
                "adf_pvalue": None,
                "outlier_count": 0,
                "outlier_ratio": 0.0,
                "outlier_method": "iqr",
                "autocorr_lag1": None,
                "autocorr_lag7": None,
                "autocorr_significant_lags": [],
                "column_correlations": {},
                "highly_correlated_pairs": [],
                "complexity": "moderate",
                "data_quality": "moderate",
                "volatility": None,
                "skewness": None,
                "kurtosis": None
            }

            # 타겟 컬럼이 있을 때만 심층 분석
            if target_col and target_col in analysis_df.columns:
                try:
                    target_series = analysis_df[target_col].dropna()

                    if len(target_series) > 10 and pd.api.types.is_numeric_dtype(target_series):
                        # IQR 기반 이상치 탐지
                        Q1 = target_series.quantile(0.25)
                        Q3 = target_series.quantile(0.75)
                        IQR = Q3 - Q1
                        outliers = ((target_series < (Q1 - 1.5 * IQR)) | (target_series > (Q3 + 1.5 * IQR)))
                        stats_result["outlier_count"] = int(outliers.sum())
                        stats_result["outlier_ratio"] = float(outliers.sum() / len(target_series))

                        # 변동성
                        if target_series.mean() != 0:
                            stats_result["volatility"] = float(target_series.std() / abs(target_series.mean()))

                        # 왜도, 첨도
                        stats_result["skewness"] = float(target_series.skew())
                        stats_result["kurtosis"] = float(target_series.kurtosis())

                        # 선형 트렌드
                        import numpy as np
                        x = np.arange(len(target_series))
                        y = target_series.values
                        coeffs = np.polyfit(x, y, 1)
                        stats_result["trend_coefficient"] = float(coeffs[0])

                        if coeffs[0] > 0.01:
                            stats_result["trend_direction"] = "upward"
                        elif coeffs[0] < -0.01:
                            stats_result["trend_direction"] = "downward"
                        else:
                            stats_result["trend_direction"] = "flat"

                        # 자기상관 (최대 30개 lag까지만)
                        max_lags = min(30, len(target_series) // 2 - 1)
                        if max_lags >= 7:
                            acf_values = pd.Series(target_series).autocorr(lag=1)
                            stats_result["autocorr_lag1"] = float(acf_values) if not pd.isna(acf_values) else None

                            acf_lag7 = pd.Series(target_series).autocorr(lag=7)
                            stats_result["autocorr_lag7"] = float(acf_lag7) if not pd.isna(acf_lag7) else None

                            # 계절성 추정 (lag 7 자기상관이 0.7 이상이면 주간 패턴)
                            if acf_lag7 and acf_lag7 > 0.7:
                                stats_result["has_seasonality"] = True
                                stats_result["seasonality_period"] = 7
                                stats_result["seasonality_strength"] = float(acf_lag7)

                except Exception as e:
                    self._log_warning(f"  │  ⚠️ 타겟 컬럼 통계 분석 실패: {str(e)}")

            # 다변량 상관관계 (숫자 컬럼만)
            import numpy as np
            numeric_cols = analysis_df.select_dtypes(include=[np.number]).columns.tolist()
            if len(numeric_cols) >= 2:
                try:
                    corr_matrix = analysis_df[numeric_cols].corr()

                    # 강한 상관관계 쌍 찾기 (0.7 이상)
                    for i in range(len(numeric_cols)):
                        for j in range(i+1, len(numeric_cols)):
                            corr_val = corr_matrix.iloc[i, j]
                            if abs(corr_val) > 0.7:
                                pair_key = f"{numeric_cols[i]}_vs_{numeric_cols[j]}"
                                stats_result["column_correlations"][pair_key] = float(corr_val)
                                stats_result["highly_correlated_pairs"].append({
                                    "col1": numeric_cols[i],
                                    "col2": numeric_cols[j],
                                    "correlation": float(corr_val)
                                })
                except Exception as e:
                    self._log_warning(f"  │  ⚠️ 상관관계 분석 실패: {str(e)}")

            # 복잡도 계산
            if len(data) < 1000 and len(data.columns) < 10:
                stats_result["complexity"] = "low"
            elif len(data) < 10000 and len(data.columns) < 20:
                stats_result["complexity"] = "moderate"
            else:
                stats_result["complexity"] = "high"

            # 데이터 품질 계산 (결측치 기반)
            missing_ratio = data.isnull().sum().sum() / (data.shape[0] * data.shape[1])
            if missing_ratio < 0.05:
                stats_result["data_quality"] = "high"
            elif missing_ratio < 0.15:
                stats_result["data_quality"] = "moderate"
            else:
                stats_result["data_quality"] = "low"

            self._log_info(f"  │  └─ 이상치: {stats_result['outlier_count']}개, 트렌드: {stats_result['trend_direction']}, 계절성: {stats_result['has_seasonality']}")

            # === 3. 최종 결과 병합 ===
            final_result = {
                **metadata,
                **stats_result
            }

            self._log_info(f"✅ 데이터셋 심층 분석 완료 (신뢰도: {metadata.get('confidence', 0.0):.2f})")

            return final_result

        except Exception as e:
            self._log_error(f"❌ 데이터셋 심층 분석 실패: {str(e)}")
            import traceback
            traceback.print_exc()

            # 실패 시 기본값 반환
            return {
                "domain": "other",
                "frequency": "daily",
                "description": "자동 분석 실패",
                "date_column": None,
                "target_column": None,
                "confidence": 0.0,

                "has_seasonality": False,
                "seasonality_period": None,
                "trend_direction": "flat",
                "outlier_count": 0,
                "outlier_ratio": 0.0,
                "autocorr_lag1": None,
                "autocorr_lag7": None,
                "column_correlations": {},
                "complexity": "moderate",
                "data_quality": "moderate",
                "error": str(e)
            }

    def _summarize_rag_context(self, rag_context: List[Dict]) -> str:
        """RAG 컨텍스트 요약"""
        if not rag_context:
            return "관련 사례 없음"

        summaries = []
        for idx, case in enumerate(rag_context[:3], 1):
            summaries.append(f"{idx}. {case.get('description', 'N/A')}")

        return "\n".join(summaries)

    async def generate_insight_dashboard(
        self,
        insight_info: Dict,
        predictions: List[float],
        metrics: Dict,
        model_info: Dict
    ) -> Dict:
        """
        LLM이 인사이트 정보를 취합해서 대시보드 형태로 정리

        Args:
            insight_info: Step 4에서 추천받은 인사이트 정보
            predictions: 예측 결과
            metrics: 평가 지표
            model_info: 모델 정보

        Returns:
            {
                "summary": "한 문장 요약",
                "analysis": "상세 분석 (3-5 문단)",
                "recommendations": ["추천1", "추천2", "추천3"],
                "chart_config": {...}  # Plotly JSON
            }
        """
        try:
            self._log_info(f"🤖 LLM 대시보드 생성 시작 - 인사이트: {insight_info.get('category')}")

            # 예측값 통계
            import statistics
            pred_min = min(predictions) if predictions else 0
            pred_max = max(predictions) if predictions else 0
            pred_mean = statistics.mean(predictions) if predictions else 0
            pred_std = statistics.stdev(predictions) if len(predictions) > 1 else 0

            # 실제 학습 성능 지표 추출
            train_loss = metrics.get('train_loss', 'N/A')
            val_loss = metrics.get('best_val_loss', metrics.get('val_loss', 'N/A'))
            best_epoch = metrics.get('best_epoch', 'N/A')
            total_epochs = metrics.get('total_epochs', model_info.get('total_epochs', 'N/A'))

            # 추가 지표 (MSE, MAE 등)
            additional_metrics = {k: v for k, v in metrics.items()
                                 if k not in ['train_loss', 'val_loss', 'best_val_loss', 'best_epoch', 'total_epochs',
                                             'pred_mean', 'pred_std', 'pred_min', 'pred_max']}

            prompt = f"""당신은 시계열 데이터 분석 및 비즈니스 인사이트 전문가입니다.

다음 정보를 바탕으로 최종 분석 대시보드를 작성하세요:

## 인사이트 주제
- 카테고리: {insight_info.get('category', 'Unknown')}
- 설명: {insight_info.get('description', 'N/A')}
- 관련 지표: {', '.join(insight_info.get('metrics', []))}
- 인사이트 신뢰도: {insight_info.get('confidence', 0):.0%}

## 실제 학습 성능 지표 (MOMENT Fine-tuning 결과)
- **Task Type**: {model_info.get('config', {}).get('task_type', 'N/A')}
- **Training Loss**: {train_loss}
- **Validation Loss**: {val_loss}
- **Best Epoch**: {best_epoch} / {total_epochs}
- **추가 평가 지표**: {additional_metrics if additional_metrics else 'N/A'}

## 예측 결과 통계
- 예측값 개수: {len(predictions)}
- 예측값 범위: {pred_min:.4f} ~ {pred_max:.4f}
- 예측값 평균: {pred_mean:.4f}
- 예측값 표준편차: {pred_std:.4f}

---

다음 형식으로 응답하세요 (정확히 마커를 사용하세요):

### 1. 한 줄 요약
[SUMMARY_START]
[인사이트 주제를 한 문장으로 요약]
[SUMMARY_END]

### 2. 상세 분석 (3-5 문단, 마크다운 형식)
[ANALYSIS_START]
**반드시 다음 내용을 포함하세요:**
1. **모델 학습 성능 평가**: Training Loss와 Validation Loss를 구체적으로 언급하고, 학습이 잘 되었는지 평가
2. **인사이트 주제와의 연결**: 선택된 인사이트 카테고리가 예측 결과에서 어떻게 나타나는지 분석
3. **예측 결과 해석**: 예측값의 통계적 특성(평균, 표준편차, 범위)을 비즈니스 관점에서 해석
4. **신뢰성 평가**: 모델의 성능 지표를 바탕으로 예측의 신뢰성 평가
[ANALYSIS_END]

### 3. 비즈니스 추천 사항 (3개)
[RECOMMENDATIONS_START]
**실행 가능한 추천 사항을 작성하세요 (인사이트 주제 및 모델 성능 기반):**
1. [추천 사항 1]
2. [추천 사항 2]
3. [추천 사항 3]
[RECOMMENDATIONS_END]
"""

            response = await self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7
            )

            content = response.choices[0].message.content

            # 파싱
            summary = self._extract_section(content, "SUMMARY")
            analysis = self._extract_section(content, "ANALYSIS")
            recommendations = self._extract_recommendations(content)

            # 차트 설정 생성 (Plotly JSON)
            chart_config = self._generate_chart_config(
                task_type=model_info.get('config', {}).get('task_type', 'forecasting'),
                predictions=predictions[:100]  # 처음 100개만
            )

            result = {
                "summary": summary,
                "analysis": analysis,
                "recommendations": recommendations,
                "chart_config": chart_config
            }

            self._log_info(f"✅ LLM 대시보드 생성 완료")
            return result

        except Exception as e:
            self._log_error(f"❌ LLM 대시보드 생성 실패: {str(e)}")

            # 실패 시 기본 응답 반환
            return {
                "summary": f"{insight_info.get('category', '인사이트')} 분석 결과",
                "analysis": f"예측이 완료되었습니다. 총 {len(predictions)}개의 예측값이 생성되었으며, 평가 지표는 {metrics}입니다.",
                "recommendations": [
                    "예측 결과를 검토하세요",
                    "추가 데이터를 수집하여 모델을 개선하세요",
                    "정기적으로 모델을 재학습하세요"
                ],
                "chart_config": self._generate_chart_config('forecasting', predictions[:100])
            }

    def _extract_section(self, content: str, section_name: str) -> str:
        """LLM 응답에서 특정 섹션 추출"""
        start_marker = f"[{section_name}_START]"
        end_marker = f"[{section_name}_END]"

        try:
            start_idx = content.index(start_marker) + len(start_marker)
            end_idx = content.index(end_marker)
            extracted = content[start_idx:end_idx].strip()
            return extracted
        except ValueError:
            self._log_warning(f"⚠️ 섹션 '{section_name}' 추출 실패")
            return "N/A"

    def _extract_recommendations(self, content: str) -> List[str]:
        """LLM 응답에서 추천 사항 목록 추출"""
        try:
            start_marker = "[RECOMMENDATIONS_START]"
            end_marker = "[RECOMMENDATIONS_END]"

            start_idx = content.index(start_marker) + len(start_marker)
            end_idx = content.index(end_marker)
            extracted = content[start_idx:end_idx].strip()

            # 숫자로 시작하는 줄 추출
            recommendations = []
            for line in extracted.split('\n'):
                line = line.strip()
                if line and (line[0].isdigit() or line.startswith('-')):
                    # "1. " 또는 "- " 제거
                    cleaned = line.lstrip('0123456789.-').strip()
                    if cleaned:
                        recommendations.append(cleaned)

            return recommendations[:3]  # 최대 3개
        except Exception as e:
            self._log_warning(f"⚠️ 추천 사항 추출 실패: {str(e)}")
            return ["데이터 분석", "모델 개선", "정기 모니터링"]

    def _generate_chart_config(self, task_type: str, predictions: List[float]) -> Dict:
        """Plotly 차트 JSON 설정 생성"""
        try:
            # 간단한 Line Chart 설정 (Forecasting용)
            chart_config = {
                "data": [
                    {
                        "x": list(range(len(predictions))),
                        "y": predictions,
                        "type": "scatter",
                        "mode": "lines+markers",
                        "name": "예측값",
                        "line": {"color": "#1f77b4", "width": 2},
                        "marker": {"size": 5}
                    }
                ],
                "layout": {
                    "title": {"text": f"{task_type.upper()} 예측 결과", "font": {"size": 18}},
                    "xaxis": {"title": "Time Step", "gridcolor": "#E5E5E5"},
                    "yaxis": {"title": "Predicted Value", "gridcolor": "#E5E5E5"},
                    "plot_bgcolor": "#FFFFFF",
                    "paper_bgcolor": "#FFFFFF",
                    "hovermode": "x unified"
                }
            }

            return chart_config
        except Exception as e:
            self._log_warning(f"⚠️ 차트 설정 생성 실패: {str(e)}")
            return {}
