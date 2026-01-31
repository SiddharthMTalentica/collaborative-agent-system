# Database Design Document
## Collaborative Agent System

**Document Version:** 1.0  
**Date:** January 30, 2026  
**Project:** Intelligent Support & Incident Co-Pilot  

---

## 1. Overview

This document specifies the database architecture, schemas, and data models for the collaborative agent system, covering relational, vector, and cache stores.

---

## 2. Database Architecture

### 2.1 Multi-Store Strategy

```
┌─────────────────────────────────────────────────────────────┐
│                      Application Layer                       │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    Data Access Layer (DAL)                   │
└─────────────────────────────────────────────────────────────┘
           ↓                    ↓                    ↓
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│   PostgreSQL     │  │    Chroma/       │  │      Redis       │
│   (Relational)   │  │   Pinecone       │  │     (Cache)      │
│                  │  │  (Vector Store)  │  │                  │
│  - Episodic Mem  │  │  - Document      │  │  - Working Mem   │
│  - Semantic Mem  │  │    Embeddings    │  │  - Sessions      │
│  - Metadata      │  │  - Chunk Search  │  │  - Temp State    │
│  - Audit Logs    │  │                  │  │                  │
└──────────────────┘  └──────────────────┘  └──────────────────┘
```

### 2.2 Database Selection Rationale

| Database | Purpose | Reasoning |
|----------|---------|-----------|
| PostgreSQL | Relational data, memories | ACID compliance, pgvector extension, mature |
| Chroma/Pinecone | Vector search | High-performance ANN search, RAG optimization |
| Redis | Working memory, cache | In-memory speed, TTL support, pub/sub |
| Elasticsearch | Observability logs | Full-text search, time-series optimization |

---

## 3. PostgreSQL Schema

### 3.1 Core Tables

#### 3.1.1 episodic_memory
Stores past incidents, conversations, and their resolutions.

```sql
CREATE TABLE episodic_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Content
    incident_summary TEXT NOT NULL,
    incident_type VARCHAR(100),
    resolution TEXT,
    outcome VARCHAR(50) NOT NULL CHECK (outcome IN ('resolved', 'escalated', 'pending')),
    
    -- Classification
    urgency VARCHAR(20) CHECK (urgency IN ('low', 'medium', 'high', 'critical')),
    category VARCHAR(100),
    
    -- Relationships
    user_id VARCHAR(255),
    session_id UUID,
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    tags TEXT[],
    
    -- Vector search
    embedding VECTOR(1536),  -- Requires pgvector extension
    
    -- Audit
    created_by VARCHAR(255),
    
    -- Indexes
    CONSTRAINT valid_outcome CHECK (outcome IN ('resolved', 'escalated', 'pending'))
);

-- Indexes
CREATE INDEX idx_episodic_created_at ON episodic_memory(created_at DESC);
CREATE INDEX idx_episodic_outcome ON episodic_memory(outcome);
CREATE INDEX idx_episodic_urgency ON episodic_memory(urgency);
CREATE INDEX idx_episodic_user_id ON episodic_memory(user_id);
CREATE INDEX idx_episodic_tags ON episodic_memory USING GIN(tags);
CREATE INDEX idx_episodic_metadata ON episodic_memory USING GIN(metadata);

-- Vector similarity search index
CREATE INDEX idx_episodic_embedding ON episodic_memory 
USING ivfflat (embedding vector_cosine_ops) 
WITH (lists = 100);

-- Full-text search
CREATE INDEX idx_episodic_summary_fts ON episodic_memory 
USING GIN(to_tsvector('english', incident_summary));

-- Trigger for updated_at
CREATE TRIGGER update_episodic_memory_updated_at
    BEFORE UPDATE ON episodic_memory
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
```

#### 3.1.2 semantic_memory
Stores FAQs, runbooks, and best practices.

