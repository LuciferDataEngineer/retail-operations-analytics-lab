import unittest
from planning import evaluate, load


class Launch(unittest.TestCase):
    def setUp(self):
        self.rows = load()

    def test_trade_and_margin(self):
        _, m = evaluate(self.rows)
        self.assertEqual([m[k] for k in ("sales", "plan", "prior", "gross_profit")],
                         [4320, 4600, 4000, 2120])
        self.assertAlmostEqual(m["achieved"], 2120 / 4320)
        self.assertEqual(m["sell_through"], 0.44)

    def test_no_double_counting_or_uncovered_demand(self):
        items, m = evaluate(self.rows)
        self.assertEqual(items["North", "M"]["transfer"], 10)
        self.assertEqual(items["West", "M"]["transfer"], -10)
        self.assertTrue(all(x["balance"] + x["transfer"] >= 0 for x in items.values()))
        self.assertEqual(sum(x["transfer"] for x in items.values()), 0)
        self.assertEqual((m["stock"], m["inbound"], m["otb_units"], m["otb_cost"]),
                         (56, 4, 6, 300))

    def test_confirmed_inbound_reduces_transfer_and_otb(self):
        self.rows[0]["inbound"] = "8"
        items, m = evaluate(self.rows)
        self.assertEqual(items["North", "M"]["transfer"], 2)
        self.assertEqual(m["otb_units"], -2)

    def test_zero_demand_has_no_measurable_cover(self):
        self.rows[0]["forecast_units"] = "0"
        items, _ = evaluate(self.rows)
        self.assertIsNone(items["North", "M"]["cover"])

    def test_duplicate_or_inconsistent_input(self):
        with self.assertRaises(ValueError):
            evaluate(self.rows + self.rows[:1])
        self.rows[0]["sold"] = "31"
        with self.assertRaises(ValueError):
            evaluate(self.rows)
