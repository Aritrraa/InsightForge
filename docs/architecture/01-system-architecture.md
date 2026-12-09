# Overall System Architecture

InsightForge 2.0 follows a **modular monolith** architecture: a React + Vite single-page frontend communicating over HTTP/SSE with a FastAPI application server backed by PostgreSQL (`pgvector`), per-user read-only SQLite analytical caches, pluggable file/report storage (`local` or private `supabase`), and external LLM/embedding providers (Groq and Google Gemini).

```mermaid
flowchart TB
    subgraph Client["Frontend SPA (React 18, Vite 5, Zustand, Chart.js)"]
        UI_Pages["Workspace & Module Pages"]
        UI_State["Zustand Stores (useAuthStore, workspaceStore)"]
        UI_Net["Axios Client & EventSource / Polling Client"]
    end

    subgraph API["FastAPI Modular Monolith (backend/main.py)"]
        Middleware["SecurityHeaders, CorrelationId, CORS, GZip, SlowAPI"]
        LegacyRouters["Module Routers (/api/auth, /files, /analytics, /forecast, /anomaly, /sentiment, /rag, /agents, /reports)"]
        V1Routers["Workspace Routers (/api/v1/investigations, /executions, /evidence, /sse, /reports)"]
        Orch["LangGraph StateGraph (route -> plan -> execute -> assemble -> synthesize)"]
        ToolReg["ToolRegistry (SQL, Retrieval, Forecast, Anomaly, Sentiment)"]
        RepSvc["ReportService & ReportAssembler (PDF, Excel, CSV, PPTX)"]
    end

    subgraph DataAI["Data Persistence, Cache & AI APIs"]
        PG[("PostgreSQL + pgvector (Entities & document_embeddings)")]
        SQLite[("Per-User SQLite cache.db (Read-only URI mode=ro)")]
        ObjStore["File & Report Storage (Local Disk / Private Supabase)"]
        Providers["External AI APIs (Groq Chat & Gemini Chat/Embeddings)"]
    end

    UI_Pages --> UI_State
    UI_State --> UI_Net
    UI_Net --> Middleware
    Middleware --> LegacyRouters
    Middleware --> V1Routers
    V1Routers --> Orch
    Orch --> ToolReg
    LegacyRouters --> ToolReg
    LegacyRouters --> RepSvc
    V1Routers --> RepSvc
    ToolReg --> SQLite
    ToolReg --> PG
    ToolReg --> Providers
    LegacyRouters --> PG
    LegacyRouters --> ObjStore
    RepSvc --> ObjStore
```
