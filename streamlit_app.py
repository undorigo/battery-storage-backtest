"""The web page: what a day-ahead price forecast is worth to a battery, in money first.

Reads two committed files and nothing else: `reports/page.parquet` (`just page-data`), so a
clean clone and the hosted page show the same numbers the README states, and part 4 reads
`reports/daily.csv`, which the evening run commits.  Nothing
is fitted, planned or settled here: every euro was computed by the code that produced
the record, and a test holds the file to it.

The page tells one story in three parts, for a visitor who has not read the README.
First the money, in euros.  Then what earns it: the order of the hours, not the exact
price, shown across every day.  Then one day to explore, where that can be seen.  A
fourth part shows the same forecast running for real each evening, and its record.
Words follow the plain-language rule: the everyday word first, the term in brackets.
The look lives in two places: colours and fonts in `.streamlit/config.toml`, the frame
(top bar, section labels, cards) in `STYLE` below.

Run it with `just page`.
"""

from __future__ import annotations

from functools import partial

import altair as alt
import pandas as pd
import streamlit as st

from scripts import page_data as PD                     # part 4: what the daily record says
from src import config as cfg

st.set_page_config(page_title="Battery day-ahead backtest", page_icon="🔋", layout="wide")


# ── Names, explanations and colours ───────────────────────────────────────────
# Plain names for the record's run labels, the technical name kept for the full
# table.  Each name a visitor meets carries an explanation behind a "?", because a
# reader who has forgotten what "our forecast" is should not have to scroll back.
# Colour follows the entity, never its rank: our forecast (LEAR) is orange
# everywhere, the three averaged blue, the maximum white and dashed, no forecast
# grey.  Green belongs to the page's frame, never to a series.  Dark only, set in
# .streamlit/config.toml (14 Dec); blue and orange passed the colour-vision check.

NAMES = {
    "ceiling": "The maximum (prices known in advance)",
    "bids strict": "Our forecast, with price limits",
    "average": "Three forecasts averaged, no limits",
    "naive (field)": "No forecast (tomorrow = yesterday)",
    "bids pair": "Our forecast, with price limits, lenient exchange rule",
    "LEAR": "Our forecast, no price limits",
    "straight line": "A plain straight-line model",
    "tree": "A decision-tree model",
}
TECHNICAL = {"ceiling": "perfect-foresight ceiling", "bids strict": "LEAR, loop bids, strict fill",
             "average": "mean of LEAR, tree and line", "naive (field)": "naive benchmark (Lago et al.)",
             "bids pair": "LEAR, loop bids, pair fill", "LEAR": "LEAR, fixed schedule",
             "straight line": "linear regression", "tree": "gradient-boosted trees"}
SHORT = {"ceiling": "The maximum", "bids strict": "Our forecast", "average": "Three forecasts averaged",
         "naive (field)": "No forecast"}

HELP = {
    "ceiling": "The battery planned on the real prices, as if it had known them in advance. "
               "No forecast can do better. Every share on this page is measured against it.",
    "bids strict": "A standard method from electricity-price research (LEAR). Every day it "
                   "learns from the last three years and fits its own straight-line formula for "
                   "each hour of tomorrow. It uses recent prices, the grid operators' forecasts "
                   "of demand, wind and solar for tomorrow, the weekday and public holidays. It "
                   "is sent with price limits: the battery only buys below, and sells above, a "
                   "price set from the forecast's likely range.",
    "average": "Our forecast plus two others, a plain straight-line model and a decision-tree "
               "model, averaged hour by hour. Sent without price limits.",
    "naive (field)": "Assumes tomorrow's prices repeat yesterday's (last week's for Saturday to "
                     "Monday). The standard yardstick in this field.",
}

C = {"ink": "#ffffff", "soft": "#c3c2b7", "muted": "#898781", "average": "#3987e5",
     "lear": "#d95926", "green": "#8fcd79"}

FOCUS = ["ceiling", "bids strict", "average", "naive (field)"]     # the four the story follows
TONE = {"ceiling": C["ink"], "bids strict": C["lear"], "average": C["average"],
        "naive (field)": C["muted"]}
MIN_CEILING = 25.0          # EUR: below this, a day's share of the maximum is noise


# ── The frame ─────────────────────────────────────────────────────────────────
# Streamlit draws the widgets; this block only dresses them, so every number stays
# in an element the tests can read.  Elements are found by Streamlit's test ids
# and by `st-key-…` classes, which a container's `key` adds.  Green marks the frame:
# labels, links, the chosen button.  Motion stops for visitors who ask for less.

