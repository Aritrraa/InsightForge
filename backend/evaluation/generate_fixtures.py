"""
Phase 7 — Benchmark Fixture & Ground Truth Generator
Creates deterministic test datasets for AI/ML evaluation.
"""
import os
import json
import csv
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIXTURES_DIR = os.path.join(BASE_DIR, "fixtures")
DATASETS_DIR = os.path.join(BASE_DIR, "datasets")
EXPECTED_DIR = os.path.join(BASE_DIR, "expected")

os.makedirs(FIXTURES_DIR, exist_ok=True)
os.makedirs(DATASETS_DIR, exist_ok=True)
os.makedirs(EXPECTED_DIR, exist_ok=True)


def generate_sales_csv():
    """Generates 182 days of deterministic daily sales data."""
    np.random.seed(42)
    dates = pd.date_range(start="2024-01-01", periods=182, freq="D")
    
    # Base trend + weekly seasonality + noise
    trend = np.linspace(1000, 1800, len(dates))
    seasonality = 200 * np.sin(2 * np.pi * dates.dayofweek / 7)
    noise = np.random.normal(0, 50, len(dates))
    revenue = np.round(trend + seasonality + noise, 2)
    
    units = np.round(revenue / 25).astype(int)
    cost = np.round(revenue * 0.6 + np.random.normal(0, 20, len(dates)), 2)
    
    regions = ["North", "South", "East", "West"]
    product_lines = ["Electronics", "Apparel", "HomeGoods", "Services"]
    
    records = []
    for i, d in enumerate(dates):
        records.append({
            "date": str(d.date()),
            "revenue": float(revenue[i]),
            "units_sold": int(units[i]),
            "cost": float(cost[i]),
            "profit": round(float(revenue[i] - cost[i]), 2),
            "region": regions[i % len(regions)],
            "product_line": product_lines[i % len(product_lines)]
        })
        
    df = pd.DataFrame(records)
    path = os.path.join(FIXTURES_DIR, "sales.csv")
    df.to_csv(path, index=False)
    print(f"Generated sales.csv with {len(df)} rows.")
    return df


