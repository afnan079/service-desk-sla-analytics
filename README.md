# Service Desk SLA Analytics

[![tests](https://github.com/afnan079/service-desk-sla-analytics/actions/workflows/tests.yml/badge.svg)](https://github.com/afnan079/service-desk-sla-analytics/actions)

Reads a ticket export and reports SLA compliance, first-contact resolution and repeat faults that should become a problem record.

```bash
python -m sla_report sample_data/tickets.csv --now 2026-10-01T09:00
```

Python 3.10 or later, with nothing to install. [See the full sample report](docs/sample-report.md).

> The 246 tickets are synthetic, made by `make_sample_data.py`. They are not from a real service desk.

## What it found in the sample data

| Metric | Value |
| --- | --- |
| SLA met | 90.5% |
| First-contact resolution | 60.7% |
| Escalated | 7.7% |

It also flagged printer PRN-014, with 6 tickets in 5 days. That fault was planted in the data to show the check works.

## How the numbers are defined

- **SLA met:** resolved within target. An open ticket past its target counts as a miss. An open ticket still inside its target is left out, because it has no result yet.
- **First-contact resolution:** resolved in one contact, never escalated and never reopened.
- **Problem candidate:** 4 or more tickets in the same category, on the same asset, within 7 days.

## Tests

7 tests, run with `python -m unittest discover -s tests`.

## Limits

SLA clocks run around the clock. Business hours and "waiting on customer" pauses are not modelled. To load a ServiceNow or Jira export, change its columns to match the sample.
