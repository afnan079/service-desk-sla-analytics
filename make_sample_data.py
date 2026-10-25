"""Writes synthetic tickets to sample_data/tickets.csv. Seeded, so the output never changes."""
import csv
import random
from datetime import datetime, timedelta

rng = random.Random(42)
MIX = [("Password reset", 24, "P3"), ("Account lockout", 14, "P3"), ("Outlook / Microsoft 365", 18, "P3"),
       ("VPN", 13, "P2"), ("Printer", 12, "P4"), ("Hardware", 9, "P3"), ("Software install", 7, "P4"),
       ("Network outage", 3, "P1")]
SLA = {"P1": 4, "P2": 8, "P3": 24, "P4": 72}
start = datetime(2026, 9, 1, 8)
end = datetime(2026, 10, 1, 9)
rows = []


def add(opened, category, priority, asset):
    easy = category in ("Password reset", "Account lockout")
    escalated = rng.random() < (0.04 if easy else 0.18)
    hours = SLA[priority] * rng.lognormvariate(-1.9 if easy else -0.95, 0.75) * (1.8 if escalated else 1)
    resolved = opened + timedelta(minutes=round(hours * 60))
    contacts = 1 if rng.random() < (0.85 if easy else 0.45) and not escalated else rng.randint(2, 5)
    rows.append([opened, resolved if resolved < end else None, priority, category, asset, escalated,
                 rng.random() < 0.05, contacts])


for _ in range(240):
    category, _, priority = rng.choices(MIX, [m[1] for m in MIX])[0]
    opened = start + timedelta(days=rng.randrange(30), minutes=rng.randrange(600))
    prefix = "PRN" if category == "Printer" else "WS"
    add(opened, category, priority, f"{prefix}-{rng.randrange(1, 13 if prefix == 'PRN' else 160):03}")
# One planted recurring fault for the problem finder to catch.
for d in (14, 14, 15, 16, 17, 18):
    add(start + timedelta(days=d, minutes=rng.randrange(480)), "Printer", "P4", "PRN-014")

rows.sort(key=lambda r: r[0])
with open("sample_data/tickets.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["ticket_id", "opened", "resolved", "priority", "category", "asset", "escalated", "reopened", "contacts"])
    for i, (o, r, p, c, a, e, re, n) in enumerate(rows, 1001):
        w.writerow([f"INC{i}", o.isoformat(), r.isoformat() if r else "", p, c, a,
                    "yes" if e else "no", "yes" if re else "no", n])