STYLE = """<style>
:root { --page:#0a0c10; --surface:#10131a; --ink-2:#a3a9b4; --line:rgba(220,230,255,.09);
        --green:#8fcd79; --lear:#d95926; --avg:#3987e5; --muted:#898781;
        --mono:ui-monospace,"SF Mono","JetBrains Mono",Menlo,Consolas,monospace; }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] { max-width: 1100px; padding-top: 1.4rem; position: relative; }
[data-testid="stMainBlockContainer"]::before {               /* a faint glow and dot grid up top */
  content: ""; position: absolute; inset: 0 0 auto 0; height: 900px; z-index: -1; pointer-events: none;
  background: radial-gradient(640px 320px at 28% 220px, rgba(143,205,121,.07), transparent 70%),
              radial-gradient(rgba(220,230,255,.07) 1px, transparent 1.2px) 0 0 / 22px 22px;
  mask-image: linear-gradient(to bottom, #000 30%, transparent 100%); }
h1 { font-size: clamp(38px, 5.4vw, 58px) !important; line-height: 1.04 !important;
     letter-spacing: -.035em; font-weight: 650 !important; padding-top: 0 !important; }
h2 { letter-spacing: -.025em; font-weight: 620 !important; }
.eyebrow { font: 12px var(--mono); text-transform: uppercase; letter-spacing: .16em; color: var(--green); margin: 0; }
.lede { font-size: 19px; line-height: 1.55; color: var(--ink-2); max-width: 700px; margin: 0; }
.lede strong { color: #fff; font-weight: 550; }
.meta { font: 12.5px var(--mono); color: var(--ink-2); margin: 0; }
.meta span + span::before { content: "·"; margin: 0 10px; color: #5d636e; }

.bar { display: flex; align-items: center; justify-content: space-between; gap: 16px;
       padding: 0 0 16px; border-bottom: 1px solid var(--line); margin-bottom: 40px; }
.brand { display: flex; align-items: center; gap: 10px; color: #fff !important; text-decoration: none !important; }
.brand img { width: 28px; height: 24px; flex: none; }
.brand b { font: 600 13px var(--mono); letter-spacing: .18em; }
.brand span { font: 13px var(--mono); color: var(--ink-2); }
.bar nav { display: flex; gap: 22px; font: 12.5px var(--mono); }
.bar nav a { color: var(--ink-2) !important; text-decoration: none !important; }
.bar nav a:hover { color: #fff !important; }
@media (max-width: 820px) { .bar nav a:not(.gh), .brand span { display: none; } }

.live { display: inline-flex; align-items: center; gap: 9px; font: 12.5px var(--mono); color: #fff !important;
        text-decoration: none !important; border: 1px solid rgba(143,205,121,.35);
        background: rgba(143,205,121,.07); border-radius: 999px; padding: 5px 14px; }
.live:hover { border-color: rgba(143,205,121,.7); }
.live i { width: 7px; height: 7px; border-radius: 50%; background: var(--green); animation: pulse 2.2s infinite; }
@keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(143,205,121,.55); } 70%, 100% { box-shadow: 0 0 0 9px rgba(143,205,121,0); } }

.st-key-readout { border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); padding: 14px 0 6px; }
.st-key-readout [data-testid="stColumn"] + [data-testid="stColumn"] { border-left: 1px solid var(--line); padding-left: 24px; }
.st-key-readout [data-testid="stMetricLabel"] p { font: 12px var(--mono); text-transform: uppercase; letter-spacing: .12em; color: var(--ink-2); }
.st-key-readout [data-testid="stMetricValue"] { font: 500 clamp(34px, 4.4vw, 48px)/1.15 var(--mono); letter-spacing: -.03em; }
.st-key-readout [data-testid="stColumn"]:nth-child(2) [data-testid="stMetricValue"] { color: var(--lear); }
.st-key-readout [data-testid="stColumn"]:nth-child(3) [data-testid="stMetricValue"] { color: var(--muted); }

[class*="st-key-intro-"] { margin-top: 84px; padding-top: 26px; border-top: 1px solid var(--line); }
[class*="st-key-intro-"] [data-testid="stMarkdownContainer"] p { color: var(--ink-2); }
[class*="st-key-intro-"] [data-testid="stMarkdownContainer"] strong { color: #fff; }
[class*="st-key-card-"] { background: var(--surface); border-color: var(--line) !important; border-radius: 12px !important; }
.card-title { font-weight: 600; font-size: 16px; color: #fff; }
.card-sub { font-size: 13.5px; color: var(--ink-2); margin-top: 2px; }

[class*="st-key-intro-"] h2 { padding-top: .4rem !important; }
dl.facts { display: grid; grid-template-columns: repeat(2, 1fr); gap: 22px 44px; margin: 6px 0 0; padding: 0; }
.facts dt { font: 12px var(--mono); text-transform: uppercase; letter-spacing: .12em; color: var(--green); margin-bottom: 4px; }
.facts dd { margin: 0; color: var(--ink-2); line-height: 1.6; }
.chips { display: flex; flex-wrap: wrap; gap: 4px 14px; margin: 8px 0 4px; font: 11.5px var(--mono); }
.chips i { display: inline-block; width: 11px; height: 11px; border-radius: 2px; margin-right: 5px; vertical-align: -1px; }
.st-key-dayout [data-testid="stMetricValue"] { font: 500 28px/1.2 var(--mono); letter-spacing: -.02em; }
.gauge { margin: 34px 0 30px; }
.g-head { display: flex; justify-content: space-between; gap: 12px; font: 12px var(--mono);
          text-transform: uppercase; letter-spacing: .12em; color: var(--ink-2); margin-bottom: 12px; }
.g-head b { color: #fff; font-weight: 500; }
.g-body { display: flex; align-items: center; gap: 5px; }
.g-cell { flex: 1; padding: 5px; border: 1.5px solid rgba(220,230,255,.3); border-radius: 12px; }
.g-nub { width: 8px; height: 24px; border-radius: 0 5px 5px 0; background: rgba(220,230,255,.3); }
.g-track { position: relative; height: 48px; border-radius: 7px; background: rgba(220,230,255,.04); }
.g-track::after {                              /* cut the charge into ten cells */
  content: ""; position: absolute; inset: 0; z-index: 1; pointer-events: none;
  background: repeating-linear-gradient(90deg, transparent 0 calc(10% - 3px), var(--page) calc(10% - 3px) 10%); }
.g-fill { position: absolute; inset: 0 auto 0 0; border-radius: 7px;
          background: linear-gradient(180deg, rgba(255,255,255,.12), transparent 55%), var(--lear); animation: charge 1.8s cubic-bezier(.2,.7,.2,1) .3s both; }
@keyframes charge { from { width: 0; } }
.g-label { position: absolute; left: 14px; top: 50%; transform: translateY(-50%); z-index: 3;
            font: 600 15px var(--mono); color: #fff; white-space: nowrap;
            background: #a4431c; padding: 3px 9px; border-radius: 5px; }
.g-tick { position: absolute; top: -10px; bottom: -10px; border-left: 2px dashed var(--muted); z-index: 3; }
.g-tick i { position: absolute; top: calc(100% + 6px); right: 6px; white-space: nowrap;
            font: normal 12px var(--mono); color: var(--muted); }
ul.limits { list-style: none; padding: 0; margin: 0; }
ul.limits li { display: grid; grid-template-columns: 250px 1fr; gap: 6px 40px; padding: 15px 0;
               border-bottom: 1px solid var(--line); color: var(--ink-2); margin: 0; }
ul.limits li strong { color: #fff; font-weight: 600; }
.foot { margin-top: 90px; padding: 24px 0 40px; border-top: 1px solid var(--line); font-size: 13.5px;
        color: var(--ink-2); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 18px 40px; }
.foot p { margin: 0 0 6px; }
.foot a { color: var(--green); }
@media (max-width: 720px) { .facts, ul.limits li { grid-template-columns: 1fr; } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
</style>"""

SVG = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 28 24'>"   # a battery holding a price curve
       "<rect x='1' y='3.5' width='22.5' height='17' rx='4.5' fill='none' stroke='%238fcd79' "
       "stroke-opacity='.45' stroke-width='1.6'/><rect x='24.6' y='9' width='2.6' height='6' rx='1.2' "
       "fill='%238fcd79' fill-opacity='.45'/><path d='M5 15.6c1.5 0 2-5.4 3.6-5.4s1.6 3.2 3.1 3.2 "
       "1.8-4.8 3.3-4.8 1.8 7 3.5 7' fill='none' stroke='%238fcd79' stroke-width='1.9' "
       "stroke-linecap='round' stroke-linejoin='round'/></svg>")
LOGO = f'<img src="data:image/svg+xml,{SVG}" alt="">'          # st.html strips inline <svg>
REPO = "https://github.com/undorigo/battery-storage-backtest"


def intro(anchor: str, eyebrow: str, title: str, text: str = "") -> None:
    """A part's opening: its label and heading on the left, its first lines on the right."""
    with st.container(key=f"intro-{anchor}"):
        left, right = st.columns([5, 7], gap="large")
        left.html(f'<p class="eyebrow">{eyebrow}</p>')
        left.header(title, anchor=anchor)
        if text:
            right.markdown(text)


def card(key: str, title: str = "", sub: str = ""):
    """A framed panel for one chart, its takeaway as the title."""
    box = st.container(border=True, key=f"card-{key}")
    if title:
        box.markdown(f'<div class="card-title">{title}</div><div class="card-sub">{sub}</div>',
                     unsafe_allow_html=True)
    return box


def draw(where, chart: alt.TopLevelMixin, **kw):
    """Draw a chart on a clear background, so the card it sits in shows through."""
    return where.altair_chart(chart.configure(background="transparent"), width="stretch", **kw)


# ── The data ──────────────────────────────────────────────────────────────────
# Stored in UTC like every series in the project; shown on the Berlin clock, the
# market's.  A delivery day is a Berlin date, so a clock-change day has 23 or 25 rows.

@st.cache_data
def load() -> pd.DataFrame:
    page = pd.read_parquet(cfg.PAGE_DATA)
    local = page.index.tz_convert(cfg.TZ_MARKET)
    page["day"] = local.tz_localize(None).normalize()           # the delivery day, Berlin
    page["clock"] = local.strftime("%H:%M")
    return page


@st.cache_data
def days(page: pd.DataFrame) -> pd.DataFrame:
    """One row per delivery day: euros per run, and how the average forecast did."""
    per_day = page.filter(like="earned:").groupby(page.day).sum()
    per_day.columns = per_day.columns.str.removeprefix("earned:")
    miss = (page["forecast:average"] - page.price).abs()
    per_day["miss"] = miss.groupby(page.day).mean()             # EUR/MWh, hour by hour
    per_day["order"] = page.groupby("day")[["forecast:average", "price"]].apply(
        lambda d: d["forecast:average"].corr(d.price, method="spearman"))   # hours ranked alike?
    per_day["share"] = per_day.average / per_day.ceiling
    per_day["split"] = page.split.groupby(page.day).first()
    return per_day


page = load()
daily = days(page)


def per_year(split: str) -> pd.Series:
    """Euros a year per run, over one period."""
    period = daily.loc[daily.split == split]
    return period[list(NAMES)].sum() / period.index.year.nunique()


