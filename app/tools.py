"""Tools the agent may call. Each tool is plain Python; the MCP server and the agent both use them.

Tools never accept an account or tenant from the model: the caller passes the account the
verified session belongs to. Write tools only create tickets and callbacks; nothing else.
"""

from __future__ import annotations

import re
from typing import Any

from app.store import Store

CARD_RE = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")  # 13-19 digits, starts and ends on a digit
ACCOUNT_RE = re.compile(r"\bACC-\d{6,10}\b")


def mask_sensitive(text: str) -> str:
    """Mask card-like numbers and account numbers before any reply or log line is written."""
    text = CARD_RE.sub(lambda m: "**** **** **** " + re.sub(r"\D", "", m.group(0))[-4:], text)
    text = ACCOUNT_RE.sub(lambda m: "ACC-******" + m.group(0)[-2:], text)
    return text


def get_account_summary(store: Store, account_id: str) -> dict[str, Any] | None:
    acct = store.get("account", account_id)
    if acct is None:
        return None
    return {"account_id": account_id, "plan": acct["plan"], "status": acct["status"], "open_tickets": acct.get("open_tickets", 0)}


def search_articles(store: Store, query: str, limit: int = 3) -> list[dict[str, Any]]:
    words = {w for w in re.findall(r"[a-z]+", query.lower()) if len(w) > 2}
    scored = []
    for article in store.list("article"):
        tags = set(article.get("tags", []))
        score = len(words & tags) + len(words & set(re.findall(r"[a-z]+", article["body"].lower())))
        if score:
            scored.append((score, article))
    scored.sort(key=lambda s: (-s[0], s[1]["id"]))
    return [{"id": a["id"], "title": a["title"], "excerpt": a["body"][:160]} for _, a in scored[:limit]]


def create_ticket(store: Store, account_id: str, summary: str, intent: str) -> dict[str, Any]:
    ticket = store.put("ticket", {"account_id": account_id, "summary": mask_sensitive(summary)[:500], "intent": intent, "status": "open"})
    acct = store.get("account", account_id)
    if acct is not None:
        acct["open_tickets"] = acct.get("open_tickets", 0) + 1
        store.put("account", acct)
    return ticket


def schedule_callback(store: Store, account_id: str, when: str) -> dict[str, Any]:
    return store.put("callback", {"account_id": account_id, "when": when[:40], "status": "scheduled"})
