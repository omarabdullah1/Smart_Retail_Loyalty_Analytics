# 2. Literature Review, Benchmarks & Lecturer Evaluation
## Smart Retail Loyalty & Profit Retention Analytics System

- **Program:** Digital Egypt Pioneers Initiative (DEPI) — Track: `Professional Data Analytics`
- **Project Owner:** Malak Aly
- **Lecturer:** Waleed

---

## 2.1 Literature Review & Analytical Benchmarks

Retail loyalty analytics sits at the intersection of **dimensional data warehousing**, **behavioral customer segmentation**, **predictive churn modeling**, and **market basket association mining**. Below is the synthesis of industry methodologies evaluated and applied in this project.

| Analytical Domain | Literature / Industry Approach | Evaluated Alternatives | Selected Approach & Justification |
| :--- | :--- | :--- | :--- |
| **Data Warehousing** | Kimball Dimensional Star Schema separating atomic line-item facts from conformed dimensions (`Dim_Customers`, `Dim_Products`, `Dim_Geography`). | Flat denormalized CSV tables vs. Inmon 3NF normalized OLTP schema. | **Star Schema (`sql/schema.sql`)**: Enables sub-second BI slice-and-dice in Power BI/DAX while supporting double-entry ledger auditing via `Fact_Loyalty_Transactions`. |
| **Customer Segmentation** | RFM (Recency, Frequency, Monetary) Quintile Scoring (Hughes, 1994; Fader & Hardie). | K-Means clustering on scaled numeric metrics vs. rule-based RFM quintiles. | **Quintile RFM (1–5) + Business Rules**: Produces transparent, explainable cohorts (`VIP`, `Loyal`, `Potential`, `At-Risk`, `Lost`) directly actionable by CRM teams without black-box drift. |
| **Churn Prediction** | Supervised binary classification with empirical inter-order cadence threshold (`85th percentile = 365 days`) and strict anti-leakage feature engineering. | Heuristic inactivity cutoff only vs. Logistic Regression vs. Random Forest Classifier (`class_weight='balanced'`). | **Random Forest Champion (`0.8704` ROC-AUC, `80.77%` Recall)**: Outperforms Logistic Regression (`0.8595` ROC-AUC, `73.08%` Recall) on non-linear interactions between order cadence, tenure, and discount usage. |
| **Cross-Sell Bundling** | Market Basket Analysis via Apriori Algorithm (Agrawal & Srikant, 1994) evaluated by Support, Confidence, Lift, Leverage, and Conviction. | Collaborative filtering vs. FP-Growth / Apriori (`mlxtend`). | **Apriori (`min_support=0.01`, `lift >= 1.1`) + SKU Co-occurrence**: Transparent merchandising rules (`52` bundles) at both `Sub_Category` and `Product_Name` levels. |
| **Loyalty Accounting** | Double-entry points ledger tracking `EARN` and `REDEEM` events with capped liability exposure. | Flat percentage discounts applied uniformly to all orders. | **Ledger-backed Points (`1 pt/$1`, `100 pts = $5`, capped at 20% / `$25`)**: Controls margin erosion to `2.05%` of gross sales while generating `39.99x` repeat revenue return. |

---

## 2.2 Lecturer Review, Feedback & Evaluation (Template)

> **Note:** Section prepared as a structured evaluation template for Lecturer **Waleed** during project review and final discussion.

| Review Field | Details |
| :--- | :--- |
| **Project Title** | Smart Retail Loyalty & Profit Retention Analytics System |
| **DEPI Track** | Professional Data Analytics |
| **Trainee / Project Lead** | Malak Aly |
| **Lecturer / Evaluator** | Waleed |
| **Review Date** | ____ / ____ / 2026 |
| **Review Status** | [ ] Approved  [ ] Approved with Revisions  [ ] Pending Final Defense |

### Lecturer Feedback & Assessment Notes
- **Strengths Identified:**
  - _[To be completed by Lecturer Waleed]_
- **Technical & Analytical Observations:**
  - _[To be completed by Lecturer Waleed]_
- **Presentation & Documentation Remarks:**
  - _[To be completed by Lecturer Waleed]_

---

## 2.3 Suggested Improvements & Future Roadmap

Based on technical self-assessment of the current system architecture, the following enhancements are recommended for Phase 2 production expansion:

1. **Automated CRM & Retention Triggers:** Connect the `High Risk` watchlist (116 accounts, `$66.7k` profit at risk) to an automated email/SMS webhook or FastAPI microservice to trigger targeted retention vouchers before customers cross the 365-day threshold.
2. **PostgreSQL & Scheduled Orchestration:** Migrate `data/retail_loyalty.db` using the existing PostgreSQL-compatible `sql/schema.sql` to a cloud PostgreSQL instance with scheduled orchestration (e.g., Apache Airflow or GitHub Actions cron) for daily incremental POS ingestion.
3. **Time-Series Revenue & Liability Forecasting:** Add Prophet or SARIMAX forecasting modules to predict Q4 holiday inventory peaks and future loyalty points redemption liabilities.
4. **Uplift Modeling for Voucher Optimization:** Move from churn propensity to uplift modeling (identifying persuadable customers vs. "sure things") to reduce unnecessary loyalty discount cost on VIP orders.
5. **CI/CD Quality Gates:** Wire the `tests/` suite into GitHub Actions so every commit automatically validates ETL integrity, financial checksums, and ML metrics.

---

## 2.4 Final Grading Criteria Alignment

| Grading Pillar | Weight (Template) | Project Evidence & Repository Artifacts |
| :--- | :--- | :--- |
| **Documentation** | ___ % | [docs/01_project_planning_and_management.md](01_project_planning_and_management.md), [docs/02_literature_review_and_evaluation.md](02_literature_review_and_evaluation.md), [docs/03_requirements_gathering.md](03_requirements_gathering.md), [docs/04_system_analysis_and_design.md](04_system_analysis_and_design.md), [docs/06_user_manual.md](06_user_manual.md), [docs/architecture.md](architecture.md), [docs/data_profile.md](data_profile.md), [docs/bi_measures_guide.md](bi_measures_guide.md) |
| **Implementation** | ___ % | [notebooks/01_etl_pipeline.py](../notebooks/01_etl_pipeline.py), [notebooks/02_eda_and_rfm.py](../notebooks/02_eda_and_rfm.py), [notebooks/03_churn_and_mba.py](../notebooks/03_churn_and_mba.py), [sql/schema.sql](../sql/schema.sql), [sql/kpi_queries.sql](../sql/kpi_queries.sql), [powerbi/Smart Retail Loyalty Analytics.pbix](../powerbi/Smart%20Retail%20Loyalty%20Analytics.pbix) |
| **Testing & QA** | ___ % | [tests/test_pipeline_and_warehouse.py](../tests/test_pipeline_and_warehouse.py), [docs/05_testing_and_qa.md](05_testing_and_qa.md) |
| **Presentation & Infographic** | ___ % | `presentation/Smart_Retail_Loyalty_Analytics_Presentation.pptx` (& `.pdf`), `infographic/Smart_Retail_Loyalty_Analytics_Infographic.png` (2560×1440 DEPI template) |
