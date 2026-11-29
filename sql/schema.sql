-- ============================================================================
-- Smart Retail Loyalty & Profit Retention Analytics System
-- Star Schema DDL (Cross-Engine Compatible: SQLite 3.x & PostgreSQL 12+)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Dimension: Geography (Dim_Geography)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Dim_Geography (
    Geography_ID    INTEGER PRIMARY KEY,
    Country         VARCHAR(50)  NOT NULL DEFAULT 'United States',
    Region          VARCHAR(50)  NOT NULL,
    State           VARCHAR(50)  NOT NULL,
    City            VARCHAR(100) NOT NULL,
    Postal_Code     VARCHAR(10)  NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_dim_geo_lookup ON Dim_Geography(State, City, Postal_Code);

-- ----------------------------------------------------------------------------
-- 2. Dimension: Customers (Dim_Customers)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Dim_Customers (
    Customer_ID             VARCHAR(20) PRIMARY KEY,
    Customer_Name           VARCHAR(100) NOT NULL,
    Segment                 VARCHAR(50)  NOT NULL,
    Loyalty_Tier            VARCHAR(20)  NOT NULL,
    First_Order_Date        DATE         NOT NULL,
    Last_Order_Date         DATE         NOT NULL,
    Total_Orders            INTEGER      NOT NULL DEFAULT 0,
    Total_Sales             NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    Total_COGS              NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    Total_Gross_Profit      NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    Total_Net_Profit        NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    Total_Points_Earned     INTEGER      NOT NULL DEFAULT 0,
    Total_Points_Redeemed   INTEGER      NOT NULL DEFAULT 0,
    Current_Points_Balance  INTEGER      NOT NULL DEFAULT 0,
    Customer_Status         VARCHAR(20)  NOT NULL DEFAULT 'Active'
);

CREATE INDEX IF NOT EXISTS idx_dim_cust_segment ON Dim_Customers(Segment);
CREATE INDEX IF NOT EXISTS idx_dim_cust_tier ON Dim_Customers(Loyalty_Tier);
CREATE INDEX IF NOT EXISTS idx_dim_cust_status ON Dim_Customers(Customer_Status);

-- ----------------------------------------------------------------------------
-- 3. Dimension: Products (Dim_Products)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Dim_Products (
    Product_ID          VARCHAR(30) PRIMARY KEY,
    Product_Name        VARCHAR(255) NOT NULL,
    Category            VARCHAR(50)  NOT NULL,
    Sub_Category        VARCHAR(50)  NOT NULL,
    COGS_Ratio          NUMERIC(5, 4) NOT NULL,
    Target_Margin_Pct   NUMERIC(5, 2) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_dim_prod_cat ON Dim_Products(Category, Sub_Category);

-- ----------------------------------------------------------------------------
-- 4. Fact: Order Line Items (Fact_Orders)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Fact_Orders (
    Row_ID                  INTEGER PRIMARY KEY,
    Order_ID                VARCHAR(50)  NOT NULL,
    Order_Date              DATE         NOT NULL,
    Ship_Date               DATE         NOT NULL,
    Ship_Mode               VARCHAR(30)  NOT NULL,
    Customer_ID             VARCHAR(20)  NOT NULL,
    Product_ID              VARCHAR(30)  NOT NULL,
    Geography_ID            INTEGER      NOT NULL,
    Order_Sequence          INTEGER      NOT NULL DEFAULT 1,
    Sales                   NUMERIC(10, 2) NOT NULL,
    COGS                    NUMERIC(10, 2) NOT NULL,
    Gross_Profit            NUMERIC(10, 2) NOT NULL,
    Loyalty_Points_Earned   INTEGER      NOT NULL DEFAULT 0,
    Loyalty_Points_Redeemed INTEGER      NOT NULL DEFAULT 0,
    Loyalty_Discount_Cost   NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    Net_Profit              NUMERIC(10, 2) NOT NULL,
    FOREIGN KEY (Customer_ID)  REFERENCES Dim_Customers(Customer_ID),
    FOREIGN KEY (Product_ID)   REFERENCES Dim_Products(Product_ID),
    FOREIGN KEY (Geography_ID) REFERENCES Dim_Geography(Geography_ID)
);

CREATE INDEX IF NOT EXISTS idx_fact_orders_order_id ON Fact_Orders(Order_ID);
CREATE INDEX IF NOT EXISTS idx_fact_orders_cust ON Fact_Orders(Customer_ID);
CREATE INDEX IF NOT EXISTS idx_fact_orders_prod ON Fact_Orders(Product_ID);
CREATE INDEX IF NOT EXISTS idx_fact_orders_geo ON Fact_Orders(Geography_ID);
CREATE INDEX IF NOT EXISTS idx_fact_orders_date ON Fact_Orders(Order_Date);

-- ----------------------------------------------------------------------------
-- 5. Fact: Loyalty Ledger (Fact_Loyalty_Transactions)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Fact_Loyalty_Transactions (
    Loyalty_Trans_ID        INTEGER PRIMARY KEY,
    Order_ID                VARCHAR(50)  NOT NULL,
    Customer_ID             VARCHAR(20)  NOT NULL,
    Transaction_Date        DATE         NOT NULL,
    Transaction_Type        VARCHAR(20)  NOT NULL, -- 'EARN', 'REDEEM'
    Points                  INTEGER      NOT NULL,
    Points_Balance_After    INTEGER      NOT NULL,
    Monetary_Value          NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    FOREIGN KEY (Customer_ID) REFERENCES Dim_Customers(Customer_ID)
);

CREATE INDEX IF NOT EXISTS idx_loyalty_tx_cust ON Fact_Loyalty_Transactions(Customer_ID);
CREATE INDEX IF NOT EXISTS idx_loyalty_tx_order ON Fact_Loyalty_Transactions(Order_ID);
CREATE INDEX IF NOT EXISTS idx_loyalty_tx_date ON Fact_Loyalty_Transactions(Transaction_Date);
