"""
===============================================================================
Smart Retail Loyalty & Profit Retention Analytics System
ETL Pipeline: Raw Superstore Ingestion, Cleansing, Financial & Loyalty Modeling
===============================================================================
"""

import os
import sqlite3
import pandas as pd
import numpy as np
from pathlib import Path


# -----------------------------------------------------------------------------
# Configuration & Constants
# -----------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_CSV_PATH = BASE_DIR / "data" / "raw" / "superstore_sales.csv"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
SQL_SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"
SQLITE_DB_PATH = BASE_DIR / "data" / "retail_loyalty.db"

# Industry Standard Cost of Goods Sold (COGS) Ratios by Sub-Category
COGS_RATIOS = {
    # Technology (High SKU value, ~30-45% Gross Margin)
    "Accessories": 0.52,  # 48% Margin
    "Copiers": 0.60,      # 40% Margin
    "Machines": 0.72,     # 28% Margin
    "Phones": 0.68,       # 32% Margin

    # Furniture (Bulky logistics, manufacturing costs, ~25-40% Gross Margin)
    "Bookcases": 0.65,    # 35% Margin
    "Chairs": 0.62,       # 38% Margin
    "Furnishings": 0.58,  # 42% Margin
    "Tables": 0.74,       # 26% Margin

    # Office Supplies (Consumables & stationery, high markup, ~40-60% Gross Margin)
    "Appliances": 0.62,   # 38% Margin
    "Art": 0.48,          # 52% Margin
    "Binders": 0.42,      # 58% Margin
    "Envelopes": 0.45,    # 55% Margin
    "Fasteners": 0.40,    # 60% Margin
    "Labels": 0.40,       # 60% Margin
    "Paper": 0.46,        # 54% Margin
    "Storage": 0.56,      # 44% Margin
    "Supplies": 0.62      # 38% Margin
}


