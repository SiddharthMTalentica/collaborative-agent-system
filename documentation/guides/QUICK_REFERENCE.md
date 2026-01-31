# Quick Reference - Integrations

## 🎯 TL;DR

```bash
# Minimal setup (just works)
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...

# Budget setup (10x cheaper)
LLM_PROVIDER=gemini
GEMINI_API_KEY=AIza-...

# Production setup (all features)
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
ENABLE_LANGSMITH=true
LANGSMITH_API_KEY=ls__...
ENABLE_RAGIE=true
RAGIE_API_KEY=rg_...
ENABLE_MEM0=true
MEM0_API_KEY=mem0_...
```

---

## 📋 Quick Commands

### Switch LLM Provider
```bash
# To OpenAI
sed -i 's/LLM_PROVIDER=.*/LLM_PROVIDER=openai/' .env

# To Gemini
sed -i 's/LLM_PROVIDER=.*/LLM_PROVIDER=gemini/' .env

# Restart
python api/main.py
```

### Enable Services
```bash
# LangSmith
echo "ENABLE_LANGSMITH=true" >> .env
echo "LANGSMITH_API_KEY=your-key" >> .env

# Ragie
echo "ENABLE_RAGIE=true" >> .env
echo "RAGIE_API_KEY=your-key" >> .env

# Mem0
echo "ENABLE_MEM0=true" >> .env
echo "MEM0_API_KEY=your-key" >> .env
```

### Validate
```bash
python scripts/validate_system.py
```

---

## 🔑 API Keys

### Get API Keys

| Service | Signup URL | Free Tier |
|---------|-----------|-----------|
| **OpenAI** | https://platform.openai.com/signup | $5 credit |
| **Gemini** | https://makersuite.google.com/app/apikey | Free quota |
| **LangSmith** | https://smith.langchain.com | 5k traces/mo |
| **Ragie** | https://ragie.ai | Contact sales |
| **Mem0** | https://mem0.ai | Contact sales |

### Set API Keys
```bash
export OPENAI_API_KEY="sk-..."
export GEMINI_API_KEY="AIza..."
export LANGSMITH_API_KEY="ls__..."
export RAGIE_API_KEY="rg_..."
export MEM0_API_KEY="mem0_..."
```

---

## 💰 Cost Comparison

| Provider | Cost per 1M tokens | Cost per query* |
|----------|-------------------|----------------|
| **GPT-4** | $30 (input) / $60 (output) | ~$0.03 |
| **GPT-3.5** | $0.50 / $1.50 | ~$0.002 |
| **Gemini Pro** | $0.25 / $0.50 | ~$0.003 |

\* Assuming ~1000 tokens per query

**Monthly estimate (1000 queries/day):**
- GPT-4: ~$900/month
- GPT-3.5: ~$60/month
- Gemini Pro: ~$90/month

---

## 🚦 Service Status Check

```bash
# Check configuration
python -c "from config import settings; print(f'LLM: {settings.llm_provider}'); print(f'LangSmith: {settings.enable_langsmith}'); print(f'Ragie: {settings.enable_ragie}'); print(f'Mem0: {settings.enable_mem0}')"

# Check API health
curl http://localhost:8000/health

# View logs
tail -f logs/app.log | grep -E "(LLM|LangSmith|Ragie|Mem0)"
```

---

## 🐛 Troubleshooting

### LLM Provider Issues
```bash
# Test OpenAI
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY" | jq '.data[0].id'

# Test Gemini
curl "https://generativelanguage.googleapis.com/v1/models?key=$GEMINI_API_KEY" | jq '.models[0].name'
```

### Service Connection Issues
```bash
# LangSmith
curl https://api.smith.langchain.com/health

# Ragie
curl https://api.ragie.ai/health \
  -H "Authorization: Bearer $RAGIE_API_KEY"

# Mem0 (test via Python)
python -c "from services.mem0_service import Mem0Service; import asyncio; m = Mem0Service('$MEM0_API_KEY', enabled=True); print(asyncio.run(m.health_check()))"
```

---

