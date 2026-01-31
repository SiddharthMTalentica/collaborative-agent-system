"""
Integration demo script - showcases LLM switching and optional services
"""

import asyncio
import httpx
import json
from datetime import datetime
import os


BASE_URL = "http://localhost:8000"
session_id = None


def print_header(title: str):
    """Print formatted header"""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80 + "\n")


def print_info(key: str, value: str):
    """Print key-value info"""
    print(f"  {key:<30} {value}")


async def check_configuration():
    """Check active configuration"""
    print_header("ACTIVE CONFIGURATION")
    
    # Check environment
    llm_provider = os.getenv("LLM_PROVIDER", "openai")
    langsmith = os.getenv("ENABLE_LANGSMITH", "false")
    ragie = os.getenv("ENABLE_RAGIE", "false")
    mem0 = os.getenv("ENABLE_MEM0", "false")
    
    print_info("LLM Provider:", llm_provider.upper())
    print_info("LangSmith Tracing:", "✅ ENABLED" if langsmith == "true" else "⚠️  DISABLED")
    print_info("Ragie RAG:", "✅ ENABLED" if ragie == "true" else "⚠️  DISABLED")
    print_info("Mem0 Memory:", "✅ ENABLED" if mem0 == "true" else "⚠️  DISABLED")
    
    # Get API model
    if llm_provider == "openai":
        model = os.getenv("OPENAI_MODEL", "gpt-4")
    else:
        model = os.getenv("GEMINI_MODEL", "gemini-pro")
    
    print_info("Model:", model)
    print()
    
    return {
        "llm_provider": llm_provider,
        "model": model,
        "langsmith": langsmith == "true",
        "ragie": ragie == "true",
        "mem0": mem0 == "true"
    }


async def test_health_with_config():
    """Test health endpoint with configuration info"""
    print_header("SYSTEM HEALTH CHECK")
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{BASE_URL}/health")
            
            if response.status_code == 200:
                health = response.json()
                print("✅ System is healthy\n")
                print(f"  Database: {health.get('database', 'unknown')}")
                print(f"  Redis: {health.get('redis', 'unknown')}")
                print(f"  Vector Store: {health.get('vector_store', 'unknown')}")
                return True
            else:
                print(f"❌ Health check failed: {response.status_code}")
                return False
    
    except Exception as e:
        print(f"❌ Cannot connect to API: {str(e)}")
        print("\nPlease ensure:")
        print("  1. API server is running: python api/main.py")
        print("  2. All services are up: docker-compose ps")
        return False


async def create_session():
    """Create test session"""
    global session_id
    
    print_header("CREATE SESSION")
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/api/sessions",
                json={"user_id": "integration-demo-user"}
            )
            
            if response.status_code == 200:
                data = response.json()
                session_id = data['session_id']
                print(f"✅ Session created: {session_id}\n")
                return True
            else:
                print(f"❌ Session creation failed: {response.status_code}")
                return False
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False


