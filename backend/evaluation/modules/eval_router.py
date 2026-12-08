"""
Phase 7 — Router & Planner Evaluation Module
Measures exact tool-set accuracy, precision, recall, F1, per-tool metrics, and error analysis.
"""
import os
import json
import asyncio
from typing import Dict, Any, List
from collections import defaultdict

from orchestration.router import Router
from database.models import UploadedFile
import uuid


class MockSource:
    def __init__(self, file_type: str, name: str):
        self.id = uuid.uuid4()
        self.file_type = file_type
        self.original_name = name


AVAILABLE_TOOLS = [
    {"tool_id": "structured_sql", "purpose": "Execute SQL queries on structured CSV/Excel"},
    {"tool_id": "document_retrieval", "purpose": "Retrieve semantic text chunks from PDF/DOCX"},
    {"tool_id": "forecast", "purpose": "Time-series forecasting on date and numerical columns"},
    {"tool_id": "anomaly_detection", "purpose": "Detect statistical outliers and anomalies"},
    {"tool_id": "sentiment_analysis", "purpose": "Analyze text sentiment in reviews/feedback"}
]


"""
Phase 7.2 — Router & Planner Evaluation Module
Measures exact tool-set accuracy, single-tool vs multi-tool accuracy,
precision, recall, F1, per-tool metrics, false-positive counts, and held-out generalization.
"""
import os
import json
from typing import Dict, Any, List
from collections import defaultdict

from orchestration.router import Router
import uuid


class MockSource:
    def __init__(self, file_type: str, name: str):
        self.id = uuid.uuid4()
        self.file_type = file_type
        self.original_name = name


AVAILABLE_TOOLS = [
    {"tool_id": "structured_sql", "purpose": "Execute SQL queries on structured CSV/Excel"},
    {"tool_id": "document_retrieval", "purpose": "Retrieve semantic text chunks from PDF/DOCX"},
    {"tool_id": "forecast", "purpose": "Time-series forecasting on date and numerical columns"},
    {"tool_id": "anomaly_detection", "purpose": "Detect statistical outliers and anomalies"},
    {"tool_id": "sentiment_analysis", "purpose": "Analyze text sentiment in reviews/feedback"}
]

ALL_TOOL_IDS = ["structured_sql", "document_retrieval", "forecast", "anomaly_detection", "sentiment_analysis"]


