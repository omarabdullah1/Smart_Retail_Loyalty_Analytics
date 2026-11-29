"""
===============================================================================
Smart Retail Loyalty & Profit Retention Analytics System
EDA & RFM Customer Segmentation Pipeline
===============================================================================
This module:
1. Connects to data/retail_loyalty.db.
2. Conducts Exploratory Data Analysis (EDA) on:
   - Customer repeat purchase behavior & order frequency distributions.
   - Loyalty discount impact on gross vs. net profit margins.
   - Seasonal, monthly, and day-of-week demand trends.
3. Calculates standard RFM (Recency, Frequency, Monetary) metrics and scores.
4. Segments customers into: 'VIP', 'Loyal', 'Potential', 'At-Risk', and 'Lost'.
5. Updates the database and exports data/processed/dim_customers_rfm.csv.
===============================================================================
"""

import sqlite3
from pathlib import Path
import pandas as pd
import numpy as np


# -----------------------------------------------------------------------------
# Configuration & Paths
# -----------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "retail_loyalty.db"
OUTPUT_CSV_PATH = BASE_DIR / "data" / "processed" / "dim_customers_rfm.csv"


def get_db_connection(db_path: Path) -> sqlite3.Connection:
    """Establish and return SQLite database connection."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found at {db_path}. Run 01_etl_pipeline.py first.")
    return sqlite3.connect(db_path)


def run_eda(conn: sqlite3.Connection):
    """Perform exploratory data analysis on repeat behavior, discount impact, and seasonality."""
    print("\n" + "=" * 78)
    print("EXPLORATORY DATA ANALYSIS (EDA)")
    print("=" * 78)

    # -------------------------------------------------------------------------
    # 1. Customer Repeat Behavior & Order Frequency
    # -------------------------------------------------------------------------
    print("\n[EDA 1/3] Customer Repeat Purchasing Behavior:")
    order_freq_query = """
    WITH CustomerOrderCounts AS (
        SELECT 
            Customer_ID,
            COUNT(DISTINCT Order_ID) AS Order_Count,
            SUM(Sales) AS Total_Sales,
            SUM(Net_Profit) AS Total_Net_Profit
        FROM Fact_Orders
        GROUP BY Customer_ID
    ),
    FrequencyBuckets AS (
        SELECT 
            Customer_ID,
            Order_Count,
            Total_Sales,
            Total_Net_Profit,
            CASE 
                WHEN Order_Count = 1 THEN '1 Order (One-Time)'
                WHEN Order_Count BETWEEN 2 AND 5 THEN '2 - 5 Orders (Growing)'
                WHEN Order_Count BETWEEN 6 AND 10 THEN '6 - 10 Orders (Frequent)'
                ELSE '11+ Orders (Super-Repeaters)'
            END AS Frequency_Bucket,
            CASE 
                WHEN Order_Count = 1 THEN 1
                WHEN Order_Count BETWEEN 2 AND 5 THEN 2
                WHEN Order_Count BETWEEN 6 AND 10 THEN 3
                ELSE 4
            END AS Bucket_Order
        FROM CustomerOrderCounts
    )
    SELECT 
        Frequency_Bucket,
        COUNT(Customer_ID) AS Customer_Count,
        ROUND(COUNT(Customer_ID) * 100.0 / (SELECT COUNT(*) FROM CustomerOrderCounts), 2) AS Pct_Customers,
        ROUND(SUM(Total_Sales), 2) AS Total_Sales,
        ROUND(SUM(Total_Sales) * 100.0 / (SELECT SUM(Sales) FROM Fact_Orders), 2) AS Pct_Total_Sales,
        ROUND(AVG(Total_Sales), 2) AS Avg_Spend_Per_Customer,
        ROUND(SUM(Total_Net_Profit), 2) AS Total_Net_Profit,
        ROUND(SUM(Total_Net_Profit) * 100.0 / SUM(Total_Sales), 2) AS Net_Margin_Pct
    FROM FrequencyBuckets
    GROUP BY Frequency_Bucket, Bucket_Order
    ORDER BY Bucket_Order;
    """
    df_repeat = pd.read_sql_query(order_freq_query, conn)
    print(df_repeat.to_string(index=False))

    # -------------------------------------------------------------------------
    # 2. Discount Impact on Gross vs. Net Profit Margins
    # -------------------------------------------------------------------------
    print("\n[EDA 2/3] Loyalty Discount Erosion Impact on Margins:")
    discount_impact_query = """
    SELECT 
        dc.Loyalty_Tier,
        COUNT(DISTINCT fo.Order_ID) AS Total_Orders,
        ROUND(SUM(fo.Sales), 2) AS Gross_Sales,
        ROUND(SUM(fo.Gross_Profit), 2) AS Gross_Profit,
        ROUND(SUM(fo.Gross_Profit) * 100.0 / SUM(fo.Sales), 2) AS Gross_Margin_Pct,
        ROUND(SUM(fo.Loyalty_Discount_Cost), 2) AS Loyalty_Discount_Cost,
        ROUND(SUM(fo.Loyalty_Discount_Cost) * 100.0 / SUM(fo.Sales), 2) AS Discount_Erosion_Pct,
        ROUND(SUM(fo.Net_Profit), 2) AS Net_Profit,
        ROUND(SUM(fo.Net_Profit) * 100.0 / SUM(fo.Sales), 2) AS Net_Margin_Pct
    FROM Fact_Orders fo
    JOIN Dim_Customers dc ON fo.Customer_ID = dc.Customer_ID
    GROUP BY dc.Loyalty_Tier
    ORDER BY Gross_Sales DESC;
    """
    df_discount = pd.read_sql_query(discount_impact_query, conn)
    print(df_discount.to_string(index=False))

    # -------------------------------------------------------------------------
    # 3. Seasonal Trends & Growth Trajectory
    # -------------------------------------------------------------------------
    print("\n[EDA 3/3] Annual Growth & Quarter-over-Quarter Trend:")
    seasonality_query = """
    SELECT 
        strftime('%Y', Order_Date) AS Order_Year,
        COUNT(DISTINCT Order_ID) AS Total_Orders,
        COUNT(Row_ID) AS Total_Items,
        ROUND(SUM(Sales), 2) AS Annual_Sales,
        ROUND(SUM(Net_Profit), 2) AS Annual_Net_Profit,
        ROUND(SUM(Net_Profit) * 100.0 / SUM(Sales), 2) AS Net_Margin_Pct,
        ROUND(SUM(Sales) / COUNT(DISTINCT Order_ID), 2) AS Avg_Order_Value
    FROM Fact_Orders
    GROUP BY Order_Year
    ORDER BY Order_Year;
    """
    df_growth = pd.read_sql_query(seasonality_query, conn)
    print(df_growth.to_string(index=False))


def calculate_rfm_segments(conn: sqlite3.Connection) -> pd.DataFrame:
    """Extract customer order histories and compute RFM scores and segments."""
    print("\n" + "=" * 78)
    print("CALCULATING RFM (RECENCY, FREQUENCY, MONETARY) METRICS")
    print("=" * 78)

    # 1. Extract transaction orders per customer
    query = """
    SELECT 
        fo.Customer_ID,
        dc.Customer_Name,
        dc.Segment AS Demographic_Segment,
        dc.Loyalty_Tier,
        dc.Current_Points_Balance,
        dc.Customer_Status,
        fo.Order_ID,
        fo.Order_Date,
        fo.Sales,
        fo.Gross_Profit,
        fo.Loyalty_Discount_Cost,
        fo.Net_Profit
    FROM Fact_Orders fo
    JOIN Dim_Customers dc ON fo.Customer_ID = dc.Customer_ID;
    """
    df_orders = pd.read_sql_query(query, conn)
    df_orders["Order_Date"] = pd.to_datetime(df_orders["Order_Date"])

    # Reference date is set to 1 day after the maximum order date in the dataset
    max_order_date = df_orders["Order_Date"].max()
    reference_date = max_order_date + pd.Timedelta(days=1)
    print(f"Max Order Date in Dataset : {max_order_date.strftime('%Y-%m-%d')}")
    print(f"Reference Baseline Date   : {reference_date.strftime('%Y-%m-%d')}")

    # 2. Aggregate RFM features per Customer_ID
    rfm = df_orders.groupby("Customer_ID").agg(
        Customer_Name=("Customer_Name", "first"),
        Demographic_Segment=("Demographic_Segment", "first"),
        Loyalty_Tier=("Loyalty_Tier", "first"),
        First_Order_Date=("Order_Date", "min"),
        Last_Order_Date=("Order_Date", "max"),
        Recency_Days=("Order_Date", lambda dates: (reference_date - dates.max()).days),
        Order_Frequency=("Order_ID", "nunique"),
        Monetary_Total_Sales=("Sales", "sum"),
        Total_Gross_Profit=("Gross_Profit", "sum"),
        Total_Loyalty_Discounts=("Loyalty_Discount_Cost", "sum"),
        Total_Net_Profit=("Net_Profit", "sum"),
        Current_Points_Balance=("Current_Points_Balance", "first"),
        Customer_Status=("Customer_Status", "first")
    ).reset_index()

    # Format monetary values
    rfm["Monetary_Total_Sales"] = rfm["Monetary_Total_Sales"].round(2)
    rfm["Total_Gross_Profit"] = rfm["Total_Gross_Profit"].round(2)
    rfm["Total_Loyalty_Discounts"] = rfm["Total_Loyalty_Discounts"].round(2)
    rfm["Total_Net_Profit"] = rfm["Total_Net_Profit"].round(2)
    rfm["Gross_Margin_Pct"] = (rfm["Total_Gross_Profit"] * 100.0 / rfm["Monetary_Total_Sales"]).round(2)
    rfm["Net_Margin_Pct"] = (rfm["Total_Net_Profit"] * 100.0 / rfm["Monetary_Total_Sales"]).round(2)
    rfm["Avg_Order_Value"] = (rfm["Monetary_Total_Sales"] / rfm["Order_Frequency"]).round(2)

    # 3. Quintile Scoring (1 to 5)
    # Recency: Lower days = higher score (5 = most recent, 1 = least recent)
    rfm["R_Score"] = pd.qcut(rfm["Recency_Days"], q=5, labels=[5, 4, 3, 2, 1]).astype(int)

    # Frequency: Rank ties first to break discrete integer clusters
    rfm["F_Score"] = pd.qcut(rfm["Order_Frequency"].rank(method="first"), q=5, labels=[1, 2, 3, 4, 5]).astype(int)

    # Monetary: Higher spend = higher score (5 = highest monetary value)
    rfm["M_Score"] = pd.qcut(rfm["Monetary_Total_Sales"], q=5, labels=[1, 2, 3, 4, 5]).astype(int)

    # Composite RFM fields
    rfm["RFM_Group"] = (
        rfm["R_Score"].astype(str) + 
        rfm["F_Score"].astype(str) + 
        rfm["M_Score"].astype(str)
    )
    rfm["RFM_Composite_Score"] = ((rfm["R_Score"] + rfm["F_Score"] + rfm["M_Score"]) / 3.0).round(2)

    # 4. Map into standard retail segments: VIP, Loyal, Potential, At-Risk, Lost
    def assign_rfm_segment(row) -> str:
        r, f, m = row["R_Score"], row["F_Score"], row["M_Score"]
        
        # VIP: Top tier across recency, frequency, and monetary spend
        if r >= 4 and f >= 4 and m >= 4:
            return "VIP"
        # Loyal: High frequency and engagement, regular spenders
        elif f >= 3 and (r >= 3 or m >= 3):
            return "Loyal"
        # Potential: Recent purchasers with room to grow order frequency
        elif r >= 3 and f <= 2:
            return "Potential"
        # At-Risk: Historically valuable/frequent customers who haven't purchased recently
        elif r <= 2 and (f >= 3 or m >= 3):
            return "At-Risk"
        # Lost: Lowest engagement across recency, frequency, and monetary value
        else:
            return "Lost"

    rfm["RFM_Segment"] = rfm.apply(assign_rfm_segment, axis=1)

    # Format dates as ISO string
    rfm["First_Order_Date"] = rfm["First_Order_Date"].dt.strftime("%Y-%m-%d")
    rfm["Last_Order_Date"] = rfm["Last_Order_Date"].dt.strftime("%Y-%m-%d")

    # Column ordering
    final_cols = [
        "Customer_ID", "Customer_Name", "Demographic_Segment", "Loyalty_Tier",
        "RFM_Segment", "RFM_Group", "RFM_Composite_Score",
        "R_Score", "F_Score", "M_Score",
        "Recency_Days", "Order_Frequency", "Monetary_Total_Sales", "Avg_Order_Value",
        "Total_Gross_Profit", "Total_Loyalty_Discounts", "Total_Net_Profit",
        "Gross_Margin_Pct", "Net_Margin_Pct",
        "First_Order_Date", "Last_Order_Date",
        "Current_Points_Balance", "Customer_Status"
    ]
    rfm = rfm[final_cols].sort_values(by="Monetary_Total_Sales", ascending=False).reset_index(drop=True)

    print(f"Calculated RFM profiles for all {len(rfm):,} customers.")
    return rfm


def print_segment_executive_summary(rfm: pd.DataFrame):
    """Output high-level business intelligence table by RFM segment."""
    print("\n" + "=" * 78)
    print("RFM CUSTOMER SEGMENTATION EXECUTIVE SUMMARY")
    print("=" * 78)

    summary = rfm.groupby("RFM_Segment").agg(
        Customers=("Customer_ID", "count"),
        Avg_Recency_Days=("Recency_Days", "mean"),
        Avg_Orders=("Order_Frequency", "mean"),
        Avg_Customer_Sales=("Monetary_Total_Sales", "mean"),
        Total_Sales=("Monetary_Total_Sales", "sum"),
        Total_Net_Profit=("Total_Net_Profit", "sum"),
        Net_Margin_Pct=("Total_Net_Profit", lambda p: round(p.sum() * 100.0 / rfm.loc[p.index, "Monetary_Total_Sales"].sum(), 2)),
        Avg_Loyalty_Discount=("Total_Loyalty_Discounts", "mean")
    ).reset_index()

    total_sales = rfm["Monetary_Total_Sales"].sum()
    total_cust = len(rfm)

    summary["Customer_Share_Pct"] = (summary["Customers"] * 100.0 / total_cust).round(2)
    summary["Revenue_Share_Pct"] = (summary["Total_Sales"] * 100.0 / total_sales).round(2)

    # Sort in strategic priority order
    sort_order = {"VIP": 1, "Loyal": 2, "Potential": 3, "At-Risk": 4, "Lost": 5}
    summary["Priority"] = summary["RFM_Segment"].map(sort_order)
    summary = summary.sort_values("Priority").drop(columns=["Priority"]).reset_index(drop=True)

    # Round for display
    summary["Avg_Recency_Days"] = summary["Avg_Recency_Days"].round(1)
    summary["Avg_Orders"] = summary["Avg_Orders"].round(1)
    summary["Avg_Customer_Sales"] = summary["Avg_Customer_Sales"].round(2)
    summary["Total_Sales"] = summary["Total_Sales"].round(2)
    summary["Total_Net_Profit"] = summary["Total_Net_Profit"].round(2)
    summary["Avg_Loyalty_Discount"] = summary["Avg_Loyalty_Discount"].round(2)

    display_cols = [
        "RFM_Segment", "Customers", "Customer_Share_Pct", "Total_Sales",
        "Revenue_Share_Pct", "Avg_Customer_Sales", "Avg_Orders",
        "Avg_Recency_Days", "Total_Net_Profit", "Net_Margin_Pct", "Avg_Loyalty_Discount"
    ]
    print(summary[display_cols].to_string(index=False))


def save_and_update_database(conn: sqlite3.Connection, rfm: pd.DataFrame, output_csv: Path):
    """Save enriched RFM dataframe to CSV and update Dim_Customers table in SQLite."""
    print("\n" + "=" * 78)
    print("PERSISTENCE & DATABASE ENRICHMENT")
    print("=" * 78)

    # 1. Export CSV
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    rfm.to_csv(output_csv, index=False)
    print(f"[1/2] Exported RFM profiles to: {output_csv} ({len(rfm):,} rows)")

    # 2. Update Dim_Customers in SQLite with RFM attributes
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(Dim_Customers);")
    columns = [col[1] for col in cursor.fetchall()]

    # Add RFM columns if not already present
    new_cols = {
        "RFM_Segment": "VARCHAR(20)",
        "RFM_Group": "VARCHAR(10)",
        "RFM_Composite_Score": "NUMERIC(4, 2)",
        "Recency_Days": "INTEGER"
    }

    for col_name, col_type in new_cols.items():
        if col_name not in columns:
            cursor.execute(f"ALTER TABLE Dim_Customers ADD COLUMN {col_name} {col_type};")
            print(f"      Added column {col_name} to Dim_Customers.")

    # Update values in batch
    update_data = [
        (
            row["RFM_Segment"],
            row["RFM_Group"],
            row["RFM_Composite_Score"],
            int(row["Recency_Days"]),
            row["Customer_ID"]
        )
        for _, row in rfm.iterrows()
    ]

    cursor.executemany("""
        UPDATE Dim_Customers
        SET RFM_Segment = ?,
            RFM_Group = ?,
            RFM_Composite_Score = ?,
            Recency_Days = ?
        WHERE Customer_ID = ?;
    """, update_data)
    conn.commit()
    print(f"[2/2] Updated Dim_Customers in retail_loyalty.db with RFM scores for all {len(update_data):,} rows.")


def main():
    conn = get_db_connection(DB_PATH)
    try:
        # Step 1: Run Exploratory Data Analysis
        run_eda(conn)

        # Step 2: Calculate RFM scores & segmentation
        rfm_df = calculate_rfm_segments(conn)

        # Step 3: Print Executive Summary
        print_segment_executive_summary(rfm_df)

        # Step 4: Persist to CSV and update SQLite DB
        save_and_update_database(conn, rfm_df, OUTPUT_CSV_PATH)

        print("\n" + "=" * 78)
        print("EDA & RFM SEGMENTATION PIPELINE COMPLETED SUCCESSFULLY!")
        print("=" * 78)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
