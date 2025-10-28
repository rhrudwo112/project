"""
프롬프트 빌더 유틸리티 테스트
app/utils/prompt_builder.py 모듈의 프롬프트 생성 함수들을 테스트합니다.
"""

import pytest
import pandas as pd
from typing import Dict, Any, List

from app.utils.prompt_builder import (
    PromptBuilder,
    build_analysis_prompt,
    build_preprocessing_prompt,
    build_insight_prompt,
    build_column_detection_prompt,
    summarize_rag_context
)


class TestPromptBuilder:
    """PromptBuilder 클래스 테스트"""

    def test_builder_initialization(self):
        """빌더 초기화 테스트"""
        # Act
        builder = PromptBuilder()

        # Assert
        assert builder.sections == []

    def test_add_section(self):
        """섹션 추가 테스트"""
        # Arrange
        builder = PromptBuilder()

        # Act
        result = builder.add_section("테스트 제목", "테스트 내용")

        # Assert
        assert result is builder  # 메서드 체이닝
        assert len(builder.sections) == 1
        assert "## 테스트 제목" in builder.sections[0]
        assert "테스트 내용" in builder.sections[0]

    def test_add_list(self):
        """리스트 섹션 추가 테스트"""
        # Arrange
        builder = PromptBuilder()
        items = ["항목 1", "항목 2", "항목 3"]

        # Act
        result = builder.add_list("목록 제목", items)

        # Assert
        assert result is builder
        assert len(builder.sections) == 1
        assert "- 항목 1" in builder.sections[0]
        assert "- 항목 2" in builder.sections[0]

    def test_add_data_summary(self):
        """데이터프레임 요약 추가 테스트"""
        # Arrange
        builder = PromptBuilder()
        df = pd.DataFrame({
            "date": ["2024-01-01", "2024-01-02"],
            "value": [100, 200]
        })

        # Act
        result = builder.add_data_summary(df, max_rows=5)

        # Assert
        assert result is builder
        assert len(builder.sections) == 1
        assert "2 행 x 2 열" in builder.sections[0]
        assert "date, value" in builder.sections[0]

    def test_add_rag_context(self):
        """RAG 컨텍스트 추가 테스트"""
        # Arrange
        builder = PromptBuilder()
        rag_results = [
            {"similarity_score": 0.95, "summary": "유사 사례 1"},
            {"similarity_score": 0.85, "summary": "유사 사례 2"}
        ]

        # Act
        result = builder.add_rag_context(rag_results)

        # Assert
        assert result is builder
        assert len(builder.sections) == 1
        assert "유사도: 0.95" in builder.sections[0]

    def test_add_rag_context_empty(self):
        """빈 RAG 컨텍스트 추가 시 섹션 추가 안됨 테스트"""
        # Arrange
        builder = PromptBuilder()

        # Act
        result = builder.add_rag_context([])

        # Assert
        assert len(builder.sections) == 0

    def test_build(self):
        """최종 프롬프트 생성 테스트"""
        # Arrange
        builder = PromptBuilder()
        builder.add_section("섹션 1", "내용 1")
        builder.add_section("섹션 2", "내용 2")

        # Act
        result = builder.build()

        # Assert
        assert "## 섹션 1" in result
        assert "## 섹션 2" in result
        assert result.count("\n\n") >= 1  # 섹션 간 구분

    def test_method_chaining(self):
        """메서드 체이닝 테스트"""
        # Arrange & Act
        result = (PromptBuilder()
                  .add_section("제목 1", "내용 1")
                  .add_list("목록", ["항목 1", "항목 2"])
                  .build())

        # Assert
        assert "## 제목 1" in result
        assert "## 목록" in result
        assert "- 항목 1" in result


class TestBuildAnalysisPrompt:
    """분석 프롬프트 생성 테스트"""

    @pytest.fixture
    def sample_data(self):
        """샘플 데이터프레임"""
        return pd.DataFrame({
            "date": pd.date_range("2024-01-01", periods=10),
            "value": range(10)
        })

    @pytest.fixture
    def sample_context(self):
        """샘플 분석 컨텍스트"""
        return {
            "name": "테스트 데이터셋",
            "domain": "finance",
            "analysis_type": "forecasting"
        }

    def test_build_analysis_prompt_basic(self, sample_data, sample_context):
        """기본 분석 프롬프트 생성 테스트"""
        # Act
        result = build_analysis_prompt(sample_data, sample_context)

        # Assert
        assert "## 분석 요청" in result
        assert "## 데이터 정보" in result
        assert "## 분석 지침" in result
        assert "테스트 데이터셋" in result
        assert "finance" in result

    def test_build_analysis_prompt_with_rag(self, sample_data, sample_context):
        """RAG 컨텍스트를 포함한 분석 프롬프트 생성 테스트"""
        # Arrange
        rag_context = [
            {"similarity_score": 0.9, "summary": "유사 사례"}
        ]

        # Act
        result = build_analysis_prompt(sample_data, sample_context, rag_context)

        # Assert
        assert "## 유사 사례 (RAG 참조)" in result
        assert "유사도: 0.90" in result

    def test_build_analysis_prompt_without_rag(self, sample_data, sample_context):
        """RAG 컨텍스트 없이 분석 프롬프트 생성 테스트"""
        # Act
        result = build_analysis_prompt(sample_data, sample_context, None)

        # Assert
        assert "## 유사 사례" not in result


