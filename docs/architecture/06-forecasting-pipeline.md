# Time-Series Forecasting Pipeline

Time-series training, holdout evaluation, and recursive multi-step forecasting implemented in `backend/services/forecast_service.py` for both `/api/forecast/run` and `ForecastTool`.

```mermaid
flowchart TD
    REQ["Forecast Request (file_id, date_column, target_column, periods, model)"] --> LOAD["Load Tabular Dataset via load_df()"]
    LOAD --> AGG["Parse Datetime & Numeric Target -> Sum by Date"]
    AGG --> FEAT["Engineer Calendar Features (day, month, year, dayofweek, quarter)"]
    FEAT --> LAGS["Build Dynamic Lags & Rolling Means (lag_1, lag_7, rolling_mean_3/7)"]

    LAGS --> SPLIT["Chronological 80% Train / 20% Holdout Split"]
    SPLIT --> MODEL["Fit xgb.XGBRegressor (n_estimators=100, lr=0.1, max_depth=5)"]
    MODEL --> EVAL["Compute Holdout Metrics (MAE, RMSE, MAPE)"]
    EVAL --> REC["Recursive Horizon Loop for N Future Periods"]
    REC --> CI["Compute 95% Confidence Bounds (yhat +/- 1.96 * std)"]
    CI --> OUT["Persist ForecastResult & Return Forecast Series + Chart Bounds"]
```
