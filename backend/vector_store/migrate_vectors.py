"""
Vector Database Migration Utility: ChromaDB -> Neon PostgreSQL (pgvector)
Migrates vector embeddings from local ChromaDB persistent collections
into Neon Cloud PostgreSQL using pgvector, preserving all metadata,
dimensions, user isolation, and source IDs.
"""
import os
import sys
import logging
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
load_dotenv()

import chromadb
from vector_store.pgvector_adapter import PgVectorAdapter
from vector_store.chroma_adapter import ChromaAdapter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vector_migration")

def migrate_chroma_to_pgvector(chroma_dir: str = "./chroma_db", verify: bool = True):
    if not os.path.exists(chroma_dir):
        logger.warning(f"ChromaDB directory '{chroma_dir}' not found. No local vectors to migrate.")
        return {"status": "NO_SOURCE_DATA", "migrated_collections": 0, "migrated_vectors": 0}

    logger.info(f"Connecting to ChromaDB at {chroma_dir}...")
    chroma_client = chromadb.PersistentClient(path=chroma_dir)
    collections = chroma_client.list_collections()

    if not collections:
        logger.info("ChromaDB is empty. Zero collections to migrate.")
        return {"status": "EMPTY", "migrated_collections": 0, "migrated_vectors": 0}

    pg_adapter = PgVectorAdapter()
    total_migrated_collections = 0
    total_migrated_vectors = 0
    verification_results = []

    for coll in collections:
        coll_name = coll.name
        count = coll.count()
        logger.info(f"Processing collection '{coll_name}' with {count} items...")

        if count == 0:
            continue

        # Fetch all items from Chroma collection
        data = coll.get(include=["documents", "embeddings", "metadatas"])
        ids = data.get("ids", [])
        documents = data.get("documents", [])
        embeddings = data.get("embeddings", [])
        metadatas = data.get("metadatas", [])

        if not ids or embeddings is None or len(embeddings) == 0:
            logger.warning(f"Collection '{coll_name}' has no embeddings to migrate.")
            continue

        coll_meta = coll.metadata or {}
        provider = coll_meta.get("_embedding_provider", "chroma_migrated")
        model = coll_meta.get("_embedding_model", "chroma_migrated")

        chunks = [{"text": doc} for doc in documents]

        # Index into pgvector
        pg_adapter.index_chunks(
            collection_name=coll_name,
            chunks=chunks,
            embeddings=embeddings,
            metadatas=metadatas or [{} for _ in ids],
            ids=ids,
            embedding_provider=provider,
            embedding_model=model
        )

        total_migrated_collections += 1
        total_migrated_vectors += len(ids)
        logger.info(f"Successfully migrated {len(ids)} vectors for '{coll_name}'.")

        # Verification step
        if verify and len(embeddings) > 0:
            query_vec = embeddings[0]
            chroma_res = coll.query(query_embeddings=[query_vec], n_results=min(3, count))
            pg_res = pg_adapter.search(coll_name, query_vec, top_k=min(3, count))

            top_chroma_doc = chroma_res["documents"][0][0] if chroma_res["documents"] and chroma_res["documents"][0] else None
            top_pg_doc = pg_res["documents"][0][0] if pg_res["documents"] and pg_res["documents"][0] else None

            match = (top_chroma_doc == top_pg_doc)
            verification_results.append({
                "collection": coll_name,
                "top_1_match": match,
                "chroma_top_doc_excerpt": str(top_chroma_doc)[:80] if top_chroma_doc else None,
                "pg_top_doc_excerpt": str(top_pg_doc)[:80] if top_pg_doc else None
            })

    logger.info(f"Migration completed: {total_migrated_collections} collections, {total_migrated_vectors} vectors.")
    return {
        "status": "COMPLETED",
        "migrated_collections": total_migrated_collections,
        "migrated_vectors": total_migrated_vectors,
        "verifications": verification_results
    }

if __name__ == "__main__":
    res = migrate_chroma_to_pgvector()
    print("Migration summary:", res)
