import asyncio

from app import mcp_server
from app.seed import seed
from app.store import MemoryStore


def _tool_names():
    tools = asyncio.run(mcp_server.mcp.list_tools())
    return {t.name for t in tools}


def test_mcp_server_exposes_the_three_triage_tools():
    assert _tool_names() == {"account.summary", "knowledge.search", "ticket.create"}


def test_mcp_tools_use_the_bound_store():
    store = MemoryStore()
    seed(store)
    mcp_server.bind_store(store)
    result = asyncio.run(mcp_server.mcp.call_tool("knowledge.search", {"query": "password locked out"}))
    assert "kb-password-1" in str(result)
