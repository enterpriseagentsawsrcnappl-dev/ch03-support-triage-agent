# MCP and agent tool invocations

This sequence shows how an MCP client reaches the triage tools in `app/mcp_server.py` and how the agent calls its tools in `app/tools.py`. The MCP tools take the account as an argument from the host, and there is no permission table in this project, so access depends on the gateway and the account passed in. The ticket tool is the only MCP write, and it calls the same `create_ticket` function as the REST route.

```mermaid
sequenceDiagram
  participant H as MCP client
  participant MCP as app/mcp_server.py
  participant T as app/tools.py
  participant A as app/agent.py SupportTriageAgent
  participant S as app/store.py Store
  H->>MCP: account.summary(account_id)
  MCP->>T: get_account_summary(account_id)
  T->>S: read account
  MCP-->>H: account summary or null
  H->>MCP: knowledge.search(query)
  MCP->>T: search_articles(query)
  T->>S: read articles
  MCP-->>H: ranked articles
  H->>MCP: ticket.create(account_id, summary, intent)
  MCP->>T: create_ticket(account_id, summary, intent)
  T->>S: write masked ticket
  MCP-->>H: ticket record
  Note over A,T: The agent calls the same tools inside handle, one turn at a time
  A->>T: get_account_summary, search_articles, mask_sensitive
```
