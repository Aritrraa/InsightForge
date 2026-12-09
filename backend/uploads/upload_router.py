from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
import os, uuid, shutil, logging, asyncio
from pathlib import Path

from database.connection import get_db
from database.models import User, UploadedFile, FileType
from auth.auth_handler import get_current_user
from preprocessing.preprocessor import preprocess_file

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/files", tags=["File Upload"])

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploaded_files"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE_MB", "10")) * 1024 * 1024

EXTENSION_MAP = {
    ".csv": FileType.CSV, ".xlsx": FileType.EXCEL,
    ".xls": FileType.EXCEL, ".pdf": FileType.PDF, ".docx": FileType.DOCX,
}

# --- Pydantic Response Models ---
class FileItem(BaseModel):
    id: str
    original_name: str
    file_type: str
    file_size: int
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    columns: Optional[list] = None
    data_quality_score: Optional[float] = None
    is_processed: bool
    error: Optional[str] = None
    created_at: str

class UploadResponse(BaseModel):
    id: str
    original_name: str
    file_type: str
    file_size: int
    created_at: str
    message: str

class FileStatusResponse(BaseModel):
    status: str

class DeleteResponse(BaseModel):
    message: str

def _file_dict(f) -> dict:
    error_msg = None
    if f.preprocessing_metadata and isinstance(f.preprocessing_metadata, dict) and "error" in f.preprocessing_metadata:
        error_msg = f.preprocessing_metadata["error"]
    return {
        "id": str(f.id), 
        "original_name": f.original_name,
        "file_type": f.file_type.value if hasattr(f.file_type, "value") else f.file_type,
        "file_size": f.file_size, 
        "row_count": f.row_count,
        "column_count": f.column_count, 
        "columns": f.columns,
        "data_quality_score": f.data_quality_score,
        "is_processed": f.is_processed,
        "error": error_msg,
        "created_at": f.created_at.isoformat(),
    }

def _save_file_sync(file_obj, file_path):
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file_obj, buffer)

