"""
Retrieval Agent - RAG-based document retrieval
"""

from typing import Dict, Any, List
from agents.base_agent import BaseAgent
from services.embedding_service import EmbeddingService
from services.vector_store import vector_store
from config import settings
from utils.logging_config import get_logger

logger = get_logger(__name__)

# Agent-specific prompt
AGENT_SYSTEM_PROMPT = """You are the RetrievalAgent.

Tasks:
- Retrieve authoritative information.
- Prefer standards, RFCs, and security best practices.
- Return sources and summaries.

Output format:
{
  "sources": [...],
  "key_findings": [...]
}
"""


class RetrievalAgent(BaseAgent):
    """Retrieves relevant documents using RAG"""
    
    def __init__(self):
        super().__init__("RetrievalAgent", "retrieval")
        self.embedding_service = EmbeddingService()
        self.top_k = settings.top_k_retrieval
        self.similarity_threshold = settings.similarity_threshold
        self.system_prompt = AGENT_SYSTEM_PROMPT
    
    async def _execute(
        self,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Retrieve relevant documents"""
        
        query_text = input_data.get('text', '')
        intent = context.get('intent', {}).get('intent', 'information')
        entities = context.get('intent', {}).get('entities', {})
        
        # Generate query embedding
        query_embedding = await self.embedding_service.generate_embedding(query_text)
        
        # Build filter based on intent and entities
        where_filter = self._build_filter(intent, entities)
        
        # Search vector store
        results = vector_store.search(
            query_embeddings=[query_embedding],
            n_results=self.top_k,
            where=where_filter
        )
        
        # Process results
        documents = []
        if results['ids'] and results['ids'][0]:
            for i, doc_id in enumerate(results['ids'][0]):
                similarity = 1 - results['distances'][0][i]  # Convert distance to similarity
                
                if similarity >= self.similarity_threshold:
                    documents.append({
                        'id': doc_id,
                        'content': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i],
                        'similarity': similarity
                    })
        
        logger.info(f"Retrieved {len(documents)} relevant documents (threshold: {self.similarity_threshold})")
        
        return {
            'retrieved_documents': documents,
            'total_retrieved': len(documents),
            'query_embedding_dim': len(query_embedding)
        }
    
    def _build_filter(self, intent: str, entities: Dict[str, Any]) -> Dict[str, Any]:
        """Build metadata filter for vector search"""
        where_filter = {}
        
        # Filter by service if available
        if entities.get('service'):
            where_filter['service'] = entities['service']
        
        # You can add more filters based on your metadata structure
        
        return where_filter if where_filter else None
