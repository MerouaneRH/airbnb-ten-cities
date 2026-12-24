# Plan

## Question

Who really runs Airbnb in ten large cities?

1. What share of the listings is held by large hosts, by city and neighbourhood, and does it change
   over a year?
2. Are the homes of large hosts open all year, unlike those of hosts with a single listing?

A *large host* has 10 listings or more in the same city. This is a threshold chosen for the project,
not a legal status. A host account can be an agency that manages homes for several owners, so the
project says *held by*, never *owned by*.

Cities: Paris, London, Barcelona, Madrid, Rome, Lisbon, Amsterdam, Berlin, New York City, Athens.
Each city has four versions: December 2025, March, June and September 2026.

## What the data showed

Measured on 2026-12-24 on the Paris files. The other nine cities are not measured yet.

| Version | Listings | Held by large hosts | With a price | Remark |
|---|---|---|---|---|
| 2025-12-13 | 82,045 | 16.6% | 0% | no price at all |
| 2026-03-21 | 38,075 | 18.1% | 94% | incomplete |
| 2026-06-16 | 77,679 | 18.8% | 62% | |
| 2026-09-16 | 77,149 | 18.4% | 56% | `source` is blank instead of `city scrape` |

| Measure | Result | Consequence |
|---|---|---|
| Listings seen in December and June, missing in March | 37,373 | March is incomplete: flagged, and left out of openings and closures |
| Apparent closures from December to March | 47,716 | false signal; the completeness check comes before any trend |
| Listings gone between December and September | 16,763 of 82,045 (20%) | real turnover, worth a history |
| Changes from June to September | 432 hosts, 1,940 licences, 10,250 minimum stays | these columns justify a type 2 history |
| Price | absent in December, then a quote for a stay of 1 to 30 nights at varying dates | no price trend in this project |
| Listings per host published by the source | equal to our own count for every listing (June and September) | external control |
| Nights open in the next 365 days, active listings, median | 274 for large hosts, 85 for single-listing hosts | answers question 2 for Paris |
| Share held by large hosts, by neighbourhood | 35% in Bourse, 6% in Buttes-Chaumont | the city average hides the centre |
| Calendar rows | 28.2 million for one version of Paris | 468.7 million for ten cities and four versions, counted when loading |

An *active* listing received at least one review in the last 12 months. An unavailable night is either
booked or blocked by the host: the source cannot tell, so the project never calls it a booking.

## Rules of the publisher