def one_day(day: pd.Timestamp) -> pd.DataFrame:
    """One delivery day's hours.  A 25-hour day repeats 02:00; the second gets a mark."""
    hours = page.loc[page.day == day].copy()
    hours["slot"] = hours.clock.where(~hours.clock.duplicated(), hours.clock + "′")
    return hours


def eur(x: float) -> str:
    return f"{x:,.0f} €"


def hundreds(x: float) -> str:
    return f"{round(x, -2):,.0f} €"                             # for prose: "about 60,400 €"


def date_text(day: pd.Timestamp, short: bool = False) -> str:
    return f"{day.day} {day.strftime('%b %Y' if short else '%B %Y')}"   # "9 July 2024", no zero


# ── One day's charts ──────────────────────────────────────────────────────────
# Part 2's example days and Part 3's chosen day are drawn the same way, so a
# reader learns the picture once: prices above, the battery's hours below, on one
# clock.  Two charts, never one chart with two scales.  Heights leave room for
# title and legend, which Streamlit counts inside the height.

Y_AXIS = dict(minExtent=56, maxExtent=56)                       # same width, so the clocks line up
PLAN_KINDS = ["Best plan (prices known)", "Plan on the three forecasts averaged"]


def hour_axis(hours: pd.DataFrame) -> alt.X:
    return alt.X("slot:N", sort=list(hours.slot), title=None,
                 axis=alt.Axis(labelAngle=0, labelOverlap=True))


def trades(hours: pd.DataFrame, run: str) -> tuple[set, set]:
    """The hours a plan buys (charges) in, and the hours it sells in."""
    net = hours[f"net:{run}"]
    return set(hours.slot[net < -1e-6]), set(hours.slot[net > 1e-6])


def battery(hours: pd.DataFrame, shown: dict[str, tuple[str, str]] | None = None) -> alt.Chart:
    """The best plan's hours beside the forecast plan's: up sells, down buys.

    `shown` maps a `net:` column to its name and colour; part 4 passes the plan sent."""
    shown = shown or {"net:ceiling": (PLAN_KINDS[0], C["soft"]),
                      "net:average": (PLAN_KINDS[1], C["average"])}
    kinds = [name for name, _ in shown.values()]
    plans = hours.melt(id_vars="slot", value_vars=list(shown), var_name="plan", value_name="mw")
    plans["plan"] = plans.plan.map({column: name for column, (name, _) in shown.items()})
    return alt.Chart(plans).mark_bar(cornerRadius=2).encode(
        x=hour_axis(hours), xOffset=alt.XOffset("plan:N", sort=kinds),
        y=alt.Y("mw:Q", title="MW · sell ↑ buy ↓", scale=alt.Scale(domain=[-1.1, 1.1]),
                axis=alt.Axis(**Y_AXIS)),
        color=alt.Color("plan:N", sort=kinds, title=None,
                        legend=alt.Legend(orient="top", direction="vertical", labelLimit=320),
                        scale=alt.Scale(domain=kinds, range=[colour for _, colour in shown.values()])),
        tooltip=[alt.Tooltip("slot:N", title="hour"), alt.Tooltip("plan:N", title=" "),
                 alt.Tooltip("mw:Q", title="MW", format=".2f")]
    ).properties(height=260)


# ── Opening ───────────────────────────────────────────────────────────────────
# The top bar names the project and links every part.  Then the question, the
# answer in euros, and the three numbers it rests on, always the test years: that
# is where the main number was fixed.  The live run gets a link here, because a
# visitor coming back each day wants tomorrow, which sits in part 4.

record = PD.read_daily()                                        # part 4's record, read once
now = PD.berlin_now()
trial = PD.trial_days(record, now)
test = per_year("test")
kept = test / test.ceiling

st.html(STYLE)
st.html(f'<header class="bar"><a class="brand" href="#top" aria-label="To the top">{LOGO}'
        '<b>BATTERY BACKTEST</b><span>/ day-ahead · DE-LU</span></a>'
        '<nav aria-label="Parts"><a href="#method">Method</a><a href="#money">Money</a>'
        '<a href="#order">Order</a><a href="#explore">Explore</a><a href="#daily">Live</a>'
        f'<a href="#limits">Limits</a><a class="gh" href="{REPO}">GitHub ↗</a></nav></header>')
st.html('<p class="eyebrow">Germany · day-ahead auction · tested on 2024–25</p>')
st.title("What is a price forecast worth to a battery?", anchor="top")
st.html(
    '<p class="lede">A battery earns money by buying electricity when it is cheap and selling it '
    'when it is dear. In Germany it must fix tomorrow\'s plan <strong>by noon today</strong>, '
    "before tomorrow's prices are known. So it needs a forecast. We forecast the prices, plan the "
    'battery on the forecast, and pay it at the prices that really happened.</p>')
st.html('<p class="meta"><span>1 MW battery, 2 hours</span><span>a fifth of the energy lost '
        'in and out</span><span>wear charged on every use</span><span>money before fees and '
        'taxes</span></p>')
st.html(f'<a class="live" href="#daily"><i></i>Live since {date_text(trial.index.min(), short=True)} · '
        "tomorrow's forecast, every evening →</a>")

st.markdown(
    f"**Over 2024 and 2025, our forecast earned the battery about {hundreds(test['bids strict'])} "
    f"a year.** That is {kept['bids strict']:.0%} of the most it could have earned: "
    f"{hundreds(test.ceiling)} a year if it had known every price in advance. We call that "
    f"**the maximum**. No forecast can reach it. With no forecast at all, assuming tomorrow's "
    f"prices repeat yesterday's, the battery would have earned {hundreds(test['naive (field)'])}.")

with st.container(key="readout"):
    tiles = st.columns(3)
    for col, key, note in zip(tiles, ["ceiling", "bids strict", "naive (field)"],
                              ["a year, prices known in advance",
                               f"a year · {kept['bids strict']:.1%} of the maximum",
                               f"a year · {kept['naive (field)']:.1%} of the maximum"]):
        col.metric(SHORT[key], eur(test[key]), help=HELP[key])
        col.caption(note)

# The same share drawn as a battery's charge: full is the maximum.  It fills from
# empty, as a bar starts at zero, so 90 % looks like 90 %.  The tick marks where no
# forecast lands, the yardstick a forecast has to beat.

ours, naive = kept["bids strict"], kept["naive (field)"]
st.html(
    f'<div class="gauge" role="img" aria-label="Our forecast kept {ours:.1%} of the maximum; '
    f'with no forecast, {naive:.1%}."><div class="g-head"><span>Our forecast kept, 2024–25</span>'
    f'<span>full = <b>the maximum</b>, {eur(test.ceiling)} a year</span></div>'
    f'<div class="g-body"><div class="g-cell"><div class="g-track">'
    f'<div class="g-fill" style="width:{ours:.2%}"></div><b class="g-label">Our forecast · {ours:.1%}</b>'
    f'<span class="g-tick" style="left:{naive:.2%}"><i>No forecast · {naive:.1%}</i></span>'
    f'</div></div><div class="g-nub"></div></div></div>')


# ── Method ────────────────────────────────────────────────────────────────────
# Open, not folded: a reader comparing "our forecast" with "three averaged" needs
# to know what each is before the bars below mean anything.

intro("method", "Method", "How it works",
      "Each way below plans the same battery on the same days, from a forecast made as if at "
      "noon the day before. Every plan is then paid at the prices that really happened.")
