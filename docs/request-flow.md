# Request flow: one customer message

This sequence follows one `POST /v1/conversations/messages` request from the gateway header check through the triage agent to the masked reply. The agent looks up the verified account, checks for a request for a person, classifies the intent and searches the articles before it answers or hands off. The reply returns the answer, the handoff flag and the trace of decisions.

```mermaid
sequenceDiagram
  participant C as Customer
  participant API as app/main.py
  participant A as app/agent.py SupportTriageAgent
  participant T as app/tools.py
  participant M as app/llm.py ChatModel
  participant S as app/store.py Store
  C->>API: POST /v1/conversations/messages with X-Account-Id
  API->>A: handle(account_id, message)
  A->>T: get_account_summary(account_id)
  T->>S: get account
  alt account missing
    A-->>API: handoff, unknown account
  else account found
    A->>M: wants_person(message)
    alt customer asked for a person
      A-->>API: handoff
    else no request for a person
      A->>M: classify(message)
      alt confidence below threshold
        A-->>API: handoff, low confidence
      else confident
        A->>T: search_articles(message)
        T->>S: read articles
        alt no article matched
          A-->>API: handoff, no article matched
        else article found
          A->>T: mask_sensitive(answer)
          A-->>API: answer with citations
        end
      end
    end
  end
  API-->>C: ReplyOut with answer, handoff flag and trace
```
