# System Prompts Implementation Guide

## Overview

This document explains the system prompts implementation for LangSmith trace visualization. The prompts ensure each agent executes with clear responsibilities and produces structured outputs that create beautiful trace trees in LangSmith.

## Architecture

### Master System Prompt
Located in [agents/ingestion_agent.py](agents/ingestion_agent.py) as `MASTER_SYSTEM_PROMPT`.

This prompt is used at the **LangGraph entry point** (typically the IngestionAgent) and sets the rules for the entire multi-agent system.

**Key Features:**
- Defines all available agents
- Enforces sequential execution unless retry is needed
- Requires structured output from each agent
- Mandates failure signals for invalid data

**Usage:**
```python
from agents.ingestion_agent import MASTER_SYSTEM_PROMPT

# Use this in your LangGraph entry node
ingestion_agent = IngestionAgent()
# The master prompt is automatically available as:
# ingestion_agent.master_prompt
```

### Agent-Specific Prompts
Each agent has its own `AGENT_SYSTEM_PROMPT` constant that defines:
- Specific responsibilities
- Required tasks
- Expected output format
- Data structures

All prompts are automatically assigned to agents via `self.system_prompt` in `__init__()`.

## Agent Prompts Reference

### 1. IngestionAgent
**Location:** [agents/ingestion_agent.py](agents/ingestion_agent.py)

**Purpose:** Normalizes raw user input into canonical format

**Output Format:**
```json
{
  "normalized_query": "...",
  "domain": "...",
  "constraints": [...]
}
```

**Trace Name:** `IngestionAgent`

---

### 2. IntentAgent
**Location:** [agents/intent_agent.py](agents/intent_agent.py)

**Purpose:** Classifies user intent and determines downstream agents

**Output Format:**
```json
{
  "intent": "...",
  "confidence": 0.0-1.0,
  "required_agents": [...]
}
```

**Trace Name:** `IntentAgent`

---

### 3. PlannerAgent
**Location:** [agents/planner_agent.py](agents/planner_agent.py)

**Purpose:** Creates execution plan with 3-6 ordered steps

**Output Format:**
```json
{
  "plan": [
    {"step": 1, "agent": "RetrievalAgent", "goal": "..."},
    {"step": 2, "agent": "MemoryAgent", "goal": "..."},
    {"step": 3, "agent": "ReasoningAgent", "goal": "..."},
    {"step": 4, "agent": "SynthesisAgent", "goal": "..."}
  ]
}
```

**Trace Name:** `PlannerAgent` (creates "create_research_plan" node)

---

### 4. RetrievalAgent
**Location:** [agents/retrieval_agent.py](agents/retrieval_agent.py)

**Purpose:** Retrieves authoritative information using RAG

**Output Format:**
```json
{
  "sources": [...],
  "key_findings": [...]
}
```

**Trace Name:** `RetrievalAgent` (shows tool calls + child spans)

---

### 5. MemoryAgent
**Location:** [agents/memory_agent.py](agents/memory_agent.py)

**Purpose:** Checks for prior conversations and context

**Output Format:**
```json
{
  "memory_used": true/false,
  "relevant_context": [...]
}
```

**Trace Name:** `MemoryAgent`

---

### 6. ReasoningAgent
**Location:** [agents/reasoning_agent.py](agents/reasoning_agent.py)

**Purpose:** Correlates data, analyzes trade-offs, identifies risks

**Output Format:**
```json
{
  "analysis": "...",
  "recommendations": [...],
  "risks": [...]
}
```

**Trace Name:** `ReasoningAgent` (produces deep nested LLM runs)

---

### 7. SynthesisAgent
**Location:** [agents/synthesis_agent.py](agents/synthesis_agent.py)

**Purpose:** Generates structured final answer

**Output Format:**
```json
{
  "final_answer": "...",
  "checklist": [...]
}
```

**Trace Name:** `SynthesisAgent`

---

### 8. GuardrailsAgent
**Location:** [agents/guardrails_agent.py](agents/guardrails_agent.py)

**Purpose:** Performs safety and compliance checks

**Output Format:**
```json
{
  "status": "approved | blocked",
  "notes": [...]
}
```

**Trace Name:** `GuardrailsAgent`

---

## User Query That Forces All Agents

To ensure all agents activate and create comprehensive traces, use this query:

```python
USER_QUERY = """
User Query:
"How should REST API authentication be implemented for a production-grade fintech platform?"

Execution Instructions:
1. Normalize and enrich the input.
2. Identify user intent and required system capabilities.
3. Create a step-by-step execution plan.
4. Retrieve best practices, security standards, and real-world patterns.
5. Check memory for prior related context or policies.
6. Correlate findings and reason about trade-offs.
7. Produce a structured, actionable final answer.
8. Apply safety and compliance checks before responding.

Constraints:
- Use evidence-based reasoning.
- Highlight security risks and mitigations.
- Prefer industry standards (OAuth2, JWT, mTLS, etc.).
- If uncertainty exists, surface it explicitly.
"""
```

**Why This Works:**
- Complex domain (fintech + security) → triggers all agents
- Explicit execution steps → forces sequential processing
- Requires retrieval → activates RAG pipeline
- Needs analysis → triggers reasoning agent
- Security context → activates guardrails
- Multiple LLM calls → creates nested spans

## LangSmith Visualization

Using these prompts ensures:

✅ **Named Nodes** - Each agent appears with its name in the trace tree  
✅ **Nested Spans** - LLM calls show as child spans  
✅ **Thread Grouping** - Sessions group properly via `session_id` metadata  
✅ **Tool Calls** - Vector searches and API calls are visible  
✅ **Decision Nodes** - Intent and planner decisions are clear  
✅ **Tree Structure** - Similar to reference Image 1  

## Integration with LangGraph

### Step 1: Define Your LangGraph

```python
from langgraph.graph import StateGraph
from agents.ingestion_agent import IngestionAgent, MASTER_SYSTEM_PROMPT

# Define state
class AgentState(TypedDict):
    query: str
    normalized_input: Dict
    intent: Dict
    plan: Dict
    retrieval: Dict
    memory: Dict
    reasoning: Dict
    synthesis: Dict
    guardrails: Dict

# Create graph
workflow = StateGraph(AgentState)

# Add nodes (agents)
workflow.add_node("ingestion", ingestion_node)
workflow.add_node("intent", intent_node)
workflow.add_node("planner", planner_node)
workflow.add_node("retrieval", retrieval_node)
workflow.add_node("memory", memory_node)
workflow.add_node("reasoning", reasoning_node)
workflow.add_node("synthesis", synthesis_node)
workflow.add_node("guardrails", guardrails_node)

# Add edges (routing)
workflow.add_edge("ingestion", "intent")
workflow.add_edge("intent", "planner")
# ... etc
```

### Step 2: Use Master Prompt at Entry

```python
async def ingestion_node(state: AgentState) -> AgentState:
    """Entry node - uses MASTER_SYSTEM_PROMPT"""
    agent = IngestionAgent()
    
    # Master prompt is available via agent.master_prompt
    # Agent-specific prompt is in agent.system_prompt
    
    result = await agent.execute(
        input_data={'type': 'query', 'content': state['query']},
        context={'session_id': state.get('session_id')}
    )
    
    state['normalized_input'] = result
    return state
```

### Step 3: Each Agent Uses Its Prompt

```python
async def reasoning_node(state: AgentState) -> AgentState:
    """Reasoning node - uses ReasoningAgent.system_prompt"""
    agent = ReasoningAgent(llm_provider)
    
    # The agent's system_prompt is automatically set
    # You can access it: agent.system_prompt
    
    result = await agent.execute(
        input_data=state['normalized_input'],
        context={
            'intent': state['intent'],
            'retrieval': state['retrieval'],
            'memory': state['memory'],
            'session_id': state.get('session_id')
        }
    )
    
    state['reasoning'] = result
    return state
```

## Testing

Run the test file to verify prompts are properly integrated:

```bash
python test_system_prompts.py
```

This will:
1. Print all system prompts
2. Execute all agents sequentially
3. Verify each agent has its system prompt
4. Create LangSmith traces for visualization

## Expected LangSmith Output

When you run queries with these prompts, LangSmith should show:

```
📊 Trace Tree
├── IngestionAgent (serial)
│   ├── normalize_input
│   └── extract_entities
├── IntentAgent (serial)
│   ├── classify_intent [LLM]
│   └── determine_urgency
├── PlannerAgent (serial)
│   └── create_research_plan
├── [Parallel Execution]
│   ├── RetrievalAgent
│   │   ├── generate_embedding [OpenAI]
│   │   └── vector_search [Tool]
│   └── MemoryAgent
│       ├── working_memory [Redis]
│       ├── episodic_memory [PostgreSQL]
│       └── semantic_memory [PostgreSQL]
├── ReasoningAgent (serial)
│   ├── correlate_data
│   ├── analyze_tradeoffs [LLM]
│   └── identify_risks
├── SynthesisAgent (serial)
│   └── generate_response [LLM]
└── GuardrailsAgent (serial)
    ├── check_input [OpenAI Moderation]
    ├── check_output
    └── evaluate_confidence
```

## Accessing Prompts in Code

### From Agent Instance
```python
agent = IngestionAgent()
print(agent.system_prompt)      # Agent-specific prompt
print(agent.master_prompt)      # Master system prompt (IngestionAgent only)
```

### From Module
```python
from agents.ingestion_agent import MASTER_SYSTEM_PROMPT, AGENT_SYSTEM_PROMPT as INGESTION_PROMPT
from agents.intent_agent import AGENT_SYSTEM_PROMPT as INTENT_PROMPT
# etc.
```

### Helper Functions
```python
from test_system_prompts import get_master_system_prompt, get_agent_prompts

# Get master prompt
master = get_master_system_prompt()

# Get all agent prompts
all_prompts = get_agent_prompts()
print(all_prompts['ingestion'])
print(all_prompts['reasoning'])
```

## Benefits of This Implementation

### 1. Clear Responsibilities
Each agent knows exactly what to do via its system prompt.

### 2. Structured Outputs
Consistent output formats make debugging easier.

### 3. Better Traces
Named nodes and clear hierarchies in LangSmith.

### 4. Modularity
Easy to modify individual agent behavior without affecting others.

### 5. Documentation
Prompts serve as self-documenting code.

### 6. Testing
Simple to test agents in isolation with their prompts.

### 7. Thread Grouping
LangSmith can group traces by session using metadata.

## Troubleshooting

### Issue: Agents Not Showing in LangSmith
**Solution:** Ensure `@traceable` decorator is on `execute()` method in BaseAgent

### Issue: Trace Tree is Flat
**Solution:** Use the structured prompts to force sequential execution with clear outputs

### Issue: Missing Nested Spans
**Solution:** Ensure LLM calls are wrapped with LangSmith tracing (already done in agents)

### Issue: Thread Grouping Not Working
**Solution:** Pass `session_id` in context metadata:
```python
context = {
    'session_id': 'session-123',
    # ... other context
}
```

## Advanced Usage

### Dynamic Prompt Injection
```python
agent = ReasoningAgent(llm_provider)

# Override system prompt for specific use case
custom_prompt = """
You are the ReasoningAgent specialized in security analysis.
Focus on: authentication, authorization, encryption, and compliance.
"""

# Use in LLM call
result = await llm_provider.generate(
    prompt=user_query,
    system_prompt=custom_prompt,  # Override
    temperature=0.7
)
```

### Prompt Composition
```python
from agents.ingestion_agent import MASTER_SYSTEM_PROMPT
from agents.reasoning_agent import AGENT_SYSTEM_PROMPT as REASONING_PROMPT

combined = f"{MASTER_SYSTEM_PROMPT}\n\n{REASONING_PROMPT}"
```

## Next Steps

1. **Run Test:** `python test_system_prompts.py`
2. **Check LangSmith:** View traces at https://smith.langchain.com
3. **Integrate with LangGraph:** Use prompts in your graph nodes
4. **Customize:** Modify prompts for your specific use case
5. **Monitor:** Use LangSmith to optimize agent performance

## References

- **Test File:** [test_system_prompts.py](test_system_prompts.py)
- **Agent Files:** [agents/](agents/)
- **LangSmith Docs:** https://docs.smith.langchain.com
- **LangGraph Docs:** https://langchain-ai.github.io/langgraph/

---

**Status:** ✅ Fully Implemented

