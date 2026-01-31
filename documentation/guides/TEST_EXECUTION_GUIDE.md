# Agent Execution Patterns - Test Guide

## Overview

Created test files to demonstrate different agent execution patterns in your LangGraph orchestrator system:

- **Sequential (Serial)** execution
- **Parallel** execution
- **Adaptive (Complex)** execution with retries
- **Async Concurrent** execution

## Test Files Created

### 1. `test_execution_patterns.py` (COMPREHENSIVE)

**Full orchestrator test with all agents**

Runs 4 test suites:

#### Test 1: Sequential Execution

```
Query Type: SIMPLE (short queries)
Example: "What is Python?"
Triggers: serial strategy
Flow: ingestion → planner → intent → memory → retrieval → reasoning → synthesis → guardrails → finalize
Pattern: Agents run ONE AT A TIME
```

#### Test 2: Parallel Execution

```
Query Type: STANDARD (medium queries)
Example: "How do I implement microservices architecture?"
Triggers: parallel strategy
Flow: ingestion → planner → [intent + memory in parallel] → retrieval → reasoning → synthesis → guardrails → finalize
Pattern: Intent and Memory run SIMULTANEOUSLY
```

#### Test 3: Adaptive Execution

```
Query Type: COMPLEX (long queries, 50+ words)
Example: "Design a comprehensive distributed system with microservices, load balancing, circuit breakers..."
Triggers: adaptive strategy
Flow: Same as parallel BUT with conditional routing and retry capabilities
Pattern: Dynamic routing with possible RETRIES on retrieval/synthesis failures
```

#### Test 4: Async Concurrent

```
Multiple queries: Each with its own session
Example: 3 different queries running at the same time
Triggers: All strategies can run concurrently
Flow: Multiple orchestrator workflows running simultaneously
Pattern: True CONCURRENT execution with asyncio.gather()
```

**Run it:**

```bash
python test_execution_patterns.py
```

---

### 2. `test_quick_patterns.py` (QUICK VERSION)

**Simplified test - individual agents only**

Faster to run, tests agents without full orchestrator.

#### Test 1: Sequential

```python
# Calls agents one after another
planner_result = await planner.execute(...)
intent_result = await intent_agent.execute(...)
# Second agent waits for first to complete
```

#### Test 2: Parallel

```python
# Calls multiple agents simultaneously
results = await asyncio.gather(
    planner.execute(...),
    memory.execute(...)
)
# Both agents run at the same time
```

#### Test 3: Async Concurrent

```python
# Multiple queries with different sessions
results = await asyncio.gather(
    process_query(query1, session1),
    process_query(query2, session2),
    process_query(query3, session3)
)
# All queries run concurrently
```

**Run it:**

```bash
python test_quick_patterns.py
```

---

## How Query Types Trigger Different Strategies

Based on `agents/planner_agent.py` logic:

| Query Type   | Word Count  | Strategy   | Execution Pattern                               |
| ------------ | ----------- | ---------- | ----------------------------------------------- |
| **Simple**   | < 10 words  | `serial`   | Sequential, no retries                          |
| **Standard** | 10-50 words | `parallel` | Parallel where possible, retries enabled        |
| **Complex**  | > 50 words  | `adaptive` | Dynamic routing, max retries, conditional logic |

### Setting Query Type

```python
query_data = {
    "content": "your query text",
    "text": "your query text",
    "metadata": {
        "type": "simple"    # or "standard" or "complex"
    }
}
```

---

## Execution Flow Visualization

### Sequential (Serial)

```
Query → Ingestion → Planner
                       ↓
                    Intent
                       ↓
                    Memory
                       ↓
                   Retrieval
                       ↓
                   Reasoning
                       ↓
                   Synthesis
                       ↓
                  Guardrails
                       ↓
                   Finalize
```

### Parallel

```
Query → Ingestion → Planner
                       ↓
            ┌──────────┴──────────┐
            ↓                     ↓
         Intent               Memory
            └──────────┬──────────┘
                       ↓
                   Retrieval (conditional, can retry)
                       ↓
                   Reasoning
                       ↓
                   Synthesis (can retry if needed)
                       ↓
                  Guardrails (conditional routing)
                       ↓
                   Finalize
```

### Adaptive (Complex)

```
Query → Ingestion → Planner
                       ↓
            ┌──────────┴──────────┐
            ↓                     ↓
         Intent               Memory
            └──────────┬──────────┘
                       ↓
                   Retrieval ←──┐ (retry up to 3x)
                       ↓         │
                   Reasoning     │
                       ↓         │
                   Synthesis ←──┤ (retry if needed)
                       ↓         │
                  Guardrails ────┘ (can route back)
                       ↓
                   Finalize/Escalate
```

