# 3. Requirements Gathering
## Smart Retail Loyalty & Profit Retention Analytics System

- **Program:** Digital Egypt Pioneers Initiative (DEPI) — Track: `Professional Data Analytics`
- **Project Owner:** Malak Aly
- **Target Completion Date (DEPI):** 16 Oct 2026

---

## 3.1 Stakeholder Analysis

| Stakeholder | Role / Persona | Primary Needs & Pain Points | System Value Delivered |
| :--- | :--- | :--- | :--- |
| **Executive Leadership (CFO / CCO)** | Financial & Commercial Decision Makers | Visibility into true bottom-line net profit after loyalty discounts, regional margin erosion, and repeat revenue ROI. | **Page 1 (Executive Profit Overview):** `$2.26M` sales → `$844.9k` net profit (`37.36%`), discount cost (`2.05%`), regional & category margins. |
| **CRM & Retention Operations** | Customer Lifecycle & Loyalty Managers | Identify high-value customers silently slipping into churn before they disappear; track active loyalty points liability. | **Page 2 (Customer Loyalty & RFM)** & **Page 3 (Churn Watchlist):** 5 RFM segments, `116` High-Risk accounts (`$66.7k` profit at risk), points ledger balance (`2.04M pts`). |
| **Merchandising & Category Planners** | Inventory & Bundle Strategists | Increase average order value (`$459.48` baseline) via data-backed cross-sell bundles rather than blind discounting. | **Page 3 (Cross-Sell Bundles):** `52` Apriori & SKU bundles ranked by Lift (up to `1.49x` for `Storage + Appliances → Binders`). |
| **Data Analyst / Analytics Engineer** | System Maintainer (`Malak Aly`) | Clean, reproducible Star Schema warehouse free of date parsing errors, null ZIPs, and duplicate SKU keys. | Modular 3-stage Python pipeline (`01` → `02` → `03`), SQLite DW, cross-engine SQL DDL/views, automated `pytest` checks. |
| **DEPI Evaluator / Lecturer** | Academic & Industry Reviewer (`Waleed`) | Complete traceability from requirements and architecture to verified code, tests, documentation, slides, and infographic. | Full DEPI documentation package, reproducible codebase, presentation deck, and 16:9 DEPI roadmap infographic. |

---

## 3.2 User Stories & Use Cases

| Story ID | Persona | User Story | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **US-01** | Data Engineer | *As a Data Engineer*, I want to ingest raw POS transactions and normalize dates, postal codes, and duplicate SKU names into a Star Schema warehouse so downstream analytics never fail on dirty data. | All 9,800 rows load with `0` null dates, `0` null postal codes (`05401` imputed), and `1,861` unique `Product_ID`s. |
| **US-02** | CFO / Finance Lead | *As a CFO*, I want to separate Gross Profit from Net Profit by deducting loyalty voucher costs per line item so I can verify whether the loyalty program creates net positive return. | `vw_loyalty_program_roi` confirms `39.99x` repeat revenue return (`$1.85M` repeat sales on `$46.3k` discount cost). |
| **US-03** | CRM Manager | *As a CRM Manager*, I want customers segmented by RFM quintiles (`VIP`, `Loyal`, `Potential`, `At-Risk`, `Lost`) so I can tailor retention vs. upsell campaigns. | All `793` customers assigned deterministic `R/F/M` scores (`1–5`) and 5 behavioral cohorts exported to `dim_customers_rfm.csv`. |
| **US-04** | Retention Lead | *As a Retention Specialist*, I want an ML-predicted `churn_probability` and `risk_level` for every customer so I can prioritize outreach on high-value at-risk accounts. | Random Forest scores all `793` accounts (`ROC-AUC = 0.8704`) and flags `116` High-Risk accounts (`P >= 0.60`). |
| **US-05** | Merchandising Lead | *As a Merchandising Planner*, I want Apriori association rules across sub-categories and SKUs so I can design high-converting product bundles. | `product_bundles.csv` contains `52` rules (`32` Sub-Category with `lift >= 1.1` + `20` top Product pairs). |
| **US-06** | Executive User | *As an Executive*, I want an interactive 3-page Power BI dashboard with slicers for Region, Segment, Category, Loyalty Tier, and Risk Level so I can drill into profitability and churn without writing SQL. | Power BI `.pbix`/`.pbip` renders 3 interactive pages with zero broken visuals or measure errors. |

---

