"""Listings with real types: one row per listing and version."""

from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

# Header of the stored files, in order. A test compares it with the download function.
SOURCE_COLUMNS = (
    "id",
    "host_key",
    "license_kind",
    "license_key",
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

# New name: (column of the file, type)
COLUMNS = {
    "listing_id": ("id", "bigint"),
    "host_key": ("host_key", "string"),
    "license_kind": ("license_kind", "string"),
    "license_key": ("license_key", "string"),
    "scraped_on": ("last_scraped", "date"),
    "host_since": ("host_since", "date"),
    "is_superhost": ("host_is_superhost", "flag"),
    "neighbourhood": ("neighbourhood_cleansed", "string"),
    "neighbourhood_group": ("neighbourhood_group_cleansed", "string"),
    "property_type": ("property_type", "string"),
    "room_type": ("room_type", "string"),
    "guests": ("accommodates", "int"),
    "minimum_nights": ("minimum_nights", "int"),
    "maximum_nights": ("maximum_nights", "bigint"),
    "has_availability": ("has_availability", "flag"),
    "open_nights_30": ("availability_30", "int"),
    "open_nights_60": ("availability_60", "int"),
    "open_nights_90": ("availability_90", "int"),
    "open_nights_365": ("availability_365", "int"),
    "calendar_scraped_on": ("calendar_last_scraped", "date"),
    "reviews": ("number_of_reviews", "int"),
    "reviews_last_year": ("number_of_reviews_ltm", "int"),
    "first_review_on": ("first_review", "date"),
    "last_review_on": ("last_review", "date"),
    "host_listings_published": ("calculated_host_listings_count", "int"),
    "price": ("price", "amount"),
    "price_check_in": ("price_quote_checkin_date", "date"),
    "price_check_out": ("price_quote_checkout_date", "date"),
}
REQUIRED = ("listing_id", "host_key", "neighbourhood", "room_type")


def _convert(source: str, kind: str) -> Column:
    """An unreadable value becomes null here, and typed_listings() reports it."""
    column = F.col(source)
    if kind == "string":
        return column
    if kind == "flag":
        return F.when(column == "t", True).when(column == "f", False)
    if kind == "amount":
        return F.regexp_replace(column, r"[$,]", "").try_cast("decimal(12,2)")
    return column.try_cast(kind)


def typed_listings(raw: DataFrame) -> DataFrame:
    """Convert every column and list the problems of each row in the column `problems`."""
    converted = {name: _convert(*definition) for name, definition in COLUMNS.items()}
    copies = F.count("*").over(Window.partitionBy("city", "version", "id"))
    problems = [
        F.when(F.col(source).isNotNull() & converted[name].isNull(), F.lit(f"unreadable {source}"))
        for name, (source, kind) in COLUMNS.items()
        if kind != "string"
    ]
    problems += [
        F.when(F.col(COLUMNS[name][0]).isNull(), F.lit(f"missing {COLUMNS[name][0]}"))
        for name in REQUIRED
    ]
    problems.append(F.when(copies > 1, F.lit("duplicate id")))

    return raw.select(
        "city",
        "version",
        *(column.alias(name) for name, column in converted.items()),
        # Listing not found by this scrape, but still online: copied from the previous one
        F.coalesce(F.col("source") == "previous scrape", F.lit(False)).alias("is_carried_over"),
        F.array_compact(F.array(*problems)).alias("problems"),
        F.to_json(F.struct(*SOURCE_COLUMNS)).alias("source_row"),
    )


def valid_listings(typed: DataFrame) -> DataFrame:
    return typed.where(F.size("problems") == 0).drop("problems", "source_row")


def rejected_listings(typed: DataFrame) -> DataFrame:
    return typed.where(F.size("problems") > 0).select(
        "city", F.lit("listings").alias("kind"), "version", "problems", "source_row"
    )
