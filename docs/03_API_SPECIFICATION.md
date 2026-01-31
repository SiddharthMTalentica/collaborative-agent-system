# API Specification Document
## Collaborative Agent System

**Document Version:** 1.0  
**Date:** January 30, 2026  
**Project:** Intelligent Support & Incident Co-Pilot  

---

## 1. Overview

This document specifies all API endpoints, data models, and integration interfaces for the collaborative agent system.

---

## 2. REST API Endpoints

### 2.1 Base URL
```
Production: https://api.agent-system.com/v1
Staging: https://staging-api.agent-system.com/v1
Development: http://localhost:8000/v1
```

### 2.2 Authentication
All API requests require Bearer token authentication.

```http
Authorization: Bearer <JWT_TOKEN>
```

---

## 3. Core API Endpoints

### 3.1 Query Processing

#### POST /query
Process a new query or ticket through the agent system.

**Request:**
```json
{
  "input": {
    "type": "ticket" | "chat" | "alert",
    "content": "string",
    "metadata": {
      "user_id": "string",
      "session_id": "string",
      "channel": "string",
      "priority": "low" | "medium" | "high" | "critical"
    }
  },
  "options": {
    "stream": true,
    "include_trace": true
  }
}
```

**Response (200 OK):**
```json
{
  "query_id": "uuid",
  "status": "completed" | "escalated" | "failed",
  "response": {
    "text": "string",
    "confidence": 0.95,
    "citations": [
      {
        "source": "document_name.pdf",
        "page": 3,
        "chunk_id": "uuid"
      }
    ]
  },
  "metadata": {
    "execution_time_ms": 1234,
    "agents_involved": ["ingestion", "intent", "retrieval", "reasoning", "synthesis", "guardrails"],
    "escalation_reason": "string | null"
  }
}
```

**Streaming Response (SSE):**
```
event: agent_start
data: {"agent": "ingestion", "timestamp": "ISO8601"}

event: agent_progress
data: {"agent": "retrieval", "status": "searching", "progress": 0.5}

event: agent_complete
data: {"agent": "retrieval", "output": {...}}

event: final_response
data: {"text": "...", "confidence": 0.95}
```

**Error Response (400/500):**
```json
{
  "error": {
    "code": "INVALID_INPUT" | "INTERNAL_ERROR",
    "message": "string",
    "details": {}
  }
}
```

---

### 3.2 Document Management

#### POST /documents/upload
Upload documents for indexing into the knowledge base.

**Request (multipart/form-data):**
```
file: [binary]
metadata: {
  "title": "string",
  "category": "string",
  "tags": ["string"]
}
```

**Response (202 Accepted):**
```json
{
  "document_id": "uuid",
  "status": "processing",
  "message": "Document queued for indexing"
}
```

#### GET /documents/{document_id}
Get document metadata and indexing status.

**Response (200 OK):**
```json
{
  "document_id": "uuid",
  "title": "string",
  "status": "indexed" | "processing" | "failed",
  "chunks_count": 42,
  "uploaded_at": "ISO8601",
  "metadata": {}
}
```

#### DELETE /documents/{document_id}
Remove document from knowledge base.

**Response (204 No Content)**

#### GET /documents
List all documents with pagination.

**Query Parameters:**
- `page`: int (default: 1)
- `page_size`: int (default: 20)
- `category`: string (optional)
- `status`: string (optional)

**Response (200 OK):**
```json
{
  "documents": [
    {
      "document_id": "uuid",
      "title": "string",
      "status": "indexed",
      "uploaded_at": "ISO8601"
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_pages": 5,
    "total_documents": 100
  }
}
```

---

### 3.3 Memory Management

#### GET /memory/working
Get current working memory for a session.

**Query Parameters:**
- `session_id`: string (required)

**Response (200 OK):**
```json
{
  "session_id": "string",
  "context": {
    "current_task": "string",
    "conversation_history": [],
    "active_state": {}
  },
  "ttl_seconds": 3600
}
```

#### GET /memory/episodic
Search episodic memory (past incidents).

**Query Parameters:**
- `query`: string (required)
- `limit`: int (default: 10)
- `min_similarity`: float (default: 0.7)

