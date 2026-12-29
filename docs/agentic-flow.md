# Agentic flow: one turn of the triage agent

This state diagram shows one turn of `SupportTriageAgent.handle` in `app/agent.py`, from the account lookup to the reply. The agent answers from articles only when the account exists, no person was requested, the intent is classified with enough confidence and an article matches. Every other path ends in a handoff, and the ticket write is a separate explicit action outside this turn.

```mermaid
stateDiagram-v2
  [*] --> AccountLookup
  AccountLookup --> Handoff: account missing
  AccountLookup --> PersonCheck: account found
  PersonCheck --> Handoff: customer asked for a person
  PersonCheck --> Classify: no request for a person
  Classify --> Handoff: confidence below threshold
  Classify --> SearchArticles: confident
  SearchArticles --> Handoff: no article matched
  SearchArticles --> Answer: article found
  Answer --> Mask: mask_sensitive
  Mask --> Replied
  Handoff --> Replied
  Replied --> [*]
```

The explicit ticket write runs through `SupportTriageAgent.open_ticket`, which the API and the MCP `ticket.create` tool call directly.
