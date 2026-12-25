-- Inside Airbnb publishes its own count of listings per host. Ours must be the same everywhere
select
    hosts.version_key,
    hosts.host_key,
    hosts.listings,
    source.host_listings_published
from {{ ref('fct_host_version') }} as hosts
inner join {{ source('silver', 'silver_listing_version') }} as source
    on hosts.city = source.city
    and hosts.version = source.version
    and hosts.host_key = source.host_key
where hosts.listings <> source.host_listings_published
