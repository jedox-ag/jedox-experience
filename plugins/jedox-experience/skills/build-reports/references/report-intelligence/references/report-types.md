# Report types

Pick the type by the **decision** the screen serves, never by the layout a request names. Each type lists what it must answer, its usual screen shape, what it is **not**, and the skeleton whose hidden machinery fits it (the container, picked at the build skill's step 4; the layout is always new, step 3).

Sizes, proportions, chart rules and colours are the build skill's `references/ui-spec.md` (`${CLAUDE_PLUGIN_ROOT}/skills/build-reports/references/ui-spec.md`). Proportions below are its row proportions; KPI counts respect its *Composition* limits.

**On the grid every proportion is one of five layouts** (row width 1144: cards 1128 · 558 + 558 · 748 + 368 · 368 + 748 · 368 × 3): *100* → `1-up` · *50 / 50* → `2-up` · *65 / 35*, *70 / 30*, *60 / 40* → `wide+narrow` (the nearest grid option; *35 / 65* → `narrow+wide`) · three equal → `3-up`. Each type's *Grid rows* line is its starting recipe for the **layout only** - rows, card proportions and what each card is about (folded from the Company Format template library v12, 2026-11-12); it is adapted to the decision and the cube, never reproduced, and a row the cube cannot support is dropped or replaced and named in the brief. The chart words in a recipe ("trend", "doughnut", "Top-N chart") are examples, **never the chart choice**: each card's chart comes from `chart-catalogue.md` by the question it answers (brief step 4). The *Screen* lines name which filters a type needs, not their order: on screen the Month / Year filter always comes first (ui-spec *Filter order*), and a hierarchy table always gets its own full-width row (ui-spec *Composition*).

**Each type's *Pattern* line names its default screen pattern and its alternatives** (2026-12-02, `SKILL.md` step 2b, `screen-patterns.md`): the pattern is picked by the user's job, so two requests of one type for different users get different screens; the *Grid rows* line is the default pattern's rows.

**Each type's *Table* line names what its tables show** (2026-11-21, `SKILL.md` *Tables a reader can read*): the rows, the measures their reader compares - named, in full numbers (2026-11-23) - and the versions with their years. Every table of a layout is designed from it, never asked of the user.

**Sources:** *CF n* = Company Format template library (draft HTML, tab n), built from 332 One Platform reports · *SK* = `references/skeletons/<note>.md` in the build skill · *Brief* = user's report-intelligence brief, 2026-11-10 · *RED* = baseline measurement 2026-11-10.

## Index

The catalogue is a shortcut, not a boundary: a process it does not list is handled by SKILL.md, step 2 and *Any business process*.

| Type | Pick it when the decision is … | Container skeleton |
|---|---|---|
| Executive dashboard | how the period went against plan, and where to look | Dashboard_Head_of_Sales; Overview_Dashboard for several cubes |
| KPI scorecard | which of many KPIs are off target | Overview_Dashboard |
| Variance analysis | why two finished versions differ for a period | Overview_Dashboard; Integrated P&L |
| Rolling forecast | where the full year will land, and what to revise in the open months | OPEX_Forecast |
| Sales planning (bottom-up) | volume and price per product × customer | Bottom_Up_Revenue_Plan |
| Target planning (top-down) | multi-year targets and the growth path | Top_Down_Revenue_Plan |
| Cost center planning | the budget per account and month, then submit | OPEX_Planning |
| Capex planning | which assets, how much, when, and the depreciation | none (not proven) |
| Workforce planning | headcount, hires and personnel cost per org unit | none dedicated (not proven) |
| Sales performance | revenue and margin against budget and prior year, and its drivers | Sales_Dashboard; Dashboard_Head_of_Sales |
| Management P&L | every P&L line across versions, with drill | Integrated_Profit_and_Loss_FPA_Trial |
| Driver simulation | what-if on drivers and the P&L effect | Driver_Tree |
| Consolidation | entity contributions and the group result | none (not proven) |
| Supply chain / demand | demand vs supply, inventory, forecast accuracy | none (not proven) |
| Custom | none of the above | the closest container |

## Time grain: month, quarter, year

Models built by `build-model` since 2026-11-17 have Month as Year › Quarter › Month (`yyyy` › `yyyy-Qn` › `yyyy-MM`); older models are Year › Month. The schema read shows which: `yyyy-Qn` elements or none. On the quarter shape the Month filter's tree already lets the user pick a quarter, and a **quarter view** costs no model change: four `yyyy-Qn` columns or chart points, or a Year › Quarter › Month tree that drills to the months. Offer it as an option in the brief's *Changes* list where the decision compares quarters, never as the default monthly trend. On a Year › Month model there is no quarter view: it would need report formulas that add three months, so it is a model change (a model change (Jedox Experience builds new models and reports only; say so in plain words)).

| Quarter view fits | Why | Stays monthly |
|---|---|---|
| Executive dashboard, board or management summary | the meeting reviews the quarter; a 4-point trend reads faster than 12 | the monthly trend of an operational review |
| Variance analysis | a quarter close is a period of its own: the quarter element against the comparison | the month-end variance |
| Management P&L | quarter columns (Q1 … Q4, FY) instead of 12 months beside the version columns | the monthly P&L grid with drill |
| Target planning, consolidation | targets and quarterly close by quarter | — |
| Supply chain / S&OP | the 12–24-month horizon reads by quarter beyond the frozen months | the near months, by month or week |
| Rolling forecast | the outlook by quarter as a summary next to the cut-off | the forecast grid: closed and open months are months |
| Planning templates (sales, cost center, capex, workforce) | — | input stays on base months; a quarter cell would splash over three months |

Numbers at a quarter follow `number-semantics.md` as at a year: a stock is the quarter's last month, a ratio is recomputed from the quarter's components, and a YTD read takes the quarter's last month.

## Executive dashboard
- **Decision:** management, monthly, read-only: how did the period go against plan, and where to look.
- **Must answer:** headline lines vs comparison · direction of the trend · which entity or segment drives it · which lines deviate.
- **Screen:** filters Version, Comparison, Time (YTD / Month), Entity · KPI band, most important top-left (Revenue … Net Income) · 65 / 35 trend by month + mix by entity (doughnut, 3–5 slices) · 100 summary table, line items × Actual | Comparison | Δ | Δ% | PY.
- **Grid rows:** KPI row (4–5 cards) · wide+narrow: trend by month + mix by entity · 1-up: summary table (lines with a hierarchy: a tree by month with the year totals - it fills the full-width card; a few lines only: put it in the narrow card beside a chart instead).
- **Pattern:** `exec-glance` (alternatives: `monitor-status`, `forecast-outlook`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** the main lines (a tree over the line items, top down) × Jan … Dec of the selected year + FY version + FY comparison (+ Var.) - `"columns": "months", "totals": true`; a few lines only: version | comparison | Var. % beside a chart.
- **Not the same as:** Variance analysis (no bridge depth; exceptions only) · KPI scorecard (few KPIs, no status table).
- **Source:** CF 1; ui-spec §1.

## KPI scorecard
- **Decision:** management checks many KPIs against targets and picks what to investigate.
- **Must answer:** which KPIs are on, near or off target · how the selected KPI developed.
- **Screen:** KPI bands · 65 / 35 status table (KPI | Actual | Target | Δ | status) + one trend chart driven by a KPI ComboBox.
- **Grid rows:** KPI rows (8+ KPIs: grouped rows with a heading each, e.g. Financial / Operational) · wide+narrow: status table + trend of the selected KPI.
- **Pattern:** `monitor-status` (alternatives: `exec-glance`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** KPI × version | comparison (target) | Var. % (+ status by the customer's threshold, `[R#]` or `[proposal]`) - each KPI with its own unit and decimals (full numbers in a table).
- **Rules:** ratio KPIs come from a cube rule or calculated element, so card, table and chart agree · good direction per KPI (cost, days, "% of" → lower is better), stated in the brief's changes list, no question · status bands: the customer's, asked as a fact; none given -> on target green, within ±2 % amber, beyond red as a `[proposal]` (SKILL.md *Facts, proposals and logic*).
- **Not the same as:** Executive dashboard (trend, mix and P&L summary instead of status).
- **Source:** CF 2; SK overview-dashboard (a custom-list ComboBox `@varKPI` switches whole KPI rows on and off). A KPI selector that drives one chart is in no skeleton: build it as a ComboBox + chart fed by `@var`, not proven.

## Variance analysis
- **Decision:** a controller explains the gap between two finished versions for one period (month or YTD), before commenting on it.
- **Must answer:** size of the gap on the main line · which line items build it · which lines pass the thresholds · where (org unit, entity) it sits.
- **Screen:** filters Version, Comparison, Time (YTD / Month), Entity · KPI band: main-line Δ, revenue Δ, number of flagged lines · 100 waterfall Comparison → line-item groups → Actual, with a residual "Other (net)" · 65 / 35 flagged variance table + Top-N org units (sorted bar).
- **Grid rows:** wide+narrow: bridge (waterfall) + KPI stack of 3 compact cards (main-line Δ, revenue Δ, flagged lines) · wide+narrow: flagged variance table + Top-N chart (e.g. cost centers by variance). No KPI row above the bridge: the stack carries the headline.
- **Pattern:** `variance-investigate` (alternatives: `statement`, `plan-review`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** the flagged lines × version | comparison | Var. | arrow | Var. % (`"columns": "versions", "variance": true`), costs good going down.
- **Rules:** flag when amount **and** % pass the thresholds - the customer's, asked as a fact; none given -> 100K and 10 % as a `[proposal]` (SKILL.md *Facts, proposals and logic*) - kept on the Parameter sheet · bridge steps = children of the main line · favourable direction per line.
- **Not the same as:** **Rolling forecast** — a variance report compares two closed versions for one period; it never asks where the year will land or what to change in the open months.
- **Source:** CF 7; ui-spec §5 (waterfall); SK overview-dashboard.

## Rolling forecast
- **Decision:** owners revise the open months each forecast round and judge where the full year lands.
- **Must answer:** full-year outlook vs budget · how much of the gap is booked (closed months) and how much is still forecast · what moved since the previous forecast · which lines and units drive it · which open months need revising.
- **Screen:** filters Forecast version, Comparison (Budget or the previous forecast), Year, Entity, Org unit · KPI band: outlook vs comparison · 65 / 35, or one tabbed widget: monthly variance split at the cut-off (actual solid, forecast distinct), YTD trend, bridge previous forecast (or Budget) → outlook with a residual · 100 version × month grid, closed months locked, open months or the YTG element as input.
- **Grid rows:** KPI row · wide+narrow: monthly actual + forecast vs comparison + by category · 1-up: forecast grid (months across).
- **Pattern:** `forecast-outlook` (alternatives: `variance-investigate`, `plan-entry`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** lines × the 12 months, closed months in Actual and open months in the forecast, + FY outlook vs comparison.
- **Rules:** cut-off = `#_Version` attribute `Actual Months` · outlook = closed actuals + open forecast, without double counting (`number-semantics.md`) · closed months read-only.
- **Not the same as:** **Variance analysis** (above) · **Budget planning** (a full year typed from blank or prior year; there are no closed months).
- **Source:** SK opex-forecast §1, §6–7: the tabbed variance / trend / bridge widget is proven; the `YYYY-MM_YTG` splash (marked speculative in the note) and the version-row inputs (hard-wired by column there) are patterns to verify live. Brief; RED (6 of 6 baseline designs kept the variance layout).

## Sales planning (bottom-up)
- **Decision:** sales or product owners plan volume and price per product × customer for budget or forecast.
- **Must answer:** volume and price per product and customer · resulting revenue vs prior year · which months are open.
- **Screen:** filters Version, Year, Entity, Customer or Product (view toggle switches the row dimension) · KPI band Volume, Average Price, Gross Margin %, Revenue vs PY · 100 entry grid over base Product × Customer: Volume and Price input, Revenue calculated, closed months locked, FY + PY · 50 / 50 plan vs PY by month + revenue by product group.
- **Grid rows:** KPI row · 1-up: entry grid (Product × Customer, months across) · 2-up: plan vs prior year + by product.
- **Pattern:** `plan-entry` (alternatives: `plan-topdown`, `simulate-decide`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** the entry grid (`"type": "input"`): product (tree) × the typed drivers (units, price) by month, the calculated revenue grey; read-only beside it: plan vs the prior year by product.
- **Rules:** average price = revenue ÷ volume, never an average of prices · prices and rates are set, not spread proportionally · closed months follow the version attribute.
- **Not the same as:** Sales performance (read-only analysis) · Target planning (top-down years).
- **Source:** CF 3; SK bottom-up-revenue-plan §7.

## Target planning (top-down)
- **Decision:** management sets multi-year targets per customer or segment and the growth path.
- **Must answer:** target per year and segment · implied CAGR · gap to the bottom-up plan.
- **Screen:** KPI band · 65 / 35 trajectory chart + narrative box · target grid by year.
- **Grid rows:** KPI row (target, bottom-up, gap, nodes reconciled) · 1-up: target entry grid on the upper levels · wide+narrow: target vs bottom-up by node + gap by group.
- **Pattern:** `plan-topdown` (alternatives: `plan-entry`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** the entry grid on the upper levels: target | bottom-up | gap per node.
- **Rules:** CAGR = (end ÷ start)^(1 ÷ years) − 1 · the skeleton writes with SETDATA on every recalculation and into Actual, and uses two different exponents: fix both before reuse. `wss_validate.py` reports the SETDATA as an ERROR: clear `Parameter!C60:D60` at step 5.
- **Source:** SK top-down-revenue-plan; SK README §4 class 4.

## Cost center planning
- **Decision:** cost center managers enter the budget by account and month, then submit it.
- **Must answer:** budget per account and month · against prior-year actual · lines beyond the threshold · submission status.
- **Screen:** filters Version, Year, Entity, Org unit · KPI band Total Opex, Personnel share, Non-personnel, vs Target · 100 entry grid: account hierarchy with drill, PY Actual reference, 12 input months, FY, vs PY %, comment · 65 / 35 by month vs PY + by category.
- **Grid rows:** KPI row · 1-up: entry grid (accounts × months, PY reference, comment) · wide+narrow: by month vs PY + by category.
- **Pattern:** `plan-entry` (alternatives: `plan-review`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** the entry grid: cost type × months with the year total left, the prior-year reference read-only. When Cost Type is the cube's measure dimension: line items as rows (`"rows": {"dim": "Cost Type", "root"}`, no `"measures"`); the cost center comes from its filter, never as rows.
- **Rules:** only base accounts × open months are input; parents and FY splash (additive measures only) · comments need a string measure or a comment cube · submit is a status write, so testing it is a database write.
- **Not the same as:** Rolling forecast (no closed months, no outlook).
- **Source:** CF 4; SK opex-planning.

## Capex planning
- **Decision:** unit owners request capital items and see the depreciation they cause.
- **Must answer:** which assets, how much, when · total vs limit · full-year depreciation.
- **Screen:** KPI band Total vs limit, New, Replacement, FY depreciation · 100 entry list, one row per asset slot (Index dimension) with dropdown attributes · 65 / 35 depreciation by month and class + capex by class.
- **Grid rows:** KPI row · 1-up: entry list (one row per asset slot) · wide+narrow: depreciation by month + capex by asset class.
- **Pattern:** `plan-entry` (alternatives: `plan-review`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** the entry list: one row per asset slot × amount, start month, useful life.
- **Rules:** depreciation starts the month after acquisition and is computed in the model (rule or job), not in report formulas · useful life from the asset-class attribute.
- **Container:** none in the library. The entry list on index slots is **not proven**; the nearest container for DynaRange input is Bottom_Up. Say it is not import-tested.
- **Source:** CF 5.

## Workforce planning
- **Decision:** HR and managers plan headcount, hires and personnel cost per org unit.
- **Must answer:** headcount and FTE vs plan · personnel cost · open positions, joiners and leavers · cost per FTE.
- **Screen:** KPI band Headcount (period end), FTE (average), Personnel cost, Cost per FTE · 100 entry grid over the employees of the org unit: FTE, start and end month, salary, raise · 50 / 50 headcount and FTE by month + personnel cost by category.
- **Grid rows:** KPI row · 1-up: entry grid over the employees · 2-up: headcount and FTE by month + personnel cost by category.
- **Pattern:** `plan-entry` (alternatives: `plan-review`, `structure-mix`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** org unit or employee (tree) × headcount | FTE | personnel cost in blocks version | comparison | Var. % (`"columns": "measures"`); headcount and FTE are stocks (closing month), never summed over months.
- **Rules:** headcount = period end, FTE = period end or average (`number-semantics.md`), said in the KPI label · personnel cost comes from the cube (drivers × rule), the grid holds drivers only · salary columns behind a visibility CheckBox and real Jedox rights.
- **Container:** none dedicated; nearest OPEX_Planning (driver block). Employee-level entry is **not proven**.
- **Source:** CF 6; ui-spec §4 *Ratios*, §5b.

## Sales performance
- **Decision:** sales leadership tracks revenue and margin against budget and prior year by product, region and customer.
- **Must answer:** revenue, volume and margin vs budget and PY · which products, regions, customers drive it · price, volume and mix effects when price and volume exist.
- **Screen:** KPI band · 65 / 35 monthly columns AC vs BU / PY + doughnut by region · 100 product table with Δ and Δ%, or a Top-5 sorted by value · price-volume-mix bridge when both drivers exist.
- **Grid rows:** KPI row · wide+narrow: monthly AC vs BU / PY + doughnut by region (or by product group when each entity sells in one region only) · 1-up: product table with volume, price, revenue and margin (*Table*) (or 2-up: Top-5 + price-volume-mix bridge).
- **Pattern:** `ranking-performance` (alternatives: `exec-glance`, `structure-mix`, `flow-pipeline` for a pipeline by stage; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** product, customer or region (a tree, top down) × **volume | price | revenue | margin** in blocks version | comparison | Var. % (`"columns": "measures"`, 3–4 measures named, in full numbers - price with two decimals; price and margin % are ratios the model calculates on totals) - what a sales leader reads per member; never one unnamed measure.
- **Rules:** state the PVM convention used (e.g. volume = ΔV × P₀, price = ΔP × V₁, mix = residual) · Top-N sorted by value.
- **Source:** SK sales-dashboard; Brief.

## Management P&L
- **Decision:** finance reviews every P&L line across versions, with drill to accounts.
- **Must answer:** each line vs comparison and PY, Δ and % · which accounts drive EBIT.
- **Screen:** P&L comparison grid (greige group headers, version columns in scenario colours, Δ, %) with account drill · optional EBIT waterfall.
- **Grid rows:** 1-up: the P&L tree by month with the year totals and the variance - Account | Jan … Dec of the selected year | FY version | FY comparison | Var. | Var. % (a DynaRange, top down; compiled `"columns": "months", "totals": true, "variance": true`), so the table fills its card · optional wide+narrow: EBIT waterfall + KPI stack.
- **Pattern:** `statement` (alternatives: `variance-investigate`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** the account tree × Jan … Dec of the selected year + FY version + FY comparison + Var. | Var. %.
- **Rules:** subtotals (Gross Margin, EBITDA) come from the hierarchy or rules, never from report sums · ratio lines show variance in pts.
- **Source:** ui-spec §4 *P&L comparison*; SK integrated-profit-and-loss.

## Driver simulation
- **Decision:** management tests what-if driver changes and sees the P&L effect.
- **Must answer:** which drivers, what change, effect on P&L and KPIs · which version receives the write.
- **Screen:** driver tree or simulation widget with Apply.
- **Grid rows:** wide+narrow: driver table (or a driver-tree widget) + KPI stack of the P&L effect (scenario vs base) · 1-up: P&L by scenario · 2-up: result by scenario + by month.
- **Pattern:** `simulate-decide` (alternatives: `plan-entry`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** drivers × base | scenario | Δ, and the P&L lines × scenario.
- **Rules:** writes go to a simulation version only, guarded by a POV stamp and a writable flag, never into Actual or Budget · the write version is visible on screen.
- **Source:** SK driver-tree §7, §11.

## Consolidation
- **Decision:** group finance checks entity contributions and the consolidated result.
- **Must answer:** contribution per entity in group currency · eliminations and adjustments · local-to-group reconciliation.
- **Screen:** entity × line matrix with LC / GC switch, elimination column, reconciliation row.
- **Grid rows:** 1-up: entity × line matrix · optional wide+narrow: contribution chart + KPI stack.
- **Pattern:** `statement` (alternatives: `structure-mix`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** entity × lines (local, eliminations, group).
- **Rules:** never sum local currencies across entities · eliminations only when the model has an elimination element or layer · ratios on consolidated values.
- **Container:** none. Needs a currency dimension and rates in the model.
- **Source:** Brief; `build-model` (currency built only on evidence).

## Supply chain / demand
- **Decision:** planners compare demand and supply, inventory and forecast accuracy.
- **Must answer:** demand vs supply per period · inventory vs target · forecast accuracy and bias · service level.
- **Screen:** KPI band (accuracy, service level, inventory days) · 100 demand vs supply per period · 65 / 35 inventory trend + exceptions table.
- **Grid rows:** KPI row · 1-up: demand vs supply per period · wide+narrow: inventory trend + exceptions table.
- **Pattern:** `capacity-fit` (alternatives: `forecast-outlook`, `monitor-status`; `references/screen-patterns.md`) - the *Grid rows* above are the default pattern's rows; another audience or job gets an alternative.
- **Table:** item or location × demand | supply | inventory by period (inventory a stock: closing).
- **Rules:** inventory is a stock (closing) · accuracy = 1 − MAPE computed from base periods, never an average of percentages · week or day grain needs the weekly / daily Time dimension of `build-model`.
- **Container:** none.
- **Source:** Brief; `build-model` `references/weekly-daily-time-dimension.md`.

## Custom
- **When:** no type above fits the decision (SKILL.md, step 2).
- **Screen:** KPI band + 2–4 content rows from blocks: chart, table, entry grid, entry list, commentary. When the rows match a type above, use that type instead.
- **Grid rows:** KPI row + 2–4 rows, each one of the five grid layouts; a table that needs width or a hierarchy goes 1-up.
- **Pattern:** picked by the job from `references/screen-patterns.md` (any of them), or `"user"` when the user describes the layout.
- **Table:** the members the decision is about × the measures their reader compares, each named, in the versions they are compared in (with their years).
- **Source:** CF 11; ui-spec §1 *Composition*.

## What this does not answer
- **Element names, dimension order, attribute names:** read live, every time.
- **Types marked "not proven":** no skeleton contains their entry pattern, so their machinery has never been imported into Jedox from this package. Build them only when asked and say so.
- **Thresholds and status bands:** the customer's are facts and are asked; the figures in this file are only `[proposal]`s for when none is given, shown with the mockup (SKILL.md *Facts, proposals and logic*).
- **Forecast values:** not produced here.
