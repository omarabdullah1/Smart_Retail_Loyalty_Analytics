# 4. System Analysis & Design
## Smart Retail Loyalty & Profit Retention Analytics System

- **Program:** Digital Egypt Pioneers Initiative (DEPI) — Track: `Professional Data Analytics`
- **Project Owner:** Malak Aly
- **Target Completion Date (DEPI):** 6 Nov 2026

> **Cross-Reference:** Detailed Star Schema ERD and B-Tree indexing specifications are documented in [docs/architecture.md](architecture.md); raw column profiling is in [docs/data_profile.md](data_profile.md); semantic DAX/Tableau measures are in [docs/bi_measures_guide.md](bi_measures_guide.md).

---

## 4.1 Problem Statement & Objectives

### Problem Statement
Retail businesses operating loyalty programs frequently track top-line gross sales while lacking line-item cost of goods sold (COGS) visibility, promotional voucher erosion accounting, and early behavioral churn detection. Without integrating transactional financials, loyalty ledger liability, predictive churn scoring, and cross-sell basket analytics, organizations over-discount low-margin categories and react to high-value customer attrition only after accounts have lapsed beyond recovery.

### Project Objectives
1. **Eliminate Data Silos & Quality Defects:** Cleanse 9,800 raw POS records (`DD/MM/YYYY` parsing, missing `Postal_Code` imputation, canonical SKU resolution) into a unified 5-table Star Schema data warehouse.
2. **Quantify True Loyalty Economics:** Implement a double-entry loyalty ledger (`EARN`/`REDEEM`) and measure Gross Profit vs. Net Profit after loyalty voucher deductions.
3. **Predict & Prevent Customer Churn:** Combine 5-tier RFM behavioral segmentation with a target-leakage-free Random Forest classifier (`0.8704` ROC-AUC) to flag High-Risk accounts (`$66.7k` profit at risk).
4. **Drive Organic Basket Expansion:** Mine multi-item baskets via Apriori association rules (`52` bundles, up to `1.49x` Lift) to shift promotions from margin-eroding discounts to high-lift cross-selling.
5. **Enable Self-Service Executive BI:** Deliver an interactive 3-page Power BI Command Center tailored for Executives, CRM Operations, and Merchandising Teams.

---

## 4.2 Use Case Diagram & Descriptions

```mermaid
flowchart LR
    DE["Data Engineer / Analyst<br/>(Malak Aly)"]
    EXEC["Executive (CFO / CCO)"]
    CRM["CRM & Retention Manager"]
    MERCH["Merchandising Planner"]

    subgraph System["Smart Retail Loyalty & Profit Retention Analytics System"]
        UC1(("UC-01: Run ETL & Build<br/>Star Schema DW"))
        UC2(("UC-02: Compute EDA &<br/>RFM Segments"))
        UC3(("UC-03: Train Churn ML &<br/>Mine MBA Bundles"))
        UC4(("UC-04: Query SQL<br/>KPI Views"))
        UC5(("UC-05: Inspect Executive<br/>Profitability & ROI"))
        UC6(("UC-06: Export High-Risk<br/>Churn Watchlist"))
        UC7(("UC-07: Plan Cross-Sell<br/>Product Bundles"))
    end

    DE --> UC1
    DE --> UC2
    DE --> UC3
    DE --> UC4
    EXEC --> UC4
    EXEC --> UC5
    CRM --> UC6
    CRM --> UC5
    MERCH --> UC7
```

| Use Case ID | Name | Primary Actor(s) | Trigger & Flow Summary |
| :--- | :--- | :--- | :--- |
| **UC-01** | Run ETL & Build Star Schema DW | Data Engineer (`Malak Aly`) | Executes `01_etl_pipeline.py` to cleanse `superstore_sales.csv`, simulate loyalty ledger, load `retail_loyalty.db`, and export base CSVs. |
| **UC-02** | Compute EDA & RFM Segments | Data Engineer (`Malak Aly`) | Executes `02_eda_and_rfm.py` to analyze repeat buckets/margins, score 793 customers on R/F/M quintiles, and update `Dim_Customers` & `dim_customers_rfm.csv`. |
| **UC-03** | Train Churn ML & Mine MBA Bundles | Data Engineer (`Malak Aly`) | Executes `03_churn_and_mba.py` to benchmark LogReg vs. Random Forest, score `churn_probability`, mine 52 Apriori bundles, and export `product_bundles.csv`. |
| **UC-04** | Query SQL KPI Views | Data Engineer, Executive | Queries `vw_category_region_profitability`, `vw_loyalty_program_roi`, `vw_profitability_by_day_of_week`, and `vw_profitability_by_month`. |
| **UC-05** | Inspect Executive Profitability & ROI | Executive, CRM Manager | Opens Power BI Page 1 & Page 2 to slice `$2.26M` sales, `$844.9k` net profit, `39.99x` repeat ROI, and RFM cohorts. |
| **UC-06** | Export High-Risk Churn Watchlist | CRM Manager | Filters Power BI Page 3 to `High Risk` (`116` accounts, `P >= 0.60`) or `At-Risk` (`97` accounts) for proactive outreach. |
| **UC-07** | Plan Cross-Sell Product Bundles | Merchandising Planner | Reviews Power BI Page 3 / `product_bundles.csv` sorted by Lift (`1.49x` top bundle) to configure cart recommendations. |

