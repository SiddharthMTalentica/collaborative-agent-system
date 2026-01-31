# Deployment & Operations Guide
## Collaborative Agent System

**Document Version:** 1.0  
**Date:** January 30, 2026  
**Project:** Intelligent Support & Incident Co-Pilot  

---

## 1. Overview

This document provides comprehensive guidance for deploying, operating, and maintaining the collaborative agent system in production environments.

---

## 2. Deployment Architecture

### 2.1 Production Environment

```
┌────────────────────────────────────────────────────────────┐
│                     Load Balancer (ALB/NGINX)              │
└────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
┌───────▼────────┐  ┌───────▼────────┐  ┌──────▼─────────┐
│   API Gateway  │  │   API Gateway  │  │  API Gateway   │
│   (FastAPI)    │  │   (FastAPI)    │  │  (FastAPI)     │
│   Container 1  │  │   Container 2  │  │  Container 3   │
└───────┬────────┘  └───────┬────────┘  └──────┬─────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
┌───────▼────────┐  ┌───────▼────────┐  ┌──────▼─────────┐
│ Agent Service  │  │ Agent Service  │  │ Agent Service  │
│   Pod 1        │  │   Pod 2        │  │   Pod 3        │
│  (8 Agents)    │  │  (8 Agents)    │  │  (8 Agents)    │
└───────┬────────┘  └───────┬────────┘  └──────┬─────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            │
        ┌───────────────────┴────────────────────┐
        │                                        │
┌───────▼────────┐              ┌───────────────▼────────┐
│  Vector Store  │              │   PostgreSQL Cluster   │
│   (Chroma)     │              │   Primary + Replica    │
│  Distributed   │              └────────────────────────┘
└────────────────┘                          │
        │                           ┌───────▼────────┐
┌───────▼────────┐                  │  Redis Cluster │
│ Elasticsearch  │                  │   (Cache/Mem)  │
│    Cluster     │                  └────────────────┘
└────────────────┘
```

---

## 3. Infrastructure Requirements

### 3.1 Compute Resources

| Component | CPU | RAM | Storage | Replicas |
|-----------|-----|-----|---------|----------|
| API Gateway | 2 cores | 4 GB | 20 GB | 3 |
| Agent Service | 4 cores | 8 GB | 50 GB | 3 |
| PostgreSQL | 8 cores | 32 GB | 500 GB | 2 (primary + replica) |
| Vector Store | 4 cores | 16 GB | 1 TB | 3 |
| Redis | 2 cores | 8 GB | 50 GB | 3 |
| Elasticsearch | 4 cores | 16 GB | 1 TB | 3 |

### 3.2 Network Requirements

- Bandwidth: 1 Gbps
- Latency: < 10ms between services
- TLS 1.3 for all external connections
- VPC with private subnets for databases

---

## 4. Deployment Steps

### 4.1 Pre-Deployment Checklist

- [ ] All environment variables configured
- [ ] Database migrations tested
- [ ] SSL certificates installed
- [ ] Secrets stored in vault (AWS Secrets Manager / HashiCorp Vault)
- [ ] Monitoring dashboards set up
- [ ] Backup procedures tested
- [ ] Rollback plan documented
- [ ] Load testing completed
- [ ] Security scan passed

### 4.2 Kubernetes Deployment

#### 4.2.1 Namespace Setup

```yaml
# kubernetes/namespace.yaml

apiVersion: v1
kind: Namespace
metadata:
  name: agent-system-prod
  labels:
    environment: production
    app: agent-system
```

#### 4.2.2 ConfigMaps

```yaml
# kubernetes/configmap.yaml

apiVersion: v1
kind: ConfigMap
metadata:
  name: agent-system-config
  namespace: agent-system-prod
data:
  ENVIRONMENT: "production"
  LOG_LEVEL: "INFO"
  VECTOR_STORE_TYPE: "chroma"
  CHUNK_SIZE: "512"
  CHUNK_OVERLAP: "50"
  MAX_RETRIEVAL_RESULTS: "10"
  CONFIDENCE_THRESHOLD: "0.7"
```

#### 4.2.3 Secrets