st.html(
    '<dl class="facts">'
    "<div><dt>Our forecast</dt><dd>A standard method from electricity-price research (<em>LEAR</em>). "
    "Every day it learns from the last three years and fits its own straight-line formula for each "
    "hour of tomorrow. It looks at recent prices, the grid operators' forecasts of demand, wind and "
    "solar for tomorrow, the weekday and public holidays. It leaves out inputs that do not help, and "
    "softens extreme price spikes so a few wild hours cannot steer it.</dd></div>"
    "<div><dt>With price limits</dt><dd>The battery only buys below, and only sells above, a price "
    "set from the range the forecast expects. Limits stop some losing trades, but also some good "
    "ones.</dd></div>"
    "<div><dt>Three forecasts averaged</dt><dd>Adds two other models, a plain straight-line model and "
    "a decision-tree model (<em>gradient boosting</em>), and averages the three hour by hour. Each "
    "misses in partly different hours. Together they ranked the hours of a day better than our "
    "forecast alone on about two days in three.</dd></div>"
    "<div><dt>Almost no hindsight</dt><dd>Every forecast uses prices, demand forecasts and the "
    "calendar as published before noon the day before. One input arrives later: our data source "
    "publishes tomorrow's wind and solar forecast at about 18:00, after the auction has closed. The "
    "grid operators make it in the morning, though, and traders buy one like it before noon."
    "</dd></div></dl>")


# ── Part 1: the money ─────────────────────────────────────────────────────────
# Euros first, because a share means nothing until the reader knows what it is a
# share of.  The second number gets its own box, so the reason for it is read,
# not hovered over.

intro("money", "1 · The money", "How much of the maximum each way kept",
      "We built and tuned the forecasts on the years up to 2023. 2024 and 2025 were kept aside "
      "and used once, as the final test. Switch to 2023 to see the year the choices were made on.")

PERIODS = {"2024–25: the test years": "test", "2023: the practice year": "valid"}
label = st.segmented_control("Look closer at", list(PERIODS), default=list(PERIODS)[0])
label = label or list(PERIODS)[0]                               # a second click clears it
split = PERIODS[label]
period = daily.loc[daily.split == split]
yearly = per_year(split)

# Chart 1: three ways as a share of the maximum.  Bars start at zero, so the
# differences look as large as they are.  The other ways sit in a table below,
# technical names beside the plain ones.

three = [k for k in FOCUS if k != "ceiling"]
best = max(three, key=lambda k: yearly[k])                      # the takeaway names the leader
shares = card("shares", f"{SHORT[best]} kept the most: {yearly[best] / yearly.ceiling:.1%}",
              f"Share of the maximum, {label.split(':')[0]}. Each bar is one way of planning the "
              "battery; the longer, the more it earned.")
bars = pd.DataFrame({"key": three, "way": [NAMES[k] for k in three],
                     "share": [yearly[k] / yearly.ceiling for k in three],
                     "euros": [yearly[k] for k in three]})
bar = alt.Chart(bars).encode(
    y=alt.Y("way:N", sort=[NAMES[k] for k in three], title=None,
            axis=alt.Axis(labelLimit=260)),
    x=alt.X("share:Q", title="share of the maximum", axis=alt.Axis(format="%"),
            scale=alt.Scale(domain=[0, 1])),
    tooltip=[alt.Tooltip("way:N", title="way"), alt.Tooltip("share:Q", format=".1%"),
             alt.Tooltip("euros:Q", title="€ a year", format=",.0f")])
chart1 = alt.layer(
    bar.mark_bar(cornerRadiusEnd=4, height=22).encode(
        color=alt.Color("key:N", legend=None, scale=alt.Scale(
            domain=three, range=[TONE[k] for k in three]))),
    bar.mark_text(align="right", dx=-8, color="white", fontWeight="bold").encode(
        text=alt.Text("share:Q", format=".1%")),
).properties(height=150)
draw(shares, chart1)
with shares.expander("All eight ways we tried, with their technical names"):
    table = pd.DataFrame({"Way": [NAMES[k] for k in NAMES],
                          "€ a year": [eur(yearly[k]) for k in NAMES],
                          "Share of the maximum": [f"{yearly[k] / yearly.ceiling:.1%}" for k in NAMES],
                          "Technical name": [TECHNICAL[k] for k in NAMES]})
    st.dataframe(table, hide_index=True, width="stretch")

with card("why"):
    st.markdown(f"**Why {kept['bids strict']:.0%} and not {kept['average']:.0%}?**")
    st.markdown(
        "We later found a way to earn more: average three different forecasts, and send "
        f"the plan without price limits. On the same two years it kept {kept['average']:.1%}. "
        "But we found it **after** seeing those years' results. A method picked after seeing "
        "the results usually looks better than it will do later. So the main number stays "
        "the one we fixed **before** looking. From now on the daily run uses the better way, "
        "and that will test it on new days.")

# Chart 2: the euros adding up.  The dashed line is the maximum; the space below it
# is money left on the table, and the month that left most is named, with its prices.

lost = (period.ceiling - period.average).groupby(period.index.to_period("M")).sum()
worst = lost.idxmax()
prices_all = page.loc[page.split == split, "price"]
month = page.loc[(page.split == split) & (page.day.dt.to_period("M") == worst), "price"]
adding = card(
    "adding", "Money adding up, day by day",
    f"The dashed line is the maximum. The space between it and a coloured line is money that way "
    f"left on the table. The three forecasts averaged left most in <b>{worst.strftime('%B %Y')}</b> "
    f"({lost.max():,.0f} €). Prices that month averaged {month.mean():.0f} € per MWh, against "
    f"{prices_all.mean():.0f} over the whole period.")

# The lines are named where they end, so no legend.  Hovering reads one day across
# all four: a column of invisible one-day strips catches the pointer anywhere in
# the plot, and its tooltip carries every total and the gap to the maximum.

wide = period[FOCUS].cumsum()
running = wide.reset_index().melt("day", var_name="key", value_name="euros")
running["way"] = running.key.map(SHORT)
order = [SHORT[k] for k in FOCUS]
colours = alt.Scale(domain=order, range=[TONE[k] for k in FOCUS])
lines = alt.Chart(running).encode(
    x=alt.X("day:T", title=None),
    y=alt.Y("euros:Q", title="earned so far, €", axis=alt.Axis(format=",.0f")),
    color=alt.Color("way:N", sort=order, legend=None, scale=colours),
    strokeDash=alt.StrokeDash("way:N", sort=order, legend=None,
                              scale=alt.Scale(domain=order, range=[[6, 4], [1, 0], [1, 0], [1, 0]])))
strips = wide.rename(columns=SHORT).assign(                     # one row per day, all four ways
    gap=wide.ceiling - wide.average,
    until=wide.index.to_series().shift(-1).fillna(wide.index[-1])).reset_index()   # not past the data
hover = alt.selection_point(fields=["day"], on="pointerover", empty=False, clear="pointerout")
chart2 = alt.layer(
    alt.Chart(strips).mark_rule(color=C["soft"], strokeDash=[2, 3]).encode(
        x="day:T", opacity=alt.condition(hover, alt.value(0.7), alt.value(0))),
    lines.mark_line(strokeWidth=2),
    lines.mark_point(size=55, filled=True).encode(
        opacity=alt.condition(hover, alt.value(1), alt.value(0))),
    alt.Chart(running.loc[running.day == running.day.max()]).mark_text(align="left", dx=6).encode(
        x="day:T", y="euros:Q", text="way:N",
        color=alt.Color("way:N", sort=order, legend=None, scale=colours)),
    alt.Chart(strips).mark_rect(opacity=0).encode(               # the hover catchers
        x="day:T", x2="until:T", y=alt.datum(0), y2=alt.datum(float(wide.ceiling.iloc[-1])),
        tooltip=[alt.Tooltip("day:T", title="earned up to", format="%d %b %Y"),
                 *[alt.Tooltip(f"{SHORT[k]}:Q", title=f"{SHORT[k]}, €", format=",.0f") for k in FOCUS],
                 alt.Tooltip("gap:Q", title="averaged left behind, €", format=",.0f")]
    ).add_params(hover),
).properties(height=380, padding={"left": 5, "top": 5, "bottom": 5, "right": 150})
draw(adding, chart2)


# ── Part 2: what earns the money ──────────────────────────────────────────────
# The project's main finding, told concrete first: one day far off on price that
# kept nearly everything, one close day that did not, then four numbers that show
# it holds on every day.  Halves, not quarters: a two-by-two can be read without a
# chart.  The days are found by rule, so they stay true if the file is rebuilt.

