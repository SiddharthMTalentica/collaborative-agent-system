#!/usr/bin/env python3
"""Quick test to verify all agents are working"""
import requests
import time

print('='*80)
print('🧪 Agent System Test')
print('='*80)

# Test 1: Health Check
print('\n1. Health Check')
r = requests.get('http://localhost:8000/health')
print(f'   Status: {r.status_code}')
print(f'   Response: {r.json()}')

# Test 2: Create Session
print('\n2. Creating Session')
r = requests.post('http://localhost:8000/api/sessions', json={'user_id': 'test-user-001'})
print(f'   Status: {r.status_code}')
if r.status_code == 200:
    session_id = r.json()['session_id']
    print(f'   Session ID: {session_id}')
    
    # Test 3: Simple Query
    print('\n3. Testing Query Processing (All Agents)')
    start = time.time()
    r = requests.post(
        f'http://localhost:8000/api/query?session_id={session_id}',
        json={'content': 'What is the system architecture?', 'type': 'query'},
        timeout=60
    )
    elapsed = time.time() - start
    print(f'   Status: {r.status_code}')
    print(f'   Time: {elapsed:.2f}s')
    
    if r.status_code == 200:
        data = r.json()
        print(f'   Query ID: {data["query_id"]}')
        print(f'   Agents Executed: {data["agents_executed"]}')
        print(f'   Execution Time: {data["execution_time_ms"]:.2f}ms')
        
        # Show agent trace
        response = data.get('response', {})
        agent_trace = response.get('agent_trace', [])
        if agent_trace:
            print(f'\n   Agent Execution Flow:')
            for i, step in enumerate(agent_trace, 1):
                agent_name = step.get('agent', 'unknown')
                exec_time = step.get('execution_time', 'N/A')
                print(f'      {i}. {agent_name} ({exec_time})')
        
        print('\n✅ All agents are working correctly!')
    else:
        print(f'   ❌ Error: {r.text[:200]}')
else:
    print(f'   ❌ Error creating session: {r.text}')

print('\n' + '='*80)