**Response (200 OK):**
```json
{
  "results": [
    {
      "memory_id": "uuid",
      "timestamp": "ISO8601",
      "incident_summary": "string",
      "resolution": "string",
      "outcome": "resolved" | "escalated",
      "similarity_score": 0.92
    }
  ]
}
```

#### POST /memory/episodic
Create new episodic memory entry.

**Request:**
```json
{
  "incident_summary": "string",
  "resolution": "string",
  "outcome": "resolved" | "escalated",
  "metadata": {}
}
```

**Response (201 Created):**
```json
{
  "memory_id": "uuid",
  "status": "created"
}
```

#### GET /memory/semantic
Search semantic memory (FAQs, runbooks).

**Query Parameters:**
- `query`: string (required)
- `fact_type`: string (optional)
- `limit`: int (default: 10)

**Response (200 OK):**
```json
{
  "results": [
    {
      "memory_id": "uuid",
      "fact_type": "faq" | "runbook" | "best_practice",
      "content": "string",
      "confidence": 0.95,
      "similarity_score": 0.88
    }
  ]
}
```

#### POST /memory/semantic
Create new semantic memory entry.

**Request:**
```json
{
  "fact_type": "faq" | "runbook" | "best_practice",
  "content": "string",
  "confidence": 0.95,
  "metadata": {}
}
```

**Response (201 Created):**
```json
{
  "memory_id": "uuid",
  "status": "created"
}
```

#### DELETE /memory/{memory_type}/{memory_id}
Delete a memory entry.

**Path Parameters:**
- `memory_type`: "episodic" | "semantic"
- `memory_id`: uuid

**Response (204 No Content)**

#### PUT /memory/{memory_type}/{memory_id}
Update a memory entry.

**Request:**
```json
{
  "content": "string",
  "metadata": {}
}
```

**Response (200 OK):**
```json
{
  "memory_id": "uuid",
  "status": "updated"
}
```

---

### 3.4 Observability

#### GET /traces/{query_id}
Get detailed execution trace for a query.

**Response (200 OK):**
```json
{
  "query_id": "uuid",
  "trace_id": "uuid",
  "start_time": "ISO8601",
  "end_time": "ISO8601",
  "total_duration_ms": 1234,
  "agents": [
    {
      "agent": "ingestion",
      "start_time": "ISO8601",
      "end_time": "ISO8601",
      "duration_ms": 50,
      "input": {},
      "output": {},
      "status": "success"
    }
  ],
  "execution_plan": {
    "strategy": "serial" | "parallel" | "hybrid",
    "parallel_groups": []
  }
}
```

#### GET /traces
List recent traces with filtering.

**Query Parameters:**
- `start_date`: ISO8601 (optional)
- `end_date`: ISO8601 (optional)
- `agent`: string (optional)
- `status`: "success" | "failed" | "escalated" (optional)
- `page`: int (default: 1)
- `page_size`: int (default: 20)

**Response (200 OK):**
```json
{
  "traces": [
    {
      "trace_id": "uuid",
      "query_id": "uuid",
      "timestamp": "ISO8601",
      "duration_ms": 1234,
      "status": "success"
    }
  ],
  "pagination": {...}
}
```

#### GET /metrics
Get system performance metrics.

**Query Parameters:**
- `start_time`: ISO8601 (required)
- `end_time`: ISO8601 (required)
- `granularity`: "minute" | "hour" | "day" (default: "hour")

**Response (200 OK):**
```json
{
  "time_range": {
    "start": "ISO8601",
    "end": "ISO8601"
  },
  "metrics": {
    "total_requests": 1000,
    "successful_requests": 950,
    "failed_requests": 30,
    "escalated_requests": 20,
    "avg_response_time_ms": 1200,
    "p50_response_time_ms": 1000,
    "p95_response_time_ms": 2000,
    "p99_response_time_ms": 3000,
    "agent_metrics": {
      "retrieval": {
        "avg_duration_ms": 500,
        "success_rate": 0.98
      }
    }
  }
}
```

---

### 3.5 Guardrails

#### POST /guardrails/check
Check content against guardrails (can be used independently).

**Request:**
```json
{
  "content": "string",
  "check_types": ["violence", "self_harm", "sexual", "hate", "jailbreak"]
}
```

