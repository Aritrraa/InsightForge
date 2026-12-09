# Natural Language to SQL Analytics Workflow

Deterministic numeric computation over CSV/Excel uploads using per-user SQLite analytical caches (`uploaded_files/<user_id>/cache.db`) opened in read-only URI mode, shared by `RagService.run_sql_query()` and `StructuredSQLTool`.

```mermaid
flowchart TD
    IN["User Question + Authorized CSV/Excel source_refs"] --> PREP["Ensure SQLite Table Exists in user_<id>/cache.db"]
    PREP --> SCHEMA["Inspect File Columns Metadata & Sample Safe Schema"]
    SCHEMA --> PROMPT["Prompt Groq / Gemini LLM for Single Read-Only SELECT Query"]
    PROMPT --> GUARD{"Validate Generated SQL (SELECT / WITH Only, Single Statement)"}

    GUARD -- "Blocked Unsafe Keyword / Syntax" --> ERR["Reject Unsafe Query & Record Safe Tool Failure"]
    GUARD -- "Valid Read-Only SELECT" --> CONN["Open SQLite with URI file:...?mode=ro + PRAGMA query_only=ON"]
    CONN --> EXEC["Execute Read-Only Query in Bounded Mode"]
    EXEC --> RES["Format Tabular Rows & Summary Metrics"]
    RES --> EV["Emit Evidence Candidate (evidence_type=sql_result, location_json=sql)"]
```
