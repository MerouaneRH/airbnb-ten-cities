select
    versions.city,
    versions.version,
    versions.version_month,
    versions.status,
    versions.is_usable,
    {{ host_measures() }}
from {{ ref('fct_listing_version') }} as listings
inner join {{ ref('dim_version') }} as versions
    on listings.version_key = versions.version_key
group by all
