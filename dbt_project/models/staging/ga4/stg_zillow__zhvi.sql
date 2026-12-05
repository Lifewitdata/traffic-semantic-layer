{{
  config(
    materialized='view'
  )
}}

-- stg_zillow__zhvi: real Zillow Research ZHVI, long format.
-- One row per state per month-end. Grain: monthly, state.
-- Source file and window are documented in _ga4__sources.yml and in
-- scripts/load_zillow_seed.py (2023-04..2025-03 in this repo).

{% if target.type == 'bigquery' %}
-- BigQuery has no varchar / double: STRING / FLOAT64 instead.
select
    cast(state_code as string) as state_code,
    cast(state_name as string) as state_name,
    cast(zhvi_month as date) as zhvi_month,
    cast(zhvi_value as float64) as zhvi_value
from {{ ref('zillow_zhvi_state') }}
{% else %}
select
    cast(state_code as varchar) as state_code,
    cast(state_name as varchar) as state_name,
    cast(zhvi_month as date) as zhvi_month,
    cast(zhvi_value as double) as zhvi_value
from {{ ref('zillow_zhvi_state') }}
{% endif %}
