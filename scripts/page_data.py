"""The web page's data: one small file, rebuilt from what stages 2 to 4 stored.

The page must show the same numbers the record states, from a clean clone, with no
MLflow and no data cache.  So everything it draws is written here into one committed
file, `reports/page.parquet`: for every hour of 2023 and 2024-25 the real price, the
five forecasts, LEAR's 80 % range, the battery's plans and what every run earned.

**Nothing here is new.**  The forecasts and the range are the ones `just train daily`,
`just quantiles` and the two `final-score` readings stored; the plans come from the
same functions `just backtest` and `just final-score battery` call.  A test holds the
file's totals to `reports/capture_scores.csv`, so the page cannot drift from the
record.  Rebuilding a plan already scored reads no score anew: nothing is chosen
from it.
"""

from __future__ import annotations

import time

import pandas as pd

from scripts import backtest as SB                     # the same planner calls as both readings
from scripts.trial import LAST_DAY                     # the trial's last delivery day
from src import backtest as BT
from src import config as cfg

SPLITS = ("valid", "test")                             # 2023, then the years held back
BAND = (90, 10)                                        # the 80 % range, upper first
SHOWN = ("ceiling", "average", "LEAR", "naive (field)", "bids strict")   # plans the page draws


# ── One split, hour by hour ───────────────────────────────────────────────────
# Columns are named `kind:run` so the page can find a run by name without a
# lookup table: `forecast:LEAR`, `net:ceiling` (MW sold minus bought, so charging
# is negative), `earned:bids strict`.  Every capture-table run keeps its earnings,
# the five the page draws also keep their hour-by-hour plan.  The bids are LEAR's
# plan sent as loops with the limits stage 4 used, the headline's configuration.

def hours(split: str) -> pd.DataFrame:
    """Every hour of one split: price, forecasts, range, plans, earnings."""
    actual = SB.actual_prices(split)                          # real hours, as the battery is paid
    _, planned = SB.forecasts(actual.index, split)
    _, upper, lower = SB.ranges(actual.index, planned["LEAR"], split, band=BAND)

    frame = pd.DataFrame({"split": split, "price": actual}, index=actual.index)
    for name, forecast in planned.items():
        frame[f"forecast:{name}"] = forecast
    frame["p90"], frame["p10"] = upper, lower

    schedules = {"ceiling": BT.ceiling(actual)}
    schedules |= {name: BT.fixed(forecast, actual) for name, forecast in planned.items()}
    _, buy_at, sell_at = SB.ranges(actual.index, planned["LEAR"], split)   # stage 4's p75 / p25
    lear_plan = schedules["LEAR"][0]
    limits = BT.limits(lear_plan, buy_at, sell_at)
    schedules |= {f"bids {rule}": BT.bid(lear_plan, actual, limits, rule) for rule in BT.RULES}

    for run, (schedule, earned) in schedules.items():
        if run in SHOWN:
            frame[f"net:{run}"] = schedule.discharge - schedule.charge
        frame[f"earned:{run}"] = earned
    frame.index.name = "hour"                                 # UTC, as every stored series
    return frame


# ── Part 4: the daily run, as its record holds it ─────────────────────────────
# The page forecasts nothing: it shows what `reports/daily.csv` holds, committed by
# the evening run.  What to show depends on that record and the Berlin clock alone,
# so it is decided here, where a test can set the clock.  The evening starts at
# 18:05 and its last try begins by 23:10 and commits by about 23:40 (period 2, from
# 28 December); from 23:45 a missing plan is missed.

EVENING = 18                                           # Berlin hour the evening starts
OVER = pd.Timedelta(hours=23, minutes=45)              # after midnight: the evening is over
SENT = {"average": "average", "simple rule": "naive (field)"}    # plan_on: the run whose plan was sent
NO_PLAN = "No plan: the evening run did not finish."
NO_PRICES = "Not paid: ENTSO-E has not published this day's prices."
NOT_PAID_YET = "Not paid yet: a day is paid on its own evening, once its prices are in."
KNOWN_GAPS = {                                         # why each missing day is missing (decisions.md)
    "2026-11-28": "No plan: a price the simple rule needed, 21 November's, was never published, "
                  "and the evening stopped.",
    **{f"2026-12-0{d}": "No plan: the evening run was never started, because the tool that "
                        "started it had been retired." for d in range(1, 9)},
    "2026-12-11": "No plan: the evening run was never started, because the GitHub sign-in that "
                  "starts it was briefly unavailable.",
    "2026-12-19": "No plan, by design: the day between the trial's two periods.",
    **{f"2026-12-{d}": "No plan: the trial's second period should have begun here, but it was "
                       "only switched on on 28 December." for d in range(20, 29)},
}