intro("order", "2 · What earns the money", "The order of the hours, not the price",
      "**Getting the order of the hours right earns the money. Getting the price right barely "
      "matters.** The battery buys in a day's cheapest hours and sells in its dearest. So a "
      "forecast only has to say *which* hours those are, not how high the prices will be. Two "
      "real days show it. White is the real price, blue the forecast.")

sized = period.loc[period.ceiling >= MIN_CEILING].copy()

# Two real days, chosen by rule: a large miss with the order right, and a small miss
# with the order less right.  Only days worth at least 100 EUR, so neither is a day
# with nothing to earn.

worth = sized.loc[sized.ceiling >= 100]
big = worth.loc[(worth.share >= 0.99) & (worth.order >= worth.order.quantile(0.75))].miss.idxmax()
small_pool = worth.loc[(worth.miss <= worth.miss.quantile(0.25))
                       & (worth.order <= worth.order.quantile(0.25))]
small = (small_pool if len(small_pool) else worth.loc[worth.miss <= worth.miss.median()]).share.idxmin()


def prices(hours: pd.DataFrame) -> alt.Chart:
    """Real price and the three averaged, no legend: the sentence above names them."""
    curves = hours.melt(id_vars="slot", value_vars=["price", "forecast:average"],
                        var_name="what", value_name="eur")
    curves["what"] = curves.what.map({"price": "Real price", "forecast:average": "Forecast"})
    return alt.Chart(curves).mark_line(point=alt.OverlayMarkDef(size=14)).encode(
        x=hour_axis(hours), y=alt.Y("eur:Q", title="€ per MWh", axis=alt.Axis(**Y_AXIS)),
        color=alt.Color("what:N", legend=None, scale=alt.Scale(
            domain=["Real price", "Forecast"], range=[C["ink"], C["average"]])),
        tooltip=[alt.Tooltip("slot:N", title="hour"), alt.Tooltip("what:N", title=" "),
                 alt.Tooltip("eur:Q", title="€ per MWh", format=".1f")],
    ).properties(height=200)


def same_hours(hours: pd.DataFrame) -> str:
    """'9 of the 10 hours': where the forecast's plan traded as the best plan did."""
    (best_buy, best_sell), (buy, sell) = trades(hours, "ceiling"), trades(hours, "average")
    return f"{len(best_buy & buy) + len(best_sell & sell)} of the {len(best_buy | best_sell)} hours"


for day, title, text in [
        (big, f"{date_text(big)}: off by {sized.miss[big]:.0f} € per MWh, and still kept "
              f"{sized.share[big]:.0%}.",
         f"Off by more than on {int((sized.miss < sized.miss[big]).mean() * 100)} days in 100. "
         f"But the cheap and dear hours were in the right places: the battery bought and sold "
         f"in {same_hours(one_day(big))} the best plan used."),
        (small, f"{date_text(small)}: off by only {sized.miss[small]:.0f} € per MWh, and kept "
                f"{sized.share[small]:.0%}.",
         f"Close on the prices, but the cheap and dear hours less in the right places: the "
         f"battery bought and sold in {same_hours(one_day(small))} the best plan used.")]:
    with card(f"example-{day:%Y%m%d}", title, text):
        draw(st, prices(one_day(day)))
        draw(st, battery(one_day(day)))

# The two-by-two: every day split in half twice, by the median of each measure.  The
# euros are stated beside the shares, because days far off had more to earn and so
# left more euros behind; a careful reader would otherwise find that first.

off = sized.miss > sized.miss.median()
ordered = sized.order > sized.order.median()
grid = sized.share.groupby([ordered, off]).median().unstack()     # rows: order; columns: miss
left_behind = (sized.ceiling - sized.average).groupby(off).sum() / period.index.year.nunique()
cut = sized.miss.median()
halves = card("halves", "It holds on every day",
              f"We split the days of {label.split(':')[0]} in half twice: once by how far off the "
              "prices were, once by how well the hours were put in order. Each number is what a "
              "typical day kept of the maximum.")
halves.markdown(
    f"| | Prices off by less than {cut:.0f} € | Prices off by more than {cut:.0f} € |\n"
    f"|---|---|---|\n"
    f"| **Hours in the right order** (the better half of days) | **{grid.loc[True, False]:.0%}** "
    f"| **{grid.loc[True, True]:.0%}** |\n"
    f"| **Hours less in order** (the worse half) | **{grid.loc[False, False]:.0%}** "
    f"| **{grid.loc[False, True]:.0%}** |")
halves.markdown(f"Across a row, the share hardly moves. Down a column, it drops. In euros, days far "
                f"off did leave more behind: about {hundreds(left_behind[True])} a year against "
                f"{hundreds(left_behind[False])}. Those were days of high prices, with more to earn.")
halves.caption("Forecast: the three averaged, the way the daily run uses them. How far off: the "
           "average gap between forecast and real price over the day's hours, in € per MWh. In "
           "order: how closely the forecast's order of the hours, cheapest to dearest, matched "
           "the real one (*rank correlation*). Typical day: the middle one (*median*). Left out: "
           f"{len(period) - len(sized)} days when even the maximum was under {MIN_CEILING:.0f} €, "
           "where a share means little. Both days are under *Explore a day* below.")

with halves.expander("Show every day as a dot"):
    every = sized.reset_index()[["day", "miss", "share", "average", "ceiling"]]
    draw(st, alt.Chart(every).mark_circle(size=34, opacity=0.45, color=C["average"]).encode(
        x=alt.X("miss:Q", title="How far off the forecast was (€ per MWh)"),
        y=alt.Y("share:Q", title="money kept that day", axis=alt.Axis(format="%"),
                scale=alt.Scale(domainMax=1.02, nice=False)),
        tooltip=[alt.Tooltip("day:T", format="%d %b %Y"),
                 alt.Tooltip("miss:Q", title="off by, €/MWh", format=".1f"),
                 alt.Tooltip("share:Q", title="kept", format=".1%"),
                 alt.Tooltip("average:Q", title="earned, €", format=",.0f"),
                 alt.Tooltip("ceiling:Q", title="the maximum, €", format=",.0f")]
    ).properties(height=320))
    st.caption("Below zero: on a few days the plan lost money. It bought in hours it expected "
               "to be cheap, and they were not.")


# ── Part 3: explore a day ─────────────────────────────────────────────────────
# The playground.  The chosen day lives in session state, so the calendar, the
# examples and the arrows can all set it; a day outside the chosen period is reset
# to an ordinary one, because the date box refuses a value outside its range.

intro("explore", "3 · Explore a day", "Any day, its plan against the best plan",
      "Pick a day. Compare the hours the battery bought and sold in with the hours it should "
      "have. The calendar shows where the money was lost: click any square to open that day.")

prices = page.loc[page.split == split]
EXAMPLES = {
    "An ordinary day": (sized.share - sized.share.median()).abs().idxmin(),
    "Big miss, order right": big,
    "Small miss, order less right": small,
    "Its costliest day": (period.ceiling - period.average).idxmax(),
    "Prices below zero": prices.day[prices.price.idxmin()],
}
first, last = period.index.min().date(), period.index.max().date()
if not first <= st.session_state.get("day", first - pd.Timedelta(days=1)) <= last:
    st.session_state.day = EXAMPLES["An ordinary day"].date()


def start_from(examples: dict) -> None:
    if st.session_state.start:
        st.session_state.day = examples[st.session_state.start].date()


def step(by: int) -> None:
    """One day back or on, never past the period's ends."""
    st.session_state.day = min(max(st.session_state.day + pd.Timedelta(days=by).to_pytimedelta(),
                                   first), last)
    st.session_state.start = None                               # the pill no longer names the day


