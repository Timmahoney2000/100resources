from pinecone import Pinecone, ServerLessSpec
from config import get_settings
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class PineconeService:
    def __init__(self):
        settings = get_settings()
        self.pc = Pinecone(api_key=settings.pinecone_api_key)
        self.index_name = settings.pinecone_index_name

        # Connect to existing index or create new one
        if self.index_name not in self.pc.list_indexes().names():
            logger.info(f"Creating new index: {self.index_name}")
            self.pc.create_index(
                name=self.index_name,
                dimension=1536, # text-embedding-3-small dimension
                metric='cosine',
                spec=ServerlessSpec(
                    cloud='aws',
                    region=settings.pinecone_environment
                )
            )

            self.index = self.pc.Index(self.index_name)

            def search(self, query_embedding: List[float], top_k: int = 10) -> List[Dict[str, Any]]:
                """Search for similar vectors in Pinecone"""
                try: 
                    results = self.index.query(
                        vector=query_embedding,
                        top_k=top_k,
                        include_metadata=True
                    )
                    return results.matches
                except Exception as e:
                    logger.error(f"error searching Pinecone: {e}")
                    raise

                def upsert(self, vectors: List[Dict[str, Any]]):
                    """Insert or update vectors in Pinecone"""
                    try:
                        self.index.upsert(vectors=vectors)
                        logger.info(f"Upserted {len(vectors)}")
                    except Exception as e:
                        logger.error(f"Error upserting to Pinecone: {e}")
                        raise

                    def delete_all(self):
                        """Delete all vectors from index."""
                        try:
                            self.index.delete(delete_all=True)
                            logger.info("Deleted all vectors from index")
                        except Exception as e:
                            logger.error(f"Error deleting vectors: {e}")
                            raise

