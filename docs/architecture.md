# System Architecture & Star Schema Design
## Smart Retail Loyalty & Profit Retention Analytics System

This document specifies the technical architecture, data pipeline engineering, and dimensional relational model implemented in `sql/schema.sql` and `data/retail_loyalty.db`.

---

## 1. Dimensional Model: Star Schema ERD

```mermaid
erDiagram
    Dim_Customers ||--o{ Fact_Orders : "places (1:N)"
    Dim_Products ||--o{ Fact_Orders : "includes (1:N)"
    Dim_Geography ||--o{ Fact_Orders : "delivered_to (1:N)"
    Dim_Customers ||--o{ Fact_Loyalty_Transactions : "owns_ledger (1:N)"
    Fact_Orders ||--o| Fact_Loyalty_Transactions : "triggers (1:1..2)"

    Dim_Geography {
        INTEGER Geography_ID PK "Surrogate Key"
        VARCHAR Country "Default: United States"
        VARCHAR Region "Commercial Territory (West, East, Central, South)"
        VARCHAR State "State/Province Name"
        VARCHAR City "Delivery Destination City"
        VARCHAR Postal_Code "Standard 5-digit ZIP"
    }

    Dim_Customers {
        VARCHAR Customer_ID PK "Natural Alphanumeric Key (e.g., CG-12520)"
        VARCHAR Customer_Name "Customer Full Legal Name"
        VARCHAR Segment "Demographic Segment (Consumer, Corporate, Home Office)"
        VARCHAR Loyalty_Tier "Tier based on Spend (Platinum, Gold, Silver, Bronze)"
        DATE First_Order_Date "Initial Customer Acquisition Date"
        DATE Last_Order_Date "Most Recent Purchase Date"
        INTEGER Total_Orders "Distinct Completed Orders"
        NUMERIC Total_Sales "Lifetime Gross Sales Revenue"
        NUMERIC Total_COGS "Lifetime Cost of Goods Sold"
        NUMERIC Total_Gross_Profit "Lifetime Gross Profit"
        NUMERIC Total_Net_Profit "Lifetime Retained Net Profit"
        INTEGER Total_Points_Earned "Cumulative Points Accrued"
        INTEGER Total_Points_Redeemed "Cumulative Points Spent"
        INTEGER Current_Points_Balance "Active Redeemable Points"
        VARCHAR Customer_Status "Activity Class (Active, At-Risk, Churned)"
        VARCHAR RFM_Segment "Behavioral Cluster (VIP, Loyal, Potential, At-Risk, Lost)"
        VARCHAR RFM_Group "Quintile Score Token (e.g., 555, 455)"
        NUMERIC RFM_Composite_Score "Composite 1-5 Score"
        INTEGER Recency_Days "Days Inactive relative to Reference Date"
        NUMERIC churn_probability "ML Predicted Churn Probability (0.0 to 1.0)"
        VARCHAR risk_level "Operational Risk (Low Risk, Medium Risk, High Risk)"
    }

    Dim_Products {
        VARCHAR Product_ID PK "Canonical SKU Identifier (e.g., FUR-BO-10001798)"
        VARCHAR Product_Name "Deduplicated Canonical Descriptive Title"
        VARCHAR Category "Primary Department (Technology, Furniture, Office Supplies)"
        VARCHAR Sub_Category "Granular Department (Phones, Binders, Chairs, etc.)"
        NUMERIC COGS_Ratio "Standard Cost of Goods Ratio (0.40 to 0.74)"
        NUMERIC Target_Margin_Pct "Baseline Gross Margin Target %"
    }

    Fact_Orders {
        INTEGER Row_ID PK "Sequence Identifier (1 to 9,800)"
        VARCHAR Order_ID "Transaction Identifier (e.g., CA-2017-152156)"
        DATE Order_Date "Purchase Execution Date"
        DATE Ship_Date "Logistics Dispatch Date"
        VARCHAR Ship_Mode "Fulfillment Class (Standard, Second, First, Same Day)"
        VARCHAR Customer_ID FK "References Dim_Customers(Customer_ID)"
        VARCHAR Product_ID FK "References Dim_Products(Product_ID)"
        INTEGER Geography_ID FK "References Dim_Geography(Geography_ID)"
        INTEGER Order_Sequence "Customer Chronological Purchase Number (1, 2, ...)"
        NUMERIC Sales "Line Item Gross Revenue"
        NUMERIC COGS "Allocated Cost of Goods Sold"
        NUMERIC Gross_Profit "Sales minus Line COGS"
        INTEGER Loyalty_Points_Earned "Points Credited (1 pt per $1 spend)"
        INTEGER Loyalty_Points_Redeemed "Points Debited on Order"
        NUMERIC Loyalty_Discount_Cost "Monetary Promotional Voucher Absorbed ($)"
        NUMERIC Net_Profit "Gross Profit minus Loyalty Discount Cost"
    }

    Fact_Loyalty_Transactions {
        INTEGER Loyalty_Trans_ID PK "Monotonic Sequence Key"
        VARCHAR Order_ID "Order Triggering Points Flow"
        VARCHAR Customer_ID FK "References Dim_Customers(Customer_ID)"
        DATE Transaction_Date "Ledger Posting Timestamp"
        VARCHAR Transaction_Type "Event Classification ('EARN', 'REDEEM')"
        INTEGER Points "Points Flow (+Earned, -Redeemed)"
        INTEGER Points_Balance_After "Audited Balance Following Transaction"
        NUMERIC Monetary_Value "Financial Dollar Cost (Discounts: $0.05/pt)"
    }
```

