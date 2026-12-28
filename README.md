# Battery Storage Backtest

Forecasting German day-ahead electricity prices, and measuring what the forecast is
actually worth to a battery.

[In short](#in-short) · [How it works](#how-it-works) · [Stages](#where-this-is-going) ·
[The market](#what-the-market-actually-did) · [Running it](#running-it) ·
[Full record](docs/decisions.md)

## In short

**The question.** A battery must commit tomorrow's charging plan by noon today, before tomorrow's
prices are known. How much of the possible money does a price forecast actually earn?

**The answer: 90.1 %** of what the battery could have earned if tomorrow's prices had been known.
Tested on 2024–25, two years kept aside until the end and checked once.

**And it reproduces.** A fresh copy of this repository, with all its data downloaded again from ENTSO-E
on 17 December 2026, gave every published score back to the last digit ([how](#reproduce-it)).

**See it on a page:** <https://battery-storage-backtest-aqevrymuvf2pb9jrjpmxc9.streamlit.app/>. Pick any day of 2023–25 and see what the battery bought and sold,
against the best it could have done. After 12 hours without visitors the free host puts the page to
sleep: one click on *Yes, get this app back up!* wakes it.

**On trial since 19 November 2026**, in two periods: to 18 December, then to 31 March 2027. Each evening
GitHub forecasts tomorrow and commits the plan before the day begins, so git's own timestamp shows it
came first ([the record](reports/daily.csv), [a check each morning](../../issues/1)). It has not run
without faults: in the first period ten days have no plan, nine of them because the job was never
started, from 30 November to 7 December and on 10 December. The second period was due on 20 December
but was switched on only on 28 December, so nine more days have no plan ([what happened](docs/decisions.md)).

| 1 MW / 2 MWh battery, per year | Earned | Share of the best possible |
|---|---|---|
| Best possible: tomorrow's prices known in advance | 67,000 € | 100 % |
| Average of three forecasts, plan sent as is | 63,300 € | 94.4 % |
| Main forecast, plan sent as is | 62,300 € | 93.0 % |
| **Main forecast, plan sent with price limits** | **60,400 €** | **90.1 %** |
| No forecast: assume tomorrow repeats yesterday | 56,900 € | 84.9 % |

The main forecast is the field's standard method (*LEAR*): one linear model for each hour of the
day. It squashes price spikes so a few extreme hours can't steer it, and drops the inputs that don't
help (*LASSO*).

### What held

- **Forecasting pays: about 5,400 € a year** more than assuming tomorrow repeats yesterday. It earned
  more on 501 days and less on 211, far too many to be luck (p < 10⁻²⁵).
- **Averaging three forecasts pays about 1,000 € more.** Found on 2023, then confirmed on 2024–25
  (p 0.0001).
- **It held on ten months nobody had looked at.** 2026, January to October, replayed day by day
  through the daily code and scored once on 10 November: 93.1 % with price limits, 97.2 % for the
  average. Every share rose by 3 to 4 points, the no-forecast rule's too, so the days were easier, not
  the models better. The average again beat the main forecast (p < 10⁻⁵).
- **No hindsight, with one exception found on 3 November** (see *Limits*). Every price, demand and
  calendar input was public before the auction closed. Code enforces this, and tests were shown to
  catch leaks planted on purpose. Nothing was tuned after looking at the test years.

### What did not

- **The winner on the practice year lost the final test.** A tree-based model (*gradient boosting*)
  beat a plain linear model on 2023 and lost to it on 2024–25. Since then, every comparison must pass
  a significance test.
- **Smaller error did not mean more money.** The plain linear model, clearly worst by error, earned
  about as much as the best. A battery is paid for knowing *which hours* are cheap and dear, not how
  high prices are overall. This was tested directly.
- **Price limits cost money.** They stop losing trades, but good ones too. Sending the plan without
  limits earned 93.0 %, against 90.1 % with them.

### Limits

- **Tomorrow's wind and solar forecast is published late.** Every model uses it. ENTSO-E, where we
  get it, publishes it at about 18:00 the day before, six hours after the auction closed (missing at
  noon on 3, 4 and 5 November 2026, there at 18:15 on the 3rd). But the grid operators make it in the
  morning (08:00 and 09:00 at the two checked), and traders buy an equivalent from forecasters before
  noon. As far as checked, it holds no hindsight; it just was not free at noon. Not checked: whether a
  bought 11:00 forecast is as accurate. This project measures what a forecast captures, not what a
  trading desk could run before noon, so a forecast of the day, made before it, is fair to use. What it
  never uses is anything measured on the day itself, its price included.
- **One market only: the day-ahead auction.** Across all markets, German batteries earned two to three
  times our best case in 2024, mostly from grid reserve.
- **One exchange rule is guessed.** Nobody has confirmed whether the exchange checks each order of a
  buy-and-sell pair alone or the pair together. Together gives 94.0 %, and we report the cautious 90.1 %.
- **Hourly prices.** The market moved to 15-minute prices in October 2025.
- **Simplified money.** A small battery that doesn't move prices. Earnings are before fees, with wear
  charged at 8 € per MWh.
- **Two test years.** Enough to rank the average above the main forecast, not to rank the single models
  against each other.

### Reproduce it

Python 3.11 and a free ENTSO-E account, which provides the data token. Step-by-step setup is under
[Running it](#running-it).

**It takes about 8½ hours in all**, timed on one laptop. The long runs print a line only between
steps, and a step can run over an hour: **a quiet terminal is normal, not a crash.** Each long run
says at its start how long it takes.

**Run from scratch on 17 December 2026**, in a fresh copy with an empty `data/`, this list gave all 25
published scores back unchanged, to the last digit. The data had moved only where ENTSO-E later
corrected its measured load and generation, which no forecast reads. `just rerun-diff <folder>` shows
how far a rerun in another folder moved ([the record](docs/decisions.md)).

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests/ -q     # every test, offline, ~4 min
just pull                                # the data, over an hour (2⅓ h on a slow day)
just final-score                         # forecasts for 2024–25, ~40 min
just final-score ranges                  # their price ranges, ~4.5 h
just final-score battery                 # the table above, under a minute
just final-score 2026                    # January to October 2026, ~2 h
```

**The long runs are a one-off check, not what forecasting costs.** `just final-score` and
`just final-score ranges` replay two whole years, refitting every day, to regenerate the results.
Forecasting and planning a single day takes about 3 seconds, and its price range about 18 more,
measured on the 2026 replay; `just tomorrow` does it each evening (below).

### Next steps

- **Run it every day: on trial since 19 November**, a first period to 18 December and a second from
  20 December to 31 March 2027, switched on nine days late, on 28 December. Each evening at 18:05,
  when tomorrow's wind and solar forecast is on ENTSO-E (see *Limits*), GitHub runs `just tomorrow`'s
  code: it pays the days whose prices have cleared, then forecasts and plans tomorrow, and commits the
  rows. It sends the average of the three forecasts, without price limits, because that earned the most
  on every reading; the simple rule's plan, flagged, if an input is missing. ENTSO-E has no price for
  21 November, so four days ran on the simple rule and the 28th got no plan at all. From 30 November
  to 7 December the job was never started: the outside tool that started it had been retired. On
  10 December it was not started either: the routine's GitHub sign-in was briefly down, so it now
  retries until 18:40. Since then it has started on its first try every evening. The second period
  tries until about 23:00 (no try begins after 23:10, so a plan still lands before its day), and each
  period is scored on its own, with its days without a plan counted beside the score, not in it. If even
  the simple rule's old price is missing, the day is now written idle instead of stopping the evening.
  Setting up the second period was a step done by hand on a set day, and it was missed: the job, its
  alarm and the morning check all still had 18 December as the end, so each reported, correctly by its
  own lights, that the trial was over. The alarm now reads the end date from the trial's code.
- **Rerun from scratch: done 17 December.** A fresh copy with freshly pulled data gave every number
  back exactly (see [Reproduce it](#reproduce-it)).
- **Watch for drift.** Flag when forecasts or ranges start missing more than usual. Each evening
  now reads the last 28 days against two lines set on 2023. Read once on 2024–25, the lines flag about
  as often as on 2023; on 2026 the price range flags in a third of windows, so it is too narrow this
  year, for reasons not yet known.
- **A web page.** Done 2 November: <https://battery-storage-backtest-aqevrymuvf2pb9jrjpmxc9.streamlit.app/>. Since 10 December it shows
  tomorrow's forecast and the daily record too (part 4). Redesigned on 14 December: a dark page with
  its own look, a calendar of every day to click, and the trial's days to open one by one. After
  18 December part 4 will show the trial's two periods apart.

---

## How it works

A battery earns money by charging when power is cheap and discharging when it is dear. In
Germany's day-ahead auction it must commit its plan by noon the day before, while tomorrow's prices
are still unknown. So there are two problems: forecast the prices, then decide what to do about them.

```
public data → forecast → battery plan → paid at real prices → share of the best possible
(published before noon)    (the decision)       (what actually happened)
```

Every result is reported three ways, so the number means something:

| Run | Plans on | Tells you |
|-----|----------|-----------|
| **Best possible** | the real prices, known in advance | the most the battery could have earned (*the ceiling*) |
| **Forecast** | our forecast | what this project earns |
| **No forecast** | tomorrow repeats yesterday | what no modelling earns (*the naive rule*) |

**Share of the best possible = forecast's earnings ÷ ceiling** (*capture rate*). It answers the
question this project is built around: how much of the possible money does a forecast capture, and
when does a better forecast stop being worth more?

**Why the battery, and not just the forecast.** Price forecasts are close to a commodity: several
firms sell them, and their accuracy differs little. The value sits on either side of the forecast:
turning it into a plan the battery can actually run, and having that plan ready at 11:45 every
morning. A project that stopped at a good forecast error would have measured the least valuable part.

## Where this is going

Six stages. Each one ends on a number, and no stage starts before the last number exists. So every
claim traces back to the run that produced it.

| Stage | What it adds | Ends on | Status |
|---|---|---|---|
| 0 | The data, pulled the same way every time; the years split | negative-price hours, daily spread | **done** 17 Sep 2026 |
| 1 | A first forecast, against the simple rule | error 0.532 *(rMAE, last week's rule)* | **done** 30 Sep 2026 |
| 2 | Retraining every day; LEAR; public holidays | **error 0.485** *(rMAE)* | **done** 14 Oct 2026 |
| 3 | A price range around each forecast | **pinball 4.655** | **done** 19 Oct 2026 |
| 4 | The battery: a plan, bids with price limits, earnings | **90.1 % of the best possible** | **done** 27 Oct 2026 |
| 5 | A web page, a daily run, drift checks, a rerun from scratch | reproducibility | **under way**: trial since 19 Nov, period 1 to 18 Dec, period 2 switched on 28 Dec, nine days late; drift checks done 10 Dec; page v2 redesigned 14 Dec, part 4 adjusted after 18 Dec; **rerun done 17 Dec: 25 of 25 numbers exact**; the trial's second period to 31 Mar 2027 |

**How forecast error is scored.** Our average miss divided by a simple rule's average miss (*rMAE*):
below 1 beats the rule. Until 15 October the rule was "same hour last week". Since then it is the
field's rule: "same hour yesterday" from Tuesday to Friday, last week from Saturday to Monday. That
rule is harder to beat, so the same forecast scores higher. Older numbers keep their old rule, and
say so. Rankings and p-values do not change.

**The full record** — every decision, the alternatives it rejected, and each stage's detailed
results — is in [docs/decisions.md](docs/decisions.md).

### What each stage found

**Stage 0: the data.** Seven years of German day-ahead prices and the public forecasts published
alongside them, from October 2018, when the German–Luxembourg price zone began. A pull never
overwrites what it saved before, because ENTSO-E revises old data. A check proves each forecast
series really is a forecast, not the real outcome under another name. What the market did is under
[What the market actually did](#what-the-market-actually-did).

**Stage 1: the practice-year winner lost the real test.** A tree-based model (*gradient boosting*)
beat a plain linear model on 2023, 0.488 against 0.532 (last week's rule). On 2024–25, same recipe, it lost: 0.627
against 0.575. It had been picked partly because it suited 2023. Since then, every comparison must
pass a significance test (*Diebold-Mariano*) before it is believed.

**Stage 2: retraining every day was the biggest gain.** Retraining as the year runs, rather than once,
improved the tree more than any choice of model: 0.483 → 0.429 on 2023 (last week's rule). Then LEAR, the field's
standard method: one linear model per hour of the day, price spikes squashed so a few extreme hours
can't steer it, and unhelpful inputs dropped (*LASSO*). On 2024–25 it misses by 13.28 €/MWh on
average, against 27.38 for the field's simple rule: **error 0.485**. It beat the tree (0.548) and the
plain linear model (0.648), both clearly (p < 0.0001). Public holidays changed nothing: the published
load forecast already drops on holidays. **A limit:** this is a good standard result, not a top one;
the field's best combined forecasts reach about 0.37 on other years.

**Stage 3: a price range around each forecast.** A battery that sends price limits ("buy only below
60 €") needs to know how far the forecast may be off. Two ways to get that range: learn how LEAR's
misses depend on its forecast (*Quantile Regression Averaging, QRA*), or draw a band as wide as its
recent misses (*conformal prediction*). Each uses four look-back windows (28 to 182 days), averaged.
QRA was better on 2023 and again on 2024–25 (*pinball loss* 4.655 against 4.983, lower is better;
p < 0.0001). **A limit:** the ranges run a little narrow in the dearest months: the 80 % band held
about 70–75 % of hours in November–December 2024.

**Stage 4: what the forecast is worth.** The numbers are in [In short](#in-short). How the battery is
planned, each choice checked against the field and the exchange's rules:

- **One day at a time, starting and ending empty.** At noon nobody has a forecast for the day after
  tomorrow, and charge held overnight would need two auctions.
- **Each buy and its sell go as one package**, filled whole or not at all (the exchange's *loop
  blocks*).
- **Price limits set from the range**, moved until a trade would just break even, so no filled trade
  can lose money.
- **The cautious reading of the exchange's rules leads**: each order of a pair must beat its own
  limit. The other reading is reported beside it.

What it found, beyond the headline:
- **Money does not rank models the way error does.** The plain linear model, worst by error, earned
  about as much as LEAR. Tested directly: knowing each day's true *shape* takes every model to
  99.5–99.8 %; knowing its true *level* adds nothing.
- **Averaging the three forecasts pays**, found on 2023 and confirmed on 2024–25.
- **Price limits cost more than they save** under the cautious rule: they turned away about 5,200 € of
  good trades to avoid about 1,400 € of losses over two years.
- **Compared with published German figures**, the day-ahead auction is only a slice of what a battery
  earns: across all markets, 2024 figures run two to three times our best case, mostly from grid
  reserve. No published figure plans on a forecast, so the 90.1 % has no outside counterpart.
- **One alarm, explained.** Two runs beat the best possible on one day each, by about a cent. That is
  the solver's tolerance; solved exactly, the best possible is never beaten.

**Stage 5, planned on 31 October.** The daily run will send the average of the three forecasts,
without limits, with the simple rule's plan if an input is missing. The headline stays the 90.1 % fixed before the
reading. The order:

1. **A web page on past results**, published online: pick a day and see the forecasts, the range,
   the real price, the battery's plan and what it earned. It reads one small file kept in git.
   **Done 2 November:** <https://battery-storage-backtest-aqevrymuvf2pb9jrjpmxc9.streamlit.app/>.
   **Second version, first cut 10 December:** a fourth part shows tomorrow's forecast with its range
   and plan, or, when there is none yet, the newest plan and why; then every trial day, with why a day
   ran on the simple rule or had no plan. It reads the evening run's file and forecasts nothing itself.
   **Redesigned with the user, 14 December:** dark only, with a green for the page's frame and the
   data's own colours kept; a top bar linking each part, and every chart in a card titled with what it
   shows. Four new things to use: a calendar of every day, whose squares open that day; the headline
   drawn as a battery charged to 90.1 %; arrows to step a day, and a line that reads all four totals
   on one date; the trial's days in a strip, each opening its plan. No number changed. **After 18
   December** (decided 15 December): part 4 shows the trial's two periods apart, each with its score and uptime.
2. **The data reaches today.** **Done 3 November:** the cache runs to the end of tomorrow, and every
   2018–2025 input came out identical (a test on a clean clone, fingerprints on the real cache).
   `just pull recent` fetches the last two weeks each day. The ten months of 2026, seen by nothing
   in this project, are replayed once and scored once, on the same list as stage 4, fixed before
   looking. **Done 10 November:** all 304 days through the one-day code, none missing an input;
   93.1 % with limits, 97.2 % for the average, every share 3 to 4 points above 2024–25. **Found the same day:** ENTSO-E publishes tomorrow's wind and solar forecast at about
   18:00, after the auction closes. **Decided 5 November:** the grid operators make it in the morning
   and traders can buy one before noon, so the backtest stays as it is; the daily run goes after 18:00.
3. **`just tomorrow`**: each run first fills in yesterday's real prices and earnings, then forecasts
   tomorrow. The replay and the daily run use the same one-day code, so the replay tests it.
   **One day's code done 6 November** (`scripts/tomorrow.py`): it says which of tomorrow's inputs
   have every quarter-hour, forecasts from earlier days only, and plans the battery. A test plants a
   price for the day itself, already out by evening, and checks nothing moves; two planted bugs failed
   it. If an input is missing, the plan is the simple rule's, saying which. **The command built 13
   November:** it pays the days whose prices have cleared, then forecasts tomorrow with its range and
   writes it to `reports/daily.csv`, or says "not yet". **Running on real data every evening since 19
   November.**
4. **A trial, in two periods**: GitHub runs the evening's forecast after 18:00, when the wind and solar
   forecast is out, tries again hourly if an input is incomplete, and at the fourth try sends the simple
   rule's plan, flagged. Each forecast is committed before tomorrow begins, but after the auction: it
   shows the pipeline running daily on new days, not a bid made in time. Four weeks tests the
   machinery, not the models. **Switched on 19 November, to 18 December.** GitHub's own timer ran 6 to
   7 hours late, so a scheduled Claude routine starts the job at 18:05; the data is kept in GitHub's
   cache between evenings. A second routine checks every morning and writes the result to
   [issue #1](https://github.com/undorigo/battery-storage-backtest/issues/1), newest morning first.
   **The first five evenings:** the 19th planned on the average; the 20th to 23rd sent the simple
   rule's plan, because ENTSO-E has published no price for 21 November and the models need prices
   from 1, 2, 3 and 7 days back. Every evening committed before midnight, and every paid price
   matches ENTSO-E's. **Eight evenings lost, 30 November to 7 December:** the routine's tool for
   starting the job was retired, and nobody read the morning check's warnings. Repaired and tested on
   8 December; the lost days stay empty, and a day without a plan now fails a check on GitHub, which
   sends an email; since 10 December the morning routine starts that check, because GitHub's timer
   ran it 13 to 15 hours late. On 9 December the wind and solar forecast had not arrived by the fourth
   try, so 10 December ran on the simple rule. On the evening of the 10th the routine's GitHub sign-in
   was briefly down, so 11 December has no plan; the routine now retries every 2 minutes until 18:40,
   and only while the request has not reached GitHub. 12 December ran on the simple rule as well: one
   model also reads the day before's wind and solar forecast, and 11 December's was still missing at
   the last try. Since then every day has been planned on the average; on the evening of the 14th the
   first try waited an hour, as designed, because ENTSO-E had rewritten 96 quarter-hours of an earlier
   wind and solar forecast. The rerun is built while the trial runs, with the forecasting code frozen.
   **A second period, 20 December to 31 March 2027** (decided 15 December): nine days on the average
   are too few to set beside the replay, and a winter trial belongs beside the replay's own winter
   months. It starts with the last try moved to about 23:00. Each period is scored on its own; days
   without a plan stay out of the score and are counted beside it (*uptime*). The two scheduled Claude
   tasks run on the cheaper Haiku 5.5 from 15 December, with unchanged instructions.
   **It started nine days late, on 28 December**: setting it up was a step done by hand on 19 December,
   and no session came. Every part did as told: the job, the alarm and the morning check each had 18
   December as the end, so all were green. The nine days count as lost, beside the score as decided.
   Set up on 28 December: the end date, no try after 23:10, an idle day instead of a crash when the
   simple rule has no price either, and the alarm reading its end date from `trial.py`, so the two can
   no longer end apart (it could not have caught this miss, where neither was moved).
5. **Drift checks**, beside the trial: a flag when, over 28 days, too few prices land inside the 80 % range, or the
   error drifts above its usual margin over the simple rule. Thresholds set on 2023 alone. They read the trial's
   rows and live in their own file, so the frozen code stays frozen. **Reading since 30 November** (`just
   drift`, and after each evening on GitHub): the first reading flags the range as too narrow, 65 % of
   prices inside against an alarm line of 71 %, mostly on replayed October days. **Read once on the
   other years, 10 December** (`just drift once`, nothing changed after): on 2024–25, which the lines
   never saw, the range flagged 5.5 % of 28-day windows and the error 8.4 %, close to 2023's one in
   twenty. On 2026 the range flagged 33 % and the error 15 %. So the lines hold, and 2026's range is
   too narrow far more often than before. Why is not known yet. Neighbouring windows share 27 days,
   so these shares are rough.
6. **A rerun from scratch**, a fresh copy with freshly pulled data, and a command that says how far
   each number moved. That distance is stage 5's headline (*reproducibility*).
   Stage 5 closes on this number (decided 12 November), without waiting for the trial's second period
   (15 December). **Done 17 December: the distance is zero.** All 25 published scores came back to the
   last digit. The data moved only where ENTSO-E later corrected the measured load and generation of
   August, September and early November 2026, which no forecast reads, and the load forecast of one day by 0.05 %.
   It took two days, not one: ENTSO-E failed at random through 16 December, so the download now asks
   again after a server error (in main since 28 December).

Nothing runs in between: the page sleeps without visitors, the trial has an end date. The full
record, with what was rejected, is in [docs/decisions.md](docs/decisions.md).

**Reproduce** stage 4 with `just final-score battery`, the 2026 replay with `just final-score 2026`; the 2023 runs with `just backtest ceiling`,
`fixed` and `bids`; every p-value with `just significance`.

### The plan as a page

The same plan as a shareable page, refreshed at every milestone:
<https://claude.ai/artifact/Mysse8XGB4exGFykeDcmYm>. This README is the reference; the page is the
version that travels. An older version, as it stood until 2 October, is kept unchanged as a dated
snapshot. [docs/worklog.md](docs/worklog.md) records both links.

### Roughly when

Stages 2 to 4 each closed in the week estimated or earlier. Stage 4 closed on 27 October. On 30
October the euros were compared with published figures and this README was rewritten in plain
words. Stage 5 was planned on 31 October; the page and the 2026 replay add about half a week. On 12
November the trial was moved ahead of the page's second version and the rerun, and stage 5 now closes on
the rerun's result. On 16 November the schedule moved ahead of the drift checks too, so the daily
record does not depend on someone being at the laptop. The trial started on 19 November, three
evenings late, after GitHub's own timer missed them. On 24 November the close moved to about
10 December: the drift checks, the page's second version and the rerun remain, and nothing is
committed while an evening runs. On 8 December that date was dropped: the drift checks' last
reading, the page's second version and the rerun remain, about four working days. The drift checks
closed on 10 December, and the page's second version had its first cut the same day. It was
redesigned with the user on 14 December and stays open until the trial ends, in case it needs
adjusting. The rerun goes first, beside the trial's last evenings (decided 15 December), and stage 5
closes once both are done. The same day the trial got a second period, to 31 March 2027, which stage 5
does not wait for. The rerun was done on 17 December, a day late because ENTSO-E kept failing.
The second period was switched on on 28 December, nine days late: its setup was missed.

| Stage | Estimate | Ends around |
|---|---|---|
| 2 | done | 14 October 2026 |
| 3 | done | 19 October 2026 |
| 4 | done | 27 October 2026 |
| 4½ | revenue check, summary, README: done 30 Oct | — |
| 5 | 28 Dec: drift checks done, page v2 redesigned, the rerun done, period 2 running; part 4 adjusted next | once part 4 is adjusted; the trial's second period runs to 31 March 2027 |

## Market, split and battery

| | |
|---|---|
| Market | Day-ahead auction, DE-LU bidding zone |
| Target | Hourly clearing price, €/MWh |
| Decision point | 12:00 the day before delivery, when the auction closes |
| Horizon | 12–36 hours |
| Train / validate / test | Oct 2018 – 2022 / 2023 / 2024–2025 |
| Battery | 1 MW, 2 MWh, 90 % efficient each way (81 % round trip), wear charged at 8 € per MWh sold |

The history starts in October 2018, when the German–Luxembourg price zone (*DE-LU*) began. Before
that, Germany, Austria and Luxembourg shared one zone and one price: a different market.

## What the market actually did

Seven years of DE-LU day-ahead prices, 63,577 hours. Regenerate every figure below with
`just explore`.

![DE-LU day-ahead price, Oct 2018 to Dec 2025](reports/figures/README_price_history.png)

The average went up and came back. The variation went up and stayed — the shaded band never
returns to its 2019 width. **A battery is paid for the band, not the line.**

Two numbers put a figure on the band.

![Negative-price hours and average daily spread, per year](reports/figures/README_negative_hours_and_spread.png)

| Year | Hours below zero | Share | Deepest | Mean daily spread | Days not worth cycling² |
|---|---|---|---|---|---|
| 2018¹ | 27 | 1.2 % | −19 | 40.6 | 2 |
| 2019 | 211 | 2.4 % | −90 | 30.1 | **26** |
| 2020 | 298 | 3.4 % | −84 | 32.5 | 12 |
| 2021 | 139 | 1.6 % | −69 | 80.3 | 2 |
| 2022 | 69 | 0.8 % | −19 | **187.0** | 1 |
| 2023 | 301 | 3.4 % | **−500** | 97.9 | **0** |
| 2024 | 457 | 5.2 % | −135 | 111.2 | **0** |
| 2025 | **576** | **6.6 %** | −250 | 124.1 | 1 |

¹ October to December only.
² Days where the best hour did not beat the cheapest hour by enough to cover round-trip
losses and wear — so the right answer was to stay idle, even knowing the prices in advance.

**Negative hours have risen more than twentyfold** — from 27 in the zone's first quarter to
576 in 2025, when one hour in fifteen cleared below zero. One hour in 2023 reached the
−500 €/MWh floor, the lowest the auction permits.

**The daily spread has roughly quadrupled**, from about 30 €/MWh to about 124. Since a
battery is paid for the spread and nothing else, that is the headline: the opportunity this
project measures is several times larger than it was in 2019.

**The two columns are not the same story twice.** 2025 has more negative hours than 2022
(576 against 69) but a smaller spread (124 against 187). So what produced the spread changed:
in 2022 the expensive hours were extremely expensive; in 2025 the cheap hours are extremely
cheap. **The second kind is worth more**, and the reason is the round-trip loss changing sign.

To deliver 1 MWh, a battery must buy 1 ÷ 0.81 = 1.235 MWh — so the charging price is always
multiplied by 1.235. Against a positive price that works against you; against a negative price
it works for you. Three days with an identical headline spread of 100 €/MWh:

| Charge at | Discharge at | Earned per MWh delivered |
|---|---|---|
| 100 | 200 | 68.5 |
| 0 | 100 | 92.0 |
| −50 | 50 | **103.7** |

Same spread, and half as much again from the third day as the first. A negative hour is worth
more than its face value; an expensive hour has to overcome the loss rather than profit by it.

2021–22 interrupts both columns, and that interruption sits in the middle of the training
period. What caused it is not visible in this data — these files hold prices, load and
weather forecasts, and no fuel or carbon prices at all. The interruption is treated here as
something the model has to survive, not something this repository can explain.

**The last column narrows the question this project has to answer.** In 2019 there were 26
days when a battery with perfect foresight should have stayed idle. Across 2023–2025 there
was one. So *whether* to trade is no longer a real decision — it is always yes. What is left
is **which hours, and how many cycles**, and that is a harder question than the one it
replaced.

### Why the price is what it is

The strongest single driver is **residual load** — demand minus wind and solar, built only
from forecasts published before the auction closed. It is what has to be covered by something other
than the weather.

Fitting a straight line through each year separately gives two numbers. The slope says how
many €/MWh one GW of residual load is worth. The correlation says how tightly the two move
together.

| Year | Slope (€/MWh per GW) | Correlation | Hours |
|---|---|---|---|
| 2018¹ | 1.28 | 0.910 | 1,367 |
| 2019 | **1.12** | 0.848 | 8,760 |
| 2020 | 1.16 | 0.828 | 8,784 |
| 2021 | 3.53 | **0.583** | 8,760 |
| 2022 | **7.10** | 0.623 | 8,712 |
| 2023 | 3.09 | 0.883 | 8,759 |
| 2024 | 2.99 | 0.775 | 8,783 |
| 2025 | 3.12 | 0.871 | 8,759 |
| **Pooled** | — | **0.440** | 62,684 |

¹ October to December only.

**The pooled correlation is the weakest number in the table, and that is the finding.** Each
year on its own holds together far better than all of them together. So this is several
relationships stacked, not one relationship scattered — and a model fitted across the whole
record is averaging markets that behaved differently.

![Residual load against price, one fitted line per year](reports/figures/README_residual_load_vs_price.png)

**The slope roughly tripled and stayed tripled** — about 1.1 before 2021, about 3.1 since 2023.
The eight lines sort into three groups, not eight variations on one market: flat and tight
(2018–20), steep and badly fitting (2021–22), steep and tight again (2023–25).

**What that costs is a transfer problem, not an input problem.** It is not that a wrong
weather forecast now costs more — bids were placed against the *published* forecast, so a
forecast that turns out wrong is settled in the balancing markets, not in this auction. The
cost lands on a model that learned the wrong relationship:

| Fitted on | Asked about an ordinary 40 GW day | |
|---|---|---|
| 2019–20 | says **39 €/MWh** | |
| 2024–25 | answer is **114 €/MWh** | **74 €/MWh of error, before any noise** |

**2021 and 2022 are the two years that fit badly** (0.58 and 0.62), and 2022 is also the
steepest by a distance. In those years something other than residual load was doing much of
the work, and **this dataset cannot say what** — it holds no fuel or carbon prices. Whether to
add them is an open scope question, held until the model shows whether it needs them.

Both awkward years sit inside the training period. The test years fit well and share a slope.
That is the problem the models have to survive. Stage 1's model had no correction for it, on
purpose, so later stages had something to beat. What helped most was retraining every day.

### What negative prices are not

Negative prices are usually explained as wind and solar making more than the country needed.
Mostly they are not:

| Of 2,053 hours that cleared below zero | |
|---|---|
| Wind and solar alone exceeded demand | 424 (**21 %**) |
| Median residual load during those hours | **+5.1 GW** |

Four fifths of the time the system still needed several GW from something else, and the price
went below zero anyway. Something kept generating that would have lost more by stopping
(*must-run generation*).

Naming the cause is beyond this dataset. Counting the hours is not, and the count is enough to
rule out the simple explanation.

## Ground rules

- **Use only what was public before the auction closed.** The grid operators' published forecasts
  qualify. What actually happened does not, however easy it is to download today.
- **Check the test years once per stage.** Checking again after changing something makes the final
  number look better than it is.
- **Every model faces a benchmark**: first the simple rule, then LEAR from the
  [epftoolbox](https://github.com/jeslago/epftoolbox). A significance test (*Diebold-Mariano*) decides
  whether a gap is real.

## Data

| Source | Used for |
|--------|----------|
| [ENTSO-E Transparency Platform](https://transparency.entsoe.eu) | Prices, load forecast, wind and solar generation forecast, actual generation |
| [SMARD.de](https://www.smard.de) | Cross-check, and a fallback while API access is pending |

ENTSO-E API access requires a free account plus a token request. No raw data is committed
to this repository — the pull is reproducible from `src/data.py`.

[docs/data-quality.md](docs/data-quality.md) records what the history actually contains:
coverage per series, the gaps and what was decided about them, and seven hours the client
library silently dropped before anyone counted.

## Running it

**Prerequisite: Python 3.11.** Nothing else. The exact version is pinned in
`.python-version`; anything 3.11.x will do.

### Get it running — three commands, no extra tooling

```bash
git clone <this repo> && cd battery-storage-backtest

python3 -m venv .venv                              # a project-local environment
.venv/bin/pip install -r requirements.txt          # once, not per terminal session
.venv/bin/python -m pytest tests/ -q               # 320 tests, offline, no token
```

That's the whole setup. `pip install` writes into `.venv/` on disk, so it persists — you
never repeat it unless `requirements.txt` changes, and you never need to "activate"
anything, because every command below names the interpreter explicitly.

Expect `472 passed`, in about four minutes. The commands that regenerate each result are under
[Reproduce it](#reproduce-it).

### See it work, without a token

```bash
.venv/bin/python -m scripts.explore     # headline numbers and the three figures
```

Needs the cached data — see the next section. Everything above this line runs on a fresh
clone with no account anywhere.

### With an ENTSO-E account

The platform is free; registration takes a day or two because the API token is granted by
hand. Then:

```bash
cp .env.example .env                                 # paste your token into it
.venv/bin/python -m scripts.verify_forecast_series   # ~20 s — are the forecasts forecasts?
.venv/bin/python -m scripts.pull                     # over an hour, ~34 MB
.venv/bin/python -m scripts.explore                  # now has data to describe
```

### Shorter commands, optional

Those `.venv/bin/python -m ...` invocations are what the [`justfile`](justfile) wraps. If you
install [`just`](https://just.systems), each becomes one word:

```bash
brew install just                  # macOS
pip install rust-just              # any platform, ships the same binary
# or: curl -sSf https://just.systems/install.sh | bash -s -- --to ~/.local/bin

just                               # the menu
just setup · test · pull · verify · explore · train · quantiles · significance · final-score · clean
```

**Nothing requires it.** The justfile is the single source of truth for what each command is,
so it doubles as documentation — read it and you have the raw commands, which is why they are
not duplicated here to drift out of step. `just` also searches parent directories, so its
recipes work from anywhere in the project, and the same commands appear in VS Code under
*Tasks: Run Task*.

### Why the pull is safe to re-run

It fetches the whole history every time and **never overwrites what is already cached.** Run
it twice and every series reports `unchanged` — that is the reproducibility check made
observable, and it is why a revision on ENTSO-E's side cannot rewrite the data a published
result rested on. Displaced copies are kept under `data/raw/archive/`, and every pull appends
a line to `data/raw/manifest.csv`.

Dependencies are pinned exactly in `requirements.txt`, hand-curated rather than frozen, so a
clean clone resolves to the same versions that produced every number above.

## Structure

[docs/architecture.md](docs/architecture.md) is the map — what each file is for, how they
connect, and where to start reading. In short:

```
BUILT
  src/config.py              split dates, EIC codes, battery parameters — single source of truth
  src/sources/entsoe.py      the data-item catalog: what is fetched, and what may reach a model
  src/data.py                caching and normalisation; the loaders everything else calls
  src/features.py            the gate — where the availability rule is enforced, not declared
  src/models.py              the benchmarks, the linear model, the tree, LEAR, and the price ranges
  src/evaluate.py            rMAE, pinball and coverage, Diebold-Mariano, all on shared hours
  src/backtest.py            the battery's plan (an optimiser, MILP), day by day, paid at real prices
  scripts/pull.py            just pull        — fetch every series in the catalog
  scripts/explore.py         just explore     — headline numbers and the README figures
  scripts/train.py           just train       — score the validation year, as often as you like
  scripts/quantiles.py       just quantiles   — QRA and conformal ranges around LEAR, scored on 2023
  scripts/final_score.py     just final-score — read the held-back years, once per stage (`ranges`: stage 3; `battery`: stage 4)
  scripts/significance.py    just significance — every p-value the README states, from MLflow
  scripts/backtest.py        just backtest    — the battery on 2023 (`ceiling`, `fixed`, `bids`)
  reports/scores.csv         every scored run, appended, stamped with its commit
  reports/quantile_scores.csv the same for ranges: pinball, coverage, crossing, window
  reports/capture_scores.csv the same for the battery: earnings and share of the ceiling, 2024-25
```

Everything above `features.py` is transport: getting data from ENTSO-E onto disk without
damaging it. Everything below it is a decision. The two scripts at the bottom are split for the
same reason: `train.py` has no code path to the held-back years, and a test enforces it, so
the one reading a stage is allowed stays something you have to mean to do. That file is where the question changes from
*"did we fetch this correctly?"* to *"were we allowed to know this?"* — which is why it carries
two independent guards and a test that rebuilds a delivery day from a world truncated at the
auction deadline.

## Scope

**In:** day-ahead prices, Germany, hourly resolution, one battery, one revenue stream.

**Out:** intraday trading, balancing reserve, multiple countries, quarter-hourly modelling.
Each is interesting; each is a separate project.

**Also out, and worth naming because the distance is the point.** None of the following is
built here, and a backtest is not a system without them:

| What production adds | Why it matters |
|---|---|
| A hard deadline | the forecast exists before 12:00, every day. In practice an internal cut-off an hour earlier, leaving room to run the optimiser, submit and recover — which is an operational margin, not the information boundary the backtest is judged against. Usually ready is unusable |
| Fallbacks | when a source is late, something still has to be bid. On 9 September the ENTSO-E API was unreachable for over an hour, and only a second source kept work moving |
| Alerts, not dashboards | a message when coverage or error crosses a threshold, rather than a chart nobody is watching at 11:45 |
| Backfill and versioning | when history is revised, yesterday's decisions stay explainable |
| A named person awake at 11:45 | the part no amount of modelling replaces |

## Honest framing

Day-ahead price forecasting is not a novel research problem. Every direct marketer and
storage optimiser runs a better version of this, with more data and full-time teams. The
purpose here is a well-built, honestly evaluated implementation — not a new result.

The revenue figures are gross trading margin from day-ahead arbitrage: one revenue stream,
before grid fees, taxes and capital costs. They are not an investment case. Published figures for
2024 put a German two-hour battery's income across all markets at two to three times this project's
perfect-foresight ceiling, most of it from reserve ([docs/decisions.md](docs/decisions.md), *Where stage
4 landed*).

And one thing worth keeping in view while building, because it decides what the final number
means. **Accuracy only pays where it changes a decision.** If two forecasts produce the same
battery schedule, the more accurate one earned nothing. So the interesting result at the end
is not the error metric — it is the point where better forecasts stop converting into money.

Stage 1 showed the first half of that. The tree beat the plain linear model on the practice year
and lost to it on years nothing had been tuned against: a difference in error that looked real was
not. Stage 4 found the second half. The plain linear model, worst by error, earned about as much as
LEAR, because the battery is paid for the day's shape, not its level.

## References

Listed with the claim each one supports, so a reader can check the reasoning rather than
take it on trust. Where this repository states a number, the number comes from a command in
[Running it](#running-it) — these are for the choices around it.

**Method**

| Source | What it supports here |
|---|---|
| Lago, Marcjasz, De Schutter & Weron (2021), *Forecasting day-ahead electricity prices: a review of state-of-the-art algorithms, best practices and an open-access benchmark*, Applied Energy 293 — [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0306261921004529) · [preprint (PDF)](https://www.dcsc.tudelft.nl/~bdeschutter/pub/rep/21_011.pdf) · doi:10.1016/j.apenergy.2021.116983 | Why LEAR is the benchmark to beat rather than an arbitrary choice, and why the field's default calibration window is a rolling two years rather than all available history |
| [epftoolbox](https://github.com/jeslago/epftoolbox) | The reference implementation of LEAR and DNN that accompanies the paper above |
| Diebold & Mariano (1995), *Comparing Predictive Accuracy* — [paper](https://www.semanticscholar.org/paper/Comparing-Predictive-Accuracy-Diebold-Mariano/1b2e489a0ea4a937b64df59f42509fb043765cbb) | Why a lower average error is not by itself evidence that one forecast beats another: errors run in streaks and move together, so the spread has to be estimated robustly |
| Diebold (2015), *Comparing Predictive Accuracy, Twenty Years Later* — [NBER w18391 (PDF)](https://www.nber.org/system/files/working_papers/w18391/w18391.pdf) | The author's own account of where the test is misapplied — worth reading before using it, not after |
| [Testing for equal predictive accuracy with strong dependence](https://arxiv.org/pdf/2409.12662) | That the test loses power as errors become more dependent, so "not significant" must be read as *cannot tell*, never as *the same* |

**Data**

| Source | What it supports here |
|---|---|
| [ENTSO-E Transparency Platform](https://transparency.entsoe.eu) | Every series in the pull. Terms of use are theirs, which is why no raw data is committed |
| [SMARD.de](https://www.smard.de) | The independent cross-check that confirmed prices to the cent, and the fallback that kept work moving through an API outage |
| [Energy-Charts](https://api.energy-charts.info) | The validated alternative for the 37 load-forecast days ENTSO-E is missing — evaluated in [docs/data-quality.md](docs/data-quality.md) and deliberately not yet adopted |

## Licence

Code is MIT licensed — see [LICENSE](LICENSE). This covers the code only; data retrieved
from ENTSO-E remains subject to their own terms of use.