## 3.3 Functional Requirements

| Req ID | Category | Requirement Description | Implementation Reference |
| :--- | :--- | :--- | :--- |
| **FR-01** | Data Ingestion & Cleansing | Parse `DD/MM/YYYY` dates (`dayfirst=True`), impute missing Burlington VT `Postal_Code` (`05401`), and resolve 33 multi-name `Product_ID`s using mode frequency. | `notebooks/01_etl_pipeline.py` |
| **FR-02** | Financial & Loyalty Ledger | Compute line-level `COGS` (from 17 sub-category ratios), `Gross_Profit`, double-entry `EARN`/`REDEEM` ledger (`1 pt/$1`, `100 pts=$5`, 20%/`$25` cap), proportional discount allocation, and `Net_Profit`. | `notebooks/01_etl_pipeline.py` |
| **FR-03** | Relational Star Schema DW | Persist `Dim_Geography`, `Dim_Products`, `Dim_Customers`, `Fact_Orders`, and `Fact_Loyalty_Transactions` in SQLite 3.x with foreign keys and B-Tree indexes. | `sql/schema.sql`, `data/retail_loyalty.db` |
| **FR-04** | Production SQL KPI Views | Provide 4 reusable SQL views: category/region profitability, loyalty program ROI, day-of-week margins, and monthly seasonality. | `sql/kpi_queries.sql` |
| **FR-05** | EDA & RFM Segmentation | Compute repeat-order buckets, tier margin erosion, YoY growth, and quintile RFM scores mapping 793 customers into 5 segments; enrich SQLite and CSV. | `notebooks/02_eda_and_rfm.py` |
| **FR-06** | Predictive Churn Modeling | Define churn empirically (`Recency_Days > 365`, 85th percentile inter-order gap), benchmark Logistic Regression vs. Random Forest without target leakage, and classify Low/Medium/High risk. | `notebooks/03_churn_and_mba.py` |
| **FR-07** | Market Basket Analysis | Mine multi-item baskets (2,423 orders) using Apriori (`min_support=0.01`, `lift >= 1.1`) and top-20 SKU pair co-occurrences; export `product_bundles.csv`. | `notebooks/03_churn_and_mba.py` |
| **FR-08** | BI Serving & Dashboards | Deliver a 3-page Power BI report (`page_executive_profit`, `page_customer_loyalty`, `page_churn_bundles`) backed by DAX measures and exported CSVs. | `powerbi/`, `docs/bi_measures_guide.md` |

---

## 3.4 Non-Functional Requirements

| Req ID | Quality Attribute | Criterion / Target | Verification Method |
| :--- | :--- | :--- | :--- |
| **NFR-01** | **Data Integrity & Accuracy** | Exact financial reconciliation (`SUM(Sales) - SUM(COGS) - SUM(Loyalty_Discount_Cost) == SUM(Net_Profit)`) and ledger balance equality (`SUM(Points) == Current_Points_Balance`). | Automated `pytest` checksum assertions (`tests/`) |
| **NFR-02** | **Performance** | Full 3-stage pipeline rebuild completes in `< 30 seconds` on standard developer hardware; indexed SQL views execute in `< 100 ms`. | Pipeline execution timing & B-Tree indexes (`schema.sql`) |
| **NFR-03** | **Reproducibility** | Deterministic ML outcomes (`random_state=42`), pinned dependency list (`requirements.txt`), and clean rebuild from `data/raw/superstore_sales.csv`. | Re-running `01` → `02` → `03` produces identical DB/CSV outputs |
| **NFR-04** | **Portability** | Cross-engine SQL DDL compatible with both **SQLite 3.x** and **PostgreSQL 12+**; Power BI tracked in Git-friendly **PBIP/TMDL** text format alongside `.pbix`. | `sql/schema.sql`, `powerbi/PROJ file.pbip` |
| **NFR-05** | **Maintainability** | Modular single-responsibility Python functions with docstrings, clear constants (`COGS_RATIOS`, `CHURN_THRESHOLD_DAYS`), and zero hardcoded absolute paths. | Code review using `Path(__file__).resolve().parent.parent` |
| **NFR-06** | **Usability & Accessibility** | High-contrast Power BI palette (Navy/Emerald/Indigo/Amber/Rose on `#F8FAFC`), clear slicer labeling, and KPI card formatting (`$#,##0.00`, `0.00%`). | `docs/bi_measures_guide.md` & Power BI theme JSON |
