{{
  config(
    materialized='view'
  )
}}

{#
  int_ga4__sessions_built — sessionization.

  Session key: user_pseudo_id + ga_session_id (the GA4 session id).
  This is the GA4-native session definition: GA4 itself assigns
  ga_session_id, and a session ends after 30 minutes of inactivity
  (the GA4 session timeout). Because the seed carries GA4's own
  session id, we do NOT re-derive sessions from a 30-minute gap here
  — instead we group by the GA4 session id and document the rule.
  If a source ever arrived without ga_session_id, the fallback would
  be a gap-and-island sessionization on event_timestamp with a
  30-minute inactivity threshold; that logic is NOT applied here
  because it would double-count GA4's own sessions.

  Midnight spanning: a GA4 session that crosses midnight keeps its
  original ga_session_id and is dated by its FIRST event
  (session_date = date(min(event_timestamp))). It is counted once,
  on its start date — it is not split across days. This is the GA4
  convention and is stated in metric_catalog.md so the daily
  session count reconciles.
#}

with events as (

    select * from {{ ref('stg_ga4__events') }}

),

session_grain as (

    select
        session_id,
        user_pseudo_id,
        ga_session_id,
        min(event_timestamp) as session_start_ts,
        max(event_timestamp) as session_end_ts,
        cast(min(event_timestamp) as date) as session_date,
        count(*) as event_count,
        sum(case when event_name = 'page_view' then 1 else 0 end) as pageview_count,
        -- channel / device / state are session attributes: take the
        -- value from the first event so a session has exactly one.
        max(case when event_name = 'page_view' then channel end) as channel,
        max(device_category) as device_category,
        max(geo_state_code) as geo_state_code
    from events
    group by session_id, user_pseudo_id, ga_session_id

)

select
    session_id,
    user_pseudo_id,
    ga_session_id,
    session_date,
    session_start_ts,
    session_end_ts,
    -- whole seconds between first and last event; a single-event
    -- session has duration 0 by this measure (see engagement model:
    -- it can still be engaged via a conversion event).
    -- DuckDB: date_diff('second', start, end). BigQuery: DATE_DIFF(end, start, SECOND).
{% if target.type == 'bigquery' %}
    cast(date_diff(session_end_ts, session_start_ts, second) as int64) as session_duration_seconds,
{% else %}
    cast(date_diff('second', session_start_ts, session_end_ts) as integer) as session_duration_seconds,
{% endif %}
    event_count,
    pageview_count,
    channel,
    device_category,
    geo_state_code
from session_grain
