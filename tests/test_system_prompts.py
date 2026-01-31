"""
Test file to demonstrate the system prompts and user query that forces all agents to activate.
This ensures proper LangSmith visualization with nested spans and agent tree structure.
"""

# This is the user prompt crafted to force every agent to activate
USER_QUERY = """
User Query:
"How should REST API authentication be implemented for a production-grade fintech platform?"

Execution Instructions:
1. Normalize and enrich the input.
2. Identify user intent and required system capabilities.
3. Create a step-by-step execution plan.
4. Retrieve best practices, security standards, and real-world patterns.
5. Check memory for prior related context or policies.
6. Correlate findings and reason about trade-offs.
7. Produce a structured, actionable final answer.
8. Apply safety and compliance checks before responding.

Constraints:
- Use evidence-based reasoning.
- Highlight security risks and mitigations.
- Prefer industry standards (OAuth2, JWT, mTLS, etc.).
- If uncertainty exists, surface it explicitly.
"""


def get_master_system_prompt():
    """
    Returns the master system prompt that should be used at LangGraph entry.
    Use this in your ingestion agent or graph entry node.
    """
    from agents.ingestion_agent import MASTER_SYSTEM_PROMPT
    return MASTER_SYSTEM_PROMPT


def get_agent_prompts():
    """
    Returns all agent-specific prompts for reference.
    These are already integrated into each agent class.
    """
    from agents.ingestion_agent import AGENT_SYSTEM_PROMPT as INGESTION_PROMPT
    from agents.intent_agent import AGENT_SYSTEM_PROMPT as INTENT_PROMPT
    from agents.planner_agent import AGENT_SYSTEM_PROMPT as PLANNER_PROMPT
    from agents.retrieval_agent import AGENT_SYSTEM_PROMPT as RETRIEVAL_PROMPT
    from agents.memory_agent import AGENT_SYSTEM_PROMPT as MEMORY_PROMPT
    from agents.reasoning_agent import AGENT_SYSTEM_PROMPT as REASONING_PROMPT
    from agents.synthesis_agent import AGENT_SYSTEM_PROMPT as SYNTHESIS_PROMPT
    from agents.guardrails_agent import AGENT_SYSTEM_PROMPT as GUARDRAILS_PROMPT
    
    return {
        'ingestion': INGESTION_PROMPT,
        'intent': INTENT_PROMPT,
        'planner': PLANNER_PROMPT,
        'retrieval': RETRIEVAL_PROMPT,
        'memory': MEMORY_PROMPT,
        'reasoning': REASONING_PROMPT,
        'synthesis': SYNTHESIS_PROMPT,
        'guardrails': GUARDRAILS_PROMPT
    }


