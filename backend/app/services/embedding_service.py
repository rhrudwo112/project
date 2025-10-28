"""
임베딩 서비스
데이터셋 임베딩 생성 및 관리를 처리합니다.
"""

from abc import abstractmethod
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
from openai import AsyncOpenAI

from .base_service import BaseService
from ..core.config import settings
from ..core.exceptions import ServiceException


class EmbeddingServiceInterface(BaseService):
    """임베딩 서비스 인터페이스"""

    @abstractmethod
    async def create_dataset_embedding(
        self,
        data: pd.DataFrame,
        metadata: Dict[str, Any]
    ) -> Tuple[List[float], Dict[str, Any]]:
        """
        데이터셋 임베딩 생성

        Args:
            data: 데이터프레임
            metadata: 메타데이터

        Returns:
            Tuple[List[float], Dict]: (임베딩 벡터, 임베딩 메타데이터)
        """
        pass

    @abstractmethod
    async def create_text_embedding(
        self,
        text: str
    ) -> List[float]:
        """
        텍스트 임베딩 생성

        Args:
            text: 입력 텍스트

        Returns:
            List[float]: 임베딩 벡터
        """
        pass

    @abstractmethod
    async def combine_embeddings(
        self,
        embeddings: List[List[float]],
        weights: Optional[List[float]] = None
    ) -> List[float]:
        """
        여러 임베딩 결합

        Args:
            embeddings: 임베딩 벡터 리스트
            weights: 가중치 (선택)

        Returns:
            List[float]: 결합된 임베딩
        """
        pass


