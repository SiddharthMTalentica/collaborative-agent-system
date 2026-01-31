"""
Test different agent execution patterns: Sequential, Parallel, and Async
Demonstrates how different query types trigger different routing strategies in LangGraph

Run this to see:
- Sequential (Serial) execution: Simple queries
- Parallel execution: Standard queries  
- Adaptive (Complex) execution: Complex queries with retries
"""

import asyncio
import os
import sys
import uuid
from datetime import datetime
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
load_dotenv()

# LangSmith configuration
os.environ['LANGCHAIN_TRACING_V2'] = 'true'
os.environ['LANGCHAIN_API_KEY'] = os.getenv('LANGSMITH_API_KEY')
os.environ['LANGCHAIN_PROJECT'] = os.getenv('LANGSMITH_PROJECT', 'collaborative-agent-system')

print("="*90)
print("🔄 AGENT EXECUTION PATTERNS TEST")
print("="*90)
print(f"Project: {os.environ['LANGCHAIN_PROJECT']}")
print(f"Timestamp: {datetime.now().isoformat()}")
print("="*90)


# Mock database for testing
class MockDB:
    """Mock database session for testing without actual DB"""
    async def add(self, obj): 
        pass
    
    async def commit(self): 
        pass
    
    async def refresh(self, obj):
        obj.id = uuid.uuid4()
    
    async def close(self): 
        pass


async def test_sequential_execution():
    """
    Test SEQUENTIAL (Serial) agent execution
    Simple queries trigger serial execution strategy
    Agents run one after another in strict order
    """
    print("\n" + "="*90)
    print("TEST 1: SEQUENTIAL (SERIAL) EXECUTION")
    print("="*90)
    print("Query Type: SIMPLE")
    print("Expected: Agents execute sequentially (one after another)")
    print("Expected Strategy: 'serial'")
    print("="*90)
    
    from orchestrator import LangGraphOrchestrator
    from services.llm_provider import LLMProviderFactory
    from config import settings
    
    orchestrator = LangGraphOrchestrator(
        llm_provider=LLMProviderFactory.create_from_config(settings)
    )
    
    session_id = str(uuid.uuid4())
    user_id = "test-user-sequential"
    mock_db = MockDB()
    
    # Simple queries trigger SERIAL execution
    simple_queries = [
        "What is Python?",  # Short, simple
        "Define API",       # Very short, simple
        "Hello world"       # Minimal query
    ]
    
    print(f"\n📌 Session ID: {session_id}")
    print(f"📌 Queries: {len(simple_queries)} simple queries\n")
    
    for i, query_text in enumerate(simple_queries, 1):
        print(f"\n{'─'*90}")
        print(f"🔵 Query {i}/{len(simple_queries)}: {query_text}")
        print(f"{'─'*90}")
        
        query_data = {
            "content": query_text,
            "text": query_text,
            "metadata": {
                "type": "simple"  # Forces serial strategy
            }
        }
        
        try:
            result = await orchestrator.process_query(
                query_data=query_data,
                session_id=session_id,
                user_id=user_id,
                db=mock_db
            )
            
            print(f"✅ Query processed")
            
            # Show execution plan
            if 'agent_outputs' in result and 'planner' in result['agent_outputs']:
                planner_output = result['agent_outputs']['planner']
                print(f"   Strategy: {planner_output.get('strategy', 'N/A')}")
                print(f"   Mode: {planner_output.get('routing_mode', 'N/A')}")
                
            if result.get('langsmith_run_id'):
                print(f"   LangSmith Run: {result['langsmith_run_id'][:50]}...")
                
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print(f"\n{'='*90}")
    print("✅ Sequential execution test complete")
    print(f"{'='*90}\n")