async def test_full_agent_flow():
    """
    Example test that demonstrates the full agent flow with system prompts.
    This will create proper LangSmith traces with named nodes.
    """
    import asyncio
    from agents.ingestion_agent import IngestionAgent, MASTER_SYSTEM_PROMPT
    from agents.intent_agent import IntentAgent
    from agents.planner_agent import PlannerAgent
    from agents.retrieval_agent import RetrievalAgent
    from agents.memory_agent import MemoryAgent
    from agents.reasoning_agent import ReasoningAgent
    from agents.synthesis_agent import SynthesisAgent
    from agents.guardrails_agent import GuardrailsAgent
    from services.llm_provider import OpenAIProvider
    from config import settings
    
    # Initialize LLM provider
    llm_provider = OpenAIProvider(
        api_key=settings.openai_api_key,
        model=settings.openai_model
    )
    
    # Initialize all agents
    ingestion = IngestionAgent()
    intent = IntentAgent(llm_provider)
    planner = PlannerAgent()
    retrieval = RetrievalAgent()
    memory = MemoryAgent()
    reasoning = ReasoningAgent(llm_provider)
    synthesis = SynthesisAgent(llm_provider)
    guardrails = GuardrailsAgent()
    
    # Prepare input using the master system prompt
    input_data = {
        'type': 'query',
        'content': USER_QUERY,
        'metadata': {
            'system_prompt': MASTER_SYSTEM_PROMPT,
            'force_all_agents': True
        }
    }
    
    context = {
        'session_id': 'test-session-123',
        'user_id': 'test-user',
        'db': None  # Would be AsyncSession in production
    }
    
    print("=" * 80)
    print("TESTING FULL AGENT FLOW WITH SYSTEM PROMPTS")
    print("=" * 80)
    print(f"\nMaster System Prompt: {MASTER_SYSTEM_PROMPT[:100]}...")
    print(f"\nUser Query: {USER_QUERY[:150]}...\n")
    print("=" * 80)
    
    try:
        # Execute agents sequentially (in production, this would be via LangGraph)
        print("\n1. Executing IngestionAgent...")
        result1 = await ingestion.execute(input_data, context)
        print(f"   ✓ Agent prompt available: {hasattr(ingestion, 'system_prompt')}")
        print(f"   ✓ Master prompt available: {hasattr(ingestion, 'master_prompt')}")
        
        print("\n2. Executing IntentAgent...")
        result2 = await intent.execute(result1.get('normalized_input', {}), context)
        print(f"   ✓ Agent prompt available: {hasattr(intent, 'system_prompt')}")
        
        print("\n3. Executing PlannerAgent...")
        context['intent'] = result2
        result3 = await planner.execute(result1.get('normalized_input', {}), context)
        print(f"   ✓ Agent prompt available: {hasattr(planner, 'system_prompt')}")
        
        print("\n4. Executing MemoryAgent...")
        result4 = await memory.execute(result1.get('normalized_input', {}), context)
        print(f"   ✓ Agent prompt available: {hasattr(memory, 'system_prompt')}")
        context['memory'] = result4
        
        print("\n5. Executing RetrievalAgent...")
        result5 = await retrieval.execute(result1.get('normalized_input', {}), context)
        print(f"   ✓ Agent prompt available: {hasattr(retrieval, 'system_prompt')}")
        context['retrieval'] = result5
        
        print("\n6. Executing ReasoningAgent...")
        result6 = await reasoning.execute(result1.get('normalized_input', {}), context)
        print(f"   ✓ Agent prompt available: {hasattr(reasoning, 'system_prompt')}")
        context['reasoning'] = result6
        
        print("\n7. Executing SynthesisAgent...")
        result7 = await synthesis.execute(result1.get('normalized_input', {}), context)
        print(f"   ✓ Agent prompt available: {hasattr(synthesis, 'system_prompt')}")
        context['synthesis'] = result7
        
        print("\n8. Executing GuardrailsAgent...")
        result8 = await guardrails.execute(result1.get('normalized_input', {}), context)
        print(f"   ✓ Agent prompt available: {hasattr(guardrails, 'system_prompt')}")
        
        print("\n" + "=" * 80)
        print("✓ ALL AGENTS EXECUTED SUCCESSFULLY")
        print("=" * 80)
        print("\n📊 Check LangSmith for visualization:")
        print("   - Each agent should appear as a named node")
        print("   - Nested spans for LLM calls")
        print("   - Tree structure like Image 1")
        print("   - Thread grouping by session_id")
        print("=" * 80)
        
        return {
            'success': True,
            'final_result': result8,
            'all_agents_executed': True
        }
        
    except Exception as e:
        print(f"\n❌ Error during execution: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            'success': False,
            'error': str(e)
        }


def print_all_prompts():
    """Print all system prompts for documentation"""
    print("\n" + "=" * 80)
    print("MASTER SYSTEM PROMPT (for LangGraph entry)")
    print("=" * 80)
    print(get_master_system_prompt())
    
    print("\n" + "=" * 80)
    print("AGENT-SPECIFIC PROMPTS")
    print("=" * 80)
    
    prompts = get_agent_prompts()
    for agent_name, prompt in prompts.items():
        print(f"\n--- {agent_name.upper()} ---")
        print(prompt)
    
    print("\n" + "=" * 80)
    print("USER QUERY (forces all agents)")
    print("=" * 80)
    print(USER_QUERY)


if __name__ == "__main__":
    import asyncio
    
    # Print all prompts for reference
    print_all_prompts()
    
    # Run the test
    print("\n\nRunning full agent flow test...\n")
    result = asyncio.run(test_full_agent_flow())
    
    print(f"\n\nTest Result: {'SUCCESS' if result['success'] else 'FAILED'}")
