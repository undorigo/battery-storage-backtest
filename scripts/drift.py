"""The drift checks (stage 5, step 9): is the trial still forecasting as 2023 did?

Run:  just drift              (tonight's reading: the last 28 days with rows, flagged or not)
      just drift match        (does the trial's code rebuild 2023's stored forecasts and band?)
      just drift thresholds   (the two alarm lines, regenerated from 2023's stored runs)
      just drift export       (the 2026 replay's hours, copied once into a committed file)
      just drift once         (the lines read once on 2024-25 and 2026, nothing tuned after)

Two signals, each over 28 days, flag when they leave the range 2023 showed: the share
of real prices inside LEAR's 80 % band, and the average's error against the field's
rule (decided 17 and 18 November 2026).  A flag is a message; nothing switches.
`trial.py` and the forecasting code stay frozen: this file only reads them.

`match` comes first, because a threshold is only as good as the forecasts it was set
on: 2023's were stored in October by `just train daily`, and the trial makes its own
with `tomorrow._models`.  If the two recipes disagree, the error signal watches LEAR.
The band is checked the same way, on twelve days: stage 3 stored 2023's, the trial
builds its own with `tomorrow.band`.
"""

from __future__ import annotations

import argparse
import time
from types import SimpleNamespace

import numpy as np
import pandas as pd

from scripts import backtest as B
from scripts import tomorrow as T
from scripts.train import git_commit
from src import config as cfg
from src import data
from src import models as M
from src import tracking as TR

MEMBERS = ("LEAR", "tree", "straight line")                 # the average's three, in order


# ── Rebuilding 2023 with the trial's own models ───────────────────────────────
# The forecasting step behind tomorrow's arrival check, called one day at a time.
# The check itself is skipped: it counts quarter-hours, and 2023's prices came
# hourly (24 a day, not 96), so it would answer "not yet" for every day of the year.
# A day any model could not forecast is an error, so a match is never claimed on
# fewer days than it names.

def rebuild(days: pd.DatetimeIndex, given: T.Inputs,
            lear_window: int | None = M.WINDOW_DAYS) -> dict[str, pd.Series]:
    """Each forecast the trial would make for these days, on the 24-slot grid."""
    made = {name: [] for name in MEMBERS}
    for day in days:
        rows = given.frame[given.frame.index.normalize() == day]   # the day's 24 slots
        got, stopped, _ = T._models(day, given, rows, lear_window)
        if stopped:
            raise ValueError(f"{day:%Y-%m-%d}: " + "; ".join(stopped))
        for name in MEMBERS:
            made[name].append(got[name])
    joined = {name: pd.concat(parts) for name, parts in made.items()}
    joined["average"] = sum(joined[name] for name in MEMBERS) / len(MEMBERS)   # hour by hour
    return joined


# ── Rebuilding 2023's band with the trial's own `tomorrow.band` ───────────────
# The band signal is set on stage 3's stored range, and the trial builds its own each
# evening, so it needs the same check.  One band costs about 9½ minutes (LEAR's 182
# days before the day, re-forecast), so the check takes the 1st of each month
# (decided 25 November 2026), from 1 January, whose windows reach back into 2022.
# `band` reads only the day and its LEAR forecast, so that is all it is handed.

BAND_DAYS = pd.date_range("2023-01-01", periods=12, freq="MS")   # the 1st of each month


def rebuild_band(days: pd.DatetimeIndex, given: T.Inputs, lear: pd.Series,
                 lear_window: int | None = M.WINDOW_DAYS) -> dict[str, pd.Series]:
    """The trial's band for these days, one series per percentile (`p10`, ...)."""
    parts = []
    for day in days:
        own = lear[lear.index.normalize() == day]               # that day's 24 slots, as an evening has
        got = SimpleNamespace(day=day, forecasts=pd.DataFrame({"LEAR": own}))
        band = T.band(got, given, lear_window)
        if band is None:
            raise ValueError(f"{day:%Y-%m-%d}: no band")
        parts.append(band)
    joined = pd.concat(parts)
    return {f"p{level}": joined[level] for level in joined.columns}


# ── How far the rebuild lands from what was stored ────────────────────────────
# The largest difference within each day, so one hour off shows at full size.  A
# cent per MWh is the line: day-ahead prices clear in whole cents, so a gap below
# it is rounding, and a gap at it is a price a reader could see.

TOLERANCE = 0.01                                            # EUR/MWh: one cent, a price's last digit


def gaps(rebuilt: dict[str, pd.Series], stored: dict[str, pd.Series]) -> pd.DataFrame:
    """Per day, the largest gap in EUR/MWh between rebuilt and stored, one column per forecast."""
    out = {}
    for name, new in rebuilt.items():
        old = stored[name].reindex(new.index)               # by label, never by position
        if old.isna().any():
            raise ValueError(f"{name}: nothing stored for {old.index[old.isna()][0]:%Y-%m-%d}")
        out[name] = (new - old).abs().groupby(new.index.normalize()).max()
    return pd.DataFrame(out)


