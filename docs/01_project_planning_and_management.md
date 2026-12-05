# 1. Project Planning & Management
## Smart Retail Loyalty & Profit Retention Analytics System

- **Program:** Digital Egypt Pioneers Initiative (DEPI)
- **Track:** Professional Data Analytics
- **Team Structure:** Individual Project (Solo Owner & Lead)
- **Project Member & Leader:** Malak Aly
- **Lecturer / Supervisor:** Waleed
- **Submission Milestone:** Final Presentation, Testing & Reports — 4 Dec 2026

---

## 1.1 Project Proposal (DEPI Official Template)

- **Project:** Smart Retail Loyalty & Profit Retention Analytics System
- **Objective:** Design and deliver an end-to-end retail analytics engineering, machine learning, and business intelligence solution that tracks Gross-to-Net profit margins after loyalty discount erosion, segments customers via RFM scoring, predicts churn risk before revenue loss occurs, and surfaces high-lift cross-sell product bundles in an interactive 3-page executive command center.
- **Description:** Retail organizations often fund loyalty discounts without measuring true net-profit return or early customer churn signals. Using 9,800 point-of-sale transaction line items (4,922 orders across 793 customers from 2015–2018), this system cleanses raw POS data, builds a 5-table Star Schema data warehouse (`Dim_Geography`, `Dim_Products`, `Dim_Customers`, `Fact_Orders`, `Fact_Loyalty_Transactions`) with a double-entry loyalty points ledger, executes RFM quintile clustering, trains and benchmarks Logistic Regression vs. Random Forest churn classifiers (achieving `0.8704` ROC-AUC), mines 52 Apriori cross-sell bundles (`mlxtend`), and serves insights through SQL analytical views and a 3-page Power BI dashboard.
- **Tools & Design:** Star Schema Dimensional Modeling (Kimball methodology), Mermaid ERD/DFD/UML Architecture Diagrams, Python Modular ETL & ML Pipelines, Cross-Engine SQL DDL & KPI Views, Microsoft Power BI (`.pbix` & Git-friendly `.pbip`/PBIR semantic model), Automated QA Verification (`pytest`).
- **Technologies to Use:** Python 3.12, Pandas, NumPy, Scikit-Learn, MLxtend (Apriori), SQLite 3.x (PostgreSQL 12+ compatible DDL), SQLAlchemy, Microsoft Power BI (DAX), Git & GitHub.

### Team Members & Responsibilities

| Member Name | Role | Assigned Responsibilities |
| :--- | :--- | :--- |
| **Malak Aly** | Project Lead & Solo Data Analyst / Analytics Engineer | End-to-end ownership: Project planning, requirements gathering, system analysis & Star Schema design, Python ETL & loyalty ledger simulation (`01_etl_pipeline.py`), EDA & RFM segmentation (`02_eda_and_rfm.py`), Churn ML & Apriori MBA (`03_churn_and_mba.py`), SQL DDL & KPI views (`schema.sql`, `kpi_queries.sql`), Power BI 3-page dashboard (`Smart Retail Loyalty Analytics.pbix`), QA testing, documentation, presentation, and infographic. |

### 4-Week Execution Sprint Breakdown (Template Alignment)

