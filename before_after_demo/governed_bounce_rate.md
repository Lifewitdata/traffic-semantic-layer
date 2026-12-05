# Governed bounce rate — one definition

## The definition

**bounce_rate = 1 − engaged_sessions / sessions**

A session is **engaged** if it meets the GA4 rule (any one is enough):

- session duration > 10 seconds, OR
- pageviews ≥ 2, OR
- a conversion event occurred (save_home, contact_agent, tour_request)

A session bounces only if it is **not** engaged. This is the only
bounce rate used in the dashboard, in the semantic layer
(`metrics_traffic.yml` → `bounce_rate`), and in the AI interface.

## The retired definition

**bounce_rate_legacy = single-page sessions / sessions**

A session counted as a bounce if it had exactly 1 pageview, whatever
else happened. That definition is kept in the semantic layer only as
`bounce_rate_legacy` so the difference can be shown — it must never
be used for reporting.

## Why the governed one wins

A Paid Search visitor who lands on one listing, spends 40 seconds
there and contacts the agent is a good session, not a bounce. The
legacy definition called it a bounce; the governed definition does
not. The numbers (from the built marts, 2025-01-01–2025-03-31,
2,600 sessions) are in `docs/metric_conflict_case_study.md` and are
reproduced by `comparison.ipynb`:

- Overall: governed **29.54%**, legacy **45.15%** — a 15.61 pp gap.
- Paid Search: governed **27.44%**, legacy **54.51%** — a 27.08 pp gap.
  That is the channel where the old definition misled the most.
- Email: governed **11.46%**, legacy **25.48%**.
- Display: governed **57.63%**, legacy **66.95%** — the smallest gap
  in absolute terms, because Display visitors rarely engage at all.

## The one MetricFlow query

```sql
-- MetricFlow (mf query)
mf query --metrics bounce_rate --group-by channel
```

Equivalent governed SQL on the marts (what the local fallback in
`ai_interface/semantic_client.py` runs):

```sql
select
    channel,
    round(1 - sum(is_engaged) * 1.0 / count(distinct session_id), 4) as bounce_rate
from main_marts.fct_sessions
group by channel;
```

## Ownership

- Owner: Analytics Engineering
- Decided with: Marketing (Paid Search) and Product (Home Search) —
  see `docs/stakeholder_discovery.md`
- If the definition ever changes, change it in exactly one place:
  `int_ga4__session_engagement.sql` (the engagement flags) and
  `metrics_traffic.yml` (the metric). Everything downstream —
  dashboard, AI assistant, case study — reads those two files.
