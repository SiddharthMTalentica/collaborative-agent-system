"""
FastAPI Application - Main entry point
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException, status, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse, FileResponsefrom pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import json

from sqlalchemy.ext.asyncio import AsyncSessionfrom database import get_db, Base, async_engine
from database.models import User, Session as DBSession, Document, Query
from orchestrator import LangGraphOrchestrator
from agents.reasoning_agent import ReasoningAgent
from services import redis_client, vector_store, EmbeddingService
from services.llm_provider import LLMProviderFactory
from services.llm_provider import LLMProviderFactory, BaseLLMProvider
from services.langsmith_service import initialize_langsmith
from services.ragie_service import RagieService
from services.mem0_service import Mem0Service
from services.event_bus import event_bus
from components.rag import DocumentProcessor, ChunkingStrategy
from config import settings
from utils.logging_config import setup_logging, get_logger
from utils.exceptions import AgentSystemException
from pathlib import Path

# Setup logging
setup_logging(settings.log_level, "logs/app.log")
logger = get_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="Collaborative Agent System for Support & Incident Management",
    version="1.0.0",
    debug=settings.debug
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
logger.info(f"Initializing services with LLM provider: {settings.llm_provider}")

# Initialize LLM provider
llm_provider = LLMProviderFactory.create_from_config(settings)
logger.info(f"LLM provider initialized: {type(llm_provider).__name__}")

# Initialize LangSmith (optional)
if settings.enable_langsmith:
    langsmith_tracer = initialize_langsmith(
        api_key=settings.langsmith_api_key,
        project=settings.langsmith_project,
        endpoint=settings.langsmith_endpoint,
        enabled=True
    )
    logger.info("LangSmith tracing enabled")
else:
    logger.info("LangSmith tracing disabled")

# Initialize Ragie (optional)
ragie_service = None
if settings.enable_ragie:
    ragie_service = RagieService(
        api_key=settings.ragie_api_key,
        base_url=settings.ragie_base_url,
        enabled=True
    )
    logger.info("Ragie service enabled")
else:
    logger.info("Ragie service disabled")

# Initialize Mem0 (optional)
mem0_service = None
if settings.enable_mem0:
    mem0_service = Mem0Service(
        api_key=settings.mem0_api_key,
        config=settings.mem0_config,
        enabled=True
    )
    logger.info("Mem0 service enabled")
else:
    logger.info("Mem0 service disabled")

# Initialize LangGraph orchestrator with all services
orchestrator = LangGraphOrchestrator(
    llm_provider=llm_provider,
    ragie_service=ragie_service,
    mem0_service=mem0_service
)
logger.info("LangGraph orchestrator initialized with dynamic routing")
document_processor = DocumentProcessor()
chunking_strategy = ChunkingStrategy()
embedding_service = EmbeddingService()


# Pydantic Models
class QueryRequest(BaseModel):
    """Query request model"""
    content: str = Field(..., description="Query content")
    type: str = Field(default="query", description="Input type: query, ticket, chat, alert")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class QueryResponse(BaseModel):
    """Query response model"""
    query_id: str
    response: Dict[str, Any]
    execution_time_ms: float
    agents_executed: int


class DocumentUploadResponse(BaseModel):
    """Document upload response"""
    document_id: str
    filename: str
    status: str
    total_chunks: int


class SessionCreate(BaseModel):
    """Session creation model"""
    user_id: str


class SessionResponse(BaseModel):
    """Session response model"""
    session_id: str
    started_at: str


# Startup/Shutdown Events
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting application...")
    
    try:
        # Connect to Redis
        await redis_client.connect()
        
        # Connect to vector store
        vector_store.connect()
        
        # Create database tables
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        logger.info("Application started successfully")
        
    except Exception as e:
        logger.error(f"Startup failed: {str(e)}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down application...")
    
    try:
        await redis_client.disconnect()
        logger.info("Application shut down successfully")
    except Exception as e:
        logger.error(f"Shutdown error: {str(e)}")


# Health Check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }


# Session Management
@app.post("/api/sessions", response_model=SessionResponse)
async def create_session(
    session_data: SessionCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new session"""
    try:
        # Parse user_id - if it's not a UUID, create or get a test user
        try:
            user_uuid = uuid.UUID(session_data.user_id)
        except (ValueError, AttributeError):
            # Check if test user already exists
            from sqlalchemy import select
            result = await db.execute(
                select(User).where(User.username == f"testuser_{session_data.user_id}")
            )
            existing_user = result.scalar_one_or_none()
            
            if existing_user:
                user_uuid = existing_user.id
                logger.info(f"Using existing test user: {user_uuid}")
            else:
                # Create a new test user
                user_uuid = uuid.uuid4()
                test_user = User(
                    id=user_uuid,
                    username=f"testuser_{session_data.user_id}",
                    email=f"{session_data.user_id}@test.com",
                    hashed_password="test_hash_not_for_production",
                    is_active=True
                )
                db.add(test_user)
                await db.flush()  # Ensure user is created before session
                logger.info(f"Created test user: {user_uuid}")
        
        session = DBSession(
            user_id=user_uuid,
            session_token=str(uuid.uuid4()),
            is_active=True
        )
        
        db.add(session)
        await db.commit()
        await db.refresh(session)
        
        logger.info(f"Created session: {session.id}")
        
        return SessionResponse(
            session_id=str(session.id),
            started_at=session.started_at.isoformat()
        )
        
    except Exception as e:
        logger.error(f"Failed to create session: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Query Processing
@app.post("/api/query", response_model=QueryResponse)
async def process_query(
    query: QueryRequest,
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Process a query through the agent system"""
    try:
        # Validate session
        session = await db.get(DBSession, uuid.UUID(session_id))
        if not session or not session.is_active:
            raise HTTPException(status_code=404, detail="Session not found or inactive")
        
        # Process query
        result = await orchestrator.process_query(
            query_data=query.dict(),
            session_id=session_id,
            user_id=str(session.user_id),
            db=db
        )
        
        return QueryResponse(**result)
        
    except AgentSystemException as e:
        logger.error(f"Agent system error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Query processing error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# WebSocket for Streaming
@app.websocket("/ws/query/{session_id}")
async def websocket_query(
    websocket: WebSocket,
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """WebSocket endpoint for streaming agent execution"""
    await websocket.accept()
    
    try:
        # Validate session
        session = await db.get(DBSession, uuid.UUID(session_id))
        if not session or not session.is_active:
            await websocket.send_json({"error": "Invalid session"})
            await websocket.close()
            return
        
        logger.info(f"WebSocket connected for session: {session_id}")
        
        while True:
            # Receive query
            data = await websocket.receive_json()
            
            if data.get('type') == 'query':
                # Stream callback
                async def stream_callback(update: Dict[str, Any]):
                    await websocket.send_json(update)
                
                # Process query with streaming
                result = await orchestrator.process_query(
                    query_data=data,
                    session_id=session_id,
                    user_id=str(session.user_id),
                    db=db,
                    stream_callback=stream_callback
                )
                
                # Send final result
                await websocket.send_json({
                    'type': 'final_response',
                    'data': result
                })
    
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for session: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        await websocket.send_json({"error": str(e)})
        await websocket.close()


# Reasoning agent test endpoint (sample data)
@app.post("/api/agents/reasoning/test")
async def test_reasoning_agent(
    body: Optional[ReasoningTestRequest] = None,
    use_dummy: bool = True
):
    """Run ReasoningAgent with sample data and return output."""
    default_input = {
        "text": "I'm not able to see past order",
        "metadata": {"type": "query"}
    }
    default_context = {
        "session_id": "sample-session",
        "query_id": "sample-query",
        "intent": {
            "intent": "order_history_visibility_issue",
            "urgency": "medium",
            "entities": {
                "feature": "order history",
                "platform": "web",
                "error_code": None
            }
        },
        "retrieval": {
            "retrieved_documents": [
                {
                    "id": "doc1",
                    "content": "Order history may be hidden when filters are set to 'Last 30 days'. Clear filters or expand date range.",
                    "metadata": {"source": "kb", "category": "order-history"},
                    "similarity": 0.91
                },
                {
                    "id": "doc2",
                    "content": "Account migration can move past orders to a legacy view. Check the 'Legacy Orders' tab.",
                    "metadata": {"source": "runbook", "category": "account-migration"},
                    "similarity": 0.87
                }
            ]
        },
        "memory": {
            "episodic_memory": [
                {"content": "User reported not seeing orders older than 3 months on the web app."}
            ],
            "semantic_memory": [
                {
                    "concept": "order history visibility",
                    "description": "Orders older than 90 days may require switching to the Legacy Orders view."
                }
            ],
            "working_memory": [{"type": "context", "data": "order history visibility issue"}]
        }
    }
    sample_input = body.sample_input if body and body.sample_input else default_input
    sample_context = body.sample_context if body and body.sample_context else default_context

    if use_dummy:
        class DummyLLMProvider(BaseLLMProvider):
            async def generate(self, prompt: str, system_prompt: Optional[str] = None, **kwargs) -> str:
                return "ok"

            async def generate_json(self, prompt: str, system_prompt: Optional[str] = None, **kwargs) -> Dict[str, Any]:
                return {
                    "key_findings": ["ERR500 seen in payments service"],
                    "correlations": ["payments incident last week"],
                    "root_cause_hypothesis": "payments gateway instability",
                    "recommended_actions": ["check gateway logs"],
                    "confidence": 0.7,
                    "requires_escalation": False,
                    "reasoning": "ok"
                }

            async def generate_stream(self, prompt: str, system_prompt: Optional[str] = None, **kwargs):
                yield "ok"

            async def embed(self, text: str) -> List[float]:
                return [0.0]

            async def embed_batch(self, texts: List[str]) -> List[List[float]]:
                return [[0.0] for _ in texts]

        agent = ReasoningAgent(DummyLLMProvider(api_key="x", model="x"))
    else:
        agent = ReasoningAgent(llm_provider)

    output = await agent._execute(sample_input, sample_context)
    return {
        "sample_input": sample_input,
        "sample_context": sample_context,
        "output": output,
        "note": "Set use_dummy=false to run with real LLM provider"
    }


def _rebuild_orchestrator() -> None:
    """Rebuild LLM provider and orchestrator after provider changes"""
    global llm_provider, orchestrator, embedding_service
    llm_provider = LLMProviderFactory.create_from_config(settings)
    orchestrator = LangGraphOrchestrator(
        llm_provider=llm_provider,
        ragie_service=ragie_service,
        mem0_service=mem0_service
    )
    embedding_service = EmbeddingService()
    logger.info(f"LLM provider switched to {settings.llm_provider}: {type(llm_provider).__name__}")


# Document Management
@app.post("/api/documents", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """Upload and index a document"""
    try:
        # Validate file type
        file_ext = file.filename.split('.')[-1].lower()
        if file_ext not in settings.allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"File type not allowed. Allowed: {settings.allowed_extensions}"
            )
        
        # Save file temporarily
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_ext}") as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # Process document
            doc_data = document_processor.process_document(tmp_path)
            
            # Chunk text
            chunks = chunking_strategy.chunk_text(
                doc_data['text'],
                metadata={
                    'filename': file.filename,
                    'file_type': file_ext
                }
            )
            
            # Generate embeddings
            chunk_texts = [chunk['text'] for chunk in chunks]
            embeddings = await embedding_service.generate_embeddings_batch(chunk_texts)
            
            # Store in vector database
            ids = [f"{doc_data['file_hash']}_{i}" for i in range(len(chunks))]
            metadatas = [
                {
                    'document_id': doc_data['file_hash'],
                    'document_title': file.filename,
                    'chunk_index': chunk['chunk_index'],
                    'total_chunks': chunk['total_chunks'],
                    'file_type': file_ext
                }
                for chunk in chunks
            ]
            
            vector_store.add_documents(
                ids=ids,
                embeddings=embeddings,
                documents=chunk_texts,
                metadatas=metadatas
            )
            
            # Store metadata in database
            doc_record = Document(
                title=file.filename,
                filename=file.filename,
                file_type=file_ext,
                file_size_bytes=doc_data['file_size_bytes'],
                file_hash=doc_data['file_hash'],
                status='indexed',
                total_chunks=len(chunks),
                uploaded_by=None,  # Set from authenticated user
                indexed_at=datetime.now()
            )
            
            db.add(doc_record)
            await db.commit()
            await db.refresh(doc_record)
            
            logger.info(f"Document indexed: {file.filename} ({len(chunks)} chunks)")
            
            return DocumentUploadResponse(
                document_id=str(doc_record.id),
                filename=file.filename,
                status='indexed',
                total_chunks=len(chunks)
            )
            
        finally:
            # Clean up temp file
            os.unlink(tmp_path)
            
    except Exception as e:
        logger.error(f"Document upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/documents")
async def list_documents(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all documents"""
    from sqlalchemy import select
    
    result = await db.execute(
        select(Document)
        .order_by(Document.uploaded_at.desc())
        .offset(skip)
        .limit(limit)
    )
    documents = result.scalars().all()
    
    return {
        'documents': [
            {
                'id': str(doc.id),
                'title': doc.title,
                'filename': doc.filename,
                'file_type': doc.file_type,
                'status': doc.status,
                'total_chunks': doc.total_chunks,
                'uploaded_at': doc.uploaded_at.isoformat() if doc.uploaded_at else None
            }
            for doc in documents
        ],
        'total': len(documents)
    }


@app.delete("/api/documents/{document_id}")
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete a document"""
    try:
        document = await db.get(Document, uuid.UUID(document_id))
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Delete from vector store
        # Get all chunk IDs for this document
        file_hash = document.file_hash
        # In production, query vector store for matching document_id
        
        # Delete from database
        await db.delete(document)
        await db.commit()
        
        logger.info(f"Deleted document: {document_id}")
        
        return {"status": "deleted", "document_id": document_id}
        
    except Exception as e:
        logger.error(f"Document deletion failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Query History
@app.get("/api/queries")
async def list_queries(
    session_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
):
    """List query history"""
    from sqlalchemy import select
    
    query = select(Query).order_by(Query.created_at.desc())
    
    if session_id:
        query = query.where(Query.session_id == uuid.UUID(session_id))
    
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    queries = result.scalars().all()
    
    return {
        'queries': [
            {
                'id': str(q.id),
                'query_text': q.query_text,
                'response_text': q.response_text,
                'intent': q.intent,
                'urgency': q.urgency,
                'execution_time_ms': q.execution_time_ms,
                'created_at': q.created_at.isoformat()
            }
            for q in queries
        ],
        'total': len(queries)
    }


# Statistics
@app.get("/api/stats")
async def get_stats(db: AsyncSession = Depends(get_db)):
    """Get system statistics"""
    from sqlalchemy import select, func
    
    # Count documents
    doc_count = await db.execute(select(func.count(Document.id)))
    total_docs = doc_count.scalar()
    
    # Count queries
    query_count = await db.execute(select(func.count(Query.id)))
    total_queries = query_count.scalar()
    
    # Vector store stats
    vector_count = vector_store.count()
    
    return {
        'total_documents': total_docs,
        'total_queries': total_queries,
        'total_vector_chunks': vector_count,
        'agents_available': 8,
        'timestamp': datetime.now().isoformat()
    }


# Agent Execution Visualization
@app.get("/api/query/{query_id}/graph")
async def get_query_execution_graph(
    query_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get agent execution graph for a specific query"""
    try:
        query_record = await db.get(Query, uuid.UUID(query_id))
        if not query_record:
            raise HTTPException(status_code=404, detail="Query not found")
        
        # Build graph structure from agent_trace
        agent_trace = query_record.agent_trace or []
        
        nodes = []
        edges = []
        
        for i, step in enumerate(agent_trace):
            agent_name = step.get('agent', f'unknown_{i}')
            
            # Create node
            node = {
                'id': f'agent_{i}',
                'label': agent_name,
                'type': 'agent',
                'data': {
                    'execution_time': step.get('execution_time', 'N/A'),
                    'status': step.get('status', 'completed'),
                    'timestamp': step.get('timestamp', ''),
                    'output_summary': str(step.get('output', ''))[:100] + '...' if step.get('output') else 'N/A'
                }
            }
            nodes.append(node)
            
            # Create edge from previous node
            if i > 0:
                edges.append({
                    'source': f'agent_{i-1}',
                    'target': f'agent_{i}',
                    'label': 'next'
                })
        
        return {
            'query_id': query_id,
            'query_text': query_record.query_text,
            'execution_time_ms': query_record.execution_time_ms,
            'graph': {
                'nodes': nodes,
                'edges': edges
            },
            'metadata': {
                'total_agents': len(nodes),
                'intent': query_record.intent,
                'urgency': query_record.urgency,
                'created_at': query_record.created_at.isoformat()
            }
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid query ID format")
    except Exception as e:
        logger.error(f"Error generating execution graph: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/query/{query_id}/trace")
async def get_query_trace(
    query_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get detailed trace for a specific query"""
    try:
        query_record = await db.get(Query, uuid.UUID(query_id))
        if not query_record:
            raise HTTPException(status_code=404, detail="Query not found")
        
        return {
            'query_id': query_id,
            'query_text': query_record.query_text,
            'response_text': query_record.response_text,
            'intent': query_record.intent,
            'urgency': query_record.urgency,
            'execution_time_ms': query_record.execution_time_ms,
            'agent_trace': query_record.agent_trace,
            'entities': query_record.entities,
            'created_at': query_record.created_at.isoformat(),
            'completed_at': query_record.completed_at.isoformat() if query_record.completed_at else None
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid query ID format")
    except Exception as e:
        logger.error(f"Error fetching query trace: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Error handlers
@app.exception_handler(AgentSystemException)
async def agent_exception_handler(request, exc: AgentSystemException):
    return JSONResponse(
        status_code=500,
        content={
            "error": exc.message,
            "error_code": exc.error_code
        }
    )


# Feedback endpoint
class FeedbackRequest(BaseModel):
    rating: str
    comment: Optional[str] = None
    timestamp: str


@app.post("/api/query/{query_id}/feedback")
async def submit_feedback(
    query_id: str,
    feedback: FeedbackRequest,
    db: AsyncSession = Depends(get_db)
):
    """Submit user feedback for a query response"""
    try:
        # Get the query
        query = await db.get(Query, uuid.UUID(query_id))
        if not query:
            raise HTTPException(status_code=404, detail="Query not found")
        
        # Store feedback in metadata
        if not query.metadata:
            query.metadata = {}
        
        query.metadata['feedback'] = {
            'rating': feedback.rating,
            'comment': feedback.comment,
            'timestamp': feedback.timestamp
        }
        
        await db.commit()
        
        logger.info(f"Feedback submitted for query {query_id}: {feedback.rating}")
        
        return {"status": "success", "message": "Feedback submitted successfully"}
    
    except Exception as e:
        logger.error(f"Failed to submit feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_reload,
        workers=settings.api_workers if not settings.api_reload else 1
    )
