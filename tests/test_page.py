"""The web page opens, shows the record's money, and draws every chart it promises.

Streamlit's headless runner executes `streamlit_app.py` as a visitor's browser would ask
for it, with no server.  It reads the charts' specifications, not their pixels, so what
it can pin is what a specification states: which numbers, which hours, how tall.

Two failures happened and are pinned here.  A 25-hour clock-change day repeats 02:00,
which collapsed two hours into one on a chart keyed by clock time.  And Streamlit fits
a chart's title and legend inside the height it is given: at 150 pixels the battery
chart's drawing area shrank to nothing on the hosted page (2 November 2026).  The
height test is a stand-in for looking; the page is still checked in a browser.
"""

from __future__ import annotations

import json
import re
from datetime import date

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src import config as cfg

APP = str(cfg.ROOT / "streamlit_app.py")        # AppTest resolves against the caller, not cwd
LEGEND_ROOM = 250                               # pixels a chart with a legend on top needs


def _run(day: date | None = None) -> AppTest:
    page = AppTest.from_file(APP, default_timeout=60).run()
    if day is not None:
        page.date_input[0].set_value(day).run()
    assert not page.exception, [e.message for e in page.exception]
    return page


def _specs(page: AppTest) -> list[dict]:
    return [json.loads(chart.proto.spec) for chart in page.get("vega_lite_chart")]


def _text(page: AppTest) -> str:
    return " ".join(m.value for m in page.markdown)


# ── The money, against the record ─────────────────────────────────────────────

def test_page_leads_with_the_recorded_euros():
    record = pd.read_csv(cfg.CAPTURE_SCORES)
    first = record.loc[(record.split == "test") & (record.commit == record.commit.iloc[0])]
    euros = dict(zip(first.run, first.earned / 2))            # 2024 and 2025: two years
    tiles = {m.label: m.value for m in _run().metric[:3]}     # the headline row
    assert tiles == {"The maximum": f"{euros['ceiling']:,.0f} €",
                     "Our forecast": f"{euros['bids strict']:,.0f} €",
                     "No forecast": f"{euros['naive (field)']:,.0f} €"}


# ── Every hour of a clock-change day ──────────────────────────────────────────

def _hour_axes(spec: dict | list) -> list[list[str]]:
    """Every hour-of-day axis in a chart: the order list of each `slot` x encoding."""
    found = []
    if isinstance(spec, dict):
        if spec.get("field") == "slot" and isinstance(spec.get("sort"), list):
            found.append(spec["sort"])
        for value in spec.values():
            found += _hour_axes(value)
    elif isinstance(spec, list):
        for value in spec:
            found += _hour_axes(value)
    return found


@pytest.mark.parametrize("day, hours", [(date(2025, 3, 30), 23), (date(2025, 10, 26), 25)])
def test_page_draws_every_hour_of_a_clock_change_day(day, hours):
    page = _run(day)
    assert f"{day.day} {day.strftime('%B %Y')}" in _text(page)
    axes = [axis for spec in _specs(page) for axis in _hour_axes(spec)]
    assert all(len(set(axis)) == len(axis) for axis in axes)    # no hour drawn over another
    assert sum(len(axis) == hours for axis in axes) >= 2        # the day's prices and battery


# ── What a visitor can do and see ─────────────────────────────────────────────

def test_the_example_days_open_in_explore_a_day():
    page = _run()
    named = next(m.value for m in page.markdown if "Off by" in m.value and "right places" in m.value)
    page.get("button_group")[1].set_value("Big miss, order right").run()
    shown = pd.Timestamp(page.date_input[0].value)
    assert f"{shown.day} {shown.strftime('%B %Y')}" in named          # the day Part 2 describes


def test_the_arrows_step_one_day_and_stop_at_the_ends():
    page = _run(date(2024, 1, 2))                                   # the test years' second day
    arrow = {b.label: b for b in page.button}
    arrow["←"].click().run()
    arrow = {b.label: b for b in page.button}
    assert page.date_input[0].value == date(2024, 1, 1)
    assert arrow["←"].disabled                                      # no day before the period
    arrow["→"].click().run()
    assert page.date_input[0].value == date(2024, 1, 2)


def test_no_sentence_names_the_same_share_twice():
    assert not re.search(r"(\d+%) (?:to|and) \1", _text(_run()))    # "97% to 97%"


def test_every_chart_with_a_legend_has_room_to_draw():
    for spec in _specs(_run()):
        if '"orient": "top"' in json.dumps(spec):
            assert spec.get("height", 0) >= LEGEND_ROOM, spec.get("height")


# ── Part 2's claim, held to the data ──────────────────────────────────────────
# Part 2 opens with a fixed sentence: the order of the hours moves the money, the
# size of the miss barely does.  The four numbers under it are recomputed from the
# file, so this keeps the sentence true if the file is ever rebuilt.

