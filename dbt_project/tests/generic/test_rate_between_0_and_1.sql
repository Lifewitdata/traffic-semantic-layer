{% test rate_between_0_and_1(model, column_name) %}

{#
  Generic test: the value in column_name must be between 0 and 1
  (inclusive) for every row. Used for rates stored as decimals.
  Usage in a .yml:
    tests:
      - rate_between_0_and_1
  Note: the fact tables store rates as flags (0/1) rather than as
  pre-computed rates, so this test is applied in the case-study
  checks and in the eval harness — see docs/metric_catalog.md.
  It is kept here as a reusable generic test for any future
  rate column added to a mart.
#}

select
    *
from {{ model }}
where {{ column_name }} < 0 or {{ column_name }} > 1

{% endtest %}
