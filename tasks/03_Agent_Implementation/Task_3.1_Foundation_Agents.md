# Task 3.1: Agent Implementation - Foundation Agents

**Epic:** Agent Development  
**Priority:** Critical  
**Estimated Time:** 5-6 days  
**Dependencies:** Task 1.1, Task 1.2, Task 2.1  

---

## Objective
Implement the first 4 foundational agents: Ingestion, Planner, Intent Classification, and Retrieval agents.

---

## Tasks

### 3.1.1 Base Agent Interface
**Time:** 4 hours

**Create `agents/base_agent.py`:**
```python
"""
Base agent interface that all agents must implement
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime
import uuid

from utils.logging_config import get_logger
from utils.exceptions import AgentException

class BaseAgent(ABC):
    """Abstract base class for all agents"""
    
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.logger = get_logger(f"agent.{agent_name}")
    
    @abstractmethod
    async def execute(self, input_data: Dict[str, Any], context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Execute the agent's main logic
        
        Args:
            input_data: Input data for the agent
            context: Optional context from previous agents
            
        Returns:
            Dict containing agent output
        """
        pass
    
    def _create_execution_record(
        self,
        input_data: Dict,
        output_data: Dict,
        start_time: datetime,
        status: str = "success",
        error_message: Optional[str] = None
    ) -> Dict:
        """Create standardized execution record for observability"""
        end_time = datetime.utcnow()
        duration_ms = int((end_time - start_time).total_seconds() * 1000)
        
        return {
            'agent_name': self.agent_name,
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'duration_ms': duration_ms,
            'status': status,
            'input_data': input_data,
            'output_data': output_data,
            'error_message': error_message
        }
    
    def _log_execution(self, execution_record: Dict) -> None:
        """Log agent execution for observability"""
        self.logger.info(
            f"Agent {self.agent_name} executed",
            extra={
                'agent': self.agent_name,
                'duration_ms': execution_record['duration_ms'],
                'status': execution_record['status']
            }
        )
```

**Acceptance Criteria:**
- [ ] Base agent interface defined
- [ ] Execution record creation standardized
- [ ] Logging integrated
- [ ] All agents will inherit from this base

---

### 3.1.2 Ingestion Agent
**Time:** 1 day

