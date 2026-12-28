"""Contract 5, and the rule that a pull is never silently overwritten.

Every test here is offline.  The network is not the thing worth pinning — the
failures that matter are the quiet ones: a series that shifts by an hour on a
clock-change day, a resolution change that reshapes a frame mid-series, and a
second pull that rewrites the years a published number was built on.

The save tests all write to pytest's tmp_path rather than to data/raw, which is why
every function in src.data takes a `root` argument.
"""

from __future__ import annotations

import http.server
import threading
from types import SimpleNamespace

import pandas as pd
import pytest

from src import config as cfg
from src import data

# ── Fixtures ──────────────────────────────────────────────────────────────────
# Frames built by hand rather than recorded, because what is being tested is the
# handling of shapes — naive, quarter-hourly, mixed — not the parsing of any real
# response.


def frame(start: str, periods: int, freq: str, tz: str = cfg.TZ_MARKET, value: float = 1.0):
    idx = pd.date_range(start, periods=periods, freq=freq, tz=tz)
    return pd.DataFrame({"v": [value] * periods}, index=idx)


# ── Contract 5: one clock ─────────────────────────────────────────────────────


def test_normalise_converts_to_storage_timezone():
    out = data.normalise(frame("2024-06-01", 24, "h"))
    assert str(out.index.tz) == cfg.TZ_STORAGE


def test_normalise_rejects_a_naive_index():
    naive = pd.DataFrame({"v": [1.0]}, index=pd.date_range("2024-06-01", periods=1, freq="h"))
    with pytest.raises(ValueError, match="naive"):
        data.normalise(naive)


def test_normalise_does_not_change_values():
    src = frame("2024-06-01", 24, "h", value=42.0)
    assert data.normalise(src)["v"].tolist() == src["v"].tolist()


def test_normalise_sorts_the_index():
    shuffled = frame("2024-06-01", 24, "h").sample(frac=1, random_state=0)
    assert data.normalise(shuffled).index.is_monotonic_increasing


def test_spring_clock_change_day_has_23_hours_in_market_time():
    """The day the clocks go forward is short, and UTC is what keeps it countable."""
    march = data.normalise(frame("2024-03-31", 23, "h"))
    local = march.index.tz_convert(cfg.TZ_MARKET)
    assert local.normalize().nunique() == 1          # all of it is one local day
    assert len(march) == 23


def test_autumn_clock_change_day_has_25_hours_and_no_duplicates():
    """October repeats 02:00 in local time. In UTC every hour is still distinct."""
    october = data.normalise(frame("2024-10-27", 25, "h"))
    assert len(october) == 25
    assert not october.index.has_duplicates


# ── Contract 5: one resolution ────────────────────────────────────────────────


def test_quarter_hourly_is_averaged_to_hourly():
    quarters = frame("2024-06-01", 8, "15min")
    quarters.iloc[:4, 0] = [10.0, 20.0, 30.0, 40.0]   # first hour averages to 25
    hourly = data.to_hourly(data.normalise(quarters))
    assert len(hourly) == 2
    assert hourly["v"].iloc[0] == 25.0


def test_hourly_input_passes_through_unchanged():
    hourly = data.normalise(frame("2024-06-01", 24, "h", value=7.0))
    assert data.to_hourly(hourly)["v"].tolist() == [7.0] * 24


def test_a_resolution_change_mid_series_still_comes_out_hourly():
    """The October 2025 switch: 24 periods a day before it, 96 after."""
    before = frame("2025-09-30", 24, "h", value=1.0)
    after = frame("2025-10-01", 96, "15min", value=2.0)
    mixed = data.normalise(pd.concat([before, after]))

    hourly = data.to_hourly(mixed)
    assert len(hourly) == 48                          # two days, hourly throughout
    assert hourly["v"].iloc[:24].tolist() == [1.0] * 24
    assert hourly["v"].iloc[24:].tolist() == [2.0] * 24


def test_detected_resolution_reports_what_arrived():
    assert data.detected_resolution(data.normalise(frame("2024-06-01", 8, "15min"))) == "15min"
    assert data.detected_resolution(data.normalise(frame("2024-06-01", 8, "h"))) == "60min"


# ── Contract 5: every day becomes 24 slots ────────────────────────────────────
# Built on the real clock-change dates of 2024, with every hour carrying a distinct
# value, so that an average of the wrong two hours gives a wrong number rather than
# the same constant.