def matches(per_day: pd.DataFrame) -> bool:
    return bool((per_day < TOLERANCE).all().all())


def run_name(model: str, split: str) -> str:
    """2023's runs are named by model, the held-back ones by recipe too (`lear daily`)."""
    return model if split == "valid" else f"{model} daily"     # as `backtest.forecasts` reads them


def stored(split: str = "valid") -> tuple[str, dict[str, pd.Series]]:
    """The commit and slots of one split's stored daily runs, the average beside them."""
    slots, commits = {}, set()
    for name, model in B.MODELS.items():
        named = run_name(model, split)
        params, table = TR.read(TR.latest(model=named, **{**B.DAILY, "split": split}))
        slots[name] = table[named]
        commits.add(params["commit"])
    slots["average"] = sum(slots[name] for name in MEMBERS) / len(MEMBERS)
    return ", ".join(sorted(commits)), slots


def stored_band() -> tuple[str, dict[str, pd.Series]]:
    """The commit and percentiles of stage 3's 2023 range, the four windows averaged."""
    params, table = TR.read_range(TR.latest(**B.QRA_RUN))
    return params["commit"], {f"p{level}": table[level] for level in M.PERCENTILES}


def _show(per_day: pd.DataFrame) -> None:
    for name, gap in per_day.items():
        print(f"  {name:<14} largest gap {gap.max():.2e} EUR/MWh, days at {TOLERANCE} or more: "
              f"{int((gap >= TOLERANCE).sum())}")


def match() -> int:
    started = time.time()
    given = T.inputs()
    days = pd.date_range(pd.Timestamp(cfg.TRAIN_END) + pd.Timedelta(days=1), cfg.VALID_END)
    commit, stored_slots = stored()
    rebuilt = rebuild(days, given)
    per_day = gaps(rebuilt, stored_slots)
    print(f"2023 rebuilt at {git_commit()} against the runs at {commit}: {len(per_day)} days, "
          f"{time.time() - started:.0f} s", flush=True)
    _show(per_day)
    print("Match: the error signal watches the average." if matches(per_day)
          else "No match: the error signal watches LEAR.", flush=True)

    started = time.time()
    commit, stored_slots = stored_band()
    band = gaps(rebuild_band(BAND_DAYS, given, rebuilt["LEAR"]), stored_slots)
    band = pd.DataFrame({"band": band.max(axis=1)})        # the widest gap of the 99 percentiles
    print(f"\nBands of {len(band)} days rebuilt against the range at {commit}, "
          f"{time.time() - started:.0f} s")
    _show(band)
    print("Match: the band signal is set on the band the trial builds." if matches(band)
          else "No match: the band's thresholds would rest on another recipe.")
    return 0


# ── A reading: the last 28 days with rows ─────────────────────────────────────
# Two numbers, as decided on 31 October: the share of hours whose price landed inside
# p10 to p90 (edges inside, as `evaluate.coverage` counts), and the average's mean
# absolute error over the field rule's (rMAE, `evaluate.rmae`'s ratio).  Summed per
# day first, so a window is 28 days that have rows, and a hole in the record is
# skipped rather than counted as a day.

WINDOW = 28                                                 # days in one reading


def readings(hourly: pd.DataFrame, window: int = WINDOW) -> pd.DataFrame:
    """One reading per day that ends a full window: `coverage` and `rmae`, labelled by that day."""
    h = hourly
    per_day = pd.DataFrame({
        "inside": ((h.actual >= h.p10) & (h.actual <= h.p90)).astype(float),
        "hours": 1.0,
        "error": (h.average - h.actual).abs(),
        "benchmark": (h.naive - h.actual).abs(),
    }).groupby(h.index.normalize()).sum()
    summed = per_day.rolling(window).sum().dropna()          # over rows: days that have them
    return pd.DataFrame({"coverage": summed.inside / summed.hours,
                         "rmae": summed.error / summed.benchmark})


# ── The thresholds, set on 2023 and committed ─────────────────────────────────
# Coverage flags below the 5th percentile of 2023's readings, the error above the
# 95th (decided 17 November 2026): on 2023 itself each is crossed about one evening
# in twenty.  The numbers are written here because the stored runs they come from
# live in MLflow on one machine; `just drift thresholds` regenerates and compares.

LOW, HIGH = 0.05, 0.95                                      # the two percentiles of 2023's readings
THRESHOLDS = {"coverage_below": 0.7098,                    # from `just drift thresholds`, rounded:
              "rmae_above": 0.6443}                         # 338 readings of 2023 (25 November 2026)


