# System Architecture - Visual Overview

## Complete System Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE (Port 3000)                   │
│  ┌──────────────┐                                                   │
│  │ LoginScreen  │  → Enter unique username                          │
│  │              │  → Create session via POST /api/sessions          │
│  └──────┬───────┘  → Store username + session_id in localStorage   │
│         │                                                            │
│         ↓                                                            │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              ChatInterface (Main Component)                   │  │
│  │                                                                 │  │
│  │  ┌─────────────────────────────────────────────────────────┐ │  │
│  │  │  WebSocket Connection                                    │ │  │
│  │  │  ws://localhost:8000/ws/query/{session_id}              │ │  │
│  │  │                                                           │ │  │
│  │  │  Events: agent_update, final_response                   │ │  │
│  │  └─────────────────────────────────────────────────────────┘ │  │
│  │                                                                 │  │
│  │  ┌────────────────────┐  ┌────────────────────────────────┐ │  │
│  │  │  ChatMessage       │  │  AgentExecutionPanel           │ │  │
│  │  │  - User messages   │  │  - Live agent status           │ │  │
│  │  │  - Bot responses   │  │  - Progress tracking           │ │  │
│  │  │  - Agent traces    │  │  - Data summaries              │ │  │
│  │  │  - Timestamps      │  │  - Real-time updates           │ │  │
│  │  └────────────────────┘  └────────────────────────────────┘ │  │
│  │                                                                 │  │
│  │  ┌─────────────────────────────────────────────────────────┐ │  │
│  │  │  FeedbackDialog                                          │ │  │
│  │  │  - Rating (👍/👎)                                        │ │  │
│  │  │  - Comment textarea                                      │ │  │
│  │  │  - Submit to POST /api/query/{id}/feedback              │ │  │
│  │  └─────────────────────────────────────────────────────────┘ │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                               │
                               │ WebSocket / REST API
                               ↓
┌─────────────────────────────────────────────────────────────────────┐
│                      BACKEND API (Port 8000)                         │
│                                                                       │
│  FastAPI Application                                                │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  REST Endpoints                                               │  │
│  │  • POST /api/sessions                                         │  │
│  │  • POST /api/query?session_id={uuid}                         │  │
│  │  • GET /api/queries?session_id={uuid}                        │  │
│  │  • GET /api/query/{query_id}/trace                           │  │
│  │  • POST /api/query/{query_id}/feedback                       │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                       │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  WebSocket Endpoint                                           │  │
│  │  /ws/query/{session_id}                                       │  │
│  │  • Receives user queries                                      │  │
│  │  • Streams agent_update messages                             │  │
│  │  • Sends final_response                                       │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                               │                                      │
│                               ↓                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           LangGraphOrchestrator (10-Node Flow)                │  │
│  │                                                                 │  │
│  │   1. Ingestion Agent         → Normalizes input               │  │
│  │        ↓                                                        │  │
│  │   2. Input Guardrails        → Safety check (blocks if unsafe)│  │
│  │        ↓                                                        │  │
│  │   3. Planner Agent           → Determines strategy             │  │
│  │        ↓                                                        │  │
│  │   4. Intent Agent            → Detects intent                  │  │
│  │        ↓                                                        │  │
│  │   5. Memory Agent            → Retrieves context               │  │
│  │        ↓                                                        │  │
│  │   6. Retrieval Agent         → Fetches documents               │  │
│  │        ↓                                                        │  │
│  │   7. Reasoning Agent         → Processes information           │  │
│  │        ↓                                                        │  │
│  │   8. Synthesis Agent         → Generates response              │  │
│  │        ↓                                                        │  │
│  │   9. Output Guardrails       → Validates response              │  │
│  │        ↓                                                        │  │
│  │   10. Finalize Agent         → Returns result                  │  │
│  │                                                                 │  │
│  │  Each agent sends agent_update via WebSocket callback         │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                               │                                      │
│                               ↓                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              External Services Integration                     │  │
│  │  • LangSmith: Thread grouping & tracing                        │  │
│  │  • OpenAI: LLM (gpt-4o-mini)                                  │  │
│  │  • Ragie: RAG service                                          │  │
│  │  • Mem0: Memory service                                        │  │
│  │  • Redis: Caching                                              │  │
│  │  • Vector Store: Embeddings                                    │  │
│  │  • PostgreSQL: Data persistence                                │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

## Real-time Agent Execution Flow