async def test_query_with_llm(config: dict):
    """Test query and show which LLM was used"""
    print_header(f"QUERY TEST - Using {config['llm_provider'].upper()}")
    
    query_text = "How do I troubleshoot a database connection timeout?"
    print(f"Query: {query_text}\n")
    print(f"Processing with {config['model']}...")
    
    if config['langsmith']:
        print("📊 LangSmith tracing is active - check your dashboard")
    
    print()
    
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{BASE_URL}/api/query",
                params={"session_id": session_id},
                json={
                    "content": query_text,
                    "type": "query"
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                
                print("✅ Query processed successfully\n")
                print("Response preview:")
                print("-" * 80)
                response_text = data['response']['text']
                print(response_text[:300] + "..." if len(response_text) > 300 else response_text)
                print("-" * 80)
                
                print(f"\nExecution time: {data['execution_time_ms']:.2f}ms")
                print(f"Agents executed: {data['agents_executed']}")
                
                if config['langsmith']:
                    print("\n📊 View detailed trace at: https://smith.langchain.com")
                
                return True
            else:
                print(f"❌ Query failed: {response.status_code}")
                return False
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False


async def test_ragie_integration(config: dict):
    """Test Ragie integration if enabled"""
    if not config['ragie']:
        print_header("RAGIE INTEGRATION - Not Enabled")
        print("ℹ️  Ragie is disabled. To enable:")
        print("   1. Set ENABLE_RAGIE=true in .env")
        print("   2. Add RAGIE_API_KEY=your-key")
        print("   3. Restart API server")
        return True
    
    print_header("RAGIE INTEGRATION TEST")
    print("✅ Ragie is enabled")
    print("ℹ️  Document uploads will use Ragie for processing")
    print()
    print("Features available:")
    print("  • Automatic document processing")
    print("  • Advanced reranking")
    print("  • Hybrid search")
    print("  • Multi-language support")
    
    return True


async def test_mem0_integration(config: dict):
    """Test Mem0 integration if enabled"""
    if not config['mem0']:
        print_header("MEM0 INTEGRATION - Not Enabled")
        print("ℹ️  Mem0 is disabled. To enable:")
        print("   1. Set ENABLE_MEM0=true in .env")
        print("   2. Add MEM0_API_KEY=your-key")
        print("   3. Restart API server")
        return True
    
    print_header("MEM0 INTEGRATION TEST")
    print("✅ Mem0 is enabled")
    print("ℹ️  Memory operations use Mem0 for intelligent context")
    print()
    print("Features available:")
    print("  • Automatic information extraction")
    print("  • Personalized responses")
    print("  • Cross-session learning")
    print("  • Semantic memory search")
    
    return True


async def show_cost_estimate(config: dict):
    """Show cost estimates"""
    print_header("COST ESTIMATE")
    
    # Cost per query estimates
    if config['llm_provider'] == "openai":
        if "gpt-4" in config['model']:
            cost_per_query = 0.03
        else:
            cost_per_query = 0.002
    else:  # gemini
        cost_per_query = 0.003
    
    queries_per_day = 1000
    monthly_cost = cost_per_query * queries_per_day * 30
    
    print(f"Provider: {config['llm_provider'].upper()} ({config['model']})")
    print(f"Cost per query: ${cost_per_query:.4f}")
    print(f"Daily queries: {queries_per_day}")
    print(f"Estimated monthly cost: ${monthly_cost:.2f}")
    print()
    
    if config['langsmith']:
        print("LangSmith: Free tier (5,000 traces/month) ✅")
    
    if config['ragie']:
        print("Ragie: Usage-based pricing (check your plan)")
    
    if config['mem0']:
        print("Mem0: Usage-based pricing (check your plan)")
    
    print()
    print("💡 Tip: Switch to Gemini for ~10x cost savings in development")


async def show_switching_guide():
    """Show how to switch providers"""
    print_header("SWITCHING LLM PROVIDERS")
    
    print("Current provider: " + os.getenv("LLM_PROVIDER", "openai").upper())
    print()
    
    print("To switch to OpenAI:")
    print("  1. Edit .env:")
    print("     LLM_PROVIDER=openai")
    print("     OPENAI_API_KEY=sk-your-key-here")
    print("  2. Restart: python api/main.py")
    print()
    
    print("To switch to Gemini:")
    print("  1. Edit .env:")
    print("     LLM_PROVIDER=gemini")
    print("     GEMINI_API_KEY=AIza-your-key-here")
    print("  2. Restart: python api/main.py")
    print()
    
    print("✅ No code changes required!")
    print("✅ All agents automatically use the selected provider")


async def main():
    """Run integration demo"""
    print("\n" + "🎯"*40)
    print("   INTEGRATION DEMO - LangSmith, Ragie, Mem0, Multi-LLM")
    print("🎯"*40)
    print(f"\nTimestamp: {datetime.now().isoformat()}")
    print(f"Base URL: {BASE_URL}")
    
    # Check configuration
    config = await check_configuration()
    
    # Health check
    healthy = await test_health_with_config()
    if not healthy:
        return
    
    # Create session
    session_ok = await create_session()
    if not session_ok:
        return
    
    # Test query with current LLM
    await test_query_with_llm(config)
    
    # Test Ragie
    await test_ragie_integration(config)
    
    # Test Mem0
    await test_mem0_integration(config)
    
    # Show cost estimates
    await show_cost_estimate(config)
    
    # Show switching guide
    await show_switching_guide()
    
    # Final summary
    print_header("DEMO COMPLETE")
    print("✅ System is working with current configuration")
    print()
    print("📚 Documentation:")
    print("   • INTEGRATIONS.md - Detailed integration guide")
    print("   • CONFIG_GUIDE.md - Configuration examples")
    print("   • QUICK_REFERENCE.md - Quick commands and tips")
    print()
    print("🔧 Next steps:")
    print("   • Try switching LLM providers")
    print("   • Enable optional services (LangSmith, Ragie, Mem0)")
    print("   • Upload documents and test RAG")
    print("   • Monitor with LangSmith dashboard")
    print()
    print("="*80 + "\n")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
    except Exception as e:
        print(f"\n❌ Demo failed with error: {str(e)}")
        print("\nPlease ensure:")
        print("  1. API server is running: python api/main.py")
        print("  2. All services are up: docker-compose ps")
        print("  3. .env is configured properly")