def counted(start: str, periods: int) -> pd.DataFrame:
    """Local hourly frame whose values are 0, 1, 2 … — each hour identifiable."""
    idx = pd.date_range(start, periods=periods, freq="h", tz=cfg.TZ_MARKET)
    return data.normalise(pd.DataFrame({"v": range(periods)}, index=idx).astype(float))


def test_clock_change_days_come_out_24_slots_long():
    spring = data.to_slots(counted("2024-03-31", 23))
    autumn = data.to_slots(counted("2024-10-27", 25))
    assert len(spring) == 24
    assert len(autumn) == 24


def test_the_missing_spring_hour_is_the_mean_of_its_neighbours():
    slots = data.to_slots(counted("2024-03-31", 23))         # 01:00 is 1, 03:00 is 2
    assert slots.loc["2024-03-31 02:00", "v"] == 1.5


def test_the_doubled_autumn_hour_is_the_mean_of_its_pair():
    slots = data.to_slots(counted("2024-10-27", 25))         # the two 02:00s are 2 and 3
    assert slots.loc["2024-10-27 02:00", "v"] == 2.5
    assert slots.loc["2024-10-27 03:00", "v"] == 4.0         # later hours are not displaced


def test_labels_are_berlin_wall_clock():
    """Noon in Berlin is 10:00 UTC in summer; the slot must read 12:00."""
    slots = data.to_slots(counted("2024-06-01", 24))
    assert slots.loc["2024-06-01 12:00", "v"] == 12.0
    assert slots.index.tz is None


def test_a_genuinely_missing_hour_is_not_invented():
    """Only the hour the clock skipped is filled. A data gap stays a gap."""
    june = counted("2024-06-01", 24).drop(pd.Timestamp("2024-06-01 05:00", tz=cfg.TZ_MARKET))
    slots = data.to_slots(june)
    assert len(slots) == 24
    assert pd.isna(slots.loc["2024-06-01 05:00", "v"])


def test_to_slots_rejects_a_naive_index():
    naive = pd.DataFrame({"v": [1.0]}, index=pd.date_range("2024-06-01", periods=1, freq="h"))
    with pytest.raises(ValueError, match="tz-aware"):
        data.to_slots(naive)


# ── And back onto real hours ──────────────────────────────────────────────────

def real_hours(start: str, periods: int) -> pd.DatetimeIndex:
    return pd.date_range(start, periods=periods, freq="h", tz=cfg.TZ_MARKET).tz_convert("UTC")


def test_from_slots_drops_the_spring_slot_that_never_happened():
    slots = data.to_slots(counted("2024-03-31", 23))["v"]     # 0, 1, [1.5], 2, 3 ...
    back = data.from_slots(slots, real_hours("2024-03-31", 23))
    assert back.tolist() == list(range(23))


def test_from_slots_puts_the_autumn_slot_on_both_hours():
    slots = data.to_slots(counted("2024-10-27", 25))["v"]     # the two 02:00s averaged: 2.5
    back = data.from_slots(slots, real_hours("2024-10-27", 25))
    assert back.tolist() == [0, 1, 2.5, 2.5] + list(range(4, 25))


def test_from_slots_refuses_an_hour_without_a_forecast():
    slots = data.to_slots(counted("2024-06-01", 24))["v"]
    with pytest.raises(ValueError, match="no slot value"):
        data.from_slots(slots, real_hours("2024-06-01", 25))  # one hour into 2 June


def test_from_slots_rejects_naive_hours():
    slots = data.to_slots(counted("2024-06-01", 24))["v"]
    with pytest.raises(ValueError, match="tz-aware"):
        data.from_slots(slots, pd.date_range("2024-06-01", periods=24, freq="h"))


# ── Column flattening ─────────────────────────────────────────────────────────


def test_two_level_columns_are_joined_not_collapsed():
    """Pumped storage generates and consumes. Both must survive with distinct names."""
    idx = pd.date_range("2024-06-01", periods=2, freq="h", tz=cfg.TZ_MARKET)
    df = pd.DataFrame(
        [[1.0, 2.0], [3.0, 4.0]],
        index=idx,
        columns=pd.MultiIndex.from_tuples(
            [("Hydro Pumped Storage", "Actual Aggregated"),
             ("Hydro Pumped Storage", "Actual Consumption")]
        ),
    )
    out = data.flatten_columns(df)
    assert list(out.columns) == [
        "Hydro Pumped Storage | Actual Aggregated",
        "Hydro Pumped Storage | Actual Consumption",
    ]


