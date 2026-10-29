-- Order-level weighted rate; decimal conversion avoids integer division.
SELECT store,COUNT_BIG(*) orders,SUM(revenue_cents)/100.0 revenue_aud,
 CAST(SUM(otif) AS decimal(18,6))/NULLIF(COUNT_BIG(*),0) otif_rate
FROM dbo.order_facts GROUP BY store ORDER BY otif_rate;

WITH monthly AS (
 SELECT [month],store,SUM(revenue_cents) revenue_cents FROM dbo.order_facts GROUP BY [month],store
), windowed AS (
 SELECT *,DENSE_RANK() OVER(PARTITION BY [month] ORDER BY revenue_cents DESC) revenue_rank,
 LAG(revenue_cents) OVER(PARTITION BY store ORDER BY [month]) previous_month_cents,
 SUM(revenue_cents) OVER(PARTITION BY store ORDER BY [month] ROWS UNBOUNDED PRECEDING) cumulative_cents
 FROM monthly
)
SELECT *,CAST(revenue_cents-previous_month_cents AS decimal(18,6))/NULLIF(previous_month_cents,0) month_on_month
FROM windowed ORDER BY [month],revenue_rank,store;

-- Reconcile one row per order before trusting any KPI.
IF (SELECT COUNT_BIG(*) FROM dbo.order_facts) <> (SELECT COUNT_BIG(*) FROM dbo.orders)
 THROW 50001,'Order-fact grain or missing-line reconciliation failed.',1;
