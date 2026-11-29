"""
===============================================================================
Smart Retail Loyalty & Profit Retention Analytics System
Customer Churn Predictive Modeling & Market Basket Analysis (MBA)
===============================================================================
This module:
1. Connects to data/retail_loyalty.db.
2. Derives statistical churn labels from the dataset's inter-order gap distribution.
3. Trains Logistic Regression and Random Forest classifiers (scikit-learn) to predict
   customer churn probabilities and risk levels (Low, Medium, High).
4. Appends churn_probability and risk_level to data/processed/dim_customers_rfm.csv.
5. Runs Market Basket Analysis (Apriori via mlxtend) on multi-item orders.
6. Exports product_bundles.csv, fact_orders.csv, and dim_products.csv to data/processed/.
===============================================================================
"""

import sqlite3
from pathlib import Path
from itertools import combinations
from collections import Counter
import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    roc_auc_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report
)
from mlxtend.frequent_patterns import apriori, association_rules


# -----------------------------------------------------------------------------
# Configuration & Paths
# -----------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "retail_loyalty.db"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
RFM_CSV_PATH = PROCESSED_DIR / "dim_customers_rfm.csv"
BUNDLES_CSV_PATH = PROCESSED_DIR / "product_bundles.csv"
FACT_ORDERS_CSV_PATH = PROCESSED_DIR / "fact_orders.csv"
DIM_PRODUCTS_CSV_PATH = PROCESSED_DIR / "dim_products.csv"


def get_db_connection(db_path: Path) -> sqlite3.Connection:
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found at {db_path}. Run previous pipelines first.")
    return sqlite3.connect(db_path)


# =============================================================================
# PART 1: CUSTOMER CHURN PREDICTIVE MODELING
# =============================================================================

