"""
Fine-tuned Models API 엔드포인트
MOMENT Fine-tuning 및 추론
"""

from typing import List
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, status
from loguru import logger

from ...models.dto import (
    FineTuningRequest,
    FineTuningResponse,
    FineTuningStatusRequest,
    FineTuningStatusResponse,
    ModelInferenceRequest,
    ModelInferenceResponse,
    ErrorResponse
)
from ...services.finetuning_service import FineTuningService
from ...services.database_service import FirebaseService
from ...core.exceptions import ServiceException
from ...repositories.agent_repository import AgentRecommendationRepository

router = APIRouter(prefix="/models", tags=["Fine-tuned Models"])

# 서비스 인스턴스 (의존성 주입)
finetuning_service = None
firebase_service = None


def get_finetuning_service() -> FineTuningService:
    """Fine-tuning 서비스 의존성"""
    if finetuning_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Fine-tuning 서비스가 초기화되지 않았습니다"
        )
    return finetuning_service


def get_firebase_service() -> FirebaseService:
    """Firebase 서비스 의존성"""
    if firebase_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firebase 서비스가 초기화되지 않았습니다"
        )
    return firebase_service


@router.post(
    "/finetune",
    response_model=FineTuningResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="MOMENT Fine-tuning 시작",
    description="전처리된 데이터셋으로 MOMENT 모델을 Fine-tuning합니다 (100 epochs 고정)."
)
async def start_finetuning(
    request: FineTuningRequest,
    background_tasks: BackgroundTasks,
    ft_service: FineTuningService = Depends(get_finetuning_service),
    fb_service: FirebaseService = Depends(get_firebase_service)
):
    """
    MOMENT Fine-tuning 시작 API

    Args:
        request: FineTuningRequest
            - preprocessed_dataset_id: 전처리된 데이터셋 ID
            - task_type: 분석 과제 타입
            - model_name: 모델 이름 (선택, 기본값: "user-finetuned-model")
            - learning_rate: 학습률 (선택, 기본값: 1e-4)
            - batch_size: 배치 크기 (선택, 기본값: 16)

    Returns:
        FineTuningResponse
            - job_id: 학습 작업 ID
            - model_id: 생성될 모델 ID
            - status: 작업 상태 (training)
            - message: 응답 메시지
    """
    try:
        logger.info(f"🚀 Fine-tuning 시작 요청 - dataset_id: {request.preprocessed_dataset_id}, task: {request.task_type}")

        # 1. 전처리된 데이터셋 존재 확인
        dataset = await fb_service.get_preprocessed_dataset(request.preprocessed_dataset_id)
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"전처리된 데이터셋을 찾을 수 없습니다: {request.preprocessed_dataset_id}"
            )

        logger.info(f"  ├─ 데이터셋 확인 완료: {dataset.dataset_name}")

        # 2. Fine-tuning 시작 (즉시 응답)
        response = await ft_service.start_finetuning(
            preprocessed_dataset_id=request.preprocessed_dataset_id,
            task_type=request.task_type,
            config=request,
            background_tasks=background_tasks
        )

        logger.info(f"✅ Fine-tuning 작업 생성 완료 - job_id: {response.job_id}")
        return response

    except HTTPException:
        raise
    except ServiceException as e:
        logger.error(f"❌ Fine-tuning 시작 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ Fine-tuning 시작 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Fine-tuning 시작 중 오류가 발생했습니다: {str(e)}"
        )


@router.get(
    "/finetune/{job_id}/status",
    response_model=FineTuningStatusResponse,
    summary="Fine-tuning 작업 상태 조회",
    description="실시간으로 Fine-tuning 작업의 진행 상태를 조회합니다."
)
async def get_finetuning_status(
    job_id: str,
    ft_service: FineTuningService = Depends(get_finetuning_service)
):
    """
    Fine-tuning 작업 상태 조회 API

    Args:
        job_id: 작업 ID

    Returns:
        FineTuningStatusResponse
            - job_id: 작업 ID
            - model_id: 모델 ID
            - status: 작업 상태 (pending/training/completed/failed)
            - current_epoch: 현재 에폭
            - total_epochs: 총 에폭 (100)
            - metrics: 학습 메트릭
            - message: 상태 메시지
    """
    try:
        logger.info(f"🔍 Fine-tuning 상태 조회 - job_id: {job_id}")

        # 작업 상태 조회
        response = await ft_service.get_training_status(job_id)

        logger.info(f"✅ 상태 조회 완료 - status: {response.status}, epoch: {response.current_epoch}/{response.total_epochs}")
        return response

    except ServiceException as e:
        logger.error(f"❌ 상태 조회 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ 상태 조회 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"상태 조회 중 오류가 발생했습니다: {str(e)}"
        )