| Sprint Week | Tasks Description & Owner (`Malak Aly`) | Key Deliverables |
| :--- | :--- | :--- |
| **Week 1** | Raw data profiling (`superstore_sales.csv`), anomaly identification (date formatting `DD/MM/YYYY`, Burlington VT missing ZIP, duplicate SKU names), Project Proposal, and Star Schema design. | `docs/data_profile.md`, `sql/schema.sql`, Project Proposal & Planning docs |
| **Week 2** | Implement modular Python ETL (`01_etl_pipeline.py`), double-entry loyalty ledger simulation (`EARN`/`REDEEM`), SQLite data warehouse build (`retail_loyalty.db`), and production SQL KPI views (`kpi_queries.sql`). | `notebooks/01_etl_pipeline.py`, `sql/kpi_queries.sql`, `data/processed/*.csv` |
| **Week 3** | Conduct EDA, build 5-tier RFM segmentation (`02_eda_and_rfm.py`), train & evaluate Logistic Regression & Random Forest churn models, and run Apriori Market Basket Analysis (`03_churn_and_mba.py`). | `notebooks/02_eda_and_rfm.py`, `notebooks/03_churn_and_mba.py`, `dim_customers_rfm.csv`, `product_bundles.csv` |
| **Week 4** | Build 3-page Power BI Command Center (`.pbix` & `.pbip`), write DAX measures guide, execute automated `pytest` verification suite, finalize full DEPI documentation, presentation deck, and 16:9 DEPI infographic, and push to GitHub. | `powerbi/`, `tests/`, `docs/`, `presentation/`, `infographic/` |

---

## 1.2 Project Plan & DEPI Milestone Schedule

Aligned with the official **DEPI** schedule:

| DEPI Phase | Target Deadline | Status | Primary Deliverables |
| :--- | :--- | :--- | :--- |
| **Project Planning & Management** | **16 Oct 2026** | Completed | Proposal, Timeline/Gantt, Roles Matrix, Risk Plan, Success KPIs |
| **Literature Review** | **16 Oct 2026** | Completed | Analytical Benchmarks (RFM, Churn ML, MBA), Evaluation Template |
| **Requirements Gathering** | **16 Oct 2026** | Completed | Stakeholder Matrix, User Stories, Functional & Non-Functional Reqs |
| **System Analysis & Design** | **6 Nov 2026** | Completed | ERD, DFD (L0/L1), Use Case, Sequence, Activity, State, Class, Wireframes |
| **Implementation (Source Code & Execution)** | **30 Nov 2026** | Completed | ETL, EDA/RFM, Churn/MBA Scripts, SQL DW, 3-Page Power BI Report |
| **Final Presentation & Testing & Reports** | **4 Dec 2026** | Completed | Automated QA Suite, Bug Reports, User Manual, PPTX/PDF, 16:9 Infographic |

```mermaid
gantt
    title DEPI Graduation Project Timeline — Smart Retail Loyalty Analytics
    dateFormat  YYYY-MM-DD
    axisFormat  %d %b

    section Phase 1-3: Initiation & Planning
    Project Planning & Proposal       :done, p1, 2026-10-02, 2026-10-16
    Literature Review & Benchmarks    :done, p2, 2026-10-05, 2026-10-16
    Requirements Gathering            :done, p3, 2026-10-06, 2026-10-16

    section Phase 4: Analysis & Design
    Star Schema & UML/DFD Design      :done, p4, 2026-10-17, 2026-11-06
    BI Wireframes & DAX Spec          :done, p4b, 2026-10-25, 2026-11-06

    section Phase 5: Implementation
    ETL & SQLite Star Schema DW       :done, p5a, 2026-11-07, 2026-11-16
    EDA, RFM, Churn ML & Apriori MBA  :done, p5b, 2026-11-15, 2026-11-24
    Power BI 3-Page Command Center    :done, p5c, 2026-11-22, 2026-11-30

    section Phase 6-7: QA & Final Delivery
    Automated Testing & QA Reports    :done, p6, 2026-11-28, 2026-12-03
    Full Docs, PPTX & DEPI Infographic:done, p7, 2026-12-01, 2026-12-04
```

### Resource Allocation
- **Human Resource:** 100% allocated to `Malak Aly` (Data Engineering, Modeling, BI Visualization, QA, Documentation).
- **Compute & Software Stack:** Local Python 3.12 virtual environment (`.venv`), SQLite 3.x file-based relational data warehouse (`3.8 MB`), Microsoft Power BI Desktop, Git/GitHub version control.

---

## 1.3 Risk Assessment & Mitigation Plan

