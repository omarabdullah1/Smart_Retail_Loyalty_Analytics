# 5. Testing & Quality Assurance
## Smart Retail Loyalty & Profit Retention Analytics System

- **Program:** Digital Egypt Pioneers Initiative (DEPI) — Track: `Professional Data Analytics`
- **Project Owner:** Malak Aly
- **Target Completion Date (DEPI):** 4 Dec 2026

---

## 5.1 Test Plan & Strategy

### Testing Pyramid Scope
1. **Unit & Data Quality Tests:** Validate raw CSV schema (`9,800 × 18`), `windows-1252` fallback encoding, `DD/MM/YYYY` date parsing (`0 NaT`), `Ship_Date >= Order_Date` invariant, and Burlington VT `Postal_Code` (`05401`) imputation.
2. **Integration & Data Warehouse Tests:** Verify SQLite Star Schema table counts (`628` geography, `1,861` products, `793` customers, `9,800` orders, `7,524` loyalty transactions), foreign key consistency, financial checksum reconciliation, double-entry ledger balance equality, and execution of all 4 SQL KPI views.
3. **Analytical & ML Output Tests:** Validate RFM segment assignment across all 5 cohorts, quintile score bounds (`1..5`), churn probability bounds (`[0.0, 1.0]`), High-Risk cohort count (`116`), and Apriori bundle rules (`52` rows, `lift >= 1.1`).
4. **BI User Acceptance Testing (UAT):** Confirm Power BI `.pbix` / `.pbip` renders all 3 report pages (`page_executive_profit`, `page_customer_loyalty`, `page_churn_bundles`) with zero broken DAX measures.

---

## 5.2 Test Cases Matrix

| Test ID | Test Scenario | Target Module / Artifact | Expected Outcome | Status |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Raw POS ingestion & shape check | `data/raw/superstore_sales.csv` | Loads `9,800` rows × `18` columns using UTF-8 / `windows-1252` fallback. | **PASS** |
| **TC-02** | Date parsing & ZIP imputation | `01_etl_pipeline.py` (`load_and_clean_raw_data`) | `0` null dates, `Ship_Date >= Order_Date`, `0` null `Postal_Code` (`05401` imputed). | **PASS** |
| **TC-03** | Star Schema table cardinality | `data/retail_loyalty.db` | `Dim_Geography` (628), `Dim_Products` (1,861), `Dim_Customers` (793), `Fact_Orders` (9,800), `Fact_Loyalty_Transactions` (7,524). | **PASS** |
| **TC-04** | Financial checksum reconciliation | `Fact_Orders` | `Sales = $2,261,536.55`, `COGS = $1,370,266.57`, `Gross = $891,269.98`, `Discounts = $46,320.01`, `Net = $844,949.97`. | **PASS** |
| **TC-05** | Double-entry loyalty ledger audit | `Dim_Customers` vs. `Fact_Loyalty_Transactions` | `Current_Points_Balance == SUM(Points)` and `>= 0` for all 793 customers. | **PASS** |
| **TC-06** | SQL analytical views execution | `sql/kpi_queries.sql` | All 4 views (`vw_category_region_profitability`, `vw_loyalty_program_roi`, `vw_profitability_by_day_of_week`, `vw_profitability_by_month`) return non-empty results. | **PASS** |
| **TC-07** | RFM & Churn ML CSV integrity | `data/processed/dim_customers_rfm.csv` | 793 rows, 5 RFM segments, `R/F/M` in `1..5`, `churn_probability` in `[0,1]`, `116` High-Risk accounts. | **PASS** |
| **TC-08** | Apriori Market Basket rules | `data/processed/product_bundles.csv` | 52 rules (`32` Sub-Category with `Lift >= 1.1`, max lift `1.49x`, + `20` Product pairs). | **PASS** |

---

## 5.3 Automated Testing Suite & Execution Log

- **Test Script:** [tests/test_pipeline_and_warehouse.py](../tests/test_pipeline_and_warehouse.py)
- **Command Executed:** `pytest -v`
- **Observed Result:**
  ```text
  ============================= test session starts =============================
  platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
  collected 8 items

  tests/test_pipeline_and_warehouse.py::test_raw_dataset_exists_and_shape PASSED [ 12%]
  tests/test_pipeline_and_warehouse.py::test_etl_date_parsing_and_postal_imputation PASSED [ 25%]
  tests/test_pipeline_and_warehouse.py::test_star_schema_table_counts_and_pks PASSED [ 37%]
  tests/test_pipeline_and_warehouse.py::test_financial_checksum_reconciliation PASSED [ 50%]
  tests/test_pipeline_and_warehouse.py::test_double_entry_loyalty_ledger_balance PASSED [ 62%]
  tests/test_pipeline_and_warehouse.py::test_production_sql_views_return_data PASSED [ 75%]
  tests/test_pipeline_and_warehouse.py::test_rfm_and_churn_csv_integrity PASSED [ 87%]
  tests/test_pipeline_and_warehouse.py::test_market_basket_bundles_integrity PASSED [100%]

  ============================== 8 passed in 1.74s ==============================
  ```

---

## 5.4 Bug & Data Anomaly Reports

| Bug ID | Severity | Issue Identified | Root Cause | Resolution & Verification |
| :--- | :--- | :--- | :--- | :--- |
| **BUG-01** | High | `Order_Date` and `Ship_Date` failed US `MM/DD/YYYY` parsing on 5,841 rows. | Source POS CSV stores dates in `DD/MM/YYYY` format. | Enforced `pd.to_datetime(..., dayfirst=True)` in `01_etl_pipeline.py`; verified `0 NaT` via `TC-02`. |
| **BUG-02** | Medium | 11 orders had null `Postal_Code` values (`0.11%` of dataset). | Missing ZIP codes exclusively for `City == 'Burlington'`, `State == 'Vermont'` (`05401` truncated). | Imputed `Postal_Code = 5401` and zero-padded to `'05401'`; verified 0 nulls via `TC-02`. |
| **BUG-03** | High | 33 `Product_ID` values had multiple distinct `Product_Name` strings, causing PK violations on `Dim_Products`. | Upstream catalog renames across 2015–2018. | Resolved canonical `Product_Name` by statistical mode per `Product_ID`; verified 1,861 unique PKs via `TC-03`. |
| **BUG-04** | Medium | `UnicodeDecodeError` when reading `superstore_sales.csv` with default strict UTF-8 decoder. | Source CSV contains `windows-1252` byte `0xf6` in product text. | Implemented UTF-8 with `windows-1252` fallback in `01_etl_pipeline.py` and `tests/test_pipeline_and_warehouse.py`; verified via `TC-01`. |
| **BUG-05** | Critical (Design) | Potential ML target leakage if `Recency_Days` is included in churn features (`Is_Churned = Recency_Days > 365`). | Direct mathematical overlap between target definition and recency feature. | Excluded `Recency_Days` and `Last_Order_Date` from model feature matrix `X` in `03_churn_and_mba.py`. |
