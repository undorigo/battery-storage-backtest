# Decisions and results, stage by stage

The full record behind the README: every decision with the alternatives it rejected, and every
stage's detailed results. It was moved here word for word from the README on 30 October 2026, so the
README could open with the result. Where the text says "this page", it means the README, where it
was written. Every number here regenerates from a command it names, like every number in the README.

New decisions are added here as they are made; the README keeps the short version.

## Where this is going

Six stages. Each one ends on a number, and no stage starts before the previous number exists —
so a claim can always be traced back to the run that produced it.

| Stage | Delivers | Headline number | Status |
|---|---|---|---|
| 0 | Reproducible data pull, split locked | negative hours, daily spread | **done** 17 Sep 2026 |
| 1 | First model against a naive benchmark | rMAE 0.532 *(last week)* | **done** 30 Sep 2026 |
| 2 | Recalibration, LEAR, holidays | **rMAE 0.485** *(0.405 last week)* | **done** 14 Oct 2026 |
| 3 | Quantile forecasts: QRA on LEAR, conformal beside it | **pinball 4.655** *(QRA, four windows averaged)* | **done** 19 Oct 2026 |
| 4 | Price-dependent bids and a MILP schedule, revenue | **capture rate 90.1 %** *(bids on LEAR, strict rule; 94.0 % pair)* | **done** 27 Oct 2026 |
| 5 | A web page, a daily run with a four-week trial, drift checks, a rerun from scratch | reproducibility | **planned** 31 Oct 2026 |

**Read this before any number on this page: the yardstick changed on 15 October 2026, at the
close of stage 2.** An rMAE is our error divided by a simple rule's error. Until then the rule was
"same hour last week". The field's rule is "same hour yesterday" from Tuesday to Friday and last
week from Saturday to Monday (Lago et al. 2021, epftoolbox). Yesterday is usually the closer guess,
so the field's rule is harder to beat, and every ratio against it is higher. **From the close of
stage 2 on, every rMAE is divided by the field's rule**, with last week's beside it. **Every number
dated before 15 October — stage 1's 0.532 and every figure in the stage 2 steps below — was divided
by last week's price** and is left as it was. Rankings and p-values do not change: every model shares
the denominator, and the significance test does not use it. The 2023 and held-back runs were
repeated to get both ratios (`9b2ed8d`); the last-week ratios came out identical to the last digit,
and the held-back forecasts were refitted identically, not re-chosen.

Stage 4 is the one the rest exists for. Everything before it makes the capture rate mean
something; without stages 0–3 it would be a number with no provenance.

