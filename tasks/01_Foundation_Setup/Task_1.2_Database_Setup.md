# Task 1.2: Database Setup and Migrations

**Epic:** Foundation Setup  
**Priority:** Critical  
**Estimated Time:** 2-3 days  
**Dependencies:** Task 1.1 (Project Infrastructure)  

---

## Objective
Set up PostgreSQL database with pgvector extension, create all required tables, implement Alembic migrations, and establish data access layer.

---

## Tasks

### 1.2.1 Database Connection Setup
**Time:** 2 hours

**Create `database/__init__.py`:**
```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
from utils.config import settings
from utils.logging_config import get_logger

logger = get_logger(__name__)

# Create engine with connection pooling
engine = create_engine(
    settings.DATABASE_URL,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_pre_ping=True,  # Verify connections before using
    echo=settings.DEBUG
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

def get_db() -> Generator[Session, None, None]:
    """
    Database session dependency for FastAPI
    
    Yields:
        Session: SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {str(e)}")
        db.rollback()
        raise
    finally:
        db.close()

def init_db() -> None:
    """Initialize database by creating all tables"""
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized successfully")
```

**Acceptance Criteria:**
- [ ] SQLAlchemy engine configured with connection pooling
- [ ] Session factory created
- [ ] Database dependency function implemented
- [ ] Connection verified

---

### 1.2.2 Database Models
**Time:** 4 hours