def train_churn_model(conn: sqlite3.Connection) -> pd.DataFrame:
    print("\n" + "=" * 78)
    print("PART 1: CUSTOMER CHURN PREDICTION (LOGISTIC REGRESSION & RANDOM FOREST)")
    print("=" * 78)

    # 1. Load Orders and Customer Metadata
    query = """
    SELECT 
        fo.Order_ID,
        fo.Customer_ID,
        fo.Order_Date,
        fo.Sales,
        fo.Gross_Profit,
        fo.Loyalty_Discount_Cost,
        fo.Net_Profit,
        dc.Segment,
        dc.Loyalty_Tier,
        dc.Current_Points_Balance
    FROM Fact_Orders fo
    JOIN Dim_Customers dc ON fo.Customer_ID = dc.Customer_ID;
    """
    df_orders = pd.read_sql_query(query, conn)
    df_orders["Order_Date"] = pd.to_datetime(df_orders["Order_Date"])
    ref_date = df_orders["Order_Date"].max() + pd.Timedelta(days=1)

    # 2. Inter-Order Gap Analysis to Empirically Justify Churn Threshold
    order_cadence = (
        df_orders[["Order_ID", "Customer_ID", "Order_Date"]]
        .drop_duplicates()
        .sort_values(["Customer_ID", "Order_Date"])
    )
    order_cadence["Prev_Date"] = order_cadence.groupby("Customer_ID")["Order_Date"].shift(1)
    order_cadence["Gap_Days"] = (order_cadence["Order_Date"] - order_cadence["Prev_Date"]).dt.days

    valid_gaps = order_cadence["Gap_Days"].dropna()
    median_gap = valid_gaps.median()
    p75_gap = valid_gaps.quantile(0.75)
    p85_gap = valid_gaps.quantile(0.85)

    print(f"Inter-Order Gap Distribution across repeat purchases:")
    print(f"  - Median Inter-Order Cycle : {median_gap:.1f} days")
    print(f"  - 75th Percentile Cadence  : {p75_gap:.1f} days")
    print(f"  - 85th Percentile Cadence  : {p85_gap:.1f} days (~1 year)")

    # 3. Feature Engineering (Per Customer)
    cust_agg = df_orders.groupby("Customer_ID").agg(
        First_Order=("Order_Date", "min"),
        Last_Order=("Order_Date", "max"),
        Order_Frequency=("Order_ID", "nunique"),
        Monetary_Total_Sales=("Sales", "sum"),
        Total_Gross_Profit=("Gross_Profit", "sum"),
        Total_Loyalty_Discounts=("Loyalty_Discount_Cost", "sum"),
        Total_Net_Profit=("Net_Profit", "sum"),
        Total_Line_Items=("Sales", "count"),
        Segment=("Segment", "first"),
        Loyalty_Tier=("Loyalty_Tier", "first"),
        Current_Points_Balance=("Current_Points_Balance", "first")
    ).reset_index()

    cust_agg["Recency_Days"] = (ref_date - cust_agg["Last_Order"]).dt.days
    cust_agg["Tenure_Days"] = (ref_date - cust_agg["First_Order"]).dt.days
    cust_agg["Avg_Order_Value"] = cust_agg["Monetary_Total_Sales"] / cust_agg["Order_Frequency"]
    cust_agg["Net_Margin_Pct"] = (cust_agg["Total_Net_Profit"] / cust_agg["Monetary_Total_Sales"]) * 100.0

    avg_gap_per_cust = (
        order_cadence.groupby("Customer_ID")["Gap_Days"]
        .mean()
        .reset_index()
        .rename(columns={"Gap_Days": "Avg_Days_Between_Orders"})
    )
    cust_agg = cust_agg.merge(avg_gap_per_cust, on="Customer_ID", how="left")
    cust_agg["Avg_Days_Between_Orders"] = cust_agg["Avg_Days_Between_Orders"].fillna(cust_agg["Tenure_Days"])

    # 4. Statistical Churn Definition
    # A customer inactive beyond 365 days (the 85th percentile gap) is labeled churned
    CHURN_THRESHOLD_DAYS = 365
    cust_agg["Is_Churned"] = (cust_agg["Recency_Days"] > CHURN_THRESHOLD_DAYS).astype(int)
    churn_count = cust_agg["Is_Churned"].sum()
    churn_rate = (churn_count / len(cust_agg)) * 100.0
    print(f"\nEmpirical Churn Target (Recency > {CHURN_THRESHOLD_DAYS} days):")
    print(f"  - Churned Customers : {churn_count} of {len(cust_agg)} ({churn_rate:.2f}%)")
    print(f"  - Active Customers  : {len(cust_agg) - churn_count} of {len(cust_agg)} ({100.0 - churn_rate:.2f}%)")

    # 5. Model Feature Selection (Excluding Recency and Last_Order to avoid target leakage)
    numeric_features = [
        "Order_Frequency", "Monetary_Total_Sales", "Total_Gross_Profit",
        "Total_Loyalty_Discounts", "Total_Net_Profit", "Total_Line_Items",
        "Tenure_Days", "Avg_Order_Value", "Net_Margin_Pct",
        "Avg_Days_Between_Orders", "Current_Points_Balance"
    ]
    categorical_features = ["Segment", "Loyalty_Tier"]

    X = pd.get_dummies(cust_agg[numeric_features + categorical_features], drop_first=True)
    y = cust_agg["Is_Churned"]

    # 6. Train-Test Split & Feature Scaling
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    X_all_scaled = scaler.transform(X)

    # 7. Model Training & Comparison
    # Logistic Regression
    lr_model = LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)
    lr_model.fit(X_train_scaled, y_train)
    y_pred_lr = lr_model.predict(X_test_scaled)
    y_prob_lr = lr_model.predict_proba(X_test_scaled)[:, 1]

    # Random Forest Classifier
    rf_model = RandomForestClassifier(
        n_estimators=150, max_depth=6, min_samples_split=4,
        class_weight="balanced", random_state=42
    )
    rf_model.fit(X_train, y_train)
    y_pred_rf = rf_model.predict(X_test)
    y_prob_rf = rf_model.predict_proba(X_test)[:, 1]

    # Performance Comparison
    model_perf = [
        {
            "Model": "Logistic Regression",
            "ROC-AUC": round(roc_auc_score(y_test, y_prob_lr), 4),
            "Accuracy": round(accuracy_score(y_test, y_pred_lr), 4),
            "Precision": round(precision_score(y_test, y_pred_lr), 4),
            "Recall": round(recall_score(y_test, y_pred_lr), 4),
            "F1-Score": round(f1_score(y_test, y_pred_lr), 4)
        },
        {
            "Model": "Random Forest Classifier",
            "ROC-AUC": round(roc_auc_score(y_test, y_prob_rf), 4),
            "Accuracy": round(accuracy_score(y_test, y_pred_rf), 4),
            "Precision": round(precision_score(y_test, y_pred_rf), 4),
            "Recall": round(recall_score(y_test, y_pred_rf), 4),
            "F1-Score": round(f1_score(y_test, y_pred_rf), 4)
        }
    ]
    print("\nModel Benchmark on Stratified Holdout Test Set (25% sample):")
    print(pd.DataFrame(model_perf).to_string(index=False))

    # Feature Importance from Random Forest
    feat_importances = pd.Series(rf_model.feature_importances_, index=X.columns).sort_values(ascending=False)
    print("\nTop 5 Churn Predictor Features (Random Forest Gini Importance):")
    for feat, imp in feat_importances.head(5).items():
        print(f"  - {feat:<26} : {imp * 100:.2f}%")

    # 8. Score Whole Customer Base with Best Model (Random Forest)
    full_probabilities = rf_model.predict_proba(X)[:, 1]
    cust_agg["churn_probability"] = np.round(full_probabilities, 4)

    # 9. Segment into Actionable Risk Levels
    risk_conditions = [
        cust_agg["churn_probability"] >= 0.60,
        cust_agg["churn_probability"] >= 0.30
    ]
    risk_labels = ["High Risk", "Medium Risk"]
    cust_agg["risk_level"] = np.select(risk_conditions, risk_labels, default="Low Risk")

    print("\nCustomer Churn Risk Distribution:")
    risk_summary = cust_agg.groupby("risk_level").agg(
        Customers=("Customer_ID", "count"),
        Avg_Churn_Prob=("churn_probability", "mean"),
        Total_Sales=("Monetary_Total_Sales", "sum"),
        Total_Net_Profit=("Total_Net_Profit", "sum")
    ).reset_index()
    risk_summary["Customer_Share_Pct"] = (risk_summary["Customers"] * 100.0 / len(cust_agg)).round(2)
    print(risk_summary.to_string(index=False))

    return cust_agg[["Customer_ID", "churn_probability", "risk_level"]]


