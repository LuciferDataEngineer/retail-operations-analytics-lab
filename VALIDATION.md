# Validation record

Prepared 29 October 2026. This document records observed checks, not assumed production readiness.

## Executed

- Deterministic Python pipeline generated 1,200 orders and 2,436 accepted lines; all four injected bad rows were quarantined with their original fields and reason.
- Nine standard-library unit tests passed: repeatability; quarantine completeness; invalid quantity/price boundaries; independently calculated revenue and order-level OTIF; window reconciliation; foreign-key enforcement; empty-rate behaviour; native pivot/formula packaging; checked-in result/report consistency.
- SQLite executed joins, CTEs, `DENSE_RANK`, `LAG` and cumulative window `SUM`.
- Excel formulas recalculated in the authoring engine. Increasing one source revenue amount by 100 cents increased the summary by exactly AUD1; the original value was restored before export.
- Workbook headline totals reconciled to Python, and the formula error scan found no matching spreadsheet errors.
- All three sheet previews were visually inspected for clipping and readable layout.
- The saved workbook ZIP was valid. Pivot metadata, 1,200 cache records, 14 fields per cache record and AUD230,509.25 cached revenue reconciled. A separate read-only parser recognised the native `RevenueByStore` pivot and all 1,200 records.
- `node --check` passed for both MongoDB JavaScript files.

## Not executed in this environment

- SQL Server schema/queries and the ODBC loader: no running SQL Server or `sqlcmd`.
- MongoDB validators, imports and aggregations: no MongoDB server or `mongosh`.
- VBA macros and native Excel PivotTable refresh: desktop Excel execution was not performed.

The supplied SQL Server and MongoDB paths are intended to be runnable after their prerequisites are installed, but compatibility and runtime behaviour remain to be confirmed in those engines. Workbook formula evaluation in the authoring engine is not a native Excel runtime test.

## Data and publication review

Every transaction, product and store is fictional. No resume, address, phone number, visa information, employer record, token or credential is included. The public repository is scoped to this project directory. Runtime dependencies, caches, local database files and environment files are excluded by `.gitignore`.
