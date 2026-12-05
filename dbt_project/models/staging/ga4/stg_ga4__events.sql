{{
  config(
    materialized='view'
  )
}}

{#
  stg_ga4__events — one row per GA4 event, cleaned.

  Production note: in the real GA4 BigQuery export, ga_session_id lives
  inside event_params (an array of key/value structs) and must be
  unnested, e.g.:
      (select value.int_value from unnest(event_params)
        where key = 'ga_session_id') as ga_session_id
  and event_timestamp is microseconds since epoch. The synthetic seed
  used locally is already flattened to that shape (same column names,
  same grain), so this model does the remaining staging work —
  casting, channel derivation, dedupe — without faking an unnest
  over data that has no nested column.
#}

with source_events as (

{% if target.type == 'bigquery' %}
    -- BigQuery has no varchar / integer: STRING / INT64 instead.
    select
        cast(event_date as string) as event_date_raw,
        cast(event_timestamp as timestamp) as event_timestamp,
        cast(event_name as string) as event_name,
        cast(user_pseudo_id as string) as user_pseudo_id,
        cast(ga_session_id as string) as ga_session_id,
        cast(source as string) as source,
        cast(medium as string) as medium,
        cast(device_category as string) as device_category,
        cast(geo_state_code as string) as geo_state_code,
        cast(page_type as string) as page_type,
        cast(page_location as string) as page_location,
        cast(engagement_time_msec as int64) as engagement_time_msec
    from {{ ref('ga4_events_raw') }}
{% else %}
    select
        cast(event_date as varchar) as event_date_raw,
        cast(event_timestamp as timestamp) as event_timestamp,
        cast(event_name as varchar) as event_name,
        cast(user_pseudo_id as varchar) as user_pseudo_id,
        cast(ga_session_id as varchar) as ga_session_id,
        cast(source as varchar) as source,
        cast(medium as varchar) as medium,
        cast(device_category as varchar) as device_category,
        cast(geo_state_code as varchar) as geo_state_code,
        cast(page_type as varchar) as page_type,
        cast(page_location as varchar) as page_location,
        cast(engagement_time_msec as integer) as engagement_time_msec
    from {{ ref('ga4_events_raw') }}
{% endif %}

),

cleaned as (

    select
        -- event_date in the seed is YYYYMMDD; keep a real date as well
        cast(substr(event_date_raw, 1, 4) || '-' || substr(event_date_raw, 5, 2) || '-' || substr(event_date_raw, 7, 2) as date) as event_date,
        event_timestamp,
        event_name,
        user_pseudo_id,
        ga_session_id,
        user_pseudo_id || '_' || ga_session_id as session_id,
        lower(source) as source,
        lower(medium) as medium,
        {{ channel_grouping('source', 'medium') }} as channel,
        lower(device_category) as device_category,
        upper(geo_state_code) as geo_state_code,
        page_type,
        page_location,
        engagement_time_msec
    from source_events

),

deduped as (

    select
        *,
        row_number() over (
            partition by user_pseudo_id, ga_session_id, event_timestamp, event_name, page_type
            order by event_timestamp
        ) as _dup_rank
    from cleaned

)

select
    row_number() over (order by event_timestamp, session_id, event_name) as event_id,
    session_id,
    user_pseudo_id,
    ga_session_id,
    event_date,
    event_timestamp,
    event_name,
    source,
    medium,
    channel,
    device_category,
    geo_state_code,
    page_type,
    page_location,
    engagement_time_msec
from deduped
where _dup_rank = 1
