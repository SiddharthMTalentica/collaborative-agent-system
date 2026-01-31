# Collaborative Agent System

A production-ready multi-agent system for support & incident management with RAG, memory, and guardrails.

## Features

✅ **8 Specialized Agents**
- Ingestion Agent - Normalizes inputs
- Planner Agent - Creates execution plans
- Intent Agent - Classifies queries
- Retrieval Agent - RAG-based document search
- Memory Agent - Working/Episodic/Semantic memory
- Reasoning Agent - Correlates and analyzes
- Synthesis Agent - Generates responses
- Guardrails Agent - Safety and quality checks

✅ **Flexible LLM Providers**
- **OpenAI** (GPT-4, GPT-3.5) - Production quality
- **Google Gemini** - Cost-effective alternative
- Easy switching via environment variables

✅ **Optional Integrations**
- **LangSmith** - Tracing, monitoring, debugging
- **Ragie** - Managed RAG with reranking
- **Mem0** - Intelligent memory layer
- All optional, enable as needed

✅ **Multi-Format Document Support**
- PDF, Word, TXT, PowerPoint, Images (OCR)
- Automatic chunking with overlap
- Vector embeddings (OpenAI/Gemini)
- Semantic search

✅ **Memory Systems**
- Working Memory (Redis - short-term)
- Episodic Memory (PostgreSQL/Mem0 - conversations)
- Semantic Memory (PostgreSQL/Mem0 - learned knowledge)

✅ **Real-time Streaming**
- WebSocket support for live agent execution
- Agent-to-agent interaction visibility

✅ **Production-Ready**
- Docker Compose for local development
- Kubernetes manifests for production
- Prometheus metrics
- Structured logging
- Comprehensive error handling

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- OpenAI API key OR Gemini API key

### 1. Clone and Setup

```bash
cd "c:\Users\ShailendraMurmu\Documents\Credila\Hackthn"

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy example env file
cp .env.example .env

# Edit .env and configure:

# Option 1: Use OpenAI (default)
LLM_PROVIDER=openai
OPENAI_API_KEY=your-openai-key-here

# Option 2: Use Gemini (cost-effective)
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-gemini-key-here

# Optional integrations (all disabled by default)
ENABLE_LANGSMITH=false  # Set to true for tracing
ENABLE_RAGIE=false      # Set to true for managed RAG
ENABLE_MEM0=false       # Set to true for intelligent memory
```

**See [CONFIG_GUIDE.md](CONFIG_GUIDE.md) for configuration examples.**

### 3. Start Infrastructure

```bash
# Start all services (PostgreSQL, Redis, ChromaDB, Elasticsearch, etc.)
docker-compose up -d

# Wait for services to be ready (check with)
docker-compose ps
```

### 4. Initialize Database

```bash
# Run migrations
alembic upgrade head

# Verify database
psql -U user -d agentdb -h localhost -c "\dt"
```

### 5. Start API Server

```bash
# Development mode
python api/main.py

# Or using uvicorn directly
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at: `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

### 6. Generate Test Data (Optional)

```bash
# Generate 100+ test documents
python scripts/generate_test_documents.py

# Index documents
python scripts/index_test_documents.py
```

## API Usage

### Create a Session

```bash
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"user_id": "user-123"}'
```

Response:
```json
{
  "session_id": "abc-123-def-456",
  "started_at": "2026-01-30T10:00:00"
}
```

### Process a Query

```bash
curl -X POST http://localhost:8000/api/query?session_id=abc-123-def-456 \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Database connection timeout error in payment service",
    "type": "ticket"
  }'
```

Response:
```json
{
  "query_id": "query-789",
  "response": {
    "text": "Based on your query about database connection timeout...",
    "approved": true
  },
  "execution_time_ms": 3542.5,
  "agents_executed": 8
}
```

### Upload a Document

```bash
curl -X POST http://localhost:8000/api/documents \
  -F "file=@troubleshooting_guide.pdf"
```

### WebSocket Streaming

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/query/abc-123-def-456');

ws.onopen = () => {
  ws.send(JSON.stringify({
    type: 'query',
    content: 'How to restart the payment service?'
  }));
};

ws.onmessage = (event) => {
  const update = JSON.parse(event.data);
  console.log(`Agent ${update.agent}: ${update.status}`);
  
  if (update.agent === 'complete') {
    console.log('Final response:', update.data.response);
  }
};
```

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        API Layer (FastAPI)                       │
│                    REST + WebSocket Endpoints                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Agent Orchestrator                           │
│              Coordinates Multi-Agent Workflow                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        ▼                    ▼                    ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Ingestion   │───▶│   Planner    │───▶│    Intent    │
│    Agent     │    │    Agent     │    │    Agent     │
└──────────────┘    └──────────────┘    └──────────────┘
                                                 │
        ┌────────────────────────────────────────┤
        ▼                    ▼                    ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Retrieval   │    │    Memory    │    │  Reasoning   │
│    Agent     │    │    Agent     │    │    Agent     │
└──────────────┘    └──────────────┘    └──────────────┘
                                                 │
        ┌────────────────────────────────────────┤
        ▼                                        ▼
┌──────────────┐                        ┌──────────────┐
│  Synthesis   │───────────────────────▶│ Guardrails   │
│    Agent     │                        │    Agent     │
└──────────────┘                        └──────────────┘
                                                 │
                                                 ▼
                                        ┌──────────────┐
                                        │   Response   │
                                        └──────────────┘
```

## Project Structure

