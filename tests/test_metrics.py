import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from sla_report.metrics import Ticket, load, problem_candidates, summarize

NOW = datetime(2026, 9, 30, 12)


def ticket(i=1, opened=NOW - timedelta(days=5), hours=1.0, priority="P3", category="VPN", asset="WS-1",
           escalated=False, reopened=False, contacts=1):
    resolved = None if hours is None else opened + timedelta(hours=hours)
    return Ticket(f"INC{i}", opened, resolved, priority, category, asset, escalated, reopened, contacts)


class Metrics(unittest.TestCase):
    def test_exactly_on_target_is_met(self):
        self.assertFalse(ticket(hours=24).breached(NOW))
        self.assertTrue(ticket(hours=24.01).breached(NOW))

    def test_open_ticket_past_target_counts_against_sla(self):
        s = summarize([ticket(hours=1), ticket(hours=None)], NOW)
        self.assertEqual((s["sla_met_pct"], s["open_breached"]), (50.0, 1))

    def test_open_ticket_inside_target_is_not_judged_yet(self):
        s = summarize([ticket(hours=30), ticket(opened=NOW - timedelta(hours=1), hours=None)], NOW)
        self.assertEqual(s["sla_met_pct"], 0.0)

    def test_first_contact_excludes_escalated_and_reopened(self):
        s = summarize([ticket(), ticket(escalated=True), ticket(reopened=True), ticket(contacts=2)], NOW)
        self.assertEqual(s["first_contact_pct"], 25.0)

    def test_empty_export(self):
        self.assertIsNone(summarize([], NOW)["sla_met_pct"])

    def test_problem_needs_same_asset_inside_window(self):
        near = [ticket(i, NOW - timedelta(days=i)) for i in range(4)]
        spread = [ticket(i, NOW - timedelta(days=10 * i)) for i in range(4)]
        self.assertEqual(problem_candidates(near)[0]["count"], 4)
        self.assertEqual(problem_candidates(spread), [])

    def test_bad_rows_name_the_line(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.csv"
            p.write_text("ticket_id,opened,resolved,priority,category,asset,escalated,reopened,contacts\n"
                         "INC1,2026-09-02T09:00,2026-09-01T09:00,P3,VPN,,no,no,1\n")
            with self.assertRaisesRegex(ValueError, "line 2"):
                load(p)


if __name__ == "__main__":
    unittest.main()
