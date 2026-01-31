"""
Mem0 Integration for Alternative Memory Backend
"""

import logging
from typing import List, Dict, Any, Optional
import asyncio

logger = logging.getLogger(__name__)


class Mem0Service:
    """Mem0 memory service integration"""
    
    def __init__(
        self,
        api_key: str,
        config: Optional[Dict[str, Any]] = None,
        enabled: bool = True
    ):
        self.api_key = api_key
        self.config = config or {}
        self.enabled = enabled
        self.client = None
        
        if self.enabled:
            self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Mem0 client"""
        try:
            from mem0 import Memory
            
            # Configure Mem0
            mem0_config = {
                "api_key": self.api_key,
                **self.config
            }
            
            self.client = Memory.from_config(mem0_config)
            logger.info("Mem0 service initialized successfully")
        
        except ImportError:
            logger.warning("Mem0 package not installed. Service disabled. Run: pip install mem0ai")
            self.enabled = False
        except Exception as e:
            logger.error(f"Failed to initialize Mem0 client: {str(e)}")
            self.enabled = False
    
    async def add_memory(
        self,
        text: str,
        user_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Add memory to Mem0"""
        if not self.enabled or not self.client:
            raise RuntimeError("Mem0 service is not enabled")
        
        try:
            # Mem0 uses synchronous API, so we run in executor
            result = await asyncio.to_thread(
                self.client.add,
                text,
                user_id=user_id,
                metadata=metadata or {}
            )
            
            return result
        
        except Exception as e:
            logger.error(f"Failed to add memory to Mem0: {str(e)}")
            raise
    
    async def search_memories(
        self,
        query: str,
        user_id: str,
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search memories in Mem0"""
        if not self.enabled or not self.client:
            raise RuntimeError("Mem0 service is not enabled")
        
        try:
            result = await asyncio.to_thread(
                self.client.search,
                query,
                user_id=user_id,
                limit=limit,
                filters=filters or {}
            )
            
            return result.get("memories", [])
        
        except Exception as e:
            logger.error(f"Failed to search memories in Mem0: {str(e)}")
            raise
    
    async def get_all_memories(
        self,
        user_id: str,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get all memories for a user"""
        if not self.enabled or not self.client:
            raise RuntimeError("Mem0 service is not enabled")
        
        try:
            result = await asyncio.to_thread(
                self.client.get_all,
                user_id=user_id,
                limit=limit
            )
            
            return result.get("memories", [])
        
        except Exception as e:
            logger.error(f"Failed to get memories from Mem0: {str(e)}")
            raise
    
    async def update_memory(
        self,
        memory_id: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Update existing memory"""
        if not self.enabled or not self.client:
            raise RuntimeError("Mem0 service is not enabled")
        
        try:
            result = await asyncio.to_thread(
                self.client.update,
                memory_id,
                text,
                metadata=metadata or {}
            )
            
            return result
        
        except Exception as e:
            logger.error(f"Failed to update memory in Mem0: {str(e)}")
            raise
    
    async def delete_memory(
        self,
        memory_id: str
    ) -> bool:
        """Delete memory from Mem0"""
        if not self.enabled or not self.client:
            raise RuntimeError("Mem0 service is not enabled")
        
        try:
            await asyncio.to_thread(
                self.client.delete,
                memory_id
            )
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to delete memory from Mem0: {str(e)}")
            return False
    
    async def delete_all_memories(
        self,
        user_id: str
    ) -> bool:
        """Delete all memories for a user"""
        if not self.enabled or not self.client:
            raise RuntimeError("Mem0 service is not enabled")
        
        try:
            await asyncio.to_thread(
                self.client.delete_all,
                user_id=user_id
            )
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to delete all memories from Mem0: {str(e)}")
            return False
    
    async def get_memory_stats(
        self,
        user_id: str
    ) -> Dict[str, Any]:
        """Get memory statistics for a user"""
        if not self.enabled or not self.client:
            raise RuntimeError("Mem0 service is not enabled")
        
        try:
            memories = await self.get_all_memories(user_id)
            
            return {
                "total_memories": len(memories),
                "user_id": user_id
            }
        
        except Exception as e:
            logger.error(f"Failed to get memory stats from Mem0: {str(e)}")
            raise
    
    async def add_conversation(
        self,
        messages: List[Dict[str, str]],
        user_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Add conversation to Mem0"""
        if not self.enabled or not self.client:
            raise RuntimeError("Mem0 service is not enabled")
        
        try:
            # Format conversation
            conversation_text = "\n".join([
                f"{msg['role']}: {msg['content']}"
                for msg in messages
            ])
            
            result = await self.add_memory(
                conversation_text,
                user_id,
                metadata={
                    **(metadata or {}),
                    "type": "conversation",
                    "message_count": len(messages)
                }
            )
            
            return result
        
        except Exception as e:
            logger.error(f"Failed to add conversation to Mem0: {str(e)}")
            raise
    
    async def get_relevant_context(
        self,
        query: str,
        user_id: str,
        limit: int = 5
    ) -> str:
        """Get relevant context from memories for a query"""
        if not self.enabled or not self.client:
            return ""
        
        try:
            memories = await self.search_memories(
                query,
                user_id,
                limit=limit
            )
            
            if not memories:
                return ""
            
            # Format memories as context
            context_parts = []
            for i, memory in enumerate(memories, 1):
                text = memory.get("text", "")
                score = memory.get("score", 0.0)
                context_parts.append(f"[Memory {i} (relevance: {score:.2f})]\n{text}")
            
            return "\n\n".join(context_parts)
        
        except Exception as e:
            logger.error(f"Failed to get relevant context from Mem0: {str(e)}")
            return ""
    
    async def health_check(self) -> bool:
        """Check if Mem0 service is accessible"""
        if not self.enabled or not self.client:
            return False
        
        try:
            # Try a simple operation
            test_user = "health_check_user"
            await self.add_memory("health check", test_user)
            await self.delete_all_memories(test_user)
            return True
        
        except Exception as e:
            logger.error(f"Mem0 health check failed: {str(e)}")
            return False
