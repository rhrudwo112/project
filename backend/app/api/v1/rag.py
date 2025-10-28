"""
RAG API 엔드포인트
벡터 검색, 인덱싱, 통계 조회를 처리합니다.
"""

from fastapi import APIRouter, Depends, Request
from typing import Optional, List

from ...core.security import get_current_user_id
from ...core.exceptions import RAGServiceException, DataNotFoundException

router = APIRouter()


@router.post("/search")
async def search_similar_patterns(
    request: Request,
    query_embedding: List[float],
    domain: Optional[str] = None,
    top_k: int = 5,
    user_id: str = Depends(get_current_user_id)
):
    """
    유사 패턴 검색

    벡터 임베딩을 사용하여 유사한 시계열 패턴을 검색합니다.

    Args:
        query_embedding: 쿼리 임베딩 벡터 (1536 차원)
        domain: 도메인 필터 (선택사항)
        top_k: 반환할 결과 개수 (기본: 5, 최대: 20)
        user_id: 현재 사용자 ID

    Returns:
        Dict: 검색 결과
            - results: 유사 패턴 목록
            - query_time: 쿼리 실행 시간

    Example:
        ```json
        {
            "results": [
                {
                    "case_id": "uuid",
                    "similarity_score": 0.95,
                    "metadata": {...},
                    "insights": [...]
                }
            ],
            "query_time": 0.123
        }
        ```
    """
    rag_service = request.app.state.rag_service

    try:
        import time
        start_time = time.time()

        # Top-k 범위 제한
        top_k = min(max(1, top_k), 20)

        # 유사 패턴 검색
        results = await rag_service.search_similar_patterns(
            query_embedding=query_embedding,
            domain=domain,
            top_k=top_k
        )

        query_time = time.time() - start_time

        return {
            "results": results,
            "query_time": round(query_time, 3),
            "total_results": len(results),
            "domain_filter": domain
        }

    except Exception as e:
        raise RAGServiceException(
            message="패턴 검색 중 오류가 발생했습니다",
            details={"error": str(e)}
        )


@router.post("/index")
async def index_pattern(
    request: Request,
    case_data: dict,
    embeddings: List[float],
    metadata: dict,
    user_id: str = Depends(get_current_user_id)
):
    """
    새 패턴 인덱싱

    분석 결과를 벡터 데이터베이스에 저장합니다.

    Args:
        case_data: 케이스 데이터
        embeddings: 임베딩 벡터
        metadata: 메타데이터 (domain, pattern_type 등)
        user_id: 현재 사용자 ID

    Returns:
        Dict: 인덱싱 결과
            - indexed_id: 인덱싱된 ID
            - status: 상태

    Example:
        ```json
        {
            "case_data": {
                "description": "상승 추세 패턴",
                "characteristics": {...}
            },
            "embeddings": [0.1, 0.2, ...],
            "metadata": {
                "domain": "finance",
                "pattern_type": "trend"
            }
        }
        ```
    """
    rag_service = request.app.state.rag_service

    try:
        # 메타데이터에 사용자 ID 추가
        metadata["indexed_by"] = user_id

        # 패턴 인덱싱
        indexed_id = await rag_service.index_new_pattern(
            pattern_data=case_data,
            embedding=embeddings,
            metadata=metadata
        )

        return {
            "indexed_id": indexed_id,
            "status": "success",
            "message": "패턴이 성공적으로 인덱싱되었습니다"
        }

    except Exception as e:
        raise RAGServiceException(
            message="패턴 인덱싱 중 오류가 발생했습니다",
            details={"error": str(e)}
        )