## 📊 Decision Matrix

### When to Use OpenAI
✅ Need best quality responses
✅ Budget allows ~$0.03/query
✅ Production environment
✅ Complex reasoning required

### When to Use Gemini
✅ Budget constraint (<$0.01/query)
✅ Development/testing
✅ High query volume
✅ Good enough quality

### When to Enable LangSmith
✅ Active development
✅ Debugging complex issues
✅ Production monitoring
✅ Need to track costs
✅ Free tier is enough

### When to Use Ragie
✅ Don't want to manage ChromaDB
✅ Need advanced reranking
✅ Multi-language documents
✅ Scale to millions of documents

### When to Use Mem0
✅ Need intelligent memory
✅ Want personalization
✅ Cross-session context important
✅ Automatic learning desired

---

## 🔄 Migration Paths

### Path 1: Start Simple → Add Monitoring
```
Week 1-2: OpenAI + Self-hosted
Week 3-4: + LangSmith (free tier)
Week 5+:   Evaluate if need Ragie/Mem0
```

### Path 2: Budget First → Scale Up
```
Week 1-2: Gemini + Self-hosted
Week 3-4: Switch to OpenAI for quality
Week 5+:   Add LangSmith + managed services
```

### Path 3: Full Production
```
Day 1: OpenAI + LangSmith + Ragie + Mem0
      Monitor and optimize
```

---

## 📞 Support & Resources

| Resource | Link |
|----------|------|
| **Setup Guide** | [QUICKSTART.md](QUICKSTART.md) |
| **Integration Details** | [INTEGRATIONS.md](INTEGRATIONS.md) |
| **Configuration Examples** | [CONFIG_GUIDE.md](CONFIG_GUIDE.md) |
| **Full Summary** | [INTEGRATION_SUMMARY.md](INTEGRATION_SUMMARY.md) |
| **System Docs** | [README.md](README.md) |

**LangSmith Dashboard:** https://smith.langchain.com  
**Ragie Dashboard:** https://app.ragie.ai  
**Mem0 Dashboard:** https://app.mem0.ai  

---

## ⚡ One-Liners

```bash
# Quick validate
python scripts/validate_system.py

# Check active services
curl -s http://localhost:8000/health | jq

# Switch to Gemini
sed -i 's/openai/gemini/g' .env && python api/main.py

# Enable all services
grep -q "ENABLE_LANGSMITH=true" .env || echo "ENABLE_LANGSMITH=true" >> .env && \
grep -q "ENABLE_RAGIE=true" .env || echo "ENABLE_RAGIE=true" >> .env && \
grep -q "ENABLE_MEM0=true" .env || echo "ENABLE_MEM0=true" >> .env

# Cost estimate (1000 queries/day)
python -c "provider = 'gemini'; cost = 0.003 if provider == 'gemini' else 0.03; print(f'{provider}: ${cost * 1000 * 30:.2f}/month')"
```

---

## 🎓 Learning Resources

1. **Start here:** [QUICKSTART.md](QUICKSTART.md)
2. **Understand options:** [CONFIG_GUIDE.md](CONFIG_GUIDE.md)
3. **Deep dive:** [INTEGRATIONS.md](INTEGRATIONS.md)
4. **Implementation details:** [INTEGRATION_SUMMARY.md](INTEGRATION_SUMMARY.md)

---

## ✅ Checklist

**Before Production:**
- [ ] Choose LLM provider (OpenAI or Gemini)
- [ ] Get necessary API keys
- [ ] Configure .env file
- [ ] Run `python scripts/validate_system.py`
- [ ] Enable LangSmith for monitoring
- [ ] Test with sample queries
- [ ] Check logs and traces
- [ ] Estimate costs
- [ ] Set up alerting
- [ ] Document your configuration

**Good to have:**
- [ ] Ragie for managed RAG
- [ ] Mem0 for intelligent memory
- [ ] Backup API keys
- [ ] Cost tracking dashboard
- [ ] Performance benchmarks

---

**Last updated:** January 30, 2026  
**System version:** 1.0.0 with integrations
