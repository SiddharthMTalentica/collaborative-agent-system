# Task 1.1: Project Setup and Infrastructure Foundation

**Epic:** Foundation Setup  
**Priority:** Critical  
**Estimated Time:** 2-3 days  
**Dependencies:** None  

---

## Objective
Set up the complete project structure, development environment, and foundational infrastructure for the collaborative agent system.

---

## Tasks

### 1.1.1 Project Structure Creation
**Time:** 2 hours

Create the following directory structure:

```
agent-system/
├── agents/                      # Individual agent modules
│   ├── __init__.py
│   ├── ingestion_agent.py
│   ├── planner_agent.py
│   ├── intent_agent.py
│   ├── retrieval_agent.py
│   ├── memory_agent.py
│   ├── reasoning_agent.py
│   ├── synthesis_agent.py
│   └── guardrails_agent.py
├── components/                  # Shared components
│   ├── __init__.py
│   ├── rag/
│   │   ├── __init__.py
│   │   ├── document_processor.py
│   │   ├── chunking.py
│   │   ├── embeddings.py
│   │   └── retriever.py
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── working_memory.py
│   │   ├── episodic_memory.py
│   │   └── semantic_memory.py
│   └── guardrails/
│       ├── __init__.py
│       ├── content_filter.py
│       ├── jailbreak_detector.py
│       └── confidence_evaluator.py
├── orchestrator/                # Agent coordination
│   ├── __init__.py
│   ├── planner.py
│   ├── executor.py
│   └── state_manager.py
├── api/                         # API layer
│   ├── __init__.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── query.py
│   │   ├── documents.py
│   │   ├── memory.py
│   │   ├── observability.py
│   │   └── guardrails.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── requests.py
│   │   └── responses.py
│   └── middleware/
│       ├── __init__.py
│       ├── auth.py
│       └── rate_limit.py
├── database/                    # Database layer
│   ├── __init__.py
│   ├── models.py
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── episodic_memory_repo.py
│   │   ├── semantic_memory_repo.py
│   │   └── query_repo.py
│   └── migrations/
│       └── versions/
├── services/                    # Business logic
│   ├── __init__.py
│   ├── llm_service.py
│   ├── embedding_service.py
│   └── observability_service.py
├── utils/                       # Utilities
│   ├── __init__.py
│   ├── config.py
│   ├── logging_config.py
│   └── exceptions.py
├── tests/                       # Test suite
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   └── performance/
├── scripts/                     # Utility scripts
│   ├── generate_test_documents.py
│   ├── backup_database.sh
│   └── run_tests.sh
├── kubernetes/                  # K8s manifests
│   ├── namespace.yaml
│   ├── configmap.yaml
│   ├── secrets.yaml
│   └── deployments/
├── docs/                        # Documentation (already created)
├── test_data/                   # Test documents
│   ├── pdfs/
│   ├── word/
│   ├── text/
│   ├── pptx/
│   └── images/
├── docker-compose.yml
├── Dockerfile.api
├── Dockerfile.agents
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

**Acceptance Criteria:**
- [ ] All directories created
- [ ] All `__init__.py` files present
- [ ] Project is importable as a Python package

---

### 1.1.2 Python Environment Setup
**Time:** 1 hour

**Create `requirements.txt`:**
```txt
# Core Framework
langgraph==0.0.40
langchain==0.1.0
langchain-openai==0.0.5

# API Framework
fastapi==0.109.0
uvicorn[standard]==0.27.0
websockets==12.0

# Database
psycopg2-binary==2.9.9
sqlalchemy==2.0.25
alembic==1.13.1
redis==5.0.1
pgvector==0.2.4

# Vector Store
chromadb==0.4.22
# OR pinecone-client==3.0.0

# Document Processing
PyPDF2==3.0.1
pdfplumber==0.10.3
python-docx==1.1.0
python-pptx==0.6.23
pytesseract==0.3.10
Pillow==10.2.0

