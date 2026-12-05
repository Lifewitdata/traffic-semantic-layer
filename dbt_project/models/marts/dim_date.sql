{{
  config(
    materialized='table'
  )
}}

-- dim_date: one row per day, 2025-01-01..2025-03-31 (the traffic period).
-- Grain: one row per date. Used as the date dimension for fct_sessions
-- and as the basis for the MetricFlow time spine (see time_spine.sql).

{% if target.type == 'bigquery' %}

with spine as (
    select date_day
    from unnest(generate_date_array(date '2025-01-01', date '2025-03-31', interval 1 day)) as date_day
)

{% else %}

with spine as (
    select cast(d as date) as date_day
    from generate_series(date '2025-01-01', date '2025-03-31', interval 1 day) as t(d)
)

{% endif %}

{% if target.type == 'bigquery' %}
select
    date_day as date_key,
    date_day,
    extract(year from date_day) as year,
    extract(month from date_day) as month,
    extract(day from date_day) as day_of_month,
    extract(quarter from date_day) as quarter,
    -- BigQuery DAYOFWEEK is 1=Sunday..7=Saturday; subtract 1 to match DuckDB 0=Sunday..6=Saturday
    extract(dayofweek from date_day) - 1 as day_of_week,
    case when extract(dayofweek from date_day) in (1, 7) then 1 else 0 end as is_weekend,
    date_trunc(date_day, month) as month_start_date
from spine
{% else %}
select
    date_day as date_key,
    date_day,
    extract(year from date_day) as year,
    extract(month from date_day) as month,
    extract(day from date_day) as day_of_month,
    extract(quarter from date_day) as quarter,
    extract(dow from date_day) as day_of_week,  -- 0 = Sunday in DuckDB
    case when extract(dow from date_day) in (0, 6) then 1 else 0 end as is_weekend,
    date_trunc('month', date_day) as month_start_date
from spine
{% endif %}
