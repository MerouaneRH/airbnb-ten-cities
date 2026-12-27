"""Public page. It reads the small files of app/data: no access to AWS or Databricks is needed."""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from charts import bars, dumbbell, lines
from text import CITIES, MONTHS, TEXT, enumerate_names, number, percent, points

DATA = Path(__file__).parent / "data"
FIRST, LAST = "2025-12", "2026-09"
SINGLE, LARGE = "1", "10 or more"
POINT = 0.01  # a smaller change is not mentioned
REVERSED_NIGHTS = -10  # the gap must be clear before the page calls it reversed

st.set_page_config(page_title="Airbnb, ten cities", layout="centered")


@st.cache_data
def read(name: str, *dates: str) -> pd.DataFrame:
    return pd.read_csv(DATA / f"{name}.csv", dtype={"host_group": str}, parse_dates=list(dates))


def show(chart: alt.Chart) -> None:
    st.altair_chart(chart, width="stretch", theme=None)


def figures(table: pd.DataFrame) -> None:
    with st.expander(words["figures"]):
        st.dataframe(table, hide_index=True, width="stretch")


# Language
browser = "fr" if (st.context.locale or "").startswith("fr") else "en"
corner = st.container(horizontal=True, horizontal_alignment="right")
language = (
    corner.segmented_control(
        "Langue / Language",
        ["fr", "en"],
        default=browser,
        format_func=str.upper,
        label_visibility="collapsed",
    )
    or browser
)
words = TEXT[language]
name = {city: names[language] for city, names in CITIES.items()}
unit = "\u00a0%" if language == "fr" else "%"

cities = read("cities")
latest = cities[cities["version_month"] == LAST].set_index("city")

# Title
st.title(words["title"])
shares = latest["share_large_hosts_open"]
st.markdown(
    "##### "
    + words["lead"].format(
        low=percent(shares.min(), language), high=percent(shares.max(), language)
    )
)

# Who holds the listings
st.header(words["share_title"])
st.caption(words["share_caption"])
share = cities.pivot(index="city", columns="version_month", values="share_large_hosts_open")
share = share.sort_values(LAST, ascending=False)
rows = pd.DataFrame(
    {
        "row": [name[city] for city in share.index],
        "before": share[FIRST].to_numpy(),
        "after": share[LAST].to_numpy(),
        "before_text": [percent(value, language) for value in share[FIRST]],
        "after_text": [percent(value, language) for value in share[LAST]],
    }
)
axis = alt.Axis(tickCount=6, labelExpr=f"round(datum.value * 100) + '{unit}'")
show(dumbbell(rows, (words["december"], words["september"]), axis))
change = (share[LAST] - share[FIRST]).sort_values(ascending=False)
st.markdown(
    words["share_change"].format(
        up=enumerate_names([name[c] for c in change[change >= POINT].index], language),
        down=enumerate_names([name[c] for c in change[change <= -POINT].index[::-1]], language),
    )
)
figures(
    pd.DataFrame(
        {
            words["city"]: rows["row"],
            words["december"]: rows["before_text"],
            words["september"]: rows["after_text"],
            words["open_listings"]: [
                number(latest.loc[city, "open_listings"], language) for city in share.index
            ],
        }
    )
)

# Open all year?
st.header(words["nights_title"])
st.caption(words["nights_caption"])
year = read("open_nights_year")
nights = year[year["version_month"] == LAST].pivot(
    index="city", columns="host_group", values="median_open_nights"
)
gap = (nights[LARGE] - nights[SINGLE]).sort_values(ascending=False)
nights = nights.loc[gap.index]
rows = pd.DataFrame(
    {
        "row": [name[city] for city in nights.index],
        "before": nights[SINGLE].to_numpy(),
        "after": nights[LARGE].to_numpy(),
        "before_text": [number(value, language) for value in nights[SINGLE]],
        "after_text": [number(value, language) for value in nights[LARGE]],
    }
)
groups = words["groups"]
show(dumbbell(rows, (groups[SINGLE], groups[LARGE]), alt.Axis(tickCount=6)))
widest, narrowest = gap.index[0], gap.index[-1]
sentence = words["nights_change"].format(
    widest=name[widest],
    single=number(nights.loc[widest, SINGLE], language),
    large=number(nights.loc[widest, LARGE], language),
)
if gap[narrowest] <= REVERSED_NIGHTS:
    reversed_cities = [name[c] for c in gap[gap <= REVERSED_NIGHTS].index]
    ending = words["nights_reversed"].format(cities=enumerate_names(reversed_cities, language))
