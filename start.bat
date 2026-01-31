@echo off
echo Starting Collaborative Agent System...
echo.

REM Check if .env exists
if not exist .env (
    echo Error: .env file not found
    echo Please copy .env.example to .env and configure it
    exit /b 1
)

echo Starting infrastructure services...
docker-compose up -d

echo.
echo Waiting for services to be ready...
timeout /t 10 /nobreak >nul

echo Running database migrations...
alembic upgrade head

echo.
echo System Status:
echo   PostgreSQL: http://localhost:5432
echo   Redis:      http://localhost:6379
echo   ChromaDB:   http://localhost:8001
echo   Elasticsearch: http://localhost:9200
echo   Kibana:     http://localhost:5601
echo   Prometheus: http://localhost:9090
echo   Grafana:    http://localhost:3001

echo.
echo Starting API server...
echo   API will be available at: http://localhost:8000
echo   API Docs: http://localhost:8000/docs
echo.

REM Start the API
python api\main.py