# ── The four save outcomes ────────────────────────────────────────────────────
# One of these four is the reason the whole mechanism exists.  Appending is safe;
# rewriting a published value is not.

KEY = "day_ahead_price"


def test_first_save_creates(tmp_path):
    r = data.save(data.normalise(frame("2024-06-01", 24, "h")), KEY, root=tmp_path)
    assert r.outcome == "created"
    assert data.path_for(KEY, tmp_path).exists()


def test_saving_the_same_data_twice_changes_nothing(tmp_path):
    """The Third Law check: run the pull twice, get `unchanged`."""
    df = data.normalise(frame("2024-06-01", 24, "h"))
    data.save(df, KEY, root=tmp_path)
    r = data.save(df, KEY, root=tmp_path)

    assert r.outcome == "unchanged"
    assert not data.archive_dir(tmp_path).exists()    # nothing was displaced


def test_new_rows_extend_rather_than_archive(tmp_path):
    """Reaching further forward in time rewrites nothing, so nothing is archived."""
    data.save(data.normalise(frame("2024-06-01", 24, "h")), KEY, root=tmp_path)
    longer = data.normalise(frame("2024-06-01", 48, "h"))
    r = data.save(longer, KEY, root=tmp_path)

    assert r.outcome == "extended"
    assert r.added == 24
    assert not data.archive_dir(tmp_path).exists()
    assert len(data.load_raw(KEY, tmp_path)) == 48


def test_a_changed_value_is_reported_and_the_old_copy_is_kept(tmp_path):
    """ENTSO-E rewriting history is the one case the old file must survive."""
    original = data.normalise(frame("2024-06-01", 24, "h", value=50.0))
    data.save(original, KEY, root=tmp_path)

    revised = original.copy()
    revised.iloc[5, 0] = 999.0                        # one published hour, rewritten
    r = data.save(revised, KEY, root=tmp_path)

    assert r.outcome == "revised"
    assert r.changed == 1
    assert "2024" in r.detail
    assert r.archived is not None and r.archived.exists()
    assert data.load_raw(KEY, tmp_path).iloc[5, 0] == 999.0        # new data is live
    assert pd.read_parquet(r.archived).iloc[5, 0] == 50.0          # old data survives


def test_a_vanished_row_counts_as_a_revision(tmp_path):
    """Data disappearing is as dangerous as data changing, and just as quiet."""
    data.save(data.normalise(frame("2024-06-01", 24, "h")), KEY, root=tmp_path)
    r = data.save(data.normalise(frame("2024-06-01", 20, "h")), KEY, root=tmp_path)

    assert r.outcome == "revised"
    assert r.archived is not None


def test_a_new_column_counts_as_a_revision(tmp_path):
    """Conservative on purpose: an unnecessary archive costs megabytes, a missed one costs results."""
    df = data.normalise(frame("2024-06-01", 24, "h"))
    data.save(df, KEY, root=tmp_path)

    widened = df.copy()
    widened["extra"] = 1.0
    assert data.save(widened, KEY, root=tmp_path).outcome == "revised"


def test_missing_values_in_both_copies_are_not_a_change(tmp_path):
    """A gap is not a revision. NaN never equals NaN, so this needs saying explicitly."""
    df = data.normalise(frame("2024-06-01", 24, "h"))
    df.iloc[3, 0] = float("nan")
    data.save(df, KEY, root=tmp_path)

    assert data.save(df.copy(), KEY, root=tmp_path).outcome == "unchanged"


# ── Finding what the chunked request dropped ──────────────────────────────────
# entsoe-py splits requests longer than a year and strips each block's first
# timestamp, assuming it duplicates the previous block's last.  ENTSO-E returns
# half-open intervals, so it does not, and a real value is deleted.  Seven hours
# went missing from the price series this way before anyone counted.


def test_a_complete_series_has_no_gaps():
    assert data.gap_windows(data.normalise(frame("2024-06-01", 48, "h"))) == []


def test_one_missing_hour_is_found():
    """The exact shape of the entsoe-py boundary defect."""
    df = data.normalise(frame("2024-06-01", 48, "h"))
    holed = df.drop(df.index[10])

    windows = data.gap_windows(holed)
    assert len(windows) == 1
    a, b = windows[0]
    assert a == df.index[9] and b == df.index[11]     # the hole lies strictly between


