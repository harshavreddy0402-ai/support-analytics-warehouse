import sqlite3
import tempfile
import unittest
from pathlib import Path

from warehouse import ROOT, build_warehouse


class WarehouseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name)/"warehouse.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_kpis(self):
        rows = {r["team_name"]: r for r in build_warehouse(self.db)}
        self.assertEqual(rows["Platform Support"], {
            "year": 2026,"month": 12,"team_name": "Platform Support",
            "opened_tickets": 4,"resolved_tickets": 3,"open_tickets": 1,
            "avg_resolution_hours": 8.0,"resolved_sla_breaches": 1,"resolved_sla_met_pct": 66.67})
        self.assertEqual(rows["Client Services"]["avg_resolution_hours"], 21.0)
        self.assertEqual(rows["Client Services"]["resolved_sla_breaches"], 1)
        self.assertEqual(rows["Client Services"]["resolved_sla_met_pct"], 66.67)

    def test_star_schema_integrity(self):
        build_warehouse(self.db)
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM fact_ticket").fetchone()[0], 8)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM fact_ticket WHERE resolved_date_key IS NULL").fetchone()[0], 2)

    def test_rebuild_is_repeatable(self):
        self.assertEqual(build_warehouse(self.db), build_warehouse(self.db))

    def test_unknown_dimension_rolls_back(self):
        before = build_warehouse(self.db)
        invalid = Path(self.tmp.name)/"invalid.csv"
        invalid.write_text((ROOT/"tickets.csv").read_text().replace("C001,T01","MISSING,T01"))
        with self.assertRaises(ValueError):
            build_warehouse(self.db,tickets=invalid)
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM fact_ticket").fetchone()[0], 8)


if __name__ == "__main__":
    unittest.main()