```yaml
# kubernetes/secrets.yaml (values from vault)

apiVersion: v1
kind: Secret
metadata:
  name: agent-system-secrets
  namespace: agent-system-prod
type: Opaque
stringData:
  DATABASE_URL: "postgresql://user:pass@postgres:5432/agentdb"
  REDIS_URL: "redis://:pass@redis:6379/0"
  OPENAI_API_KEY: "sk-..."
  JWT_SECRET: "..."
```

#### 4.2.4 API Gateway Deployment

```yaml
# kubernetes/api-gateway-deployment.yaml

apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-gateway
  namespace: agent-system-prod
spec:
  replicas: 3
  selector:
    matchLabels:
      app: api-gateway
  template:
    metadata:
      labels:
        app: api-gateway
    spec:
      containers:
      - name: api-gateway
        image: agent-system/api-gateway:1.0.0
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: agent-system-secrets
              key: DATABASE_URL
        envFrom:
        - configMapRef:
            name: agent-system-config
        resources:
          requests:
            cpu: "1000m"
            memory: "2Gi"
          limits:
            cpu: "2000m"
            memory: "4Gi"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: api-gateway-service
  namespace: agent-system-prod
spec:
  selector:
    app: api-gateway
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: ClusterIP
```

#### 4.2.5 Agent Service Deployment

```yaml
# kubernetes/agent-service-deployment.yaml

apiVersion: apps/v1
kind: Deployment
metadata:
  name: agent-service
  namespace: agent-system-prod
spec:
  replicas: 3
  selector:
    matchLabels:
      app: agent-service
  template:
    metadata:
      labels:
        app: agent-service
    spec:
      containers:
      - name: agent-service
        image: agent-system/agent-service:1.0.0
        ports:
        - containerPort: 8001
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: agent-system-secrets
              key: OPENAI_API_KEY
        envFrom:
        - configMapRef:
            name: agent-system-config
        - secretKeyRef:
            name: agent-system-secrets
        resources:
          requests:
            cpu: "2000m"
            memory: "4Gi"
          limits:
            cpu: "4000m"
            memory: "8Gi"
---
apiVersion: v1
kind: Service
metadata:
  name: agent-service
  namespace: agent-system-prod
spec:
  selector:
    app: agent-service
  ports:
  - protocol: TCP
    port: 8001
    targetPort: 8001
  type: ClusterIP
```

#### 4.2.6 Ingress Configuration

```yaml
# kubernetes/ingress.yaml

apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: agent-system-ingress
  namespace: agent-system-prod
  annotations:
    kubernetes.io/ingress.class: "nginx"
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/rate-limit: "100"
spec:
  tls:
  - hosts:
    - api.agent-system.com
    secretName: agent-system-tls
  rules:
  - host: api.agent-system.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: api-gateway-service
            port:
              number: 80
```

### 4.3 Docker Compose (Development/Staging)

```yaml
# docker-compose.yml

version: '3.8'

services:
  api-gateway:
    build:
      context: .
      dockerfile: Dockerfile.api
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@postgres:5432/agentdb
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - postgres
      - redis
      - agent-service
  
  agent-service:
    build:
      context: .
      dockerfile: Dockerfile.agents
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - VECTOR_STORE_URL=http://chroma:8000
    depends_on:
      - chroma
      - postgres
  
  postgres:
    image: postgres:15
    environment:
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
      - POSTGRES_DB=agentdb
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
  
  redis:
    image: redis:7
    command: redis-server --requirepass pass
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
  
  chroma:
    image: chromadb/chroma:latest
    environment:
      - CHROMA_SERVER_AUTH_CREDENTIALS_PROVIDER=chromadb.auth.token.TokenConfigServerAuthCredentialsProvider
      - CHROMA_SERVER_AUTH_TOKEN_TRANSPORT_HEADER=X-Chroma-Token
    volumes:
      - chroma_data:/chroma/chroma
    ports:
      - "8001:8000"
  
  elasticsearch:
    image: elasticsearch:8.11.0
    environment:
      - discovery.type=single-node
      - "ES_JAVA_OPTS=-Xms2g -Xmx2g"
    volumes:
      - es_data:/usr/share/elasticsearch/data
    ports:
      - "9200:9200"

volumes:
  postgres_data:
  redis_data:
  chroma_data:
  es_data:
```