```sql
CREATE TABLE semantic_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Content
    fact_type VARCHAR(50) NOT NULL CHECK (fact_type IN ('faq', 'runbook', 'best_practice', 'policy')),
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    
    -- Quality indicators
    confidence FLOAT CHECK (confidence BETWEEN 0 AND 1),
    usage_count INTEGER DEFAULT 0,
    helpful_count INTEGER DEFAULT 0,
    unhelpful_count INTEGER DEFAULT 0,
    
    -- Classification
    category VARCHAR(100),
    subcategory VARCHAR(100),
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    tags TEXT[],
    
    -- Vector search
    embedding VECTOR(1536),
    
    -- Audit
    created_by VARCHAR(255),
    verified_by VARCHAR(255),
    verified_at TIMESTAMP WITH TIME ZONE,
    
    -- Soft delete
    is_active BOOLEAN DEFAULT TRUE
);

-- Indexes
CREATE INDEX idx_semantic_fact_type ON semantic_memory(fact_type);
CREATE INDEX idx_semantic_category ON semantic_memory(category);
CREATE INDEX idx_semantic_is_active ON semantic_memory(is_active);
CREATE INDEX idx_semantic_tags ON semantic_memory USING GIN(tags);
CREATE INDEX idx_semantic_metadata ON semantic_memory USING GIN(metadata);

-- Vector similarity search
CREATE INDEX idx_semantic_embedding ON semantic_memory 
USING ivfflat (embedding vector_cosine_ops) 
WITH (lists = 100);

-- Full-text search
CREATE INDEX idx_semantic_content_fts ON semantic_memory 
USING GIN(to_tsvector('english', title || ' ' || content));

-- Trigger for updated_at
CREATE TRIGGER update_semantic_memory_updated_at
    BEFORE UPDATE ON semantic_memory
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
```

#### 3.1.3 documents
Stores document metadata (actual content in vector store).

```sql
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- File info
    title VARCHAR(500) NOT NULL,
    filename VARCHAR(500) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_size_bytes BIGINT,
    file_hash VARCHAR(64),  -- SHA-256 for deduplication
    
    -- Processing status
    status VARCHAR(50) NOT NULL DEFAULT 'pending' 
        CHECK (status IN ('pending', 'processing', 'indexed', 'failed')),
    error_message TEXT,
    
    -- Content info
    total_chunks INTEGER,
    total_pages INTEGER,
    
    -- Classification
    category VARCHAR(100),
    subcategory VARCHAR(100),
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    tags TEXT[],
    
    -- Audit
    uploaded_by VARCHAR(255) NOT NULL,
    
    -- Soft delete
    is_deleted BOOLEAN DEFAULT FALSE,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Indexes
CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_documents_file_type ON documents(file_type);
CREATE INDEX idx_documents_category ON documents(category);
CREATE INDEX idx_documents_uploaded_by ON documents(uploaded_by);
CREATE INDEX idx_documents_is_deleted ON documents(is_deleted);
CREATE INDEX idx_documents_file_hash ON documents(file_hash);
CREATE INDEX idx_documents_tags ON documents USING GIN(tags);
CREATE INDEX idx_documents_metadata ON documents USING GIN(metadata);

-- Full-text search on title
CREATE INDEX idx_documents_title_fts ON documents 
USING GIN(to_tsvector('english', title));

-- Trigger
CREATE TRIGGER update_documents_updated_at
    BEFORE UPDATE ON documents
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
```

#### 3.1.4 queries
Stores all processed queries for analytics and learning.

```sql
CREATE TABLE queries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Input
    input_type VARCHAR(50) NOT NULL CHECK (input_type IN ('ticket', 'chat', 'alert')),
    input_content TEXT NOT NULL,
    
    -- Classification
    detected_intent VARCHAR(200),
    urgency VARCHAR(20),
    sla_risk BOOLEAN,
    
    -- Processing
    status VARCHAR(50) NOT NULL 
        CHECK (status IN ('processing', 'completed', 'escalated', 'failed')),
    execution_time_ms INTEGER,
    
    -- Output
    response_text TEXT,
    confidence FLOAT,
    escalation_reason TEXT,
    
    -- Relationships
    user_id VARCHAR(255),
    session_id UUID,
    
    -- Agent execution
    agents_involved TEXT[],
    execution_plan JSONB,
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    
    -- Feedback
    user_feedback VARCHAR(20) CHECK (user_feedback IN ('helpful', 'unhelpful', 'escalated')),
    feedback_comment TEXT,
    feedback_at TIMESTAMP WITH TIME ZONE
);

-- Indexes
CREATE INDEX idx_queries_created_at ON queries(created_at DESC);
CREATE INDEX idx_queries_status ON queries(status);
CREATE INDEX idx_queries_user_id ON queries(user_id);
CREATE INDEX idx_queries_session_id ON queries(session_id);
CREATE INDEX idx_queries_input_type ON queries(input_type);
CREATE INDEX idx_queries_urgency ON queries(urgency);
CREATE INDEX idx_queries_user_feedback ON queries(user_feedback);
CREATE INDEX idx_queries_metadata ON queries USING GIN(metadata);

-- Partitioning by month for scalability
CREATE TABLE queries_y2026m01 PARTITION OF queries
FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
```