def test_several_separate_gaps_are_found_separately():
    df = data.normalise(frame("2024-06-01", 72, "h"))
    holed = df.drop(df.index[[10, 30, 50]])
    assert len(data.gap_windows(holed)) == 3


def test_two_gaps_in_a_row_are_both_reported():
    """A gap must not become the new normal, or the one after it goes unnoticed."""
    df = data.normalise(frame("2024-06-01", 48, "h"))
    holed = df.drop(df.index[[10, 12]])               # one surviving hour between two holes
    assert len(data.gap_windows(holed)) == 2


def test_a_wider_gap_is_one_window_not_many():
    df = data.normalise(frame("2024-06-01", 72, "h"))
    holed = df.drop(df.index[20:26])                  # six consecutive hours
    windows = data.gap_windows(holed)
    assert len(windows) == 1
    assert windows[0][1] - windows[0][0] == pd.Timedelta(hours=7)


def test_a_switch_to_finer_resolution_is_not_a_gap():
    """October 2025: hourly becomes quarter-hourly. Smaller steps, not missing data."""
    mixed = data.normalise(pd.concat([
        frame("2025-09-30", 24, "h"),
        frame("2025-10-01", 96, "15min"),
    ]))
    assert data.gap_windows(mixed) == []


def test_too_short_to_judge_reports_nothing():
    assert data.gap_windows(data.normalise(frame("2024-06-01", 2, "h"))) == []


# ── The edges, which the gap check cannot see ─────────────────────────────────

WIN_A = pd.Timestamp("2024-06-01", tz=cfg.TZ_MARKET)
WIN_B = pd.Timestamp("2024-06-03", tz=cfg.TZ_MARKET)


def test_a_series_covering_the_whole_window_has_no_edge_gaps():
    df = data.normalise(frame("2024-06-01", 48, "h"))
    assert data.edge_windows(df, WIN_A, WIN_B) == []


def test_a_series_that_starts_late_is_noticed():
    """Exactly the shape of the load forecast's two absent leading hours."""
    df = data.normalise(frame("2024-06-01 02:00", 46, "h"))
    windows = data.edge_windows(df, WIN_A, WIN_B)
    assert len(windows) == 1
    assert windows[0][1] == df.index.min()


def test_a_series_that_stops_early_is_noticed():
    df = data.normalise(frame("2024-06-01", 40, "h"))
    windows = data.edge_windows(df, WIN_A, WIN_B)
    assert len(windows) == 1
    assert windows[0][0] == df.index.max()


def test_stopping_one_step_short_is_not_an_edge_gap():
    """The request is half-open: the final instant is a boundary, not a period."""
    df = data.normalise(frame("2024-06-01", 48, "h"))          # last hour is 23:00 on the 2nd
    assert data.edge_windows(df, WIN_A, WIN_B) == []


def test_edge_check_respects_the_series_own_step():
    """A quarter-hourly series stops 15 minutes short, not an hour."""
    df = data.normalise(frame("2024-06-01", 192, "15min"))
    assert data.edge_windows(df, WIN_A, WIN_B) == []


class _FakeClient:
    """Stands in for entsoe-py. `fetch` resolves the method name through the catalog,
    so the name here is the contract being relied on, not an implementation detail."""

    def __init__(self, frame):
        self._frame = frame

    def query_day_ahead_prices(self, zone, start=None, end=None):
        idx = self._frame.index
        return self._frame.loc[(idx >= start) & (idx <= end)]


def test_backfill_recovers_a_dropped_value():
    full = data.normalise(frame("2024-06-01", 48, "h", value=1.0))
    holed = full.drop(full.index[10])

    out, n = data.backfill(_FakeClient(full), "day_ahead_price", holed)
    assert n == 1
    assert full.index[10] in out.index
    assert len(out) == 48


def test_backfill_never_overwrites_what_is_already_there():
    """A repair that can rewrite history is the thing the archive exists to prevent."""
    full = data.normalise(frame("2024-06-01", 48, "h", value=1.0))
    holed = full.drop(full.index[10])

    disagrees = full.copy()
    disagrees.iloc[20, 0] = 999.0                    # source now claims a different value

    out, n = data.backfill(_FakeClient(disagrees), "day_ahead_price", holed)
    assert n == 1                                    # the hole, and only the hole
    assert out.loc[full.index[20]].iloc[0] == 1.0    # the value we held is untouched


