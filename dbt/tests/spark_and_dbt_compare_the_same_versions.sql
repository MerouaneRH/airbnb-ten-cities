-- The previous usable version is worked out twice: by the Spark job and by dim_version
select distinct
    changes.city,
    changes.version,
    changes.previous_version,
    versions.previous_usable_version
from {{ source('silver', 'silver_night_changes') }} as changes
left join {{ ref('dim_version') }} as versions
    on changes.city = versions.city
    and changes.version = versions.version
where changes.previous_version is distinct from versions.previous_usable_version
