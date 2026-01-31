# 🚀 QUICK REFERENCE CARD

## 📍 Access Points

| Service         | URL                                       | Status       |
| --------------- | ----------------------------------------- | ------------ |
| **Frontend UI** | http://localhost:3000                     | ✅ RUNNING   |
| **Backend API** | http://localhost:8000                     | ✅ RUNNING   |
| **API Docs**    | http://localhost:8000/docs                | ✅ Available |
| **WebSocket**   | ws://localhost:8000/ws/query/{session_id} | ✅ Active    |

## 🎯 Quick Start (30 seconds)

1. **Open** → http://localhost:3000
2. **Enter Username** → "TestUser123"
3. **Click** → "Start Chatting"
4. **Type Query** → "What is Docker?"
5. **Watch** → 10 agents execute in real-time! 👀

## 🤖 Agent Flow (10 Steps)

```
1. 🗂️  Ingestion        → Normalizes input
2. 🛡️  Input Guardrails → Safety check
3. 🎯  Planner          → Determines strategy
4. 💬  Intent           → Detects intent
5. 🗄️  Memory           → Retrieves context
6. 🗄️  Retrieval        → Fetches documents
7. 🧠  Reasoning        → Processes info
8. 💬  Synthesis        → Generates response
9. 🛡️  Output Guardrails → Validates output
10. ✅ Finalize         → Returns result
```

## 📊 What You Can See (Observability)

### ✅ **Which Agents Ran**

- Agent execution panel shows all 10 agents
- Status: Pending (○) → Running (⏳) → Completed (✓)

### ✅ **What Data Was Used**

- Planner: Strategy (serial/parallel/adaptive)
- Intent: Detected intent type
- Retrieval: Document count
- Guardrails: Violations count

### ✅ **Why Decisions Made**

- Simple query → serial strategy
- Complex query → parallel/adaptive
- Unsafe input → guardrails block

### ✅ **Tool Usage**

- Retrieval: Documents fetched
- Memory: Context retrieved
- Policy: Guardrails checks

## 🎨 UI Components

| Component               | Purpose                    |
| ----------------------- | -------------------------- |
| **LoginScreen**         | User authentication        |
| **ChatInterface**       | Main chat UI               |
| **ChatMessage**         | Message bubbles            |
| **AgentExecutionPanel** | Real-time agent visibility |
| **FeedbackDialog**      | Post-response feedback     |

## 📡 API Endpoints

```bash
# Create Session
POST /api/sessions
Body: { "user_id": "username" }

# Send Query (WebSocket)
WebSocket: ws://localhost:8000/ws/query/{session_id}
Send: { "message": "query text" }

# Send Query (REST)
POST /api/query?session_id={uuid}
Body: { "query": "query text" }

# Get Chat History
GET /api/queries?session_id={uuid}&limit=20

# Submit Feedback
POST /api/query/{query_id}/feedback
Body: {
  "rating": "positive",
  "comment": "Great response!",
  "timestamp": "2026-01-31T12:45:30Z"
}
```

## 🔍 Example Queries

### Simple

```
What is Docker?
```

### Technical

```
How does OAuth2 authentication work?
```

### Complex

```
Explain microservices architecture with Docker,
Kubernetes, and Istio service mesh
```

## 📈 Real-time Features

| Feature                 | Status       |
| ----------------------- | ------------ |
| WebSocket streaming     | ✅ Live      |
| Agent execution updates | ✅ Real-time |
| Progress bar            | ✅ 0% → 100% |
| Data summaries          | ✅ Per agent |
| Status badges           | ✅ Dynamic   |
| Timestamps              | ✅ Visible   |

## 🛡️ Guardrails

### Input Guardrails (Step 2)

- Checks user input before processing
- Blocks: Harmful content, jailbreak attempts
- Logs: Violations to database

### Output Guardrails (Step 9)

- Checks AI response before sending
- Blocks: Sensitive data, policy violations
- Logs: Violations to database

## 📝 Feedback Flow

```
Response received
    ↓
Feedback dialog opens
    ↓
User clicks 👍 or 👎
    ↓
(Optional) Adds comment
    ↓
Clicks "Submit Feedback"
    ↓
POST /api/query/{id}/feedback
    ↓
Stored in database ✅
```

## 🎯 Key Metrics

| Metric            | Example Value |
| ----------------- | ------------- |
| Total Queries     | 15            |
| Active Agents     | 10            |
| Avg Response Time | 3.2s          |
| Success Rate      | 100%          |

## 🔄 Session Flow

```
Login (username)
    ↓
Session created (UUID)
    ↓
Stored in localStorage
    ↓
Send queries
    ↓
Chat history preserved
    ↓
Logout
    ↓
Re-login (same username)
    ↓
History loaded ✅
```

## 🎨 Agent Colors

| Agent             | Color   | Icon |
| ----------------- | ------- | ---- |
| Ingestion         | Blue    | 🗂️   |
| Input Guardrails  | Purple  | 🛡️   |
| Planner           | Indigo  | 🎯   |
| Intent            | Cyan    | 💬   |
| Memory            | Emerald | 🗄️   |
| Retrieval         | Teal    | 🗄️   |
| Reasoning         | Orange  | 🧠   |
| Synthesis         | Pink    | 💬   |
| Output Guardrails | Purple  | 🛡️   |
| Finalize          | Green   | ✅   |

## 🚨 Troubleshooting

### Frontend not loading?

```bash
cd frontend
npm install
npm start
```

### Backend not responding?

```bash
cd ..
source .venv/bin/activate
python -m uvicorn api.main:app --reload
```

### WebSocket not connecting?

- Check firewall settings
- Verify backend is running on port 8000
- System falls back to REST API automatically

## 📚 Documentation Files

| File                       | Purpose                |
| -------------------------- | ---------------------- |
| frontend/README.md         | Frontend documentation |
| frontend/ARCHITECTURE.md   | System architecture    |
| frontend/TESTING_GUIDE.md  | Testing procedures     |
| IMPLEMENTATION_COMPLETE.md | Complete summary       |
| QUICK_REFERENCE.md         | This file!             |

## 🎉 Success Checklist

- [x] Backend running (port 8000)
- [x] Frontend running (port 3000)
- [x] Database configured
- [x] LangSmith integrated
- [x] WebSocket active
- [x] Dual guardrails working
- [x] Real-time agent visibility
- [x] Feedback collection
- [x] Session continuity
- [x] Chat history persistence

## 💡 Pro Tips

1. **Use unique usernames** for separate chat histories
2. **Watch agent execution** for full transparency
3. **Submit feedback** to improve system
4. **Try different query types** (simple vs complex)
5. **Check agent data summaries** for insights
6. **Monitor progress bar** during execution
7. **Review agent traces** in messages
8. **Test guardrails** with various inputs

## 🎊 You're Ready!

**Open http://localhost:3000 and start chatting!**

```
                    🚀 SYSTEM READY 🚀

    ┌─────────────────────────────────────────┐
    │  ✅ Frontend: RUNNING                   │
    │  ✅ Backend: RUNNING                    │
    │  ✅ Observability: FULL                 │
    │  ✅ Explainability: COMPLETE            │
    │  ✅ Feedback: ENABLED                   │
    └─────────────────────────────────────────┘

         Go ahead and test the system! 🎉
```

---

**Need help?** Check [TESTING_GUIDE.md](frontend/TESTING_GUIDE.md) for detailed test scenarios!

---

**Built with ❤️ for transparent AI systems**
