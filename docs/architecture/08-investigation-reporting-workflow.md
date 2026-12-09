# Investigation & Report Generation Workflow

Deterministic compilation of Investigation sources, executions, steps, findings, and cited evidence into downloadable PDF, Excel, CSV, or PowerPoint reports (`backend/reporting/` and `backend/api/v1/investigation_reports.py`).

```mermaid
flowchart TD
    REQ["POST /api/v1/investigations/{id}/reports (PDF / Excel / CSV / PPTX)"] --> SEM["Acquire Bounded Semaphore (REPORT_SEMAPHORE = 2)"]
    SEM --> DEDUP{"Recent Matching Report Fingerprint Exists?"}
    DEDUP -- "Yes (Idempotent Hit)" --> RETURN_EXISTING["Return Existing Completed Report Record"]
    DEDUP -- "No" --> ASSEM["ReportAssembler.assemble(): Load Sources, Executions, Findings & Evidence"]

    ASSEM --> PARTIAL{"Execution Status == PARTIAL?"}
    PARTIAL -- "Yes" --> TOOLS_ERR["Collect Failed Tool Metadata From Steps -> ToolRuns"]
    PARTIAL -- "No" --> RENDER["Dispatch Format Renderer (ReportLab PDF / openpyxl / CSV / python-pptx)"]
    TOOLS_ERR --> RENDER

    RENDER --> STORE["Persist Artifact via ReportStorage (Local Disk or Private Supabase)"]
    STORE --> DB["Commit Report Metadata Row (COMPLETED, file_size, hash)"]
    DB --> DL["GET /api/v1/reports/{report_id}/download -> Stream Binary Attachment"]
```
