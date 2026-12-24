from datetime import date
from pathlib import Path

from jobs.connection_test import read_listings

SAMPLE = Path(__file__).parent / "fixtures" / "listings_sample.csv"


def test_quotes_commas_and_line_breaks_stay_in_one_row(spark):
    rows = {row.listing_id: row for row in read_listings(spark, str(SAMPLE)).collect()}

    assert sorted(rows) == [1, 2, 3, 4]
    assert rows[2].amenities == ["Wifi", "Desk, chair"]
    assert rows[4].amenities == []


def test_columns_are_typed(spark):
    first = read_listings(spark, str(SAMPLE)).orderBy("listing_id").first()

    assert first.minimum_nights == 2
    assert first.scraped_on == date(2026, 9, 18)
