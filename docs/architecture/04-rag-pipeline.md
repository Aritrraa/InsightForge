# RAG Ingestion & Retrieval Pipeline

Document chunking, embedding generation via Google Gemini (`gemini-embedding-2`), fail-fast error handling, and vector search behind `VectorRepository` (`PgVectorAdapter` or `ChromaAdapter`).

```mermaid
flowchart LR
    UP["Uploaded PDF / DOCX / Tabular File"] --> RECOVER["ensure_local_file_async (Local Disk or Supabase Fetch)"]
    RECOVER --> PARSE["RagService.extract_chunks() (PyMuPDF / python-docx / pandas summary)"]
    PARSE --> SPLIT["RecursiveCharacterTextSplitter (chunk_size=500, overlap=50)"]
    SPLIT --> EMB["GeminiEmbeddings (ThreadPoolExecutor max_workers=10)"]

    EMB -- "HTTP 200 Embeddings" --> DIMCHECK["Dimension Compatibility Check"]
    EMB -- "Missing Key / API Failure" --> ERR["Raise GeminiEmbeddingError (HTTP 502 Fail-Fast)"]

    DIMCHECK --> REPO["get_vector_repository(): PgVectorAdapter or ChromaAdapter"]
    REPO --> STORE[("Vector Index (collection: user_<uid_prefix>)")]

    Q["User Question (Chat or DocumentRetrievalTool)"] --> QEMB["GeminiEmbeddings.embed_query()"]
    QEMB --> SEARCH["Cosine Search Filtered by user_id & Authorized source_ids"]
    STORE <--> SEARCH
    SEARCH --> TOPK["Top-K Retrieved Chunks + Source Locations"]
    TOPK --> LLM["LLM Response / Evidence Candidates"]
```
