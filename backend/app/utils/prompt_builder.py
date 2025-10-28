"""
프롬프트 빌더 유틸리티 모듈
LLM 프롬프트 생성을 위한 재사용 가능한 헬퍼 함수들
"""

from typing import Any, Dict, List, Optional
import pandas as pd


class PromptBuilder:
    """LLM 프롬프트 구성을 위한 빌더 클래스"""

    def __init__(self):
        self.sections = []

    def add_section(self, title: str, content: str) -> 'PromptBuilder':
        """
        프롬프트에 섹션 추가

        Args:
            title: 섹션 제목
            content: 섹션 내용

        Returns:
            self (메서드 체이닝용)
        """
        self.sections.append(f"## {title}\n{content}")
        return self

    def add_list(self, title: str, items: List[str]) -> 'PromptBuilder':
        """
        프롬프트에 리스트 섹션 추가

        Args:
            title: 리스트 제목
            items: 리스트 항목들

        Returns:
            self (메서드 체이닝용)
        """
        list_content = "\n".join([f"- {item}" for item in items])
        return self.add_section(title, list_content)

    def add_data_summary(self, data: pd.DataFrame, max_rows: int = 5) -> 'PromptBuilder':
        """
        데이터프레임 요약 추가

        Args:
            data: 데이터프레임
            max_rows: 미리보기 최대 행 수

        Returns:
            self (메서드 체이닝용)
        """
        summary = f"""
데이터 크기: {len(data)} 행 x {len(data.columns)} 열
컬럼: {', '.join(data.columns.tolist())}

데이터 미리보기:
{data.head(max_rows).to_string()}
        """.strip()
        return self.add_section("데이터 정보", summary)

    def add_rag_context(self, rag_results: List[Dict[str, Any]]) -> 'PromptBuilder':
        """
        RAG 검색 결과 컨텍스트 추가

        Args:
            rag_results: RAG 검색 결과 리스트

        Returns:
            self (메서드 체이닝용)
        """
        if not rag_results:
            return self

        context_items = []
        for idx, result in enumerate(rag_results, 1):
            similarity = result.get('similarity_score', 0.0)
            summary = result.get('summary', result.get('document', ''))
            context_items.append(
                f"{idx}. [유사도: {similarity:.2f}]\n{summary[:200]}..."
            )

        return self.add_list("유사 사례 (RAG 참조)", context_items)

    def build(self) -> str:
        """
        최종 프롬프트 생성

        Returns:
            완성된 프롬프트 문자열
        """
        return "\n\n".join(self.sections)


def build_analysis_prompt(
    data: pd.DataFrame,
    context: Dict[str, Any],
    rag_context: Optional[List[Dict[str, Any]]] = None
) -> str:
    """
    데이터 분석용 프롬프트 생성

    Args:
        data: 분석할 데이터프레임
        context: 분석 컨텍스트 (dataset_id, domain, analysis_type 등)
        rag_context: RAG 검색 결과 (선택)

    Returns:
        LLM 프롬프트 문자열
    """
    builder = PromptBuilder()

    # 1. 분석 요청
    builder.add_section(
        "분석 요청",
        f"""
데이터셋: {context.get('name', 'Unknown')}
도메인: {context.get('domain', 'Unknown')}
분석 유형: {context.get('analysis_type', 'Unknown')}
        """.strip()
    )

    # 2. 데이터 정보
    builder.add_data_summary(data)

    # 3. RAG 컨텍스트 (있는 경우)
    if rag_context:
        builder.add_rag_context(rag_context)

    # 4. 분석 지침
    builder.add_section(
        "분석 지침",
        """
다음 항목들을 JSON 형식으로 분석하세요:
1. quality_score (0.0-1.0): 데이터 품질 점수
2. patterns (list): 발견된 패턴들
3. data_characteristics (dict): 데이터 특성 (completeness, consistency, timeliness, quality_issues)
4. recommendations (list): 추천 사항
5. business_impact (dict): 비즈니스 영향 분석
        """
    )

    return builder.build()


def build_preprocessing_prompt(
    data_characteristics: Dict[str, Any],
    analysis_goal: str
) -> str:
    """
    전처리 시나리오 제안용 프롬프트 생성

    Args:
        data_characteristics: 데이터 특성 정보
        analysis_goal: 분석 목표

    Returns:
        LLM 프롬프트 문자열
    """
    builder = PromptBuilder()

    # 1. 데이터 특성
    shape = data_characteristics.get('shape', (0, 0))
    builder.add_section(
        "데이터 특성",
        f"""
크기: {shape[0]} 행 x {shape[1]} 열
결측치 비율: {data_characteristics.get('missing_ratio', 0):.2%}
도메인: {data_characteristics.get('domain', 'Unknown')}
빈도: {data_characteristics.get('frequency', 'Unknown')}
        """.strip()
    )

    # 2. 분석 목표
    builder.add_section("분석 목표", analysis_goal)

    # 3. 제안 지침
    builder.add_section(
        "전처리 시나리오 제안 지침",
        """
4개의 다양한 전처리 시나리오를 JSON 형식으로 제안하세요.
각 시나리오는 다음 구조를 따라야 합니다:

{
    "scenarios": [
        {
            "name": "시나리오 이름",
            "description": "시나리오 설명",
            "pipeline": [
                {"step": "impute_missing", "method": "forward_fill"},
                {"step": "remove_outliers", "method": "iqr"},
                {"step": "normalize", "method": "min_max"}
            ],
            "confidence_score": 0.85
        }
    ]
}
        """
    )

    return builder.build()


