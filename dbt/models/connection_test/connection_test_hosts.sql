select
    host_key,
    count(*) as listings
from {{ source('spark_jobs', 'connection_test_listings') }}
group by host_key