# Embeddings & LLM
openai==1.10.0
tiktoken==0.5.2

# Observability
elasticsearch==8.11.1
prometheus-client==0.19.0

# Utilities
python-dotenv==1.0.0
pydantic==2.5.3
pydantic-settings==2.1.0
httpx==0.26.0
aiohttp==3.9.1

# Auth & Security
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
```

**Create `requirements-dev.txt`:**
```txt
# Testing
pytest==7.4.4
pytest-asyncio==0.23.3
pytest-cov==4.1.0
pytest-mock==3.12.0
faker==22.0.0

# Code Quality
black==23.12.1
pylint==3.0.3
mypy==1.8.0
radon==6.0.1

# Performance Testing
locust==2.20.0

# Documentation
mkdocs==1.5.3
mkdocs-material==9.5.3
```

**Create `pyproject.toml`:**
```toml
[tool.black]
line-length = 100
target-version = ['py311']

[tool.pylint.messages_control]
max-line-length = 100
disable = ["C0111", "C0103"]

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = "-v --cov=. --cov-report=html --cov-report=term"
```

**Acceptance Criteria:**
- [ ] Python 3.11+ installed
- [ ] Virtual environment created
- [ ] All dependencies installed successfully
- [ ] No dependency conflicts

---

### 1.1.3 Environment Configuration
**Time:** 1 hour

**Create `.env.example`:**
```bash
# Application
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
API_VERSION=v1

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/agentdb
DATABASE_POOL_SIZE=10
DATABASE_MAX_OVERFLOW=20

# Redis
REDIS_URL=redis://:pass@localhost:6379/0
REDIS_TTL_WORKING_MEMORY=3600

# Vector Store
VECTOR_STORE_TYPE=chroma
VECTOR_STORE_URL=http://localhost:8001
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSION=1536

# RAG Configuration
CHUNK_SIZE=512
CHUNK_OVERLAP=50
MAX_RETRIEVAL_RESULTS=10
MIN_SIMILARITY_THRESHOLD=0.7

# LLM
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-4-turbo-preview
OPENAI_MAX_TOKENS=2000
OPENAI_TEMPERATURE=0.3

# Guardrails
CONFIDENCE_THRESHOLD=0.7

# Observability
ELASTICSEARCH_URL=http://localhost:9200
TRACE_SAMPLING_RATE=1.0
METRICS_ENABLED=true

# Security
JWT_SECRET=your-secret-key-change-in-production
JWT_EXPIRATION=3600
CORS_ORIGINS=["http://localhost:3000"]

