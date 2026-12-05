{#
  channel_grouping(source, medium)
  -------------------------------
  THE single source of truth for channel. Every model that needs a
  channel calls this macro — never copy the CASE WHEN elsewhere.
  Used by: stg_ga4__events, dim_channel (via fct_sessions), and the
  before/after demo queries.

  Rules (GA4 default channel grouping, simplified and documented):
    google/bing + organic  -> Organic Search
    google/bing + cpc      -> Paid Search
    (direct) / (none)      -> Direct
    facebook/instagram + social -> Organic Social
    facebook/instagram + cpc    -> Paid Social
    email + email          -> Email
    * + referral           -> Referral
    * + display / cpm      -> Display
    anything else          -> Other
  Source/medium are lower-cased first so 'Google' and 'google' agree.
#}
{% macro channel_grouping(source, medium) %}
  case
    when lower({{ source }}) in ('google', 'bing') and lower({{ medium }}) = 'organic'
      then 'Organic Search'
    when lower({{ source }}) in ('google', 'bing') and lower({{ medium }}) = 'cpc'
      then 'Paid Search'
    when lower({{ source }}) = '(direct)' and lower({{ medium }}) = '(none)'
      then 'Direct'
    when lower({{ source }}) in ('facebook', 'instagram') and lower({{ medium }}) = 'social'
      then 'Organic Social'
    when lower({{ source }}) in ('facebook', 'instagram') and lower({{ medium }}) = 'cpc'
      then 'Paid Social'
    when lower({{ medium }}) = 'email'
      then 'Email'
    when lower({{ medium }}) = 'referral'
      then 'Referral'
    when lower({{ medium }}) in ('display', 'cpm', 'banner')
      then 'Display'
    else 'Other'
  end
{% endmacro %}
