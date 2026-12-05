"""
Automated QA & Integration Test Suite
Smart Retail Loyalty & Profit Retention Analytics System
"""

import importlib.util
import sqlite3
from pathlib import Path
import pandas as pd
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_CSV = BASE_DIR / "data" / "raw" / "superstore_sales.csv"
DB_PATH = BASE_DIR / "data" / "retail_loyalty.db"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
ETL_SCRIPT = BASE_DIR / "notebooks" / "01_etl_pipeline.py"


def _load_etl_module():
    spec = importlib.util.spec_from_file_location("etl_pipeline", ETL_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def db_conn():
    assert DB_PATH.exists(), f"SQLite database missing at {DB_PATH}"
    conn = sqlite3.connect(DB_PATH)
    yield conn
    conn.close()


def test_raw_dataset_exists_and_shape():
    assert RAW_CSV.exists(), "Raw superstore_sales.csv is missing."
    try:
        df = pd.read_csv(RAW_CSV, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(RAW_CSV, encoding="windows-1252")
    assert len(df) == 9800
    assert len(df.columns) == 18


def test_etl_date_parsing_and_postal_imputation():
    etl = _load_etl_module()
    df_clean = etl.load_and_clean_raw_data(RAW_CSV)
    assert df_clean["Order_Date"].isna().sum() == 0
    assert df_clean["Ship_Date"].isna().sum() == 0
    assert df_clean["Postal_Code"].isna().sum() == 0
    assert (df_clean["Ship_Date"] >= df_clean["Order_Date"]).all()
    burlington_zips = df_clean.loc[df_clean["City"] == "Burlington", "Postal_Code"].unique()
    assert "05401" in burlington_zips


def test_star_schema_table_counts_and_pks(db_conn):
    expected_counts = {
        "Dim_Geography": 628,
        "Dim_Products": 1861,
        "Dim_Customers": 793,
        "Fact_Orders": 9800,
        "Fact_Loyalty_Transactions": 7524,
    }
    cur = db_conn.cursor()
    for table, expected in expected_counts.items():
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        actual = cur.fetchone()[0]
        assert actual == expected, f"{table} expected {expected} rows, got {actual}"


def test_financial_checksum_reconciliation(db_conn):
    cur = db_conn.cursor()
    cur.execute("""
        SELECT
            ROUND(SUM(Sales), 2),
            ROUND(SUM(COGS), 2),
            ROUND(SUM(Gross_Profit), 2),
            ROUND(SUM(Loyalty_Discount_Cost), 2),
            ROUND(SUM(Net_Profit), 2)
        FROM Fact_Orders
    """)
    sales, cogs, gross, discount, net = cur.fetchone()
    assert sales == pytest.approx(2261536.55, abs=0.05)
    assert cogs == pytest.approx(1370266.57, abs=0.05)
    assert gross == pytest.approx(891269.98, abs=0.05)
    assert discount == pytest.approx(46320.01, abs=0.05)
    assert net == pytest.approx(844949.97, abs=0.05)
    assert round(gross - discount, 2) == pytest.approx(net, abs=0.05)


def test_double_entry_loyalty_ledger_balance(db_conn):
    query = """
        SELECT
            dc.Customer_ID,
            dc.Current_Points_Balance,
            COALESCE(SUM(flt.Points), 0) AS Ledger_Net_Points
        FROM Dim_Customers dc
        LEFT JOIN Fact_Loyalty_Transactions flt ON dc.Customer_ID = flt.Customer_ID
        GROUP BY dc.Customer_ID, dc.Current_Points_Balance
    """
    df = pd.read_sql_query(query, db_conn)
    assert len(df) == 793
    assert (df["Current_Points_Balance"] == df["Ledger_Net_Points"]).all()
    assert (df["Current_Points_Balance"] >= 0).all()


def test_production_sql_views_return_data(db_conn):
    views = [
        "vw_category_region_profitability",
        "vw_loyalty_program_roi",
        "vw_profitability_by_day_of_week",
        "vw_profitability_by_month",
    ]
    for view in views:
        df = pd.read_sql_query(f"SELECT * FROM {view}", db_conn)
        assert not df.empty, f"SQL view {view} returned no rows."


def test_rfm_and_churn_csv_integrity():
    rfm_path = PROCESSED_DIR / "dim_customers_rfm.csv"
    assert rfm_path.exists()
    rfm = pd.read_csv(rfm_path)
    assert len(rfm) == 793
    assert set(rfm["RFM_Segment"].unique()) == {"VIP", "Loyal", "Potential", "At-Risk", "Lost"}
    assert rfm["R_Score"].between(1, 5).all()
    assert rfm["F_Score"].between(1, 5).all()
    assert rfm["M_Score"].between(1, 5).all()
    assert rfm["churn_probability"].between(0.0, 1.0).all()
    assert set(rfm["risk_level"].unique()) == {"Low Risk", "Medium Risk", "High Risk"}
    assert (rfm["risk_level"] == "High Risk").sum() == 116


def test_market_basket_bundles_integrity():
    bundles_path = PROCESSED_DIR / "product_bundles.csv"
    assert bundles_path.exists()
    bundles = pd.read_csv(bundles_path)
    assert len(bundles) == 52
    subcat = bundles[bundles["Bundle_Level"] == "Sub_Category"]
    assert len(subcat) == 32
    assert (subcat["Lift"] >= 1.1).all()
    assert subcat["Lift"].max() == pytest.approx(1.4911, abs=0.01)
