"""
Memory Agent - Manages working, episodic, and semantic memory
"""

from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from agents.base_agent import BaseAgent
from components.memory import WorkingMemory, EpisodicMemoryManager, SemanticMemoryManager
from utils.logging_config import get_logger

logger = get_logger(__name__)

# Agent-specific prompt
AGENT_SYSTEM_PROMPT = """You are the MemoryAgent.

Tasks:
- Check for prior conversations, policies, or preferences.
- Decide whether memory should influence the response.

Output format:
{
  "memory_used": true/false,
  "relevant_context": [...]
}
"""


class MemoryAgent(BaseAgent):
    """Manages all types of memory"""
    
    def __init__(self):
        super().__init__("MemoryAgent", "memory")
        self.working_memory = WorkingMemory()
        self.episodic_memory = EpisodicMemoryManager()
        self.semantic_memory = SemanticMemoryManager()
        self.system_prompt = AGENT_SYSTEM_PROMPT
    
    async def _execute(
        self,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Retrieve relevant memories"""
        
        query_text = input_data.get('text', '')
        session_id = context.get('session_id')
        db: AsyncSession = context.get('db')
        
        if not db:
            logger.warning("No database session provided to MemoryAgent")
            return {
                'working_memory': [],
                'episodic_memory': [],
                'semantic_memory': []
            }
        
        # Retrieve working memory (recent conversation state)
        working_mem = await self._get_working_memory(session_id)
        
        # Retrieve episodic memory (conversation history)
        episodic_mem = await self.episodic_memory.search_similar(
            db, query_text, session_id, limit=5
        )
        
        # Retrieve semantic memory (learned knowledge)
        semantic_mem = await self.semantic_memory.search_similar(
            db, query_text, limit=3
        )
        
        logger.info(f"Retrieved memories: {len(working_mem)} working, "
                   f"{len(episodic_mem)} episodic, {len(semantic_mem)} semantic")
        
        return {
            'working_memory': working_mem,
            'episodic_memory': episodic_mem,
            'semantic_memory': semantic_mem,
            'total_memories': len(working_mem) + len(episodic_mem) + len(semantic_mem)
        }
    
    async def _get_working_memory(self, session_id: str) -> list:
        """Get working memory for session"""
        if not session_id:
            return []
        
        # Retrieve key working memory items
        context = await self.working_memory.retrieve(session_id, 'context')
        recent_queries = await self.working_memory.retrieve(session_id, 'recent_queries')
        
        items = []
        if context:
            items.append({'type': 'context', 'data': context})
        if recent_queries:
            items.append({'type': 'recent_queries', 'data': recent_queries})
        
        return items
    
    async def store_query(
        self,
        db: AsyncSession,
        session_id: str,
        query_id: str,
        query_text: str
    ) -> None:
        """Store query in episodic memory"""
        await self.episodic_memory.store(
            db=db,
            session_id=session_id,
            query_id=query_id,
            memory_type='query',
            content=query_text,
            importance_score=0.7
        )
    
    async def store_response(
        self,
        db: AsyncSession,
        session_id: str,
        query_id: str,
        response_text: str
    ) -> None:
        """Store response in episodic memory"""
        await self.episodic_memory.store(
            db=db,
            session_id=session_id,
            query_id=query_id,
            memory_type='response',
            content=response_text,
            importance_score=0.6
        )
