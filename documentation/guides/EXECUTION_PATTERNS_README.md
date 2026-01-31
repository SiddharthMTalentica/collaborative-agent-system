# 🚀 Quick Start: Test Agent Execution Patterns

## What Was Created

3 test files to demonstrate Sequential, Parallel, and Async execution patterns in your multi-agent system.

## Files

### 1. 🎬 Visual Demo (START HERE)

```bash
python demo_execution_patterns.py
```

**Best for:** Understanding the concepts visually  
**Runtime:** ~15 seconds  
**Shows:** Animated visualization of all 4 patterns

### 2. ⚡ Quick Test (FAST)

```bash
python test_quick_patterns.py
```

**Best for:** Quick verification, individual agent testing  
**Runtime:** ~5-10 seconds  
**Shows:** 3 tests with individual agents

### 3. 🔬 Full Test (COMPREHENSIVE)

```bash
python test_execution_patterns.py
```

**Best for:** Complete orchestrator testing with real queries  
**Runtime:** ~30-60 seconds  
**Shows:** 4 complete test suites with full agent pipeline

## Execution Patterns Explained

### 📊 Pattern Comparison

| Pattern        | Query Type             | Agents Behavior              | Speed     | Use Case         |
| -------------- | ---------------------- | ---------------------------- | --------- | ---------------- |
| **Sequential** | Simple (< 10 words)    | One at a time                | ~6s       | Quick lookups    |
| **Parallel**   | Standard (10-50 words) | Intent + Memory simultaneous | ~4s       | Normal queries   |
| **Adaptive**   | Complex (> 50 words)   | Parallel + Retries           | ~5s+      | Complex analysis |
| **Concurrent** | Multiple queries       | All independent              | 3x faster | Multiple users   |

## How to Control Execution Pattern

Your orchestrator automatically chooses based on query characteristics:

```python
# Simple query → Sequential
query_data = {
    "text": "What is Python?",
    "metadata": {"type": "simple"}
}

# Standard query → Parallel
query_data = {
    "text": "How to implement REST API with authentication?",
    "metadata": {"type": "standard"}
}

# Complex query → Adaptive
query_data = {
    "text": "Design a distributed system with microservices, load balancing...",
    "metadata": {"type": "complex"}
}
```

## View Results

### In Console

Look for:

```
✅ Query processed
   Strategy: parallel | serial | adaptive
   Mode: dynamic
```

### In LangSmith UI

1. Go to: https://smith.langchain.com/
2. Select project: `collaborative-agent-system`
3. Click **"Threads"** tab
4. Find your session ID (printed in console)
5. Expand to see agent execution flow

## Quick Examples

### Run Visual Demo

```bash
python demo_execution_patterns.py
```

Output shows animated execution with timing

### Run Quick Test

```bash
python test_quick_patterns.py
```

Tests individual agents, faster execution

### Run Full Test

```bash
python test_execution_patterns.py
```

Complete orchestrator with all agents

## Expected Behavior

### Sequential

```
Ingestion → Planner → Intent → Memory → Retrieval → Reasoning → Synthesis → Guardrails
(each waits for previous)
```

### Parallel

```
Ingestion → Planner
                 ↓
         [Intent + Memory] ← Run simultaneously
                 ↓
         Retrieval → Reasoning → Synthesis → Guardrails
```

### Adaptive

```
Same as Parallel BUT:
• Retrieval can retry up to 3 times
• Synthesis can retry if guardrails request refinement
• Conditional routing based on agent outputs
```

### Concurrent

```
Session 1: [Full Workflow]
Session 2: [Full Workflow]  ← All run at same time
Session 3: [Full Workflow]
```

## Troubleshooting

### Tests Won't Run

```bash
# Check Python version (need 3.9+)
python --version

# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### No Output / Hangs

- Check if database is required and running
- Check `.env` file has correct API keys
- Try the visual demo first (no external dependencies)

### Import Errors

Some agents import database models. If you see import errors:

```bash
# Make sure database is accessible
# Or run the visual demo which doesn't use real agents
python demo_execution_patterns.py
```

## Summary

✅ **3 test files created** (no changes to original code)  
✅ **4 execution patterns demonstrated**  
✅ **Full LangSmith tracing integration**  
✅ **Visual guides and documentation**

**Start with:** `python demo_execution_patterns.py` to see concepts  
**Then run:** `python test_quick_patterns.py` for real tests  
**Finally:** `python test_execution_patterns.py` for comprehensive testing

**Documentation:** See `TEST_EXECUTION_GUIDE.md` for detailed information
