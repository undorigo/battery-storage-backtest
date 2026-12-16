"""The rerun's comparison: how far the data and the numbers moved in a fresh clone.

Each test feeds a few hand-made rows, so the expected answer can be read off by eye.
Every one guards a way the comparison could understate a move: a missing hour hidden
as a change, an emptied value not counted, a change put on the wrong market day, a
published number compared with a run that was replaced, old rows read as new.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from scripts import rerun_diff as R


def _series(values: list[float], start: str = "2025-03-01 20:00") -> pd.DataFrame:
    hours = pd.date_range(start, periods=len(values), freq="h", tz="UTC")
    return pd.DataFrame({"Solar": values}, index=hours)


# ── Raw data: the same series pulled twice ────────────────────────────────────
# ENTSO-E revises history, so a fresh pull can differ from the cache in two ways
# that mean different things: an hour that is no longer there (or newly there), and
# a value that changed on an hour both hold.  They are counted apart.

def test_an_hour_missing_from_the_clone_is_counted_as_missing_not_changed():
    old = _series([1.0, 2.0, 3.0])
    new = old.drop(old.index[1])                         # the middle hour is gone
    moves = R.raw_moves(old, new)
    assert moves["only_published"] == 1
    assert moves["only_rerun"] == 0
    assert moves["changed"] == 0


def test_hours_past_the_other_copys_end_are_not_holes():
    old = _series([1.0, 2.0])
    new = _series([1.0, 2.0, 3.0])                       # pulled later, so it reaches further
    assert R.raw_moves(old, new)["only_rerun"] == 0


def test_a_value_emptied_or_filled_counts_as_changed():
    old = _series([1.0, 2.0, np.nan])
    new = _series([1.0, np.nan, 3.0])                    # one emptied, one filled
    assert R.raw_moves(old, new)["changed"] == 2


def test_a_change_is_dated_on_the_berlin_day_it_falls_on():
    old = _series([1.0, 2.0, 3.0, 4.0], start="2025-03-01 21:00")
    new = old.copy()
    new.iloc[2] = 3.5                                    # 23:00 UTC on 1 March: Berlin's 2nd
    moves = R.raw_moves(old, new)
    assert moves["changed"] == 1
    assert moves["largest"] == 0.5
    assert moves["days"] == ["2025-03-02"]


# ── Numbers: the rows each score file gained ──────────────────────────────────
# The clone's score files start as the published ones, and each run appends.  So
# what the rerun added is every row whose run time the published file lacks, and
# its partner is the newest published row with the same key: the one quoted.

def _scores(rows: list[tuple]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["run_at", "commit", "model", "split", "mae"])


PUBLISHED = _scores([
    ("2026-10-01T10:00:00Z", "aaa1111", "lear daily", "test", 14.0),   # replaced below
    ("2026-10-15T11:00:00Z", "bbb2222", "lear daily", "test", 13.3),   # the one quoted
    ("2026-10-15T11:00:00Z", "bbb2222", "naive", "test", 32.8),
])


def test_a_rerun_row_is_set_beside_the_newest_published_row_of_its_key():
    rerun = pd.concat([PUBLISHED, _scores([
        ("2026-12-16T12:00:00Z", "ccc3333", "lear daily", "test", 13.4)])])
    moves = R.score_moves(PUBLISHED, rerun, ["model", "split"])
    row = moves.iloc[0]
    assert (row["commit_published"], row["mae_published"]) == ("bbb2222", 13.3)
    assert round(row["mae_change"], 6) == 0.1


def test_rows_already_published_are_not_reported_as_rerun():
    rerun = pd.concat([PUBLISHED, _scores([
        ("2026-12-16T12:00:00Z", "ccc3333", "naive", "test", 32.8)])])
    moves = R.score_moves(PUBLISHED, rerun, ["model", "split"])
    assert list(moves["model"]) == ["naive"]
    assert moves["mae_change"].iloc[0] == 0.0