def thresholds(read: pd.DataFrame) -> dict[str, float]:
    return {"coverage_below": float(read.coverage.quantile(LOW)),
            "rmae_above": float(read.rmae.quantile(HIGH))}


def flags(read: pd.DataFrame, lines: dict[str, float]) -> pd.DataFrame:
    return pd.DataFrame({"coverage": read.coverage < lines["coverage_below"],
                         "rmae": read.rmae > lines["rmae_above"]})


def stored_hours(split: str = "valid") -> tuple[str, pd.DataFrame]:
    """One split's stored slots: the price, the average, the field's rule and the band's edges."""
    commit, slots = stored(split)
    params, band = TR.read_range(TR.latest(**{**B.QRA_RUN, "split": split}))
    if not np.allclose(band["lear"], slots["LEAR"].reindex(band.index)):
        raise ValueError("the stored range was built on another LEAR forecast than the runs'")
    lear = run_name("lear", split)
    _, table = TR.read(TR.latest(model=lear, **{**B.DAILY, "split": split}))   # the price rides in LEAR's run
    hourly = pd.DataFrame({"actual": table["actual"], "average": slots["average"],
                           "naive": table["naive_field"], "p10": band[10], "p90": band[90]})
    return f"{commit} (range {params['commit']})", hourly


def show_thresholds() -> int:
    commit, hourly = stored_hours()
    read = readings(hourly)
    found = thresholds(read)
    print(f"2023's readings at {git_commit()}, from the runs at {commit}: {len(read)} windows of "
          f"{WINDOW} days, {read.index[0]:%d %b} to {read.index[-1]:%d %b}")
    for name, value in found.items():
        print(f"  {name:<15} {value:.4f}   committed {THRESHOLDS.get(name, float('nan')):.4f}")
    crossed = flags(read, found).mean()
    print(f"  2023 flagged: coverage {crossed.coverage:.1%}, rmae {crossed.rmae:.1%} of evenings")
    same = all(round(found[n], 4) == THRESHOLDS.get(n) for n in found)
    print("The committed thresholds are 2023's." if same else "The committed thresholds differ.")
    return 0 if same else 1


# ── The 2026 replay, exported once for GitHub ─────────────────────────────────
# The trial's first readings reach back into the replay, whose hourly table lives in
# MLflow on this machine only.  So the columns the two signals read are copied once
# into `reports/replay_2026.csv`, still on the 24-slot grid the thresholds were set
# on.  A file that is there is compared, never written over: the replay was read
# once, so a second replay in MLflow is a change to look at, not a newer copy.

REPLAY_COLUMNS = {name: name for name in ("actual", *MEMBERS, "average", "naive (field)")}
REPLAY_COLUMNS |= {10: "p10", 90: "p90"}                    # the 80 % band's edges, renamed


def replay_table(kept: pd.DataFrame) -> pd.DataFrame:
    """The replay run's columns the drift step reads, the band's edges named p10 and p90."""
    table = kept[list(REPLAY_COLUMNS)].rename(columns=REPLAY_COLUMNS)
    table.index.name = "slot"                                # a grid label: Berlin wall clock
    return table


def read_replay(path=cfg.REPLAY_TABLE) -> pd.DataFrame:
    return pd.read_csv(path, index_col="slot", parse_dates=["slot"],
                       float_precision="round_trip")         # the fast parser is off in the last digit


def export(path=cfg.REPLAY_TABLE) -> int:
    run = TR.latest(model="replay", split="2026")
    params, kept = TR.read_range(run)
    table = replay_table(kept)
    print(f"The replay run {run[:8]}, made at {params['commit']}: {len(table):,} slots, "
          f"{table.index[0]:%Y-%m-%d} to {table.index[-1]:%Y-%m-%d}")
    if path.exists():
        same = read_replay(path).equals(table)
        print(f"{path.name} is there and {'matches it' if same else 'DIFFERS: not written over'}.")
        return 0 if same else 1
    table.to_csv(path)                                       # floats written in full, so they read back exact
    same = read_replay(path).equals(table)
    print(f"Wrote {path.name}, {path.stat().st_size / 1e6:.1f} MB; "
          f"{'reads back exactly' if same else 'DOES NOT read back exactly'}.")
    return 0 if same else 1


# ── The reading: the replay, then the trial ───────────────────────────────────
# Each evening, after the rows are committed, the last 28 days that have rows are
# read against the two lines.  The replay comes first, so the trial reads from its
# first evening; nothing in between needs skipping, since neither has rows for
# 1-18 November.  The trial's rows are on real hours, so they go onto the grid the
# lines were set on.  A day counts only whole: a simple-rule day has no average and
# no band, an unpaid day no price.  A flag prints a GitHub warning, readable without
# a login; the step still succeeds, because a flag is a message.

