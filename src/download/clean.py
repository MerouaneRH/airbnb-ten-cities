"""Keep the useful columns of a listings file and hide the identity of the hosts.

Only the columns named here leave the source file. Names, photos, profile links, free text and
coordinates are therefore dropped, even if the publisher adds new ones.
"""

import csv
import hashlib
import hmac
import sys
from collections.abc import Iterable
from typing import TextIO

KEPT_COLUMNS = (
    "id",
    "last_scraped",
    "source",
    "host_since",
    "host_is_superhost",
    "neighbourhood_cleansed",
    "neighbourhood_group_cleansed",
    "property_type",
    "room_type",
    "accommodates",
    "minimum_nights",
    "maximum_nights",
    "has_availability",
    "availability_30",
    "availability_60",
    "availability_90",
    "availability_365",
    "calendar_last_scraped",
    "number_of_reviews",
    "number_of_reviews_ltm",
    "first_review",
    "last_review",
    "calculated_host_listings_count",
    "price",
    "price_quote_checkin_date",
    "price_quote_checkout_date",
)
OUTPUT_COLUMNS = ("id", "host_key", "license_kind", "license_key", *KEPT_COLUMNS[1:])

# Missing before March 2026: left empty, reported, never fatal
OPTIONAL_COLUMNS = {"price_quote_checkin_date", "price_quote_checkout_date"}
REQUIRED_COLUMNS = {"host_id", "license", *KEPT_COLUMNS} - OPTIONAL_COLUMNS


class UnexpectedFile(ValueError):
    """The source file does not have the expected shape."""


def pseudonym(value: str, key: bytes) -> str:
    """Same input, same result, but impossible to reverse without the key.

    A plain hash would not protect a host id: ids are numbers, so all of them can be tried.
    """
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()[:24]


def split_license(value: str, key: bytes) -> tuple[str, str]:
    """A registration number points to a home, a sentence such as 'Exempt' does not."""
    text = " ".join(value.split())
    if not text:
        return "missing", ""
    if any(character.isdigit() for character in text):
        return "number", pseudonym(text, key)
    return text[:60].lower(), ""


def clean_listings(source: Iterable[str], target: TextIO, key: bytes) -> dict:
    """Copy the listings from source to target and report what was read."""
    csv.field_size_limit(sys.maxsize)
    reader = csv.DictReader(source, strict=True)
    columns = set(reader.fieldnames or [])
    if missing := sorted(REQUIRED_COLUMNS - columns):
        raise UnexpectedFile(f"missing columns: {', '.join(missing)}")

    writer = csv.writer(target, lineterminator="\n")
    writer.writerow(OUTPUT_COLUMNS)
    rows = 0
    for row in reader:
        if None in row or None in row.values():
            raise UnexpectedFile(f"wrong number of fields in listing {rows + 1}")
        kind, license_key = split_license(row["license"], key)
        first, *others = (row.get(name, "") for name in KEPT_COLUMNS)
        writer.writerow([first, pseudonym(row["host_id"], key), kind, license_key, *others])
        rows += 1
    if rows == 0:
        raise UnexpectedFile("no listing")
    return {"rows": rows, "missing_columns": sorted(OPTIONAL_COLUMNS - columns)}
