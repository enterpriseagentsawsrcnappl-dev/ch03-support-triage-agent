"""Demo data: synthetic accounts and support articles. No real customer data."""

from __future__ import annotations

from app.store import Store

ARTICLES = [
    {"id": "kb-billing-1", "title": "Understanding your monthly bill", "tags": ["bill", "invoice", "charge", "payment"],
     "body": "Your bill shows the plan price, taxes and any one-off charges. Invoices are emailed on the first day of the month."},
    {"id": "kb-outage-1", "title": "No signal or service outage", "tags": ["outage", "signal", "down", "working"],
     "body": "If you have no signal, restart the device and check the service status page. Outages are usually fixed within four hours."},
    {"id": "kb-password-1", "title": "Resetting your password", "tags": ["password", "login", "locked"],
     "body": "Use Forgot password on the sign-in page. If you are locked out after five attempts, wait fifteen minutes and try again."},
    {"id": "kb-plan-1", "title": "Changing your plan", "tags": ["upgrade", "downgrade", "plan"],
     "body": "You can upgrade or downgrade your plan at any time from Account settings. The change applies from the next bill."},
]

ACCOUNTS = [
    {"id": "ACC-100001", "plan": "Standard", "status": "active", "open_tickets": 0},
    {"id": "ACC-100002", "plan": "Premium", "status": "suspended", "open_tickets": 1},
]


def seed(store: Store) -> None:
    if store.list("article"):
        return
    for article in ARTICLES:
        store.put("article", article)
    for account in ACCOUNTS:
        store.put("account", account)
