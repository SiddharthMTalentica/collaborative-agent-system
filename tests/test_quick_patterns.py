"""
Quick test to verify agent execution patterns
Simpler version without full orchestrator - tests individual agents
"""

import asyncio
import os
import uuid
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# LangSmith configuration
os.environ['LANGCHAIN_TRACING_V2'] = 'true'
os.environ['LANGCHAIN_API_KEY'] = os.getenv('LANGSMITH_API_KEY')
os.environ['LANGCHAIN_PROJECT'] = os.getenv('LANGSMITH_PROJECT', 'collaborative-agent-system')

print("="*80)
print("🔄 QUICK AGENT EXECUTION TEST")
print("="*80)
print(f"Project: {os.environ['LANGCHAIN_PROJECT']}")
print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("="*80)


async def test_sequential_agents():
    """Test sequential agent execution"""
    from agents.planner_agent import PlannerAgent
    from agents.intent_agent import IntentAgent
    from services.llm_provider import LLMProviderFactory
    from config import settings
    
    print("\n🔵 TEST 1: SEQUENTIAL AGENT EXECUTION")
    print("─"*80)
    
    session_id = str(uuid.uuid4())
    user_id = "test-sequential"
    
    print(f"Session: {session_id}")
    print(f"Pattern: Calling agents one after another\n")
    
    # Agent 1: Planner (simple query = serial strategy)
    print("1️⃣ Calling PlannerAgent...")
    planner = PlannerAgent()
    context = {'session_id': session_id, 'user_id': user_id, 'query_id': str(uuid.uuid4())}
    
    planner_result = await planner.execute(
        {"query": "What is Python?", "text": "What is Python?", "metadata": {"type": "simple"}},
        context
    )
    print(f"   ✅ Strategy: {planner_result.get('strategy', 'N/A')}")
    
    # Agent 2: Intent (after planner)
    print("2️⃣ Calling IntentAgent...")
    llm = LLMProviderFactory.create_from_config(settings)
    intent_agent = IntentAgent(llm)
    
    intent_result = await intent_agent.execute(
        {"query": "What is Python?", "text": "What is Python?"},
        context
    )
    print(f"   ✅ Intent: {intent_result.get('primary_intent', 'N/A')}")
    
    print("\n✅ Sequential test complete\n")


async def test_parallel_agents():
    """Test parallel agent execution with asyncio.gather"""
    from agents.planner_agent import PlannerAgent
    from agents.memory_agent import MemoryAgent
    
    print("\n🔵 TEST 2: PARALLEL AGENT EXECUTION")
    print("─"*80)
    
    session_id = str(uuid.uuid4())
    user_id = "test-parallel"
    
    print(f"Session: {session_id}")
    print(f"Pattern: Calling Planner and Memory agents simultaneously\n")
    
    planner = PlannerAgent()
    memory = MemoryAgent()
    context = {'session_id': session_id, 'user_id': user_id, 'query_id': str(uuid.uuid4())}
    
    query_data = {
        "query": "How to implement REST API authentication?",
        "text": "How to implement REST API authentication?",
        "metadata": {"type": "standard"}
    }
    
    print("🚀 Starting both agents concurrently...")
    start_time = datetime.now()
    
    # Run both agents in parallel with asyncio.gather
    results = await asyncio.gather(
        planner.execute(query_data, context),
        memory.execute(query_data, context)
    )
    
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    planner_result, memory_result = results
    
    print(f"   ✅ Planner: {planner_result.get('strategy', 'N/A')} strategy")
    print(f"   ✅ Memory: Retrieved {len(memory_result.get('memories', []))} memories")
    print(f"   ⏱️  Total time: {duration:.2f}s (both ran in parallel)\n")
    
    print("✅ Parallel test complete\n")


async def test_async_concurrent():
    """Test truly concurrent queries (different sessions)"""
    from agents.planner_agent import PlannerAgent
    
    print("\n🔵 TEST 3: ASYNC CONCURRENT EXECUTION")
    print("─"*80)
    
    print("Pattern: 3 queries with different sessions running concurrently\n")
    
    planner = PlannerAgent()
    
    queries = [
        {"text": "What is Docker?", "type": "simple"},
        {"text": "How to implement microservices with API gateway?", "type": "standard"},
        {"text": "Explain distributed system architecture with load balancing", "type": "standard"}
    ]
    
    async def process_query(query, index):
        session_id = str(uuid.uuid4())
        context = {
            'session_id': session_id,
            'user_id': f'test-async-{index}',
            'query_id': str(uuid.uuid4())
        }
        
        print(f"🚀 Query {index}: {query['text'][:50]}...")
        
        result = await planner.execute(
            {"query": query['text'], "text": query['text'], "metadata": {"type": query['type']}},
            context
        )
        
        print(f"   ✅ Query {index} complete: {result.get('strategy', 'N/A')} strategy")
        return result
    
    print("Starting all queries concurrently...\n")
    start_time = datetime.now()
    
    # Run all queries concurrently
    results = await asyncio.gather(
        *[process_query(q, i+1) for i, q in enumerate(queries)]
    )
    
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    print(f"\n⏱️  All 3 queries completed in {duration:.2f}s (concurrent)")
    print(f"   Average: {duration/len(queries):.2f}s per query\n")
    
    print("✅ Async concurrent test complete\n")


async def main():
    """Run all quick tests"""
    
    try:
        await test_sequential_agents()
        await asyncio.sleep(0.5)
        
        await test_parallel_agents()
        await asyncio.sleep(0.5)
        
        await test_async_concurrent()
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("="*80)
    print("🎉 ALL TESTS COMPLETE!")
    print("="*80)
    print(f"\n📊 View traces in LangSmith:")
    print(f"   https://smith.langchain.com/")
    print(f"   Project: {os.environ['LANGCHAIN_PROJECT']}")
    print(f"   Tab: Threads (to see grouped sessions)")
    print("="*80 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