```
User sends query: "What is Docker?"
    ↓
WebSocket.send({ message: "What is Docker?" })
    ↓
Backend receives query
    ↓
┌─────────────────────────────────────────────────────────┐
│  Agent Execution (Streaming via WebSocket)              │
│                                                          │
│  Step 1: Ingestion                                      │
│  WebSocket → { type: 'agent_update',                   │
│               agent: 'ingestion',                       │
│               status: 'started' }                       │
│  UI: AgentExecutionPanel shows "Running ⏳"            │
│                                                          │
│  Processing...                                           │
│                                                          │
│  WebSocket → { type: 'agent_update',                   │
│               agent: 'ingestion',                       │
│               status: 'completed',                      │
│               output: {...} }                           │
│  UI: Shows "Completed ✓" + data summary                │
│  ─────────────────────────────────────────────────────  │
│  Step 2: Input Guardrails                               │
│  WebSocket → { type: 'agent_update',                   │
│               agent: 'input_guardrails',                │
│               status: 'started' }                       │
│  UI: Shows "Running ⏳"                                 │
│                                                          │
│  Processing...                                           │
│                                                          │
│  WebSocket → { type: 'agent_update',                   │
│               agent: 'input_guardrails',                │
│               status: 'completed',                      │
│               output: { approved: true, violations: 0 }}│
│  UI: Shows "Approved ✓, Violations: 0"                 │
│  ─────────────────────────────────────────────────────  │
│  [Steps 3-10 follow same pattern]                      │
│                                                          │
│  All agents completed                                    │
│  WebSocket → { type: 'final_response',                 │
│               response: "Docker is...",                 │
│               agent_trace: [...],                       │
│               query_id: "..." }                         │
│  UI: Shows response in ChatMessage                      │
│      Shows agent trace badges                           │
│      Opens FeedbackDialog                               │
└─────────────────────────────────────────────────────────┘
```

## Agent Execution Panel - Real-time Update

```
┌────────────────────────────────────────────────────────────┐
│  Agent Execution Progress                                  │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 80% (8/10)        │
│                                                            │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ 🗂️  Ingestion Agent                      ✓ Completed │  │
│  │    Input normalized                                  │  │
│  │    12:45:30 PM                                       │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ 🛡️  Input Guardrails Agent               ✓ Completed │  │
│  │    Approved ✓ | Violations: 0                       │  │
│  │    12:45:31 PM                                       │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ 🎯  Planner Agent                        ✓ Completed │  │
│  │    Strategy: parallel                                │  │
│  │    12:45:32 PM                                       │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ 💬  Intent Agent                         ✓ Completed │  │
│  │    Intent: technical_explanation                     │  │
│  │    12:45:33 PM                                       │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ 🗄️  Memory Agent                         ✓ Completed │  │
│  │    context_retrieved: true                           │  │
│  │    12:45:34 PM                                       │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ 🗄️  Retrieval Agent                      ✓ Completed │  │
│  │    Documents Retrieved: 12                           │  │
│  │    12:45:35 PM                                       │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ 🧠  Reasoning Agent                      ✓ Completed │  │
│  │    reasoning_complete: true                          │  │
│  │    12:45:36 PM                                       │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ 💬  Synthesis Agent                      ⏳ Running  │  │
│  │    Generating response...                            │  │
│  │    12:45:37 PM                                       │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ 🛡️  Output Guardrails Agent              ○ Pending  │  │
│  │                                                       │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ ✅  Finalize Agent                       ○ Pending  │  │
│  │                                                       │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                            │
│  🟢 Live Updates Active                                   │
└────────────────────────────────────────────────────────────┘
```

## Chat Interface Layout

```
┌──────────────────────────────────────────────────────────────────┐
│  Agent System - Real-time AI Collaboration            [Logout]   │
├──────────────────────────────────────────────────────────────────┤
│                                                                   │
│  Welcome back, John!                                             │
│  Session: 696d06a0-9ef1-419b-b744-bce88e6cc896                   │
│                                                                   │
│  ┌─────────────┬─────────────┬─────────────┐                    │
│  │ 📊 Queries  │ 🤖 Agents   │ ⏱️ Avg Time │                    │
│  │     15      │     10      │    3.2s     │                    │
│  └─────────────┴─────────────┴─────────────┘                    │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Suggestion Chips:                                        │   │
│  │  [What is Docker?] [How does OAuth work?]                │   │
│  │  [Explain microservices] [Kubernetes basics]             │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  Chat History:                                             │ │
│  │                                                             │ │
│  │  ┌──────────────────────────────────────┐  [User Message] │ │
│  │  │ 👤 What is Docker?                   │                 │ │
│  │  │ 12:45:29 PM                          │                 │ │
│  │  └──────────────────────────────────────┘                 │ │
│  │                                                             │ │
│  │  [Bot Message] ┌──────────────────────────────────────┐   │ │
│  │                │ 🤖 Docker is a containerization      │   │ │
│  │                │    platform that...                  │   │ │
│  │                │                                        │   │ │
│  │                │ Agents: [Ingestion] [Guardrails]     │   │
│  │                │         [Planner] [Intent]...        │   │
│  │                │ 12:45:38 PM                          │   │ │
│  │                └──────────────────────────────────────┘   │ │
│  │                                                             │ │
│  │  [Scroll to see more...]                                   │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  [Type your message here...]                     [Send 📤] │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  [Agent Execution Panel appears here when processing]      │ │
│  └────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────┘
```

## Feedback Dialog