**Response (200 OK):**
```json
{
  "safe": true | false,
  "violations": [
    {
      "type": "violence" | "self_harm" | "sexual" | "hate" | "jailbreak",
      "confidence": 0.95,
      "details": "string"
    }
  ]
}
```

#### GET /guardrails/stats
Get guardrail statistics.

**Query Parameters:**
- `start_date`: ISO8601
- `end_date`: ISO8601

**Response (200 OK):**
```json
{
  "total_checks": 10000,
  "blocked_content": 150,
  "block_rate": 0.015,
  "violations_by_type": {
    "violence": 50,
    "self_harm": 20,
    "sexual": 30,
    "hate": 40,
    "jailbreak": 10
  }
}
```

---

### 3.6 System Management

#### GET /health
Health check endpoint.

**Response (200 OK):**
```json
{
  "status": "healthy" | "degraded" | "unhealthy",
  "components": {
    "api": "healthy",
    "vector_db": "healthy",
    "memory_store": "healthy",
    "llm_service": "healthy"
  },
  "timestamp": "ISO8601"
}
```

#### GET /status
Detailed system status.

**Response (200 OK):**
```json
{
  "version": "1.0.0",
  "uptime_seconds": 86400,
  "active_sessions": 42,
  "queue_depth": 5,
  "agent_status": {
    "ingestion": "active",
    "planner": "active",
    "intent": "active",
    "retrieval": "active",
    "memory": "active",
    "reasoning": "active",
    "synthesis": "active",
    "guardrails": "active"
  }
}
```

---

## 4. WebSocket API

### 4.1 Real-Time Query Streaming

#### WS /ws/query
WebSocket endpoint for real-time query processing with live agent updates.

**Connection URL:**
```
ws://localhost:8000/v1/ws/query?token=<JWT_TOKEN>
```

**Client → Server (Query Request):**
```json
{
  "action": "query",
  "data": {
    "type": "chat",
    "content": "Why is my dashboard not loading?",
    "session_id": "uuid"
  }
}
```

**Server → Client (Agent Events):**
```json
{
  "event": "agent_start",
  "data": {
    "agent": "ingestion",
    "timestamp": "ISO8601"
  }
}

{
  "event": "agent_complete",
  "data": {
    "agent": "ingestion",
    "output": {...}
  }
}

{
  "event": "agent_interaction",
  "data": {
    "from_agent": "planner",
    "to_agent": "retrieval",
    "message": "Search for dashboard loading issues"
  }
}

{
  "event": "final_response",
  "data": {
    "text": "...",
    "confidence": 0.95
  }
}
```

---

## 5. Data Models

### 5.1 Core Models

#### NormalizedInput
```typescript
interface NormalizedInput {
  input_id: string;
  type: "ticket" | "chat" | "alert";
  content: string;
  metadata: {
    user_id?: string;
    session_id?: string;
    channel?: string;
    priority?: "low" | "medium" | "high" | "critical";
    timestamp: string;
  };
}
```

#### Classification
```typescript
interface Classification {
  intent: string;
  urgency: "low" | "medium" | "high" | "critical";
  sla_risk: boolean;
  entities: {
    service?: string;
    error_code?: string;
    user?: string;
    [key: string]: any;
  };
  confidence: number;
}
```

#### Document
```typescript
interface Document {
  document_id: string;
  chunk_id: string;
  content: string;
  metadata: {
    source: string;
    page?: number;
    chunk_index: number;
    total_chunks: number;
  };
  similarity_score: number;
}
```

#### Analysis
```typescript
interface Analysis {
  insights: string[];
  correlations: {
    incident_id: string;
    similarity: number;
    summary: string;
  }[];
  root_cause?: string;
  recommended_actions: string[];
  confidence: number;
}
```

#### Response
```typescript
interface Response {
  text: string;
  confidence: number;
  citations: {
    source: string;
    page?: number;
    chunk_id: string;
  }[];
  metadata: {
    generation_method: string;
    tokens_used: number;
  };
}
```

#### ValidationResult
```typescript
interface ValidationResult {
  approved: boolean;
  action: "auto_respond" | "escalate";
  escalation_reason?: string;
  violations?: {
    type: string;
    confidence: number;
  }[];
  confidence_threshold_met: boolean;
}
```

