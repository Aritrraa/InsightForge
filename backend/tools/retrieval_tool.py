import uuid
from typing import Dict, Any, List
import asyncio
import os
from sqlalchemy.orm import Session
from database.models import UploadedFile, APIKey
from database.connection import SessionLocal
from utils.encryption import decrypt_key
from .base import BaseTool, ToolRequest, ToolResult
from vector_store import get_vector_repository

class DocumentRetrievalTool(BaseTool):
    tool_id = "document_retrieval"
    version = "1.0"
    purpose = "Retrieve semantic chunks from unstructured documents using vector search"
    supported_source_types = ["pdf", "docx"]
    capabilities = ["semantic_search", "rag", "document_retrieval"]

    async def execute(self, request: ToolRequest) -> ToolResult:
        query = request.query
        if not query:
            return ToolResult(status="failed", safe_error_information="Missing query for retrieval.")
            
        file_uuids = request.source_refs or []
        
        with SessionLocal() as db:
            key = db.query(APIKey).filter(APIKey.user_id == request.user_id, APIKey.provider == "gemini", APIKey.is_active == True).first()
            api_key = decrypt_key(key.encrypted_key) if key else os.getenv("DEFAULT_GEMINI_API_KEY")
            
            if not api_key:
                return ToolResult(status="failed", safe_error_information="Missing Gemini API key for embeddings.")
                
            from rag.gemini_embeddings import GeminiEmbeddings
            embeddings = GeminiEmbeddings(api_key=api_key)
            
            try:
                # Embed query
                query_embedding = await asyncio.to_thread(embeddings.embed_query, query)
                
                # Fetch results from Vector store
                collection_name = f"user_{str(request.user_id).replace('-', '')[:20]}"
                vector_repo = get_vector_repository()
                
                source_id_strs = [str(fid) for fid in file_uuids] if file_uuids else None
                
                search_results = await asyncio.to_thread(
                    vector_repo.search, 
                    collection_name, 
                    query_embedding, 
                    source_ids=source_id_strs, 
                    top_k=5
                )
                
                if not search_results or not search_results.get("documents") or not search_results["documents"][0]:
                    return ToolResult(
                        status="completed",
                        structured_output={"chunks": []},
                        evidence_candidates=[]
                    )
                
                docs = search_results["documents"][0]
                metas = search_results.get("metadatas", [[]])[0]
                dists = search_results.get("distances", [[]])[0]
                
                evidence_candidates = []
                chunks_info = []
                
                for idx, doc in enumerate(docs):
                    meta = metas[idx] if idx < len(metas) else {}
                    dist = dists[idx] if idx < len(dists) else 0.0
                    source_id = meta.get("file_id")
                    
                    chunks_info.append({
                        "content": doc,
                        "metadata": meta,
                        "distance": dist
                    })
                    
                    evidence_candidates.append({
                        "evidence_type": "document_chunk",
                        "source_id": source_id,
                        "location_json": meta,
                        "content_excerpt": doc[:2000]
                    })
                    
                return ToolResult(
                    status="completed",
                    structured_output={"chunks": chunks_info},
                    evidence_candidates=evidence_candidates
                )
            except Exception as e:
                return ToolResult(status="failed", safe_error_information=f"Retrieval failed: {e}")
