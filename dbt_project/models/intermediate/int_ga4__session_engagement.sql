{{
  config(
    materialized='view'
  )
}}

{#
  int_ga4__session_engagement — the ONE place engagement is decided.

  Engaged session (GA4 rule, verbatim):
    session_duration_seconds > 10
    OR pageview_count >= 2
    OR a conversion event occurred in the session
       (save_home, contact_agent, tour_request)

  Legacy bounce (the old definition, kept only for the case study):
    pageview_count = 1   (a single-page session)

  Governed bounce (the definition this project standardises on):
    1 - engaged_sessions / sessions

  A single-page session CAN be engaged — e.g. a Paid Search visitor
  lands on one listing, spends 40 seconds, and contacts the agent.
  That session is a legacy bounce but NOT a governed bounce. That
  difference is the whole point of docs/metric_conflict_case_study.md.
  Nothing downstream re-implements this logic; fct_sessions just
  carries the flags.
#}

with sessions as (

    select * from {{ ref('int_ga4__sessions_built') }}

),

events as (

    select * from {{ ref('stg_ga4__events') }}

),

conversion_flags as (

    select
        session_id,
        max(case when event_name = 'save_home' then 1 else 0 end) as has_saved_home,
        max(case when event_name = 'contact_agent' then 1 else 0 end) as has_contact_agent,
        max(case when event_name = 'tour_request' then 1 else 0 end) as has_tour_request
    from events
    group by session_id

)

select
    s.session_id,
    s.user_pseudo_id,
    s.session_date,
    s.session_start_ts,
    s.session_end_ts,
    s.session_duration_seconds,
    s.event_count,
    s.pageview_count,
    s.channel,
    s.device_category,
    s.geo_state_code,
    coalesce(c.has_saved_home, 0) as has_saved_home,
    coalesce(c.has_contact_agent, 0) as has_contact_agent,
    coalesce(c.has_tour_request, 0) as has_tour_request,
    -- Primary conversion (lead): contact_agent OR tour_request.
    case when coalesce(c.has_contact_agent, 0) = 1 or coalesce(c.has_tour_request, 0) = 1
        then 1 else 0 end as has_conversion,
    -- GA4 engaged rule (see header).
    case
        when s.session_duration_seconds > 10 then 1
        when s.pageview_count >= 2 then 1
        when coalesce(c.has_saved_home, 0) = 1 then 1
        when coalesce(c.has_contact_agent, 0) = 1 then 1
        when coalesce(c.has_tour_request, 0) = 1 then 1
        else 0
    end as is_engaged,
    -- Legacy single-page definition, for the case study only.
    case when s.pageview_count = 1 then 1 else 0 end as is_bounced_legacy
from sessions s
left join conversion_flags c
    on s.session_id = c.session_id
