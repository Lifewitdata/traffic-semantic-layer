{{
  config(
    materialized='table'
  )
}}

-- dim_channel: one row per channel. Channel is defined ONCE in
-- macros/channel_grouping.sql; this dimension just lists the channels
-- that actually occur in fct_sessions with a plain-English description.
-- Grain: one row per channel.

with channels as (

    select distinct channel
    from {{ ref('int_ga4__session_engagement') }}

)

select
    channel as channel_key,
    channel,
    case channel
        when 'Organic Search' then 'Unpaid search (google/bing organic)'
        when 'Paid Search' then 'Paid search (google/bing cpc)'
        when 'Direct' then 'Direct visit, no referrer'
        when 'Organic Social' then 'Unpaid social (facebook/instagram social)'
        when 'Paid Social' then 'Paid social (facebook/instagram cpc)'
        when 'Email' then 'Email campaigns'
        when 'Referral' then 'Referral from partner sites'
        when 'Display' then 'Display advertising'
        else 'Other / unclassified'
    end as channel_description
from channels
