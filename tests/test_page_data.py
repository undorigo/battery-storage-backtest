"""The web page shows the record, not a second version of it.

`reports/page.parquet` is committed so a clean clone and the hosted page can draw every
hour without MLflow.  That makes it a copy, and a copy can drift: a rebuilt plan, a
settlement path touched, a split mislabelled.  These tests read the committed file
against the committed record, offline, so the page cannot quietly disagree with the
README.

The test that carries the weight is `test_held_back_totals_equal_the_record`: a plan
settled at anything but the real prices lands in the totals, and the totals are held
to the cent.
"""

from __future__ import annotations

import pandas as pd
import pytest

from src import backtest as BT
from src import config as cfg

HOURS = {"valid": 8_760, "test": 17_544}               # 2023; 2024-25, both on real hours


@pytest.fixture(scope="module")
def page() -> pd.DataFrame:
    return pd.read_parquet(cfg.PAGE_DATA)


def _earned(page: pd.DataFrame, split: str) -> pd.Series:
    totals = page.loc[page.split == split].filter(like="earned:").sum()
    return totals.rename(lambda c: c.removeprefix("earned:"))


# ── Against the record ────────────────────────────────────────────────────────
# 2024-25 has rows in `capture_scores.csv`, stamped with the reading that wrote them;
# the first reading is the one the README states.  2023 has no rows file, so its
# shares are held to the figures `docs/decisions.md` states, to the decimal shown.

def test_held_back_totals_equal_the_record(page):
    record = pd.read_csv(cfg.CAPTURE_SCORES)
    first = record.loc[(record.split == "test") & (record.commit == record.commit.iloc[0])]
    got = _earned(page, "test")
    for run, earned in zip(first.run, first.earned):
        assert got[run] == pytest.approx(earned, abs=0.01), run


STATED_2023 = {"LEAR": 0.910, "tree": 0.907, "straight line": 0.916, "average": 0.939,
               "naive (field)": 0.795, "bids strict": 0.810, "bids pair": 0.922}

def test_2023_shares_equal_the_stated_ones(page):
    got = _earned(page, "valid")
    assert round(got["ceiling"]) == 50_557
    for run, share in STATED_2023.items():
        assert round(got[run] / got["ceiling"], 3) == share, run


# ── What the page can rely on ─────────────────────────────────────────────────
# Every hour present and complete, so a chart never draws a gap the data does not
# have, and no day above the ceiling: two runs beat it by about a cent, the
# solver's tolerance (27 October), so a few cents are allowed and nothing more.

def test_every_hour_is_complete(page):
    assert page.split.value_counts().to_dict() == HOURS
    assert page.index.is_unique and str(page.index.tz) == "UTC"
    assert not page.drop(columns="split").isna().any().any()
    assert (page.p10 <= page.p90).all()


def test_no_day_beats_the_ceiling(page):
    per_day = page.filter(like="earned:").groupby(BT.delivery_days(page.index)).sum()
    above = per_day.sub(per_day["earned:ceiling"], axis=0)
    assert above.max().max() < 0.05


# ── Part 4: the daily run, read from its record ───────────────────────────────
# The page shows what `reports/daily.csv` holds and never forecasts itself, so what it
# shows depends on the record and the Berlin clock alone.  A stand-in record: each day
# planned on the average or the simple rule, or missing; a paid day has its earnings.

from scripts import page_data as PD                    # noqa: E402


def record_of(plans: dict[str, str], paid: set[str] = frozenset()) -> pd.DataFrame:
    """24 rows per planned day; `plans` maps day to 'average' or 'simple rule'."""
    rows = []
    for day, plan in plans.items():
        hours = pd.date_range(day, periods=24, freq="h", tz=cfg.TZ_MARKET)
        rule = plan == "simple rule"
        frame = pd.DataFrame({
            "hour": hours.tz_convert("UTC"), "day": day, "plan_on": plan,
            "why": "input missing: wind onshore 0/96" if rule else None,
            "forecast:LEAR": None if rule else 90.0, "forecast:average": None if rule else 100.0,
            "forecast:naive (field)": 80.0, "p10": None if rule else 70.0,
            "p90": None if rule else 130.0, "net:average": None if rule else 0.0,
            "net:naive (field)": 0.0})
        paid_day = day in paid
        frame["price"] = 95.0 if paid_day else None
        frame["net:ceiling"] = 0.0 if paid_day else None
        frame["earned:ceiling"] = 2.0 if paid_day else None
        frame["earned:average"] = (None if rule else 1.5) if paid_day else None
        frame["earned:naive (field)"] = 0.5 if paid_day else None
        numbers = frame.columns.drop(["hour", "day", "plan_on", "why"])
        rows.append(frame.astype({c: float for c in numbers}))     # blanks are NaN, as read from CSV
    return pd.concat(rows, ignore_index=True)


AT = pd.Timestamp                                       # Berlin wall clock, naive, as `berlin_now`


def test_tomorrow_planned_on_the_average_is_shown_as_the_forecast():
    record = record_of({"2026-12-10": "average", "2026-12-11": "average"})
    assert PD.shown(record, AT("2026-12-10 21:40")) == ("forecast", AT("2026-12-11"))


def test_tomorrow_on_the_simple_rule_is_shown_as_such():
    record = record_of({"2026-12-10": "average", "2026-12-11": "simple rule"})
    assert PD.shown(record, AT("2026-12-10 21:40")) == ("simple rule", AT("2026-12-11"))


