"""The trial: one evening of `just tomorrow`, tried again until it answers.

Run:  python -m scripts.trial      (by `.github/workflows/trial.yml`, started at 18:05 Berlin)

GitHub starts this each evening.  It decides four things and leaves the rest to
`scripts/tomorrow.py`: whether the trial is still on, whether it is the evening at
all, whether tomorrow is already written, and when to try again.  The decisions are
in `evening`, which takes the evening itself as an argument, so `tests/test_trial.py`
can check them with a fake.
"""

from __future__ import annotations

import sys
import time

import pandas as pd

from scripts import tomorrow as T
from src import config as cfg
from src import data
from src import features as F

# ── The two periods ───────────────────────────────────────────────────────────
# Period 1 ran from 20 November to 18 December 2026 (four weeks; the evening of the
# 18th only paid).  Period 2 runs to 31 March 2027 (decided 15 December), each
# scored on its own: it was due to start with the evening of 19 December, was set
# up only on 28 December, and the days between count as lost (decided 28 December).
# The last forecast is written on 30 March for the 31st; the evening of the 31st
# pays it and forecasts nothing.  After that a start does nothing.  This is the one
# copy of the end date: the alarm reads it from this line (`.github/workflows/alarm.yml`).

LAST_DAY = pd.Timestamp("2027-03-31")                       # the last delivery day forecast

# ── The evening window ────────────────────────────────────────────────────────
# GitHub fired its first three schedules 6¾ to 7¾ hours late.  Started at 02:50, the run's
# "tomorrow" was a day whose wind and solar forecast was 15 hours away, and its
# fourth try would have sent the simple rule's plan, which then stands.  So only a
# start between 18:00 and 19:59 Berlin runs, and the day it forecasts is fixed at
# the start, so a long evening cannot slide into the next day's forecast.  A
# Claude routine starts the workflow at 18:05 (decided 19 November).

FIRST_HOUR, LAST_HOUR = 18, 19                              # a start from 18:00 to 19:59

# ── Trying again ──────────────────────────────────────────────────────────────
# Hourly from the start, and no try begins after 23:10 Berlin (decided 15 December,
# "about 23:00"; until 18 December the last was at about 21:00): from 18:05, six
# tries, the last at 23:05, committed by about 23:40, before the day it plans
# begins.  A later start gets fewer.  Each wait lasts until the next try's hour, so
# slow tries cannot push the last one towards midnight.  Two answers mean "later":
# an input still short (3), and the pull failed (2), which an ENTSO-E outage and a
# revised value both cause.  The last try sends what it has; if even its pull
# fails, it runs on the cache as it stands, so the evening still ends with a row.
# Any other code is a fault in the code, and an hour's wait would only hide it.

LAST_START = pd.Timedelta(hours=23, minutes=10)             # after midnight: no try begins later
PULL_FAILED = 2                                             # `just tomorrow`'s code when the pull fails
LATER = (T.NOT_YET, PULL_FAILED)


def starts(now: pd.Timestamp) -> pd.DatetimeIndex:
    """When each try begins: hourly from `now`, none after 23:10 that day."""
    return pd.date_range(now, now.normalize() + LAST_START, freq="h")


def evening(now: pd.Timestamp, run, wait, written: set[str]) -> int:
    """One evening started at `now` (Berlin wall clock).  `run(day, pay_only, last_try, pull)` is one
    try; `wait(until)` returns at the Berlin time `until`."""
    today = now.normalize()
    if today > LAST_DAY:
        print(f"The trial ended with {LAST_DAY:%d %B %Y}: nothing to do.")
        return 0
    if not FIRST_HOUR <= now.hour <= LAST_HOUR:
        print(f"Started at {now:%H:%M}, outside 18:00-19:59 Berlin: nothing to do.")
        return 0
    day = today + pd.Timedelta(days=1)                      # naive dates: a calendar step, not 24 h
    pay_only = today == LAST_DAY                            # nothing left to forecast
    if not pay_only and f"{day:%Y-%m-%d}" in written:
        print("Tomorrow is already written: the plan sent stands.")
        return 0

    times = starts(now)
    for n in range(1, len(times) + 1):
        last = n == len(times)
        code = run(day, pay_only, last, True)
        if code == PULL_FAILED and last:
            print("The pull failed at the last try: running on the cache as it stands.", flush=True)
            code = run(day, pay_only, last, False)
        if code not in LATER or last:
            return code
        print(f"Try {n} of {len(times)} answered {code}: again at {times[n]:%H:%M}.", flush=True)
        wait(times[n])
    return code


# ── One try, for real ─────────────────────────────────────────────────────────
# The pull is made here and asks for the three series the forecast reads, nothing
# else (decided 16 November 2026): ENTSO-E revised both actuals on the one recent
# pull after a gap, and a revision is an hour's wait.  `just tomorrow` by hand still
# pulls all five.  The last evening only pays, which `tomorrow.py` has no flag for.

def fetch_recent() -> bool:
    """The last two weeks of the forecast's series.  False if it failed or revised."""
    try:
        results = data.pull(keys=list(F.SOURCES), recent=True)
    except Exception as exc:                                # outage, network, no token
        print(f"Pull failed: {exc}", flush=True)
        return False
    for r in results:
        print(f"  {r.key:<22}{r.outcome:<11}{r.detail}", flush=True)
    return not any(r.needs_attention for r in results)     # revised: the old copy archived


def once(day: pd.Timestamp, pay_only: bool, last_try: bool, pull: bool) -> int:
    if pull and not fetch_recent():
        return PULL_FAILED
    if not pay_only:
        return T.evening(day, last_try)                     # the day fixed at the start, not the clock
    _, paid = T.pay(data.load("day_ahead_price").iloc[:, 0])
    print("Paid: " + (", ".join(paid) if paid else "nothing new"))
    return 0


def berlin_now() -> pd.Timestamp:
    return pd.Timestamp.now(tz=cfg.TZ_MARKET).tz_localize(None)   # Berlin wall clock, naive


def wait_until(until: pd.Timestamp) -> None:
    time.sleep(max(0.0, (until - berlin_now()).total_seconds()))   # at once if a try ran long


def main() -> int:
    written = set(T.read()["day"]) if cfg.DAILY.exists() else set()
    return evening(berlin_now(), once, wait_until, written)


if __name__ == "__main__":
    sys.exit(main())
