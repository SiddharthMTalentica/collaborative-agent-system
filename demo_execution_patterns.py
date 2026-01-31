#!/usr/bin/env python3
"""
Visual demonstration of agent execution patterns
Run this to see a simulated visualization of how agents execute
"""

import asyncio
import time
from datetime import datetime

def print_header(title):
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80 + "\n")

def print_agent(name, status="running", indent=0):
    """Print agent status with visual indicator"""
    icons = {
        "running": "🔄",
        "complete": "✅",
        "waiting": "⏳",
        "parallel": "⚡"
    }
    icon = icons.get(status, "▪️")
    spaces = "  " * indent
    print(f"{spaces}{icon} {name}")

async def simulate_agent(name, duration=0.5, indent=0):
    """Simulate agent execution"""
    print_agent(name, "running", indent)
    await asyncio.sleep(duration)
    print_agent(name, "complete", indent)
    return f"{name}_result"

async def demo_sequential():
    """Demonstrate sequential execution"""
    print_header("SEQUENTIAL EXECUTION (Serial Strategy)")
    print("Query Type: SIMPLE")
    print("Pattern: Agents run one at a time, each waits for previous")
    print("Use Case: Quick queries that don't need complex processing\n")
    
    start = time.time()
    
    print("Starting workflow...\n")
    await simulate_agent("Ingestion")
    await simulate_agent("Planner", indent=1)
    await simulate_agent("Intent", indent=1)
    await simulate_agent("Memory", indent=1)
    await simulate_agent("Retrieval", indent=1)
    await simulate_agent("Reasoning", indent=1)
    await simulate_agent("Synthesis", indent=1)
    await simulate_agent("Guardrails", indent=1)
    await simulate_agent("Finalize", indent=1)
    
    elapsed = time.time() - start
    print(f"\n⏱️  Total time: {elapsed:.1f}s (all sequential)")
    print("💡 Notice: Each agent waits for previous to complete")

async def demo_parallel():
    """Demonstrate parallel execution"""
    print_header("PARALLEL EXECUTION (Parallel Strategy)")
    print("Query Type: STANDARD")
    print("Pattern: Intent & Memory run simultaneously")
    print("Use Case: Standard queries needing efficient processing\n")
    
    start = time.time()
    
    print("Starting workflow...\n")
    await simulate_agent("Ingestion")
    await simulate_agent("Planner", indent=1)
    
    print("\n  ⚡ Starting parallel execution:")
    print_agent("Intent", "parallel", indent=2)
    print_agent("Memory", "parallel", indent=2)
    
    # Run Intent and Memory in parallel
    await asyncio.gather(
        simulate_agent("Intent", 0.5, indent=2),
        simulate_agent("Memory", 0.5, indent=2)
    )
    
    await simulate_agent("Retrieval", indent=1)
    await simulate_agent("Reasoning", indent=1)
    await simulate_agent("Synthesis", indent=1)
    await simulate_agent("Guardrails", indent=1)
    await simulate_agent("Finalize", indent=1)
    
    elapsed = time.time() - start
    print(f"\n⏱️  Total time: {elapsed:.1f}s")
    print("💡 Notice: Intent & Memory ran simultaneously, saving time")

async def demo_adaptive():
    """Demonstrate adaptive execution with retries"""
    print_header("ADAPTIVE EXECUTION (Complex Strategy)")
    print("Query Type: COMPLEX")
    print("Pattern: Parallel + Conditional routing + Retries")
    print("Use Case: Complex queries needing robust error handling\n")
    
    start = time.time()
    
    print("Starting workflow...\n")
    await simulate_agent("Ingestion")
    await simulate_agent("Planner", indent=1)
    
    print("\n  ⚡ Starting parallel execution:")
    await asyncio.gather(
        simulate_agent("Intent", 0.5, indent=2),
        simulate_agent("Memory", 0.5, indent=2)
    )
    
    # Simulate retrieval with retry
    print("\n  🔄 Retrieval with retry capability:")
    await simulate_agent("Retrieval (attempt 1)", 0.3, indent=2)
    print("    ⚠️  Low confidence, retrying...")
    await simulate_agent("Retrieval (attempt 2)", 0.3, indent=2)
    print_agent("Retrieval SUCCESS", "complete", indent=2)
    
    await simulate_agent("Reasoning", indent=1)
    
    # Simulate synthesis with potential retry
    print("\n  🔄 Synthesis with refinement:")
    await simulate_agent("Synthesis (attempt 1)", 0.3, indent=2)
    print("    ⚠️  Guardrails requested refinement...")
    await simulate_agent("Synthesis (attempt 2)", 0.3, indent=2)
    
    await simulate_agent("Guardrails", indent=1)
    await simulate_agent("Finalize", indent=1)
    
    elapsed = time.time() - start
    print(f"\n⏱️  Total time: {elapsed:.1f}s")
    print("💡 Notice: Retries and conditional routing for robustness")

