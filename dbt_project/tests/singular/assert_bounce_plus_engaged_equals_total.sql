-- Singular test: governed bounce + engaged must equal total sessions,
-- overall and per channel. If engagement logic ever double-counts or
-- drops a session, this fails. Returns rows only on failure.

with totals as (
    select
        channel,
        count(*) as total_sessions,
        sum(is_engaged) as engaged_sessions,
        sum(is_bounced_governed) as bounced_sessions
    from {{ ref('fct_sessions') }}
    group by channel
)

select
    channel,
    total_sessions,
    engaged_sessions,
    bounced_sessions
from totals
where engaged_sessions + bounced_sessions != total_sessions