@router.get(
    "/",
    response_model=List[dict],
    summary="사용자의 모든 Fine-tuned 모델 목록 조회",
    description="현재 사용자가 생성한 모든 Fine-tuned 모델 목록을 반환합니다."
)
async def get_all_models(
    fb_service: FirebaseService = Depends(get_firebase_service)
):
    """
    사용자의 모든 모델 목록 조회 API

    Returns:
        List[dict]: 모델 목록
    """
    try:
        logger.info("📋 모델 목록 조회 요청")

        # TODO: 실제로는 user_id 기반으로 필터링해야 함 (현재는 전체 조회)
        # user_id는 JWT 토큰에서 추출하거나 세션에서 가져와야 함
        models = await fb_service.get_all_finetuned_models()

        if not models:
            logger.info("✅ 모델 목록 조회 완료 - 0개")
            return []

        # 모델 정보 변환
        model_list = []
        for model in models:
            model_info = {
                "model_id": model.finetuned_model_id,
                "model_name": model.config.base_model if model.config else "Unknown",
                "task_type": model.config.task_type if model.config else "Unknown",
                "status": model.status,
                "base_model": model.config.base_model if model.config else "MOMENT-1-base",
                "final_metrics": model.final_metrics if model.final_metrics else {},
                "created_at": model.created_at.isoformat() if model.created_at else None,
                "completed_at": model.training_completed_at.isoformat() if model.training_completed_at else None
            }
            model_list.append(model_info)

        logger.info(f"✅ 모델 목록 조회 완료 - {len(model_list)}개")
        return model_list

    except Exception as e:
        logger.error(f"❌ 모델 목록 조회 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"모델 목록 조회 중 오류가 발생했습니다: {str(e)}"
        )


@router.get(
    "/{model_id}",
    response_model=dict,
    summary="Fine-tuned 모델 정보 조회",
    description="Fine-tuning이 완료된 모델의 정보를 조회합니다."
)
async def get_model_info(
    model_id: str,
    fb_service: FirebaseService = Depends(get_firebase_service)
):
    """
    Fine-tuned 모델 정보 조회 API

    Args:
        model_id: 모델 ID

    Returns:
        Dict: 모델 정보
    """
    try:
        logger.info(f"🔍 모델 정보 조회 - model_id: {model_id}")

        # Firestore에서 모델 정보 조회
        model = await fb_service.get_finetuned_model(model_id)

        if not model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"모델을 찾을 수 없습니다: {model_id}"
            )

        # AgentRecommendationRepository 인스턴스 생성
        agent_repo = AgentRecommendationRepository(fb_service.db)

        # 관련 인사이트 조회 (dataset_id 기반)
        related_insights = []
        insight_validation = {}

        try:
            if model.dataset_id:
                # 선택된 인사이트만 가져오기
                selected_insights = await agent_repo.get_selected_insights_by_dataset_id(model.dataset_id)

                # InsightRecommendationRecord → dict 변환
                related_insights = [
                    {
                        "category": insight.category,
                        "description": insight.description,
                        "metrics": insight.metrics,
                        "confidence": insight.confidence
                    }
                    for insight in selected_insights
                ]

                # 인사이트 검증 정보
                insight_validation = {
                    "selected_insights_count": len(selected_insights),
                    "insight_categories": [insight.category for insight in selected_insights]
                }

                logger.info(f"✅ {len(related_insights)}개 인사이트 조회 완료")
        except Exception as e:
            logger.warning(f"⚠️ 인사이트 조회 실패 (선택사항이므로 계속 진행): {str(e)}")

        # 응답 생성
        model_info = {
            "model_id": model.finetuned_model_id,
            "model_name": model.config.base_model if model.config else "Unknown",
            "task_type": model.config.task_type if model.config else "Unknown",
            "status": model.status,
            "dataset_id": model.dataset_id,  # dataset_id 추가
            "base_model": model.config.base_model if model.config else "MOMENT-1-base",
            "config": model.config.dict() if model.config else {},
            "final_metrics": model.final_metrics if model.final_metrics else {},
            "model_path": model.model_storage_path,
            "created_at": model.created_at.isoformat() if model.created_at else None,
            "completed_at": model.training_completed_at.isoformat() if model.training_completed_at else None,
            # 학습 히스토리 추가
            "training_history": {
                "epochs": [m.epoch for m in model.metrics_history],
                "train_loss": [m.train_loss for m in model.metrics_history],
                "val_loss": [m.val_loss for m in model.metrics_history]
            } if model.metrics_history else {"epochs": [], "train_loss": [], "val_loss": []},
            "best_epoch": model.best_epoch,
            "best_val_loss": model.best_val_loss,
            "current_epoch": model.current_epoch,
            "total_epochs": model.total_epochs,
            # 인사이트 정보 추가
            "related_insights": related_insights,
            "insight_validation": insight_validation
        }

        logger.info(f"✅ 모델 정보 조회 완료")
        return model_info

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 모델 정보 조회 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"모델 정보 조회 중 오류가 발생했습니다: {str(e)}"
        )


