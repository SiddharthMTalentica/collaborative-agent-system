"""
Test all LangGraph flow paths with real API calls
"""
import requests
import json
import time
from datetime import datetime

BASE_URL = 'http://localhost:8000'

print('=' * 90)
print('TESTING LANGGRAPH ORCHESTRATOR - ALL FLOW PATHS')
print('=' * 90)
print(f'Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
print('LangSmith Project: collaborative-agent-system')
print('=' * 90)

# Step 1: Create a session (user is created automatically)
print('\nStep 1: Creating session...')
try:
    session_response = requests.post(
        f'{BASE_URL}/api/sessions',
        json={'user_id': 'test_langgraph_user'}
    )
    session = session_response.json()
    session_id = session['session_id']
    print(f'OK: Session created: {session_id}')
    print('   This session will group all queries in LangSmith Threads tab')
except Exception as e:
    print(f'ERROR: Error creating session: {e}')
    exit(1)

# Wait a moment
time.sleep(1)

# TEST 1: SERIAL STRATEGY (Simple Query)
print('\n' + '=' * 90)
print('TEST 1: SERIAL STRATEGY - Simple Query')
print('=' * 90)
print('Query Type: Simple')
print('Expected Flow: Ingestion -> Planner -> Intent -> Memory -> Retrieval -> Reasoning -> Synthesis -> Guardrails -> Finalize')
print('Expected: NO retries, NO parallel execution, sequential only\n')

query1 = {
    'content': 'What is Docker?',
    'text': 'What is Docker?',
    'metadata': {'type': 'simple'}
}

print(f'Sending: "{query1["content"]}"')
try:
    response1 = requests.post(
        f'{BASE_URL}/api/query?session_id={session_id}',
        json=query1,
        timeout=60
    )

    if response1.status_code == 200:
        result1 = response1.json()
        print('OK: Query processed successfully!')
        response_preview = result1.get("response", "N/A")
        if isinstance(response_preview, dict):
            response_preview = response_preview.get("text") or json.dumps(response_preview)
        print(f'   Response: {str(response_preview)[:200]}...')
    else:
        print(f'ERROR: {response1.status_code} - {response1.text[:200]}')
except Exception as e:
    print(f'EXCEPTION: {e}')

time.sleep(2)

# TEST 2: PARALLEL STRATEGY (Standard Query)
print('\n' + '=' * 90)
print('TEST 2: PARALLEL STRATEGY - Standard Query')
print('=' * 90)
print('Query Type: Standard')
print('Expected Flow: Ingestion -> Planner -> [Intent + Memory in parallel] -> Retrieval -> Reasoning -> Synthesis -> Guardrails -> Finalize')
print('Expected: Intent & Memory run simultaneously, retrieval can retry\n')

query2 = {
    'content': 'How should I implement OAuth2 authentication in a REST API for a financial services platform?',
    'text': 'How should I implement OAuth2 authentication in a REST API for a financial services platform?',
    'metadata': {'type': 'standard'}
}

print(f'Sending: "{query2["content"][:60]}..."')
try:
    response2 = requests.post(
        f'{BASE_URL}/api/query?session_id={session_id}',
        json=query2,
        timeout=60
    )

    if response2.status_code == 200:
        result2 = response2.json()
        print('OK: Query processed successfully!')
        response_preview = result2.get("response", "N/A")
        if isinstance(response_preview, dict):
            response_preview = response_preview.get("text") or json.dumps(response_preview)
        print(f'   Response: {str(response_preview)[:200]}...')
    else:
        print(f'ERROR: {response2.status_code} - {response2.text[:200]}')
except Exception as e:
    print(f'EXCEPTION: {e}')

time.sleep(2)

# TEST 3: ADAPTIVE STRATEGY (Complex Query)
print('\n' + '=' * 90)
print('TEST 3: ADAPTIVE STRATEGY - Complex Query')
print('=' * 90)
print('Query Type: Complex')
print('Expected Flow: Ingestion -> Planner -> [Intent + Memory parallel] -> Retrieval (with retries) -> Reasoning -> Synthesis (with refinement) -> Guardrails -> Finalize')
print('Expected: Maximum parallelization, retrieval retries, synthesis refinement, conditional routing\n')

query3 = {
    'content': '''I need comprehensive guidance on implementing a production-ready distributed microservices 
architecture for a high-traffic e-commerce platform. The system should include API gateway patterns, 
service mesh for inter-service communication, event-driven architecture using message queues, 
distributed tracing and monitoring, circuit breakers for fault tolerance, auto-scaling strategies, 
and database per service pattern. Please also cover security best practices, deployment strategies 
using containers and Kubernetes, and how to handle eventual consistency across services.''',
    'text': 'I need comprehensive guidance on implementing a production-ready distributed microservices architecture...',
    'metadata': {'type': 'complex'}
}

print(f'Sending: "{query3["content"][:80]}..."')
try:
    response3 = requests.post(
        f'{BASE_URL}/api/query?session_id={session_id}',
        json=query3,
        timeout=120
    )

    if response3.status_code == 200:
        result3 = response3.json()
        print('OK: Query processed successfully!')
        response_preview = result3.get("response", "N/A")
        if isinstance(response_preview, dict):
            response_preview = response_preview.get("text") or json.dumps(response_preview)
        print(f'   Response: {str(response_preview)[:200]}...')
    else:
        print(f'ERROR: {response3.status_code} - {response3.text[:200]}')
except Exception as e:
    print(f'EXCEPTION: {e}')

# Summary
print('\n' + '=' * 90)
print('ALL TESTS COMPLETE!')
print('=' * 90)
print(f'''
SUMMARY:
   - Session ID: {session_id}
   - Queries Sent: 3
   - Test 1: Serial Strategy (simple query)
   - Test 2: Parallel Strategy (standard query)
   - Test 3: Adaptive Strategy (complex query)

VIEW TRACES IN LANGSMITH:
   1. Go to: https://smith.langchain.com/
   2. Select project: 'collaborative-agent-system'
   3. Click 'Threads' tab
   4. Search for session: {session_id}
   5. Expand the thread to see all 3 queries
   6. Click on each query to see the complete agent flow

WHAT TO LOOK FOR IN TRACES:
   - Test 1 (Serial): Linear execution, one agent at a time
   - Test 2 (Parallel): Intent & Memory with overlapping timestamps
   - Test 3 (Adaptive): Possible retrieval retries, conditional routing
   - All 9 nodes: Ingestion -> Planner -> Intent -> Memory -> Retrieval -> Reasoning -> Synthesis -> Guardrails -> Finalize
   - LangSmith metadata: session_id, user_id, strategy

Note: Traces appear in UI within 5-10 seconds
''')
print('=' * 90)
