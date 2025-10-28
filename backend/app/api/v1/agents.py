"""
AI Agents API 엔드포인트
Task, Insight, Preprocessing 추천 에이전트
"""

from fastapi import APIRouter, HTTPException, Depends, status
from loguru import logger

from ...models.dto import (
    TaskRecommendationRequest,
    TaskRecommendationResponse,
    InsightRecommendationRequest,
    InsightRecommendationResponse,
    InsightRecommendation,
    CustomInsightRequest,
    CustomInsightValidationResponse,
    SaveSelectedInsightsRequest,
    SaveSelectedInsightsResponse,
    PreprocessingRecommendationRequest,
    PreprocessingRecommendationResponse,
    ErrorResponse
)
from ...services.task_recommendation_agent import TaskRecommendationAgent
from ...services.insight_recommendation_agent import InsightRecommendationAgent
from ...services.preprocessing_recommendation_agent import PreprocessingRecommendationAgent
from ...services.database_service import FirebaseService
from ...core.exceptions import ServiceException

router = APIRouter(prefix="/agents", tags=["AI Agents"])

# 서비스 인스턴스 (의존성 주입)
task_agent = None
insight_agent = None
preprocessing_agent = None
firebase_service = None


def get_task_agent() -> TaskRecommendationAgent:
    """Task Recommendation Agent 의존성"""
    if task_agent is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Task Recommendation Agent가 초기화되지 않았습니다"
        )
    return task_agent


def get_insight_agent() -> InsightRecommendationAgent:
    """Insight Recommendation Agent 의존성"""
    if insight_agent is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Insight Recommendation Agent가 초기화되지 않았습니다"
        )
    return insight_agent


def get_preprocessing_agent() -> PreprocessingRecommendationAgent:
    """Preprocessing Recommendation Agent 의존성"""
    if preprocessing_agent is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Preprocessing Recommendation Agent가 초기화되지 않았습니다"
        )
    return preprocessing_agent


def get_firebase_service() -> FirebaseService:
    """Firebase 서비스 의존성"""
    if firebase_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firebase 서비스가 초기화되지 않았습니다"
        )
    return firebase_service


