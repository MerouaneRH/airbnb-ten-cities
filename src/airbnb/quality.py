"""Is a version complete?

A home listed before and after a version, but absent from it, was most likely missed by the scrape.
In June 2026 this concerns 0.5% to 1.8% of the listings of the ten cities. In March 2026 it goes up
to 57% (Berlin): comparing with such a version would invent thousands of closures and openings.
"""

from datetime import date

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

# No version of the ten cities lies between 3.8% (Barcelona) and 6.6% (Athens), both in March 2026
MAX_MISSED_SHARE = 0.05


def missed_listings(listings: DataFrame, versions: list[date]) -> dict[date, tuple[int, int]]:
    """For each version except the first and the last: listings seen around it, and missed by it."""
    middle = list(zip(versions, versions[1:], versions[2:], strict=False))
    if not middle:
        return {}
    presence = listings.groupBy("listing_id").agg(F.collect_set("version").alias("versions"))
    counts = []
    for before, version, after in middle:
        around = F.array_contains("versions", F.lit(before)) & F.array_contains(
            "versions", F.lit(after)
        )
        counts.append(F.count_if(around))
        counts.append(F.count_if(around & ~F.array_contains("versions", F.lit(version))))
    row = presence.agg(*counts).first()
    return {
        version: (row[2 * index], row[2 * index + 1])
        for index, (_, version, _) in enumerate(middle)
    }


def status(seen_around: int | None, missed: int | None) -> str:
    if not seen_around:
        return "not verifiable"  # first or last version: nothing to compare with
    return "incomplete" if missed / seen_around > MAX_MISSED_SHARE else "complete"
