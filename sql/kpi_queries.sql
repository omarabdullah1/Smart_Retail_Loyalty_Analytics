-- ============================================================================
-- Smart Retail Loyalty & Profit Retention Analytics System
-- Production KPI Views & Analytical Queries
-- Engine: SQLite 3.x & PostgreSQL Compatible ANSI SQL
-- Database Target: data/retail_loyalty.db
-- ============================================================================

-- ============================================================================
-- 1. KPI SET 1: Category & Region Financial Profitability
-- ============================================================================

-- View: Performance by Product Category and Geographic Region
CREATE VIEW IF NOT EXISTS vw_category_region_profitability AS
SELECT 
    dp.Category,
    dg.Region,
    COUNT(DISTINCT fo.Order_ID) AS Order_Volume,
    COUNT(fo.Row_ID) AS Line_Item_Count,
    ROUND(SUM(fo.Sales), 2) AS Total_Sales,
    ROUND(SUM(fo.COGS), 2) AS Total_COGS,
    ROUND(SUM(fo.Gross_Profit), 2) AS Gross_Profit,
    ROUND(SUM(fo.Gross_Profit) * 100.0 / NULLIF(SUM(fo.Sales), 0), 2) AS Gross_Margin_Pct,
    ROUND(SUM(fo.Loyalty_Discount_Cost), 2) AS Loyalty_Discount_Cost,
    ROUND(SUM(fo.Loyalty_Discount_Cost) * 100.0 / NULLIF(SUM(fo.Sales), 0), 2) AS Discount_Erosion_Pct,
    ROUND(SUM(fo.Net_Profit), 2) AS Net_Profit,
    ROUND(SUM(fo.Net_Profit) * 100.0 / NULLIF(SUM(fo.Sales), 0), 2) AS Net_Margin_Pct,
    ROUND(SUM(fo.Sales) / NULLIF(COUNT(DISTINCT fo.Order_ID), 0), 2) AS Avg_Order_Value
FROM Fact_Orders fo
JOIN Dim_Products dp ON fo.Product_ID = dp.Product_ID
JOIN Dim_Geography dg ON fo.Geography_ID = dg.Geography_ID
GROUP BY dp.Category, dg.Region;

-- Query 1.1: Category and Region Profitability Matrix
SELECT 
    Category,
    Region,
    Order_Volume,
    Total_Sales,
    Gross_Profit,
    Gross_Margin_Pct,
    Loyalty_Discount_Cost,
    Net_Profit,
    Net_Margin_Pct,
    Avg_Order_Value
FROM vw_category_region_profitability
ORDER BY Category, Total_Sales DESC;

-- Query 1.2: Regional Margin Erosion Summary
SELECT 
    Region,
    ROUND(SUM(Total_Sales), 2) AS Regional_Sales,
    ROUND(SUM(Gross_Profit), 2) AS Regional_Gross_Profit,
    ROUND(SUM(Loyalty_Discount_Cost), 2) AS Regional_Loyalty_Cost,
    ROUND(SUM(Net_Profit), 2) AS Regional_Net_Profit,
    ROUND(SUM(Net_Profit) * 100.0 / SUM(Total_Sales), 2) AS Blended_Net_Margin_Pct
FROM vw_category_region_profitability
GROUP BY Region
ORDER BY Regional_Sales DESC;


-- ============================================================================
-- 2. KPI SET 2: Loyalty Program ROI & Repeat Revenue Incremental Return
-- ============================================================================