#### 3.1.5 trace_logs
Stores detailed execution traces for observability.

```sql
CREATE TABLE trace_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Relationships
    query_id UUID NOT NULL REFERENCES queries(id) ON DELETE CASCADE,
    trace_id UUID NOT NULL,  -- Groups all events in one execution
    
    -- Agent info
    agent_name VARCHAR(100) NOT NULL,
    agent_action VARCHAR(200),
    
    -- Execution
    start_time TIMESTAMP WITH TIME ZONE NOT NULL,
    end_time TIMESTAMP WITH TIME ZONE,
    duration_ms INTEGER,
    status VARCHAR(50) CHECK (status IN ('success', 'failed', 'skipped')),
    
    -- Data
    input_data JSONB,
    output_data JSONB,
    error_message TEXT,
    
    -- Metadata
    metadata JSONB DEFAULT '{}'
);

-- Indexes
CREATE INDEX idx_trace_query_id ON trace_logs(query_id);
CREATE INDEX idx_trace_trace_id ON trace_logs(trace_id);
CREATE INDEX idx_trace_agent_name ON trace_logs(agent_name);
CREATE INDEX idx_trace_created_at ON trace_logs(created_at DESC);
CREATE INDEX idx_trace_status ON trace_logs(status);

-- Partitioning by week for performance
CREATE TABLE trace_logs_y2026w04 PARTITION OF trace_logs
FOR VALUES FROM ('2026-01-20') TO ('2026-01-27');
```

#### 3.1.6 guardrail_violations
Tracks blocked content for security monitoring.

```sql
CREATE TABLE guardrail_violations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Content
    content_hash VARCHAR(64) NOT NULL,  -- SHA-256 of content (don't store harmful content directly)
    violation_type VARCHAR(50) NOT NULL 
        CHECK (violation_type IN ('violence', 'self_harm', 'sexual', 'hate', 'jailbreak', 'other')),
    confidence FLOAT NOT NULL,
    
    -- Context
    query_id UUID REFERENCES queries(id) ON DELETE SET NULL,
    user_id VARCHAR(255),
    session_id UUID,
    
    -- Action taken
    action_taken VARCHAR(100) NOT NULL,
    blocked BOOLEAN NOT NULL DEFAULT TRUE,
    
    -- Metadata
    metadata JSONB DEFAULT '{}'
);

-- Indexes
CREATE INDEX idx_violations_created_at ON guardrail_violations(created_at DESC);
CREATE INDEX idx_violations_type ON guardrail_violations(violation_type);
CREATE INDEX idx_violations_user_id ON guardrail_violations(user_id);
CREATE INDEX idx_violations_query_id ON guardrail_violations(query_id);

-- Partitioning by month
CREATE TABLE guardrail_violations_y2026m01 PARTITION OF guardrail_violations
FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
```

### 3.2 Supporting Tables

