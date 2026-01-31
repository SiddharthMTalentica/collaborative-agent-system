# Agent System Frontend

A comprehensive React-based UI for the Multi-Agent Collaboration System with full observability and explainability.

## Features

### 1. **User Authentication & Session Management**

- Unique username-based login
- Persistent sessions with localStorage
- Automatic session continuity across page refreshes
- Chat history preservation per user

### 2. **Interactive Chatbot Interface**

- Real-time messaging with followup support
- WebSocket streaming for live updates
- REST API fallback if WebSocket unavailable
- Message history with timestamps
- Suggestion chips for quick queries
- Auto-scroll to latest messages

### 3. **Real-time Agent Execution Visibility**

- Live agent execution panel showing all 10 agents:
  1. Ingestion Agent
  2. Input Guardrails Agent
  3. Planner Agent
  4. Intent Agent
  5. Memory Agent
  6. Retrieval Agent
  7. Reasoning Agent
  8. Synthesis Agent
  9. Output Guardrails Agent
  10. Finalize Agent
- Status indicators (Completed ✓, Running ⏳, Pending ○)
- Progress bar showing completion percentage
- Agent-specific data summaries:
  - Planner: Shows execution strategy (serial/parallel/adaptive)
  - Intent: Shows detected intent type
  - Retrieval: Shows number of documents retrieved
  - Guardrails: Shows approval status and violations
  - Others: Shows first 2 keys of output data

### 4. **Tool & Function Observability**

- Retrieval operations: Document count displayed
- Memory operations: Visible in Memory agent card
- Policy checks: Guardrails violations shown
- Data flow: Agent trace summary in each message
- Execution time: Timestamps for each agent

### 5. **Explainability**

- **Which agents ran**: Agent execution panel shows all executed agents
- **What data was used**: Data summaries per agent with key information
- **Why decisions were made**: Strategy display (serial/parallel/adaptive)
- **Agent trace**: Message-level agent badge summary
- **Status tracking**: Real-time status updates during execution

### 6. **Feedback Collection**

- Post-response feedback dialog
- Rating: Positive (👍) or Negative (👎)
- Optional comment textarea
- Feedback stored in backend with timestamp
- Skip option available

### 7. **Statistics Dashboard**

- Total queries count
- Active agents count
- Average response time
- Session information

## Tech Stack

- **React 18.2.0**: Modern UI framework
- **TailwindCSS 3.3.0**: Utility-first CSS
- **Axios 1.6.0**: HTTP client
- **lucide-react 0.263.1**: Icon library
- **WebSocket**: Real-time bidirectional communication

## Installation

```bash
cd frontend
npm install
```

## Running

### Start Backend (Terminal 1)

