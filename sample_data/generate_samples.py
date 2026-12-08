"""
Generate sample data files for testing InsightForge AI.
Run: python generate_samples.py
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

os.makedirs("sample_data", exist_ok=True)

np.random.seed(42)

# ─── 1. Sales Revenue Dataset ─────────────────────────────────────────────────
dates = pd.date_range("2022-01-01", "2024-06-30", freq="D")
n = len(dates)

trend = np.linspace(10000, 18000, n)
seasonality = 3000 * np.sin(2 * np.pi * np.arange(n) / 365)
noise = np.random.normal(0, 800, n)
revenue = np.maximum(trend + seasonality + noise, 0)

sales_df = pd.DataFrame({
    "date": dates,
    "revenue": revenue.round(2),
    "orders": np.random.poisson(50, n) + (trend / 200).astype(int),
    "avg_order_value": (revenue / (np.random.poisson(50, n) + 1)).round(2),
    "region": np.random.choice(["North", "South", "East", "West"], n),
    "product_category": np.random.choice(["Electronics", "Clothing", "Food", "Books", "Sports"], n),
    "customer_segment": np.random.choice(["B2B", "B2C", "Enterprise"], n, p=[0.3, 0.5, 0.2]),
    "discount_pct": np.random.uniform(0, 30, n).round(1),
    "returns": np.random.poisson(3, n),
})
# Add some nulls for realism
sales_df.loc[np.random.choice(n, 15, replace=False), "avg_order_value"] = np.nan
sales_df.to_csv("sample_data/sales.csv", index=False)
print(f"SUCCESS: sales.csv: {len(sales_df)} rows")

# ─── 2. Customer Reviews Dataset ──────────────────────────────────────────────
positive_reviews = [
    "Excellent product! Exceeded my expectations completely.",
    "Great quality, fast delivery. Will buy again!",
    "Amazing customer service and product quality.",
    "Highly recommend this to everyone. Outstanding value.",
    "Perfect purchase. Very happy with this product.",
    "Works exactly as described. Very satisfied.",
    "Best purchase I've made this year. Absolutely love it.",
    "Top notch quality. Arrived quickly and well packaged.",
]
negative_reviews = [
    "Very disappointed. Product broke after just one week.",
    "Terrible quality. Completely waste of money.",
    "Poor customer service. They ignored my complaint.",
    "Arrived damaged and the return process was a nightmare.",
    "Not as described. Very misleading product listing.",
    "Worst purchase ever. Do not recommend at all.",
]
neutral_reviews = [
    "Product is okay, does what it's supposed to do.",
    "Average quality for the price. Nothing special.",
    "Delivery was late but product works fine.",
    "Not bad, but not great either. Could be improved.",
]

n_reviews = 1000
sentiments = np.random.choice(["positive", "neutral", "negative"], n_reviews, p=[0.65, 0.20, 0.15])
reviews = []
for s in sentiments:
    if s == "positive": reviews.append(np.random.choice(positive_reviews))
    elif s == "negative": reviews.append(np.random.choice(negative_reviews))
    else: reviews.append(np.random.choice(neutral_reviews))

reviews_df = pd.DataFrame({
    "review_id": range(1, n_reviews + 1),
    "review_text": reviews,
    "rating": [5 if s == "positive" else 2 if s == "negative" else 3 for s in sentiments],
    "product": np.random.choice(["Laptop", "Phone", "Headphones", "Watch", "Tablet"], n_reviews),
    "verified_purchase": np.random.choice([True, False], n_reviews, p=[0.8, 0.2]),
    "date": pd.date_range("2023-01-01", periods=n_reviews, freq="H").date,
    "helpful_votes": np.random.poisson(5, n_reviews),
})
reviews_df.to_csv("sample_data/customer_reviews.csv", index=False)
print(f"SUCCESS: customer_reviews.csv: {len(reviews_df)} rows")

# ─── 3. Transactions Dataset (for anomaly detection) ──────────────────────────
n_txn = 2000
normal_amounts = np.random.lognormal(4, 1.2, int(n_txn * 0.97))
anomaly_amounts = np.random.uniform(10000, 50000, int(n_txn * 0.03))
amounts = np.concatenate([normal_amounts, anomaly_amounts])
np.random.shuffle(amounts)

transactions_df = pd.DataFrame({
    "transaction_id": [f"TXN{i:05d}" for i in range(1, n_txn + 1)],
    "amount": amounts.round(2),
    "merchant": np.random.choice(["Amazon", "Walmart", "Target", "BestBuy", "Unknown_Vendor"], n_txn, p=[0.3, 0.25, 0.2, 0.15, 0.1]),
    "category": np.random.choice(["Retail", "Food", "Travel", "Electronics", "Other"], n_txn),
    "hour_of_day": np.random.randint(0, 24, n_txn),
    "day_of_week": np.random.randint(0, 7, n_txn),
    "customer_age": np.random.randint(18, 75, n_txn),
    "is_online": np.random.choice([True, False], n_txn, p=[0.6, 0.4]),
    "date": pd.date_range("2024-01-01", periods=n_txn, freq="H").strftime("%Y-%m-%d"),
})
transactions_df.to_csv("sample_data/transactions.csv", index=False)
print(f"SUCCESS: transactions.csv: {len(transactions_df)} rows")

# ─── 4. Store Sales (for forecasting, Kaggle-like) ────────────────────────────
stores = range(1, 6)
dates_store = pd.date_range("2021-01-01", "2024-06-30", freq="W")
store_records = []
for store in stores:
    base = np.random.uniform(5000, 20000)
    trend_factor = np.linspace(1, 1.3, len(dates_store))
    for i, d in enumerate(dates_store):
        seasonal = 1 + 0.2 * np.sin(2 * np.pi * i / 52)
        store_records.append({
            "date": d.date(),
            "store_id": store,
            "sales": round(base * trend_factor[i] * seasonal * np.random.uniform(0.85, 1.15), 2),
            "customers": int(base / 100 * np.random.uniform(0.8, 1.2)),
            "temperature": round(np.random.uniform(5, 40), 1),
            "is_holiday": np.random.choice([0, 1], p=[0.95, 0.05]),
            "promo": np.random.choice([0, 1], p=[0.75, 0.25]),
        })

store_df = pd.DataFrame(store_records)
store_df.to_csv("sample_data/store_sales.csv", index=False)
print(f"SUCCESS: store_sales.csv: {len(store_df)} rows")

print("\nSUCCESS: All sample data files created in ./sample_data/")
print("Upload these to InsightForge AI to test all modules!")
