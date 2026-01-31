"""
Planner Agent - Creates execution plans for LangGraph orchestration
"""

from typing import Dict, Any, List
from agents.base_agent import BaseAgent
from utils.logging_config import get_logger

logger = get_logger(__name__)

# Agent-specific prompt (critical for Image-1 style traces)
AGENT_SYSTEM_PROMPT = """You are the PlannerAgent.

Tasks:
- Convert intent into a concrete execution plan.
- Produce 3–6 ordered steps.
- Each step must name the responsible agent.

Output format:
{
  "plan": [
    {"step": 1, "agent": "RetrievalAgent", "goal": "..."},
    {"step": 2, "agent": "MemoryAgent", "goal": "..."},
    {"step": 3, "agent": "ReasoningAgent", "goal": "..."},
    {"step": 4, "agent": "SynthesisAgent", "goal": "..."}
  ]
}
"""


class PlannerAgent(BaseAgent):
    """Creates execution plans for LangGraph multi-agent workflows with dynamic routing"""
    
    def __init__(self):
        super().__init__("PlannerAgent", "planning")
        self.system_prompt = AGENT_SYSTEM_PROMPT
        
        # Agent dependencies for LangGraph routing
        self.agent_graph = {
            'intent': [],  # No dependencies
            'retrieval': ['intent', 'memory'],  # Needs intent and memory first
            'memory': [],  # Can run in parallel with intent
            'reasoning': ['retrieval'],  # Needs retrieval data
            'synthesis': ['reasoning'],  # Needs reasoning output
            'guardrails': ['synthesis']  # Final check
        }
        
        # Routing strategies for LangGraph
        self.routing_strategies = {
            'simple': 'serial',  # Sequential execution
            'standard': 'parallel',  # Parallel where possible
            'complex': 'adaptive'  # Dynamic routing with retries
        }
    
    async def _execute(
        self,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create execution plan for LangGraph routing"""
        
        query_text = input_data.get('text', '')
        query_type = input_data.get('metadata', {}).get('type', 'standard')
        word_count = len(query_text.split())
        
        # Determine execution strategy for LangGraph
        if query_type == 'simple' or word_count < 10:
            strategy = 'serial'
            allow_retries = False
        elif query_type == 'complex' or word_count > 50:
            strategy = 'adaptive'
            allow_retries = True
        else:
            strategy = 'parallel'
            allow_retries = True
        
        # Create execution plan
        plan = self._create_plan(strategy, allow_retries)
        
        logger.info(f"Created LangGraph {strategy} execution plan with retries={allow_retries}")
        
        return {
            'execution_plan': plan,
            'strategy': strategy,
            'allow_retries': allow_retries,
            'estimated_time_ms': plan['estimated_time_ms'],
            'routing_mode': 'dynamic',
            'graph_type': 'langgraph'
        }
    
    def _create_plan(self, strategy: str, allow_retries: bool = True) -> Dict[str, Any]:
        """Create LangGraph execution plan with routing logic"""
        
        if strategy == 'serial':
            # Sequential execution - simple queries
            steps = [
                {'order': 1, 'agent': 'intent', 'mode': 'serial', 'can_retry': False},
                {'order': 2, 'agent': 'memory', 'mode': 'serial', 'can_retry': False},
                {'order': 3, 'agent': 'retrieval', 'mode': 'serial', 'can_retry': False},
                {'order': 4, 'agent': 'reasoning', 'mode': 'serial', 'can_retry': False},
                {'order': 5, 'agent': 'synthesis', 'mode': 'serial', 'can_retry': False},
                {'order': 6, 'agent': 'guardrails', 'mode': 'serial', 'can_retry': False}
            ]
            estimated_time = 6000  # ~6 seconds
            
        elif strategy == 'parallel':
            # Parallel where possible - standard queries
            steps = [
                {'order': 1, 'agents': ['intent', 'memory'], 'mode': 'parallel', 'can_retry': allow_retries},
                {'order': 2, 'agent': 'retrieval', 'mode': 'conditional', 'can_retry': allow_retries, 'max_retries': 2},
                {'order': 3, 'agent': 'reasoning', 'mode': 'serial', 'can_retry': False},
                {'order': 4, 'agent': 'synthesis', 'mode': 'serial', 'can_retry': allow_retries},
                {'order': 5, 'agent': 'guardrails', 'mode': 'conditional', 'can_retry': False}
            ]
            estimated_time = 4000  # ~4 seconds
            
        else:  # adaptive
            # Dynamic routing with retries and cycles - complex queries
            steps = [
                {'order': 1, 'agents': ['intent', 'memory'], 'mode': 'parallel', 'can_retry': True},
                {'order': 2, 'agent': 'retrieval', 'mode': 'conditional', 'can_retry': True, 'max_retries': 3,
                 'retry_conditions': ['no_documents', 'low_confidence']},
                {'order': 3, 'agent': 'reasoning', 'mode': 'conditional', 'can_retry': False},
                {'order': 4, 'agent': 'synthesis', 'mode': 'conditional', 'can_retry': True, 'max_retries': 1},
                {'order': 5, 'agent': 'guardrails', 'mode': 'conditional', 'can_retry': False,
                 'routes': ['finalize', 'retry_synthesis', 'escalate']}
            ]
            estimated_time = 5000  # ~5 seconds (may vary with retries)
        
        return {
            'steps': steps,
            'strategy': strategy,
            'total_agents': len([s for s in steps if 'agent' in s]) + sum(len(s.get('agents', [])) for s in steps),
            'estimated_time_ms': estimated_time,
            'can_rollback': allow_retries,
            'supports_cycles': allow_retries,
            'supports_conditional_routing': True,
            'framework': 'langgraph'
        }
