"""MCP server exposing the triage tools (Model Context Protocol, official Python SDK / FastMCP).

Run over stdio for an MCP client:  python -m app.mcp_server
The store is injected by the host; tools never take a tenant or account from the model
except the account the host has verified (see `account_id` in each tool's schema).
"""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from app import tools as triage_tools
from app.config import get_settings
from app.store import Store, build_store

mcp = FastMCP("support-triage")
_store: Store | None = None


def bind_store(store: Store) -> None:
    global _store
    _store = store


def _s() -> Store:
    global _store
    if _store is None:
        bind_store(build_store(get_settings().database_url))
    assert _store is not None
    return _store


@mcp.tool(name="account.summary")
def account_summary(account_id: str) -> dict[str, Any] | None:
    """Plan, status and open ticket count for a verified account."""
    return triage_tools.get_account_summary(_s(), account_id)


@mcp.tool(name="knowledge.search")
def knowledge_search(query: str) -> list[dict[str, Any]]:
    """Support articles that match the query, with ids for citation."""
    return triage_tools.search_articles(_s(), query)


@mcp.tool(name="ticket.create")
def ticket_create(account_id: str, summary: str, intent: str) -> dict[str, Any]:
    """Open a support ticket for a verified account. The summary is masked before storage."""
    return triage_tools.create_ticket(_s(), account_id, summary, intent)


if __name__ == "__main__":
    mcp.run()
