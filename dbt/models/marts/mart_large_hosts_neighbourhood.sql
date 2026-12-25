-- The size of a host is counted in the whole city, not in the neighbourhood
select
    places.city,
    places.neighbourhood_group,
    places.neighbourhood,
    versions.version,
    versions.version_month,
    versions.is_usable,
    {{ host_measures() }}
from {{ ref('fct_listing_version') }} as listings
inner join {{ ref('dim_version') }} as versions
    on listings.version_key = versions.version_key
inner join {{ ref('dim_neighbourhood') }} as places
    on listings.neighbourhood_key = places.neighbourhood_key
group by all
