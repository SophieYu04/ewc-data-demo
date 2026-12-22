import json
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUB, PRV, SITE = ROOT / "data/public", ROOT / "data/private", ROOT / "site"


def j(p, k):
    return json.loads(p.read_text("utf-8"))[k]


class PublicData(unittest.TestCase):
    def setUp(self):
        self.cats = j(PUB / "categories.json", "categories")
        self.merchants = j(PUB / "merchants.json", "merchants")
        self.offers = j(PUB / "offers.json", "offers")

    def test_counts(self):
        self.assertEqual(len(self.merchants), 60)
        self.assertEqual(len(self.offers), 60)
        self.assertEqual(len(self.cats), 10)
        self.assertEqual(set(Counter(m["category"] for m in self.merchants).values()), {6})

    def test_unique_ids_and_refs(self):
        mids = {m["merchant_id"] for m in self.merchants}
        self.assertEqual(len(mids), 60)
        self.assertEqual(len({o["offer_id"] for o in self.offers}), 60)
        for o in self.offers:
            self.assertIn(o["merchant_id"], mids)
            self.assertLessEqual(o["valid_from"], o["valid_to"])

    def test_no_personal_fields_in_public(self):
        text = "".join(p.read_text("utf-8") for p in PUB.iterdir())
        for k in ("employee_id", "points_balance", "@example.com\"", "EMP0"):
            self.assertNotIn(k, text)


class PrivateData(unittest.TestCase):
    def setUp(self):
        self.emps = j(PRV / "employees.json", "employees")

    def test_ten_employees(self):
        self.assertEqual(len(self.emps), 10)

    def test_balances_consistent(self):
        for e in self.emps:
            self.assertEqual(e["points_balance"], sum(t["points"] for t in e["transactions"]), e["employee_id"])
            self.assertEqual(e["points_balance"], sum(l["remaining_points"] for l in e["lots"]))
            self.assertGreaterEqual(e["points_balance"], 0)
            for l in e["lots"]:
                self.assertEqual(l["granted_points"], l["used_points"] + l["expired_points"] + l["remaining_points"])
                if l["expires_on"] < "2026-12-21":
                    self.assertEqual(l["remaining_points"], 0)
            running = 0
            for t in e["transactions"]:
                running += t["points"]
                self.assertEqual(running, t["balance_after"])
                self.assertGreaterEqual(running, 0)

    def test_transactions_not_in_future(self):
        for e in self.emps:
            for t in e["transactions"]:
                self.assertLessEqual(date.fromisoformat(t["date"]), date(2026, 12, 21))


class Site(unittest.TestCase):
    def test_pages_exist(self):
        self.assertTrue((SITE / "index.html").exists())
        self.assertEqual(len(list((SITE / "offers").glob("O*.html"))), 60)
        self.assertEqual(len(list((SITE / "category").glob("*.html"))), 11)

    def test_sitemap(self):
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = ET.parse(SITE / "sitemap.xml").findall("s:url/s:loc", ns)
        self.assertEqual(len(locs), 1 + 1 + 1 + 10 + 60)

    def test_no_private_files_deployed(self):
        names = [p.name.lower() for p in SITE.rglob("*")]
        for bad in ("employees", "transactions", "point_lots"):
            self.assertFalse(any(bad in n for n in names), bad)


if __name__ == "__main__":
    unittest.main()