**Create `agents/ingestion_agent.py`:**
```python
"""
Ingestion Agent: Normalizes incoming queries, tickets, and alerts
"""

from typing import Dict, Any, Optional
from datetime import datetime
import uuid

from agents.base_agent import BaseAgent
from utils.exceptions import ValidationException

class NormalizedInput:
    """Standardized input format"""
    def __init__(
        self,
        input_id: str,
        input_type: str,
        content: str,
        metadata: Dict
    ):
        self.input_id = input_id
        self.input_type = input_type
        self.content = content
        self.metadata = metadata
        self.normalized_at = datetime.utcnow()
    
    def to_dict(self) -> Dict:
        return {
            'input_id': self.input_id,
            'input_type': self.input_type,
            'content': self.content,
            'metadata': self.metadata,
            'normalized_at': self.normalized_at.isoformat()
        }


class IngestionAgent(BaseAgent):
    """
    Normalizes incoming inputs into standardized format
    Handles: tickets, chats, alerts
    """
    
    def __init__(self):
        super().__init__("ingestion")
        self.valid_types = ['ticket', 'chat', 'alert']
    
    async def execute(self, input_data: Dict[str, Any], context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Normalize incoming input
        
        Args:
            input_data: Raw input data
            context: Not used by ingestion agent
            
        Returns:
            Dict with normalized input
        """
        start_time = datetime.utcnow()
        
        try:
            # Validate input
            self._validate_input(input_data)
            
            # Normalize based on type
            normalized = self._normalize(input_data)
            
            # Create execution record
            output = {
                'normalized_input': normalized.to_dict(),
                'success': True
            }
            
            execution_record = self._create_execution_record(
                input_data=input_data,
                output_data=output,
                start_time=start_time,
                status='success'
            )
            
            self._log_execution(execution_record)
            
            return output
            
        except Exception as e:
            self.logger.error(f"Ingestion failed: {str(e)}")
            execution_record = self._create_execution_record(
                input_data=input_data,
                output_data={'success': False},
                start_time=start_time,
                status='failed',
                error_message=str(e)
            )
            self._log_execution(execution_record)
            raise
    
    def _validate_input(self, input_data: Dict) -> None:
        """Validate that required fields are present"""
        if not input_data:
            raise ValidationException("Input data cannot be empty")
        
        # Check for type field
        input_type = input_data.get('type')
        if not input_type:
            raise ValidationException("Input 'type' field is required")
        
        if input_type not in self.valid_types:
            raise ValidationException(
                f"Invalid input type: {input_type}. "
                f"Must be one of: {self.valid_types}"
            )
        
        # Check for content
        if not input_data.get('content') and not input_data.get('message'):
            raise ValidationException("Input must contain 'content' or 'message' field")
    
    def _normalize(self, input_data: Dict) -> NormalizedInput:
        """Normalize input to standard format"""
        input_type = input_data['type']
        
        # Extract content based on input type
        if input_type == 'ticket':
            content = self._normalize_ticket(input_data)
        elif input_type == 'chat':
            content = self._normalize_chat(input_data)
        elif input_type == 'alert':
            content = self._normalize_alert(input_data)
        else:
            raise ValidationException(f"Unknown input type: {input_type}")
        
        # Extract metadata
        metadata = input_data.get('metadata', {})
        metadata['input_type'] = input_type
        metadata['received_at'] = datetime.utcnow().isoformat()
        
        # Add user and session info if present
        if 'user_id' in input_data:
            metadata['user_id'] = input_data['user_id']
        if 'session_id' in input_data:
            metadata['session_id'] = input_data['session_id']
        else:
            metadata['session_id'] = str(uuid.uuid4())
        
        # Create normalized input
        return NormalizedInput(
            input_id=str(uuid.uuid4()),
            input_type=input_type,
            content=content,
            metadata=metadata
        )
    
    def _normalize_ticket(self, data: Dict) -> str:
        """Normalize ticket format"""
        subject = data.get('subject', '')
        body = data.get('body', data.get('content', ''))
        
        if subject:
            return f"Subject: {subject}\n\n{body}"
        return body
    
    def _normalize_chat(self, data: Dict) -> str:
        """Normalize chat message format"""
        return data.get('message', data.get('content', ''))
    
    def _normalize_alert(self, data: Dict) -> str:
        """Normalize alert format"""
        alert_type = data.get('alert_type', 'UNKNOWN')
        severity = data.get('severity', 'INFO')
        message = data.get('message', data.get('content', ''))
        
        return f"[{severity}] {alert_type}: {message}"
```

**Test cases to implement:**
```python
# tests/unit/test_ingestion_agent.py

import pytest
from agents.ingestion_agent import IngestionAgent
from utils.exceptions import ValidationException

@pytest.mark.asyncio
async def test_normalize_ticket():
    agent = IngestionAgent()
    input_data = {
        'type': 'ticket',
        'subject': 'Payment failure',
        'body': 'Payment service is down',
        'user_id': 'user123'
    }
    
    result = await agent.execute(input_data)
    
    assert result['success'] is True
    normalized = result['normalized_input']
    assert normalized['input_type'] == 'ticket'
    assert 'Payment failure' in normalized['content']
    assert normalized['metadata']['user_id'] == 'user123'

@pytest.mark.asyncio
async def test_normalize_chat():
    agent = IngestionAgent()
    input_data = {
        'type': 'chat',
        'message': 'Why is my dashboard not loading?',
        'session_id': 'sess123'
    }
    
    result = await agent.execute(input_data)
    
    assert result['success'] is True
    normalized = result['normalized_input']
    assert normalized['input_type'] == 'chat'
    assert 'dashboard' in normalized['content']

@pytest.mark.asyncio
async def test_invalid_input_raises_error():
    agent = IngestionAgent()
    
    with pytest.raises(ValidationException):
        await agent.execute({})
```

**Acceptance Criteria:**
- [ ] Ticket normalization works
- [ ] Chat normalization works
- [ ] Alert normalization works
- [ ] Validation catches invalid inputs
- [ ] Metadata extracted correctly
- [ ] Session ID generated if not provided
- [ ] Unit tests pass

---

### 3.1.3 Planner Agent
**Time:** 1.5 days