async def demo_concurrent():
    """Demonstrate concurrent queries"""
    print_header("ASYNC CONCURRENT EXECUTION")
    print("Multiple queries with different sessions")
    print("Pattern: Completely independent workflows running simultaneously")
    print("Use Case: High throughput, multiple users\n")
    
    async def run_query(query_id, strategy):
        print(f"🚀 Query {query_id} [{strategy}]: Starting...")
        await asyncio.sleep(0.8)
        print(f"✅ Query {query_id} [{strategy}]: Complete!")
    
    start = time.time()
    
    print("Starting 3 concurrent queries...\n")
    
    # Run all 3 queries truly concurrently
    await asyncio.gather(
        run_query(1, "serial"),
        run_query(2, "parallel"),
        run_query(3, "parallel")
    )
    
    elapsed = time.time() - start
    print(f"\n⏱️  Total time: {elapsed:.1f}s for 3 queries")
    print("💡 Notice: All queries ran simultaneously, not sequentially")
    print(f"   If sequential: ~2.4s | Concurrent: {elapsed:.1f}s")

async def main():
    """Run all demonstrations"""
    print("\n" + "="*80)
    print("🎬 AGENT EXECUTION PATTERNS - VISUAL DEMONSTRATION")
    print("="*80)
    print("\nThis shows HOW agents execute in different patterns")
    print("Watch the timing and observe parallel vs sequential execution")
    
    await asyncio.sleep(1)
    
    # Demo 1: Sequential
    await demo_sequential()
    await asyncio.sleep(2)
    
    # Demo 2: Parallel
    await demo_parallel()
    await asyncio.sleep(2)
    
    # Demo 3: Adaptive
    await demo_adaptive()
    await asyncio.sleep(2)
    
    # Demo 4: Concurrent
    await demo_concurrent()
    
    # Summary
    print("\n" + "="*80)
    print("📊 SUMMARY")
    print("="*80)
    print("\n1️⃣  SEQUENTIAL (Serial)")
    print("   • Agents: One at a time")
    print("   • Speed: Slowest (~4.5s)")
    print("   • Use: Simple queries")
    
    print("\n2️⃣  PARALLEL")
    print("   • Agents: Intent + Memory simultaneous")
    print("   • Speed: Faster (~4.0s)")
    print("   • Use: Standard queries")
    
    print("\n3️⃣  ADAPTIVE (Complex)")
    print("   • Agents: Parallel + Retries + Conditional routing")
    print("   • Speed: Variable (depends on retries)")
    print("   • Use: Complex queries requiring robustness")
    
    print("\n4️⃣  ASYNC CONCURRENT")
    print("   • Queries: Multiple independent workflows")
    print("   • Speed: 3x faster than sequential")
    print("   • Use: Multiple users/sessions")
    
    print("\n" + "="*80)
    print("🎯 KEY TAKEAWAYS")
    print("="*80)
    print("""
    • Simple queries → Serial (fast, straightforward)
    • Standard queries → Parallel (optimized, efficient)
    • Complex queries → Adaptive (robust, with retries)
    • Multiple users → Concurrent (maximum throughput)
    
    All patterns use asyncio for non-blocking execution.
    Your orchestrator automatically chooses the right pattern!
    """)
    
    print("="*80)
    print("✅ Demonstration complete!")
    print("="*80 + "\n")

if __name__ == "__main__":
    asyncio.run(main())
