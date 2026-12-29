from app.tools import create_ticket, get_account_summary, mask_sensitive, search_articles, schedule_callback


def test_card_numbers_are_masked_keeping_last_four():
    assert mask_sensitive("card 4111 1111 1111 1111 please") == "card **** **** **** 1111 please"


def test_account_numbers_are_masked():
    assert "ACC-******01" in mask_sensitive("my account ACC-100001")
    assert "100001" not in mask_sensitive("my account ACC-100001")


def test_account_summary_for_known_and_unknown_accounts(store):
    assert get_account_summary(store, "ACC-100001")["plan"] == "Standard"
    assert get_account_summary(store, "ACC-999999") is None


def test_search_ranks_matching_articles_first(store):
    hits = search_articles(store, "my bill has a wrong charge")
    assert hits[0]["id"] == "kb-billing-1"


def test_search_returns_nothing_for_unrelated_text(store):
    assert search_articles(store, "xylophone quartz") == []


def test_ticket_is_masked_and_increments_open_tickets(store):
    ticket = create_ticket(store, "ACC-100001", "card 4111 1111 1111 1111 charged twice", "billing")
    assert "4111 1111" not in ticket["summary"]
    assert get_account_summary(store, "ACC-100001")["open_tickets"] == 1


def test_callback_is_scheduled(store):
    assert schedule_callback(store, "ACC-100001", "tomorrow 9am")["status"] == "scheduled"