---

## 4.3 Software Architecture & Component Design

The system follows a **4-Layer Modular Analytics Pipeline (Batch Medallion/Warehouse Pattern)**:
1. **Ingestion & Cleansing Layer:** Raw POS CSV ingestion, schema standardization, imputation, canonical SKU resolution.
2. **Dimensional Warehouse Layer:** Cross-engine Star Schema (`sql/schema.sql`) persisted in SQLite 3.x (`data/retail_loyalty.db`) with indexed analytical views (`sql/kpi_queries.sql`).
3. **Analytical & ML Layer:** Behavioral RFM scoring (`02_eda_and_rfm.py`), supervised churn classification + Apriori basket mining (`03_churn_and_mba.py`).
4. **Serving & Visualization Layer:** Normalized CSV exports (`data/processed/*.csv`) feeding the 3-page Microsoft Power BI semantic model (`powerbi/`).

```mermaid
flowchart TB
    subgraph C1["Component 1: Data & Storage"]
        RAW["superstore_sales.csv"]
        DDL["sql/schema.sql"]
        VIEWS["sql/kpi_queries.sql"]
        DB[("retail_loyalty.db<br/>(SQLite 3.x)")]
    end

    subgraph C2["Component 2: Python Analytics Pipeline"]
        ETL["01_etl_pipeline.py"]
        RFM["02_eda_and_rfm.py"]
        ML["03_churn_and_mba.py"]
    end

    subgraph C3["Component 3: Serving & BI"]
        CSV["data/processed/*.csv<br/>(7 analytical tables)"]
        PBI["Power BI (.pbix / .pbip)<br/>Semantic Model + 3 Pages"]
    end

    RAW --> ETL
    DDL --> ETL
    ETL --> DB
    ETL --> CSV
    DB --> VIEWS
    DB --> RFM
    RFM --> DB
    RFM --> CSV
    DB --> ML
    ML --> DB
    ML --> CSV
    CSV --> PBI
```

---

## 4.4 Database Design & Normalization

- **ERD & Schema:** Documented in full in [docs/architecture.md](architecture.md) and implemented in [sql/schema.sql](../sql/schema.sql).
- **Normalization Considerations:**
  - `Dim_Geography` (628 rows) extracts repeating `(Country, Region, State, City, Postal_Code)` attributes into a 3NF conformed dimension keyed by surrogate `Geography_ID`, eliminating text redundancy across 9,800 fact rows.
  - `Dim_Products` (1,861 rows) resolves 33 duplicate-name `Product_ID` anomalies to canonical mode names, guaranteeing 1NF/2NF/3NF functional dependency `Product_ID -> Product_Name, Category, Sub_Category, COGS_Ratio`.
  - `Dim_Customers` (793 rows) maintains customer demographics plus materialized aggregate lifetime balances and ML churn attributes.
  - `Fact_Orders` (9,800 rows) stores atomic order line-item financials; `Fact_Loyalty_Transactions` (7,524 rows) preserves an immutable double-entry ledger (`EARN`, `REDEEM`).

---

## 4.5 Data Flow & System Behavior Diagrams

### 4.5.1 Data Flow Diagram — Context Level (DFD Level 0)

```mermaid
flowchart LR
    POS["POS Transaction Source<br/>(Superstore CSV)"] -->|"9,800 Order Line Items"| SYS(("Smart Retail Loyalty<br/>& Profit Retention<br/>Analytics System"))
    SYS -->|"Net Profit & ROI KPIs"| EXEC["Executive Leadership"]
    SYS -->|"RFM Segments & Churn Watchlist"| CRM["CRM & Retention Team"]
    SYS -->|"Cross-Sell Bundles (Lift >= 1.1)"| MERCH["Merchandising Team"]
```

### 4.5.2 Detailed Data Flow Diagram (DFD Level 1)

