"""Lambda function: store one source file in the private bucket, once.

Input: {"city": "paris", "folder": "france/...", "version": "2026-09-16", "kind": "listings"}
"""

import gzip
import hashlib
import os
import tempfile
import urllib.error
import urllib.request
from functools import cache
from http.client import HTTPException
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

from clean import UnexpectedFile, clean_listings

CHUNK = 1024 * 1024
KINDS = ("listings", "calendar")
CALENDAR_COLUMNS = {"listing_id", "date", "available", "minimum_nights", "maximum_nights"}


class DownloadInterrupted(Exception):
    """The source did not answer correctly. The workflow tries again."""


@cache
def client(service: str):
    return boto3.client(service)


@cache
def host_key() -> bytes:
    name = os.environ["HOST_KEY_PARAMETER"]
    answer = client("ssm").get_parameter(Name=name, WithDecryption=True)
    return answer["Parameter"]["Value"].encode()


def object_key(item: dict) -> str:
    if item["kind"] not in KINDS:
        raise ValueError(f"unknown kind: {item['kind']}")
    folder = f"landing/{item['kind']}/city={item['city']}/version={item['version']}"
    return f"{folder}/{item['kind']}.csv.gz"


def stored_rows(bucket: str, key: str) -> int | None:
    """Number of rows of a file already stored, None if it is absent."""
    try:
        answer = client("s3").head_object(Bucket=bucket, Key=key)
    except ClientError as error:
        if error.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
            return None
        raise
    return int(answer["Metadata"]["rows"])


def download(url: str, target: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "airbnb-ten-cities"})  # noqa: S310
    received = 0
    try:
        with urllib.request.urlopen(request, timeout=60) as answer, target.open("wb") as file:  # noqa: S310
            expected = int(answer.headers["Content-Length"])
            while chunk := answer.read(CHUNK):
                received += file.write(chunk)
    except urllib.error.HTTPError as error:
        if error.code in (403, 404):
            raise UnexpectedFile(f"HTTP {error.code} for {url}") from error
        raise DownloadInterrupted(f"HTTP {error.code} for {url}") from error
    except (OSError, HTTPException) as error:
        raise DownloadInterrupted(f"{type(error).__name__} for {url}") from error
    if received != expected:
        raise DownloadInterrupted(f"{received} bytes received, {expected} expected for {url}")


def check_calendar(path: Path) -> dict:
    """Read the whole file: a truncated archive fails here, not weeks later."""
    with gzip.open(path, "rb") as file:
        columns = set(file.readline().decode().strip().split(","))
        if missing := sorted(CALENDAR_COLUMNS - columns):
            raise UnexpectedFile(f"missing columns: {', '.join(missing)}")
        rows, last = 0, b"\n"
        while chunk := file.read(CHUNK):
            rows += chunk.count(b"\n")
            last = chunk[-1:]
    rows += last != b"\n"
    if rows == 0:
        raise UnexpectedFile("no night")
    return {"rows": rows, "missing_columns": []}


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def store(item: dict, source: Path, bucket: str) -> dict:
    """Check a source file, remove the personal data, and write it to the bucket."""
    with tempfile.TemporaryDirectory() as folder:
        if item["kind"] == "listings":
            target = Path(folder) / "listings.csv.gz"
            with (
                gzip.open(source, "rt", encoding="utf-8", newline="") as reader,
                gzip.open(target, "wt", encoding="utf-8", newline="") as writer,
            ):
                report = clean_listings(reader, writer, host_key())
        else:
            target = source
            report = check_calendar(source)
        with target.open("rb") as body:
            client("s3").put_object(
                Bucket=bucket,
                Key=object_key(item),
                Body=body,
                ContentType="application/gzip",
                IfNoneMatch="*",  # an existing file is never replaced
                Metadata={"rows": str(report["rows"]), "source-sha256": sha256(source)},
            )
        size = target.stat().st_size
    return {**describe(item), "status": "stored", "bytes": size, **report}


def describe(item: dict) -> dict:
    return {name: item[name] for name in ("city", "version", "kind")}


def handler(event: dict, context: object) -> dict:
    bucket = os.environ["BUCKET"]
    rows = stored_rows(bucket, object_key(event))
    if rows is not None:
        return {**describe(event), "status": "already stored", "rows": rows}

    url = f"{os.environ['SOURCE_URL']}/{event['folder']}/{event['version']}/data"
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "source.csv.gz"
        download(f"{url}/{event['kind']}.csv.gz", source)
        return store(event, source, bucket)
