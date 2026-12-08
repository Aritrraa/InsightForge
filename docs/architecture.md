# System Architecture

InsightForge 2.0 is designed as a **modular monolith**: a single deployable FastAPI backend paired with a React/Vite Single Page Application (SPA), backed by PostgreSQL (`pgvector`) for relational and vector persistence, and per-user read-only SQLite caches for fast isolated SQL analytics.

---

## High-Level Component Architecture

```mermaid
flowchart TB
    subgraph Client ["Client Layer (React 18 + Vite 5)"]
        Pages["Pages (Investigations, Files, Analytics, Forecast, Anomaly, Sentiment, Chat, Agents, Reports, Settings)"]
        Store["Zustand Stores (useAuthStore, workspaceStore)"]
        Stream["SSE + Polling Client (executionStream.js)"]
        Axios["Axios API Client (utils/api.js)"]
    end

    subgraph Backend ["FastAPI Backend (backend/main.py)"]
        Middleware["CorrelationId + SecurityHeaders + CORSMiddleware + GZip + SlowAPI"]
        Routers["API Routers (/api/auth, /api/files, /api/v1/*, /api/analytics, /api/forecast, /api/anomaly, /api/sentiment, /api/rag, /api/agents, /api/reports)"]
        Orch["LangGraph Investigation Pipeline (Router -> Planner -> Executor -> Assembler -> Synthesizer)"]
        Tools["Modular Tool Registry (SQL, DocumentRetrieval, Forecast, Anomaly, Sentiment)"]
        Reports["Report Engine (Assembler -> PDF / Excel / CSV / PPTX)"]
    end

    subgraph Storage ["Data & AI Layer"]
        PG[("PostgreSQL + pgvector<br/>(Relational Entities + document_embeddings)")]
        SQLite[("Per-User SQLite cache.db<br/>(Read-only URI mode=ro)")]
        Files["Storage Backend<br/>(Local Disk / Optional Private Supabase Bucket)"]
        LLM["External AI APIs<br/>(Groq Chat Completions + Gemini Chat & Embeddings)"]
    end

    Pages --> Store
    Store --> Axios
    Store --> Stream
    Axios --> Middleware
    Stream --> Middleware
    Middleware --> Routers
    Routers --> Orch
    Routers --> Tools
    Routers --> Reports
    Orch --> Tools
    Tools --> SQLite
    Tools --> PG
    Tools --> LLM
    Routers --> PG
    Routers --> Files
    Reports --> Files
```

---

## Core Architectural Principles

1. **Modular Monolith Over Microservices:**
   - Avoids inter-service RPC overhead and simplifies local development (`uvicorn` + `vite`) while maintaining clear module boundaries (`auth/`, `uploads/`, `orchestration/`, `tools/`, `vector_store/`, `reporting/`).
2. **Memory-Bounded Execution (~512MB Budget):**
   - Heavy ML libraries such as `torch`, `sentence-transformers`, and `prophet` are omitted from `requirements.txt` in favor of `xgboost`, `scikit-learn`, and API-based LLM/embedding calls.
   - Concurrent investigation tool runs are capped via `asyncio.Semaphore(3)` (`backend/orchestration/executor.py`).
   - Report generation is bounded via `REPORT_SEMAPHORE = threading.Semaphore(2)` (`backend/api/v1/investigation_reports.py`).
   - Large DataFrames (>5,000 rows) are downsampled or windowed in CPU-intensive ML paths.
3. **Resilient Streaming With Polling Fallback:**
   - Execution updates stream over standard HTTP Server-Sent Events (`GET /api/v1/executions/{id}/events`), avoiding WebSocket proxy incompatibilities, and fall back automatically to 3-second polling if SSE drops.
4. **Dual-Generation API Surface (Legacy Standalone + V1 Workspace):**
   - `/api/analytics`, `/api/forecast`, `/api/anomaly`, `/api/sentiment`, `/api/rag`, `/api/agents`, and `/api/reports` provide direct standalone tool workflows.
   - `/api/v1/*` provides the unified, evidence-linked Investigation Workspace backed by LangGraph.

---

## Execution Lifecycle Sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as React Workspace
    participant API as FastAPI (/api/v1)
    participant BG as Background Task + LangGraph
    participant Tools as ToolExecutor (Semaphore=3)
    participant DB as PostgreSQL

    User->>UI: Submit question in Investigation
    UI->>API: POST /api/v1/investigations/{id}/queries
    API->>DB: Create Execution (status=RECEIVED)
    API-->>UI: 200 OK { id: execution_id, status: "RECEIVED" }
    API-)BG: Schedule background_execute_investigation()

    UI->>API: EventSource GET /api/v1/executions/{id}/events?token=...
    BG->>Tools: Route -> Plan -> Run matched tools in parallel
    Tools->>DB: Persist Step, ToolRun, and Evidence rows
    BG->>DB: Synthesize Finding + link FindingEvidence
    BG->>DB: Update Execution (COMPLETED or PARTIAL)

    API-->>UI: SSE event execution_completed / execution_partial
    UI->>API: Fetch steps, tool_runs, evidence, findings
    API-->>UI: Hydrate EvidencePanel + FindingDisplay
```
