"""Deterministic synthetic retail analytics. Python 3.10+, standard library only."""
from __future__ import annotations
import argparse
import csv
import html
import json
import random
import sqlite3
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generate(seed: int = 47, count: int = 1200) -> dict:
    rng = random.Random(seed)
    stores = [{"store_id": i + 1, "store": s} for i, s in enumerate(["Harbour", "Garden", "Valley"])]
    products = [{"sku": f"SKU{i:03}", "category": ["Lighting", "Storage", "Textiles"][i % 3],
                 "price_cents": 1500 + i * 275, "cost_cents": 750 + i * 140} for i in range(1, 13)]
    orders, lines = [], []
    for i in range(1, count + 1):
        store_id = rng.randint(1, 3)
        ordered = date(2026, 7, 1) + timedelta(days=rng.randrange(92))
        promised = ordered + timedelta(days=5)
        # A known synthetic operational pattern, not a causal model or employer result.
        lag = rng.choice([2, 3, 4, 5, 6, 8] if store_id != 3 else [4, 5, 6, 7, 9])
        orders.append({"order_id": f"ORD{i:05}", "store_id": store_id,
                       "order_date": ordered.isoformat(), "promised_date": promised.isoformat(),
                       "delivered_date": (ordered + timedelta(days=lag)).isoformat()})
        for product in rng.sample(products, rng.randint(1, 3)):
            qty = rng.randint(1, 5)
            shipped = qty if rng.random() > 0.07 else max(0, qty - 1)
            lines.append({"line_id": f"L{len(lines)+1:06}", "order_id": f"ORD{i:05}",
                          "sku": product["sku"], "ordered_qty": qty, "shipped_qty": shipped,
                          "unit_price_cents": product["price_cents"]})
    raw = [dict(x) for x in lines]
    # Four deliberate bad rows, retained in quarantine for transparent auditing.
    raw.extend([dict(lines[0]), {**lines[1], "line_id": "BADSKU", "sku": "UNKNOWN"},
                {**lines[2], "line_id": "BADQTY", "ordered_qty": -1},
                {**lines[3], "line_id": "BADORDER", "order_id": "MISSING"}])
    return {"stores": stores, "products": products, "orders": orders, "raw_lines": raw}


def validate_lines(rows, orders, products):
    order_ids, skus, seen = {o["order_id"] for o in orders}, {p["sku"] for p in products}, set()
    clean, rejected = [], []
    for row in rows:
        reason = None
        if row["line_id"] in seen:
            reason = "duplicate_line_id"
        elif row["order_id"] not in order_ids:
            reason = "unknown_order_id"
        elif row["sku"] not in skus:
            reason = "unknown_sku"
        elif (not isinstance(row["ordered_qty"], int) or row["ordered_qty"] <= 0 or
              not isinstance(row["shipped_qty"], int) or not 0 <= row["shipped_qty"] <= row["ordered_qty"]):
            reason = "invalid_quantity"
        elif not isinstance(row["unit_price_cents"], int) or row["unit_price_cents"] < 0:
            reason = "invalid_price"
        if reason:
            rejected.append({**row, "reason": reason})
        else:
            seen.add(row["line_id"])
            clean.append(dict(row))
    return clean, rejected


def database(data, lines):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript((ROOT / "sql/sqlite/schema.sql").read_text())
    for table, records in [("stores", data["stores"]), ("products", data["products"]),
                           ("orders", data["orders"]), ("order_lines", lines)]:
        if records:
            cols = list(records[0])
            db.executemany(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",
                           [tuple(r[c] for c in cols) for r in records])
    return db


