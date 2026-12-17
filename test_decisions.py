"""Boundary cases for SLA recovery."""
import unittest
import portal


class DecisionTests(unittest.TestCase):
    def test_empty_snapshot(self):
        self.assertEqual(list(portal.decision_rows([])), [])

    def test_boundary_and_render(self):
        rows = [dict(team_name="A", year=2026, month=1, resolved_tickets=n, resolved_sla_breaches=b, open_tickets=2) for n,b in [(19,1),(20,1),(0,0)]]
        result = list(portal.decision_rows(rows))
        self.assertEqual([r["needed_on_time"] for r in result], [1,0,1])
        app = portal.project("Test", "", "#000", "fixture", {
            "records": portal.page("Source", "", rows=rows)})
        portal.add_analysis(app)
        self.assertIn("SLA recovery", portal.render(app, {"page":"analysis"}))


if __name__ == "__main__":
    unittest.main()
