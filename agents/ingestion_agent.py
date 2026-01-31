"""
Ingestion Agent - Normalizes different input formats
"""

from typing import Dict, Any
from agents.base_agent import BaseAgent
from utils.logging_config import get_logger

logger = get_logger(__name__)

# MASTER SYSTEM PROMPT for graph entry
MASTER_SYSTEM_PROMPT = """You are a multi-agent system operating as a directed graph.

Rules:
- Each agent must execute ONLY its responsibility.
- Each agent must emit a structured output for the next agent.
- Do not skip agents.
- If any agent detects missing or invalid data, it must return a failure signal.
- All decisions must be explicit and serialized in outputs.

Agents available:
- IngestionAgent
- IntentAgent
- PlannerAgent
- RetrievalAgent
- MemoryAgent
- ReasoningAgent
- SynthesisAgent
- GuardrailsAgent

You must move through agents sequentially unless a failure or retry is required.
"""

# Agent-specific prompt
AGENT_SYSTEM_PROMPT = """You are the IngestionAgent.

Tasks:
- Normalize the raw user input.
- Remove ambiguity.
- Extract key entities and constraints.
- Output a canonical query object.

Output format:
{
  "normalized_query": "...",
  "domain": "...",
  "constraints": [...]
}
"""


class IngestionAgent(BaseAgent):
    """Normalizes tickets, chat messages, and alerts into standard format"""
    
    def __init__(self):
        super().__init__("IngestionAgent", "ingestion")
        self.system_prompt = AGENT_SYSTEM_PROMPT
        self.master_prompt = MASTER_SYSTEM_PROMPT
    
    async def _execute(
        self,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Normalize input based on type"""
        
        input_type = input_data.get('type', 'query')
        raw_content = input_data.get('content', '')
        
        if input_type == 'ticket':
            normalized = self._normalize_ticket(input_data)
        elif input_type == 'chat':
            normalized = self._normalize_chat(input_data)
        elif input_type == 'alert':
            normalized = self._normalize_alert(input_data)
        else:
            # Generic query
            normalized = {
                'text': raw_content,
                'metadata': input_data.get('metadata', {})
            }
        
        logger.info(f"Normalized {input_type} input")
        
        return {
            'normalized_input': normalized,
            'original_type': input_type
        }
    
    def _normalize_ticket(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize support ticket"""
        return {
            'text': data.get('description', data.get('content', '')),
            'metadata': {
                'ticket_id': data.get('ticket_id'),
                'title': data.get('title'),
                'priority': data.get('priority', 'medium'),
                'category': data.get('category'),
                'reporter': data.get('reporter'),
                'created_at': data.get('created_at')
            }
        }
    
    def _normalize_chat(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize chat message"""
        return {
            'text': data.get('message', data.get('content', '')),
            'metadata': {
                'user_id': data.get('user_id'),
                'channel': data.get('channel'),
                'timestamp': data.get('timestamp'),
                'thread_id': data.get('thread_id')
            }
        }
    
    def _normalize_alert(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize system alert"""
        return {
            'text': f"{data.get('alert_type', 'Alert')}: {data.get('message', data.get('content', ''))}",
            'metadata': {
                'alert_id': data.get('alert_id'),
                'severity': data.get('severity', 'medium'),
                'source': data.get('source'),
                'service': data.get('service'),
                'timestamp': data.get('timestamp'),
                'affected_resources': data.get('affected_resources', [])
            }
        }