**Create `database/models.py`:**
```python
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, Text, 
    TIMESTAMP, UUID, ARRAY, JSON, CheckConstraint, Index
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
from database import Base
import uuid

class EpisodicMemory(Base):
    """Episodic memory table - stores past incidents and resolutions"""
    __tablename__ = 'episodic_memory'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    
    # Content
    incident_summary = Column(Text, nullable=False)
    incident_type = Column(String(100))
    resolution = Column(Text)
    outcome = Column(String(50), nullable=False)
    
    # Classification
    urgency = Column(String(20))
    category = Column(String(100))
    
    # Relationships
    user_id = Column(String(255))
    session_id = Column(UUID(as_uuid=True))
    
    # Metadata
    metadata = Column(JSONB, default={})
    tags = Column(ARRAY(Text))
    
    # Vector search
    embedding = Column(Vector(1536))
    
    # Audit
    created_by = Column(String(255))
    
    __table_args__ = (
        CheckConstraint(
            "outcome IN ('resolved', 'escalated', 'pending')",
            name='valid_outcome'
        ),
        CheckConstraint(
            "urgency IN ('low', 'medium', 'high', 'critical')",
            name='valid_urgency'
        ),
        Index('idx_episodic_created_at', 'created_at'),
        Index('idx_episodic_outcome', 'outcome'),
        Index('idx_episodic_urgency', 'urgency'),
        Index('idx_episodic_user_id', 'user_id'),
        Index('idx_episodic_tags', 'tags', postgresql_using='gin'),
        Index('idx_episodic_metadata', 'metadata', postgresql_using='gin'),
        Index('idx_episodic_embedding', 'embedding', postgresql_using='ivfflat'),
    )


class SemanticMemory(Base):
    """Semantic memory table - stores FAQs, runbooks, best practices"""
    __tablename__ = 'semantic_memory'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    
    # Content
    fact_type = Column(String(50), nullable=False)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    
    # Quality indicators
    confidence = Column(Float)
    usage_count = Column(Integer, default=0)
    helpful_count = Column(Integer, default=0)
    unhelpful_count = Column(Integer, default=0)
    
    # Classification
    category = Column(String(100))
    subcategory = Column(String(100))
    
    # Metadata
    metadata = Column(JSONB, default={})
    tags = Column(ARRAY(Text))
    
    # Vector search
    embedding = Column(Vector(1536))
    
    # Audit
    created_by = Column(String(255))
    verified_by = Column(String(255))
    verified_at = Column(TIMESTAMP(timezone=True))
    
    # Soft delete
    is_active = Column(Boolean, default=True)
    
    __table_args__ = (
        CheckConstraint(
            "fact_type IN ('faq', 'runbook', 'best_practice', 'policy')",
            name='valid_fact_type'
        ),
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name='valid_confidence'
        ),
        Index('idx_semantic_fact_type', 'fact_type'),
        Index('idx_semantic_category', 'category'),
        Index('idx_semantic_is_active', 'is_active'),
        Index('idx_semantic_tags', 'tags', postgresql_using='gin'),
        Index('idx_semantic_metadata', 'metadata', postgresql_using='gin'),
        Index('idx_semantic_embedding', 'embedding', postgresql_using='ivfflat'),
    )


class Document(Base):
    """Documents table - stores document metadata"""
    __tablename__ = 'documents'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    
    # File info
    title = Column(String(500), nullable=False)
    filename = Column(String(500), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size_bytes = Column(Integer)
    file_hash = Column(String(64))  # SHA-256
    
    # Processing status
    status = Column(String(50), nullable=False, default='pending')
    error_message = Column(Text)
    
    # Content info
    total_chunks = Column(Integer)
    total_pages = Column(Integer)
    
    # Classification
    category = Column(String(100))
    subcategory = Column(String(100))
    
    # Metadata
    metadata = Column(JSONB, default={})
    tags = Column(ARRAY(Text))
    
    # Audit
    uploaded_by = Column(String(255), nullable=False)
    
    # Soft delete
    is_deleted = Column(Boolean, default=False)
    deleted_at = Column(TIMESTAMP(timezone=True))
    
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'processing', 'indexed', 'failed')",
            name='valid_status'
        ),
        Index('idx_documents_status', 'status'),
        Index('idx_documents_file_type', 'file_type'),
        Index('idx_documents_category', 'category'),
        Index('idx_documents_uploaded_by', 'uploaded_by'),
        Index('idx_documents_is_deleted', 'is_deleted'),
        Index('idx_documents_file_hash', 'file_hash'),
        Index('idx_documents_tags', 'tags', postgresql_using='gin'),
        Index('idx_documents_metadata', 'metadata', postgresql_using='gin'),
    )


class Query(Base):
    """Queries table - stores all processed queries"""
    __tablename__ = 'queries'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    
    # Input
    input_type = Column(String(50), nullable=False)
    input_content = Column(Text, nullable=False)
    
    # Classification
    detected_intent = Column(String(200))
    urgency = Column(String(20))
    sla_risk = Column(Boolean)
    
    # Processing
    status = Column(String(50), nullable=False)
    execution_time_ms = Column(Integer)
    
    # Output
    response_text = Column(Text)
    confidence = Column(Float)
    escalation_reason = Column(Text)
    
    # Relationships
    user_id = Column(String(255))
    session_id = Column(UUID(as_uuid=True))
    
    # Agent execution
    agents_involved = Column(ARRAY(Text))
    execution_plan = Column(JSONB)
    
    # Metadata
    metadata = Column(JSONB, default={})
    
    # Feedback
    user_feedback = Column(String(20))
    feedback_comment = Column(Text)
    feedback_at = Column(TIMESTAMP(timezone=True))
    
    __table_args__ = (
        CheckConstraint(
            "input_type IN ('ticket', 'chat', 'alert')",
            name='valid_input_type'
        ),
        CheckConstraint(
            "status IN ('processing', 'completed', 'escalated', 'failed')",
            name='valid_status'
        ),
        CheckConstraint(
            "user_feedback IN ('helpful', 'unhelpful', 'escalated')",
            name='valid_feedback'
        ),
        Index('idx_queries_created_at', 'created_at'),
        Index('idx_queries_status', 'status'),
        Index('idx_queries_user_id', 'user_id'),
        Index('idx_queries_session_id', 'session_id'),
        Index('idx_queries_input_type', 'input_type'),
        Index('idx_queries_urgency', 'urgency'),
        Index('idx_queries_user_feedback', 'user_feedback'),
        Index('idx_queries_metadata', 'metadata', postgresql_using='gin'),
    )


class TraceLog(Base):
    """Trace logs table - stores detailed execution traces"""
    __tablename__ = 'trace_logs'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    
    # Relationships
    query_id = Column(UUID(as_uuid=True), nullable=False)
    trace_id = Column(UUID(as_uuid=True), nullable=False)
    
    # Agent info
    agent_name = Column(String(100), nullable=False)
    agent_action = Column(String(200))
    
    # Execution
    start_time = Column(TIMESTAMP(timezone=True), nullable=False)
    end_time = Column(TIMESTAMP(timezone=True))
    duration_ms = Column(Integer)
    status = Column(String(50))
    
    # Data
    input_data = Column(JSONB)
    output_data = Column(JSONB)
    error_message = Column(Text)
    
    # Metadata
    metadata = Column(JSONB, default={})
    
    __table_args__ = (
        CheckConstraint(
            "status IN ('success', 'failed', 'skipped')",
            name='valid_status'
        ),
        Index('idx_trace_query_id', 'query_id'),
        Index('idx_trace_trace_id', 'trace_id'),
        Index('idx_trace_agent_name', 'agent_name'),
        Index('idx_trace_created_at', 'created_at'),
        Index('idx_trace_status', 'status'),
    )


class GuardrailViolation(Base):
    """Guardrail violations table - tracks blocked content"""
    __tablename__ = 'guardrail_violations'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    
    # Content
    content_hash = Column(String(64), nullable=False)  # SHA-256
    violation_type = Column(String(50), nullable=False)
    confidence = Column(Float, nullable=False)
    
    # Context
    query_id = Column(UUID(as_uuid=True))
    user_id = Column(String(255))
    session_id = Column(UUID(as_uuid=True))
    
    # Action taken
    action_taken = Column(String(100), nullable=False)
    blocked = Column(Boolean, nullable=False, default=True)
    
    # Metadata
    metadata = Column(JSONB, default={})
    
    __table_args__ = (
        CheckConstraint(
            "violation_type IN ('violence', 'self_harm', 'sexual', 'hate', 'jailbreak', 'other')",
            name='valid_violation_type'
        ),
        Index('idx_violations_created_at', 'created_at'),
        Index('idx_violations_type', 'violation_type'),
        Index('idx_violations_user_id', 'user_id'),
        Index('idx_violations_query_id', 'query_id'),
    )


class User(Base):
    """Users table - simplified user management"""
    __tablename__ = 'users'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    
    user_id = Column(String(255), unique=True, nullable=False)
    email = Column(String(255))
    role = Column(String(50), nullable=False)
    
    is_active = Column(Boolean, default=True)
    metadata = Column(JSONB, default={})
    
    __table_args__ = (
        CheckConstraint(
            "role IN ('end_user', 'support_agent', 'admin')",
            name='valid_role'
        ),
        Index('idx_users_user_id', 'user_id'),
        Index('idx_users_role', 'role'),
    )


class Session(Base):
    """Sessions table - track user sessions"""
    __tablename__ = 'sessions'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    
    session_id = Column(UUID(as_uuid=True), unique=True, nullable=False)
    user_id = Column(String(255), nullable=False)
    
    status = Column(String(50), default='active')
    ended_at = Column(TIMESTAMP(timezone=True))
    
    metadata = Column(JSONB, default={})
    
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'ended')",
            name='valid_status'
        ),
        Index('idx_sessions_session_id', 'session_id'),
        Index('idx_sessions_user_id', 'user_id'),
        Index('idx_sessions_status', 'status'),
    )
```

