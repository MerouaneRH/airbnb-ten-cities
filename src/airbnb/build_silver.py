"""Job: turn the stored files of one city into silver tables.

The files of the volume are the bronze layer: they never change and hold no personal data.
A city is the unit of loading. Running the job again for a city replaces that city only.
"""

import argparse
import re
from datetime import date

from pyspark.sql import DataFrame, Row, SparkSession
from pyspark.sql import functions as F
from pyspark.sql import types as T

from airbnb import listings, nights, quality

QUALITY_COLUMNS = """
    city string, version date, status string, missed_share double,
    listings_seen_around bigint, listings_missed bigint, listings_carried_over bigint,
    source_listings bigint, valid_listings bigint, rejected_listings bigint,
    source_nights bigint, valid_nights bigint, rejected_nights bigint
"""

Counts = dict[date, int]


def read_files(
    spark: SparkSession, root: str, kind: str, city: str, columns: tuple[str, ...]
) -> DataFrame:
    """Read every version of a city as text. The header of each file must match `columns`."""
    schema = T.StructType([T.StructField(name, T.StringType()) for name in columns])
    schema = schema.add("city", T.StringType()).add("version", T.DateType())
    return (
        spark.read.schema(schema)
        .option("header", True)
        .option("enforceSchema", False)
        .option("quote", '"')
        .option("escape", '"')
        .option("basePath", f"{root}/{kind}")
        .csv(f"{root}/{kind}/city={city}")
    )


def source_rows(spark: SparkSession, root: str, kind: str, city: str) -> Counts:
    """Rows counted by the download function, before any Spark job."""
    manifest = spark.read.option("header", True).csv(
        f"{root}/manifest.csv", schema="kind string, city string, version date, rows bigint"
    )
    rows = manifest.where((F.col("kind") == kind) & (F.col("city") == city)).collect()
    if not rows:
        raise ValueError(f"no {kind} file for {city} in the manifest")
    return {row["version"]: row["rows"] for row in rows}


def replace(frame: DataFrame, table: str, where: str, *partitions: str) -> None:
    (
        frame.write.mode("overwrite")
        .partitionBy(*partitions)
        .option("replaceWhere", where)
        .saveAsTable(table)
    )


def count_versions(frame: DataFrame) -> Counts:
    return {row["version"]: row["count"] for row in frame.groupBy("version").count().collect()}


def check_rows(kind: str, source: Counts, valid: Counts, rejected: Counts) -> None:
    """Every source row must be in the table or among the rejects. Nothing disappears silently."""
    for version in sorted(source.keys() | valid.keys() | rejected.keys()):
        found = valid.get(version, 0) + rejected.get(version, 0)
        if found != source.get(version, 0):
            raise RuntimeError(
                f"{kind} {version}: {source.get(version, 0)} source rows, {found} found"
            )


def build(spark: SparkSession, city: str, schema: str, root: str) -> None:
    where = f"city = '{city}'"

    # Listings
    source_listings = source_rows(spark, root, "listings", city)
    typed = listings.typed_listings(
        read_files(spark, root, "listings", city, listings.SOURCE_COLUMNS)
    )
    listing_table, reject_table = f"{schema}.silver_listing_version", f"{schema}.silver_rejects"
    replace(listings.valid_listings(typed), listing_table, where, "city")
    bad_listings = f"{where} and kind = 'listings'"
    replace(listings.rejected_listings(typed), reject_table, bad_listings, "city", "kind")
    stored = spark.table(listing_table).where(where)
    valid_listings = count_versions(stored)
    rejected_listings = count_versions(spark.table(reject_table).where(bad_listings))
    check_rows("listings", source_listings, valid_listings, rejected_listings)

    # Completeness of each version
    versions = sorted(source_listings)
    missed = quality.missed_listings(stored, versions)
    statuses = {version: quality.status(*missed.get(version, (None, None))) for version in versions}
    usable = [version for version in versions if statuses[version] != "incomplete"]

    # Nights. Rejects need a second reading of large files, so they are looked for only if needed
    source_nights = source_rows(spark, root, "calendar", city)
    typed = nights.typed_nights(read_files(spark, root, "calendar", city, nights.SOURCE_COLUMNS))
    night_table = f"{schema}.silver_calendar"
    replace(nights.valid_nights(typed), night_table, where, "city")
    stored_nights = spark.table(night_table).where(where)
    valid_nights = count_versions(stored_nights)
    bad_nights = f"{where} and kind = 'calendar'"
    rejects = nights.rejected_nights(typed)
    if valid_nights == source_nights:
        rejects = rejects.limit(0)
    replace(rejects, reject_table, bad_nights, "city", "kind")
    rejected_nights = count_versions(spark.table(reject_table).where(bad_nights))
    check_rows("calendar", source_nights, valid_nights, rejected_nights)

    by_month = nights.open_nights_by_month(stored_nights)
    replace(by_month, f"{schema}.silver_open_nights_month", where, "city")
    changes = nights.night_changes(stored_nights, usable)
    replace(changes, f"{schema}.silver_night_changes", where, "city")

    # Load report, one row per version
    carried_over = count_versions(stored.where("is_carried_over"))
    report = [
        Row(
            city,
            version,
            statuses[version],
            missed[version][1] / missed[version][0] if missed.get(version, (0,))[0] else None,
            *missed.get(version, (None, None)),
            carried_over.get(version, 0),
            source_listings[version],
            valid_listings.get(version, 0),
            rejected_listings.get(version, 0),
            source_nights[version],
            valid_nights.get(version, 0),
            rejected_nights.get(version, 0),
        )
        for version in versions
    ]
    replace(
        spark.createDataFrame(report, QUALITY_COLUMNS),
        f"{schema}.silver_version_quality",
        where,
        "city",
    )
    for row in report:
        print(*row)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", required=True)
    parser.add_argument("--schema", required=True, help="catalog.schema of the tables")
    parser.add_argument("--root", required=True, help="folder that holds the copied files")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z]+(-[a-z]+)*", args.city):
        parser.error(f"unexpected city name: {args.city}")

    build(SparkSession.builder.getOrCreate(), args.city, args.schema, args.root)


if __name__ == "__main__":
    main()
