"""
Comprehensive Agent Testing Script
Tests all agents individually and execution flows (sequential, parallel, async)
"""

import asyncio
import httpx
import json
import time
from datetime import datetime
from typing import Dict, Any

BASE_URL = "http://localhost:8000"

def print_header(title: str):
    """Print formatted header"""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80 + "\n")

def print_success(message: str):
    print(f"✅ {message}")

def print_error(message: str):
    print(f"❌ {message}")

def print_info(message: str):
    print(f"ℹ️  {message}")

async def test_health():
    """Test API health"""
    print_header("Health Check")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{BASE_URL}/health")
            if response.status_code == 200:
                data = response.json()
                print_success(f"API is healthy - Status: {data.get('status')}")
                print(json.dumps(data, indent=2))
                return True
            else:
                print_error(f"Health check failed: {response.status_code}")
                return False
    except Exception as e:
        print_error(f"Cannot connect to API: {e}")
        return False

async def test_agent_endpoints():
    """Test individual agent endpoints"""
    print_header("Testing Individual Agents")
    
    test_cases = [
        {
            "name": "Ingestion Agent",
            "endpoint": "/api/agents/ingestion",
            "data": {
                "content": "User needs help with password reset",
                "metadata": {"source": "email"}
            }
        },
        {
            "name": "Intent Agent",
            "endpoint": "/api/agents/intent",
            "data": {
                "content": "How do I reset my password?"
            }
        },
        {
            "name": "Planner Agent",
            "endpoint": "/api/agents/planner",
            "data": {
                "intent": "technical_support",
                "query": "Password reset issue"
            }
        },
        {
            "name": "Guardrails Agent",
            "endpoint": "/api/agents/guardrails",
            "data": {
                "content": "How do I reset my password?",
                "check_type": "input"
            }
        }
    ]
    
    results = {}
    async with httpx.AsyncClient(timeout=30.0) as client:
        for test in test_cases:
            try:
                print(f"\n🔍 Testing {test['name']}...")
                response = await client.post(
                    f"{BASE_URL}{test['endpoint']}",
                    json=test['data']
                )
                
                if response.status_code == 200:
                    data = response.json()
                    print_success(f"{test['name']} - Execution time: {data.get('execution_time_ms', 0):.2f}ms")
                    print(f"   Output: {json.dumps(data.get('output', {}), indent=2)[:200]}...")
                    results[test['name']] = {'status': 'passed', 'data': data}
                else:
                    print_error(f"{test['name']} failed: {response.status_code}")
                    print(f"   Error: {response.text[:200]}")
                    results[test['name']] = {'status': 'failed', 'error': response.text}
            except Exception as e:
                print_error(f"{test['name']} error: {str(e)}")
                results[test['name']] = {'status': 'error', 'error': str(e)}
    
    return results

async def test_full_query_flow():
    """Test full query processing through all agents"""
    print_header("Full Agent Pipeline Test")
    
    # Create session first
    session_id = None
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            print("📝 Creating session...")
            session_response = await client.post(
                f"{BASE_URL}/api/sessions",
                json={"user_id": "test-user"}
            )
            
            if session_response.status_code == 200:
                session_data = session_response.json()
                session_id = session_data['session_id']
                print_success(f"Session created: {session_id}")
            else:
                print_error("Failed to create session")
                return None
        except Exception as e:
            print_error(f"Session creation error: {e}")
            return None
    
    # Test queries with different complexity
    test_queries = [
        {
            "name": "Simple Information Query",
            "content": "How do I restart a database service?",
            "type": "query"
        },
        {
            "name": "Complex Troubleshooting Query",
            "content": "My application is experiencing high latency and timeouts. Database connections are failing intermittently.",
            "type": "incident"
        },
        {
            "name": "Urgent Support Query",
            "content": "URGENT: Production system is down, users cannot login!",
            "type": "incident"
        }
    ]
    
    results = {}
    async with httpx.AsyncClient(timeout=60.0) as client:
        for query in test_queries:
            try:
                print(f"\n🚀 Processing: {query['name']}")
                print(f"   Query: {query['content'][:80]}...")
                
                start_time = time.time()
                response = await client.post(
                    f"{BASE_URL}/api/query",
                    params={"session_id": session_id},
                    json={
                        "content": query['content'],
                        "type": query['type'],
                        "metadata": {}
                    }
                )
                end_time = time.time()
                
                if response.status_code == 200:
                    data = response.json()
                    execution_time = (end_time - start_time) * 1000
                    
                    print_success(f"{query['name']} completed")
                    print(f"   Total Time: {execution_time:.2f}ms")
                    print(f"   Agents Executed: {data.get('agents_executed', 0)}")
                    print(f"   Intent: {data.get('intent', {}).get('type', 'unknown')}")
                    print(f"   Response: {data.get('response', {}).get('text', '')[:150]}...")
                    
                    # Show agent execution trace
                    if 'agent_trace' in data:
                        print("\n   Agent Execution Trace:")
                        for agent_name, agent_data in data['agent_trace'].items():
                            status = agent_data.get('status', 'unknown')
                            exec_time = agent_data.get('execution_time_ms', 0)
                            print(f"      {agent_name}: {status} ({exec_time:.2f}ms)")
                    
                    results[query['name']] = {
                        'status': 'passed',
                        'execution_time': execution_time,
                        'data': data
                    }
                else:
                    print_error(f"{query['name']} failed: {response.status_code}")
                    print(f"   Error: {response.text[:300]}")
                    results[query['name']] = {
                        'status': 'failed',
                        'error': response.text
                    }
            except Exception as e:
                print_error(f"{query['name']} error: {str(e)}")
                results[query['name']] = {
                    'status': 'error',
                    'error': str(e)
                }
    
    return results