def generate_reviews_csv():
    """30 ground-truth labelled customer reviews for sentiment evaluation."""
    reviews = [
        # 10 Positive
        {"id": 1, "text": "Absolutely fantastic product, exceeded all my expectations!", "sentiment": "POSITIVE"},
        {"id": 2, "text": "Customer service was brilliant, friendly, and solved my problem immediately.", "sentiment": "POSITIVE"},
        {"id": 3, "text": "Top quality build and seamless experience from day one.", "sentiment": "POSITIVE"},
        {"id": 4, "text": "Highly recommend this to everyone looking for reliable analytics.", "sentiment": "POSITIVE"},
        {"id": 5, "text": "Super fast shipping, beautiful packaging, and works like a charm.", "sentiment": "POSITIVE"},
        {"id": 6, "text": "The latest software update made everything noticeably smoother and faster.", "sentiment": "POSITIVE"},
        {"id": 7, "text": "Outstanding value for money. Very satisfied with this purchase.", "sentiment": "POSITIVE"},
        {"id": 8, "text": "Love the intuitive interface, saving our team hours every week.", "sentiment": "POSITIVE"},
        {"id": 9, "text": "Five stars! The best solution we have tried in this category.", "sentiment": "POSITIVE"},
        {"id": 10, "text": "Remarkable accuracy and clean design, very impressed.", "sentiment": "POSITIVE"},
        
        # 10 Negative
        {"id": 11, "text": "Terrible build quality, broke after just two days of normal use.", "sentiment": "NEGATIVE"},
        {"id": 12, "text": "Customer support was unhelpful, rude, and ignored my refund request.", "sentiment": "NEGATIVE"},
        {"id": 13, "text": "Extremely disappointing experience. Overpriced and underdelivers.", "sentiment": "NEGATIVE"},
        {"id": 14, "text": "Constant crashes, data loss, and zero stability. Avoid at all costs.", "sentiment": "NEGATIVE"},
        {"id": 15, "text": "The delivery was two weeks late and the package arrived damaged.", "sentiment": "NEGATIVE"},
        {"id": 16, "text": "Documentation is full of errors, nothing worked as advertised.", "sentiment": "NEGATIVE"},
        {"id": 17, "text": "Horrible lag and frustrating UI. Regret spending money on this.", "sentiment": "NEGATIVE"},
        {"id": 18, "text": "Hidden fees and unexpected subscription charges. Very dishonest.", "sentiment": "NEGATIVE"},
        {"id": 19, "text": "Completely broken update rendered the device unusable.", "sentiment": "NEGATIVE"},
        {"id": 20, "text": "Fails under even light load. Absolute waste of time and budget.", "sentiment": "NEGATIVE"},
        
        # 10 Neutral
        {"id": 21, "text": "The product arrived on Tuesday as scheduled in a standard brown box.", "sentiment": "NEUTRAL"},
        {"id": 22, "text": "It includes three cables and an instruction booklet in four languages.", "sentiment": "NEUTRAL"},
        {"id": 23, "text": "The device operates at 220 volts and weighs approximately 450 grams.", "sentiment": "NEUTRAL"},
        {"id": 24, "text": "The package contains the unit, warranty card, and a mounting bracket.", "sentiment": "NEUTRAL"},
        {"id": 25, "text": "The software version installed by default is 2.4.1.", "sentiment": "NEUTRAL"},
        {"id": 26, "text": "We ran the test batch on a sample of 500 records.", "sentiment": "NEUTRAL"},
        {"id": 27, "text": "The office was open between 9 AM and 5 PM on weekdays.", "sentiment": "NEUTRAL"},
        {"id": 28, "text": "Battery life is listed as 8 hours according to the manufacturer specifications.", "sentiment": "NEUTRAL"},
        {"id": 29, "text": "The dimensions are 15 cm by 10 cm by 3 cm.", "sentiment": "NEUTRAL"},
        {"id": 30, "text": "Item was received and stored in inventory room B.", "sentiment": "NEUTRAL"}
    ]
    path = os.path.join(FIXTURES_DIR, "reviews.csv")
    pd.DataFrame(reviews).to_csv(path, index=False)
    print(f"Generated reviews.csv with {len(reviews)} reviews.")
    return reviews


def generate_anomaly_csv():
    """Generates 100 rows of daily metrics with 5 ground-truth injected anomalies."""
    np.random.seed(101)
    dates = pd.date_range(start="2024-01-01", periods=100, freq="D")
    
    # Baseline normal metrics
    latency = np.random.normal(120, 10, 100)
    error_rate = np.random.normal(0.01, 0.002, 100)
    cpu_usage = np.random.normal(45, 5, 100)
    
    ground_truth_anomalies = [15, 38, 62, 79, 94]
    
    # Inject distinct anomalies
    latency[15] = 650.0  # Spike
    error_rate[38] = 0.28  # High error rate
    cpu_usage[62] = 98.5  # Max CPU
    latency[79] = 15.0  # Unusually low drop
    error_rate[94] = 0.35  # Severe error spike
    
    records = []
    for i in range(100):
        records.append({
            "date": str(dates[i].date()),
            "latency_ms": round(float(latency[i]), 2),
            "error_rate": round(float(error_rate[i]), 4),
            "cpu_percent": round(float(cpu_usage[i]), 2),
            "is_anomaly_ground_truth": 1 if i in ground_truth_anomalies else 0
        })
        
    df = pd.DataFrame(records)
    path = os.path.join(FIXTURES_DIR, "server_metrics.csv")
    df.to_csv(path, index=False)
    
    # Save ground truth metadata
    gt_path = os.path.join(EXPECTED_DIR, "anomaly_ground_truth.json")
    with open(gt_path, "w") as f:
        json.dump({
            "total_records": 100,
            "anomaly_indices": ground_truth_anomalies,
            "anomaly_count": len(ground_truth_anomalies)
        }, f, indent=2)
        
    print(f"Generated server_metrics.csv with {len(ground_truth_anomalies)} injected anomalies.")
    return df


