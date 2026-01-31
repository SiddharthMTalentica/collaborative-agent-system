"""
Intent Classification Agent
"""

from typing import Dict, Any
import json
from agents.base_agent import BaseAgent
from database.models import IntentType, UrgencyLevel
from config import settings
from utils.logging_config import get_logger
from services.llm_provider import BaseLLMProvider

logger = get_logger(__name__)

# Agent-specific prompt
AGENT_SYSTEM_PROMPT = """You are the IntentAgent.

Tasks:
- Classify user intent.
- Determine if the task is informational, architectural, or procedural.
- Identify required downstream agents.

Output format:
{
  "intent": "...",
  "confidence": 0.0-1.0,
  "required_agents": [...]
}
"""


class IntentAgent(BaseAgent):
    """Classifies query intent and urgency"""
    
    def __init__(self, llm_provider: BaseLLMProvider):
        super().__init__("IntentAgent", "classification")
        self.llm_provider = llm_provider
        self.system_prompt = AGENT_SYSTEM_PROMPT
        
        self.intent_descriptions = {
            'troubleshooting': 'User is reporting an issue or error that needs fixing',
            'information': 'User is asking for information or documentation',
            'configuration': 'User needs help with system configuration or setup',
            'status': 'User is checking status of services or systems',
            'escalation': 'Issue requires human intervention or escalation'
        }
    
    async def _execute(
        self,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Classify intent and extract entities"""
        
        query_text = input_data.get('text', '')
        metadata = input_data.get('metadata', {})
        
        # Try LLM-based classification first
        try:
            result = await self._classify_with_llm(query_text)
        except Exception as e:
            logger.warning(f"LLM classification failed, using fallback: {str(e)}")
            result = self._classify_with_rules(query_text)

         # Normalize intent/urgency to supported enum values
        result['intent'] = self._normalize_enum_value(
            result.get('intent'),
            {intent.value for intent in IntentType},
            default='information'
        )
        result['urgency'] = self._normalize_enum_value(
            result.get('urgency'),
            {level.value for level in UrgencyLevel},
            default='medium'
        )

        # Add metadata
        result['original_metadata'] = metadata
        
        logger.info(f"Classified intent: {result['intent']} (urgency: {result['urgency']})")
        
        return result
    
    def _normalize_enum_value(self, value: Any, allowed: set, default: str) -> str:
        """Ensure enum-backed fields only use allowed values."""
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in allowed:
                return normalized
        logger.warning(f"Invalid enum value '{value}', defaulting to '{default}'")
        return default

    async def _classify_with_llm(self, query: str) -> Dict[str, Any]:
        """Use LLM for intent classification"""
        
        prompt = f"""Analyze this support query and extract:
1. Intent (troubleshooting, information, configuration, status, or escalation)
2. Urgency level (low, medium, high, or critical)
3. Key entities (service name, error code, affected users, timeframe)

Query: {query}

Respond in JSON format:
{{
    "intent": "intent_type",
    "urgency": "urgency_level",
    "entities": {{
        "service": "service_name or null",
        "error_code": "error_code or null",
        "user_affected": "user_info or null",
        "timeframe": "timeframe or null"
    }},
    "confidence": 0.0-1.0,
    "reasoning": "brief explanation"
}}"""
        
        # Use the agent-specific system prompt
        system_prompt = self.system_prompt
        
        result = await self.llm_provider.generate_json(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.3
        )
        
        return {
            'intent': result.get('intent', 'information'),
            'urgency': result.get('urgency', 'medium'),
            'entities': result.get('entities', {}),
            'confidence': result.get('confidence', 0.8),
            'reasoning': result.get('reasoning', '')
        }
    
    def _classify_with_rules(self, query: str) -> Dict[str, Any]:
        """Fallback rule-based classification"""
        
        query_lower = query.lower()
        
        # Intent classification
        if any(word in query_lower for word in ['error', 'failed', 'not working', 'broken', 'issue']):
            intent = 'troubleshooting'
            urgency = 'high'
        elif any(word in query_lower for word in ['how to', 'what is', 'explain', 'documentation']):
            intent = 'information'
            urgency = 'low'
        elif any(word in query_lower for word in ['configure', 'setup', 'install', 'enable']):
            intent = 'configuration'
            urgency = 'medium'
        elif any(word in query_lower for word in ['status', 'health', 'running', 'online']):
            intent = 'status'
            urgency = 'low'
        else:
            intent = 'information'
            urgency = 'medium'
        
        # Urgency escalation
        if any(word in query_lower for word in ['urgent', 'critical', 'down', 'production', 'emergency']):
            urgency = 'critical'
        
        # Extract entities (simple version)
        entities = {
            'service': None,
            'error_code': None,
            'user_affected': None,
            'timeframe': None
        }
        
        # Extract error codes
        import re
        error_match = re.search(r'\b[A-Z]{2,}\d{3,}\b', query)
        if error_match:
            entities['error_code'] = error_match.group(0)
        
        return {
            'intent': intent,
            'urgency': urgency,
            'entities': entities,
            'confidence': 0.6,
            'reasoning': 'Rule-based classification'
        }
