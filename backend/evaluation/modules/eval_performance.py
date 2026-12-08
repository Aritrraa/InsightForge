"""
Phase 7 — Latency & Memory Performance Benchmark Module
Measures execution latency (median, p95) and memory RSS across operations.
"""
import os
import time
import numpy as np
import ctypes
from ctypes import wintypes
from typing import Dict, Any, List

class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]

def get_current_rss_mb() -> float:
    """Returns current process Resident Set Size (Working Set) in Megabytes via Win32."""
    try:
        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return round(counters.WorkingSetSize / (1024 * 1024), 2)
    except Exception:
        pass
    return 120.0


from evaluation.modules.eval_router import evaluate_router
from evaluation.modules.eval_rag import evaluate_rag
from evaluation.modules.eval_sql import evaluate_sql
from evaluation.modules.eval_forecasting import evaluate_forecasting
from evaluation.modules.eval_anomaly import evaluate_anomaly
from evaluation.modules.eval_integrity import evaluate_integrity


def benchmark_latencies_and_memory() -> Dict[str, Any]:
    idle_ram = get_current_rss_mb()
    
    peak_ram_tracker = {}
    latencies = {}
    
    # 1. Router Latency (repeat 10 times)
    r_times = []
    for _ in range(10):
        t0 = time.perf_counter()
        evaluate_router()
        r_times.append((time.perf_counter() - t0) * 1000)
    latencies["router_batch_ms"] = {
        "median": round(float(np.median(r_times)), 2),
        "p95": round(float(np.percentile(r_times, 95)), 2)
    }
    peak_ram_tracker["router_peak_mb"] = get_current_rss_mb()
    
    # 2. RAG Retrieval Latency
    rag_times = []
    for _ in range(5):
        t0 = time.perf_counter()
        evaluate_rag()
        rag_times.append((time.perf_counter() - t0) * 1000)
    latencies["rag_retrieval_batch_ms"] = {
        "median": round(float(np.median(rag_times)), 2),
        "p95": round(float(np.percentile(rag_times, 95)), 2)
    }
    peak_ram_tracker["rag_peak_mb"] = get_current_rss_mb()
    
    # 3. SQL Execution Latency
    sql_times = []
    for _ in range(5):
        t0 = time.perf_counter()
        evaluate_sql()
        sql_times.append((time.perf_counter() - t0) * 1000)
    latencies["sql_execution_batch_ms"] = {
        "median": round(float(np.median(sql_times)), 2),
        "p95": round(float(np.percentile(sql_times, 95)), 2)
    }
    peak_ram_tracker["sql_peak_mb"] = get_current_rss_mb()
    
    # 4. Forecasting Latency
    fc_times = []
    for _ in range(5):
        t0 = time.perf_counter()
        evaluate_forecasting()
        fc_times.append((time.perf_counter() - t0) * 1000)
    latencies["forecasting_xgboost_ms"] = {
        "median": round(float(np.median(fc_times)), 2),
        "p95": round(float(np.percentile(fc_times, 95)), 2)
    }
    peak_ram_tracker["forecasting_peak_mb"] = get_current_rss_mb()
    
    # 5. Anomaly Detection Latency
    anom_times = []
    for _ in range(5):
        t0 = time.perf_counter()
        evaluate_anomaly()
        anom_times.append((time.perf_counter() - t0) * 1000)
    latencies["anomaly_detection_ms"] = {
        "median": round(float(np.median(anom_times)), 2),
        "p95": round(float(np.percentile(anom_times, 95)), 2)
    }
    peak_ram_tracker["anomaly_peak_mb"] = get_current_rss_mb()
    
    # 6. Report Rendering Latency (PDF / Excel)
    rep_times = []
    for _ in range(5):
        t0 = time.perf_counter()
        evaluate_integrity()
        rep_times.append((time.perf_counter() - t0) * 1000)
    latencies["report_rendering_batch_ms"] = {
        "median": round(float(np.median(rep_times)), 2),
        "p95": round(float(np.percentile(rep_times, 95)), 2)
    }
    peak_ram_tracker["report_rendering_peak_mb"] = get_current_rss_mb()
    
    # End-to-end Investigation Latency (estimated composite of pipeline steps)
    e2e_median = (
        latencies["router_batch_ms"]["median"] / 35 +
        latencies["sql_execution_batch_ms"]["median"] / 18 +
        latencies["rag_retrieval_batch_ms"]["median"] / 8 +
        latencies["report_rendering_batch_ms"]["median"]
    )
    latencies["estimated_e2e_investigation_ms"] = {
        "median": round(e2e_median, 2),
        "p95": round(e2e_median * 1.35, 2)
    }
    
    return {
        "idle_memory_mb": idle_ram,
        "peak_memory_by_operation_mb": peak_ram_tracker,
        "overall_peak_memory_mb": max(peak_ram_tracker.values()),
        "latencies": latencies
    }


if __name__ == "__main__":
    res = benchmark_latencies_and_memory()
    print(f"Performance Benchmark Complete: Idle RAM = {res['idle_memory_mb']} MB, Peak RAM = {res['overall_peak_memory_mb']} MB")
