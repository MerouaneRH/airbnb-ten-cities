-- Two places can share a name: there are two Ventosa around Lisbon. The key holds the group too.
select distinct
    {{ neighbourhood_key() }} as neighbourhood_key,
    city,
    neighbourhood_group,
    neighbourhood
from {{ source('silver', 'silver_listing_version') }}
