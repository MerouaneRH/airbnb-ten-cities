"""Calendars: is a home open on a given night, and what changed since the previous version?

A closed night is either booked or blocked by the host. The source does not tell which.
"""

from datetime import date

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

SOURCE_COLUMNS = ("listing_id", "date", "available", "minimum_nights", "maximum_nights")


def typed_nights(raw: DataFrame) -> DataFrame:
    return raw.select(
        "city",
        "version",
        F.col("listing_id").try_cast("bigint").alias("listing_id"),
        F.col("date").try_cast("date").alias("night"),
        F.when(F.col("available") == "t", True)
        .when(F.col("available") == "f", False)
        .alias("is_open"),
        F.to_json(F.struct(*SOURCE_COLUMNS)).alias("source_row"),
    )


def _is_readable():
    return (
        F.col("listing_id").isNotNull() & F.col("night").isNotNull() & F.col("is_open").isNotNull()
    )


def valid_nights(typed: DataFrame) -> DataFrame:
    return typed.where(_is_readable()).drop("source_row")


def rejected_nights(typed: DataFrame) -> DataFrame:
    return typed.where(~_is_readable()).select(
        "city",
        F.lit("calendar").alias("kind"),
        "version",
        F.array(F.lit("unreadable night")).alias("problems"),
        "source_row",
    )


def open_nights_by_month(nights: DataFrame) -> DataFrame:
    return nights.groupBy(
        "city", "version", "listing_id", F.trunc("night", "month").alias("month")
    ).agg(
        F.count("*").cast("int").alias("nights"),
        F.count_if("is_open").cast("int").alias("open_nights"),
    )


def night_changes(nights: DataFrame, versions: list[date]) -> DataFrame:
    """Compare each night with the same night in the previous version of the list.

    `versions` holds the usable versions only: an incomplete one would hide the listings it misses.
    """
    same_night = Window.partitionBy("city", "listing_id", "night").orderBy("version")
    expected = F.lit(None).cast("date")
    for previous, version in zip(versions, versions[1:], strict=False):
        expected = F.when(F.col("version") == F.lit(version), F.lit(previous)).otherwise(expected)

    compared = (
        nights.where(F.col("version").isin(versions))
        .select(
            "*",
            F.lag("version").over(same_night).alias("previous_version"),
            F.lag("is_open").over(same_night).alias("was_open"),
        )
        .where(F.col("previous_version") == expected)
    )
    return compared.groupBy(
        "city",
        "version",
        "previous_version",
        "listing_id",
        F.trunc("night", "month").alias("month"),
    ).agg(
        F.count("*").cast("int").alias("nights"),
        F.count_if(F.col("was_open")).cast("int").alias("nights_open_before"),
        F.count_if(F.col("was_open") & ~F.col("is_open")).cast("int").alias("nights_closed_since"),
        F.count_if(~F.col("was_open") & F.col("is_open"))
        .cast("int")
        .alias("nights_reopened_since"),
    )
