"""Getting data in, keeping it, and putting it on one clock.

The public `load()` API every other module calls, and the pull that fills the cache
behind it.  Applies Integration Contract 5: `config.py` holds the constants — one
storage timezone, one resolution — and this file is where they are enforced, once,
on the way in.

Nothing outside `src/sources/` knows which platform the bytes came from.  Swapping
ENTSO-E for another source is a change to the catalog and to this file, and to
nothing else.

**The pull never overwrites.**  ENTSO-E revises published history, so a pull months
after the last one can quietly rewrite the years a published result was built on,
and nothing errors.  Every save therefore compares against what is already on disk
and moves the old copy aside if any existing value changed.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

from src import config as cfg
from src.sources import entsoe as cat

# ── Where things live ─────────────────────────────────────────────────────────
# One file per catalog item, named by its key, so a directory listing reads as the
# catalog.  Superseded copies go to archive/ stamped with the pull that replaced
# them, and are never deleted — a published number may rest on one.
#
# The paths are derived at call time from a `root` argument rather than fixed at
# import, so a test can point the whole mechanism at a temporary directory without
# patching module globals.

MANIFEST_COLUMNS = (
    "pulled_at,series,outcome,rows,added,changed,first,last,resolution,sha256\n"
)


def _root(root: Path | None) -> Path:
    return cfg.RAW if root is None else root


def path_for(key: str, root: Path | None = None) -> Path:
    """Where one series is cached.  Resolved through the catalog, so a typo raises."""
    return _root(root) / f"{cat.get(key).key}.parquet"


def archive_dir(root: Path | None = None) -> Path:
    return _root(root) / "archive"


def manifest_path(root: Path | None = None) -> Path:
    return _root(root) / "manifest.csv"


# ── The window ────────────────────────────────────────────────────────────────
# Every pull asks for the whole history rather than the missing tail.  That is what
# makes a revision visible at all: a pull that fetched only new days could never
# notice that 2023 had been rewritten underneath it.  The cost is about 35 requests
# against a published limit of 400 per minute.
#
# The end is tomorrow, not the end of the test years: the daily run forecasts
# tomorrow from forecasts already published for it.  Worked out when asked, so a
# scheduled run on any morning reaches its own tomorrow.  Rows past 2025 change no
# published number, because every script reads the years through `cfg.split`.

PULL_START = pd.Timestamp(cfg.HISTORY_START, tz=cfg.TZ_MARKET)


def _today(now: pd.Timestamp | None = None) -> pd.Timestamp:
    """Midnight at the start of today, Berlin."""
    return (pd.Timestamp.now(tz=cfg.TZ_MARKET) if now is None
            else now.tz_convert(cfg.TZ_MARKET)).normalize()


def pull_end(now: pd.Timestamp | None = None) -> pd.Timestamp:
    """The end of tomorrow on the Berlin clock: an exclusive bound, midnight after it."""
    return _today(now) + pd.DateOffset(days=2)          # calendar days: right across a clock change


# The daily run cannot wait over an hour for the whole history, so `just pull
# recent` fetches only the latest stretch: two weeks back, where a late correction
# would still show, or from where the cache ends if that is earlier, so a run after
# a pause fills the hole instead of leaving one.  The full pull stays the check on
# every older year.

RECENT_DAYS = 14


def recent_start(cached_end: pd.Timestamp, now: pd.Timestamp | None = None) -> pd.Timestamp:
    """Where a recent pull begins: a fortnight back, or the cache's last row if earlier."""
    return min(_today(now) - pd.DateOffset(days=RECENT_DAYS), cached_end.tz_convert(cfg.TZ_MARKET))


# ── Talking to ENTSO-E ────────────────────────────────────────────────────────
# Deliberately two functions.  `client` needs a token and a network; `fetch` needs
# neither until it is handed one.  Both the pull and the verification script use
# these, so there is exactly one definition of how this project calls ENTSO-E.  Two
# would be free to drift apart, and the catalog exists precisely to stop that.

# ENTSO-E sometimes fails at random: on 16 December 2026 its gateway answered 599,
# "Unable to access service within time limit", to a request it had answered five
# seconds before.  A full pull makes hundreds of requests, so a 5xx must cost a wait,
# not the pull.  Only 5xx: a 400 is how ENTSO-E says a window has no data, and a
# dropped connection or a slow read keep the handling they had (the library's own).

RETRIES = 5                                         # then the last answer surfaces, as before
BACKOFF = 15                                        # seconds: waits of 0, 30, 60, 120, 120


