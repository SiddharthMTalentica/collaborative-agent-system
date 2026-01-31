# 🚀 Quick Start Guide

## Prerequisites Checklist

- [ ] Python 3.11+ installed
- [ ] Docker Desktop running
- [ ] OpenAI API key ready
- [ ] 8GB+ RAM available

## Setup (5 Minutes)

### Step 1: Environment Setup

```bash
# Navigate to project
cd "c:\Users\ShailendraMurmu\Documents\Credila\Hackthn"

# Create virtual environment (if not exists)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Configure Environment

```bash
# Copy environment template
copy .env.example .env

# Edit .env file and add your OpenAI API key
# Required: OPENAI_API_KEY=sk-your-key-here
```

**Minimum Required Configuration:**
```env
OPENAI_API_KEY=sk-your-actual-api-key-here
DATABASE_PASSWORD=password
SECRET_KEY=your-secret-key-change-in-production
```

### Step 3: Start Infrastructure

```bash
# Start all services
docker-compose up -d

# Verify services are running
docker-compose ps

# Expected output: All services should show "Up"
# - agent-postgres
# - agent-redis
# - agent-chromadb
# - agent-elasticsearch
# - agent-kibana
# - agent-prometheus
# - agent-grafana
```

Wait ~30 seconds for all services to initialize.

### Step 4: Initialize Database

```bash
# Run database migrations
alembic upgrade head

# You should see:
# INFO [alembic.runtime.migration] Running upgrade -> xxxxx, initial
```

### Step 5: Validate System

```bash
# Run system validation
python scripts/validate_system.py

# Expected output:
# ✅ Database connection successful
# ✅ Redis connection successful
# ✅ Vector store connection successful
# ✅ OpenAI API key configured
# ✅ All 8 agents initialized successfully
# ✅ Orchestrator initialized successfully
```

### Step 6: Start API Server

```bash
# Option 1: Using startup script (recommended)
start.bat  # Windows
./start.sh # Linux/Mac

# Option 2: Direct Python
python api/main.py

# You should see:
# INFO:     Started server process
# INFO:     Uvicorn running on http://0.0.0.0:8000
```

## Verify Installation

### Test 1: Health Check

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2026-01-30T...",
  "version": "1.0.0"
}
```

### Test 2: API Documentation

Open in browser: http://localhost:8000/docs

You should see the Swagger UI with all endpoints.

### Test 3: Create Session

```bash
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d "{\"user_id\": \"test-user\"}"
```

Expected response:
```json
{
  "session_id": "uuid-here",
  "started_at": "2026-01-30T..."
}
```

### Test 4: Process Query

```bash
# Replace SESSION_ID with the ID from previous step
curl -X POST "http://localhost:8000/api/query?session_id=SESSION_ID" \
  -H "Content-Type: application/json" \
  -d "{
    \"content\": \"How do I restart a database service?\",
    \"type\": \"query\"
  }"
```

Expected response:
```json
{
  "query_id": "uuid-here",
  "response": {
    "text": "To restart a database service...",
    "approved": true
  },
  "execution_time_ms": 3542.5,
  "agents_executed": 8
}
```

## Access Points

Once running, you can access:

| Service | URL | Credentials |
|---------|-----|-------------|
| API Server | http://localhost:8000 | - |
| API Docs | http://localhost:8000/docs | - |
| PostgreSQL | localhost:5432 | user / password |
| Redis | localhost:6379 | - |
| ChromaDB | http://localhost:8001 | - |
| Elasticsearch | http://localhost:9200 | - |
| Kibana | http://localhost:5601 | - |
| Prometheus | http://localhost:9090 | - |
| Grafana | http://localhost:3001 | admin / admin |

## Common Issues & Solutions

### Issue: "OpenAI API key not configured"
**Solution:** Edit `.env` file and add your OpenAI API key:
```env
OPENAI_API_KEY=sk-your-actual-key-here
```

### Issue: "Docker is not running"
**Solution:** Start Docker Desktop application

### Issue: "Port already in use"
**Solution:** Stop conflicting services or change ports in `docker-compose.yml`

### Issue: "Database connection failed"
**Solution:** 
```bash
# Restart PostgreSQL container
docker-compose restart postgres

# Check logs
docker-compose logs postgres
```

### Issue: "pip install fails"
**Solution:**
```bash
# Upgrade pip first
python -m pip install --upgrade pip

# Install with verbose output
pip install -r requirements.txt -v
```

### Issue: "Alembic migration fails"
**Solution:**
```bash
# Check database is running
docker-compose ps postgres

# Reset and retry
alembic downgrade base
alembic upgrade head
```

## Stopping the System

```bash
# Stop API server (Ctrl+C in terminal)

# Stop infrastructure
docker-compose down

# To also remove volumes (caution: deletes data)
docker-compose down -v
```

## Next Steps

1. **Upload Documents**: Use `/api/documents` endpoint to index your docs
2. **Try WebSocket**: Connect to `ws://localhost:8000/ws/query/{session_id}`
3. **View Metrics**: Check Grafana dashboards at http://localhost:3001
4. **Explore API**: Try all endpoints in Swagger UI
5. **Check Logs**: View structured logs in `logs/app.log`

## Development Workflow

```bash
# Make code changes...

# Run validation
python scripts/validate_system.py

# Restart API (will auto-reload in dev mode)
python api/main.py

# View logs
tail -f logs/app.log
```

## Getting Help

- **API Issues**: Check http://localhost:8000/docs
- **Service Status**: Run `docker-compose ps`
- **Logs**: Run `docker-compose logs SERVICE_NAME`
- **Validation**: Run `python scripts/validate_system.py`

---

**You're all set! The system is production-ready.** 🎉
