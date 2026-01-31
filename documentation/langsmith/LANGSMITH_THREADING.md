# LangSmith Thread Grouping - Complete Guide

## Overview

Your collaborative agent system supports **LangSmith Thread Grouping**, enabling conversation thread visualization in the LangSmith UI Threads tab. This document covers implementation, usage, and troubleshooting.

## What is Thread Grouping?

Thread grouping organizes multiple traces that belong to the same conversation into a single thread view, similar to how messaging apps group messages by conversation. This makes it easy to:

- **Track multi-turn conversations** across multiple queries
- **Analyze session-level behavior** and patterns
- **Debug conversation flows** from start to finish
- **View the complete user journey** in one place

## Quick Start

### Viewing Threads in LangSmith

1. **Go to**: https://smith.langchain.com/
2. **Select**: Projects → `collaborative-agent-system`
3. **Click**: **"Threads"** tab
4. **See**: All traces grouped by `session_id`

### API Usage

```python
import requests

session_id = "user-session-123"

# Query 1
response1 = requests.post(
    "http://localhost:8000/api/v1/query",
    json={
        "query": "What is microservices architecture?",
        "session_id": session_id
    }
)

# Query 2 (same session - will be grouped)
response2 = requests.post(
    "http://localhost:8000/api/v1/query",
    json={
        "query": "How do microservices communicate?",
        "session_id": session_id
    }
)
```

---

## How It Works

### Session-Based Grouping

All traces with the same `session_id` are automatically grouped into a thread:

```
Session: abc-123
├── Query 1: "What is microservices?"
│   ├── PlannerAgent
│   ├── IntentAgent
│   ├── LLM Call 1
│   └── ...
├── Query 2: "How do they communicate?"
│   ├── PlannerAgent
│   ├── IntentAgent
│   ├── LLM Call 2
│   └── ...
└── Query 3: "What are the benefits?"
    ├── PlannerAgent
    ├── IntentAgent
    ├── LLM Call 3
    └── ...
```

### Thread Metadata

Each trace includes metadata for thread grouping:

- `thread_id`: Same as `session_id`
- `session_id`: Unique session identifier
- `user_id`: User identifier
- `agent_name`: Name of the executing agent

---

## LangSmith Threading Requirements

