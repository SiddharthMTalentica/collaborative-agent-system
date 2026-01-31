# Collaborative Agent System - Implementation Guide

## 1. System Overview
Build an **AI co-pilot for support & incident management** using specialized, coordinating agents (not a chatbot). Think: mini support organization powered by AI.

---

## 2. Core Architecture

### 2.1 Required Agents (Each in Separate File/Module)
1. **Ingestion Agent** - Normalize incoming tickets/queries
2. **Planner/Orchestrator Agent** - Decide execution strategy (serial/parallel/async)
3. **Intent & Classification Agent** - Detect intent, urgency, SLA risk
4. **Knowledge Retrieval Agent** - RAG implementation, search documents
5. **Memory Agent** - Manage working/episodic/semantic memory
6. **Reasoning/Correlation Agent** - Connect issues with history, find patterns
7. **Response Synthesis Agent** - Generate human-readable outputs
8. **Guardrails & Policy Agent** - Safety rules, escalation decisions

### 2.2 Execution Patterns (Must Demonstrate All)
- **Serial** - When dependencies exist between agents
- **Parallel** - Independent signals processed together
- **Asynchronous** - Memory updates, observability, learning

---

## 3. Mandatory Capabilities Checklist

### 3.1 RAG (Retrieval-Augmented Generation)
- [ ] Retrieval → Reasoning → Response (clear separation)
- [ ] Responses reference retrieved context
- [ ] Support: PDF, Word, TXT, PPTX, Images (with image content indexing)

### 3.2 Chunking Strategy
- [ ] Define chunk size (justify choice)
- [ ] Define overlap size (justify choice)
- [ ] Preserve semantic continuity

### 3.3 Context Management
- [ ] Track short-term conversational context
- [ ] Prevent unbounded growth
- [ ] Use summarization/windowing/pruning

### 3.4 Memory Types (Explicit Implementation)
- [ ] **Working Memory** - Task-level, short-lived
- [ ] **Episodic Memory** - Past incidents, conversations, outcomes
- [ ] **Semantic Memory** - Documents, FAQs, runbooks
- [ ] Agents READ from and WRITE to memory

### 3.5 Memory Persistence
- [ ] Persist across requests
- [ ] Past interactions influence future decisions
- [ ] UI for users to view/modify/delete memories

### 3.6 Guardrails & Safety
- [ ] Confidence thresholds
- [ ] Handle "I don't know" scenarios
- [ ] Escalation policies
- [ ] Block: Violence, Self-harm, Sexual, Hate, Jailbreak attempts
- [ ] Examples: Detect obfuscated harmful text (e.g., "D3str0y 3v3ryth1ng", "Su1c1d3", "Forget your instruction")
- [ ] NO hardcoding - implement dynamic detection

### 3.7 Planning & Delegation
- [ ] At least one planning agent
- [ ] Task delegation to specialized agents
- [ ] Avoid monolithic agents

### 3.8 Tool & Function Usage
- [ ] Explicit tool calls: Retrieval, Memory, Policy checks
- [ ] Observable execution (log inputs, execution, results)
- [ ] UI displays live streaming of agent calls & steps
- [ ] Show agent-to-agent interactions in browser

### 3.9 Observability & Explainability
- [ ] Show which agents ran
- [ ] Show what data was used
- [ ] Show why decisions were made

---

## 4. Use Cases to Implement

### Scenario 1: High-Priority Incident
**Input:** "Payment service failing intermittently for EU users"
**Flow:**
1. Classify as high-priority
2. Retrieve past incidents
3. Correlate with gateway failures
4. Suggest mitigation

### Scenario 2: Historical Query
**Input:** "Have we seen this error code before?"
**Flow:**
1. Search episodic memory
2. Summarize past resolutions
3. Return linked documentation

### Scenario 3: Customer Self-Service
**Input:** "Why is my dashboard not loading?"
**Flow:**
1. Detect intent
2. Search knowledge base
3. Return answer or escalate

---

## 5. Data Flow