```
┌──────────────────────────────────────────┐
│  How was this response?                  │
│                                          │
│  ┌────────────┐  ┌────────────┐        │
│  │ 👍         │  │ 👎         │        │
│  │ Helpful    │  │ Not Helpful│        │
│  └────────────┘  └────────────┘        │
│                                          │
│  ┌────────────────────────────────────┐ │
│  │ Additional comments (optional):    │ │
│  │ ┌────────────────────────────────┐ │ │
│  │ │                                │ │ │
│  │ │ [Text area for comments]       │ │ │
│  │ │                                │ │ │
│  │ └────────────────────────────────┘ │ │
│  └────────────────────────────────────┘ │
│                                          │
│  [Skip]               [Submit Feedback] │
└──────────────────────────────────────────┘
```

## Data Flow Diagram

```
┌─────────┐   1. Enter Username
│  User   │───────────────────────────────────────────┐
└─────────┘                                            │
                                                       ↓
                                          ┌──────────────────────┐
                                          │  POST /api/sessions  │
                                          │  { user_id: "John" } │
                                          └──────────┬───────────┘
                                                     │
                                                     ↓
                                          ┌──────────────────────┐
                                          │  Returns session_id  │
                                          │  Store in localStorage│
                                          └──────────┬───────────┘
                                                     │
┌─────────┐   2. Send Query                        │
│  User   │───────────────────────────────────────┐│
└─────────┘                                        ││
                                                   ↓↓
                                    ┌──────────────────────────────┐
                                    │  WebSocket.send({ query })   │
                                    └──────────────┬───────────────┘
                                                   │
                                                   ↓
                                    ┌──────────────────────────────┐
                                    │  Backend: LangGraph Flow     │
                                    │  (10 agents execute)         │
                                    └──────────────┬───────────────┘
                                                   │
                                    ┌──────────────┴────────────────┐
                                    │                               │
                            agent_update (x10)              final_response
                                    │                               │
                                    ↓                               ↓
                        ┌───────────────────────┐    ┌─────────────────────┐
                        │ AgentExecutionPanel   │    │  ChatMessage        │
                        │ Updates in real-time  │    │  Shows response     │
                        └───────────────────────┘    └──────────┬──────────┘
                                                                 │
                                                                 ↓
                                                    ┌─────────────────────┐
                                                    │  FeedbackDialog     │
                                                    │  Opens automatically│
                                                    └──────────┬──────────┘
                                                               │
┌─────────┐   3. Submit Feedback                             │
│  User   │──────────────────────────────────────────────────┘
└─────────┘
    │
    ↓
┌────────────────────────────────────────────┐
│  POST /api/query/{id}/feedback            │
│  { rating: 'positive', comment: '...' }   │
└────────────────────────────────────────────┘
```

## Technology Stack Integration

```
┌──────────────────────────────────────────────────────────┐
│                    FRONTEND LAYER                         │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐        │
│  │   React    │  │ TailwindCSS│  │  Axios     │        │
│  │   18.2.0   │  │   3.3.0    │  │  1.6.0     │        │
│  └────────────┘  └────────────┘  └────────────┘        │
│                                                           │
│  ┌────────────┐  ┌────────────┐                         │
│  │lucide-react│  │ WebSocket  │                         │
│  │  0.263.1   │  │   Native   │                         │
│  └────────────┘  └────────────┘                         │
└──────────────────────────────────────────────────────────┘
                        │
                        │ HTTP / WebSocket
                        ↓
┌──────────────────────────────────────────────────────────┐
│                    BACKEND LAYER                          │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐        │
│  │  FastAPI   │  │ LangGraph  │  │ LangSmith  │        │
│  │            │  │  0.6.11    │  │  0.4.37    │        │
│  └────────────┘  └────────────┘  └────────────┘        │
│                                                           │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐        │
│  │  OpenAI    │  │   Ragie    │  │   Mem0     │        │
│  │gpt-4o-mini │  │            │  │            │        │
│  └────────────┘  └────────────┘  └────────────┘        │
└──────────────────────────────────────────────────────────┘
                        │
                        ↓
┌──────────────────────────────────────────────────────────┐
│                   DATA LAYER                              │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐        │
│  │ PostgreSQL │  │   Redis    │  │Vector Store│        │
│  │            │  │            │  │            │        │
│  └────────────┘  └────────────┘  └────────────┘        │
└──────────────────────────────────────────────────────────┘
```

## Observability Features

### 1. **Which Agents Ran**

- Agent execution panel shows all 10 agents
- Status indicators: Completed ✓, Running ⏳, Pending ○
- Agent trace badges in message

### 2. **What Data Was Used**

- Planner: Execution strategy (serial/parallel/adaptive)
- Intent: Detected intent type
- Retrieval: Number of documents retrieved
- Memory: Context retrieval status
- Guardrails: Violations count

### 3. **Why Decisions Were Made**

- Strategy selection visible (serial for simple, parallel for complex)
- Intent classification shown
- Guardrails approval/rejection with reasons
- Execution time per agent

### 4. **Tool Usage**

- Retrieval operations: Document count
- Memory operations: Context retrieved flag
- Policy checks: Guardrails violations
- LLM calls: Visible in reasoning/synthesis agents

---

**Complete observability and explainability for multi-agent AI systems** 🚀
