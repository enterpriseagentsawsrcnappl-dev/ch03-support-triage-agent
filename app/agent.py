"""Support triage agent: one turn of conversation.

Loop: classify intent -> decide (answer from articles, offer a ticket, or hand off) -> mask -> reply.
The agent records every tool call so the trace can be audited. It never widens its own access:
the account comes from the verified session, not from the message.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.config import Settings
from app.llm import ChatModel
from app.store import Store
from app.tools import create_ticket, get_account_summary, mask_sensitive, search_articles


@dataclass
class Reply:
    answer: str
    intent: str
    confidence: float
    handoff: bool
    reason: str
    citations: list[dict[str, Any]] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)
    ticket_id: str | None = None


class SupportTriageAgent:
    def __init__(self, store: Store, model: ChatModel, settings: Settings) -> None:
        self._store = store
        self._model = model
        self._settings = settings

    def handle(self, account_id: str, message: str) -> Reply:
        trace: list[str] = []
        account = get_account_summary(self._store, account_id)
        trace.append(f"account_lookup:{'found' if account else 'missing'}")
        if account is None:
            return self._handoff(message, "unknown account", "general", 0.0, trace)

        if self._model.wants_person(message):
            trace.append("person_requested")
            return self._handoff(message, "customer asked for a person", "general", 1.0, trace)

        intent, confidence = self._model.classify(message)
        trace.append(f"classified:{intent}:{confidence:.2f}")
        if confidence < self._settings.handoff_confidence:
            return self._handoff(message, "low confidence", intent, confidence, trace)

        articles = search_articles(self._store, message)
        trace.append(f"articles:{len(articles)}")
        if not articles:
            return self._handoff(message, "no article matched", intent, confidence, trace)

        answer = f"{articles[0]['title']}: {articles[0]['excerpt']}"
        return Reply(
            answer=mask_sensitive(answer), intent=intent, confidence=confidence, handoff=False,
            reason="answered from articles", citations=articles, trace=trace,
        )

    def open_ticket(self, account_id: str, message: str, intent: str) -> dict[str, Any]:
        """Explicit write action, requested by the customer through the API or the MCP tool."""
        return create_ticket(self._store, account_id, message, intent)

    def _handoff(self, message: str, reason: str, intent: str, confidence: float, trace: list[str]) -> Reply:
        trace.append("handoff")
        return Reply(
            answer="I'm connecting you with a member of our support team, who will take it from here.",
            intent=intent, confidence=confidence, handoff=True, reason=reason, trace=trace,
        )
