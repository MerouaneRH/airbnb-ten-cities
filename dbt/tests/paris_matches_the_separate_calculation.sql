-- Shares computed from the original Paris files with another tool, before this project had tables
with expected as (
    select *
    from values
        (date '2025-12-13', 16.6),
        (date '2026-03-21', 18.1),
        (date '2026-06-16', 18.8),
        (date '2026-09-16', 18.4)
        as paris(version, percentage)
)

select
    expected.version,
    expected.percentage,
    marts.share_large_hosts
from expected
left join {{ ref('mart_large_hosts_city') }} as marts
    on marts.city = 'paris'
    and expected.version = marts.version
where marts.share_large_hosts is null
    or abs(marts.share_large_hosts * 100 - expected.percentage) > 0.06