-- View: Acquisition vs. Repeat Customer Order Economics
CREATE VIEW IF NOT EXISTS vw_loyalty_program_roi AS
WITH OrderCohortEconomics AS (
    SELECT 
        CASE 
            WHEN fo.Order_Sequence = 1 THEN 'First Order (Acquisition)'
            ELSE 'Repeat Order (Loyalty Retention)'
        END AS Order_Cohort,
        fo.Order_Sequence,
        fo.Customer_ID,
        fo.Order_ID,
        fo.Sales,
        fo.Gross_Profit,
        fo.Loyalty_Discount_Cost,
        fo.Net_Profit
    FROM Fact_Orders fo
),
CohortSummary AS (
    SELECT 
        Order_Cohort,
        COUNT(DISTINCT Customer_ID) AS Customer_Count,
        COUNT(DISTINCT Order_ID) AS Total_Orders,
        ROUND(SUM(Sales), 2) AS Cohort_Sales,
        ROUND(SUM(Gross_Profit), 2) AS Cohort_Gross_Profit,
        ROUND(SUM(Loyalty_Discount_Cost), 2) AS Cohort_Loyalty_Discount_Cost,
        ROUND(SUM(Net_Profit), 2) AS Cohort_Net_Profit,
        ROUND(SUM(Sales) / COUNT(DISTINCT Order_ID), 2) AS AOV,
        ROUND(SUM(Net_Profit) * 100.0 / SUM(Sales), 2) AS Net_Margin_Pct
    FROM OrderCohortEconomics
    GROUP BY Order_Cohort
)
SELECT 
    Order_Cohort,
    Customer_Count,
    Total_Orders,
    Cohort_Sales,
    Cohort_Gross_Profit,
    Cohort_Loyalty_Discount_Cost,
    Cohort_Net_Profit,
    AOV,
    Net_Margin_Pct,
    -- Repeat Multipliers & ROI metrics
    CASE 
        WHEN Cohort_Loyalty_Discount_Cost > 0 
        THEN ROUND(Cohort_Sales / Cohort_Loyalty_Discount_Cost, 2)
        ELSE NULL 
    END AS Revenue_Per_Discount_Dollar,
    CASE 
        WHEN Cohort_Loyalty_Discount_Cost > 0 
        THEN ROUND(((Cohort_Sales - Cohort_Loyalty_Discount_Cost) / Cohort_Loyalty_Discount_Cost) * 100.0, 2)
        ELSE NULL 
    END AS Incremental_Revenue_ROI_Pct,
    CASE 
        WHEN Cohort_Loyalty_Discount_Cost > 0 
        THEN ROUND((Cohort_Net_Profit / Cohort_Loyalty_Discount_Cost) * 100.0, 2)
        ELSE NULL 
    END AS Net_Profit_ROI_Pct
FROM CohortSummary;

-- Query 2.1: Executive Loyalty ROI & Repeat Revenue Return
SELECT * FROM vw_loyalty_program_roi;

-- Query 2.2: Loyalty Program ROI by Customer Loyalty Tier
SELECT 
    dc.Loyalty_Tier,
    COUNT(DISTINCT dc.Customer_ID) AS Customer_Count,
    COUNT(DISTINCT fo.Order_ID) AS Total_Orders,
    ROUND(SUM(CASE WHEN fo.Order_Sequence > 1 THEN fo.Sales ELSE 0 END), 2) AS Repeat_Sales,
    ROUND(SUM(fo.Loyalty_Discount_Cost), 2) AS Total_Loyalty_Discounts,
    ROUND(SUM(CASE WHEN fo.Order_Sequence > 1 THEN fo.Net_Profit ELSE 0 END), 2) AS Repeat_Net_Profit,
    -- ROI: Repeat Sales generated per $1 of loyalty discount
    ROUND(SUM(CASE WHEN fo.Order_Sequence > 1 THEN fo.Sales ELSE 0 END) / 
          NULLIF(SUM(fo.Loyalty_Discount_Cost), 0), 2) AS Repeat_Revenue_Per_Dollar_Spent,
    -- Net Profit ROI %
    ROUND((SUM(CASE WHEN fo.Order_Sequence > 1 THEN fo.Net_Profit ELSE 0 END) / 
          NULLIF(SUM(fo.Loyalty_Discount_Cost), 0)) * 100.0, 2) AS Net_Profit_ROI_Pct
FROM Dim_Customers dc
JOIN Fact_Orders fo ON dc.Customer_ID = fo.Customer_ID
GROUP BY dc.Loyalty_Tier
ORDER BY Repeat_Sales DESC;


-- ============================================================================
-- 3. KPI SET 3: Order Volume & Profitability by Day of Week and Month
-- ============================================================================