async def test_parallel_execution():
    """
    Test PARALLEL execution
    Standard queries trigger parallel execution where possible
    Intent and Memory agents run in parallel
    """
    print("\n" + "="*90)
    print("TEST 2: PARALLEL EXECUTION")
    print("="*90)
    print("Query Type: STANDARD")
    print("Expected: Intent & Memory agents run in parallel")
    print("Expected Strategy: 'parallel'")
    print("="*90)
    
    from orchestrator import LangGraphOrchestrator
    from services.llm_provider import LLMProviderFactory
    from config import settings
    
    orchestrator = LangGraphOrchestrator(
        llm_provider=LLMProviderFactory.create_from_config(settings)
    )
    
    session_id = str(uuid.uuid4())
    user_id = "test-user-parallel"
    mock_db = MockDB()
    
    # Standard length queries trigger PARALLEL execution
    standard_queries = [
        "How do I implement a microservices architecture for a large scale application?",
        "What are the best practices for designing RESTful APIs with authentication?",
        "Explain the difference between synchronous and asynchronous programming patterns"
    ]
    
    print(f"\n📌 Session ID: {session_id}")
    print(f"📌 Queries: {len(standard_queries)} standard queries\n")
    
    for i, query_text in enumerate(standard_queries, 1):
        print(f"\n{'─'*90}")
        print(f"🔵 Query {i}/{len(standard_queries)}: {query_text[:70]}...")
        print(f"{'─'*90}")
        
        query_data = {
            "content": query_text,
            "text": query_text,
            "metadata": {
                "type": "standard"  # Triggers parallel strategy
            }
        }
        
        try:
            result = await orchestrator.process_query(
                query_data=query_data,
                session_id=session_id,
                user_id=user_id,
                db=mock_db
            )
            
            print(f"✅ Query processed")
            
            # Show execution plan
            if 'agent_outputs' in result and 'planner' in result['agent_outputs']:
                planner_output = result['agent_outputs']['planner']
                print(f"   Strategy: {planner_output.get('strategy', 'N/A')}")
                print(f"   Mode: {planner_output.get('routing_mode', 'N/A')}")
                print(f"   Estimated Time: {planner_output.get('estimated_time_ms', 'N/A')}ms")
                
            if result.get('langsmith_run_id'):
                print(f"   LangSmith Run: {result['langsmith_run_id'][:50]}...")
                
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print(f"\n{'='*90}")
    print("✅ Parallel execution test complete")
    print(f"{'='*90}\n")


async def test_adaptive_execution():
    """
    Test ADAPTIVE (Complex) execution
    Complex queries trigger adaptive strategy with conditional routing and retries
    Dynamic routing based on agent outputs
    """
    print("\n" + "="*90)
    print("TEST 3: ADAPTIVE (COMPLEX) EXECUTION")
    print("="*90)
    print("Query Type: COMPLEX")
    print("Expected: Dynamic routing with conditional logic and retry capabilities")
    print("Expected Strategy: 'adaptive'")
    print("="*90)
    
    from orchestrator import LangGraphOrchestrator
    from services.llm_provider import LLMProviderFactory
    from config import settings
    
    orchestrator = LangGraphOrchestrator(
        llm_provider=LLMProviderFactory.create_from_config(settings)
    )
    
    session_id = str(uuid.uuid4())
    user_id = "test-user-adaptive"
    mock_db = MockDB()
    
    # Complex queries trigger ADAPTIVE execution with retries and conditional routing
    complex_queries = [
        """I need help designing a comprehensive distributed system architecture that includes 
        microservices, message queues, load balancing, service discovery, circuit breakers, 
        distributed tracing, and handles both synchronous REST APIs and asynchronous event-driven 
        communication. Please explain how these components interact and what are the best practices 
        for implementing such a system at scale with high availability and fault tolerance.""",
        
        """Can you provide a detailed explanation of how to implement a production-ready machine 
        learning pipeline that includes data preprocessing, feature engineering, model training, 
        hyperparameter tuning, model evaluation, deployment with A/B testing, monitoring for model 
        drift, and automated retraining workflows? Also cover MLOps best practices and tools.""",
    ]
    
    print(f"\n📌 Session ID: {session_id}")
    print(f"📌 Queries: {len(complex_queries)} complex queries\n")
    
    for i, query_text in enumerate(complex_queries, 1):
        print(f"\n{'─'*90}")
        print(f"🔵 Query {i}/{len(complex_queries)}: {query_text[:80]}...")
        print(f"{'─'*90}")
        
        query_data = {
            "content": query_text,
            "text": query_text,
            "metadata": {
                "type": "complex"  # Forces adaptive strategy
            }
        }
        
        try:
            result = await orchestrator.process_query(
                query_data=query_data,
                session_id=session_id,
                user_id=user_id,
                db=mock_db
            )
            
            print(f"✅ Query processed")
            
            # Show execution plan
            if 'agent_outputs' in result and 'planner' in result['agent_outputs']:
                planner_output = result['agent_outputs']['planner']
                print(f"   Strategy: {planner_output.get('strategy', 'N/A')}")
                print(f"   Mode: {planner_output.get('routing_mode', 'N/A')}")
                print(f"   Supports Retries: {planner_output.get('allow_retries', 'N/A')}")
                
                execution_plan = planner_output.get('execution_plan', {})
                print(f"   Supports Cycles: {execution_plan.get('supports_cycles', 'N/A')}")
                print(f"   Conditional Routing: {execution_plan.get('supports_conditional_routing', 'N/A')}")
                
            if result.get('langsmith_run_id'):
                print(f"   LangSmith Run: {result['langsmith_run_id'][:50]}...")
                
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print(f"\n{'='*90}")
    print("✅ Adaptive execution test complete")
    print(f"{'='*90}\n")


