import csv
import io

import pytest

from clean import OUTPUT_COLUMNS, REQUIRED_COLUMNS, UnexpectedFile, clean_listings, split_license

KEY = b"test key"
PERSONAL = {
    "host_name": "Camille",
    "host_url": "https://example.test/users/42",
    "host_about": 'I love "Paris",\nand cats',
    "picture_url": "https://example.test/photo.jpg",
    "latitude": "48.85",
}


def source(*rows: dict, without: str | None = None) -> io.StringIO:
    columns = sorted(REQUIRED_COLUMNS - {without}) + list(PERSONAL)
    text = io.StringIO()
    writer = csv.DictWriter(text, columns, restval="")
    writer.writeheader()
    writer.writerows({**PERSONAL, **row} for row in rows)
    text.seek(0)
    return text


def clean(*rows: dict, key: bytes = KEY) -> tuple[list[dict], dict, str]:
    target = io.StringIO()
    report = clean_listings(source(*rows), target, key)
    return list(csv.DictReader(io.StringIO(target.getvalue()))), report, target.getvalue()


def test_personal_data_never_leaves_the_source():
    _, _, text = clean({"id": "1", "host_id": "987654", "license": "7510812345678"})

    for value in (*PERSONAL.values(), "987654", "7510812345678", "Camille"):
        assert value not in text


def test_a_host_keeps_the_same_key_and_two_hosts_differ():
    rows, _, _ = clean(
        {"id": "1", "host_id": "7"}, {"id": "2", "host_id": "7"}, {"id": "3", "host_id": "8"}
    )

    assert rows[0]["host_key"] == rows[1]["host_key"] != rows[2]["host_key"]


def test_the_key_depends_on_the_secret():
    first, _, _ = clean({"id": "1", "host_id": "7"})
    second, _, _ = clean({"id": "1", "host_id": "7"}, key=b"another key")

    assert first[0]["host_key"] != second[0]["host_key"]


@pytest.mark.parametrize(
    ("value", "kind"),
    [
        ("", "missing"),
        ("  ", "missing"),
        ("7510812345678", "number"),
        ("Exempt - hotel-type listing", "exempt - hotel-type listing"),
    ],
)
def test_license_kind(value, kind):
    assert split_license(value, KEY)[0] == kind


def test_columns_and_rows_are_reported():
    rows, report, _ = clean({"id": "1", "host_id": "7"}, {"id": "2", "host_id": "8"})

    assert tuple(rows[0]) == OUTPUT_COLUMNS
    assert report == {
        "rows": 2,
        "missing_columns": ["price_quote_checkin_date", "price_quote_checkout_date"],
    }


def test_a_missing_required_column_stops_the_load():
    with pytest.raises(UnexpectedFile, match="room_type"):
        clean_listings(source({"id": "1"}, without="room_type"), io.StringIO(), KEY)


def test_a_broken_row_stops_the_load():
    broken = io.StringIO(source({"id": "1"}).getvalue() + "only,three,fields\n")
    with pytest.raises(UnexpectedFile, match="listing 2"):
        clean_listings(broken, io.StringIO(), KEY)
