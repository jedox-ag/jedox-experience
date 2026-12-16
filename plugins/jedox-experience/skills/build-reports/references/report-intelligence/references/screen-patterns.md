# Screen patterns - pick the screen by the user's job (step 2b)

Read this at step 2b of the design brief, after the report type (step 2). **Every report the build skill builds gets a
page type and a screen pattern** - native-only dashboards (build style 1), native + widgets (2), widget pages (3) and
planning templates alike. The build style decides only *which components* fill the pattern, never *whether* the screen
is designed. Two requests of one type for two different users get two different screens.

Record it in the brief (the compiler's design check reads it - `scripts/wss_design.py` of the build skill):

```
"page_type": "monitor" | "report" | "plan" | "explore",
"pattern": "<id below>" | "user",
"pattern_reason": "<one line: why this screen for this job - the mockup shows it above the canvas>",
"user_layout": "<the user's own words>"            (only with "pattern": "user")
```

Inspiration boards (vendor screenshots, a reference report) show the level of freshness to aim for - balanced rows,
tables that carry weight, calm cards. They are **never copied literally**: the Jedox skeleton logic, the scenario colours,
the comparison year rule and the chart catalogue always win.

## Page types (SAP Analytics Cloud, Anaplan, Few)

| Page type | The reader … | Shape |
|---|---|---|
| **Monitor** | reads it at a glance and spots what is off | one screen: a KPI row of 4-6 cards, at most 3 content rows, summaries and exceptions, no detail tables on top |
| **Report** | reads it and explains a number | top down: the answer (KPIs or the main chart), then the explanation, then the detail table |
| **Plan** | types the plan | the entry grid first, its context (reference columns, the effect) and at most 2 charts; input pages are separate from reporting pages |
| **Explore** | finds out why or who | member charts and tables side by side, rankings, mixes; filters that drive every card |

## The patterns (built from the existing layouts - no new grid)

| Pattern | Page | The user's job | Rows (existing layouts) | Native fill (build style 1) | When | Not when | Needs in the cube | Fallback |
|---|---|---|---|---|---|---|---|---|
| `exec-glance` | Monitor | CFO / board: read in 10 s, spot the problem | KPI row (4-6) · wide+narrow: trend + mix · 2-up or 3-up: focus charts (no big table) | KPI row · column / line + doughnut · bar + line | a period review of a few headline lines | the reader has to explain or type | months; a comparison | `monitor-status` |
| `monitor-status` | Monitor | ops / KPI owner: is anything off? | KPI row(s) (8+ grouped) · 2-up or narrow+wide: status table + the trend of the KPI | KPI rows · table + line | many KPIs against a target or the comparison | a status band nobody gave (ask it) | a comparison or a target | `exec-glance` |
| `variance-investigate` | Report | controller: find why two versions differ | 1-up or wide+narrow: bridge first · 1-up: variance table with Δ · 2-up: Top-N + its table | waterfall · variance table (tree, Δ, Δ %) · bar Top-N | two closed versions, one period | the bridge would split by a filtered dimension (it refuses: drop that filter, or split by another) | the line items' tree (signs from the weights) | `statement` |
| `statement` | Report | P&L / BS reader | 1-up: the statement tree first · optional wide+narrow: EBIT bridge + a compact table | table tree (year with Δ) · table tree (months) · waterfall | every line across versions | the months table with totals and variance does not fit (1144: two tables - the year with Δ, then the months) | an account hierarchy | `variance-investigate` |
| `forecast-outlook` | Report | FP&A: will we land? | KPI row (outlook vs Budget / PY) · 1-up: actual + forecast by month · 2-up: forecast by month + by entity | KPI row · area / column by month · column + table | a forecast version with closed months | no forecast version | `Actual Months` on the version | `exec-glance` |
| `ranking-performance` | Explore | sales lead: who is ahead or behind | KPI row · 1-up or 2-up: member bars (Top / Bottom) · 1-up: member table (volume, price, revenue, margin) | KPI row · bar · measures table | ranking members of one dimension by a value that adds up | ratios as the ranking value | a member hierarchy | `structure-mix` |
| `structure-mix` | Explore | what is it made of | KPI row · wide+narrow: mix chart + share table · 2-up: stacked by month + doughnut | KPI row · doughnut + table · stacked (one version) | parts of one whole | parts that do not add up | additive measures | `ranking-performance` |
| `flow-pipeline` | Report | sales / HR / supply: stages | KPI row · wide+narrow: funnel / stage bars + stage table · 1-up: conversion trend | KPI row · bar in the stage order + table · line | a stage order the user gave | the stage order is unknown (ask it) | the stage elements | `ranking-performance` |
| `capacity-fit` | Report | S&OP: does supply meet demand | KPI row · 1-up: demand vs capacity by month · wide+narrow: inventory trend + exceptions | KPI row · column + line · area + table | demand and capacity in one unit | two units | both measures | `forecast-outlook` |
| `simulate-decide` | Plan / Explore | scenario owner: compare options | wide+narrow: What-If + its effect · 2-up: result by scenario + by month | driver grid · column by scenario + line by month | levers on the selection's own numbers | a write-back is wanted (that is `plan-entry` or the Planner) | the drivers | `plan-entry` |
| `plan-entry` | Plan | cost center manager: type the plan | (no KPI row) 1-up: entry grid first · 1-up or 2-up: plan vs PY by month (+ by category) | entry grid · column plan vs prior | budget / forecast entry by line or member | analysis beside the grid (that is a Report page) | open months (`Actual Months`) | - |
| `plan-topdown` | Plan | head of planning: set targets, see the gap | 1-up: target grid on the upper levels · 2-up: gap by node + by month | entry grid · bar gap by node + line by month | targets typed on parents (splash down) | empty consolidations over large dimensions (splash rule) | a hierarchy | `plan-entry` |
| `plan-review` | Plan / Report | approver: check what was submitted | 1-up: read-only grid with Δ vs submitted · optional: comments (the grid's `"comment"` option) | variance table · comment grid | a submitted version to approve | typing (that is `plan-entry`) | the submitted version | `variance-investigate` |
| `user` | any | the user described the layout | built **exactly** as described | the user's components | the user said how ("big chart on top, no KPI cards, table at the bottom") | - | - | - |

The compiler checks each pattern's skeleton (`wss_design.PATTERNS`): `plan-entry` has its entry grid in the first content
row, `variance-investigate` a bridge or a variance table first, `statement` its tree first, `forecast-outlook` a chart by
month first, `exec-glance` a KPI row and a chart and no entry grid … A pattern the rows do not follow is a spec ERROR.

**Time axis (smart grid, 2026-12-06, opt-in):** a question "how does each member move week by week / over the year"
on a tree table is a `"columns": "time"` table (build skill `references/panel-options.md`, *Time-axis table*) - the
compiler fits the year or a zoom (the periods + the selected period's weeks) to its card; it fits `statement` (the tree
first) and `monitor-status` (the status table). On a WEEK model (Year > half > quarter > period > week) no pattern may
use a months chart or a months table: `forecast-outlook` and `capacity-fit` then need a chart over members or ask the user.

**Balance sheet (smart grid part B, 2026-12-06, opt-in):** opening, closing, stock and headcount balances are read at ONE
month, never summed over a quarter or year: a `statement` whose question is "how did each account move from opening to
closing" is a members table (`"columns": "members"` over the transaction type, `"measure"`) with the time filter's
`"base": true`; the comparison block may sit behind a `"show"` CheckBox (build skill `references/panel-options.md`,
*Balance sheet grids*). The compiler refuses every read of a balance the model's rules mark at a year or quarter.
A balance sheet reviewed MONTH BY MONTH over a year (the reference BS report, 2026-12-07) is `"columns":
"monthly"`: the year filter, the year and Jan .. Dec each Opening | Increase | Decrease | Closing, a "Monthly View"
CheckBox to the closing balances by version; it scrolls sideways by design, `"compact": true` gives quarters (build skill
*Monthly balance sheet*). A weekly grid opens on the current period with its weeks shown.

**KPI stack (opt-in):** a `"type": "kpi_stack"` panel puts 2-3 native KPI cards in the narrow card beside
a bridge, a chart or a table (`variance-investigate`, `simulate-decide`, `statement`'s optional EBIT row) - the headline
of that row when a KPI row is not the first thing to read. Storytelling keys (section heading + live subtitle, banner
subtitle, last refresh, KPI chain) and the planning hint line: build skill `references/panel-options.md`, *Finalise
opt-ins*. **Round J layouts (opt-in, build skill `references/canvas-grid.md`, *Round J opt-ins*):** a pattern's rows may use
`hero` (the main answer as one card on top, at most 1.25 x the other rows: `exec-glance`, `forecast-outlook`),
`split-narrow` / `split-wide` (a chart beside two compact cards: `structure-mix`, `variance-investigate`), `4-up` (four
small native charts of members, never by month: `monitor-status`), numbered `"steps"` (`simulate-decide`, `plan-review`:
one action per step) and a card `"guide"` (unit, encoding, interaction - every pattern). Native combo / ◆ markers / bubble
stay for a later round (Round G).

## The visual kit (`"visual_kit": "auto"`, 2026-12-06)

Every new brief records `"visual_kit": "auto"` with its pattern (step 2b); the compiler then adds the pattern's **light**
visual features - each one built in an earlier round and confirmed in the user's Jedox imports - so a plain prompt gets
a polished screen. It never writes a number, never overrides a key the report.json already sets (those count against
the cap), adds at most 4 features, and says what it added (`INFO design: visual kit ...` and a line above the mockup).
`"off"` = the user asked for a plain screen ("keep it simple"); without the key (every report.json written before) the
report is built byte for byte as before. **Heavy features are never added by the kit** - the 1600 width, macros, paging,
3-level drill tables, widgets: only on the user's word. A pattern `"user"` gets no kit (the user's layout is built exactly).

| Pattern | Kit (in priority order) |
|---|---|
| `exec-glance` | section headings + live subtitle, clean native bars |
| `monitor-status` | section headings + live subtitle, clean native bars |
| `variance-investigate` | section headings + live subtitle, ◆ comparison markers (+ the card guide), clean native bars |
| `statement`, `structure-mix`, `flow-pipeline`, `capacity-fit`, `plan-review` | section headings + live subtitle, clean native bars |
| `forecast-outlook` | section headings + live subtitle, clean native bars, ◆ comparison markers |
| `ranking-performance` | ◆ comparison markers (+ the card guide), clean native bars, section headings |
| `simulate-decide`, `plan-entry`, `plan-topdown` | section headings + live subtitle (no instruction lines - an input hint only when the user asks) |

What each feature does, and when it is skipped:

- **Section headings + live subtitle** (row `"heading"`, the first heading with `"subtitle": true`): a plain section
  label, never a question - the Name of the one measure all the row's cards show ("Revenue", "Gross Profit"), only in a
  row of 2 cards or more (a one-card row's own title already says it). A row whose cards show different measures gets
  none, nor does a row with the same heading as the row before, a steps row or a hero / split / 4-up row. Needs 2 such
  content rows or more. The subtitle (version against the comparison, with years) only when the report has a version
  filter. When no row takes a heading (one-card rows), the same live line goes under the banner title instead
  (`"subtitle": true`), unless the report.json has a subtitle of its own.
- **Clean native bars** (`"chart_look": "clean"`): only when the report has a native column, bar or column + line
  (`column_line`) chart.
- **◆ comparison markers** (`"compare": "markers"`): a native **column** of members with `"series": ["version",
  "comparison"]` and no `"look"` (proven in Jedox on columns), only when the report has a comparison filter; the card
  guide "bars = version · ◆ = comparison" only in a card of 2-up width or more whose header holds the title and the
  guide side by side, without a tag, buttons or checkbox.
- **No "Last refresh"**: the kit never adds it (user 2026-12-07: "no need to add data refresh in the label"); `"refresh": true`
  only when the user asks for it in words.

Report intelligence may still add any other opt-in it judges the job needs (a KPI stack beside a bridge, a KPI chain of
process steps) - said in the brief. **Words on the screen are plain labels**: never a question as a heading or title
("Which product groups land above or below?") and never an instruction line ("Type in the light-blue cells ...")
unless the user asks for it (user 2026-12-06). The cap counts only the kit's own light keys the report.json already sets
(`chart_look`, `refresh`, a row `heading`, a panel `compare`).

## The user's own layout (`"pattern": "user"`)

- A user's layout description is built **exactly**: `"pattern": "user"` and `"user_layout": "<their words>"`. Report
  intelligence still writes the questions and picks the charts by the catalogue; it flags only business problems,
  with *Say "as requested" to keep it*, and never swaps the layout for a pattern. The design check then reports its
  structure rules as WARN only; a wrong chart (stacked versions, a doughnut of 7+ parts) stays an ERROR.
- A picture, PDF or Excel mock-up keeps working as today (build skill: "Build it like this screenshot") - record it as
  `"pattern": "user"` with the reference named in `"user_layout"`.
- A partial wish ("plan-entry, but the chart first") keeps the pattern and applies the change; the mockup shows it
  before the build. When the change breaks the pattern's skeleton, record `"user"` and the wish.

## The design rules the compiler checks (the design check, one fast call)

Every brief that records `page_type` and `pattern` is checked at compile time, in the mockup run too - no agent. A brief
without them (every report.json written before 2026-12-02) compiles as before.

| Rule | Check | Level |
|---|---|---|
| D1-D3 | page type, pattern, its page type, a reason, the pattern's skeleton; `"user"` needs `"user_layout"` | ERROR |
| D4 | a KPI row holds 4-6 cards (7-12: balanced rows); 1-3 cards leave the band empty - add the KPI a question asks for, never a filler | ERROR (a Plan page: WARN - its cards are the plan's totals) |
| D5 | top down: no table-only row above every chart on a Monitor / Report page (not `statement` / `plan-review`: their table comes first) | WARN |
| D6 | a Monitor page fits one screen: at most 3 content rows on screen at once (rows of different views count apart) | WARN |
| D7 | no twins: two cards of one row never use the same chart type or family (bar / column, line / area / trend, stacked / stacked100) - merge them | ERROR (two bridges, which cannot be merged: WARN) |
| D8 | a chart type at most once per report (charts of different views are never on screen together) | WARN |
| D9 | the same members in two cards only with another measure | WARN |
| D10 | no meaningless chart: stacked / stacked100 of versions (the shares of versions mean nothing); a doughnut of more than 6 parts | ERROR |
| D11 | no KPI-look HTML tiles under the native KPI row - headline numbers are native KPI cards | WARN |
| D12 | a Plan page has its entry grid (plan-review: a read-only grid; simulate-decide: the What-If) and at most 2 charts | ERROR |
| D13 | an entry grid on a Monitor / Report / Explore page (input pages are separate) | WARN |
| D14 | visual balance: chart rows within 1.25x of each other's height; the narrow card of a wide+narrow row holds compact content | WARN |
| D15 | a chart's title names its measure ("Revenue by Month") | WARN |
| set | `python3 -I scripts/wss_design.py --set A.json B.json …`: no two reports of a set share a row structure (ERROR); a chart type in more than a third of a set of 3+ (WARN) | ERROR / WARN |

Not checkable before the build, so read in the review (SKILL.md step 8): **data-aware encoding** - values within 25 % of
each other show the change (variance bars, a fitted scale), never zero-based bars that all look the same; a near-equal
heatmap becomes a variance view.

## Fit rules known before the mockup

- A **bridge refuses a split by a filtered dimension** (02 of the examples dropped its Legal Entity filter): pick another
  split, or drop that filter, before the mockup.
- A **months table with year totals and variance** does not fit 1144 on a P&L: two tables (the year with Δ, then the
  months) - the `statement` pattern says so.
- A **variance table** (versions | Var. | Var. %) over members with their Names needs about 560 px (demo-model entities: 564): a 1-up card, or 2-up at 1288 - never a narrow card.
- An **entry grid** needs 1-up (its months need the width).