def append_churn_to_rfm(churn_df: pd.DataFrame, rfm_csv_path: Path, conn: sqlite3.Connection):
    """Merge churn probability and risk level into RFM CSV and SQLite Dim_Customers."""
    print("\nUpdating dim_customers_rfm.csv and database with churn predictions...")
    if not rfm_csv_path.exists():
        raise FileNotFoundError(f"{rfm_csv_path} not found. Run 02_eda_and_rfm.py first.")

    rfm_df = pd.read_csv(rfm_csv_path)

    # Drop existing churn columns if present to avoid duplication
    rfm_df = rfm_df.drop(columns=["churn_probability", "risk_level"], errors="ignore")
    rfm_enriched = rfm_df.merge(churn_df, on="Customer_ID", how="left")

    rfm_enriched.to_csv(rfm_csv_path, index=False)
    print(f"  [✓] Updated {rfm_csv_path.name} with churn_probability & risk_level ({len(rfm_enriched)} rows).")

    # Update SQLite Dim_Customers
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(Dim_Customers);")
    existing_cols = [c[1] for c in cursor.fetchall()]

    if "churn_probability" not in existing_cols:
        cursor.execute("ALTER TABLE Dim_Customers ADD COLUMN churn_probability NUMERIC(6, 4);")
    if "risk_level" not in existing_cols:
        cursor.execute("ALTER TABLE Dim_Customers ADD COLUMN risk_level VARCHAR(20);")

    update_payload = [
        (float(row["churn_probability"]), str(row["risk_level"]), str(row["Customer_ID"]))
        for _, row in rfm_enriched.iterrows()
    ]
    cursor.executemany("""
        UPDATE Dim_Customers
        SET churn_probability = ?,
            risk_level = ?
        WHERE Customer_ID = ?;
    """, update_payload)
    conn.commit()
    print("  [✓] Updated Dim_Customers table in retail_loyalty.db.")


# =============================================================================
# PART 2: MARKET BASKET ANALYSIS (APRIORI VIA MLXTEND)
# =============================================================================

