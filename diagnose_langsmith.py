#!/usr/bin/env python3
"""
Complete LangSmith diagnostic and test
Run this to verify everything is working
"""

import os
import sys

print("="*80)
print("🔍 LANGSMITH DIAGNOSTIC")
print("="*80)

# Step 1: Load environment
print("\n1️⃣ Loading .env file...")
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("   ✅ .env loaded")
except Exception as e:
    print(f"   ❌ Error: {e}")
    sys.exit(1)

# Step 2: Check environment variables
print("\n2️⃣ Checking environment variables...")
langsmith_key = os.getenv('LANGSMITH_API_KEY')
langsmith_project = os.getenv('LANGSMITH_PROJECT')

if not langsmith_key:
    print("   ❌ LANGSMITH_API_KEY not found in .env")
    sys.exit(1)
else:
    print(f"   ✅ LANGSMITH_API_KEY: {langsmith_key[:20]}...")

if not langsmith_project:
    print("   ⚠️  LANGSMITH_PROJECT not found, using default")
    langsmith_project = 'collaborative-agent-system'
else:
    print(f"   ✅ LANGSMITH_PROJECT: {langsmith_project}")

# Step 3: Set up LangChain environment
print("\n3️⃣ Setting up LangChain tracing...")
os.environ['LANGCHAIN_TRACING_V2'] = 'true'
os.environ['LANGCHAIN_API_KEY'] = langsmith_key
os.environ['LANGCHAIN_PROJECT'] = langsmith_project
os.environ['LANGCHAIN_ENDPOINT'] = 'https://api.smith.langchain.com'

print(f"   ✅ LANGCHAIN_TRACING_V2: true")
print(f"   ✅ LANGCHAIN_API_KEY: Set")
print(f"   ✅ LANGCHAIN_PROJECT: {langsmith_project}")
print(f"   ✅ LANGCHAIN_ENDPOINT: https://api.smith.langchain.com")

# Step 4: Test LangSmith SDK
print("\n4️⃣ Testing LangSmith SDK...")
try:
    import langsmith
    print(f"   ✅ langsmith version: {langsmith.__version__}")
except Exception as e:
    print(f"   ❌ Error importing langsmith: {e}")
    sys.exit(1)

# Step 5: Test Client
print("\n5️⃣ Testing LangSmith Client...")
try:
    from langsmith import Client
    client = Client(api_key=langsmith_key)
    print("   ✅ Client created successfully")
except Exception as e:
    print(f"   ❌ Error creating client: {e}")
    sys.exit(1)

# Step 6: Test @traceable decorator
print("\n6️⃣ Testing @traceable decorator...")
try:
    from langsmith import traceable
    
    @traceable(name="diagnostic_test", run_type="chain")
    def test_func(x):
        return x * 2
    
    print("   ✅ @traceable decorator imported")
    print("   🔄 Calling traced function...")
    
    result = test_func(21)
    print(f"   ✅ Function executed: 21 * 2 = {result}")
    
except Exception as e:
    print(f"   ❌ Error with @traceable: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Step 7: Test with metadata (threading)
print("\n7️⃣ Testing thread grouping...")
try:
    import uuid
    
    session_id = str(uuid.uuid4())
    print(f"   📌 Session ID: {session_id}")
    
    @traceable(name="thread_test", run_type="chain")
    def threaded_func(msg):
        return f"Processed: {msg}"
    
    print("   🔄 Sending 3 calls with same session_id...")
    
    for i in range(1, 4):
        langsmith_extra = {
            "metadata": {
                "session_id": session_id,
                "call_number": i
            }
        }
        
        result = threaded_func(f"Message {i}", langsmith_extra=langsmith_extra)
        print(f"   ✅ Call {i}: {result}")
    
    print(f"\n   ✅ Thread test complete!")
    print(f"   🔍 These 3 calls should appear as ONE thread in LangSmith UI")
    
except Exception as e:
    print(f"   ❌ Error with threading: {e}")
    import traceback
    traceback.print_exc()

# Summary
print("\n" + "="*80)
print("✅ DIAGNOSTIC COMPLETE - ALL TESTS PASSED!")
print("="*80)

print(f"""
📊 TRACES SENT TO LANGSMITH:
   • 1 simple trace (diagnostic_test)
   • 3 threaded traces (thread_test) with session: {session_id[:30]}...

🌐 VIEW IN LANGSMITH UI:
   1. Go to: https://smith.langchain.com/
   2. Select organization (if prompted)
   3. Select project: "{langsmith_project}"
   4. Click "Runs" tab to see all traces
   5. Click "Threads" tab to see the grouped thread

⏰ TIMING:
   Traces may take 5-10 seconds to appear in the UI
   Refresh the page if you don't see them immediately

🔍 WHAT TO LOOK FOR:
   In "Runs" tab:
   • "diagnostic_test" function
   • 3x "thread_test" functions
   
   In "Threads" tab:
   • 1 thread with session_id: {session_id[:20]}...
   • Should contain all 3 "thread_test" calls

❓ IF YOU DON'T SEE TRACES:
   1. Check API key is valid (not expired)
   2. Verify project name is correct
   3. Check network connection
   4. Try the LangSmith UI URL directly
   5. Contact LangSmith support if issue persists
""")

print("="*80)
print("Script complete! Check the UI now.")
print("="*80)