NEEDED = ("actual", "average", "naive", "p10", "p90")      # what `readings` reads
TRIAL_COLUMNS = {"price": "actual", "forecast:average": "average",
                 "forecast:naive (field)": "naive", "p10": "p10", "p90": "p90"}


def trial_hours(daily: pd.DataFrame) -> pd.DataFrame:
    """The trial's record on the 24-slot grid, in the reading's columns."""
    return data.to_slots(daily[list(TRIAL_COLUMNS)].rename(columns=TRIAL_COLUMNS))


def complete_days(hourly: pd.DataFrame) -> pd.DataFrame:
    """Only the days whose every slot has every column."""
    whole = hourly.notna().all(axis=1).groupby(hourly.index.normalize()).transform("all")
    return hourly[whole]


def recent(replay: pd.DataFrame, daily: pd.DataFrame) -> pd.DataFrame:
    """The replay's slots, then the trial's, whole days only; a slot in both is refused."""
    replayed = replay.rename(columns={"naive (field)": "naive"})[list(NEEDED)]
    both = pd.concat([replayed, trial_hours(daily)], verify_integrity=True)   # raises on overlap
    return complete_days(both)


def read_now(replay_path=cfg.REPLAY_TABLE, daily_path=cfg.DAILY) -> int:
    hourly = recent(read_replay(replay_path), T.read(daily_path))
    read = readings(hourly)
    if read.empty:
        print(f"Fewer than {WINDOW} days with rows: no reading.")
        return 0
    last, days = read.iloc[-1], hourly.index.normalize().unique()[-WINDOW:]
    from_trial = int((days > pd.Timestamp(cfg.REPLAY_END)).sum())
    print(f"Drift reading to {days[-1]:%Y-%m-%d}: {WINDOW} days with rows from {days[0]:%Y-%m-%d}, "
          f"{WINDOW - from_trial} replayed, {from_trial} from the trial")
    flagged = flags(read.tail(1), THRESHOLDS).iloc[0]
    lines = {"coverage": ("below", THRESHOLDS["coverage_below"]), "rmae": ("above", THRESHOLDS["rmae_above"])}
    for name, (side, line) in lines.items():
        print(f"  {name:<9} {last[name]:.4f}   flags {side} {line:.4f}   {'FLAGGED' if flagged[name] else 'ok'}")
    for name in flagged[flagged].index:
        side, line = lines[name]
        print(f"::warning title=Drift::{name} {last[name]:.4f} is {side} its line {line:.4f} "
              f"over the {WINDOW} days to {days[-1]:%Y-%m-%d}")
    print("Flagged." if flagged.any() else "Not flagged.")
    return 0


# ── The one reading on 2024-25 and 2026 ───────────────────────────────────────
# The lines were set on 2023, so the held-back years say whether they hold on years
# they never saw, and 2026 whether the trial's year looks like either.  Read once
# and reported as it comes out (decided 31 October): nothing is tuned after, since a
# line moved to fit 2024-25 would make those years a second 2023.  On 2023 each
# line was crossed by about one reading in twenty; the months show where.

def by_month(read: pd.DataFrame, lines: dict[str, float]) -> pd.DataFrame:
    """Per month of the readings' last days: how many readings, and how many crossed each line."""
    crossed = flags(read, lines).astype(int)
    crossed.insert(0, "readings", 1)                         # one per reading, summed below
    return crossed.groupby(read.index.strftime("%Y-%m")).sum()


def _report(label: str, read: pd.DataFrame) -> None:
    months = by_month(read, THRESHOLDS)
    print(f"\n{label}: {len(read)} readings, {read.index[0]:%Y-%m-%d} to {read.index[-1]:%Y-%m-%d}")
    for name in ("coverage", "rmae"):
        n = int(months[name].sum())
        print(f"  {name} flagged {n} of {len(read)} ({n / len(read):.1%})")
    print(months[(months.coverage > 0) | (months.rmae > 0)].to_string())


def read_once() -> int:
    commit, held_back = stored_hours("test")
    print(f"The one reading at {git_commit()}, lines {THRESHOLDS}; 2024-25 from the runs at {commit}")
    _report("2024-25", readings(held_back))
    _report("2026", readings(recent(read_replay(), T.read(cfg.DAILY))))   # the replay, then the trial
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The drift checks.")
    parser.add_argument("what", nargs="?", default="read",
                        choices=["read", "match", "thresholds", "export", "once"])
    what = parser.parse_args(argv).what
    return {"read": read_now, "match": match, "thresholds": show_thresholds, "export": export, "once": read_once}[what]()


if __name__ == "__main__":
    raise SystemExit(main())
