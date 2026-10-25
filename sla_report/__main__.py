"""python -m sla_report tickets.csv [--now 2026-10-01T09:00] [-o report.md]"""
import argparse
import sys
from datetime import datetime

from .metrics import load, problem_candidates, summarize


def show(value, unit="%"):
    return "n/a" if value is None else f"{value}{unit}"


def render(s, problems, now):
    out = [f"# Service desk report, as of {now:%Y-%m-%d %H:%M}", "",
           "| Metric | Value |", "| --- | --- |",
           f"| Tickets | {s['tickets']} ({s['open']} open, {s['open_breached']} of those past SLA) |",
           f"| SLA met | {show(s['sla_met_pct'])} |",
           f"| First-contact resolution | {show(s['first_contact_pct'])} |",
           f"| Reopened | {show(s['reopen_pct'])} |", f"| Escalated | {show(s['escalation_pct'])} |", "",
           "## By priority", "", "| Priority | Tickets | Target | SLA met | Median resolution |",
           "| --- | --- | --- | --- | --- |"]
    out += [f"| {p} | {d['tickets']} | {d['target_hours']} h | {show(d['sla_met_pct'])} | {show(d['median_hours'], ' h')} |"
            for p, d in s["by_priority"].items()]
    out += ["", "## Volume by category", "", "| Category | Tickets |", "| --- | --- |"]
    out += [f"| {c} | {n} |" for c, n in s["by_category"]]
    out += ["", "## Problem candidates", ""]
    out += [f"- **{p['category']} on {p['asset']}**: {p['count']} tickets, {p['first']} to {p['last']} "
            f"({', '.join(p['tickets'])})" for p in problems] or ["None found."]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(prog="sla_report")
    ap.add_argument("csv")
    ap.add_argument("--now", type=datetime.fromisoformat, default=datetime.now())
    ap.add_argument("-o", "--output")
    a = ap.parse_args()
    try:
        tickets = load(a.csv)
    except (OSError, ValueError) as e:
        sys.exit(f"error: {e}")
    text = render(summarize(tickets, a.now), problem_candidates(tickets), a.now)
    if a.output:
        with open(a.output, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