---

## 6. Error Codes

| Code | Description | HTTP Status |
|------|-------------|-------------|
| `INVALID_INPUT` | Request validation failed | 400 |
| `UNAUTHORIZED` | Authentication failed | 401 |
| `FORBIDDEN` | Insufficient permissions | 403 |
| `NOT_FOUND` | Resource not found | 404 |
| `RATE_LIMIT_EXCEEDED` | Too many requests | 429 |
| `INTERNAL_ERROR` | Server error | 500 |
| `SERVICE_UNAVAILABLE` | Temporary outage | 503 |
| `AGENT_FAILED` | Specific agent failed | 500 |
| `GUARDRAIL_BLOCKED` | Content blocked by guardrails | 400 |
| `INSUFFICIENT_CONFIDENCE` | Low confidence response | 200* |

*Returns 200 but sets `escalation_required: true`

---

## 7. Rate Limits

| Endpoint Category | Rate Limit | Window |
|------------------|------------|--------|
| Query Processing | 100 requests | 1 minute |
| Document Upload | 20 uploads | 1 minute |
| Memory Operations | 200 requests | 1 minute |
| Observability | 500 requests | 1 minute |

**Rate Limit Headers:**
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1706630400
```

---

## 8. Webhooks

### 8.1 Register Webhook

#### POST /webhooks
Register a webhook for specific events.

**Request:**
```json
{
  "url": "https://your-server.com/webhook",
  "events": [
    "query_completed",
    "query_escalated",
    "document_indexed",
    "agent_failed"
  ],
  "secret": "your_webhook_secret"
}
```

**Response (201 Created):**
```json
{
  "webhook_id": "uuid",
  "status": "active"
}
```

### 8.2 Webhook Payload

**Event: query_completed**
```json
{
  "event": "query_completed",
  "timestamp": "ISO8601",
  "data": {
    "query_id": "uuid",
    "status": "completed",
    "execution_time_ms": 1234
  }
}
```

**Signature Header:**
```http
X-Webhook-Signature: sha256=<hmac_signature>
```

---

## 9. SDK Examples

### 9.1 Python SDK

```python
from agent_system import AgentClient

# Initialize client
client = AgentClient(
    api_key="your_api_key",
    base_url="https://api.agent-system.com/v1"
)

# Process query with streaming
for event in client.query_stream(
    content="Payment service failing for EU users",
    query_type="ticket"
):
    if event.type == "agent_start":
        print(f"Agent {event.data.agent} started")
    elif event.type == "final_response":
        print(f"Response: {event.data.text}")

# Upload document
doc = client.documents.upload(
    file_path="./runbook.pdf",
    metadata={"category": "infrastructure"}
)

# Search episodic memory
memories = client.memory.episodic.search(
    query="database connection timeout",
    limit=5
)
```

### 9.2 JavaScript SDK

```javascript
import { AgentClient } from '@agent-system/sdk';

// Initialize client
const client = new AgentClient({
  apiKey: 'your_api_key',
  baseURL: 'https://api.agent-system.com/v1'
});

// Process query with streaming
const stream = await client.query({
  content: 'Why is my dashboard not loading?',
  type: 'chat',
  stream: true
});

stream.on('agent_start', (data) => {
  console.log(`Agent ${data.agent} started`);
});

stream.on('final_response', (data) => {
  console.log(`Response: ${data.text}`);
});

// Upload document
const doc = await client.documents.upload({
  file: fileBlob,
  metadata: { category: 'troubleshooting' }
});

// Search semantic memory
const memories = await client.memory.semantic.search({
  query: 'how to restart service',
  limit: 5
});
```

---

## 10. Appendix

### 10.1 API Versioning Strategy
- **URL Versioning**: `/v1/`, `/v2/`
- **Deprecation Notice**: 6 months before removal
- **Backward Compatibility**: Maintained within major versions

### 10.2 Changelog
- **v1.0.0** (2026-01-30): Initial release

---

**Document Control:**
- **Created By:** API Architect
- **Approved By:** [Pending]
- **Next Review:** [TBD]
