with versions as (
    select
        *,
        status <> 'incomplete' as is_usable
    from {{ source('silver', 'silver_version_quality') }}
)

select
    concat_ws('|', city, version) as version_key,
    city,
    version,
    date_format(version, 'yyyy-MM') as version_month,
    status,
    is_usable,
    missed_share,
    max(case when is_usable then version end) over (
        partition by city
        order by version
        rows between unbounded preceding and 1 preceding
    ) as previous_usable_version
from versions