Inside Airbnb publishes under CC BY 4.0. It asks users to take only the data they need, to download it
once, not to scrape the site and not to republish the data
([data policies](https://insideairbnb.com/data-policies/)).

- The 80 files (ten cities, four versions, listings and calendar) are listed by hand in
  `config/files.yml`. Nothing crawls the site and nothing runs on a schedule.
- A file already stored is never downloaded again. The Paris files already on the Mac are uploaded
  from there.
- Raw files stay private. The repository and the public page hold aggregated results only, with the
  city, the date and a link to the source.
- Only a fixed list of columns is stored. Host names, photos, profile links, free text and coordinates
  never reach the cloud. Host ids and registration numbers are replaced by a keyed pseudonym (HMAC):
  ids are numbers, so a plain hash could be reversed by trying them all.

## Architecture

```text
files.yml -> Step Functions -> Lambda (one per file) -> S3
S3 -> GitHub Actions -> Databricks volume -> PySpark (bronze, silver) -> dbt (gold)
gold -> small exported file -> Streamlit
```

| Tool | Role | Why |
|---|---|---|
| Terraform | bucket, function, workflow, roles, budget alert | everything can be rebuilt by command, also on another account |
| Step Functions and Lambda | one small job per file, with retries | a failed file restarts alone |
| S3 | private storage, about 2 GB | |
| GitHub Actions | tests, deployment, copy from S3 to Databricks | Databricks Free Edition has no confirmed access to a personal bucket; AWS access uses short-lived credentials, no stored key |
| PySpark and Delta on Databricks | types, rejects, completeness, comparison of calendars night by night | 468.7 million rows |
| dbt on Databricks | star schema, type 2 history, tests | |
| Streamlit | public page | reads one small file, stays online without AWS |

Airflow, Kafka and Snowflake are already used in other projects. There is no daily schedule, because
the source changes every three months.

## Tables

| Layer | Table | One row per |
|---|---|---|
| bronze | `bronze_listings`, `bronze_calendar` | source row, with city, version and file name |
| silver | `silver_listing_version` | listing and version |
| silver | `silver_calendar` | listing, version and night |
| silver | `silver_version_quality` | city and version, with the completeness flag |
| gold | `dim_listing` | listing and period (type 2: host, licence, minimum stay, room type) |
| gold | `dim_neighbourhood`, `dim_version` | neighbourhood, city version |
| gold | `fct_host_version` | host and version, with the number of listings and the host group |
| gold | `fct_listing_version` | listing and version |
| gold | `fct_open_nights_month` | listing, version and month |
| gold | `mart_large_hosts` | city, neighbourhood and version |
| gold | `mart_open_nights` | city, host group and month |

The type 2 history is rebuilt from the files with window functions. dbt snapshots are not used: they
record a change when they run, and the four versions already exist.

## Phases

Work stops after each phase for approval.

| Phase | Done when |
|---|---|
| 1. Exploration and plan | approved on 2026-12-24 |
| 2. Connection test | done on 2026-12-24, see below |
| 3. AWS with Terraform | done on 2026-12-25, see below |
| 4. PySpark | Paris first, then ten cities; row counts equal the source files; March 2026 is flagged for Paris |
| 5. dbt | tests pass, and the Paris shares are 16.6%, 18.1%, 18.8% and 18.4% |
| 6. Public page | the page is online without AWS; README and interview questions are ready |

### Phase 2 result

One invented file of 283 bytes went from S3 to Databricks through GitHub Actions in about two minutes.
PySpark stored 4 rows and the 7 dbt checks passed.

- GitHub reads S3 without any stored key. The role only accepts the main branch of this repository.
- Databricks Free Edition accepts a separate service identity with a secret, valid until 2027-06-22.
  It needs `workspace-access`, `databricks-sql-access`, and `USE CATALOG` and `CREATE SCHEMA` on the catalog.
- The service identity owns the schema, so the right to read it is granted in `databricks.yml`.
- The GitHub identity provider already existed in the AWS account for another project. Terraform reads
  it and never manages it, otherwise destroying this stack would break the other project.
- One value with a raw line break became null without any error. Phase 4 counts every value lost
  during a conversion and rejects the row.

### Phase 3 result

- The 80 files were stored in 46 seconds: 1,282,829 listing rows and 468,737,865 nights, 1.2 GB.
  Six Paris files came from the Mac, 74 were downloaded once. A second run downloads nothing.
- The whole stack was destroyed in 30 seconds and rebuilt in 39, before any real file was loaded.
- The load used 0.1% of the monthly free allowance of Lambda.
- The secret behind the pseudonyms is generated during `terraform apply` and never written to the state.
  It must not be renewed: hosts could no longer be followed from one version to the next.
- The Terraform state stays on the Mac. A team would keep it in a shared, locked S3 backend.

Listings per version. March 2026 is far below June in Berlin (-54%), Paris (-51%), London (-42%),
Amsterdam (-37%) and Rome (-19%).

| City | Dec 2025 | Mar 2026 | Jun 2026 | Sep 2026 |
|---|---|---|---|---|
| Amsterdam | 10,835 | 6,503 | 10,369 | 10,612 |
| Athens | 14,842 | 13,304 | 14,337 | 15,134 |
| Barcelona | 18,177 | 16,107 | 15,293 | 15,236 |
| Berlin | 14,470 | 5,856 | 12,776 | 12,376 |
| Lisbon | 25,277 | 24,950 | 24,876 | 25,020 |
| London | 95,688 | 53,639 | 92,638 | 91,954 |
| Madrid | 24,616 | 23,002 | 22,708 | 23,109 |
| New York City | 36,261 | 35,979 | 30,259 | 29,918 |
| Paris | 82,045 | 38,075 | 77,679 | 77,149 |
| Rome | 37,162 | 30,063 | 37,084 | 37,451 |

## Risks

| Risk | Answer |
|---|---|
| The daily quota of Databricks Free Edition is not published | cities are added one by one; fallback: PySpark in Docker, not tested |
| GitHub Actions needs a stored secret for Databricks: signing in without one requires account admin rights, which Free Edition does not give | a separate service identity with limited rights and an expiry date, never the personal account |
| The free AWS plan ends on 2027-04-24, then the account closes (97 USD of credits left on 2026-12-24) | the AWS phase comes first, the files are also kept in Databricks, the page does not need AWS |
| The account runs at most 10 Lambda functions at once | the workflow starts 5 downloads at a time |
| March 2026 is incomplete in at least five cities | completeness check on every city and version before any trend |
| The threshold of 10 listings is a choice | results are also shown for 2 listings or more |
| One company can use several accounts | the share of large hosts is a minimum |
