# Quick Configuration Guide

This guide shows common configuration scenarios for different use cases.

---

## 🚀 Quick Start (Minimal Setup)

**For:** First-time users, development

```bash
# .env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here

# All optional services disabled
ENABLE_LANGSMITH=false
ENABLE_RAGIE=false
ENABLE_MEM0=false
```

**What you get:**
- OpenAI GPT-4 for LLM
- ChromaDB for vector storage (self-hosted)
- PostgreSQL for memory (self-hosted)
- Redis for caching (self-hosted)

**Cost:** ~$0.03 per query (OpenAI API only)

---

## 💰 Cost-Optimized Setup

**For:** Budget-conscious projects, testing

```bash
# .env
LLM_PROVIDER=gemini
GEMINI_API_KEY=AIza-your-key-here
GEMINI_MODEL=gemini-pro

ENABLE_LANGSMITH=false
ENABLE_RAGIE=false
ENABLE_MEM0=false
```

**What you get:**
- Google Gemini (10x cheaper than GPT-4)
- All infrastructure self-hosted

**Cost:** ~$0.003 per query (Gemini API only)

---

## 🔍 Development with Monitoring

**For:** Active development, debugging

```bash
# .env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here

# Enable tracing for debugging
ENABLE_LANGSMITH=true
LANGSMITH_API_KEY=ls__your-key-here
LANGSMITH_PROJECT=my-dev-project

ENABLE_RAGIE=false
ENABLE_MEM0=false
```

**What you get:**
- OpenAI GPT-4
- LangSmith tracing (free tier: 5k traces/month)
- Full observability and debugging

**Cost:** ~$0.03 per query + free LangSmith

---

## 🏢 Production Setup (Managed Services)

**For:** Production deployment, scale

```bash
# .env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-4

# Enable all monitoring and managed services
ENABLE_LANGSMITH=true
LANGSMITH_API_KEY=ls__your-key-here
LANGSMITH_PROJECT=prod-agent-system

ENABLE_RAGIE=true
RAGIE_API_KEY=rg_your-key-here

ENABLE_MEM0=true
MEM0_API_KEY=mem0_your-key-here
```

**What you get:**
- OpenAI GPT-4 (best quality)
- LangSmith (full observability)
- Ragie (managed RAG with reranking)
- Mem0 (intelligent memory)
- Minimal infrastructure to manage

**Cost:** ~$0.05-0.10 per query (all services)

---

## 🏠 Self-Hosted Production

**For:** On-premise, data privacy, full control

```bash
# .env
LLM_PROVIDER=openai  # Or deploy your own LLM
OPENAI_API_KEY=sk-your-key-here

# All infrastructure self-hosted
ENABLE_LANGSMITH=false
ENABLE_RAGIE=false
ENABLE_MEM0=false

# Local services
DATABASE_HOST=10.0.1.50
REDIS_HOST=10.0.1.51
CHROMA_HOST=10.0.1.52
ELASTICSEARCH_HOST=10.0.1.53
```

**What you get:**
- Complete control
- Data stays on-premise
- No external dependencies (except LLM)

**Cost:** Infrastructure + ~$0.03 per query

---

## 🧪 Testing Both LLM Providers

**For:** Comparing OpenAI vs Gemini

### Test OpenAI

```bash
# .env.openai
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-4
```

```bash
cp .env.openai .env
python api/main.py
# Run tests
```

### Test Gemini

```bash
# .env.gemini
LLM_PROVIDER=gemini
GEMINI_API_KEY=AIza-your-key-here
GEMINI_MODEL=gemini-pro
```

```bash
cp .env.gemini .env
python api/main.py
# Run tests
```

---

## 📊 A/B Testing Configuration

**For:** Comparing different setups

```bash
# Terminal 1: OpenAI + Full Services
export LLM_PROVIDER=openai
export ENABLE_LANGSMITH=true
export ENABLE_RAGIE=true
export ENABLE_MEM0=true
python api/main.py --port 8000

# Terminal 2: Gemini + Self-Hosted
export LLM_PROVIDER=gemini
export ENABLE_LANGSMITH=false
export ENABLE_RAGIE=false
export ENABLE_MEM0=false
python api/main.py --port 8001
```

Compare performance, cost, quality.

---

## 🎯 Recommended Configurations by Stage

### Stage 1: Development (Week 1-2)
```bash
LLM_PROVIDER=gemini  # Cheaper for testing
ENABLE_LANGSMITH=true  # Debug & learn
ENABLE_RAGIE=false
ENABLE_MEM0=false
```

### Stage 2: Testing (Week 3-4)
```bash
LLM_PROVIDER=openai  # Better quality
ENABLE_LANGSMITH=true  # Track issues
ENABLE_RAGIE=false
ENABLE_MEM0=false
```

