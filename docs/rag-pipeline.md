# RAG Ingestion & Retrieval Pipeline

InsightForge 2.0 implements document ingestion and semantic retrieval across both the standalone `/api/rag/*` endpoints and the Investigation Workspace `DocumentRetrievalTool` (`backend/tools/retrieval_tool.py`), unified behind the `VectorRepository` interface (`backend/vector_store/`).

---

## Architecture Diagram

```mermaid
flowchart LR
    DOC["Uploaded PDF / DOCX / Tabular File"] --> EXT["RagService.extract_chunks()<br/>(PyMuPDF / python-docx / pandas summary)"]
    EXT --> SPLIT["RecursiveCharacterTextSplitter<br/>(chunk_size=500, overlap=50)"]
    SPLIT --> EMB["GeminiEmbeddings<br/>(gemini-embedding-2, ThreadPool=10)"]
    EMB -->|Success| VEC["get_vector_repository()<br/>PgVectorAdapter (PostgreSQL) or ChromaAdapter"]
    EMB -->|API/Network Failure| ERR["Raise GeminiEmbeddingError -> HTTP 502"]

    QUERY["User Query"] --> QEMB["GeminiEmbeddings.embed_query()"]
    QEMB --> SEARCH["vector_repo.search(collection='user_<uid>', source_ids, top_k=5)"]
    VEC <--> SEARCH
    SEARCH --> ANS["LLM Answer / DocumentRetrievalTool Evidence"]
```

---

## Ingestion Flow (`POST /api/rag/ingest`)

1. **Ownership & Local Recovery:** Confirms `UploadedFile.user_id == current_user.id` and ensures local disk availability via `ensure_local_file_async` (recovering from Supabase if object storage is enabled).
2. **Text Extraction & Chunking (`backend/services/rag_service.py`):**
   - **PDF:** Parsed page-by-page using PyMuPDF (`fitz`) and split with `RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)`.
   - **DOCX:** Paragraph text extracted via `python-docx` and split identically.
   - **CSV/Excel:** Generates a schema/statistical profile chunk plus stringified row chunks (up to `max_rows=200`).
3. **Embedding Generation (`backend/rag/gemini_embeddings.py`):**
   - Requires a user or default Google Gemini API key.
   - Calls `https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-2:embedContent` concurrently (`ThreadPoolExecutor(max_workers=10)`).
   - **Fail-Fast Guarantee:** Non-200 HTTP responses, missing `embedding.values`, or network errors raise `GeminiEmbeddingError` (mapped to HTTP `502`) rather than indexing silent `[0.0] * 768` zero vectors.
4. **Vector Indexing (`backend/vector_store/`):**
   - `get_vector_repository()` selects `PgVectorAdapter` by default (`VECTOR_STORE=pgvector`) or `ChromaAdapter` (`VECTOR_STORE=chroma`).
   - Deletes prior chunks for the same `file_id` (`vector_repo.delete_source`) before upserting new chunks under collection `user_<first_20_hex_chars_of_user_id>`.

---

## Vector Adapters & Compatibility Checks

### `PgVectorAdapter` (`backend/vector_store/pgvector_adapter.py`)
- Ensures `CREATE EXTENSION IF NOT EXISTS vector;` and `document_embeddings` table exist on startup.
- Validates **embedding dimension compatibility** per collection before insert and search, raising `EmbeddingIncompatibleError` if dimensions differ from stored rows.
- Uses cosine distance `(embedding <=> (:query_vec)::vector)` filtered by `collection_name` and optional `source_id = ANY(:source_ids)`.

### `ChromaAdapter` (`backend/vector_store/chroma_adapter.py`)
- Useful for offline unit testing or `VECTOR_STORE=chroma` local setups.
- Stores `_embedding_provider`, `_embedding_model`, and `_embedding_dimension` in collection metadata to enforce the same dimension compatibility checks.

### Semantic QA Cache Note
`RagService.check_cache_async` and `update_cache_async` provide an optional best-effort semantic response cache (`cache_<user_id>`) using `app.state.chroma_client` when initialized. If Chroma is unavailable or cache lookup fails, chat requests continue cleanly without failing.
