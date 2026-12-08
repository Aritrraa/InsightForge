import pandas as pd
import os
from pathlib import Path

from utils.supabase_storage import ensure_local_file, get_stored_name_from_path

def load_df(file_path: str, file_type, load_cleaned: bool = True) -> pd.DataFrame:
    """
    Robustly loads a pandas DataFrame from a file path.
    Supports CSV (with multiple encoding fallbacks) and Excel.
    Checks if a cleaned version of the file exists and loads it instead.
    (In-memory caching removed to support 512MB free-tier deployments).
    """
    # 1. Resolve path (check if a cleaned file counterpart exists)
    path_obj = Path(file_path)
    
    # Recover original file if it doesn't exist locally
    stored_name = get_stored_name_from_path(file_path)
    original_path = path_obj.parent / stored_name
    
    if not original_path.exists():
        ensure_local_file(str(original_path), stored_name)
        
    cleaned_path = path_obj.parent / f"{original_path.stem}_cleaned{original_path.suffix}"
    
    # If the original exists but the cleaned file does not (wiped by restart), regenerate the cleaned file
    if load_cleaned and original_path.exists() and not cleaned_path.exists():
        from preprocessing.preprocessor import preprocess_file
        try:
            preprocess_file(str(original_path), file_type)
        except Exception as pre_err:
            print(f"Failed to auto-preprocess restored file: {pre_err}")

    if load_cleaned and cleaned_path.exists():
        path = str(cleaned_path)
    else:
        # Fallback to the legacy replace method just in case
        legacy_cleaned = file_path.replace(".", "_cleaned.", 1)
        if load_cleaned and os.path.exists(legacy_cleaned):
            path = legacy_cleaned
        else:
            path = str(original_path)

    # 3. Get file type string representation
    ft = file_type.value if hasattr(file_type, "value") else str(file_type)
    ft = ft.lower()

    # 4. Load the file based on its type
    df = None
    if ft == "csv":
        encodings = ["utf-8", "latin-1", "cp1252", "utf-16"]
        for encoding in encodings:
            try:
                df = pd.read_csv(path, encoding=encoding)
                break
            except (UnicodeDecodeError, LookupError):
                continue
        # If all encodings fail, let the default read_csv attempt raise its exception
        if df is None:
            df = pd.read_csv(path)
    else:
        df = pd.read_excel(path)

    return df
