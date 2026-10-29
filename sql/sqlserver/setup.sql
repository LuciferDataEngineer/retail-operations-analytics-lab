-- SQL Server 2017+; run in an EMPTY, disposable database dedicated to this lab.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
CREATE TABLE dbo.stores(store_id int PRIMARY KEY, store nvarchar(30) NOT NULL UNIQUE);
CREATE TABLE dbo.products(sku varchar(10) PRIMARY KEY,category nvarchar(30) NOT NULL,
 price_cents int NOT NULL,cost_cents int NOT NULL);
CREATE TABLE dbo.orders(order_id varchar(16) PRIMARY KEY,store_id int NOT NULL REFERENCES dbo.stores,
 order_date date NOT NULL,promised_date date NOT NULL,delivered_date date NOT NULL);
CREATE TABLE dbo.order_lines(line_id varchar(16) PRIMARY KEY,order_id varchar(16) NOT NULL REFERENCES dbo.orders,
 sku varchar(10) NOT NULL REFERENCES dbo.products,ordered_qty int NOT NULL CHECK(ordered_qty>0),
 shipped_qty int NOT NULL CHECK(shipped_qty>=0 AND shipped_qty<=ordered_qty),
 unit_price_cents int NOT NULL CHECK(unit_price_cents>=0));
CREATE INDEX ix_lines_order ON dbo.order_lines(order_id);
COMMIT;
GO
CREATE VIEW dbo.order_facts AS
WITH line_totals AS (
 SELECT l.order_id,SUM(CAST(l.shipped_qty AS bigint)*l.unit_price_cents) revenue_cents,
 SUM(CAST(l.shipped_qty AS bigint)*(l.unit_price_cents-p.cost_cents)) gross_profit_cents,
 MIN(CASE WHEN l.shipped_qty=l.ordered_qty THEN 1 ELSE 0 END) in_full
 FROM dbo.order_lines l JOIN dbo.products p ON p.sku=l.sku GROUP BY l.order_id
)
SELECT o.order_id,s.store,CONVERT(char(7),o.order_date,126) [month],o.order_date,o.promised_date,o.delivered_date,
 t.revenue_cents,t.gross_profit_cents,
 CASE WHEN o.delivered_date<=o.promised_date THEN 1 ELSE 0 END on_time,t.in_full,
 CASE WHEN o.delivered_date<=o.promised_date AND t.in_full=1 THEN 1 ELSE 0 END otif
FROM dbo.orders o JOIN dbo.stores s ON s.store_id=o.store_id JOIN line_totals t ON t.order_id=o.order_id;
GO
