#!/bin/bash

echo "🚀 Starting Collaborative Agent System..."
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found"
    echo "   Please copy .env.example to .env and configure it"
    exit 1
fi

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running"
    echo "   Please start Docker and try again"
    exit 1
fi

echo "📦 Starting infrastructure services..."
docker-compose up -d

echo ""
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check PostgreSQL
echo "🗄️  Checking PostgreSQL..."
until docker-compose exec -T postgres pg_isready -U user -d agentdb > /dev/null 2>&1; do
    echo "   Waiting for PostgreSQL..."
    sleep 2
done
echo "   ✅ PostgreSQL ready"

# Check Redis
echo "📮 Checking Redis..."
until docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; do
    echo "   Waiting for Redis..."
    sleep 2
done
echo "   ✅ Redis ready"

# Check ChromaDB
echo "🔍 Checking ChromaDB..."
until curl -sf http://localhost:8001/api/v1/heartbeat > /dev/null 2>&1; do
    echo "   Waiting for ChromaDB..."
    sleep 2
done
echo "   ✅ ChromaDB ready"

# Run database migrations
echo ""
echo "🔄 Running database migrations..."
alembic upgrade head

# Check if migrations succeeded
if [ $? -eq 0 ]; then
    echo "   ✅ Migrations completed"
else
    echo "   ⚠️  Migration warning (may be expected if already up to date)"
fi

echo ""
echo "📊 System Status:"
echo "   PostgreSQL: http://localhost:5432"
echo "   Redis:      http://localhost:6379"
echo "   ChromaDB:   http://localhost:8001"
echo "   Elasticsearch: http://localhost:9200"
echo "   Kibana:     http://localhost:5601"
echo "   Prometheus: http://localhost:9090"
echo "   Grafana:    http://localhost:3001"

echo ""
echo "🎯 Starting API server..."
echo "   API will be available at: http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""

# Start the API
python api/main.py
