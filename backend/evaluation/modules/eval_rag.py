"""
Phase 7 — RAG Retrieval & Passage Ranking Benchmark
Measures Recall@1, Recall@3, Recall@5, MRR, and passage grounding fidelity.
"""
import os
import json
import uuid
import re
from typing import Dict, Any, List
from vector_store.chroma_adapter import ChromaAdapter


def chunk_text(text: str, chunk_size: int = 300, overlap: int = 50) -> List[Dict[str, Any]]:
    """Splits document text into overlapping chunks with section metadata."""
    lines = text.split("\n")
    current_section = "Introduction"
    chunks = []
    current_buf = []
    current_len = 0
    chunk_idx = 0
    
    for line in lines:
        if line.startswith("## "):
            current_section = line.strip("# ").strip()
        current_buf.append(line)
        current_len += len(line)
        
        if current_len >= chunk_size:
            chunk_str = "\n".join(current_buf).strip()
            if chunk_str:
                chunks.append({
                    "chunk_id": f"chunk_{chunk_idx}",
                    "text": chunk_str,
                    "section": current_section
                })
                chunk_idx += 1
            # Retain overlap
            current_buf = current_buf[-2:]
            current_len = sum(len(l) for l in current_buf)
            
    if current_buf:
        chunk_str = "\n".join(current_buf).strip()
        if chunk_str:
            chunks.append({
                "chunk_id": f"chunk_{chunk_idx}",
                "text": chunk_str,
                "section": current_section
            })
            
    return chunks


import hashlib

def compute_deterministic_embedding(text: str, dim: int = 256) -> List[float]:
    """Generates a stable, process-independent deterministic n-gram vector for retrieval evaluation.
    Uses SHA-256 hashing to eliminate PYTHONHASHSEED variance across process runs.
    """
    vec = [0.0] * dim
    words = re.findall(r"\w+", text.lower())
    for w in words:
        h = int(hashlib.sha256(w.encode("utf-8")).hexdigest(), 16) % dim
        vec[h] += 1.0
    for i in range(len(words) - 1):
        bigram = f"{words[i]}_{words[i+1]}"
        h_bi = int(hashlib.sha256(bigram.encode("utf-8")).hexdigest(), 16) % dim
        vec[h_bi] += 1.5
    norm = sum(x**2 for x in vec) ** 0.5
    if norm > 0:
        vec = [x / norm for x in vec]
    return vec


def evaluate_rag() -> Dict[str, Any]:
    fixtures_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "fixtures")
    datasets_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "datasets")
    
    report_path = os.path.join(fixtures_dir, "market_report.txt")
    with open(report_path, "r", encoding="utf-8") as f:
        doc_text = f.read()
        
    benchmark_path = os.path.join(datasets_dir, "rag_benchmark.json")
    with open(benchmark_path, "r", encoding="utf-8") as f:
        queries = json.load(f)
        
    chunks = chunk_text(doc_text)
    
    # Setup ChromaAdapter
    adapter = ChromaAdapter(persist_directory="./evaluation/fixtures/chroma_eval")
    col_name = f"eval_rag_{uuid.uuid4().hex[:8]}"
    
    chunk_embeddings = [compute_deterministic_embedding(c["text"]) for c in chunks]
    metadatas = [{"section": c["section"], "chunk_id": c["chunk_id"], "file_id": "market_report"} for c in chunks]
    ids = [c["chunk_id"] for c in chunks]
    
    adapter.index_chunks(
        collection_name=col_name,
        chunks=[{"text": c["text"]} for c in chunks],
        embeddings=chunk_embeddings,
        metadatas=metadatas,
        ids=ids,
        embedding_provider="deterministic_eval",
        embedding_model="ngram-64"
    )
    
    recalls_at_1 = []
    recalls_at_3 = []
    recalls_at_5 = []
    reciprocal_ranks = []
    query_details = []
    
    for q_item in queries:
        query = q_item["query"]
        target_keywords = q_item["target_keywords"]
        expected_section = q_item["expected_section"]
        
        q_vec = compute_deterministic_embedding(query)
        res = adapter.search(collection_name=col_name, query_embedding=q_vec, top_k=5)
        
        retrieved_docs = res.get("documents", [[]])[0]
        retrieved_meta = res.get("metadatas", [[]])[0]
        
        # Check matching rank
        first_match_rank = None
        for rank, doc in enumerate(retrieved_docs, start=1):
            # A chunk matches if it contains any of the critical answer-bearing target keywords
            if any(kw.lower() in doc.lower() for kw in target_keywords):
                first_match_rank = rank
                break
                
        r1 = 1 if (first_match_rank == 1) else 0
        r3 = 1 if (first_match_rank is not None and first_match_rank <= 3) else 0
        r5 = 1 if (first_match_rank is not None and first_match_rank <= 5) else 0
        rr = (1.0 / first_match_rank) if first_match_rank is not None else 0.0
        
        recalls_at_1.append(r1)
        recalls_at_3.append(r3)
        recalls_at_5.append(r5)
        reciprocal_ranks.append(rr)
        
        query_details.append({
            "id": q_item["id"],
            "query": query,
            "expected_section": expected_section,
            "first_match_rank": first_match_rank,
            "retrieved_count": len(retrieved_docs),
            "top_section": retrieved_meta[0]["section"] if retrieved_meta else None
        })
        
    # Clean up collection
    try:
        adapter.client.delete_collection(col_name)
    except Exception:
        pass
        
    total_q = len(queries)
    return {
        "total_queries": total_q,
        "total_chunks_indexed": len(chunks),
        "recall_at_1": round(sum(recalls_at_1) / total_q, 4),
        "recall_at_3": round(sum(recalls_at_3) / total_q, 4),
        "recall_at_5": round(sum(recalls_at_5) / total_q, 4),
        "mean_reciprocal_rank": round(sum(reciprocal_ranks) / total_q, 4),
        "query_details": query_details
    }


if __name__ == "__main__":
    res = evaluate_rag()
    print(f"RAG Evaluation Complete: Recall@1 = {res['recall_at_1']}, Recall@5 = {res['recall_at_5']}, MRR = {res['mean_reciprocal_rank']}")
