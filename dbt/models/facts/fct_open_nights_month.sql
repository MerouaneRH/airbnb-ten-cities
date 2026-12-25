-- A view: the figures come from Spark, this model only adds what is known about the listing.
-- Calendars without a listing (0.1% of them) have no host, so they are left out.
{{ config(materialized='view') }}

select
    listings.version_key,
    listings.city,
    listings.version,
    listings.listing_id,
    listings.host_group,
    listings.is_active,
    months.month,
    -- The first and the last month of a calendar are cut
    months.month > trunc(listings.version, 'MM')
    and months.month < add_months(trunc(listings.version, 'MM'), 12) as is_full_month,
    months.nights,
    months.open_nights
from {{ source('silver', 'silver_open_nights_month') }} as months
inner join {{ ref('fct_listing_version') }} as listings
    on months.city = listings.city
    and months.version = listings.version
    and months.listing_id = listings.listing_id
