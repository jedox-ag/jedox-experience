# Chart catalogue - pick the chart by the question it answers

Read this at step 4 of the design brief: **every question gets its chart from this table**, by the question the reader
asks - never from the report type's *Grid rows* recipe (that is the layout only) and never only from what the user
named (users do not name chart types). It fits any process - finance, sales, HR, ESG, S&OP, manufacturing, supply
chain, procurement, marketing, IT, SaaS, CAPEX, consolidation. The build skill's panel `"type"` is named in brackets; a
type without one is not built yet (a later round) - say so and offer the nearest type that is. How each type is
specified, its limits and what it refuses: `${CLAUDE_PLUGIN_ROOT}/skills/build-reports/references/panel-options.md`.

**Record the choice on the question** in the brief: `"asks"` = the row's question as written below, `"charts"` = the
types picked from that row, e.g. `{"id": "Q2", "text": "Which customers drive the gap?", "asks": "What matters most?",
"charts": ["pareto"]}`, and `"build_style"` on the brief (`"native"`, `"native+widgets"`, `"widget page"`). With build
style 2 or 3 every type of the row is a choice - the certified widgets (sunburst, quadrant, slope, IBCS variance ...)
as much as the native charts; with build style 1 (native only) pick the native types of the row (column, bar, stacked,
stacked100, line, area, doughnut, waterfall, heatmap, column_line, bubble). The compiler refuses a chart panel whose type its question
does not record.

| Question | Chart types (panel `"type"`) | Use it when | Not when |
|---|---|---|---|
| Are we on target? | bullet (`bullet`), gauge (`gauge`), progress list (`progress`), KPI tiles with sparkline (`kpi_tiles`); the native KPI card | a target the user named exists (a target version or a target measure) | there is no target: show the value against the comparison instead - a target is never assumed |
| How is it moving over time? | trend widget (`trend`), line / area / column (`line`, `area`, `column`), native combo of columns + a line on a second axis (`column_line`), combo widget (`combo`), small multiples (`small_multiples`), S-curve against a plan (`scurve`), forecast range band (`range_band`) | months of one year, two measures on two axes (combo: an amount and a % or a count) | a ratio would be added up over the period - read it per month |
| How does it compare with the comparison? | variance widget (`trend` / `tabs` variance view), IBCS variance bars (`ibcs_variance`), bridge (`waterfall`), version and comparison side by side (`column`, `bar`), table with `"variance"`, dumbbell (`dumbbell`), insight panel (`insight`, at most once in a set of reports) | version against comparison by member or by line, cost lines turn the colours round | there is no comparison filter |
| What matters most? | Pareto (`pareto`), IBCS variance bars (`ibcs_variance`), bars (`bar`, `column`, the `tabs` bars view), rank change (`slope`), ranked list with base values (`ranked`), dumbbell (`dumbbell`) | ranking members of one dimension by a value that adds up (Pareto: at most 20) | the measure is a ratio, a price or an average - shares need values that add up |
| What is it made of? | doughnut (`doughnut`), 100 % stacked (`stacked100`), stacked (`stacked`), treemap (`treemap`), sunburst (`sunburst`), org chart (`orgchart`), donut + legend table (`donut`) | parts of one whole at one period | the parts do not add up to the whole (ratios, overlapping members) |
| How does it flow? | funnel (`funnel`); later: Sankey | an ordered stage list the user gave (pipeline, order status, recruiting) | the stage order is not known - ask it; never take it from the hierarchy or the values |
| How are things spread, and how do they relate? | heatmap (`heatmap`), native bubble - X, Y and the size by member (`bubble`), scatter / bubble widget (`scatter`), quadrant matrix (`quadrant`), histogram / box plot (`distribution`), butterfly (`butterfly`) | members x months or two member lists | more than 15 x 13 cells |
| Is the process stable? | control chart (`control_chart`), calendar heatmap (`calendar_heatmap`, only with days in the time dimension) | monthly values of a stable process; days | fewer than 6 months with data (no limits) |
| Do plan and capacity fit? | capacity against demand (`capacity`); later: Gantt | demand and capacity in one unit | two different units |
| How do options compare? | What-If simulator (`whatif`), radar (`radar`) | levers on the selection's own numbers; 3-8 KPIs compared as shapes over 2-3 versions | a write-back is wanted - that is a planning grid or the Planner |

Rules that hold for every chart:

- **Targets, thresholds, bands and stage orders are business facts.** They come from the model (a target version or
  measure), the spec or the user - never from a rule of thumb. Missing = ask (the build skill refuses the spec until then).
- **One question per chart.** A chart that answers two questions is two charts or a tab widget.
- **Semantics first** (`references/number-semantics.md`): a ratio, price or average is never summed, stacked or shown
  as shares; a stock reads its closing month; a cost below budget is good (`"cost": true` turns the colours round).
- **Size by the card**: each widget type has a minimum card width (panel-options.md); more members than the type shows =
  a Top-N or a second chart, never a squeezed one.