**Acceptance Criteria:**
- [ ] All 8 core tables defined
- [ ] Vector columns configured for pgvector
- [ ] Indexes created for performance
- [ ] Constraints enforced
- [ ] Models inherit from Base

---

### 1.2.3 Alembic Setup
**Time:** 2 hours

**Initialize Alembic:**
```bash
alembic init database/migrations
```

**Update `alembic.ini`:**
```ini
[alembic]
script_location = database/migrations
prepend_sys_path = .
sqlalchemy.url = postgresql://user:pass@localhost:5432/agentdb

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

**Update `database/migrations/env.py`:**
```python
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
from database import Base
from database.models import *  # Import all models
from utils.config import settings

# Alembic Config object
config = context.config

# Override sqlalchemy.url with environment variable
config.set_main_option('sqlalchemy.url', settings.DATABASE_URL)

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set target metadata
target_metadata = Base.metadata

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

**Create initial migration:**
```bash
alembic revision --autogenerate -m "Initial schema"
```

**Acceptance Criteria:**
- [ ] Alembic initialized
- [ ] Migration script generated
- [ ] Migration includes all tables
- [ ] Migration includes indexes and constraints

---

### 1.2.4 Enable pgvector Extension
**Time:** 1 hour

**Create SQL script `database/migrations/versions/000_enable_pgvector.sql`:**
```sql
-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create helper function for vector similarity search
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

-- Create helper function for semantic memory search
CREATE OR REPLACE FUNCTION search_semantic_memory(
    query_embedding VECTOR(1536),
    match_threshold FLOAT DEFAULT 0.7,
    match_count INT DEFAULT 10,
    fact_type_filter TEXT DEFAULT NULL
)
RETURNS TABLE (
    id UUID,
    title TEXT,
    content TEXT,
    fact_type TEXT,
    similarity FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        sm.id,
        sm.title,
        sm.content,
        sm.fact_type,
        1 - (sm.embedding <=> query_embedding) AS similarity
    FROM semantic_memory sm
    WHERE 
        sm.is_active = TRUE
        AND 1 - (sm.embedding <=> query_embedding) > match_threshold
        AND (fact_type_filter IS NULL OR sm.fact_type = fact_type_filter)
    ORDER BY sm.embedding <=> query_embedding
    LIMIT match_count;
END;
$$ LANGUAGE plpgsql;
```

**Run extension setup:**
```bash
psql -U user -d agentdb -f database/migrations/versions/000_enable_pgvector.sql
```

**Acceptance Criteria:**
- [ ] pgvector extension enabled
- [ ] UUID extension enabled
- [ ] Trigram extension enabled
- [ ] Helper functions created
- [ ] Functions tested successfully

---

(Continued in next response due to length...)
