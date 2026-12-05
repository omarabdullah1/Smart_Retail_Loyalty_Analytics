# Smart Retail Loyalty & Profit Retention Analytics System

> **Digital Egypt Pioneers Initiative (DEPI)** — **Track:** `Professional Data Analytics` | **Project Owner & Lead:** Malak Aly | **Lecturer:** Waleed

An end-to-end analytics engineering, predictive machine learning, and decision-support system designed to protect retail profit margins, maximize customer lifetime value (CLV), prevent high-value customer churn, and optimize cross-sell product bundles.

---

## Executive Financial & Operational Baseline

| Core Metric | Analyzed Value | Analytical Context |
| :--- | :--- | :--- |
| **Gross Sales Revenue** | **\$2,261,536.55** | Analyzed across 9,800 order line items and 4,922 distinct transactions |
| **Cost of Goods Sold (COGS)** | **\$1,370,266.57** | Allocated across 17 merchandise sub-departments (60.59% of sales) |
| **Gross Profit Margin** | **\$891,269.98 (39.41%)** | Retail baseline before promotional discounting |
| **Loyalty Discount Costs** | **\$46,320.01 (2.05%)** | Promotional vouchers redeemed by repeat customers |
| **Retained Net Profit** | **\$844,949.97 (37.36%)** | Bottom-line retained earnings after loyalty reinvestment |
| **Repeat Revenue Multiple** | **39.99x Return** | **\$1,852,496.83** repeat sales generated on \$46.3k discount investment |
| **Customer Retention Rate** | **68.35%** | 542 active repeat purchasers within standard replenishment cadence |
| **Average Order Value (AOV)** | **\$459.48** | Average gross basket size across completed orders |

---

## System Architecture

```mermaid
flowchart TD
    subgraph Ingestion & Storage
        A["data/raw/superstore_sales.csv<br/>(9,800 records | 18 columns)"] --> B["notebooks/01_etl_pipeline.py<br/>ETL & Cleansing"]
        B --> C[("data/retail_loyalty.db<br/>Star Schema SQLite DW")]
    end

    subgraph Analytical Layer
        C --> D["sql/kpi_queries.sql<br/>Production SQL Views"]
        C --> E["notebooks/02_eda_and_rfm.py<br/>EDA & RFM Segmentation"]
        C --> F["notebooks/03_churn_and_mba.py<br/>ML Churn & Apriori Bundling"]
    end

    subgraph Processed Data & BI Serving
        E --> G["data/processed/dim_customers_rfm.csv<br/>(RFM + Churn Prob + Risk Level)"]
        F --> H["data/processed/product_bundles.csv<br/>(52 High-Lift Bundles)"]
        C --> I["data/processed/fact_orders.csv"]
        C --> J["data/processed/dim_products.csv"]
        G & H & I & J --> K["Power BI & Tableau Dashboards<br/>docs/bi_measures_guide.md<br/>3-Page Command Center"]
    end
```

---

## Project Structure

