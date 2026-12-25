with listings as (
    select
        *,
        concat_ws('|', city, version) as version_key,
        {{ neighbourhood_key() }} as neighbourhood_key
    from {{ source('silver', 'silver_listing_version') }}
)

select
    listings.version_key,
    listings.neighbourhood_key,
    periods.listing_period_key,
    listings.city,
    listings.version,
    listings.listing_id,
    listings.host_key,
    hosts.host_group,
    hosts.listings as host_listings,
    listings.is_carried_over,
    listings.open_nights_365 > 0 as is_open,
    listings.reviews_last_year > 0 as is_active,
    listings.open_nights_365,
    listings.reviews_last_year
from listings
inner join {{ ref('fct_host_version') }} as hosts
    on listings.version_key = hosts.version_key
    and listings.host_key = hosts.host_key
left join {{ ref('dim_listing') }} as periods
    on listings.city = periods.city
    and listings.listing_id = periods.listing_id
    and listings.version >= periods.valid_from
    and (listings.version < periods.valid_to or periods.valid_to is null)
