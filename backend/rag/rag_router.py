from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
import uuid, os, logging

from database.connection import get_db
from database.models import User, UploadedFile, ChatSession, ChatMessage
from auth.auth_handler import get_current_user
from services.rag_service import RagService, rebuild_sqlite_table_bg
from providers.llm.factory import get_llm_provider

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/rag", tags=["RAG"])

# --- Request Models ---
class IngestRequest(BaseModel):
    file_id: str

class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str
    file_ids: Optional[List[str]] = None
    provider: str = "groq"

# --- Response Models ---
class IngestResponse(BaseModel):
    message: str
    chunk_count: int

class ChatResponse(BaseModel):
    session_id: str
    answer: str
    context_used: bool
    status: str = "success"

class SessionItem(BaseModel):
    id: str
    title: str
    created_at: str

class MessageItem(BaseModel):
    id: str
    role: str
    content: str
    created_at: str

class DeleteResponse(BaseModel):
    message: str

@router.post("/ingest", response_model=IngestResponse)
async def ingest_file(
    req: IngestRequest, 
    request: Request,
    rag_service: RagService = Depends(),
    current_user: User = Depends(get_current_user)
):
    try:
        file_uuid = uuid.UUID(req.file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")
    
    f = rag_service.db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
        
    chunks = await rag_service.extract_chunks(f)
    if not chunks:
        raise HTTPException(status_code=400, detail="Could not extract text")
        
    gemini_key = None
    try:
        gemini_key = rag_service.get_key_from_db(current_user.id, "gemini")
    except Exception:
        gemini_key = None
        
    if not gemini_key:
        raise HTTPException(status_code=400, detail="Gemini API key is strictly required for document processing (embeddings) to maintain Free-Tier memory limits. Please add it in Settings.")
        
    from rag.gemini_embeddings import GeminiEmbeddings, GeminiEmbeddingError
    from vector_store import get_vector_repository
    embeddings = GeminiEmbeddings(api_key=gemini_key)
    vector_repo = get_vector_repository()
    col_name = f"user_{str(current_user.id).replace('-', '')[:20]}"

    def _do_vector_insert():
        try:
            vector_repo.delete_source(col_name, req.file_id)
        except Exception:
            logger.warning(f"Failed to delete existing vector chunks for file {req.file_id}", exc_info=True)

        texts = [c["text"] for c in chunks]
        metas = [
            {
                "file_id": req.file_id,
                "file_name": f.original_name,
                "chunk_idx": c["idx"],
                "user_id": str(current_user.id),
            }
            for c in chunks
        ]
        ids = [f"{req.file_id}_chunk_{c['idx']}" for c in chunks]
        embedded_texts = embeddings.embed_documents(texts)
        if embedded_texts:
            vector_repo.index_chunks(
                col_name,
                chunks,
                embedded_texts,
                metas,
                ids,
                embedding_provider="gemini",
                embedding_model="gemini-embedding-2",
            )

    import asyncio
    try:
        await asyncio.to_thread(_do_vector_insert)
    except GeminiEmbeddingError as emb_err:
        raise HTTPException(status_code=502, detail=f"Embedding generation failed: {emb_err}")

    return IngestResponse(message=f"Ingested {len(chunks)} chunks", chunk_count=len(chunks))


@router.post("/chat", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    rag_service: RagService = Depends(),
    current_user: User = Depends(get_current_user)
):
    from providers.llm.factory import validate_llm_provider
    try:
        provider_norm = validate_llm_provider(req.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # 1. Resolve or Create Session
    session_id = await rag_service.resolve_session(req.session_id, req.message, current_user.id)
    chroma_client = getattr(request.app.state, "chroma_client", None)

    # 2. Check Semantic Cache (Non-blocking)
    cached_answer = await rag_service.check_cache_async(req.message, current_user.id, chroma_client)
    if cached_answer:
        await rag_service.save_chat_history(session_id, current_user.id, req.message, cached_answer)
        return ChatResponse(session_id=session_id, answer=cached_answer, context_used=True, status="success (cached)")

    # 3. Process File-Based SQL/RAG (Non-blocking)
    if req.file_ids:
        file_status, sql_answer = await rag_service.process_file_query_async(
            req.file_ids[0], req.message, provider_norm, current_user.id, background_tasks
        )
        if file_status == "rebuilding":
            return ChatResponse(session_id=session_id, answer=sql_answer, context_used=False, status="processing")
        if sql_answer:
            await rag_service.save_chat_history(session_id, current_user.id, req.message, sql_answer)
            await rag_service.update_cache_async(req.message, sql_answer, current_user.id, chroma_client)
            return ChatResponse(session_id=session_id, answer=sql_answer, context_used=True, status="success")

    # 4. Standard RAG Generation
    from rag.gemini_embeddings import GeminiEmbeddingError
    try:
        answer = await rag_service.generate_rag_answer_async(
            req.message, req.file_ids, provider_norm, current_user.id, chroma_client
        )
    except GeminiEmbeddingError as emb_err:
        raise HTTPException(status_code=502, detail=f"Embedding generation failed: {emb_err}")

    # 5. Save History and Update Cache
    await rag_service.save_chat_history(session_id, current_user.id, req.message, answer)
    await rag_service.update_cache_async(req.message, answer, current_user.id, chroma_client)

    return ChatResponse(session_id=session_id, answer=answer, context_used=bool(req.file_ids), status="success")

@router.get("/sessions", response_model=List[SessionItem])
def get_sessions(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = db.query(ChatSession).filter(ChatSession.user_id == current_user.id)\
              .order_by(ChatSession.created_at.desc()).limit(50).all()
    return [SessionItem(id=str(s.id), title=s.title, created_at=s.created_at.isoformat()) for s in rows]

@router.get("/sessions/{session_id}/messages", response_model=List[MessageItem])
def get_messages(session_id: str, skip: int = 0, limit: int = 50, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        session_uuid = uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID format")
    if not db.query(ChatSession).filter(ChatSession.id == session_uuid, ChatSession.user_id == current_user.id).first():
        raise HTTPException(status_code=404, detail="Session not found")
    msgs = db.query(ChatMessage).filter(ChatMessage.session_id == session_uuid)\
              .order_by(ChatMessage.created_at.asc()).offset(skip).limit(limit).all()
    return [MessageItem(id=str(m.id), role=m.role, content=m.content, created_at=m.created_at.isoformat()) for m in msgs]

@router.delete("/sessions/{session_id}", response_model=DeleteResponse)
def delete_session(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        session_uuid = uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID format")
    s = db.query(ChatSession).filter(ChatSession.id == session_uuid, ChatSession.user_id == current_user.id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Not found")
    db.delete(s)
    db.commit()
    return DeleteResponse(message="Deleted")