### Stage 3: Pre-Production (Week 5-6)
```bash
LLM_PROVIDER=openai
ENABLE_LANGSMITH=true  # Full monitoring
ENABLE_RAGIE=true  # Test managed RAG
ENABLE_MEM0=true  # Test intelligent memory
```

### Stage 4: Production
```bash
LLM_PROVIDER=openai
ENABLE_LANGSMITH=true  # Production monitoring
ENABLE_RAGIE=true  # Managed RAG (or keep ChromaDB)
ENABLE_MEM0=true  # Intelligent memory (or keep PostgreSQL)
```

---

## 🔧 Switching Configurations

### Method 1: Environment Variables

```bash
# Quick switch for testing
export LLM_PROVIDER=gemini
python api/main.py
```

### Method 2: Multiple .env Files

```bash
# .env.dev
LLM_PROVIDER=gemini
ENABLE_LANGSMITH=false

# .env.staging
LLM_PROVIDER=openai
ENABLE_LANGSMITH=true

# .env.prod
LLM_PROVIDER=openai
ENABLE_LANGSMITH=true
ENABLE_RAGIE=true
ENABLE_MEM0=true
```

```bash
# Use specific config
cp .env.dev .env && python api/main.py
cp .env.staging .env && python api/main.py
cp .env.prod .env && python api/main.py
```

### Method 3: Docker Compose Profiles

```yaml
# docker-compose.yml
services:
  api:
    environment:
      - LLM_PROVIDER=${LLM_PROVIDER:-openai}
      - ENABLE_LANGSMITH=${ENABLE_LANGSMITH:-false}
```

```bash
# Start with specific profile
LLM_PROVIDER=gemini docker-compose up -d
```

---

## 📝 Configuration Checklist

Before deploying, verify:

```bash
# Run validation
python scripts/validate_system.py

# Check configuration
echo $LLM_PROVIDER
echo $ENABLE_LANGSMITH
echo $ENABLE_RAGIE
echo $ENABLE_MEM0

# Test connectivity
python -c "from config import settings; print(f'LLM: {settings.llm_provider}')"
```

---

## 🆘 Troubleshooting

### Issue: "LLM provider not initialized"

```bash
# Check provider is set
echo $LLM_PROVIDER  # Should be "openai" or "gemini"

# Verify API key
if [ "$LLM_PROVIDER" = "openai" ]; then
  echo $OPENAI_API_KEY | head -c 10
else
  echo $GEMINI_API_KEY | head -c 10
fi
```

### Issue: "Optional service not working"

```bash
# Check if enabled
echo $ENABLE_LANGSMITH  # Should be "true"
echo $ENABLE_RAGIE
echo $ENABLE_MEM0

# Verify API keys if enabled
echo $LANGSMITH_API_KEY | head -c 10
echo $RAGIE_API_KEY | head -c 10
echo $MEM0_API_KEY | head -c 10
```

### Issue: "System validation fails"

```bash
# Run detailed validation
python scripts/validate_system.py

# Check logs
tail -f logs/app.log

# Test individual components
python -c "from services.llm_provider import LLMProviderFactory; from config import settings; provider = LLMProviderFactory.create_from_config(settings); print('OK')"
```

---

## 💡 Tips

1. **Start Simple:** Begin with minimal setup, add services as needed
2. **Use Gemini for Dev:** Save costs during development
3. **Enable LangSmith:** Always use in production for monitoring
4. **Ragie vs ChromaDB:** Ragie is easier, ChromaDB gives more control
5. **Mem0 vs PostgreSQL:** Mem0 is smarter, PostgreSQL is simpler
6. **Test Both Providers:** Compare quality and cost for your use case

---

## 📚 Related Guides

- [INTEGRATIONS.md](INTEGRATIONS.md) - Detailed integration documentation
- [QUICKSTART.md](QUICKSTART.md) - Getting started guide
- [README.md](README.md) - System overview

---

## ⚡ Quick Reference

| Use Case | LLM | LangSmith | Ragie | Mem0 | Cost/Query |
|----------|-----|-----------|-------|------|------------|
| **Development** | Gemini | ❌ | ❌ | ❌ | $0.003 |
| **Dev + Debug** | OpenAI | ✅ | ❌ | ❌ | $0.03 |
| **Cost-Optimized Prod** | Gemini | ✅ | ❌ | ❌ | $0.005 |
| **Quality-First Prod** | OpenAI | ✅ | ✅ | ✅ | $0.08 |
| **Self-Hosted** | OpenAI | ❌ | ❌ | ❌ | $0.03 |

**All setups include:** ChromaDB, PostgreSQL, Redis, Elasticsearch (self-hosted)
