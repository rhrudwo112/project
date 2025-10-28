"""
RAG 서비스 인터페이스 및 구현
ChromaDB를 사용한 벡터 검색 및 인덱싱을 처리합니다.
"""

from abc import abstractmethod
from typing import Any, Dict, List, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
import pandas as pd
from datetime import datetime

from .base_service import BaseService
from ..core.config import settings
from ..core.exceptions import RAGServiceException


def _default_json_encoder(obj):
    """
    Custom JSON encoder for handling Pandas Timestamp and datetime objects.

    Args:
        obj: Object to encode

    Returns:
        ISO format string for datetime-like objects

    Raises:
        TypeError: For non-serializable objects
    """
    if isinstance(obj, (datetime, pd.Timestamp)):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


class RAGServiceInterface(BaseService):
    """RAG 서비스 인터페이스"""

    @abstractmethod
    async def search_similar_patterns(
        self,
        query_embedding: List[float],
        domain: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        유사 패턴 검색

        Args:
            query_embedding: 쿼리 임베딩 벡터
            domain: 도메인 필터 (선택)
            top_k: 반환할 결과 개수

        Returns:
            List[Dict]: 유사 패턴 목록
        """
        pass

    @abstractmethod
    async def index_new_pattern(
        self,
        pattern_data: Dict[str, Any],
        embedding: List[float],
        metadata: Dict[str, Any]
    ) -> str:
        """
        새 패턴 인덱싱

        Args:
            pattern_data: 패턴 데이터
            embedding: 임베딩 벡터
            metadata: 메타데이터

        Returns:
            str: 인덱싱된 패턴 ID
        """
        pass

    @abstractmethod
    async def get_preprocessing_recommendations(
        self,
        data_characteristics: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        전처리 추천

        Args:
            data_characteristics: 데이터 특성

        Returns:
            List[Dict]: 추천 전처리 파이프라인 목록
        """
        pass


class RAGService(RAGServiceInterface):
    """ChromaDB 기반 RAG 서비스 구현"""

    def __init__(self, embedding_service=None):
        super().__init__()
        self.client: Optional[chromadb.Client] = None
        self.collections: Dict[str, Any] = {}
        self.embedding_service = embedding_service

    async def initialize(self) -> None:
        """ChromaDB 클라이언트 초기화"""
        try:
            # ChromaDB 모드에 따라 클라이언트 생성
            if settings.CHROMADB_MODE == "in-memory":
                # In-Memory Mode (서버 불필요)
                self.client = chromadb.Client(
                    settings=ChromaSettings(
                        anonymized_telemetry=settings.CHROMADB_ANONYMIZED_TELEMETRY
                    )
                )
                self._log_info("ChromaDB 인메모리 모드로 초기화되었습니다")
            else:  # persistent 모드가 기본값
                # Persistent Mode (로컬 디스크 저장 - 아키텍처 2.0 기준)
                self.client = chromadb.PersistentClient(
                    path=settings.CHROMADB_LOCAL_PATH,
                    settings=ChromaSettings(
                        anonymized_telemetry=settings.CHROMADB_ANONYMIZED_TELEMETRY
                    )
                )
                print(f"✅ ChromaDB Persistent 모드로 초기화: {settings.CHROMADB_LOCAL_PATH}")
                self._log_info(f"ChromaDB Persistent 모드로 초기화되었습니다: {settings.CHROMADB_LOCAL_PATH}")
                self._log_info(f"  └─ Telemetry: {'활성화' if settings.CHROMADB_ANONYMIZED_TELEMETRY else '비활성화'}")

            # 컬렉션 초기화
            await self._initialize_collections()

            self._initialized = True
            self._log_info("RAG 서비스가 초기화되었습니다")

        except Exception as e:
            self._log_error(f"RAG 서비스 초기화 실패: {str(e)}")
            self._log_warning("RAG 없이 로컬 모드로 실행됩니다")
            self._initialized = True
            self.client = None

    async def _initialize_collections(self) -> None:
        """ChromaDB 컬렉션 초기화 (5개 컬렉션)"""
        collection_names = [
            "time_series_patterns",
            "preprocessing_pipelines",
            "business_insights",
            "anomaly_patterns",
            "finetuned_models"  # Fine-tuned 모델 메타데이터 (아키텍처 2.0 신규)
        ]

        for name in collection_names:
            try:
                # 컬렉션 가져오기 또는 생성
                collection = self.client.get_or_create_collection(
                    name=name,
                    metadata={"description": f"{name} collection"}
                )
                self.collections[name] = collection
                self._log_info(f"컬렉션 '{name}' 초기화 완료")
            except Exception as e:
                self._log_error(f"컬렉션 '{name}' 초기화 실패: {str(e)}")
                raise

    async def health_check(self) -> Dict[str, Any]:
        """헬스 체크"""
        try:
            if not self.client:
                return {
                    "status": "unhealthy",
                    "details": "클라이언트가 초기화되지 않았습니다"
                }

            # ChromaDB 연결 확인
            heartbeat = self.client.heartbeat()

            # 컬렉션 개수 확인
            collections_count = len(self.collections)

            return {
                "status": "healthy",
                "details": {
                    "heartbeat": heartbeat,
                    "collections": collections_count,
                    "collection_names": list(self.collections.keys())
                }
            }

        except Exception as e:
            self._log_error(f"헬스 체크 실패: {str(e)}")
            return {
                "status": "unhealthy",
                "details": {"error": str(e)}
            }

    async def shutdown(self) -> None:
        """서비스 종료"""
        self.client = None
        self.collections = {}
        self._initialized = False
        self._log_info("RAG 서비스가 종료되었습니다")

    def set_embedding_service(self, embedding_service):
        """
        EmbeddingService 설정 (순환 의존성 방지)

        Args:
            embedding_service: EmbeddingService 인스턴스
        """
        self.embedding_service = embedding_service
        self._log_info("EmbeddingService가 RAGService에 연결되었습니다")

    async def search_similar_patterns(
        self,
        query_embedding: List[float],
        domain: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        유사 패턴 검색

        벡터 유사도 기반으로 과거 패턴을 검색합니다.
        """
        # RAG 서비스가 비활성화되어 있으면 빈 결과 반환
        if not self.client:
            self._log_warning("RAG 서비스가 비활성화되어 있습니다. 빈 결과를 반환합니다.")
            return []

        try:
            collection = self.collections.get("time_series_patterns")
            if not collection:
                self._log_warning("패턴 컬렉션을 찾을 수 없습니다")
                return []

            # 검색 쿼리 구성
            where_filter = {"domain": domain} if domain else None

            # 유사도 검색
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_filter
            )

            # 결과 포맷팅
            similar_patterns = []
            if results["ids"] and len(results["ids"][0]) > 0:
                for i in range(len(results["ids"][0])):
                    pattern = {
                        "case_id": results["ids"][0][i],
                        "similarity_score": 1 - results["distances"][0][i],  # 거리를 유사도로 변환
                        "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                        "document": results["documents"][0][i] if results["documents"] else "",
                    }
                    similar_patterns.append(pattern)

            self._log_info(f"유사 패턴 {len(similar_patterns)}개 검색 완료")
            return similar_patterns

        except Exception as e:
            self._log_error(f"패턴 검색 실패: {str(e)}")
            return []

    async def index_new_pattern(
        self,
        pattern_data: Dict[str, Any],
        embedding: List[float],
        metadata: Dict[str, Any]
    ) -> str:
        """
        새 패턴 인덱싱

        분석 결과를 벡터 DB에 저장하여 향후 검색에 사용합니다.
        """
        # RAG 서비스가 비활성화되어 있으면 더미 ID 반환
        if not self.client:
            self._log_warning("RAG 서비스가 비활성화되어 있습니다. 더미 ID를 반환합니다.")
            import uuid
            return str(uuid.uuid4())

        try:
            import uuid
            from datetime import datetime

            collection = self.collections.get("time_series_patterns")
            if not collection:
                self._log_warning("패턴 컬렉션을 찾을 수 없습니다")
                return str(uuid.uuid4())

            # 고유 ID 생성
            pattern_id = str(uuid.uuid4())

            # 메타데이터에 타임스탬프 추가
            metadata["created_at"] = datetime.utcnow().isoformat()

            # 문서 텍스트 생성
            document = self._create_pattern_document(pattern_data, metadata)

            # 인덱싱
            collection.add(
                ids=[pattern_id],
                embeddings=[embedding],
                metadatas=[metadata],
                documents=[document]
            )

            self._log_info(f"패턴 인덱싱 완료: {pattern_id}")
            return pattern_id

        except Exception as e:
            self._log_error(f"패턴 인덱싱 실패: {str(e)}")
            import uuid
            return str(uuid.uuid4())

    async def get_preprocessing_recommendations(
        self,
        data_characteristics: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        전처리 추천

        데이터 특성과 유사한 과거 전처리 파이프라인을 검색합니다.
        """
        # RAG 서비스가 비활성화되어 있으면 빈 결과 반환
        if not self.client:
            self._log_warning("RAG 서비스가 비활성화되어 있습니다. 빈 결과를 반환합니다.")
            return []

        try:
            collection = self.collections.get("preprocessing_pipelines")
            if not collection:
                self._log_warning("전처리 파이프라인 컬렉션이 없습니다")
                return []

            # 데이터 특성을 텍스트로 변환
            characteristics_text = self._create_characteristics_summary(data_characteristics)

            # EmbeddingService로 실제 임베딩 생성
            if self.embedding_service:
                try:
                    query_embedding = await self.embedding_service.create_text_embedding(characteristics_text)
                    self._log_info(f"전처리 추천용 임베딩 생성 완료: {len(query_embedding)}차원")
                except Exception as e:
                    self._log_warning(f"임베딩 생성 실패: {str(e)}. 빈 결과 반환")
                    return []
            else:
                self._log_warning("EmbeddingService가 설정되지 않았습니다. 빈 결과 반환")
                return []

            # 유사 파이프라인 검색
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=settings.RAG_TOP_K
            )

            # 결과 포맷팅
            recommendations = []
            if results["ids"] and len(results["ids"][0]) > 0:
                for i in range(len(results["ids"][0])):
                    rec = {
                        "pipeline_id": results["ids"][0][i],
                        "similarity_score": 1 - results["distances"][0][i],
                        "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                        "description": results["documents"][0][i] if results["documents"] else "",
                    }
                    recommendations.append(rec)

            self._log_info(f"전처리 추천 {len(recommendations)}개 생성")
            return recommendations

        except Exception as e:
            self._log_error(f"전처리 추천 실패: {str(e)}")
            return []

    def _create_characteristics_summary(self, data_characteristics: Dict[str, Any]) -> str:
        """
        데이터 특성을 텍스트로 변환

        Args:
            data_characteristics: 데이터 특성 딕셔너리

        Returns:
            str: 텍스트 요약
        """
        shape = data_characteristics.get('shape', (0, 0))
        domain = data_characteristics.get('domain', 'Unknown')
        frequency = data_characteristics.get('frequency', 'Unknown')
        missing_ratio = data_characteristics.get('missing_ratio', 0.0)
        basic_stats = data_characteristics.get('basic_stats', {})

        # 기본 통계 요약 (너무 길지 않게)
        stats_summary = str(basic_stats)[:200] if basic_stats else "통계 정보 없음"

        summary = f"""
데이터셋 특성:
- 도메인: {domain}
- 데이터 크기: {shape[0]} 행 x {shape[1]} 열
- 빈도: {frequency}
- 결측 비율: {missing_ratio:.2%}
- 기본 통계: {stats_summary}
        """.strip()

        return summary

    async def index_dataset(
        self,
        dataset_id: str,
        embedding: List[float],
        document: str,
        metadata: Dict[str, Any],
        sample_data: Optional[List[Dict]] = None
    ) -> str:
        """
        데이터셋 인덱싱 (샘플 데이터 포함)

        데이터셋 임베딩과 샘플 데이터를 ChromaDB에 저장합니다.

        Args:
            dataset_id: 데이터셋 ID
            embedding: 임베딩 벡터
            document: 데이터셋 요약 텍스트
            metadata: 메타데이터
            sample_data: 샘플 데이터 (선택)

        Returns:
            str: 인덱싱된 ID (dataset_id와 동일)
        """
        # RAG 서비스가 비활성화되어 있으면 dataset_id 반환
        if not self.client:
            self._log_warning("RAG 서비스가 비활성화되어 있습니다. ChromaDB 저장 건너뜀")
            return dataset_id

        try:
            from datetime import datetime
            import json

            collection = self.collections.get("time_series_patterns")
            if not collection:
                self._log_warning("time_series_patterns 컬렉션을 찾을 수 없습니다")
                return dataset_id

            # 샘플 데이터를 metadata에 저장 (JSON 문자열로)
            if sample_data and len(sample_data) > 0:
                # ChromaDB metadata는 단순 타입만 지원하므로 JSON 문자열로 변환
                # Pandas Timestamp 객체를 처리하기 위한 커스텀 인코더 사용
                metadata["sample_data_json"] = json.dumps(sample_data, ensure_ascii=False, default=_default_json_encoder)
                metadata["has_sample_data"] = True
                print(f"✅ 샘플 데이터 저장: {len(sample_data)}개 행")
            else:
                metadata["has_sample_data"] = False

            # 메타데이터에 타임스탬프 추가
            metadata["indexed_at"] = datetime.utcnow().isoformat()
            metadata["document_type"] = "dataset"

            # ChromaDB에 추가
            collection.add(
                ids=[dataset_id],
                embeddings=[embedding],
                metadatas=[metadata],
                documents=[document]
            )

            self._log_info(f"데이터셋 인덱싱 완료: {dataset_id}, 샘플: {len(sample_data) if sample_data else 0}행")
            return dataset_id

        except Exception as e:
            self._log_error(f"데이터셋 인덱싱 실패: {str(e)}")
            import traceback
            traceback.print_exc()
            # 실패해도 dataset_id는 반환 (임베딩 없이 계속 진행)
            return dataset_id

    async def search_similar_datasets(
        self,
        query_embedding: List[float],
        domain: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        유사 데이터셋 검색

        Args:
            query_embedding: 쿼리 임베딩 벡터
            domain: 도메인 필터 (선택)
            top_k: 반환할 결과 개수

        Returns:
            List[Dict]: 유사 데이터셋 목록
        """
        # RAG 서비스가 비활성화되어 있으면 빈 결과 반환
        if not self.client:
            self._log_warning("RAG 서비스가 비활성화되어 있습니다. 빈 결과를 반환합니다.")
            return []

        try:
            collection = self.collections.get("time_series_patterns")
            if not collection:
                self._log_warning("time_series_patterns 컬렉션을 찾을 수 없습니다")
                return []

            # 검색 쿼리 구성
            where_filter = None
            if domain:
                where_filter = {
                    "$and": [
                        {"domain": domain},
                        {"document_type": "dataset"}
                    ]
                }
            else:
                where_filter = {"document_type": "dataset"}

            # 유사도 검색
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_filter
            )

            # 결과 포맷팅 (샘플 데이터 포함)
            similar_datasets = []
            if results["ids"] and len(results["ids"][0]) > 0:
                import json
                for i in range(len(results["ids"][0])):
                    metadata = results["metadatas"][0][i] if results["metadatas"] else {}

                    # 샘플 데이터 파싱 (JSON 문자열 → Python 객체)
                    sample_data = None
                    if metadata.get("has_sample_data") and "sample_data_json" in metadata:
                        try:
                            sample_data = json.loads(metadata["sample_data_json"])
                        except Exception as e:
                            print(f"⚠️ 샘플 데이터 파싱 실패: {str(e)}")
                            sample_data = None

                    dataset = {
                        "dataset_id": results["ids"][0][i],
                        "similarity_score": 1 - results["distances"][0][i],  # 거리를 유사도로 변환
                        "metadata": metadata,
                        "summary": results["documents"][0][i] if results["documents"] else "",
                        "sample_data": sample_data  # ★ 새로 추가
                    }
                    similar_datasets.append(dataset)

            self._log_info(f"유사 데이터셋 {len(similar_datasets)}개 검색 완료")
            return similar_datasets

        except Exception as e:
            self._log_error(f"유사 데이터셋 검색 실패: {str(e)}")
            return []

    async def index_preprocessing_pipeline(
        self,
        pipeline_data: Dict[str, Any],
        embedding: List[float],
        metadata: Dict[str, Any]
    ) -> str:
        """
        전처리 파이프라인 인덱싱

        성공한 전처리 파이프라인을 저장합니다.
        """
        # RAG 서비스가 비활성화되어 있으면 더미 ID 반환
        if not self.client:
            self._log_warning("RAG 서비스가 비활성화되어 있습니다. 더미 ID를 반환합니다.")
            import uuid
            return str(uuid.uuid4())

        try:
            import uuid
            from datetime import datetime

            collection = self.collections.get("preprocessing_pipelines")
            if not collection:
                self._log_warning("전처리 파이프라인 컬렉션을 찾을 수 없습니다")
                return str(uuid.uuid4())

            pipeline_id = str(uuid.uuid4())
            metadata["created_at"] = datetime.utcnow().isoformat()

            document = self._create_pipeline_document(pipeline_data, metadata)

            collection.add(
                ids=[pipeline_id],
                embeddings=[embedding],
                metadatas=[metadata],
                documents=[document]
            )

            self._log_info(f"전처리 파이프라인 인덱싱 완료: {pipeline_id}")
            return pipeline_id

        except Exception as e:
            self._log_error(f"파이프라인 인덱싱 실패: {str(e)}")
            import uuid
            return str(uuid.uuid4())

    async def search_business_insights(
        self,
        query_embedding: List[float],
        domain: Optional[str] = None,
        task_type: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        비즈니스 인사이트 검색

        유사한 비즈니스 상황의 인사이트를 검색합니다.

        Args:
            query_embedding: 쿼리 임베딩 벡터
            domain: 도메인 필터 (선택)
            task_type: 태스크 타입 필터 (선택)
            top_k: 반환할 결과 개수

        Returns:
            List[Dict]: 유사 인사이트 목록
        """
        # RAG 서비스가 비활성화되어 있으면 빈 결과 반환
        if not self.client:
            self._log_warning("RAG 서비스가 비활성화되어 있습니다. 빈 결과를 반환합니다.")
            return []

        try:
            collection = self.collections.get("business_insights")
            if not collection:
                self._log_warning("비즈니스 인사이트 컬렉션이 없습니다")
                return []

            # 필터 구성
            where_filter = None
            if domain and task_type:
                where_filter = {
                    "$and": [
                        {"domain": domain},
                        {"task_type": task_type}
                    ]
                }
            elif domain:
                where_filter = {"domain": domain}
            elif task_type:
                where_filter = {"task_type": task_type}

            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_filter
            )

            insights = []
            if results["ids"] and len(results["ids"][0]) > 0:
                for i in range(len(results["ids"][0])):
                    insight = {
                        "insight_id": results["ids"][0][i],
                        "similarity_score": 1 - results["distances"][0][i],
                        "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                        "content": results["documents"][0][i] if results["documents"] else "",
                    }
                    insights.append(insight)

            self._log_info(f"비즈니스 인사이트 {len(insights)}개 검색 (domain={domain}, task_type={task_type})")
            return insights

        except Exception as e:
            self._log_error(f"인사이트 검색 실패: {str(e)}")
            return []

    async def index_business_insight(
        self,
        insight_id: str,
        insight_description: str,
        embedding: List[float],
        metadata: Dict[str, Any]
    ) -> str:
        """
        비즈니스 인사이트 인덱싱

        사용자가 선택한 인사이트를 ChromaDB에 저장합니다.

        Args:
            insight_id: 인사이트 고유 ID
            insight_description: 인사이트 설명 (embedding 대상)
            embedding: 임베딩 벡터
            metadata: 메타데이터
                - domain: 도메인
                - task_type: 태스크 타입
                - dataset_id: 데이터셋 ID
                - user_id: 사용자 ID
                - row_count, frequency, has_seasonality 등 데이터셋 특성
                - advanced_analysis 주요 필드

        Returns:
            str: 인덱싱된 ID
        """
        # RAG 서비스가 비활성화되어 있으면 insight_id 반환
        if not self.client:
            self._log_warning("RAG 서비스가 비활성화되어 있습니다. ChromaDB 저장 건너뜀")
            return insight_id

        try:
            import json
            from datetime import datetime

            collection = self.collections.get("business_insights")
            if not collection:
                self._log_warning("business_insights 컬렉션을 찾을 수 없습니다")
                return insight_id

            # 메타데이터에 타임스탬프 추가
            metadata["indexed_at"] = datetime.utcnow().isoformat()
            metadata["document_type"] = "user_selected_insight"

            # ChromaDB는 단순 타입만 지원하므로 복잡한 객체는 JSON 문자열로 변환
            if "advanced_analysis" in metadata and isinstance(metadata["advanced_analysis"], dict):
                metadata["advanced_analysis_json"] = json.dumps(
                    metadata["advanced_analysis"],
                    ensure_ascii=False,
                    default=_default_json_encoder
                )
                del metadata["advanced_analysis"]  # 원본 딕셔너리는 제거

            # 문서 텍스트 생성 (인사이트 설명 + 메타데이터 요약)
            document = self._create_insight_document(insight_description, metadata)

            # ChromaDB에 추가
            collection.add(
                ids=[insight_id],
                embeddings=[embedding],
                metadatas=[metadata],
                documents=[document]
            )

            self._log_info(f"비즈니스 인사이트 인덱싱 완료: {insight_id}")
            return insight_id

        except Exception as e:
            self._log_error(f"비즈니스 인사이트 인덱싱 실패: {str(e)}")
            import traceback
            traceback.print_exc()
            # 실패해도 insight_id는 반환 (ChromaDB 없이 계속 진행)
            return insight_id

    def _create_insight_document(self, insight_description: str, metadata: Dict[str, Any]) -> str:
        """
        인사이트 문서 텍스트 생성

        Args:
            insight_description: 인사이트 설명
            metadata: 메타데이터

        Returns:
            str: 문서 텍스트
        """
        domain = metadata.get("domain", "Unknown")
        task_type = metadata.get("task_type", "Unknown")
        frequency = metadata.get("frequency", "Unknown")

        doc = f"도메인: {domain}\n"
        doc += f"분석 과제: {task_type}\n"
        doc += f"데이터 빈도: {frequency}\n"
        doc += f"인사이트: {insight_description}\n"

        # 데이터셋 특성 추가
        if "has_seasonality" in metadata:
            doc += f"계절성: {metadata['has_seasonality']}\n"
        if "trend_direction" in metadata:
            doc += f"트렌드: {metadata['trend_direction']}\n"
        if "outlier_count" in metadata:
            doc += f"이상치: {metadata['outlier_count']}개\n"

        return doc

    async def index_preprocessing_pipeline(
        self,
        pipeline_id: str,
        pipeline_description: str,
        embedding: List[float],
        metadata: Dict[str, Any]
    ) -> str:
        """
        전처리 파이프라인 인덱싱

        사용자가 선택하고 실행한 전처리 파이프라인을 ChromaDB에 저장합니다.

        Args:
            pipeline_id: 파이프라인 고유 ID
            pipeline_description: 파이프라인 설명 (단계 + 데이터 특성)
            embedding: 임베딩 벡터
            metadata: 메타데이터
                - pipeline_name: 파이프라인 이름
                - task_type: 태스크 타입
                - domain: 도메인
                - steps_count: 단계 개수
                - steps_summary: 단계 요약
                - execution_success: 실행 성공 여부
                - processing_time: 처리 시간
                - has_seasonality, trend_direction 등 데이터셋 특성

        Returns:
            str: 인덱싱된 ID
        """
        if not self.client:
            self._log_warning("RAG 서비스가 비활성화되어 있습니다. ChromaDB 저장 건너뜀")
            return pipeline_id

        try:
            import json
            from datetime import datetime

            collection = self.collections.get("preprocessing_pipelines")
            if not collection:
                self._log_warning("preprocessing_pipelines 컬렉션을 찾을 수 없습니다")
                return pipeline_id

            # 메타데이터에 타임스탬프 추가
            metadata["indexed_at"] = datetime.utcnow().isoformat()
            metadata["document_type"] = "user_selected_pipeline"

            # 복잡한 객체는 JSON 문자열로 변환
            metadata_copy = metadata.copy()
            for key in list(metadata_copy.keys()):
                if isinstance(metadata_copy[key], (dict, list)) and key != "steps_summary":
                    metadata_copy[f"{key}_json"] = json.dumps(
                        metadata_copy[key],
                        ensure_ascii=False,
                        default=_default_json_encoder
                    )
                    del metadata_copy[key]

            # 문서 텍스트 생성
            document = self._create_preprocessing_pipeline_document(
                pipeline_description,
                metadata_copy
            )

            # ChromaDB에 추가
            collection.add(
                ids=[pipeline_id],
                embeddings=[embedding],
                metadatas=[metadata_copy],
                documents=[document]
            )

            self._log_info(f"전처리 파이프라인 인덱싱 완료: {pipeline_id}")
            return pipeline_id

        except Exception as e:
            self._log_error(f"전처리 파이프라인 인덱싱 실패: {str(e)}")
            import traceback
            traceback.print_exc()
            return pipeline_id

    def _create_preprocessing_pipeline_document(
        self,
        pipeline_description: str,
        metadata: Dict[str, Any]
    ) -> str:
        """
        전처리 파이프라인 문서 텍스트 생성

        Args:
            pipeline_description: 파이프라인 설명
            metadata: 메타데이터

        Returns:
            str: 문서 텍스트
        """
        domain = metadata.get("domain", "Unknown")
        task_type = metadata.get("task_type", "Unknown")
        pipeline_name = metadata.get("pipeline_name", "Unknown")
        steps_summary = metadata.get("steps_summary", "N/A")

        doc = f"도메인: {domain}\n"
        doc += f"분석 과제: {task_type}\n"
        doc += f"파이프라인: {pipeline_name}\n"
        doc += f"전처리 단계: {steps_summary}\n"
        doc += f"\n설명:\n{pipeline_description}\n"

        # 데이터셋 특성 추가
        if "has_seasonality" in metadata:
            doc += f"\n계절성: {metadata['has_seasonality']}"
        if "trend_direction" in metadata:
            doc += f", 트렌드: {metadata['trend_direction']}"
        if "outlier_count" in metadata:
            doc += f", 이상치: {metadata['outlier_count']}개"

        return doc

    async def search_preprocessing_pipelines(
        self,
        query_embedding: List[float],
        task_type: str = None,
        domain: str = None,
        data_characteristics: Dict[str, Any] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        유사한 전처리 파이프라인 검색

        Args:
            query_embedding: 쿼리 임베딩
            task_type: 태스크 타입 필터 (선택)
            domain: 도메인 필터 (선택)
            data_characteristics: 데이터 특성 (계절성, 트렌드 등)
            top_k: 반환할 결과 개수

        Returns:
            List[Dict]: 유사한 파이프라인 목록
        """
        if not self.client:
            self._log_warning("RAG 서비스가 비활성화되어 있습니다")
            return []

        try:
            collection = self.collections.get("preprocessing_pipelines")
            if not collection:
                self._log_warning("preprocessing_pipelines 컬렉션을 찾을 수 없습니다")
                return []

            # where 필터 구성
            where_filters = {"document_type": "user_selected_pipeline"}

            if task_type:
                where_filters["task_type"] = task_type

            if domain:
                where_filters["domain"] = domain

            # 실행 성공한 파이프라인만
            where_filters["execution_success"] = True

            # ChromaDB 쿼리
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, 10),
                where=where_filters if len(where_filters) > 1 else None
            )

            # 결과 포맷팅
            pipelines = []
            if results and "metadatas" in results and len(results["metadatas"]) > 0:
                metadatas = results["metadatas"][0]
                documents = results.get("documents", [[]])[0]
                distances = results.get("distances", [[]])[0]

                for idx, metadata in enumerate(metadatas):
                    pipeline_info = {
                        "pipeline_id": metadata.get("pipeline_id", ""),
                        "pipeline_name": metadata.get("pipeline_name", "Unknown"),
                        "task_type": metadata.get("task_type", ""),
                        "domain": metadata.get("domain", ""),
                        "steps_summary": metadata.get("steps_summary", ""),
                        "confidence": metadata.get("confidence", 0.0),
                        "execution_success": metadata.get("execution_success", False),
                        "processing_time": metadata.get("processing_time", 0.0),
                        "similarity_score": 1.0 - (distances[idx] if idx < len(distances) else 0.5),
                        "document": documents[idx] if idx < len(documents) else "",
                        # 데이터셋 특성
                        "has_seasonality": metadata.get("has_seasonality", False),
                        "trend_direction": metadata.get("trend_direction", "flat"),
                        "outlier_count": metadata.get("outlier_count", 0)
                    }
                    pipelines.append(pipeline_info)

            self._log_info(f"전처리 파이프라인 검색 완료: {len(pipelines)}개 발견")
            return pipelines

        except Exception as e:
            self._log_error(f"전처리 파이프라인 검색 실패: {str(e)}")
            import traceback
            traceback.print_exc()
            return []

    # ===== 헬퍼 메서드 =====

    def _create_pattern_document(self, pattern_data: Dict[str, Any], metadata: Dict[str, Any]) -> str:
        """패턴 문서 텍스트 생성"""
        domain = metadata.get("domain", "Unknown")
        pattern_type = metadata.get("pattern_type", "Unknown")

        doc = f"도메인: {domain}\n"
        doc += f"패턴 타입: {pattern_type}\n"
        doc += f"설명: {pattern_data.get('description', 'N/A')}\n"

        return doc

    def _create_pipeline_document(self, pipeline_data: Dict[str, Any], metadata: Dict[str, Any]) -> str:
        """파이프라인 문서 텍스트 생성"""
        name = pipeline_data.get("name", "Unknown")
        steps = pipeline_data.get("steps", [])

        doc = f"파이프라인: {name}\n"
        doc += f"단계: {', '.join([s.get('step', '') for s in steps])}\n"
        doc += f"설명: {pipeline_data.get('description', 'N/A')}\n"

        return doc

    # ===== 범용 임베딩 인덱싱 메서드 =====

    async def index_embedding(
        self,
        collection_name: str,
        embedding_id: str,
        embedding: List[float],
        metadata: Dict[str, Any]
    ) -> str:
        """
        임베딩 인덱싱

        Args:
            collection_name: 컬렉션 이름
            embedding_id: 임베딩 ID
            embedding: 임베딩 벡터
            metadata: 메타데이터

        Returns:
            str: 인덱싱된 ID
        """
        try:
            if not self.client:
                raise RAGServiceException("ChromaDB가 초기화되지 않았습니다")

            # 컬렉션 가져오기 또는 생성
            collection = await self._get_or_create_collection(collection_name)

            # 임베딩 추가
            collection.add(
                ids=[embedding_id],
                embeddings=[embedding],
                metadatas=[metadata],
                documents=[f"Embedding for {metadata.get('dataset_id', 'unknown')}"]
            )

            self._log_info(f"임베딩 인덱싱 완료: {embedding_id} in {collection_name}")
            return embedding_id

        except Exception as e:
            self._log_error(f"임베딩 인덱싱 실패: {str(e)}")
            raise RAGServiceException(f"임베딩 인덱싱 실패: {str(e)}")

    async def get_embedding(
        self,
        collection_name: str,
        embedding_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        임베딩 조회

        Args:
            collection_name: 컬렉션 이름
            embedding_id: 임베딩 ID

        Returns:
            Optional[Dict]: 임베딩 정보
        """
        try:
            if not self.client:
                raise RAGServiceException("ChromaDB가 초기화되지 않았습니다")

            collection = await self._get_or_create_collection(collection_name)

            results = collection.get(
                ids=[embedding_id],
                include=["embeddings", "metadatas", "documents"]
            )

            if not results["ids"]:
                return None

            return {
                "embedding_id": results["ids"][0],
                "embedding": results["embeddings"][0] if results["embeddings"] else None,
                "metadata": results["metadatas"][0] if results["metadatas"] else {},
                "document": results["documents"][0] if results["documents"] else ""
            }

        except Exception as e:
            self._log_error(f"임베딩 조회 실패: {str(e)}")
            return None

    async def search_similar(
        self,
        collection_name: str,
        query_embedding: List[float],
        top_k: int = 5,
        where: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        유사 임베딩 검색

        Args:
            collection_name: 컬렉션 이름
            query_embedding: 쿼리 임베딩 벡터
            top_k: 반환할 결과 개수
            where: 메타데이터 필터 (선택)

        Returns:
            List[Dict]: 유사 임베딩 목록
        """
        try:
            if not self.client:
                raise RAGServiceException("ChromaDB가 초기화되지 않았습니다")

            collection = await self._get_or_create_collection(collection_name)

            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where,
                include=["embeddings", "metadatas", "documents", "distances"]
            )

            similar_items = []
            if results and results["ids"] and len(results["ids"]) > 0:
                for i in range(len(results["ids"][0])):
                    item = {
                        "id": results["ids"][0][i],
                        "similarity_score": 1 - results["distances"][0][i],
                        "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                        "document": results["documents"][0][i] if results["documents"] else "",
                        "embedding": results["embeddings"][0][i] if results["embeddings"] else None
                    }
                    similar_items.append(item)

            self._log_info(f"유사 임베딩 {len(similar_items)}개 검색 완료")
            return similar_items

        except Exception as e:
            self._log_error(f"유사 임베딩 검색 실패: {str(e)}")
            return []

    async def _get_or_create_collection(self, collection_name: str):
        """
        컬렉션 가져오기 또는 생성

        Args:
            collection_name: 컬렉션 이름

        Returns:
            ChromaDB Collection 객체
        """
        try:
            # 캐시에 있으면 반환
            if collection_name in self.collections:
                return self.collections[collection_name]

            # 없으면 생성
            collection = self.client.get_or_create_collection(
                name=collection_name,
                metadata={"description": f"{collection_name} collection"}
            )

            # 캐시에 저장
            self.collections[collection_name] = collection
            self._log_info(f"컬렉션 '{collection_name}' 생성 또는 로드 완료")

            return collection

        except Exception as e:
            self._log_error(f"컬렉션 '{collection_name}' 생성 실패: {str(e)}")
            raise RAGServiceException(f"컬렉션 생성 실패: {str(e)}")