---

## 5. Configuration Management

### 5.1 Environment Variables

```bash
# .env.production

# Application
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
API_VERSION=v1

# Database
DATABASE_URL=postgresql://user:pass@postgres-primary:5432/agentdb
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Redis
REDIS_URL=redis://:pass@redis-cluster:6379/0
REDIS_TTL_WORKING_MEMORY=3600

# Vector Store
VECTOR_STORE_TYPE=chroma
VECTOR_STORE_URL=http://chroma-cluster:8000
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSION=1536

# RAG Configuration
CHUNK_SIZE=512
CHUNK_OVERLAP=50
MAX_RETRIEVAL_RESULTS=10
MIN_SIMILARITY_THRESHOLD=0.7

# LLM
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4-turbo-preview
OPENAI_MAX_TOKENS=2000
OPENAI_TEMPERATURE=0.3

# Guardrails
CONFIDENCE_THRESHOLD=0.7
GUARDRAIL_MODELS=["violence", "self_harm", "sexual", "hate", "jailbreak"]

# Observability
ELASTICSEARCH_URL=http://elasticsearch:9200
TRACE_SAMPLING_RATE=1.0
METRICS_ENABLED=true

# Security
JWT_SECRET=...
JWT_EXPIRATION=3600
CORS_ORIGINS=["https://app.agent-system.com"]

# Performance
MAX_CONCURRENT_REQUESTS=100
REQUEST_TIMEOUT=30
AGENT_EXECUTION_TIMEOUT=120
```

---

## 6. Database Operations

### 6.1 Migration Process

```bash
# Run migrations
alembic upgrade head

# Rollback one version
alembic downgrade -1

# Generate new migration
alembic revision --autogenerate -m "Add new table"
```

### 6.2 Backup Procedures

```bash
#!/bin/bash
# scripts/backup_database.sh

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/postgres"
BACKUP_FILE="$BACKUP_DIR/agentdb_$DATE.sql.gz"

# Create backup
pg_dump -h postgres-primary -U user agentdb | gzip > $BACKUP_FILE

# Upload to S3
aws s3 cp $BACKUP_FILE s3://agent-system-backups/postgres/

# Cleanup old backups (keep 30 days)
find $BACKUP_DIR -name "*.sql.gz" -mtime +30 -delete

echo "Backup completed: $BACKUP_FILE"
```

### 6.3 Restore Procedures

```bash
#!/bin/bash
# scripts/restore_database.sh

BACKUP_FILE=$1

if [ -z "$BACKUP_FILE" ]; then
    echo "Usage: ./restore_database.sh <backup_file>"
    exit 1
fi

# Terminate active connections
psql -h postgres-primary -U user -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='agentdb' AND pid <> pg_backend_pid();"

# Drop and recreate database
psql -h postgres-primary -U user -c "DROP DATABASE IF EXISTS agentdb;"
psql -h postgres-primary -U user -c "CREATE DATABASE agentdb;"

# Restore backup
gunzip -c $BACKUP_FILE | psql -h postgres-primary -U user agentdb

echo "Restore completed from: $BACKUP_FILE"
```

---

## 7. Monitoring & Alerting

### 7.1 Prometheus Metrics

```yaml
# prometheus/prometheus.yml

global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'api-gateway'
    kubernetes_sd_configs:
      - role: pod
        namespaces:
          names:
            - agent-system-prod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_label_app]
        action: keep
        regex: api-gateway
  
  - job_name: 'agent-service'
    kubernetes_sd_configs:
      - role: pod
        namespaces:
          names:
            - agent-system-prod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_label_app]
        action: keep
        regex: agent-service
```

### 7.2 Grafana Dashboards

Key metrics to monitor:

1. **System Health**
   - Request rate (req/s)
   - Error rate (%)
   - Response time (p50, p95, p99)
   - System uptime

2. **Agent Performance**
   - Agent execution time by agent
   - Agent success rate
   - Agent error rate
   - Parallel execution efficiency

