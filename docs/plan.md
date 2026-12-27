# Plan and results

Written before the first line of code, then completed at the end of each phase.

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
| Apparent closures from December to March | 47,716, of which 37,694 came back in June or September | false signal for these at least; the completeness check comes before any trend |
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
gold -> small exported files -> Streamlit
```

| Tool | Role | Why |
|---|---|---|
| Terraform | bucket, function, workflow, roles, budget alert | everything can be rebuilt by command, also on another account |
| Step Functions and Lambda | one small job per file, with retries | a failed file restarts alone |
| S3 | private storage, about 2 GB | |
| GitHub Actions | tests, deployment, copy from S3 to Databricks | Databricks Free Edition has no confirmed access to a personal bucket; AWS access uses short-lived credentials, no stored key |
| PySpark and Delta on Databricks | types, rejects, completeness, comparison of calendars night by night | 468.7 million rows |
| dbt on Databricks | star schema, type 2 history, tests | |
| Streamlit | public page | reads five small files, stays online without AWS |

Airflow, Kafka and Snowflake are already used in other projects. There is no daily schedule, because
the source changes every three months.

## Tables

| Layer | Table | One row per |
|---|---|---|
| bronze | the files of the volume | they never change and hold no personal data; copying 469 million raw rows to a table would only double the work |
| silver | `silver_listing_version` | listing and version |
| silver | `silver_calendar` | listing, version and night |
| silver | `silver_open_nights_month` | listing, version and month |
| silver | `silver_night_changes` | listing, version and month: nights closed or reopened since the previous usable version |
| silver | `silver_rejects` | rejected source row, with its reasons |
| silver | `silver_version_quality` | city and version: row counts, completeness |
| gold | `dim_version` | city and version, with the previous usable version |
| gold | `dim_neighbourhood` | neighbourhood |
| gold | `dim_listing` | listing and period (type 2: host, licence, minimum stay, room type) |
| gold | `fct_host_version` | host and version, with the size of the host |
| gold | `fct_listing_version` | listing and version |
| gold | `fct_open_nights_month` | listing, version and month (view) |
| gold | `mart_large_hosts_city`, `mart_large_hosts_neighbourhood` | city or neighbourhood, and version |
| gold | `mart_open_nights_year` | city, version and size of host |
| gold | `mart_open_nights_month` | city, version, size of host and month |
| gold | `mart_night_changes` | city, version, size of host and month: nights closed since the previous usable version |

The type 2 history is rebuilt from the files with window functions. dbt snapshots are not used: they
record a change when they run, and the four versions already exist.

## Phases

Each phase ends with a check before the next one starts.

| Phase | Done when |
|---|---|
| 1. Exploration and plan | done on 2026-12-24 |
| 2. Connection test | done on 2026-12-24, see below |
| 3. AWS with Terraform | done on 2026-12-25, see below |
| 4. PySpark | done on 2026-12-25, see below |
| 5. dbt | done on 2026-12-25, see below |
| 6. Public page | done on 2026-12-25: [airbnb-ten-cities.streamlit.app](https://airbnb-ten-cities.streamlit.app) reads small files of totals and works without AWS or Databricks |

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

### Phase 4 result

The ten cities take 40 to 90 seconds each, one after the other. Every source row is in a table: 1,282,829
listings and 468,737,865 nights, no reject. Running a city again changes nothing.

Controls on Paris, computed separately with DuckDB from the original files: shares of large hosts,
19,738,690 nights compared between June and September, 1,539,332 closed and 1,600,835 reopened. All equal.
Our number of listings per host equals the one published by the source for all 1,282,829 rows.

**Completeness.** A home seen before and after a version, but absent from it, was missed by the scrape.
In June this concerns 0.5% to 1.8% of the homes. In March: Berlin 57.0%, Paris 54.3%, London 46.6%,
Amsterdam 40.4%, Rome 18.5%, Athens 6.6%. These six versions are flagged `incomplete` (limit: 5%) and are not
used to compare nights. The first and last versions cannot be checked this way: `not verifiable`.

**Dormant homes.** In Paris, 54% of the homes missed in March were closed for the whole year in both
December and June. A third of the September listings have no open night at all. The share of large hosts is
therefore given twice: among all listings, and among those with at least one open night.

**The answer of Paris is not the answer of the ten cities.** The gap goes from 20 nights in Rome to 224 in
Amsterdam. September 2026, *open* means at least one open night, nights are medians of active listings. These
figures were corrected on 2026-12-27, see below:

| City | Large hosts, all listings | Large hosts, open listings | Open nights, large hosts | Open nights, single listing |
|---|---|---|---|---|
| Barcelona | 48.9% | 52.4% | 283 | 219 |
| Madrid | 40.8% | 43.7% | 269 | 208 |
| Athens | 38.9% | 39.3% | 317 | 267 |
| Lisbon | 35.0% | 34.1% | 298 | 261 |
| New York City | 27.0% | 31.8% | 271 | 223 |
| London | 24.6% | 30.9% | 246 | 142 |
| Paris | 18.4% | 24.2% | 274 | 85 |
| Berlin | 15.7% | 20.6% | 309 | 98 |
| Rome | 18.8% | 18.9% | 265 | 245 |
| Amsterdam | 3.0% | 4.4% | 263 | 39 |

**Known defect of the source.** In Paris in September, 788 listings have a calendar of 366 to 370 nights:
two readings a few days apart were merged. For 737 of them the two source files disagree on the open nights.
The other cities were not checked at that time. They should have been: see the correction of 2026-12-27.

### Phase 5 result

`dbt build` creates 11 models and runs 43 data tests and 4 unit tests in about two minutes.

- `dim_listing` holds 608,395 periods for 437,059 listings. On the Paris version of September it finds 432 new
  hosts, 103 new room types and 1,940 new licences, as the separate calculation did.
- An empty minimum stay keeps the last known value. Without this rule, 2,119 false changes would appear.
- Ventosa is the name of two places around Lisbon, so the key of a neighbourhood holds its municipality.
- The tests were tested: with a wrong definition of a large host, the unit test failed, eight models were
  skipped and the published figures did not move.
- The five result tables have a contract: a renamed or retyped column stops the build.

Share of the open listings held by large hosts, December 2025 to September 2026: up in Lisbon (+3.3 points),
Athens (+3.2), Rome (+2.7), Paris (+2.4) and London (+1.5); down in Barcelona (-2.3) and New York City (-1.2);
less than one point in Madrid, Berlin and Amsterdam.

### Correction of 2026-12-27

From 2026-12-25 to 2026-12-27 the public page said that large hosts had fewer open nights than single-listing
hosts in Madrid: 170 against 207. This was wrong. It came from the source and from a check that was missing.

- The number of open nights is published twice: in a column of the listings file, and in the calendar. They are
  equal in nearly every version: 680 differences in 944,870 rows. In September 2026 there are 7,979 differences in
  337,959 rows, and 62% of them are in Madrid and Barcelona.
- For these homes the listings file nearly always says 0. Their calendar shows 283 open nights (median). Only 41 of
  them belong to a host with a single listing, so the comparison between the two groups was distorted.
- Two charts of the page contradicted each other in Madrid: the months showed large hosts ahead, the year showed
  them behind. This is how the error was found.

Open nights and open listings are now counted in the calendars, in `fct_listing_version`. Large hosts have more
open nights in the ten cities, and this holds if the 7,979 homes are left out instead. In Rome the gap is not
stable: it was reversed in June (214 against 235). The share of large hosts moves by less than two points:
Barcelona 52% instead of 51%, Madrid 44% instead of 42%, Paris 24% instead of 25%.

Three safeguards were added: a unit test (the calendar wins), a dbt test (a new version where more than 2% of the
listings differ stops the build), and a test of the page (the year and the months must tell the same story). The
last one fails on the old figures.

## Risks

| Risk | Answer |
|---|---|
| The daily quota of Databricks Free Edition is not published | cities are added one by one; fallback: PySpark in Docker, not tested |
| GitHub Actions needs a stored secret for Databricks: signing in without one requires account admin rights, which Free Edition does not give | a separate service identity with limited rights and an expiry date, never the personal account |
| The free AWS plan ends in April 2027, then the account closes | the AWS phase comes first, the files are also kept in Databricks, the page does not need AWS |
| The account runs at most 10 Lambda functions at once | the workflow starts 5 downloads at a time |
| March 2026 is incomplete in at least five cities | completeness check on every city and version before any trend |
| The threshold of 10 listings is a choice | results are also shown for 2 listings or more |
| One company can use several accounts | the share of large hosts is a minimum |