#### 3.2.1 users (Simplified)
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    user_id VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255),
    role VARCHAR(50) NOT NULL CHECK (role IN ('end_user', 'support_agent', 'admin')),
    
    is_active BOOLEAN DEFAULT TRUE,
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_users_user_id ON users(user_id);
CREATE INDEX idx_users_role ON users(role);
```

#### 3.2.2 sessions
```sql
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    session_id UUID UNIQUE NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    
    status VARCHAR(50) DEFAULT 'active' CHECK (status IN ('active', 'ended')),
    ended_at TIMESTAMP WITH TIME ZONE,
    
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_sessions_session_id ON sessions(session_id);
CREATE INDEX idx_sessions_user_id ON sessions(user_id);
CREATE INDEX idx_sessions_status ON sessions(status);
```

### 3.3 Helper Functions

```sql
-- Updated_at trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Vector similarity search function
CREATE OR REPLACE FUNCTION search_episodic_memory(
    query_embedding VECTOR(1536),
    match_threshold FLOAT DEFAULT 0.7,
    match_count INT DEFAULT 10
)
RETURNS TABLE (
    id UUID,
    incident_summary TEXT,
    similarity FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        em.id,
        em.incident_summary,
        1 - (em.embedding <=> query_embedding) AS similarity
    FROM episodic_memory em
    WHERE 1 - (em.embedding <=> query_embedding) > match_threshold
    ORDER BY em.embedding <=> query_embedding
    LIMIT match_count;
END;
$$ LANGUAGE plpgsql;
```

---

## 4. Vector Store Schema (Chroma/Pinecone)

### 4.1 Document Chunks Collection

```python
# Chroma collection schema
collection_config = {
    "name": "document_chunks",
    "metadata": {
        "hnsw:space": "cosine",
        "hnsw:construction_ef": 200,
        "hnsw:M": 16
    }
}

# Document chunk structure
document_chunk = {
    "id": "doc_id_chunk_index",  # e.g., "abc123_001"
    "embedding": [0.1, 0.2, ...],  # 1536-dim vector
    "document": "chunk text content",
    "metadata": {
        "document_id": "uuid",
        "document_title": "string",
        "chunk_index": 1,
        "total_chunks": 42,
        "page_number": 3,
        "file_type": "pdf",
        "category": "infrastructure",
        "tags": ["troubleshooting", "network"],
        "created_at": "ISO8601"
    }
}
```

### 4.2 Query Patterns

```python
# Semantic search query
results = collection.query(
    query_embeddings=[query_vector],
    n_results=10,
    where={
        "category": "infrastructure",
        "file_type": {"$in": ["pdf", "docx"]}
    },
    where_document={
        "$contains": "database"
    }
)

# Hybrid search (semantic + keyword)
results = collection.query(
    query_embeddings=[query_vector],
    query_texts=["database connection timeout"],
    n_results=10
)
```

---

## 5. Redis Data Structures

### 5.1 Working Memory (Session Context)

```redis
# Key pattern: session:{session_id}:working_memory
# Type: Hash
# TTL: 3600 seconds (1 hour)

HSET session:abc-123:working_memory
    current_task "troubleshoot_dashboard"
    conversation_turn "3"
    last_intent "technical_support"
    last_urgency "medium"

EXPIRE session:abc-123:working_memory 3600
```

### 5.2 Conversation History

```redis
# Key pattern: session:{session_id}:history
# Type: List
# TTL: 7200 seconds (2 hours)

LPUSH session:abc-123:history '{"role": "user", "content": "...", "timestamp": "..."}'
LPUSH session:abc-123:history '{"role": "assistant", "content": "...", "timestamp": "..."}'

# Keep only last 20 messages
LTRIM session:abc-123:history 0 19
```

### 5.3 Active Agent State

```redis
# Key pattern: agent:{agent_name}:state:{query_id}
# Type: Hash
# TTL: 600 seconds (10 minutes)

HSET agent:retrieval:state:query-123
    status "searching"
    progress "0.5"
    started_at "2026-01-30T10:30:00Z"
```

### 5.4 Cache for Frequently Accessed Data

```redis
# Document metadata cache
# Key pattern: cache:document:{document_id}
# Type: String (JSON)
# TTL: 3600 seconds

SET cache:document:doc-123 '{"title": "...", "category": "..."}'
EXPIRE cache:document:doc-123 3600
```

### 5.5 Rate Limiting

```redis
# Key pattern: ratelimit:{user_id}:{endpoint}:{window}
# Type: String (counter)
# TTL: Window duration

INCR ratelimit:user123:query:2026-01-30T10:30
EXPIRE ratelimit:user123:query:2026-01-30T10:30 60
```

---

## 6. Elasticsearch Schema (Observability)

### 6.1 Index Template

```json
{
  "index_patterns": ["trace-logs-*"],
  "template": {
    "settings": {
      "number_of_shards": 3,
      "number_of_replicas": 1,
      "index.lifecycle.name": "trace-logs-policy"
    },
    "mappings": {
      "properties": {
        "trace_id": {"type": "keyword"},
        "query_id": {"type": "keyword"},
        "timestamp": {"type": "date"},
        "agent": {"type": "keyword"},
        "action": {"type": "keyword"},
        "duration_ms": {"type": "integer"},
        "status": {"type": "keyword"},
        "input": {"type": "object", "enabled": false},
        "output": {"type": "object", "enabled": false},
        "error_message": {"type": "text"},
        "metadata": {"type": "object", "enabled": false}
      }
    }
  }
}
```

### 6.2 Index Lifecycle Management

```json
{
  "policy": "trace-logs-policy",
  "phases": {
    "hot": {
      "actions": {
        "rollover": {
          "max_size": "50GB",
          "max_age": "7d"
        }
      }
    },
    "warm": {
      "min_age": "7d",
      "actions": {
        "shrink": {
          "number_of_shards": 1
        }
      }
    },
    "cold": {
      "min_age": "30d",
      "actions": {
        "freeze": {}
      }
    },
    "delete": {
      "min_age": "90d",
      "actions": {
        "delete": {}
      }
    }
  }
}
```

---

## 7. Data Migration Strategy

### 7.1 Initial Setup Script

```sql
-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";  -- pgvector
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- Trigram search

-- Create schema
CREATE SCHEMA IF NOT EXISTS agent_system;
SET search_path TO agent_system;

-- Execute table creation scripts
\i 01_create_tables.sql
\i 02_create_indexes.sql
\i 03_create_functions.sql
\i 04_create_triggers.sql
\i 05_seed_data.sql
```

### 7.2 Backup Strategy

| Database | Frequency | Method | Retention |
|----------|-----------|--------|-----------|
| PostgreSQL | Daily | pg_dump | 30 days |
| Vector Store | Daily | API snapshot | 30 days |
| Redis | Hourly | RDB snapshot | 7 days |
| Elasticsearch | Daily | Snapshot API | 90 days |

---

## 8. Query Optimization

### 8.1 Common Query Patterns

```sql
-- Pattern 1: Find similar past incidents
SELECT 
    id,
    incident_summary,
    resolution,
    1 - (embedding <=> $1) AS similarity
FROM episodic_memory
WHERE 
    outcome = 'resolved'
    AND 1 - (embedding <=> $1) > 0.7
ORDER BY embedding <=> $1
LIMIT 5;

-- Pattern 2: Recent queries by user
SELECT *
FROM queries
WHERE user_id = $1
    AND created_at > NOW() - INTERVAL '7 days'
ORDER BY created_at DESC
LIMIT 20;

-- Pattern 3: Agent performance metrics
SELECT 
    agent_name,
    COUNT(*) as executions,
    AVG(duration_ms) as avg_duration,
    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END)::FLOAT / COUNT(*) as success_rate