def open_clicked(key: str) -> None:
    """A square clicked in the calendar opens its day."""
    clicked = st.session_state[key]["selection"].get("pick", [])
    if clicked:
        st.session_state.day = pd.Timestamp(clicked[0]["date"]).date()
        st.session_state.start = None


# The calendar: one square per delivery day, a gap row between years, Monday on
# top.  Drawn on plain number axes rather than dates, so the layout is the page's
# own.  Lighter means more euros left on the table by the three averaged, the
# plan the day below shows; the steps cut the days roughly into quarters, and the
# lightest is the tail.  The day on show is ringed in green, the frame's colour.

STEPS = [2, 5, 15, 40]                                          # € left on the table that day
BLUES = ["#15233a", "#1b3a66", "#245a9e", "#3a86dc", "#a6ccff"]
KEYS = ["under 2 €", "2 to 5", "5 to 15", "15 to 40", "40 € or more"]


def calendar(days: pd.DataFrame, chosen: pd.Timestamp) -> alt.LayerChart:
    when = days.index
    first_year = when.year.min()
    cells = pd.DataFrame({
        "date": when.strftime("%Y-%m-%d"), "label": [f"{d:%a} {d.day} {d:%b %Y}" for d in when],
        "left": (days.ceiling - days.average).to_numpy(), "earned": days.average.to_numpy(),
        "most": days.ceiling.to_numpy(),
        "col": (when.dayofyear - 1 + pd.to_datetime(when.year.astype(str) + "-01-01").weekday) // 7,
        "row": when.weekday + 8 * (when.year - first_year)})       # 8: seven days and a gap
    cells["step"] = pd.cut(cells.left, [-1, *STEPS, float("inf")], labels=KEYS, right=False).astype(str)
    cells["col2"], cells["row2"] = cells.col + 0.84, cells.row + 0.84
    rows = 8 * when.year.nunique() - 1
    x = alt.X("col:Q", axis=None, scale=alt.Scale(domain=[-2.4, 54]))
    y = alt.Y("row:Q", axis=None, scale=alt.Scale(domain=[-1.4, rows], reverse=True))
    months = cells.loc[when.day == 1].assign(row=lambda c: 8 * (c.date.str[:4].astype(int) - first_year) - .55,
                                             text=lambda c: pd.to_datetime(c.date).dt.strftime("%b"))
    years = pd.DataFrame({"col": -2.3, "row": [8 * i + 3.4 for i in range(when.year.nunique())],
                          "text": [str(first_year + i) for i in range(when.year.nunique())]})
    pick = alt.selection_point(name="pick", fields=["date"], on="click")
    squares = alt.Chart(cells).mark_rect(cornerRadius=2, cursor="pointer").encode(
        x=x, x2="col2", y=y, y2="row2",
        color=alt.Color("step:N", legend=None, scale=alt.Scale(domain=KEYS, range=BLUES)),
        tooltip=[alt.Tooltip("label:N", title="day"),
                 alt.Tooltip("left:Q", title="left on the table, €", format=",.0f"),
                 alt.Tooltip("earned:Q", title="three averaged earned, €", format=",.0f"),
                 alt.Tooltip("most:Q", title="the maximum, €", format=",.0f")]).add_params(pick)
    ring = alt.Chart(cells.loc[cells.date == chosen.strftime("%Y-%m-%d")]).mark_rect(
        fill=None, stroke=C["green"], strokeWidth=2, cornerRadius=2).encode(x=x, x2="col2", y=y, y2="row2")
    labels = alt.Chart(pd.concat([months, years])).mark_text(
        align="left", baseline="middle", fontSize=11, color="#a3a9b4").encode(x=x, y=y, text="text:N")
    return alt.layer(squares, ring, labels).properties(height=rows * 18 + 30)


chips = "".join(f'<span><i style="background:{c}"></i>{k}</span>' for c, k in zip(BLUES, KEYS))
with card("calendar", f"Every day of {label.split(':')[0]}: what the three averaged left on the table",
          f'Lighter: more euros lost against the maximum. Click a day to open it below. '
          f'<span class="chips">{chips}</span>'):
    where = f"calendar-{split}-{st.session_state.day}"           # new each day, so a square clicks again
    draw(st, calendar(period, pd.Timestamp(st.session_state.day)), key=where,
         on_select=partial(open_clicked, where), selection_mode="pick")

st.segmented_control("Start from", list(EXAMPLES), key="start", on_change=start_from,
                     args=(EXAMPLES,))
with st.container(horizontal=True, vertical_alignment="bottom", key="stepper"):
    day = pd.Timestamp(st.date_input("or pick any day", min_value=first, max_value=last,
                                     key="day", format="DD.MM.YYYY", width=220))
    st.button("←", on_click=step, args=(-1,), disabled=day.date() == first, help="The day before")
    st.button("→", on_click=step, args=(1,), disabled=day.date() == last, help="The day after")

one = one_day(day)
row = daily.loc[day]
explored = st.container(border=True, key="card-day")             # the day, in one frame

(best_buy, best_sell), (buy, sell) = trades(one, "ceiling"), trades(one, "average")
same_buy, same_sell = len(best_buy & buy), len(best_sell & sell)
kept_text = (f"kept **{row.share:.0%}** of the maximum" if row.ceiling >= MIN_CEILING
             else f"earned {eur(row.average)} of a maximum of {eur(row.ceiling)}")
explored.markdown(f"On **{day.strftime('%A')} {date_text(day)}** the three forecasts averaged were "
                  f"off by **{row.miss:.0f} € per MWh** on average and {kept_text}. The battery "
                  f"bought in {same_buy} of the {len(best_buy)} hours the best plan bought in, and "
                  f"sold in {same_sell} of its {len(best_sell)}.")

with explored.container(key="dayout"):
    for col, key in zip(st.columns(4), ["ceiling", "average", "bids strict", "naive (field)"]):
        col.metric(SHORT[key], eur(row[key]), help=HELP[key])
        if key != "ceiling" and row.ceiling >= MIN_CEILING:
            col.caption(f"{row[key] / row.ceiling:.0%} of the maximum")

# The day drawn as Part 2's days are, with one switch: our forecast and its range.
# The range is our forecast's (LEAR's), so it is only drawn beside its own line.

x = hour_axis(one)
extra = explored.toggle("Also show our forecast and the range it expects prices to fall in",
                        help=HELP["bids strict"])
shown = ["price", "forecast:average"] + (["forecast:LEAR"] if extra else [])
kinds = {"price": "Real price", "forecast:average": "Three forecasts averaged",
         "forecast:LEAR": "Our forecast"}
curves = one.melt(id_vars="slot", value_vars=shown, var_name="what", value_name="eur")
curves["what"] = curves.what.map(kinds)
order = [kinds[k] for k in shown]
price_lines = alt.Chart(curves).mark_line(point=alt.OverlayMarkDef(size=20)).encode(
    x=x, y=alt.Y("eur:Q", title="€ per MWh", axis=alt.Axis(**Y_AXIS)),
    color=alt.Color("what:N", sort=order, title=None,
                    legend=alt.Legend(orient="top", labelLimit=320),    # names stay whole
                    scale=alt.Scale(domain=order,
                                    range=[C["ink"], C["average"], C["lear"]][:len(order)])),
    tooltip=[alt.Tooltip("slot:N", title="hour"), alt.Tooltip("what:N", title=" "),
             alt.Tooltip("eur:Q", title="€ per MWh", format=".1f")])
layers = [price_lines]
if extra:
    layers.insert(0, alt.Chart(one).mark_area(opacity=0.18, color=C["lear"]).encode(
        x=x, y=alt.Y("p10:Q", title="€ per MWh", axis=alt.Axis(**Y_AXIS)), y2="p90:Q",
        tooltip=[alt.Tooltip("slot:N", title="hour"),
                 alt.Tooltip("p10:Q", title="range from", format=".1f"),
                 alt.Tooltip("p90:Q", title="to", format=".1f")]))
explored.markdown("**Prices.**" + (" Shaded: the range our forecast expects 8 prices in 10 to fall "
                                   "in." if extra else ""))
