"""Model adapter. The agent only needs `classify` and `draft`, so tests run offline.

OfflineModel is deterministic (keyword rules), used for tests and the local demo.
BedrockModel calls Amazon Bedrock through the Converse API when TRIAGE_MODEL_PROVIDER=bedrock.
"""

from __future__ import annotations

from typing import Protocol

from app.config import Settings

INTENTS = ("billing", "outage", "password", "plan_change", "general")
PERSON_WORDS = ("human", "person", "agent please", "real person", "speak to someone")


class ChatModel(Protocol):
    name: str

    def classify(self, message: str) -> tuple[str, float]: ...
    def wants_person(self, message: str) -> bool: ...


class OfflineModel:
    name = "offline-rules-v1"
    _keywords = {
        "billing": ("bill", "invoice", "charge", "payment"),
        "outage": ("outage", "no signal", "down", "not working"),
        "password": ("password", "login", "locked out"),
        "plan_change": ("upgrade", "downgrade", "change plan", "new plan"),
    }

    def classify(self, message: str) -> tuple[str, float]:
        text = message.lower()
        scores = {intent: sum(word in text for word in words) for intent, words in self._keywords.items()}
        best, hits = max(scores.items(), key=lambda kv: kv[1])
        if hits == 0:
            return "general", 0.3
        return best, min(0.95, 0.6 + 0.15 * hits)

    def wants_person(self, message: str) -> bool:
        text = message.lower()
        return any(word in text for word in PERSON_WORDS)


class BedrockModel:
    """Classifies with a Bedrock model. Needs AWS credentials; not used in tests."""

    name = "bedrock"

    def __init__(self, settings: Settings) -> None:
        import boto3

        self._client = boto3.client("bedrock-runtime", region_name=settings.aws_region)
        self._model_id = settings.bedrock_model_id

    def _ask(self, prompt: str) -> str:
        resp = self._client.converse(
            modelId=self._model_id,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": 60, "temperature": 0},
        )
        return resp["output"]["message"]["content"][0]["text"].strip().lower()

    def classify(self, message: str) -> tuple[str, float]:
        answer = self._ask(
            f"Classify the support message as one of {', '.join(INTENTS)}. Reply with the label only.\n\n{message}"
        )
        intent = answer if answer in INTENTS else "general"
        return intent, 0.8 if intent != "general" else 0.4

    def wants_person(self, message: str) -> bool:
        return self._ask(f"Does this message ask for a human agent? Answer yes or no.\n\n{message}").startswith("yes")


def build_model(settings: Settings) -> ChatModel:
    if settings.model_provider == "bedrock":
        return BedrockModel(settings)
    return OfflineModel()
