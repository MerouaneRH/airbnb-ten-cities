"""Charts in black and grey: black carries the subject, grey the comparison."""

import json

import altair as alt
import pandas as pd

INK, MID, SOFT = "#000000", "#6b6b6b", "#a3a3a3"
LINE, LABEL = "#e5e5e5", "#525252"
FONT = "Hanken Grotesk, sans-serif"
ROW = 38


def _finish(chart: alt.Chart, height: int, right: int = 4) -> alt.Chart:
    return (
        chart.properties(height=height, padding={"left": 0, "top": 4, "right": right, "bottom": 4})
        .configure(font=FONT, background="transparent")
        .configure_view(stroke=None)
        .configure_axis(
            domain=False,
            ticks=False,
            gridColor=LINE,
            labelColor=LABEL,
            labelFontSize=13,
            labelPadding=8,
            title=None,
        )
        .configure_legend(
            orient="top",
            title=None,
            labelColor=INK,
            labelFontSize=13,
            symbolSize=110,
            symbolStrokeWidth=0,
            columnPadding=24,
            offset=12,
        )
    )


def dumbbell(rows: pd.DataFrame, names: tuple[str, str], axis: alt.Axis) -> alt.Chart:
    """Two values per row, in display order: before, after, and their texts."""
    grey, black = names
    f"{json.dumps(grey)} : {json.dumps(black)}"
    order = rows["row"].tolist()
    y = alt.Y("row:N", sort=order, axis=alt.Axis(labelFontSize=14, labelColor=INK, grid=False))
    x_scale = alt.Scale(domainMin=0, nice=True)
    tooltip = [
        alt.Tooltip("row:N", title=" "),
        alt.Tooltip("after_text:N", title=black),
        alt.Tooltip("before_text:N", title=grey),
    ]
    link = (
        alt.Chart(rows)
        .mark_rule(strokeWidth=2, color=LINE)
        .encode(y=y, x=alt.X("before:Q", scale=x_scale, axis=axis), x2="after:Q")
    )
    dots = (
        alt.Chart(rows)
        .transform_fold(["before", "after"], as_=["when", "value"])
        .transform_calculate(
            series=f"datum.when === 'before' ? {json.dumps(grey)} : {json.dumps(black)}"
        )
        .mark_point(filled=True, size=130, opacity=1, stroke="#ffffff", strokeWidth=2)
        .encode(
            y=y,
            x=alt.X("value:Q", scale=x_scale, axis=axis),
            color=alt.Color("series:N", scale=alt.Scale(domain=[grey, black], range=[SOFT, INK])),
        )
    )
    value = (
        alt.Chart(rows)
        .mark_text(align="right", dx=52, fontSize=14, fontWeight=600, color=INK)
        .encode(y=y, x=alt.value("width"), text="after_text:N")
    )
    # Easy to reach: the whole row answers, not only the dots
    target = (
        alt.Chart(rows)
        .mark_bar(opacity=0, height=ROW - 4)
        .encode(y=y, x=alt.value(0), x2=alt.value("width"), tooltip=tooltip)
    )
    return _finish(alt.layer(link, dots, value, target), ROW * len(rows), right=56)


def bars(rows: pd.DataFrame, reference: float, reference_text: str) -> alt.Chart:
    """Ranked bars. Columns: row, value, text, tooltip columns. Dashed line: the whole city."""
    order = rows["row"].tolist()
    top = max(rows["value"].max(), reference)
    x = alt.X("value:Q", axis=None, scale=alt.Scale(domain=[0, top * 1.12]))
    y = alt.Y("row:N", sort=order, axis=alt.Axis(labelFontSize=13, labelColor=INK, labelLimit=230))
    tooltip = [
        alt.Tooltip("row:N", title=" "),
        alt.Tooltip("text:N", title=rows.attrs["share"]),
        alt.Tooltip("listings:N", title=rows.attrs["listings"]),
    ]
    bar = (
        alt.Chart(rows)
        .mark_bar(color=INK, height=10, cornerRadiusEnd=4)
        .encode(x=x, y=y, tooltip=tooltip)
    )
    label = bar.mark_text(align="left", dx=8, fontSize=13, color=INK).encode(text="text:N")
    line = pd.DataFrame({"value": [reference], "text": [reference_text]})
    rule = alt.Chart(line).mark_rule(strokeDash=[6, 4], strokeWidth=1.5, color=LABEL).encode(x=x)
    name = (
        alt.Chart(line)
        .mark_text(align="center", baseline="bottom", dy=-6, fontSize=12, color=LABEL)
        .encode(x=x, y=alt.value(0), text="text:N")
    )
    chart = _finish(alt.layer(bar, label, rule, name), 28 * len(rows))
    return chart.properties(padding={"left": 0, "top": 24, "right": 4, "bottom": 4})


def lines(rows: pd.DataFrame, names: list[str], months: list[str], percent: str) -> alt.Chart:
    """One line per size of host. Columns: month, series, value, text."""
    # The full year is written once, under January
    label = (
        f"{json.dumps(months)}[month(datum.value)]"
        " + (month(datum.value) === 0 ? ' ' + year(datum.value) : '')"
    )
    x = alt.X("month:T", axis=alt.Axis(labelExpr=label, tickCount="month", grid=False))
    y = alt.Y(
        "value:Q",
        scale=alt.Scale(domain=[0, max(0.5, rows["value"].max())], nice=True),
        axis=alt.Axis(tickCount=4, labelExpr=f"round(datum.value * 100) + {json.dumps(percent)}"),
    )
    line = (
        alt.Chart(rows)
        .mark_line(strokeWidth=2, strokeCap="round", strokeJoin="round")
        .encode(
            x=x,
            y=y,
            color=alt.Color("series:N", scale=alt.Scale(domain=names, range=[SOFT, MID, INK])),
        )
    )
    wide = rows.pivot(index="month", columns="series", values="text").reset_index()
    wide["month_text"] = [f"{months[month.month - 1]} {month.year}" for month in wide["month"]]
    hover = alt.selection_point(
        nearest=True, on="pointerover", clear="pointerout", fields=["month"], empty=False
    )
    rule = (
        alt.Chart(wide)
        .mark_rule(strokeWidth=1, color=LABEL)
        .encode(
            x=x,
            opacity=alt.condition(hover, alt.value(1), alt.value(0)),
            tooltip=[alt.Tooltip("month_text:N", title=" ")]
            + [alt.Tooltip(f"{name}:N", title=name) for name in reversed(names)],
        )
        .add_params(hover)
    )
    dots = (
        alt.Chart(rows)
        .mark_point(filled=True, size=70, stroke="#ffffff", strokeWidth=2)
        .encode(
            x=x,
            y=y,
            color=alt.Color("series:N", scale=alt.Scale(domain=names, range=[SOFT, MID, INK])),
            opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        )
    )
    return _finish(alt.layer(line, dots, rule), 260)
