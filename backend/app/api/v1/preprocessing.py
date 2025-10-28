"""
전처리 API 엔드포인트
전처리 파이프라인 미리보기 및 실행
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from typing import Dict, Any
import logging

from ...models.dto import (
    PreprocessingPreviewRequest,
    PreprocessingPreviewResponse,
    PreprocessingExecuteRequest,
    PreprocessingExecuteResponse,
    ProcessedDatasetInfo
)
from ...services.database_service import FirebaseService
from ...services.preprocessing_service import PreprocessingService
from ...core.exceptions import ServiceException
from ...core.security import get_current_user_id

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/preprocessing",
    tags=["preprocessing"],
    responses={404: {"description": "Not found"}}
)

# 서비스 인스턴스 (main.py에서 주입)
preprocessing_service_instance = None


def get_preprocessing_service() -> PreprocessingService:
    """전처리 서비스 의존성"""
    if preprocessing_service_instance is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Preprocessing 서비스가 초기화되지 않았습니다"
        )
    return preprocessing_service_instance


@router.post(
    "/preview",
    response_model=PreprocessingPreviewResponse,
    summary="전처리 파이프라인 미리보기",
    description="선택한 파이프라인을 원본 데이터에 적용한 미리보기를 생성합니다"
)
async def preview_preprocessing(
    req: PreprocessingPreviewRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    preprocessing_service: PreprocessingService = Depends(get_preprocessing_service)
):
    """
    전처리 파이프라인 미리보기 생성

    - 원본 데이터와 전처리 데이터를 비교합니다
    - 통계 변화를 분석합니다
    - 변경 사항 요약을 제공합니다
    """
    try:
        # Firebase 서비스는 app.state에서 가져옴
        firebase_service = request.app.state.firebase_service

        logger.info(f"[전처리 미리보기] user_id={user_id[:8]}..., dataset_id={req.dataset_id[:8]}...")
        logger.info(f"  ├─ 선택된 파이프라인: {len(req.pipeline_ids)}개")

        # 1. 데이터셋 조회 (권한 확인)
        dataset = await firebase_service.get_dataset(req.dataset_id)
        if not dataset:
            raise HTTPException(
                status_code=404,
                detail="데이터셋을 찾을 수 없습니다"
            )

        if dataset.user_id != user_id:
            raise HTTPException(
                status_code=403,
                detail="데이터셋에 대한 권한이 없습니다"
            )

        logger.info("  ├─ 데이터셋 권한 확인 완료")

        # 2. 파이프라인 정보 조회
        # FirebaseService 메서드를 사용하여 최근 전처리 추천 조회 (Composite Index 활용)
        all_pipelines = await firebase_service.get_latest_preprocessing_pipelines(
            user_id=user_id,
            dataset_id=req.dataset_id,
            task_type=req.task_type
        )

        if not all_pipelines:
            raise HTTPException(
                status_code=404,
                detail="전처리 추천 결과를 찾을 수 없습니다"
            )

        # 선택된 파이프라인만 필터링
        selected_pipelines = [
            pipeline for pipeline in all_pipelines
            if pipeline.get('pipeline_id') in req.pipeline_ids
        ]

        if not selected_pipelines:
            raise HTTPException(
                status_code=404,
                detail="선택한 파이프라인을 찾을 수 없습니다"
            )

        logger.info(f"  ├─ {len(selected_pipelines)}개 파이프라인 로드 완료")

        # 3. 미리보기 생성
        preview_result = await preprocessing_service.generate_preview(
            dataset_id=req.dataset_id,
            user_id=user_id,
            pipelines=selected_pipelines
        )

        logger.info(f"  └─ 미리보기 생성 완료: preview_id={preview_result['preview_id']}")

        return PreprocessingPreviewResponse(**preview_result)

    except HTTPException:
        raise
    except ServiceException as e:
        logger.error(f"[전처리 미리보기 실패] {e.message}: {e.details}")
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"[전처리 미리보기 오류] {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="전처리 미리보기 생성 중 오류가 발생했습니다"
        )


@router.post(
    "/execute",
    response_model=PreprocessingExecuteResponse,
    summary="전처리 파이프라인 실행",
    description="승인된 파이프라인을 실제로 실행하고 전처리된 데이터셋을 생성합니다"
)
async def execute_preprocessing(
    req: PreprocessingExecuteRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    preprocessing_service: PreprocessingService = Depends(get_preprocessing_service)
):
    """
    전처리 파이프라인 실행

    - 미리보기에서 승인된 파이프라인을 실행합니다
    - 전처리된 데이터셋을 Firebase Storage에 저장합니다
    - Firestore에 전처리 결과 메타데이터를 저장합니다
    """
    try:
        # Firebase 서비스는 app.state에서 가져옴
        firebase_service = request.app.state.firebase_service

        logger.info(f"[전처리 실행] user_id={user_id[:8]}..., dataset_id={req.dataset_id[:8]}...")
        logger.info(f"  ├─ preview_id={req.preview_id}")
        logger.info(f"  ├─ 승인된 파이프라인: {len(req.approved_pipeline_ids)}개")

        # 1. 데이터셋 조회 (권한 확인)
        dataset = await firebase_service.get_dataset(req.dataset_id)
        if not dataset:
            raise HTTPException(
                status_code=404,
                detail="데이터셋을 찾을 수 없습니다"
            )

        if dataset.user_id != user_id:
            raise HTTPException(
                status_code=403,
                detail="데이터셋에 대한 권한이 없습니다"
            )

        logger.info("  ├─ 데이터셋 권한 확인 완료")

        # 2. 파이프라인 정보 조회
        # FirebaseService 메서드를 사용하여 최근 전처리 추천 조회 (Composite Index 활용)
        all_pipelines = await firebase_service.get_latest_preprocessing_pipelines(
            user_id=user_id,
            dataset_id=req.dataset_id,
            task_type=req.task_type
        )

        if not all_pipelines:
            raise HTTPException(
                status_code=404,
                detail="전처리 추천 결과를 찾을 수 없습니다"
            )

        # 승인된 파이프라인만 필터링
        approved_pipelines = [
            pipeline for pipeline in all_pipelines
            if pipeline.get('pipeline_id') in req.approved_pipeline_ids
        ]

        if not approved_pipelines:
            raise HTTPException(
                status_code=404,
                detail="승인된 파이프라인을 찾을 수 없습니다"
            )

        logger.info(f"  ├─ {len(approved_pipelines)}개 파이프라인 로드 완료")

        # 3. 전처리 실행
        import time
        start_time = time.time()

        processed_datasets = await preprocessing_service.execute_preprocessing(
            dataset_id=req.dataset_id,
            user_id=user_id,
            pipelines=approved_pipelines,
            task_type=req.task_type  # task_type 전달 추가
        )

        total_processing_time = time.time() - start_time

        # 4. 작업 ID 생성
        from datetime import datetime
        job_id = f"preprocessing_job_{req.dataset_id}_{int(datetime.utcnow().timestamp())}"

        logger.info(f"  └─ 전처리 실행 완료: job_id={job_id}, 총 처리시간={total_processing_time:.2f}초")

        # 5. 응답 생성
        processed_dataset_infos = [
            ProcessedDatasetInfo(**info) for info in processed_datasets
        ]

        return PreprocessingExecuteResponse(
            job_id=job_id,
            processed_datasets=processed_dataset_infos,
            status="completed",
            total_processing_time=total_processing_time
        )

    except HTTPException:
        raise
    except ServiceException as e:
        logger.error(f"[전처리 실행 실패] {e.message}: {e.details}")
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"[전처리 실행 오류] {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="전처리 실행 중 오류가 발생했습니다"
        )


@router.get(
    "/status/{job_id}",
    summary="전처리 작업 상태 조회",
    description="전처리 작업의 진행 상태를 조회합니다"
)
async def get_preprocessing_status(
    job_id: str,
    user_id: str = Depends(get_current_user_id)
):
    """
    전처리 작업 상태 조회

    현재는 동기 처리만 지원하므로 항상 completed 상태를 반환합니다.
    향후 비동기 처리를 위해 확장 가능합니다.
    """
    try:

        logger.info(f"[전처리 상태 조회] user_id={user_id[:8]}..., job_id={job_id}")

        # TODO: 실제 작업 상태를 Firestore에서 조회
        # 현재는 동기 처리이므로 항상 completed 반환

        return {
            "job_id": job_id,
            "status": "completed",
            "message": "전처리 작업이 완료되었습니다",
            "created_at": None,
            "completed_at": None
        }

    except Exception as e:
        logger.error(f"[전처리 상태 조회 오류] {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="작업 상태 조회 중 오류가 발생했습니다"
        )
