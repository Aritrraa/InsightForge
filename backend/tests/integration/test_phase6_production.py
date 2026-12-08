"""
Phase 6.2 — Embedding Compatibility and Stale Recovery Tests
"""
import pytest
import uuid
import datetime
from vector_store.chroma_adapter import ChromaAdapter, EmbeddingIncompatibleError
from database.connection import SessionLocal
from database.models import Execution, User, Investigation


class TestEmbeddingCompatibility:
    """Verify that the vector store rejects incompatible embedding dimensions."""

    def setup_method(self):
        self.adapter = ChromaAdapter(persist_directory="./tests/fixtures/chroma_db_test")
        self.col_name = f"compat_test_{uuid.uuid4().hex[:8]}"

    def teardown_method(self):
        try:
            self.adapter.client.delete_collection(self.col_name)
        except Exception:
            pass

    def test_index_stores_embedding_metadata(self):
        self.adapter.index_chunks(
            collection_name=self.col_name,
            chunks=[{"text": "hello world"}],
            embeddings=[[0.1, 0.2, 0.3]],
            metadatas=[{"file_id": "f1"}],
            ids=["c1"],
            embedding_provider="gemini",
            embedding_model="embedding-2",
        )
        meta = self.adapter.get_collection_metadata(self.col_name)
        assert meta["_embedding_provider"] == "gemini"
        assert meta["_embedding_model"] == "embedding-2"
        assert meta["_embedding_dimension"] == "3"

    def test_search_rejects_wrong_dimension(self):
        self.adapter.index_chunks(
            collection_name=self.col_name,
            chunks=[{"text": "hello world"}],
            embeddings=[[0.1, 0.2, 0.3]],
            metadatas=[{"file_id": "f1"}],
            ids=["c1"],
            embedding_provider="gemini",
            embedding_model="embedding-2",
        )
        # Search with wrong dimension (5 instead of 3)
        with pytest.raises(EmbeddingIncompatibleError):
            self.adapter.search(self.col_name, [0.1, 0.2, 0.3, 0.4, 0.5])

    def test_search_accepts_correct_dimension(self):
        self.adapter.index_chunks(
            collection_name=self.col_name,
            chunks=[{"text": "hello world"}],
            embeddings=[[0.1, 0.2, 0.3]],
            metadatas=[{"file_id": "f1"}],
            ids=["c1"],
            embedding_provider="gemini",
            embedding_model="embedding-2",
        )
        results = self.adapter.search(self.col_name, [0.1, 0.2, 0.3])
        assert len(results["documents"][0]) == 1


class TestStaleExecutionRecovery:
    """Verify that the startup recovery logic correctly marks stale executions."""

    def test_stale_execution_recovery_logic(self):
        """Simulate the recovery SQL logic manually."""
        from sqlalchemy import update

        db = SessionLocal()
        try:
            # Create a user and investigation
            user = User(email=f"stale_{uuid.uuid4()}@test.com", name="Stale", hashed_password="X")
            db.add(user)
            db.commit()

            inv = Investigation(user_id=user.id, title="Stale Test")
            db.add(inv)
            db.commit()

            # Create a stale execution (created 10 minutes ago, still EXECUTING)
            stale_exec = Execution(
                investigation_id=inv.id,
                user_id=user.id,
                query="stale query",
                status="EXECUTING",
            )
            # Override created_at to simulate staleness
            db.add(stale_exec)
            db.commit()
            
            stale_exec.started_at = datetime.datetime.utcnow() - datetime.timedelta(minutes=10)
            db.commit()
            exec_id = stale_exec.id

            # Run the same recovery logic as main.py lifespan
            threshold = datetime.datetime.utcnow() - datetime.timedelta(minutes=5)
            stmt = (
                update(Execution)
                .where(Execution.status.in_(["RECEIVED", "PLANNING", "RUNNING", "EXECUTING", "COLLECTING_EVIDENCE", "SYNTHESIZING"]))
                .where(Execution.started_at < threshold)
                .values(
                    status="FAILED",
                    completed_at=datetime.datetime.utcnow(),
                    error_metadata={"errors": ["EXECUTION_INTERRUPTED"]},
                )
            )
            result = db.execute(stmt)
            db.commit()

            assert result.rowcount >= 1

            # Verify the execution is now FAILED
            recovered = db.query(Execution).filter(Execution.id == exec_id).first()
            assert recovered.status == "FAILED"
            assert recovered.error_metadata == {"errors": ["EXECUTION_INTERRUPTED"]}
            assert recovered.completed_at is not None

        finally:
            db.rollback()
            db.close()
