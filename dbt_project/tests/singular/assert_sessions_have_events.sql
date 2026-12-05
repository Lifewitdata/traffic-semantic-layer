-- Singular test: every session in fct_sessions must have at least
-- one event in fct_events. Returns rows only on failure (0 rows = pass).

select
    s.session_id
from {{ ref('fct_sessions') }} s
left join {{ ref('fct_events') }} e
    on s.session_id = e.session_id
where e.session_id is null
