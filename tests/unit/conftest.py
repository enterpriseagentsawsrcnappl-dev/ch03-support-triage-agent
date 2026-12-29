import pytest

from app.config import Settings
from app.agent import SupportTriageAgent
from app.llm import OfflineModel
from app.seed import seed
from app.store import MemoryStore


@pytest.fixture
def store():
    s = MemoryStore()
    seed(s)
    return s


@pytest.fixture
def settings():
    return Settings(model_provider="offline", handoff_confidence=0.6)


@pytest.fixture
def agent(store, settings):
    return SupportTriageAgent(store, OfflineModel(), settings)
