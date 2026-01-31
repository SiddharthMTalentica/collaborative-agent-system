"""
Response Synthesis Agent - Generates natural language responses
"""

from typing import Dict, Any
import json
from agents.base_agent import BaseAgent
from config import settings
from utils.logging_config import get_logger
from services.llm_provider import BaseLLMProvider

logger = get_logger(__name__)

# Agent-specific prompt
AGENT_SYSTEM_PROMPT = """You are the SynthesisAgent.

Tasks:
- Generate a clear, structured final answer.
- Include architecture, flow, and best practices.
- Be concise but complete.

Output format:
{
  "final_answer": "...",
  "checklist": [...]
}
"""


class SynthesisAgent(BaseAgent):
    """Synthesizes final response from all agent outputs"""
    
    def __init__(self, llm_provider: BaseLLMProvider):
        super().__init__("SynthesisAgent", "synthesis")
        self.llm_provider = llm_provider
        self.system_prompt = AGENT_SYSTEM_PROMPT
    
    async def _execute(
        self,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Synthesize natural language response"""
        
        query_text = input_data.get('text', '')
        intent = context.get('intent', {})
        reasoning = context.get('reasoning', {})
        retrieved_docs = context.get('retrieval', {}).get('retrieved_documents', [])
        
        # Generate response
        response = await self._generate_response(
            query_text, intent, reasoning, retrieved_docs
        )
        
        logger.info(f"Synthesized response ({len(response['text'])} chars)")
        
        return response
    
    async def _generate_response(
        self,
        query: str,
        intent: Dict[str, Any],
        reasoning: Dict[str, Any],
        docs: list
    ) -> Dict[str, Any]:
        """Generate natural language response"""
        
        # Build synthesis prompt
        prompt = self._build_synthesis_prompt(query, intent, reasoning, docs)
        
        try:
            # Use the agent-specific system prompt
            system_prompt = self.system_prompt
            
            response_text = await self.llm_provider.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=settings.openai_temperature,
                max_tokens=settings.openai_max_tokens
            )
            
            return {
                'text': response_text,
                'word_count': len(response_text.split()),
                'char_count': len(response_text),
                'generation_method': 'llm'
            }
            
        except Exception as e:
            logger.error(f"Response generation failed: {str(e)}")
            
            # Fallback response
            return {
                'text': self._generate_fallback_response(intent, reasoning),
                'word_count': 0,
                'char_count': 0,
                'generation_method': 'fallback'
            }
    
    def _build_synthesis_prompt(
        self,
        query: str,
        intent: Dict[str, Any],
        reasoning: Dict[str, Any],
        docs: list
    ) -> str:
        """Build prompt for response synthesis"""
        
        prompt_parts = [
            f"User Query: {query}",
            f"\nIntent: {intent.get('intent', 'unknown')} (Urgency: {intent.get('urgency', 'medium')})",
        ]
        
        # Add reasoning insights
        if reasoning.get('key_findings'):
            prompt_parts.append("\nKey Findings:")
            for finding in reasoning['key_findings']:
                prompt_parts.append(f"- {finding}")
        
        if reasoning.get('root_cause_hypothesis'):
            prompt_parts.append(f"\nLikely Cause: {reasoning['root_cause_hypothesis']}")
        
        if reasoning.get('recommended_actions'):
            prompt_parts.append("\nRecommended Actions:")
            for action in reasoning['recommended_actions']:
                prompt_parts.append(f"- {action}")
        
        # Add relevant documentation
        if docs:
            prompt_parts.append("\nRelevant Documentation:")
            for i, doc in enumerate(docs[:2], 1):
                prompt_parts.append(f"\n[{i}] {doc['content'][:300]}...")
        
        prompt_parts.append(
            "\nGenerate a clear, helpful response that addresses the user's query. "
            "Include specific steps if this is a troubleshooting request. "
            "Be concise but thorough."
        )
        
        return "\n".join(prompt_parts)
    
    def _generate_fallback_response(
        self,
        intent: Dict[str, Any],
        reasoning: Dict[str, Any]
    ) -> str:
        """Generate simple fallback response"""
        
        response_parts = [
            "I understand your request.",
            ""
        ]
        
        if reasoning.get('recommended_actions'):
            response_parts.append("Here are some recommended actions:")
            for action in reasoning['recommended_actions']:
                response_parts.append(f"- {action}")
        else:
            response_parts.append("Please check the relevant documentation or contact support for assistance.")
        
        return "\n".join(response_parts)
