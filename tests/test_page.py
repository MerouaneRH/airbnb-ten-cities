from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from text import CITIES, TEXT, enumerate_names, number, percent, points

APP = Path(__file__).parents[1] / "app"


@pytest.mark.parametrize("language", ["fr", "en"])
def test_the_page_opens_for_every_city(language):
    page = AppTest.from_file(str(APP / "main.py"), default_timeout=60).run()
    page.segmented_control[0].set_value(language).run()
    assert page.title[0].value == TEXT[language]["title"]

    for city in CITIES:
        page.selectbox(key="city").set_value(city).run()
        assert not page.exception, f"{language} {city}"


def test_both_languages_have_the_same_words():
    assert TEXT["fr"].keys() == TEXT["en"].keys()
    for names in CITIES.values():
        assert names.keys() == TEXT.keys()


def test_the_exported_files_hold_totals_only():
    files = {path.stem: pd.read_csv(path) for path in (APP / "data").glob("*.csv")}

    assert set(files) == {
        "cities",
        "neighbourhoods",
        "open_nights_year",
        "open_nights_month",
        "night_changes",
    }
    for name, table in files.items():
        assert not {"listing_id", "host_key", "license_key"} & set(table.columns), name
        assert set(table["city"]) == set(CITIES), name
    assert files["neighbourhoods"]["open_listings"].min() >= 30


def test_the_year_and_the_months_tell_the_same_story():
    """The yearly figures once showed large hosts behind in Madrid, and ahead in every month."""
    year = pd.read_csv(APP / "data" / "open_nights_year.csv", dtype={"host_group": str})
    year = year[year["version_month"] == "2026-09"]
    year = year.pivot(index="city", columns="host_group", values="median_open_nights")
    months = pd.read_csv(APP / "data" / "open_nights_month.csv", dtype={"host_group": str})
    months = months.pivot_table(index="city", columns="host_group", values="share_open")

    for city in CITIES:
        year_gap = year.loc[city, "10 or more"] - year.loc[city, "1"]
        month_gap = months.loc[city, "10 or more"] - months.loc[city, "1"]
        assert year_gap * month_gap > 0, city


def test_the_sentence_about_dormant_listings_of_paris_is_true():
    cities = pd.read_csv(APP / "data" / "cities.csv")
    paris = cities[(cities["city"] == "paris") & (cities["version_month"] == "2026-09")].iloc[0]

    assert 1 - paris["open_listings"] / paris["listings"] == pytest.approx(1 / 3, abs=0.02)


def test_formats():
    assert number(77149, "en") == "77,149"
    assert number(77149, "fr") == "77\u202f149"
    assert percent(0.2451, "en") == "25%"
    assert points(-0.0401, "fr") == "\u22124,0"
    assert enumerate_names(["Paris", "Rome"], "fr") == "Paris et Rome"