---

## 2. End-to-End Analytics Engineering Pipeline

```mermaid
flowchart TD
    subgraph Layer 1: Ingestion & Cleansing
        A["Raw Data Extract<br/>data/raw/superstore_sales.csv<br/>(9,800 records | 18 columns)"] --> B["notebooks/01_etl_pipeline.py<br/>- Dayfirst Date Parsing (DD/MM/YYYY)<br/>- Impute Burlington VT ZIP -> 05401<br/>- Canonicalize 33 Multi-Name Product IDs"]
    end

    subgraph Layer 2: Dimensional Modeling & Warehouse
        B --> C["sql/schema.sql<br/>Cross-Engine Star Schema DDL<br/>(SQLite 3.x & PostgreSQL 12+)"]
        C --> D["data/retail_loyalty.db<br/>- Dim_Geography (628 rows)<br/>- Dim_Products (1,861 rows)<br/>- Dim_Customers (793 rows)<br/>- Fact_Orders (9,800 rows)<br/>- Fact_Loyalty_Transactions (7,524 rows)"]
    end

    subgraph Layer 3: Analytical & Feature Engineering
        D --> E["sql/kpi_queries.sql<br/>- vw_category_region_profitability<br/>- vw_loyalty_program_roi<br/>- vw_profitability_by_day_of_week<br/>- vw_profitability_by_month"]
        D --> F["notebooks/02_eda_and_rfm.py<br/>- RFM Quintile Scoring (R, F, M: 1-5)<br/>- Behavioral Clustering:<br/>  VIP, Loyal, Potential, At-Risk, Lost"]
        D --> G["notebooks/03_churn_and_mba.py<br/>- Churn Prediction (Random Forest: 0.8704 AUC)<br/>- Market Basket Analysis (Apriori via mlxtend)"]
    end

    subgraph Layer 4: Serving & Business Intelligence
        F --> H["data/processed/dim_customers_rfm.csv<br/>(Enriched RFM, Churn Prob, Risk Level)"]
        G --> I["data/processed/product_bundles.csv<br/>(52 High-Lift Cross-Sell Bundles)"]
        D --> J["data/processed/fact_orders.csv"]
        D --> K["data/processed/dim_products.csv"]
        H & I & J & K --> L["Microsoft Power BI / Tableau<br/>docs/bi_measures_guide.md<br/>3-Page Executive Command Center"]
    end
```

---

## 3. Dimensional Modeling Technical Specifications