def session(backoff: float = BACKOFF):
    """An HTTP session that asks again after a 5xx answer, then hands back the last one."""
    import requests                                 # imported here, as the client is
    from requests.adapters import HTTPAdapter
    from urllib3.util import Retry

    retry = Retry(total=RETRIES, status=RETRIES, connect=0, read=False, other=0,
                  status_forcelist=range(500, 600), allowed_methods=["GET"],
                  backoff_factor=backoff, raise_on_status=False)   # last 5xx: raised as now
    s = requests.Session()
    for scheme in ("https://", "http://"):          # http too, so a local test server takes this path
        s.mount(scheme, HTTPAdapter(max_retries=retry))
    return s


def client(timeout: int = 90):
    """Build an authenticated client, or say plainly what is missing."""
    load_dotenv(cfg.ROOT / ".env")                  # explicit path: the cwd may be anything
    token = os.getenv("ENTSOE_API_KEY")
    if not token:
        raise RuntimeError(
            "ENTSOE_API_KEY missing — copy .env.example to .env and fill it in"
        )

    from entsoe import EntsoePandasClient          # imported here, so this module imports offline

    return EntsoePandasClient(api_key=token, timeout=timeout, session=session())


def fetch(
    client,
    key: str,
    start: pd.Timestamp | None = None,
    end: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Ask ENTSO-E for one catalog item, by the method the catalog names.

    The method is looked up rather than written here.  If this file named it
    directly, the catalog could say one thing while the pipeline did another, and
    both would look correct on their own.
    """
    item = cat.get(key)
    out = getattr(client, item.query)(
        cfg.BIDDING_ZONE,
        start=PULL_START if start is None else start,
        end=pull_end() if end is None else end,
    )
    return out.to_frame(item.key) if isinstance(out, pd.Series) else out


# ── Contract 5: one clock, one shape ──────────────────────────────────────────
# entsoe-py returns timestamps in the market's local time.  Converting to UTC at
# this single point is what makes everything downstream safe: in UTC every day has
# 24 hours, no timestamp occurs twice, and "a day earlier" is always the same
# arithmetic.  Do it per-script instead and two series disagree by an hour twice a
# year, silently.
#
# Column names are flattened here too.  Actual generation arrives with two-level
# columns, because a technology can both generate and consume — pumped storage
# does each in different hours — and parquet will not store a column index like
# that.  Joining the levels keeps both facts and gives one naming convention.

def flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Join two-level column names with ' | ', leaving single-level names alone."""
    if not isinstance(df.columns, pd.MultiIndex):
        return df
    out = df.copy()
    out.columns = [" | ".join(str(p) for p in col) for col in df.columns]
    return out


def normalise(df: pd.DataFrame) -> pd.DataFrame:
    """Put a fetched frame on the project's clock, without changing any value."""
    if df.index.tz is None:                         # a naive index cannot be placed in time
        raise ValueError(
            "Source returned a naive index; cannot place it in time (Contract 5)."
        )
    return flatten_columns(df.tz_convert(cfg.TZ_STORAGE).sort_index())


def to_hourly(df: pd.DataFrame) -> pd.DataFrame:
    """Average a UTC-indexed frame up to the project's hourly convention.

    The mean, not the sum, for both prices and power.  A megawatt figure averaged
    over an hour is the energy delivered in it; and the revenue from four
    quarter-hour products at 1 MW is the mean price times 1 MWh, not their sum.

    Resampling rather than reshaping is what makes the October 2025 switch to
    quarter-hourly products a non-event: a series that changes resolution halfway
    through still comes out hourly throughout.
    """
    if df.index.tz is None:
        raise ValueError("Index must be tz-aware before resampling (Contract 5).")
    return df.resample(cfg.RESOLUTION).mean()


# ── Contract 5: every delivery day becomes 24 slots ───────────────────────────
# Models want every day the same length: "yesterday's 24 prices" as one block, and
# a lag of 168 rows that always lands on the same clock hour.  The field's
# convention (Weron; Lago et al. 2021, §3.1) is to drop the timezone and keep
# wall-clock Berlin time, filling the missing spring 02:00 with the mean of its
# neighbours and averaging the doubled autumn 02:00.  The labels are naive on
# purpose — the one place in the pipeline where they may be.  Real hours stay in the UTC cache,
# because a battery is paid real prices in real hours.

def to_slots(df: pd.DataFrame) -> pd.DataFrame:
    """Put a UTC-indexed hourly frame on wall-clock Berlin time, 24 rows per day."""
    if df.index.tz is None:
        raise ValueError("Index must be tz-aware before slotting (Contract 5).")

    wall = df.index.tz_convert(cfg.TZ_MARKET).tz_localize(None)   # Berlin clock, timezone dropped
    out = df.groupby(wall).mean()                           # the two autumn 02:00s become one

    full = pd.date_range(out.index.min(), out.index.max(), freq=cfg.RESOLUTION)  # always 24 a day
    out = out.reindex(full)                                 # the spring 02:00 appears, empty

    # Only hours the clock skipped are invented.  A row missing for any other
    # reason — the 2018 load-forecast gaps — stays missing, so the decision about
    # it remains where it was taken rather than being answered here by accident.
    real = full.tz_localize(cfg.TZ_MARKET, ambiguous=np.zeros(len(full), bool), nonexistent="NaT")
    skipped = full[real.isna()]                             # wall-clock times that never happened
    neighbours = (out.shift(1) + out.shift(-1)) / 2
    out.loc[skipped] = neighbours.loc[skipped]

    out.index.name = "delivery_hour_local"                  # says what the naive label means
    return out


# ── And back: a slot forecast onto the hours a battery is paid in ─────────────
# Only stage 4 needs this, because only settlement deals in real hours.  Each real
# hour takes the slot with its Berlin clock time, so the invented spring 02:00 finds
# no hour and drops out, and both autumn 02:00s take the one averaged slot.  A real
# hour with no forecast is refused rather than planned on a blank.

def from_slots(slots: pd.Series, hours: pd.DatetimeIndex) -> pd.Series:
    """A 24-slot series laid onto real tz-aware hours, by Berlin wall clock."""
    if hours.tz is None:
        raise ValueError("Hours must be tz-aware: they are the real ones (Contract 5).")
    wall = hours.tz_convert(cfg.TZ_MARKET).tz_localize(None)    # each hour's clock reading
    out = pd.Series(slots.reindex(wall).to_numpy(), index=hours, name=slots.name)
    if out.isna().any():
        raise ValueError(f"{out.isna().sum()} hours have no slot value, first {out.index[out.isna()][0]}")
    return out


def detected_resolution(df: pd.DataFrame) -> str:
    """The commonest gap between timestamps — what actually arrived, not what was promised."""
    if len(df) < 2:
        return "?"
    step = df.index.to_series().diff().mode()
    return f"{int(step.iloc[0].total_seconds() // 60)}min" if len(step) else "?"


# ── Backfill: the chunked request drops a value at every internal boundary ────
# entsoe-py splits any request longer than a year, then strips each block's first
# timestamp to avoid duplicating the previous block's last one.  ENTSO-E returns
# half-open intervals, so there is no duplicate — and the strip deletes a real
# value.  Seven hours vanished from the price series that way, one per boundary,
# every one of them returned when asked for directly.
#
# Repaired here rather than worked around.  Gaps are found from the series' own
# spacing rather than from the library's block arithmetic, so this catches any
# dropped timestamp rather than only the defect we happened to notice — and a
# window that recovers nothing proves the data is genuinely absent at source,
# which is the distinction the coverage count needs.

def gap_windows(df: pd.DataFrame) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Spans where the index skips a period it should have had.

    The hole lies strictly between each returned pair.

    A step counts as a gap when it is at least twice the step before it, which is
    what a skipped period looks like.  The comparison is against the *preceding*
    step rather than the series average, because the price series changes
    resolution partway through: a single average over 61,000 hourly rows and 8,800
    quarter-hourly ones describes neither half, and would call every hour of one
    half a gap.  A gap does not become the new normal, so several in a row are all
    reported.

    A series that ever went the other way — fine to coarse — would have its
    transition reported once as a false positive.  That costs one request that
    recovers nothing, which is a cheap way to be wrong.
    """
    if len(df) < 3:
        return []

    out: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    usual = None
    for t, step in df.index.to_series().diff().items():
        if pd.isna(step):
            continue
        if usual is not None and step >= 2 * usual:
            out.append((t - step, t))
            continue                                # a gap must not redefine "usual"
        usual = step
    return out


def edge_windows(
    df: pd.DataFrame,
    start: pd.Timestamp | None = None,
    end: pd.Timestamp | None = None,
) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Spans where the series begins later or ends earlier than was asked for.

    `gap_windows` compares each step to the one before it, so it is blind to data
    missing from either end — there is no preceding step to be wider than.  That
    blind spot sits exactly where a later pull extends the record, which is the one
    place a dropped value would matter most and be hardest to notice.

    A series legitimately stops one step short of the window it was asked for,
    because the request is half-open: the final instant is a boundary, not a period.
    So a short tail only counts when it exceeds the series' own step.
    """
    if len(df) < 3:
        return []

    step = df.index.to_series().diff().mode()
    if step.empty:
        return []
    step = step.iloc[0]

    lo = (PULL_START if start is None else start).tz_convert(cfg.TZ_STORAGE)
    hi = (pull_end() if end is None else end).tz_convert(cfg.TZ_STORAGE)

    out = []
    if df.index.min() - lo >= step:                 # begins late
        out.append((lo - step, df.index.min()))
    if hi - df.index.max() > step:                  # ends early, beyond the half-open boundary
        out.append((df.index.max(), hi))
    return out


def backfill(
    client,
    key: str,
    df: pd.DataFrame,
    start: pd.Timestamp | None = None,
    end: pd.Timestamp | None = None,
) -> tuple[pd.DataFrame, int]:
    """Re-fetch anything the chunked request dropped.  Returns the frame and a count.

    Existing values are never replaced — only absent timestamps are filled — so a
    repair cannot quietly rewrite data a result was built on.
    """
    recovered = []
    for a, b in gap_windows(df) + edge_windows(df, start, end):
        try:                                        # a genuinely empty span raises; that is an answer
            patch = normalise(
                fetch(client, key, start=a - pd.Timedelta(days=1), end=b + pd.Timedelta(days=1))
            )
        except Exception:
            continue
        new = patch.reindex(columns=df.columns)     # column order may differ between calls
        recovered.append(new[~new.index.isin(df.index)])

    extra = pd.concat(recovered) if recovered else pd.DataFrame()
    extra = extra[~extra.index.duplicated(keep="first")] if len(extra) else extra
    if not len(extra):
        return df, 0

    # The `~isin` filter above is the whole guarantee: `extra` holds only timestamps
    # the frame does not already have, so the merge cannot replace a value.  A second
    # dedup here would never fire — and a line that can never fire is one nobody can
    # check, which is how it ends up trusted without being true.
    return pd.concat([df, extra]).sort_index(), len(extra)


# ── Reading ───────────────────────────────────────────────────────────────────

def load_raw(key: str, root: Path | None = None) -> pd.DataFrame:
    """The cached series exactly as pulled: UTC index, the resolution it arrived in."""
    p = path_for(key, root)
    if not p.exists():
        raise FileNotFoundError(f"{key!r} has not been pulled yet. Run: just pull")
    return pd.read_parquet(p)


def load(key: str, root: Path | None = None) -> pd.DataFrame:
    """The cached series on the project's hourly convention: real hours, UTC."""
    return to_hourly(load_raw(key, root))


# ── Writing: four outcomes, and only one of them is dangerous ─────────────────
# Appending is not overwriting.  A pull that reaches further forward in time adds
# rows and rewrites nothing, and archiving that would fill the disk with copies for
# no reason at all.
#
# What must never pass unnoticed is an existing value changing.  That is ENTSO-E
# revising history underneath a number already published, and it is the one case
# where the old copy has to survive — otherwise the Third Law claim that any
# reported number can be regenerated quietly stops being true.

@dataclass(frozen=True)
class SaveResult:
    """What happened to one series during one pull."""

    key: str
    outcome: str                  # created | unchanged | extended | revised
    rows: int
    added: int = 0
    changed: int = 0
    archived: Path | None = None
    detail: str = ""
    recovered: int = 0            # values the chunked request dropped and backfill restored

    @property
    def needs_attention(self) -> bool:
        return self.outcome == "revised"


def checksum(df: pd.DataFrame) -> str:
    """A fingerprint of the data, not of the file.

    Hashing the parquet bytes would change whenever the library changed its footer,
    so two identical pulls could look different.  This hashes the values and the
    index, which is the thing we actually care about staying the same.
    """
    ordered = df.sort_index(axis=1)
    digest = hashlib.sha256(
        pd.util.hash_pandas_object(ordered, index=True).values.tobytes()
    )
    digest.update("|".join(str(c) for c in ordered.columns).encode())
    return digest.hexdigest()[:16]


def _diff(old: pd.DataFrame, new: pd.DataFrame) -> tuple[int, int, list[int]]:
    """Rows added, existing rows whose values changed, and the years they fall in."""
    added = len(new.index.difference(old.index))
    lost = new.index.symmetric_difference(old.index).difference(new.index)

    if set(old.columns) != set(new.columns):        # a column appearing or vanishing counts
        return added, len(old), sorted({t.year for t in old.index})

    overlap = old.index.intersection(new.index)
    o = old.loc[overlap].sort_index(axis=1)
    n = new.loc[overlap].sort_index(axis=1)
    differs = ~((o == n) | (o.isna() & n.isna()))   # missing in both is not a change
    rows = differs.any(axis=1)

    changed = int(rows.sum()) + len(lost)           # a vanished row is a change too
    years = sorted({t.year for t in overlap[rows]} | {t.year for t in lost})
    return added, changed, years


def save(df: pd.DataFrame, key: str, root: Path | None = None) -> SaveResult:
    """Cache one series, never silently replacing what a result may rest on."""
    base = _root(root)
    base.mkdir(parents=True, exist_ok=True)
    p = path_for(key, root)

    if not p.exists():
        df.to_parquet(p)
        return SaveResult(key, "created", len(df), added=len(df), detail=f"{len(df):,} rows")

    old = pd.read_parquet(p)
    added, changed, years = _diff(old, df)

    if not changed:
        if not added:
            return SaveResult(key, "unchanged", len(df), detail=f"{len(df):,} rows")
        df.to_parquet(p)
        return SaveResult(key, "extended", len(df), added=added, detail=f"+{added:,} rows")

    # A value that was published has been rewritten.  Keep the old copy under the
    # moment it was displaced, so the results built on it stay reproducible.
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    archive_dir(root).mkdir(parents=True, exist_ok=True)
    moved = archive_dir(root) / f"{key}__{stamp}.parquet"
    p.rename(moved)
    df.to_parquet(p)

    where = ", ".join(str(y) for y in years) if years else "unknown period"
    return SaveResult(
        key, "revised", len(df), added=added, changed=changed, archived=moved,
        detail=f"{changed:,} rows changed in {where}",
    )


# ── The manifest ──────────────────────────────────────────────────────────────
# One line per series per pull, appended and never rewritten.  This is the record
# the Third Law asks for: what was fetched, when, how much of it, and a fingerprint
# to compare against.  At roughly twenty pulls over the project's life it stays
# short enough to read directly.

def append_manifest(result: SaveResult, df: pd.DataFrame, root: Path | None = None) -> None:
    """Record one save.  Creates the file with a header on first use."""
    path = manifest_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(MANIFEST_COLUMNS)

    row = [
        datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        result.key,
        result.outcome,
        str(result.rows),
        str(result.added),
        str(result.changed),
        str(df.index.min()) if len(df) else "",
        str(df.index.max()) if len(df) else "",
        detected_resolution(df),
        checksum(df),
    ]
    with path.open("a") as fh:
        fh.write(",".join(row) + "\n")


# ── The pull ──────────────────────────────────────────────────────────────────
# Orchestration only: fetch, normalise, save, record.  The printing lives in
# scripts/pull.py, so this stays callable from a notebook or a test without
# producing output nobody asked for.

def pull(
    keys: list[str] | None = None,
    root: Path | None = None,
    on_start=None,
    on_done=None,
    recent: bool = False,
) -> list[SaveResult]:
    """Fetch every catalog item and cache it.  One result per series, in order.

    Two callbacks rather than a return value alone, because a full pull takes over
    an hour and a caller that can only report at the end leaves the operator
    watching a blank screen.  Printing still belongs to the caller.

    With `recent`, a series already cached is fetched from `recent_start` only.  The
    fetched stretch replaces the cache's rows from its first timestamp on, and the
    result goes through `save` like any pull, so a value rewritten inside the
    stretch is still caught and the old copy kept.
    """
    keys = list(cat.CATALOG) if keys is None else keys
    api = client()                                  # fails here if the token is missing
    results = []

    for key in keys:
        if on_start:
            on_start(key)
        cached = load_raw(key, root) if recent and path_for(key, root).exists() else None
        start = None if cached is None else recent_start(cached.index.max())
        frame = normalise(fetch(api, key, start=start))
        frame, recovered = backfill(api, key, frame, start=start)   # repair what the chunking dropped
        if cached is not None:                      # older rows as cached, the stretch as fetched
            frame = pd.concat([cached.loc[cached.index < frame.index.min()], frame])
        result = save(frame, key, root)
        if recovered:
            result = replace(
                result, recovered=recovered,
                detail=f"{result.detail}, {recovered} recovered",
            )
        append_manifest(result, frame, root)
        results.append(result)
        if on_done:
            on_done(result)

    return results
