-- Aggregate line items first: joining raw lines directly into order KPIs multiplies orders.
WITH line_totals AS (
  SELECT l.order_id, SUM(l.shipped_qty*l.unit_price_cents) AS revenue_cents,
    SUM(l.shipped_qty*(l.unit_price_cents-p.cost_cents)) AS gross_profit_cents,
    MIN(CASE WHEN l.shipped_qty=l.ordered_qty THEN 1 ELSE 0 END) AS in_full
  FROM order_lines l JOIN products p ON p.sku=l.sku GROUP BY l.order_id
)
SELECT o.order_id, s.store, substr(o.order_date,1,7) AS month, o.order_date,
  o.promised_date, o.delivered_date, t.revenue_cents, t.gross_profit_cents,
  CASE WHEN o.delivered_date<=o.promised_date THEN 1 ELSE 0 END AS on_time,
  t.in_full,
  CASE WHEN o.delivered_date<=o.promised_date AND t.in_full=1 THEN 1 ELSE 0 END AS otif
FROM orders o JOIN stores s ON s.store_id=o.store_id
JOIN line_totals t ON t.order_id=o.order_id ORDER BY o.order_id;
