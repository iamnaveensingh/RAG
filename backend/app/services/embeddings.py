from langchain_openai import OpenAIEmbeddings
from typing import List
import logging

from app.config import get_settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    def __init__(self):
        self.settings = get_settings()
        self.embeddings = OpenAIEmbeddings(
            model=self.settings.embedding_model,
            openai_api_key=self.settings.openai_api_key
        )

    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts using LangChain"""
        try:
            embeddings = await self.embeddings.aembed_documents(texts)
            logger.info(f"Generated embeddings for {len(texts)} texts using LangChain")
            return embeddings

        except Exception as e:
            logger.error(f"Failed to generate embeddings: {e}")
            raise

    async def get_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text using LangChain"""
        try:
            embedding = await self.embeddings.aembed_query(text)
            return embedding
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise
