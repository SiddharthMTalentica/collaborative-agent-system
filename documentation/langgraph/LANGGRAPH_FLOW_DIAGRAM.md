# LangGraph Orchestrator - Visual Flow Diagram

## Full Workflow Graph with Conditional Routing

```
                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  INGESTION  │ ◄──┐
                    │   (Node 1)  │    │
                    └──────┬──────┘    │
                           │           │
                           ▼           │
                    ┌─────────────┐    │
                    │   PLANNER   │    │
                    │   (Node 2)  │    │
                    └──────┬──────┘    │
                           │           │
                    ┌──────┴──────┐    │
                    │  Strategy?  │    │
                    └──────┬──────┘    │
                           │           │
              ┌────────────┼────────────┐
              │            │            │
        [Serial]      [Parallel]   [Adaptive]
              │            │            │
              ▼            ▼            ▼
       ┌─────────────┐ ┌─────────────┐
       │   INTENT    │ │   INTENT    │
       │   (Node 3)  │ │   (Node 3)  │
       └──────┬──────┘ └──────┬──────┘
              │                │
              ▼                │ (parallel)
       ┌─────────────┐         │
       │   MEMORY    │ ◄───────┘
       │   (Node 4)  │
       └──────┬──────┘
              │
              ▼
       ┌─────────────┐
       │  RETRIEVAL  │ ◄──────┐ RETRY CYCLE
       │   (Node 5)  │        │ (max 2-3x)
       └──────┬──────┘        │
              │               │
       ┌──────┴──────┐        │
       │ Documents?  │        │
       └──────┬──────┘        │
              │               │
       ┌──────┴──────────┐    │
       │                 │    │
    [Found]          [None]   │
       │                 │    │
       │           ┌─────┴────┴─────┐
       │           │ Retry Count?   │
       │           └─────┬────┬─────┘
       │                 │    │
       │            [0-1] │    │ [2+]
       │                 │    │
       │           ┌─────┘    └─────┐
       │           │                │
       │    [Retry Retrieval]  [Retry Intent]
       │           │                │
       │           └────────────────┘
       │
       ▼
┌─────────────┐
│  REASONING  │
│   (Node 6)  │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  SYNTHESIS  │ ◄──────┐ RETRY CYCLE
│   (Node 7)  │        │ (max 1x)
└──────┬──────┘        │
       │               │
       ▼               │
┌─────────────┐        │
│ GUARDRAILS  │        │
│   (Node 8)  │        │
└──────┬──────┘        │
       │               │
┌──────┴──────┐        │
│  Approved?  │        │
└──────┬──────┘        │
       │               │
  ┌────┴────┬──────────┴─────┬──────────┐
  │         │                │          │
[Pass]  [Refine]        [Escalate]  [Block]
  │         │                │          │
  │         └────────────────┘          │
  │                                     │
  └─────────────┬───────────────────────┘
                │
                ▼
         ┌─────────────┐
         │  FINALIZE   │
         │   (Node 9)  │
         └──────┬──────┘
                │
                ▼
         ┌─────────────┐
         │     END     │
         └─────────────┘
```

## Execution Paths by Strategy

### 1. Serial Strategy (Simple Queries)

```
Ingestion → Planner → Intent → Memory → Retrieval → Reasoning → Synthesis → Guardrails → Finalize
```

- **No retries**
- **No parallel execution**
- **Fastest path for simple queries**

### 2. Parallel Strategy (Standard Queries)

```
Ingestion → Planner
                ├──→ Intent    ┐
                └──→ Memory    ├──→ Retrieval → Reasoning → Synthesis → Guardrails → Finalize
                               │   (can retry 2x)            (can retry 1x)
                               └─────────┘
```

- **Intent & Memory run in parallel**
- **Retrieval retries if no documents (max 2)**
- **Synthesis retries if guardrails fail (max 1)**

### 3. Adaptive Strategy (Complex Queries)

```
Ingestion → Planner
                ├──→ Intent    ┐
                └──→ Memory    ├──→ Retrieval → Reasoning → Synthesis → Guardrails → Finalize
                               │   (can retry 3x)            (can retry 1x)
                               │   ↓ (cycle back)
                               └───Intent (reformulate)
```