def berlin_now() -> pd.Timestamp:
    """The market's wall clock, naive like the record's days."""
    return pd.Timestamp.now(tz=cfg.TZ_MARKET).tz_localize(None)


def read_daily(path=None) -> pd.DataFrame:
    """The evening run's rows, read fresh: the file changes every evening."""
    record = pd.read_csv(path or cfg.DAILY)
    record["hour"] = pd.to_datetime(record.hour, utc=True)
    return record


def shown(record: pd.DataFrame, now: pd.Timestamp) -> tuple[str, pd.Timestamp | None]:
    """What part 4 says, and the day it draws: tomorrow if planned, else the newest plan."""
    today = now.normalize()
    tomorrow = today + pd.Timedelta(days=1)            # naive dates: a calendar step
    planned = pd.to_datetime(record.day)
    earlier = planned[planned <= tomorrow]
    day = earlier.max() if len(earlier) else None
    plan = record.plan_on[planned == tomorrow]
    if len(plan):
        return ("forecast" if plan.iloc[0] == "average" else "simple rule"), tomorrow
    if tomorrow > LAST_DAY:
        return "ended", day
    if now.hour < EVENING:
        return "later", day                            # made this evening
    return ("running" if now - today < OVER else "missed"), day


def reason(why: str) -> str:
    """Why a day ran on the simple rule, in plain words rather than the run's own."""
    if "idle" in why:                                   # the rule's own old price was missing too
        return "ENTSO-E had not published a price that even the simple rule needs, so the battery stayed idle."
    if "wind" in why or "solar" in why:
        return "ENTSO-E had not published the wind and solar forecast by the evening's last try."
    if "price" in why:
        return "ENTSO-E had not published a price the forecasts need."
    if "renew_d1" in why:                               # LEAR reads yesterday's forecast too
        return "Yesterday's wind and solar forecast, which one of the models needs, was missing."
    return "An input the forecasts need was missing."


def trial_days(record: pd.DataFrame, now: pd.Timestamp) -> pd.DataFrame:
    """One row per trial day up to today: the plan sent, what it earned, and a note."""
    planned = pd.to_datetime(record.day)
    end = max(planned.max(), min(now.normalize(), LAST_DAY))   # missing days up to today count
    sent = record["earned:average"].where(record.plan_on == "average",
                                          record["earned:" + SENT["simple rule"]])
    days = pd.DataFrame(index=pd.date_range(planned.min(), end))
    first = record.groupby(planned)[["plan_on", "why"]].first()
    days["plan"] = first.plan_on.reindex(days.index).fillna("")
    days["earned"] = sent.groupby(planned).sum(min_count=1).reindex(days.index)
    days["ceiling"] = record["earned:ceiling"].groupby(planned).sum(min_count=1).reindex(days.index)
    paid = days.index[days.ceiling.notna()]

    def note(day: pd.Timestamp) -> str:
        plan = days.plan[day]
        if not plan:
            return KNOWN_GAPS.get(f"{day:%Y-%m-%d}", NO_PLAN)
        parts = [reason(first.why[day])] if plan == "simple rule" else []
        if day not in paid:
            parts.append(NO_PRICES if len(paid) and day < paid.max() else NOT_PAID_YET)
        return " ".join(parts)
    days["note"] = [note(day) for day in days.index]
    return days


# ── Writing it, and saying what it holds ──────────────────────────────────────
# Printed as shares of each split's ceiling, so a reader can set them beside the
# README's table at a glance; the test makes the same comparison to the cent.

def main() -> int:
    started = time.perf_counter()
    try:
        frame = pd.concat([hours(split) for split in SPLITS])
    except (FileNotFoundError, LookupError) as exc:
        print(exc)
        print("\nNeeds the data cache (`just pull`) and the stored runs both readings used.")
        return 2

    frame.to_parquet(cfg.PAGE_DATA)
    earned = frame.filter(like="earned:").groupby(frame.split).sum()
    shares = earned.div(earned["earned:ceiling"], axis=0).T
    shares.index = shares.index.str.removeprefix("earned:")
    print(f"{cfg.PAGE_DATA.relative_to(cfg.ROOT)}: {len(frame):,} hours, "
          f"{cfg.PAGE_DATA.stat().st_size / 1e6:.1f} MB, {time.perf_counter() - started:.0f} s\n")
    print("Share of the ceiling:")
    print(shares.map(lambda x: f"{x:.1%}").to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
