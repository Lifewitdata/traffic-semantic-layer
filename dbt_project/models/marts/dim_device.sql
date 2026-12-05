{{
  config(
    materialized='table'
  )
}}

-- dim_device: one row per device category.
-- Grain: one row per device_category (mobile / desktop / tablet).

with devices as (

    select distinct device_category
    from {{ ref('int_ga4__session_engagement') }}

)

select
    device_category as device_key,
    device_category,
    case device_category
        when 'mobile' then 'Phone'
        when 'desktop' then 'Desktop / laptop'
        when 'tablet' then 'Tablet'
        else 'Other'
    end as device_description
from devices
