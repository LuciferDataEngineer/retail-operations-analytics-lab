import json
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


class DeliverableTests(unittest.TestCase):
    def test_workbook_formulas_and_native_pivot(self):
        with zipfile.ZipFile(ROOT / "excel/Retail_Operations.xlsx") as z:
            self.assertIsNone(z.testzip())
            pivot = ET.fromstring(z.read("xl/pivotTables/pivotTable1.xml"))
            self.assertEqual(pivot.attrib["name"], "RevenueByStore")
            records = ET.fromstring(z.read("xl/pivotCache/pivotCacheRecords1.xml"))
            self.assertEqual(len(records), 1200)
            self.assertTrue(all(len(r) == 14 for r in records))
            revenue = sum(float(list(r)[9].attrib["v"]) for r in records)
            self.assertAlmostEqual(revenue, 230509.25, places=2)
            orders = ET.fromstring(z.read("xl/worksheets/sheet2.xml"))
            cells = {c.attrib["r"]: c for c in orders.findall(".//s:c", NS)}
            self.assertEqual(cells["J6"].find("s:f", NS).text, "G6/100")
            self.assertEqual(cells["M1205"].find("s:f", NS).text, "L1205*I1205")

    def test_checked_in_results(self):
        results = json.loads((ROOT / "data/results.json").read_text())
        self.assertEqual(results["summary"]["revenue_cents"], 23050925)
        self.assertEqual(results["summary"]["otif_orders"], 560)
        self.assertEqual(results["quality"]["rejected_lines"], 4)
        self.assertIn("230,509.25", (ROOT / "docs/index.html").read_text())


if __name__ == "__main__":
    unittest.main()
