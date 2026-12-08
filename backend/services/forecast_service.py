import pandas as pd
import numpy as np
import asyncio
from typing import Tuple, Dict

def xgboost_sync(df: pd.DataFrame, date_col: str, target_col: str, periods: int) -> Tuple[Dict, Dict]:
    import xgboost as xgb
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    
    df = df[[date_col, target_col]].copy()
    df[date_col] = pd.to_datetime(df[date_col])
    df[target_col] = pd.to_numeric(df[target_col], errors="coerce")
    df = df.dropna()
    df = df.groupby(date_col)[target_col].sum().reset_index()
    df = df.sort_values(date_col)
    
    df["day"] = df[date_col].dt.day
    df["month"] = df[date_col].dt.month
    df["year"] = df[date_col].dt.year
    df["dayofweek"] = df[date_col].dt.dayofweek
    df["quarter"] = df[date_col].dt.quarter
    if len(df) >= 14:
        df["lag_1"] = df[target_col].shift(1)
        df["lag_7"] = df[target_col].shift(7)
        df["rolling_mean_7"] = df[target_col].rolling(7).mean()
        df = df.dropna()
        features = ["day", "month", "year", "dayofweek", "quarter", "lag_1", "lag_7", "rolling_mean_7"]
    elif len(df) >= 5:
        df["lag_1"] = df[target_col].shift(1)
        df["rolling_mean_3"] = df[target_col].rolling(3).mean()
        df = df.dropna()
        features = ["day", "month", "year", "dayofweek", "quarter", "lag_1", "rolling_mean_3"]
    elif len(df) >= 2:
        df["lag_1"] = df[target_col].shift(1)
        df = df.dropna()
        features = ["day", "month", "year", "dayofweek", "quarter", "lag_1"]
    else:
        raise ValueError("Dataset must contain at least 2 unique dates to generate a forecast.")
    X, y = df[features], df[target_col]
    split = int(len(df) * 0.8)
    
    model = xgb.XGBRegressor(n_estimators=100, learning_rate=0.1, max_depth=5, random_state=42)
    model.fit(X.iloc[:split], y.iloc[:split])
    y_pred = model.predict(X.iloc[split:])
    y_true = y.iloc[split:].values
    
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mape = float(np.mean(np.abs((y_true - y_pred) / np.maximum(np.abs(y_true), 1e-8))) * 100)
    
    last_vals = df[target_col].values[-max(7, periods):]
    future_dates = pd.date_range(df[date_col].max() + pd.Timedelta(days=1), periods=periods)
    predictions, std = [], float(df[target_col].std())
    
    for fd in future_dates:
        feat_dict = {"day": fd.day, "month": fd.month, "year": fd.year, "dayofweek": fd.dayofweek, "quarter": fd.quarter}
        
        if "lag_1" in features:
            feat_dict["lag_1"] = last_vals[-1]
        if "lag_7" in features:
            feat_dict["lag_7"] = last_vals[-7] if len(last_vals) >= 7 else last_vals[-1]
        if "rolling_mean_7" in features:
            feat_dict["rolling_mean_7"] = float(np.mean(last_vals[-7:])) if len(last_vals) >= 7 else last_vals[-1]
        if "rolling_mean_3" in features:
            feat_dict["rolling_mean_3"] = float(np.mean(last_vals[-3:])) if len(last_vals) >= 3 else last_vals[-1]
            
        feat = pd.DataFrame([feat_dict], columns=features)
        pred = float(model.predict(feat)[0])
        last_vals = np.append(last_vals, pred)
        predictions.append({
            "ds": str(fd.date()), 
            "yhat": round(pred, 2),
            "yhat_lower": round(pred - 1.96 * std, 2), 
            "yhat_upper": round(pred + 1.96 * std, 2)
        })
        
    historical = [{"ds": str(row[date_col].date()), "y": round(float(row[target_col]), 2)} for _, row in df.iterrows()]
    return {"historical": historical, "forecast": predictions}, {"MAE": round(mae, 2), "RMSE": round(rmse, 2), "MAPE": round(mape, 2)}

def prophet_sync(df: pd.DataFrame, date_col: str, target_col: str, periods: int) -> Tuple[Dict, Dict]:
    try:
        from prophet import Prophet
        from sklearn.metrics import mean_absolute_error, mean_squared_error
    except ImportError:
        logger.info("Prophet library not installed; falling back to XGBoost.")
        return xgboost_sync(df, date_col, target_col, periods)
    
    prophet_df = df[[date_col, target_col]].copy()
    prophet_df[date_col] = pd.to_datetime(prophet_df[date_col])
    prophet_df[target_col] = pd.to_numeric(prophet_df[target_col], errors="coerce")
    prophet_df = prophet_df.dropna()
    prophet_df = prophet_df.groupby(date_col)[target_col].sum().reset_index()
    prophet_df = prophet_df.rename(columns={date_col: "ds", target_col: "y"}).sort_values("ds")
    
    split = int(len(prophet_df) * 0.8)
    train_df = prophet_df.iloc[:split]
    test_df = prophet_df.iloc[split:]
    
    model = Prophet(yearly_seasonality=True, weekly_seasonality=True, daily_seasonality=False)
    model.fit(train_df)
    
    if len(test_df) > 0:
        test_forecast = model.predict(test_df[["ds"]])
        y_true = test_df["y"].values
        y_pred = test_forecast["yhat"].values
        mae = float(mean_absolute_error(y_true, y_pred))
        rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
        mape = float(np.mean(np.abs((y_true - y_pred) / np.maximum(np.abs(y_true), 1e-8))) * 100)
    else:
        mae, rmse, mape = 0.0, 0.0, 0.0
        
    future = model.make_future_dataframe(periods=periods)
    forecast = model.predict(future)
    
    historical = [{"ds": str(r["ds"].date()), "y": round(float(r["y"]), 2)} for _, r in prophet_df.iterrows()]
    predictions = [{
        "ds": str(r["ds"].date()), 
        "yhat": round(float(r["yhat"]), 2),
        "yhat_lower": round(float(r["yhat_lower"]), 2), 
        "yhat_upper": round(float(r["yhat_upper"]), 2)
    } for _, r in forecast.tail(periods).iterrows()]
    
    return {"historical": historical, "forecast": predictions}, {"MAE": round(mae, 2), "RMSE": round(rmse, 2), "MAPE": round(mape, 2)}

import logging
logger = logging.getLogger(__name__)

async def run_forecast_model(df: pd.DataFrame, date_col: str, target_col: str, periods: int, model: str) -> Tuple[Dict, Dict]:
    if model == "prophet":
        try:
            return await asyncio.to_thread(prophet_sync, df, date_col, target_col, periods)
        except Exception as e:
            logger.warning("Prophet execution failed, falling back to XGBoost", exc_info=True)
            return await asyncio.to_thread(xgboost_sync, df, date_col, target_col, periods)
    else:
        return await asyncio.to_thread(xgboost_sync, df, date_col, target_col, periods)
