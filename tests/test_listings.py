from datetime import date
from decimal import Decimal

import pytest

from airbnb.listings import SOURCE_COLUMNS, rejected_listings, typed_listings, valid_listings
from clean import OUTPUT_COLUMNS

SCHEMA = ", ".join(f"{name} string" for name in SOURCE_COLUMNS) + ", city string, version date"
GOOD = {
    "id": "1",
    "host_key": "a1",
    "neighbourhood_cleansed": "Bourse",
    "room_type": "Entire home/apt",
    "accommodates": "4",
    "price": "$1,234.50",
    "host_is_superhost": "t",
    "last_scraped": "2026-09-18",
    "source": "previous scrape",
}


@pytest.fixture
def typed(spark):
    def build(*rows: dict):
        place = {"city": "paris", "version": date(2026, 9, 16)}
        empty = dict.fromkeys(SOURCE_COLUMNS)
        return typed_listings(spark.createDataFrame([empty | place | row for row in rows], SCHEMA))

    return build


def test_the_download_function_writes_the_columns_that_spark_reads():
    assert SOURCE_COLUMNS == OUTPUT_COLUMNS


def test_values_get_their_type(typed):
    row = valid_listings(typed(GOOD)).first()

    assert (row.listing_id, row.guests, row.price) == (1, 4, Decimal("1234.50"))
    assert (row.is_superhost, row.scraped_on) == (True, date(2026, 9, 18))
    assert row.is_carried_over is True


def test_an_empty_optional_value_is_accepted(typed):
    row = valid_listings(typed(GOOD | {"price": None, "source": None})).first()

    assert row.price is None
    assert row.is_carried_over is False


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        ({"accommodates": "four"}, "unreadable accommodates"),
        ({"last_scraped": "18/09/2026"}, "unreadable last_scraped"),
        ({"price": "free"}, "unreadable price"),
        ({"host_is_superhost": "yes"}, "unreadable host_is_superhost"),
        ({"id": "abc"}, "unreadable id"),
        ({"host_key": None}, "missing host_key"),
    ],
)
def test_a_lost_value_rejects_the_row_with_its_reason(typed, change, problem):
    rows = typed(GOOD, GOOD | {"id": "2"} | change)

    assert valid_listings(rows).count() == 1
    reject = rejected_listings(rows).first()
    assert reject.problems == [problem]
    assert '"neighbourhood_cleansed":"Bourse"' in reject.source_row


def test_duplicates_are_rejected_within_a_version_only(typed):
    other_version = GOOD | {"version": date(2026, 6, 16)}
    rows = typed(GOOD, GOOD, other_version)

    assert [row.version for row in valid_listings(rows).collect()] == [date(2026, 6, 16)]
    assert [row.problems for row in rejected_listings(rows).collect()] == [["duplicate id"]] * 2