def build_insight_prompt(
    results: Dict[str, Any],
    rag_context: Optional[List[Dict[str, Any]]] = None
) -> str:
    """
    비즈니스 인사이트 생성용 프롬프트

    Args:
        results: 분석 결과
        rag_context: RAG 검색 결과 (선택)

    Returns:
        LLM 프롬프트 문자열
    """
    builder = PromptBuilder()

    # 1. 분석 결과 요약
    builder.add_section(
        "분석 결과",
        f"분석 결과: {len(results)} 개의 결과가 제공되었습니다."
    )

    # 2. RAG 컨텍스트
    if rag_context:
        builder.add_rag_context(rag_context)

    # 3. 인사이트 생성 지침
    builder.add_section(
        "인사이트 생성 지침",
        """
분석 결과를 바탕으로 다음 정보를 생성하세요:

1. summary (str): 전체 인사이트 요약 (2-3 문장)
2. detailed_insights (list): 상세 인사이트
   - category: 인사이트 카테고리
   - finding: 발견 사항
   - confidence: 신뢰도 (0.0-1.0)
   - evidence: 근거 리스트
3. recommendations (list): 추천 사항
   - action: 수행할 작업
   - priority: 우선순위 (high/medium/low)
   - expected_impact: 예상 효과
   - implementation_steps: 구현 단계
4. confidence_score (float): 전체 신뢰도 점수 (0.0-1.0)

JSON 형식으로 응답하세요.
        """
    )

    return builder.build()


def build_column_detection_prompt(
    data: pd.DataFrame,
    user_provided_date_column: Optional[str] = None,
    user_provided_target_column: Optional[str] = None
) -> str:
    """
    시계열 컬럼 자동 탐지용 프롬프트

    Args:
        data: 데이터프레임
        user_provided_date_column: 사용자 제공 날짜 컬럼 (선택)
        user_provided_target_column: 사용자 제공 타겟 컬럼 (선택)

    Returns:
        LLM 프롬프트 문자열
    """
    builder = PromptBuilder()

    # 1. 데이터 정보
    builder.add_section(
        "데이터 정보",
        f"""
총 컬럼 수: {len(data.columns)}
총 행 수: {len(data)}
        """.strip()
    )

    # 2. 컬럼 정보
    column_info = []
    for col in data.columns:
        dtype = str(data[col].dtype)
        sample_values = data[col].head(3).tolist()
        null_count = data[col].isnull().sum()
        column_info.append(
            f"- {col} (dtype: {dtype}, null: {null_count}, 샘플: {sample_values})"
        )

    builder.add_list("컬럼 상세 정보", column_info)

    # 3. 사용자 제공 정보
    if user_provided_date_column or user_provided_target_column:
        user_info = []
        if user_provided_date_column:
            user_info.append(f"날짜 컬럼: {user_provided_date_column}")
        if user_provided_target_column:
            user_info.append(f"타겟 컬럼: {user_provided_target_column}")
        builder.add_list("사용자 제공 정보", user_info)

    # 4. 탐지 지침
    builder.add_section(
        "컬럼 탐지 지침",
        """
시계열 데이터 분석에 필요한 핵심 컬럼을 탐지하세요:

1. date_column: 날짜/시간 정보를 담고 있는 컬럼
   - 날짜 형식 (YYYY-MM-DD, timestamp 등)
   - 순차적으로 증가하는 패턴
   - 컬럼명에 'date', 'time', 'timestamp' 포함 가능

2. target_column: 예측/분석 대상이 되는 수치형 컬럼
   - 연속적인 수치 데이터
   - 비즈니스 관점에서 중요한 지표
   - 컬럼명에 'value', 'amount', 'price', 'sales' 등 포함 가능

사용자가 제공한 정보를 우선시하되, 제공되지 않은 경우 자동으로 탐지하세요.

JSON 형식으로 응답:
{
    "date_column": "컬럼명",
    "target_column": "컬럼명",
    "confidence": 0.95,
    "reasoning": "탐지 근거 설명"
}
        """
    )

    return builder.build()


def summarize_rag_context(rag_context: Optional[List[Dict[str, Any]]]) -> str:
    """
    RAG 컨텍스트 요약

    Args:
        rag_context: RAG 검색 결과 리스트

    Returns:
        요약된 컨텍스트 문자열
    """
    if not rag_context:
        return "유사한 사례가 없습니다."

    summaries = []
    for idx, result in enumerate(rag_context, 1):
        similarity = result.get('similarity_score', 0.0)
        summary = result.get('summary', result.get('document', ''))
        summaries.append(f"{idx}. [유사도: {similarity:.2f}] {summary[:100]}...")

    return "\n".join(summaries)
