"""Connection test: read one small file from the landing volume and store it as a Delta table."""

import argparse

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F


def read_listings(spark: SparkSession, path: str) -> DataFrame:
    """Read a listings file. Fields hold commas, doubled quotes and line breaks."""
    raw = (
        spark.read.option("header", True)
        .option("multiLine", True)
        .option("quote", '"')
        .option("escape", '"')
        .csv(path)
    )
    return raw.select(
        F.col("id").cast("bigint").alias("listing_id"),
        F.col("host_key"),
        F.col("room_type"),
        F.from_json("amenities", "array<string>").alias("amenities"),
        F.col("minimum_nights").cast("int").alias("minimum_nights"),
        F.to_date("last_scraped").alias("scraped_on"),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", required=True)
    parser.add_argument("--table", required=True)
    args = parser.parse_args()

    spark = SparkSession.builder.getOrCreate()
    listings = read_listings(spark, args.path)
    listings.write.mode("overwrite").option("overwriteSchema", True).saveAsTable(args.table)
    print(f"{spark.table(args.table).count()} rows in {args.table}")


if __name__ == "__main__":
    main()