```
.
├── agents/                 # All 8 specialized agents
│   ├── base_agent.py      # Base agent interface
│   ├── ingestion_agent.py
│   ├── planner_agent.py
│   ├── intent_agent.py
│   ├── retrieval_agent.py
│   ├── memory_agent.py
│   ├── reasoning_agent.py
│   ├── synthesis_agent.py
│   └── guardrails_agent.py
│
├── api/                   # FastAPI application
│   └── main.py           # REST + WebSocket endpoints
│
├── components/            # Reusable components
│   ├── rag/              # Document processing, chunking
│   ├── memory/           # Memory managers
│   └── guardrails/       # Safety filters
│
├── services/              # External service clients
│   ├── redis_client.py
│   ├── vector_store.py
│   ├── embedding_service.py
│   ├── llm_provider.py      # OpenAI/Gemini abstraction
│   ├── langsmith_service.py # LangSmith tracing (optional)
│   ├── ragie_service.py     # Ragie RAG (optional)
│   └── mem0_service.py      # Mem0 memory (optional)
│
├── database/              # Database models & setup
│   ├── __init__.py       # SQLAlchemy config
│   └── models.py         # 8 database models
│
├── utils/                 # Utilities
│   ├── logging_config.py
│   └── exceptions.py
│
├── scripts/               # Utility scripts
│   ├── generate_test_documents.py
│   └── index_test_documents.py
│
├── alembic/              # Database migrations
│   └── versions/
│
├── config.py             # Configuration management
├── orchestrator.py       # Multi-agent orchestration
├── requirements.txt      # Python dependencies
├── docker-compose.yml    # Local development setup
└── .env.example          # Environment variables template
```

## Technology Stack

- **Framework**: FastAPI 0.109
- **Database**: PostgreSQL 15 with pgvector
- **Cache**: Redis 7
- **Vector Store**: ChromaDB 0.4.22
- **LLM**: OpenAI GPT-4
- **Embeddings**: OpenAI text-embedding-3-small
- **Search**: Elasticsearch 8.11
- **Monitoring**: Prometheus + Grafana
- **Container**: Docker + Docker Compose

## Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-cov

# Run all tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=. --cov-report=html
```

### Code Quality

```bash
# Format code
black .

# Lint
flake8 .

# Type checking
mypy .
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Integrations

The system supports multiple optional integrations that can be enabled via environment variables.

### LLM Providers

**OpenAI (Default)**
```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-4
```

**Google Gemini (Cost-Effective)**
```bash
LLM_PROVIDER=gemini
GEMINI_API_KEY=AIza-your-key-here
GEMINI_MODEL=gemini-pro
```

Switch between providers anytime by changing `LLM_PROVIDER` and restarting.

### Optional Services

**LangSmith - Tracing & Monitoring**
```bash
ENABLE_LANGSMITH=true
LANGSMITH_API_KEY=ls__your-key-here
LANGSMITH_PROJECT=my-agent-system
```
- Full observability of agent execution
- LLM call tracking
- Performance analytics
- Free tier: 5k traces/month

**Ragie - Managed RAG**
```bash
ENABLE_RAGIE=true
RAGIE_API_KEY=rg_your-key-here
```
- Automatic document processing
- Built-in reranking
- Hybrid search
- Alternative to self-hosted ChromaDB

**Mem0 - Intelligent Memory**
```bash
ENABLE_MEM0=true
MEM0_API_KEY=mem0_your-key-here
```
- Automatic information extraction
- Personalized context
- Cross-session learning
- Alternative to PostgreSQL memory

**📚 Full Documentation:**
- [INTEGRATIONS.md](INTEGRATIONS.md) - Detailed integration guide
- [CONFIG_GUIDE.md](CONFIG_GUIDE.md) - Configuration examples

## Production Deployment

### Docker Build

```bash
# Build API image
docker build -t agent-system-api:latest -f Dockerfile.api .

# Build worker image (if needed)
docker build -t agent-system-worker:latest -f Dockerfile.worker .
```

### Kubernetes Deployment

```bash
# Apply manifests
kubectl apply -f kubernetes/

# Check status
kubectl get pods -n agent-system-prod

# View logs
kubectl logs -f deployment/api-gateway -n agent-system-prod
```

## Monitoring

### Metrics

Access Prometheus metrics at: `http://localhost:8000/metrics`

Key metrics:
- `http_requests_total` - Total HTTP requests
- `http_request_duration_seconds` - Request duration
- `agent_execution_duration_seconds` - Agent execution time
- `vector_search_duration_seconds` - Vector search time

### Dashboards

- Grafana: `http://localhost:3001` (admin/admin)
- Kibana: `http://localhost:5601`
- Prometheus: `http://localhost:9090`

## Troubleshooting

### Services not starting

```bash
# Check Docker services
docker-compose ps

# View logs
docker-compose logs postgres
docker-compose logs redis
docker-compose logs chromadb

# Restart services
docker-compose restart
```

### Database connection issues

```bash
# Test connection
psql -U user -d agentdb -h localhost

# Check PostgreSQL logs
docker-compose logs postgres

# Verify pgvector extension
psql -U user -d agentdb -h localhost -c "SELECT * FROM pg_extension WHERE extname='vector';"
```

### Vector store issues

```bash
# Check ChromaDB
curl http://localhost:8001/api/v1/heartbeat

# View collection
python -c "
import chromadb
client = chromadb.HttpClient(host='localhost', port=8001)
collection = client.get_collection('document_chunks')
print(f'Documents: {collection.count()}')
"
```

## Configuration

Key environment variables:

```bash
# API Settings
API_HOST=0.0.0.0
API_PORT=8000

# Database
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=agentdb

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# ChromaDB
CHROMA_HOST=localhost
CHROMA_PORT=8001
```

## License

MIT License

## Support

For issues and questions:
- GitHub Issues: [Create an issue]
- Documentation: `/docs` folder
- API Docs: `http://localhost:8000/docs`

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

---

**Built with ❤️ using FastAPI, OpenAI, and modern Python**