```text
Smart_Retail_Loyalty_Analytics/
├── data/
│   ├── raw/
│   │   ├── superstore_sales.csv            # Raw POS transaction dataset (9,800 rows)
│   │   └── .gitkeep
│   ├── processed/
│   │   ├── dim_customers_rfm.csv           # 793 customers with RFM, churn prob & risk level
│   │   ├── product_bundles.csv             # 52 Apriori association rules & cross-sell bundles
│   │   ├── fact_orders.csv                 # 9,800 orders with line financials & loyalty metrics
│   │   ├── dim_products.csv                # 1,861 deduplicated SKUs with COGS & margin rates
│   │   ├── dim_geography.csv               # 628 unique geographic fulfillment points
│   │   └── dim_customers.csv               # Base customer profiles & loyalty tiers
│   └── retail_loyalty.db                   # Production SQLite Star Schema data warehouse (3.7 MB)
├── sql/
│   ├── schema.sql                          # Cross-engine DDL (SQLite 3.x & PostgreSQL 12+)
│   └── kpi_queries.sql                     # Production views (Category, Region, Loyalty ROI, DOW, Month)
├── notebooks/
│   ├── 01_etl_pipeline.py                  # Cleansing, star schema load & loyalty ledger accounting
│   ├── 02_eda_and_rfm.py                   # Exploratory data analysis & 5-tier RFM customer scoring
│   └── 03_churn_and_mba.py                 # Scikit-learn churn models & mlxtend Apriori basket mining
├── powerbi/
│   ├── Smart Retail Loyalty Analytics.pbix # Production 3-page Power BI Dashboard
│   ├── PROJ file.pbip                      # Git-friendly Power BI Project file
│   ├── PROJ file.Report/                   # PBIR Report layout, visual definitions & theme
│   └── PROJ file.SemanticModel/            # Tabular semantic model & measure definitions
├── docs/
│   ├── 01_project_planning_and_management.md # DEPI Proposal, Gantt Timeline, Roles, Risks & KPIs
│   ├── 02_literature_review_and_evaluation.md# Benchmarks, Lecturer Review Template & Roadmap
│   ├── 03_requirements_gathering.md          # Stakeholders, User Stories, Functional & Non-Functional Reqs
│   ├── 04_system_analysis_and_design.md      # Use Case, DFD (L0/L1), Sequence, Activity, State, Class & Wireframes
│   ├── 05_testing_and_qa.md                  # Test Plan, 8 Test Cases, Pytest Log & Bug Reports
│   ├── 06_user_manual.md                     # Step-by-step Operator & Power BI User Guide
│   ├── architecture.md                       # Technical architecture & full Mermaid Star Schema ERD
│   ├── data_profile.md                       # Deep dataset inspection & date formatting analysis
│   ├── bi_measures_guide.md                  # Power BI DAX & Tableau measures guide (3-page dashboard)
│   └── Smart_Retail_Loyalty_Analytics_Full_Documentation.pdf # Unified DEPI Documentation PDF
├── tests/
│   └── test_pipeline_and_warehouse.py        # Automated pytest verification suite (8 checks)
├── presentation/
│   ├── Smart_Retail_Loyalty_Analytics_Presentation.pptx      # 10-Slide Executive Deck
│   └── Smart_Retail_Loyalty_Analytics_Presentation.pdf       # PDF Export of Executive Deck
├── infographic/
│   ├── Smart_Retail_Loyalty_Analytics_Infographic.png        # Official 16:9 (2560x1440) DEPI Roadmap
│   ├── Smart_Retail_Loyalty_Analytics_Infographic.pdf        # Single-Slide PDF Export
│   └── Smart_Retail_Loyalty_Analytics_Infographic.html       # Source Layout Template
├── .gitignore                                # Environment, database, and payload exclusions
├── requirements.txt                          # Core analytics & QA dependencies
└── README.md                                 # Project documentation
```

---

## Core Analytical Findings & Business Intelligence

### 1. RFM Behavioral Customer Segmentation

All 793 registered customers were segmented into 5 distinct behavioral cohorts using Quintile Scoring (Recency, Frequency, Monetary):

| Segment | Customers | % Share | Total Sales Volume | % Revenue | Avg Spend | Avg Orders | Avg Recency | Retained Net Profit | Net Margin % |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VIP** | 102 | 12.86% | \$540,221.78 | 23.89% | \$5,296.29 | 9.3 | 25.7 days | \$202,552.86 | 37.49% |
| **Loyal** | 332 | 41.87% | \$1,139,558.72 | 50.39% | \$3,432.41 | 7.5 | 103.7 days | \$421,939.47 | 37.03% |
| **Potential** | 142 | 17.91% | \$263,131.22 | 11.64% | \$1,853.04 | 4.0 | 44.2 days | \$102,003.63 | 38.77% |
| **At-Risk** | 97 | 12.23% | \$225,406.17 | 9.97% | \$2,323.77 | 5.4 | 296.1 days | \$83,068.25 | 36.85% |
| **Lost** | 120 | 15.13% | \$93,218.66 | 4.12% | \$776.82 | 3.4 | 386.1 days | \$35,385.76 | 37.96% |

- **Top Cohort Concentration:** VIP and Loyal customers (54.73% of accounts) generate **74.28% of total revenue** (\$1.68M) and **73.91% of net profit** (\$624.5k).
- **At-Risk Opportunity:** 97 historically valuable accounts with an average spend of \$2,323 are currently lapsing (average recency of ~296 days), representing **\$83.1k in immediate profit-at-risk**.

---

### 2. Machine Learning Customer Churn Prediction

Statistical churn was defined at `Recency_Days > 365` (derived from the empirical 85th percentile of inter-order purchasing intervals):

| Model | ROC-AUC | Accuracy | Precision | Recall | F1-Score | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Random Forest Classifier** | **0.8704** | **82.41%** | **41.18%** | **80.77%** | **0.5455** | **Production Champion** |
| **Logistic Regression** | 0.8595 | 70.85% | 27.14% | 73.08% | 0.3958 | Baseline Benchmark |

- **Risk Segmentation:**
  - **High Risk ($P \ge 0.60$):** 116 accounts (mean probability: 75.28%) representing **\$178.8k in past revenue** and **\$66.7k in net profit** requiring immediate retention outreach.
  - **Medium Risk ($0.30 \le P < 0.60$):** 241 accounts representing **\$414.7k in sales**.
  - **Low Risk ($P < 0.30$):** 436 accounts representing **\$1.67M in stable sales**.
