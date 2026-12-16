# Number semantics

How each number on a Jedox screen aggregates, and so how it must be computed before it is bound to a component. This file is the home of the aggregation rules; how numbers are displayed (formats, delta colours, which month a stock shows) is the build skill's `references/ui-spec.md` §3–6.

**Sources:** *ui-spec* = `${CLAUDE_PLUGIN_ROOT}/skills/build-reports/references/ui-spec.md` · *SK* = the build skill's `references/skeletons/<note>.md` · *CF n* = Company Format template library, tab n · *Brief* = user's report-intelligence brief, 2026-11-10 · *RED* = baseline measurement 2026-11-10, 2 arms × 3 reps.

## Aggregation classes

| Class | Examples | Over time | Over a hierarchy | Source |
|---|---|---|---|---|
| Additive | amount, units, revenue, cost | sum | sum | Brief |
| Stock (a level at a point in time) | headcount, balance, inventory, customers | closing month (for a quarter: its last month), or an average over the months; never a sum. The label says which | sum | ui-spec §5b; `build-model` (closing / average rules only on evidence) |
| Ratio, rate, price, % | margin %, cost per FTE, average price, utilisation | recomputed from its components | recomputed from its components | ui-spec §4 *Ratios*; Brief |
| Distinct count | active customers, open positions | read from the model; never summed | read from the model | Brief |

## A ratio held in a cube rule

A rule ratio is right at a consolidated cell only when the rule calculates there and divides the consolidated components. The schema does not show this: **all 6 RED reps either avoided the rule or left it unverified.**

- Read the rules once with `modeller_CubeRules` (read-only) in the build skill's step 2 batch.
- A rule restricted to base cells (`N:`), or no rule at the consolidated level → compute the ratio in the report from the consolidated components.
- A ratio at a **year** element (or a **quarter**, `yyyy-Qn` on Year › Quarter › Month) divides the year amount by the year value of its divisor. When the divisor is a stock summed over months (FTE without a closing or average rule), the result is a monthly average, not a yearly figure: compute it, or label it "per month".

## Variance

| Item | Rule | Source |
|---|---|---|
| Baseline | the comparison version named in the Comparison filter (Budget, previous forecast, prior year) | CF 1, CF 7 |
| Δ | Version − Comparison | Brief |
| Δ % | Δ ÷ \|Comparison\|; **empty** when the comparison is 0, never ±∞ and never 0 % | Brief |
| Direction | per line: revenue and margin up = good; cost, days and "% of" up = bad | ui-spec §3 *Delta colour* |
| Ratio variance | in pts | ui-spec §6 |

## Rolling forecast: the actual / forecast cut-off

| Item | Rule | Source |
|---|---|---|
| Cut-off | the forecast version's `#_Version` attribute `Actual Months` | SK opex-forecast; SK bottom-up-revenue-plan §7 |
| Does the version hold the closed months? | Read one closed month (e.g. `YYYY-01`) in Actual **and** in the forecast version, in the step-2 read batch. Equal → the version's year element is the outlook. Different or empty → outlook = closed months of Actual + open months of the forecast | RED: 3 of 3 skill reps assumed it and deferred the check |
| The outlook is not stored | A native KPI card reads one cube coordinate per value, so it cannot add two versions. Either the model stores the outlook (a rule copying Actual into the closed months, or an outlook version: a model change (Jedox Experience builds new models and reports only; say so in plain words)), or the outlook is computed in a calculation range that feeds a table or widget, and the KPI cards show stored values only (e.g. Actual YTD, Forecast for the open months) | RED: 3 of 3 no-skill reps bound KPI cards to a 12-month sum |
| No double counting | never add Actual YTD to a forecast-version year that already holds the actual months | Brief |
| "What moved" | compares against the **previous forecast** version; Budget answers "against plan" | SK opex-forecast bridges the comparison version to the forecast: set that comparison to the previous forecast. **The house year rule** (2026-11-21) reads every forecast comparison from the year before; a report that compares two forecasts of the SAME year (Forecast 9+3 2026 vs Forecast 6+6 2026) needs the user's word - ask it, then `"prior_year": ["Actual"]` on the comparison filter; never set it silently |
| Open-month input | on a `YYYY-MM_YTG` consolidation, which splashes over the open months only; only when the Month dimension has it. A pattern to verify live: the note marks it speculative | SK opex-forecast §7 |

