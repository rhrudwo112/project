"""
파이프라인 헬퍼 유틸리티 테스트
app/utils/pipeline_helpers.py 모듈의 파이프라인 관련 함수들을 테스트합니다.
"""

import pytest
from unittest.mock import AsyncMock
from fastapi import HTTPException

from app.utils.pipeline_helpers import (
    get_filtered_pipelines,
    validate_pipeline_steps,
    get_pipeline_summary,
    merge_pipeline_configs,
    count_pipeline_steps_by_type
)


class TestGetFilteredPipelines:
    """파이프라인 필터링 함수 테스트"""

    @pytest.fixture
    def mock_firebase_service(self):
        """Mock Firebase 서비스"""
        service = AsyncMock()
        return service

    @pytest.fixture
    def sample_pipelines(self):
        """샘플 파이프라인 데이터"""
        return [
            {"pipeline_id": "pipe_1", "name": "기본 전처리"},
            {"pipeline_id": "pipe_2", "name": "고급 전처리"},
            {"pipeline_id": "pipe_3", "name": "간단 전처리"}
        ]

    @pytest.mark.asyncio
    async def test_filter_single_pipeline(self, mock_firebase_service, sample_pipelines):
        """단일 파이프라인 필터링 테스트"""
        # Arrange
        mock_firebase_service.get_user_preprocessing_pipelines.return_value = sample_pipelines
        user_id = "user_123"
        pipeline_ids = ["pipe_2"]

        # Act
        result = await get_filtered_pipelines(mock_firebase_service, user_id, pipeline_ids)

        # Assert
        assert len(result) == 1
        assert result[0]["pipeline_id"] == "pipe_2"
        assert result[0]["name"] == "고급 전처리"

    @pytest.mark.asyncio
    async def test_filter_multiple_pipelines(self, mock_firebase_service, sample_pipelines):
        """다중 파이프라인 필터링 테스트"""
        # Arrange
        mock_firebase_service.get_user_preprocessing_pipelines.return_value = sample_pipelines
        user_id = "user_123"
        pipeline_ids = ["pipe_1", "pipe_3"]

        # Act
        result = await get_filtered_pipelines(mock_firebase_service, user_id, pipeline_ids)

        # Assert
        assert len(result) == 2
        assert result[0]["pipeline_id"] == "pipe_1"
        assert result[1]["pipeline_id"] == "pipe_3"

    @pytest.mark.asyncio
    async def test_filter_nonexistent_pipeline(self, mock_firebase_service, sample_pipelines):
        """존재하지 않는 파이프라인 필터링 시 404 예외 테스트"""
        # Arrange
        mock_firebase_service.get_user_preprocessing_pipelines.return_value = sample_pipelines
        user_id = "user_123"
        pipeline_ids = ["nonexistent_pipe"]

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await get_filtered_pipelines(mock_firebase_service, user_id, pipeline_ids)

        assert exc_info.value.status_code == 404
        assert "전처리 파이프라인을 찾을 수 없습니다" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_filter_empty_list(self, mock_firebase_service):
        """빈 파이프라인 목록에서 필터링 시 404 예외 테스트"""
        # Arrange
        mock_firebase_service.get_user_preprocessing_pipelines.return_value = []
        user_id = "user_123"
        pipeline_ids = ["pipe_1"]

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await get_filtered_pipelines(mock_firebase_service, user_id, pipeline_ids)

        assert exc_info.value.status_code == 404


class TestValidatePipelineSteps:
    """파이프라인 단계 유효성 검증 테스트"""

    def test_valid_pipeline(self):
        """유효한 파이프라인 검증 테스트"""
        # Arrange
        pipeline = [
            {"step": "impute_missing", "method": "forward_fill"},
            {"step": "normalize", "method": "min_max"}
        ]

        # Act
        result = validate_pipeline_steps(pipeline)

        # Assert
        assert result is True

    def test_valid_pipeline_all_steps(self):
        """모든 유효한 단계를 포함한 파이프라인 테스트"""
        # Arrange
        pipeline = [
            {"step": "impute_missing"},
            {"step": "remove_outliers"},
            {"step": "normalize"},
            {"step": "standardize"},
            {"step": "detect_outliers"},
            {"step": "resample"}
        ]

        # Act
        result = validate_pipeline_steps(pipeline)

        # Assert
        assert result is True

    def test_invalid_step_type(self):
        """잘못된 단계 타입 검증 테스트"""
        # Arrange
        pipeline = [
            {"step": "invalid_step", "method": "some_method"}
        ]

        # Act
        result = validate_pipeline_steps(pipeline)

        # Assert
        assert result is False

    def test_missing_step_key(self):
        """step 키가 없는 경우 검증 테스트"""
        # Arrange
        pipeline = [
            {"method": "forward_fill"}  # 'step' 키 누락
        ]

        # Act
        result = validate_pipeline_steps(pipeline)

        # Assert
        assert result is False

    def test_non_dict_step(self):
        """딕셔너리가 아닌 단계가 포함된 경우 검증 테스트"""
        # Arrange
        pipeline = [
            "invalid_step_format",
            {"step": "normalize"}
        ]

        # Act
        result = validate_pipeline_steps(pipeline)

        # Assert
        assert result is False

    def test_empty_pipeline(self):
        """빈 파이프라인 검증 테스트"""
        # Arrange
        pipeline = []

        # Act
        result = validate_pipeline_steps(pipeline)

        # Assert
        assert result is True


