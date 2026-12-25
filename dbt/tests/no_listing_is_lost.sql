-- From the source files to the fact table, the number of listings must not change
with loaded as (
    select sum(source_listings - rejected_listings) as listings
    from {{ source('silver', 'silver_version_quality') }}
),

modelled as (
    select count(*) as listings
    from {{ ref('fct_listing_version') }}
)

select
    loaded.listings as loaded_listings,
    modelled.listings as modelled_listings
from loaded
cross join modelled
where loaded.listings <> modelled.listings
