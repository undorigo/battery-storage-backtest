"""How far the rerun moved: the published data and numbers beside a fresh clone's.

Stage 5 closes on a rerun from scratch: a new clone, a fresh pull, every long run
again.  This sets what came out beside what was published, in two parts.  The raw
data first, because ENTSO-E revises history: a number can move because its inputs
did, with the code unchanged.  Then every row the rerun added to the three score
files, beside the newest published row with the same key.

Run from the published folder, naming the clone: `just rerun-diff ../clone`.  It only
reads.  Nothing is pulled into the clone, because its runs stamp rows with its commit.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from src import config as cfg


# ── Keys: what makes two score rows the same number ───────────────────────────
# A row is one reading of one model, method or battery run on one split.  Ranges
# also differ by the window of past days they learn from, so it joins their key.

KEYS = {
    "scores.csv": ["model", "split"],
    "quantile_scores.csv": ["method", "split", "window"],
    "capture_scores.csv": ["run", "split"],
}
STAMP = ["run_at", "commit"]                         # who wrote a row, not what it says


# ── Raw data: one series, pulled twice ────────────────────────────────────────
# Hours missing from one copy and values changed on shared hours are counted apart:
# a vanished day and a revised one need different explanations.  Holes are looked
# for only where both copies reach, since the fresh pull runs to tomorrow and the
# cache stopped earlier.  A change is dated on the Berlin day, the market's.

def raw_moves(old: pd.DataFrame, new: pd.DataFrame) -> dict:
    """The span of each copy, holes inside the shared span, and the values that changed."""
    lo = max(old.index.min(), new.index.min())       # the span both copies cover
    hi = min(old.index.max(), new.index.max())
    old_in, new_in = old.loc[lo:hi], new.loc[lo:hi]
    shared = old_in.index.intersection(new_in.index)
    columns = old.columns.intersection(new.columns)
    a, b = old.loc[shared, columns], new.loc[shared, columns]
    changed = (a != b) & ~(a.isna() & b.isna())      # NaN != NaN, so excuse both-empty
    hours = changed.any(axis=1)
    return {
        "published": f"{old.index.min():%Y-%m-%d} to {old.index.max():%Y-%m-%d}",
        "rerun": f"{new.index.min():%Y-%m-%d} to {new.index.max():%Y-%m-%d}",
        "columns": f"{len(old.columns)} / {len(new.columns)}",
        "only_published": len(old_in.index.difference(new_in.index)),
        "only_rerun": len(new_in.index.difference(old_in.index)),
        "changed": int(changed.to_numpy().sum()),
        "largest": float((b - a).abs().max().max()) if hours.any() else 0.0,
        "days": sorted(set(shared[hours].tz_convert(cfg.TZ_MARKET).strftime("%Y-%m-%d"))),
    }


# ── Numbers: the rows each score file gained ──────────────────────────────────
# The clone's score files began as the published ones, and each run appended to
# them.  So the rerun's rows are those whose run time the published file lacks.
# Each is set beside the newest published row with its key: an older one with the
# same key is a run that was replaced, and not the number the README quotes.

def score_moves(old: pd.DataFrame, new: pd.DataFrame, key: list[str]) -> pd.DataFrame:
    """Each row the rerun added, beside the newest published row with its key."""
    added = new[~new["run_at"].isin(old["run_at"])]
    quoted = old.drop_duplicates(key, keep="last")   # newest reading per key
    both = added.merge(quoted, on=key, how="left", suffixes=("_rerun", "_published"))
    for col in old.columns.difference(key + STAMP):
        both[f"{col}_change"] = both[f"{col}_rerun"] - both[f"{col}_published"]
    return both


# ── Printing ──────────────────────────────────────────────────────────────────
# One line per series, then one line per number: published, rerun, change.  A
# number with no published partner is said to be new rather than left out.

def print_raw(published: Path, rerun: Path) -> None:
    print("Raw data: the published cache beside the fresh pull\n")
    for path in sorted(published.glob("*.parquet")):
        other = rerun / path.name
        if not other.exists():
            print(f"  {path.stem:<22} not in the rerun")
            continue
        m = raw_moves(pd.read_parquet(path), pd.read_parquet(other))
        days = f"{len(m['days'])} days" + (f", {m['days'][0]} to {m['days'][-1]}" if m["days"] else "")
        print(f"  {path.stem:<22} published {m['published']}, rerun {m['rerun']}, "
              f"columns {m['columns']}\n  {'':<22} holes: {m['only_published']} hours only "
              f"published, {m['only_rerun']} only rerun; changed: {m['changed']:,} values "
              f"(largest {m['largest']:.3f}) on {days}")


def print_scores(published: Path, rerun: Path) -> None:
    for name, key in KEYS.items():
        read = lambda p: pd.read_csv(p / name, dtype={"window": str})   # "28+56" stays text
        moves = score_moves(read(published), read(rerun), key)
        print(f"\n{name}: {len(moves)} rows from the rerun\n")
        for _, row in moves.iterrows():
            label = " / ".join(str(row[k]) for k in key)
            if pd.isna(row["commit_published"]):
                print(f"  {label}: new, nothing published to compare")
                continue
            print(f"  {label}  ({row['commit_published']} → {row['commit_rerun']})")
            for col in [c[:-len("_change")] for c in moves.columns if c.endswith("_change")]:
                print(f"      {col:<12} {row[col + '_published']:>14.4f} → "
                      f"{row[col + '_rerun']:>14.4f}   {row[col + '_change']:+.4f}")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("Usage: just rerun-diff <path to the rerun's clone>")
        return 2
    clone = Path(argv[0]).resolve()
    print_raw(cfg.RAW, clone / cfg.RAW.relative_to(cfg.ROOT))
    print_scores(cfg.REPORTS, clone / cfg.REPORTS.relative_to(cfg.ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
