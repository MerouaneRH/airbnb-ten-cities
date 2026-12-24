"""Store the source files already on this Mac, so that they are not downloaded a second time.

Expects data/raw/<city>/<version>/<kind>.csv.gz. The cleaning is the one of the Lambda function.
"""

import os
from pathlib import Path

from handler import object_key, store, stored_rows


def main() -> None:
    bucket = os.environ["BUCKET"]
    for path in sorted(Path("data/raw").glob("*/*/*.csv.gz")):
        kind = path.name.removesuffix(".csv.gz")
        item = {"city": path.parts[-3], "version": path.parts[-2], "kind": kind}
        rows = stored_rows(bucket, object_key(item))
        result = {"status": "already stored", "rows": rows} if rows else store(item, path, bucket)
        print(*item.values(), result["status"], result["rows"], "rows")


if __name__ == "__main__":
    main()
