"""
Phase 7 — Anomaly Detection Benchmark Module
Evaluates IsolationForest on ground-truth labeled anomaly scenarios.
"""
import os
import json
import pandas as pd
import numpy as np
from typing import Dict, Any
from sklearn.preprocessing import StandardScaler
from tools.anomaly_tool import _run_iso_sync


def evaluate_anomaly() -> Dict[str, Any]:
    fixtures_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "fixtures")
    expected_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "expected")
    
    csv_path = os.path.join(fixtures_dir, "server_metrics.csv")
    df = pd.read_csv(csv_path)
    
    gt_path = os.path.join(expected_dir, "anomaly_ground_truth.json")
    with open(gt_path, "r", encoding="utf-8") as f:
        ground_truth = json.load(f)
        
    actual_anomaly_indices = set(ground_truth["anomaly_indices"])
    total_records = len(df)
    
    # Run the exact anomaly detection logic used in AnomalyTool
    feature_cols = ["latency_ms", "error_rate", "cpu_percent"]
    contamination = 0.05
    
    X = df[feature_cols].copy()
    X_scaled = StandardScaler().fit_transform(X)
    
    preds, scores = _run_iso_sync(X_scaled, contamination=contamination)
    predicted_anomaly_indices = set(np.where(preds == -1)[0])
    
    # Compute confusion matrix metrics
    tp = len(actual_anomaly_indices.intersection(predicted_anomaly_indices))
    fp = len(predicted_anomaly_indices - actual_anomaly_indices)
    fn = len(actual_anomaly_indices - predicted_anomaly_indices)
    tn = total_records - (tp + fp + fn)
    
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    
    # Categorize detected anomalies
    detected_details = []
    for idx in sorted(predicted_anomaly_indices):
        is_tp = idx in actual_anomaly_indices
        row = df.iloc[idx]
        detected_details.append({
            "index": int(idx),
            "date": str(row["date"]),
            "latency_ms": float(row["latency_ms"]),
            "error_rate": float(row["error_rate"]),
            "cpu_percent": float(row["cpu_percent"]),
            "anomaly_score": round(float(scores[idx]), 4),
            "status": "TRUE_POSITIVE" if is_tp else "FALSE_POSITIVE"
        })
        
    missed_details = []
    for idx in sorted(actual_anomaly_indices - predicted_anomaly_indices):
        row = df.iloc[idx]
        missed_details.append({
            "index": int(idx),
            "date": str(row["date"]),
            "anomaly_score": round(float(scores[idx]), 4),
            "status": "FALSE_NEGATIVE"
        })
        
    return {
        "total_records": total_records,
        "ground_truth_anomaly_count": len(actual_anomaly_indices),
        "predicted_anomaly_count": len(predicted_anomaly_indices),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
        "detected_anomalies": detected_details,
        "missed_anomalies": missed_details
    }


if __name__ == "__main__":
    res = evaluate_anomaly()
    print(f"Anomaly Detection Complete: Precision = {res['precision']:.4f}, Recall = {res['recall']:.4f}, F1 = {res['f1']:.4f}, FPR = {res['false_positive_rate']:.4f}")
