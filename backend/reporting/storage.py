import os
from abc import ABC, abstractmethod
from typing import Optional

class ReportStorage(ABC):
    @abstractmethod
    def save(self, report_id: str, file_bytes: bytes, ext: str, user_id: Optional[str] = None) -> str:
        pass

    @abstractmethod
    def load(self, file_path: str) -> bytes:
        pass

class LocalReportStorage(ReportStorage):
    def __init__(self, base_dir="generated_reports"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def save(self, report_id: str, file_bytes: bytes, ext: str, user_id: Optional[str] = None) -> str:
        file_path = os.path.join(self.base_dir, f"{report_id}.{ext}")
        with open(file_path, "wb") as f:
            f.write(file_bytes)
        return file_path

    def load(self, file_path: str) -> bytes:
        if not os.path.exists(file_path):
            raise FileNotFoundError("Report file not found")
        with open(file_path, "rb") as f:
            return f.read()

class ObjectStorageReportStorage(ReportStorage):
    def __init__(self, local_cache_dir="generated_reports"):
        from utils.supabase_storage import SupabaseStorageClient
        self.client = SupabaseStorageClient()
        self.local_cache_dir = local_cache_dir
        os.makedirs(self.local_cache_dir, exist_ok=True)
        
    def save(self, report_id: str, file_bytes: bytes, ext: str, user_id: Optional[str] = None) -> str:
        # Save locally for cache / immediate fast reads
        local_path = os.path.join(self.local_cache_dir, f"{report_id}.{ext}")
        try:
            with open(local_path, "wb") as f:
                f.write(file_bytes)
        except Exception:
            pass

        stored_name = f"users/{user_id}/reports/{report_id}.{ext}" if user_id else f"reports/{report_id}.{ext}"
        if self.client.enabled:
            mime_map = {
                "pdf": "application/pdf",
                "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                "csv": "text/csv",
            }
            content_type = mime_map.get(ext.lower(), "application/octet-stream")
            result = self.client.upload_file(stored_name, file_bytes, content_type)
            if result:
                return stored_name
        return local_path

    def load(self, file_path: str) -> bytes:
        base_name = os.path.basename(file_path)
        local_cand = os.path.join(self.local_cache_dir, base_name)
        if os.path.exists(file_path):
            with open(file_path, "rb") as f:
                return f.read()
        if os.path.exists(local_cand):
            with open(local_cand, "rb") as f:
                return f.read()
                
        # If missing locally (e.g. fresh container restart), fetch from Supabase
        if self.client.enabled:
            content = self.client.download_file(file_path)
            if not content and not file_path.startswith("reports/"):
                content = self.client.download_file(f"reports/{base_name}")
            if content:
                try:
                    with open(local_cand, "wb") as f_out:
                        f_out.write(content)
                except Exception:
                    pass
                return content
                
        raise FileNotFoundError(f"Report file {file_path} not found in local cache or cloud storage")

def get_report_storage() -> ReportStorage:
    from core.config import settings
    if settings.STORAGE_BACKEND == "object" or settings.ENVIRONMENT == "production":
        return ObjectStorageReportStorage()
    return LocalReportStorage()
