{{
  config(
    materialized='table'
  )
}}

-- time_spine: required by MetricFlow. One row per day, covering the
-- full traffic period 2025-01-01..2025-03-31. Grain: one row per
-- date (date_day). Built from dim_date so the spine and the date
-- dimension can never drift apart.

select
    date_day as date_day
from {{ ref('dim_date') }}