- **Maximum parallelization**
- **Retrieval retries up to 3 times**
- **Can cycle back to Intent for reformulation**
- **Synthesis refinement on guardrails failure**

## Conditional Routing Logic

### After Planner Node

```python
def _route_after_planner(state):
    strategy = state['planner_output']['strategy']
    return strategy  # → "parallel" or "serial"
```

### After Intent Node

```python
def _route_after_intent(state):
    if state['memory_output']:
        return "retrieval"  # Memory already done
    return "memory"  # Go get memory
```

### After Retrieval Node (WITH CYCLES)

```python
def _route_after_retrieval(state):
    docs = state['retrieval_output']['documents']
    retry_count = state['retry_count']

    if len(docs) == 0 and retry_count < 2:
        if retry_count == 0:
            return "retry_retrieval"  # ← CYCLE back to retrieval
        else:
            return "retry_intent"  # ← CYCLE back to intent
    return "reasoning"  # Proceed normally
```

### After Guardrails Node (WITH CYCLES)

```python
def _route_after_guardrails(state):
    output = state['guardrails_output']

    if output['needs_refinement'] and state['retry_count'] < 1:
        return "retry_synthesis"  # ← CYCLE back to synthesis

    if output['should_escalate']:
        return "escalate"  # Escalate to human

    return "finalize"  # Complete
```

## State Management

### AgentState TypedDict

```python
{
    # Input
    'query_data': {...},
    'normalized_input': {...},

    # Context
    'query_id': str,
    'session_id': str,
    'user_id': str,

    # Agent Outputs (accumulated)
    'ingestion_output': {...},
    'planner_output': {...},
    'intent_output': {...},
    'memory_output': {...},
    'retrieval_output': {...},
    'reasoning_output': {...},
    'synthesis_output': {...},
    'guardrails_output': {...},

    # Flow Control
    'retry_count': int,
    'should_retry': bool,
    'should_escalate': bool,
    'approved': bool,

    # Results
    'final_response': {...},
    'error': str | None
}
```

## Retry/Cycle Limits

| Agent     | Max Retries | Cycle Targets          | Condition             |
| --------- | ----------- | ---------------------- | --------------------- |
| Retrieval | 2-3         | self, intent           | No documents found    |
| Synthesis | 1           | self                   | Guardrails refinement |
| Intent    | N/A         | N/A (target of cycles) | Called from retrieval |

## Benefits Over Legacy Orchestrator

| Feature             | Legacy (Manual) | LangGraph    |
| ------------------- | --------------- | ------------ |
| Dynamic Routing     | ❌ Hardcoded    | ✅ Yes       |
| Conditional Paths   | ❌ No           | ✅ Yes       |
| Retry/Cycle Support | ❌ No           | ✅ Yes       |
| State Management    | ❌ Manual       | ✅ Built-in  |
| Visual Graph        | ❌ No           | ✅ Yes       |
| Type-Safe State     | ❌ No           | ✅ TypedDict |
| Parallel Execution  | ✅ asyncio      | ✅ Built-in  |
| Error Recovery      | ❌ Limited      | ✅ Cycles    |

## Example: Retrieval Retry Cycle

```
Query: "Tell me about machine learning"

Step 1: Retrieval (attempt 1)
├─ Search query: "machine learning"
├─ Documents found: 0
├─ retry_count: 0
└─ Route: "retry_retrieval" ← CYCLE BACK

Step 2: Retrieval (attempt 2)
├─ Search query: "machine learning" (expanded)
├─ Documents found: 0
├─ retry_count: 1
└─ Route: "retry_intent" ← CYCLE TO INTENT

Step 3: Intent (reformulation)
├─ Analyze: query too broad
├─ Suggestion: add context
└─ Return to retrieval

Step 4: Retrieval (attempt 3)
├─ Search query: "machine learning basics introduction"
├─ Documents found: 5
├─ retry_count: 2
└─ Route: "reasoning" ← SUCCESS, PROCEED
```

This demonstrates the power of LangGraph's cycle capability for improving retrieval quality!
