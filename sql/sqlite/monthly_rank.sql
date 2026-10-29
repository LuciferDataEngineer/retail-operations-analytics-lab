WITH monthly AS (
 SELECT substr(o.order_date,1,7) AS month,s.store,
   SUM(l.shipped_qty*l.unit_price_cents) AS revenue_cents
 FROM orders o JOIN stores s ON s.store_id=o.store_id
 JOIN order_lines l ON l.order_id=o.order_id GROUP BY 1,2
)
SELECT month,store,revenue_cents,
 DENSE_RANK() OVER(PARTITION BY month ORDER BY revenue_cents DESC) AS revenue_rank,
 LAG(revenue_cents) OVER(PARTITION BY store ORDER BY month) AS previous_month_cents,
 SUM(revenue_cents) OVER(PARTITION BY store ORDER BY month ROWS UNBOUNDED PRECEDING) AS cumulative_cents
FROM monthly ORDER BY month,revenue_rank,store;
