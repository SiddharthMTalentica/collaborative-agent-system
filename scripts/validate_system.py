"""
System validation and health check script
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from services.redis_client import redis_client
from services.vector_store import vector_store
from database import async_engine, Base
from config import settings
from utils.logging_config import setup_logging, get_logger

setup_logging("INFO")
logger = get_logger(__name__)


async def check_database():
    """Check database connection"""
    try:
        async with async_engine.begin() as conn:
            await conn.execute("SELECT 1")
        logger.info("✅ Database connection successful")
        return True
    except Exception as e:
        logger.error(f"❌ Database connection failed: {str(e)}")
        return False


async def check_redis():
    """Check Redis connection"""
    try:
        await redis_client.connect()
        await redis_client.set("health_check", "ok", ttl=10)
        value = await redis_client.get("health_check")
        await redis_client.disconnect()
        
        if value == "ok":
            logger.info("✅ Redis connection successful")
            return True
        else:
            logger.error("❌ Redis value mismatch")
            return False
    except Exception as e:
        logger.error(f"❌ Redis connection failed: {str(e)}")
        return False


def check_vector_store():
    """Check vector store connection"""
    try:
        vector_store.connect()
        count = vector_store.count()
        logger.info(f"✅ Vector store connection successful ({count} documents)")
        return True
    except Exception as e:
        logger.error(f"❌ Vector store connection failed: {str(e)}")
        return False


def check_openai_config():
    """Check OpenAI configuration"""
    if settings.llm_provider == "openai":
        if not settings.openai_api_key or settings.openai_api_key == "":
            logger.error("❌ OpenAI API key not configured (LLM_PROVIDER=openai)")
            return False
        logger.info("✅ OpenAI API key configured")
        return True
    else:
        logger.info("ℹ️  OpenAI not selected as LLM provider")
        return True


def check_gemini_config():
    """Check Gemini configuration"""
    if settings.llm_provider == "gemini":
        if not settings.gemini_api_key or settings.gemini_api_key == "":
            logger.error("❌ Gemini API key not configured (LLM_PROVIDER=gemini)")
            return False
        logger.info("✅ Gemini API key configured")
        return True
    else:
        logger.info("ℹ️  Gemini not selected as LLM provider")
        return True


def check_langsmith_config():
    """Check LangSmith configuration"""
    if settings.enable_langsmith:
        if not settings.langsmith_api_key or settings.langsmith_api_key == "":
            logger.warning("⚠️  LangSmith enabled but API key not configured")
            return False
        logger.info("✅ LangSmith enabled and configured")
        return True
    else:
        logger.info("ℹ️  LangSmith disabled (optional)")
        return True


def check_ragie_config():
    """Check Ragie configuration"""
    if settings.enable_ragie:
        if not settings.ragie_api_key or settings.ragie_api_key == "":
            logger.warning("⚠️  Ragie enabled but API key not configured")
            return False
        logger.info("✅ Ragie enabled and configured")
        return True
    else:
        logger.info("ℹ️  Ragie disabled (optional)")
        return True


def check_mem0_config():
    """Check Mem0 configuration"""
    if settings.enable_mem0:
        if not settings.mem0_api_key or settings.mem0_api_key == "":
            logger.warning("⚠️  Mem0 enabled but API key not configured")
            return False
        logger.info("✅ Mem0 enabled and configured")
        return True
    else:
        logger.info("ℹ️  Mem0 disabled (optional)")
        return True


async def validate_agents():
    """Validate all agents can be imported"""
    try:
        from services.llm_provider import LLMProviderFactory
        
        # Create LLM provider
        llm_provider = LLMProviderFactory.create_from_config(settings)
        
        from agents import (
            IngestionAgent, PlannerAgent, IntentAgent, RetrievalAgent,
            MemoryAgent, ReasoningAgent, SynthesisAgent, GuardrailsAgent
        )
        
        agents = [
            IngestionAgent(),
            PlannerAgent(),
            IntentAgent(llm_provider),
            RetrievalAgent(),
            MemoryAgent(),
            ReasoningAgent(llm_provider),
            SynthesisAgent(llm_provider),
            GuardrailsAgent()
        ]
        
        logger.info(f"✅ All {len(agents)} agents initialized successfully")
        logger.info(f"   LLM Provider: {type(llm_provider).__name__}")
        return True
    except Exception as e:
        logger.error(f"❌ Agent initialization failed: {str(e)}")
        return False


async def validate_orchestrator():
    """Validate orchestrator"""
    try:
        from orchestrator import AgentOrchestrator
        orchestrator = AgentOrchestrator()
        logger.info("✅ Orchestrator initialized successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Orchestrator initialization failed: {str(e)}")
        return False


async def main():
    """Run all validation checks"""
    print("\n" + "="*60)
    print("   COLLABORATIVE AGENT SYSTEM - VALIDATION")
    print("="*60 + "\n")
    
    logger.info(f"LLM Provider: {settings.llm_provider}")
    logger.info(f"LangSmith: {'enabled' if settings.enable_langsmith else 'disabled'}")
    logger.info(f"Ragie: {'enabled' if settings.enable_ragie else 'disabled'}")
    logger.info(f"Mem0: {'enabled' if settings.enable_mem0 else 'disabled'}")
    print()
    
    checks = {
        "Database": await check_database(),
        "Redis": await check_redis(),
        "Vector Store": check_vector_store(),
        "OpenAI Config": check_openai_config(),
        "Gemini Config": check_gemini_config(),
        "LangSmith Config": check_langsmith_config(),
        "Ragie Config": check_ragie_config(),
        "Mem0 Config": check_mem0_config(),
        "Agents": await validate_agents(),
        "Orchestrator": await validate_orchestrator()
    }
    
    print("\n" + "="*60)
    print("   VALIDATION SUMMARY")
    print("="*60)
    
    for check_name, result in checks.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {check_name:<20} {status}")
    
    print("="*60 + "\n")
    
    all_passed = all(checks.values())
    
    if all_passed:
        print("🎉 All validation checks passed!")
        print("   System is ready to use.")
        print("\n   Active Configuration:")
        print(f"   - LLM Provider: {settings.llm_provider}")
        print(f"   - LangSmith: {'✅ enabled' if settings.enable_langsmith else '⚠️  disabled'}")
        print(f"   - Ragie: {'✅ enabled' if settings.enable_ragie else '⚠️  disabled'}")
        print(f"   - Mem0: {'✅ enabled' if settings.enable_mem0 else '⚠️  disabled'}")
        print("\n   Start the API server with:")
        print("   python api/main.py")
        print("\n   Or use the startup script:")
        print("   ./start.sh (Linux/Mac)")
        print("   start.bat (Windows)")
        return 0
    else:
        print("⚠️  Some validation checks failed!")
        print("   Please fix the issues above before starting the system.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
