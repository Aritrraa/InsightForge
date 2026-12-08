import pandas as pd
import numpy as np
import math
import logging
from pathlib import Path
from typing import Dict, Any
from database.models import FileType
from utils.dataframe_loader import load_df

logger = logging.getLogger(__name__)


def preprocess_file(file_path: str, file_type: FileType) -> Dict[str, Any]:
    """Main entry point. Returns preprocessing metadata dict."""
    ft_str = file_type.value if hasattr(file_type, "value") else str(file_type).lower()
    if ft_str == "pdf" or file_type == FileType.PDF:
        return _process_pdf(file_path)
    elif ft_str == "docx" or file_type == FileType.DOCX:
        return _process_docx(file_path)
    elif ft_str in ("csv", "excel") or file_type in (FileType.CSV, FileType.EXCEL):
        df = load_df(file_path, file_type, load_cleaned=False)
        return _process_tabular(df, file_path)
    return {}


def _process_tabular(df: pd.DataFrame, file_path: str) -> Dict[str, Any]:
    original_rows = len(df)
    original_cols = len(df.columns)

    # ── Cleaning ──────────────────────────────────────────────────────────────
    missing_before = df.isnull().sum().sum()
    duplicates_removed = df.duplicated().sum()
    df = df.drop_duplicates().copy()

    # Fill numeric NaN with median
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    if len(numeric_cols) > 0:
        medians = df[numeric_cols].median()
        df.fillna(medians, inplace=True)

    # Fill string NaN with "Unknown"
    string_cols = df.select_dtypes(include=["object"]).columns
    if len(string_cols) > 0:
        df.fillna({col: "Unknown" for col in string_cols}, inplace=True)

    missing_after = df.isnull().sum().sum()
    missing_fixed = int(missing_before - missing_after)

    # ── Feature Engineering ───────────────────────────────────────────────────
    date_cols = _detect_date_columns(df)
    for col in date_cols:
        try:
            df[col] = pd.to_datetime(df[col])
            df[f"{col}_month"] = df[col].dt.month
            df[f"{col}_quarter"] = df[col].dt.quarter
            df[f"{col}_year"] = df[col].dt.year
            df[f"{col}_dayofweek"] = df[col].dt.dayofweek
        except Exception:
            pass

    # ── Outlier Detection ─────────────────────────────────────────────────────
    outlier_count = 0
    if len(numeric_cols) > 0:
        Q1 = df[numeric_cols].quantile(0.25)
        Q3 = df[numeric_cols].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        outliers = ((df[numeric_cols] < lower_bound) | (df[numeric_cols] > upper_bound)).sum().sum()
        outlier_count = int(outliers)

    # ── Column Metadata ───────────────────────────────────────────────────────
    null_counts = df.isnull().sum().to_dict()
    unique_counts = df.nunique().to_dict()
    
    # Compute numeric statistics in bulk
    numeric_cols_set = set(numeric_cols)
    if len(numeric_cols) > 0:
        mins = df[numeric_cols].min().to_dict()
        maxs = df[numeric_cols].max().to_dict()
        means = df[numeric_cols].mean().to_dict()
        stds = df[numeric_cols].std().to_dict()
        sums = df[numeric_cols].sum().to_dict()
    else:
        mins, maxs, means, stds, sums = {}, {}, {}, {}, {}

    columns_info = []
    for col in df.columns:
        col_name = str(col)
        dtype = str(df[col].dtype)
        col_info = {
            "name": col_name,
            "dtype": dtype,
            "null_count": int(null_counts.get(col, 0)),
            "unique_count": int(unique_counts.get(col, 0)),
        }
        if col in numeric_cols_set:
            def clean_stat(val):
                if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
                    return 0.0
                return float(val)
            col_info.update({
                "min": clean_stat(mins.get(col)),
                "max": clean_stat(maxs.get(col)),
                "mean": clean_stat(means.get(col)),
                "std": clean_stat(stds.get(col)),
                "sum": clean_stat(sums.get(col)),
            })
        columns_info.append(col_info)

    # ── Data Quality Score ─────────────────────────────────────────────────────
    completeness = 1 - (missing_before / max(original_rows * original_cols, 1))
    uniqueness = 1 - (duplicates_removed / max(original_rows, 1))
    consistency = 1 - (outlier_count / max(original_rows * len(numeric_cols), 1))
    quality_score = round((completeness * 0.4 + uniqueness * 0.3 + consistency * 0.3) * 100, 1)

    # Save cleaned file
    path_obj = Path(file_path)
    cleaned_path = str(path_obj.parent / f"{path_obj.stem}_cleaned{path_obj.suffix}")
    try:
        if file_path.endswith(".csv"):
            df.to_csv(cleaned_path, index=False)
        else:
            df.to_excel(cleaned_path, index=False)
    except Exception as e:
        logger.error(f"Failed to save cleaned file to {cleaned_path}: {e}", exc_info=True)

    return {
        "file_type": "tabular",
        "row_count": len(df),
        "column_count": len(df.columns),
        "original_rows": original_rows,
        "columns": columns_info,
        "data_quality_score": quality_score,
        "missing_values_fixed": missing_fixed,
        "duplicates_removed": int(duplicates_removed),
        "outliers_flagged": outlier_count,
        "date_columns_detected": date_cols,
        "numeric_columns": list(numeric_cols),
        "categorical_columns": list(string_cols),
        "cleaned_file_path": cleaned_path,
        "summary": {
            "completeness_pct": round(completeness * 100, 1),
            "uniqueness_pct": round(uniqueness * 100, 1),
            "consistency_pct": round(consistency * 100, 1),
        }
    }



def _detect_date_columns(df: pd.DataFrame) -> list:
    date_cols = []
    for col in df.select_dtypes(include=["object"]).columns:
        if not any(k in str(col).lower() for k in ["date", "time", "day", "month", "year", "created", "updated"]):
            continue
        sample = df[col].dropna().head(10)
        try:
            pd.to_datetime(sample)
            date_cols.append(col)
        except Exception:
            pass
    return date_cols


def _process_pdf(file_path: str) -> Dict[str, Any]:
    try:
        import fitz  # pymupdf
        doc = fitz.open(file_path)
        pages_text = []
        total_words = 0
        for page in doc:
            text = page.get_text()
            pages_text.append(text[:500])  # first 500 chars per page
            total_words += len(text.split())
        doc.close()
        return {
            "file_type": "pdf",
            "page_count": len(pages_text),
            "total_words": total_words,
            "pages_preview": pages_text[:3],
            "data_quality_score": 90.0,
            "row_count": len(pages_text),
            "column_count": 1,
            "columns": [{"name": "content", "dtype": "text"}],
        }
    except Exception as e:
        return {"file_type": "pdf", "error": str(e), "data_quality_score": 0}


def _process_docx(file_path: str) -> Dict[str, Any]:
    try:
        from docx import Document
        doc = Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        total_words = sum(len(p.split()) for p in paragraphs)
        return {
            "file_type": "docx",
            "paragraph_count": len(paragraphs),
            "total_words": total_words,
            "preview": " ".join(paragraphs[:3])[:500],
            "data_quality_score": 90.0,
            "row_count": len(paragraphs),
            "column_count": 1,
            "columns": [{"name": "content", "dtype": "text"}],
        }
    except Exception as e:
        return {"file_type": "docx", "error": str(e), "data_quality_score": 0}