def analyze(db):
    facts = [dict(r) for r in db.execute((ROOT / "sql/sqlite/order_facts.sql").read_text())]
    ranked = [dict(r) for r in db.execute((ROOT / "sql/sqlite/monthly_rank.sql").read_text())]
    total = len(facts)
    summary = {"orders": total, "revenue_cents": sum(r["revenue_cents"] for r in facts),
               "gross_profit_cents": sum(r["gross_profit_cents"] for r in facts),
               "otif_orders": sum(r["otif"] for r in facts),
               "otif_rate": sum(r["otif"] for r in facts) / total if total else None}
    by_store = []
    for store in sorted({r["store"] for r in facts}):
        subset = [r for r in facts if r["store"] == store]
        by_store.append({"store": store, "orders": len(subset),
                         "revenue_cents": sum(r["revenue_cents"] for r in subset),
                         "otif_orders": sum(r["otif"] for r in subset),
                         "otif_rate": sum(r["otif"] for r in subset) / len(subset)})
    return {"summary": summary, "by_store": by_store, "monthly_rank": ranked, "order_facts": facts}


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def report(result):
    s = result["summary"]
    cards = [("Orders", f'{s["orders"]:,}'), ("Shipped revenue", f'A${s["revenue_cents"]/100:,.2f}'),
             ("OTIF", f'{s["otif_rate"]:.1%}'), ("Quarantined rows", "4")]
    rows = "".join(f'<tr><td>{html.escape(r["store"])}</td><td>{r["orders"]}</td>'
                   f'<td>A${r["revenue_cents"]/100:,.2f}</td><td>{r["otif_rate"]:.1%}</td>'
                   f'<td><meter min="0" max="1" value="{r["otif_rate"]}">{r["otif_rate"]:.1%}</meter></td></tr>'
                   for r in result["by_store"])
    worst = min(result["by_store"], key=lambda r: r["otif_rate"])
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Retail Operations Analytics Lab</title><style>
:root{{font-family:system-ui,sans-serif;color:#17253b;background:#f3f5fa}}body{{margin:0}}main{{max-width:1100px;margin:auto;padding:60px 24px}}h1{{font-size:clamp(32px,5vw,52px);letter-spacing:-2px;max-width:800px}}p{{line-height:1.7;max-width:850px}}.eyebrow{{color:#48617f;font-size:13px;letter-spacing:2px;text-transform:uppercase}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:16px;margin:32px 0}}.card,section{{background:white;border:1px solid #dde4ef;border-radius:14px;padding:24px}}.card strong{{display:block;font-size:27px;margin-top:10px}}section{{margin:24px 0}}table{{border-collapse:collapse;width:100%;text-align:left}}th,td{{padding:16px 8px;border-bottom:1px solid #e5eaf0}}th{{font-size:13px;color:#48617f}}meter{{width:100%;height:20px}}a{{color:#2256ba}}.table-wrap{{overflow-x:auto}}.tags{{font-size:13px;color:#48617f}}footer{{padding-top:24px;font-size:13px;color:#48617f}}</style>
<main><div class="eyebrow">Synthetic portfolio study · 29 October 2026</div><h1>From order lines to operational decisions.</h1><p>A reproducible retail fulfilment analysis with validated data, SQL joins and window functions, Excel formulas and a native PivotTable, MongoDB pipelines, and reviewable VBA automation.</p>
<div class="tags">Python · SQL · T-SQL · Excel · VBA · MongoDB</div><div class="cards">{''.join(f'<div class="card">{k}<strong>{v}</strong></div>' for k,v in cards)}</div>
<section><h2>Where would an operations analyst investigate?</h2><p>{worst["store"]} has the lowest on-time-in-full (OTIF) rate at {worst["otif_rate"]:.1%}. Inspect late deliveries and partial shipments separately before recommending a process change. These patterns were intentionally generated; they do not establish a real-world cause or business impact.</p>
<div class="table-wrap"><table><thead><tr><th>Store</th><th>Orders</th><th>Revenue</th><th>OTIF</th><th>Rate</th></tr></thead><tbody>{rows}</tbody></table></div></section>
<section><h2>Definitions that prevent misleading results</h2><p><b>Revenue</b> is shipped quantity × selling price, in Australian dollars, excluding tax, discounts and returns. <b>OTIF</b> means delivery on or before the promised date and every order line shipped in full. It is calculated once per order, never by averaging line-level or store-level percentages.</p><p>The order cohort runs from 1 July to 30 September 2026. All synthetic deliveries have completed. Four deliberately corrupted input rows are quarantined, and rejected rows cannot increase reported revenue.</p></section>
<section><h2>Explore the implementation</h2><p><a href="https://github.com/LuciferDataEngineer/retail-operations-analytics-lab">Source, tests and setup instructions</a> · <a href="https://github.com/LuciferDataEngineer/retail-operations-analytics-lab/raw/refs/heads/main/excel/Retail_Operations.xlsx">Download Excel workbook</a></p><p>Python, SQLite and workbook calculations are executed and checked. T-SQL, MongoDB server operations, VBA and native Excel refresh require their respective applications; their execution status is documented in the repository.</p></section>
<footer>All names and records are fictional. AI-assisted portfolio demonstration prepared 29 October 2026; no employer or customer data.</footer></main></html>'''


def run(output: Path, seed=47, count=1200):
    output.mkdir(parents=True, exist_ok=True)
    data = generate(seed, count)
    clean, rejected = validate_lines(data["raw_lines"], data["orders"], data["products"])
    with database(data, clean) as db:
        result = analyze(db)
    result["quality"] = {"raw_lines": len(data["raw_lines"]), "accepted_lines": len(clean),
                         "rejected_lines": len(rejected), "reasons": dict(Counter(r["reason"] for r in rejected))}
    for name, rows in {**data, "order_lines": clean, "quarantine": rejected,
                       "order_facts": result["order_facts"], "monthly_rank": result["monthly_rank"]}.items():
        write_csv(output / f"{name}.csv", rows)
    (output / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    # MongoDB import documents preserve integer cents and ISO dates for consistent semantics.
    for name in ["stores", "products", "orders"]:
        (output / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in data[name]))
    (output / "order_lines.jsonl").write_text("".join(json.dumps(r) + "\n" for r in clean))
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "index.html").write_text(report(result))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "data")
    args = parser.parse_args()
    results = run(args.output)
    print(json.dumps({"summary": results["summary"], "quality": results["quality"]}, indent=2))