```bash
cd ..
source .venv/bin/activate  # or .venv/Scripts/activate on Windows
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

### Start Frontend (Terminal 2)

```bash
cd frontend
npm start
```

Frontend will be available at: **http://localhost:3000**

## Architecture

### WebSocket Flow

```
User -> ChatInterface -> WebSocket (ws://localhost:8000/ws/query/{session_id})
                          ↓
                    Backend Orchestrator
                          ↓
                    Agent Execution (streaming)
                          ↓
                    WebSocket Messages:
                    - agent_update (live status)
                    - final_response (complete result)
                          ↓
                    AgentExecutionPanel (real-time UI update)
```

### Component Structure

```
App.js (Root)
├── LoginScreen.js (Username entry)
└── ChatInterface.js (Main chat)
    ├── ChatMessage.js (Message bubbles)
    ├── AgentExecutionPanel.js (Live agent visibility)
    │   └── AgentExecutionCard (Individual agent)
    └── FeedbackDialog.js (Post-response feedback)
```

### API Integration

**Backend Endpoints:**

- `POST /api/sessions` - Create session with username
- `WebSocket /ws/query/{session_id}` - Real-time query streaming
- `POST /api/query?session_id={uuid}` - Send query (REST fallback)
- `GET /api/queries?session_id={uuid}` - Load chat history
- `GET /api/query/{query_id}/trace` - Get execution trace
- `POST /api/query/{query_id}/feedback` - Submit feedback

### Agent Execution Flow

```
1. Ingestion Agent         → Normalizes input
2. Input Guardrails Agent   → Validates safety (blocks if unsafe)
3. Planner Agent            → Determines execution strategy
4. Intent Agent             → Detects user intent
5. Memory Agent             → Retrieves relevant context
6. Retrieval Agent          → Fetches documents
7. Reasoning Agent          → Processes information
8. Synthesis Agent          → Generates response
9. Output Guardrails Agent  → Validates response safety
10. Finalize Agent          → Returns final result
```

### Data Flow

```
User Input (Query)
    ↓
LoginScreen (Create Session)
    ↓
ChatInterface (WebSocket Connection)
    ↓
Send Message via WebSocket
    ↓
Backend Orchestrator (10-node LangGraph)
    ↓
Stream agent_update messages
    ↓
AgentExecutionPanel updates in real-time
    ↓
final_response received
    ↓
ChatMessage displayed with agent trace
    ↓
FeedbackDialog shown
    ↓
User submits feedback (POST /api/query/{id}/feedback)
```

## Configuration

### Environment Variables

Create `.env` file in frontend directory:

```env
REACT_APP_API_URL=http://localhost:8000
REACT_APP_WS_URL=ws://localhost:8000
```

### TailwindCSS Custom Colors

```javascript
primary: {
  50 - 900;
} // Blue shades
secondary: {
  50 - 900;
} // Slate shades
success: {
  50 - 900;
} // Green shades
warning: {
  50 - 900;
} // Amber shades
error: {
  50 - 900;
} // Red shades
```

### Agent Color Mapping

```javascript
ingestion: "blue";
input_guardrails: "purple";
planner: "indigo";
intent: "cyan";
memory: "emerald";
retrieval: "teal";
reasoning: "orange";
synthesis: "pink";
output_guardrails: "purple";
finalize: "green";
```

## Features Demonstration

### Example Queries

1. **Simple Query**: "What is Docker?"
2. **Technical Query**: "How does OAuth2 authentication work?"
3. **Complex Query**: "Explain microservices architecture with service mesh"

### Observability Examples

**Planner Agent Output:**

```
Strategy: parallel
Estimated Time: 5.2s
```

**Intent Agent Output:**

```
Intent: technical_explanation
Confidence: 0.95
```

**Retrieval Agent Output:**

```
Documents Retrieved: 12
Sources: Documentation, Tickets
```

**Guardrails Agent Output:**

```
Status: Approved ✓
Violations: 0
```

## Troubleshooting

### Frontend Not Starting

```bash
# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### WebSocket Connection Failed

- Ensure backend is running on port 8000
- Check firewall settings
- Fallback to REST API automatically

### Agent Updates Not Showing

- Check browser console for WebSocket errors
- Verify session_id is valid
- Ensure backend orchestrator is configured correctly

## Development

### Add New Agent

1. Update `AGENT_ICONS` mapping in [AgentExecutionPanel.js](src/components/AgentExecutionPanel.js#L10-L21)
2. Update `AGENT_COLORS` mapping in [AgentExecutionPanel.js](src/components/AgentExecutionPanel.js#L23-L34)
3. Add custom data summary logic in `renderDataSummary()` function

### Customize Styling

- Edit [tailwind.config.js](tailwind.config.js) for theme colors
- Modify [index.css](src/index.css) for global styles
- Update component classes using TailwindCSS utilities

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Performance

- WebSocket for low-latency real-time updates
- Lazy loading of chat history
- Optimized re-renders with React hooks
- Auto-scroll throttling

## Security

- Input sanitization on backend
- Dual guardrails (input + output)
- Session validation
- CORS configuration
- XSS protection via React's built-in escaping

## License

MIT

## Support

For issues or questions, contact the development team or create an issue in the repository.

---

**Built with ❤️ for comprehensive AI agent observability and explainability**