### Async Concurrent

```
Session 1: Query 1 → [Full Workflow] ──┐
Session 2: Query 2 → [Full Workflow] ──┼→ All running simultaneously
Session 3: Query 3 → [Full Workflow] ──┘
```

---

## Viewing Results in LangSmith

### Step 1: Run Tests

```bash
# Comprehensive test (all agents)
python test_execution_patterns.py

# Quick test (individual agents)
python test_quick_patterns.py
```

### Step 2: Open LangSmith UI

1. Go to: https://smith.langchain.com/
2. Select project: `collaborative-agent-system`
3. Click **"Threads"** tab (not Runs)

### Step 3: Find Your Sessions

- Each test creates sessions with UUIDs
- Look for sessions created around the time you ran tests
- Session IDs are printed in console output

### Step 4: Analyze Execution

Click on a thread to see:

**Sequential Pattern:**

- Agents execute one by one
- Each agent starts AFTER previous completes
- Linear trace hierarchy

**Parallel Pattern:**

- Intent and Memory show overlapping time ranges
- Both agents start at nearly the same time
- Parallel branches in trace tree

**Adaptive Pattern:**

- Look for conditional routing
- May see retry loops (retrieval retry, synthesis retry)
- More complex trace structure

**Async Concurrent:**

- Multiple separate threads
- Different session IDs
- All show overlapping time ranges

---

## Test Query Examples

### Simple Queries (Serial Execution)

```python
"What is Python?"
"Define API"
"Hello world"
"What is Docker?"
```

### Standard Queries (Parallel Execution)

```python
"How do I implement microservices architecture?"
"What are best practices for REST API design?"
"Explain OAuth2 authentication flow"
"How to set up CI/CD pipeline?"
```

### Complex Queries (Adaptive Execution)

```python
"""Design a comprehensive distributed system architecture that includes
microservices, message queues, load balancing, service discovery, circuit
breakers, distributed tracing, and handles both synchronous REST APIs and
asynchronous event-driven communication."""

"""Provide detailed explanation of production-ready ML pipeline with data
preprocessing, feature engineering, model training, hyperparameter tuning,
deployment with A/B testing, monitoring for model drift, and automated
retraining workflows."""
```

---

## Key Metrics to Check

### In Console Output

```
✅ Query processed
   Strategy: parallel | serial | adaptive
   Mode: dynamic
   Estimated Time: 4000ms
   LangSmith Run: <run-id>
```

### In LangSmith UI

**Threads Tab:**

- Number of runs in thread (queries in session)
- Total duration
- Success/failure status

**Individual Run:**

- Execution tree (parent → children)
- Timing for each agent
- Metadata (session_id, user_id, strategy)
- Agent outputs

**Compare Patterns:**

- Serial: ~6s estimated (sequential)
- Parallel: ~4s estimated (concurrent agents)
- Adaptive: ~5s+ (includes retries)

---

## Troubleshooting

### Tests Not Running

```bash
# Check Python environment
python --version
# Should be 3.9+

# Check dependencies
pip list | grep langsmith
# Should show langsmith 0.4.37

# Check environment variables
echo $LANGCHAIN_TRACING_V2
echo $LANGCHAIN_API_KEY
```

### Traces Not Appearing

1. Check `.env` file has correct keys
2. Verify LangSmith API key is valid
3. Check project name matches
4. Look in "Runs" tab if not in "Threads"

### Import Errors

```bash
# Reinstall dependencies
pip install -r requirements.txt

# Check database (may need to be running)
# Some agents connect to DB at import time
```

---

## Summary

**Created Files:**

- ✅ `test_execution_patterns.py` - Full orchestrator test
- ✅ `test_quick_patterns.py` - Quick agent test

**Execution Patterns Demonstrated:**

- ✅ Sequential (Serial)
- ✅ Parallel
- ✅ Adaptive (Complex)
- ✅ Async Concurrent

**How to Run:**

```bash
# Quick version (faster, simpler)
python test_quick_patterns.py

# Full version (complete orchestrator)
python test_execution_patterns.py
```

**What to Observe:**

1. Console output shows strategy used
2. LangSmith Threads tab shows grouped sessions
3. Timing differences between patterns
4. Trace hierarchy shows execution flow

**No Changes to Original Code:**

- All tests are separate files
- Original orchestrator/agents unchanged
- Tests use existing functionality
