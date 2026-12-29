# ch03: Customer Support Triage Agent

A telecom support agent that answers common questions from help articles, reads the verified account,
opens tickets and schedules callbacks through a small set of guarded tools, and hands off to a human when it
is unsure or when the customer asks for a person. Account numbers and card numbers are masked before any reply
or stored text.

## Architecture and flow diagrams

Full diagrams, each with a short description, are in `docs/`: [architecture](docs/architecture.md), [request flow](docs/request-flow.md), [agentic flow](docs/agentic-flow.md), [MCP and agent invocations](docs/mcp-agent-invocations.md).

```mermaid
flowchart LR
  API["FastAPI app/main.py"] --> Agent["SupportTriageAgent app/agent.py"]
  MCP["MCP server app/mcp_server.py"] --> Tools["app/tools.py"]
  Agent --> Tools
  Tools --> Store["app/store.py Store"]
```

```mermaid
sequenceDiagram
  participant C as Customer
  participant API as app/main.py
  participant A as SupportTriageAgent
  C->>API: POST /v1/conversations/messages with X-Account-Id
  API->>A: handle(account_id, message)
  A-->>API: Reply with answer or handoff
  API-->>C: ReplyOut
```

```mermaid
stateDiagram-v2
  [*] --> AccountLookup
  AccountLookup --> Handoff: account missing
  AccountLookup --> PersonCheck: account found
  PersonCheck --> Handoff: person requested
  PersonCheck --> Classify: no request for a person
  Classify --> Handoff: low confidence
  Classify --> Answer: article found
  Answer --> [*]
  Handoff --> [*]
```

```mermaid
sequenceDiagram
  participant H as MCP client
  participant MCP as app/mcp_server.py
  participant T as app/tools.py
  H->>MCP: ticket.create(account_id, summary, intent)
  MCP->>T: create_ticket
  T-->>MCP: masked ticket
  MCP-->>H: result
```

## Architecture

- `app/tools.py`: plain-Python tools (`mask_sensitive`, `get_account_summary`, `search_articles`,
  `create_ticket`, `schedule_callback`). The only place side effects happen. Tools never take an account from
  the model; the account is the one the gateway verified.
- `app/agent.py`: the triage agent, one turn per message. A plain function-calling loop (classify intent, then
  answer from articles, offer a ticket, or hand off, then mask and reply). No approval gate, so no LangGraph.
  Every tool call is recorded in the reply trace.
- `app/llm.py`: model adapter. `OfflineModel` is deterministic keyword rules (default). `BedrockModel` calls
  Amazon Bedrock through the Converse API only when `TRIAGE_MODEL_PROVIDER=bedrock`.
- `app/store.py`: `MemoryStore` for tests, `PostgresStore` (one `records(kind, id, data jsonb)` table) for compose.
- `app/mcp_server.py`: MCP server (FastMCP) over the same tools.
- `app/main.py`: FastAPI app. The account comes from the `X-Account-Id` header (set by the gateway), never from
  the request body. A missing header returns 401 with `{"code", "message"}`.

```
customer -> gateway (sets X-Account-Id) -> FastAPI -> SupportTriageAgent -> tools -> store (Postgres)
                                                              \-> OfflineModel | BedrockModel
MCP client -> mcp_server (FastMCP) -> same tools
```

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health/live` | Liveness |
| GET | `/health/ready` | Readiness, model provider and store in use |
| GET | `/v1/account` | Summary of the verified account |
| POST | `/v1/conversations/messages` | Send a customer message; returns the reply, handoff flag and trace |
| POST | `/v1/tickets` | Open a support ticket for the verified account (201) |
| GET | `/v1/tickets` | List tickets for the verified account |

Swagger UI: `/docs`. OpenAPI: `/openapi.json`. Every route has tags, a summary and typed models.
Errors use `{"code", "message"}`.

## MCP tools

- `account.summary(account_id)`: read the account summary.
- `knowledge.search(account_id, query)`: rank help articles for a query.
- `ticket.create(account_id, ...)`: open a ticket (the only write tool over MCP).

## Run with Docker Compose

```
docker compose up --build
curl http://localhost:19003/health/live
open http://localhost:19003/docs
```

Ports: API `19003`, Postgres (pgvector) `25003`. The demo database password is local-only.

## Tests

```
python -m pytest -q tests/unit --cov=app --cov-report=term
```

Measured in this pass: **24 passed**, line coverage **87%** of `app/` (292 statements, 37 missed). The figure
includes the Bedrock and PostgresStore branches, which no offline test runs.

Tests cover: each tool; the agent decision paths (answer, handoff for a request for a person, handoff for an
unknown account, handoff on low confidence, general handoff); masking of card and account numbers; the API
(401 without the header, validation, ticket create and list, OpenAPI); and the MCP tool list and tool calls.

Acceptance criteria covered offline:
- `test_acceptance_set_of_questions_is_mostly_resolved`: 12 synthetic questions, at least 75% resolved without
  handoff. This is a small in-repo set, not a 200-question labelled set.
- `test_customer_asking_for_a_person_is_handed_off`: handoff within one turn.
- `test_replies_never_contain_a_full_card_number`: masking checked on seeded values.

## Not exercised

- No test calls AWS. `BedrockModel` (Amazon Bedrock Converse) runs only when `TRIAGE_MODEL_PROVIDER=bedrock`
  and AWS credentials are present; that branch is not run.
- The planned AWS services are not implemented: Amazon Connect, Amazon Bedrock Agents, Amazon Bedrock Knowledge
  Bases, Amazon Bedrock Guardrails, Amazon DynamoDB (the project stores records in PostgreSQL instead), AWS Lambda.
- Not measured: the 200-question resolution rate on a labelled set, and the p95 response time under 4 seconds.
  Neither is claimed.
- AWS deployment (infrastructure as code), dashboards and the runbook are not part of this project.

## Docker check

Not run in this documentation pass. The compose stack is the one above; run the commands in "Run with Docker
Compose" to check it on your machine.
