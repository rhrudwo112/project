"""
권한 검증 유틸리티 모듈
데이터셋 및 리소스 접근 권한을 검증합니다.
"""

from typing import Optional
from fastapi import HTTPException, status

from ..models.schemas import Dataset


async def verify_dataset_access(
    firebase_service,
    dataset_id: str,
    user_id: str,
    action: str = "접근"
) -> Dataset:
    """
    데이터셋 접근 권한 검증

    사용자가 특정 데이터셋에 대한 접근 권한이 있는지 확인합니다.
    데이터셋이 존재하지 않거나 권한이 없는 경우 HTTPException을 발생시킵니다.

    Args:
        firebase_service: Firebase 서비스 인스턴스
        dataset_id: 데이터셋 ID
        user_id: 사용자 ID
        action: 수행하려는 작업 이름 (에러 메시지용, 기본값: "접근")

    Returns:
        Dataset: 검증된 데이터셋 객체

    Raises:
        HTTPException: 데이터셋이 없거나 권한이 없는 경우

    Example:
        ```python
        # 기존 방식 (중복)
        dataset = await firebase_service.get_dataset(dataset_id)
        if not dataset:
            raise HTTPException(404, "데이터셋을 찾을 수 없습니다")
        if dataset.user_id != user_id:
            raise HTTPException(403, "권한이 없습니다")

        # 새로운 방식 (통합)
        dataset = await verify_dataset_access(
            firebase_service, dataset_id, user_id, "삭제"
        )
        ```
    """
    # 데이터셋 조회
    dataset = await firebase_service.get_dataset(dataset_id)

    # 데이터셋 존재 여부 확인
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"데이터셋을 찾을 수 없습니다 (ID: {dataset_id})"
        )

    # 소유자 확인
    if dataset.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"데이터셋 {action} 권한이 없습니다"
        )

    return dataset


async def verify_model_access(
    firebase_service,
    model_id: str,
    user_id: str,
    action: str = "접근"
):
    """
    Fine-tuned 모델 접근 권한 검증

    사용자가 특정 모델에 대한 접근 권한이 있는지 확인합니다.

    Args:
        firebase_service: Firebase 서비스 인스턴스
        model_id: 모델 ID
        user_id: 사용자 ID
        action: 수행하려는 작업 이름 (에러 메시지용)

    Returns:
        FineTunedModel: 검증된 모델 객체

    Raises:
        HTTPException: 모델이 없거나 권한이 없는 경우
    """
    # 모델 조회
    model = await firebase_service.get_finetuned_model(model_id)

    # 모델 존재 여부 확인
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"모델을 찾을 수 없습니다 (ID: {model_id})"
        )

    # 소유자 확인
    if model.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"모델 {action} 권한이 없습니다"
        )

    return model


async def verify_preprocessing_pipeline_access(
    firebase_service,
    pipeline_id: str,
    user_id: str,
    action: str = "접근"
):
    """
    전처리 파이프라인 접근 권한 검증

    사용자가 특정 전처리 파이프라인에 대한 접근 권한이 있는지 확인합니다.

    Args:
        firebase_service: Firebase 서비스 인스턴스
        pipeline_id: 파이프라인 ID
        user_id: 사용자 ID
        action: 수행하려는 작업 이름 (에러 메시지용)

    Returns:
        PreprocessingPipeline: 검증된 파이프라인 객체

    Raises:
        HTTPException: 파이프라인이 없거나 권한이 없는 경우
    """
    # 파이프라인 조회
    pipeline = await firebase_service.get_preprocessing_pipeline(pipeline_id)

    # 파이프라인 존재 여부 확인
    if not pipeline:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"전처리 파이프라인을 찾을 수 없습니다 (ID: {pipeline_id})"
        )

    # 소유자 확인
    if pipeline.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"전처리 파이프라인 {action} 권한이 없습니다"
        )

    return pipeline


def require_admin(user_id: str, admin_ids: Optional[list] = None):
    """
    관리자 권한 확인

    사용자가 관리자인지 확인합니다.

    Args:
        user_id: 사용자 ID
        admin_ids: 관리자 ID 목록 (None인 경우 환경 변수에서 로드)

    Raises:
        HTTPException: 관리자가 아닌 경우
    """
    if admin_ids is None:
        # 기본 관리자 ID 목록 (환경 변수에서 로드할 수 있음)
        admin_ids = []

    if user_id not in admin_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="관리자 권한이 필요합니다"
        )


async def verify_resource_ownership(
    firebase_service,
    resource_type: str,
    resource_id: str,
    user_id: str,
    action: str = "접근"
):
    """
    범용 리소스 소유권 검증

    다양한 리소스 타입에 대한 소유권을 검증합니다.

    Args:
        firebase_service: Firebase 서비스 인스턴스
        resource_type: 리소스 타입 ("dataset", "model", "pipeline" 등)
        resource_id: 리소스 ID
        user_id: 사용자 ID
        action: 수행하려는 작업 이름

    Returns:
        검증된 리소스 객체

    Raises:
        HTTPException: 리소스가 없거나 권한이 없는 경우
    """
    if resource_type == "dataset":
        return await verify_dataset_access(firebase_service, resource_id, user_id, action)
    elif resource_type == "model":
        return await verify_model_access(firebase_service, resource_id, user_id, action)
    elif resource_type == "pipeline":
        return await verify_preprocessing_pipeline_access(firebase_service, resource_id, user_id, action)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"알 수 없는 리소스 타입: {resource_type}"
        )