@pytest.mark.parametrize("now, kind", [("2026-12-10 00:30", "later"), ("2026-12-10 17:59", "later"),
                                       ("2026-12-10 18:00", "running"), ("2026-12-10 23:44", "running"),
                                       ("2026-12-10 23:45", "missed")])   # the last try commits by 23:40
def test_without_tomorrow_the_clock_says_why_and_today_is_shown(now, kind):
    record = record_of({"2026-12-09": "average", "2026-12-10": "simple rule"})
    assert PD.shown(record, AT(now)) == (kind, AT("2026-12-10"))


def test_with_today_unplanned_too_the_newest_plan_is_shown():
    record = record_of({"2026-12-08": "average"})
    assert PD.shown(record, AT("2026-12-10 23:50")) == ("missed", AT("2026-12-08"))


def test_after_the_last_day_the_trial_reads_ended():
    last = f"{PD.LAST_DAY:%Y-%m-%d}"
    record = record_of({last: "average"})
    for now in (PD.LAST_DAY + pd.Timedelta(hours=12), PD.LAST_DAY + pd.Timedelta(days=5)):
        assert PD.shown(record, now) == ("ended", PD.LAST_DAY)


def test_the_record_lists_every_day_with_the_plan_sent_and_why_one_is_missing():
    record = record_of({"2026-11-27": "average", "2026-11-29": "simple rule", "2026-12-09": "average",
                        "2026-12-10": "average"},
                       paid={"2026-11-27", "2026-11-29", "2026-12-09"})
    days = PD.trial_days(record, AT("2026-12-10 14:00"))
    assert list(days.index) == list(pd.date_range("2026-11-27", "2026-12-10"))
    assert days.loc["2026-11-27", ["plan", "earned", "ceiling"]].tolist() == ["average", 24 * 1.5, 24 * 2.0]
    assert days.loc["2026-11-29", ["plan", "earned"]].tolist() == ["simple rule", 24 * 0.5]   # the plan sent: the rule's
    assert "wind and solar" in days.loc["2026-11-29", "note"]
    assert "never published" in days.loc["2026-11-28", "note"]          # a known gap, its own reason
    assert "never started" in days.loc["2026-12-03", "note"]
    assert days.loc["2026-12-10", "note"] == PD.NOT_PAID_YET
    assert pd.isna(days.loc["2026-12-10", "earned"])                     # blank: not paid


def test_the_evening_lost_to_a_sign_in_outage_says_so():
    # 10 December: the routine's GitHub sign-in failed, so 11 December had no plan.
    record = record_of({"2026-12-10": "simple rule", "2026-12-12": "average"}, paid={"2026-12-10"})
    days = PD.trial_days(record, AT("2026-12-12 14:00"))
    assert "sign-in" in days.loc["2026-12-11", "note"]
    assert days.loc["2026-12-11", "note"] != PD.NO_PLAN                  # not "did not finish": it never started


def test_the_days_between_the_periods_and_before_period_2_was_set_up_say_so():
    # 19 December had no plan by design; period 2 was set up only on 28 December.
    record = record_of({"2026-12-18": "average", "2026-12-29": "average"}, paid={"2026-12-18"})
    days = PD.trial_days(record, AT("2026-12-29 10:00"))
    assert "between" in days.loc["2026-12-19", "note"]
    for day in pd.date_range("2026-12-20", "2026-12-28"):
        assert "28 December" in days.loc[day, "note"], day
    assert days.loc["2026-12-29", "note"] == PD.NOT_PAID_YET


def test_an_unpaid_day_before_a_paid_one_is_said_to_lack_its_prices():
    record = record_of({"2026-11-20": "average", "2026-11-21": "simple rule", "2026-11-22": "average"},
                       paid={"2026-11-20", "2026-11-22"})
    days = PD.trial_days(record, AT("2026-11-22 20:00"))
    assert PD.NO_PRICES in days.loc["2026-11-21", "note"]
    assert "wind and solar" in days.loc["2026-11-21", "note"]      # and why it ran on the rule
    assert days.loc["2026-11-22", "note"] == ""


def test_days_after_the_last_plan_count_as_missing_up_to_today_only():
    record = record_of({"2026-12-08": "average"})
    days = PD.trial_days(record, AT("2026-12-10 23:30"))
    assert list(days.index) == list(pd.date_range("2026-12-08", "2026-12-10"))
    assert days.loc["2026-12-10", "plan"] == ""
    assert days.loc["2026-12-10", "note"] == PD.NO_PLAN


@pytest.mark.parametrize("why, says", [
    ("input missing: wind onshore 0/96, wind offshore 0/96, solar 0/96", "wind and solar"),
    ("input missing: price 0/96", "price"),
    ("tree: input missing, first price_lag_48h; LEAR: clue missing, first price_d2_h00", "price"),
    ("LEAR: clue missing, first renew_d1_h00", "Yesterday's wind and solar forecast"),   # 12 December
    ("input missing: price 0/96; simple rule: price missing too, so the battery stays idle", "stayed idle"),
    ("tree: input missing, first price_lag_168h; LEAR: clue missing, first price_d7_h00; "
     "simple rule: price missing too, so the battery stays idle", "stayed idle")])
def test_a_fallbacks_reason_is_said_in_plain_words(why, says):
    plain = PD.reason(why)
    assert says in plain and "0/96" not in plain and "lag" not in plain
