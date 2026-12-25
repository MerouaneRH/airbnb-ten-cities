-- The only place where the size of a host is defined
select
    concat_ws('|', city, version) as version_key,
    city,
    version,
    host_key,
    count(*) as listings,
    case
        when count(*) >= 10 then '10 or more'
        when count(*) >= 2 then '2 to 9'
        else '1'
    end as host_group
from {{ source('silver', 'silver_listing_version') }}
group by city, version, host_key