@router.post(
    "/recommend-task",
    response_model=TaskRecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="분석 과제 추천",
    description="RAG 기반으로 최적의 시계열 분석 과제를 추천합니다 (Forecasting, Anomaly Detection 등)."
)
async def recommend_task(
    request: TaskRecommendationRequest,
    agent: TaskRecommendationAgent = Depends(get_task_agent),
    fb_service: FirebaseService = Depends(get_firebase_service)
):
    """
    분석 과제 추천 API

    Args:
        request: TaskRecommendationRequest
            - dataset_id: 데이터셋 ID
            - dataset_summary: 데이터셋 요약 정보
            - user_preferences: 사용자 선호도 (선택)

    Returns:
        TaskRecommendationResponse
            - recommendations: 추천 과제 목록
            - top_recommendation: 최우선 추천 과제
            - rag_context: RAG 검색 컨텍스트
    """
    try:
        logger.info(f"🤖 Task 추천 요청 - dataset_id: {request.dataset_id}")

        # 1. 데이터셋 존재 확인
        dataset = await fb_service.get_dataset(request.dataset_id)
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"데이터셋을 찾을 수 없습니다: {request.dataset_id}"
            )

        # 2. Task 추천 실행
        response = await agent.recommend_task(
            dataset_id=request.dataset_id,
            dataset_summary=request.dataset_summary,
            user_preferences=request.user_preferences
        )

        # 3. Firestore에 추천 결과 저장
        from ...models.schemas import AgentRecommendation, TaskRecommendationRecord
        from datetime import datetime

        # TaskRecommendation (DTO) → TaskRecommendationRecord (Schema)로 변환
        task_records = [
            TaskRecommendationRecord(
                task_type=rec.task_type.value,
                priority=rec.priority,
                confidence=rec.confidence,
                rationale=rec.rationale,
                expected_value=rec.expected_value
            )
            for rec in response.recommendations
        ]

        # AgentRecommendation 생성 (올바른 스키마 구조 사용)
        agent_recommendation = AgentRecommendation(
            recommendation_id=f"task_{request.dataset_id}_{int(datetime.utcnow().timestamp())}",
            embedding_id="",  # 필수 필드이지만 현재 사용하지 않음
            user_id=dataset.user_id,  # Dataset에서 user_id 가져오기
            dataset_id=request.dataset_id,
            task_recommendations=task_records,
            selected_task_type=None,
            rag_contexts={"task_recommendation": response.rag_context},
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        await fb_service.save_agent_recommendation(agent_recommendation)

        logger.info(f"✅ Task 추천 완료 - 최우선: {response.top_recommendation}")
        return response

    except HTTPException:
        raise
    except ServiceException as e:
        logger.error(f"❌ Task 추천 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ Task 추천 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Task 추천 중 오류가 발생했습니다: {str(e)}"
        )


@router.post(
    "/recommend-insights",
    response_model=InsightRecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="비즈니스 인사이트 추천",
    description="선택된 분석 과제에 대한 1-3개의 비즈니스 인사이트를 추천합니다."
)
async def recommend_insights(
    request: InsightRecommendationRequest,
    agent: InsightRecommendationAgent = Depends(get_insight_agent),
    fb_service: FirebaseService = Depends(get_firebase_service)
):
    """
    비즈니스 인사이트 추천 API

    Args:
        request: InsightRecommendationRequest
            - dataset_id: 데이터셋 ID
            - task_type: 분석 과제 타입
            - dataset_summary: 데이터셋 요약 정보

    Returns:
        InsightRecommendationResponse
            - insights: 추천 인사이트 목록 (1-3개)
            - selected_task_type: 선택된 분석 과제
    """
    try:
        logger.info(f"🤖 Insight 추천 요청 - dataset_id: {request.dataset_id}, task_type: {request.task_type}")

        # 1. 데이터셋 존재 확인
        dataset = await fb_service.get_dataset(request.dataset_id)
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"데이터셋을 찾을 수 없습니다: {request.dataset_id}"
            )

        # 2. dataset_summary가 없으면 Firebase에서 자동 조회 (advanced_analysis 포함)
        if not request.dataset_summary:
            logger.info("  ├─ dataset_summary 미제공, Firebase에서 조회 중...")
            dataset_summary = {
                "row_count": dataset.statistics.row_count,
                "column_count": dataset.statistics.column_count,
                "date_column": dataset.metadata.date_column,
                "target_column": dataset.metadata.target_column,
                "frequency": dataset.metadata.frequency,
                "domain": dataset.metadata.domain,
                "missing_ratio": dataset.statistics.missing_ratio,
                # advanced_analysis 추가 (Task Agent와 동일)
                "advanced_analysis": dataset.statistics.advanced_analysis.model_dump() if dataset.statistics.advanced_analysis else None
            }
            logger.info("  │  └─ Firebase에서 데이터셋 정보 조회 완료 (advanced_analysis 포함)")
        else:
            dataset_summary = request.dataset_summary
            logger.info("  ├─ dataset_summary 제공됨")

        # 3. Insight 추천 실행
        response = await agent.recommend_insights(
            dataset_id=request.dataset_id,
            task_type=request.task_type,
            dataset_summary=dataset_summary
        )

        # 4. Firestore에 추천 결과 저장
        from ...models.schemas import AgentRecommendation, InsightRecommendationRecord
        from datetime import datetime

        # InsightRecommendation (DTO) → InsightRecommendationRecord (Schema)로 변환
        insight_records = [
            InsightRecommendationRecord(
                category=insight.category,
                description=insight.description,
                metrics=insight.metrics,
                confidence=insight.confidence
            )
            for insight in response.insights
        ]

        # AgentRecommendation 생성 (올바른 스키마 구조 사용)
        agent_recommendation = AgentRecommendation(
            recommendation_id=f"insight_{request.dataset_id}_{int(datetime.utcnow().timestamp())}",
            embedding_id="",  # 필수 필드이지만 현재 사용하지 않음
            user_id=dataset.user_id,  # Dataset에서 user_id 가져오기
            dataset_id=request.dataset_id,
            selected_task_type=request.task_type.value,
            insight_recommendations=insight_records,
            rag_contexts={"insight_recommendation": response.rag_context},
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        await fb_service.save_agent_recommendation(agent_recommendation)

        logger.info(f"✅ Insight 추천 완료 - {len(response.insights)}개 인사이트")
        return response

    except HTTPException:
        raise
    except ServiceException as e:
        logger.error(f"❌ Insight 추천 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ Insight 추천 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Insight 추천 중 오류가 발생했습니다: {str(e)}"
        )


@router.post(
    "/validate-custom-insight",
    response_model=CustomInsightValidationResponse,
    status_code=status.HTTP_200_OK,
    summary="사용자 입력 인사이트 검증",
    description="사용자가 직접 입력한 인사이트를 LLM이 검증하고 구체화합니다."
)
async def validate_custom_insight(
    request: CustomInsightRequest,
    agent: InsightRecommendationAgent = Depends(get_insight_agent),
    fb_service: FirebaseService = Depends(get_firebase_service)
):
    """
    사용자 입력 인사이트 검증 API

    Args:
        request: CustomInsightRequest
            - dataset_id: 데이터셋 ID
            - task_type: 선택된 분석 과제
            - user_input: 사용자가 입력한 인사이트 텍스트
            - dataset_summary: 데이터셋 요약 정보 (선택)

    Returns:
        CustomInsightValidationResponse
            - original_input: 원본 사용자 입력
            - validated_insight: LLM이 검증/구체화한 인사이트
            - validation_notes: 검증 노트
            - is_valid: 유효성 여부
            - suggested_improvements: 개선 제안
    """
    try:
        logger.info(f"🔍 사용자 입력 인사이트 검증 요청 - dataset_id: {request.dataset_id}")

        # 1. 데이터셋 존재 확인
        dataset = await fb_service.get_dataset(request.dataset_id)
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"데이터셋을 찾을 수 없습니다: {request.dataset_id}"
            )

        # 2. dataset_summary 자동 조회 (advanced_analysis 포함)
        if not request.dataset_summary:
            dataset_summary = {
                "row_count": dataset.statistics.row_count,
                "column_count": dataset.statistics.column_count,
                "frequency": dataset.metadata.frequency,
                "domain": dataset.metadata.domain,
                "missing_ratio": dataset.statistics.missing_ratio,
                "advanced_analysis": dataset.statistics.advanced_analysis.model_dump() if dataset.statistics.advanced_analysis else None
            }
        else:
            dataset_summary = request.dataset_summary

        # 3. 인사이트 검증
        validation_result = await agent.validate_custom_insight(
            user_input=request.user_input,
            dataset_id=request.dataset_id,
            task_type=request.task_type,
            dataset_summary=dataset_summary
        )

        # 4. DTO로 변환
        validated_insight_data = validation_result.get("validated_insight", {})
        validated_insight = InsightRecommendation(
            category=validated_insight_data.get("category", "일반"),
            description=validated_insight_data.get("description", request.user_input),
            metrics=validated_insight_data.get("metrics", []),
            confidence=validated_insight_data.get("confidence", 0.5)
        )

        response = CustomInsightValidationResponse(
            original_input=request.user_input,
            validated_insight=validated_insight,
            validation_notes=validation_result.get("validation_notes", ""),
            is_valid=validation_result.get("is_valid", True),
            suggested_improvements=validation_result.get("suggested_improvements", [])
        )

        logger.info(f"✅ 인사이트 검증 완료 - is_valid: {response.is_valid}")
        return response

    except HTTPException:
        raise
    except ServiceException as e:
        logger.error(f"❌ 인사이트 검증 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ 인사이트 검증 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"인사이트 검증 중 오류가 발생했습니다: {str(e)}"
        )


