"""Export the result tables to app/data. The public page reads these files and nothing else.

Totals only: no listing, no host. A neighbourhood with fewer than 30 open listings is left out,
because its figures would be unreliable and could point to a single host.

Run it after build-gold, with a Databricks CLI profile:
    uv run python scripts/export_results.py --profile <profile>
"""

import argparse
import csv
import time
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

FOLDER = Path(__file__).parents[1] / "app" / "data"
LATEST = "2026-09"
QUERIES = {
    "cities": """
        select city, version, version_month, status, listings, open_listings, share_large_hosts,
            share_large_hosts_open, share_several_listings_open, largest_host_listings
        from mart_large_hosts_city
        order by city, version
    """,
    "neighbourhoods": f"""
        select city, neighbourhood_group, neighbourhood, open_listings, share_large_hosts_open
        from mart_large_hosts_neighbourhood
        where version_month = '{LATEST}' and open_listings >= 30
        order by city, share_large_hosts_open desc, neighbourhood
    """,
    "open_nights_year": """
        select city, version, version_month, host_group, active_listings, median_open_nights
        from mart_open_nights_year
        order by city, version, host_group
    """,
    "open_nights_month": f"""
        select city, host_group, month, active_listings, share_open
        from mart_open_nights_month
        where version_month = '{LATEST}' and is_full_month
        order by city, host_group, month
    """,
    "night_changes": f"""
        select city, previous_version, host_group, month, nights_open_before, share_closed_since
        from mart_night_changes
        where date_format(version, 'yyyy-MM') = '{LATEST}' and month > version
        order by city, host_group, month
    """,
}


def run(client: WorkspaceClient, warehouse: str, query: str) -> tuple[list[str], list[list]]:
    answer = client.statement_execution.execute_statement(
        statement=query,
        warehouse_id=warehouse,
        catalog="workspace",
        schema="airbnb_gold",
        wait_timeout="50s",
    )
    while answer.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(2)
        answer = client.statement_execution.get_statement(answer.statement_id)
    if answer.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(answer.status.error)
    if answer.manifest.total_chunk_count > 1:
        raise RuntimeError("the result is larger than one page: totals were expected")
    return [column.name for column in answer.manifest.schema.columns], answer.result.data_array


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", help="Databricks CLI profile")
    client = WorkspaceClient(profile=parser.parse_args().profile)
    warehouse = next(iter(client.warehouses.list())).id

    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, query in QUERIES.items():
        columns, rows = run(client, warehouse, query)
        with (FOLDER / f"{name}.csv").open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(columns)
            writer.writerows(rows)
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