**Create `agents/planner_agent.py`:**
```python
"""
Planner/Orchestrator Agent: Determines execution strategy
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum

from agents.base_agent import BaseAgent

class ExecutionStrategy(Enum):
    """Execution strategy types"""
    SERIAL = "serial"
    PARALLEL = "parallel"
    HYBRID = "hybrid"

class ExecutionPlan:
    """Execution plan for agent coordination"""
    def __init__(
        self,
        strategy: ExecutionStrategy,
        serial_agents: List[str],
        parallel_groups: List[List[str]],
        async_agents: List[str]
    ):
        self.strategy = strategy
        self.serial_agents = serial_agents
        self.parallel_groups = parallel_groups
        self.async_agents = async_agents
    
    def to_dict(self) -> Dict:
        return {
            'strategy': self.strategy.value,
            'serial_agents': self.serial_agents,
            'parallel_groups': self.parallel_groups,
            'async_agents': self.async_agents
        }


class PlannerAgent(BaseAgent):
    """
    Determines execution strategy based on input type and requirements
    Decides which agents run in serial, parallel, or async
    """
    
    def __init__(self):
        super().__init__("planner")
    
    async def execute(self, input_data: Dict[str, Any], context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Create execution plan
        
        Args:
            input_data: Normalized input from ingestion agent
            context: Not used by planner
            
        Returns:
            Dict with execution plan
        """
        start_time = datetime.utcnow()
        
        try:
            normalized_input = input_data.get('normalized_input', input_data)
            input_type = normalized_input.get('input_type')
            metadata = normalized_input.get('metadata', {})
            
            # Determine complexity and urgency
            complexity = self._assess_complexity(normalized_input)
            urgency = metadata.get('priority', 'medium')
            
            # Create execution plan
            plan = self._create_plan(input_type, complexity, urgency)
            
            self.logger.info(
                f"Created {plan.strategy.value} execution plan",
                extra={
                    'strategy': plan.strategy.value,
                    'input_type': input_type,
                    'complexity': complexity
                }
            )
            
            output = {
                'execution_plan': plan.to_dict(),
                'complexity': complexity,
                'success': True
            }
            
            execution_record = self._create_execution_record(
                input_data=input_data,
                output_data=output,
                start_time=start_time,
                status='success'
            )
            
            self._log_execution(execution_record)
            
            return output
            
        except Exception as e:
            self.logger.error(f"Planning failed: {str(e)}")
            execution_record = self._create_execution_record(
                input_data=input_data,
                output_data={'success': False},
                start_time=start_time,
                status='failed',
                error_message=str(e)
            )
            self._log_execution(execution_record)
            raise
    
    def _assess_complexity(self, normalized_input: Dict) -> str:
        """Assess query complexity"""
        content = normalized_input.get('content', '')
        content_length = len(content)
        
        # Simple heuristic based on content length and keywords
        if content_length < 50:
            return 'simple'
        elif content_length < 200:
            return 'medium'
        else:
            return 'complex'
    
    def _create_plan(self, input_type: str, complexity: str, urgency: str) -> ExecutionPlan:
        """
        Create execution plan based on input characteristics
        
        Serial agents run one after another (dependencies)
        Parallel groups run agents simultaneously (independent)
        Async agents run in background (non-blocking)
        """
        
        # Base serial flow (always runs in order)
        serial_agents = ['ingestion', 'planner']
        
        # Parallel processing group (can run simultaneously)
        parallel_group_1 = ['intent', 'retrieval', 'memory']
        
        # Serial processing after parallel (dependencies on parallel results)
        serial_agents_post_parallel = ['reasoning', 'synthesis', 'guardrails']
        
        # Async operations (background tasks)
        async_agents = ['observability', 'memory_update']
        
        # Adjust based on complexity and urgency
        if complexity == 'simple':
            # Simple queries might skip some agents
            parallel_group_1 = ['intent', 'retrieval']
        
        if urgency == 'critical':
            # Critical queries might need faster processing
            # Could implement shortcuts here
            pass
        
        return ExecutionPlan(
            strategy=ExecutionStrategy.HYBRID,
            serial_agents=serial_agents + serial_agents_post_parallel,
            parallel_groups=[parallel_group_1],
            async_agents=async_agents
        )
```

**Acceptance Criteria:**
- [ ] Execution plan created based on input type
- [ ] Complexity assessment implemented
- [ ] Serial execution plan defined
- [ ] Parallel execution groups defined
- [ ] Async agents identified
- [ ] Plan structure documented

---

### 3.1.4 Intent Classification Agent
**Time:** 1.5 days

