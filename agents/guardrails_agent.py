"""
Guardrails Agent - Final safety and quality checks
"""

from typing import Dict, Any
from agents.base_agent import BaseAgent
from components.guardrails import GuardrailsSystem
from database.models import GuardrailViolation
from sqlalchemy.ext.asyncio import AsyncSession
from utils.logging_config import get_logger
from utils.exceptions import GuardrailViolationException

logger = get_logger(__name__)

# Agent-specific prompt
AGENT_SYSTEM_PROMPT = """You are the GuardrailsAgent.

Tasks:
- Check for security, compliance, and safety issues.
- Ensure no sensitive data leakage.
- Approve or block the response.

Output format:
{
  "status": "approved | blocked",
  "notes": [...]
}
"""


class GuardrailsAgent(BaseAgent):
    """Performs final safety and quality checks"""
    
    def __init__(self):
        super().__init__("GuardrailsAgent", "guardrails")
        self.guardrails = GuardrailsSystem()
        self.system_prompt = AGENT_SYSTEM_PROMPT
    
    async def _execute(
        self,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Perform guardrails checks"""
        
        query_text = input_data.get('text', '')
        response_text = context.get('synthesis', {}).get('text', '')
        retrieved_docs = context.get('retrieval', {}).get('retrieved_documents', [])
        reasoning = context.get('reasoning', {})
        
        # Check input (query)
        input_check = await self.guardrails.check_input(query_text)
        
        # Check output (response)
        output_check = await self.guardrails.check_output(
            query_text,
            response_text,
            retrieved_docs,
            context
        )
        
        # Determine if response should be blocked
        should_block = not input_check['approved'] or not output_check['approved']
        
        # Get escalation recommendation
        should_escalate = (
            reasoning.get('requires_escalation', False) or
            output_check.get('confidence', {}).get('should_escalate', False)
        )
        
        # Log violations if any
        db: AsyncSession = context.get('db')
        if should_block and db:
            await self._log_violations(
                db,
                context.get('query_id'),
                input_check['violations'] + output_check['violations']
            )
        
        result = {
            'approved': not should_block,
            'input_violations': input_check['violations'],
            'output_violations': output_check['violations'],
            'total_violations': len(input_check['violations']) + len(output_check['violations']),
            'confidence': output_check.get('confidence', {}),
            'should_escalate': should_escalate,
            'action_taken': 'blocked' if should_block else 'approved'
        }
        
        if should_block:
            logger.warning(f"Response blocked by guardrails: {result['total_violations']} violations")
        else:
            logger.info(f"Guardrails check passed (escalate: {should_escalate})")
        
        return result
    
    async def _log_violations(
        self,
        db: AsyncSession,
        query_id: str,
        violations: list
    ) -> None:
        """Log violations to database"""
        
        try:
            for violation in violations:
                violation_record = GuardrailViolation(
                    query_id=query_id,
                    violation_type=violation['type'],
                    severity=violation['severity'],
                    content=str(violation),
                    detection_method='guardrails_agent',
                    confidence_score=violation.get('confidence', 1.0),
                    action_taken='blocked',
                    metadata=violation
                )
                db.add(violation_record)
            
            await db.commit()
            logger.info(f"Logged {len(violations)} guardrail violations")
            
        except Exception as e:
            logger.error(f"Failed to log violations: {str(e)}")
            await db.rollback()
