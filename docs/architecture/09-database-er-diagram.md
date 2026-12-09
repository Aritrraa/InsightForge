# Database Entity-Relationship Diagram

Relational schema managed in PostgreSQL via SQLAlchemy ORM (`backend/database/models.py`) and Alembic migrations (`backend/alembic/versions/`), plus vector storage managed by `PgVectorAdapter` (`document_embeddings`).

```mermaid
erDiagram
    users ||--o{ api_keys : owns
    users ||--o{ uploaded_files : uploads
    users ||--o{ investigations : creates
    users ||--o{ executions : triggers
    users ||--o{ reports : generates
    users ||--o{ chat_sessions : owns
    users ||--o{ forecast_results : stores
    users ||--o{ sentiment_results : stores
    users ||--o{ anomaly_results : stores
    users ||--o{ document_embeddings : scopes

    investigations ||--o{ investigation_sources : links
    uploaded_files ||--o{ investigation_sources : attached_in
    investigations ||--o{ messages : contains
    investigations ||--o{ executions : runs
    investigations ||--o{ steps : tracks
    investigations ||--o{ findings : yields
    investigations ||--o{ evidence : records
    investigations ||--o{ reports : exports

    executions ||--o{ steps : breaks_into
    executions }o--|| findings : produces
    steps ||--o{ tool_runs : dispatches
    tool_runs ||--o{ evidence : collects
    uploaded_files ||--o{ evidence : backs

    findings ||--o{ finding_evidence : cites
    evidence ||--o{ finding_evidence : supports

    chat_sessions ||--o{ chat_messages : contains
```
