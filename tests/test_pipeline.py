import copy
import json
import sqlite3
import unittest
from src.pipeline import generate, validate_lines, database, analyze


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = generate()
        cls.clean, cls.bad = validate_lines(cls.data["raw_lines"], cls.data["orders"], cls.data["products"])

    def test_reproducible(self):
        self.assertEqual(self.data, generate())
        self.assertNotEqual(self.data, generate(seed=48))

    def test_all_expected_bad_rows_quarantined(self):
        self.assertEqual(len(self.bad), 4)
        self.assertEqual({r["reason"] for r in self.bad},
                         {"duplicate_line_id", "unknown_sku", "invalid_quantity", "unknown_order_id"})
        self.assertEqual(len(self.clean) + len(self.bad), len(self.data["raw_lines"]))

    def test_quantity_boundary_and_invalid_price(self):
        r = self.clean[0]
        rows = [{**r, "line_id": "ZERO", "shipped_qty": 0},
                {**r, "line_id": "EXCESS", "shipped_qty": r["ordered_qty"] + 1},
                {**r, "line_id": "PRICE", "unit_price_cents": -1}]
        accepted, rejected = validate_lines(rows, self.data["orders"], self.data["products"])
        self.assertEqual([r["line_id"] for r in accepted], ["ZERO"])
        self.assertEqual(len(rejected), 2)

    def test_sql_matches_independent_order_level_calculation(self):
        with database(self.data, self.clean) as db:
            result = analyze(db)
        expected_revenue = sum(r["shipped_qty"] * r["unit_price_cents"] for r in self.clean)
        self.assertEqual(result["summary"]["revenue_cents"], expected_revenue)
        expected_otif = 0
        for order in self.data["orders"]:
            lines = [r for r in self.clean if r["order_id"] == order["order_id"]]
            expected_otif += int(order["delivered_date"] <= order["promised_date"] and
                                 all(r["shipped_qty"] == r["ordered_qty"] for r in lines))
        self.assertEqual(result["summary"]["otif_orders"], expected_otif)
        self.assertEqual(result["summary"]["orders"], len(self.data["orders"]))
        self.assertEqual(len({r["order_id"] for r in result["order_facts"]}), 1200)
        self.assertEqual(sum(r["orders"] for r in result["by_store"]), 1200)

    def test_window_functions_reconcile(self):
        with database(self.data, self.clean) as db:
            result = analyze(db)
        self.assertEqual(sum(r["revenue_cents"] for r in result["monthly_rank"]), result["summary"]["revenue_cents"])
        for store in result["by_store"]:
            months = [r for r in result["monthly_rank"] if r["store"] == store["store"]]
            self.assertIsNone(months[0]["previous_month_cents"])
            self.assertEqual(months[-1]["cumulative_cents"], store["revenue_cents"])
            self.assertEqual(months[1]["previous_month_cents"], months[0]["revenue_cents"])

    def test_foreign_key_protects_database(self):
        with database(self.data, self.clean) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("INSERT INTO order_lines VALUES('orphan','MISSING','SKU001',1,1,1500)")

    def test_empty_dataset_has_no_false_zero_rate(self):
        data = {"stores": [], "products": [], "orders": []}
        with database(data, []) as db:
            self.assertIsNone(analyze(db)["summary"]["otif_rate"])


if __name__ == "__main__":
    unittest.main()
