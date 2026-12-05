# Metric conflict case study: two bounce rates

## Before

Marketing and Product both reported "bounce rate" for Q1 2025
(2025-01-01–2025-03-31, 2,600 sessions) — and disagreed by
15.61 percentage points.

| Channel | Sessions | Analyst A (governed) | Analyst B (legacy) | Gap (pp) |
|---|---:|---:|---:|---:|
| Organic Search | 711 | 26.44% | 38.12% | 11.67 |
| Paid Search | 554 | 27.44% | 54.51% | 27.08 |
| Direct | 433 | 18.48% | 32.56% | 14.09 |
| Organic Social | 249 | 48.59% | 60.64% | 12.05 |
| Paid Social | 220 | 45.00% | 55.45% | 10.45 |
| Referral | 158 | 26.58% | 43.04% | 16.46 |
| Email | 157 | 11.46% | 25.48% | 14.01 |
| Display | 118 | 57.63% | 66.95% | 9.32 |
| **Overall** | **2,600** | **29.54%** | **45.15%** | **15.61** |

The two definitions:

- **Analyst A (governed):** `bounce_rate = 1 - engaged_sessions / sessions`.
  Engaged = duration > 10s OR 2+ pageviews OR a conversion event.
- **Analyst B (legacy):** `bounce_rate_legacy = single-page sessions / sessions`.

Both queries are in `before_after_demo/` (`analyst_a_bounce_rate.sql`,
`analyst_b_bounce_rate.sql`) and both run against the same built
mart, `fct_sessions`. The notebook `comparison.ipynb` reproduces
this table from the DuckDB file — the divergence is computed, not
asserted.

## What was actually happening

A Paid Search visitor lands on **one** listing, spends 40 seconds
reading it, and contacts the agent. Analyst B calls that a bounce
(one pageview). Analyst A calls it engaged (long visit + a lead).
Paid Search has the most such sessions, so it has the biggest gap:
27.08 pp. The legacy definition was punishing exactly the channel
that brings the most leads — Paid Search converts at 12.64%, the
second-highest of any channel, while its legacy bounce rate made it
look like the second-worst.

Display is the opposite lesson: governed 57.63% vs legacy 66.95%
is the smallest gap (9.32 pp), because Display visitors rarely
engage at all. Both definitions agree Display is weak traffic; the
argument was never about Display.

The gap is not a one-market artefact either. By home-value tier:

| Tier | Sessions | Governed | Legacy | Gap (pp) | Avg duration |
|---|---:|---:|---:|---:|---:|
| High | 1,122 | 26.74% | 45.19% | 18.45 | 77.0s |
| Mid | 1,017 | 30.78% | 43.95% | 13.18 | 65.6s |
| Low | 461 | 33.62% | 47.72% | 14.10 | 58.6s |

High-tier sessions research longer (77.0s on average), so more of
their single-page sessions are engaged — the largest tier gap
(18.45 pp) is in the High tier, where the homes are most expensive
and the research is longest.

## After

One governed definition, decided with Marketing and Product
(see `stakeholder_discovery.md`):

**bounce_rate = 1 − engaged_sessions / sessions.**

- It lives in exactly two places: the engagement flags in
  `int_ga4__session_engagement.sql` and the metric in
  `metrics_traffic.yml`. The dashboard, the AI assistant, and this
  case study all read those two places.
- The legacy definition stays in the semantic layer only as
  `bounce_rate_legacy`, labelled retired, so the difference can
  always be shown — and so no one can silently slip it back onto
  a dashboard.
- The singular test `assert_bounce_plus_engaged_equals_total`
  enforces engaged + governed-bounced = total, per channel, on
  every build. If engagement logic ever double-counts or drops a
  session, the build fails.

## The decision, in one line

A visit that contacts an agent is a lead, not a bounce — so bounce
is defined by engagement, not by page count.
