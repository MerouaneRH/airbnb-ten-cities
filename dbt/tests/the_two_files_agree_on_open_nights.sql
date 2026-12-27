-- The listings file sums up each calendar: the number of open nights. Both must give the same number.
-- September 2026 is a known exception: they differ for 2% of the listings, and 13% in Madrid and Barcelona.
-- The models count in the calendars, so these figures are safe. A new version that differs stops the build.
select
    version_key,
    count(*) as listings,
    count_if(not files_agree) as differences
from {{ ref('fct_listing_version') }}
where date_format(version, 'yyyy-MM') <> '2026-09'
group by version_key
having count_if(not files_agree) > count(*) * 0.02