All agents now have their system prompts integrated and are ready for LangSmith visualization!
# System Prompts - Quick Reference

## ✅ Implementation Status: COMPLETE

All agents now have system prompts integrated for optimal LangSmith visualization.

---

## 📍 Prompt Locations

| Agent | File | Prompts Available |
|-------|------|------------------|
| **IngestionAgent** | [agents/ingestion_agent.py](agents/ingestion_agent.py) | `MASTER_SYSTEM_PROMPT` + `AGENT_SYSTEM_PROMPT` |
| **IntentAgent** | [agents/intent_agent.py](agents/intent_agent.py) | `AGENT_SYSTEM_PROMPT` |
| **PlannerAgent** | [agents/planner_agent.py](agents/planner_agent.py) | `AGENT_SYSTEM_PROMPT` |
| **RetrievalAgent** | [agents/retrieval_agent.py](agents/retrieval_agent.py) | `AGENT_SYSTEM_PROMPT` |
| **MemoryAgent** | [agents/memory_agent.py](agents/memory_agent.py) | `AGENT_SYSTEM_PROMPT` |
| **ReasoningAgent** | [agents/reasoning_agent.py](agents/reasoning_agent.py) | `AGENT_SYSTEM_PROMPT` |
| **SynthesisAgent** | [agents/synthesis_agent.py](agents/synthesis_agent.py) | `AGENT_SYSTEM_PROMPT` |
| **GuardrailsAgent** | [agents/guardrails_agent.py](agents/guardrails_agent.py) | `AGENT_SYSTEM_PROMPT` |

---

## 🎯 Master System Prompt

**Location:** [agents/ingestion_agent.py](agents/ingestion_agent.py)

**Purpose:** Define rules for the entire multi-agent graph

**Usage:** Use at LangGraph entry point (IngestionAgent)

```python
from agents.ingestion_agent import MASTER_SYSTEM_PROMPT

agent = IngestionAgent()
# Available as: agent.master_prompt
```

**Content:**
- Defines all 8 agents
- Enforces sequential execution
- Requires structured outputs
- Mandates failure signals

---

## 🔧 Agent-Specific Prompts

Each agent has a prompt that defines:
- ✅ Specific responsibilities
- ✅ Required tasks
- ✅ Expected output format
- ✅ Data structures

**Access Pattern:**
```python
agent = ReasoningAgent(llm_provider)
print(agent.system_prompt)  # Agent-specific prompt
```

---

## 📝 User Query Template

**Location:** [test_system_prompts.py](test_system_prompts.py)

**Purpose:** Force all agents to activate for comprehensive traces

```python
USER_QUERY = """
User Query:
"How should REST API authentication be implemented for a production-grade fintech platform?"

Execution Instructions:
1. Normalize and enrich the input.
2. Identify user intent and required system capabilities.
3. Create a step-by-step execution plan.
4. Retrieve best practices, security standards, and real-world patterns.
5. Check memory for prior related context or policies.
6. Correlate findings and reason about trade-offs.
7. Produce a structured, actionable final answer.
8. Apply safety and compliance checks before responding.

Constraints:
- Use evidence-based reasoning.
- Highlight security risks and mitigations.
- Prefer industry standards (OAuth2, JWT, mTLS, etc.).
- If uncertainty exists, surface it explicitly.
"""
```

**Why this works:**
- ✅ Complex domain (fintech + security)
- ✅ Explicit execution steps
- ✅ Requires retrieval, memory, and reasoning
- ✅ Multiple LLM calls → nested spans
- ✅ Security context → guardrails activation

---

## 🧪 Testing

### Quick Test
```bash
python test_system_prompts.py
```

**Output:**
- Prints all system prompts
- Executes all 8 agents sequentially
- Verifies prompt availability
- Creates LangSmith traces

### Expected Results
```
✓ Master prompt available: True
✓ Agent prompt available: True (for each agent)
✓ ALL AGENTS EXECUTED SUCCESSFULLY
```

---

## 📊 LangSmith Visualization

Using these prompts ensures:

| Feature | Status |
|---------|--------|
| Named Nodes | ✅ Each agent appears with name |
| Nested Spans | ✅ LLM calls as child spans |
| Thread Grouping | ✅ Sessions group by `session_id` |
| Tool Calls | ✅ Vector searches visible |
| Decision Nodes | ✅ Intent/planner decisions clear |
| Tree Structure | ✅ Hierarchical like reference Image 1 |

