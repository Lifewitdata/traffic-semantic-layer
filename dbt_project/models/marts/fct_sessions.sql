{% if target.type == 'bigquery' %}
{{ config(
    materialized='incremental',
    unique_key='session_id',
    partition_by={'field': 'session_date', 'data_type': 'date', 'granularity': 'day'},
    incremental_strategy='insert_overwrite'
) }}
{% else %}
{{ config(
    materialized='incremental',
    unique_key='session_id',
    incremental_strategy='delete+insert'
) }}
{% endif %}

{#
  fct_sessions — one row per session. The fact table the semantic
  layer and the BI dashboard read. Grain: one row per session_id.

  Incremental: on a re-run only sessions with session_date after the
  current max(session_date) are processed (is_incremental block
  below). BigQuery uses insert_overwrite partitioned by session_date;
  DuckDB (local) uses delete+insert with the same unique_key —
  same grain, same result, different engine strategy. See README.md.

  Flags (is_engaged, has_conversion, ...) come from
  int_ga4__session_engagement — this model does not re-decide them.
  home_value_tier and zhvi_value come from dim_geo, joined on state.
#}

with sessions as (

    select * from {{ ref('int_ga4__session_engagement') }}

),

geo as (

    select state_code, home_value_tier, zhvi_latest
    from {{ ref('dim_geo') }}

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
    s.geo_state_code as state_code,
    coalesce(g.home_value_tier, 'Unknown') as home_value_tier,
    g.zhvi_latest as zhvi_value,
    s.has_saved_home,
    s.has_contact_agent,
    s.has_tour_request,
    s.has_conversion,
    s.is_engaged,
    s.is_bounced_legacy,
    -- governed bounce flag: 1 when NOT engaged (bounce = 1 - engaged/sessions)
    case when s.is_engaged = 1 then 0 else 1 end as is_bounced_governed
from sessions s
left join geo g
    on s.geo_state_code = g.state_code

{% if is_incremental() %}
where s.session_date > (select max(session_date) from {{ this }})
{% endif %}
