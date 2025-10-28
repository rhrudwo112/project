"""
전처리 파이프라인 헬퍼 유틸리티
파이프라인 조회, 필터링 등의 공통 로직을 제공합니다.
"""

from typing import List, Dict, Any
from fastapi import HTTPException, status


async def get_filtered_pipelines(
    firebase_service,
    user_id: str,
    pipeline_ids: List[str]
) -> List[Dict[str, Any]]:
    """
    사용자의 파이프라인 중 지정된 ID에 해당하는 파이프라인만 필터링

    Args:
        firebase_service: Firebase 서비스 인스턴스
        user_id: 사용자 ID
        pipeline_ids: 선택할 파이프라인 ID 리스트

    Returns:
        필터링된 파이프라인 리스트

    Raises:
        HTTPException: 파이프라인을 찾을 수 없는 경우 (404)

    Example:
        ```python
        # 기존 방식 (중복)
        all_pipelines = await firebase_service.get_user_preprocessing_pipelines(user_id)
        selected = [p for p in all_pipelines if p.get('pipeline_id') in pipeline_ids]
        if not selected:
            raise HTTPException(404, "파이프라인을 찾을 수 없습니다")

        # 새로운 방식 (통합)
        selected = await get_filtered_pipelines(
            firebase_service, user_id, pipeline_ids
        )
        ```
    """
    # 사용자의 모든 파이프라인 조회
    all_pipelines = await firebase_service.get_user_preprocessing_pipelines(user_id)

    # 선택된 파이프라인만 필터링
    selected = [
        pipeline for pipeline in all_pipelines
        if pipeline.get('pipeline_id') in pipeline_ids
    ]

    # 선택된 파이프라인이 없으면 에러
    if not selected:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="선택한 전처리 파이프라인을 찾을 수 없습니다"
        )

    return selected


def validate_pipeline_steps(pipeline: List[Dict[str, Any]]) -> bool:
    """
    파이프라인 단계 유효성 검증

    Args:
        pipeline: 파이프라인 단계 리스트

    Returns:
        유효성 여부 (True/False)

    Example:
        ```python
        pipeline = [
            {"step": "impute_missing", "method": "forward_fill"},
            {"step": "normalize", "method": "min_max"}
        ]
        is_valid = validate_pipeline_steps(pipeline)
        ```
    """
    valid_steps = {
        "impute_missing",
        "remove_outliers",
        "normalize",
        "standardize",
        "detect_outliers",
        "resample"
    }

    for step in pipeline:
        if not isinstance(step, dict):
            return False
        if "step" not in step:
            return False
        if step["step"] not in valid_steps:
            return False

    return True


def get_pipeline_summary(pipeline: List[Dict[str, Any]]) -> str:
    """
    파이프라인 요약 문자열 생성

    Args:
        pipeline: 파이프라인 단계 리스트

    Returns:
        파이프라인 요약 (예: "결측치 처리 → 이상치 제거 → 정규화")

    Example:
        ```python
        pipeline = [
            {"step": "impute_missing", "method": "forward_fill"},
            {"step": "normalize", "method": "min_max"}
        ]
        summary = get_pipeline_summary(pipeline)
        # 결과: "결측치 처리 (forward_fill) → 정규화 (min_max)"
        ```
    """
    step_names = {
        "impute_missing": "결측치 처리",
        "remove_outliers": "이상치 제거",
        "normalize": "정규화",
        "standardize": "표준화",
        "detect_outliers": "이상치 탐지",
        "resample": "리샘플링"
    }

    steps = []
    for step in pipeline:
        step_type = step.get("step", "Unknown")
        method = step.get("method", "")
        step_name = step_names.get(step_type, step_type)

        if method:
            steps.append(f"{step_name} ({method})")
        else:
            steps.append(step_name)

    return " → ".join(steps)


def merge_pipeline_configs(
    default_config: Dict[str, Any],
    user_config: Dict[str, Any]
) -> Dict[str, Any]:
    """
    기본 파이프라인 설정과 사용자 설정을 병합

    Args:
        default_config: 기본 설정
        user_config: 사용자 설정

    Returns:
        병합된 설정 (사용자 설정이 기본 설정을 덮어씀)

    Example:
        ```python
        default = {"method": "forward_fill", "limit": 10}
        user = {"limit": 20}
        merged = merge_pipeline_configs(default, user)
        # 결과: {"method": "forward_fill", "limit": 20}
        ```
    """
    merged = default_config.copy()
    merged.update(user_config)
    return merged


def count_pipeline_steps_by_type(pipeline: List[Dict[str, Any]]) -> Dict[str, int]:
    """
    파이프라인 단계를 타입별로 개수 세기

    Args:
        pipeline: 파이프라인 단계 리스트

    Returns:
        타입별 개수 딕셔너리

    Example:
        ```python
        pipeline = [
            {"step": "impute_missing", "method": "forward_fill"},
            {"step": "impute_missing", "method": "mean"},
            {"step": "normalize", "method": "min_max"}
        ]
        counts = count_pipeline_steps_by_type(pipeline)
        # 결과: {"impute_missing": 2, "normalize": 1}
        ```
    """
    counts = {}
    for step in pipeline:
        step_type = step.get("step", "Unknown")
        counts[step_type] = counts.get(step_type, 0) + 1
    return counts
