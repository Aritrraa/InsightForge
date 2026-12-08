"""
Phase 7.1 — Hard Held-Out Anomaly Detection Evaluation
Tests IsolationForest on a complex dataset with gradual drift, heavy-tailed volatility, and subtle anomalies.
"""
import os
import sys
import json
import numpy as np
import pandas as pd
from typing import Dict, Any
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.anomaly_tool import _run_iso_sync


def generate_and_evaluate_heldout_anomaly() -> Dict[str, Any]:
    np.random.seed(999) # Distinct seed
    n_samples = 200
    dates = pd.date_range("2024-01-01", periods=n_samples, freq="D")
    
    # Gradual drift + normal volatility
    time_trend = np.linspace(0, 25, n_samples)
    cpu_percent = 35 + time_trend + np.random.normal(0, 6, n_samples)
    error_rate = 0.015 + np.random.exponential(0.005, n_samples)
    latency_ms = 110 + np.random.lognormal(2.5, 0.4, n_samples)
    
    # 10 Ground-truth subtle and distinct anomalies
    ground_truth_indices = [18, 42, 77, 95, 114, 138, 155, 172, 189, 196]
    
    # Inject subtle & challenging anomalies:
    latency_ms[18] = 450.0 # moderate spike
    error_rate[42] = 0.095 # subtle error rate surge
    cpu_percent[77] = 92.0 # high CPU spike
    latency_ms[95] = 8.0   # near-zero abnormal latency drop
    cpu_percent[114] = 12.0 # abnormal CPU plunge
    error_rate[138] = 0.12 # moderate error elevation
    latency_ms[155] = 380.0 # subtle spike
    cpu_percent[172] = 96.0 # spike against elevated baseline
    error_rate[189] = 0.14 # error spike
    latency_ms[196] = 520.0 # late latency spike
    
    records = []
    for i in range(n_samples):
        records.append({
            "date": str(dates[i].date()),
            "latency_ms": round(float(latency_ms[i]), 2),
            "error_rate": round(float(error_rate[i]), 4),
            "cpu_percent": round(float(cpu_percent[i]), 2),
            "is_anomaly_ground_truth": 1 if i in ground_truth_indices else 0
        })
        
    df = pd.DataFrame(records)
    fixtures_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "fixtures")
    csv_path = os.path.join(fixtures_dir, "server_metrics_hard.csv")
    df.to_csv(csv_path, index=False)
    
    # Run IsolationForest with UNTUNED production default contamination (0.05)
    feature_cols = ["latency_ms", "error_rate", "cpu_percent"]
    contamination = 0.05 # Production default, exactly 10 out of 200 points
    
    X = df[feature_cols].copy()
    X_scaled = StandardScaler().fit_transform(X)
    
    preds, scores = _run_iso_sync(X_scaled, contamination=contamination)
    predicted_anomaly_indices = set(np.where(preds == -1)[0])
    actual_anomaly_indices = set(ground_truth_indices)
    
    tp = len(actual_anomaly_indices.intersection(predicted_anomaly_indices))
    fp = len(predicted_anomaly_indices - actual_anomaly_indices)
    fn = len(actual_anomaly_indices - predicted_anomaly_indices)
    tn = n_samples - (tp + fp + fn)
    
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    
    return {
        "dataset_name": "server_metrics_hard.csv",
        "total_records": n_samples,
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
        "untuned_contamination": contamination,
        "detected_indices": sorted(list(predicted_anomaly_indices)),
        "missed_indices": sorted(list(actual_anomaly_indices - predicted_anomaly_indices))
    }


if __name__ == "__main__":
    res = generate_and_evaluate_heldout_anomaly()
    print(f"Held-Out Anomaly Results: Precision={res['precision']}, Recall={res['recall']}, F1={res['f1']}, FPR={res['false_positive_rate']}")
