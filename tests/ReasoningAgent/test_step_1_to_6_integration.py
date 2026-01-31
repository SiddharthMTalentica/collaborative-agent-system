"""
Integration test: Steps 1-6 end-to-end for ReasoningAgent.
Run with:
  python tests/ReasoningAgent/test_step_1_to_6_integration.py
"""

import asyncio
import sys
from pathlib import Path
from uuid import uuid4
from typing import Dict, Any, List
from unittest.mock import patch

# Ensure repo root is on sys.path
sys.path.append(str(Path(__file__).resolve().parents[2]))

from sqlalchemy import select

from agents import reasoning_agent as reasoning_module
from agents.reasoning_agent import ReasoningAgent
from services.llm_provider import BaseLLMProvider
from services.vector_store import vector_store
from database import AsyncSessionLocal
from database.models import User, Session, Query, EpisodicMemory, SemanticMemory


class DummyLLMProvider(BaseLLMProvider):
    async def generate(self, prompt: str, system_prompt: str = None, **kwargs) -> str:
        return "ok"

    async def generate_json(self, prompt: str, system_prompt: str = None, **kwargs) -> Dict[str, Any]:
        return {
            "key_findings": ["f1"],
            "correlations": ["c1"],
            "root_cause_hypothesis": "payments gateway instability",
            "recommended_actions": ["check gateway logs"],
            "confidence": 0.6,
            "requires_escalation": False,
            "reasoning": "ok"
        }

    async def generate_stream(self, prompt: str, system_prompt: str = None, **kwargs):
        yield "ok"

    async def embed(self, text: str) -> List[float]:
        return [0.0]

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [[0.0] for _ in texts]


def _zero_embedding(dim: int = 1536) -> List[float]:
    return [0.0] * dim


async def seed_db() -> Dict[str, Any]:
    async with AsyncSessionLocal() as db:
        user = User(
            id=uuid4(),
            username=f"test_reasoning_user_{uuid4()}",
            email=f"test_reasoning_user_{uuid4()}@example.com",
            hashed_password="x"
        )
        db.add(user)
        await db.flush()

        session = Session(
            id=uuid4(),
            user_id=user.id,
            session_token=f"test-session-{uuid4()}"
        )
        db.add(session)
        await db.flush()

        query = Query(
            id=uuid4(),
            session_id=session.id,
            user_id=user.id,
            query_text="ERR500 on payments"
        )
        db.add(query)
        await db.flush()

        episodic = EpisodicMemory(
            id=uuid4(),
            session_id=session.id,
            query_id=query.id,
            memory_type="query",
            content="payments incident ERR500 last week",
            embedding=_zero_embedding(),
            memory_metadata={"test_seed": True}
        )
        semantic = SemanticMemory(
            id=uuid4(),
            concept="payments",
            description="payments service overview",
            embedding=_zero_embedding(),
            semantic_metadata={"test_seed": True}
        )
        db.add_all([episodic, semantic])
        await db.commit()

        epi_rows = (await db.execute(select(EpisodicMemory).limit(5))).scalars().all()
        sem_rows = (await db.execute(select(SemanticMemory).limit(5))).scalars().all()

        episodic_mem = [{"content": row.content} for row in epi_rows]
        semantic_mem = [{"concept": row.concept, "description": row.description} for row in sem_rows]

    return {
        "session_id": str(session.id),
        "query_id": str(query.id),
        "episodic_memory": episodic_mem,
        "semantic_memory": semantic_mem
    }


def seed_vector_store() -> List[Dict[str, Any]]:
    vector_store.connect()
    doc_ids = [f"test-doc-{uuid4()}", f"test-doc-{uuid4()}"]
    docs = [
        "ERR500 in payments service",
        "ERR500 repeated in payments API"
    ]
    embeddings = [_zero_embedding(), _zero_embedding()]
    metadatas = [{"source": "kb"}, {"source": "runbook"}]

    vector_store.add_documents(
        ids=doc_ids,
        embeddings=embeddings,
        documents=docs,
        metadatas=metadatas
    )

    return [
        {"id": doc_ids[0], "content": docs[0], "metadata": metadatas[0], "similarity": 0.9},
        {"id": doc_ids[1], "content": docs[1], "metadata": metadatas[1], "similarity": 0.9}
    ]


async def run_test() -> None:
    db_data = await seed_db()
    retrieved_docs = seed_vector_store()

    agent = ReasoningAgent(DummyLLMProvider(api_key="x", model="x"))
    agent.max_episodic = 2
    agent.max_semantic = 1

    input_data = {"text": "ERR500 on payments", "metadata": {}}
    context = {
        "session_id": db_data["session_id"],
        "query_id": db_data["query_id"],
        "intent": {"entities": {"error_code": "ERR500", "service": "payments"}},
        "retrieval": {"retrieved_documents": retrieved_docs},
        "memory": {
            "episodic_memory": db_data["episodic_memory"],
            "semantic_memory": db_data["semantic_memory"],
            "working_memory": [{"type": "context", "data": "ctx"}]
        }
    }

    with patch.object(reasoning_module.logger, "info") as mock_info:
        output = await agent._execute(input_data, context)

    # Step 1: output schema
    required = [
        "key_findings",
        "correlations",
        "root_cause_hypothesis",
        "recommended_actions",
        "confidence",
        "requires_escalation",
        "reasoning",
    ]
    for key in required:
        assert key in output

    # Step 2: signals/patterns (implicit via correlations in output)
    assert isinstance(output["correlations"], list)

    # Step 3: memory trim (ensure we didn't exceed limits in context)
    selected = agent._select_memory_context(context["memory"])
    assert len(selected["episodic_memory"]) == 2
    assert len(selected["semantic_memory"]) == 1

    # Step 4/6: event logs emitted
    events = []
    for call in mock_info.call_args_list:
        if call.args and call.args[0] == "reasoning_event":
            extra = call.kwargs.get("extra", {})
            events.append(extra.get("event"))
    for ev in ["inputs.received", "correlations.top", "evidence.top", "hypothesis.list", "output.final"]:
        assert ev in events

    # Step 5: escalation logic (should be False with confidence 0.6 + evidence)
    assert output["requires_escalation"] is False


if __name__ == "__main__":
    asyncio.run(run_test())