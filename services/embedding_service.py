"""
Embedding generation service using OpenAI
"""

from typing import List, Union
import openai
from openai import AsyncOpenAI
from config import settings
from utils.logging_config import get_logger
from utils.exceptions import EmbeddingException

logger = get_logger(__name__)


class EmbeddingService:
    """Generate embeddings using OpenAI API"""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_embedding_model
        self.batch_size = 100  # OpenAI supports up to 2048 inputs per request
        
        logger.info(f"Initialized embedding service with model: {self.model}")
    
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
        
        try:
            response = await self.client.embeddings.create(
                model=self.model,
                input=text.strip()
            )
            
            embedding = response.data[0].embedding
            logger.debug(f"Generated embedding with dimension: {len(embedding)}")
            return embedding
            
        except openai.APIError as e:
            logger.error(f"OpenAI API error: {str(e)}")
            raise EmbeddingException(f"OpenAI API error: {str(e)}")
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
        
        all_embeddings = []
        
        # Process in batches
        for i in range(0, len(valid_texts), self.batch_size):
            batch = valid_texts[i:i + self.batch_size]
            
            try:
                response = await self.client.embeddings.create(
                    model=self.model,
                    input=batch
                )
                
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
                
                logger.info(f"Generated embeddings for batch {i // self.batch_size + 1} ({len(batch)} texts)")
                
            except openai.APIError as e:
                logger.error(f"OpenAI API error in batch {i // self.batch_size + 1}: {str(e)}")
                raise EmbeddingException(f"OpenAI API error: {str(e)}")
            except Exception as e:
                logger.error(f"Error generating embeddings for batch: {str(e)}")
                raise EmbeddingException(f"Failed to generate embeddings: {str(e)}")
        
        logger.info(f"Generated {len(all_embeddings)} embeddings total")
        return all_embeddings
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings"""
        # text-embedding-3-small has 1536 dimensions
        # text-embedding-3-large has 3072 dimensions
        if "small" in self.model:
            return 1536
        elif "large" in self.model:
            return 3072
        else:
            return 1536  # default


# Synchronous version for non-async contexts
class SyncEmbeddingService:
    """Synchronous embedding service"""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=settings.openai_api_key)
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