```mermaid
flowchart TD
    EXT_POS["Raw POS CSV"] --> P1["1.0 Cleanse & Canonicalize<br/>(Dates, ZIP 05401, SKU Mode)"]
    P1 --> P2["2.0 Compute COGS &<br/>Loyalty Ledger (EARN/REDEEM)"]
    P2 --> DS1[("D1: Star Schema DB<br/>retail_loyalty.db")]
    DS1 --> P3["3.0 Run EDA & RFM<br/>Quintile Scoring"]
    P3 --> DS1
    P3 --> DS2[("D2: dim_customers_rfm.csv")]
    DS1 --> P4["4.0 Train Churn ML &<br/>Mine Apriori Bundles"]
    P4 --> DS2
    P4 --> DS3[("D3: product_bundles.csv")]
    DS1 --> P5["5.0 SQL KPI Views &<br/>Power BI Semantic Model"]
    DS2 --> P5
    DS3 --> P5
    P5 --> OUT["Executive, CRM &<br/>Merchandising Dashboards"]
```

### 4.5.3 Sequence Diagram (End-to-End Pipeline & BI Refresh)

```mermaid
sequenceDiagram
    actor Analyst as Malak Aly (Analyst)
    participant ETL as 01_etl_pipeline.py
    participant DB as SQLite DW (retail_loyalty.db)
    participant RFM as 02_eda_and_rfm.py
    participant ML as 03_churn_and_mba.py
    participant PBI as Power BI Report

    Analyst->>ETL: Run Stage 1 ETL
    ETL->>ETL: Parse DD/MM/YYYY, impute 05401, resolve SKUs
    ETL->>ETL: Simulate COGS & double-entry loyalty ledger
    ETL->>DB: Apply schema.sql & load 5 tables
    ETL-->>Analyst: Checksum verified ($2.26M sales / $844.9k net)

    Analyst->>RFM: Run Stage 2 EDA & RFM
    RFM->>DB: Query Fact_Orders & Dim_Customers
    RFM->>RFM: Score R, F, M quintiles -> 5 segments
    RFM->>DB: ALTER/UPDATE Dim_Customers & export CSV

    Analyst->>ML: Run Stage 3 Churn & MBA
    ML->>DB: Extract customer features (no leakage)
    ML->>ML: Fit LogReg & Random Forest (0.8704 AUC)
    ML->>ML: Run Apriori (min_support=0.01, lift>=1.1)
    ML->>DB: Update churn_probability & risk_level
    ML-->>Analyst: Export dim_customers_rfm.csv & product_bundles.csv

    Analyst->>PBI: Refresh Power BI Model
    PBI-->>Analyst: Render 3-page Command Center
```

### 4.5.4 Activity Diagram (Loyalty Ledger & Churn Risk Workflow)

```mermaid
flowchart TD
    Start(["Order Basket Received"]) --> Seq["Determine Customer Order_Sequence"]
    Seq --> CheckBal{"Current Points >= 200<br/>AND Order >= $25?"}
    CheckBal -->|"Yes"| CalcRedeem["Cap Redemption:<br/>min(chunks, 20% order, 500 pts)"]
    CheckBal -->|"No"| SkipRedeem["Points Redeemed = 0"]
    CalcRedeem --> LogRedeem["Log REDEEM (-pts, $0.05/pt)"]
    SkipRedeem --> Earn["Earn 1 pt per $1 Sales"]
    LogRedeem --> Earn
    Earn --> LogEarn["Log EARN (+pts) & Update Balance"]
    LogEarn --> Alloc["Allocate Line Discount & Net Profit"]
    Alloc --> Score["Score RFM & Random Forest Churn Prob"]
    Score --> Risk{"P(Churn) Threshold"}
    Risk -->|"P >= 0.60"| High["High Risk -> CRM Watchlist"]
    Risk -->|"0.30 <= P < 0.60"| Med["Medium Risk -> Nurture Flow"]
    Risk -->|"P < 0.30"| Low["Low Risk -> Standard Loyalty"]
```

### 4.5.5 State Diagram (Customer Lifecycle & Risk States)

```mermaid
stateDiagram-v2
    [*] --> Active: First Order Placed (Order_Sequence = 1)
    Active --> Active: Repeat Purchase within 180 days (Points Earned/Redeemed)
    Active --> AtRisk: Days Inactive > 180 and <= 365
    AtRisk --> Active: Retention Campaign Conversion (New Order)
    AtRisk --> Churned: Days Inactive > 365 (85th Percentile Gap)
    Churned --> Active: Win-Back Offer Redeemed
```

