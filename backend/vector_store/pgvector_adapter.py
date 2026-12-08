from typing import List, Dict, Any, Optional
import json
import logging
from sqlalchemy import text
from database.connection import SessionLocal
from .base import VectorRepository

logger = logging.getLogger(__name__)

# Metadata key constants for embedding compatibility
_META_EMBEDDING_PROVIDER = "_embedding_provider"
_META_EMBEDDING_MODEL = "_embedding_model"
_META_EMBEDDING_DIMENSION = "_embedding_dimension"


class EmbeddingIncompatibleError(Exception):
    """Raised when query embedding dimensions don't match the stored collection."""
    pass


class PgVectorAdapter(VectorRepository):
    """
    PostgreSQL vector adapter using Neon PostgreSQL's pgvector extension.
    Provides persistent, cloud-ready vector storage with user-level tenant isolation,
    dimension validation, metadata indexing, and cosine similarity retrieval.
    """

    def __init__(self):
        self._ensure_table_exists()

    def _ensure_table_exists(self):
        with SessionLocal() as db:
            try:
                db.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
                db.execute(text("""
                CREATE TABLE IF NOT EXISTS document_embeddings (
                    id VARCHAR(255) PRIMARY KEY,
                    user_id UUID,
                    collection_name VARCHAR(100) NOT NULL,
                    source_id VARCHAR(100) NOT NULL,
                    document TEXT NOT NULL,
                    metadata_json JSONB DEFAULT '{}'::jsonb,
                    embedding_provider VARCHAR(50) DEFAULT 'unknown',
                    embedding_model VARCHAR(100) DEFAULT 'unknown',
                    dimension INT NOT NULL,
                    embedding vector NOT NULL,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_doc_emb_user ON document_embeddings(user_id);
                CREATE INDEX IF NOT EXISTS idx_doc_emb_coll ON document_embeddings(collection_name);
                CREATE INDEX IF NOT EXISTS idx_doc_emb_source ON document_embeddings(source_id);
                """))
                db.commit()
            except Exception as e:
                db.rollback()
                logger.error(f"Failed to initialize pgvector table: {e}", exc_info=True)

    def index_chunks(
        self,
        collection_name: str,
        chunks: List[Dict[str, Any]],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
        ids: List[str],
        embedding_provider: str = "unknown",
        embedding_model: str = "unknown",
    ):
        if not embeddings or not chunks:
            return

        dimension = len(embeddings[0])

        with SessionLocal() as db:
            # 1. Check existing collection dimension
            check_dim_stmt = text("""
                SELECT dimension, embedding_provider, embedding_model 
                FROM document_embeddings 
                WHERE collection_name = :coll 
                LIMIT 1
            """)
            existing = db.execute(check_dim_stmt, {"coll": collection_name}).fetchone()

            if existing:
                existing_dim, ex_prov, ex_model = existing[0], existing[1], existing[2]
                if existing_dim != dimension and dimension > 0:
                    raise EmbeddingIncompatibleError(
                        f"Collection '{collection_name}' was created with dimension {existing_dim}, "
                        f"but new embeddings have dimension {dimension}. "
                        f"Existing: provider={ex_prov}, model={ex_model}. "
                        f"New: provider={embedding_provider}, model={embedding_model}."
                    )

            # 2. Extract user_id if present in collection_name or metadatas
            user_id = None
            for meta in metadatas:
                if meta and "user_id" in meta:
                    try:
                        import uuid
                        user_id = uuid.UUID(str(meta["user_id"]))
                        break
                    except Exception:
                        pass

            # 3. Batch insert/upsert records
            insert_stmt = text("""
                INSERT INTO document_embeddings (
                    id, user_id, collection_name, source_id, document, 
                    metadata_json, embedding_provider, embedding_model, dimension, embedding
                )
                VALUES (
                    :id, :user_id, :collection_name, :source_id, :document,
                    :metadata_json::jsonb, :embedding_provider, :embedding_model, :dimension, (:embedding)::vector
                )
                ON CONFLICT (id) DO UPDATE SET
                    document = EXCLUDED.document,
                    metadata_json = EXCLUDED.metadata_json,
                    embedding = EXCLUDED.embedding,
                    embedding_provider = EXCLUDED.embedding_provider,
                    embedding_model = EXCLUDED.embedding_model,
                    dimension = EXCLUDED.dimension;
            """)

            for idx, cid in enumerate(ids):
                meta = metadatas[idx] if idx < len(metadatas) else {}
                doc_text = chunks[idx].get("text", "") if isinstance(chunks[idx], dict) else str(chunks[idx])
                source_id = str(meta.get("file_id", meta.get("source_id", "unknown")))
                vec_str = "[" + ",".join(str(x) for x in embeddings[idx]) + "]"

                db.execute(insert_stmt, {
                    "id": cid,
                    "user_id": user_id,
                    "collection_name": collection_name,
                    "source_id": source_id,
                    "document": doc_text,
                    "metadata_json": json.dumps(meta),
                    "embedding_provider": embedding_provider,
                    "embedding_model": embedding_model,
                    "dimension": dimension,
                    "embedding": vec_str
                })

            db.commit()

    def delete_source(self, collection_name: str, source_id: str):
        with SessionLocal() as db:
            try:
                stmt = text("""
                    DELETE FROM document_embeddings 
                    WHERE collection_name = :coll AND source_id = :src
                """)
                db.execute(stmt, {"coll": collection_name, "src": str(source_id)})
                db.commit()
            except Exception as e:
                db.rollback()
                logger.error(f"Failed to delete source from pgvector: {e}", exc_info=True)

    def search(
        self,
        collection_name: str,
        query_embedding: List[float],
        source_ids: Optional[List[str]] = None,
        top_k: int = 5,
    ) -> Dict[str, Any]:
        query_dim = len(query_embedding)
        with SessionLocal() as db:
            # 1. Dimension validation
            check_dim_stmt = text("""
                SELECT dimension, embedding_provider, embedding_model 
                FROM document_embeddings 
                WHERE collection_name = :coll 
                LIMIT 1
            """)
            existing = db.execute(check_dim_stmt, {"coll": collection_name}).fetchone()

            if existing:
                existing_dim, ex_prov, ex_model = existing[0], existing[1], existing[2]
                if existing_dim != query_dim:
                    raise EmbeddingIncompatibleError(
                        f"Query embedding dimension ({query_dim}) does not match "
                        f"collection '{collection_name}' dimension ({existing_dim}). "
                        f"Collection was indexed with provider={ex_prov}, model={ex_model}."
                    )
            else:
                return {"documents": [[]], "metadatas": [[]], "distances": [[]]}

            # 2. Build similarity query
            vec_str = "[" + ",".join(str(x) for x in query_embedding) + "]"
            
            if source_ids:
                stmt = text("""
                    SELECT document, metadata_json, (embedding <=> (:query_vec)::vector) as distance
                    FROM document_embeddings
                    WHERE collection_name = :coll AND source_id = ANY(:source_ids)
                    ORDER BY distance ASC
                    LIMIT :top_k
                """)
                rows = db.execute(stmt, {
                    "coll": collection_name,
                    "source_ids": [str(s) for s in source_ids],
                    "query_vec": vec_str,
                    "top_k": top_k
                }).fetchall()
            else:
                stmt = text("""
                    SELECT document, metadata_json, (embedding <=> (:query_vec)::vector) as distance
                    FROM document_embeddings
                    WHERE collection_name = :coll
                    ORDER BY distance ASC
                    LIMIT :top_k
                """)
                rows = db.execute(stmt, {
                    "coll": collection_name,
                    "query_vec": vec_str,
                    "top_k": top_k
                }).fetchall()

            docs = [r[0] for r in rows]
            metas = [r[1] if isinstance(r[1], dict) else json.loads(r[1] or "{}") for r in rows]
            distances = [float(r[2]) for r in rows]

            return {
                "documents": [docs],
                "metadatas": [metas],
                "distances": [distances]
            }
