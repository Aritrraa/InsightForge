# LangGraph Multi-Agent Investigation Workflow

Topology and state transitions of the 5-node LangGraph `StateGraph` defined in `backend/orchestration/graph.py` and `backend/orchestration/state.py`.

```mermaid
flowchart TD
    START(["POST /api/v1/investigations/{id}/queries"]) --> REC["Execution Created (status = RECEIVED)"]
    REC --> ROUTE["route_node: Deterministic Patterns + Source Gating + LLM Fallback"]

    ROUTE --> COND_OOD{"intent == unsupported?"}
    COND_OOD -- "Yes (Out of Domain)" --> OOD_END["Return Unsupported Response (No Tools Executed)"]
    COND_OOD -- "No" --> PLAN["plan_node: Build ExecutionPlanSteps Bound to Authorized Source UUIDs"]

    PLAN --> EXEC["execute_tools_node: asyncio.gather with Semaphore(3)"]
    EXEC --> TOOL_SQL["StructuredSQLTool"]
    EXEC --> TOOL_RAG["DocumentRetrievalTool"]
    EXEC --> TOOL_FC["ForecastTool"]
    EXEC --> TOOL_ANOM["AnomalyTool"]
    EXEC --> TOOL_SENT["SentimentTool"]

    TOOL_SQL --> PERSIST["Persist Step, ToolRun, and Evidence Rows"]
    TOOL_RAG --> PERSIST
    TOOL_FC --> PERSIST
    TOOL_ANOM --> PERSIST
    TOOL_SENT --> PERSIST

    PERSIST --> COND_CONT{"should_continue? (FAILED or zero evidence_ids)"}
    COND_CONT -- "All Tools Failed / Zero Evidence" --> FAIL_END(["Terminal Status: FAILED"])
    COND_CONT -- "At Least One Tool Succeeded" --> ASSEM["assemble_context_node: Format EVIDENCE UUIDs & Safe Excerpts"]

    ASSEM --> SYNTH["synthesize_node: Grounded JSON Synthesis + Validate Cited UUIDs"]
    SYNTH --> LINKS["Persist Finding & FindingEvidence Join Records"]
    LINKS --> DONE(["Terminal Status: COMPLETED or PARTIAL"])
```