| Risk ID | Risk Description | Likelihood | Impact | Mitigation Strategy (Implemented) |
| :--- | :--- | :--- | :--- | :--- |
| **RSK-01** | **Silent Date Parsing Corruption:** US `MM/DD/YYYY` default parsing fails on `DD/MM/YYYY` dates where day > 12 (affecting 5,841 of 9,800 rows). | High | Critical | Enforced `pd.to_datetime(..., dayfirst=True)` in `01_etl_pipeline.py` and verified 0 `NaT` values across all 9,800 rows. |
| **RSK-02** | **Duplicate SKU Primary Key Failures:** 33 `Product_ID` values map to multiple `Product_Name` strings in raw POS exports. | High | High | Resolved canonical `Product_Name` via statistical mode per `Product_ID` before loading `Dim_Products`, enforcing 100% PK uniqueness (1,861 SKUs). |
| **RSK-03** | **Missing Geographic Postal Codes:** 11 orders in Burlington, VT have null `Postal_Code`, breaking surrogate key joins. | Medium | Medium | Imputed missing Burlington, VT values to `'05401'` and zero-padded all ZIP codes to 5-character `VARCHAR(10)` strings. |
| **RSK-04** | **ML Target Leakage in Churn Model:** Using `Recency_Days` or `Last_Order_Date` as input features when churn label is defined as `Recency_Days > 365`. | High | Critical | Explicitly excluded `Recency_Days` and `Last_Order_Date` from model features (`X`); trained strictly on behavioral frequency, spend, margin, tenure, inter-order cadence, and loyalty discounts. |
| **RSK-05** | **Loyalty Discount Margin Erosion:** Uncapped voucher redemptions could wipe out gross margins on low-margin sub-categories (e.g., Tables at 26% margin). | Medium | High | Enforced capped redemption rules (min 200 pts balance, min `$25` order, max 20% order cap, max 500 pts / `$25` voucher per order), preserving `37.36%` blended net margin. |
| **RSK-06** | **Single-Contributor Bus Factor:** Solo project delivery risks schedule slippage across 7 documentation and technical phases. | Medium | Medium | Modularized pipeline into 3 independent sequential scripts + automated `pytest` regression tests + Git-friendly `.pbip` tracking. |

---

## 1.4 Key Performance Indicators (Project Success Metrics)

### Technical & Operational KPIs
| KPI | Target | Achieved Result |
| :--- | :--- | :--- |
| **Data Ingestion Completeness** | 100% of 9,800 rows parsed with 0 nulls | **100.0%** (0 `NaT` dates, 0 null `Postal_Code`) |
| **Referential & Ledger Integrity** | 0 orphan FKs; 100% ledger balance match | **Passed** (5 tables, 7,524 ledger tx reconciled) |
| **End-to-End Pipeline Execution Time** | < 30 seconds full rebuild | **< 10 seconds** across ETL + RFM + ML/MBA |
| **Churn Model Discrimination (ROC-AUC)** | ≥ 0.80 ROC-AUC on holdout test set | **0.8704** (Random Forest) vs. 0.8595 (LogReg) |
| **High-Risk Churn Recall** | ≥ 75% recall on churned accounts | **80.77% Recall** (Random Forest) |

### Business & Analytical KPIs
| KPI | Measured Baseline | Business Meaning |
| :--- | :--- | :--- |
| **Retained Net Profit Margin** | **37.36%** (`$844,949.97`) | Net earnings after `$1.37M` COGS and `$46.3k` loyalty discounts |
| **Repeat Revenue Multiple** | **39.99x** (`$1,852,496.83` repeat sales) | Every `$1.00` in loyalty vouchers returned `$39.99` in repeat revenue |
| **Customer Retention Rate** | **68.35%** (542 active accounts) | Share of 793 customers active within the 365-day cadence |
| **Top Bundle Lift Multiple** | **1.49x** (`Storage + Appliances → Binders`) | 52 actionable cross-sell rules mined from 2,423 multi-item baskets |