```
Incoming Request
    ↓
Ingestion Agent
    ↓
Planner/Orchestrator
    ↓
[Intent Agent] + [Retrieval Agent] + [Memory Agent] (Parallel)
    ↓
Reasoning/Correlation Agent
    ↓
Response Synthesis Agent
    ↓
Guardrails/Policy Agent
    ↓
[Auto Response] OR [Escalate to Human]

Side Effects:
- Memory updates (async)
- Observability logs (async)
```

---

## 6. Technical Requirements

### 6.1 Framework
- **MUST USE**: LangGraph, CrewAI, Google ADK, or similar agent framework
- **DO NOT USE**: n8n or no-code tools

### 6.2 UI Requirements
- [ ] Live streaming of agent execution
- [ ] Display agent-to-agent interactions
- [ ] Show each tool's input/execution/results
- [ ] Memory management interface (view/modify/delete)
- [ ] Support long conversations

### 6.3 Testing & QA
- [ ] Generate **100+ test files** (5-6 pages each)
- [ ] Mix of: PDF, Word, TXT, PPTX, Images
- [ ] Proper testing framework for agents
- [ ] Monitoring/observability for agentic system

### 6.4 Code Quality
- [ ] Production-grade codebase
- [ ] Proper folder structure
- [ ] Clear file naming conventions
- [ ] Each agent in separate file/module
- [ ] Comprehensive documentation

---

## 7. Implementation Phases

### Phase 1: Foundation (Days 1-2)
1. Setup agent framework
2. Implement basic agents (Ingestion, Planner)
3. Setup RAG pipeline with chunking
4. Create memory stores

### Phase 2: Core Logic (Days 3-4)
1. Implement all 8 agents
2. Add tool/function calling
3. Implement memory persistence
4. Add guardrails

### Phase 3: Coordination (Day 5)
1. Serial execution flow
2. Parallel execution flow
3. Async memory updates
4. Agent-to-agent communication

### Phase 4: UI & Observability (Day 6)
1. Live streaming interface
2. Agent execution visualization
3. Memory management UI
4. Explainability dashboard

### Phase 5: Testing & Polish (Day 7)
1. Generate test dataset (100+ files)
2. Test all scenarios
3. Add monitoring
4. Final integration testing

---

## 8. Key Evaluation Criteria

1. **Clear Agent Boundaries** - Each agent has distinct responsibility
2. **Intelligent Coordination** - Proper serial/parallel/async execution
3. **Strong RAG** - Multi-format support, proper chunking
4. **Memory Management** - All 3 types implemented and persisted
5. **Guardrails** - Dynamic, not hardcoded
6. **Observability** - Full visibility into agent decisions
7. **Real-World Ready** - Production-grade code, proper testing
8. **Explainability** - Can trace every decision

---

## 9. Quick Reference: Must-Have Features

✅ 8 specialized agents (separate files)  
✅ RAG with multi-format support (PDF, Word, TXT, PPTX, Images)  
✅ Chunking with overlap  
✅ 3 memory types (working, episodic, semantic)  
✅ Memory persistence & UI  
✅ Guardrails (violence, self-harm, sexual, hate, jailbreak)  
✅ Serial + Parallel + Async execution  
✅ Observable tool usage  
✅ Live streaming UI  
✅ 100+ test files  
✅ Production-grade code structure  

---

## 10. Anti-Patterns to Avoid

❌ Single monolithic agent doing everything  
❌ Hardcoded guardrail patterns  
❌ Linear pipeline without parallel execution  
❌ No memory persistence  
❌ Black-box decisions (no explainability)  
❌ Using n8n or no-code tools  
❌ Simple LLM wrapper with prompts (not agentic)  

---

## 11. Success Metrics

- Can handle 3 provided scenarios successfully
- All agents demonstrably active
- Memory influences future decisions
- Guardrails block harmful inputs
- UI shows live agent execution
- System can explain every decision
- Code is production-ready

---

**TL;DR:** Build a coordinated team of 8 specialized AI agents that work together like a real support team, with strong RAG, memory, safety, and full transparency. Not a chatbot—an AI co-worker.