class EmbeddingService(EmbeddingServiceInterface):
    """임베딩 서비스 구현"""

    def __init__(self):
        super().__init__()
        self.client: Optional[AsyncOpenAI] = None
        self.embedding_model = settings.EMBEDDING_MODEL
        self.embedding_dimension = settings.EMBEDDING_DIMENSION

    async def initialize(self) -> None:
        """서비스 초기화"""
        try:
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            self._initialized = True
            self._log_info("임베딩 서비스가 초기화되었습니다")
        except Exception as e:
            self._log_error(f"임베딩 서비스 초기화 실패: {str(e)}")
            raise ServiceException(
                message="임베딩 서비스 초기화에 실패했습니다",
                details={"error": str(e)}
            )

    async def health_check(self) -> Dict[str, Any]:
        """헬스 체크"""
        try:
            if not self.client:
                return {
                    "status": "unhealthy",
                    "details": "클라이언트가 초기화되지 않았습니다"
                }

            # 간단한 임베딩 테스트
            test_embedding = await self.create_text_embedding("health check")

            return {
                "status": "healthy",
                "details": {
                    "model": self.embedding_model,
                    "dimension": len(test_embedding),
                    "api_available": True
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
        if self.client:
            await self.client.close()
        self._initialized = False
        self._log_info("임베딩 서비스가 종료되었습니다")

    async def create_dataset_embedding(
        self,
        data: pd.DataFrame,
        metadata: Dict[str, Any]
    ) -> Tuple[List[float], Dict[str, Any]]:
        """
        데이터셋 전체 임베딩 생성

        통계 정보, 메타데이터, 도메인 정보를 결합하여 임베딩 생성
        """
        try:
            # 1. 데이터셋 요약 텍스트 생성
            summary_text = self._create_dataset_summary(data, metadata)

            # 2. 텍스트 임베딩 생성
            text_embedding = await self.create_text_embedding(summary_text)

            # 3. 통계 기반 수치 임베딩 생성 (간소화된 버전)
            stats_embedding = self._create_stats_embedding(data)

            # 4. 임베딩 결합
            combined_embedding = await self.combine_embeddings(
                [text_embedding, stats_embedding],
                weights=[settings.EMBEDDING_TEXT_WEIGHT, settings.EMBEDDING_STATS_WEIGHT]
            )

            # 5. 임베딩 메타데이터
            embedding_metadata = {
                "text_embedding_dim": len(text_embedding),
                "stats_embedding_dim": len(stats_embedding),
                "combined_embedding_dim": len(combined_embedding),
                "embedding_method": "text+stats",
                "text_model": self.embedding_model,
                "summary_length": len(summary_text)
            }

            self._log_info(f"데이터셋 임베딩 생성 완료: {len(combined_embedding)}차원")
            return combined_embedding, embedding_metadata

        except Exception as e:
            self._log_error(f"데이터셋 임베딩 생성 실패: {str(e)}")
            raise ServiceException(
                message="데이터셋 임베딩 생성 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    async def create_text_embedding(
        self,
        text: str
    ) -> List[float]:
        """
        OpenAI API를 사용한 텍스트 임베딩 생성
        """
        try:
            if not self.client:
                raise ServiceException("OpenAI 클라이언트가 초기화되지 않았습니다")

            # 텍스트 길이 제한 (8000 토큰 ≈ 32000자)
            max_chars = 32000
            if len(text) > max_chars:
                text = text[:max_chars]
                self._log_warning(f"텍스트가 잘렸습니다: {len(text)}자")

            # OpenAI 임베딩 API 호출
            response = await self.client.embeddings.create(
                model=self.embedding_model,
                input=text,
                encoding_format="float"
            )

            embedding = response.data[0].embedding

            self._log_info(f"텍스트 임베딩 생성 완료: {len(embedding)}차원")
            return embedding

        except Exception as e:
            self._log_error(f"텍스트 임베딩 생성 실패: {str(e)}")
            raise ServiceException(
                message="텍스트 임베딩 생성 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    async def combine_embeddings(
        self,
        embeddings: List[List[float]],
        weights: Optional[List[float]] = None
    ) -> List[float]:
        """
        여러 임베딩을 가중 평균으로 결합
        """
        try:
            if not embeddings:
                raise ValueError("임베딩 리스트가 비어있습니다")

            # 가중치 기본값
            if weights is None:
                weights = [1.0 / len(embeddings)] * len(embeddings)

            # 가중치 정규화
            total_weight = sum(weights)
            normalized_weights = [w / total_weight for w in weights]

            # 차원 맞추기 (모두 같은 차원으로)
            target_dim = max(len(emb) for emb in embeddings)
            padded_embeddings = []

            for emb in embeddings:
                if len(emb) < target_dim:
                    # 패딩 (0으로 채움)
                    padded = emb + [0.0] * (target_dim - len(emb))
                elif len(emb) > target_dim:
                    # 잘라내기
                    padded = emb[:target_dim]
                else:
                    padded = emb
                padded_embeddings.append(padded)

            # 가중 평균 계산
            combined = np.zeros(target_dim)
            for emb, weight in zip(padded_embeddings, normalized_weights):
                combined += np.array(emb) * weight

            # 정규화 (L2 norm)
            norm = np.linalg.norm(combined)
            if norm > 0:
                combined = combined / norm

            return combined.tolist()

        except Exception as e:
            self._log_error(f"임베딩 결합 실패: {str(e)}")
            raise ServiceException(
                message="임베딩 결합 중 오류가 발생했습니다",
                details={"error": str(e)}
            )

    # ===== 헬퍼 메서드 =====

    def _create_dataset_summary(
        self,
        data: pd.DataFrame,
        metadata: Dict[str, Any]
    ) -> str:
        """
        데이터셋 요약 텍스트 생성

        RAG 검색에 사용될 풍부한 텍스트 표현 생성
        """
        # 기본 정보
        summary_parts = []

        # 1. 도메인 및 이름
        domain = metadata.get('domain', 'unknown')
        name = metadata.get('name', 'unnamed')
        description = metadata.get('description', '')

        summary_parts.append(f"데이터셋: {name}")
        summary_parts.append(f"도메인: {domain}")
        if description:
            summary_parts.append(f"설명: {description}")

        # 2. 데이터 규모
        summary_parts.append(f"행 개수: {len(data):,}개")
        summary_parts.append(f"열 개수: {len(data.columns)}개")

        # 3. 컬럼 정보
        columns_str = ", ".join(data.columns.tolist()[:20])  # 최대 20개
        if len(data.columns) > 20:
            columns_str += f" 외 {len(data.columns) - 20}개"
        summary_parts.append(f"컬럼: {columns_str}")

        # 4. 데이터 타입
        numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
        if numeric_cols:
            summary_parts.append(f"수치형 컬럼 {len(numeric_cols)}개")

        # 5. 결측치
        missing_ratio = data.isnull().sum().sum() / (len(data) * len(data.columns))
        summary_parts.append(f"결측치 비율: {missing_ratio:.2%}")

        # 6. 통계 정보 (수치형 컬럼)
        if numeric_cols:
            stats_desc = []
            for col in numeric_cols[:5]:  # 최대 5개 컬럼
                try:
                    mean_val = data[col].mean()
                    std_val = data[col].std()
                    stats_desc.append(f"{col}(평균: {mean_val:.2f}, 표준편차: {std_val:.2f})")
                except:
                    continue

            if stats_desc:
                summary_parts.append("주요 통계: " + ", ".join(stats_desc))

        # 7. 날짜 범위
        date_column = metadata.get('date_column')
        if date_column and date_column in data.columns:
            try:
                min_date = data[date_column].min()
                max_date = data[date_column].max()
                summary_parts.append(f"기간: {min_date} ~ {max_date}")
            except:
                pass

        # 8. 빈도
        frequency = metadata.get('frequency', 'unknown')
        summary_parts.append(f"데이터 빈도: {frequency}")

        # 조합
        summary_text = "\n".join(summary_parts)
        return summary_text

    def _create_stats_embedding(
        self,
        data: pd.DataFrame,
        target_dim: int = 512
    ) -> List[float]:
        """
        통계 기반 수치 임베딩 생성

        데이터의 통계적 특성을 벡터로 표현
        """
        try:
            features = []

            # 1. 기본 정보
            features.append(len(data))  # 행 개수
            features.append(len(data.columns))  # 열 개수

            # 2. 결측치 비율
            missing_ratio = data.isnull().sum().sum() / (len(data) * len(data.columns))
            features.append(missing_ratio)

            # 3. 수치형 컬럼 통계
            numeric_data = data.select_dtypes(include=[np.number])

            if len(numeric_data.columns) > 0:
                # 평균의 평균
                features.append(numeric_data.mean().mean())
                # 표준편차의 평균
                features.append(numeric_data.std().mean())
                # 최소값의 최소
                features.append(numeric_data.min().min())
                # 최대값의 최대
                features.append(numeric_data.max().max())
                # 왜도의 평균
                features.append(numeric_data.skew().mean())
                # 첨도의 평균
                features.append(numeric_data.kurtosis().mean())
            else:
                # 수치형 컬럼이 없으면 0으로 채움
                features.extend([0.0] * 6)

            # 4. 상관관계 (상위 5개 컬럼)
            if len(numeric_data.columns) >= 2:
                corr_matrix = numeric_data.corr()
                # 상관계수 절댓값의 평균
                avg_corr = np.abs(corr_matrix.values[np.triu_indices_from(corr_matrix.values, k=1)]).mean()
                features.append(avg_corr)
            else:
                features.append(0.0)

            # 5. 패딩하여 target_dim에 맞춤
            if len(features) < target_dim:
                features.extend([0.0] * (target_dim - len(features)))
            elif len(features) > target_dim:
                features = features[:target_dim]

            # 정규화 (0-1 범위)
            features_array = np.array(features)

            # NaN이나 Inf 처리
            features_array = np.nan_to_num(features_array, nan=0.0, posinf=1.0, neginf=-1.0)

            # Min-Max 정규화
            if features_array.max() > features_array.min():
                features_array = (features_array - features_array.min()) / (features_array.max() - features_array.min())

            return features_array.tolist()

        except Exception as e:
            self._log_warning(f"통계 임베딩 생성 실패 (기본값 반환): {str(e)}")
            # 실패 시 0으로 채운 벡터 반환
            return [0.0] * target_dim
