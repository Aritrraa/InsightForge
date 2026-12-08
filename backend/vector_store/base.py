from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class VectorRepository(ABC):
    @abstractmethod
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
        pass

    @abstractmethod
    def delete_source(self, collection_name: str, source_id: str):
        pass

    @abstractmethod
    def search(self, collection_name: str, query_embedding: List[float], source_ids: Optional[List[str]] = None, top_k: int = 5) -> Dict[str, Any]:
        pass
