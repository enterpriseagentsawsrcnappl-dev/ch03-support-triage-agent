from app.agent import SupportTriageAgent
from app.config import Settings
from app.llm import OfflineModel
from app.seed import ARTICLES


def test_billing_question_is_answered_from_articles(agent):
    reply = agent.handle("ACC-100001", "why is my bill higher this month")
    assert not reply.handoff
    assert reply.intent == "billing"
    assert reply.citations[0]["id"] == "kb-billing-1"
    assert any(step.startswith("classified:billing") for step in reply.trace)


def test_customer_asking_for_a_person_is_handed_off(agent):
    reply = agent.handle("ACC-100001", "I want to speak to a real person")
    assert reply.handoff
    assert reply.reason == "customer asked for a person"


def test_unknown_account_is_handed_off_without_answering(agent):
    reply = agent.handle("ACC-999999", "my bill is wrong")
    assert reply.handoff and reply.reason == "unknown account"


def test_low_confidence_hands_off(store):
    agent = SupportTriageAgent(store, OfflineModel(), Settings(handoff_confidence=0.9))
    reply = agent.handle("ACC-100001", "my bill is wrong")
    assert reply.handoff and reply.reason == "low confidence"


def test_unrelated_message_is_general_and_handed_off(agent):
    reply = agent.handle("ACC-100001", "xylophone quartz")
    assert reply.handoff


def test_replies_never_contain_a_full_card_number(agent, store):
    store.put("article", {"id": "kb-x", "title": "Card", "tags": ["card", "bill"],
                          "body": "Never share 4111 1111 1111 1111 on a bill question."})
    reply = agent.handle("ACC-100001", "bill question about my card")
    assert "4111 1111 1111 1111" not in reply.answer


def test_acceptance_set_of_questions_is_mostly_resolved(agent):
    # PRD acceptance: at least 75% of a labelled question set answered without handoff.
    questions = [
        ("why is my bill wrong", False), ("I see a charge I do not recognise on my invoice", False),
        ("my phone has no signal in the house", False), ("the service is down since morning", False),
        ("I am locked out and need a password reset", False), ("how do I change my plan to premium", False),
        ("can I downgrade my plan", False), ("payment failed on my bill", False),
        ("what is the upgrade price", False), ("my login does not work", False),
        ("connect me to a human", True), ("xylophone quartz", True),
    ]
    resolved = 0
    for text, expect_handoff in questions:
        reply = agent.handle("ACC-100001", text)
        if reply.handoff == expect_handoff:
            resolved += 1
    assert resolved / len(questions) >= 0.75


def test_articles_are_seeded_with_ids():
    assert {a["id"] for a in ARTICLES} >= {"kb-billing-1", "kb-outage-1"}