else:
    ending = words["nights_narrowest"].format(
        city=name[narrowest],
        single=number(nights.loc[narrowest, SINGLE], language),
        large=number(nights.loc[narrowest, LARGE], language),
    )
st.markdown(f"{sentence} {ending}")
figures(
    pd.DataFrame(
        {
            words["city"]: rows["row"],
            groups[SINGLE]: rows["before_text"],
            groups["2 to 9"]: [number(value, language) for value in nights["2 to 9"]],
            groups[LARGE]: rows["after_text"],
        }
    )
)

# One city
st.header(words["city_title"])
options = sorted(CITIES, key=lambda city: name[city])
city = st.selectbox(
    words["city"], options, index=options.index("paris"), format_func=name.get, key="city"
)
row = latest.loc[city]
tiles = st.columns(4)
tiles[0].metric(words["listings"], number(row["listings"], language))
tiles[1].metric(words["open_listings"], number(row["open_listings"], language))
tiles[2].metric(
    words["share"],
    percent(row["share_large_hosts_open"], language),
    words["since"].format(points=points(change[city], language)),
    delta_color="off",
    delta_arrow="off",
)
tiles[3].metric(
    words["largest"],
    number(row["largest_host_listings"], language),
    words["largest_unit"],
    delta_color="off",
    delta_arrow="off",
)

st.subheader(words["places_title"])
st.caption(words["places_caption"])
places = read("neighbourhoods")
places = places[places["city"] == city].copy()
# Two places can share a name: their municipality tells them apart
twins = places["neighbourhood"].duplicated(keep=False)
places["row"] = places["neighbourhood"].where(
    ~twins, places["neighbourhood"] + " (" + places["neighbourhood_group"].fillna("") + ")"
)
places["value"] = places["share_large_hosts_open"]
places["text"] = [percent(value, language) for value in places["value"]]
places["listings"] = [number(value, language) for value in places["open_listings"]]
top = places.head(10)[["row", "value", "text", "listings"]]
top.attrs = {"share": words["share"], "listings": words["open_listings"]}
whole = row["share_large_hosts_open"]
show(bars(top, whole, f"{words['whole_city']} {percent(whole, language)}"))
figures(
    places[["row", "text", "listings"]].rename(
        columns={
            "row": words["place"],
            "text": words["share"],
            "listings": words["open_listings"],
        }
    )
)

for file, column, title, caption in (
    ("open_nights_month", "share_open", "months_title", "months_caption"),
    ("night_changes", "share_closed_since", "closed_title", "closed_caption"),
):
    st.subheader(words[title])
    st.caption(words[caption])
    months = read(file, "month")
    months = months[months["city"] == city]
    months = pd.DataFrame(
        {
            "month": months["month"],
            "series": months["host_group"].map(groups),
            "value": months[column],
            "text": [percent(value, language) for value in months[column]],
        }
    )
    show(lines(months, list(groups.values()), MONTHS[language], unit))
    table = months.pivot(index="month", columns="series", values="text")[list(groups.values())]
    table.insert(
        0, words["month"], [f"{MONTHS[language][m.month - 1]} {m.year}" for m in table.index]
    )
    figures(table)

# Method
st.header(words["method_title"])
partial = cities.loc[cities["status"] == "incomplete", "city"]
st.markdown(
    words["method"].format(
        incomplete=enumerate_names(sorted(name[c] for c in partial.unique()), language)
    )
)
st.caption(words["source"])