## Double counting

- A parent and its children in one chart, one stack or one total.
- A measure stored on several elements of another dimension (FTE on every cost type). Read it at one leaf, or confirm with one read that the total equals that leaf. **Raised by 6 of 6 RED reps.**
- `Statistics` nodes hang at weight 0 and are not part of totals (`build-model`).
- Two alternative measurements of one quantity under one parent at weight 1 (Scope 2 location- and market-based, gross and net, two currencies, plan and forecast as siblings): the parent double counts. Never bind it; compute each total from its own children and name the model fix (one consolidation per method). *RED domain set.*

## Traps that recur across processes

| Trap | Rule | Source |
|---|---|---|
| A rate stored as a value (a target %, a price, a tariff) | Every consolidation sums it: three plants with a 20 % target read 60 %. Read it at base elements only; a total is the volume-weighted average of the base values, or one parameter | RED domain set |
| Accuracy or bias of a forecast | Needs the forecast as it stood before the actuals arrived (a snapshot or lag version). A version whose closed months copy Actual scores 100 % by construction: list the snapshot as a model change | RED domain set |
| Opening and closing balances with flows (ARR, inventory, backlog, headcount) | Opening = the window's first month, closing = its last; the flows between them sum; a bridge ends exactly on the closing value | RED domain set |
| Quantities in different units (pieces, kg, hours, tCO2e, MWh), or pieces of unlike products (a pump and a seal) | Never summed across them; a total over them uses a common unit such as revenue or hours | RED domain set |
| Ranking or status by a % (worst stores by conversion, sites by intensity) | A minimum volume on the Parameter sheet, else the smallest items lead; the volume is shown beside the % | RED domain set |

*RED domain set* = baseline measurement 2026-11-10, 14 reps on S&OP, procurement, marketing, CSRD, SaaS, logistics and OPEX requests: each rule was found by at least one rep without being told.

## Consolidation and currency

- Local currency is never summed across entities. On models from `build-model`, the reporting currency is the Currency dimension's Default Read.
- Eliminations only when the model has an elimination element or layer; otherwise the screen says "before eliminations".
- Ratios on consolidated values.

Source: Brief; `build-model` SKILL.md, Reporting Agent paragraph.

## Planning cells

| Cell | Rule | Source |
|---|---|---|
| Input | base elements × open months × a writable version | SK bottom-up-revenue-plan §7 (lock by Actual Months) |
| Parent or FY total | splashes to base cells; additive measures only; only a consolidation with a small base count that already holds data, never an empty one over a large dimension (one entry would create a base cell under every child); a top root (`All …`) of a non-Month dimension only when the brief states it is small and filled | ui-spec §4 *Planning input*, *Splash guard*; CF 10; cookbook web-report-performance (2026-11-17) |
| Price, rate, % | set per cell, never spread proportionally | CF 10 |
| Rule-calculated | never an input | CF 10; Brief |
| Closed months | read-only | SK bottom-up-revenue-plan §7 |
| Read-only value on a cube with Input / Adjustment / Adjusted | `Adjusted` (Input + Adjustment), pinned explicitly; never `Input` and never the Default Read (which is `Input`); only input cells write into `Input` | Owner decision 2 (2026-11-17); SKILL.md *Build*, step 2 |

## Can the component show it?

| Component | What it reads | So it cannot |
|---|---|---|
| Native KPI card | one value and one comparison, each a cube view (`prim_viewxml`, `com1_viewxml`) | in the skeletons it only reads cube views: adding versions or months, or a value from a sheet cell, is not proven |
| dchart | a sheet range of `PALO.DATAC` formulas | — any formula works |
| DynaRange | rows from a subset; cells of `PALO.DATAC` | show rows that are not elements (computed rows go in a fixed block) |
| HTML widget | a TAG / VALUE feed of formulas | — any formula works; filters stay native ComboBoxes |

Source: SK README §2 (*KPI cards*, *Charts*); build skill *Canvas reports use native Jedox components* (SKILL.md).

## What this does not answer

- **Whether a given cube's rule calculates at consolidated cells:** read it, every time.
- **Missing values:** never filled or invented; that is the build skill's Non-negotiable 1.
- **Number formats and colours:** ui-spec §3, §6 and *Design tokens*.