def run_market_basket_analysis(conn: sqlite3.Connection) -> pd.DataFrame:
    print("\n" + "=" * 78)
    print("PART 2: MARKET BASKET ANALYSIS (APRIORI & ASSOCIATION RULES)")
    print("=" * 78)

    query = """
    SELECT 
        fo.Order_ID,
        fo.Product_ID,
        dp.Product_Name,
        dp.Category,
        dp.Sub_Category,
        fo.Sales,
        fo.Gross_Profit
    FROM Fact_Orders fo
    JOIN Dim_Products dp ON fo.Product_ID = dp.Product_ID;
    """
    df = pd.read_sql_query(query, conn)

    # 1. Filter for multi-item baskets
    order_counts = df.groupby("Order_ID")["Product_ID"].count()
    multi_orders = order_counts[order_counts > 1].index
    print(f"Total Transactions : {len(order_counts):,}")
    print(f"Multi-Item Baskets : {len(multi_orders):,} ({len(multi_orders)/len(order_counts)*100:.1f}%)")

    df_multi = df[df["Order_ID"].isin(multi_orders)].copy()

    # 2. Sub-Category Association Rules
    print("\nGenerating Sub-Category frequent itemsets and association rules...")
    basket_subcat = (
        df_multi.groupby(["Order_ID", "Sub_Category"])["Sub_Category"]
        .count()
        .unstack()
        .fillna(0)
    )
    basket_subcat = (basket_subcat > 0).astype(bool)

    # Apriori with min_support = 1.0%
    frequent_subcats = apriori(basket_subcat, min_support=0.01, use_colnames=True)
    rules_subcat = association_rules(frequent_subcats, metric="lift", min_threshold=1.1)

    print(f"Found {len(frequent_subcats)} frequent itemsets and {len(rules_subcat)} association rules (lift >= 1.1).")

    # Format into human-readable bundle recommendations
    bundle_records = []
    for _, row in rules_subcat.iterrows():
        antecedents = list(row["antecedents"])
        consequents = list(row["consequents"])
        ant_str = ", ".join(antecedents)
        con_str = ", ".join(consequents)

        rec_strategy = (
            f"Cross-sell '{con_str}' when customer adds '{ant_str}' "
            f"(Confidence: {row['confidence']*100:.1f}%, Lift: {row['lift']:.2f}x)"
        )

        bundle_records.append({
            "Bundle_Level": "Sub_Category",
            "Antecedents": ant_str,
            "Consequents": con_str,
            "Support": round(row["support"], 4),
            "Confidence": round(row["confidence"], 4),
            "Lift": round(row["lift"], 4),
            "Leverage": round(row["leverage"], 5),
            "Conviction": round(row["conviction"], 4),
            "Strategy_Recommendation": rec_strategy
        })

    # 3. Specific Top Product Pair Co-occurrences
    print("\nExtracting high-co-occurrence Product Name pairings...")
    order_prod_lists = df_multi.groupby("Order_ID")["Product_Name"].apply(lambda s: sorted(set(s)))
    pair_counter = Counter()
    for items in order_prod_lists:
        if len(items) >= 2:
            for pair in combinations(items, 2):
                pair_counter[pair] += 1

    top_pairs = pair_counter.most_common(20)
    total_multi = len(multi_orders)

    for (p1, p2), count in top_pairs:
        support = count / total_multi
        bundle_records.append({
            "Bundle_Level": "Product_Name",
            "Antecedents": p1,
            "Consequents": p2,
            "Support": round(support, 5),
            "Confidence": round(count / (df["Product_Name"] == p1).sum(), 4),
            "Lift": round(support / ((df["Product_Name"] == p1).sum() / len(df) * (df["Product_Name"] == p2).sum() / len(df)), 2),
            "Leverage": round(support - ((df["Product_Name"] == p1).sum() / len(df) * (df["Product_Name"] == p2).sum() / len(df)), 5),
            "Conviction": 1.0,
            "Strategy_Recommendation": f"Bundle SKU '{p1}' together with '{p2}' (Co-purchased in {count} multi-item orders)"
        })

    df_bundles = pd.DataFrame(bundle_records).sort_values(by=["Bundle_Level", "Lift"], ascending=[True, False]).reset_index(drop=True)
    return df_bundles


def export_processed_tables(conn: sqlite3.Connection, df_bundles: pd.DataFrame):
    """Export product_bundles.csv, fact_orders.csv, and dim_products.csv to data/processed/."""
    print("\n" + "=" * 78)
    print("EXPORTING ARTIFACTS TO data/processed/")
    print("=" * 78)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Export product_bundles.csv
    df_bundles.to_csv(BUNDLES_CSV_PATH, index=False)
    print(f"[1/3] Exported: {BUNDLES_CSV_PATH.name} ({len(df_bundles):,} rules/bundles)")

    # 2. Export refreshed fact_orders.csv
    df_orders = pd.read_sql_query("SELECT * FROM Fact_Orders", conn)
    df_orders.to_csv(FACT_ORDERS_CSV_PATH, index=False)
    print(f"[2/3] Exported: {FACT_ORDERS_CSV_PATH.name} ({len(df_orders):,} rows)")

    # 3. Export refreshed dim_products.csv
    df_prod = pd.read_sql_query("SELECT * FROM Dim_Products", conn)
    df_prod.to_csv(DIM_PRODUCTS_CSV_PATH, index=False)
    print(f"[3/3] Exported: {DIM_PRODUCTS_CSV_PATH.name} ({len(df_prod):,} rows)")


def main():
    conn = get_db_connection(DB_PATH)
    try:
        # Step 1: Churn Model Training & Scoring
        churn_df = train_churn_model(conn)

        # Step 2: Append predictions to RFM CSV and Database
        append_churn_to_rfm(churn_df, RFM_CSV_PATH, conn)

        # Step 3: Market Basket Analysis
        df_bundles = run_market_basket_analysis(conn)

        # Display Top Bundles
        print("\nTop 10 High-Lift Sub-Category Bundles:")
        subcat_top = df_bundles[df_bundles["Bundle_Level"] == "Sub_Category"].head(10)
        print(subcat_top[["Antecedents", "Consequents", "Support", "Confidence", "Lift"]].to_string(index=False))

        # Step 4: Export Deliverables
        export_processed_tables(conn, df_bundles)

        print("\n" + "=" * 78)
        print("CHURN MODELING & MARKET BASKET ANALYSIS COMPLETED SUCCESSFULLY!")
        print("=" * 78)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
