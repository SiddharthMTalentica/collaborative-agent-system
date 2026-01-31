"""
Embedding generation service using the configured LLM provider
"""

from typing import List
from config import settings
from utils.logging_config import get_logger
from utils.exceptions import EmbeddingException
from services.llm_provider import LLMProviderFactory, BaseLLMProvider

logger = get_logger(__name__)


class EmbeddingService:
    """Generate embeddings using OpenAI API"""
    
    def __init__(self):
        self.provider: BaseLLMProvider | None = None
        self.provider_type: str | None = None
        self.batch_size = 100  # Used by OpenAI provider internally
        self._ensure_provider()
        
        logger.info(f"Initialized embedding service with provider: {self.provider_type}")

    def _ensure_provider(self) -> None:
        current_provider = settings.llm_provider.lower()
        if self.provider is None or self.provider_type != current_provider:
            self.provider = LLMProviderFactory.create_from_config(settings)
            self.provider_type = current_provider
    
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text
        
        Args:
            text: Input text
        
        Returns:
            Embedding vector
        """
        if not text or not text.strip():
            raise EmbeddingException("Empty text provided for embedding")
        
        self._ensure_provider()

        try:
            embedding = await self.provider.embed(text.strip())
            logger.debug(f"Generated embedding with dimension: {len(embedding)}")
            return embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            raise EmbeddingException(f"Failed to generate embedding: {str(e)}")
    
    async def generate_embeddings_batch(
        self,
        texts: List[str]
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts
        
        Args:
            texts: List of input texts
        
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        # Filter out empty texts
        valid_texts = [t.strip() for t in texts if t and t.strip()]
        
        if not valid_texts:
            raise EmbeddingException("No valid texts provided for embedding")
        
        self._ensure_provider()

        try:
            all_embeddings = await self.provider.embed_batch(valid_texts)
            logger.info(f"Generated {len(all_embeddings)} embeddings total")
            return all_embeddings
        except Exception as e:
            logger.error(f"Error generating embeddings for batch: {str(e)}")
            raise EmbeddingException(f"Failed to generate embeddings: {str(e)}")
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings"""
        provider = settings.llm_provider.lower()
        if provider == "openai":
            model = settings.openai_embedding_model
            if "small" in model:
                return 1536
            if "large" in model:
                return 3072
            return 1536
        if provider == "gemini":
            return 768
        return 1536


# Synchronous version for non-async contexts
class SyncEmbeddingService:
    """Synchronous embedding service"""
    
    def __init__(self):
        if settings.llm_provider.lower() != "openai":
            raise EmbeddingException("SyncEmbeddingService supports only OpenAI. Use EmbeddingService for Gemini.")
        from openai import OpenAI
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_embedding_model
        self.batch_size = 100
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        if not text or not text.strip():
            raise EmbeddingException("Empty text provided for embedding")
        
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text.strip()
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            raise EmbeddingException(f"Failed to generate embedding: {str(e)}")
    
    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        if not texts:
            return []
        
        valid_texts = [t.strip() for t in texts if t and t.strip()]
        
        if not valid_texts:
            raise EmbeddingException("No valid texts provided for embedding")
        
        all_embeddings = []
        
        for i in range(0, len(valid_texts), self.batch_size):
            batch = valid_texts[i:i + self.batch_size]
            
            try:
                response = self.client.embeddings.create(
                    model=self.model,
                    input=batch
                )
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
            except Exception as e:
                logger.error(f"Error generating embeddings: {str(e)}")
                raise EmbeddingException(f"Failed to generate embeddings: {str(e)}")
        
        return all_embeddings
    