@router.post(
    "/save-selected-insights",
    response_model=SaveSelectedInsightsResponse,
    status_code=status.HTTP_200_OK,
    summary="선택된 인사이트 저장",
    description="사용자가 선택한 인사이트를 ChromaDB에 저장합니다."
)
async def save_selected_insights(
    request: SaveSelectedInsightsRequest,
    agent: InsightRecommendationAgent = Depends(get_insight_agent),
    fb_service: FirebaseService = Depends(get_firebase_service)
):
    """
    선택된 인사이트 저장 API

    Args:
        request: SaveSelectedInsightsRequest
            - dataset_id: 데이터셋 ID
            - task_type: 선택된 분석 과제
            - selected_insights: 선택된 인사이트 목록 (1-3개)
            - dataset_summary: 데이터셋 요약 정보 (선택)

    Returns:
        SaveSelectedInsightsResponse
            - saved_count: 저장된 인사이트 개수
            - insight_ids: 저장된 인사이트 ID 목록
            - message: 응답 메시지
    """
    try:
        logger.info(f"💾 선택된 인사이트 저장 요청 - dataset_id: {request.dataset_id}, count: {len(request.selected_insights)}")

        # 1. 데이터셋 존재 확인
        dataset = await fb_service.get_dataset(request.dataset_id)
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"데이터셋을 찾을 수 없습니다: {request.dataset_id}"
            )

        # 2. dataset_summary 자동 조회 (advanced_analysis 포함)
        if not request.dataset_summary:
            dataset_summary = {
                "row_count": dataset.statistics.row_count,
                "column_count": dataset.statistics.column_count,
                "frequency": dataset.metadata.frequency,
                "domain": dataset.metadata.domain,
                "missing_ratio": dataset.statistics.missing_ratio,
                "advanced_analysis": dataset.statistics.advanced_analysis.model_dump() if dataset.statistics.advanced_analysis else None
            }
        else:
            dataset_summary = request.dataset_summary

        # 3. ChromaDB에 저장
        saved_ids = await agent.save_selected_insights(
            dataset_id=request.dataset_id,
            task_type=request.task_type,
            selected_insights=request.selected_insights,
            dataset_summary=dataset_summary,
            user_id=dataset.user_id
        )

        response = SaveSelectedInsightsResponse(
            saved_count=len(saved_ids),
            insight_ids=saved_ids,
            message=f"{len(saved_ids)}개 인사이트가 ChromaDB에 저장되었습니다."
        )

        logger.info(f"✅ 인사이트 저장 완료 - {len(saved_ids)}개 성공")
        return response

    except HTTPException:
        raise
    except ServiceException as e:
        logger.error(f"❌ 인사이트 저장 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ 인사이트 저장 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"인사이트 저장 중 오류가 발생했습니다: {str(e)}"
        )