def test_backfill_recovers_a_late_start():
    """The edge case the interior gap check is blind to, end to end."""
    full = data.normalise(frame("2024-06-01", 48, "h", value=1.0))
    late = full.iloc[2:]                                       # first two hours absent

    out, n = data.backfill(_FakeClient(full), "day_ahead_price", late, WIN_A, WIN_B)
    assert n == 2
    assert out.index.min() == full.index.min()


def test_backfill_on_a_complete_series_does_nothing():
    full = data.normalise(frame("2024-06-01", 48, "h"))
    out, n = data.backfill(_FakeClient(full), "day_ahead_price", full)
    assert n == 0
    assert out.equals(full)


# ── Fingerprints and the manifest ─────────────────────────────────────────────


def test_identical_data_has_an_identical_fingerprint():
    a = data.normalise(frame("2024-06-01", 24, "h"))
    assert data.checksum(a) == data.checksum(a.copy())


def test_one_changed_value_changes_the_fingerprint():
    a = data.normalise(frame("2024-06-01", 24, "h", value=50.0))
    b = a.copy()
    b.iloc[5, 0] = 50.01
    assert data.checksum(a) != data.checksum(b)


def test_manifest_gains_one_line_per_save(tmp_path):
    df = data.normalise(frame("2024-06-01", 24, "h"))
    for _ in range(3):
        data.append_manifest(data.save(df, KEY, root=tmp_path), df, root=tmp_path)

    lines = data.manifest_path(tmp_path).read_text().strip().splitlines()
    assert len(lines) == 4                            # one header, three records
    assert lines[0] == data.MANIFEST_COLUMNS.strip()
    assert all(KEY in line for line in lines[1:])


# ── Reading ───────────────────────────────────────────────────────────────────


def test_loading_before_pulling_says_what_to_run(tmp_path):
    with pytest.raises(FileNotFoundError, match="just pull"):
        data.load_raw(KEY, tmp_path)


def test_load_returns_the_hourly_convention(tmp_path):
    data.save(data.normalise(frame("2024-06-01", 96, "15min")), KEY, root=tmp_path)
    assert len(data.load(KEY, tmp_path)) == 24


def test_path_resolves_through_the_catalog(tmp_path):
    """A typo must fail here rather than quietly caching under a new name."""
    with pytest.raises(KeyError):
        data.path_for("day_ahead_prices", tmp_path)   # plural: not a catalog key


# ── The window ────────────────────────────────────────────────────────────────


def test_pull_window_covers_the_whole_project_history():
    assert str(data.PULL_START.date()) == cfg.HISTORY_START
    last_hour = pd.Timestamp("2025-12-31 22:00", tz="UTC")   # 23:00 Berlin, the final delivery hour
    assert data.pull_end() > last_hour                # exclusive upper bound, past the last hour


@pytest.mark.parametrize("now, end", [
    ("2026-11-03 07:00", "2026-11-05 00:00"),         # an ordinary morning: tomorrow is the 4th
    ("2026-11-03 23:30", "2026-11-05 00:00"),         # late evening: still the same tomorrow
    ("2026-03-28 07:00", "2026-03-30 00:00"),         # tomorrow is the 23-hour day
    ("2026-10-24 07:00", "2026-10-26 00:00"),         # tomorrow is the 25-hour day
])
def test_the_pull_reaches_the_end_of_tomorrow_on_the_berlin_clock(now, end):
    got = data.pull_end(pd.Timestamp(now, tz=cfg.TZ_MARKET).tz_convert("UTC"))   # asked in UTC
    assert got == pd.Timestamp(end, tz=cfg.TZ_MARKET)


# ── The recent pull ───────────────────────────────────────────────────────────
# What the daily run fetches: a fortnight back, or from the cache's end if that is
# earlier.  The three things worth pinning are where it starts, that a hole after a
# pause is filled, and that a value rewritten inside the fortnight is still caught.

NOW = pd.Timestamp("2026-11-03 07:00", tz=cfg.TZ_MARKET)


def test_a_recent_pull_starts_a_fortnight_back_when_the_cache_is_current():
    cached_end = pd.Timestamp("2026-11-02 23:45", tz=cfg.TZ_MARKET)
    assert data.recent_start(cached_end, NOW) == pd.Timestamp("2026-10-20", tz=cfg.TZ_MARKET)


def test_a_recent_pull_starts_where_the_cache_ends_after_a_pause():
    cached_end = pd.Timestamp("2025-12-31 22:45", tz="UTC")       # the cache before stage 5
    assert data.recent_start(cached_end, NOW) == cached_end