@router.post("/upload", status_code=201, response_model=UploadResponse)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    raw_name = (file.filename or "").replace("\\", "/")
    safe_name = os.path.basename(raw_name).strip()
    if not safe_name:
        raise HTTPException(status_code=400, detail="Invalid file name")

    ext = Path(safe_name).suffix.lower()
    file_type = EXTENSION_MAP.get(ext)
    if not file_type:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail=f"File too large. Max {MAX_FILE_SIZE // 1024 // 1024}MB")

    stored_name = f"{uuid.uuid4()}_{safe_name}"
    user_dir = UPLOAD_DIR / str(current_user.id)
    user_dir.mkdir(parents=True, exist_ok=True)
    file_path = user_dir / stored_name

    # OOM Vulnerability Fix: Stream directly to disk using a thread pool
    await asyncio.to_thread(_save_file_sync, file.file, file_path)

    db_file = UploadedFile(
        id=uuid.uuid4(), user_id=current_user.id,
        original_name=safe_name, stored_name=stored_name,
        file_type=file_type, file_size=file_size,
        file_path=str(file_path), is_processed=False,
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    background_tasks.add_task(_preprocess_bg, str(db_file.id), str(file_path), file_type, str(current_user.id))

    return UploadResponse(
        id=str(db_file.id), 
        original_name=db_file.original_name,
        file_type=db_file.file_type.value if hasattr(db_file.file_type, "value") else db_file.file_type,
        file_size=db_file.file_size,
        created_at=db_file.created_at.isoformat(),
        message="File uploaded. Processing in background."
    )

@router.get("/", response_model=List[FileItem])
def list_files(skip: int = 0, limit: int = 50, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    files = db.query(UploadedFile).filter(UploadedFile.user_id == current_user.id)\
              .order_by(UploadedFile.created_at.desc()).offset(skip).limit(limit).all()
    return [_file_dict(f) for f in files]

@router.get("/{file_id}", response_model=FileItem)
def get_file(file_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        file_uuid = uuid.UUID(file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")
    f = db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
    return _file_dict(f)

@router.get("/{file_id}/status", response_model=FileStatusResponse)
def get_file_status(file_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        file_uuid = uuid.UUID(file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")
    f = db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
    return FileStatusResponse(status=f.cache_status or "ready")

@router.get("/{file_id}/download")
async def download_file(file_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Authenticated, user-scoped download endpoint.
    Recovers file from object storage if local replica is absent.
    """
    try:
        file_uuid = uuid.UUID(file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")
    f = db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
        
    from utils.supabase_storage import ensure_local_file_async
    local_path = await ensure_local_file_async(f.file_path, f.stored_name, user_id=str(current_user.id))
    
    if not os.path.exists(local_path):
        raise HTTPException(status_code=404, detail="File not found on storage")
        
    return FileResponse(
        path=local_path,
        filename=f.original_name,
        media_type="application/octet-stream"
    )

@router.delete("/{file_id}", response_model=DeleteResponse)
async def delete_file(file_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        file_uuid = uuid.UUID(file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")
    f = db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
    
    # 1. Delete from Supabase Storage asynchronously (scoped and legacy root)
    try:
        from utils.supabase_storage import SupabaseStorageClient
        client = SupabaseStorageClient()
        if client.enabled:
            await client.delete_file_async(f"users/{current_user.id}/files/{f.stored_name}")
            await client.delete_file_async(f.stored_name)
    except Exception as sup_err:
        logger.warning(f"Failed to delete file from Supabase: {sup_err}", exc_info=True)

    # 2. Delete local files (original and cleaned)
    try:
        os.remove(f.file_path)
    except FileNotFoundError:
        pass
    try:
        path_obj = Path(f.file_path)
        cleaned_path = path_obj.parent / f"{path_obj.stem}_cleaned{path_obj.suffix}"
        if cleaned_path.exists():
            os.remove(cleaned_path)
    except Exception:
        pass

    # 3. Delete SQLite cached table
    try:
        import sqlite3
        user_db_path = UPLOAD_DIR / str(current_user.id) / "cache.db"
        db_conn = sqlite3.connect(str(user_db_path))
        cursor = db_conn.cursor()
        table_name = f"file_{str(file_uuid).replace('-', '_')}"
        cursor.execute(f"DROP TABLE IF EXISTS {table_name}")
        db_conn.commit()
        db_conn.close()
    except Exception as sql_err:
        logger.warning(f"Failed to delete SQLite cache table: {sql_err}", exc_info=True)

    db.delete(f)
    db.commit()
    return DeleteResponse(message="File deleted")

def _sqlite_to_sql_sync(file_path: str, file_type, file_uuid: uuid.UUID, user_id: str):
    import sqlite3
    from utils.dataframe_loader import load_df
    df = load_df(file_path, file_type)
    user_db_path = UPLOAD_DIR / str(user_id) / "cache.db"
    db_conn = sqlite3.connect(str(user_db_path))
    table_name = f"file_{str(file_uuid).replace('-', '_')}"
    df.to_sql(table_name, db_conn, if_exists="replace", index=False)
    db_conn.close()
    return table_name

async def _preprocess_bg(file_id: str, file_path: str, file_type, user_id: str):
    from database.connection import SessionLocal
    from database.models import UploadedFile
    db = SessionLocal()
    try:
        # Wrap CPU intensive preprocessing in a thread
        metadata = await asyncio.to_thread(preprocess_file, file_path, file_type)
        file_uuid = uuid.UUID(file_id) if isinstance(file_id, str) else file_id
        f = db.query(UploadedFile).filter(UploadedFile.id == file_uuid).first()
        if f:
            # 1. Upload to Supabase Storage in a thread
            try:
                from utils.supabase_storage import SupabaseStorageClient
                import mimetypes
                
                client = SupabaseStorageClient()
                if client.enabled:
                    def _read_file():
                        with open(file_path, "rb") as f_in:
                            return f_in.read()
                    content_bytes = await asyncio.to_thread(_read_file)
                    
                    mime_type, _ = mimetypes.guess_type(file_path)
                    if not mime_type:
                        mime_type = "application/octet-stream"
                    scoped_name = f"users/{user_id}/files/{f.stored_name}"
                    await asyncio.to_thread(client.upload_file, scoped_name, content_bytes, mime_type)
                    logger.info(f"File {scoped_name} successfully uploaded to Supabase Storage.")
            except Exception as sup_err:
                logger.error(f"Failed to upload file to Supabase: {sup_err}", exc_info=True)

            f.row_count = metadata.get("row_count")
            f.column_count = metadata.get("column_count")
            f.columns = metadata.get("columns")
            f.data_quality_score = metadata.get("data_quality_score")
            f.preprocessing_metadata = metadata
            f.is_processed = True
            
            # 2. SQLite conversion in a thread
            ft_str = file_type.value if hasattr(file_type, "value") else str(file_type).lower()
            if ft_str in ("csv", "excel"):
                try:
                    table_name = await asyncio.to_thread(_sqlite_to_sql_sync, file_path, file_type, file_uuid, user_id)
                    f.cache_status = "ready"
                    logger.info(f"File {file_uuid} successfully loaded and indexed in SQLite table {table_name}")
                except Exception as sq_err:
                    f.cache_status = "failed"
                    logger.error(f"Failed to convert file {file_uuid} to SQLite: {sq_err}", exc_info=True)

            db.commit()
    except Exception as e:
        logger.error(f"Preprocessing error: {e}", exc_info=True)
        try:
            file_uuid = uuid.UUID(file_id) if isinstance(file_id, str) else file_id
            f = db.query(UploadedFile).filter(UploadedFile.id == file_uuid).first()
            if f:
                f.is_processed = True
                f.cache_status = "failed"
                f.preprocessing_metadata = {"error": f"Preprocessing failed: {str(e)}"}
                db.commit()
        except Exception as db_err:
            logger.error(f"Failed to record preprocessing error in DB: {db_err}", exc_info=True)
    finally:
        db.close()