# Performance
MAX_CONCURRENT_REQUESTS=100
REQUEST_TIMEOUT=30
AGENT_EXECUTION_TIMEOUT=120
```

**Create `utils/config.py`:**
```python
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # Application
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "DEBUG"
    API_VERSION: str = "v1"
    
    # Database
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    
    # Redis
    REDIS_URL: str
    REDIS_TTL_WORKING_MEMORY: int = 3600
    
    # Vector Store
    VECTOR_STORE_TYPE: str = "chroma"
    VECTOR_STORE_URL: str
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIMENSION: int = 1536
    
    # RAG
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    MAX_RETRIEVAL_RESULTS: int = 10
    MIN_SIMILARITY_THRESHOLD: float = 0.7
    
    # LLM
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    OPENAI_MAX_TOKENS: int = 2000
    OPENAI_TEMPERATURE: float = 0.3
    
    # Guardrails
    CONFIDENCE_THRESHOLD: float = 0.7
    
    # Security
    JWT_SECRET: str
    JWT_EXPIRATION: int = 3600
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    
    # Performance
    MAX_CONCURRENT_REQUESTS: int = 100
    REQUEST_TIMEOUT: int = 30
    AGENT_EXECUTION_TIMEOUT: int = 120
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
```

**Acceptance Criteria:**
- [ ] `.env` file created from `.env.example`
- [ ] All required environment variables set
- [ ] Configuration loads without errors
- [ ] Settings accessible via `settings` object

---

### 1.1.4 Docker Compose Setup
**Time:** 2 hours

**Create `docker-compose.yml`:**
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15
    container_name: agent-system-postgres
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
      POSTGRES_DB: agentdb
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U user"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7
    container_name: agent-system-redis
    command: redis-server --requirepass pass
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  chroma:
    image: chromadb/chroma:latest
    container_name: agent-system-chroma
    environment:
      CHROMA_SERVER_AUTH_CREDENTIALS_PROVIDER: chromadb.auth.token.TokenConfigServerAuthCredentialsProvider
      CHROMA_SERVER_AUTH_TOKEN_TRANSPORT_HEADER: X-Chroma-Token
    ports:
      - "8001:8000"
    volumes:
      - chroma_data:/chroma/chroma
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/heartbeat"]
      interval: 30s
      timeout: 10s
      retries: 3

  elasticsearch:
    image: elasticsearch:8.11.0
    container_name: agent-system-elasticsearch
    environment:
      - discovery.type=single-node
      - "ES_JAVA_OPTS=-Xms2g -Xmx2g"
      - xpack.security.enabled=false
    ports:
      - "9200:9200"
    volumes:
      - es_data:/usr/share/elasticsearch/data
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:9200/_cluster/health || exit 1"]
      interval: 30s
      timeout: 10s
      retries: 5

volumes:
  postgres_data:
  redis_data:
  chroma_data:
  es_data:

networks:
  default:
    name: agent-system-network
```

**Acceptance Criteria:**
- [ ] All services start successfully
- [ ] Health checks pass for all services
- [ ] Services accessible on specified ports
- [ ] Data persists across container restarts

---

### 1.1.5 Git Repository Setup
**Time:** 30 minutes

**Create `.gitignore`:**
```
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual Environment
venv/
ENV/
env/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# Environment
.env
.env.local
.env.*.local

# Testing
.coverage
htmlcov/
.pytest_cache/
.tox/

# Database
*.db
*.sqlite3

# Logs
*.log
logs/

# OS
.DS_Store
Thumbs.db

# Test Data (large files)
test_data/pdfs/*.pdf
test_data/word/*.docx
test_data/pptx/*.pptx
test_data/images/*.png
test_data/images/*.jpg

# Keep directories
!test_data/pdfs/.gitkeep
!test_data/word/.gitkeep
!test_data/text/.gitkeep
!test_data/pptx/.gitkeep
!test_data/images/.gitkeep

# Kubernetes secrets
kubernetes/secrets.yaml

# Backups
backups/
```

**Initialize Git:**
```bash
git init
git add .
git commit -m "Initial project setup"
git branch -M main
```

**Acceptance Criteria:**
- [ ] Git repository initialized
- [ ] `.gitignore` properly configured
- [ ] Initial commit made
- [ ] Sensitive files excluded

---

### 1.1.6 Logging Configuration
**Time:** 1 hour

**Create `utils/logging_config.py`:**
```python
import logging
import json
import sys
from datetime import datetime
from typing import Any, Dict
from utils.config import settings

class StructuredLogger:
    """Structured JSON logger for production use"""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, settings.LOG_LEVEL))
        
        # Remove existing handlers
        self.logger.handlers = []
        
        # Add console handler with JSON formatter
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(self.JsonFormatter())
        self.logger.addHandler(handler)
    
    class JsonFormatter(logging.Formatter):
        """Format logs as JSON"""
        
        def format(self, record: logging.LogRecord) -> str:
            log_record: Dict[str, Any] = {
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "module": record.module,
                "function": record.funcName,
                "line": record.lineno
            }
            
            # Add extra fields if present
            if hasattr(record, 'trace_id'):
                log_record['trace_id'] = record.trace_id
            if hasattr(record, 'query_id'):
                log_record['query_id'] = record.query_id
            if hasattr(record, 'agent'):
                log_record['agent'] = record.agent
            
            # Add exception info if present
            if record.exc_info:
                log_record['exception'] = self.formatException(record.exc_info)
            
            return json.dumps(log_record)
    
    def get_logger(self) -> logging.Logger:
        """Get the configured logger"""
        return self.logger

def get_logger(name: str) -> logging.Logger:
    """Get or create a structured logger"""
    return StructuredLogger(name).get_logger()
```

