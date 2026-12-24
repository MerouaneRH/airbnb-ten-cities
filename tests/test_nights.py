from datetime import date

import pytest

from airbnb.nights import (
    SOURCE_COLUMNS,
    night_changes,
    open_nights_by_month,
    rejected_nights,
    typed_nights,
    valid_nights,
)

DEC, MAR, JUN = date(2025, 12, 13), date(2026, 3, 21), date(2026, 6, 16)
SCHEMA = ", ".join(f"{name} string" for name in SOURCE_COLUMNS) + ", city string, version date"


@pytest.fixture
def typed(spark):
    def build(*rows: tuple):
        values = [
            (home, night, state, "1", "30", "paris", version)
            for version, home, night, state in rows
        ]
        return typed_nights(spark.createDataFrame(values, SCHEMA))

    return build


def test_an_unreadable_night_is_rejected(typed):
    rows = typed((DEC, "1", "2026-07-01", "t"), (DEC, "1", "2026-07-02", "?"), (DEC, "1", "x", "f"))

    assert valid_nights(rows).count() == 1
    assert rejected_nights(rows).count() == 2


def test_open_nights_are_counted_by_month(typed):
    rows = typed(
        (DEC, "1", "2026-07-30", "t"), (DEC, "1", "2026-07-31", "f"), (DEC, "1", "2026-08-01", "t")
    )
    months = open_nights_by_month(valid_nights(rows)).orderBy("month").collect()

    assert [(row.month, row.nights, row.open_nights) for row in months] == [
        (date(2026, 7, 1), 2, 1),
        (date(2026, 8, 1), 1, 1),
    ]


def test_a_night_is_compared_with_the_previous_usable_version(typed):
    rows = valid_nights(
        typed(
            (DEC, "1", "2026-07-01", "t"),
            (MAR, "1", "2026-07-01", "t"),
            (JUN, "1", "2026-07-01", "f"),
            (DEC, "1", "2026-07-02", "f"),
            (JUN, "1", "2026-07-02", "t"),
        )
    )

    # March is incomplete: it is left out, and June is compared with December
    [change] = night_changes(rows, [DEC, JUN]).collect()

    assert (change.version, change.previous_version, change.nights) == (JUN, DEC, 2)
    assert (change.nights_open_before, change.nights_closed_since) == (1, 1)
    assert change.nights_reopened_since == 1


def test_a_home_absent_from_the_previous_version_is_not_compared(typed):
    rows = valid_nights(typed((DEC, "1", "2026-07-01", "t"), (JUN, "1", "2026-07-01", "f")))

    assert night_changes(rows, [DEC, MAR, JUN]).count() == 0
