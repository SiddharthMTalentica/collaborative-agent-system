"""
Database models for the agent system
"""

from sqlalchemy import Column, String, Integer, Float, Text, DateTime, Boolean, ForeignKey, JSON, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
import uuid
import enum
from database import Base


class DocumentStatus(str, enum.Enum):
    """Document processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


class IntentType(str, enum.Enum):
    """Query intent types"""
    TROUBLESHOOTING = "troubleshooting"
    INFORMATION = "information"
    CONFIGURATION = "configuration"
    STATUS = "status"
    ESCALATION = "escalation"


class UrgencyLevel(str, enum.Enum):
    """Urgency levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class User(Base):
    """User model"""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(255), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    sessions = relationship("Session", back_populates="user", cascade="all, delete-orphan")
    queries = relationship("Query", back_populates="user", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="uploaded_by_user", cascade="all, delete-orphan")


class Session(Base):
    """User session model"""
    __tablename__ = "sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_token = Column(String(500), unique=True, nullable=False, index=True)
    context = Column(JSON, default={})
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True))
    is_active = Column(Boolean, default=True)
    
    # Relationships
    user = relationship("User", back_populates="sessions")
    queries = relationship("Query", back_populates="session", cascade="all, delete-orphan")


class Document(Base):
    """Document model"""
    __tablename__ = "documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(500), nullable=False)
    filename = Column(String(500), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    file_hash = Column(String(64), unique=True, nullable=False, index=True)
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.PENDING, nullable=False)
    total_chunks = Column(Integer, default=0)
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    indexed_at = Column(DateTime(timezone=True))
    doc_metadata = Column(JSON, default={})
    
    # Relationships
    uploaded_by_user = relationship("User", back_populates="documents")


class Query(Base):
    """Query model"""
    __tablename__ = "queries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    query_text = Column(Text, nullable=False)
    intent = Column(SQLEnum(IntentType))
    urgency = Column(SQLEnum(UrgencyLevel))
    entities = Column(JSON, default={})
    response_text = Column(Text)
    execution_time_ms = Column(Float)
    agent_trace = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))
    
    # LangGraph and LangSmith integration
    langsmith_run_id = Column(UUID(as_uuid=True))
    langgraph_visualization_data = Column(JSON)
    workflow_type = Column(String(50))  # 'langgraph', 'legacy', etc.
    retry_count = Column(Integer, default=0)
    
    # Relationships
    session = relationship("Session", back_populates="queries")
    user = relationship("User", back_populates="queries")
    trace_logs = relationship("TraceLog", back_populates="query", cascade="all, delete-orphan")


class EpisodicMemory(Base):
    """Episodic memory model - stores conversation history"""
    __tablename__ = "episodic_memory"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    query_id = Column(UUID(as_uuid=True), ForeignKey("queries.id", ondelete="CASCADE"))
    memory_type = Column(String(50), nullable=False)  # 'query', 'response', 'action'
    content = Column(Text, nullable=False)
    embedding = Column(Vector(1536))  # OpenAI embedding dimension
    memory_metadata = Column(JSON, default={})
    importance_score = Column(Float, default=0.5)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    accessed_at = Column(DateTime(timezone=True), server_default=func.now())
    access_count = Column(Integer, default=0)


class SemanticMemory(Base):
    """Semantic memory model - stores learned knowledge"""
    __tablename__ = "semantic_memory"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    concept = Column(String(500), nullable=False, index=True)
    description = Column(Text, nullable=False)
    embedding = Column(Vector(1536))
    category = Column(String(100))
    related_documents = Column(ARRAY(UUID(as_uuid=True)), default=[])
    confidence_score = Column(Float, default=0.5)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    access_count = Column(Integer, default=0)
    semantic_metadata = Column(JSON, default={})


class TraceLog(Base):
    """Agent execution trace log with LangGraph and LangSmith support"""
    __tablename__ = "trace_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_id = Column(UUID(as_uuid=True), ForeignKey("queries.id", ondelete="CASCADE"), nullable=False)
    agent_name = Column(String(100), nullable=False)
    agent_type = Column(String(50), nullable=False)
    execution_order = Column(Integer, nullable=False)
    input_data = Column(JSON, default={})
    output_data = Column(JSON, default={})
    execution_time_ms = Column(Float)
    status = Column(String(50), nullable=False)  # 'success', 'failed', 'skipped'
    error_message = Column(Text)
    trace_metadata = Column(JSON, default={})
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))
    
    # LangGraph and LangSmith integration
    langsmith_run_id = Column(UUID(as_uuid=True))
    langgraph_node_id = Column(String(100))
    parent_run_id = Column(UUID(as_uuid=True))
    run_tree_path = Column(String(500))
    node_type = Column(String(50))  # 'agent', 'condition', 'loop'
    routing_decision = Column(String(100))  # Stores which route was taken
    
    # Relationships
    query = relationship("Query", back_populates="trace_logs")


class GuardrailViolation(Base):
    """Guardrail violation log"""
    __tablename__ = "guardrail_violations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_id = Column(UUID(as_uuid=True), ForeignKey("queries.id", ondelete="CASCADE"))
    violation_type = Column(String(100), nullable=False)  # 'harmful_content', 'jailbreak', 'low_confidence'
    severity = Column(String(50), nullable=False)  # 'low', 'medium', 'high', 'critical'
    content = Column(Text, nullable=False)
    detection_method = Column(String(100))
    confidence_score = Column(Float)
    action_taken = Column(String(100))  # 'blocked', 'flagged', 'escalated'
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    violation_metadata = Column(JSON, default={})


class GraphExecution(Base):
    """LangGraph execution visualization data"""
    __tablename__ = "graph_executions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_id = Column(UUID(as_uuid=True), ForeignKey("queries.id", ondelete="CASCADE"), nullable=False)
    graph_structure = Column(JSON, nullable=False)  # Nodes and edges
    execution_path = Column(JSON, nullable=False)  # Actual path taken
    routing_decisions = Column(JSON, default={})  # Conditional routing choices
    node_timings = Column(JSON, default={})  # Timing per node
    created_at = Column(DateTime(timezone=True), server_default=func.now())
