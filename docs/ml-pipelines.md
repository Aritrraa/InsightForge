# ML & Statistical Pipelines

InsightForge 2.0 exposes forecasting, anomaly detection, automated descriptive analytics, and LLM-based sentiment analysis both as standalone API modules and as tools inside the LangGraph Investigation Workspace.

---

## 1. Time-Series Forecasting (`backend/services/forecast_service.py`)

Used by both `POST /api/forecast/run` and `ForecastTool` (`tool_id="forecast"`).

### Feature Engineering & Training (`xgboost_sync`)
1. Parses `date_column` with `pd.to_datetime` and `target_column` numerically, dropping invalid rows and summing by date (`groupby(date_col)`).
2. Generates calendar features: `day`, `month`, `year`, `dayofweek`, `quarter`.
3. Generates lag and rolling-mean features based on series length:
   - `>= 14` dates: `lag_1`, `lag_7`, `rolling_mean_7`
   - `>= 5` dates: `lag_1`, `rolling_mean_3`
   - `>= 2` dates: `lag_1`
   - `< 2` dates: raises `ValueError`
4. Trains `xgb.XGBRegressor(n_estimators=100, learning_rate=0.1, max_depth=5, random_state=42)` on the first 80% split and computes `MAE`, `RMSE`, and `MAPE` on the remaining 20% holdout split.
5. Forecasts `periods` future daily steps recursively (`yhat`) with 95% intervals (`yhat ± 1.96 * std`).

### Prophet Fallback (`prophet_sync`)
- If `model="prophet"` is requested without `prophet` installed (omitted in `requirements.txt` to keep container RAM under 512MB), `prophet_sync` logs the fallback and delegates seamlessly to `xgboost_sync`.

---

## 2. Anomaly Detection (`backend/tools/anomaly_tool.py`, `backend/anomaly/anomaly_router.py`)

Used by `POST /api/anomaly/run` and `AnomalyTool` (`tool_id="anomaly_detection"`).

1. Loads the uploaded CSV/Excel DataFrame via `utils/dataframe_loader.py`.
2. Caps input size to 5,000 sampled rows (`random_state=42`) to bound CPU/memory consumption.
3. Selects requested `feature_columns` (or all numeric columns by default) and imputes missing values with column medians.
4. Standardizes features via `sklearn.preprocessing.StandardScaler`.
5. Executes `IsolationForest(contamination=contamination, n_estimators=100, random_state=42, n_jobs=-1)` inside `asyncio.to_thread`.
6. Sorts flagged outliers (`pred == -1`) by lowest anomaly score and returns up to 50 outlier records alongside percentage and summary metrics.

---

## 3. Automated Analytics Dashboard (`backend/analytics/analytics_router.py`)

Powering `/api/analytics/dashboard/{file_id}`:
- Profiles numeric, categorical, and datetime columns.
- Computes KPI cards (sum and mean for up to 4 numeric columns).
- Builds a time-series trend line (if datetime + numeric columns exist), histograms (`np.histogram`, 10 bins for up to 3 numeric columns), and top-10 categorical value-count distributions (up to 3 categorical columns).

---

## 4. Sentiment Analysis (`backend/tools/sentiment_tool.py`, `backend/sentiment/sentiment_router.py`)

To stay within free-tier memory budgets without loading local PyTorch/HuggingFace weights, sentiment classification uses batched async calls to Groq:
- Splits text rows into batches of 50 (truncating each review to 200 characters) and sends concurrent requests in groups of 5 with JSON response formatting (`{"results": [{"label": ..., "score": ...}]}`).
- Aggregates positive, neutral, and negative counts/percentages and returns evidence candidates (`evidence_type="sentiment_result"`).
