-- The test file holds 4 listings and 3 hosts. Any other result returns a row and fails.
select
    count(*) as hosts,
    sum(listings) as listings
from {{ ref('connection_test_hosts') }}
having count(*) <> 3 or sum(listings) <> 4
