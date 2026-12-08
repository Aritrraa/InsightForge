import os
from .base import VectorRepository
from .chroma_adapter import ChromaAdapter
from .pgvector_adapter import PgVectorAdapter

def get_vector_repository() -> VectorRepository:
    """
    Factory to return the active VectorRepository.
    Defaults to PgVectorAdapter (persistent in Neon Cloud PostgreSQL).
    Can be configured to ChromaAdapter via VECTOR_STORE=chroma for local offline testing.
    """
    engine = os.getenv("VECTOR_STORE", "pgvector").lower()
    if engine == "chroma":
        return ChromaAdapter()
    return PgVectorAdapter()
