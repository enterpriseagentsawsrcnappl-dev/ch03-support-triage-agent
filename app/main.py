"""HTTP API for the support triage agent. Swagger UI is served at /docs, OpenAPI at /openapi.json."""

from __future__ import annotations

from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app import mcp_server
from app.agent import SupportTriageAgent
from app.config import Settings, get_settings
from app.llm import build_model
from app.seed import seed
from app.store import Store, build_store
from app.tools import get_account_summary

app = FastAPI(
    title="Customer Support Triage Agent (ch03)",
    version="0.1.0",
    description="Answers customer questions from support articles, opens tickets on request, "
                "and hands off to a person when unsure. PRD: PRD-CH03-SUPPORT-TRIAGE-AGENT.",
)


class MessageIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000, description="The customer's message.", examples=["My bill looks wrong"])


class CitationOut(BaseModel):
    id: str
    title: str
    excerpt: str


class ReplyOut(BaseModel):
    answer: str = Field(description="Masked answer or handoff text.")
    intent: str
    confidence: float
    handoff: bool
    reason: str
    citations: list[CitationOut]
    trace: list[str] = Field(description="Ordered steps the agent took (no personal data).")


class TicketIn(BaseModel):
    summary: str = Field(min_length=1, max_length=500)
    intent: str = Field(default="general", max_length=40)


class TicketOut(BaseModel):
    id: str
    account_id: str
    summary: str
    intent: str
    status: str


class AccountOut(BaseModel):
    account_id: str
    plan: str
    status: str
    open_tickets: int


class ErrorOut(BaseModel):
    code: str
    message: str


_state: dict[str, Any] = {}


def get_store() -> Store:
    return _state["store"]


def get_agent() -> SupportTriageAgent:
    return _state["agent"]


def get_account_id(request: Request) -> str:
    """The verified account comes from the X-Account-Id header set by the gateway, never from the body."""
    account_id = request.headers.get("X-Account-Id")
    if not account_id:
        raise HTTPException(status_code=401, detail={"code": "unauthenticated", "message": "X-Account-Id header is required"})
    return account_id


@app.on_event("startup")
def startup() -> None:
    settings: Settings = get_settings()
    store = build_store(settings.database_url)
    seed(store)
    _state["store"] = store
    _state["agent"] = SupportTriageAgent(store, build_model(settings), settings)
    mcp_server.bind_store(store)


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, dict) else {"code": "error", "message": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content=detail)


@app.get("/health/live", tags=["health"], summary="Liveness probe")
def live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"], summary="Readiness probe")
def ready() -> dict[str, Any]:
    return {"status": "ok", "model": get_settings().model_provider, "store": "postgres" if get_settings().database_url else "memory"}


@app.get("/v1/account", response_model=AccountOut, tags=["accounts"], summary="Summary of the verified account",
         responses={401: {"model": ErrorOut}, 404: {"model": ErrorOut}})
def account(account_id: str = Depends(get_account_id)) -> AccountOut:
    summary = get_account_summary(get_store(), account_id)
    if summary is None:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "account not found"})
    return AccountOut(**summary)


@app.post("/v1/conversations/messages", response_model=ReplyOut, tags=["conversations"],
          summary="Send a customer message and get the agent's reply",
          responses={401: {"model": ErrorOut}})
def send_message(body: MessageIn, account_id: str = Depends(get_account_id)) -> ReplyOut:
    reply = get_agent().handle(account_id, body.message)
    return ReplyOut(
        answer=reply.answer, intent=reply.intent, confidence=reply.confidence, handoff=reply.handoff,
        reason=reply.reason, citations=[CitationOut(**c) for c in reply.citations], trace=reply.trace,
    )


@app.post("/v1/tickets", response_model=TicketOut, status_code=201, tags=["tickets"],
          summary="Open a support ticket for the verified account", responses={401: {"model": ErrorOut}})
def create_ticket_route(body: TicketIn, account_id: str = Depends(get_account_id)) -> TicketOut:
    ticket = get_agent().open_ticket(account_id, body.summary, body.intent)
    return TicketOut(**ticket)


@app.get("/v1/tickets", response_model=list[TicketOut], tags=["tickets"], summary="List tickets for the verified account",
         responses={401: {"model": ErrorOut}})
def list_tickets(account_id: str = Depends(get_account_id), store: Store = Depends(get_store)) -> list[TicketOut]:
    return [TicketOut(**t) for t in store.list("ticket") if t["account_id"] == account_id]