Based on [LangSmith official documentation](https://docs.langchain.com/langsmith/threads):

1. **Metadata Key**: Must use one of these keys:
   - `"session_id"` (we use this)
   - `"thread_id"`
   - `"conversation_id"`

2. **Metadata Placement**: Must be in run metadata, not tags or other fields

3. **Consistency**: ALL runs in a thread must have the same metadata value

4. **Parameter Pattern**: Use `langsmith_extra` as a special keyword argument

---

## Implementation Pattern

### Correct Pattern (Currently Implemented)

```python
from langsmith import traceable

# 1. Wrapper method prepares langsmith_extra
async def execute(self, input_data, context):
    session_id = context.get('session_id')

    if session_id:
        langsmith_extra = {
            "metadata": {
                "session_id": session_id  # Required key
            }
        }
        # Pass langsmith_extra as special keyword argument
        return await self._execute_traced(
            input_data=input_data,
            context=context,
            langsmith_extra=langsmith_extra
        )
    else:
        return await self._execute_traced(
            input_data=input_data,
            context=context
        )

# 2. Decorated method does NOT include langsmith_extra in signature
@traceable(run_type="chain")
async def _execute_traced(self, input_data, context):
    # The @traceable decorator intercepts langsmith_extra
    # and applies it to the run metadata automatically
    # Your actual logic here
    pass
```

### Key Points

1. **`langsmith_extra` is NOT a regular parameter**
   - It's intercepted by the `@traceable` decorator
   - Do NOT include it in the decorated function's signature
   - Pass it as a keyword argument when calling the function

2. **Metadata Propagation**
   - Child runs automatically inherit parent's metadata
   - LLM calls within agent execution automatically get session_id
   - No need to manually pass metadata to every child

3. **Thread Visibility**
   - Threads appear in: LangSmith UI → Project → **Threads** tab
   - NOT in the "Runs" tab
   - Filter/search by session_id to find specific threads

---

## Implementation in Our System

### 1. Orchestrator Level

**File**: `orchestrator.py`

```python
async def process_query(self, query_data, session_id, user_id, db, stream_callback=None):
    """Main entry point"""
    langsmith_extra = {
        "metadata": {
            "session_id": session_id,  # Thread grouping key
            "user_id": user_id
        }
    }

    return await self._process_query_traced(
        query_data=query_data,
        session_id=session_id,
        user_id=user_id,
        db=db,
        stream_callback=stream_callback,
        langsmith_extra=langsmith_extra  # Special keyword argument
    )

@traceable(name="orchestrator_workflow", run_type="chain")
async def _process_query_traced(self, query_data, session_id, user_id, db, stream_callback=None):
    """Traced method - metadata applied automatically"""
    # LangGraph execution
    result = await self.workflow.ainvoke(initial_state)
    return result
```

### 2. Agent Level

**File**: `agents/base_agent.py`

```python
async def execute(self, input_data, context=None):
    """Agent execution with threading"""
    context = context or {}
    session_id = context.get('session_id')

    if session_id:
        langsmith_extra = {
            "metadata": {
                "session_id": session_id,
                "user_id": context.get('user_id'),
                "agent_name": self.name
            }
        }
        return await self._execute_traced(
            input_data=input_data,
            context=context,
            langsmith_extra=langsmith_extra
        )
    else:
        return await self._execute_traced(
            input_data=input_data,
            context=context
        )

@traceable(run_type="chain")
async def _execute_traced(self, input_data, context):
    """Traced execution"""
    # Agent logic
    pass
```

### 3. Context Propagation

**File**: `orchestrator.py`

```python
def _build_context(self, state: AgentState) -> Dict[str, Any]:
    """Build execution context from state"""
    return {
        'query_id': state.get('query_id'),
        'session_id': state.get('session_id'),  # ← Passed to agents
        'user_id': state.get('user_id'),        # ← Passed to agents
        'db': state.get('db'),
        'start_time': state.get('start_time'),
        'parent_run_id': state.get('parent_run_id')
    }

# Used in node functions
async def _ingestion_node(self, state: AgentState) -> AgentState:
    output = await self.ingestion_agent.execute(
        state["query_data"],
        self._build_context(state)  # ← Passes session_id
    )
    return state
```

### Context Flow

```
API Request
  ↓ session_id from database
Orchestrator.process_query()
  ↓ langsmith_extra={"metadata": {"session_id": ...}}
_process_query_traced() [ROOT TRACE]
  ↓ session_id in state
LangGraph Workflow
  ↓ session_id in context
Agent.execute()
  ↓ langsmith_extra={"metadata": {"session_id": ...}}
_execute_traced() [CHILD TRACE - inherits metadata]
  ↓ same execution context
LLM Provider.generate() [CHILD TRACE - inherits metadata]
```

---

## Thread Structure in LangSmith UI

### Thread View Example

```
Thread: abc-123-session (3 queries)
├── Query 1: "What is microservices?"
│   └── orchestrator_workflow
│       ├── PlannerAgent → LLM
│       ├── IntentAgent → LLM
│       └── ...
├── Query 2: "How do they communicate?"
│   └── orchestrator_workflow
│       └── ...
└── Query 3: "Benefits of containerization?"
    └── orchestrator_workflow
        └── ...
```

### Thread View Features

- **Timeline View**: See queries in chronological order
- **Nested Traces**: Expand to see agent → LLM call hierarchy
- **Metadata Filters**: Filter by user_id, session_id
- **Performance Metrics**: Total session duration, per-query latency
- **Error Tracking**: See which query in a session failed

---

## Database Integration

The `session_id` is stored in the database for consistency:

**Table**: `queries`

```sql
SELECT
    session_id,
    query_text,
    langsmith_run_id,
    created_at
FROM queries
WHERE session_id = 'f769396c-bf1a-44fe-a653-c4353635d4f7'
ORDER BY created_at;
```

Result:

```
session_id              | query_text                         | created_at
------------------------|------------------------------------|-----------
f769396c...             | What is microservices?             | 10:15:23
f769396c...             | How do they communicate?           | 10:16:05
f769396c...             | What are the benefits?             | 10:17:12
```

This allows you to correlate database records with LangSmith threads.

---

## Memory System Integration

The `session_id` is also used by the memory system (Mem0):

**File**: `agents/memory_agent.py`

```python
async def _execute(self, input_data: Dict, context: Dict) -> Dict:
    session_id = context.get('session_id')
    user_id = context.get('user_id')

    # Retrieve memories for this session
    memories = await self.mem0_service.get_memories(
        user_id=user_id,
        session_id=session_id  # ← Same ID used for thread grouping
    )
```

This ensures that:

- Memory retrieval and LangSmith traces use the same session grouping
- You can see which memories influenced which responses in the thread view
- Debugging memory-related issues is easier with full conversation context

---

## Testing

### Test Files

1. **`test_thread_simple.py`**: Basic sync test
2. **`test_thread_async.py`**: Async pattern test
3. **`test_full_threading.py`**: Complete orchestrator test

### Running Tests

```bash
# Simple test
python test_thread_simple.py

# Async test
python test_thread_async.py

# Full orchestrator test
python test_full_threading.py
```

### Test Coverage

Run the thread grouping test:

```bash
.venv/bin/python3 test_langsmith_threads.py
```

This creates:

- **1 thread with 3 queries** (same session)
- **2 separate threads** (different sessions)

### Verification Steps

1. **Run a test** with multiple queries in the same session
2. **Go to LangSmith UI**: https://smith.langchain.com/
3. **Select your project** (e.g., "collaborative-agent-system")
4. **Click the "Threads" tab** (NOT "Runs")
5. **Look for the session_id** from your test
6. **Verify**: All queries from the same session appear as ONE thread

---

## Best Practices

### 1. Generate Session ID on First Query

```python
# Frontend/Client
if not session_id:
    session_id = str(uuid.uuid4())
    # Store in client for subsequent queries
```

### 2. Reuse Session ID for Follow-up Queries

```python
# Continue conversation
await orchestrator.process_query(
    query_data=follow_up_query,
    session_id=existing_session_id,  # ← Reuse
    user_id=user_id,
    db=db
)
```

### 3. End Session When Conversation Completes

```python
# User starts new topic → new session
new_session_id = str(uuid.uuid4())
```

### 4. Include Session Metadata in Traces

Already handled automatically - no additional code needed!

---

## Common Issues & Troubleshooting

### Issue 1: Threads Not Appearing in UI

**Symptom**: Traces appear in "Runs" tab but not "Threads" tab

**Causes**:

- Incorrect metadata key (must be `session_id`, `thread_id`, or `conversation_id`)
- Metadata not in correct location
- Using wrong pattern (e.g., `tracing_context()` instead of `langsmith_extra`)

**Solution**: Use the `langsmith_extra` pattern shown above

### Issue 2: Child Runs Not Grouped

**Symptom**: Parent run has metadata but children don't

**Causes**:

- Child runs not called within parent's execution context
- Async context lost (improper await handling)

**Solution**: Ensure child calls happen within parent's traced method

### Issue 3: Multiple Threads Instead of One

**Symptom**: Each query creates a separate thread

**Causes**:

- Different session_id for each query
- Session not persisted across requests

**Solution**: Use same session_id for all queries in a conversation

### Threads Not Grouping?

**Check 1**: Verify session_id is consistent

```python
print(f"Session ID: {session_id}")
```

**Check 2**: Verify metadata is being set
Check LangSmith UI → individual trace → Metadata tab → should see:

```json
{
  "thread_id": "f769396c-bf1a-44fe-a653-c4353635d4f7",
  "session_id": "f769396c-bf1a-44fe-a653-c4353635d4f7",
  "user_id": "8258accf-e039-4475-b81d-5a06ca61d9cf"
}
```

**Check 3**: LangSmith environment variables

```bash
echo $LANGCHAIN_TRACING_V2  # Should be "true"
echo $LANGCHAIN_API_KEY     # Should be set
```

### Missing Traces in Thread?

- Ensure all queries use the same `session_id`
- Check that LangSmith tracing is enabled for all queries
- Wait a few seconds for traces to appear (LangSmith has slight delay)

---

## Architecture Notes

### Why Not Use `tracing_context()`?

The `tracing_context()` approach works for metadata propagation but does NOT create threads in the UI. The official LangSmith pattern requires using `langsmith_extra` parameter.

```python
# DON'T USE (doesn't create threads)
with tracing_context(metadata={"session_id": session_id}):
    result = await function()

# DO USE (creates threads)
langsmith_extra = {"metadata": {"session_id": session_id}}
result = await function(langsmith_extra=langsmith_extra)
```

### Session Management

- **session_id**: UUID v4, stored in database
- **Creation**: First query in conversation creates session
- **Persistence**: Stored in `queries` and `sessions` tables
- **Propagation**: Passed through context dict to all agents
- **Thread Grouping**: Same session_id = same thread in UI

---

## Environment Variables

Required for LangSmith tracing:

```bash
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=<your-api-key>
LANGCHAIN_PROJECT=<your-project-name>
```

---

## Files Modified

1. ✅ `orchestrator.py` - Added `langsmith_extra` for thread metadata
2. ✅ `agents/base_agent.py` - Added `langsmith_extra` for agent metadata
3. ✅ `test_langsmith_threads.py` - Test thread grouping

---

## Benefits

✅ **Conversation tracking** - See full multi-turn conversations  
✅ **Session analytics** - Analyze user journeys  
✅ **Memory context** - Understand memory influence across queries  
✅ **Better debugging** - Debug conversation-level issues  
✅ **Tree view** - Visual conversation flow with nested traces  
✅ **Thread grouping enabled** - All traces grouped by `session_id`
✅ **Automatic metadata** - No manual tagging needed  
✅ **Database tracking** - Session ID stored in queries table

---

## References

- [LangSmith Thread Documentation](https://docs.langchain.com/langsmith/threads)
- [LangSmith Tracing Guide](https://docs.langchain.com/langsmith/tracing)
- [traceable Decorator API](https://python.langchain.com/api_reference/langsmith/run_helpers.html)

---

## Future Enhancements

1. **Thread Titles**: Add meaningful titles to threads (e.g., first query text)
2. **Thread Tags**: Tag threads by topic/category
3. **Thread Metrics**: Track conversation length, response times per thread
4. **Thread Search**: Implement thread search/filter by user_id, date, etc.

---

## Summary

Your collaborative agent system now provides full conversation tracking and thread-based trace organization in LangSmith! All queries with the same `session_id` will be grouped together in the Threads tab, showing the complete conversation flow with all agent executions and LLM calls nested underneath.