**Acceptance Criteria:**
- [ ] Structured JSON logging implemented
- [ ] Log level configurable via environment
- [ ] Extra fields (trace_id, query_id) supported
- [ ] Logs output to stdout for container compatibility

---

### 1.1.7 Exception Handling
**Time:** 1 hour

**Create `utils/exceptions.py`:**
```python
class AgentSystemException(Exception):
    """Base exception for agent system"""
    def __init__(self, message: str, error_code: str = "INTERNAL_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)

class ValidationException(AgentSystemException):
    """Raised when input validation fails"""
    def __init__(self, message: str):
        super().__init__(message, "INVALID_INPUT")

class AgentException(AgentSystemException):
    """Raised when an agent fails"""
    def __init__(self, agent_name: str, message: str):
        self.agent_name = agent_name
        super().__init__(f"Agent {agent_name} failed: {message}", "AGENT_FAILED")

class GuardrailException(AgentSystemException):
    """Raised when content is blocked by guardrails"""
    def __init__(self, violation_type: str, message: str):
        self.violation_type = violation_type
        super().__init__(message, "GUARDRAIL_BLOCKED")

class DatabaseException(AgentSystemException):
    """Raised when database operations fail"""
    def __init__(self, message: str):
        super().__init__(message, "DATABASE_ERROR")

class VectorStoreException(AgentSystemException):
    """Raised when vector store operations fail"""
    def __init__(self, message: str):
        super().__init__(message, "VECTOR_STORE_ERROR")

class LLMException(AgentSystemException):
    """Raised when LLM API calls fail"""
    def __init__(self, message: str):
        super().__init__(message, "LLM_ERROR")

class TimeoutException(AgentSystemException):
    """Raised when operations timeout"""
    def __init__(self, operation: str, timeout: int):
        super().__init__(
            f"Operation '{operation}' timed out after {timeout}s",
            "TIMEOUT_ERROR"
        )
```

**Acceptance Criteria:**
- [ ] Base exception class defined
- [ ] Specific exception types for each component
- [ ] Error codes assigned
- [ ] Exception hierarchy established

---

## Deliverables

1. ✅ Complete project structure
2. ✅ Python environment configured
3. ✅ Docker Compose running all services
4. ✅ Environment configuration setup
5. ✅ Git repository initialized
6. ✅ Logging framework implemented
7. ✅ Exception handling defined

---

## Verification Steps

```bash
# 1. Check project structure
ls -R agent-system/

# 2. Activate virtual environment and install dependencies
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-dev.txt

# 3. Start Docker services
docker-compose up -d

# 4. Verify all services are healthy
docker-compose ps

# 5. Test configuration loading
python -c "from utils.config import settings; print(settings.ENVIRONMENT)"

# 6. Test logging
python -c "from utils.logging_config import get_logger; logger = get_logger('test'); logger.info('Test log')"

# 7. Test exceptions
python -c "from utils.exceptions import ValidationException; raise ValidationException('Test')"
```

---

## Notes

- Ensure all services are running before proceeding to next tasks
- Keep `.env` file secure and never commit it
- Use `requirements-dev.txt` only in development
- Docker Compose is for development; Kubernetes for production

---

## References

- **Document:** 02_Technical_Architecture_Document.md (Section 7.1, 7.2)
- **Document:** 06_Deployment_Operations.md (Section 4.3)