@router.get("/stats")
async def get_rag_stats(
    request: Request,
    user_id: str = Depends(get_current_user_id)
):
    """
    RAG 데이터베이스 통계

    벡터 데이터베이스의 통계 정보를 반환합니다.

    Args:
        user_id: 현재 사용자 ID

    Returns:
        Dict: RAG DB 통계
            - total_cases: 전체 케이스 수
            - domains: 도메인별 분포
            - last_updated: 마지막 업데이트 시간

    Example:
        ```json
        {
            "total_cases": 1234,
            "domains": {
                "finance": 450,
                "healthcare": 320,
                "manufacturing": 464
            },
            "collections": {
                "time_series_patterns": 800,
                "preprocessing_pipelines": 234,
                "business_insights": 200
            },
            "last_updated": "2024-01-15T10:30:00Z"
        }
        ```
    """
    rag_service = request.app.state.rag_service

    try:
        from datetime import datetime

        # ChromaDB 컬렉션 통계
        stats = {
            "total_cases": 0,
            "domains": {},
            "collections": {},
            "last_updated": datetime.utcnow().isoformat()
        }

        # 각 컬렉션의 통계 수집
        for collection_name, collection in rag_service.collections.items():
            try:
                count = collection.count()
                stats["collections"][collection_name] = count
                stats["total_cases"] += count
            except:
                stats["collections"][collection_name] = 0

        # TODO: 도메인별 분포 계산 (실제 쿼리 필요)
        stats["domains"] = {
            "finance": 0,
            "healthcare": 0,
            "manufacturing": 0,
            "retail": 0,
            "other": 0
        }

        return stats

    except Exception as e:
        raise RAGServiceException(
            message="통계 조회 중 오류가 발생했습니다",
            details={"error": str(e)}
        )


@router.post("/search-preprocessing")
async def search_preprocessing_pipelines(
    request: Request,
    data_characteristics: dict,
    top_k: int = 5,
    user_id: str = Depends(get_current_user_id)
):
    """
    전처리 파이프라인 검색

    데이터 특성과 유사한 전처리 파이프라인을 검색합니다.

    Args:
        data_characteristics: 데이터 특성
        top_k: 반환할 결과 개수
        user_id: 현재 사용자 ID

    Returns:
        List[Dict]: 추천 전처리 파이프라인 목록
    """
    rag_service = request.app.state.rag_service

    try:
        recommendations = await rag_service.get_preprocessing_recommendations(
            data_characteristics=data_characteristics
        )

        return {
            "recommendations": recommendations[:top_k],
            "total_found": len(recommendations)
        }

    except Exception as e:
        raise RAGServiceException(
            message="전처리 파이프라인 검색 중 오류가 발생했습니다",
            details={"error": str(e)}
        )


@router.post("/search-insights")
async def search_business_insights(
    request: Request,
    query_embedding: List[float],
    domain: Optional[str] = None,
    top_k: int = 5,
    user_id: str = Depends(get_current_user_id)
):
    """
    비즈니스 인사이트 검색

    유사한 비즈니스 상황의 인사이트를 검색합니다.

    Args:
        query_embedding: 쿼리 임베딩 벡터
        domain: 도메인 필터
        top_k: 반환할 결과 개수
        user_id: 현재 사용자 ID

    Returns:
        List[Dict]: 유사 인사이트 목록
    """
    rag_service = request.app.state.rag_service

    try:
        insights = await rag_service.search_business_insights(
            query_embedding=query_embedding,
            domain=domain,
            top_k=top_k
        )

        return {
            "insights": insights,
            "total_found": len(insights),
            "domain_filter": domain
        }

    except Exception as e:
        raise RAGServiceException(
            message="인사이트 검색 중 오류가 발생했습니다",
            details={"error": str(e)}
        )


@router.post("/index-pipeline")
async def index_preprocessing_pipeline(
    request: Request,
    pipeline_data: dict,
    embedding: List[float],
    metadata: dict,
    user_id: str = Depends(get_current_user_id)
):
    """
    전처리 파이프라인 인덱싱

    성공한 전처리 파이프라인을 저장합니다.

    Args:
        pipeline_data: 파이프라인 데이터
        embedding: 임베딩 벡터
        metadata: 메타데이터
        user_id: 현재 사용자 ID

    Returns:
        Dict: 인덱싱 결과
    """
    rag_service = request.app.state.rag_service

    try:
        metadata["indexed_by"] = user_id

        pipeline_id = await rag_service.index_preprocessing_pipeline(
            pipeline_data=pipeline_data,
            embedding=embedding,
            metadata=metadata
        )

        return {
            "pipeline_id": pipeline_id,
            "status": "success",
            "message": "전처리 파이프라인이 성공적으로 인덱싱되었습니다"
        }

    except Exception as e:
        raise RAGServiceException(
            message="파이프라인 인덱싱 중 오류가 발생했습니다",
            details={"error": str(e)}
        )