**Create `agents/intent_agent.py`:**
```python
"""
Intent Classification Agent: Detects intent, urgency, and extracts entities
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from openai import OpenAI

from agents.base_agent import BaseAgent
from utils.config import settings
from utils.exceptions import AgentException

class Classification:
    """Classification result"""
    def __init__(
        self,
        intent: str,
        urgency: str,
        sla_risk: bool,
        entities: Dict,
        confidence: float
    ):
        self.intent = intent
        self.urgency = urgency
        self.sla_risk = sla_risk
        self.entities = entities
        self.confidence = confidence
    
    def to_dict(self) -> Dict:
        return {
            'intent': self.intent,
            'urgency': self.urgency,
            'sla_risk': self.sla_risk,
            'entities': self.entities,
            'confidence': self.confidence
        }


class IntentAgent(BaseAgent):
    """
    Classifies user intent and extracts key information
    Uses LLM for classification
    """
    
    def __init__(self):
        super().__init__("intent")
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
    
    async def execute(self, input_data: Dict[str, Any], context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Classify intent and extract entities
        
        Args:
            input_data: Normalized input
            context: Execution context
            
        Returns:
            Dict with classification results
        """
        start_time = datetime.utcnow()
        
        try:
            normalized_input = input_data.get('normalized_input', input_data)
            content = normalized_input.get('content', '')
            
            # Classify using LLM
            classification = await self._classify_with_llm(content)
            
            self.logger.info(
                f"Classified intent: {classification.intent}",
                extra={
                    'intent': classification.intent,
                    'urgency': classification.urgency,
                    'confidence': classification.confidence
                }
            )
            
            output = {
                'classification': classification.to_dict(),
                'success': True
            }
            
            execution_record = self._create_execution_record(
                input_data=input_data,
                output_data=output,
                start_time=start_time,
                status='success'
            )
            
            self._log_execution(execution_record)
            
            return output
            
        except Exception as e:
            self.logger.error(f"Intent classification failed: {str(e)}")
            execution_record = self._create_execution_record(
                input_data=input_data,
                output_data={'success': False},
                start_time=start_time,
                status='failed',
                error_message=str(e)
            )
            self._log_execution(execution_record)
            raise AgentException(self.agent_name, str(e))
    
    async def _classify_with_llm(self, content: str) -> Classification:
        """Use LLM to classify intent"""
        
        system_prompt = """You are an intent classification system for a support & incident management platform.

Analyze the user input and provide:
1. Intent: The primary user intent (e.g., 'troubleshoot', 'inquiry', 'incident_report', 'how_to', 'status_check')
2. Urgency: The urgency level ('low', 'medium', 'high', 'critical')
3. SLA Risk: Whether this might violate SLA (true/false)
4. Entities: Extract key entities like:
   - service: affected service/system
   - error_code: any error codes mentioned
   - user_affected: user or group affected
   - timeframe: when the issue occurred

Respond in JSON format:
{
  "intent": "string",
  "urgency": "low|medium|high|critical",
  "sla_risk": boolean,
  "entities": {
    "service": "string or null",
    "error_code": "string or null",
    "user_affected": "string or null",
    "timeframe": "string or null"
  },
  "confidence": float (0-1)
}"""
        
        user_prompt = f"Classify this input:\n\n{content}"
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            
            return Classification(
                intent=result.get('intent', 'unknown'),
                urgency=result.get('urgency', 'medium'),
                sla_risk=result.get('sla_risk', False),
                entities=result.get('entities', {}),
                confidence=result.get('confidence', 0.5)
            )
            
        except Exception as e:
            self.logger.error(f"LLM classification failed: {str(e)}")
            # Fallback to simple classification
            return self._fallback_classification(content)
    
    def _fallback_classification(self, content: str) -> Classification:
        """Simple fallback classification without LLM"""
        content_lower = content.lower()
        
        # Simple keyword-based intent detection
        if any(word in content_lower for word in ['down', 'failing', 'error', 'not working']):
            intent = 'incident_report'
            urgency = 'high'
        elif any(word in content_lower for word in ['how', 'what', 'why', 'when']):
            intent = 'inquiry'
            urgency = 'low'
        else:
            intent = 'unknown'
            urgency = 'medium'
        
        return Classification(
            intent=intent,
            urgency=urgency,
            sla_risk=urgency == 'high',
            entities={},
            confidence=0.5
        )
```

**Acceptance Criteria:**
- [ ] LLM-based classification works
- [ ] Intent detected accurately
- [ ] Urgency assessed
- [ ] Entities extracted
- [ ] SLA risk flagged
- [ ] Fallback classification for LLM failures
- [ ] Confidence scores provided

---

(Continued in Task_3.1_Agents_Part2.md...)

**References:**
- Document: 02_Technical_Architecture_Document.md (Section 3.2)
- Document: 01_System_Requirements_Specification.md (FR-2, FR-8)