**Decided 15 October: stage 3 forecasts a range, and stage 4 bids with it.** A battery that
commits one fixed schedule and ignores risk needs only the average forecast, so a range alone would
change nothing it does. The real auction also takes price-dependent bids ("charge at 03:00 only
below 60 €/MWh"), and those need a range to set the limit. So stage 3 turns LEAR's daily forecasts
into quantiles the way the field does (*Quantile Regression Averaging*, Nowotarski & Weron 2015;
compared in Lipiecki, Uniejewski & Weron 2024), with *conformal prediction* — a band read off past
misses — as the simple comparison, scored by pinball loss and coverage on 2023. Stage 4 bids with
those quantiles, as in Nitka & Weron (2023), and keeps the fixed schedule beside the bids, so the
capture rate shows in euros whether the range was worth having.

**Decided 20 October: a buy and its sell are sent as one package, which goes through whole or not at
all** (the exchange's *loop blocks*; Hirsch & Ziel 2026). Each order still carries a limit price,
set from the range before the auction closes. So the battery never ends a day half-traded, and every run — perfect
foresight, naive, fixed schedule, bids — keeps the same one-day convention, each day ending empty.
Rejected: starting each day half full and fixing a one-sided day with an unlimited order the next
day (Nitka & Weron 2023, and most papers), because it uses half the battery and would change the
ceiling; a fixed schedule only, because it postpones the question. **Checked 21 October:** EPEX
still offers loop blocks after the 15-minute switch (*Trading at EPEX SPOT*, February 2026), and one
block can cover several hours, not necessarily adjacent (EUPHEMIA public description, December
2025).

**Checked 22 October, from EPEX's own documents.** Loop blocks have run on the German day-ahead
since 12 December 2018 (EPEX press release, 13 December 2018). *Each block on its own, or the pair?*
EPEX states the pair rule for its own loop blocks, though in its GB frequency auction: "If accepted,
the surplus of the loop family must be non-negative" (*FRA algorithm – Public description*, 2022).
EUPHEMIA's rules for linked blocks give the same if each block of a loop is the other's parent. No
document for the German day-ahead says so. *Several loops a day?* EPEX's block parameters sheet
(13 December 2023) caps loop families per portfolio and market area, but was read only through
search excerpts (3 or 8), so it is recorded as unknown. *A loop filled in part?* Allowed in EPEX's GB
auction; not stated for Germany, so all or nothing here. And the exchange checks money, not price
gaps: a block's *surplus* is how far it beat its limit, times its volume.

**Decided 22 October: one loop per buy-then-sell round, the strict rule leading.** A day is cut
where the battery is empty again, and each piece goes out as its own loop, judged alone: a weak
evening round neither rides on a strong morning one nor sinks it. Rounds that share energy merge
into one loop by the same cut; on 2023 no day of LEAR's needs more than 3. The second round is worth
6,265 € of the ceiling (12 %), almost all of it from the midday solar dip between spring and autumn;
held to one round a day, LEAR earns 40,160 € instead of 45,950 € (scratch, before days ended empty).
A loop fills under the **strict rule** when each block beats its own limit, under the **pair rule**
when the two surpluses together are not negative. Strict leads because the pair rule is not
confirmed for Germany, and it fills only a subset of what the pair rule fills. On illustrative
limits (QRA's 75th percentile to buy, 25th to sell) the two differ by about 14,000 € on 2023, more
than the second round is worth, so both are reported. Rejected: one loop per day (both rounds stand
or fall together); one round only (the papers' rule, 11 points given up, and a second planner to
build). **Still open:** the cap on loops per day, read word for word. It does not bind on these
years: LEAR's plan needs at most 3 loops a day on 2024–25 too.

**Decided 26 October: limits at break-even.** The exchange compares a block's limit with the block's
real prices averaged by volume, so each limit is the range's prices averaged the same way: QRA's
75th percentile to buy, 25th to sell (Nitka & Weron 2023's best band, not tuned here). On 2023 that
average lets through 77.0 % of buy blocks, where one hour at p75 lets through 76.7 %. Then both limits
move by the same amount until the round would earn exactly 0 at them. No round that goes through can
lose money, under either rule, and no safe pair of limits lets more through. Rejected: the band as
published, which promises a loss on 208 of 561 rounds (the range is wider than the gap the battery
trades; on 31 January pair filled such a round and lost 67 €); dropping those rounds (49.8 % strict);
picking the best band on 2023. Both papers bid single hours, so neither has a rule for a block.

**The bids' first capture rate: 40,956 € on 2023, 81.0 % of the ceiling under the strict rule;
46,600 €, 92.2 %, under the pair rule** (`just backtest bids`, a few seconds, reading the stored
LEAR and QRA runs). Strict sends 366 of LEAR's 561 rounds, pair 519; none of them lost money. **What
it shows:** limits can only stop trades LEAR's plan chose, never add one, so the most they can gain
over the fixed schedule (91.0 %) is what its 42 losing rounds lost, 608 €. Under the pair rule,
break-even limits stop exactly those, whatever the percentiles, so the range plays no part. Under
the strict rule, many good rounds miss on one side by a few euros: 10 points below sending the plan
without limits, and the range adds about 1 point over none (LEAR's own forecast moved to break-even,
79.8 %). **So on 2023 stage 3's range is worth almost nothing as a limit on LEAR's hours.** Where a
range could still pay is in choosing the hours, which is the stochastic program rejected on 15
October. **Stated limits:** one year; the backtest fills every loop whose limits were beaten, while
the exchange may also reject such a block (not checked for loops); which rule Germany applies is
still unconfirmed, and it moves the answer by 11 points.

**Decided 21 October: every run plans one delivery day at a time.** At 12:00 on D−1 LEAR forecasts day D only; nobody has a forecast for D+1, because the
grid operators' wind, solar and load forecasts for it come out a day later. On 2023, with LEAR's
stored forecasts (a scratch comparison, nothing refitted): planning one day earned 45,950 €; a copy
of day D standing in for D+1, 42,502 €; real prices from the same weekday a week earlier, 40,627 €;
even LEAR's own forecast for D+1, made a day *later* and so not available, 45,047 €. Seeing
tomorrow is worth only 482 € a year on real prices, because a 2-hour battery fills and empties
within the day anyway; an overnight trade must beat 19 % losses and wear, a gap about the size of
LEAR's error, so a forecast of day two loses more bets than it wins. The field plans the same way on
this market (Hirsch & Ziel 2026, one day, empty at its end); longer horizons pay for storage that
takes many hours to fill (Prat et al., *How long is long enough?*). Rejected: a copy of day D (−3,450
€); a separate 36–60-hour forecast (a second model without the inputs that make the first one
work). **Stated limit:** overnight trades are given up, worth at most 482 € (0.9 %) in 2023.

**Decided 22 October: each day ends empty.** Charge held over midnight is a trade split across two
auctions, bought in today's and sold in tomorrow's, and no loop block can hold it. On 2023 it also
earned less: ending every day empty moved the ceiling from 50,542 € to 50,557 €, LEAR up 42 €, the
naive rule up 215 €, because a battery that fills on an evening paid to take power meets the next
paid morning with no room (24 and 25 December). Hirsch & Ziel plan the same way. Rejected: sending
the evening buy alone as a plain order (planning and settling would have to alternate day by day,
for 3 days a year); planning it but never sending it (the next day would start from charge that
is not there). **Stated limit:** an evening below zero before a morning that pays is given up;
2023 cannot say what that is worth in years with more of them.

**The ceiling: 50,557 € on 2023** (`just backtest ceiling`, a few seconds; built 20 October at
51,024 € on a two-day plan, rerun 21 October on one day and 22 October ending each day empty). It is
what the battery would have earned planned on the prices that actually cleared: one delivery day at
a time, starting and ending empty, wear included, about 541 full cycles. No day loses money, since nothing is bought for
tomorrow. Each hour is either charging or discharging, never both, because otherwise the plan would
collect money at very negative prices for burning energy as losses, which 2023's 27 hours below
about −34 € made worth doing. Every run starts each day empty, as the ceiling does, so the ceiling
is the best plan for every single day: a day above it is a bug, and `just backtest fixed` counts them.

**The first capture rate: LEAR's fixed schedule earned 45,992 € on 2023, 91.0 % of the ceiling; the
field's naive rule 40,193 €, 79.5 %** (22 October, each day ending empty; 21 October, with charge
carried over midnight, 90.9 % and 79.1 %; `just backtest fixed`, about 10 seconds, reading
the stored `just train daily` run, nothing refitted). Each day's forecast is put back onto real
hours (the invented spring 02:00 dropped, the averaged autumn 02:00 on both hours), planned like the
ceiling and paid at real prices. So LEAR's lower error is worth about 5,800 € a year here, and the
room between the simplest rule and perfect knowledge is only about 20 points — a forecast can add at
most that. **Days above the ceiling:** none. While charge was carried over midnight the naive rule
beat it on 4 days (113 €), each a day it started with different charge, repaid by the day before;
on 25 December the ceiling, full from the day before, met a morning that paid buyers up to 13 € and
had to sell at a loss first. That is what ending each day empty removed. **The lead is not
chance** (26 October): LEAR earned more than the naive rule on 261 of 365 days, 15.89 € a day on
average, one-sided p 1.4 × 10⁻¹⁷ by Diebold-Mariano on daily earnings, the test behind every
p-value here (printed by `just backtest fixed`); it leads in every month. **Stated limits:** one
year, one fixed schedule.

**Decided 26 October: money ranks the models, and the average of three is a candidate.** Planned on
each stored 2023 forecast and paid at real prices (`just backtest fixed`): LEAR 91.0 %, the tree
90.7 %, the straight line 91.6 %, though the line's error is clearly worst (rMAE 0.615 against 0.504).
None of these gaps is more than chance (p 0.18 and 0.64 against LEAR): one year of daily earnings
can only see gaps above about 1.5 points, and the line's 0.6 would need about 7 years. Why error and
money disagree, tested directly: shifting LEAR's whole forecast by ±20 € moves its earnings by at
most 0.4 points, and given the true daily level (a hindsight diagnostic) it gains nothing, while
the true shape of each day takes every model to 99.5–99.8 %. The battery is paid for which hours are
cheap and dear; the line's extra error is mostly in the level. The field reports the same split
between error and profit (Spread THieF, arXiv 2609.23223; foundation models for arbitrage, arXiv
2609.00089), without testing its profit gaps. **The average of the three, hour by hour, keeps 47,485 €,
93.9 %** (ahead of LEAR on 207 days, behind on 105, p 1.9 × 10⁻⁹): the three miss the shape partly in
different hours (correlation 0.71–0.78). Equal weights, the field's default, tried once on 2023, so
the held-back years are its test. **Decided for that reading, before it:** LEAR, the average, the tree
and the straight line, each as a fixed schedule; the bids on LEAR, strict and pair; the ceiling.
Rejected: new algorithms in stage 4 (a neural net, CatBoost, Random Forest), because a new member's
gain to the average would likely sit below what the data can detect, at the cost of a new dependency,
tuning and daily walks.

Two warnings from the literature are carried in: the most accurate ranges did not earn the most
(Nitka & Weron 2023), and simple quantile bidding rules can be gamed and ignore that a battery's
hours depend on each other (Hirsch & Ziel 2026).

**Why that way round.** A standalone price forecast is close to a commodity — several vendors
sell them and the accuracy differences between them are thin. The margin sits in the two things
on either side of the forecast: the optimisation that turns it into a schedule under real asset
constraints, and the reliability that makes it dependable at 11:45 every morning. That is why
the firms doing this commercially ask for machine learning and optimisation in the same job
description, and it is why a project that stopped at a good rMAE would have measured the least
valuable part.

### Where stage 1 landed

A gradient-boosted tree forecasts the 17,542 held-back hours of 2024–25 with a mean absolute
error of **17.44 €/MWh** against the naive rule's 32.81 — an rMAE of **0.532**, divided by last
week's price as every number was before 15 October. Reproduce it
with `just final-score`; the run is stamped into `reports/scores.csv` with the commit that
produced it.

The more useful result was not the headline. Scored on the validation year the tree beat the
straight-line model, 0.488 to 0.532. On the held-back years, **with the identical recipe, the
ranking reversed** — 0.627 against 0.575. The tree had been chosen partly because it suited
2023, and only years nobody had looked at revealed it. That is the whole apparatus doing its
job, and it is why stage 2 carries a significance test rather than a leaderboard.

### Where stage 2 landed

LEAR, refitted every day on its last 1,092 days, forecasts the 17,544 held-back hours of 2024–25
with a mean absolute error of **13.28 €/MWh**. The field's benchmark misses by 27.38, giving an rMAE
of **0.485**; last week's price misses by 32.81, giving 0.405. Reproduce both with `just
final-score`, and the p-values with `just significance`.

| rMAE, field's benchmark *(last week's)* | 2023, validation | 2024–25, held back |
|---|---|---|
| Straight line, refitted daily | 0.615 *(0.523)* | 0.648 *(0.541)* |
| Tree, refitted daily | **0.503** *(0.428)* | 0.548 *(0.457)* |
| LEAR, refitted daily | 0.504 *(0.429)* | **0.485** *(0.405)* |
| Tree, fitted once on 2018–2023 | | 0.636 *(0.530)* |
| Straight line, fitted once on 2018–2023 | | 0.675 *(0.563)* |

**The ranking held this time.** Stage 1's validation winner lost on the held-back years; stage 2's
did not, and every held-back gap is significant (LEAR better than the tree, p < 0.0001; the tree
better than the line, p < 0.0001). **The 2023 tie broke in LEAR's favour:** closer in every hour of
the day, most at night and in the evening peak, with the tree still better on the 1,033
negative-price hours (17.3 against 19.5 €/MWh). LEAR's lead grows from 2024 (0.433 against 0.458)
to 2025 (0.377 against 0.457). Why is not known; one guess, not checked, is that by 2025 LEAR's
1,092 days have left most of the crisis behind while the tree still learns from every year.

**Daily refitting is the lever on untouched years too:** the tree goes from 0.530 fitted once to
0.457 refitted daily, the line from 0.563 to 0.541 (both p < 0.0001).

Checked before believed: LEAR is closer than the tree on 55 % of hours, not on nearly all of them.
**It is a LEAR-level result, not a top one.** Against the field's benchmark Lago et al. (2021) report
LEAR at 0.431 and their best ensemble at 0.374 on German prices of 2016–17, other years and so only
roughly comparable; against last week's, 0.405 sits inside arXiv 2311.02610's 0.40–0.43 for LEAR,
whose best models reach 0.34–0.36. Not done: rebuilding held-back days from data cut at gate closure,
as was done for four days of 2023. **All of this is error, not money.** Whether LEAR's lead turns
into revenue is what stage 4 measures.

**Every figure in the steps below is from before 15 October, so divided by last week's price.**

### What stage 2 did, in the order the evidence supported

Before any of it, **every delivery day becomes 24 hours long.** A clock-change day has 23 or 25,
and one model per delivery hour needs the same 24 every day. The rule is the field's own (Lago et
al. 2021, §3.1): Berlin clock time, the missing spring hour filled from its neighbours, the doubled
autumn hour averaged. Built 6 October. The battery is still settled on the hours that really
happened.

**Then the significance test (Diebold-Mariano), before the first comparison.** Moving onto the
grid shifted the tree's validation score from 0.488 to 0.483 without improving any forecast: 4 %
of its training rows changed and it landed differently, in every hour. Refitting monthly against
daily may differ by less than that, so rMAE alone cannot read the first comparison stage 2 makes.
Built 7 October: the field's daily version (epftoolbox), plus a correction for good and bad days
running in streaks, which in 2023 turns a plain p of 0.02 into 0.058. Every hour's forecast is kept
in MLflow, and `just significance` (built 14 October) regenerates every p-value on this page from
those runs. It needs the `just train` runs first, and names any that are missing.

1. **Refit as the year runs.** Measured on validation, refitting monthly instead of once moved
   the tree from 0.488 to 0.440 — a larger gain than any model choice produced. An expanding
   window beat a rolling two-year one, so the lever is *refit more often*, not *forget the
   crisis*. **Re-run on the grid, walking forward** (`just train once|monthly|daily`, built
   7 Oct; all 8,760 hours of 2023 since the autumn midnight fill on 12 Oct): the tree goes
   0.483 → 0.440 → 0.429, the line 0.532 → 0.525 → 0.523. Every step is significant, but the
   tree's monthly → daily (p = 0.028) is fragile. One hour earlier it read 0.437 → 0.430 and
   p = 0.11: a single extra training row moved every November and December forecast of the
   monthly tree. That verdict rests on the tree's wobble, not on a settled difference. With
   holidays in the frame (14 Oct) it reads 0.443 → 0.428 and p = 0.0015: monthly got worse again,
   daily did not get better.
2. **LEAR**, the field's statistical benchmark. **Built and measured 13 October** (`just train
   daily`): 24 Lasso models on a day table (one row per delivery day, whole earlier days as inputs),
   one 1,092-day window refitted every day, as epftoolbox does. **0.429, a tie with the daily
   tree** (MAE 14.44 against 14.45; Diebold-Mariano p = 0.50 either way; with holidays from 14
   October, 0.429 against 0.428, p = 0.53 / 0.47) and clearly ahead of the line (p < 0.001). The tie hides a split: LEAR is better at night (00:00: 8.2 against 11.6 €/MWh)
   and worse through the solar hours (14:00: 19.5 against 17.1). Checked for hindsight before
   being believed: four days rebuilt from data cut off at gate closure give identical forecasts.
   It matches the field's reference code: epftoolbox's own LEAR, given the same windows, gives the
   same forecasts to 1e-10 €/MWh on ten days of 2023 (a one-off check, recorded in the work log on
   13 October). About a third of the 8,760 daily refits stop at epftoolbox's 2,500-step limit
   before settling. scikit-learn warns each time, and the warning is silenced, as epftoolbox
   silences it: letting eight days run 40 times longer moved their forecasts by 0.09 €/MWh on
   average, so the warning flags no real loss of accuracy here. Lago et al.'s average over four
   windows is their benchmark for methods that average, so it is a later variant.
   **Every year instead of 1,092 days, measured 14 October** (`just train daily all`): **0.472,
   worse** (Diebold-Mariano p < 0.001), in every hour and in ten of twelve months, most through the
   solar hours. The tree did better learning from every year; LEAR does not, as one published
   German study also found (arXiv 2311.02610). LEAR keeps its 1,092 days.
3. **One model per delivery hour — dropped 14 October.** LEAR already is one, a line per hour.
   The tree already splits on the hour, so a tree per hour would be tuning, which 13 October ruled
   out. **A stated limit instead:** LEAR's gain over the line is measured, but LEAR differs from it
   in three ways at once (24 models, Lasso on a robust ruler, the day table's inputs), and which of
   them earns the gain is not known.
4. **German public holidays — built and measured 14 October.** The nine nationwide ones, as a
   yes/no column for every model, from the `holidays` package; regional ones left out. Each is
   fixed by law years ahead, so known at gate closure. **No model moved significantly**, in any
   schedule, either way (2023, daily: line 0.523 → 0.523, tree 0.429 → 0.428, LEAR 0.429 → 0.429;
   closest call the monthly tree, 0.440 → 0.443, p = 0.097 for *worse*). Kept by a rule fixed before
   the result: the effect is real and known in advance, so the flag stays unless it hurts. **Why
   so little:** the published load forecast already drops to Sunday's level on holidays, and the
   models had learned that; the flag got almost no weight. LEAR and the line still miss most on
   holidays (21.5 and 29.6 €/MWh against about 14 and 17 on other days), so whatever they get
   wrong there, it is not *knowing* it is a holiday. Every 2023 number above from this date on
   includes the flag; the earlier rows stay in `reports/scores.csv` as a different feature set.

Every step is judged with the significance test, because stage 1 demonstrated that a gap of
0.044 on one year is not evidence of anything.

### Where stage 3 landed

**Closed on 19 October 2026.** LEAR's one forecast per hour becomes 99 percentiles, two ways. *QRA*
fits a line through recent dots — LEAR's forecast against the real price — for each percentile, so
the band can widen when LEAR expects a high price and narrow when it expects a low one. *Conformal*
takes how big LEAR's past misses were and puts a band of that width around today's forecast. Both
learn only from forecasts LEAR really made: LEAR is walked forward first, and its scores come back
exactly as stage 2 reported them (0.504 on 2023, MAE 13.283 on the held-back years).

**The range chosen on 2023 is the field's: the average of four.** Each method is run with windows of
28, 56, 91 and 182 days and the four ranges are averaged percentile by percentile (Lipiecki,
Uniejewski & Weron 2024). Each window is wrong at different moments — a short one forgets a calm
spell too fast, a long one remembers a crisis too long — and averaging lets those errors partly
cancel.

| Pinball *(lower is better)* | 2023, validation | 2024–25, held back |
|---|---|---|
| **QRA, average of four** | **5.195** | **4.655** |
| conformal, average of four | 5.398 | 4.983 |
| QRA, best single window (91 days) | 5.300 | *not read* |
| 80 % band holds (QRA / conformal) | 0.821 / 0.823 | 0.789 / 0.805 |

Pinball loss is the average distance from the price to each line, charged lopsidedly: for p90, a
price above the line costs nine times what one below costs. It grows with the price level, so the
two columns are not comparable with each other; each row is compared within its column.

**The ranking held on the years held back.** QRA beats conformal on 2024–25 (p < 0.0001), as on 2023
(p = 0.0019). On 2023, the average beat the best single window (p = 0.0001), and single windows told
their own story: with 182 days QRA won clearly, at 91 days the two could not be told apart, so most of
QRA's single-window lead was coping with a stale window. Most of the held-back lead sits in
January–March 2024, when prices fell from about 100 €/MWh to 60–75: QRA's 80 % band narrowed to
28–36 € and still held 85 %, while conformal kept the 45 € it had learned on dearer days.
Reproduce with `just quantiles 28 56 91 182`, `just final-score ranges` (read once, about 4.5
hours) and `just significance`; the rows are in `reports/quantile_scores.csv`.

**Stated limits.** The window average was chosen on 2023 among five candidates, which flatters its
2023 score slightly; the held-back years were read once, after the choice. QRA's bands run a little
narrow on the held-back years (80 % held 79 %, 90 % held 88 %); conformal's sit on target. Both still
lag the market: QRA's 80 % band held 71–76 % in April–June 2024, and both fell to about 70–75 % in
November–December 2024, the dearest months. Each hour's 99 lines are fitted separately and often
cross; they are sorted back into order. Where LEAR's forecast lies beyond every forecast in the
window, both methods score two to three times worse, conformal as badly as QRA, so those are hard
hours rather than QRA guessing past its data. **All of this is error, not money.** Whether the range
earns anything is stage 4's question.

**What it costs to run.** The held-back reading replays 913 days and takes about 4.5 hours on a
laptop. A live forecast does one day: about 20–25 seconds for LEAR and the four windows, against
about 8 for a single window (worked out from measured parts, not timed as one run).

### Where stage 4 landed

**Closed on 27 October 2026, with the held-back years read once** (`just final-score battery`, under a
minute, reading the forecasts and range stages 2 and 3 stored; rows in `reports/capture_scores.csv`).
Nothing was refitted, and what would be scored was fixed on 26 October, before looking.

| Share of the ceiling | 2023, validation | 2024–25, held back |
|---|---|---|
| Ceiling: perfect foresight, wear included | 50,557 € | 134,077 € |
| **Bids on LEAR, strict rule** | 81.0 % | **90.1 %** |
| Bids on LEAR, pair rule | 92.2 % | 94.0 % |
| LEAR, fixed schedule | 91.0 % | 93.0 % |
| Average of the three, fixed schedule | 93.9 % | 94.4 % |
| Straight line, fixed schedule | 91.6 % | 92.8 % |
| Tree, fixed schedule | 90.7 % | 92.2 % |
| Naive rule, fixed schedule | 79.5 % | 84.9 % |

**The headline is the strict rule's 90.1 %**: LEAR's plan sent as one loop per round, limits from
QRA's range moved to break-even, a loop filled only if each of its two orders beat its own limit.
Strict leads because it can only understate what the battery would have made; the pair rule, stated
by EPEX only for another auction, sits beside it. Under either rule no round that went through lost
money (803 and 998 of 1,103 rounds).

**What held.** LEAR beat the naive rule on 501 days and trailed on 211, 14.78 € a day (p 1.3 × 10⁻²⁶).
**The average of the three beat LEAR on 372 days and trailed on 224**, 2.67 € a day (p 0.00013): found
on 2023 and confirmed on years nobody had looked at, though smaller than 2023's 4.09 € a day. Limits
did what 2023 showed: under the pair rule they remove the losing rounds and add 1 point; under the
strict rule they cost 2.9 points against sending the plan without them (10 on 2023).

**What one more look could not settle.** Neither the tree nor the line earned more than LEAR (p 0.94
and 0.63). The line, ahead of LEAR on 2023, is behind on 2024–25, and neither gap was ever more than
chance. Stated before the reading: these years can rank the average against LEAR, not the three
single models against each other.

**Every share is higher than on 2023**, and the room between the naive rule and perfect foresight
shrank from 21 points to 15. The ceiling earned 183 € a day against 139 € in 2023. Why is not tested;
one guess is that bigger, more regular swings within the day, with more solar, make the day's shape
easier to find.

**One alarm, explained.** The line and the average each beat the ceiling on one day, by 1.3 and 0.7
cents. The solver stops once it is within 0.01 % of the best plan (its default), and re-solved
exactly the ceiling is at or above both runs. Not a leak; nothing was changed.

**Stated limits.** Which fill rule Germany applies is unconfirmed, and it moves the answer by 3.9
points. The backtest fills every loop whose limits were beaten, while the exchange may also reject
such a block. The bids ride on LEAR, not on the average, because the range was built around LEAR.
Overnight trades are given up by design. One small battery, assumed too small to move the price.
Gross trading margin only, as stated under *Honest framing*.

**Checked 30 October: our euros against published German battery revenues.** Each source's method
was read before its number. Ours: the day-ahead auction alone, hourly, 81 % round trip, wear charged,
before fees; the ceiling about 67,000 € a year for 1 MW / 2 MWh. **The figures most often quoted
cover every market, and the gap is the finding.** For 2024 a 1 MW / 2 MWh battery is put at 180,000 €
across day-ahead, intraday and both reserve markets (Aurora, February 2025), and at about 144,000 €
per MW across intraday and reserve (Enervis index): two to three times our perfect-foresight ceiling,
most of it from reserve. So 90.1 % is a share of the day-ahead slice, not of what a German battery
earned. **A day-ahead share of such a battery is not comparable either:** a battery that also sells
reserve holds part of itself back, so its day-ahead slice understates what day-ahead alone pays.
**Day-ahead alone, one figure:** 89 k€ per MW for 2025 (PortfolioEnergy, method mostly unstated).
It sits above our ceiling, and every known difference points that way (higher efficiency,
quarter-hours from October 2025, perhaps no wear charge), so it is a direction, not a check. **No
published figure plans on a forecast**, so the capture rate has no outside counterpart. **The one
candidate for a like-for-like check** is the ISEA index (RWTH Aachen), which also scores the
day-ahead auction alone with hindsight, on the same zone, data and battery size; its headline
"Cross-Market" covers FCR, aFRR and continuous intraday only. Its 90.25 % round trip, missing wear
charge and cycle cap pull in different directions, so only our ceiling re-run on its settings over
the overlapping months (from late 2024) would make it a check: noted, not built. Nothing already read
was changed.

**What stage 5 starts from.** A chain that runs end to end on stored forecasts, every number on this
page regenerated by a command. Its first decision is what a scheduled run would send each morning:
LEAR's plan with strict bids (the headline, one daily refit, a range built for it), or the average
(more money on both readings, but three daily refits and no range of its own yet). And the first
thing to watch for drift is already known: QRA's bands ran narrow in the dearest months of 2024.

**Decided 27 October: three additions, in this order.** First, **our euros against published revenue
figures for German batteries.** Stage 4's numbers have not yet been compared with anything outside this
project, and everything after builds on them. Second, **a one-page summary at the top of this README**,
for a reader who wants the result before the detail. Third, in stage 5, **a small web page**
(Streamlit). Past results come first: pick a day and see the forecast, its range, the real price, the
battery's plan and what it earned. Tomorrow's forecast follows once the daily run exists. The page
reads a small data file kept in git, because the stored runs are not, and a clean clone must show the
same thing. Rejected: the summary first (it would need rewriting if the check finds something); a page
with tomorrow's forecast only (nothing to show until the daily run is built).

### Parked on purpose

Recorded so the reasoning survives, and so nobody re-opens them without new evidence.

| Parked | Until | Why |
|---|---|---|
| **CatBoost, Random Forest** | **closed 26 Oct 2026** | Parked because capture rate may not rank models the way rMAE does. Stage 4 settled it: it does not (on 2023 the straight line, worst by error, earned as much as LEAR and the tree), but one year cannot tell models apart within about 1.5 points, so two more would land in the same unresolved band. They would matter only as members of the average, and as trees they would likely miss in the same hours as ours. A neural net, the field's partner for LEAR (Lago et al. 2021), is the candidate if the average is ever extended: after stage 5, not before |
| **Experiment tracking (MLflow)** | **unparked 5 Oct 2026**, built 7 Oct 2026 | Parked because no run could be lost: each regenerates in seconds. Reopened by a different question, whether runs can be compared side by side. Stage 2 compares several refitting variants, and the significance test needs every hour's forecast, which the score file does not keep. `reports/scores.csv` stays the record, because it is in git; MLflow is where runs are compared. `just train` now also logs one run per forecast to a local `mlflow.db`, each stating its time convention and keeping the hourly forecasts its score came from (`src/tracking.py`). They live in `reports/mlflow/`, which git ignores: MLflow records this machine's full path inside. View them with `.venv/bin/mlflow ui --backend-store-uri sqlite:///reports/mlflow/mlflow.db --port 5001` and <http://localhost:5001>; on macOS the default port 5000 belongs to AirPlay, which answers 403 |
| **A second data source for the 37 missing load-forecast days** | closed, not parked | Dropping *all* of 2018 moved the score by nothing, so 888 hours of it cannot matter |

### The plan as a page

The same plan, shareable and refreshed whenever a stage closes:
<https://claude.ai/artifact/Mysse8XGB4exGFykeDcmYm>. This README is canonical; the page is the form
that travels. The version that stood until 2 October is archived unchanged as a dated snapshot and is
not maintained — [docs/worklog.md](docs/worklog.md) records both links and which is which.

### Roughly when

Re-estimated on 7 October from what the stages actually took — seven working days for stage 0,
six for stage 1 — at about three and a half working days a week.

**Stage 3 closed on 19 October**, the week the estimate gave, with the window chosen and the
held-back years read once. Stage 4 started 20 October by settling its one open decision (an
unfilled order is handled as a loop block, buy and sell together or not at all) and building the
perfect-foresight ceiling. On 21 October each run was set to plan one day at a time and the
first capture rate came in. On 22 October the exchange's rules were read from EPEX's own documents,
each day was set to end empty (LEAR 91.0 %, the naive rule 79.5 %), and the bids' shape was decided:
one loop per round, the strict fill rule leading. On 26 October the limits were set from the range at
break-even and the bids' first capture rate came in: 81.0 % strict, 92.2 % pair, against 91.0 % for
the fixed schedule. LEAR's lead over the naive rule in euros was then tested day by day and is not
chance (p 1.4 × 10⁻¹⁷). The same day the three stored models were planned side by side: money does
not rank them as error does, and their average keeps 93.9 %. What remains is the years held back,
read once, with what gets scored fixed beforehand.
**Stage 4 closed on 27 October**, the week before the estimate, with that reading: 90.1 % strict as
the headline, and the average's lead held. Before stage 5, about a day: the revenue check and the
one-page summary (decided 27 October). The revenue check was done on 30 October, recorded as a
direction: published figures cover more markets or state too little to reconcile. The summary at the
top followed the same day; the rest of this README is to be rewritten in its plain style. Stage 5
grows by its web page, to about a week and a half.
**Stage 2 closed on 14 October**, about a week ahead of that estimate, after running longer than
first planned: the 24-hour grid, MLflow and the significance test went in front of recalibration.
The later stages keep their estimates and move forward with it. Stage 4 is the least certain,
because the optimiser does not exist yet, and since 15 October it also bids with limit prices
rather than only committing one schedule.

| Stage | Estimate | Ends around |
|---|---|---|
| 2 | done | 14 October 2026 |
| 3 | done | 19 October 2026 |
| 4 | done | 27 October 2026 |
| 4½ | revenue check, summary done 30 Oct; README rewrite ~½ day | week of 2 November 2026 |
| 5 | ~2 weeks, then the four-week trial | around 13 November 2026; trial to mid-December |

### Decided 30 October: what the daily run sends

**The average of the three forecasts, as a fixed plan without limits; LEAR's plan if any of the three
fails.** Read from numbers already measured, nothing new computed: on 2024–25 the average kept 94.4 %
of the ceiling, LEAR's plan sent without limits 93.0 %, LEAR's strict bids 90.1 % (94.0 % pair). The
average's lead over LEAR was found on 2023 and confirmed on 2024–25 (p 0.00013). Under the strict rule,
limits cost more than they save on both readings: on 2024–25 they avoided 1,376 € of losses and gave
up 5,197 € of good rounds. The average has no range of its own, so it can only go without limits.
LEAR's QRA range is still computed each day, for the drift checks, not to set bids. Rejected: LEAR
with strict bids (the headline, but about 4 points below the average); LEAR without limits (one model
instead of three, 1.4 points below). **What it changes:** the daily run sends something other than the
headline configuration; the headline stays as read on 27 October, because it is what was fixed before
the reading. **Stated limits:** unlimited orders accept any price, so some rounds lose money (already
inside the 94.4 %); three models are three things that can fail before noon, hence the fallback.

### Decided 31 October: how stage 5 is built

**The page comes first, then the daily run, then drift checks, then the rerun from scratch.** The page
is what a visitor sees, and past results are enough to fill it. Ten decisions, each taken with the
user, alternatives rejected beside them.

**What is already there, found before planning.** The cache ends on 31 December 2025: the pull always
fetches the whole history to a fixed end, on purpose, so a revision anywhere shows up. So ten months
of 2026 have been seen by no model and no decision. `features.build()` already gives tomorrow a row
with forecasts and no price. The repository is public, so a forecast committed before the auction
closes carries a timestamp anyone can check.

**One rule across every piece: one function forecasts one day.** The 2026 replay and the daily command
both call it, so ten months of replay are also the test of the daily code.

| Decision | Chosen | Rejected |
|---|---|---|
| Order | the page on past results (2023, 2024–25), published; the daily run and drift feed a second version | the daily run first |
| Where the page lives | Streamlit Community Cloud, from the public repository; it sleeps after 24–72 h without visitors and costs nothing between | local only |
| Charts | Altair, pinned: it layers price, forecasts, range and the battery's hours in one chart | Plotly (one more library); Streamlit's quick charts (cannot layer) |
| What the page reads | one ~1 MB parquet for 2023–25 from `just page-data`, committed, its totals tested against `reports/capture_scores.csv` | CSV (~5 MB); 2023 only |
| How the daily run runs | `just tomorrow` by hand, then a **four-week trial** on a GitHub schedule with its end date inside the job | on demand only (no proof made before noon); scheduled without end (uses resources whether anyone looks) |
| 2026 | replayed once, 1 January to the last cleared day, **scored once** on stage 4's list, fixed here before looking | warm-up only; left alone |
| Its data | `just pull recent`: the last two weeks to tomorrow, appended; the full `just pull` still checks all history | the full pull every morning (~20 min) |
| Drift signals | the share of prices inside the 80 % band, and rMAE against the field's rule, both over 28 days, thresholds set on 2023 alone | money over 28 days (a month cannot separate gaps under ~1.5 points a year cannot) |
| When one fires | a flag, on the page and in the command's output; nothing switches | falling back to LEAR or naive (the models already refit daily) |
| The rerun from scratch | a fresh clone and pull in a separate folder, the README's *Reproduce it* list, a committed command that reports how far each number and the raw data moved | compared by hand (cannot be regenerated); Docker now (no sign yet that the operating system matters) |

**What the 2026 replay scores, fixed before it runs:** stage 4's list unchanged. The ceiling; the
average, LEAR, the tree, the line and naive as fixed plans; LEAR's bids under the strict and the pair
rule; each lead tested day by day. Read once, by `just final-score 2026`, its rows marked as the first
reading. A new constant `LIVE_START = "2026-01-01"` in `config.py`; the split dates do not change, so
every published number stays valid, and a test shows the 2018–2025 frames unchanged once the cache
reaches 2026.

**Each morning settles before it forecasts.** The auction for day T clears at about 12:45 on T−1, so on
the morning of T, when tomorrow is forecast, T's prices are out. `just tomorrow` downloads the recent
end, fills in the price, the error, whether the price fell inside the band and what the plan earned
for the rows that now have one, then writes tomorrow's row. The trial asks: does the live run behave
like the replay? It cannot rank models: four weeks is one window of the drift signals. Each run also
records whether tomorrow's wind and solar forecast was already published (open item 12, on real
mornings).

**What "reproducibility" measures**, stage 5's headline. Whether a stranger following the README from
scratch gets our numbers, at three levels: the same machine and data give the same numbers; a fresh
clone with a fresh pull lands within a stated distance (ENTSO-E revises old data, so the answer is a
size, not yes or no); every forecast the daily run sent traces to the commit and the data it was made
from. The rerun counts as a second look at 2024–25, so it writes only inside its own folder.

**Stated limits.** The 2026 replay uses forecasts as published now, not as they stood each morning;
the trial's rows are the first that record what was known at the time. Stage 5 closes when the trial
is switched on; its four weeks are reported when it ends. The estimate grows by the page and the
replay, from about 1½ to about 2 weeks.

### Built 31 October – 2 November: the web page, published

**Live at <https://battery-storage-backtest-aqevrymuvf2pb9jrjpmxc9.streamlit.app/>**, built from the public repository by Streamlit Community Cloud. It reads one
committed file, `reports/page.parquet` (`just page-data`, 26,304 hours, 2.6 MB, not the ~1 MB
estimated), rebuilt from the stored runs by the same functions stage 4's reading used. A test holds
its 2024–25 totals to `reports/capture_scores.csv` to the cent and its 2023 shares to this record;
settling plans at their own forecast, planted on purpose, failed it (and showed naive at 105.8 %).

**Decided with the user, after a first version they could not read without context:** money first,
in euros (*about 60,400 € a year, 90 % of the maximum*); one plain term, *the maximum*, defined once;
the 94.4 % in its own box, *Why 90 % and not 94 %*, read rather than hovered over; then *what earns
the money* across all days; then one day to explore, last. Rejected: two equal headline numbers;
the 94.4 % only further down; the day view before the all-days evidence; the dots as the main chart.

**Found while building it, all from data already scored.** How far the average forecast missed on a
day says almost nothing about the share of the maximum it kept: rank correlation −0.02 on 2023 and
on 2024–25 (days whose maximum was under 25 € left out: 22 and 58). Cut into four equal groups by
miss, a typical day kept about 97 % in every group on 2024–25, and about 96 % on 2023. On 11 December 2024
the forecast was off by 100 € per MWh and kept 100 %; on 9 July 2024 off by 8.5 € and kept 75 %.
The day view's shaded range is LEAR's, so it is drawn only beside LEAR's own line, behind a switch.

**A bug the tests could not see.** On the hosted page the battery chart drew nothing: Streamlit fits a
chart's title and legend inside the height it is given, and 150 pixels left no drawing area. The
pictures checked before had come from a separate renderer that drew the bars. Every page change is now
looked at in a real browser before it is reported, and a test pins the height of every chart with a
legend (planted back at 150 pixels, it failed). A test also catches the repeated 02:00 hour on a
25-hour day, after a first version of it let that bug through.

**Revised 2 November, after a second reading by the user.** The equal bars said "nothing changes",
which a chart cannot show well, and the buttons below them changed a day out of sight. Part 2 now
sets two pictures side by side on one scale: days sorted by how far off the prices were (flat, about
97 % kept on 2024–25) and days sorted by how well the forecast ranked the day's hours, cheapest to
dearest (rank correlation within the day): a typical day kept 90 %, 96 %, 98 %, 99 % from the
quarter ranked worst to the quarter ranked best (93 %, 95 %, 96 %, 98 % on 2023). Two days drawn
in place, chosen by rule: 3 September 2024, off by 47 € per MWh with the order right, kept 100 %;
22 February 2025, off by 9 € with the order less right, kept 78 %. The average ranked the hours
better than LEAR alone on 62 % of days on 2024–25 and 68 % on 2023, which the page states. "Our
forecast" and the other names now carry a plain explanation behind a "?", and a panel *How our
forecasts work*. **Rejected:** a chart of the money left to win (decided text only: the page states
the ~3,700 € a year between the average and the maximum in words); charts of other markets'
published figures (different methods, units and years).
**Open:** the user is not yet sure about the two charts side by side; revisited at the start of
the next session.

**Revised 3 November (`126151e`): one day first, then four numbers.** Starting from what a reader
should take away, *the order of the hours earns the money, the exact price barely does*, Part 2 now
opens with that sentence, then the two days drawn full width as Part 3 draws a day: prices above, the
battery's hours below, best plan beside the forecast's. 3 September 2024 traded in 9 of the best
plan's 10 hours (911 of 914 €); 22 February 2025 saw the morning rise as too small to trade and
matched 3 of 9 (80 of 103 €). Then every day split in half twice, by the median of each measure; a
typical day kept, on 2024–25:

| | prices off by under 11 € | over 11 € |
|---|---|---|
| hours in the right order (better half) | 98 % | 99 % |
| less in order (worse half) | 94 % | 94 % |

On 2023: 97 % and 98 %, 95 % and 94 %. **Found first and stated on the page:** in euros, days far off
did leave more behind (about 2,300 € a year against 1,200 € on 2024–25), because they were days of
high prices with more to earn; the share holds, the euros do not. A test holds the fixed sentence to
the four numbers on both periods (the order's gap more than twice the miss's); swapping the two
measures, planted, failed it. **Rejected:** the ranking chart alone with the flat one as a sentence
(still quarters to decode before any day is seen); the table alone (no concrete day); both dot charts
kept and fixed (the two middle labels the browser dropped, and the comparison still left to the
reader). The battery legend now stacks its two entries, which the browser showed cut off at phone width.

### Built 3 November: the data reaches today (stage 5, step 4)

**The cache now runs to the end of tomorrow, and not one 2018–2025 value moved.** Built in three
commits, each tested on its own:

- **A test first** (`dadaaf5`): a frame shaped like the cache at the turn of the year (quarter-hours,
  the autumn clock change, October's and December's holidays, the one stray price quarter-hour past
  2025) is built twice, once as cached on 17 September and once reaching February 2026. Every
  2018–2025 row of the hourly frame and the day table, and every split, must come out identical.
  Two bugs planted on purpose failed it: residual load centred on its whole-history mean, and a
  holiday calendar that stops a year short.
- **The pull's end moves to tomorrow** (`5905b8d`): worked out when the pull runs, on the Berlin
  clock, two calendar days on from today's midnight. Counting 48 hours instead, planted, failed both
  clock-change cases.
- **`just pull recent`** (`ba451ee`): fetches from two weeks back, or from where the cache ends if
  that is earlier (decided with the user), and lays the fetched stretch over the cache before the
  usual save, so a value rewritten inside it is still caught and the old copy kept. Rejected: always
  two weeks back, which would leave a hole after any pause longer than that. Planted: the later of
  the two starts (three tests failed); cached values winning the overlap (the revision test failed).

**Transparency, stated before the pull changed.** Contract 2: the split dates did not move; every
script that produces a published number reads the years through `cfg.split`, stops at an explicit end
date, or clips at 2025 (`explore.local`), so none needed a change. Contract 5: 2026 is all
quarter-hours, which `to_hourly` already averages, and its clock changes go through the same
`to_slots`. `LIVE_START` waits for the 2026 replay, the first code to read it.

**The pull, 3 November.** The full pull extended four series with nothing rewritten (prices +29,471
quarter-hours to the end of 4 November, load forecast +29,568, wind and solar +29,472, actual load
+29,422; no copy archived) and was stopped by a one-hour limit during actual generation, which
`just pull recent` then filled in 2½ minutes (+29,430, the other four `unchanged`). **Checked on the
real cache:** fingerprints of the hourly frame, the day table and each of their three splits, taken
before the pull, came out identical after it. Every published number still rests on the same inputs.

### Found 3 November: ENTSO-E publishes tomorrow's wind and solar forecast after the auction closes

**Open item 12's trigger fired** ("stage 5 runs live and has to fetch it before noon"). On 3 November
ENTSO-E had no wind or solar forecast for 4 November at 13:39 and at 13:56; checked every ten minutes,
it was absent at 18:02 and present, all 96 quarter-hours, at 18:15. On 4 November at 14:15 the
forecast for 5 November was again absent, while that day's prices had cleared and its load forecast
was there. The legal deadline is 18:00 on D−1 (Regulation 543/2013, Art. 14(1)(d)); two mornings of
two, ENTSO-E's copy arrived at it, about six hours after gate closure.

**What it means, stated without smoothing.** Every model reads the wind and solar forecast for day D.
ENTSO-E's copy of it was not public at 12:00 on D−1 on either day observed, so the catalog's claim
"D-1, before gate closure" does not hold for this source in practice. The comparisons between models
stay fair, since all used it alike; the **level** of every published score, and of the 90.1 %, rests
on an input the live run cannot fetch from ENTSO-E in time. The working assumption from 8 October, that
an equivalent forecast is at hand by noon from the TSOs or a vendor, is unverified. Two days do not say
how often; ENTSO-E stores no publication time, so the past cannot be checked this way.

**Decided with the user: measure the cost first**, on 2023 alone: refit LEAR and the average with
day D's wind and solar replaced by what was public by noon (the D−1 and D−7 forecasts LEAR already
sees), plan the battery on it, and compare rMAE and capture rate. No held-back year is read. Then
decide what the live run uses. Rejected for now: looking for an earlier source first (settles the live
run, not how much the backtest depends on it); recording it and carrying on (the trial would have to
run after the auction closed). Not changed today: the catalog and `features.py`, because marking the
series unknowable would stop every model from importing before the cost is known. The README and the
page now state the limit instead of the claim.

**Checked again, 5 November.** At 12:14 ENTSO-E had no wind or solar forecast for 6 November. The load
forecast was there, all 96 quarter-hours; the day's prices were not yet (they clear at about 12:45).
Three mornings of three now. The session ended before 18:00, so the arrival was not watched.

**Where traders get it before noon** (researched 5 November, about 20 minutes, pages read in full
where linked):

| Source | Published | Free | Past values checkable against ENTSO-E's |
|---|---|---|---|
| The TSOs' own pages ([TenneT](https://netztransparenz.tennet.eu/electricity-market/transparency-pages/transparency-germany/network-figures/actual-and-forecast-wind-energy-feed-in), [50Hertz](https://www.50hertz.com/en/Grid-Data/Wind-power); Amprion and TransnetBW not read) | made in the morning, published at 18:00: TenneT's wind forecast is "estimated at 8 a.m. for the following day" and "published daily at 6 p.m."; 50Hertz's is "always those of 09:00 hrs the previous day", published "daily at 18:00" | yes (50Hertz: "publically available"; TenneT does not say) | probably: 50Hertz offers a CSV "including past values" and an archive; one control area against ENTSO-E's figure for it would show whether they are the same numbers. Not checked |
| [netztransparenz.de](https://www.netztransparenz.de/en/Renewable-energies-and-levies/Voluntary-publications/Wind-and-solar-energy-forecast-until-15122022) (the four TSOs together) | by 18:00 on D−1, the legal deadline ([EEV § 3 No. 1](https://www.gesetze-im-internet.de/ausglmechv_2015/__3.html)) | yes, CSV download | no: it covers only the plants the TSOs sell themselves, net of everything sold directly, so a part of the fleet. Its separate day-before forecast stopped on 15 December 2022 |
| [SMARD](https://www.smard.de/en/new-forecasted-photovoltaic-and-wind-generation-in-one-208720) (Bundesnetzagentur) | "by 6pm each day" | yes, download | the same TSO figures; no earlier |
| [EEX Transparency](https://www.eex-transparency.com/news/market-information/detail/eurowind-publishes-wind-and-solar-power-data-on-eex-transparency-platform) (forecaster EuroWind) | 18:00 on the free platform; "available as early as at 11:00 in the context of the information products" (updated 8:00, 11:00, 18:00) | 11:00 copy: no, a [paid subscription](https://www.eex.com/en/market-data/eex-group-datasource/eex-group-transparency-data) | back to 17 August 2016, but a different forecaster, so compared by error, not matched. Whether the history keeps the 11:00 version or the later update is not stated |
| Vendors ([Volue](https://volue.com/news/introducing-ai-weather-based-fundamental-wind-forecasts), enercast, [energy & meteo](https://www.emsys-renewables.com/products/power_forecasts/market-forecasts-wind-solar.php), Meteologica) | several times a day; Volue refreshes four or more times from the global weather runs | no | only if the archive keeps the time each forecast was issued; energy & meteo supplies past forecasts on request |
| Weather instead ([Open-Meteo Previous Runs](https://open-meteo.com/en/docs/previous-runs-api)) | fixed lead of 1–7 days | yes, non-commercial | most models from January 2024 only (GFS from March 2021), so not 2023; and it needs a model from weather to power. Not pursued |

**What that changes.** The forecast in our data is not an evening forecast. The two TSOs read make it
at 08:00 and 09:00 and only publish it at 18:00, so the weather it rests on was known before noon. A
trader buys an equivalent from a vendor before the auction. So the level of every score rests on a
forecast that existed at decision time, just not for free. **Not verified:** when Amprion and
TransnetBW make theirs, when solar is made, and whether a vendor's 11:00 forecast is as accurate (likely
close, since both start from the same night's weather runs; not measured).

**Decided with the user, 5 November: the backtest stays as it is, and the 2023 measurement is
dropped.** It would have measured a forecast that no professional would trade on. The four-week trial
runs after 18:00, once ENTSO-E has the forecast, and forecasts day D from the same inputs as the
backtest (prices 24 hours back or more, so day D's price, already cleared, is never read). It then
tests the machinery on new days; it no longer proves a forecast made before the auction, and the
README and the page say so. Rejected: the 2023 refit with yesterday's forecast standing in (it sizes
the cost of having no paid feed, which a trading desk does not face); a trial at 11:00 on free inputs
alone (its scores would not compare with the backtest's); buying a feed (outside this project).
Still to do: the catalog's publication text for wind and solar ("D-1, before gate closure") should
say made in the morning, published at 18:00.

**Decided with the user, 5 November: the trial never fails for want of an input.** It starts at 19:00
Berlin time, an hour after the legal deadline (the four weeks fall in winter time, so no clock change
moves it). An input counts as there only when day D is complete, all 96 quarter-hours, not merely
present. If one is missing, it tries again every hour, at 20:00, 21:00 and 22:00. If the wind and
solar forecast is still missing after the last try, it sends the plan from the simple rule (yesterday's
price Tuesday to Friday, last week's Saturday to Monday). That plan needs only prices that were out by
12:45 and already cached the evening before, so it works even when ENTSO-E is down. The day is marked
*fallback: input missing*, scored apart, and the trial counts how often it happened. The order of
fallbacks: the average of three; LEAR's plan if one model fails (decided 30 October); the simple rule
if an input is missing. Rejected: 21:00 and one try (one outage loses the day); 18:30 with tries to
23:00 (more runs finding nothing); retries every 30 minutes (the user's choice: hourly is enough at
this deadline); skipping the day (gaps in the record, a battery idle); yesterday's wind and solar as
a stand-in (the models never learned from it, so untested). Not observed, so not built for: GitHub
starting a scheduled job late or not at all; the hourly tries also cover that.

**Watched 5 November (recorded 6 November): the arrival, a second time.** Checked every ten minutes
from 12:50, ENTSO-E's wind and solar forecast for 6 November was absent at 18:02 and complete, all
96 quarter-hours, at 18:13. The same window as on 3 November (18:02–18:15). Both arrivals fall before
the trial's 19:00 start, with three-quarters of an hour to spare. Two evenings, so it says nothing yet
about how often it comes late; the trial's record of fallback days will.

### Built 6 November: one day's forecast (stage 5, step 5)

**`scripts/tomorrow.py` forecasts and plans one delivery day, and the 2026 replay and `just tomorrow`
will both call it** (`0ea61c0`). Handed day D and the cache, it returns which inputs for D have
arrived, five forecasts on D's 24 slots (LEAR, the tree, the line, their average, the simple rule),
the battery's plan on D's real hours, and how long each part took. It reuses the backtest's two walks,
handed one day, so the rule "fit on days before D only" lives where it was already tested, and the
plan is `backtest.walk`: one day, starting and ending empty (Contract 4). Nothing is settled or
written: yesterday's earnings and the record are the caller's.

**A test first, because day D's price is in the cache when the live run starts.** It clears at about
12:45 and the run starts at 19:00, so nothing but the code keeps it out. On a synthetic year of
quarter-hours the test plants 9,999 € per MWh across all of D and demands the forecasts and the plan
come out identical. Two bugs planted on purpose failed it: the tree and the line fitted once on the
whole cache (their forecast for D came out near 9,997 €), and LEAR fitted on days up to and including
D. **Contracts:** none changed; the function only reads `features.build()`, `features.day_table()` and
the raw cache, so every published number stays valid. No held-back year was read.

**Which inputs count as arrived** (decided with the user): the newest of each, D's load, onshore wind,
offshore wind and solar forecasts and D−1's price, counted in the raw cache, because averaging up to
hours gives an hour a value from one quarter-hour of its four. A Berlin day needs 96, 92 in spring and
100 in autumn. On the real cache at 12:27 on 6 November, tomorrow had the load forecast (96 of 96) and
no wind or solar (0 of 96). Rejected: counting every day the models read (about 20 counts; a hole in
an older day has not been seen in 2026).

**What happens when one is missing** (decided with the user): nothing is fitted, and the plan is the
simple rule's, with the reason (`input missing: wind onshore 0/96, …`). The caller retries in an hour,
or sends it after the last try. Rejected: forecasting anyway (computed only to be thrown away); raising
an error (the fallback would then live in two places).

**A model stopped by an older input** (decided with the user). LEAR reads D−1's and D−7's forecasts as
clues; the tree and the line read only D's, and nothing LEAR does not. So a forecast for D−1 that came
days late leaves D's counts complete and stops LEAR alone. Then the plan is also the simple rule's,
naming the clue. **This replaces the 30 October rule "LEAR's plan if one of the three fails"**: no
missing value can stop the tree or the line while LEAR runs, so that rule could fire only on a crash,
not seen. Rejected: averaging the two that ran (a pair never scored); keeping the 30 October rule
beside it (a guard for an unobserved failure). **A late forecast is never back-filled live:** the plan
sent stands, because the record says what was known then. The replay reads the cache as it stands, so
there the models run (the stated limit of 31 October).

**Left for the drift step** (decided with the user): LEAR's QRA range, which needs 182 days of LEAR's
own past forecasts; only the replay produces them.

**Found while checking it on the real cache: ENTSO-E rewrote a day-ahead load forecast after the
auction.** `just pull recent` on 6 November reported the load forecast for 4 November revised: 95 of
96 quarter-hours, by 15 MW at the median and 47 MW at most, against a load of about 55,000 MW. It had
first been fetched at 12:57 on 3 November, after that day's auction closed. So the backtest reads the
final version of the load forecast, not necessarily the one standing at noon. One day, under a tenth
of a percent, first seen; noted, not acted on. The old copy is archived, as the pull is built to do.
Actual load and generation were revised too, as expected; neither is an input.

### Decided 9 November: what the backtest claims, and the line that holds at any hour

**The project does not simulate a trading desk acting at noon** (decided with the user). It measures
how much of the day-ahead spread a forecast captures, not whether an operator could have run the
pipeline before the auction closed. So it need not prove that every input was in hand at 12:00 on
D−1: a forecast *of* day D published later on D−1, like the grid operators' wind and solar forecast at
18:00, is acceptable. This is now the reason the backtest stays as it is. The decision of 5 November
is unchanged; its reason then, "the forecast existed at noon, just not for free", is kept as
supporting evidence, no longer as the condition.

**The noon convention stays, for a different reason: comparability.** The 24-hour minimum price lag,
the day table and every published number rest on it, and the field's benchmark models read the
operators' day-ahead forecasts the same way (Lago et al. 2021, epftoolbox; recalled, not re-read for
this entry). Moving the boundary would make new numbers incomparable with ours and with theirs.

**The line that holds at any hour: nothing measured on day D, its price included.** This is not a
matter of strictness. At 19:00 on D−1 day D's price is out; using it, or actual load or generation,
answers the question with its own answer, and the capture rate would pass 100 %. The planted-price
test in `tests/test_tomorrow.py` guards it in the live code, and the deleting-the-future tests guard
the features.

**What it changes:** no code and no number. CLAUDE.md states the framing beside "the decision point
is fixed at 12:00", and Contract 1 names the wind and solar forecast as its one stated exception; the
README's *Limits* says the same in a sentence. **What it does not license:** forecast updates made
after 18:00, intraday information, or anything else published between the auction and the run. Each
would be a new decision, and each would make results incomparable. Rejected: moving the boundary to
the run's start (19:00), which would let such updates in; keeping "a trader could have done this at
noon" as the claim, which could only be shown with a paid 11:00 feed, outside this project.

### Read 10 November: 2026, replayed once (stage 5, step 6)

**The ten months no model had seen, read once** (`just final-score 2026` at `95ecf1a`, rows in
`reports/capture_scores.csv` labelled `2026`, "8 2026 rows recorded. This is the first reading.").
Every day from 1 January to 31 October went through `scripts/tomorrow.py`, the code the evening run
will call, and was planned and settled on stage 4's list, fixed on 31 October before looking.

| Share of the ceiling | 2024–25, held back | **2026, replayed** |
|---|---|---|
| Ceiling: perfect foresight, wear included | 134,077 € (183 € a day) | 76,798 € (253 € a day) |
| **Bids on LEAR, strict rule** | 90.1 % | **93.1 %** |
| Bids on LEAR, pair rule | 94.0 % | 97.0 % |
| LEAR, fixed schedule | 93.0 % | 96.5 % |
| Average of the three, fixed schedule | 94.4 % | 97.2 % |
| Straight line, fixed schedule | 92.8 % | 96.0 % |
| Tree, fixed schedule | 92.2 % | 95.0 % |
| Naive rule, fixed schedule | 84.9 % | 88.9 % |

**What held, a third time.** LEAR beat the naive rule on 228 days and trailed on 62, 19.19 € a day
(p 2.2 × 10⁻²³). **The average beat LEAR on 125 days and trailed on 93**, 1.95 € a day (p 2.7 × 10⁻⁶):
found on 2023, confirmed on 2024–25, and now on months nobody had looked at. Neither the tree nor the
line earned more than LEAR (p 1 and 0.95). Limits again cost money under the strict rule (3.4 points
against the plan sent as is) and added a little under the pair rule (0.5). No round that went through
lost money (313 and 401 of 434), and no run beat the ceiling on any day.

**Every share is higher than on 2024–25, the naive rule's too** (+4.0 points), and the ceiling earned
253 € a day against 183 €. The naive rule only looks up old prices, so its rise cannot come from a
model seeing what it should not: the days themselves were easier to read. The same pattern as from
2023 to 2024–25; why is not tested. Hunted for hindsight before believing it: LEAR's walk of
3 July – 31 December 2025, which the range's first windows rest on, matched stage 2's stored reading
forecast for forecast on all 182 days; no day fell back; the tests plant 9,999 € on a replayed day and
show its forecasts, range and plan unchanged, with two planted bugs failing them (the range learning
from its own day; plans paid at their own forecast).

**How long it took:** 7,537 s on the wall clock (about 2 h 6 min). Inside the run: 304 days through
`forecast_day` 934 s (LEAR 712, tree 212, line 4, plans 2), LEAR's half year before 415 s, QRA's four
windows 5,491 s (28 days 1,042; 56 days 1,191; 91 days 1,363; 182 days 1,895), the battery 17 s. The
11 minutes between the two totals are not in the imports (1 s) or the inputs (0.2 s); the likeliest
reason is the laptop sleeping, which macOS's run clock does not count, not checked. The 15 minutes in
the plan had left the range out. One day costs about 3 s to forecast and plan, and about 18 s more
for its range: the 20–25 s estimated on 30 October, now measured.

**Stated limits.** The replay reads forecasts as published now, not as they stood each evening
(ENTSO-E rewrote one load forecast after its auction, 6 November); wind and solar arrive at 18:00 as
in every year. Ten months can rank the average against LEAR, not the single models against each
other. The headline stays the 90.1 % fixed before stage 4's reading; this reading is beside it.
Nothing was changed after it.

### Decided 12 November: the trial before the page's second version, and when stage 5 closes

**The four-week trial is switched on right after the drift checks**, around 20 November, and the page's
second version and the rerun from scratch are built while it runs (decided with the user). This
changes the order fixed on 31 October, where the trial came last. The trial is the step that needs
calendar time rather than working time, so starting it early shortens the stage by about a week.

**Stage 5 now closes on its headline, the rerun's result** (around 27 November), not when the trial is
switched on: with the trial first, closing at switch-on would close the stage before its own number
existed. The trial's four weeks are reported when they end (around 18 December), as already planned.

**While the trial runs, the forecasting code is frozen**: `scripts/tomorrow.py`, `src/features.py`,
`src/models.py` and `src/backtest.py` stay as switched on, so the four weeks test one version of the
code. A fix for a bug the trial hits goes in, dated in the work log; each row already carries its
commit. The page and the rerun touch other files.

**The re-estimate behind the dates.** Steps 1–6 took 31 October to 10 November, one to two working days
each, at the 3½ working days a week this project has kept since 7 October. Left: `just tomorrow` (1½–2
days), drift checks (1), then beside the trial the page's second version (1–2) and the rerun (1–1½,
about 7¾ hours of computing: the README's 5.7 hours and 2 more for 2026). Rejected: stage 5 around 26
November with the trial last, to about Christmas; a week of slack on top of that.

### Decided 12 November: what `just tomorrow` does each evening (stage 5, step 7)

**One evening, in order** (decided with the user): pull the recent end; settle every row whose day now
has its price; forecast tomorrow through `forecast_day`; write tomorrow's rows. Real prices enter only in
the settling step (Contract 3).

| Decision | Chosen | Rejected |
|---|---|---|
| Where the rows live | `reports/daily.csv`, committed: 24 rows a day on real hours, the page file's columns plus when and from which commit each was made, what the plan rests on and why; price and earnings blank until the next evening fills them in, git keeping what was written first | two append-only files (every reader must join them); parquet (git cannot show what changed, so the committed-before-the-day proof needs a tool) |
| Tomorrow's range | each evening LEAR re-forecasts the 182 days before tomorrow, then QRA's four windows for one day, about 7–8 minutes; needs only the raw cache, and covers 1–19 November, which neither the replay nor a daily run did | LEAR's past forecasts read from the replay's MLflow run and earlier rows (about 20 s, but MLflow lives on this machine only); no range until the drift step |
| An input incomplete | nothing written and a "not yet" exit code the scheduler retries an hour later; with `--last-try` the simple rule's plan, flagged with its reason; settling happens either way | write the simple rule's plan at once and overwrite it later (a sent plan rewritten, against "the plan sent stands") |
| What is settled | the five fixed plans and the ceiling, the sent one (the average) marked, so the trial sets beside the replay like for like; no bids, since nothing sends them | the sent plan and the ceiling only |

### Decided 16 November: the schedule straight after `just tomorrow`, for continuity

**The four-week trial is switched on as soon as `just tomorrow` has run once on real data**, before the
drift checks (decided with the user). The user cannot run it by hand every evening this week, and a
record with gaps where nobody was at the laptop says more about a calendar than about the pipeline. So
the plan of several hand-run evenings first is dropped; instead the first scheduled evening is started
by hand from GitHub's page and watched, and from then on it runs itself.

**Moved beside the trial: the drift checks**, with the page's second version and the rerun. They read
the rows the trial writes (forecasts and the 80 % band are in them from the first evening), and they
live in their own file, so the forecasting code frozen during the trial (12 November) stays frozen. The
first drift flag needs 28 days of rows, so it cannot fire inside the trial's first four weeks from trial
rows alone; it reads the 2026 replay's rows before them.

**Still open, decided before the workflow is written:** where the data cache lives on GitHub's machine,
which starts with no `data/raw` (gitignored, 71 MB) and no MLflow, and how long downloading the three
series the forecast needs takes when that cache is empty. The four weeks and the end date inside the job
are unchanged.

**Dates, re-estimated.** Trial on around 19 November, to around 17 December; stage 5 closes on the
rerun's result around 2 December. Rejected: keep the 12 November order (trial after the drift checks,
with evenings by hand until then); run the schedule on this laptop (it must be awake at 19:00, and its
logs prove nothing to anyone else).

### Decided 16 November: the trial's workflow on GitHub (stage 5, step 8)

**Measured first, and the measurement failed.** Downloading the three series the forecast reads, into
an empty folder, was tried twice at about 13:50 and 13:56: both times ENTSO-E answered 599 partway
through the price history (the second after 8 minutes, at 2021–22), and a three-day request failed the
same way at 14:05. So a from-empty pull has no time yet; what it showed is that it asks for about eight
years, one year per request per series, and any one of those can fail. A cached evening asks for two
weeks.

| Decision | Chosen | Rejected |
|---|---|---|
| Where the data lives | GitHub's cache: each evening restores the newest `data/raw`, pulls the last two weeks and saves a new copy (71 MB of 10 GB); the first evening fills it from empty | download from empty every evening (about 35 requests a night, and no revision can ever be seen, since nothing is kept to compare) |
| What is retried | exit 3 (an input short) **and** exit 2 (the pull failed), hourly from 19:00, `--last-try` at 22:00; if the pull still fails then, the cache as it stands, so every evening ends with a row | exit 3 only, as decided 12 November: an outage (9 September, 16 November) or a revision (4 November) both end the pull with exit 2, and the evening would leave no row |
| Where the loop and the end date live | `scripts/trial.py`, called once per evening; tested with a fake evening and no clock | a shell loop in the workflow file (no test can reach it); four scheduled runs at 19–22:00 (four places to keep in step) |
| When it ends | the last forecast is written on 13 December, for 14 December; the evening of 14 December pays it and forecasts nothing; after that the job does nothing | 17 December, from the plan's dates before the trial moved to tonight |

**A second run on an evening already written does nothing.** Tonight's first evening is started by
hand and the schedule fires at 19:07 too; without the check the second run would forecast for 8 minutes
and then fail on "already written". The plan sent stands either way (`tomorrow.write` refuses).

**Scheduled at 18:07 UTC**, which is 19:07 in Berlin until summer time; GitHub's timer is UTC only, and
the trial ends before the clocks change. Seven minutes past, because GitHub delays runs queued on the
hour. The ENTSO-E token is a repository secret, which GitHub masks in the public logs; that matters,
because ENTSO-E's error messages print the request with the token in it.

**Then decided: the trial pulls only the three series the forecast reads** (price, load forecast, wind
and solar forecast). The manifest showed both actuals revised on 6 November, the one recent pull after a
gap (142 and 215 hours), and under the retry rule a revision is an hour's wait; the actuals are also the
slowest download from empty. `scripts/trial.py` makes the pull and runs `tomorrow` on that cache, so
`scripts/tomorrow.py` is unchanged and `just tomorrow` by hand still pulls all five. Rejected: all five,
as `just tomorrow` does. **The from-empty time, from the manifest instead:** until 3 November every pull
fetched the whole history, the same work as an empty cache, and the three took about 10 minutes on
16 September and about 40 on 3 November.

### Found 17 November: GitHub fired the first schedule 7¾ hours late

**The 19:07 slot on 16 November never ran; one scheduled run started at 02:50 Berlin on the 17th**
instead, with no token yet (the secret was added later that morning), so each try's pull failed at
once, the last try fell back on an empty cache and stopped with exit 1, and nothing was written. Had
the token been there, the run's "tomorrow" would have been the 18th, whose wind and solar forecast was
15 hours away: its fourth try would have sent the simple rule's plan, and the plan sent stands, so the
real evening would have found the 18th already written.

**Decided with the user: an evening window and two slots.** `scripts/trial.py` runs only if started
between 18:00 and 19:59 Berlin, and fixes the delivery day at the start, handing it to
`tomorrow.evening` rather than letting each try read the clock: four tries after a slow pull (42
minutes from empty, measured below) could otherwise reach past midnight. The workflow fires at 18:07
and 19:07 Berlin; if GitHub drops one, the other runs, and if both run, the second stops at "already
written". Rejected: the window with one slot (a dropped slot is a missed evening); no change, starting
late evenings by hand (against the point of the trial). **The end date moves a day with the first
evening:** four weeks from 17 November, the last forecast written on 14 December for the 15th, paid on
the 15th.

**The from-empty time, measured.** ENTSO-E refused year-long requests from about 13:50 to 18:08 on
16 November (11 attempts; three-day requests got through from 14:14). Then the three series took 2,504 s
from an empty folder: price 496 s, load forecast 1,146 s, wind and solar 861 s. A full evening from a
fresh clone with the three series cached took 457 s (6 November, range 452 s of it).

### Decided 17 November: how the drift checks are built (stage 5, step 9)

On top of 31 October's two signals (the share of real prices inside the 80 % band, and rMAE against the
field's rule, each over 28 days; a flag, nothing switches), decided with the user before any code:

| Decision | Chosen | Rejected |
|---|---|---|
| When a reading flags | outside 2023's 5–95 % range of 28-day readings: coverage lower than in 95 % of 2023's windows, or the error ratio higher; on 2023 itself about one window in twenty | 1–99 % (a slow drift shows later, and four weeks may never show one); a fixed number such as coverage under 70 % (a guess, not set on data) |
| What comes before the trial's rows | the 2026 replay's hourly table (actual, five forecasts, band; now in the local `replay` MLflow run only) exported once into a committed file, so GitHub reads it too; a window is the last 28 days that have rows, skipping 1–17 November | replaying 1–17 November as well (adds days to a replay fixed at 31 October before it was read); trial rows only (the first flag possible on 15 December, the trial's last day) |
| Where they run | `scripts/drift.py`, as `just drift` and as one step after the evening in the workflow, so each night's log says flagged or not; `trial.py` and the forecasting code stay frozen; the page's second version calls the same function | by hand only (a flag waits for a person) |
| Seeing it fire | once the thresholds are fixed and committed, the detector is read once on 2024–25 and 2026 and reported as is, nothing tuned after: it should flag the narrow bands of 2024's dearest months, the one drift already known | not read (it would only be seen on four trial weeks that may hold no drift) |

**The thresholds are numbers committed in the file, regenerated by a command** from stage 3's stored
2023 range and stage 2's stored 2023 forecasts (Third Law); those runs live in MLflow on this machine,
which is why the numbers are committed rather than computed on GitHub.

### Found 18 November: GitHub's timer ran late three times out of three

The 18:07 and 19:07 slots of 17 November fired at 00:50 and 01:54 on the 18th (6¾ hours late, after
02:50 the night before): both ended in a minute, as the window says, so no wrong plan was sent and no
row was written. GitHub's schedule is best effort, and here it has never once landed in an evening.
**Decided with the user: fire every hour** (`7 * * * *`). Every fire outside 18:00–19:59, and any fire
after tomorrow is written, ends in about a minute, so however late the timer runs, a fire that lands in
the window does the evening; a fire during a running evening waits in the queue, then finds it written.
The cache is saved only when the run pulled (the manifest grew), not 24 times a day. Rejected: an
outside cron service calling GitHub at 18:05 with a token (exact, but an account and a token to keep
for four weeks); fixed slots placed seven hours early (all land at midday the day GitHub is on time).
Not guaranteed: if GitHub skips every fire in the window, that evening is a gap. **The end moves to
16 December** with the first evening, now the 18th: last forecast written on the 15th, paid on the 16th.

**Then decided (18 November): the error signal watches the average**, the forecast whose plan is sent
and paid, so a drifting member shows even when LEAR holds. On one condition, checked first: a stretch
of 2023's stored average is rebuilt with today's `forecast_day` and must match it, as LEAR's walk
matched stage 2 on all 182 days; a threshold is only as good as the forecasts it was set on. If it does
not match, LEAR instead, with the reason recorded. The band signal stays LEAR's (the band is built on
it). Rejected: LEAR alone (verified, and one story with the band, but blind to the members the plan
also rests on); both as a third signal (with each flagging one window in twenty, about one in seven).

### Found 19 November: hourly fires did not help; a Claude routine starts the evening

**GitHub fired the hourly schedule twice in 19 hours** (23:33 on the 18th, 05:06 on the 19th), both
outside the window, so the evening of 18 November was missed: no rows, nothing sent. **Decided with the
user: a scheduled Claude routine ("Trial, evening start", 17:05 UTC = 18:05 Berlin) presses GitHub's "Run
workflow" button** (a `workflow_dispatch` of `trial.yml` on `main`) through the GitHub tools of the
Claude app; everything the evening does stays in the tested workflow and `trial.py`. Tested at 10:53:
GitHub accepted the start two seconds after the call, and the run ended in 59 s doing nothing, as a start
outside the window must. Claude's morning routine had fired at 08:06 for an 08:00 slot. The hourly
schedule stays as a harmless fallback. Rejected: an outside cron service with a token (an account and a
token to keep). **The first evening moves to 19 November**; the end date stays 16 December (27 evenings),
not moved again.

**A morning check, as a second routine** ("Trial watch, morning check", 07:00 UTC): it reads the record
and the runs and posts one comment a morning on issue #1 "Trial watch", OK, PROBLEM, Not started or
Trial over, so a missing comment means the check itself did not run. It writes as the repository's
owner, so GitHub sends no notification for it; a failed workflow still notifies by GitHub's default.
Rejected: a Claude doc (the docs connector is not available in cloud runs, tried twice); push
notifications (sent, never arrived).

### Found 24 November: a hole in ENTSO-E's prices, and five evenings on the simple rule

**ENTSO-E has published no day-ahead price for 21 November 2026** (asked on the 24th: no row for the day;
its one row is midnight of the 22nd), and the 20th's arrived after that evening's run. Every evening ran
in the window and committed before midnight, but only the first (19 November, 67 minutes, the cache
filled from empty) planned on the average. The evenings of the 20th and 21st found yesterday's price
missing; those of the 22nd and 23rd found the models' price lags (48 and 72 hours) and LEAR's clues
reaching back to the 21st. Each such evening retried three times and sent the simple rule's plan at the
fourth try, about 186 minutes, as the retry rule says. The paid prices match ENTSO-E's to the cent; the
22nd's ceiling of 0 EUR is right (a 56 EUR/MWh spread does not pay for a cycle's losses and wear).
Checked in the code before the evening of the 24th: LEAR's walk skips days with incomplete clues, the
range takes the last days that have both a forecast and a price, the hourly models train on complete
rows, so the gap stops only the days whose inputs reach it: 22, 23, 24 and 28 November. The 21st stays
unpaid unless ENTSO-E publishes it while the evening pull still looks back over it (14 days).

**Decided with the user:** the end stays 18 December (the fallbacks are the live run behaving as
designed when data is missing, and belong in the record); the morning check gains a status FALLBACK
(the simple rule sent for missing data, not a fault) beside OK and PROBLEM, expects only the price, the
ceiling and the simple rule's earnings on a fallback day, and keeps a table in issue #1's description,
newest morning first, since GitHub shows comments oldest first and cannot be told otherwise.
Rejected: keeping every fallback a PROBLEM (it then no longer says whether something is broken);
filling the 21st from another source (a second price source for one day).

### Measured 19–24 November: step 7 on real data, the trial switched on (stage 5, steps 7 and 8)

**`just tomorrow`'s code has run on real data every evening since 19 November**, on GitHub's machine,
started at 18:05 Berlin by the routine "Trial, evening start" and checked each morning by "Trial watch,
morning check" (issue #1). The first evening filled the cache from empty and finished in 67 minutes,
on the average with all four models and the range; its rows reached `main` at 19:13. The next four fell
back to the simple rule on ENTSO-E's missing 21 November price (above) and committed between 21:11 and
21:14, before midnight each time. Every paid price matches ENTSO-E's; no plan beat the ceiling. The
trial runs to 18 December (29 evenings).

**Re-estimated with the user: stage 5 closes around 10 December**, not 2 December: the drift checks
(about two sessions), the page's second version (one to two) and the rerun from scratch (about a day
and a half) remain, and nothing is committed while an evening runs. Still before the trial ends.

### Found 25 November: the trial's models rebuild 2023 to the cent (stage 5, step 9, first piece)

**The condition of 18 November holds: the error signal watches the average.** `just drift match`
rebuilt every day of 2023 with the trial's own forecasting step (`tomorrow._models`, the code behind
the evening's arrival check) and compared it with the runs `just train daily` stored in October
(`9b2ed8d`): on all 365 days LEAR, the tree, the straight line and their average came out identical,
largest gap 0.00 €/MWh against a line of one cent, no day stopped, 1,290 s (at `954b73bd`). Two
errors planted on purpose showed at once (LEAR on 728 days instead of 1,092: LEAR up to 20.88 €/MWh
off, the average 6.96, the tree and the line still 0; each day compared with the next day's stored
forecast: every model off), and seven planted bugs each failed a test in `tests/test_drift.py`.

**The arrival check is skipped there, and why.** It counts quarter-hours, and 2023's prices came
hourly (24 a day, not 96), so on 2023 it answers "not yet" for every day. That is right for the
trial, which only reads 2026, and is why the check calls the step behind it. Nothing in the
forecasting code changed; every published number stays valid.

**The band matches too, so the band signal can be set on stage 3's stored range.** The trial builds
its band each evening with `tomorrow.band`, stage 3 stored 2023's with `just quantiles`; the same
pieces, put together by two callers. One band costs about 9½ minutes (LEAR's 182 days before the day,
re-forecast), so all of 2023 would take some 58 hours: decided with the user, `just drift match`
checks the 1st of each month, from 1 January, whose windows reach back into 2022. All twelve came out
identical on all 99 percentiles, largest gap 0.00 €/MWh (6,914 s, at `5c4f298`, against the range at
`b4b9700`; the whole command 2 h 17 min, run in a terminal, since it outlasts a background job here).
Four planted bugs each failed a test (the whole year's LEAR handed to one day; the window ignored; a
day without a band skipped; the first day dropped). Not covered by a test: the line that folds the 99
percentiles into one column by their largest gap (a mean there would pass), read directly in the output.

### Decided 25 November: the two alarm lines, set on 2023 (stage 5, step 9, second piece)

**A reading flags when coverage falls below 0.7098 or rMAE rises above 0.6443**, over the last 28
days that have rows. On 2023 the readings slide a day at a time, as the trial's will: 338 windows,
28 January to 31 December, each line at the 5th or 95th percentile, as decided on 17 November. On
2023 itself coverage fell below its line on 4.7 % of evenings and rMAE rose above its own on 5.0 %.
Coverage counts the hours inside p10 to p90 (edges inside), rMAE divides the average's absolute
errors by the field rule's, both summed over the window (not each day's ratio averaged). From the
stored runs alone, nothing refitted: the price and the field's rule from LEAR's run, the average of
the three, the edges from stage 3's range (refused unless built on the same LEAR). The numbers are
written in `scripts/drift.py`; `just drift thresholds` regenerates them in seconds and fails if they
differ. Rejected: windows that do not overlap (13 in a year, too few for a 5 % line). Seven planted
bugs each failed a test, two of them only after the tests were fixed: a price on the band's edge, and
days whose error ratios differ. **Contracts:** none touched; nothing here reads a held-back year.

### Decided 28 November: the 2026 replay, exported once for GitHub (stage 5, step 9, third piece)

**The trial's first readings can now reach back into the replay on GitHub.** `just drift export`
copied the replay run (`31ef04fe`, made at `95ecf1a`) into `reports/replay_2026.csv`: 7,296 slots,
1 January to 31 October 2026, on the 24-slot grid the alarm lines were set on, with the price, the
five forecasts and the band's edges p10 and p90 (1.0 MB). Run again with the file there, it compares
instead of writing and fails on any difference: the replay was read once, so a second replay in
MLflow is a change to look at, not a newer copy to take. Run again on 28 November: it matches.

| Decision | Chosen | Rejected |
|---|---|---|
| Where | a new file, read by the drift step | a 2026 split in `page.parquet` (brings plans, earnings and the page's record test into this step: the page's second version, done early) |
| The band | p10 and p90, what both signals and the page read | all 99 percentiles (about ten times larger; nothing planned reads another band) |
| Format | CSV, as `daily.csv`: readable on GitHub, diffs show a change | Parquet (smaller, opaque on GitHub) |

**Found on the way: pandas' fast CSV parser is off in a float's last digit** (42.394999999999996
reads back as 42.395, at most 5.7e-14 €/MWh). The first test used a value it happens to read
exactly, so it passed; the real file did not, and the export said so. The test now uses a value the
fast parser misreads, and the file is read with `float_precision="round_trip"`. Eleven planted bugs
each failed a test (eight in the code, three in the committed file: the edges swapped, the last day
missing, an hour blank); the fast parser only after the test was fixed. **Contracts:** none touched;
nothing is refitted or scored, and no held-back year is read.

### Found 28 November: the simple rule had no prices either, and the evening crashed (stage 5, step 8)

**The 28th was never planned.** On the evening of the 27th the models stopped, as expected: their 7-day
lag reaches 21 November, which ENTSO-E has no price for. The evening then fell back to the simple
rule, and that was empty too. The 28th was a Saturday, and on Saturday the field's rule takes last
week's price: the same 21st. `data.from_slots` refused 24 hours without a price (`ValueError: 24 hours
have no slot value, first 2026-11-27 23:00 UTC`), the job failed after 76 seconds, and no plan was
written, not even the simple rule's. The evening had already paid the 27th, which the job committed.
Found by the morning check (issue #1, PROBLEM); the cause read from its log, the code and the weekday,
not rerun here (the local cache stops on 6 November). `tomorrow.py`'s "old prices only: always made" is
true only while no old price day is missing.

**Decided with the user: the code stays frozen until the trial ends, and the fault is recorded.** The
28th earns nothing, as an idle battery would; it is left out of the trial's totals like the unpaid
21st. It can only recur if ENTSO-E loses another day before 18 December: a missing day breaks the
simple rule on the day after it (Tuesday to Friday) or a week after it (Saturday to Monday). Rejected:
writing an idle, flagged day when the simple rule is empty too, now (a change to frozen code during
the trial, for a fault that needs a second gap to return). The fix is for after the trial.

### Built 30 November: the evening's drift reading (stage 5, step 9, fourth piece)

**`just drift` reads the last 28 days with rows against 2023's two lines, and the evening runs it
after its commit.** The replay's hours come first (`reports/replay_2026.csv`), then the trial's record
put onto the 24-slot grid by `data.to_slots`, so the trial reads from its first evening; neither has
rows for 1–18 November, so nothing needs skipping. A day counts only whole: price, average, the field's
rule, p10 and p90 in every slot. That leaves out the simple-rule days (22–24 November), the unpaid
21st, the missing 28th and any day not yet paid. A slot in both sources is refused. In `trial.yml` the
step runs after the commit and never fails the job: a flag is a message, and a fault here must not
cost an evening. A flag also prints a GitHub warning, which anyone can read on the run without a
login. Decided with the user as proposed; rejected: committing each reading to a `drift.csv` as well
(a second file the bot writes every night, which nothing reads yet). 29 tests in
`tests/test_drift.py`; ten planted bugs each failed one (the trial's hours left on UTC days, its band's
edges swapped, LEAR read as the average, half a day kept, rows dropped instead of days, an overlap
allowed, a flag failing the step, a warning without a flag, the first reading taken for the last, the
coverage line on the wrong side). Three of them were expected to pass the first tests, which were
tightened before planting.

**The first reading flags coverage: 0.6488 against 0.7098** (28 days to 29 November: 23 replayed from
9 October, 5 from the trial; rMAE 0.4514, under its line of 0.6443). Reported as it came out, nothing
tuned. Most of the window is the replay's October, whose own coverage was 0.692, with bands about 60–90 €/MWh
wide while prices ran at 150–300 €/MWh. That looks like the narrow band of dear months, the one drift
already known; not yet measured against 2023's widths. Piece 3 reads 2024–25 and 2026 whole.

### Found 8 December: eight evenings never started, because the starter's tool was retired (stage 5, step 8)

**No evening ran from 30 November to 7 December, so 1 to 8 December were never forecast.** The job and
the forecasting code were not at fault: nothing started them. The Claude routine that presses "Run
workflow" at 18:05 used a GitHub tool in Claude's cloud (`mcp__github__actions_run_trigger`). It was
there on 29 November and gone on the 30th ("the built-in GitHub MCP server is retired", in the
routine's log). Its text allowed no other way, so it stopped each evening after about 15 seconds. The
drift step, pushed to `trial.yml` on the 30th, was the first suspect and is cleared: GitHub received no
start at all, and the step ran cleanly in the test below.

**Why it lasted eight days.** One starter, no backup, and an alarm nobody saw: the routine counted as
"succeeded" because its session ended normally, and the morning check wrote PROBLEM in issue #1 on all
eight mornings, 1 to 8 December. The drift reading cannot notice it either: with no new rows it repeats
its last answer.

**Decided with the user: the routine starts the job with the `gh` command**, which the morning check
already used to write its issue. That is the one write it may make. Tested at 16:52 on 8 December: run
`48098919876` was accepted and succeeded, doing nothing, as any start before 18:00 does, and the drift
step ran on GitHub for the first time, giving the laptop's numbers and its warning. Rejected: pressing
the button by hand until 18 December; ending the trial here.

**What the trial can still show.** Of its 29 delivery days (20 November to 18 December), six were planned
on the average and four on the simple rule, nine have no plan (28 November, 1 to 8 December), and ten are
to come. Lost days are not filled in afterwards: a plan written after its day proves nothing.

### Decided 8 December: the trial ends on 18 December, and a missing plan sends an email (stage 5, step 8)

**The end date stays.** The lost evenings belong in the record. Running on after 18 December is possible,
but only after deciding it together. Rejected: eight more evenings, which run over Christmas and change
frozen code.

**A failure must reach a person, and neither channel could.** The routines' phone pushes never arrived.
The morning check posts to issue #1 under the user's own account, and by default GitHub does not email
people about their own posts. What GitHub does email is a failed run, but a run that never starts cannot
fail. So `.github/workflows/alarm.yml` looks for today's rows in `reports/daily.csv` three times each
morning and fails when there are none, until 18 December. A late start does no harm, since today's rows
are written the evening before. It runs on GitHub alone, so it does not depend on Claude's cloud, which is
what broke. It sees only a missing plan: a fallback day or a wrong number is still the morning check's to
report. Rejected: the morning check starting a failing run (silent when Claude's cloud is down); both
together (two parts to maintain for ten days).

### Found 9 December: GitHub's timer started no alarm, so the morning check starts it (stage 5, step 8)

**None of the three morning tries ran.** On 9 December no alarm run appeared at 05:17, 07:47 or 10:17
Berlin, and none had come by 14:30. The alarm has never once run on its own timer. It is the same timer
that started the trial 6 to 7 hours late, or not at all, on 16–19 November. That day had its plan, so
nothing was missed, but a missing plan would again have stayed silent.

**Decided with the user: the morning check starts the alarm**, first thing at 07:00 UTC, with one `gh`
call (`actions/workflows/alarm.yml/dispatches`), the way the evening routine has started the trial since
8 December. GitHub then reads today's rows and emails if there are none. The three timers stay as a
fallback. This is the alternative rejected on 8 December. It is taken now because the reason for
rejecting it, staying independent of Claude's cloud, did not hold: here GitHub's timer is the less
reliable of the two. Still uncovered: a morning when Claude's cloud is down and GitHub's timer skips as
well. Tested at 14:38: the routine started run 48314464927, which ended green (9 December has its plan),
and it wrote nothing to issue #1, whose comment for the day already existed. Rejected: waiting another
morning (this timer has never been on time in this repository); dropping the alarm (the morning comment
reaches nobody).

### Found 10 December: the wind and solar forecast came after the last try, so the simple rule was sent (stage 5, step 8)

**The evening of 9 December found no wind and solar forecast for the 10th** at any of its four tries,
18:05 to 21:13: 0 of 96 quarter-hours for onshore wind, offshore wind and solar. At the fourth try it
sent the simple rule's plan and committed at 21:14, as designed; the run took 3 hours 8 minutes. By
11:22 on the 10th ENTSO-E had all 96. When they arrived cannot be read, because ENTSO-E keeps no
publication time. It is the first evening this series stopped; before it, only the missing price of
21 November had. Nothing changes: the code is frozen, and a plan once sent stands. The morning check
rated the day PROBLEM, by its rule that only the known price gap explains a fallback. The same evening
paid 9 December: the average earned 27.48 € of a 27.76 € ceiling (99.0 %), the simple rule 7.46 €, on
a day whose prices barely moved.

**GitHub's timer did fire 9 December's three alarm tries, 13½ to 15 hours late** (18:54, 22:43 and
01:06 Berlin). The morning check started the alarm at 08:06 on the 10th, and its email arrived at 08:07.

### Measured 10 December: the two lines read once on 2024–25 and 2026 (stage 5, step 9, last piece)

**On the held-back years the lines flagged about as often as on 2023; on 2026, far more often.** One
reading per day that ends a 28-day window, counted against the lines committed on 25 November, read
once at `1b61ba2` with `just drift once` and nothing tuned after. 2024–25 come from `just final-score`'s
stored runs (`9b2ed8d`, range `b4b9700`), 2026 from the replay and then the trial's record.

| Readings flagged | 2023 (lines set here) | 2024–25 | 2026 |
|---|---|---|---|
| Range: too few prices inside the 80 % band | about 1 in 20, by construction | 39 of 704 (5.5 %) | 94 of 284 (33.1 %) |
| Error: the average's miss over the simple rule's | about 1 in 20, by construction | 59 of 704 (8.4 %) | 43 of 284 (15.1 %) |

**Where.** On 2024–25 the range flagged in April, May, August, September, November and December 2024;
the error in March 2024 (25 of 31 readings), November 2024 and May to September 2025. On 2026 the range
flagged mostly in March–April and September–October, and on every reading that ends on a trial day (7
of 7, each window still mostly replayed days); the error in July–September.

**What it says.** The range line holds on two years it never saw, so 2026's narrow range is not a line
set too tight on one year: on 2026 the band misses about six times as often as on the years before.
Why is not known; it is stated, not investigated, and nothing switches on a flag. The error line flags
somewhat more often on 2024–25 than on 2023. **A limit on these shares:** neighbouring readings share 27
of their 28 days, so 704 readings hold only about 25 separate windows, and flags come in runs; 5.5 %
against 5 % says "about the same", not "the same". Rejected: moving either line after this reading
(2024–25 would become a second 2023); reading 2024–25 from a rebuild with the trial's code first
(decided with the user: the stored runs come from the same pipeline as 2023's, and the reading would
not change if they matched).

**Step 9 is built and measured.** The drift checks read every evening on GitHub and once here; what
remains of stage 5 is the page's second version and the rerun from scratch.

### Decided 10 December: the evening keeps its last try at about 21:00 until the trial ends (stage 5, step 8)

**Waiting longer would have saved at most one of the six days the data failed.** Counted by delivery
day: 22, 23, 24 and 28 November rest on the price of 21 November, which ENTSO-E has still not
published (one value of 96 on 10 December). On the other two the data came later: 20 November's price,
missing from the plan for the 21st, was absent more than 30 hours after its auction, and the wind and
solar forecast for 10 December was there by 11:22 the next morning, at an hour that cannot be read,
because ENTSO-E keeps no publication time. The plan must be committed before midnight and an evening
takes about 25 minutes, so the last try could move from about 21:13 to about 23:00: two hours more,
which could not have saved the 21st and might or might not have saved the 10th.

**Decided with the user: nothing changes before 18 December.** The tries live in frozen code, and one
uncertain day does not justify changing it with eight evenings left. A real operator is not affected
either way: the bid is due at noon on the day before. **Open, to decide together if the trial continues
after 18 December:** whether to move the last try to about 23:00. Rejected: moving it now (frozen code,
thin evidence).

### Built 10 December: the page's second version, first cut (stage 5, step 10)

**The daily run gets a fourth part on the page, after the backtest's three**, with one line in the
opening linking to it (decided with the user). Rejected: the daily forecast at the top (a visitor
meets one day before knowing what the numbers mean); a separate page (one more file, and easy to miss).
**It shows tomorrow's forecast and the trial's record**, day by day. Left out for now: 2026's replay
as a third period (the page's file would need 2026's plans rebuilt) and the two alarm limits (stored
nowhere, so the page would compute them).

**The page forecasts nothing.** It reads `reports/daily.csv`, which the evening run commits, fresh
on every visit, because the file changes each evening and a cached copy would show yesterday's.
**It never draws an empty chart.** It shows tomorrow if planned, else the newest plan, and says why
tomorrow has none, by the Berlin clock: before 18:00 "made this evening", until 23:00 "being made
now", after that "the evening run did not finish", and after 18 December "the trial ended". A day on
the simple rule says why in plain words, from the run's own reason. The days with no plan carry
the reasons recorded above (28 November, 1 to 8 December); any other gets "the evening run did not
finish". Above the chart, a note agreed with the user: the project uses free data only, so the
forecast comes after the noon auction; a trader buys forecasts and bids before noon; the page
tests the method, not a trading desk.

The logic sits in `scripts/page_data.py` beside the page's other data, so a test can set the clock:
fifteen tests on a stand-in record, eight on the page itself, run on the real record up to 9 December
at five moments. Four planted bugs failed them: no end date, missing days after the last plan
dropped, the average's earnings booked on a simple-rule day, and no plan chart on a missed evening.
Seen in a browser, locally and hosted. The record shows 22 November earning −38 € against a maximum
of 0 €. That is not a bug: prices moved only from 186 to 237 €, too little to pay for the energy a
battery loses, so the best plan stood still while the simple rule, expecting more, traded and lost.

### Found 11 December: the evening of the 10th was never started, so the routine now retries (stage 5, step 8)

**11 December has no plan.** At 18:05 on 10 December the evening routine fired on time, but each of its
three calls got "This request was not sent to GitHub. Couldn't read or renew your saved GitHub sign-in just
now. Retry shortly. (HTTP 503)": the sign-in that Claude's cloud keeps for GitHub was briefly unavailable.
The three tries fell within 40 seconds, then the routine stopped as told and sent a push notification,
which does not reach the user. The alarm failed at 00:32, 03:38 and 08:06 (the last started by the morning
check, whose own `gh` call worked), and emailed. The day cannot be recovered: a start now would plan the
12th, on the simple rule, before its wind and solar forecast exists.

**Decided with the user: the routine retries until 18:40 Berlin.** One shell loop calls `gh` every 2
minutes, but only while the answer says the request was not sent to GitHub, so a retry cannot start a
second run; any answer from GitHub itself stops it at once. 18:40 leaves the evening its window (a start
must fall between 18:00 and 19:59) and its hourly tries. Tested here against a stand-in `gh` (two outages
then accepted; a refusal; still failing at 18:40), then in the cloud at 10:25: one run started
(48753882969), outside the window, so it did nothing. Not tested: a real outage, and a cloud session
waiting half an hour for its loop. Rejected: a second, backup routine later in the evening (more machinery
for a fault that lasted minutes). The page now gives 11 December its own reason.

**Corrected 14 December: the fault was GitHub's, not Claude's cloud.** GitHub's status page lists "Disruption
with some GitHub services" from 18:04 to 18:17 Berlin on 10 December, in which about half of all OAuth token
requests failed, mitigated by a database failover; Claude's status page lists nothing then. The routine's
three tries, 18:07 to 18:08, fell inside it. So the sentence above, that the sign-in Claude's cloud keeps
was unavailable, is wrong about where; the error text and the decision stand, and the loop, retrying to
18:40, would have outlasted those 13 minutes. Since then it has started the job on its first try three
evenings running (18:05:29, 18:05:35, 18:05:59 on 11 to 13 December).

### Found 14 December: 12 December fell back for want of the day before's wind and solar (stage 5, step 8)

**A new reason for the simple rule.** The evening of 11 December tried four times, 18:06 to 21:10, and
sent the simple rule for the 12th with "LEAR: clue missing, first renew_d1_h00": LEAR reads the wind and
solar forecast of the day before as well as of the day itself, and 11 December's was missing from its
first hour on. The tree and the line, which read only the day's own, had their inputs and ran, so their
earnings are filled for the 12th. That evening was the first after a lost one, so 11 December's forecast
had never been fetched the evening before; but each evening fetches the last two weeks afresh, and
ENTSO-E has all 96 quarter-hours of the 11th now, so ENTSO-E publishing late is the likely cause, as with
10 December's forecast. Not confirmed: the run's log needs a GitHub sign-in, and ENTSO-E's news page would
not load for an automated reader. The page now says "Yesterday's wind and solar forecast, which one of the
models needs, was missing." instead of its catch-all. Nothing else changes before 18 December; the
forecasting code stays frozen. 12 December paid −18.7 EUR against a best possible of 3.4 EUR, a day too
flat to trade, like 22 November.


### Built 14 December: the page's second version, redesigned with the user (stage 5, step 10)

**Why.** Beside the user's other project page (undorigo.github.io/electricity-demand-forecast) this one
read as Streamlit's default: one narrow column, still charts, no look of its own. Asked for: more
engaging, still minimal, dark and professional, suited to forecasting and a battery, more interactive
and with more of a story. Every number stays as it was; the page reads the same two files.

**Decided with the user, one question each:**

| Question | Chosen | Rejected |
|---|---|---|
| An accent colour | a green, for the page's frame only (logo, section labels, links, the chosen button, the ring round the day on show); the data keeps its colours | teal (too close to the average's blue, so frame and data blur); amber, as on the demand page (beside our forecast's orange, so the frame competes with the headline) |
| Which green | **leaf, #8fcd79.** Electric lime (#c6f04b) went out first; the same day the user found it too harsh, and picked leaf from four softer greens shown on the real page | pistachio, sage, mint |
| How far the layout moves | the full frame: a top bar with a logo and a link to each part; each part opens with a label and a heading, and every chart sits in a card titled with what it shows; the method as four facts instead of a fold | a light touch (theme, type and cards only, the one narrow column kept) |
| Light and dark | dark only, set in `.streamlit/config.toml`: one palette to design and check | both (every colour twice, every change checked twice) |
| What to make interactive | all four offered: a calendar of every day, lighter where more was lost, whose squares open that day below; the headline share drawn as a battery charged to 90.1 %, with a tick at no forecast's 84.9 %; ← and → beside the date, and a hover line on the money chart that reads all four totals on one date; the trial record as a strip of days, a click showing that day's plan or why it had none | — |

**How.** Streamlit's own elements are dressed with CSS, not replaced with HTML, so the tests still read
every number. System fonts, so no visitor's browser asks a font server for anything. No new library.
Left out by choice: the keyboard's arrow keys, which would change part 3 while someone reads part 1.
Found by looking: the text called the real price's line black, which on a dark page is white.

**Checked.** Four new tests, each failed by a planted bug: an arrow that steps two days, an arrow that
never turns off at the end, a click on the record ignored, the default day's charts drawn for a clicked
day. A click on the calendar cannot be made in Streamlit's test runner, so it was made in a browser. Seen
in a real browser at desktop and phone width, locally and hosted; 447 tests green. **Limits:** on a phone
the calendar's squares become thin; the free host adds its own link and badge to the hosted page.

### Decided 15 December: the page stays open until the trial ends, and the rerun goes first (stage 5, steps 10 and 11)

**The redesign finishes the redesign, not step 10** (decided with the user). The page may still need
adjusting once the trial ends on 18 December, for what part 4 shows then and whether the daily run
continues; that is decided after the trial, with its result. **The rerun from scratch (step 11) starts
now**, beside the trial's last evenings, and no longer waits for the page as decided on 10 December:
it does not read the page, and waiting would leave about three days idle. Nothing is committed while an
evening runs (18:05 until its commit, up to about 23:00). **Stage 5 closes once both are done**, still on
the rerun's number. Rejected: the page's adjustment first, then the rerun (10 December's order, about
three days of waiting).

### Decided 15 December: a second trial period to 31 March, scored apart from the first (stage 5, step 8)

**The trial gets a second period** (decided with the user). Period 1 ends as planned: its last plan is
for 18 December, and the evening of the 18th only pays. Period 2 starts with the evening of 19 December,
whose plan is for the 20th, and ends with the plan for 31 March 2027; 19 December has no plan. Each
period runs one version of the code and is scored on its own, so no number mixes two versions.
Rejected: one trial running on (it would mix the frozen code with the changed one); to the end of
December (about 12 more planned days, too few to say much).

**Why the end of March.** Nine days on the average (85.0 % against the replay's 97.2 %) are too few to
compare, and the replay's whole year is the wrong yardstick for a trial in winter. Period 2 adds about
100 days, and its January to March can be set beside the same months of the 2026 replay. A first look
at the replay month by month, in a scratch script, suggests winter scores lower; its numbers enter this
record only with a committed command that regenerates them, built with period 2 (work log, 15 December).

**Days with no plan stay out of the score** (decided with the user). The score asks how good the
forecast was, and the replay it is compared with had a plan every day: counting a lost evening as zero
would mix a forecast that missed with a run that never started. They are counted beside it instead, per
period: the days planned on the average, on the simple rule, and not at all (*uptime*). Lost days are
still never filled in afterwards (8 December). Rejected: lost days as zero inside the score; a second
figure with lost days at zero, as an operator would have earned.

**The last try moves to about 23:00 from period 2**, closing the question left open on 10 December. The
evidence is thin: waiting longer would have saved at most one of the six days the data failed (10
December). A new period is the one moment the change costs nothing. With it, the job's time limit rises
from 300 to about 360 minutes, nothing is committed while an evening runs (now up to about 23:30), and
the evening start's timer moves to Berlin time: set in UTC, it would fire at 19:05 from 28 March.

**The scheduled Claude tasks move to a cheaper model.** The laptop's own session records show that the
working sessions cost far more than the scheduled tasks (work log, 15 December). The evening start and
the morning check run on Haiku 5.5 instead of Sonnet 5.5 from 15 December, their instructions
unchanged; each was tested with one run that afternoon. The weekly ENTSO-E outage check, set up on 9
September, is switched off: the outage is long over, and the trial reaches ENTSO-E every evening.
Rejected: GitHub's own timer, which costs nothing but started jobs 6 to 15 hours late, or not at all.

**Stage 5 still closes on the rerun's number**, without waiting for period 2 (decided with the user).
Period 2 is reported on its own after 31 March. Part 4 of the page is adjusted after 18 December to show
the two periods apart, each with its score and uptime, against the replay's same months.

**What changes, and when.** Period 1's code stays frozen until its last evening, 18 December, has
committed. On 19 December, before 18:05: the end date, the later last try and the time limit in
`scripts/trial.py` and `trial.yml`; the alarm's end date; and the two tasks' instructions, which still
say "four-week trial" and "until 18 December", with the evening start's time zone. **Contracts:** none
touched.

### Measured 17 December: the rerun from scratch gives every number back exactly (stage 5, step 11)

**All 25 published scores came back to the last digit.** A fresh clone from GitHub in its own folder,
with its own `.venv`, a copy of `.env` for the token and an empty `data/`, ran the README's *Reproduce
it* list from the top: the tests (447 passed in the clean clone), `just pull`, `just final-score`,
`ranges`, `battery` and `2026`. `just rerun-diff ../battery-storage-backtest-rerun` then set each score
row the rerun wrote beside the newest published row of the same model, split and window: 7 error rows
(LEAR's rMAE 0.485 against the field's rule), 2 range rows (QRA's pinball 4.655) and 16 money rows
(strict bids 90.1 % on 2024–25 and 93.1 % on 2026 to October). The largest change in any of them is
0.0. So on the second of the three levels this stage measures, a fresh clone with a fresh pull, the
distance is zero. **Not in the list, so not rerun:** the 2023 runs (`just backtest`), the p-values
(`just significance`), the drift lines and the trial's own rows.

**The raw data moved only where ENTSO-E restated it, and never where a forecast reads.** The published
cache was last pulled at 12:29 on 6 November, so the two copies were compared where both reach.
- **Day-ahead prices and the wind and solar forecast:** identical, every quarter-hour since October 2018.
- **The load forecast:** identical except 7 November, the day after that pull, where all 96
  quarter-hours are now 11 to 42 MW higher (median 23 MW, 0.05 %). The grid operators changed their
  forecast for the 7th after 12:29 on the 6th, so the stored history holds a forecast's last version,
  not always the one known when the auction closed (Contract 1). On the one day both copies show, that
  is a twentieth of a percent, and no scored day is touched (the replay ends 31 October). Recorded, not
  acted on: one day shows that it happens, not how much it matters.
- **Actual load and actual generation:** ENTSO-E restated August and September 2026 in full, every
  quarter-hour (load by 2.5 % at the median, total generation by 1.2 %, in most fuel columns), and
  filled in the last day and a half before 6 November, which had been provisional (load at noon on 5
  November: 55,000 MW then, 68,000 MW now). October is unchanged so far. No forecast reads either
  actual (Contract 1: they are the forbidden twins), so no score could move, and none did.

**What it took: two days, not one.** ENTSO-E failed at random through 16 December: its gateway answered
599 ("unable to access service within time limit"), once a 400 that the same request answered with 200
a minute later, and twice no answer within 90 seconds. **The pull now asks again after a server error**,
up to five times with waits (branch `pull-retries`, commit `1640b62`, which stamps the rerun's rows and
is merged with a merge commit once the trial's period 1 has ended, so it stays in main's history). On
17 December the list restarted from an empty cache and the pull went through on its first try. Machine
time 9 h 20 min: the pull 140 minutes (ENTSO-E answered each request in 14 to 27 s that day), the
forecasts 37, the ranges 265, the battery under 1, the 2026 replay 115. Rejected on the way: retrying
a 400 (it is also ENTSO-E's answer for a window with no data, which every pull asks for at its edge, so
each evening would wait about 5½ minutes a series); repeating a failed full pull blind (a repeat fetches
every series' whole history again, about 2½ hours that day). Not built: asking again after a slow read;
a day's wait was enough.

**Stage 5's headline: reproducibility, 25 of 25 numbers exact.** Stage 5 closes once part 4 of the page
is adjusted after 18 December. **Contracts:** none touched; the retry changes how the data is fetched,
not what is kept.

### Found 28 December: period 2 never started, and nothing warned for nine days (stage 5, step 8)

**20 to 28 December have no plan.** Period 2 was to be set up on 19 December, before 18:05, by hand
(decided 15 December); no working session came that day or after until the 28th. Every part of the
machinery did what it had been told. The evening routine pressed "Run workflow" at 18:05 each evening;
`trial.py` saw a date past its end, 18 December, and stopped after a minute, green. The alarm, which
exists to fail when today has no plan, kept its own copy of the same date and answered "nothing to
check", green. The morning check's instructions said "Trial over" after 19 December, so issue #1 said
so each morning and suggested switching the routines off. The data cache stayed alive (restored every
evening), and the evening pull starts at the cache's last row when that is older than two weeks, so
the gap fills itself.

**Why nothing could warn.** The end date lived in four places: `trial.py`, `alarm.yml` and the two
tasks' instructions. Nothing automated knew that a period 2 existed, because writing it in was the
very step that was missed: period 1's code was frozen until its last evening, so the change could not
be made when it was decided. A machine cannot miss what it was never told. Period 2 is the trial's
last, so this exact miss cannot recur; no reminder job is built for it.

**Decided with the user: the nine days count as lost.** Period 2 keeps its decided start, 20 December,
and its uptime counts 20 to 28 December as days without a plan, as period 1 counted 1 to 8 December.
19 December stays the day between the periods. Rejected: starting period 2 on 29 December (its uptime
would then measure only the days its code was live, and hide a fault of the run as a whole).

### Built 28 December: period 2 set up, nine days late (stage 5, step 8)

**The evening runs to 31 March 2027** (`b10c334`). `LAST_DAY` in `trial.py` is 31 March: the last
forecast is written on 30 March, the evening of the 31st only pays. **No try begins after 23:10
Berlin**, the "about 23:00" decided on 15 December: from 18:05 that is six tries, the last at 23:05,
committed by about 23:40. A fixed six would have been wrong: the alarm tells a person to start the run
by hand up to 19:59, and six hourly tries from then end after midnight, after the day they plan has
begun. Each wait now lasts until its try's hour, not an hour after the last try ended, so slow tries
cannot push the last one later. The job's time limit is 360 minutes. **The alarm reads the end date
from `trial.py`** (decided with the user), with one `sed` that a test runs and compares with
`LAST_DAY`: moving the date in one place now moves it for both. Plainly: that stops the trial and its
alarm from ending apart, a half-done setup; it would not have caught this miss, where neither date was
moved. Rejected: two copies, moved by hand. Pushing the alarm tested it at once: it read the date and
failed, rightly, because 28 December has no plan.

**A day whose simple rule lacks its old price too is written idle** (`195281f`; item 5 since 28
November, held back while the code was frozen). On 28 November the rule's week-old price day, the
21st, was never published, `from_slots` refused the blank forecast and the evening crashed with no
plan. Now the plan is to stay idle: `plan_on` stays `simple rule`, so the page needs no new kind of
day; `why` ends with "simple rule: price missing too, so the battery stays idle"; `net:naive (field)` is
0 and the next evening pays it at 0 €. The page says it in plain words. How such a day is scored is
decided with period 2's scores, from the record, which keeps both readings open. No replayed day
reached this path, so no published number moves.

**`pull-retries` is in main** as a merge commit (`fc2b0c2`), so `1640b62`, which the rerun's rows are
stamped with, stays in main's history; period 2 runs with it from its first evening. **The page**
(`ba722fd`) gives 19 December and 20 to 28 December their own notes, which otherwise read "the evening
run did not finish", and counts an evening as over at 23:45, after the later last try. **The two
scheduled tasks** say "second period", the new dates and the later last try; the evening start fires
at `CRON_TZ=Europe/Berlin 5 18 * * *`, so it stays at 18:05 after 28 March. The morning check keeps its
UTC timer and reports at 09:00 for the trial's last four mornings, which is harmless.

Tests first, each failed by a planted bug: 17 test cases new or changed for the end date, the alarm's
date, the tries and the real wait (8 planted bugs caught), 5 for the idle day (5 caught), 5 for the
page's notes and the evening's end (3 caught). Found on the way: restoring a file with `mv` within the same second and at the same size can
leave Python reading a stale bytecode copy of the planted version; the script that plants bugs now
touches the file and clears the cache. **Leakage check:** no feature, split or input changed; the idle
day's plan reads no price; settlement still pays plans only at real prices. **Contracts:** none touched.
