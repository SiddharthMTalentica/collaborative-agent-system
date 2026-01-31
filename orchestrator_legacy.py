"""
Agent Orchestrator - Coordinates multi-agent execution using LangGraph
"""

from typing import Dict, Any, List, Optional, TypedDict, Annotated
from datetime import datetime
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from langgraph.graph import StateGraph, END
from langgraph.graph.graph import CompiledGraph
import operator

from agents import (
    IngestionAgent, PlannerAgent, IntentAgent, RetrievalAgent,
    MemoryAgent, ReasoningAgent, SynthesisAgent, GuardrailsAgent
)
from database.models import Query, TraceLog
from utils.logging_config import get_logger
from utils.exceptions import AgentExecutionException
from services.llm_provider import LLMProviderFactory, BaseLLMProvider
from services.langsmith_service import get_tracer
from services.ragie_service import RagieService
from services.mem0_service import Mem0Service
from config import settings

logger = get_logger(__name__)


class AgentState(TypedDict):
    """State object passed between agents in the graph"""
    # Input
    query_data: Dict[str, Any]
    normalized_input: Dict[str, Any]
    
    # Context
    query_id: str
    session_id: str
    user_id: str
    db: Any  # AsyncSession
    start_time: datetime
    
    # Agent outputs
    ingestion_output: Optional[Dict[str, Any]]
    planner_output: Optional[Dict[str, Any]]
    intent_output: Optional[Dict[str, Any]]
    memory_output: Optional[Dict[str, Any]]
    retrieval_output: Optional[Dict[str, Any]]
    reasoning_output: Optional[Dict[str, Any]]
    synthesis_output: Optional[Dict[str, Any]]
    guardrails_output: Optional[Dict[str, Any]]
    
    # Execution metadata
    agent_outputs: Annotated[Dict[str, Any], operator.add]
    trace_logs: Annotated[List[TraceLog], operator.add]
    execution_plan: Optional[Dict[str, Any]]
    
    # Flow control
    retry_count: int
    should_retry: bool
    should_escalate: bool
    approved: bool
    
    # Final response
    final_response: Optional[Dict[str, Any]]
    error: Optional[str]


def sanitize_for_json(obj: Any) -> Any:
    """Sanitize objects to make them JSON serializable"""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    elif isinstance(obj, (list, tuple)):
        return [sanitize_for_json(item) for item in obj]
    elif isinstance(obj, dict):
        return {str(k): sanitize_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, datetime):
        return obj.isoformat()
    elif hasattr(obj, '__dict__'):
        # For complex objects, try to convert to string
        return str(obj)
    else:
        # Default: convert to string
        return str(obj)


