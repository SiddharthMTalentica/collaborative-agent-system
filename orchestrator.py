"""
Agent Orchestrator using LangGraph - Coordinates multi-agent execution with dynamic routing
With LangSmith tracing support
"""

from typing import Dict, Any, List, Optional, Annotated
from typing_extensions import TypedDict
from datetime import datetime
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from langgraph.graph import StateGraph, END
import operator
from langsmith import traceable

from agents import (
    IngestionAgent, PlannerAgent, IntentAgent, RetrievalAgent,
    MemoryAgent, ReasoningAgent, SynthesisAgent, GuardrailsAgent
)
from database.models import Query, TraceLog
from utils.logging_config import get_logger
from utils.exceptions import AgentExecutionException
from services.llm_provider import LLMProviderFactory, BaseLLMProvider
from services.ragie_service import RagieService
from services.mem0_service import Mem0Service
from config import settings

logger = get_logger(__name__)


class AgentState(TypedDict):
    """State object passed between agents in the LangGraph"""
    # Input
    query_data: Dict[str, Any]
    normalized_input: Dict[str, Any]
    
    # Context
    query_id: str
    session_id: str
    user_id: str
    db: Any  # AsyncSession
    start_time: datetime
    parent_run_id: Optional[str]  # ← For LangSmith tracing
    
    # Agent outputs
    ingestion_output: Optional[Dict[str, Any]]
    input_guardrails_output: Optional[Dict[str, Any]]
    planner_output: Optional[Dict[str, Any]]
    intent_output: Optional[Dict[str, Any]]
    memory_output: Optional[Dict[str, Any]]
    retrieval_output: Optional[Dict[str, Any]]
    reasoning_output: Optional[Dict[str, Any]]
    synthesis_output: Optional[Dict[str, Any]]
    output_guardrails_output: Optional[Dict[str, Any]]
    
    # Execution metadata
    agent_outputs: Dict[str, Any]
    trace_logs: List[Any]
    execution_plan: Optional[Dict[str, Any]]
    
    # Flow control
    retry_count: int
    should_retry: bool
    should_escalate: bool
    input_approved: bool
    output_approved: bool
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
        return str(obj)
    else:
        return str(obj)


