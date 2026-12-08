import pytest
from vector_store.chroma_adapter import ChromaAdapter

def test_vector_repository_source_filtering():
    adapter = ChromaAdapter(persist_directory="./tests/fixtures/chroma_db_test")
    col_name = "test_col_filtering"
    
    # Clean up first
    try:
        adapter.client.delete_collection(col_name)
    except Exception:
        pass
        
    adapter.index_chunks(
        collection_name=col_name,
        chunks=[{"text": "Apple is a fruit"}, {"text": "Car is a vehicle"}],
        embeddings=[[0.1, 0.2], [0.8, 0.9]],
        metadatas=[{"file_id": "file1"}, {"file_id": "file2"}],
        ids=["chunk1", "chunk2"]
    )
    
    # Search without filter
    res_all = adapter.search(col_name, [0.1, 0.2], top_k=2)
    assert len(res_all["documents"][0]) == 2
    
    # Search with source filter (simulate authorized source)
    res_filtered = adapter.search(col_name, [0.1, 0.2], source_ids=["file1"], top_k=2)
    assert len(res_filtered["documents"][0]) == 1
    assert res_filtered["metadatas"][0][0]["file_id"] == "file1"
    
    # Verify retrieving from unauthorized source ID returns nothing or throws
    res_unauth = adapter.search(col_name, [0.8, 0.9], source_ids=["file1"], top_k=2)
    # the vector matches chunk2, but chunk2 is file2, so it shouldn't be returned
    assert len(res_unauth["documents"][0]) == 0 or (len(res_unauth["documents"][0]) == 1 and res_unauth["metadatas"][0][0]["file_id"] == "file1")
    
    # Cleanup
    adapter.client.delete_collection(col_name)

def test_vector_repository_user_isolation():
    # User isolation in InsightForge is handled by separating users into collections
    # e.g. collection_name = f"user_{user_id}"
    adapter = ChromaAdapter(persist_directory="./tests/fixtures/chroma_db_test")
    
    col_u1 = "user_111"
    col_u2 = "user_222"
    
    try:
        adapter.client.delete_collection(col_u1)
        adapter.client.delete_collection(col_u2)
    except Exception:
        pass
        
    adapter.index_chunks(
        collection_name=col_u1,
        chunks=[{"text": "U1 Secret"}],
        embeddings=[[0.5, 0.5]],
        metadatas=[{"file_id": "f1"}],
        ids=["c1"]
    )
    
    adapter.index_chunks(
        collection_name=col_u2,
        chunks=[{"text": "U2 Data"}],
        embeddings=[[0.5, 0.5]],
        metadatas=[{"file_id": "f2"}],
        ids=["c2"]
    )
    
    # If U2 searches their collection, they don't see U1 Secret
    res = adapter.search(col_u2, [0.5, 0.5], top_k=2)
    assert res["documents"][0][0] == "U2 Data"
    
    # Cleanup
    adapter.client.delete_collection(col_u1)
    adapter.client.delete_collection(col_u2)
