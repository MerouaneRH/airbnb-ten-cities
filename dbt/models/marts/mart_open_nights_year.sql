select
    versions.city,
    versions.version,
    versions.version_month,
    versions.is_usable,
    listings.host_group,
    count(*) as active_listings,
    percentile(listings.open_nights_365, 0.25) as first_quartile_open_nights,
    percentile(listings.open_nights_365, 0.5) as median_open_nights,
    percentile(listings.open_nights_365, 0.75) as third_quartile_open_nights
from {{ ref('fct_listing_version') }} as listings
inner join {{ ref('dim_version') }} as versions
    on listings.version_key = versions.version_key
where listings.is_active
group by all
