"""
Firestore Repositories
데이터 접근 계층을 담당합니다.
"""

from .agent_repository import AgentRecommendationRepository

__all__ = [
    "AgentRecommendationRepository"
]
