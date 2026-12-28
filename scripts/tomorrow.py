"""One day's forecast and plan — the code the 2026 replay and `just tomorrow` share.

`forecast_day` takes a delivery day D and what the cache holds, and returns what
arrived for D, five forecasts on D's 24 slots, the battery's plan on D's real hours,
and how long each part took.  The replay calls it once per day of 2026; the
evening run calls it once, for tomorrow.  One function, so ten months of replay
are also the test of the daily code (decided 31 October 2026).

**Day D's own price is in the cache when this runs live.**  The run starts at
19:00 on D-1, after D's auction cleared at about 12:45, so nothing but the rule
below keeps that price out: every fit learns from days before D, and every clue
is a whole earlier day.  `tests/test_tomorrow.py` plants an absurd price for D and
checks that nothing moves.

`forecast_day` settles and writes nothing.  `evening`, the end of this file, is
the caller: it pays the days whose prices have cleared, then forecasts tomorrow
and writes it to `reports/daily.csv` (`just tomorrow`).
"""

from __future__ import annotations

import argparse
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from scripts import quantiles as Q
from scripts.train import git_commit                        # same stamping as every scored run
from src import backtest as BT
from src import config as cfg
from src import data
from src import features as F
from src import models as M


# ── What the cache holds, read once ───────────────────────────────────────────
# The feature frame and LEAR's day table are built once and handed to every day,
# because the replay forecasts some 300 days from the same cache.  The raw series
# come along because only they can say whether a quarter-hour arrived: averaging
# up to hours gives an hour a value from one quarter-hour of its four.

@dataclass(frozen=True)
class Inputs:
    """The cache as pulled, and the two tables the models read."""

    raw: dict[str, pd.DataFrame]                            # UTC, as pulled, for counting
    frame: pd.DataFrame                                     # features.build(): one row per slot
    table: pd.DataFrame                                     # features.day_table(): one row per day


def inputs() -> Inputs:
    """Everything a day's forecast reads, from the cache."""
    raw = {key: data.load_raw(key) for key in F.SOURCES}
    return Inputs(raw=raw, frame=F.build(), table=F.day_table())


# ── Has every quarter-hour arrived? ───────────────────────────────────────────
# The newest of each input only: D's four forecasts and D-1's price.  They are
# what arrives between one evening's run and the next, so they are what an hourly
# retry can wait for.  A gap in an older day shows up below, as a model unable to
# run.  Every series is quarter-hourly from 2026 on, so a Berlin day needs 96,
# 92 in spring and 100 in autumn.

NEWEST = {                                                  # name: cache key, column, days before D
    "load forecast": ("load_forecast", "Forecasted Load", 0),
    "wind onshore": ("wind_solar_forecast", "Wind Onshore", 0),
    "wind offshore": ("wind_solar_forecast", "Wind Offshore", 0),
    "solar": ("wind_solar_forecast", "Solar", 0),
    "price": ("day_ahead_price", "day_ahead_price", 1),
}
QUARTER = pd.Timedelta(minutes=15)