class _LoggingClient(_FakeClient):
    """The fake source, noting where each request began."""

    def __init__(self, frame):
        super().__init__(frame)
        self.starts = []

    def query_day_ahead_prices(self, zone, start=None, end=None):
        self.starts.append(start)
        return super().query_day_ahead_prices(zone, start, end)


def _pull_recent(monkeypatch, tmp_path, source: pd.DataFrame, now: pd.Timestamp):
    api = _LoggingClient(source)
    monkeypatch.setattr(data, "client", lambda: api)
    monkeypatch.setattr(data, "_today", lambda now_=None: now.normalize())   # a fixed morning
    [result] = data.pull(["day_ahead_price"], tmp_path, recent=True)
    return result, api


def test_a_recent_pull_fills_the_months_since_the_cache_ended(monkeypatch, tmp_path):
    source = data.normalise(frame("2025-12-01", 24 * 60, "h"))        # to the end of January
    old = source.loc[source.index < pd.Timestamp("2026-01-01", tz=cfg.TZ_MARKET)]
    data.save(old, "day_ahead_price", tmp_path)

    result, api = _pull_recent(monkeypatch, tmp_path, source, pd.Timestamp("2026-01-30", tz=cfg.TZ_MARKET))
    assert result.outcome == "extended"
    assert api.starts[0] == old.index.max()                           # no older year requested
    pd.testing.assert_frame_equal(data.load_raw("day_ahead_price", tmp_path), source, check_freq=False)


def test_a_value_rewritten_inside_the_fortnight_is_still_caught(monkeypatch, tmp_path):
    cached = data.normalise(frame("2026-10-01", 24 * 33, "h", value=1.0))   # to 2 November
    data.save(cached, "day_ahead_price", tmp_path)
    source = cached.copy()
    source.loc[pd.Timestamp("2026-10-28 12:00", tz=cfg.TZ_MARKET)] = 999.0  # ENTSO-E corrects a day

    result, _ = _pull_recent(monkeypatch, tmp_path, source, NOW)
    assert result.outcome == "revised" and result.changed == 1
    assert data.load_raw("day_ahead_price", tmp_path).loc[
        pd.Timestamp("2026-10-28 12:00", tz=cfg.TZ_MARKET)].iloc[0] == 999.0
    [kept] = data.archive_dir(tmp_path).glob("day_ahead_price__*.parquet")   # the old copy survives
    assert (pd.read_parquet(kept).iloc[:, 0] == 1.0).all()


# ── Asking ENTSO-E again after a server error ─────────────────────────────────
# On 16 December 2026 ENTSO-E's gateway answered 599 to a request it had answered
# five seconds before, and a full pull, which makes hundreds, died on the first.  A
# local server answers with a scripted list of codes and counts every request, so
# the tests watch the retries happen instead of reading the settings back.

@pytest.fixture
def server():
    """A local server answering each GET with the next scripted code; the last repeats."""
    script, seen = [], []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            code = script[min(len(seen), len(script) - 1)]
            seen.append(code)
            self.send_response(code)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):               # keep pytest's output clean
            pass

    httpd = http.server.HTTPServer(("127.0.0.1", 0), Handler)   # port 0: any free one
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield SimpleNamespace(url=f"http://127.0.0.1:{httpd.server_port}/api", script=script, seen=seen)
    httpd.shutdown()


def test_a_server_error_is_asked_again(server):
    server.script[:] = [599, 200]
    assert data.session(backoff=0).get(server.url).status_code == 200
    assert server.seen == [599, 200]


def test_after_the_last_retry_the_error_surfaces_as_before(server):
    server.script[:] = [599]
    answer = data.session(backoff=0).get(server.url)    # no RetryError: the library raises as now
    assert answer.status_code == 599
    assert len(server.seen) == 1 + data.RETRIES


def test_a_400_is_not_asked_again(server):
    server.script[:] = [400, 200]                       # ENTSO-E's way of saying "no data here"
    assert data.session(backoff=0).get(server.url).status_code == 400
    assert server.seen == [400]


def test_the_client_talks_through_the_retrying_session(monkeypatch):
    monkeypatch.setenv("ENTSOE_API_KEY", "not-a-real-token")
    adapter = data.client().session.get_adapter("https://web-api.tp.entsoe.eu/api")
    assert adapter.max_retries.total == data.RETRIES