class TestGetPipelineSummary:
    """파이프라인 요약 문자열 생성 테스트"""

    def test_summary_with_methods(self):
        """메서드가 포함된 파이프라인 요약 테스트"""
        # Arrange
        pipeline = [
            {"step": "impute_missing", "method": "forward_fill"},
            {"step": "normalize", "method": "min_max"}
        ]

        # Act
        result = get_pipeline_summary(pipeline)

        # Assert
        assert "결측치 처리 (forward_fill)" in result
        assert "정규화 (min_max)" in result
        assert "→" in result

    def test_summary_without_methods(self):
        """메서드가 없는 파이프라인 요약 테스트"""
        # Arrange
        pipeline = [
            {"step": "impute_missing"},
            {"step": "normalize"}
        ]

        # Act
        result = get_pipeline_summary(pipeline)

        # Assert
        assert "결측치 처리" in result
        assert "정규화" in result
        # 메서드 정보는 포함되지 않음
        assert "(forward_fill)" not in result

    def test_summary_unknown_step(self):
        """알 수 없는 단계가 포함된 경우 테스트"""
        # Arrange
        pipeline = [
            {"step": "unknown_step", "method": "test"}
        ]

        # Act
        result = get_pipeline_summary(pipeline)

        # Assert
        # 알 수 없는 단계는 step 이름 그대로 표시
        assert "unknown_step" in result

    def test_summary_order_preserved(self):
        """파이프라인 순서가 유지되는지 테스트"""
        # Arrange
        pipeline = [
            {"step": "impute_missing", "method": "forward_fill"},
            {"step": "remove_outliers", "method": "iqr"},
            {"step": "normalize", "method": "min_max"}
        ]

        # Act
        result = get_pipeline_summary(pipeline)

        # Assert
        steps = result.split(" → ")
        assert len(steps) == 3
        assert "결측치 처리" in steps[0]
        assert "이상치 제거" in steps[1]
        assert "정규화" in steps[2]


class TestMergePipelineConfigs:
    """파이프라인 설정 병합 테스트"""

    def test_merge_basic_configs(self):
        """기본 설정 병합 테스트"""
        # Arrange
        default_config = {"method": "forward_fill", "limit": 10}
        user_config = {"limit": 20}

        # Act
        result = merge_pipeline_configs(default_config, user_config)

        # Assert
        assert result["method"] == "forward_fill"
        assert result["limit"] == 20

    def test_merge_user_overrides_default(self):
        """사용자 설정이 기본 설정을 덮어쓰는지 테스트"""
        # Arrange
        default_config = {"a": 1, "b": 2, "c": 3}
        user_config = {"b": 99, "c": 88}

        # Act
        result = merge_pipeline_configs(default_config, user_config)

        # Assert
        assert result["a"] == 1
        assert result["b"] == 99
        assert result["c"] == 88

    def test_merge_empty_user_config(self):
        """빈 사용자 설정 병합 테스트"""
        # Arrange
        default_config = {"method": "mean", "limit": 5}
        user_config = {}

        # Act
        result = merge_pipeline_configs(default_config, user_config)

        # Assert
        assert result == default_config

    def test_merge_new_keys_in_user_config(self):
        """사용자 설정에 새로운 키가 있는 경우 테스트"""
        # Arrange
        default_config = {"method": "mean"}
        user_config = {"method": "median", "new_param": "value"}

        # Act
        result = merge_pipeline_configs(default_config, user_config)

        # Assert
        assert result["method"] == "median"
        assert result["new_param"] == "value"

    def test_merge_does_not_modify_original(self):
        """병합이 원본 설정을 수정하지 않는지 테스트"""
        # Arrange
        default_config = {"a": 1, "b": 2}
        user_config = {"b": 99}

        # Act
        result = merge_pipeline_configs(default_config, user_config)

        # Assert
        assert default_config["b"] == 2  # 원본 변경되지 않음
        assert result["b"] == 99


class TestCountPipelineStepsByType:
    """파이프라인 단계 개수 세기 테스트"""

    def test_count_single_type(self):
        """단일 타입 개수 세기 테스트"""
        # Arrange
        pipeline = [
            {"step": "impute_missing", "method": "forward_fill"},
            {"step": "impute_missing", "method": "mean"}
        ]

        # Act
        result = count_pipeline_steps_by_type(pipeline)

        # Assert
        assert result["impute_missing"] == 2

    def test_count_multiple_types(self):
        """다중 타입 개수 세기 테스트"""
        # Arrange
        pipeline = [
            {"step": "impute_missing", "method": "forward_fill"},
            {"step": "impute_missing", "method": "mean"},
            {"step": "normalize", "method": "min_max"}
        ]

        # Act
        result = count_pipeline_steps_by_type(pipeline)

        # Assert
        assert result["impute_missing"] == 2
        assert result["normalize"] == 1

    def test_count_empty_pipeline(self):
        """빈 파이프라인 개수 세기 테스트"""
        # Arrange
        pipeline = []

        # Act
        result = count_pipeline_steps_by_type(pipeline)

        # Assert
        assert result == {}

    def test_count_unknown_step(self):
        """알 수 없는 단계도 카운트되는지 테스트"""
        # Arrange
        pipeline = [
            {"step": "unknown_step"},
            {"step": "unknown_step"},
            {"step": "normalize"}
        ]

        # Act
        result = count_pipeline_steps_by_type(pipeline)

        # Assert
        assert result["unknown_step"] == 2
        assert result["normalize"] == 1

    def test_count_missing_step_key(self):
        """step 키가 없는 경우 'Unknown'으로 카운트되는지 테스트"""
        # Arrange
        pipeline = [
            {"method": "test"},
            {"step": "normalize"}
        ]

        # Act
        result = count_pipeline_steps_by_type(pipeline)

        # Assert
        assert result["Unknown"] == 1
        assert result["normalize"] == 1
