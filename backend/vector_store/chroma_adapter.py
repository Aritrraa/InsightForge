from typing import List, Dict, Any, Optional
import chromadb
import logging
from .base import VectorRepository

logger = logging.getLogger(__name__)

# Metadata key constants for embedding compatibility
_META_EMBEDDING_PROVIDER = "_embedding_provider"
_META_EMBEDDING_MODEL = "_embedding_model"
_META_EMBEDDING_DIMENSION = "_embedding_dimension"


class EmbeddingIncompatibleError(Exception):
    """Raised when query embedding dimensions don't match the stored collection."""
    pass


class ChromaAdapter(VectorRepository):
    def __init__(self, persist_directory: str = "./chroma_db"):
        self.client = chromadb.PersistentClient(path=persist_directory)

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
        dimension = len(embeddings[0]) if embeddings else 0
        collection = self.client.get_or_create_collection(
            collection_name,
            metadata={
                _META_EMBEDDING_PROVIDER: embedding_provider,
                _META_EMBEDDING_MODEL: embedding_model,
                _META_EMBEDDING_DIMENSION: str(dimension),
            },
        )

        # Validate compatibility with existing collection metadata
        existing_meta = collection.metadata or {}
        existing_dim = existing_meta.get(_META_EMBEDDING_DIMENSION)
        if existing_dim and int(existing_dim) != dimension and dimension > 0:
            raise EmbeddingIncompatibleError(
                f"Collection '{collection_name}' was created with dimension {existing_dim}, "
                f"but new embeddings have dimension {dimension}. "
                f"Existing: provider={existing_meta.get(_META_EMBEDDING_PROVIDER)}, "
                f"model={existing_meta.get(_META_EMBEDDING_MODEL)}. "
                f"New: provider={embedding_provider}, model={embedding_model}."
            )

        collection.add(
            embeddings=embeddings,
            documents=[c["text"] for c in chunks],
            metadatas=metadatas,
            ids=ids,
        )

    def delete_source(self, collection_name: str, source_id: str):
        try:
            collection = self.client.get_collection(collection_name)
            collection.delete(where={"file_id": source_id})
        except ValueError:
            pass  # Collection does not exist

    def search(
        self,
        collection_name: str,
        query_embedding: List[float],
        source_ids: Optional[List[str]] = None,
        top_k: int = 5,
    ) -> Dict[str, Any]:
        try:
            collection = self.client.get_collection(collection_name)

            # Validate embedding dimension compatibility
            existing_meta = collection.metadata or {}
            existing_dim = existing_meta.get(_META_EMBEDDING_DIMENSION)
            query_dim = len(query_embedding)
            if existing_dim and int(existing_dim) != query_dim:
                raise EmbeddingIncompatibleError(
                    f"Query embedding dimension ({query_dim}) does not match "
                    f"collection '{collection_name}' dimension ({existing_dim}). "
                    f"Collection was indexed with provider={existing_meta.get(_META_EMBEDDING_PROVIDER)}, "
                    f"model={existing_meta.get(_META_EMBEDDING_MODEL)}."
                )

            where_clause = {"file_id": {"$in": source_ids}} if source_ids else None
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_clause,
            )
            return results
        except ValueError:
            return {"documents": [], "metadatas": [], "distances": []}

    def get_collection_metadata(self, collection_name: str) -> Dict[str, Any]:
        """Return embedding compatibility metadata for a collection."""
        try:
            collection = self.client.get_collection(collection_name)
            return collection.metadata or {}
        except ValueError:
            return {}