FROM trace_logs
WHERE created_at > NOW() - INTERVAL '24 hours'
GROUP BY agent_name;
```

### 8.2 Performance Tuning

```sql
-- Analyze tables regularly
ANALYZE episodic_memory;
ANALYZE semantic_memory;
ANALYZE queries;
ANALYZE trace_logs;

-- Vacuum to reclaim space
VACUUM ANALYZE episodic_memory;

-- Monitor slow queries
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
SELECT * FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10;
```

---

## 9. Data Retention Policies

| Table | Retention Period | Archival Strategy |
|-------|-----------------|-------------------|
| episodic_memory | Indefinite | Soft delete old entries |
| semantic_memory | Indefinite | Version control |
| queries | 1 year | Archive to cold storage |
| trace_logs | 90 days | Delete via partitioning |
| guardrail_violations | 6 months | Archive for security audit |

---

## 10. Appendix

### 10.1 Database Sizing Estimates

| Component | Initial Size | 1 Year Growth |
|-----------|-------------|---------------|
| PostgreSQL | 1 GB | 100 GB |
| Vector Store | 5 GB | 500 GB |
| Redis | 500 MB | 2 GB |
| Elasticsearch | 10 GB | 1 TB |

### 10.2 ER Diagram

```
users ──┐
        ├── sessions ──┐
        │              ├── queries ──┐
        │              │             ├── trace_logs
        │              │             └── guardrail_violations
        │              └── working_memory (Redis)
        │
        └── episodic_memory
            semantic_memory
            documents ──> document_chunks (Vector Store)
```

---

**Document Control:**
- **Created By:** Database Architect
- **Approved By:** [Pending]
- **Next Review:** [TBD]