3. **RAG Performance**
   - Retrieval latency
   - Embedding generation time
   - Vector search accuracy
   - Cache hit rate

4. **Memory Usage**
   - Working memory operations/s
   - Episodic memory size
   - Semantic memory size
   - Memory query latency

5. **Guardrails**
   - Blocked content count
   - Violation type distribution
   - False positive rate
   - Escalation rate

### 7.3 Alert Rules

```yaml
# prometheus/alert_rules.yml

groups:
  - name: agent-system-alerts
    interval: 30s
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }} over the last 5 minutes"
      
      - alert: SlowResponseTime
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 10
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Slow response time"
          description: "95th percentile response time is {{ $value }}s"
      
      - alert: DatabaseConnectionPoolExhausted
        expr: database_connection_pool_usage > 0.9
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Database connection pool nearly exhausted"
      
      - alert: HighMemoryUsage
        expr: container_memory_usage_bytes / container_spec_memory_limit_bytes > 0.9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage in {{ $labels.container }}"
```

---

## 8. Logging

### 8.1 Structured Logging Format

```python
# utils/logging_config.py

import logging
import json
from datetime import datetime

class StructuredLogger:
    def __init__(self, name):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        
        handler = logging.StreamHandler()
        handler.setFormatter(self.JsonFormatter())
        self.logger.addHandler(handler)
    
    class JsonFormatter(logging.Formatter):
        def format(self, record):
            log_record = {
                "timestamp": datetime.utcnow().isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "module": record.module,
                "function": record.funcName,
                "line": record.lineno
            }
            
            if hasattr(record, 'trace_id'):
                log_record['trace_id'] = record.trace_id
            if hasattr(record, 'query_id'):
                log_record['query_id'] = record.query_id
            
            return json.dumps(log_record)
```

### 8.2 Log Aggregation

```yaml
# filebeat/filebeat.yml

filebeat.inputs:
  - type: container
    paths:
      - '/var/log/containers/*agent-system*.log'
    processors:
      - add_kubernetes_metadata:
          host: ${NODE_NAME}
          matchers:
          - logs_path:
              logs_path: "/var/log/containers/"

output.elasticsearch:
  hosts: ["elasticsearch:9200"]
  index: "agent-system-logs-%{+yyyy.MM.dd}"
```

---

## 9. Security Operations

### 9.1 SSL/TLS Configuration

```nginx
# nginx/ssl.conf

ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256';
ssl_prefer_server_ciphers on;
ssl_session_cache shared:SSL:10m;
ssl_session_timeout 10m;
ssl_stapling on;
ssl_stapling_verify on;

add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-XSS-Protection "1; mode=block" always;
```

### 9.2 Security Scanning

```yaml
# .github/workflows/security-scan.yml

name: Security Scan

on:
  schedule:
    - cron: '0 0 * * 0'  # Weekly
  push:
    branches: [main]

jobs:
  trivy-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run Trivy vulnerability scanner
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: 'agent-system/api-gateway:latest'
          format: 'sarif'
          output: 'trivy-results.sarif'
  
  dependency-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run safety check
        run: |
          pip install safety
          safety check --json > safety-report.json
```

---

## 10. Disaster Recovery

### 10.1 Recovery Time Objectives (RTO)

| Component | RTO | RPO |
|-----------|-----|-----|
| API Gateway | 5 minutes | 0 |
| Agent Service | 10 minutes | 0 |
| PostgreSQL | 30 minutes | 15 minutes |
| Vector Store | 1 hour | 1 hour |
| Redis | 5 minutes | 1 minute |

### 10.2 Disaster Recovery Plan

```markdown
## DR Procedure

### Phase 1: Assessment (0-15 minutes)
1. Identify failure scope
2. Notify stakeholders
3. Activate DR team
4. Begin incident log

### Phase 2: Failover (15-30 minutes)
1. Switch DNS to DR region
2. Restore database from latest backup
3. Deploy services to DR cluster
4. Verify connectivity

### Phase 3: Validation (30-45 minutes)
1. Run health checks
2. Test critical paths
3. Verify data integrity
4. Monitor error rates

### Phase 4: Recovery (45-60 minutes)
1. Resume normal operations
2. Document lessons learned
3. Schedule post-mortem
4. Update runbooks
```

