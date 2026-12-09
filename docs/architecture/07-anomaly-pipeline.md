# Anomaly Detection Pipeline

Multivariate outlier scoring pipeline implemented in `backend/anomaly/anomaly_router.py` and `backend/tools/anomaly_tool.py` using scikit-learn `IsolationForest`.

```mermaid
flowchart TD
    REQ["Anomaly Scan Request (file_id, feature_columns, contamination)"] --> LOAD["Load Tabular Dataset via load_df()"]
    LOAD --> SAMPLE{"Rows > 5,000?"}
    SAMPLE -- "Yes" --> DOWN["Deterministic Sample 5,000 Rows (random_state=42)"]
    SAMPLE -- "No" --> FULL["Use Full DataFrame"]

    DOWN --> PREP["Select Numeric Features & Median Impute Missing Values"]
    FULL --> PREP
    PREP --> SCALE["Standardize Features via StandardScaler"]
    SCALE --> IF["Run IsolationForest (n_estimators=100, random_state=42) in Thread Pool"]
    IF --> RANK["Filter Outliers (pred == -1) & Sort by Lowest Anomaly Score"]
    RANK --> OUT["Persist AnomalyResult / Emit Evidence (Top 50 Outliers + Percentage)"]
```
