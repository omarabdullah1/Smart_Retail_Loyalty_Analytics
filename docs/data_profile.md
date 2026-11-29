# Data Profiling Report: Superstore Sales Dataset

- **Source File:** `data/raw/superstore_sales.csv`
- **File Size:** ~2.03 MB (2,124,717 bytes)
- **Dataset Dimensions:** 9,800 rows × 18 columns
- **Analytical Grain:** One record per product line item per order (`Row_ID`)
- **Total Revenue:** \$2,261,536.78
- **Date Range:** 2015-01-03 to 2018-12-30 (Order Date) | 2015-01-07 to 2019-01-05 (Ship Date)

---

## 1. Column Catalog & Schema Inspection

| Column Name | Inferred Dtype | Null Count | Null % | Unique Values | Sample Value | Description |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `Row_ID` | `int64` | 0 | 0.00% | 9,800 | `1` | Surrogate sequence primary key for each line item |
| `Order_ID` | `object` (string) | 0 | 0.00% | 4,922 | `CA-2017-152156` | Unique transaction identifier |
| `Order_Date` | `object` (string) | 0 | 0.00% | 1,230 | `8/11/2017` | Date transaction was executed (`DD/MM/YYYY`) |
| `Ship_Date` | `object` (string) | 0 | 0.00% | 1,326 | `11/11/2017` | Date shipment left distribution center (`DD/MM/YYYY`) |
| `Ship_Mode` | `object` (string) | 0 | 0.00% | 4 | `Second Class` | Logistics class (`Standard Class`, `Second Class`, `First Class`, `Same Day`) |
| `Customer_ID` | `object` (string) | 0 | 0.00% | 793 | `CG-12520` | Unique customer alphanumeric code |
| `Customer_Name` | `object` (string) | 0 | 0.00% | 793 | `Claire Gute` | Customer full name |
| `Segment` | `object` (string) | 0 | 0.00% | 3 | `Consumer` | Customer classification (`Consumer`, `Corporate`, `Home Office`) |
| `Country` | `object` (string) | 0 | 0.00% | 1 | `United States` | Sovereign state (homogeneous) |
| `City` | `object` (string) | 0 | 0.00% | 529 | `Henderson` | Delivery destination city |
| `State` | `object` (string) | 0 | 0.00% | 49 | `Kentucky` | Delivery destination state |
| `Postal_Code` | `float64` | 11 | 0.11% | 630 | `42420.0` | 5-digit US Postal Code |
| `Region` | `object` (string) | 0 | 0.00% | 4 | `South` | Commercial sales territory (`West`, `East`, `Central`, `South`) |
| `Product_ID` | `object` (string) | 0 | 0.00% | 1,861 | `FUR-BO-10001798` | Unique SKU identifier |
| `Category` | `object` (string) | 0 | 0.00% | 3 | `Furniture` | Broad merchandise department |
| `Sub_Category` | `object` (string) | 0 | 0.00% | 17 | `Bookcases` | Granular product taxonomy |
| `Product_Name` | `object` (string) | 0 | 0.00% | 1,849 | `Bush Somerset Bookcase` | Catalog description |
| `Sales` | `float64` | 0 | 0.00% | 5,757 | `261.96` | Line item transaction revenue |

---

## 2. Date Format & Integrity Analysis

```mermaid
flowchart LR
    A["Raw Date Strings<br/>(e.g., '16/06/2017', '8/11/2017')"] --> B{"Parser Setting"}
    B -->|"dayfirst=False (US standard MM/DD/YYYY)"| C["FAILED<br/>5,841 records coerce to NaT"]
    B -->|"dayfirst=True (British/International DD/MM/YYYY)"| D["SUCCESS<br/>0 nulls | 100% parsed"]
```

### Date Parsing Verification
- Both `Order_Date` and `Ship_Date` strings use **`DD/MM/YYYY`** (or unpadded `D/M/YYYY`) formatting.
- Parsing with `dayfirst=False` (standard US `MM/DD/YYYY`) fails on **5,841 rows** where the day token exceeds 12 (e.g., `16/06/2017`, `18/10/2016`, `14/06/2015`).
- Parsing with `dayfirst=True` achieves a **100.0% clean parse rate (0 NaT values)** across all 9,800 records.

### Temporal Bounds & Fulfillment Lead Times
- **Order Date Range:** `2015-01-03` to `2018-12-30` (~4.0 calendar years)
- **Ship Date Range:** `2015-01-07` to `2019-01-05`
- **Lead Time (Fulfillment Duration):**
  - Minimum: `0 days` (Same Day shipping)
  - 25th Percentile: `3 days`
  - Median (50th Percentile): `4 days`
  - 75th Percentile: `5 days`
  - Maximum: `7 days`
  - Mean: `3.96 days` (Standard deviation: `1.75 days`)
  - No negative lead times detected (`Ship_Date >= Order_Date` holds for 100% of rows).

---

## 3. Missing Value & Anomaly Analysis