---

## 11. Maintenance Procedures

### 11.1 Regular Maintenance Schedule

| Task | Frequency | Downtime |
|------|-----------|----------|
| Database optimization | Weekly | None |
| Security patches | Monthly | 5 minutes |
| Index rebuilding | Monthly | 10 minutes |
| Log rotation | Daily | None |
| Backup verification | Weekly | None |
| Dependency updates | Quarterly | 30 minutes |

### 11.2 Zero-Downtime Deployment

```bash
#!/bin/bash
# scripts/zero_downtime_deploy.sh

# 1. Deploy new version alongside old
kubectl apply -f kubernetes/api-gateway-deployment-v2.yaml

# 2. Wait for new pods to be ready
kubectl wait --for=condition=ready pod -l version=v2 -n agent-system-prod --timeout=300s

# 3. Gradually shift traffic (canary)
kubectl patch service api-gateway-service -p '{"spec":{"selector":{"version":"v2"}}}'

# 4. Monitor for 10 minutes
sleep 600

# 5. If successful, scale down old version
kubectl scale deployment api-gateway-v1 --replicas=0 -n agent-system-prod

# 6. Delete old deployment after 24 hours
```

---

## 12. Troubleshooting Guide

### 12.1 Common Issues

**Issue: High API latency**
```bash
# Check database connections
kubectl exec -it postgres-0 -- psql -U user -c "SELECT count(*) FROM pg_stat_activity;"

# Check Redis latency
redis-cli --latency

# Check vector store performance
curl http://chroma:8000/api/v1/heartbeat
```

**Issue: Agent failures**
```bash
# Check agent logs
kubectl logs -l app=agent-service -n agent-system-prod --tail=100

# Check resource usage
kubectl top pods -n agent-system-prod

# Restart agent service
kubectl rollout restart deployment/agent-service -n agent-system-prod
```

**Issue: Memory leak**
```bash
# Monitor memory over time
kubectl top pods -n agent-system-prod --watch

# Check for memory leaks in code
python -m memory_profiler agents/reasoning_agent.py

# Force garbage collection
kubectl exec -it agent-service-pod -- python -c "import gc; gc.collect()"
```

---

## 13. Runbooks

### 13.1 Incident Response Runbook

```markdown
# Incident Response Runbook

## Severity Levels
- **P0 (Critical)**: Complete outage, data loss
- **P1 (High)**: Major functionality broken
- **P2 (Medium)**: Degraded performance
- **P3 (Low)**: Minor issues

## P0 Response
1. Page on-call engineer immediately
2. Create incident channel (#incident-YYYY-MM-DD)
3. Assign incident commander
4. Begin status updates every 15 minutes
5. Engage vendor support if needed
6. Document all actions in incident log

## P1 Response
1. Notify team lead
2. Create incident ticket
3. Begin investigation
4. Status updates every hour
5. Escalate to P0 if not resolved in 2 hours
```

---

## 14. Appendix

### 14.1 Useful Commands

```bash
# View pod logs
kubectl logs -f <pod-name> -n agent-system-prod

# Execute command in pod
kubectl exec -it <pod-name> -n agent-system-prod -- /bin/bash

# Port forward for debugging
kubectl port-forward svc/api-gateway-service 8000:80 -n agent-system-prod

# Scale deployment
kubectl scale deployment api-gateway --replicas=5 -n agent-system-prod

# Check deployment status
kubectl rollout status deployment/api-gateway -n agent-system-prod

# View resource usage
kubectl top nodes
kubectl top pods -n agent-system-prod
```

### 14.2 Contact Information

| Role | Name | Contact |
|------|------|---------|
| Team Lead | [Name] | [Email/Phone] |
| DevOps Lead | [Name] | [Email/Phone] |
| On-Call Engineer | [Rotation] | [PagerDuty] |
| Product Owner | [Name] | [Email] |

---

**Document Control:**
- **Created By:** DevOps Team
- **Approved By:** [Pending]
- **Next Review:** [TBD]
