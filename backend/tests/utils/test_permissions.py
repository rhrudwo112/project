"""
권한 검증 유틸리티 테스트
app/utils/permissions.py 모듈의 권한 검증 함수들을 테스트합니다.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from fastapi import HTTPException

from app.utils.permissions import (
    verify_dataset_access,
    verify_model_access,
    verify_preprocessing_pipeline_access,
    require_admin,
    verify_resource_ownership
)
from app.models.schemas import Dataset, DatasetMetadata, DatasetStatistics, DatasetStatus


class TestVerifyDatasetAccess:
    """데이터셋 접근 권한 검증 테스트"""

    @pytest.fixture
    def mock_firebase_service(self):
        """Mock Firebase 서비스"""
        service = AsyncMock()
        return service

    @pytest.fixture
    def sample_dataset(self):
        """샘플 데이터셋"""
        return Dataset(
            dataset_id="test_dataset_123",
            user_id="user_123",
            file_url="http://example.com/test.csv",
            metadata=DatasetMetadata(
                name="Test Dataset",
                domain="finance",
                frequency="daily",
                columns=["date", "value"]
            ),
            statistics=DatasetStatistics(
                row_count=100,
                column_count=2,
                missing_ratio=0.0
            ),
            status=DatasetStatus.READY
        )

    @pytest.mark.asyncio
    async def test_verify_dataset_access_success(self, mock_firebase_service, sample_dataset):
        """정상적인 권한 검증 테스트"""
        # Arrange
        mock_firebase_service.get_dataset.return_value = sample_dataset
        dataset_id = "test_dataset_123"
        user_id = "user_123"

        # Act
        result = await verify_dataset_access(
            firebase_service=mock_firebase_service,
            dataset_id=dataset_id,
            user_id=user_id
        )

        # Assert
        assert result is not None
        assert result.dataset_id == dataset_id
        assert result.user_id == user_id
        mock_firebase_service.get_dataset.assert_called_once_with(dataset_id)

    @pytest.mark.asyncio
    async def test_verify_dataset_access_not_found(self, mock_firebase_service):
        """데이터셋이 존재하지 않을 때 404 예외 발생 테스트"""
        # Arrange
        mock_firebase_service.get_dataset.return_value = None
        dataset_id = "nonexistent_dataset"
        user_id = "user_123"

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await verify_dataset_access(
                firebase_service=mock_firebase_service,
                dataset_id=dataset_id,
                user_id=user_id
            )

        assert exc_info.value.status_code == 404
        assert "찾을 수 없습니다" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_verify_dataset_access_forbidden(self, mock_firebase_service, sample_dataset):
        """권한이 없을 때 403 예외 발생 테스트"""
        # Arrange
        mock_firebase_service.get_dataset.return_value = sample_dataset
        dataset_id = "test_dataset_123"
        different_user_id = "different_user_456"

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await verify_dataset_access(
                firebase_service=mock_firebase_service,
                dataset_id=dataset_id,
                user_id=different_user_id
            )

        assert exc_info.value.status_code == 403
        assert "권한이 없습니다" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_verify_dataset_access_custom_action(self, mock_firebase_service, sample_dataset):
        """커스텀 action 메시지 테스트"""
        # Arrange
        mock_firebase_service.get_dataset.return_value = sample_dataset
        dataset_id = "test_dataset_123"
        different_user_id = "different_user_456"

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await verify_dataset_access(
                firebase_service=mock_firebase_service,
                dataset_id=dataset_id,
                user_id=different_user_id,
                action="삭제"
            )

        assert exc_info.value.status_code == 403
        assert "삭제 권한이 없습니다" in exc_info.value.detail


class TestVerifyModelAccess:
    """모델 접근 권한 검증 테스트"""

    @pytest.fixture
    def mock_firebase_service(self):
        """Mock Firebase 서비스"""
        service = AsyncMock()
        return service

    @pytest.fixture
    def sample_model(self):
        """샘플 Fine-tuned 모델"""
        model = Mock()
        model.model_id = "model_123"
        model.user_id = "user_123"
        return model

    @pytest.mark.asyncio
    async def test_verify_model_access_success(self, mock_firebase_service, sample_model):
        """정상적인 모델 권한 검증 테스트"""
        # Arrange
        mock_firebase_service.get_finetuned_model.return_value = sample_model
        model_id = "model_123"
        user_id = "user_123"

        # Act
        result = await verify_model_access(
            firebase_service=mock_firebase_service,
            model_id=model_id,
            user_id=user_id
        )

        # Assert
        assert result is not None
        assert result.model_id == model_id
        mock_firebase_service.get_finetuned_model.assert_called_once_with(model_id)

    @pytest.mark.asyncio
    async def test_verify_model_access_not_found(self, mock_firebase_service):
        """모델이 존재하지 않을 때 404 예외 발생 테스트"""
        # Arrange
        mock_firebase_service.get_finetuned_model.return_value = None
        model_id = "nonexistent_model"
        user_id = "user_123"

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await verify_model_access(
                firebase_service=mock_firebase_service,
                model_id=model_id,
                user_id=user_id
            )

        assert exc_info.value.status_code == 404
        assert "모델을 찾을 수 없습니다" in exc_info.value.detail


class TestVerifyPreprocessingPipelineAccess:
    """전처리 파이프라인 권한 검증 테스트"""

    @pytest.fixture
    def mock_firebase_service(self):
        """Mock Firebase 서비스"""
        service = AsyncMock()
        return service

    @pytest.fixture
    def sample_pipeline(self):
        """샘플 전처리 파이프라인"""
        pipeline = Mock()
        pipeline.pipeline_id = "pipeline_123"
        pipeline.user_id = "user_123"
        return pipeline

    @pytest.mark.asyncio
    async def test_verify_pipeline_access_success(self, mock_firebase_service, sample_pipeline):
        """정상적인 파이프라인 권한 검증 테스트"""
        # Arrange
        mock_firebase_service.get_preprocessing_pipeline.return_value = sample_pipeline
        pipeline_id = "pipeline_123"
        user_id = "user_123"

        # Act
        result = await verify_preprocessing_pipeline_access(
            firebase_service=mock_firebase_service,
            pipeline_id=pipeline_id,
            user_id=user_id
        )

        # Assert
        assert result is not None
        assert result.pipeline_id == pipeline_id
        mock_firebase_service.get_preprocessing_pipeline.assert_called_once_with(pipeline_id)

    @pytest.mark.asyncio
    async def test_verify_pipeline_access_forbidden(self, mock_firebase_service, sample_pipeline):
        """권한이 없을 때 403 예외 발생 테스트"""
        # Arrange
        mock_firebase_service.get_preprocessing_pipeline.return_value = sample_pipeline
        pipeline_id = "pipeline_123"
        different_user_id = "different_user_456"

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await verify_preprocessing_pipeline_access(
                firebase_service=mock_firebase_service,
                pipeline_id=pipeline_id,
                user_id=different_user_id
            )

        assert exc_info.value.status_code == 403
        assert "권한이 없습니다" in exc_info.value.detail


class TestRequireAdmin:
    """관리자 권한 확인 테스트"""

    def test_require_admin_success(self):
        """관리자 권한 확인 성공 테스트"""
        # Arrange
        admin_ids = ["admin_1", "admin_2"]
        user_id = "admin_1"

        # Act & Assert (예외가 발생하지 않아야 함)
        try:
            require_admin(user_id, admin_ids)
        except HTTPException:
            pytest.fail("관리자 권한이 있는데도 HTTPException이 발생했습니다")

    def test_require_admin_forbidden(self):
        """관리자가 아닐 때 403 예외 발생 테스트"""
        # Arrange
        admin_ids = ["admin_1", "admin_2"]
        user_id = "normal_user_123"

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            require_admin(user_id, admin_ids)

        assert exc_info.value.status_code == 403
        assert "관리자 권한이 필요합니다" in exc_info.value.detail

    def test_require_admin_empty_list(self):
        """빈 관리자 목록일 때 모두 권한 없음"""
        # Arrange
        admin_ids = []
        user_id = "any_user"

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            require_admin(user_id, admin_ids)

        assert exc_info.value.status_code == 403


class TestVerifyResourceOwnership:
    """범용 리소스 소유권 검증 테스트"""

    @pytest.fixture
    def mock_firebase_service(self):
        """Mock Firebase 서비스"""
        service = AsyncMock()
        return service

    @pytest.fixture
    def sample_dataset(self):
        """샘플 데이터셋"""
        return Dataset(
            dataset_id="test_dataset_123",
            user_id="user_123",
            file_url="http://example.com/test.csv",
            metadata=DatasetMetadata(
                name="Test Dataset",
                domain="finance",
                frequency="daily",
                columns=["date", "value"]
            ),
            statistics=DatasetStatistics(
                row_count=100,
                column_count=2,
                missing_ratio=0.0
            ),
            status=DatasetStatus.READY
        )

    @pytest.mark.asyncio
    async def test_verify_resource_dataset(self, mock_firebase_service, sample_dataset):
        """dataset 리소스 타입 검증 테스트"""
        # Arrange
        mock_firebase_service.get_dataset.return_value = sample_dataset

        # Act
        result = await verify_resource_ownership(
            firebase_service=mock_firebase_service,
            resource_type="dataset",
            resource_id="test_dataset_123",
            user_id="user_123"
        )

        # Assert
        assert result is not None
        assert result.dataset_id == "test_dataset_123"

    @pytest.mark.asyncio
    async def test_verify_resource_invalid_type(self, mock_firebase_service):
        """지원하지 않는 리소스 타입 테스트"""
        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await verify_resource_ownership(
                firebase_service=mock_firebase_service,
                resource_type="invalid_type",
                resource_id="some_id",
                user_id="user_123"
            )

        assert exc_info.value.status_code == 400
        assert "알 수 없는 리소스 타입" in exc_info.value.detail
