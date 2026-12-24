from datetime import date

import pytest

from airbnb.quality import missed_listings, status

DEC, MAR, JUN = date(2025, 12, 13), date(2026, 3, 21), date(2026, 6, 16)


def test_only_homes_seen_before_and_after_count_as_missed(spark):
    presence = {
        1: [DEC, MAR, JUN],
        2: [DEC, JUN],  # missed in March
        3: [DEC],  # really gone
        4: [JUN],  # really new
    }
    rows = [(home, version) for home, versions in presence.items() for version in versions]
    listings = spark.createDataFrame(rows, "listing_id bigint, version date")

    assert missed_listings(listings, [DEC, MAR, JUN]) == {MAR: (2, 1)}


def test_two_versions_cannot_be_checked(spark):
    listings = spark.createDataFrame([(1, DEC), (1, JUN)], "listing_id bigint, version date")

    assert missed_listings(listings, [DEC, JUN]) == {}


@pytest.mark.parametrize(
    ("seen", "missed", "expected"),
    [
        (1000, 38, "complete"),
        (1000, 66, "incomplete"),
        (None, None, "not verifiable"),
        (0, 0, "not verifiable"),
    ],
)
def test_status(seen, missed, expected):
    assert status(seen, missed) == expected
