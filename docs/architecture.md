# Architecture: customer support triage agent

This diagram shows the components of the triage agent and how they relate. The FastAPI routes in `app/main.py` and the MCP server in `app/mcp_server.py` both use the same tools in `app/tools.py`, and only the conversation route runs the agent in `app/agent.py`. The Amazon Bedrock and PostgreSQL parts are optional or stand-ins: `BedrockModel` runs only when the provider is set to bedrock, and PostgreSQL stores records in place of DynamoDB.

```mermaid
flowchart LR
  Customer["Customer through gateway, sets X-Account-Id"] --> API["app/main.py FastAPI routes"]
  MCPClient["MCP client"] --> MCP["app/mcp_server.py FastMCP tools"]
  API --> Agent["app/agent.py SupportTriageAgent"]
  API --> Tools["app/tools.py tools"]
  MCP --> Tools
  Agent --> Tools
  Agent --> Model["app/llm.py ChatModel"]
  Tools --> Mask["mask_sensitive"]
  Tools --> Store["app/store.py Store"]
  Model --> Offline["OfflineModel, keyword rules, default"]
  Model --> Bedrock["BedrockModel, Amazon Bedrock Converse, optional"]
  Store --> Postgres["PostgresStore, local stand-in for DynamoDB"]
  Store --> Memory["MemoryStore, tests"]
```
