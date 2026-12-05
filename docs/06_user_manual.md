# 6. User & Operator Manual
## Smart Retail Loyalty & Profit Retention Analytics System

- **Program:** Digital Egypt Pioneers Initiative (DEPI) — Track: `Professional Data Analytics`
- **Project Owner:** Malak Aly

---

## 6.1 System Prerequisites

- **Operating System:** Windows 10/11, macOS, or Linux
- **Python:** Python 3.10+ (verified on **Python 3.12.10**)
- **BI Viewer (Optional for Dashboard Interaction):** Microsoft Power BI Desktop (Windows) to open `powerbi/Smart Retail Loyalty Analytics.pbix` or `powerbi/PROJ file.pbip`
- **SQL Client (Optional):** SQLite CLI, DBeaver, or Python `sqlite3` to query `data/retail_loyalty.db`

---

## 6.2 Installation & Environment Setup

1. **Clone or open the repository directory:**
   ```bash
   git clone https://github.com/omarabdullah1/Smart_Retail_Loyalty_Analytics.git
   cd Smart_Retail_Loyalty_Analytics
   ```
2. **Create and activate a Python virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(On macOS/Linux: `source .venv/bin/activate`)*
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## 6.3 Running the End-to-End Analytics Pipeline

Execute the three modular scripts in exact numerical order (Stage 1 builds the database, Stage 2 adds RFM columns, Stage 3 adds Churn ML scores and Market Basket bundles):

1. **Stage 1 — ETL, Cleansing & Loyalty Ledger Simulation:**
   ```bash
   python notebooks/01_etl_pipeline.py
   ```
   - Reads `data/raw/superstore_sales.csv`.
   - Creates `data/retail_loyalty.db` using `sql/schema.sql`.
   - Exports initial CSVs (`dim_geography.csv`, `dim_products.csv`, `dim_customers.csv`, `fact_orders.csv`, `fact_loyalty_transactions.csv`) into `data/processed/`.
2. **Stage 2 — Exploratory Data Analysis & RFM Segmentation:**
   ```bash
   python notebooks/02_eda_and_rfm.py
   ```
   - Prints repeat-order behavior, margin erosion, and annual growth tables.
   - Scores 793 customers into `VIP`, `Loyal`, `Potential`, `At-Risk`, and `Lost`.
   - Exports `data/processed/dim_customers_rfm.csv` and enriches `Dim_Customers` in SQLite.
3. **Stage 3 — Churn ML Prediction & Apriori Market Basket Analysis:**
   ```bash
   python notebooks/03_churn_and_mba.py
   ```
   - Benchmarks Logistic Regression vs. Random Forest Classifier (`0.8704` ROC-AUC).
   - Appends `churn_probability` and `risk_level` (`Low Risk`, `Medium Risk`, `High Risk`) to `dim_customers_rfm.csv` and SQLite.
   - Mines 52 cross-sell bundles into `data/processed/product_bundles.csv`.

---

## 6.4 Querying the SQLite Data Warehouse

To apply the production views and run executive SQL reports:
```bash
python -c "import sqlite3; conn=sqlite3.connect('data/retail_loyalty.db'); print(conn.execute('SELECT * FROM vw_loyalty_program_roi').fetchall())"
```
Or open `data/retail_loyalty.db` in DBeaver and execute `sql/kpi_queries.sql` to inspect:
- `vw_category_region_profitability`
- `vw_loyalty_program_roi`
- `vw_profitability_by_day_of_week`
- `vw_profitability_by_month`

---

## 6.5 Using the Power BI Executive Command Center

1. Open [Smart Retail Loyalty Analytics.pbix](file:///d:/WORKSPACE/Omar/Workspace/Smart_Retail_Loyalty_Analytics/powerbi/Smart%20Retail%20Loyalty%20Analytics.pbix) (or `powerbi/PROJ file.pbip`) in **Microsoft Power BI Desktop**.
2. If prompted for data source paths after moving folders, update the CSV folder parameter/source in **Transform Data → Data Source Settings** to point to your local `data/processed/` directory, then click **Refresh**.
3. Navigate across the 3 pages:
   - **Page 1 (`Executive Profit Overview`):** Monitor Total Sales (`$2.26M`), Net Profit (`$844.9k`), Net Margin (`37.36%`), Loyalty Discount Cost (`$46.3k`), Retention Rate (`68.35%`), category/sub-category profitability, and monthly trends.
   - **Page 2 (`Customer Loyalty & RFM`):** Inspect Repeat Sales (`$1.85M`), Loyalty ROI (`39.99x`), RFM scatter clustering (`Recency` vs. `Frequency`), and Loyalty Tier economics (`Platinum`–`Bronze`).
   - **Page 3 (`Churn & Cross-Sell Bundles`):** Filter the CRM Watchlist by `High Risk` (116 accounts, `$66.7k` profit at risk) and browse Apriori cross-sell bundles sorted by Lift (`1.49x` top bundle).

---

## 6.6 Running Automated QA Tests

Verify data quality, Star Schema integrity, financial checksums, and ML/MBA outputs at any time:
```bash
pytest -v
```

---

## 6.7 Troubleshooting

| Issue | Likely Cause | Resolution |
| :--- | :--- | :--- |
| `FileNotFoundError: Database not found` | Running `02_eda_and_rfm.py` or `03_churn_and_mba.py` before Stage 1. | Run `python notebooks/01_etl_pipeline.py` first. |
| Power BI refresh path error | `.pbix` references original local folder path. | In Power BI Desktop, go to **Home → Transform data → Data source settings** and point to `<repo>/data/processed/`. |
| `ModuleNotFoundError` | Virtual environment not activated. | Run `.\.venv\Scripts\Activate.ps1` and `pip install -r requirements.txt`. |