@router.post(
    "/recommend-preprocessing",
    response_model=PreprocessingRecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="전처리 파이프라인 추천",
    description="선택된 인사이트별로 최적의 전처리 파이프라인을 추천합니다."
)
async def recommend_preprocessing(
    request: PreprocessingRecommendationRequest,
    agent: PreprocessingRecommendationAgent = Depends(get_preprocessing_agent),
    fb_service: FirebaseService = Depends(get_firebase_service)
):
    """
    전처리 파이프라인 추천 API

    Args:
        request: PreprocessingRecommendationRequest
            - dataset_id: 데이터셋 ID
            - task_type: 분석 과제 타입
            - insight_requirements: 인사이트 요구사항 목록
            - dataset_summary: 데이터셋 요약 정보

    Returns:
        PreprocessingRecommendationResponse
            - pipelines: 추천 전처리 파이프라인 목록
            - total_pipelines: 총 파이프라인 개수
    """
    try:
        logger.info(f"🤖 Preprocessing 추천 요청 - dataset_id: {request.dataset_id}, task_type: {request.task_type}, selected_insights: {len(request.selected_insights)}")

        # 1. 데이터셋 존재 확인
        dataset = await fb_service.get_dataset(request.dataset_id)
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"데이터셋을 찾을 수 없습니다: {request.dataset_id}"
            )

        # 2. dataset_summary 자동 조회 (없으면)
        if not request.dataset_summary:
            logger.info("  ├─ dataset_summary 미제공, Firebase에서 조회 중...")
            dataset_summary = {
                "row_count": dataset.statistics.row_count,
                "column_count": dataset.statistics.column_count,
                "date_column": dataset.metadata.date_column,
                "target_column": dataset.metadata.target_column,
                "frequency": dataset.metadata.frequency,
                "domain": dataset.metadata.domain,
                "missing_ratio": dataset.statistics.missing_ratio
            }
            logger.info("  │  └─ Firebase에서 데이터셋 정보 조회 완료")
        else:
            dataset_summary = request.dataset_summary
            logger.info("  ├─ dataset_summary 제공됨")

        # 3. insight_requirements 자동 생성 (없으면)
        if not request.insight_requirements:
            logger.info("  ├─ insight_requirements 미제공, 서비스에서 조회 중...")

            # FirebaseService의 전용 메서드 사용 (Composite Index 활용)
            insight_recs = await fb_service.get_latest_insight_recommendation(
                user_id=dataset.user_id,
                dataset_id=request.dataset_id,
                task_type=request.task_type.value
            )

            if insight_recs:
                # insight_recommendations에서 category와 description 추출
                insight_requirements = [
                    f"{ins.get('category', 'Unknown')}: {ins.get('description', '')}"
                    for ins in insight_recs
                ]
                logger.info(f"  │  └─ {len(insight_requirements)}개 인사이트 요구사항 생성 완료")
            else:
                # fallback: selected_insights ID를 그대로 사용
                insight_requirements = request.selected_insights
                logger.info("  │  └─ Insight recommendations 없음, selected_insights 사용")
        else:
            insight_requirements = request.insight_requirements
            logger.info(f"  ├─ insight_requirements 제공됨 ({len(insight_requirements)}개)")

        # 4. Preprocessing 추천 실행
        logger.info(f"  ├─ Preprocessing Agent 실행 - insights: {len(insight_requirements)}개")
        response = await agent.recommend_preprocessing(
            dataset_id=request.dataset_id,
            task_type=request.task_type,
            insight_requirements=insight_requirements,
            dataset_summary=dataset_summary
        )

        # 5. Firestore에 추천 결과 저장
        from ...models.schemas import AgentRecommendation, PreprocessingPipelineRecord
        from datetime import datetime

        # DTO(PreprocessingPipeline) → Schema(PreprocessingPipelineRecord) 변환
        # 필드명 매핑: name → pipeline_name
        preprocessing_records = [
            PreprocessingPipelineRecord(
                pipeline_id=pipeline.pipeline_id,
                pipeline_name=pipeline.name,  # DTO의 "name" → Schema의 "pipeline_name"
                steps=[step.dict() for step in pipeline.steps],
                confidence=pipeline.confidence,
                expected_improvement=pipeline.expected_improvement
            )
            for pipeline in response.pipelines
        ]

        # AgentRecommendation 생성 (Task/Insight Agent 패턴과 일관성 유지)
        agent_recommendation = AgentRecommendation(
            recommendation_id=f"preprocessing_{request.dataset_id}_{int(datetime.utcnow().timestamp())}",
            embedding_id="",
            user_id=dataset.user_id,
            dataset_id=request.dataset_id,
            selected_task_type=request.task_type.value,
            preprocessing_pipelines=preprocessing_records,
            selected_pipeline_id=response.recommended_pipeline_id,
            rag_contexts={"preprocessing_recommendation": response.rag_context},
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        await fb_service.save_agent_recommendation(agent_recommendation)

        logger.info(f"✅ Preprocessing 추천 완료 - {len(response.pipelines)}개 파이프라인")
        return response

    except HTTPException:
        raise
    except ServiceException as e:
        logger.error(f"❌ Preprocessing 추천 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ Preprocessing 추천 실패: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Preprocessing 추천 중 오류가 발생했습니다: {str(e)}"
        )
