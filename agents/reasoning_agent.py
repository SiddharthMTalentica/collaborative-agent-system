"""
Reasoning Agent - Performs correlation and analysis
"""

from typing import Dict, Any, List
import json
from agents.base_agent import BaseAgent
from config import settings
from utils.logging_config import get_logger
from services.llm_provider import BaseLLMProvider

logger = get_logger(__name__)

# Agent-specific prompt
AGENT_SYSTEM_PROMPT = """You are the ReasoningAgent.

Tasks:
- Correlate retrieved knowledge with memory.
- Analyze trade-offs.
- Identify risks, edge cases, and alternatives.

Output format:
{
  "analysis": "...",
  "recommendations": [...],
  "risks": [...]
}
"""


class ReasoningAgent(BaseAgent):
    """Performs reasoning, correlation, and analysis"""
    
    def __init__(self, llm_provider: BaseLLMProvider):
        super().__init__("ReasoningAgent", "reasoning")
        self.llm_provider = llm_provider
        self.system_prompt = AGENT_SYSTEM_PROMPT
    
    async def _execute(
        self,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Perform reasoning over retrieved data"""
        
        query_text = input_data.get('text', '')
        intent_data = context.get('intent', {})
        retrieved_docs = context.get('retrieval', {}).get('retrieved_documents', [])
        memories = context.get('memory', {})
        
        # Build reasoning context
        reasoning_context = self._build_context(
            query_text, intent_data, retrieved_docs, memories
        )
        
        # Perform reasoning with LLM
        reasoning_result = await self._reason_with_llm(query_text, reasoning_context)
        
        logger.info(f"Reasoning complete: {reasoning_result['confidence']:.2f} confidence")
        
        return reasoning_result
    
    def _build_context(
        self,
        query: str,
        intent: Dict[str, Any],
        docs: List[Dict[str, Any]],
        memories: Dict[str, Any]
    ) -> str:
        """Build reasoning context from all sources"""
        
        context_parts = []
        
        # Add intent information
        context_parts.append(f"Intent: {intent.get('intent', 'unknown')}")
        context_parts.append(f"Urgency: {intent.get('urgency', 'medium')}")
        
        if intent.get('entities'):
            context_parts.append(f"Entities: {json.dumps(intent['entities'])}")
        
        # Add retrieved documents
        if docs:
            context_parts.append("\n--- Retrieved Documents ---")
            for i, doc in enumerate(docs[:3], 1):  # Top 3
                context_parts.append(
                    f"\nDocument {i} (similarity: {doc['similarity']:.2f}):\n{doc['content'][:500]}..."
                )
        
        # Add relevant memories
        episodic = memories.get('episodic_memory', [])
        if episodic:
            context_parts.append("\n--- Recent Conversation History ---")
            for mem in episodic[:2]:  # Most recent 2
                context_parts.append(f"- {mem['content'][:200]}...")
        
        semantic = memories.get('semantic_memory', [])
        if semantic:
            context_parts.append("\n--- Learned Knowledge ---")
            for mem in semantic[:2]:
                context_parts.append(f"- {mem['concept']}: {mem['description'][:200]}...")
        
        return "\n".join(context_parts)
    
    async def _reason_with_llm(
        self,
        query: str,
        context: str
    ) -> Dict[str, Any]:
        """Use LLM for reasoning"""
        
        prompt = f"""You are an expert technical support analyst. Analyze the query and context to provide insights.

Query: {query}

Context:
{context}

Provide your analysis in JSON format:
{{
    "key_findings": ["finding 1", "finding 2", ...],
    "correlations": ["correlation 1", "correlation 2", ...],
    "root_cause_hypothesis": "likely root cause or null",
    "recommended_actions": ["action 1", "action 2", ...],
    "confidence": 0.0-1.0,
    "requires_escalation": true/false,
    "reasoning": "brief explanation"
}}"""
        
        try:
            # Use the agent-specific system prompt
            system_prompt = self.system_prompt
            
            result = await self.llm_provider.generate_json(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.4
            )
            
            return {
                'key_findings': result.get('key_findings', []),
                'correlations': result.get('correlations', []),
                'root_cause_hypothesis': result.get('root_cause_hypothesis'),
                'recommended_actions': result.get('recommended_actions', []),
                'confidence': result.get('confidence', 0.7),
                'requires_escalation': result.get('requires_escalation', False),
                'reasoning': result.get('reasoning', '')
            }
            
        except Exception as e:
            logger.error(f"LLM reasoning failed: {str(e)}")
            
            # Fallback to basic reasoning
            return {
                'key_findings': ['Unable to perform detailed reasoning'],
                'correlations': [],
                'root_cause_hypothesis': None,
                'recommended_actions': ['Review documentation', 'Check system logs'],
                'confidence': 0.3,
                'requires_escalation': False,
                'reasoning': 'Fallback reasoning due to LLM failure'
            }