### Identified Nulls
- `Postal_Code` is the **only column with missing values**: **11 rows (0.11%)**.
- Every other column in the dataset (17 of 18) has **0 missing values (100% completeness)**.

### Root Cause Diagnosis: `Postal_Code`
All 11 missing values occur exclusively under a single geographic entity:
- **Country:** `United States`
- **Region:** `East`
- **State:** `Vermont`
- **City:** `Burlington`

```python
# Missing Postal_Code distribution
missing_postal = df[df['Postal_Code'].isnull()]
# Returns: 11 rows, 100% located in Burlington, Vermont
```

**Remediation in ETL Pipeline:**
Burlington, VT standard postal codes are `05401` and `05408`. The leading zero caused truncation or deletion in upstream CSV exports. In the ETL ingestion step, impute missing values for `City == 'Burlington'` and `State == 'Vermont'` with `'05401'`.

---

## 4. Entity Cardinality & Dimensional Metrics

| Entity | Field | Unique Count | Average Line Items / Entity | Max Observed per Entity |
| :--- | :--- | :--- | :--- | :--- |
| **Customers** | `Customer_ID` | **793** | 12.36 items / customer | 35 items (`WB-21850`) |
| **Orders** | `Order_ID` | **4,922** | 1.99 items / order | 14 items (`CA-2018-100111`) |
| **Products** | `Product_ID` | **1,861** | 5.27 sales / product | 19 sales (`KI-10002359`) |
| **Product Names** | `Product_Name` | **1,849** | N/A | 12 products share duplicate names with varied SKUs |

---

## 5. Segment & Category Distributions

### Customer Segments

| Segment | Line Items | % of Volume | Unique Customers | Total Sales | % of Sales | Avg Sale / Item |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Consumer** | 5,101 | 52.05% | 409 | \$1,148,060.54 | 50.77% | \$225.07 |
| **Corporate** | 2,953 | 30.13% | 236 | \$688,494.07 | 30.44% | \$233.15 |
| **Home Office** | 1,746 | 17.82% | 148 | \$424,982.17 | 18.79% | \$243.40 |

### Product Categories

| Category | Line Items | Unique SKUs | Total Revenue | Revenue Share | Avg Price / Item |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Technology** | 1,813 | 404 | \$827,455.87 | 36.59% | \$456.40 |
| **Furniture** | 2,078 | 375 | \$728,658.58 | 32.22% | \$350.65 |
| **Office Supplies** | 5,909 | 1,082 | \$705,422.33 | 31.19% | \$119.38 |

### Regional Breakdown

| Region | Order Count | Line Item Count | Total Revenue | Top Sub-Category by Sales |
| :--- | :--- | :--- | :--- | :--- |
| **West** | 1,587 | 3,140 | \$710,219.68 | Chairs (\$100,059.34) |
| **East** | 1,369 | 2,785 | \$669,518.73 | Phones (\$100,614.98) |
| **Central** | 1,156 | 2,277 | \$492,646.91 | Phones (\$72,403.28) |
| **South** | 810 | 1,598 | \$389,151.46 | Machines (\$53,890.96) |

---

## 6. Numerical Distribution of Sales

- **Count:** 9,800 records
- **Mean:** \$230.77
- **Standard Deviation:** \$626.65 (High variance indicating long-tail distribution)
- **Minimum:** \$0.444
- **25th Percentile:** \$17.25
- **Median (50th Percentile):** \$54.49
- **75th Percentile:** \$210.61
- **Maximum:** \$22,638.48 (High-value enterprise technology hardware)

---

## 7. Recommendations for Downstream Data Pipeline

1. **Date Transformation Rule:**
   - Ingest `Order_Date` and `Ship_Date` strictly using `format='%d/%m/%Y'` or `pd.to_datetime(col, dayfirst=True)` to prevent 5,800+ parsing failures.
2. **Missing Value Imputation:**
   - Replace the 11 missing `Postal_Code` records where `City == 'Burlington'` and `State == 'Vermont'` with `'05401'`. Store postal codes as formatted strings (`VARCHAR(10)`) rather than floating point numbers to preserve leading zeroes.
3. **Star Schema Normalization:**
   - Decompose the flat 18-column table into:
     - `Dim_Customer` (`Customer_ID`, `Customer_Name`, `Segment`, `City`, `State`, `Postal_Code`, `Region`, `Country`)
     - `Dim_Product` (`Product_ID`, `Product_Name`, `Category`, `Sub_Category`)
     - `Dim_Date` (Generated calendar table keyed on `Date_ID`)
     - `Fact_Sales` (`Row_ID`, `Order_ID`, `Customer_ID`, `Product_ID`, `Order_Date`, `Ship_Date`, `Ship_Mode`, `Sales`)
4. **RFM & Retention Modeling Readiness:**
   - With 793 customers spanning 4 years of repeat purchase history (averaging ~12.4 line items and ~6.2 orders per customer), the dataset provides strong Recency, Frequency, and Monetary signal for customer tiering and churn risk analysis.