draw(explored, alt.layer(*layers).properties(height=320))

explored.markdown("**The battery's hours.** Bars above the line: the battery sells. Below: it buys "
                  "(charges). Where the two colours sit in the same hours, the forecast got the "
                  "order right.")
draw(explored, battery(one))


# ── Part 4: running it every day ──────────────────────────────────────────────
# The page forecasts nothing here either: it shows what the evening run committed to
# `reports/daily.csv`, read fresh on every visit because the file changes each evening.
# The takeaway first, then the note on free data the user asked to sit above the chart,
# then the record as a strip to click, then one day, never an empty chart: a clicked
# day, else tomorrow if planned, else the newest plan, with the reason there is no
# forecast.  `PD.shown` decides the unclicked day, so a test can set the clock.

kind, shown_day = PD.shown(record, now)                          # record, now, trial: see Opening

paid = trial.loc[trial.ceiling.notna()]
on_rule = (trial.plan == "simple rule").sum()
no_plan = (trial.plan == "").sum()
intro("daily", "4 · Live", "Running it every day",
      f"**Since {date_text(trial.index.min())} the forecast runs for real, each evening for the next "
      f"day.** On the {len(paid)} days paid so far, the plans sent earned {eur(paid.earned.sum())} of "
      f"a possible {eur(paid.ceiling.sum())} ({paid.earned.sum() / paid.ceiling.sum():.0%}). "
      f"{on_rule} days ran on a simple rule because data was missing, and {no_plan} had no plan at "
      f"all. The record below says why.")

with card("free"):
    st.markdown(
        "This project uses only free data. The free wind and solar forecast for tomorrow appears "
        "at 18:00, so this forecast is made in the evening, after the noon auction has already set "
        "tomorrow's prices. A real trader buys weather and generation forecasts and bids before "
        "noon. This page tests the forecasting method, not a trading desk.")


def day_name(day: pd.Timestamp) -> str:
    return f"{day.strftime('%A')} {day.day} {day.strftime('%B')}"    # "Wednesday 9 December"


def trial_hours(day: pd.Timestamp) -> pd.DataFrame:
    """One trial day's rows on the Berlin clock; a repeated 02:00 gets a mark, as above."""
    hours = record.loc[pd.to_datetime(record.day) == day].copy()
    clock = hours.hour.dt.tz_convert(cfg.TZ_MARKET).dt.strftime("%H:%M")
    hours["slot"] = clock.where(~clock.duplicated(), clock + "′")
    return hours


# The record as a strip, one column per trial day: the maximum as a dashed outline,
# what the plan earned filled inside it, in the colour of what it was planned on.
# A click on a column shows that day below; the key carries the day on show, so a
# column clicked again after going back still answers.

PLAN_NAMES = {"average": "Three forecasts averaged", "simple rule": "Simple rule", "": "No plan"}


def open_trial_day(key: str) -> None:
    clicked = st.session_state[key]["selection"].get("record", [])
    if clicked:
        st.session_state.trial_day = clicked[0]["date"]


def record_strip(days: pd.DataFrame, ringed: pd.Timestamp | None) -> alt.LayerChart:
    cells = pd.DataFrame({
        "date": days.index.strftime("%Y-%m-%d"), "label": [f"{d.day} {d:%b}" for d in days.index],
        "name": [f"{d:%A} {d.day} {d:%B}" for d in days.index], "plan": days.plan.map(PLAN_NAMES).to_numpy(),
        "earned": days.earned.to_numpy(), "most": days.ceiling.to_numpy(), "note": days.note.fillna("").to_numpy(),
        "earned_text": [eur(v) if pd.notna(v) else "–" for v in days.earned],     # words, not "null"
        "most_text": [eur(v) if pd.notna(v) else "–" for v in days.ceiling]})
    low, top = min(cells.earned.min(skipna=True), 0) * 1.15 - 5, cells.most.max(skipna=True) * 1.12 + 5
    x = alt.X("label:N", sort=list(cells.label), title=None,
              axis=alt.Axis(labelAngle=0, labelExpr="split(datum.label, ' ')", ticks=False))
    y = alt.Y("most:Q", title="€ that day", scale=alt.Scale(domain=[low, top]), axis=alt.Axis(**Y_AXIS))
    pick = alt.selection_point(name="record", fields=["date"], on="click")
    marks = [
        alt.Chart(cells).mark_bar(fillOpacity=0, stroke=C["ink"], strokeOpacity=.55, strokeDash=[3, 2],
                                  width=alt.RelativeBandSize(0.78), cornerRadius=3).encode(x=x, y=y),
        alt.Chart(cells).mark_bar(width=alt.RelativeBandSize(0.5), cornerRadius=2).encode(
            x=x, y=alt.Y("earned:Q", scale=alt.Scale(domain=[low, top])),
            color=alt.Color("plan:N", legend=None, scale=alt.Scale(
                domain=[PLAN_NAMES["average"], PLAN_NAMES["simple rule"]], range=[C["average"], C["muted"]]))),
        alt.Chart(cells.loc[cells.plan == "No plan"]).mark_text(text="×", fontSize=15, color=C["muted"]).encode(
            x=x, y=alt.datum(0)),
        alt.Chart(cells.loc[(cells.plan != "No plan") & cells.earned.isna()]).mark_text(
            text="○", fontSize=13, color=C["soft"]).encode(x=x, y=alt.datum(0)),
        alt.Chart(cells).mark_rect(opacity=0, cursor="pointer").encode(  # catches hover and click
            x=x, y=alt.datum(low), y2=alt.datum(top),
            tooltip=[alt.Tooltip("name:N", title="day"), alt.Tooltip("plan:N", title="plan made on"),
                     alt.Tooltip("earned_text:N", title="earned"),
                     alt.Tooltip("most_text:N", title="the maximum"),
                     alt.Tooltip("note:N", title="note")]).add_params(pick)]
    if ringed is not None:                                           # the day shown below
        marks.insert(0, alt.Chart(cells.loc[cells.date == ringed.strftime("%Y-%m-%d")]).mark_rect(
            fill=C["green"], fillOpacity=.07, stroke=C["green"], strokeWidth=1.5, cornerRadius=4).encode(
            x=x, y=alt.datum(low), y2=alt.datum(top)))
    return alt.layer(*marks).properties(height=230)


picked = st.session_state.get("trial_day")
picked = pd.Timestamp(picked) if picked and pd.Timestamp(picked) in trial.index else None
on_show = picked if picked is not None else shown_day           # a clicked day, else tomorrow's

chips = (f'<span><i style="border:1px dashed {C["ink"]}"></i>the maximum</span>'
         f'<span><i style="background:{C["average"]}"></i>earned, three averaged</span>'
         f'<span><i style="background:{C["muted"]}"></i>earned, simple rule</span>'
         '<span>× no plan</span><span>○ not paid</span>')
with card("record", "The record, day by day",
          f"Click a day to see its plan below. On a day whose prices barely move, the maximum is 0 €: "
          f"no trade pays for the energy lost in the battery. The run stops after "
          f"{date_text(PD.LAST_DAY)}, the end of the trial's second period. <span class='chips'>{chips}</span>"):
    where = f"record-{on_show}"                                 # new for each day shown
    draw(st, record_strip(trial, on_show), key=where, on_select=partial(open_trial_day, where),
         selection_mode="record")
    listed = trial.iloc[::-1]
    with st.expander("Every day with its note"):
        st.table(pd.DataFrame({                                 # static, so every note wraps whole
            "Day": [f"{d.strftime('%a')} {d.day} {d.strftime('%b')}" for d in listed.index],
            "Plan made on": listed.plan.map(PLAN_NAMES),
            "Earned": [eur(v) if pd.notna(v) else "" for v in listed.earned],
            "Maximum": [eur(v) if pd.notna(v) else "" for v in listed.ceiling],
            "Note": listed.note}).set_index("Day"))


