with listings as (
    select
        *,
        concat_ws('|', city, version) as version_key,
        {{ neighbourhood_key() }} as neighbourhood_key
    from {{ source('silver', 'silver_listing_version') }}
),

-- Open nights are counted in the calendars. The listings file holds the same number, but in September 2026
-- it says 0 for thousands of homes whose calendar is open, mostly in Madrid and Barcelona.
calendars as (
    select
        city,
        version,
        listing_id,
        least(sum(open_nights), 365) as open_nights_365
    from {{ source('silver', 'silver_open_nights_month') }}
    group by all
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
    calendars.open_nights_365 > 0 as is_open,
    listings.reviews_last_year > 0 as is_active,
    calendars.open_nights_365,
    calendars.open_nights_365 = listings.open_nights_365 as files_agree,
    listings.reviews_last_year
from listings
inner join {{ ref('fct_host_version') }} as hosts
    on listings.version_key = hosts.version_key
    and listings.host_key = hosts.host_key
left join calendars
    on listings.city = calendars.city
    and listings.version = calendars.version
    and listings.listing_id = calendars.listing_id
left join {{ ref('dim_listing') }} as periods
    on listings.city = periods.city
    and listings.listing_id = periods.listing_id
    and listings.version >= periods.valid_from
    and (listings.version < periods.valid_to or periods.valid_to is null)
