# Reasoning Agent Test API

Purpose
This endpoint runs the ReasoningAgent with sample data. You can override the default sample input/context via JSON body.

Endpoint
POST /api/agents/reasoning/test

Query Params
- use_dummy: true|false (default true)
  - true: uses a dummy LLM provider (no external API calls)
  - false: uses the configured real LLM provider

Default Sample (used if no body provided)
- sample_input
  - text: "Payment service failing intermittently for EU users (ERR500)"
  - metadata: { "type": "query" }
- sample_context
  - session_id: "sample-session"
  - query_id: "sample-query"
  - intent.entities: { error_code: "ERR500", service: "payments" }
  - retrieval.retrieved_documents: 2 docs
  - memory: episodic + semantic + working

Example (no body, dummy)
```
curl -X POST "http://localhost:8000/api/agents/reasoning/test?use_dummy=true"
```

Example (with body override)
```
curl -X POST "http://localhost:8000/api/agents/reasoning/test?use_dummy=true" ^
  -H "Content-Type: application/json" ^
  -d "{\"sample_input\":{\"text\":\"Custom issue\",\"metadata\":{\"type\":\"query\"}},\"sample_context\":{\"session_id\":\"s1\",\"query_id\":\"q1\",\"intent\":{\"entities\":{\"error_code\":\"ERR500\",\"service\":\"payments\"}},\"retrieval\":{\"retrieved_documents\":[]},\"memory\":{\"episodic_memory\":[],\"semantic_memory\":[]}}}"
```

Response
```
{
  "sample_input": { ... },
  "sample_context": { ... },
  "output": { ... },
  "note": "Set use_dummy=false to run with real LLM provider"
}
```