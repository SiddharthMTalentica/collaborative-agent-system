# 📊 Agent Execution Visualization & LangSmith Tracing Guide

## Overview
This guide shows you how to:
1. **Visualize Agent Execution Graphs** - See the flow of agents for each query
2. **Enable LangSmith Tracing** - Monitor and debug agent execution in LangSmith
3. **View Detailed Traces** - Inspect agent outputs and performance

---

## 🎨 Part 1: Agent Execution Graph Visualization

### New API Endpoints

#### 1. Get Query Execution Graph
```http
GET /api/query/{query_id}/graph
```

**Response Format:**
```json
{
  "query_id": "uuid",
  "query_text": "What is the system architecture?",
  "execution_time_ms": 10679.06,
  "graph": {
    "nodes": [
      {
        "id": "agent_0",
        "label": "IngestionAgent",
        "type": "agent",
        "data": {
          "execution_time": "0.81ms",
          "status": "completed",
          "output_summary": "..."
        }
      }
    ],
    "edges": [
      {
        "source": "agent_0",
        "target": "agent_1",
        "label": "next"
      }
    ]
  },
  "metadata": {
    "total_agents": 8,
    "intent": "information",
    "urgency": "low"
  }
}
```

#### 2. Get Detailed Query Trace
```http
GET /api/query/{query_id}/trace
```

**Response Format:**
```json
{
  "query_id": "uuid",
  "query_text": "...",
  "response_text": "...",
  "intent": "information",
  "urgency": "low",
  "execution_time_ms": 10679.06,
  "agent_trace": [
    {
      "agent": "IngestionAgent",
      "execution_time": "0.81ms",
      "output": {...}
    }
  ],
  "created_at": "2026-01-30T19:25:52.089035+00:00",
  "completed_at": "2026-01-30T19:26:02.768141+00:00"
}
```

### How to Use

#### Step 1: Execute a Query
```bash
# Create session
SESSION_ID=$(curl -s -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test-user"}' | jq -r '.session_id')

# Execute query
QUERY_RESULT=$(curl -s -X POST "http://localhost:8000/api/query?session_id=$SESSION_ID" \
  -H "Content-Type: application/json" \
  -d '{"content": "What is the system architecture?", "type": "query"}')

# Extract query ID
QUERY_ID=$(echo $QUERY_RESULT | jq -r '.query_id')
echo "Query ID: $QUERY_ID"
```

#### Step 2: Get Execution Graph
```bash
# Get graph visualization data
curl -s http://localhost:8000/api/query/$QUERY_ID/graph | jq

# Get detailed trace
curl -s http://localhost:8000/api/query/$QUERY_ID/trace | jq
```

#### Step 3: View in Browser
Open `agent_graph_viewer.html` in your browser and enter the query ID to see an interactive visualization.

---

## 🔍 Part 2: LangSmith Tracing Setup

### Prerequisites
1. Create a free LangSmith account at https://smith.langchain.com
2. Get your API key from Settings → API Keys
3. Install langsmith package (already in requirements.txt)

### Step 1: Update .env Configuration

```bash
# Edit .env file
nano .env
```

Update these lines:
```env
# LangSmith Settings
ENABLE_LANGSMITH=true
LANGSMITH_API_KEY=lsv2_pt_xxxxxxxxxxxxx  # Your actual API key
LANGSMITH_PROJECT=collaborative-agent-system
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
```

### Step 2: Install LangSmith (if not already installed)
```bash
source .venv/bin/activate
pip install langsmith langchain
```

### Step 3: Restart the Server
```bash
# Kill existing server
lsof -ti:8000 | xargs kill -9

# Start with new configuration
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

### Step 4: Verify LangSmith is Enabled
Check the server logs for:
```
LangSmith tracing enabled for project: collaborative-agent-system
```

### Step 5: Execute Queries and View Traces

1. Execute a query through the API
2. Go to https://smith.langchain.com
3. Navigate to your project: "collaborative-agent-system"
4. View traces in the "Runs" tab

---

## 📈 Part 3: What You'll See in LangSmith

### Trace Structure
```
Query Processing
├── IngestionAgent
├── PlannerAgent
├── IntentAgent
│   └── OpenAI API Call (Intent Classification)
├── MemoryAgent
│   ├── Working Memory Retrieval
│   └── Episodic Memory Search
├── RetrievalAgent
│   ├── Vector Search
│   └── Document Retrieval
├── ReasoningAgent
│   └── OpenAI API Call (Analysis)
├── SynthesisAgent
│   └── OpenAI API Call (Response Generation)
└── GuardrailsAgent
    ├── Content Safety Check
    ├── Jailbreak Detection
    └── Confidence Evaluation
