-- History of each listing (type 2): one row per period during which nothing tracked has changed.
-- It is rebuilt from the four versions. A dbt snapshot would only see changes from today on.

with known as (
    select
        city,
        listing_id,
        version,
        host_key,
        license_kind,
        license_key,
        room_type,
        -- An empty value is unknown, not a change: keep the last known one
        last_value(minimum_nights, true) over (
            partition by city, listing_id
            order by version
            rows between unbounded preceding and current row
        ) as minimum_nights
    from {{ source('silver', 'silver_listing_version') }}
),

compared as (
    select
        *,
        struct(host_key, license_kind, license_key, room_type, minimum_nights) as state,
        row_number() over (partition by city, listing_id order by version) as observation
    from known
),

periods as (
    select
        *,
        state is distinct from lag(state) over (partition by city, listing_id order by version)
        or observation = 1 as starts_period,
        max(version) over (partition by city, listing_id) as last_seen_on
    from compared
)

select
    concat_ws('|', city, listing_id, version) as listing_period_key,
    city,
    listing_id,
    version as valid_from,
    lead(version) over (partition by city, listing_id order by version) as valid_to,
    lead(version) over (partition by city, listing_id order by version) is null as is_current,
    last_seen_on,
    host_key,
    license_kind,
    license_key,
    room_type,
    minimum_nights
from periods
where starts_period
