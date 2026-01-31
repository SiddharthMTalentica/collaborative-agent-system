"""
Demo script to showcase the agent system
Run this after the system is up and running
"""

import asyncio
import httpx
import json
from datetime import datetime


BASE_URL = "http://localhost:8000"
session_id = None


def print_section(title: str):
    """Print formatted section header"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70 + "\n")


def print_result(data: dict):
    """Print formatted JSON result"""
    print(json.dumps(data, indent=2))


async def test_health():
    """Test health endpoint"""
    print_section("1. Health Check")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/health")
        
        if response.status_code == 200:
            print("✅ System is healthy")
            print_result(response.json())
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False


async def test_create_session():
    """Test session creation"""
    global session_id
    
    print_section("2. Create Session")
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{BASE_URL}/api/sessions",
            json={"user_id": "demo-user"}
        )
        
        if response.status_code == 200:
            data = response.json()
            session_id = data['session_id']
            print(f"✅ Session created: {session_id}")
            print_result(data)
            return True
        else:
            print(f"❌ Session creation failed: {response.status_code}")
            print(response.text)
            return False


async def test_simple_query():
    """Test simple query processing"""
    print_section("3. Simple Query - Information Request")
    
    query = {
        "content": "How do I restart a database service?",
        "type": "query",
        "metadata": {}
    }
    
    print(f"Query: {query['content']}")
    print("\nProcessing through all 8 agents...\n")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{BASE_URL}/api/query",
            params={"session_id": session_id},
            json=query
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Query processed successfully\n")
            print(f"Response: {data['response']['text'][:200]}...")
            print(f"\nExecution Time: {data['execution_time_ms']:.2f}ms")
            print(f"Agents Executed: {data['agents_executed']}")
            return True
        else:
            print(f"❌ Query processing failed: {response.status_code}")
            print(response.text)
            return False


async def test_troubleshooting_query():
    """Test troubleshooting query"""
    print_section("4. Troubleshooting Query - Error Report")
    
    query = {
        "content": "Database connection timeout error E5001 in payment service. Multiple users affected.",
        "type": "ticket",
        "metadata": {
            "priority": "high",
            "reporter": "demo-user"
        }
    }
    
    print(f"Query: {query['content']}")
    print("\nProcessing...\n")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{BASE_URL}/api/query",
            params={"session_id": session_id},
            json=query
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Troubleshooting query processed\n")
            print(f"Response: {data['response']['text'][:300]}...")
            print(f"\nExecution Time: {data['execution_time_ms']:.2f}ms")
            
            if data['response'].get('escalated'):
                print("\n⚠️  Query escalated to human support")
            
            return True
        else:
            print(f"❌ Query processing failed: {response.status_code}")
            return False


async def test_stats():
    """Test statistics endpoint"""
    print_section("5. System Statistics")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/api/stats")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Statistics retrieved\n")
            print(f"Total Documents: {data['total_documents']}")
            print(f"Total Queries: {data['total_queries']}")
            print(f"Total Vector Chunks: {data['total_vector_chunks']}")
            print(f"Agents Available: {data['agents_available']}")
            return True
        else:
            print(f"❌ Stats retrieval failed: {response.status_code}")
            return False


async def test_query_history():
    """Test query history"""
    print_section("6. Query History")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{BASE_URL}/api/queries",
            params={"session_id": session_id, "limit": 5}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Found {data['total']} queries in history\n")
            
            for i, query in enumerate(data['queries'][:3], 1):
                print(f"Query {i}:")
                print(f"  Text: {query['query_text'][:60]}...")
                print(f"  Intent: {query['intent']}")
                print(f"  Urgency: {query['urgency']}")
                print(f"  Execution Time: {query['execution_time_ms']:.2f}ms")
                print()
            
            return True
        else:
            print(f"❌ Query history retrieval failed: {response.status_code}")
            return False


async def demo_workflow():
    """Run complete demo workflow"""
    print("\n" + "🎯"*35)
    print("   COLLABORATIVE AGENT SYSTEM - DEMO")
    print("🎯"*35)
    print(f"\nTimestamp: {datetime.now().isoformat()}")
    print(f"Base URL: {BASE_URL}")
    
    results = []
    
    # Run all tests
    results.append(("Health Check", await test_health()))
    
    if not results[-1][1]:
        print("\n❌ System not accessible. Please ensure:")
        print("   1. Docker services are running (docker-compose up -d)")
        print("   2. API server is running (python api/main.py)")
        print("   3. OpenAI API key is configured in .env")
        return
    
    results.append(("Session Creation", await test_create_session()))
    
    if results[-1][1]:
        results.append(("Simple Query", await test_simple_query()))
        await asyncio.sleep(1)  # Brief pause between queries
        
        results.append(("Troubleshooting Query", await test_troubleshooting_query()))
        await asyncio.sleep(1)
        
        results.append(("Statistics", await test_stats()))
        results.append(("Query History", await test_query_history()))
    
    # Print summary
    print_section("DEMO SUMMARY")
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name:<30} {status}")
    
    all_passed = all(result[1] for result in results)
    
    print("\n" + "="*70)
    
    if all_passed:
        print("🎉 ALL DEMO TESTS PASSED!")
        print("\nThe system is working perfectly. You can now:")
        print("  • Upload documents via /api/documents")
        print("  • Connect via WebSocket for streaming")
        print("  • Explore the API at http://localhost:8000/docs")
        print("  • View metrics at http://localhost:3001 (Grafana)")
    else:
        print("⚠️  SOME DEMO TESTS FAILED")
        print("\nPlease check the error messages above and:")
        print("  • Verify all Docker services are running")
        print("  • Check API server logs")
        print("  • Run: python scripts/validate_system.py")
    
    print("="*70 + "\n")


if __name__ == "__main__":
    try:
        asyncio.run(demo_workflow())
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
    except Exception as e:
        print(f"\n❌ Demo failed with error: {str(e)}")
        print("\nPlease ensure:")
        print("  1. API server is running: python api/main.py")
        print("  2. All services are up: docker-compose ps")
        print("  3. System is validated: python scripts/validate_system.py")