@pytest.mark.parametrize("period", ["2024–25: the test years", "2023: the practice year"])
def test_the_order_moves_the_money_and_the_miss_does_not(period):
    page = _run()
    page.get("button_group")[0].set_value(period).run()
    table = next(m.value for m in page.markdown if m.value.startswith("| |"))
    (a, b), (c, d) = [[int(v) for v in re.findall(r"\*\*(\d+)%\*\*", line)]
                      for line in table.splitlines()[2:]]              # rows: in order, less
    by_order = (a + b) / 2 - (c + d) / 2                               # down a column
    by_miss = abs((a + c) / 2 - (b + d) / 2)                           # across a row
    assert by_order > 0 and by_order > 2 * by_miss, (a, b, c, d)


# ── Part 4: the daily run ─────────────────────────────────────────────────────
# The real record up to 9 December, every day of it settled, with the clock set: an
# evening with tomorrow forecast, one on the simple rule, a missed evening, an
# afternoon before the run, and after the trial.  Each must say why and draw a day,
# never an empty chart (AppTest runs the page in this process, so a patch applies).

from scripts import page_data as PD                    # noqa: E402

SETTLED = "2026-12-09"                                  # the record's last day paid before 10 Dec


@pytest.fixture
def daily_at(tmp_path, monkeypatch):
    record = pd.read_csv(cfg.DAILY)
    path = tmp_path / "daily.csv"
    record.loc[record.day <= SETTLED].to_csv(path, index=False)
    monkeypatch.setattr(cfg, "DAILY", path)

    def at(now: str) -> AppTest:
        monkeypatch.setattr(PD, "berlin_now", lambda: pd.Timestamp(now))
        return _run()
    return at


def _part4(page: AppTest) -> str:
    text = _text(page)
    return text[text.index("Since 20 November"):]


@pytest.mark.parametrize("now, says, day", [
    ("2026-12-08 21:40", "Tomorrow, Wednesday 9 December", "2026-12-09"),
    ("2026-11-21 21:40", "on the simple rule", "2026-11-22"),
    ("2026-12-02 23:30", "the evening run did not finish", "2026-11-30"),
    ("2026-12-09 15:00", "made this evening", "2026-12-09"),
    ("2026-12-20 10:00", "The trial ended on 18 December", "2026-12-09")])
def test_part_4_says_why_and_draws_a_day(daily_at, now, says, day):
    page = daily_at(now)
    text = _part4(page)
    assert says in text
    assert "This project uses only free data." in text
    hours = pd.date_range(day, periods=24, freq="h").strftime("%H:%M").tolist()
    drawn = [spec for spec in _specs(page) if "Plan sent" in json.dumps(spec)]
    assert drawn and hours in _hour_axes(drawn[0])          # the battery's chart, the day's hours


def test_part_4_says_why_a_day_ran_on_the_simple_rule(daily_at):
    assert "a price the forecasts need" in _part4(daily_at("2026-11-21 21:40"))


def test_part_4_leads_with_what_the_plans_sent_earned(daily_at):
    now = pd.Timestamp("2026-12-10 12:00")
    days = PD.trial_days(PD.read_daily(), now)
    paid = days.loc[days.ceiling.notna()]
    text = _part4(daily_at(f"{now}"))
    assert (f"On the {len(paid)} days paid so far, the plans sent earned "
            f"{paid.earned.sum():,.0f} € of a possible {paid.ceiling.sum():,.0f} €") in text


@pytest.mark.parametrize("day, says, charts", [
    ("2026-11-28", "Saturday 28 November: no plan.** A price the simple rule needed", False),
    ("2026-11-22", "Sunday 22 November: planned on the simple rule.** ENTSO-E had not", True),
    ("2026-11-27", "Friday 27 November: planned on the three forecasts averaged.**", True)])
def test_a_day_clicked_in_the_record_says_what_it_ran_on(daily_at, day, says, charts):
    page = daily_at("2026-12-08 21:40")                     # tomorrow, 9 December, is planned
    page.session_state["trial_day"] = day                   # what a click on its column sets
    page.run()
    assert says in _part4(page) and "Tomorrow, Wednesday 9 December" not in _part4(page)
    drawn = [spec for spec in _specs(page) if "Plan sent" in json.dumps(spec)]
    assert bool(drawn) == charts                            # a day with no plan has no rows
    if charts:                                              # every day has the same clock: check its euros
        paid = PD.trial_days(PD.read_daily(), pd.Timestamp("2026-12-08 21:40")).loc[day]
        assert (f"the plan sent earned {paid.earned:,.0f} € of a possible {paid.ceiling:,.0f} €"
                in " ".join(c.value for c in page.caption))


def test_part_4_lists_every_trial_day_with_why_one_has_no_plan(daily_at):
    page = daily_at("2026-12-10 12:00")
    table = next(frame.value for frame in page.table if "Note" in frame.value.columns)
    assert len(table) == len(pd.date_range("2026-11-20", "2026-12-10"))
    assert table.Note.str.contains("never started").sum() == 8         # 1 to 8 December