**Expected Trace Tree:**
```
📊 Trace Tree
├── IngestionAgent
├── IntentAgent [LLM]
├── PlannerAgent
├── [Parallel]
│   ├── RetrievalAgent [Tool + OpenAI]
│   └── MemoryAgent [Redis + PostgreSQL]
├── ReasoningAgent [LLM]
├── SynthesisAgent [LLM]
└── GuardrailsAgent [OpenAI Moderation]
```

---

## 🚀 Quick Start

### 1. Import Prompts
```python
from agents.ingestion_agent import MASTER_SYSTEM_PROMPT
from agents.reasoning_agent import AGENT_SYSTEM_PROMPT
```

### 2. Use in LangGraph Node
```python
async def reasoning_node(state: AgentState) -> AgentState:
    agent = ReasoningAgent(llm_provider)
    # agent.system_prompt is automatically set
    
    result = await agent.execute(
        input_data=state['normalized_input'],
        context={'session_id': state['session_id']}
    )
    return state
```

### 3. Run Test Query
```python
from test_system_prompts import USER_QUERY

# Use this query to test all agents
await orchestrator.process_query(USER_QUERY, session_id="test-123")
```

---

## 📚 Documentation Files

| File | Purpose |
|------|---------|
| [SYSTEM_PROMPTS_GUIDE.md](SYSTEM_PROMPTS_GUIDE.md) | Complete implementation guide |
| [test_system_prompts.py](test_system_prompts.py) | Test file with examples |
| **This file** | Quick reference |

---

## 🎯 Key Features

### 1. Each Agent is Self-Contained
```python
agent = IntentAgent(llm_provider)
print(agent.system_prompt)  # Prompt ready to use
```

### 2. Structured Outputs
Every agent returns consistent JSON format:
```json
{
  "intent": "...",
  "confidence": 0.0-1.0,
  "required_agents": [...]
}
```

### 3. LangSmith Integration
- `@traceable` decorator on all agents
- Metadata includes `session_id` for threading
- Named nodes for clear visualization
- Nested spans for LLM calls

### 4. Testing Support
```bash
python test_system_prompts.py  # Full test
```

---

## 💡 Usage Examples

### Example 1: Access Master Prompt
```python
from agents.ingestion_agent import MASTER_SYSTEM_PROMPT
print(MASTER_SYSTEM_PROMPT)
```

### Example 2: Use in Agent
```python
agent = SynthesisAgent(llm_provider)

# Prompt is available
prompt = agent.system_prompt

# Use in LLM call
response = await llm_provider.generate(
    prompt=user_query,
    system_prompt=agent.system_prompt,
    temperature=0.7
)
```

### Example 3: Get All Prompts
```python
from test_system_prompts import get_agent_prompts

all_prompts = get_agent_prompts()
for name, prompt in all_prompts.items():
    print(f"{name}: {prompt[:100]}...")
```

---

## 🔍 Verification Checklist

- [x] Master prompt defined in IngestionAgent
- [x] All 8 agents have agent-specific prompts
- [x] Prompts accessible via `agent.system_prompt`
- [x] Test file created with examples
- [x] User query template provided
- [x] Documentation complete
- [x] LangSmith integration ready

---

## 🛠️ Next Steps

1. **Test the implementation:**
   ```bash
   python test_system_prompts.py
   ```

2. **Check LangSmith traces:**
   - Visit https://smith.langchain.com
   - Look for named agent nodes
   - Verify nested spans
   - Check thread grouping

3. **Integrate with LangGraph:**
   - Use prompts in graph nodes
   - Pass `session_id` in context
   - Verify trace visualization

4. **Customize for your use case:**
   - Modify prompts as needed
   - Add domain-specific instructions
   - Adjust output formats

---

## ✅ Status: READY TO USE

All system prompts are implemented and integrated. Your agents are now optimized for LangSmith visualization!

**Test Command:** `python test_system_prompts.py`

**Documentation:** See [SYSTEM_PROMPTS_GUIDE.md](SYSTEM_PROMPTS_GUIDE.md) for details.
