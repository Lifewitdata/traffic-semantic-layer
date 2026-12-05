-- Analyst A — GA4-style bounce rate (the GOVERNED definition).
-- bounce_rate = 1 - engaged_sessions / sessions
-- Engaged = duration > 10s OR 2+ pageviews OR a conversion event
-- (save_home, contact_agent, tour_request). See
-- docs/metric_conflict_case_study.md and metrics_traffic.yml.
-- This is the definition the semantic layer standardises on.
-- Run against the built marts (DuckDB: dbt_project/traffic.duckdb).

select
    channel,
    count(*) as sessions,
    sum(is_engaged) as engaged_sessions,
    round(1 - sum(is_engaged) * 1.0 / count(*), 4) as bounce_rate_governed
from main_marts.fct_sessions
group by channel
order by sessions desc;
