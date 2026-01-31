"""
Reasoning Agent - Performs correlation and analysis
"""

from typing import Dict, Any, List
from datetime import datetime
import json
from agents.base_agent import BaseAgent
from config import settings
from utils.logging_config import get_logger
from services.llm_provider import BaseLLMProvider
from services.event_bus import event_bus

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
        self.max_episodic = 3
        self.max_semantic = 3
        self.escalation_threshold = 0.5
    
    async def _execute(
        self,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Perform reasoning over retrieved data"""
        
        self._log_step("reasoning.start", context)
        query_text = input_data.get('text', '')
        if not isinstance(query_text, str):
            query_text = str(query_text or "")
        intent_data = context.get('intent', {})
        retrieved_docs = context.get('retrieval', {}).get('retrieved_documents', [])
        memories = context.get('memory', {})
        
        # Point 6: log inputs received (ids only, no raw PII)
        await self._log_event(
            "inputs.received",
            context,
            payload={
                "doc_ids": [str(d.get("id")) for d in retrieved_docs[:5]],
                "session_id": context.get("session_id"),
                "query_id": context.get("query_id")
            }
        )
        
        # Step 3: memory usage plan - select and prioritize memories
        self._log_step("memory.select", context)
        selected_memories = self._select_memory_context(memories)
        
        # Step 2: Extract correlation signals before LLM reasoning
        self._log_step("signals.extract", context)
        signals = self._extract_signals(query_text, intent_data, retrieved_docs, selected_memories)
        
        # Point 6: log correlations and evidence (ids only)
        await self._log_event(
            "correlations.top",
            context,
            payload={"correlations": signals.get("correlations", [])[:5]}
        )
        await self._log_event(
            "evidence.top",
            context,
            payload={"doc_ids": [str(d.get("id")) for d in retrieved_docs[:5]]}
        )
        
        # Build reasoning context
        self._log_step("context.build", context)
        reasoning_context = self._build_context(
            query_text, intent_data, retrieved_docs, selected_memories, signals
        )
        
        # Perform reasoning with LLM
        self._log_step("llm.reason", context)
        reasoning_result = await self._reason_with_llm(query_text, reasoning_context)
        reasoning_result = self._apply_guardrails_handoff(
            reasoning_result, retrieved_docs, selected_memories
        )
        
        # Point 6: log hypothesis list + confidence
        await self._log_event(
            "hypothesis.list",
            context,
            payload={
                "hypothesis": reasoning_result.get("root_cause_hypothesis"),
                "confidence": reasoning_result.get("confidence", 0.0)
            }
        )
        
        logger.info(f"Reasoning complete: {reasoning_result['confidence']:.2f} confidence")
        
        output = self._normalize_output(reasoning_result)
        # Point 6: log final output + escalation flag (summary only)
        await self._log_event(
            "output.final",
            context,
            payload={
                "requires_escalation": output.get("requires_escalation", False),
                "confidence": output.get("confidence", 0.0),
                "key_findings_count": len(output.get("key_findings", []))
            }
        )
        self._log_step("reasoning.complete", context)
        return output

    def _validate_input(self, input_data: Dict[str, Any]) -> None:
        """Validate required input shape for reasoning agent"""
        super()._validate_input(input_data)
        if 'text' not in input_data:
            raise ValueError("ReasoningAgent requires input_data['text']")

    def _normalize_output(self, output: Dict[str, Any]) -> Dict[str, Any]:
        """Ensure output matches the documented schema"""
        normalized = {
            'key_findings': output.get('key_findings', []) or [],
            'correlations': output.get('correlations', []) or [],
            'root_cause_hypothesis': output.get('root_cause_hypothesis'),
            'recommended_actions': output.get('recommended_actions', []) or [],
            'confidence': float(output.get('confidence', 0.0) or 0.0),
            'requires_escalation': bool(output.get('requires_escalation', False)),
            'reasoning': output.get('reasoning', '') or ''
        }
        return normalized

    def _apply_guardrails_handoff(
        self,
        output: Dict[str, Any],
        docs: List[Dict[str, Any]],
        memories: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Set escalation flag based on confidence and evidence coverage."""
        confidence = float(output.get('confidence', 0.0) or 0.0)
        has_docs = bool(docs)
        has_memory = bool(memories.get('episodic_memory') or memories.get('semantic_memory'))
        missing_evidence = not (has_docs or has_memory)
        
        if confidence < self.escalation_threshold or missing_evidence:
            output['requires_escalation'] = True
            if not output.get('reasoning'):
                output['reasoning'] = ""
            reason_bits = []
            if confidence < self.escalation_threshold:
                reason_bits.append("low confidence")
            if missing_evidence:
                reason_bits.append("missing evidence")
            if reason_bits:
                output['reasoning'] = (output['reasoning'] + " " + "; ".join(reason_bits)).strip()
        
        return output
    
    def _build_context(
        self,
        query: str,
        intent: Dict[str, Any],
        docs: List[Dict[str, Any]],
        memories: Dict[str, Any],
        signals: Dict[str, Any]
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
        
        # Add correlation signals
        correlations = signals.get('correlations', [])
        patterns = signals.get('patterns', [])
        evidence = signals.get('evidence', [])
        if correlations:
            context_parts.append("\n--- Correlation Signals ---")
            for item in correlations[:5]:
                context_parts.append(f"- {item}")
        if patterns:
            context_parts.append("\n--- Detected Patterns ---")
            for item in patterns[:5]:
                context_parts.append(f"- {item}")
        if evidence:
            context_parts.append("\n--- Evidence Notes ---")
            for item in evidence[:5]:
                context_parts.append(f"- {item}")
        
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

    def _extract_signals(
        self,
        query: str,
        intent: Dict[str, Any],
        docs: List[Dict[str, Any]],
        memories: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract correlation signals for workflow step 2"""
        correlations = self._correlate_with_memories(intent, memories)
        patterns = self._detect_patterns(intent, docs, memories)
        evidence = self._build_evidence_notes(docs, memories)
        return {
            'correlations': correlations,
            'patterns': patterns,
            'evidence': evidence
        }

    def _correlate_with_memories(
        self,
        intent: Dict[str, Any],
        memories: Dict[str, Any]
    ) -> List[str]:
        """Simple correlation based on shared entities"""
        correlations: List[str] = []
        entities = intent.get('entities', {}) if isinstance(intent, dict) else {}
        error_code = entities.get('error_code')
        service = entities.get('service')
        
        episodic = memories.get('episodic_memory', []) or []
        for mem in episodic[:5]:
            content = str(mem.get('content', '')).lower()
            if error_code and error_code.lower() in content:
                correlations.append(f"Episodic memory mentions error code {error_code}")
            if service and service.lower() in content:
                correlations.append(f"Episodic memory mentions service {service}")
        
        semantic = memories.get('semantic_memory', []) or []
        for mem in semantic[:3]:
            concept = str(mem.get('concept', ''))
            if service and service.lower() in concept.lower():
                correlations.append(f"Semantic memory has concept related to {service}")
        
        return correlations

    def _detect_patterns(
        self,
        intent: Dict[str, Any],
        docs: List[Dict[str, Any]],
        memories: Dict[str, Any]
    ) -> List[str]:
        """Detect lightweight patterns for workflow step 2"""
        patterns: List[str] = []
        entities = intent.get('entities', {}) if isinstance(intent, dict) else {}
        error_code = entities.get('error_code')
        
        if error_code:
            matches = 0
            for doc in docs[:5]:
                if error_code in str(doc.get('content', '')):
                    matches += 1
            if matches > 1:
                patterns.append(f"Error code {error_code} appears in multiple documents")
        
        if memories.get('episodic_memory'):
            patterns.append("Recent episodic memory exists that may indicate recurrence")
        
        return patterns

    def _build_evidence_notes(
        self,
        docs: List[Dict[str, Any]],
        memories: Dict[str, Any]
    ) -> List[str]:
        """Create short evidence notes for the prompt context"""
        notes: List[str] = []
        for doc in docs[:2]:
            meta = doc.get('metadata', {}) or {}
            source = meta.get('source') or meta.get('title') or doc.get('id')
            notes.append(f"Doc evidence from {source}")
        episodic = memories.get('episodic_memory', []) or []
        if episodic:
            notes.append("Episodic memory available for correlation")
        return notes

    def _select_memory_context(self, memories: Dict[str, Any]) -> Dict[str, Any]:
        """Select and trim memory items for reasoning context (Point 3)"""
        episodic = memories.get('episodic_memory', []) or []
        semantic = memories.get('semantic_memory', []) or []
        working = memories.get('working_memory', []) or []
        
        # Keep most recent/important items only
        episodic_selected = episodic[: self.max_episodic]
        semantic_selected = semantic[: self.max_semantic]
        
        return {
            'working_memory': working,
            'episodic_memory': episodic_selected,
            'semantic_memory': semantic_selected,
            'total_memories': len(episodic_selected) + len(semantic_selected) + len(working)
        }

    def _log_step(self, step_name: str, context: Dict[str, Any]) -> None:
        """Structured step logging for orchestration/observability."""
        logger.info(
            "reasoning_step",
            extra={
                "step": step_name,
                "session_id": context.get("session_id"),
                "query_id": context.get("query_id"),
                "agent": self.name
            }
        )

    async def _log_event(self, event_name: str, context: Dict[str, Any], payload: Dict[str, Any]) -> None:
        """Structured event logging with timestamp (no raw PII)."""
        event = {
            "event": event_name,
            "session_id": context.get("session_id"),
            "query_id": context.get("query_id"),
            "agent": self.name,
            "timestamp": datetime.now().isoformat(),
            "payload": payload
        }
        logger.info("reasoning_event", extra=event)
        await event_bus.publish(context.get("session_id"), event)