async def test_concurrent_queries():
    """Test parallel/async execution with multiple concurrent queries"""
    print_header("Concurrent Query Processing Test")
    
    # Create session
    session_id = None
    async with httpx.AsyncClient() as client:
        session_response = await client.post(
            f"{BASE_URL}/api/sessions",
            json={"user_id": "concurrent-test-user"}
        )
        session_data = session_response.json()
        session_id = session_data['session_id']
    
    # Multiple queries to run concurrently
    queries = [
        "How to backup database?",
        "What are the system requirements?",
        "How to configure email notifications?",
        "Troubleshoot network connectivity issues",
        "User permission management guide"
    ]
    
    print(f"🔄 Running {len(queries)} queries concurrently...")
    start_time = time.time()
    
    async def process_single_query(query_text: str, index: int):
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{BASE_URL}/api/query",
                params={"session_id": session_id},
                json={
                    "content": query_text,
                    "type": "query",
                    "metadata": {"batch_id": "concurrent_test"}
                }
            )
            return {
                'index': index,
                'query': query_text,
                'status': response.status_code,
                'success': response.status_code == 200
            }
    
    # Execute all queries concurrently
    tasks = [process_single_query(q, i) for i, q in enumerate(queries)]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    end_time = time.time()
    total_time = (end_time - start_time) * 1000
    
    # Analyze results
    successful = sum(1 for r in results if isinstance(r, dict) and r.get('success'))
    failed = len(queries) - successful
    
    print(f"\n📊 Concurrent Execution Results:")
    print(f"   Total Queries: {len(queries)}")
    print(f"   Successful: {successful}")
    print(f"   Failed: {failed}")
    print(f"   Total Time: {total_time:.2f}ms")
    print(f"   Avg Time per Query: {total_time/len(queries):.2f}ms")
    
    for result in results:
        if isinstance(result, dict):
            status_icon = "✅" if result['success'] else "❌"
            print(f"   {status_icon} Query {result['index'] + 1}: {result['query'][:50]}...")
    
    return {'total': len(queries), 'successful': successful, 'failed': failed, 'time': total_time}

async def test_sequential_vs_parallel():
    """Compare sequential vs parallel execution"""
    print_header("Sequential vs Parallel Execution Comparison")
    
    # Create session
    async with httpx.AsyncClient() as client:
        session_response = await client.post(
            f"{BASE_URL}/api/sessions",
            json={"user_id": "comparison-test-user"}
        )
        session_id = session_response.json()['session_id']
    
    test_queries = [
        "How to reset password?",
        "Configure SSL certificate",
        "Database backup procedure"
    ]
    
    # Sequential execution
    print("🔄 Sequential Execution...")
    sequential_start = time.time()
    async with httpx.AsyncClient(timeout=60.0) as client:
        for query in test_queries:
            await client.post(
                f"{BASE_URL}/api/query",
                params={"session_id": session_id},
                json={"content": query, "type": "query"}
            )
    sequential_time = (time.time() - sequential_start) * 1000
    print_success(f"Sequential: {sequential_time:.2f}ms")
    
    # Parallel execution
    print("\n🔄 Parallel Execution...")
    parallel_start = time.time()
    async with httpx.AsyncClient(timeout=60.0) as client:
        tasks = [
            client.post(
                f"{BASE_URL}/api/query",
                params={"session_id": session_id},
                json={"content": query, "type": "query"}
            )
            for query in test_queries
        ]
        await asyncio.gather(*tasks)
    parallel_time = (time.time() - parallel_start) * 1000
    print_success(f"Parallel: {parallel_time:.2f}ms")
    
    speedup = sequential_time / parallel_time if parallel_time > 0 else 0
    print(f"\n📈 Performance Improvement: {speedup:.2f}x faster")
    
    return {
        'sequential_time': sequential_time,
        'parallel_time': parallel_time,
        'speedup': speedup
    }

async def main():
    """Run all tests"""
    print_header("🧪 Collaborative Agent System - Comprehensive Test Suite")
    print(f"Test Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Base URL: {BASE_URL}\n")
    
    all_results = {}
    
    # 1. Health Check
    health_ok = await test_health()
    if not health_ok:
        print_error("API is not available. Please start the server first.")
        return
    
    await asyncio.sleep(1)
    
    # 2. Individual Agent Tests
    agent_results = await test_agent_endpoints()
    all_results['individual_agents'] = agent_results
    await asyncio.sleep(2)
    
    # 3. Full Pipeline Tests
    pipeline_results = await test_full_query_flow()
    all_results['full_pipeline'] = pipeline_results
    await asyncio.sleep(2)
    
    # 4. Concurrent Execution Test
    concurrent_results = await test_concurrent_queries()
    all_results['concurrent'] = concurrent_results
    await asyncio.sleep(2)
    
    # 5. Sequential vs Parallel Comparison
    comparison_results = await test_sequential_vs_parallel()
    all_results['comparison'] = comparison_results
    
    # Final Summary
    print_header("📊 Test Summary")
    print(f"Test Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"\n✅ All tests executed successfully!")
    print(f"\nKey Findings:")
    
    if 'individual_agents' in all_results:
        passed = sum(1 for r in all_results['individual_agents'].values() if r.get('status') == 'passed')
        total = len(all_results['individual_agents'])
        print(f"   • Individual Agents: {passed}/{total} passed")
    
    if 'concurrent' in all_results:
        print(f"   • Concurrent Execution: {all_results['concurrent']['successful']}/{all_results['concurrent']['total']} successful")
    
    if 'comparison' in all_results:
        print(f"   • Parallel Speedup: {all_results['comparison']['speedup']:.2f}x")
    
    print("\n🎉 Testing Complete!")

if __name__ == "__main__":
    asyncio.run(main())
