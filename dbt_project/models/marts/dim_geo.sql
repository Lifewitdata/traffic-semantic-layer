{{
  config(
    materialized='table'
  )
}}

{#
  dim_geo: one row per state, joined to Zillow ZHVI.

  Home-value tier — derived FROM the data, not from round numbers:
    The tier thresholds are the tertiles of ZHVI on 2025-03-31
    (the latest traffic month) across all 51 states + DC:
      p33 = $294,609.41,  p67 = $417,025.82
      (computed from the real ZHVI file; see docs/metric_catalog.md
      and scripts/load_zillow_seed.py for how to reproduce them)
    Low  tier: ZHVI <  $294,609
    Mid  tier: ZHVI $294,609 – $417,026
    High tier: ZHVI >  $417,026
  The thresholds are written out here (not re-derived in SQL) so the
  tier is stable and auditable; if the ZHVI vintage changes, recompute
  the tertiles and update the two numbers + the catalog together.

  zhvi_latest is the 2025-03-31 ZHVI. zhvi_2025_01 is the 2025-01-31
  value, so the 2-month change in the traffic quarter is visible.
  Grain: one row per state_code (50 states + DC = 51 rows).
#}

with mapping as (

    select state_name, state_code
    from {{ ref('state_code_mapping') }}

),

zhvi_latest as (

    select state_code, zhvi_value as zhvi_latest
    from {{ ref('stg_zillow__zhvi') }}
    where zhvi_month = date '2025-03-31'

),

zhvi_jan as (

    select state_code, zhvi_value as zhvi_2025_01
    from {{ ref('stg_zillow__zhvi') }}
    where zhvi_month = date '2025-01-31'

)

select
    m.state_code as state_key,
    m.state_code,
    m.state_name,
    l.zhvi_latest,
    j.zhvi_2025_01,
    l.zhvi_latest - j.zhvi_2025_01 as zhvi_change_q1_2025,
    case
        when l.zhvi_latest < 294609 then 'Low'
        when l.zhvi_latest <= 417026 then 'Mid'
        else 'High'
    end as home_value_tier
from mapping m
left join zhvi_latest l on m.state_code = l.state_code
left join zhvi_jan j on m.state_code = j.state_code