```

### Available Metrics in LangSmith
- **Latency**: Time taken by each agent
- **Token Usage**: For OpenAI API calls
- **Error Rates**: Failed executions
- **Input/Output**: Complete data flow
- **Feedback**: Add feedback scores
- **Comparisons**: Compare different runs

---

## 🎯 Part 4: Quick Test

### Test Script
```bash
#!/bin/bash

# Test agent visualization and tracing
echo "Testing Agent Visualization & Tracing"

# 1. Create session
echo "Creating session..."
SESSION=$(curl -s -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test-user"}')
SESSION_ID=$(echo $SESSION | jq -r '.session_id')
echo "Session ID: $SESSION_ID"

# 2. Execute query
echo "Executing query..."
RESULT=$(curl -s -X POST "http://localhost:8000/api/query?session_id=$SESSION_ID" \
  -H "Content-Type: application/json" \
  -d '{"content": "How do I troubleshoot network issues?", "type": "query"}')
QUERY_ID=$(echo $RESULT | jq -r '.query_id')
echo "Query ID: $QUERY_ID"

# 3. Get execution graph
echo "Fetching execution graph..."
curl -s http://localhost:8000/api/query/$QUERY_ID/graph | jq

# 4. Get detailed trace
echo "Fetching detailed trace..."
curl -s http://localhost:8000/api/query/$QUERY_ID/trace | jq '.agent_trace[] | {agent, execution_time, status}'

echo "✅ Test complete!"
echo "View in LangSmith: https://smith.langchain.com"
echo "View Graph: Open agent_graph_viewer.html with Query ID: $QUERY_ID"
```

Save as `test_visualization.sh` and run:
```bash
chmod +x test_visualization.sh
./test_visualization.sh
```

---

## 🌐 Part 5: Interactive Web Visualization

See `agent_graph_viewer.html` for an interactive D3.js visualization that shows:
- Agent execution flow as a directed graph
- Execution times for each agent
- Click on nodes to see detailed information
- Color-coded by agent type
- Zoom and pan capabilities

### Usage:
1. Open `agent_graph_viewer.html` in browser
2. Enter Query ID from your API response
3. Click "Load Graph"
4. Interact with the visualization

---

## 📊 Part 6: Monitoring Best Practices

### For Development
1. **Use LangSmith's Playground** to test individual agents
2. **Set up Alerts** for high latency or errors
3. **Create Datasets** for regression testing
4. **Tag Runs** with metadata (env, version, etc.)

### For Production
1. **Enable Sampling** to reduce costs (e.g., trace 10% of requests)
2. **Set up Dashboards** for key metrics
3. **Configure Webhooks** for critical errors
4. **Use Filters** to focus on problematic traces

### Cost Optimization
```env
# Sample 10% of traces in production
LANGSMITH_TRACING_SAMPLING_RATE=0.1
```

---

## 🔧 Troubleshooting

### LangSmith Not Showing Traces
1. Verify API key is correct
2. Check `ENABLE_LANGSMITH=true` in .env
3. Ensure langsmith package is installed
4. Check server logs for initialization errors

### Graph API Returns Empty
1. Ensure query has completed execution
2. Check that agent_trace is being populated
3. Verify query_id is valid UUID

### Performance Issues
1. LangSmith tracing adds ~50-100ms overhead
2. Disable in production if not needed
3. Use sampling for high-volume systems

---

## 📚 Additional Resources

- **LangSmith Docs**: https://docs.smith.langchain.com
- **API Documentation**: http://localhost:8000/docs
- **Visualization Examples**: See `agent_graph_viewer.html`
- **Test Results**: See `AGENT_TEST_RESULTS.md`

---

## ✅ Summary

You now have:
1. ✅ API endpoints to fetch execution graphs
2. ✅ API endpoints for detailed traces
3. ✅ LangSmith integration for advanced tracing
4. ✅ Interactive web visualization
5. ✅ Test scripts for verification

**Next Steps:**
1. Enable LangSmith in .env
2. Restart server
3. Execute test queries
4. View traces in LangSmith dashboard
5. Use graph API for custom visualizations