-- View: Day of Week Profitability Pattern
CREATE VIEW IF NOT EXISTS vw_profitability_by_day_of_week AS
SELECT 
    CAST(strftime('%w', Order_Date) AS INTEGER) AS Day_Index,
    CASE CAST(strftime('%w', Order_Date) AS INTEGER)
        WHEN 0 THEN 'Sunday'
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
    END AS Day_Name,
    COUNT(DISTINCT Order_ID) AS Order_Volume,
    COUNT(Row_ID) AS Line_Item_Count,
    ROUND(SUM(Sales), 2) AS Total_Sales,
    ROUND(SUM(Gross_Profit), 2) AS Gross_Profit,
    ROUND(SUM(Loyalty_Discount_Cost), 2) AS Loyalty_Discount_Cost,
    ROUND(SUM(Net_Profit), 2) AS Net_Profit,
    ROUND(SUM(Net_Profit) * 100.0 / NULLIF(SUM(Sales), 0), 2) AS Net_Margin_Pct,
    ROUND(SUM(Sales) / NULLIF(COUNT(DISTINCT Order_ID), 0), 2) AS Avg_Order_Value
FROM Fact_Orders
GROUP BY Day_Index, Day_Name;

-- Query 3.1: Day of Week Schedule & Margins
SELECT 
    Day_Index,
    Day_Name,
    Order_Volume,
    Line_Item_Count,
    Total_Sales,
    Gross_Profit,
    Loyalty_Discount_Cost,
    Net_Profit,
    Net_Margin_Pct,
    Avg_Order_Value
FROM vw_profitability_by_day_of_week
ORDER BY Day_Index;

-- View: Monthly Seasonality & Profitability
CREATE VIEW IF NOT EXISTS vw_profitability_by_month AS
SELECT 
    strftime('%m', Order_Date) AS Month_Number,
    CASE strftime('%m', Order_Date)
        WHEN '01' THEN 'January'
        WHEN '02' THEN 'February'
        WHEN '03' THEN 'March'
        WHEN '04' THEN 'April'
        WHEN '05' THEN 'May'
        WHEN '06' THEN 'June'
        WHEN '07' THEN 'July'
        WHEN '08' THEN 'August'
        WHEN '09' THEN 'September'
        WHEN '10' THEN 'October'
        WHEN '11' THEN 'November'
        WHEN '12' THEN 'December'
    END AS Month_Name,
    COUNT(DISTINCT Order_ID) AS Order_Volume,
    COUNT(Row_ID) AS Line_Item_Count,
    ROUND(SUM(Sales), 2) AS Total_Sales,
    ROUND(SUM(Gross_Profit), 2) AS Gross_Profit,
    ROUND(SUM(Loyalty_Discount_Cost), 2) AS Loyalty_Discount_Cost,
    ROUND(SUM(Net_Profit), 2) AS Net_Profit,
    ROUND(SUM(Net_Profit) * 100.0 / NULLIF(SUM(Sales), 0), 2) AS Net_Margin_Pct,
    ROUND(SUM(Sales) / NULLIF(COUNT(DISTINCT Order_ID), 0), 2) AS Avg_Order_Value
FROM Fact_Orders
GROUP BY Month_Number, Month_Name;

-- Query 3.2: Monthly Seasonality Analysis
SELECT 
    Month_Number,
    Month_Name,
    Order_Volume,
    Line_Item_Count,
    Total_Sales,
    Gross_Profit,
    Loyalty_Discount_Cost,
    Net_Profit,
    Net_Margin_Pct,
    Avg_Order_Value
FROM vw_profitability_by_month
ORDER BY Month_Number;

-- Query 3.3: Chronological Year-Month Trend (Multi-Year Trajectory)
SELECT 
    strftime('%Y-%m', Order_Date) AS Year_Month,
    COUNT(DISTINCT Order_ID) AS Order_Volume,
    ROUND(SUM(Sales), 2) AS Monthly_Sales,
    ROUND(SUM(Gross_Profit), 2) AS Monthly_Gross_Profit,
    ROUND(SUM(Loyalty_Discount_Cost), 2) AS Loyalty_Discount_Cost,
    ROUND(SUM(Net_Profit), 2) AS Monthly_Net_Profit,
    ROUND(SUM(Net_Profit) * 100.0 / NULLIF(SUM(Sales), 0), 2) AS Net_Margin_Pct
FROM Fact_Orders
GROUP BY Year_Month
ORDER BY Year_Month;