def count(day: pd.Timestamp, raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Per input: quarter-hours in the cache for its day, and how many that day has."""
    rows = {}
    for name, (key, column, back) in NEWEST.items():
        start = pd.Timestamp(day - pd.Timedelta(days=back), tz=cfg.TZ_MARKET)   # Berlin midnight
        end = start + pd.DateOffset(days=1)                 # 23, 24 or 25 hours later
        series = raw[key][column]
        inside = series[(series.index >= start) & (series.index < end)]
        rows[name] = {"have": int(inside.notna().sum()), "need": int((end - start) / QUARTER)}
    return pd.DataFrame.from_dict(rows, orient="index")


# ── What comes back ───────────────────────────────────────────────────────────
# The five forecasts sit on D's 24 slots, as the stored runs keep them; the plan
# sits on D's real hours, as the battery is paid.  `why` is empty when the plan is
# the average, and otherwise says what was missing, so a fallback day says why.

FORECASTS = ("LEAR", "tree", "straight line", "average", "naive (field)")   # the page's names


@dataclass(frozen=True)
class Day:
    """One delivery day: what arrived, what was forecast, what the battery plans."""

    day: pd.Timestamp
    counts: pd.DataFrame                                    # have / need per newest input
    forecasts: pd.DataFrame                                 # 24 slots, one column per forecast made
    plan_on: str                                            # "average" or "simple rule"
    why: str                                                # "" unless the plan fell back
    schedule: pd.DataFrame                                  # charge, discharge, level on real hours
    seconds: dict[str, float]

    @property
    def complete(self) -> bool:
        return bool((self.counts.have >= self.counts.need).all())


# ── The forecasts, fitted on days before D only ───────────────────────────────
# The same two walks the backtest used, handed one day: the tree and the line learn
# from every complete hour before D's first, LEAR from the `lear_window` complete
# days before D.  The strictly-before rule lives inside them, already tested; this
# file adds no fit of its own, so it has no second copy of that rule to get wrong.
#
# A model runs only when every input it reads for D is there.  The tree and the line
# read nothing LEAR does not, so in practice only LEAR can stop: a forecast for D-1
# or D-7 that never came.  Any model stopped, or an input for D incomplete, and the
# plan is the simple rule's (decided 6 November 2026), which needs only old prices.

HOURLY = {"tree": M.gbm, "straight line": M.linear}


def _first_blank(values: pd.DataFrame) -> str | None:
    blank = values.columns[values.isna().any()]
    return None if blank.empty else blank[0]


def _models(day: pd.Timestamp, given: Inputs, rows: pd.DataFrame,
            lear_window: int | None) -> tuple[dict[str, pd.Series], list[str], dict[str, float]]:
    made, stopped, seconds = {}, [], {}
    history = F.complete_rows(given.frame)                  # walk_forward keeps the hours before D
    for name, make in HOURLY.items():
        blank = _first_blank(rows[F.feature_columns(rows)])
        if blank:
            stopped.append(f"{name}: input missing, first {blank}")
            continue
        started = time.perf_counter()
        made[name] = M.walk_forward(make, history, rows, "D")
        seconds[name] = time.perf_counter() - started
    clues = given.table.loc[[day], F.day_feature_columns(given.table)]
    blank = _first_blank(clues)
    if blank:
        stopped.append(f"LEAR: clue missing, first {blank}")
    else:
        started = time.perf_counter()
        made["LEAR"] = M.lear_walk_forward(given.table, pd.DatetimeIndex([day]), lear_window)
        seconds["LEAR"] = time.perf_counter() - started
    return made, stopped, seconds


# ── One day, end to end ───────────────────────────────────────────────────────
# Count, forecast, plan.  The plan is the average laid onto D's real hours (23, 24
# or 25) and planned on its own, starting and ending empty, as every backtest day
# was (Contract 4).  With an input for D incomplete nothing is fitted: the caller
# retries in an hour, or after the last try sends this simple-rule plan.  If even
# the rule's one old price day never came (28 November: the evening crashed), the
# plan is to stay idle, said in `why`, so the day is still written and paid.

IDLE = "simple rule: price missing too, so the battery stays idle"

def real_hours(day: pd.Timestamp) -> pd.DatetimeIndex:
    """D's delivery hours as they happen, in UTC."""
    start = pd.Timestamp(day, tz=cfg.TZ_MARKET)
    return pd.date_range(start, start + pd.DateOffset(days=1), freq="h",
                         inclusive="left").tz_convert(cfg.TZ_STORAGE)


def forecast_day(day: pd.Timestamp, given: Inputs,
                 lear_window: int | None = M.WINDOW_DAYS) -> Day:
    """What arrived for `day`, its forecasts from days before it, and the battery's plan."""
    day = pd.Timestamp(day).normalize()                     # a grid label: Berlin day, naive
    counts = count(day, given.raw)
    rows = given.frame[given.frame.index.normalize() == day]    # D's 24 slots
    forecasts = {"naive (field)": M.field_naive(rows)}      # old prices only: always made
    seconds = {}
    if (counts.have < counts.need).any():
        short = counts[counts.have < counts.need]
        why = "input missing: " + ", ".join(f"{n} {r.have}/{r.need}" for n, r in short.iterrows())
    else:
        made, stopped, seconds = _models(day, given, rows, lear_window)
        forecasts.update(made)
        if stopped:
            why = "; ".join(stopped)
        else:
            forecasts["average"] = sum(made[name] for name in ("LEAR", "tree", "straight line")) / 3
            why = ""
    if forecasts["naive (field)"].isna().any():             # an old price day the rule reads never came
        del forecasts["naive (field)"]                      # a blank forecast cannot be planned on
        why = f"{why}; {IDLE}" if why else ""               # with every model made, nothing is lost
    plan_on = "simple rule" if why else "average"
    table = pd.DataFrame({name: forecasts[name] for name in FORECASTS if name in forecasts})

    started = time.perf_counter()
    hours = real_hours(day)
    if why.endswith(IDLE):
        schedule = pd.DataFrame(0.0, index=hours, columns=["charge", "discharge", "level"])
    else:
        prices = data.from_slots(table["naive (field)" if why else "average"], hours)
        schedule = BT.walk(prices)                          # one day, from empty, ending empty
    seconds["plan"] = time.perf_counter() - started
    return Day(day=day, counts=counts, forecasts=table, plan_on=plan_on, why=why,
               schedule=schedule, seconds=seconds)


# ── Tomorrow's range ──────────────────────────────────────────────────────────
# For the drift checks, which count how often the price lands inside the 80 % band.
# QRA's dots must be forecasts LEAR really made, so each evening LEAR re-forecasts the
# longest window's days before D (deterministic: the same numbers every evening), then
# QRA's windows are averaged for D alone (decided 12 November 2026).  About 7-8 minutes,
# and it needs only the raw cache.  A day LEAR could not forecast has no range.

def band(got: Day, given: Inputs, lear_window: int | None = M.WINDOW_DAYS,
         windows: list[int] = Q.CHOSEN, levels: tuple[int, ...] = M.PERCENTILES) -> pd.DataFrame | None:
    """QRA's range for D's 24 slots around LEAR's forecast, or None without one."""
    if "LEAR" not in got.forecasts:
        return None
    first = got.day - pd.Timedelta(days=max(windows))
    before = Q.walk_days(given.table, first, got.day - pd.Timedelta(days=1))
    lear = pd.concat([M.lear_walk_forward(given.table, before, lear_window), got.forecasts["LEAR"]])
    return Q.qra_averaged(lear, Q.prices(given.table), pd.DatetimeIndex([got.day]), windows, levels)


# ── The evening's rows: every decision, no money ──────────────────────────────
# Written before the day begins: on D's real hours, what each forecast said, the
# range, and what each forecast's plan would buy and sell (`net`, MW sold minus
# bought, as the page file has it).  The price and the euros stay blank until the
# next evening settles them, so the columns written that night are exactly what
# was decided then (decided 12 November 2026).  The page file's column names, so
# the page's second version can lay the record beside it.

TEXT = ("day", "made_at", "commit", "plan_on", "why")     # read back as text, never as numbers
MONEY = ("price", "net:ceiling", "earned:ceiling") + tuple(f"earned:{name}" for name in FORECASTS)
DAILY_COLUMNS = (TEXT
                 + tuple(f"forecast:{name}" for name in FORECASTS) + ("p90", "p10")
                 + tuple(f"net:{name}" for name in FORECASTS) + MONEY)


def rows(got: Day, band: pd.DataFrame | None, made_at: str, commit: str) -> pd.DataFrame:
    """D's rows for the record: forecasts, range and each forecast's plan; money blank."""
    hours = real_hours(got.day)
    out = pd.DataFrame(index=hours.rename("hour"), columns=list(DAILY_COLUMNS), dtype=float)
    out["day"], out["made_at"], out["commit"] = f"{got.day:%Y-%m-%d}", made_at, commit
    out["plan_on"], out["why"] = got.plan_on, got.why
    out = out.astype({column: "str" for column in TEXT})    # one string type, as `read` returns
    for name in got.forecasts.columns:                      # only the forecasts that were made
        prices = data.from_slots(got.forecasts[name], hours)    # back onto real hours
        plan = BT.walk(prices)                              # one day, from empty, ending empty
        out[f"forecast:{name}"] = prices
        out[f"net:{name}"] = plan.discharge - plan.charge
    if got.why.endswith(IDLE):
        out["net:naive (field)"] = 0.0                      # the plan sent: stay idle, paid at 0 €
    if band is not None:
        for level in (90, 10):
            out[f"p{level}"] = data.from_slots(band[level], hours)
    return out


# ── The record on disk ────────────────────────────────────────────────────────
# One CSV in git, so the commit that adds a day's rows is the proof they existed
# before the day began.  A day is written once: a second evening run for the same
# day is refused, because the plan sent stands (decided 6 November 2026).

def read(path: Path = cfg.DAILY) -> pd.DataFrame:
    """The record as written, hours back in UTC."""
    got = pd.read_csv(path, index_col="hour", dtype={column: "str" for column in TEXT},
                      keep_default_na=False, na_values={c: [""] for c in DAILY_COLUMNS if c not in TEXT})
    got.index = pd.to_datetime(got.index, utc=True)
    return got


def write(new: pd.DataFrame, path: Path = cfg.DAILY) -> pd.DataFrame:
    """Append `new` to the record, refusing any day already in it. Returns the whole record."""
    if path.exists():
        had = read(path)
        if list(had.columns) != list(new.columns):
            raise ValueError(f"{path.name} has columns {list(had.columns)}: nothing written")
        again = sorted(set(had["day"]) & set(new["day"]))
        if again:
            raise ValueError(f"{again[0]} is already written: the plan sent stands")
    path.parent.mkdir(parents=True, exist_ok=True)
    new.to_csv(path, mode="a", header=not path.exists())
    return read(path)


# ── The next evening: paying what was decided ─────────────────────────────────
# A day is paid once all its real prices are out, and never again: a price ENTSO-E
# revises later does not change what was earned.  Each plan's trades are rebuilt
# from the `net` written the night before (an hour charges or discharges, never
# both) and paid through `backtest.settle`, the one place real prices meet a plan
# (Contract 3).  The ceiling is planned here, on the day's own prices.

def settle(record: pd.DataFrame, actual: pd.Series) -> pd.DataFrame:
    """The record with every unpaid day whose prices have all cleared paid at them."""
    out = record.copy()
    for day, hours in out.groupby("day").groups.items():
        if out.loc[hours, "price"].notna().any():
            continue                                        # paid already
        price = actual.reindex(hours)
        if price.isna().any():
            continue                                        # not every hour has cleared
        best, best_earned = BT.ceiling(price)
        out.loc[hours, "price"] = price
        out.loc[hours, "net:ceiling"] = best.discharge - best.charge
        out.loc[hours, "earned:ceiling"] = best_earned
        for name in FORECASTS:
            net = out.loc[hours, f"net:{name}"]
            if net.isna().any():
                continue                                    # no plan was made: nothing to pay
            trades = pd.DataFrame({"charge": (-net).clip(lower=0), "discharge": net.clip(lower=0)})
            out.loc[hours, f"earned:{name}"] = BT.settle(trades, price)
    return out


def pay(actual: pd.Series, path: Path = cfg.DAILY) -> tuple[pd.DataFrame, list[str]]:
    """Settle the record on disk; refuses to write if any decision would change."""
    had = read(path)
    paid = settle(had, actual)
    decided = [c for c in DAILY_COLUMNS if c not in MONEY]
    if not paid[decided].equals(had[decided]):              # decisions are never rewritten
        raise ValueError(f"settling would change a decision in {path.name}: nothing written")
    days = sorted(set(paid.loc[paid["price"].notna(), "day"]) - set(had.loc[had["price"].notna(), "day"]))
    if days:
        paid.to_csv(path)                                   # the whole record, money filled in
    return read(path), days


# ── One evening ───────────────────────────────────────────────────────────────
# Pay first, then forecast (decided 31 October and 12 November 2026).  If anything
# for tomorrow is short, nothing is written and the run says "not yet", so the
# scheduler tries again in an hour; the last try writes the simple rule's plan,
# flagged with its reason.  Paying happens either way: it needs only cleared prices.

NOT_YET = 3                                                 # exit code: try again later


def tomorrow(now: pd.Timestamp) -> pd.Timestamp:
    """The delivery day after `now`'s Berlin day, as a grid label."""
    today = now.tz_convert(cfg.TZ_MARKET).normalize().tz_localize(None)   # wall clock, then a calendar step
    return today + pd.Timedelta(days=1)                     # 24 h on a 23-hour day would land at 01:00


def evening(day: pd.Timestamp, last_try: bool, path: Path = cfg.DAILY,
            lear_window: int | None = M.WINDOW_DAYS, windows: list[int] = Q.CHOSEN,
            levels: tuple[int, ...] = M.PERCENTILES) -> int:
    """Pay what has cleared, then forecast `day` and write it, or say not yet."""
    if path.exists():
        actual = data.load("day_ahead_price").iloc[:, 0]    # real hours, as the battery is paid
        _, paid = pay(actual, path)
        print("Paid: " + (", ".join(paid) if paid else "nothing new"), flush=True)

    given = inputs()
    got = forecast_day(day, given, lear_window)
    print(f"{day:%Y-%m-%d}, what has arrived:\n{got.counts.to_string()}", flush=True)
    if got.why and not last_try:
        print(f"Not yet ({got.why}): nothing written, try again later.")
        return NOT_YET

    started = time.perf_counter()
    rng = None if got.why else band(got, given, lear_window, windows, levels)
    got.seconds["range"] = time.perf_counter() - started
    made_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    write(rows(got, rng, made_at, git_commit()), path)
    print(f"Wrote {day:%Y-%m-%d}: plan on the {got.plan_on}" + (f" ({got.why})" if got.why else "")
          + ", " + ", ".join(f"{part} {s:.0f} s" for part, s in got.seconds.items()))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pay what has cleared, then forecast tomorrow.")
    parser.add_argument("--last-try", action="store_true",
                        help="if an input is still short, send the simple rule's plan")
    parser.add_argument("--no-pull", action="store_true", help="use the cache as it stands")
    args = parser.parse_args(argv)
    if not args.no_pull:
        from scripts import pull                            # network and a token: only when asked
        if pull.main(["recent"]) != 0:
            return 2
    return evening(tomorrow(pd.Timestamp.now(tz="UTC")), args.last_try)


if __name__ == "__main__":
    raise SystemExit(main())
