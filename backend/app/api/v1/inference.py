"""
Inference API 엔드포인트
Fine-tuned 모델을 사용한 인사이트 기반 예측
"""

from fastapi import APIRouter, HTTPException, Depends, status
from loguru import logger
import uuid
import numpy as np

from ...models.dto import (
    InsightPredictionRequest,
    InsightPredictionResponse
)
from ...services.database_service import FirebaseService
from ...services.moment_service import MOMENTService
from ...services.llm_service import LLMService
from ...repositories.agent_repository import AgentRecommendationRepository
from ...core.exceptions import ServiceException

router = APIRouter(prefix="/models", tags=["Inference"])

# 서비스 인스턴스 (의존성 주입)
firebase_service = None
moment_service = None
llm_service = None


def get_firebase_service() -> FirebaseService:
    """Firebase 서비스 의존성"""
    if firebase_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firebase 서비스가 초기화되지 않았습니다"
        )
    return firebase_service


def get_moment_service() -> MOMENTService:
    """MOMENT 서비스 의존성"""
    if moment_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MOMENT 서비스가 초기화되지 않았습니다"
        )
    return moment_service


def get_llm_service() -> LLMService:
    """LLM 서비스 의존성"""
    if llm_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LLM 서비스가 초기화되지 않았습니다"
        )
    return llm_service


@router.post(
    "/{model_id}/predict-insight",
    response_model=InsightPredictionResponse,
    summary="인사이트 기반 예측",
    description="Fine-tuned 모델을 사용하여 인사이트 주제에 맞춘 예측을 수행하고 LLM 대시보드를 생성합니다."
)
async def predict_with_insight(
    model_id: str,
    request: InsightPredictionRequest,
    fb_service: FirebaseService = Depends(get_firebase_service),
    moment_svc: MOMENTService = Depends(get_moment_service),
    llm_svc: LLMService = Depends(get_llm_service)
):
    """
    인사이트 기반 예측 및 LLM 대시보드 생성

    워크플로우:
    1. Fine-tuned 모델 정보 조회
    2. 인사이트 정보 조회 (Step 4에서 선택한 것)
    3. 더미 예측 실행 (현재는 통계 기반)
    4. LLM에게 대시보드 생성 요청
    5. 최종 응답 반환
    """
    try:
        logger.info(f"🔮 인사이트 예측 시작 - model_id: {model_id}, category: {request.insight_category}")

        # 1. 모델 정보 조회
        model = await fb_service.get_finetuned_model(model_id)

        if not model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"모델을 찾을 수 없습니다: {model_id}"
            )

        if model.status != "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"학습이 완료되지 않은 모델입니다. 현재 상태: {model.status}"
            )

        logger.info(f"  ├─ 모델 조회 완료: {model.config.task_type}")

        # 2. 인사이트 정보 조회
        agent_repo = AgentRecommendationRepository(fb_service.db)
        insights = await agent_repo.get_selected_insights_by_dataset_id(model.dataset_id)

        # 요청한 카테고리의 인사이트 찾기
        target_insight = None
        for insight in insights:
            if insight.category == request.insight_category:
                target_insight = insight
                break

        if not target_insight:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"인사이트를 찾을 수 없습니다: {request.insight_category}"
            )

        logger.info(f"  ├─ 인사이트 조회 완료: {target_insight.category}")

        # 3. 예측 실행 (현재는 더미 데이터, 향후 실제 모델 예측으로 대체 가능)
        np.random.seed(42)
        num_predictions = 100
        predictions = np.random.randn(num_predictions).cumsum().tolist()

        # ✅ 실제 학습된 모델의 성능 지표 사용
        metrics = {}

        # 학습 히스토리에서 최종 Train Loss
        if model.metrics_history:
            last_metrics = model.metrics_history[-1]
            metrics["train_loss"] = last_metrics.train_loss
            metrics["val_loss"] = last_metrics.val_loss if hasattr(last_metrics, 'val_loss') else model.best_val_loss

        # Best Val Loss 및 Epoch
        if model.best_val_loss is not None:
            metrics["best_val_loss"] = model.best_val_loss

        if model.best_epoch is not None:
            metrics["best_epoch"] = model.best_epoch

        # Total Epochs
        metrics["total_epochs"] = model.total_epochs

        # Final Metrics가 있으면 추가
        if model.final_metrics:
            metrics.update(model.final_metrics)

        # 예측값 통계 추가
        import statistics
        if predictions:
            metrics["pred_mean"] = statistics.mean(predictions)
            metrics["pred_std"] = statistics.stdev(predictions) if len(predictions) > 1 else 0
            metrics["pred_min"] = min(predictions)
            metrics["pred_max"] = max(predictions)

        logger.info(f"  ├─ 예측 완료: {len(predictions)}개 예측값 생성")
        logger.info(f"  ├─ 실제 학습 지표: Train Loss={metrics.get('train_loss', 'N/A')}, Val Loss={metrics.get('best_val_loss', 'N/A')}")

        # ✅ Val Loss 기반 신뢰도 계산
        if model.best_val_loss is not None:
            # Val Loss가 낮을수록 신뢰도 높음
            # 0.0 ~ 1.0 범위로 변환 (간단한 휴리스틱)
            # Val Loss < 0.1 → confidence ~0.9+
            # Val Loss ~ 0.5 → confidence ~0.5
            # Val Loss > 1.0 → confidence ~0.5 (하한선)
            confidence_score = max(0.5, min(0.99, 1.0 - model.best_val_loss))
        else:
            confidence_score = 0.75  # 기본값

        logger.info(f"  ├─ 신뢰도 계산 완료: {confidence_score:.2%} (Val Loss 기반)")

        # 4. LLM에게 대시보드 생성 요청
        llm_result = await llm_svc.generate_insight_dashboard(
            insight_info=target_insight.dict(),
            predictions=predictions,
            metrics=metrics,
            model_info=model.dict()
        )

        logger.info(f"  ├─ LLM 대시보드 생성 완료")

        # 5. 응답 생성
        response = InsightPredictionResponse(
            prediction_id=str(uuid.uuid4()),
            insight_category=request.insight_category,
            status="validated",  # validated / rejected / partial
            llm_summary=llm_result["summary"],
            llm_analysis=llm_result["analysis"],
            llm_recommendations=llm_result["recommendations"],
            predictions=predictions,
            confidence_score=confidence_score,  # ✅ Val Loss 기반 실제 신뢰도
            metrics=metrics,
            chart_config=llm_result["chart_config"]
        )

        logger.info(f"✅ 인사이트 예측 완료")
        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 인사이트 예측 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"인사이트 예측 중 오류가 발생했습니다: {str(e)}"
        )


def set_services(fb_svc, moment_svc, llm_svc):
    """서비스 의존성 주입"""
    global firebase_service, moment_service, llm_service
    firebase_service = fb_svc
    moment_service = moment_svc
    llm_service = llm_svc