@router.post(
    "/{model_id}/inference",
    response_model=ModelInferenceResponse,
    summary="모델 추론",
    description="Fine-tuned 모델을 사용하여 새로운 데이터에 대한 추론을 수행합니다."
)
async def run_inference(
    model_id: str,
    request: ModelInferenceRequest,
    ft_service: FineTuningService = Depends(get_finetuning_service),
    fb_service: FirebaseService = Depends(get_firebase_service)
):
    """
    모델 추론 API

    Args:
        model_id: 모델 ID
        request: ModelInferenceRequest
            - input_data: 입력 데이터 (리스트 형태)

    Returns:
        ModelInferenceResponse
            - model_id: 모델 ID
            - predictions: 예측 결과
            - confidence_scores: 신뢰도 점수 (선택)
    """
    try:
        logger.info(f"🔮 추론 요청 - model_id: {model_id}, input_size: {len(request.input_data)}")

        # 1. 모델 존재 및 상태 확인
        model = await fb_service.get_finetuned_model(model_id)

        if not model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"모델을 찾을 수 없습니다: {model_id}"
            )

        if model.status != "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"모델이 아직 학습 완료되지 않았습니다. 현재 상태: {model.status}"
            )

        logger.info(f"  ├─ 모델 확인 완료: {model.model_name}")

        # 2. 추론 실행
        response = await ft_service.run_inference(
            model_id=model_id,
            input_data=request.input_data
        )

        logger.info(f"✅ 추론 완료 - predictions: {len(response.predictions)}")
        return response

    except HTTPException:
        raise
    except ServiceException as e:
        logger.error(f"❌ 추론 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ 추론 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"추론 중 오류가 발생했습니다: {str(e)}"
        )


@router.post(
    "/search-similar",
    response_model=List[dict],
    summary="유사 모델 검색",
    description="ChromaDB를 사용하여 데이터셋 특성과 태스크 타입에 기반한 유사 모델을 검색합니다."
)
async def search_similar_models(
    request: dict,  # TODO: 적절한 DTO 정의 필요
    fb_service: FirebaseService = Depends(get_firebase_service)
):
    """
    유사 모델 검색 API (ChromaDB 기반)

    Args:
        request: dict
            - dataset_characteristics: 데이터셋 특성
            - task_type: 태스크 타입
            - top_k: 검색 결과 개수 (기본값: 5)

    Returns:
        List[dict]: 유사 모델 목록
    """
    try:
        logger.info(f"🔍 유사 모델 검색 요청 - task_type: {request.get('task_type')}")

        # TODO: ChromaDB를 사용한 유사 모델 검색 구현
        # 현재는 임시로 빈 리스트 반환
        logger.warning("⚠️ 유사 모델 검색 기능은 아직 구현되지 않았습니다 (ChromaDB 연동 필요)")

        return []

    except Exception as e:
        logger.error(f"❌ 유사 모델 검색 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"유사 모델 검색 중 오류가 발생했습니다: {str(e)}"
        )


@router.delete(
    "/{model_id}",
    status_code=status.HTTP_200_OK,
    summary="Fine-tuned 모델 삭제",
    description="Fine-tuned 모델을 삭제합니다 (Firestore 메타데이터 및 로컬 파일)."
)
async def delete_model(
    model_id: str,
    fb_service: FirebaseService = Depends(get_firebase_service)
):
    """
    Fine-tuned 모델 삭제 API

    Args:
        model_id: 모델 ID

    Returns:
        dict: 삭제 결과
    """
    try:
        logger.info(f"🗑️ 모델 삭제 요청 - model_id: {model_id}")

        # 1. 모델 존재 확인
        model = await fb_service.get_finetuned_model(model_id)

        if not model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"모델을 찾을 수 없습니다: {model_id}"
            )

        # 2. Firestore에서 모델 삭제
        if not fb_service.db:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Firebase 서비스가 초기화되지 않았습니다"
            )

        fb_service.db.collection('finetuned_models').document(model_id).delete()

        # 3. 로컬 모델 파일 삭제 (선택 사항)
        # TODO: model.model_path 경로의 파일 삭제 로직 추가 필요
        # import os
        # if model.model_path and os.path.exists(model.model_path):
        #     os.remove(model.model_path)

        logger.info(f"✅ 모델 삭제 완료 - model_id: {model_id}")

        return {
            "message": "모델이 성공적으로 삭제되었습니다",
            "model_id": model_id,
            "model_name": model.model_name
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 모델 삭제 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"모델 삭제 중 오류가 발생했습니다: {str(e)}"
        )
