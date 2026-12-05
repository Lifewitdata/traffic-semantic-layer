{% if target.type == 'bigquery' %}
{{ config(
    materialized='incremental',
    unique_key='event_id',
    partition_by={'field': 'event_date', 'data_type': 'date', 'granularity': 'day'},
    cluster_by=['event_name'],
    incremental_strategy='insert_overwrite'
) }}
{% else %}
{{ config(
    materialized='incremental',
    unique_key='event_id',
    incremental_strategy='delete+insert'
) }}
{% endif %}

{#
  fct_events — one row per event. Grain: one row per event_id.
  Incremental on event_date, same pattern as fct_sessions.
  BigQuery: partitioned by event_date, clustered by event_name
  (the two filters the AI/BI queries use most). DuckDB local:
  delete+insert with unique_key event_id.
#}

select
    event_id,
    session_id,
    user_pseudo_id,
    event_date,
    event_timestamp,
    event_name,
    channel,
    device_category,
    geo_state_code as state_code,
    page_type,
    page_location,
    engagement_time_msec
from {{ ref('stg_ga4__events') }}

{% if is_incremental() %}
where event_date > (select max(event_date) from {{ this }})
{% endif %}