class TestBuildPreprocessingPrompt:
    """전처리 프롬프트 생성 테스트"""

    @pytest.fixture
    def sample_characteristics(self):
        """샘플 데이터 특성"""
        return {
            "shape": (1000, 5),
            "missing_ratio": 0.15,
            "domain": "energy",
            "frequency": "hourly"
        }

    def test_build_preprocessing_prompt(self, sample_characteristics):
        """전처리 프롬프트 생성 테스트"""
        # Arrange
        analysis_goal = "시계열 예측 모델 학습"

        # Act
        result = build_preprocessing_prompt(sample_characteristics, analysis_goal)

        # Assert
        assert "## 데이터 특성" in result
        assert "## 분석 목표" in result
        assert "## 전처리 시나리오 제안 지침" in result
        assert "1000 행 x 5 열" in result
        assert "15.00%" in result
        assert "energy" in result

    def test_preprocessing_prompt_scenario_structure(self, sample_characteristics):
        """전처리 프롬프트에 시나리오 구조 포함 확인"""
        # Act
        result = build_preprocessing_prompt(sample_characteristics, "테스트 목표")

        # Assert
        assert "scenarios" in result
        assert "pipeline" in result
        assert "confidence_score" in result


class TestBuildInsightPrompt:
    """인사이트 프롬프트 생성 테스트"""

    @pytest.fixture
    def sample_results(self):
        """샘플 분석 결과"""
        return {
            "metric_1": 0.95,
            "metric_2": 0.85
        }

    def test_build_insight_prompt_basic(self, sample_results):
        """기본 인사이트 프롬프트 생성 테스트"""
        # Act
        result = build_insight_prompt(sample_results)

        # Assert
        assert "## 분석 결과" in result
        assert "## 인사이트 생성 지침" in result
        assert "summary" in result
        assert "detailed_insights" in result
        assert "recommendations" in result

    def test_build_insight_prompt_with_rag(self, sample_results):
        """RAG 컨텍스트를 포함한 인사이트 프롬프트 생성 테스트"""
        # Arrange
        rag_context = [
            {"similarity_score": 0.88, "summary": "과거 유사 분석"}
        ]

        # Act
        result = build_insight_prompt(sample_results, rag_context)

        # Assert
        assert "## 유사 사례 (RAG 참조)" in result
        assert "유사도: 0.88" in result


class TestBuildColumnDetectionPrompt:
    """컬럼 탐지 프롬프트 생성 테스트"""

    @pytest.fixture
    def sample_data(self):
        """샘플 데이터"""
        return pd.DataFrame({
            "timestamp": pd.date_range("2024-01-01", periods=5),
            "price": [100, 102, 98, 105, 103],
            "volume": [1000, 1200, 950, 1100, 1050]
        })

    def test_build_column_detection_prompt_basic(self, sample_data):
        """기본 컬럼 탐지 프롬프트 생성 테스트"""
        # Act
        result = build_column_detection_prompt(sample_data)

        # Assert
        assert "## 데이터 정보" in result
        assert "## 컬럼 상세 정보" in result
        assert "## 컬럼 탐지 지침" in result
        assert "총 컬럼 수: 3" in result
        assert "총 행 수: 5" in result

    def test_build_column_detection_with_user_input(self, sample_data):
        """사용자 입력 컬럼이 있는 경우 탐지 프롬프트 생성 테스트"""
        # Act
        result = build_column_detection_prompt(
            sample_data,
            user_provided_date_column="timestamp",
            user_provided_target_column="price"
        )

        # Assert
        assert "## 사용자 제공 정보" in result
        assert "날짜 컬럼: timestamp" in result
        assert "타겟 컬럼: price" in result

    def test_column_detection_includes_samples(self, sample_data):
        """컬럼 샘플 값이 포함되는지 테스트"""
        # Act
        result = build_column_detection_prompt(sample_data)

        # Assert
        assert "timestamp" in result
        assert "price" in result
        assert "샘플:" in result


class TestSummarizeRagContext:
    """RAG 컨텍스트 요약 테스트"""

    def test_summarize_rag_context_with_data(self):
        """RAG 컨텍스트가 있을 때 요약 테스트"""
        # Arrange
        rag_context = [
            {"similarity_score": 0.95, "summary": "첫 번째 유사 사례입니다. " * 10},
            {"similarity_score": 0.85, "summary": "두 번째 유사 사례입니다. " * 10}
        ]

        # Act
        result = summarize_rag_context(rag_context)

        # Assert
        assert "1." in result
        assert "2." in result
        assert "유사도: 0.95" in result
        assert "유사도: 0.85" in result

    def test_summarize_rag_context_empty(self):
        """RAG 컨텍스트가 없을 때 요약 테스트"""
        # Act
        result = summarize_rag_context([])

        # Assert
        assert "유사한 사례가 없습니다" in result

    def test_summarize_rag_context_none(self):
        """RAG 컨텍스트가 None일 때 요약 테스트"""
        # Act
        result = summarize_rag_context(None)

        # Assert
        assert "유사한 사례가 없습니다" in result

    def test_summarize_truncates_long_summary(self):
        """긴 요약은 100자로 잘리는지 테스트"""
        # Arrange
        long_summary = "A" * 200
        rag_context = [
            {"similarity_score": 0.9, "summary": long_summary}
        ]

        # Act
        result = summarize_rag_context(rag_context)

        # Assert
        # 100자 + "..." = 103자 정도
        assert len(result.split("\n")[0]) < 120

    def test_summarize_uses_document_if_no_summary(self):
        """summary가 없고 document만 있는 경우 테스트"""
        # Arrange
        rag_context = [
            {"similarity_score": 0.9, "document": "문서 내용입니다"}
        ]

        # Act
        result = summarize_rag_context(rag_context)

        # Assert
        assert "문서 내용입니다" in result
