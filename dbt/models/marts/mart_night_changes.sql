-- Among the nights open in the previous usable version, how many are closed now?
-- A closed night is booked or blocked by the host. The source does not tell which.
select
    listings.city,
    listings.version,
    changes.previous_version,
    listings.host_group,
    changes.month,
    count(*) as active_listings,
    sum(changes.nights_open_before) as nights_open_before,
    sum(changes.nights_closed_since) as nights_closed_since,
    round(sum(changes.nights_closed_since) / nullif(sum(changes.nights_open_before), 0), 4)
        as share_closed_since
from {{ source('silver', 'silver_night_changes') }} as changes
inner join {{ ref('fct_listing_version') }} as listings
    on changes.city = listings.city
    and changes.version = listings.version
    and changes.listing_id = listings.listing_id
where listings.is_active
group by all