### 4.5.6 Class / Module Diagram

```mermaid
classDiagram
    class ETLPipeline {
        +Path RAW_CSV_PATH
        +dict COGS_RATIOS
        +load_and_clean_raw_data(csv_path) DataFrame
        +build_geography_dimension(df) tuple
        +build_products_dimension(df) tuple
        +simulate_financials_and_loyalty(df) tuple
        +build_customers_dimension(df_raw, fact_orders, tx) DataFrame
        +load_to_sqlite(tables, db_path, schema_path) void
        +export_processed_csvs(tables, output_dir) void
    }

    class EDARFMModule {
        +Path DB_PATH
        +get_db_connection(db_path) Connection
        +run_eda(conn) void
        +calculate_rfm_segments(conn) DataFrame
        +assign_rfm_segment(row) str
        +print_segment_executive_summary(rfm) void
        +save_and_update_database(conn, rfm, csv) void
    }

    class ChurnMBAModule {
        +int CHURN_THRESHOLD_DAYS = 365
        +train_churn_model(conn) DataFrame
        +append_churn_to_rfm(churn_df, csv, conn) void
        +run_market_basket_analysis(conn) DataFrame
        +export_processed_tables(conn, df_bundles) void
    }

    class SQLiteWarehouse {
        +Dim_Geography
        +Dim_Products
        +Dim_Customers
        +Fact_Orders
        +Fact_Loyalty_Transactions
    }

    ETLPipeline --> SQLiteWarehouse : populates
    SQLiteWarehouse --> EDARFMModule : feeds & updates
    SQLiteWarehouse --> ChurnMBAModule : feeds & updates
```

---

## 4.6 UI/UX Design & Prototyping (Power BI 3-Page Command Center)

- **Canvas Specification:** 1920 × 1080 px (16:9 Widescreen).
- **UI/UX Color Palette & Theme (`CorporateNavySlate.json` / `bi_measures_guide.md`):**
  - Primary Brand (Deep Navy): `#1E293B`
  - Success / Net Profit (Emerald): `#059669`
  - Loyalty & Accent (Indigo): `#4F46E5`
  - Warning / At-Risk (Amber): `#D97706`
  - Critical / High Churn Risk (Rose): `#E11D48`
  - Canvas Background (Slate Light): `#F8FAFC`
- **Typography & Accessibility:** `Segoe UI` (22pt KPI cards, 12pt chart headers, 10pt data labels), high-contrast text on light cards, consistent currency (`$#,##0.00`) and percentage (`0.00%`) formatting, cross-filtering slicers across every page.
- **Wireframes:** Full ASCII wireframes and visual specs for all 3 pages (`page_executive_profit`, `page_customer_loyalty`, `page_churn_bundles`) are documented in [docs/bi_measures_guide.md (Section 4)](bi_measures_guide.md#4-3-page-executive-dashboard-layout-guide) and implemented directly in [powerbi/PROJ file.Report/](../powerbi/PROJ%20file.Report/).

---

## 4.7 System Deployment & Integration

- **Technology Stack:**
  - *Analytics & ML Backend:* Python 3.12, Pandas, NumPy, Scikit-Learn, MLxtend, SQLAlchemy
  - *Relational Data Warehouse:* SQLite 3.x (`data/retail_loyalty.db`, PostgreSQL 12+ compatible DDL)
  - *BI & Presentation Layer:* Microsoft Power BI Desktop (`.pbix` + `.pbip`/TMDL source control)
  - *Version Control & BI:* Git, GitHub, Power BI Desktop
- **Deployment Diagram:**

```mermaid
flowchart LR
    subgraph LocalNode["Analytics Workstation / Execution Node"]
        VENV[".venv (Python 3.12)<br/>ETL + RFM + ML Scripts"]
        SQLITE[("SQLite DW<br/>data/retail_loyalty.db")]
        CSVS["data/processed/*.csv"]
        PBIX["Power BI Desktop<br/>3-Page Dashboard"]
    end

    subgraph Repo["GitHub Cloud Repository"]
        GH["omarabdullah1/Smart_Retail_Loyalty_Analytics<br/>(Code, SQL, PBIP/PBIX, Docs, Tests, Slides, Infographic)"]
    end

    VENV --> SQLITE
    VENV --> CSVS
    CSVS --> PBIX
    LocalNode <-->|"git push / pull"| GH
```

- **API & Deployment Strategy Note:** This project is an offline/batch analytics engineering and BI system (no web/REST API server is exposed; insights are served via SQL views, structured CSV tables, and Power BI). Data and financial integrity are validated via built-in ETL checksums and SQL audit views.