class LangGraphOrchestrator:
    """Orchestrates multi-agent workflow using LangGraph"""
    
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
        self.stream_callback = None
        
        # Initialize all agents with LLM provider
        self.ingestion_agent = IngestionAgent()
        self.planner_agent = PlannerAgent()
        self.intent_agent = IntentAgent(llm_provider)
        self.retrieval_agent = RetrievalAgent()
        self.memory_agent = MemoryAgent()
        self.reasoning_agent = ReasoningAgent(llm_provider)
        self.synthesis_agent = SynthesisAgent(llm_provider)
        self.guardrails_agent = GuardrailsAgent()
        
        # Build LangGraph workflow
        self.workflow = self._build_graph()
        
        logger.info("Initialized LangGraph orchestrator with 8 agents and dynamic routing")
    
    def _build_graph(self):
        """Build the LangGraph StateGraph for agent orchestration"""
        workflow = StateGraph(AgentState)
        
        # Add all agent nodes
        workflow.add_node("ingestion", self._ingestion_node)
        workflow.add_node("input_guardrails", self._input_guardrails_node)  # Check input safety
        workflow.add_node("planner", self._planner_node)
        workflow.add_node("intent", self._intent_node)
        workflow.add_node("memory", self._memory_node)
        workflow.add_node("retrieval", self._retrieval_node)
        workflow.add_node("reasoning", self._reasoning_node)
        workflow.add_node("synthesis", self._synthesis_node)
        workflow.add_node("output_guardrails", self._output_guardrails_node)  # Check output safety
        workflow.add_node("finalize", self._finalize_node)
        
        # Define the workflow edges
        workflow.set_entry_point("ingestion")
        workflow.add_edge("ingestion", "input_guardrails")
        
        # Conditional routing after input guardrails
        workflow.add_conditional_edges(
            "input_guardrails",
            self._route_after_input_guardrails,
            {
                "planner": "planner",  # Input approved, continue
                "finalize": "finalize"  # Input blocked, skip to finalize with error
            }
        )
        
        # Conditional routing after planner
        workflow.add_conditional_edges(
            "planner",
            self._route_after_planner,
            {
                "parallel": "intent",  # Intent and Memory run in parallel
                "serial": "intent",
                "adaptive": "intent"            
            }
        )
        
        # After intent, go to memory or retrieval depending on strategy
        workflow.add_conditional_edges(
            "intent",
            self._route_after_intent,
            {
                "memory": "memory",
                "retrieval": "retrieval"
            }
        )
        
        workflow.add_edge("memory", "retrieval")
        
        # Conditional routing after retrieval (can retry if needed)
        workflow.add_conditional_edges(
            "retrieval",
            self._route_after_retrieval,
            {
                "reasoning": "reasoning",
                "retry_retrieval": "retrieval",  # Cycle back for retry
                "retry_intent": "intent"  # Cycle back to re-analyze intent
            }
        )
        
        workflow.add_edge("reasoning", "synthesis")
        workflow.add_edge("synthesis", "output_guardrails")
        
        # Conditional routing after output guardrails
        workflow.add_conditional_edges(
            "output_guardrails",
            self._route_after_output_guardrails,
            {
                "finalize": "finalize",
                "retry_synthesis": "synthesis",  # Retry synthesis if needed
                "escalate": "finalize"
            }
        )
        
        workflow.add_edge("finalize", END)
        
        return workflow.compile()
    
    # ==================== Node Functions ====================
    
    async def _ingestion_node(self, state: AgentState) -> AgentState:
        """Ingestion agent node"""
        await self._stream_update(self.stream_callback, 'ingestion', 'started')
        
        output = await self.ingestion_agent.execute(state["query_data"], self._build_context(state))
        
        await self._stream_update(self.stream_callback, 'ingestion', 'completed', output)
        
        state["normalized_input"] = output["normalized_input"]
        state["ingestion_output"] = output
        state["agent_outputs"]["ingestion"] = output
        state["trace_logs"].append(self._create_trace_log(state["query_id"], "ingestion", 1, output))
        
        return state
    
    async def _input_guardrails_node(self, state: AgentState) -> AgentState:
        """Input guardrails check - validate user input for safety"""
        await self._stream_update(self.stream_callback, 'input_guardrails', 'started')
        
        # Check only input safety (no output yet)
        query_text = state["normalized_input"].get('text', '')
        input_check = await self.guardrails_agent.guardrails.check_input(query_text)
        
        output = {
            'approved': input_check['approved'],
            'violations': input_check['violations'],
            'total_violations': len(input_check['violations']),
            'stage': 'input',
            'action_taken': 'blocked' if not input_check['approved'] else 'approved'
        }
        
        # Log violations if input is blocked
        if not input_check['approved']:
            db = state.get('db')
            if db:
                await self.guardrails_agent._log_violations(
                    db,
                    state["query_id"],
                    input_check['violations']
                )
            logger.warning(f"Input blocked by guardrails: {output['total_violations']} violations")
        
        await self._stream_update(self.stream_callback, 'input_guardrails', 'completed', output)
        
        state["input_guardrails_output"] = output
        state["agent_outputs"]["input_guardrails"] = output
        state["trace_logs"].append(self._create_trace_log(state["query_id"], "input_guardrails", 2, output))
        state["input_approved"] = output['approved']
        
        return state
    
    async def _planner_node(self, state: AgentState) -> AgentState:
        """Planner agent node"""
        await self._stream_update(self.stream_callback, 'planner', 'started')
        
        output = await self.planner_agent.execute(state["normalized_input"], self._build_context(state))
        
        await self._stream_update(self.stream_callback, 'planner', 'completed', output)
        
        state["planner_output"] = output
        state["execution_plan"] = output["execution_plan"]
        state["agent_outputs"]["planner"] = output
        state["trace_logs"].append(self._create_trace_log(state["query_id"], "planner", 3, output))
        
        return state
    
    async def _intent_node(self, state: AgentState) -> AgentState:
        """Intent classification agent node"""
        await self._stream_update(self.stream_callback, 'intent', 'started')
        
        output = await self.intent_agent.execute(state["normalized_input"], self._build_context(state))
        
        await self._stream_update(self.stream_callback, 'intent', 'completed', output)
        
        state["intent_output"] = output
        state["agent_outputs"]["intent"] = output
        state["trace_logs"].append(self._create_trace_log(state["query_id"], "intent", 4, output))
        
        return state
    
    async def _memory_node(self, state: AgentState) -> AgentState:
        """Memory agent node"""
        await self._stream_update(self.stream_callback, 'memory', 'started')
        
        output = await self.memory_agent.execute(state["normalized_input"], self._build_context(state))
        
        await self._stream_update(self.stream_callback, 'memory', 'completed', output)
        
        state["memory_output"] = output
        state["agent_outputs"]["memory"] = output
        state["trace_logs"].append(self._create_trace_log(state["query_id"], "memory", 5, output))
        
        return state
    
    async def _retrieval_node(self, state: AgentState) -> AgentState:
        """Retrieval agent node"""
        await self._stream_update(self.stream_callback, 'retrieval', 'started')
        
        context = self._build_context(state)
        context['intent'] = state.get('intent_output')
        context['memory'] = state.get('memory_output')
        
        output = await self.retrieval_agent.execute(state["normalized_input"], context)
        
        await self._stream_update(self.stream_callback, 'retrieval', 'completed', output)
        
        # Check if retrieval was successful
        should_retry = len(output.get('documents', [])) == 0 and state.get('retry_count', 0) < 2
        
        state["retrieval_output"] = output
        state["agent_outputs"]["retrieval"] = output
        state["trace_logs"].append(self._create_trace_log(state["query_id"], "retrieval", 6, output))
        state["should_retry"] = should_retry
        if should_retry:
            state["retry_count"] = state.get('retry_count', 0) + 1
        
        return state
    
    async def _reasoning_node(self, state: AgentState) -> AgentState:
        """Reasoning agent node"""
        await self._stream_update(self.stream_callback, 'reasoning', 'started')
        
        context = self._build_context(state)
        context['retrieval'] = state.get('retrieval_output')
        context['intent'] = state.get('intent_output')
        context['memory'] = state.get('memory_output')
        
        output = await self.reasoning_agent.execute(state["normalized_input"], context)
        
        await self._stream_update(self.stream_callback, 'reasoning', 'completed', output)
        
        state["reasoning_output"] = output
        state["agent_outputs"]["reasoning"] = output
        state["trace_logs"].append(self._create_trace_log(state["query_id"], "reasoning", 7, output))
        
        return state
    
    async def _synthesis_node(self, state: AgentState) -> AgentState:
        """Synthesis agent node"""
        await self._stream_update(self.stream_callback, 'synthesis', 'started')
        
        context = self._build_context(state)
        context['reasoning'] = state.get('reasoning_output')
        context['retrieval'] = state.get('retrieval_output')
        
        output = await self.synthesis_agent.execute(state["normalized_input"], context)
        
        await self._stream_update(self.stream_callback, 'synthesis', 'completed', output)
        
        state["synthesis_output"] = output
        state["agent_outputs"]["synthesis"] = output
        state["trace_logs"].append(self._create_trace_log(state["query_id"], "synthesis", 8, output))
        
        return state
    
    async def _output_guardrails_node(self, state: AgentState) -> AgentState:
        """Output guardrails check - validate generated response for safety"""
        await self._stream_update(self.stream_callback, 'output_guardrails', 'started')
        
        context = self._build_context(state)
        context['synthesis'] = state.get('synthesis_output')
        
        output = await self.guardrails_agent.execute(state["normalized_input"], context)
        
        await self._stream_update(self.stream_callback, 'output_guardrails', 'completed', output)
        
        state["output_guardrails_output"] = output
        state["agent_outputs"]["output_guardrails"] = output
        state["trace_logs"].append(self._create_trace_log(state["query_id"], "output_guardrails", 9, output))
        state["output_approved"] = output.get('approved', True)
        state["should_escalate"] = output.get('should_escalate', False)
        
        return state
    
    async def _finalize_node(self, state: AgentState) -> AgentState:
        """Finalize the response"""
        synthesis_output = state.get('synthesis_output', {})
        input_guardrails = state.get('input_guardrails_output', {})
        output_guardrails = state.get('output_guardrails_output', {})
        
        # Determine final response - check both input and output guardrails
        input_blocked = not input_guardrails.get('approved', True)
        output_blocked = not output_guardrails.get('approved', True)
        
        if input_blocked:
            final_response = {
                'text': "I apologize, but I cannot process this query due to input safety concerns.",
                'blocked': True,
                'reason': 'input_guardrails_violation',
                'violations': input_guardrails.get('violations', [])
            }
        elif output_blocked:
            final_response = {
                'text': "I apologize, but I cannot provide a response to this query due to output safety concerns.",
                'blocked': True,
                'reason': 'output_guardrails_violation',
                'violations': output_guardrails.get('violations', [])
            }
        elif output_guardrails.get('should_escalate', False):
            final_response = {
                'text': synthesis_output.get('text', '') + "\n\n[Note: This query has been escalated to human support for review.]",
                'escalated': True
            }
        else:
            final_response = {
                'text': synthesis_output.get('text', ''),
                'approved': True
            }
        
        state["final_response"] = final_response
        return state
    
    # ==================== Routing Functions ====================
    
    def _route_after_input_guardrails(self, state: AgentState) -> str:
        """Route after input guardrails check"""
        if state.get('input_approved', True):
            return "planner"  # Input is safe, continue to planner
        else:
            return "finalize"  # Input blocked, skip to finalize with error message
    
    def _route_after_planner(self, state: AgentState) -> str:
        """Decide routing after planner based on execution strategy"""
        strategy = state.get('planner_output', {}).get('strategy', 'parallel')
        if strategy not in {"parallel", "serial", "adaptive"}:
            logger.warning(f"Unknown planner strategy '{strategy}', defaulting to 'parallel'")
            strategy = "parallel"
        logger.info(f"Routing after planner: strategy={strategy}")
        return strategy
    
    def _route_after_intent(self, state: AgentState) -> str:
        """Route after intent classification"""
        # In parallel mode, we'd already have memory, otherwise go to memory
        if state.get('memory_output') is not None:
            logger.info("Routing after intent: going to retrieval (memory already complete)")
            return "retrieval"
        logger.info("Routing after intent: going to memory")
        return "memory"
    
    def _route_after_retrieval(self, state: AgentState) -> str:
        """Decide whether to proceed, retry retrieval, or go back to intent"""
        retrieval_output = state.get('retrieval_output', {})
        retry_count = state.get('retry_count', 0)
        
        # If no documents found and haven't retried too many times
        if len(retrieval_output.get('documents', [])) == 0 and retry_count < 2:
            # First retry: try retrieval again
            if retry_count == 0:
                logger.info("No documents found, cycling back to retry retrieval")
                return "retry_retrieval"
            # Second retry: go back to intent to reformulate
            else:
                logger.info("Still no documents, cycling back to retry intent analysis")
                return "retry_intent"
        
        logger.info("Retrieval successful, proceeding to reasoning")
        return "reasoning"
    
    def _route_after_output_guardrails(self, state: AgentState) -> str:
        """Route after output guardrails check"""
        guardrails_output = state.get('guardrails_output', {})
        
        # If needs refinement and haven't retried
        if guardrails_output.get('needs_refinement', False) and state.get('retry_count', 0) < 1:
            logger.info("Response needs refinement, cycling back to synthesis")
            return "retry_synthesis"
        
        if guardrails_output.get('should_escalate', False):
            logger.info("Escalating to human review")
            return "escalate"
        
        logger.info("Guardrails passed, finalizing")
        return "finalize"
    
    # ==================== Helper Functions ====================
    
    def _build_context(self, state: AgentState) -> Dict[str, Any]:
        """Build execution context from state"""
        return {
            'query_id': state.get('query_id'),
            'session_id': state.get('session_id'),
            'user_id': state.get('user_id'),
            'db': state.get('db'),
            'start_time': state.get('start_time'),
            'parent_run_id': state.get('parent_run_id')  # ← Pass for tracing
        }
    
    def _extract_routing_decisions(self, state: AgentState) -> List[Dict[str, Any]]:
        """Extract routing decisions made during execution"""
        decisions = []
        
        # Check planner strategy
        if state.get('planner_output'):
            decisions.append({
                'node': 'planner',
                'decision': state['planner_output'].get('strategy'),
                'timestamp': state['planner_output'].get('_meta', {}).get('timestamp')
            })
        
        # Check retrieval retries
        if state.get('retry_count', 0) > 0:
            decisions.append({
                'node': 'retrieval',
                'decision': f"retry_count_{state['retry_count']}",
                'reason': 'no_documents_found'
            })
        
        # Check guardrails routing
        if state.get('guardrails_output'):
            if state['guardrails_output'].get('should_escalate'):
                decisions.append({
                    'node': 'guardrails',
                    'decision': 'escalate',
                    'reason': 'escalation_required'
                })
            elif state['guardrails_output'].get('needs_refinement'):
                decisions.append({
                    'node': 'guardrails',
                    'decision': 'retry_synthesis',
                    'reason': 'refinement_needed'
                })
        
        return decisions
    
    async def process_query(
        self,
        query_data: Dict[str, Any],
        session_id: str,
        user_id: str,
        db: AsyncSession,
        stream_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        Process a query through the LangGraph multi-agent system with LangSmith tracing
        
        Args:
            query_data: Query input data
            session_id: Session ID for thread grouping in LangSmith (required for Threads UI)
            user_id: User ID
            db: Database session
            stream_callback: Optional callback for streaming updates
        
        Returns:
            Final response with agent trace and LangSmith run ID
        """
        # Prepare langsmith_extra for thread grouping as per LangSmith documentation
        # This enables proper thread grouping in LangSmith UI Threads tab
        langsmith_extra = {
            "metadata": {
                "session_id": session_id,  # Required for thread grouping
                "user_id": user_id
            }
        }
        
        # Call traced method with langsmith_extra as special keyword argument
        return await self._process_query_traced(
            query_data=query_data,
            session_id=session_id,
            user_id=user_id,
            db=db,
            stream_callback=stream_callback,
            langsmith_extra=langsmith_extra  # Special keyword argument for LangSmith
        )
    
    @traceable(
        name="orchestrator_workflow",
        run_type="chain"
    )
    async def _process_query_traced(
        self,
        query_data: Dict[str, Any],
        session_id: str,
        user_id: str,
        db: AsyncSession,
        stream_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        Internal traced method
        Note: langsmith_extra is NOT in the signature - it's handled by @traceable decorator
        """
        start_time = datetime.now()
        self.stream_callback = stream_callback
        
        # Create query record
        query_record = Query(
            session_id=session_id,
            user_id=user_id,
            query_text=query_data.get('content', query_data.get('text', '')),
            agent_trace={},
            workflow_type='langgraph'  # Track workflow type
        )
        db.add(query_record)
        await db.commit()
        await db.refresh(query_record)
        
        query_id = str(query_record.id)
        
        # Initialize state (LangSmith parent run created automatically by @traceable)
        initial_state: AgentState = {
            "query_data": query_data,
            "normalized_input": {},
            "query_id": query_id,
            "session_id": session_id,
            "user_id": user_id,
            "db": db,
            "start_time": start_time,
            "ingestion_output": None,
            "input_guardrails_output": None,
            "planner_output": None,
            "intent_output": None,
            "memory_output": None,
            "retrieval_output": None,
            "reasoning_output": None,
            "synthesis_output": None,
            "output_guardrails_output": None,
            "agent_outputs": {},
            "trace_logs": [],
            "execution_plan": None,
            "retry_count": 0,
            "should_retry": False,
            "should_escalate": False,
            "input_approved": True,
            "output_approved": True,
            "approved": True,
            "final_response": None,
            "error": None,
            "parent_run_id": None  # Not needed with @traceable
        }
        
        try:
            # Execute the LangGraph workflow
            logger.info(f"Starting LangGraph execution for query {query_id}")
            final_state = await self.workflow.ainvoke(initial_state)
            
            # Extract results from final state
            agent_outputs = final_state.get('agent_outputs', {})
            trace_logs = final_state.get('trace_logs', [])
            final_response = final_state.get('final_response', {})
            intent_output = final_state.get('intent_output', {})
            normalized_input = final_state.get('normalized_input', {})
            
            # Calculate total execution time
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            # Update query record
            query_record.intent = intent_output.get('intent')
            query_record.urgency = intent_output.get('urgency')
            query_record.entities = intent_output.get('entities', {})
            query_record.response_text = final_response.get('text', '')
            query_record.execution_time_ms = execution_time
            query_record.agent_trace = sanitize_for_json(agent_outputs)
            query_record.completed_at = datetime.now()
            query_record.retry_count = final_state.get('retry_count', 0)
            
            # Store LangGraph visualization data
            query_record.langgraph_visualization_data = {
                'workflow_type': 'langgraph',
                'agents_executed': list(agent_outputs.keys()),
                'execution_order': [log.agent_name for log in trace_logs],
                'retry_count': final_state.get('retry_count', 0),
                'routing_decisions': self._extract_routing_decisions(final_state)
            }
            
            # Store trace logs with enhanced metadata
            for i, trace_log in enumerate(trace_logs):
                trace_log.langgraph_node_id = f"node_{trace_log.agent_name}"
                trace_log.node_type = 'agent'
                db.add(trace_log)
            
            await db.commit()
            
            # Store in memory
            if normalized_input and normalized_input.get('text'):
                await self.memory_agent.store_query(db, session_id, query_id, normalized_input['text'])
                await self.memory_agent.store_response(db, session_id, query_id, final_response.get('text', ''))
            
            await self._stream_update(stream_callback, 'complete', 'completed', {
                'response': final_response,
                'execution_time_ms': execution_time
            })
            
            logger.info(f"LangGraph query processed successfully in {execution_time:.2f}ms with {len(agent_outputs)} agents")
            
            return {
                'query_id': query_id,
                'response': final_response,
                'agent_outputs': agent_outputs,
                'execution_time_ms': execution_time,
                'agents_executed': len(agent_outputs),
                'workflow': 'langgraph',
                'retries': final_state.get('retry_count', 0)
            }
            
        except Exception as e:
            logger.error(f"LangGraph query processing failed: {str(e)}")
            # Ensure the session is clean before writing error state
            try:
                await db.rollback()
            except Exception as rollback_error:
                logger.warning(f"Rollback failed after error: {rollback_error}")

            # Update query with error (best-effort)
            try:
                query_record.agent_trace = sanitize_for_json({})
                query_record.completed_at = datetime.now()
                db.add(query_record)
                await db.commit()
            except Exception as commit_error:
                logger.error(f"Failed to persist error state: {commit_error}")
            
            await self._stream_update(stream_callback, 'error', 'failed', {'error': str(e)})
            
            raise AgentExecutionException(f"LangGraph orchestration failed: {str(e)}")
    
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
            output_data=sanitize_for_json(output),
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


# Export the LangGraph orchestrator as the default orchestrator
AgentOrchestrator = LangGraphOrchestrator