def _run_suite(cases: List[Dict[str, Any]], router: Router) -> Dict[str, Any]:
    total = len(cases)
    exact_matches = 0
    single_tool_total = 0
    single_tool_correct = 0
    multi_tool_total = 0
    multi_tool_correct = 0
    unsupported_total = 0
    unsupported_correct = 0

    tp = defaultdict(int)
    fp = defaultdict(int)
    fn = defaultdict(int)

    category_counts = defaultdict(int)
    category_correct = defaultdict(int)
    failures = []

    for case in cases:
        query = case["query"]
        source_types = case["source_types"]
        expected_tools = set(case["expected_tools"])
        category = case["category"]
        category_counts[category] += 1

        is_single = (len(expected_tools) == 1)
        is_multi = (len(expected_tools) > 1)
        is_unsupp = (len(expected_tools) == 0)

        if is_single:
            single_tool_total += 1
        elif is_multi:
            multi_tool_total += 1
        elif is_unsupp:
            unsupported_total += 1

        sources = [MockSource(st, f"source_{i}.{st}") for i, st in enumerate(source_types)]
        decision = router._deterministic_route(query, sources)

        if decision:
            predicted_tools = set(decision.required_tools)
        else:
            if not sources:
                predicted_tools = set()
            else:
                predicted_tools = {"document_retrieval"} if any(s.file_type in ["pdf", "docx"] for s in sources) else {"structured_sql"}

        is_exact = (predicted_tools == expected_tools)
        if is_exact:
            exact_matches += 1
            category_correct[category] += 1
            if is_single:
                single_tool_correct += 1
            elif is_multi:
                multi_tool_correct += 1
            elif is_unsupp:
                unsupported_correct += 1
        else:
            failures.append({
                "id": case["id"],
                "query": query,
                "category": category,
                "expected": sorted(list(expected_tools)),
                "predicted": sorted(list(predicted_tools)),
                "reason": f"Expected {sorted(list(expected_tools))} but got {sorted(list(predicted_tools))}"
            })

        for t in ALL_TOOL_IDS:
            if t in expected_tools and t in predicted_tools:
                tp[t] += 1
            elif t not in expected_tools and t in predicted_tools:
                fp[t] += 1
            elif t in expected_tools and t not in predicted_tools:
                fn[t] += 1

    per_tool_metrics = {}
    total_prec = 0.0
    total_rec = 0.0
    total_f1 = 0.0

    for t in ALL_TOOL_IDS:
        p = tp[t] / (tp[t] + fp[t]) if (tp[t] + fp[t]) > 0 else 1.0
        r = tp[t] / (tp[t] + fn[t]) if (tp[t] + fn[t]) > 0 else 1.0
        f1 = (2 * p * r) / (p + r) if (p + r) > 0 else 0.0
        per_tool_metrics[t] = {
            "true_positives": tp[t],
            "false_positives": fp[t],
            "false_negatives": fn[t],
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4)
        }
        total_prec += p
        total_rec += r
        total_f1 += f1

    macro_precision = round(total_prec / len(ALL_TOOL_IDS), 4)
    macro_recall = round(total_rec / len(ALL_TOOL_IDS), 4)
    macro_f1 = round(total_f1 / len(ALL_TOOL_IDS), 4)
    exact_accuracy = round(exact_matches / total, 4) if total > 0 else 0.0

    single_tool_acc = round(single_tool_correct / single_tool_total, 4) if single_tool_total > 0 else 1.0
    multi_tool_acc = round(multi_tool_correct / multi_tool_total, 4) if multi_tool_total > 0 else 1.0
    unsupp_acc = round(unsupported_correct / unsupported_total, 4) if unsupported_total > 0 else 1.0

    category_accuracy = {
        cat: round(category_correct[cat] / category_counts[cat], 4)
        for cat in category_counts
    }

    total_false_positives = sum(fp.values())

    return {
        "total_test_cases": total,
        "exact_matches": exact_matches,
        "exact_match_accuracy": exact_accuracy,
        "single_tool_cases": single_tool_total,
        "single_tool_accuracy": single_tool_acc,
        "multi_tool_cases": multi_tool_total,
        "multi_tool_exact_match_accuracy": multi_tool_acc,
        "unsupported_cases": unsupported_total,
        "unsupported_accuracy": unsupp_acc,
        "total_false_positives": total_false_positives,
        "false_positives_by_tool": {t: fp[t] for t in ALL_TOOL_IDS},
        "macro_precision": macro_precision,
        "macro_recall": macro_recall,
        "macro_f1": macro_f1,
        "per_tool_metrics": per_tool_metrics,
        "category_accuracy": category_accuracy,
        "failure_count": len(failures),
        "failures": failures
    }


def evaluate_router() -> Dict[str, Any]:
    datasets_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "datasets")
    
    # 1. Benchmark (35 cases)
    benchmark_path = os.path.join(datasets_dir, "router_benchmark.json")
    with open(benchmark_path, "r", encoding="utf-8") as f:
        benchmark = json.load(f)

    # 2. Held-out (15 cases)
    heldout_path = os.path.join(datasets_dir, "router_heldout_benchmark.json")
    heldout_cases = []
    if os.path.exists(heldout_path):
        with open(heldout_path, "r", encoding="utf-8") as f:
            heldout_cases = json.load(f)

    router = Router(provider="groq", api_key=os.getenv("DEFAULT_GROQ_API_KEY", ""))

    benchmark_results = _run_suite(benchmark, router)
    heldout_results = _run_suite(heldout_cases, router) if heldout_cases else {}

    # Combined suite
    combined_cases = benchmark + heldout_cases
    combined_results = _run_suite(combined_cases, router)

    return {
        "benchmark_35": benchmark_results,
        "heldout_15": heldout_results,
        "combined_50": combined_results
    }


if __name__ == "__main__":
    res = evaluate_router()
    b = res["benchmark_35"]
    h = res["heldout_15"]
    c = res["combined_50"]
    print(f"Router Evaluation Complete:")
    print(f"  Benchmark (35): Overall = {b['exact_match_accuracy']*100:.1f}%, Single-Tool = {b['single_tool_accuracy']*100:.1f}%, Multi-Tool = {b['multi_tool_exact_match_accuracy']*100:.1f}%, FPs = {b['total_false_positives']}")
    print(f"  Held-out  (15): Overall = {h['exact_match_accuracy']*100:.1f}%, Single-Tool = {h['single_tool_accuracy']*100:.1f}%, Multi-Tool = {h['multi_tool_exact_match_accuracy']*100:.1f}%, FPs = {h['total_false_positives']}")
    print(f"  Combined  (50): Overall = {c['exact_match_accuracy']*100:.1f}%, Single-Tool = {c['single_tool_accuracy']*100:.1f}%, Multi-Tool = {c['multi_tool_exact_match_accuracy']*100:.1f}%, Macro F1 = {c['macro_f1']:.4f}")

