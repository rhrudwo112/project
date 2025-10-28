"""
AgentRecommendation Repository
AI Agent 추천 데이터 접근 계층
"""

from typing import Optional, List, Dict, Any
from google.cloud import firestore
import logging

from ..models.schemas import (
    AgentRecommendation,
    InsightRecommendationRecord,
    TaskRecommendationRecord,
    PreprocessingPipelineRecord
)

logger = logging.getLogger(__name__)


class AgentRecommendationRepository:
    """AgentRecommendation Firestore Repository"""

    COLLECTION_NAME = "agent_recommendations"

    def __init__(self, db: firestore.Client):
        """
        Args:
            db: Firestore Client 인스턴스
        """
        self.db = db
        self.collection = db.collection(self.COLLECTION_NAME)

    async def get_by_dataset_id(
        self,
        dataset_id: str
    ) -> Optional[AgentRecommendation]:
        """
        데이터셋 ID로 Agent 추천 조회

        Args:
            dataset_id: 데이터셋 ID

        Returns:
            AgentRecommendation 또는 None
        """
        try:
            # dataset_id로 검색 (일반적으로 하나만 존재)
            docs = self.collection.where("dataset_id", "==", dataset_id).limit(1).stream()

            for doc in docs:
                data = doc.to_dict()
                logger.info(f"[AgentRecommendationRepository] Dataset {dataset_id}에 대한 추천 조회 성공")
                return AgentRecommendation(**data)

            logger.warning(f"[AgentRecommendationRepository] Dataset {dataset_id}에 대한 추천을 찾을 수 없음")
            return None

        except Exception as e:
            logger.error(f"[AgentRecommendationRepository] 조회 실패: {str(e)}")
            return None

    async def get_insights_by_dataset_id(
        self,
        dataset_id: str
    ) -> List[InsightRecommendationRecord]:
        """
        데이터셋 ID로 인사이트 추천 목록 조회

        Args:
            dataset_id: 데이터셋 ID

        Returns:
            List[InsightRecommendationRecord]: 인사이트 추천 목록
        """
        try:
            recommendation = await self.get_by_dataset_id(dataset_id)

            if not recommendation:
                return []

            # insight_recommendations 필드 반환
            insights = recommendation.insight_recommendations
            logger.info(f"[AgentRecommendationRepository] {len(insights)}개 인사이트 조회")

            return insights

        except Exception as e:
            logger.error(f"[AgentRecommendationRepository] 인사이트 조회 실패: {str(e)}")
            return []

    async def get_selected_insights_by_dataset_id(
        self,
        dataset_id: str
    ) -> List[InsightRecommendationRecord]:
        """
        데이터셋 ID로 사용자가 선택한 인사이트만 조회

        Args:
            dataset_id: 데이터셋 ID

        Returns:
            List[InsightRecommendationRecord]: 선택된 인사이트 목록
        """
        try:
            recommendation = await self.get_by_dataset_id(dataset_id)

            if not recommendation:
                return []

            # selected_insights 필드 (인사이트 ID 목록)
            selected_ids = recommendation.selected_insights

            # insight_recommendations에서 selected_ids에 해당하는 것만 필터링
            # 현재 스키마에서는 insight ID가 별도로 없으므로, 인덱스 기반 또는 category 기반으로 매칭
            # 여기서는 선택된 순서에 따라 insight_recommendations에서 가져온다고 가정

            all_insights = recommendation.insight_recommendations

            # selected_insights가 인덱스 리스트라고 가정 (예: ["insight_1", "insight_2"])
            # 또는 category 이름일 수 있음

            # 간단하게 처리: selected_insights가 비어있으면 전체 반환, 아니면 매칭
            if not selected_ids:
                logger.info("[AgentRecommendationRepository] 선택된 인사이트 없음, 전체 반환")
                return all_insights

            # selected_ids가 "insight_1", "insight_2" 같은 형식이라 가정
            # 인덱스 추출 (insight_1 → 인덱스 0)
            selected_insights = []
            for insight_id in selected_ids:
                # "insight_1" → 1 → 인덱스 0
                if insight_id.startswith("insight_"):
                    try:
                        idx = int(insight_id.split("_")[1]) - 1  # insight_1 → 인덱스 0
                        if 0 <= idx < len(all_insights):
                            selected_insights.append(all_insights[idx])
                    except (ValueError, IndexError):
                        logger.warning(f"[AgentRecommendationRepository] 잘못된 인사이트 ID: {insight_id}")

            logger.info(f"[AgentRecommendationRepository] {len(selected_insights)}개 선택된 인사이트 조회")
            return selected_insights

        except Exception as e:
            logger.error(f"[AgentRecommendationRepository] 선택된 인사이트 조회 실패: {str(e)}")
            return []

    async def create(
        self,
        recommendation: AgentRecommendation
    ) -> bool:
        """
        새로운 Agent 추천 생성

        Args:
            recommendation: AgentRecommendation 객체

        Returns:
            bool: 성공 여부
        """
        try:
            doc_ref = self.collection.document(recommendation.recommendation_id)
            doc_ref.set(recommendation.dict())

            logger.info(f"[AgentRecommendationRepository] 추천 생성 성공: {recommendation.recommendation_id}")
            return True

        except Exception as e:
            logger.error(f"[AgentRecommendationRepository] 생성 실패: {str(e)}")
            return False

    async def update_selected_insights(
        self,
        recommendation_id: str,
        selected_insights: List[str]
    ) -> bool:
        """
        선택된 인사이트 업데이트

        Args:
            recommendation_id: 추천 ID
            selected_insights: 선택된 인사이트 ID 목록

        Returns:
            bool: 성공 여부
        """
        try:
            doc_ref = self.collection.document(recommendation_id)
            doc_ref.update({
                "selected_insights": selected_insights
            })

            logger.info(f"[AgentRecommendationRepository] 선택된 인사이트 업데이트 성공")
            return True

        except Exception as e:
            logger.error(f"[AgentRecommendationRepository] 업데이트 실패: {str(e)}")
            return False
