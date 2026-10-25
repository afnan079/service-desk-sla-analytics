"""Service desk metrics from a ticket export. Standard library only."""
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import median

# Resolution targets in hours, by priority.
SLA_HOURS = {"P1": 4, "P2": 8, "P3": 24, "P4": 72}
COLUMNS = ("ticket_id", "opened", "resolved", "priority", "category", "asset",
           "escalated", "reopened", "contacts")


@dataclass(frozen=True)
class Ticket:
    ticket_id: str
    opened: datetime
    resolved: datetime | None
    priority: str
    category: str
    asset: str
    escalated: bool
    reopened: bool
    contacts: int

    def hours(self, now):
        return ((self.resolved or now) - self.opened).total_seconds() / 3600

    def breached(self, now):
        """Open tickets count as breached as soon as they pass their target."""
        return self.hours(now) > SLA_HOURS[self.priority]

    @property
    def first_contact(self):
        return bool(self.resolved) and self.contacts == 1 and not self.escalated and not self.reopened


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"missing columns: {', '.join(missing)}")
        tickets = []
        for line, r in enumerate(reader, start=2):
            try:
                t = Ticket(r["ticket_id"], datetime.fromisoformat(r["opened"]),
                           datetime.fromisoformat(r["resolved"]) if r["resolved"] else None,
                           r["priority"], r["category"], r["asset"],
                           r["escalated"] == "yes", r["reopened"] == "yes", int(r["contacts"]))
            except ValueError as e:
                raise ValueError(f"line {line}: {e}") from e
            if t.priority not in SLA_HOURS:
                raise ValueError(f"line {line}: unknown priority {t.priority!r}")
            if t.resolved and t.resolved < t.opened:
                raise ValueError(f"line {line}: resolved before it was opened")
            tickets.append(t)
    return tickets


def pct(part, whole):
    return round(100 * part / whole, 1) if whole else None


def summarize(tickets, now):
    closed = [t for t in tickets if t.resolved]
    # Open tickets still inside their target have no outcome yet, so they stay out of the SLA rate.
    judged = [t for t in tickets if t.resolved or t.breached(now)]
    by_priority = {}
    for p in SLA_HOURS:
        group = [t for t in judged if t.priority == p]
        done = [t.hours(now) for t in closed if t.priority == p]
        by_priority[p] = {"tickets": sum(t.priority == p for t in tickets), "target_hours": SLA_HOURS[p],
                          "sla_met_pct": pct(sum(not t.breached(now) for t in group), len(group)),
                          "median_hours": round(median(done), 1) if done else None}
    return {"tickets": len(tickets), "open": len(tickets) - len(closed),
            "open_breached": sum(not t.resolved and t.breached(now) for t in tickets),
            "sla_met_pct": pct(sum(not t.breached(now) for t in judged), len(judged)),
            "first_contact_pct": pct(sum(t.first_contact for t in closed), len(closed)),
            "reopen_pct": pct(sum(t.reopened for t in closed), len(closed)),
            "escalation_pct": pct(sum(t.escalated for t in tickets), len(tickets)),
            "by_priority": by_priority,
            "by_category": Counter(t.category for t in tickets).most_common()}


def problem_candidates(tickets, window_days=7, threshold=4):
    """Same category on the same asset, `threshold` times inside the window: likely one root cause."""
    groups = defaultdict(list)
    for t in tickets:
        if t.asset:
            groups[t.category, t.asset].append(t)
    found = []
    for (category, asset), items in groups.items():
        items.sort(key=lambda t: t.opened)
        best, start = [], 0
        for end in range(len(items)):
            while items[end].opened - items[start].opened > timedelta(days=window_days):
                start += 1
            if end - start + 1 > len(best):
                best = items[start:end + 1]
        if len(best) >= threshold:
            found.append({"category": category, "asset": asset, "count": len(best),
                          "first": best[0].opened.date().isoformat(), "last": best[-1].opened.date().isoformat(),
                          "tickets": [t.ticket_id for t in best]})
    return sorted(found, key=lambda x: -x["count"])
