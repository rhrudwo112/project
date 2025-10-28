"""
ChromaDB 초기화 스크립트
6개의 ChromaDB 컬렉션을 생성합니다.
"""

import sys
import os
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import asyncio
import chromadb
from loguru import logger
from app.core.config import settings


# ChromaDB 컬렉션 목록
COLLECTIONS = [
    {
        "name": "representation_learning_embeddings",
        "description": "MOMENT 기반 시계열 임베딩 저장",
        "metadata": {"type": "representation_learning"}
    },
    {
        "name": "finetuned_models_metadata",
        "description": "Fine-tuned 모델 메타데이터",
        "metadata": {"type": "finetuning"}
    },
    {
        "name": "task_recommendations",
        "description": "Task 추천 RAG 컨텍스트",
        "metadata": {"type": "agent_rag"}
    },
    {
        "name": "insight_recommendations",
        "description": "Insight 추천 RAG 컨텍스트",
        "metadata": {"type": "agent_rag"}
    },
    {
        "name": "preprocessing_recommendations",
        "description": "Preprocessing 추천 RAG 컨텍스트",
        "metadata": {"type": "agent_rag"}
    },
    {
        "name": "business_insights",
        "description": "비즈니스 인사이트 저장소",
        "metadata": {"type": "knowledge_base"}
    }
]


async def init_chromadb():
    """ChromaDB 초기화 및 컬렉션 생성"""
    try:
        logger.info("🚀 ChromaDB 초기화 시작")
        logger.info(f"  ├─ 모드: {settings.CHROMADB_MODE}")
        logger.info(f"  └─ 경로: {settings.CHROMADB_PERSIST_PATH}")

        # ChromaDB 클라이언트 생성
        if settings.CHROMADB_MODE == "persistent":
            # Persistent 모드
            persist_path = Path(settings.CHROMADB_PERSIST_PATH)
            persist_path.mkdir(parents=True, exist_ok=True)

            client = chromadb.PersistentClient(path=str(persist_path))
            logger.info(f"✅ Persistent 클라이언트 생성 완료: {persist_path}")

        elif settings.CHROMADB_MODE == "http":
            # HTTP 모드
            client = chromadb.HttpClient(
                host=settings.CHROMADB_HOST,
                port=settings.CHROMADB_PORT
            )
            logger.info(f"✅ HTTP 클라이언트 생성 완료: {settings.chromadb_url}")

        else:
            # In-memory 모드 (기본)
            client = chromadb.Client()
            logger.info("✅ In-memory 클라이언트 생성 완료")

        # 기존 컬렉션 조회
        existing_collections = {col.name for col in client.list_collections()}
        logger.info(f"\n📊 기존 컬렉션: {len(existing_collections)}개")

        # 컬렉션 생성
        created_count = 0
        skipped_count = 0

        for collection_info in COLLECTIONS:
            name = collection_info["name"]
            description = collection_info["description"]
            metadata = collection_info["metadata"]

            if name in existing_collections:
                logger.info(f"  ├─ ⏭️  컬렉션 존재: {name}")
                skipped_count += 1
            else:
                try:
                    collection = client.create_collection(
                        name=name,
                        metadata={
                            "description": description,
                            **metadata
                        }
                    )
                    logger.info(f"  ├─ ✅ 컬렉션 생성: {name}")
                    created_count += 1
                except Exception as e:
                    logger.error(f"  ├─ ❌ 컬렉션 생성 실패: {name} - {str(e)}")

        # 최종 컬렉션 목록 확인
        final_collections = client.list_collections()
        logger.info(f"\n📊 최종 컬렉션 목록:")
        for col in final_collections:
            logger.info(f"  ├─ {col.name}: {col.metadata.get('description', 'N/A')}")

        logger.info(f"\n✅ ChromaDB 초기화 완료")
        logger.info(f"  ├─ 생성: {created_count}개")
        logger.info(f"  ├─ 기존: {skipped_count}개")
        logger.info(f"  └─ 총: {len(final_collections)}개")

        return True

    except Exception as e:
        logger.error(f"❌ ChromaDB 초기화 실패: {str(e)}")
        return False


async def main():
    """메인 실행 함수"""
    logger.info("=" * 60)
    logger.info("ChromaDB 초기화 스크립트")
    logger.info("=" * 60)

    success = await init_chromadb()

    if success:
        logger.info("\n🎉 ChromaDB 초기화가 성공적으로 완료되었습니다!")
        return 0
    else:
        logger.error("\n❌ ChromaDB 초기화 중 오류가 발생했습니다.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
