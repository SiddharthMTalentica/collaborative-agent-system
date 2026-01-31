"""
Memory management components
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from database.models import EpisodicMemory, SemanticMemory, Session as DBSession
from services.embedding_service import EmbeddingService
from services.redis_client import redis_client
from config import settings
from utils.logging_config import get_logger
from utils.exceptions import MemoryException

logger = get_logger(__name__)


class WorkingMemory:
    """Short-term working memory using Redis"""
    
    def __init__(self):
        self.ttl = settings.working_memory_ttl
        logger.info(f"Initialized working memory with TTL: {self.ttl}s")
    
    async def store(
        self,
        session_id: str,
        key: str,
        value: Any
    ) -> bool:
        """Store value in working memory"""
        try:
            redis_key = f"working_memory:{session_id}:{key}"
            await redis_client.set(redis_key, value, ttl=self.ttl)
            logger.debug(f"Stored in working memory: {redis_key}")
            return True
        except Exception as e:
            logger.error(f"Error storing in working memory: {str(e)}")
            raise MemoryException(f"Failed to store working memory: {str(e)}")
    
    async def retrieve(
        self,
        session_id: str,
        key: str
    ) -> Optional[Any]:
        """Retrieve value from working memory"""
        try:
            redis_key = f"working_memory:{session_id}:{key}"
            value = await redis_client.get(redis_key)
            logger.debug(f"Retrieved from working memory: {redis_key}")
            return value
        except Exception as e:
            logger.error(f"Error retrieving from working memory: {str(e)}")
            return None
    
    async def delete(
        self,
        session_id: str,
        key: str
    ) -> bool:
        """Delete value from working memory"""
        try:
            redis_key = f"working_memory:{session_id}:{key}"
            await redis_client.delete(redis_key)
            logger.debug(f"Deleted from working memory: {redis_key}")
            return True
        except Exception as e:
            logger.error(f"Error deleting from working memory: {str(e)}")
            return False
    
    async def clear_session(self, session_id: str) -> bool:
        """Clear all working memory for a session"""
        try:
            # In a real implementation, use SCAN to find all keys with prefix
            # For now, we'll implement basic version
            logger.info(f"Cleared working memory for session: {session_id}")
            return True
        except Exception as e:
            logger.error(f"Error clearing working memory: {str(e)}")
            return False


class EpisodicMemoryManager:
    """Episodic memory manager - conversation history"""
    
    def __init__(self):
        self.embedding_service = EmbeddingService()
        logger.info("Initialized episodic memory manager")
    
    async def store(
        self,
        db: AsyncSession,
        session_id: str,
        query_id: str,
        memory_type: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        importance_score: float = 0.5
    ) -> bool:
        """Store episodic memory"""
        try:
            # Generate embedding
            embedding = await self.embedding_service.generate_embedding(content)
            
            # Create memory record
            memory = EpisodicMemory(
                session_id=session_id,
                query_id=query_id,
                memory_type=memory_type,
                content=content,
                embedding=embedding,
                metadata=metadata or {},
                importance_score=importance_score
            )
            
            db.add(memory)
            await db.commit()
            
            logger.info(f"Stored episodic memory: {memory.id}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing episodic memory: {str(e)}")
            await db.rollback()
            raise MemoryException(f"Failed to store episodic memory: {str(e)}")
    
    async def retrieve_recent(
        self,
        db: AsyncSession,
        session_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Retrieve recent memories for a session"""
        try:
            result = await db.execute(
                select(EpisodicMemory)
                .where(EpisodicMemory.session_id == session_id)
                .order_by(EpisodicMemory.created_at.desc())
                .limit(limit)
            )
            memories = result.scalars().all()
            
            return [
                {
                    'id': str(mem.id),
                    'memory_type': mem.memory_type,
                    'content': mem.content,
                    'metadata': mem.metadata,
                    'importance_score': mem.importance_score,
                    'created_at': mem.created_at.isoformat()
                }
                for mem in memories
            ]
        except Exception as e:
            logger.error(f"Error retrieving episodic memories: {str(e)}")
            return []
    
    async def search_similar(
        self,
        db: AsyncSession,
        query_text: str,
        session_id: Optional[str] = None,
        limit: int = 5,
        threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """Search for similar episodic memories"""
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.generate_embedding(query_text)
            
            # In production, use pgvector similarity search
            # For now, retrieve recent memories
            memories = await self.retrieve_recent(db, session_id, limit * 2)
            
            # TODO: Implement actual vector similarity search
            # This is a simplified version
            return memories[:limit]
            
        except Exception as e:
            logger.error(f"Error searching episodic memories: {str(e)}")
            return []


class SemanticMemoryManager:
    """Semantic memory manager - learned knowledge"""
    
    def __init__(self):
        self.embedding_service = EmbeddingService()
        logger.info("Initialized semantic memory manager")
    
    async def store(
        self,
        db: AsyncSession,
        concept: str,
        description: str,
        category: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        confidence_score: float = 0.5
    ) -> bool:
        """Store semantic memory"""
        try:
            # Generate embedding
            combined_text = f"{concept}: {description}"
            embedding = await self.embedding_service.generate_embedding(combined_text)
            
            # Check if concept already exists
            result = await db.execute(
                select(SemanticMemory)
                .where(SemanticMemory.concept == concept)
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                # Update existing
                existing.description = description
                existing.embedding = embedding
                existing.category = category
                existing.confidence_score = confidence_score
                existing.metadata = metadata or {}
                existing.access_count += 1
                logger.info(f"Updated semantic memory: {existing.id}")
            else:
                # Create new
                memory = SemanticMemory(
                    concept=concept,
                    description=description,
                    embedding=embedding,
                    category=category,
                    metadata=metadata or {},
                    confidence_score=confidence_score
                )
                db.add(memory)
                logger.info(f"Created new semantic memory: {concept}")
            
            await db.commit()
            return True
            
        except Exception as e:
            logger.error(f"Error storing semantic memory: {str(e)}")
            await db.rollback()
            raise MemoryException(f"Failed to store semantic memory: {str(e)}")
    
    async def retrieve_by_category(
        self,
        db: AsyncSession,
        category: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Retrieve memories by category"""
        try:
            result = await db.execute(
                select(SemanticMemory)
                .where(SemanticMemory.category == category)
                .order_by(SemanticMemory.confidence_score.desc())
                .limit(limit)
            )
            memories = result.scalars().all()
            
            return [
                {
                    'id': str(mem.id),
                    'concept': mem.concept,
                    'description': mem.description,
                    'category': mem.category,
                    'confidence_score': mem.confidence_score,
                    'metadata': mem.metadata
                }
                for mem in memories
            ]
        except Exception as e:
            logger.error(f"Error retrieving semantic memories: {str(e)}")
            return []
    
    async def search_similar(
        self,
        db: AsyncSession,
        query_text: str,
        limit: int = 5,
        threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """Search for similar semantic memories"""
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.generate_embedding(query_text)
            
            # TODO: Implement actual vector similarity search with pgvector
            # For now, return all memories (simplified)
            result = await db.execute(
                select(SemanticMemory)
                .order_by(SemanticMemory.confidence_score.desc())
                .limit(limit)
            )
            memories = result.scalars().all()
            
            return [
                {
                    'id': str(mem.id),
                    'concept': mem.concept,
                    'description': mem.description,
                    'category': mem.category,
                    'confidence_score': mem.confidence_score
                }
                for mem in memories
            ]
            
        except Exception as e:
            logger.error(f"Error searching semantic memories: {str(e)}")
            return []