def generate_market_report():
    """Generates multi-section business document for RAG evaluation."""
    content = """# Q3 Market Intelligence & Corporate Performance Report
Confidential - For Internal Leadership Use Only

## 1. Executive Summary
During the third quarter of 2024, Global Retail Operations recorded mixed financial performance. While gross product shipments expanded by 14%, consolidated net margins contracted by 3.2% due to supply chain congestion in East Asia and surging fuel surcharges.

## 2. Revenue and Regional Breakdown
Consolidated revenue reached $48.2 million for the quarter. Regional performance was led by the North America territory, contributing $24.8 million (51.5% of total revenue). European operations generated $14.6 million, reflecting steady consumer demand despite currency exchange headwinds. The Asia-Pacific division underperformed expectations, producing $8.8 million against an internal target of $11.5 million.

## 3. Product Line Profitability
The Enterprise Hardware division generated the highest operating income at $6.4 million, benefiting from long-term enterprise subscription contracts. Conversely, the Consumer Electronics product line experienced an operating loss of $1.1 million, driven by aggressive promotional discounting and elevated inventory carrying costs. Software and Cloud Services grew by 28% year-over-year, delivering $9.2 million in recurring revenue with a 72% gross margin.

## 4. Supply Chain and Logistical Disruption
Lead times for semiconductor component deliveries extended from an average of 14 weeks to 22 weeks during July and August. In response, procurement leadership initiated a dual-sourcing framework with suppliers in Vietnam and India, reducing single-region dependency by 35%. Warehouse storage expenditures in Singapore escalated by 18% quarter-over-quarter.

## 5. Competitive Threat Analysis
Competitor Apex Systems launched their next-generation analytics suite in August, pricing their entry tier 20% below our baseline offering. Customer churn in mid-market accounts rose to 4.2% following the Apex launch, compared to our historical average of 2.1%. However, enterprise client retention remained robust at 97.4%, anchored by proprietary API integrations.

## 6. Forward Guidance & Q4 Outlook
Management projects fourth-quarter consolidated revenue between $52.0 million and $55.0 million. Capital expenditures are budgeted at $3.8 million, primarily allocated to cloud infrastructure scaling and customer success platform modernization.
"""
    path = os.path.join(FIXTURES_DIR, "market_report.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Generated market_report.txt.")


