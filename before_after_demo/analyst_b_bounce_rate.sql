-- Analyst B — legacy bounce rate (RETIRED, for comparison only).
-- bounce_rate_legacy = single-page sessions / sessions
-- A session counts as a bounce if it has exactly 1 pageview, no
-- matter how long the visitor stayed or whether they contacted an
-- agent. This is the old definition the case study retires — it
-- overstates bounce for high-intent channels, because a Paid Search
-- visitor can land on ONE listing, spend 40 seconds, and contact
-- the agent, and still be called a bounce.
-- Run against the built marts (DuckDB: dbt_project/traffic.duckdb).

select
    channel,
    count(*) as sessions,
    sum(is_bounced_legacy) as single_page_sessions,
    round(sum(is_bounced_legacy) * 1.0 / count(*), 4) as bounce_rate_legacy
from main_marts.fct_sessions
group by channel
order by sessions desc;
