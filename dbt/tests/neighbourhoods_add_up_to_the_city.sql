with neighbourhoods as (
    select
        city,
        version,
        sum(listings) as listings,
        sum(open_listings) as open_listings
    from {{ ref('mart_large_hosts_neighbourhood') }}
    group by city, version
)

select
    cities.city,
    cities.version
from {{ ref('mart_large_hosts_city') }} as cities
full join neighbourhoods
    on cities.city = neighbourhoods.city
    and cities.version = neighbourhoods.version
where cities.listings is distinct from neighbourhoods.listings
    or cities.open_listings is distinct from neighbourhoods.open_listings