async def test_async_concurrent_queries():
    """
    Test ASYNC concurrent execution
    Multiple queries running truly concurrently
    All queries are async/await based
    """
    print("\n" + "="*90)
    print("TEST 4: ASYNC CONCURRENT EXECUTION")
    print("="*90)
    print("Running multiple queries CONCURRENTLY using asyncio")
    print("Expected: All queries run simultaneously (not waiting for each other)")
    print("="*90)
    
    from orchestrator import LangGraphOrchestrator
    from services.llm_provider import LLMProviderFactory
    from config import settings
    
    orchestrator = LangGraphOrchestrator(
        llm_provider=LLMProviderFactory.create_from_config(settings)
    )
    
    # Create separate session for each concurrent query
    queries_with_sessions = [
        {
            "text": "What is Docker containerization?",
            "session_id": str(uuid.uuid4()),
            "user_id": "test-user-async-1",
            "type": "simple"
        },
        {
            "text": "How do I implement OAuth2 authentication in a REST API?",
            "session_id": str(uuid.uuid4()),
            "user_id": "test-user-async-2",
            "type": "standard"
        },
        {
            "text": "Explain Kubernetes orchestration and deployment strategies",
            "session_id": str(uuid.uuid4()),
            "user_id": "test-user-async-3",
            "type": "standard"
        }
    ]
    
    print(f"\n📌 Concurrent Queries: {len(queries_with_sessions)}")
    print("📌 Each query has its own session (separate threads in LangSmith)\n")
    
    async def process_single_query(query_info, index):
        """Process a single query asynchronously"""
        print(f"🚀 Starting Query {index}: {query_info['text'][:60]}...")
        
        query_data = {
            "content": query_info['text'],
            "text": query_info['text'],
            "metadata": {"type": query_info['type']}
        }
        
        mock_db = MockDB()
        
        try:
            start_time = datetime.now()
            
            result = await orchestrator.process_query(
                query_data=query_data,
                session_id=query_info['session_id'],
                user_id=query_info['user_id'],
                db=mock_db
            )
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            print(f"✅ Query {index} completed in {duration:.2f}s")
            
            if 'agent_outputs' in result and 'planner' in result['agent_outputs']:
                strategy = result['agent_outputs']['planner'].get('strategy', 'N/A')
                print(f"   Strategy: {strategy}")
            
            return {"index": index, "success": True, "duration": duration}
            
        except Exception as e:
            print(f"❌ Query {index} failed: {str(e)}")
            return {"index": index, "success": False, "error": str(e)}
    
    print("Starting all queries concurrently with asyncio.gather()...\n")
    start_all = datetime.now()
    
    # Run all queries concurrently
    results = await asyncio.gather(
        *[process_single_query(q, i+1) for i, q in enumerate(queries_with_sessions)],
        return_exceptions=True
    )
    
    end_all = datetime.now()
    total_duration = (end_all - start_all).total_seconds()
    
    print(f"\n{'─'*90}")
    print(f"All {len(queries_with_sessions)} queries completed in {total_duration:.2f}s (concurrent)")
    print(f"Average per query: {total_duration/len(queries_with_sessions):.2f}s")
    print(f"{'─'*90}")
    
    successful = sum(1 for r in results if isinstance(r, dict) and r.get('success'))
    print(f"✅ Successful: {successful}/{len(queries_with_sessions)}")
    
    print(f"\n{'='*90}")
    print("✅ Async concurrent execution test complete")
    print(f"{'='*90}\n")


async def main():
    """Run all execution pattern tests"""
    
    print(f"\n{'='*90}")
    print("STARTING EXECUTION PATTERNS TEST SUITE")
    print(f"{'='*90}\n")
    
    try:
        # Test 1: Sequential
        await test_sequential_execution()
        await asyncio.sleep(1)
        
        # Test 2: Parallel
        await test_parallel_execution()
        await asyncio.sleep(1)
        
        # Test 3: Adaptive/Complex
        await test_adaptive_execution()
        await asyncio.sleep(1)
        
        # Test 4: Async Concurrent
        await test_async_concurrent_queries()
        
    except Exception as e:
        print(f"\n❌ Test suite error: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print(f"\n{'='*90}")
    print("🎉 ALL TESTS COMPLETE!")
    print(f"{'='*90}")
    
    print(f"\n📊 HOW TO VIEW IN LANGSMITH:")
    print(f"{'─'*90}")
    print(f"1. Go to: https://smith.langchain.com/")
    print(f"2. Select project: '{os.environ['LANGCHAIN_PROJECT']}'")
    print(f"3. Click 'Threads' tab to see sessions")
    print(f"4. Expand each thread to see agent execution flow")
    print(f"\n📈 WHAT TO LOOK FOR:")
    print(f"{'─'*90}")
    print(f"• Sequential Test: Agents execute one at a time (serial)")
    print(f"• Parallel Test: Intent & Memory run simultaneously")
    print(f"• Adaptive Test: Conditional routing, possible retries")
    print(f"• Async Test: Multiple threads running concurrently")
    print(f"{'='*90}\n")


if __name__ == "__main__":
    asyncio.run(main())