## Native first - a widget only for what native cannot draw (2026-12-03)

Inside the row, **pick the native chart whenever Jedox draws the chart natively**: column, bar, line, area, stacked,
100 % stacked, doughnut, waterfall, heatmap, the native combo (`column_line`) and the native bubble (`bubble`) (plus the
native KPI card for a headline number). A certified widget is the pick only when native cannot draw it - the bullet,
gauge, progress list, the combo widget (build style 3, or a combo the native one refuses), small multiples, S-curve, range band, IBCS variance bars, dumbbell, ranked list with base values, Pareto, slope,
treemap, sunburst, org chart, funnel, scatter, quadrant, distribution, butterfly, control chart, calendar heatmap,
capacity, radar, the What-If, the insight panel and the tabs widget (one card switching views). So a line of the version
and the comparison by month is a native `line`, not the `trend` widget; 2-6 parts of a whole are a native `doughnut`, not
the `donut` widget. Build style 3 (a widget page the user asked for) is the exception. For a brief that records its
screen design the compiler prints `WARN design: ... Jedox draws this chart natively` (rule D16) for a `trend` or
`donut` panel - the build goes on.

Native charts keep the **series colours of the versions the report opens on** (they are set when the chart is built):
after a switch in the Version filter the series names and values follow, the colours stay (the compiler prints
`INFO colours: ...`). HTML widgets recolour with the filter. Say it when a user asks why a colour did not change.

## Best fit - then pick by the data's shape (2026-12-02)

The question picks the catalogue row; the **shape of the data** picks the type inside it. Record the rule a pick follows
as `"fit": "<rule id>"` on the question when it decides the choice (the compiler checks that the id exists). For a brief
that records its screen design (`"page_type"` / `"pattern"`), the compiler prints `INFO design: chart fit: ...` from the
data's shape where a pick ignores a better fit (`time-horizontal`, `many-members`, `few-for-ibcs`, `one-part`,
`deep-hierarchy`) - it never blocks; `parts-small` and `two-units` are rule ids a pick records, not INFO lines.

| Data shape | Best fit | Rule id |
|---|---|---|
| Months of a year | column or line - time runs horizontally (IBCS), never horizontal bars | `time-horizontal` |
| 2-6 parts of one whole at one period | doughnut (2-5 parts best) or a sorted bar | `parts-small` |
| 7-20 members | bar (horizontal, sorted when it is a ranking) or Pareto | - |
| More than 20 members | a Top-N bar or a Pareto, never all of them | `many-members` |
| Fewer than 5 members, version against comparison | a column pair with labels, or a bullet - IBCS variance bars need 5+ | `few-for-ibcs` |
| A hierarchy of 3+ levels, parts of a whole | treemap or sunburst (build style 2) | `deep-hierarchy` |
| Months with an actual / forecast cut-off | range band or S-curve (build style 2); natively a column split at the cut-off | - |
| Two measures in different units | native combo `column_line` (columns + a line on a second axis); the `combo` widget on a widget page | `two-units` |
| Three measures by member (X, Y and a size) | native bubble `bubble`, the average highlighted | - |
| Two versions over several members | IBCS variance bars or slope (rank change) | - |
| One part only | a KPI card or a bar, never a doughnut | `one-part` |

**Variety comes from the question, never for its own sake** (Few's "meaningless variety"): two cards side by side never
use the same chart form - when they answer the same kind of question, merge them into one chart (tabs, both series).
One chart type at most once per report, and in a set of reports at most a third of them unless the question demands it
(`wss_design.py` checks both). Prefer column, bar, line and waterfall; a doughnut only for 2-5 parts of one whole; never
a gauge where a bullet fits. A stacked or 100 % stacked chart of versions is meaningless (the shares of versions) -
stack the members of one version.

## Native chart techniques - opt-in looks of the native charts (Round G+J, 2026-12-03)

Copied from Jedox professional-services reports (`build skill references/native-charts.md` has the keys, limits
and the element each one is copied from). None is a chart type of its own except `column_line` and `bubble` above; the
others are keys the brief adds when the question asks for them:

- **Comparison as ◆ markers** (`"compare": "markers"` on a column, bar or `column_line`): the version as bars, the
  comparison as a diamond on each bar - calmer than paired bars for "how does it compare with the comparison?" by member.
- **Stacked-column bridge** (`"bridge": "stacked"` on a waterfall): the same bridge drawn as stacked columns (an
  invisible base, increase, decrease, total) - for a version-to-version bridge by line when the native waterfall's look
  does not suit.
- **Clean bars** (`"look": "clean"` on a panel, `"chart_look": "clean"` for the report): data labels in M / K, no grid,
  tighter bars. Never changes a chart that does not ask for it.
- **Heat table with a legend row** (`"heat"` on a months tree table of a ratio / average): each month coloured by its
  distance to the total in 5 steps, with a chip row that says what each colour means. **The 4 cut points are a business
  fact** - from the user, never assumed.
- Every native `bar` lists its members **top-down in the model's order** (as tables and widgets do).