class AgentOrchestrator:
    """Orchestrates multi-agent workflow"""
    
    def __init__(
        self,
        llm_provider: Optional[BaseLLMProvider] = None,
        ragie_service: Optional[RagieService] = None,
        mem0_service: Optional[Mem0Service] = None
    ):
        # Create LLM provider if not provided
        if llm_provider is None:
            llm_provider = LLMProviderFactory.create_from_config(settings)
        
        self.llm_provider = llm_provider
        self.ragie_service = ragie_service
        self.mem0_service = mem0_service
        self.langsmith_tracer = get_tracer()
        
        # Initialize all agents with LLM provider
        self.ingestion_agent = IngestionAgent()
        self.planner_agent = PlannerAgent()
        self.intent_agent = IntentAgent(llm_provider)
        self.retrieval_agent = RetrievalAgent()
        self.memory_agent = MemoryAgent()
        self.reasoning_agent = ReasoningAgent(llm_provider)
        self.synthesis_agent = SynthesisAgent(llm_provider)
        self.guardrails_agent = GuardrailsAgent()
        
        self.agent_map = {
            'ingestion': self.ingestion_agent,
            'planner': self.planner_agent,
            'intent': self.intent_agent,
            'retrieval': self.retrieval_agent,
            'memory': self.memory_agent,
            'reasoning': self.reasoning_agent,
            'synthesis': self.synthesis_agent,
            'guardrails': self.guardrails_agent
        }
        
        logger.info("Initialized agent orchestrator with 8 agents")
    
    async def process_query(
        self,
        query_data: Dict[str, Any],
        session_id: str,
        user_id: str,
        db: AsyncSession,
        stream_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        Process a query through the multi-agent system
        
        Args:
            query_data: Query input data
            session_id: Session ID
            user_id: User ID
            db: Database session
            stream_callback: Optional callback for streaming updates
        
        Returns:
            Final response with agent trace
        """
        start_time = datetime.now()
        
        # Create query record
        query_record = Query(
            session_id=session_id,
            user_id=user_id,
            query_text=query_data.get('content', query_data.get('text', '')),
            agent_trace={}
        )
        db.add(query_record)
        await db.commit()
        await db.refresh(query_record)
        
        query_id = str(query_record.id)
        
        # Build execution context
        context = {
            'query_id': query_id,
            'session_id': session_id,
            'user_id': user_id,
            'db': db,
            'start_time': start_time
        }
        
        agent_outputs = {}
        trace_logs = []
        
        try:
            # Step 1: Ingestion
            await self._stream_update(stream_callback, 'ingestion', 'started')
            ingestion_output = await self._execute_agent(
                'ingestion', self.ingestion_agent, query_data, context
            )
            agent_outputs['ingestion'] = ingestion_output
            trace_logs.append(self._create_trace_log(query_id, 'ingestion', 1, ingestion_output))
            await self._stream_update(stream_callback, 'ingestion', 'completed', ingestion_output)
            
            # Get normalized input
            normalized_input = ingestion_output['normalized_input']
            
            # Step 2: Planning
            await self._stream_update(stream_callback, 'planner', 'started')
            planner_output = await self._execute_agent(
                'planner', self.planner_agent, normalized_input, context
            )
            agent_outputs['planner'] = planner_output
            trace_logs.append(self._create_trace_log(query_id, 'planner', 2, planner_output))
            await self._stream_update(stream_callback, 'planner', 'completed', planner_output)
            
            execution_plan = planner_output['execution_plan']
            
            # Step 3: Intent Classification & Memory (parallel)
            await self._stream_update(stream_callback, 'intent', 'started')
            await self._stream_update(stream_callback, 'memory', 'started')
            
            intent_task = self._execute_agent(
                'intent', self.intent_agent, normalized_input, context
            )
            memory_task = self._execute_agent(
                'memory', self.memory_agent, normalized_input, context
            )
            
            intent_output, memory_output = await asyncio.gather(intent_task, memory_task)
            
            agent_outputs['intent'] = intent_output
            agent_outputs['memory'] = memory_output
            context['intent'] = intent_output
            context['memory'] = memory_output
            
            trace_logs.append(self._create_trace_log(query_id, 'intent', 3, intent_output))
            trace_logs.append(self._create_trace_log(query_id, 'memory', 3, memory_output))
            
            await self._stream_update(stream_callback, 'intent', 'completed', intent_output)
            await self._stream_update(stream_callback, 'memory', 'completed', memory_output)
            
            # Step 4: Retrieval
            await self._stream_update(stream_callback, 'retrieval', 'started')
            retrieval_output = await self._execute_agent(
                'retrieval', self.retrieval_agent, normalized_input, context
            )
            agent_outputs['retrieval'] = retrieval_output
            context['retrieval'] = retrieval_output
            trace_logs.append(self._create_trace_log(query_id, 'retrieval', 4, retrieval_output))
            await self._stream_update(stream_callback, 'retrieval', 'completed', retrieval_output)
            
            # Step 5: Reasoning
            await self._stream_update(stream_callback, 'reasoning', 'started')
            reasoning_output = await self._execute_agent(
                'reasoning', self.reasoning_agent, normalized_input, context
            )
            agent_outputs['reasoning'] = reasoning_output
            context['reasoning'] = reasoning_output
            trace_logs.append(self._create_trace_log(query_id, 'reasoning', 5, reasoning_output))
            await self._stream_update(stream_callback, 'reasoning', 'completed', reasoning_output)
            
            # Step 6: Synthesis
            await self._stream_update(stream_callback, 'synthesis', 'started')
            synthesis_output = await self._execute_agent(
                'synthesis', self.synthesis_agent, normalized_input, context
            )
            agent_outputs['synthesis'] = synthesis_output
            context['synthesis'] = synthesis_output
            trace_logs.append(self._create_trace_log(query_id, 'synthesis', 6, synthesis_output))
            await self._stream_update(stream_callback, 'synthesis', 'completed', synthesis_output)
            
            # Step 7: Guardrails
            await self._stream_update(stream_callback, 'guardrails', 'started')
            guardrails_output = await self._execute_agent(
                'guardrails', self.guardrails_agent, normalized_input, context
            )
            agent_outputs['guardrails'] = guardrails_output
            trace_logs.append(self._create_trace_log(query_id, 'guardrails', 7, guardrails_output))
            await self._stream_update(stream_callback, 'guardrails', 'completed', guardrails_output)
            
            # Determine final response
            if not guardrails_output['approved']:
                final_response = {
                    'text': "I apologize, but I cannot provide a response to this query due to safety concerns.",
                    'blocked': True,
                    'reason': 'guardrails_violation'
                }
            elif guardrails_output['should_escalate']:
                final_response = {
                    'text': synthesis_output['text'] + "\n\n[Note: This query has been escalated to human support for review.]",
                    'escalated': True
                }
            else:
                final_response = {
                    'text': synthesis_output['text'],
                    'approved': True
                }
            
            # Calculate total execution time
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            # Update query record
            query_record.intent = intent_output.get('intent')
            query_record.urgency = intent_output.get('urgency')
            query_record.entities = intent_output.get('entities', {})
            query_record.response_text = final_response['text']
            query_record.execution_time_ms = execution_time
            query_record.agent_trace = sanitize_for_json(agent_outputs)
            query_record.completed_at = datetime.now()
            
            # Store trace logs
            for trace_log in trace_logs:
                db.add(trace_log)
            
            await db.commit()
            
            # Store in memory
            await self.memory_agent.store_query(db, session_id, query_id, normalized_input['text'])
            await self.memory_agent.store_response(db, session_id, query_id, final_response['text'])
            
            await self._stream_update(stream_callback, 'complete', 'completed', {
                'response': final_response,
                'execution_time_ms': execution_time
            })
            
            logger.info(f"Query processed successfully in {execution_time:.2f}ms")
            
            return {
                'query_id': query_id,
                'response': final_response,
                'agent_outputs': agent_outputs,
                'execution_time_ms': execution_time,
                'agents_executed': len(agent_outputs)
            }
            
        except Exception as e:
            logger.error(f"Query processing failed: {str(e)}")
            
            # Update query with error
            query_record.agent_trace = sanitize_for_json(agent_outputs)
            query_record.completed_at = datetime.now()
            await db.commit()
            
            await self._stream_update(stream_callback, 'error', 'failed', {'error': str(e)})
            
            raise AgentExecutionException(f"Orchestration failed: {str(e)}")
    
    async def _execute_agent(
        self,
        agent_name: str,
        agent: Any,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a single agent"""
        try:
            output = await agent.execute(input_data, context)
            return output
        except Exception as e:
            logger.error(f"Agent {agent_name} failed: {str(e)}")
            raise
    
    def _create_trace_log(
        self,
        query_id: str,
        agent_name: str,
        order: int,
        output: Dict[str, Any]
    ) -> TraceLog:
        """Create trace log entry"""
        meta = output.get('_meta', {})
        
        return TraceLog(
            query_id=query_id,
            agent_name=agent_name,
            agent_type=meta.get('agent_type', agent_name),
            execution_order=order,
            input_data={},
            output_data=output,
            execution_time_ms=meta.get('execution_time_ms', 0),
            status='success',
            started_at=datetime.now(),
            completed_at=datetime.now()
        )
    
    async def _stream_update(
        self,
        callback: Optional[callable],
        agent: str,
        status: str,
        data: Optional[Dict[str, Any]] = None
    ) -> None:
        """Send streaming update"""
        if callback:
            try:
                await callback({
                    'agent': agent,
                    'status': status,
                    'data': data,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                logger.warning(f"Stream callback failed: {str(e)}")