def load_and_clean_raw_data(csv_path: Path) -> pd.DataFrame:
    """Load raw Superstore CSV, impute missing values, and parse dates."""
    print(f"[1/6] Loading raw data from: {csv_path}")
    try:
        df = pd.read_csv(csv_path, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(csv_path, encoding="windows-1252")

    print(f"      Loaded {len(df):,} raw records with {len(df.columns)} columns.")

    # 1. Parse dates using dayfirst=True for DD/MM/YYYY format
    print("      Parsing Order_Date and Ship_Date (format: DD/MM/YYYY)...")
    df["Order_Date"] = pd.to_datetime(df["Order_Date"], dayfirst=True)
    df["Ship_Date"] = pd.to_datetime(df["Ship_Date"], dayfirst=True)

    # 2. Impute missing Postal Code for Burlington, Vermont
    missing_before = df["Postal_Code"].isnull().sum()
    df.loc[df["Postal_Code"].isnull() & (df["City"] == "Burlington"), "Postal_Code"] = 5401
    df["Postal_Code"] = df["Postal_Code"].astype(int).astype(str).str.zfill(5)
    missing_after = df["Postal_Code"].isnull().sum()
    print(f"      Imputed Postal_Code: {missing_before} nulls resolved to {missing_after} nulls (Burlington VT -> 05401).")

    return df


def build_geography_dimension(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create Dim_Geography with surrogate Geography_ID and link to fact table."""
    print("[2/6] Building Dim_Geography...")
    geo_cols = ["Country", "Region", "State", "City", "Postal_Code"]
    dim_geo = df[geo_cols].drop_duplicates().sort_values(by=["Region", "State", "City", "Postal_Code"]).reset_index(drop=True)
    dim_geo["Geography_ID"] = dim_geo.index + 1
    
    # Reorder columns
    dim_geo = dim_geo[["Geography_ID", "Country", "Region", "State", "City", "Postal_Code"]]
    
    # Merge Geography_ID back into main dataframe
    df_with_geo = df.merge(dim_geo, on=geo_cols, how="left")
    print(f"      Dim_Geography created with {len(dim_geo):,} unique geographic locations.")
    return dim_geo, df_with_geo


def build_products_dimension(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Create Dim_Products and resolve duplicate Product_IDs.
    For the 33 Product_IDs associated with multiple Product_Names,
    the canonical name is selected as the most frequent name (mode).
    """
    print("[3/6] Building Dim_Products & resolving duplicate Product_ID names...")
    
    # Determine canonical Product_Name by mode frequency per Product_ID
    canonical_names = (
        df.groupby("Product_ID")["Product_Name"]
        .agg(lambda s: s.mode()[0])
        .to_dict()
    )
    
    # Extract unique product attributes
    prod_meta = df[["Product_ID", "Category", "Sub_Category"]].drop_duplicates("Product_ID").copy()
    prod_meta["Product_Name"] = prod_meta["Product_ID"].map(canonical_names)
    
    # Assign standard financial metrics
    prod_meta["COGS_Ratio"] = prod_meta["Sub_Category"].map(COGS_RATIOS).fillna(0.60)
    prod_meta["Target_Margin_Pct"] = ((1.0 - prod_meta["COGS_Ratio"]) * 100.0).round(2)
    
    dim_products = prod_meta[["Product_ID", "Product_Name", "Category", "Sub_Category", "COGS_Ratio", "Target_Margin_Pct"]].copy()
    dim_products = dim_products.sort_values(by=["Category", "Sub_Category", "Product_ID"]).reset_index(drop=True)
    
    # Update main dataframe with canonical names and COGS ratios
    df_with_prod = df.copy()
    df_with_prod["Product_Name"] = df_with_prod["Product_ID"].map(canonical_names)
    df_with_prod["COGS_Ratio"] = df_with_prod["Sub_Category"].map(COGS_RATIOS).fillna(0.60)
    
    print(f"      Dim_Products created with {len(dim_products):,} unique product SKUs.")
    return dim_products, df_with_prod


def simulate_financials_and_loyalty(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Calculate line COGS, Gross Profit, and simulate realistic repeat customer
    loyalty points accrual, redemption, and loyalty discount costs.
    """
    print("[4/6] Modeling Financials (COGS, Gross Profit) & Loyalty Program Ledger...")

    # 1. Line Item Financials
    df["Sales"] = df["Sales"].round(2)
    df["COGS"] = (df["Sales"] * df["COGS_Ratio"]).round(2)
    df["Gross_Profit"] = (df["Sales"] - df["COGS"]).round(2)

    # 2. Chronological Order Sequence & Loyalty Ledger Simulation
    # Group by order level to determine basket totals
    order_baskets = (
        df.groupby(["Order_ID", "Customer_ID", "Order_Date"], as_index=False)
        .agg(Order_Sales=("Sales", "sum"))
        .sort_values(by=["Customer_ID", "Order_Date", "Order_ID"])
        .reset_index(drop=True)
    )
    
    order_baskets["Order_Sequence"] = order_baskets.groupby("Customer_ID").cumcount() + 1

    customer_points_balances = {}
    order_loyalty_data = []
    loyalty_ledger = []
    trans_id = 1

    for _, row in order_baskets.iterrows():
        cust_id = row["Customer_ID"]
        order_id = row["Order_ID"]
        order_dt = row["Order_Date"]
        order_sales = row["Order_Sales"]
        order_seq = row["Order_Sequence"]

        current_balance = customer_points_balances.get(cust_id, 0)
        points_earned = int(round(order_sales))  # 1 point per $1 spent

        points_redeemed = 0
        discount_cost = 0.0

        # Loyalty redemption rules for repeat orders:
        # Minimum balance 200 points, minimum order $25.00
        if current_balance >= 200 and order_sales >= 25.0:
            max_allowed_discount = order_sales * 0.20  # Max 20% discount
            max_pts_by_cap = int(max_allowed_discount / 5.0) * 100  # 100 points = $5.00
            available_pts_chunks = (current_balance // 100) * 100
            
            # Cap single order redemption at 500 points ($25 max voucher)
            eligible_pts = min(available_pts_chunks, max_pts_by_cap, 500)
            
            if eligible_pts >= 100:
                points_redeemed = eligible_pts
                discount_cost = round(points_redeemed * 0.05, 2)
                current_balance -= points_redeemed

                loyalty_ledger.append({
                    "Loyalty_Trans_ID": trans_id,
                    "Order_ID": order_id,
                    "Customer_ID": cust_id,
                    "Transaction_Date": order_dt.strftime("%Y-%m-%d"),
                    "Transaction_Type": "REDEEM",
                    "Points": -points_redeemed,
                    "Points_Balance_After": current_balance,
                    "Monetary_Value": discount_cost
                })
                trans_id += 1

        # Accrue earned points
        current_balance += points_earned
        customer_points_balances[cust_id] = current_balance

        loyalty_ledger.append({
            "Loyalty_Trans_ID": trans_id,
            "Order_ID": order_id,
            "Customer_ID": cust_id,
            "Transaction_Date": order_dt.strftime("%Y-%m-%d"),
            "Transaction_Type": "EARN",
            "Points": points_earned,
            "Points_Balance_After": current_balance,
            "Monetary_Value": 0.00
        })
        trans_id += 1

        order_loyalty_data.append({
            "Order_ID": order_id,
            "Order_Sequence": order_seq,
            "Order_Total_Sales": order_sales,
            "Order_Points_Earned": points_earned,
            "Order_Points_Redeemed": points_redeemed,
            "Order_Loyalty_Discount_Cost": discount_cost
        })

    order_loyalty_df = pd.DataFrame(order_loyalty_data)
    fact_loyalty_tx = pd.DataFrame(loyalty_ledger)

    # 3. Join Order-Level Loyalty Metrics Back to Line Items (Fact_Orders)
    df_merged = df.merge(order_loyalty_df, on="Order_ID", how="left")

    # Allocate discount proportionally by line item sales within each order
    sales_ratio = df_merged["Sales"] / df_merged["Order_Total_Sales"]
    df_merged["Loyalty_Discount_Cost"] = (df_merged["Order_Loyalty_Discount_Cost"] * sales_ratio).round(2)
    df_merged["Loyalty_Points_Redeemed"] = (df_merged["Order_Points_Redeemed"] * sales_ratio).round().astype(int)
    df_merged["Loyalty_Points_Earned"] = (df_merged["Order_Points_Earned"] * sales_ratio).round().astype(int)
    df_merged["Net_Profit"] = (df_merged["Gross_Profit"] - df_merged["Loyalty_Discount_Cost"]).round(2)

    # Clean and order Fact_Orders
    fact_orders = df_merged[[
        "Row_ID", "Order_ID", "Order_Date", "Ship_Date", "Ship_Mode",
        "Customer_ID", "Product_ID", "Geography_ID", "Order_Sequence",
        "Sales", "COGS", "Gross_Profit",
        "Loyalty_Points_Earned", "Loyalty_Points_Redeemed",
        "Loyalty_Discount_Cost", "Net_Profit"
    ]].copy()

    # Format dates as ISO YYYY-MM-DD
    fact_orders["Order_Date"] = fact_orders["Order_Date"].dt.strftime("%Y-%m-%d")
    fact_orders["Ship_Date"] = fact_orders["Ship_Date"].dt.strftime("%Y-%m-%d")

    print(f"      Processed {len(fact_orders):,} Fact_Orders records.")
    print(f"      Logged {len(fact_loyalty_tx):,} Fact_Loyalty_Transactions ledger entries.")
    return fact_orders, fact_loyalty_tx


def build_customers_dimension(df_raw: pd.DataFrame, fact_orders: pd.DataFrame, fact_loyalty_tx: pd.DataFrame) -> pd.DataFrame:
    """Build enriched Dim_Customers with RFM, Tiering, and Points Balance."""
    print("[5/6] Building Dim_Customers with loyalty tiers and lifetime values...")
    
    # Base customer metadata
    cust_base = df_raw[["Customer_ID", "Customer_Name", "Segment"]].drop_duplicates("Customer_ID").copy()

    # Aggregations from Fact_Orders
    fact_orders_temp = fact_orders.copy()
    fact_orders_temp["Order_Date"] = pd.to_datetime(fact_orders_temp["Order_Date"])
    
    cust_agg = fact_orders_temp.groupby("Customer_ID").agg(
        First_Order_Date=("Order_Date", "min"),
        Last_Order_Date=("Order_Date", "max"),
        Total_Orders=("Order_ID", "nunique"),
        Total_Sales=("Sales", "sum"),
        Total_COGS=("COGS", "sum"),
        Total_Gross_Profit=("Gross_Profit", "sum"),
        Total_Net_Profit=("Net_Profit", "sum"),
        Total_Points_Earned=("Loyalty_Points_Earned", "sum"),
        Total_Points_Redeemed=("Loyalty_Points_Redeemed", "sum")
    ).reset_index()

    # Latest points balance from ledger
    latest_balance = (
        fact_loyalty_tx.sort_values("Loyalty_Trans_ID")
        .groupby("Customer_ID")["Points_Balance_After"]
        .last()
        .reset_index()
        .rename(columns={"Points_Balance_After": "Current_Points_Balance"})
    )

    dim_cust = cust_base.merge(cust_agg, on="Customer_ID", how="left")
    dim_cust = dim_cust.merge(latest_balance, on="Customer_ID", how="left")

    # Round currency totals
    dim_cust["Total_Sales"] = dim_cust["Total_Sales"].round(2)
    dim_cust["Total_COGS"] = dim_cust["Total_COGS"].round(2)
    dim_cust["Total_Gross_Profit"] = dim_cust["Total_Gross_Profit"].round(2)
    dim_cust["Total_Net_Profit"] = dim_cust["Total_Net_Profit"].round(2)

    # Customer Loyalty Tiers based on lifetime spend
    conditions = [
        dim_cust["Total_Sales"] >= 4000.0,
        dim_cust["Total_Sales"] >= 2000.0,
        dim_cust["Total_Sales"] >= 1000.0
    ]
    tiers = ["Platinum", "Gold", "Silver"]
    dim_cust["Loyalty_Tier"] = np.select(conditions, tiers, default="Bronze")

    # Customer Activity Status relative to final dataset date (2018-12-30)
    dataset_max_date = fact_orders_temp["Order_Date"].max()
    days_inactive = (dataset_max_date - dim_cust["Last_Order_Date"]).dt.days
    
    status_conditions = [
        days_inactive <= 180,
        days_inactive <= 365
    ]
    statuses = ["Active", "At-Risk"]
    dim_cust["Customer_Status"] = np.select(status_conditions, statuses, default="Churned")

    # Format dates as strings
    dim_cust["First_Order_Date"] = dim_cust["First_Order_Date"].dt.strftime("%Y-%m-%d")
    dim_cust["Last_Order_Date"] = dim_cust["Last_Order_Date"].dt.strftime("%Y-%m-%d")

    dim_cust = dim_cust[[
        "Customer_ID", "Customer_Name", "Segment", "Loyalty_Tier",
        "First_Order_Date", "Last_Order_Date", "Total_Orders",
        "Total_Sales", "Total_COGS", "Total_Gross_Profit", "Total_Net_Profit",
        "Total_Points_Earned", "Total_Points_Redeemed", "Current_Points_Balance",
        "Customer_Status"
    ]].sort_values(by="Total_Sales", ascending=False).reset_index(drop=True)

    print(f"      Dim_Customers created with {len(dim_cust):,} unique customer profiles.")
    return dim_cust


def load_to_sqlite(tables: dict[str, pd.DataFrame], db_path: Path, schema_path: Path):
    """Execute SQL DDL schema and load dataframes into SQLite database."""
    print(f"[6/6] Initializing SQLite database and loading tables: {db_path}")
    
    if db_path.exists():
        db_path.unlink()  # Clean rebuild

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON;")

    # Execute DDL schema
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()
    cursor.executescript(schema_sql)
    print("      Star Schema DDL applied successfully.")

    # Load tables in dimensional sequence
    load_order = [
        "Dim_Geography",
        "Dim_Products",
        "Dim_Customers",
        "Fact_Orders",
        "Fact_Loyalty_Transactions"
    ]

    for table_name in load_order:
        df = tables[table_name]
        df.to_sql(table_name, conn, if_exists="append", index=False)
        print(f"      Loaded {len(df):>5,} rows into table: {table_name}")

    conn.commit()

    # Run Database Verification Checks
    print("\n--- Database Verification Checks ---")
    for table_name in load_order:
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        print(f"  [✓] {table_name:<28} : {count:>5} records")

    # Financial Checksum
    cursor.execute("""
        SELECT 
            ROUND(SUM(Sales), 2) as Gross_Sales,
            ROUND(SUM(COGS), 2) as Total_COGS,
            ROUND(SUM(Gross_Profit), 2) as Gross_Profit,
            ROUND(SUM(Loyalty_Discount_Cost), 2) as Loyalty_Discounts,
            ROUND(SUM(Net_Profit), 2) as Net_Profit
        FROM Fact_Orders;
    """)
    fin = cursor.fetchone()
    print(f"\n  Financial Audit Checksum:")
    print(f"    Gross Sales Revenue : ${fin[0]:>12,.2f}")
    print(f"    Cost of Goods Sold  : ${fin[1]:>12,.2f}")
    print(f"    Gross Profit Margin : ${fin[2]:>12,.2f} ({fin[2]/fin[0]*100:.2f}%)")
    print(f"    Loyalty Discounts   : ${fin[3]:>12,.2f} ({fin[3]/fin[0]*100:.2f}%)")
    print(f"    Net Profit Margin   : ${fin[4]:>12,.2f} ({fin[4]/fin[0]*100:.2f}%)")

    conn.close()


def export_processed_csvs(tables: dict[str, pd.DataFrame], output_dir: Path):
    """Save processed datasets as CSV files for notebook modeling and BI tools."""
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"\nExporting clean CSV tables to: {output_dir}")
    for table_name, df in tables.items():
        file_path = output_dir / f"{table_name.lower()}.csv"
        df.to_csv(file_path, index=False)
        print(f"  [→] Saved: {file_path.name} ({len(df):,} rows)")


def main():
    print("=" * 70)
    print("Starting Retail Analytics ETL & Loyalty Modeling Pipeline")
    print("=" * 70)

    # 1. Clean & Parse Raw Data
    df_raw = load_and_clean_raw_data(RAW_CSV_PATH)

    # 2. Extract Geography Dimension
    dim_geo, df_geo = build_geography_dimension(df_raw)

    # 3. Extract & Canonicalize Products Dimension
    dim_prod, df_prod = build_products_dimension(df_geo)

    # 4. Financial & Loyalty Program Modeling
    fact_orders, fact_loyalty_tx = simulate_financials_and_loyalty(df_prod)

    # 5. Build Enriched Customer Dimension
    dim_cust = build_customers_dimension(df_raw, fact_orders, fact_loyalty_tx)

    tables = {
        "Dim_Geography": dim_geo,
        "Dim_Products": dim_prod,
        "Dim_Customers": dim_cust,
        "Fact_Orders": fact_orders,
        "Fact_Loyalty_Transactions": fact_loyalty_tx
    }

    # 6. Load into SQLite Database
    load_to_sqlite(tables, SQLITE_DB_PATH, SQL_SCHEMA_PATH)

    # 7. Export Processed CSVs
    export_processed_csvs(tables, PROCESSED_DIR)

    print("\n" + "=" * 70)
    print("ETL Pipeline & Loyalty Simulation Completed Successfully!")
    print("=" * 70)


if __name__ == "__main__":
    main()