- **Top Predictive Features:** `Order_Frequency` (16.78% importance), `Avg_Days_Between_Orders` (14.04%), `Tenure_Days` (9.36%), and `Total_Loyalty_Discounts` (9.11%).

---

### 3. Market Basket Analysis & Cross-Sell Bundling

Mined from 2,423 multi-item transactions using Apriori (`min_support=0.01`):

| Primary Item (Antecedent) | Cross-Sell Item (Consequent) | Support | Confidence | Lift Multiple | Cross-Sell Merchandising Strategy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Storage, Appliances** | **Binders** | 1.24% | **55.56%** | **1.49x** | Breakroom & storage setup: Auto-prompt high-margin binders at cart. |
| **Chairs, Phones** | **Art** | 1.03% | **28.74%** | **1.44x** | Executive office package: Pair communication hardware with office wall decor. |
| **Phones, Storage** | **Furnishings** | 1.53% | **32.46%** | **1.32x** | Workstation add-on: Bundle desk accessories and task lighting. |
| **Binders, Furnishings** | **Appliances** | 1.36% | **17.37%** | **1.25x** | Multi-department bundle: Package utility consumables with small office appliances. |

---

## Getting Started & Reproduction Guide

### 1. Environment Setup
```bash
# Navigate to project directory
cd Smart_Retail_Loyalty_Analytics

# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Windows PowerShell
# source .venv/bin/activate    # macOS / Linux

# Install dependencies
pip install -r requirements.txt
```

### 2. Execute End-to-End Analytics Pipeline
Run the modular pipeline scripts in sequence:

```bash
# 1. Run Data Cleansing, Star Schema ETL & Loyalty Ledger Accounting
python notebooks/01_etl_pipeline.py

# 2. Run Exploratory Data Analysis & RFM Customer Segmentation
python notebooks/02_eda_and_rfm.py

# 3. Train Churn ML Models & Mine Apriori Market Basket Bundles
python notebooks/03_churn_and_mba.py
```

### 3. Query the Relational Data Warehouse
Connect to `data/retail_loyalty.db` using SQLite CLI, DBeaver, or Python:

```sql
-- Query Category & Region Profitability View
SELECT * FROM vw_category_region_profitability ORDER BY Total_Sales DESC;

-- Query Loyalty Program ROI View
SELECT * FROM vw_loyalty_program_roi;

-- Query Day of Week Profitability Pattern
SELECT * FROM vw_profitability_by_day_of_week ORDER BY Day_Index;
```

---

## Technical Documentation & DEPI Deliverables Index

- **Unified Full Documentation (PDF):** [docs/Smart_Retail_Loyalty_Analytics_Full_Documentation.pdf](docs/Smart_Retail_Loyalty_Analytics_Full_Documentation.pdf)
- **Executive Presentation (PPTX & PDF):** [presentation/Smart_Retail_Loyalty_Analytics_Presentation.pptx](presentation/Smart_Retail_Loyalty_Analytics_Presentation.pptx) | [PDF](presentation/Smart_Retail_Loyalty_Analytics_Presentation.pdf)
- **DEPI 16:9 Roadmap Infographic (2560×1440):** [infographic/Smart_Retail_Loyalty_Analytics_Infographic.png](infographic/Smart_Retail_Loyalty_Analytics_Infographic.png) | [PDF](infographic/Smart_Retail_Loyalty_Analytics_Infographic.pdf)
- **DEPI Documentation Chapters:**
  - [01. Project Planning & Management (Proposal, Gantt, Risks, KPIs)](docs/01_project_planning_and_management.md)
  - [02. Literature Review & Lecturer Evaluation Template](docs/02_literature_review_and_evaluation.md)
  - [03. Requirements Gathering (Stakeholders, User Stories, FR/NFR)](docs/03_requirements_gathering.md)
  - [04. System Analysis & Design (UML, DFD L0/L1, Wireframes, Deployment)](docs/04_system_analysis_and_design.md)
  - [05. Testing & Quality Assurance (Test Cases, Pytest Log, Bug Reports)](docs/05_testing_and_qa.md)
  - [06. User & Operator Manual](docs/06_user_manual.md)
- **Technical Specs & SQL:**
  - Detailed Star Schema ERD & Architecture: [docs/architecture.md](docs/architecture.md)
  - Power BI DAX & Tableau Calculation Manual: [docs/bi_measures_guide.md](docs/bi_measures_guide.md)
  - Source Data Inspection & Date Profiling: [docs/data_profile.md](docs/data_profile.md)
  - Star Schema SQL DDL: [sql/schema.sql](sql/schema.sql)
  - Production KPI Views: [sql/kpi_queries.sql](sql/kpi_queries.sql)
  - Automated QA Suite: [tests/test_pipeline_and_warehouse.py](tests/test_pipeline_and_warehouse.py) (`pytest -v`)
