# Retail Operations Analytics Lab

A reproducible portfolio demonstration that turns synthetic order lines into an operational report, with data-quality controls and consistent order-level metrics.

**Prepared 29 October 2026 with AI assistance.** All stores, products and transactions are fictional. This is a new learning/portfolio project, not a description of work delivered to an employer, and it does not establish prior professional experience with the included tools.

[Read the report](https://luciferdataengineer.github.io/retail-operations-analytics-lab/) · [Download the Excel workbook](excel/Retail_Operations.xlsx) · [Review validation](VALIDATION.md)

## The business questions

1. Which stores have the lowest on-time-in-full delivery rate?
2. How much shipped revenue and gross profit does each store generate?
3. How do monthly revenue rankings, previous-month values and cumulative totals change?
4. Can corrupt source rows or a one-to-many join distort those answers?

## Reproduce the executed analysis

Requires **Python 3.10+**, with no third-party Python dependencies for the pipeline or tests.

```bash
python3 src/pipeline.py
python3 -m unittest discover -s tests -v
```

The pipeline writes deterministic CSV/JSON data to `data/`, executes the SQLite queries, and regenerates `docs/index.html`. Open that HTML file locally, or serve it with `python3 -m http.server 8000 --directory docs`.

The workbook is already included. Its optional authoring builder uses `@oai/artifact-tool`, available in the environment in which this project was prepared. It is not a dependency of the analytical pipeline or CI, and is **not assumed to be available from a public package registry**. In an environment with that package, use `node scripts/build_workbook.mjs` followed by `python3 scripts/add_pivot.py` to rebuild it. Otherwise open and edit the supplied workbook in Excel.

## Results for seed 47

| Metric | Result |
|---|---:|
| Orders, July–September 2026 cohort | 1,200 |
| Accepted order lines | 2,436 |
| Deliberately corrupted rows quarantined | 4 |
| Shipped revenue, AUD | $230,509.25 |
| Gross profit, AUD | $114,120.45 |
| Orders delivered on time and in full | 560 |
| OTIF rate | 46.7% |

| Store | Orders | Revenue, AUD | OTIF |
|---|---:|---:|---:|
| Garden | 397 | $78,696.25 | 51.1% |
| Harbour | 397 | $74,471.75 | 52.9% |
| Valley | 406 | $77,341.25 | 36.2% |

**Analytical interpretation:** Valley is the first place to investigate delivery lateness and partial fulfilment. The lower service level is an intentionally generated pattern, not a measured business failure or a causal result. No cost saving or improvement is claimed. A real investigation would need carrier, warehouse, order-complexity and staffing information.

## Skills and evidence

| Skill | Inspectable implementation | Execution status |
|---|---|---|
| Python data preparation | `src/pipeline.py`: seed-controlled generation, validation, quarantine, typed output | Executed; independent tests pass |
| SQL joins and CTEs | `sql/sqlite/order_facts.sql`: aggregate lines before joining order KPIs | Executed in SQLite |
| Window functions | `sql/sqlite/monthly_rank.sql`: `DENSE_RANK`, `LAG`, cumulative `SUM` | Executed and reconciled |
| T-SQL | `sql/sqlserver/`: typed schema, view, indexes, decimal division, `THROW`; parameterized loader | Supplied for SQL Server; engine not available here |
| Excel formulas | `excel/Retail_Operations.xlsx`: `SUM`, `SUMIFS`, `COUNTIF`, `COUNTA`, `IF`, arithmetic | Recalculated in artifact-tool; exported values and an input-change test checked |
| Native PivotTable | Workbook `Pivot` tab and 1,200-row pivot cache; `scripts/add_pivot.py` | OOXML package and cached totals checked; native Excel refresh not executed |
| VBA | `excel/RefreshDashboard.bas`: guarded refresh and pivot construction, restoring application state after errors | Source reviewed; macro execution not performed |
| MongoDB | `mongodb/`: validators, unique indexes, `$lookup`, `$group`, `$setWindowFields`, reconciliation | JavaScript syntax checked; MongoDB server not available here |

## Data model and metric definitions

```mermaid
erDiagram
    STORES ||--o{ ORDERS : receives
    ORDERS ||--|{ ORDER_LINES : contains
    PRODUCTS ||--o{ ORDER_LINES : identifies
```

| File/table | Grain and key | Relevant fields |
|---|---|---|
| `stores` | One store, `store_id` | Fictional store name |
| `products` | One SKU, `sku` | Category, selling price and standard cost in integer cents |
| `orders` | One order, `order_id` | Store, ordered/promised/delivered dates |
| `order_lines` | One accepted order line, `line_id` | Order, SKU, quantities, unit price in cents |
| `raw_lines` | Source records including four injected bad rows | Duplicate ID, unknown SKU, invalid quantity, unknown order |
| `quarantine` | One rejected source record | Original fields plus rejection reason |
| `order_facts` | Exactly one row per order | Revenue, gross profit, on-time/in-full/OTIF indicators |

- **Revenue** = shipped quantity × unit price. All money is AUD; tax, returns and discounts are outside this demo.
- **Gross profit** = shipped quantity × (unit price − standard unit cost). This is not net profit.
- **On time** = delivered date on or before promised date, including equality.
- **In full** = every accepted order line shipped in full; **OTIF** requires both conditions.
- **OTIF rate** = qualifying orders ÷ all orders. It is not an average of line-level or store-level percentages.
- The reporting cohort is orders placed 1 July–30 September 2026, inclusive. Deliveries after 30 September remain associated with their order cohort. All synthetic deliveries have completed; open orders are not modelled.
- Monthly windows cover the three fully populated months in this fixture. `LAG` means previous observed month; real sparse time series need a calendar spine first.
- Pipeline tests reconcile one fact row per order. Production adaptation should explicitly quarantine or reject orders with no valid lines rather than silently allowing an inner join to remove them.

## Excel and VBA

The workbook has a formula dashboard, an inspectable order table and a native revenue-by-store PivotTable. Existing-row edits recalculate formulas; PivotTables need a separate refresh. Formula ranges are bounded to the generated dataset, so rebuild the workbook when adding orders. The `Exception` field labels late orders first; orders can be both late and partial, and the separate flags preserve that information.

To try VBA in desktop Excel:

1. Open `excel/Retail_Operations.xlsx` and **save a separate macro-enabled `.xlsm` copy**.
2. In the VBA editor, import `excel/RefreshDashboard.bas`.
3. Review the module, then run `RefreshOperations`. It recalculates formulas and refreshes existing PivotTables.
4. `RebuildStorePivot` is a fallback for a copy with no native PivotTable. It does not overwrite an existing pivot.

The delivered `.xlsx` has **no embedded macro**. VBA and native Excel refresh have not been executed in this environment. The module contains no network, shell or file-deletion calls. The native pivot package is added by a small OOXML supplement because the workbook authoring runtime did not expose a reliable documented pivot export API. Its structure and cache records were independently parsed; that does not replace a desktop Excel acceptance test.

## SQL Server variant

Use a fresh, disposable database on SQL Server 2017+; `setup.sql` deliberately refuses to overwrite existing tables.

1. Run `sql/sqlserver/setup.sql` in SSMS or `sqlcmd` against that database.
2. Install `pyodbc` and a compatible Microsoft ODBC driver in your own environment.
3. Set `SQLSERVER_CONNECTION_STRING` in your shell or secret manager. Do not put credentials in this repository.
4. Run `python3 scripts/load_sqlserver.py` and then `sql/sqlserver/analysis.sql`.
5. Compare count, revenue and OTIF results with `data/results.json`.

The loader uses parameterized inserts in a transaction and rolls back on failure. Tables/columns come from a fixed allowlist, not user input. SQLite tests are not represented as SQL Server execution.

## MongoDB variant

Requires MongoDB 5.0+, `mongosh` and `mongoimport`. Use a local disposable instance, then:

```bash
export MONGODB_URI='mongodb://127.0.0.1:27017'
mongosh "$MONGODB_URI" --file mongodb/setup.js
sh mongodb/import.sh
mongosh "$MONGODB_URI" --file mongodb/analysis.js
```

The database is `retail_operations_lab`. Setup refuses to replace existing collections. The import script is insert-only, uses unique indexes and stops on the first import error. Re-running requires a fresh demo database, not a destructive automatic reset. Integer cents and fixed ISO date strings match the SQL semantics. The analysis script asserts the fixture's 1,200 orders, 23,050,925 revenue cents and 560 OTIF orders.

MongoDB has no SQL-style foreign keys here; the accepted CSV/JSON data must come from the validated pipeline. Adding arbitrary documents without that validation is outside the supported workflow. Syntax checks are not a substitute for running a MongoDB server.

## What to practise before discussing this in an interview

- Explain why line-level joins can inflate order counts, and why a weighted rate differs from an average of store percentages.
- Change the random seed, rerun the analysis, and describe what changed. Update expected fixture constants deliberately if adopting a new dataset.
- Run the SQL Server or MongoDB variant locally and add your own evidence of its results.
- Refresh the native PivotTable and run the reviewed VBA module in a macro-enabled copy.
- Explain one bug the tests catch and one business question the data cannot answer.

## Reference

The native pivot packaging follows Microsoft's [Working with PivotTables](https://learn.microsoft.com/en-us/office/open-xml/spreadsheet/working-with-pivottables) documentation. All business data is generated locally; no external or employer dataset is used.
