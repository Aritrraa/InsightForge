import os
import httpx
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

class SupabaseStorageClient:
    def __init__(self):
        self.url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
        self.key = os.getenv("SUPABASE_KEY", "").strip()
        self.bucket = os.getenv("SUPABASE_BUCKET", "files").strip()
        self.enabled = bool(self.url and self.key)

    # ─── Synchronous Client Methods (For Thread Pools & Sync Loaders) ───

    def upload_file(self, stored_name: str, content: bytes, content_type: str) -> Optional[str]:
        """
        Uploads file bytes to Supabase Storage bucket.
        Returns the path/key of the stored object if successful, else None.
        """
        if not self.enabled:
            return None
        
        upload_url = f"{self.url}/storage/v1/object/{self.bucket}/{stored_name}"
        headers = {
            "Authorization": f"Bearer {self.key}",
            "Content-Type": content_type
        }
        
        try:
            with httpx.Client(timeout=60.0) as client:
                resp = client.post(upload_url, headers=headers, content=content)
                if resp.status_code == 200:
                    return f"{self.bucket}/{stored_name}"
                else:
                    logger.error(f"Supabase upload error: {resp.status_code} - {resp.text}")
                    return None
        except Exception as e:
            logger.error(f"Supabase upload exception: {e}", exc_info=True)
            return None

    def download_file(self, stored_name: str) -> Optional[bytes]:
        """
        Downloads file bytes from Supabase Storage bucket.
        """
        if not self.enabled:
            return None
            
        download_url = f"{self.url}/storage/v1/object/{self.bucket}/{stored_name}"
        headers = {
            "Authorization": f"Bearer {self.key}"
        }
        
        try:
            with httpx.Client(timeout=60.0) as client:
                resp = client.get(download_url, headers=headers)
                if resp.status_code == 200:
                    return resp.content
                else:
                    logger.error(f"Supabase download error: {resp.status_code} - {resp.text}")
                    return None
        except Exception as e:
            logger.error(f"Supabase download exception: {e}", exc_info=True)
            return None

    def delete_file(self, stored_name: str) -> bool:
        """
        Deletes a file from Supabase Storage bucket.
        """
        if not self.enabled:
            return False
            
        delete_url = f"{self.url}/storage/v1/object/{self.bucket}/{stored_name}"
        headers = {
            "Authorization": f"Bearer {self.key}"
        }
        
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.delete(delete_url, headers=headers)
                return resp.status_code == 200
        except Exception as e:
            logger.error(f"Supabase delete exception: {e}", exc_info=True)
            return False

    # ─── Asynchronous Client Methods (For Async Event Loops) ───

    async def upload_file_async(self, stored_name: str, content: bytes, content_type: str) -> Optional[str]:
        if not self.enabled:
            return None
        upload_url = f"{self.url}/storage/v1/object/{self.bucket}/{stored_name}"
        headers = {
            "Authorization": f"Bearer {self.key}",
            "Content-Type": content_type
        }
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(upload_url, headers=headers, content=content)
                if resp.status_code == 200:
                    return f"{self.bucket}/{stored_name}"
                else:
                    logger.error(f"Supabase async upload error: {resp.status_code} - {resp.text}")
                    return None
        except Exception as e:
            logger.error(f"Supabase async upload exception: {e}", exc_info=True)
            return None

    async def download_file_async(self, stored_name: str) -> Optional[bytes]:
        if not self.enabled:
            return None
        download_url = f"{self.url}/storage/v1/object/{self.bucket}/{stored_name}"
        headers = {"Authorization": f"Bearer {self.key}"}
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.get(download_url, headers=headers)
                if resp.status_code == 200:
                    return resp.content
                else:
                    logger.error(f"Supabase async download error: {resp.status_code} - {resp.text}")
                    return None
        except Exception as e:
            logger.error(f"Supabase async download exception: {e}", exc_info=True)
            return None

    async def delete_file_async(self, stored_name: str) -> bool:
        if not self.enabled:
            return False
        delete_url = f"{self.url}/storage/v1/object/{self.bucket}/{stored_name}"
        headers = {"Authorization": f"Bearer {self.key}"}
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.delete(delete_url, headers=headers)
                return resp.status_code == 200
        except Exception as e:
            logger.error(f"Supabase async delete exception: {e}", exc_info=True)
            return False

    def create_signed_url(self, stored_name: str, expires_in: int = 3600) -> Optional[str]:
        """
        Creates a temporary signed URL for private object access.
        """
        if not self.enabled:
            return None
        sign_url = f"{self.url}/storage/v1/object/sign/{self.bucket}/{stored_name}"
        headers = {
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json"
        }
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(sign_url, headers=headers, json={"expiresIn": expires_in})
                if resp.status_code == 200:
                    data = resp.json()
                    signed = data.get("signedURL")
                    if signed:
                        if signed.startswith("/"):
                            return f"{self.url}/storage/v1{signed}"
                        return signed
                return None
        except Exception as e:
            logger.error(f"Failed to create signed URL: {e}", exc_info=True)
            return None

    async def create_signed_url_async(self, stored_name: str, expires_in: int = 3600) -> Optional[str]:
        """
        Asynchronously creates a temporary signed URL for private object access.
        """
        if not self.enabled:
            return None
        sign_url = f"{self.url}/storage/v1/object/sign/{self.bucket}/{stored_name}"
        headers = {
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json"
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(sign_url, headers=headers, json={"expiresIn": expires_in})
                if resp.status_code == 200:
                    data = resp.json()
                    signed = data.get("signedURL")
                    if signed:
                        if signed.startswith("/"):
                            return f"{self.url}/storage/v1{signed}"
                        return signed
                return None
        except Exception as e:
            logger.error(f"Failed to create signed URL async: {e}", exc_info=True)
            return None


def get_stored_name_from_path(file_path: str) -> str:
    """
    Extracts the original stored_name from a file path, even if it is a cleaned counterpart.
    """
    path_obj = Path(file_path)
    name = path_obj.name
    if "_cleaned" in name:
        suffix = path_obj.suffix
        stem = path_obj.stem
        if stem.endswith("_cleaned"):
            stem = stem[:-8]
        return f"{stem}{suffix}"
    return name


def ensure_local_file(file_path: str, stored_name: str, user_id: Optional[str] = None) -> str:
    """
    Synchronously ensures the file is present locally (uses sync client).
    Checks user-scoped path (users/{user_id}/files/{stored_name}) first, then root stored_name.
    """
    path_obj = Path(file_path)
    if path_obj.exists():
        return str(path_obj)
        
    path_obj.parent.mkdir(parents=True, exist_ok=True)
    client = SupabaseStorageClient()
    if client.enabled:
        logger.info(f"File {stored_name} missing locally. Fetching (sync) from Supabase Storage...")
        uid = user_id or (path_obj.parent.name if len(path_obj.parent.name) == 36 else None)
        content = None
        if uid:
            content = client.download_file(f"users/{uid}/files/{stored_name}")
        if not content:
            content = client.download_file(stored_name)
        if content:
            try:
                with open(path_obj, "wb") as f_out:
                    f_out.write(content)
                logger.info(f"Successfully recovered {stored_name} to {file_path}")
            except Exception as io_err:
                logger.error(f"Failed to write recovered file {stored_name} to disk: {io_err}", exc_info=True)
    return str(path_obj)


async def ensure_local_file_async(file_path: str, stored_name: str, user_id: Optional[str] = None) -> str:
    """
    Asynchronously ensures the file is present locally (uses async client).
    Does not block the FastAPI event loop.
    """
    path_obj = Path(file_path)
    if path_obj.exists():
        return str(path_obj)
        
    path_obj.parent.mkdir(parents=True, exist_ok=True)
    client = SupabaseStorageClient()
    if client.enabled:
        logger.info(f"File {stored_name} missing locally. Fetching (async) from Supabase Storage...")
        uid = user_id or (path_obj.parent.name if len(path_obj.parent.name) == 36 else None)
        content = None
        if uid:
            content = await client.download_file_async(f"users/{uid}/files/{stored_name}")
        if not content:
            content = await client.download_file_async(stored_name)
        if content:
            try:
                with open(path_obj, "wb") as f_out:
                    f_out.write(content)
                logger.info(f"Successfully recovered {stored_name} to {file_path} (async)")
            except Exception as io_err:
                logger.error(f"Failed to write recovered file {stored_name} to disk: {io_err}", exc_info=True)
    return str(path_obj)