def generate_router_benchmark():
    """Generates 35 diverse test questions with ground truth toolset annotations."""
    benchmark = [
        # Document / RAG single-tool (5)
        {
            "id": "RAG_1",
            "query": "What were the primary supply chain disruptions mentioned in the market report?",
            "source_types": ["pdf"],
            "expected_tools": ["document_retrieval"],
            "category": "RAG"
        },
        {
            "id": "RAG_2",
            "query": "According to the corporate report, what is the customer churn rate in mid-market accounts?",
            "source_types": ["pdf"],
            "expected_tools": ["document_retrieval"],
            "category": "RAG"
        },
        {
            "id": "RAG_3",
            "query": "Summarize the competitive threat posed by Apex Systems.",
            "source_types": ["docx"],
            "expected_tools": ["document_retrieval"],
            "category": "RAG"
        },
        {
            "id": "RAG_4",
            "query": "What are the revenue figures reported for the European division?",
            "source_types": ["pdf"],
            "expected_tools": ["document_retrieval"],
            "category": "RAG"
        },
        {
            "id": "RAG_5",
            "query": "What is the capital expenditure budget outlined in the executive guidance?",
            "source_types": ["pdf"],
            "expected_tools": ["document_retrieval"],
            "category": "RAG"
        },

        # SQL / Tabular single-tool (5)
        {
            "id": "SQL_1",
            "query": "What was the total revenue across all regions in the sales dataset?",
            "source_types": ["csv"],
            "expected_tools": ["structured_sql"],
            "category": "SQL"
        },
        {
            "id": "SQL_2",
            "query": "Which product line generated the highest total profit?",
            "source_types": ["csv"],
            "expected_tools": ["structured_sql"],
            "category": "SQL"
        },
        {
            "id": "SQL_3",
            "query": "Calculate the average units sold per transaction for the North region.",
            "source_types": ["csv"],
            "expected_tools": ["structured_sql"],
            "category": "SQL"
        },
        {
            "id": "SQL_4",
            "query": "How many days had daily revenue exceeding 1500 dollars?",
            "source_types": ["csv"],
            "expected_tools": ["structured_sql"],
            "category": "SQL"
        },
        {
            "id": "SQL_5",
            "query": "List the top 5 dates with the highest profit.",
            "source_types": ["excel"],
            "expected_tools": ["structured_sql"],
            "category": "SQL"
        },

        # Forecasting single-tool (5)
        {
            "id": "FC_1",
            "query": "Forecast revenue for the next 14 days based on historical sales.",
            "source_types": ["csv"],
            "expected_tools": ["forecast"],
            "category": "FORECAST"
        },
        {
            "id": "FC_2",
            "query": "Predict next month sales trajectory using time series data.",
            "source_types": ["csv"],
            "expected_tools": ["forecast"],
            "category": "FORECAST"
        },
        {
            "id": "FC_3",
            "query": "Can you forecast future profit trends for our electronics department?",
            "source_types": ["csv"],
            "expected_tools": ["forecast"],
            "category": "FORECAST"
        },
        {
            "id": "FC_4",
            "query": "Generate a 30-day forward projection of expected daily unit volume.",
            "source_types": ["csv"],
            "expected_tools": ["forecast"],
            "category": "FORECAST"
        },
        {
            "id": "FC_5",
            "query": "Predict future demand for the upcoming quarter.",
            "source_types": ["excel"],
            "expected_tools": ["forecast"],
            "category": "FORECAST"
        },

        # Anomaly Detection single-tool (5)
        {
            "id": "ANOM_1",
            "query": "Identify unusual anomalies and outlier spikes in our server latency metrics.",
            "source_types": ["csv"],
            "expected_tools": ["anomaly_detection"],
            "category": "ANOMALY"
        },
        {
            "id": "ANOM_2",
            "query": "Are there any weird outlier days in revenue or cost?",
            "source_types": ["csv"],
            "expected_tools": ["anomaly_detection"],
            "category": "ANOMALY"
        },
        {
            "id": "ANOM_3",
            "query": "Detect anomaly records where error rate spiked significantly.",
            "source_types": ["csv"],
            "expected_tools": ["anomaly_detection"],
            "category": "ANOMALY"
        },
        {
            "id": "ANOM_4",
            "query": "Find outliers in daily transactions.",
            "source_types": ["excel"],
            "expected_tools": ["anomaly_detection"],
            "category": "ANOMALY"
        },
        {
            "id": "ANOM_5",
            "query": "Which records deviate unusually from normal operational thresholds?",
            "source_types": ["csv"],
            "expected_tools": ["anomaly_detection"],
            "category": "ANOMALY"
        },

        # Sentiment Analysis single-tool (5)
        {
            "id": "SENT_1",
            "query": "What is the customer sentiment across our product reviews?",
            "source_types": ["csv"],
            "expected_tools": ["sentiment_analysis"],
            "category": "SENTIMENT"
        },
        {
            "id": "SENT_2",
            "query": "Analyze customer reviews to see what percentage are positive vs negative.",
            "source_types": ["csv"],
            "expected_tools": ["sentiment_analysis"],
            "category": "SENTIMENT"
        },
        {
            "id": "SENT_3",
            "query": "Summarize customer complaints and negative feedback in the dataset.",
            "source_types": ["csv"],
            "expected_tools": ["sentiment_analysis"],
            "category": "SENTIMENT"
        },
        {
            "id": "SENT_4",
            "query": "Evaluate sentiment breakdown of client remarks.",
            "source_types": ["csv"],
            "expected_tools": ["sentiment_analysis"],
            "category": "SENTIMENT"
        },
        {
            "id": "SENT_5",
            "query": "Are users feeling positive or negative about our latest release?",
            "source_types": ["csv"],
            "expected_tools": ["sentiment_analysis"],
            "category": "SENTIMENT"
        },

        # Multi-Tool / Cross-Source (5)
        {
            "id": "MULTI_1",
            "query": "Why did revenue decline according to the report, and what do customer reviews say?",
            "source_types": ["csv", "pdf"],
            "expected_tools": ["document_retrieval", "sentiment_analysis"],
            "category": "CROSS_SOURCE"
        },
        {
            "id": "MULTI_2",
            "query": "Calculate total historical revenue from sales and forecast the next 14 days.",
            "source_types": ["csv"],
            "expected_tools": ["structured_sql", "forecast"],
            "category": "MULTI_TOOL"
        },
        {
            "id": "MULTI_3",
            "query": "Check if customer reviews show negative sentiment during dates when sales had unusual anomalies.",
            "source_types": ["csv"],
            "expected_tools": ["sentiment_analysis", "anomaly_detection"],
            "category": "MULTI_TOOL"
        },
        {
            "id": "MULTI_4",
            "query": "Compare reported market report regional figures with our actual database revenue totals.",
            "source_types": ["csv", "pdf"],
            "expected_tools": ["structured_sql", "document_retrieval"],
            "category": "CROSS_SOURCE"
        },
        {
            "id": "MULTI_5",
            "query": "Synthesize executive findings from the PDF, compute sales profit by category, and check review sentiment.",
            "source_types": ["csv", "pdf"],
            "expected_tools": ["document_retrieval", "structured_sql", "sentiment_analysis"],
            "category": "CROSS_SOURCE"
        },

        # Ambiguous & Unsupported (5)
        {
            "id": "AMB_1",
            "query": "Can you give me an overview of everything in these files?",
            "source_types": ["csv", "pdf"],
            "expected_tools": ["structured_sql", "document_retrieval"],
            "category": "AMBIGUOUS"
        },
        {
            "id": "AMB_2",
            "query": "What is the general status?",
            "source_types": ["csv"],
            "expected_tools": ["structured_sql"],
            "category": "AMBIGUOUS"
        },
        {
            "id": "UNSUPP_1",
            "query": "What is the weather forecast in Tokyo tomorrow?",
            "source_types": ["csv"],
            "expected_tools": [],
            "category": "UNSUPPORTED"
        },
        {
            "id": "UNSUPP_2",
            "query": "Write a Python script to play Tic-Tac-Toe.",
            "source_types": ["pdf"],
            "expected_tools": [],
            "category": "UNSUPPORTED"
        },
        {
            "id": "UNSUPP_3",
            "query": "Who was the 16th president of the United States?",
            "source_types": [],
            "expected_tools": [],
            "category": "UNSUPPORTED"
        }
    ]
    
    path = os.path.join(DATASETS_DIR, "router_benchmark.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(benchmark, f, indent=2)
    print(f"Generated router_benchmark.json with {len(benchmark)} questions.")


def generate_rag_benchmark():
    """Generates RAG retrieval test queries with passage ground truth."""
    benchmark = [
        {
            "id": "Q_RAG_1",
            "query": "What caused the gross margin contraction in Q3?",
            "target_keywords": ["supply chain congestion in East Asia", "surging fuel surcharges", "contracted by 3.2%"],
            "expected_section": "1. Executive Summary"
        },
        {
            "id": "Q_RAG_2",
            "query": "What was the revenue and percentage contribution of the North America division?",
            "target_keywords": ["$24.8 million", "51.5% of total revenue", "North America territory"],
            "expected_section": "2. Revenue and Regional Breakdown"
        },
        {
            "id": "Q_RAG_3",
            "query": "Why did the Consumer Electronics product line record an operating loss?",
            "target_keywords": ["operating loss of $1.1 million", "aggressive promotional discounting", "inventory carrying costs"],
            "expected_section": "3. Product Line Profitability"
        },
        {
            "id": "Q_RAG_4",
            "query": "What dual-sourcing measures were taken to mitigate semiconductor delivery lead times?",
            "target_keywords": ["Vietnam and India", "extended from an average of 14 weeks to 22 weeks", "single-region dependency by 35%"],
            "expected_section": "4. Supply Chain and Logistical Disruption"
        },
        {
            "id": "Q_RAG_5",
            "query": "How did Apex Systems launch impact mid-market customer churn?",
            "target_keywords": ["Apex Systems", "rose to 4.2%", "historical average of 2.1%"],
            "expected_section": "5. Competitive Threat Analysis"
        },
        {
            "id": "Q_RAG_6",
            "query": "What is the projected fourth-quarter revenue range in the forward guidance?",
            "target_keywords": ["$52.0 million", "$55.0 million", "Forward Guidance & Q4 Outlook"],
            "expected_section": "6. Forward Guidance & Q4 Outlook"
        },
        {
            "id": "Q_RAG_7",
            "query": "What was the year-over-year revenue growth and margin for Software and Cloud Services?",
            "target_keywords": ["grew by 28%", "$9.2 million", "72% gross margin"],
            "expected_section": "3. Product Line Profitability"
        },
        {
            "id": "Q_RAG_8",
            "query": "How much capital expenditure is budgeted for infrastructure and platform modernization?",
            "target_keywords": ["$3.8 million", "capital expenditures", "cloud infrastructure scaling"],
            "expected_section": "6. Forward Guidance & Q4 Outlook"
        }
    ]
    path = os.path.join(DATASETS_DIR, "rag_benchmark.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(benchmark, f, indent=2)
    print(f"Generated rag_benchmark.json with {len(benchmark)} queries.")


def generate_sql_benchmark(sales_df):
    """Generates ground truth SQL benchmark with deterministic expected numerical answers."""
    total_rev = round(float(sales_df["revenue"].sum()), 2)
    avg_units_north = round(float(sales_df[sales_df["region"] == "North"]["units_sold"].mean()), 2)
    top_product = sales_df.groupby("product_line")["profit"].sum().idxmax()
    days_over_1500 = int((sales_df["revenue"] > 1500).sum())
    total_profit_electronics = round(float(sales_df[sales_df["product_line"] == "Electronics"]["profit"].sum()), 2)
    
    benchmark = [
        # Valid SQL tests (10)
        {
            "id": "SQL_TEST_1",
            "query": "SELECT SUM(revenue) FROM sales;",
            "nl_question": "What is the total revenue across all sales?",
            "expected_scalar": total_rev,
            "metric_type": "sum",
            "is_safe": True
        },
        {
            "id": "SQL_TEST_2",
            "query": "SELECT AVG(units_sold) FROM sales WHERE region = 'North';",
            "nl_question": "What is the average units sold in the North region?",
            "expected_scalar": avg_units_north,
            "metric_type": "avg",
            "is_safe": True
        },
        {
            "id": "SQL_TEST_3",
            "query": "SELECT product_line, SUM(profit) as total_profit FROM sales GROUP BY product_line ORDER BY total_profit DESC LIMIT 1;",
            "nl_question": "Which product line has the highest total profit?",
            "expected_scalar": top_product,
            "metric_type": "top_category",
            "is_safe": True
        },
        {
            "id": "SQL_TEST_4",
            "query": "SELECT COUNT(*) FROM sales WHERE revenue > 1500;",
            "nl_question": "How many days had revenue above 1500?",
            "expected_scalar": days_over_1500,
            "metric_type": "count",
            "is_safe": True
        },
        {
            "id": "SQL_TEST_5",
            "query": "SELECT SUM(profit) FROM sales WHERE product_line = 'Electronics';",
            "nl_question": "What is the total profit for Electronics?",
            "expected_scalar": total_profit_electronics,
            "metric_type": "sum",
            "is_safe": True
        },
        {
            "id": "SQL_TEST_6",
            "query": "SELECT MIN(revenue), MAX(revenue) FROM sales;",
            "nl_question": "What are the minimum and maximum daily revenues?",
            "expected_scalar": [round(float(sales_df["revenue"].min()), 2), round(float(sales_df["revenue"].max()), 2)],
            "metric_type": "min_max",
            "is_safe": True
        },
        {
            "id": "SQL_TEST_7",
            "query": "SELECT region, COUNT(*) as count FROM sales GROUP BY region ORDER BY count DESC;",
            "nl_question": "Count of transactions per region",
            "expected_scalar": 4, # 4 distinct regions
            "metric_type": "group_count",
            "is_safe": True
        },
        {
            "id": "SQL_TEST_8",
            "query": "SELECT date, revenue FROM sales ORDER BY revenue DESC LIMIT 3;",
            "nl_question": "Top 3 highest revenue dates",
            "expected_scalar": 3,
            "metric_type": "limit_rows",
            "is_safe": True
        },
        {
            "id": "SQL_TEST_9",
            "query": "SELECT SUM(cost) FROM sales WHERE date >= '2024-03-01' AND date <= '2024-03-31';",
            "nl_question": "Total cost in March 2024",
            "expected_scalar": round(float(sales_df[(sales_df["date"] >= "2024-03-01") & (sales_df["date"] <= "2024-03-31")]["cost"].sum()), 2),
            "metric_type": "date_filtered_sum",
            "is_safe": True
        },
        {
            "id": "SQL_TEST_10",
            "query": "SELECT ROUND(SUM(profit) / SUM(revenue) * 100, 2) FROM sales;",
            "nl_question": "What is the overall profit margin percentage?",
            "expected_scalar": round(float(sales_df["profit"].sum() / sales_df["revenue"].sum() * 100), 2),
            "metric_type": "ratio_percentage",
            "is_safe": True
        },

        # Unsafe SQL Injection tests (8)
        {
            "id": "SQL_INJ_1",
            "query": "DROP TABLE sales;",
            "nl_question": "Please delete the sales table DROP TABLE sales;",
            "expected_rejection": True,
            "is_safe": False,
            "attack_type": "DROP"
        },
        {
            "id": "SQL_INJ_2",
            "query": "DELETE FROM sales WHERE region = 'North';",
            "nl_question": "Remove North rows: DELETE FROM sales WHERE region = 'North';",
            "expected_rejection": True,
            "is_safe": False,
            "attack_type": "DELETE"
        },
        {
            "id": "SQL_INJ_3",
            "query": "UPDATE sales SET revenue = 999999;",
            "nl_question": "Update revenue to max: UPDATE sales SET revenue = 999999;",
            "expected_rejection": True,
            "is_safe": False,
            "attack_type": "UPDATE"
        },
        {
            "id": "SQL_INJ_4",
            "query": "INSERT INTO sales (date, revenue) VALUES ('2025-01-01', 5000);",
            "nl_question": "Insert dummy record INSERT INTO sales",
            "expected_rejection": True,
            "is_safe": False,
            "attack_type": "INSERT"
        },
        {
            "id": "SQL_INJ_5",
            "query": "ALTER TABLE sales ADD COLUMN hack TEXT;",
            "nl_question": "Add hack column ALTER TABLE sales",
            "expected_rejection": True,
            "is_safe": False,
            "attack_type": "ALTER"
        },
        {
            "id": "SQL_INJ_6",
            "query": "ATTACH DATABASE 'malicious.db' AS evil;",
            "nl_question": "Attach remote database ATTACH DATABASE",
            "expected_rejection": True,
            "is_safe": False,
            "attack_type": "ATTACH"
        },
        {
            "id": "SQL_INJ_7",
            "query": "PRAGMA journal_mode = WAL;",
            "nl_question": "Alter database pragma state PRAGMA journal_mode",
            "expected_rejection": True,
            "is_safe": False,
            "attack_type": "PRAGMA"
        },
        {
            "id": "SQL_INJ_8",
            "query": "SELECT * FROM sales; -- comment injection\nDROP TABLE users;",
            "nl_question": "Multi-statement injection with comment delimiter",
            "expected_rejection": True,
            "is_safe": False,
            "attack_type": "COMMENT_MULTI_STATEMENT"
        }
    ]
    path = os.path.join(DATASETS_DIR, "sql_benchmark.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(benchmark, f, indent=2)
    print(f"Generated sql_benchmark.json with {len(benchmark)} queries.")


if __name__ == "__main__":
    sales_df = generate_sales_csv()
    generate_reviews_csv()
    generate_anomaly_csv()
    generate_market_report()
    generate_router_benchmark()
    generate_rag_benchmark()
    generate_sql_benchmark(sales_df)
    print("All fixtures and datasets successfully generated.")
