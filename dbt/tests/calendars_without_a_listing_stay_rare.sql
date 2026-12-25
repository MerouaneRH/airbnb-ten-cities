-- Some calendars have no listing: 1,349 of 1,284,178 when this test was written
with counted as (
    select
        count(*) as calendars,
        count_if(listings.listing_id is null) as orphans
    from (
        select distinct city, version, listing_id
        from {{ source('silver', 'silver_open_nights_month') }}
    ) as calendars
    left join {{ ref('fct_listing_version') }} as listings
        on calendars.city = listings.city
        and calendars.version = listings.version
        and calendars.listing_id = listings.listing_id
)

select *
from counted
where orphans > calendars * 0.005
