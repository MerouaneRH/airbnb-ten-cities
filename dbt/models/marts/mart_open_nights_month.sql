select
    versions.city,
    versions.version,
    versions.version_month,
    versions.is_usable,
    months.host_group,
    months.month,
    months.is_full_month,
    count(*) as active_listings,
    sum(months.nights) as nights,
    sum(months.open_nights) as open_nights,
    round(sum(months.open_nights) / sum(months.nights), 4) as share_open
from {{ ref('fct_open_nights_month') }} as months
inner join {{ ref('dim_version') }} as versions
    on months.version_key = versions.version_key
where months.is_active
group by all
