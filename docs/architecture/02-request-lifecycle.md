# Frontend-to-Backend Request Lifecycle

End-to-end request lifecycle for standard authenticated API calls (`/api/*`) and asynchronous Investigation Workspace executions (`/api/v1/*` with SSE and 3-second polling fallback).

```mermaid
sequenceDiagram
    actor User
    participant Browser as React SPA (Axios + EventSource)
    participant MW as FastAPI Middleware Stack
    participant Auth as JWT & Ownership Guard
    participant Handler as Route Handler / Service
    participant BG as Background Task + LangGraph
    participant DB as PostgreSQL (SQLAlchemy)

    User->>Browser: Submit action (upload, forecast, query, or report)
    Browser->>MW: HTTP Request with Authorization Bearer JWT
    MW->>MW: Attach Correlation-ID, validate CORS, enforce SlowAPI rate limits
    MW->>Auth: Decode HS256 JWT & resolve active User
    Auth->>Handler: Pass current_user & scoped SQLAlchemy Session

    alt Synchronous Module Request (Analytics, Forecast, Anomaly, Reports)
        Handler->>DB: Verify UploadedFile.user_id == current_user.id
        Handler->>Handler: Execute validation, Pandas/ML compute, or LLM call
        Handler->>DB: Persist result row & commit
        Handler-->>Browser: HTTP 200 JSON or binary download + Security Headers
    else Asynchronous Investigation Query (/api/v1/investigations/{id}/queries)
        Handler->>DB: Check Idempotency-Key & create Execution (RECEIVED)
        Handler--)BG: Enqueue background_execute_investigation()
        Handler-->>Browser: HTTP 200 ExecutionResponse (execution_id)
        Browser->>MW: Connect EventSource (/api/v1/executions/{id}/events?token=...)
        BG->>DB: Persist Step, ToolRun, Evidence, Finding, FindingEvidence
        BG-->>Browser: Stream SSE progress & terminal execution_completed / execution_partial
        Browser->>Handler: Fetch /steps, /evidence, /executions to hydrate UI
    end
```
