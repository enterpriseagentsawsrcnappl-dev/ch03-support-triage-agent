import pytest
from fastapi.testclient import TestClient

from app import main
from app.config import Settings
from app.llm import OfflineModel
from app.agent import SupportTriageAgent
from app.seed import seed
from app.store import MemoryStore


@pytest.fixture
def client(monkeypatch):
    store = MemoryStore()
    seed(store)
    settings = Settings(model_provider="offline")
    main._state["store"] = store
    main._state["agent"] = SupportTriageAgent(store, OfflineModel(), settings)
    return TestClient(main.app)


def test_health(client):
    assert client.get("/health/live").json() == {"status": "ok"}


def test_missing_account_header_is_unauthenticated(client):
    r = client.post("/v1/conversations/messages", json={"message": "bill"})
    assert r.status_code == 401 and r.json()["code"] == "unauthenticated"


def test_message_returns_reply_with_trace(client):
    r = client.post("/v1/conversations/messages", json={"message": "bill is wrong"}, headers={"X-Account-Id": "ACC-100001"})
    body = r.json()
    assert r.status_code == 200 and "trace" in body and body["handoff"] is False


def test_empty_message_is_rejected(client):
    r = client.post("/v1/conversations/messages", json={"message": ""}, headers={"X-Account-Id": "ACC-100001"})
    assert r.status_code == 422


def test_ticket_create_and_list(client):
    h = {"X-Account-Id": "ACC-100001"}
    created = client.post("/v1/tickets", json={"summary": "bill wrong", "intent": "billing"}, headers=h)
    assert created.status_code == 201
    assert [t["id"] for t in client.get("/v1/tickets", headers=h).json()] == [created.json()["id"]]


def test_account_endpoint_and_not_found(client):
    assert client.get("/v1/account", headers={"X-Account-Id": "ACC-100001"}).json()["plan"] == "Standard"
    r = client.get("/v1/account", headers={"X-Account-Id": "ACC-999999"})
    assert r.status_code == 404


def test_openapi_documents_every_route(client):
    spec = client.get("/openapi.json").json()
    for path in ("/v1/account", "/v1/conversations/messages", "/v1/tickets"):
        assert path in spec["paths"]
        assert "summary" in next(iter(spec["paths"][path].values()))