### Granularity & Grain
- **`Fact_Orders`:** Individual product line item within a customer transaction. Grain is defined by unique surrogate key `Row_ID`.
- **`Fact_Loyalty_Transactions`:** Discrete point accrual or redemption event. Grain is defined by `Loyalty_Trans_ID`.
- **`Dim_Customers`:** Distinct consumer or commercial entity identified by unique alphanumeric `Customer_ID`.
- **`Dim_Products`:** Unique merchandise SKU identified by `Product_ID`.
- **`Dim_Geography`:** Distinct geographic delivery point identified by surrogate key `Geography_ID`.

### Conformed Dimensions & Deduplication Strategy
1. **Product Name Resolution:** The raw data contains 33 `Product_ID` values that map to multiple `Product_Name` strings across 4 years. The ETL pipeline resolves this by selecting the canonical statistical mode (most frequent name) per `Product_ID`, ensuring 100% referential integrity with zero duplicate PK violations in `Dim_Products` (1,861 distinct rows).
2. **Geographic Surrogate Normalization:** Multiple customer orders deliver to identical combinations of `(Country, Region, State, City, Postal_Code)`. Normalizing geography into `Dim_Geography` with an integer surrogate key `Geography_ID` reduces storage overhead in `Fact_Orders` and standardizes spatial hierarchies.
3. **Double-Entry Loyalty Ledger Integrity:** `Fact_Loyalty_Transactions` maintains an immutable audit trail of every point earned (`Transaction_Type = 'EARN'`) and redeemed (`Transaction_Type = 'REDEEM'`), guaranteeing that the customer's `Current_Points_Balance` equals $\sum(\text{Points})$.

---

## 4. Database Indexing & Query Optimization

| Table | Target Index | Index Type | Business & Query Justification |
| :--- | :--- | :--- | :--- |
| `Fact_Orders` | `idx_fact_orders_cust` | Single-Column B-Tree | Accelerates customer lifetime value (CLV), RFM aggregations, and cohort joins. |
| `Fact_Orders` | `idx_fact_orders_prod` | Single-Column B-Tree | Optimizes product margin lookups and Market Basket extraction joins. |
| `Fact_Orders` | `idx_fact_orders_geo` | Single-Column B-Tree | Enables sub-second regional profitability matrix aggregations. |
| `Fact_Orders` | `idx_fact_orders_date` | Single-Column B-Tree | Accelerates temporal window filtering, monthly seasonality, and YoY growth queries. |
| `Fact_Orders` | `idx_fact_orders_order_id`| Single-Column B-Tree | Supports multi-item basket group-by queries and order-level discount allocations. |
| `Fact_Loyalty_Transactions` | `idx_loyalty_tx_cust` | Single-Column B-Tree | Enables instantaneous point balance audits per customer. |
| `Dim_Geography` | `idx_dim_geo_lookup` | Composite B-Tree | Accelerates geographic deduplication and ETL lookup joins (`State`, `City`, `Postal_Code`). |

---

## 5. Storage Layer & File Catalog

| Layer | Path | Format | Role & Content |
| :--- | :--- | :--- | :--- |
| **Raw Storage** | `data/raw/superstore_sales.csv` | CSV | Immutable source dataset (9,800 rows, 18 columns, $2.26M revenue). |
| **Relational DW** | `data/retail_loyalty.db` | SQLite 3.x | Operational Star Schema data warehouse with active analytical views. |
| **Processed DW Exports** | `data/processed/fact_orders.csv` | CSV | Cleaned orders table with financial & loyalty allocations (9,800 rows). |
| **Processed DW Exports** | `data/processed/dim_products.csv` | CSV | Canonical product catalog with COGS and margins (1,861 rows). |
| **Processed DW Exports** | `data/processed/dim_geography.csv` | CSV | Normalized geographic dimension (628 locations). |
| **Analytical Exports** | `data/processed/dim_customers_rfm.csv` | CSV | Enriched customer profiles (RFM scores, churn probability, risk tiers). |
| **Analytical Exports** | `data/processed/product_bundles.csv` | CSV | Apriori association rules and merchandising cross-sell recommendations (52 rules). |
