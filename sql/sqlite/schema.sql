CREATE TABLE stores (store_id INTEGER PRIMARY KEY, store TEXT NOT NULL UNIQUE);
CREATE TABLE products (sku TEXT PRIMARY KEY, category TEXT NOT NULL, price_cents INTEGER NOT NULL, cost_cents INTEGER NOT NULL);
CREATE TABLE orders (order_id TEXT PRIMARY KEY, store_id INTEGER NOT NULL REFERENCES stores,
  order_date TEXT NOT NULL, promised_date TEXT NOT NULL, delivered_date TEXT NOT NULL);
CREATE TABLE order_lines (line_id TEXT PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders,
  sku TEXT NOT NULL REFERENCES products, ordered_qty INTEGER NOT NULL CHECK(ordered_qty>0),
  shipped_qty INTEGER NOT NULL CHECK(shipped_qty BETWEEN 0 AND ordered_qty), unit_price_cents INTEGER NOT NULL CHECK(unit_price_cents>=0));
CREATE INDEX ix_lines_order ON order_lines(order_id);