# The day on show.  Unclicked, it is tomorrow's, said as the clock finds it; a
# clicked day says what it was planned on and why, with a way back.

def trial_charts(box, day: pd.Timestamp, plan_on: str) -> None:
    """A trial day's prices and plan, drawn as part 3 draws a day.  A day with no plan
    has no rows in the record, so its sentence stands alone."""
    hours = trial_hours(day)
    if hours.empty:
        return
    known = hours.price.notna().all()                            # paid: the real price is in
    lines = ({"forecast:average": ("Three forecasts averaged", C["average"]),
              "forecast:LEAR": ("Our forecast", C["lear"])} if plan_on == "average"
             else {"forecast:naive (field)": ("Simple rule (yesterday's prices)", C["muted"])})
    if known:
        lines = {"price": ("Real price", C["ink"]), **lines}
    names = [name for name, _ in lines.values()]
    curves = hours.melt(id_vars="slot", value_vars=list(lines), var_name="what", value_name="eur")
    curves["what"] = curves.what.map({column: name for column, (name, _) in lines.items()})
    x4 = hour_axis(hours)
    drawn = [alt.Chart(curves).mark_line(point=alt.OverlayMarkDef(size=20)).encode(
        x=x4, y=alt.Y("eur:Q", title="€ per MWh", axis=alt.Axis(**Y_AXIS)),
        color=alt.Color("what:N", sort=names, title=None,
                        legend=alt.Legend(orient="top", labelLimit=320),   # names stay whole
                        scale=alt.Scale(domain=names, range=[c for _, c in lines.values()])),
        tooltip=[alt.Tooltip("slot:N", title="hour"), alt.Tooltip("what:N", title=" "),
                 alt.Tooltip("eur:Q", title="€ per MWh", format=".1f")])]
    if plan_on == "average":
        drawn.insert(0, alt.Chart(hours).mark_area(opacity=0.18, color=C["lear"]).encode(
            x=x4, y=alt.Y("p10:Q", title="€ per MWh", axis=alt.Axis(**Y_AXIS)), y2="p90:Q",
            tooltip=[alt.Tooltip("slot:N", title="hour"),
                     alt.Tooltip("p10:Q", title="range from", format=".1f"),
                     alt.Tooltip("p90:Q", title="to", format=".1f")]))
    box.markdown("**Prices.**" + (" Shaded: the range our forecast expects 8 prices in 10 to fall "
                                  "in." if plan_on == "average" else ""))
    draw(box, alt.layer(*drawn).properties(height=320))

    sent = PD.SENT.get(plan_on, "average")
    bars = {f"net:{sent}": ("Plan sent", C["average"] if plan_on == "average" else C["muted"])}
    if known:
        bars = {"net:ceiling": (PLAN_KINDS[0], C["soft"]), **bars}
    box.markdown("**The battery's plan.** Bars above the line: the battery sells. Below: it buys."
                 + (" Beside it, the best plan with the prices known." if known else ""))
    draw(box, battery(hours, bars))
    if known and day in paid.index:
        box.caption(f"Paid at the real prices: the plan sent earned {eur(paid.earned[day])} "
                    f"of a possible {eur(paid.ceiling[day])}.")


live = st.container(border=True, key="card-live")                # the day shown, in one frame
if on_show is None:
    live.markdown("No plan in the record yet.")
else:
    plan_on = trial.plan.get(on_show, "")
    rule = (PD.reason(record.why[pd.to_datetime(record.day) == on_show].iloc[0])
            if plan_on == "simple rule" else "")             # why that day ran on the rule
    clicked = picked is not None and picked != shown_day
    if clicked:
        note = (trial.note.get(on_show, "") or "").removeprefix("No plan: ")  # said once, in bold
        note = note[:1].upper() + note[1:]
        said = (f"**{day_name(on_show)}: " + {"average": "planned on the three forecasts averaged.**",
                                              "simple rule": f"planned on the simple rule.** {rule}",
                                              "": "no plan.**"}[plan_on]
                + (f" {note}" if note and plan_on != "simple rule" else ""))
    else:
        today = now.normalize()
        which = (f"today's plan, {day_name(on_show)}" if on_show == today
                 else f"the newest plan, for {day_name(on_show)}")
        said = {
            "forecast": f"**Tomorrow, {day_name(on_show)}: the forecast.**",
            "simple rule": f"**Tomorrow, {day_name(on_show)}, runs on the simple rule.** {rule} "
                           "So its plan assumes tomorrow's prices repeat yesterday's (last week's "
                           "for Saturday to Monday).",
            "later": "**No forecast for tomorrow yet.** It is made this evening from 18:05, once "
                     "ENTSO-E has published tomorrow's wind and solar forecast, and is usually ready "
                     f"by about 21:30. Shown: {which}.",
            "running": "**Tomorrow's forecast is being made now.** The evening run started at 18:05 "
                       "and tries until about 21:30, waiting for ENTSO-E's wind and solar forecast. "
                       f"Shown: {which}.",
            "missed": f"**No forecast for tomorrow: the evening run did not finish.** Shown: {which}.",
            "ended": f"**The trial ended on {date_text(PD.LAST_DAY)}.** There is no forecast after "
                     f"it. Shown: its last plan, for {day_name(on_show)}.",
        }[kind]
        if kind not in ("forecast", "simple rule") and plan_on == "simple rule":
            said += f" That day ran on the simple rule: {rule}"
    live.markdown(said)
    if clicked:
        live.button("← Back to the newest plan", type="tertiary",
                    on_click=lambda: st.session_state.update(trial_day=None))
    trial_charts(live, on_show, plan_on)


# ── Close: limits, and what could come next ───────────────────────────────────
# Text, not charts: no market but this one was tested, and published figures for
# the others differ in method, units and years, so a chart would lend them a
# precision they do not have.  The one number given is our own: what is left
# between the three averaged and the maximum.  A footer ends the page as the top
# bar began it.

left_over = test.ceiling - test.average
intro("limits", "Limits", "What this does not show, and what could come next")
st.html(
    '<ul class="limits">'
    "<li><strong>More markets</strong><span>Batteries in Germany also earn by standing ready to "
    "balance the grid (<em>reserve markets</em>) and by trading closer to delivery (<em>intraday</em>). "
    "Published figures for 2024 across every market are two to three times this maximum. We have not "
    "tested those markets, so we show no numbers of our own for them.</span></li>"
    "<li><strong>A better forecast pays little more here</strong><span>Even a perfect forecast could "
    f"add only about {hundreds(left_over)} a year to the three forecasts averaged in this market. One "
    "input tried so far, public holidays, changed nothing. Weather is already inside the grid "
    "operators' wind and solar forecasts.</span></li>"
    "<li><strong>Quarter-hours</strong><span>Since October 2025 the auction trades 15-minute periods. "
    "We still plan by the hour.</span></li>"
    "<li><strong>Wind and solar arrive late</strong><span>Our data source publishes tomorrow's wind "
    "and solar forecast at about 18:00, after the auction has closed. The grid operators make it in "
    "the morning, and traders buy one like it before noon; whether as accurate is not checked."
    "</span></li>"
    "<li><strong>Money before costs</strong><span>Before grid fees, taxes and the price of the "
    "battery.</span></li>"
    "<li><strong>A replay, and a few weeks for real</strong><span>Every forecast in parts 1 to 3 was "
    "made as if at noon the day before, but computed later. Part 4 runs for real, but a few weeks "
    "are too few to compare with two years.</span></li></ul>")
st.html(f'<footer class="foot"><a class="brand" href="#top" aria-label="To the top">{LOGO}'
        '<b>BATTERY BACKTEST</b></a><div><p>Every number on this page can be rebuilt from a fresh '
        f'copy of the <a href="{REPO}">repository</a>, with the commands in its README under '
        '<em>Reproduce it</em>.</p><p>Prices, load, wind and solar forecasts: ENTSO-E Transparency '
        'Platform.</p></div></footer>')
