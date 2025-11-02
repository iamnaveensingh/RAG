from langchain_community.vectorstores import Qdrant
from langchain_openai import OpenAIEmbeddings
from langchain.docstore.document import Document
from qdrant_client import QdrantClient as QdrantAPIClient
from qdrant_client.models import Distance, VectorParams
from typing import List, Dict, Any
import logging

from app.config import get_settings

logger = logging.getLogger(__name__)


class QdrantService:
    def __init__(self):
        self.settings = get_settings()
        self.client = None
        self.vector_store = None
        self.collection_name = self.settings.qdrant_collection
        self.embeddings = OpenAIEmbeddings(
            model=self.settings.embedding_model,
            openai_api_key=self.settings.openai_api_key
        )

    async def initialize(self):
        """Initialize Qdrant client and create collection if needed using LangChain"""
        try:
            # Initialize raw Qdrant client for collection management
            self.client = QdrantAPIClient(
                host=self.settings.qdrant_host,
                port=self.settings.qdrant_port
            )

            # Check if collection exists, create if not
            collections = self.client.get_collections().collections
            collection_exists = any(
                col.name == self.collection_name for col in collections
            )

            if not collection_exists:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=1536,  # text-embedding-3-small dimension
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {self.collection_name}")
            else:
                logger.info(f"Collection already exists: {self.collection_name}")

            # Initialize LangChain Qdrant vector store
            self.vector_store = Qdrant(
                client=self.client,
                collection_name=self.collection_name,
                embeddings=self.embeddings
            )
            logger.info("LangChain Qdrant vector store initialized")

        except Exception as e:
            logger.error(f"Failed to initialize Qdrant: {e}")
            raise

    async def add_documents(
        self,
        texts: List[str],
        metadata: List[Dict[str, Any]]
    ):
        """Add documents to Qdrant using LangChain"""
        try:
            # Convert to LangChain Document objects
            documents = [
                Document(page_content=text, metadata=meta)
                for text, meta in zip(texts, metadata)
            ]

            # Add documents to vector store
            ids = await self.vector_store.aadd_documents(documents)
            logger.info(f"Added {len(documents)} document chunks to Qdrant using LangChain")
            return ids

        except Exception as e:
            logger.error(f"Failed to add documents to Qdrant: {e}")
            raise

    async def search(
        self,
        query: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for similar documents using LangChain"""
        try:
            # Use LangChain's similarity search with score
            results = await self.vector_store.asimilarity_search_with_score(
                query=query,
                k=top_k
            )

            # Format results
            formatted_results = [
                {
                    "text": doc.page_content,
                    "score": score,
                    "metadata": doc.metadata
                }
                for doc, score in results
            ]

            logger.info(f"Found {len(formatted_results)} similar documents using LangChain")
            return formatted_results

        except Exception as e:
            logger.error(f"Failed to search Qdrant: {e}")
            return []

    def as_retriever(self, **kwargs):
        """Return LangChain retriever for use in chains"""
        if not self.vector_store:
            raise ValueError("Vector store not initialized. Call initialize() first.")
        return self.vector_store.as_retriever(**kwargs)

    async def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection"""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                "name": self.collection_name,
                "vectors_count": info.vectors_count,
                "points_count": info.points_count
            }
        except Exception as e:
            logger.error(f"Failed to get collection info: {e}")
            return {}
