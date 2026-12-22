# Panel options and edit tools (chunk 3 + D29 / D31, chunk 4 Planner, chart rounds 1-3) - opt-in only

Each key below is **only used when the user asks for it** - never added by default, never chosen by the compiler for a
simple report (a spec without these keys compiles exactly as before). **The chart widget types** (rounds 1-3, and the
What-If) are the exception on the design side: with build style 2 or 3 they are chosen in the brief from the chart
catalogue by the question they answer, like the native charts - the user never has to name them (2026-12-01). `scripts/wss_compile.py` checks every key before
anything is built (`ERROR spec:` lines that say what to ask the user). Cases: `tests/test_group_d2.py`, `tests/test_group_d3.py`, `tests/test_group_charts.py`.

## What-If simulator - `"type": "whatif"` (D29)

`{"type": "whatif", "title": "What-If", "q": "Q1", "sales": "Gross Sales", "discount": "Discount", "cost": "COGS", "volume": "Quantity"}`

- What it builds: the certified widget `assets/widgets/jx-whatif-widget.html`, alone on its own hidden sheet, its feed
  (tag | value from row 25) written by the compiler - every value a bare `PALO.DATAC` that follows the filters, the
  comparison read by the year rule. Sliders move volume, price, the discount rate (pp) and the unit cost of the
  selection; tiles show sales, net sales, profit and margin % against that base; a bar row shows the profit of the
  comparison, the base and the scenario. **Display only** - nothing is written to the cube.
- Discount and cost reduce sales whatever their sign in the cube. Without `"discount"` there is no discount slider (net =
  sales), without `"cost"` no cost slider and no profit tiles. The presets (Reset, Price, Volume, Cost) move ONE lever
  each - never a guessed side effect - within its slider's range, and say the value they set. `"levers": {"volume": 20, "price": 10, "discount": 5,
  "cost": 10}` sets the +/- ranges (whole numbers 0-50; 0 = no slider). `"net_label"` / `"profit_label"` name the tiles
  (default Net Sales / Gross Profit).
- Refused: no `"sales"`, a text measure, a measure named twice, a label with a line break, a discount / cost slider without its measure, every lever
  0, unknown keys, a card under 540 px (it fits 1-up, 2-up and the wide card of wide+narrow).

## Auto Commentary - `"type": "commentary"` (D29)

`{"type": "commentary", "measure": "Gross Sales", "volume": "Quantity", "margin": {"sales": "Net Sales", "profit": "Gross Profit"}, "by": {"dim": "Customers", "elements": ["Bars", "Hotels"]}}`

- What it builds: the certified widget `assets/widgets/jx-commentary-widget.html` - plain sentences computed from the
  feed alone (every number is a feed value or computed from feed values; nothing is typed or guessed): the headline
  (version, comparison, change in %), the largest increase / decrease and the largest share among the `"by"` members,
  a price and volume split that adds up exactly (`"volume"`), the margin % and its change in pp (`"margin"`). A line
  without its data is left out. `"cost": true` = higher is worse (colours swap). Display only.
- Needs a comparison filter. Refused: no `"measure"`, `"by"` outside 2-12 members or on the time / version / measure
  dimension or on a filtered dimension, a `"margin"` without both measures, a card under 340 px.

## Custom widget - `"type": "custom"` (D28)

`{"type": "custom", "html": "margin_ring.html", "feed": [{"tag": "SER_V", "label": "version"}, {"tag": "NS", "measure": "Net Sales"}, {"tag": "NS_C", "measure": "Net Sales", "series": "comparison"}, {"tag": "BARS", "measure": "Net Sales", "at": {"Customers": "Bars"}}, {"tag": "NOTE", "text": "..."}, {"tag": "CUST", "caption": {"dim": "Customers", "element": "Bars"}}]}`

- The user's own widget HTML (a file next to the report json), placed like every widget; the compiler writes its feed in
  the order given - `measure` (+ `series`, `at` pins), `label` (version / comparison Name with its year), `text`,
  `caption` (an element's Name). Build the HTML on `assets/widget-template.html` (`parseParams` with `case` tags): then
  `wss_widget_check.py` judges its tags and no agent is needed for the feed.
- Refused: a missing file, HTML that fails `html_check.py --widget` (fonts, colours, external code ...), no `__exec`, a
  certified widget's HTML (use its panel type), a feed without a measure read, a bad tag, two kinds in one item, `at`
  on the measure dimension, a text that is a formula or holds a line break, a feed of which the widget's parser reads no tag.

## Short chart labels - `"short_labels": true | N` (D30)

- On a column / bar / stacked / stacked100 / line / area chart with an element axis, a bridge or a heatmap: every member
  whose Name does not fit its slot (the drawing's own geometry) becomes a short form - stop words go, then the longest
  words (a word shared by many labels first) shrink to 4 letters + ".", then 1 letter (Hood-Type -> Hood-T. -> H-T.),
  then the room left is given back (D. -> Dis.), last a cut with "…"; two labels alike are retried with a longer first
  word. A months axis has nothing to shorten (an INFO line says so). A number N = at most N characters (an INFO line when the slots hold
  fewer). A member that fits keeps its live Name formula (the user's language); the short ones are plain text in the
  default language - every one is listed (`INFO short labels:`). The spec's own `"labels"` win.
- Refused: another panel type, a value outside 4-40, a dimension whose Names the profile did not read, labels that stay
  alike.

## Views - `"views"` + a row's `"view"` (E3)

`"views": {"var": "varView", "list": ["Simulate", "Explain"], "default": "Simulate", "label": "View"}` and per row
`"view": "Explain"` or `["Simulate", "Explain"]`.

- A ComboBox at the end of the filter bar lists the views (a custom list from the Parameter sheet, `rngViewList`, the
  Overview Dashboard's KPI switch); a row with `"view"` shows only while one of its views is selected - the canvas
  property `visibility_<uid>?=f:l` = `=IFERROR(@varView="Explain",TRUE)` on the row's white wrapper (band and spacing go
  together; the IFERROR wrapper shows the row on an error instead of hiding it - field note #6, 2026-12-01).
  Rows without `"view"` always show. The workbook open event sets the default. A report over several cubes is checked
  as a whole. The drawing and the mockup show every
  row (the geometry check needs them).
- Layout specs (`wss_edit.py --layout`) take the same as `"visible": "=FORMULA"` on a row; `wss_layout.py --from-file`
  reads it back; a later `--layout` moves the formulas to the new row uids (a layout without `"visible"` leaves the old
  properties dangling - they hide nothing, `--from-file` ignores them with a NOTE).
- Refused: `"view"` without `"views"`, a view not in the list, a view no row shows, a variable a filter uses, fewer than
  2 or more than 6 views, a default not in the list.
- **One ComboBox shown by a formula** (Round A, Prakash; opt-in - only when the user asks): `"visible": "=@varView=\"Detail\""`
  on a filter of `"filters"` shows that ComboBox only while the formula is TRUE (e.g. the Product filter only in the
  view that uses it). The ComboBox sits alone in a column stack of its own size and the stack carries the guarded canvas
  rule `=IFERROR(<formula>,TRUE)` - the mechanism of the rows above (Jedox keeps visibility rules on stacks); the other
  filters move up beside it. While hidden, its selection still filters every read that uses its variable - an
  `INFO filter:` line says so (pick an opening value that suits every view). `wss_layout.py --from-file` reads it back as
  `{"name", "visible"}`. Refused: a formula that reads its own variable (once hidden it never comes back), a variable no
  filter or View ComboBox sets, a formula without a variable, a text that is no formula.

## Write-back Planner - `"type": "planner"` (opt-in)

`{"type": "planner", "title": "Price Planner", "q": "Q3", "cube": "Pricing", "dim": "Products", "measures": ["List Price",
"Planned Discount %", "Standard Cost"], "version": "Budget", "reference": "Actual", "labels": {"Planned Discount %": "Discount %"}}`

- What it builds: the certified widget `assets/widgets/jx-planner-widget.html`, alone on its own hidden sheet. It plans the
  values of ONE element - the selection of the report's filter on `"dim"` - in a cube WITHOUT a time dimension (a pricing
  cube), and writes them with NO splash: only when the selection is a base element and the version is not Actual. Rows per
  measure: the reference version (read-only), the current value, the new value, the change (% / pp); Save and Reset.
- The write is the guarded pattern (`references/widget-data-flow.md`): Save sends ONE payload `<stamp>~<v1>~<v2>~...~` into the
  widget's target D50 (each value x 10000 as a whole number - no decimal separator reaches the sheet; an unchanged value is
  empty and not written), the cells below parse it (FIND chain), the guard cell (D62 with three measures) passes it only when the payload's stamp equals the live
  `<version>^<element>` AND D52 writable = not Actual and `PALO.ETYPE` numeric, and one `PALO.SETDATAIF(..., FALSE, ...)`
  per measure writes it; 1.5 s later the widget sends `__off~` (the stamp no longer matches), so a recalculation never writes
  again. The feed re-reads the cube: the widget says "Saved" (no confirmation within 6 s: it says so). A box left as shown is
  never sent; a typed thousands separator ("4,400") is refused, never guessed; a recalculation keeps what is being typed.
  A rate whose name holds "%" is shown and typed in % (stored 0.0515). `wss_widget_check.py` checks the write cells are the
  guarded pattern (target empty, every write a guarded `SETDATAIF` with splash `FALSE`, the stamp and the base test).
- `"version"`: the written version (else the Version filter - its cube must share that dimension); `"reference"`: another
  version shown read-only (with the Version filter, the selection may be that version too - then both columns are the same); `"fixed"`: {dimension: base element} for every other dimension of the cube; `"labels"`: short captions.
- Refused: a cube with a time dimension, a cube not in the model profile (add it to raw.json "cubes" / "elements" / "rules"),
  another dimension without `"fixed"`, a consolidated `"fixed"`, `"dim"` without a report filter on it, 1-4 measures that are
  numbers of the cube and that no cube rule calculates, an Actual `"version"`, a card under 400 px, unknown keys.
- Building it is no database write; **testing it is - ask the user first** (SKILL.md, *Writing to the database*). Its
  `"cube"` is the cube it writes: the Planner sits with the report's own cube (no multi-cube question).

## Chart widgets, round 1 - `"bullet"`, `"gauge"`, `"combo"`, `"kpi_tiles"`, `"pareto"`, `"funnel"`, `"ibcs_variance"`, `"progress"`

Each one is a certified, **display only** widget `assets/widgets/jx-<type>-widget.html` (own code, no library, under
15 KB), alone on its own hidden sheet. The compiler writes its feed (tag | value from row 25): every value is a bare
`PALO.DATAC` that follows the filters, labels are captions (Name attribute, the user's language), a comparison is read
by the year rule (Actual and forecasts from the year before), a target version at the version's own period. The widget
computes only display maths (sort, cumulative %, conversion, % of target) and fills its card from its own size.
**A target, a threshold, a band and a stage order come from the user** - a spec without them is an ERROR that says to
ask; nothing is assumed. Pick the chart by the question (`references/report-intelligence/references/chart-catalogue.md`).

| Type | Keys (besides `title`, `q`, `height`, `cube`) | Limits | Example |
|---|---|---|---|
| `bullet` | `measure`, `target` (required), `by`, `bands`, `cost` (true / false / a list of rows), `labels` | 1-8 rows; card >= 340 | `{"type": "bullet", "measure": "Net Sales", "target": {"version": "Budget"}, "by": {"dim": "Customers", "elements": ["Bars", "Hotels"]}, "bands": [0.8, 1.0]}` |
| `progress` | `measure`, `target` (required), `by`, `cost` (true / false / a list of rows), `labels` | 1-12 rows; card >= 340 | `{"type": "progress", "measure": "Net Sales", "target": {"measure": "Sales Target"}, "by": {...}}` |
| `gauge` | `measure`, `target`, `thresholds` (both required), `cost` | one value; card >= 300 | `{"type": "gauge", "measure": "Net Sales", "target": {"version": "Budget"}, "thresholds": [0.9, 1.0]}` |
| `combo` | `columns`, `line` (two measures), `x` (`"months"` or `{"dim", "elements"}`), `labels` | 2-15 members; card >= 80 + 30 per bar (12 months: 440) | `{"type": "combo", "columns": "Net Sales", "line": "Gross Margin %"}` |
| `kpi_tiles` | `measures`, `cost` (a list of them), `spark` (default true) | 2-6 tiles; card >= 340 | `{"type": "kpi_tiles", "measures": ["Net Sales", "COGS", "Gross Margin %"], "cost": ["COGS"]}` |
| `pareto` | `measure`, `by` (required), `labels` | 2-20 bars; card >= 80 + 30 per bar (15: 530) | `{"type": "pareto", "measure": "Net Sales", "by": {"dim": "Customers", "elements": [...]}}` |
| `funnel` | `stages` `{"dim", "elements"}` in the user's order (required), `measure` (not when the stages are measures), `labels` | 2-8 stages; card >= 340 | `{"type": "funnel", "measure": "Quantity", "stages": {"dim": "Order Status", "elements": ["Planned", "Confirmed", "Delivered"]}}` |
| `ibcs_variance` | `measure`, `by` (required), `cost` (true / false / a list of rows), `labels`, `unit` (opt-in `""` / `"K"` / `"M"`: the unit a filtered slice needs - one cost centre's gaps in K under totals in M showed "-0.0M"); a comparison filter | 1-15 rows; card >= 520 | `{"type": "ibcs_variance", "measure": "Net Sales", "by": {"dim": "Customers", "elements": [...]}}` |

- `target`: `{"version": "Budget"}` (the same measure of a target version) or `{"measure": "Sales Target"}` (a target
  measure of the same version). `bands` (bullet): 1-3 ascending shares of the target, `[0.8, 1.0]` = 80 % and 100 %.
  `thresholds` (gauge): 1-2 ascending shares of the target - below the first red, between amber, above the last green.
  `cost: true` = lower is better (the colours turn round). `"by"` (bullet, progress, ibcs_variance) or `"stages"`
  (funnel) on the measure dimension makes the rows measures - no `"measure"` then, one kind of number (the same unit and
  scale), their target a version. A target version is a plan (Budget, Target), read at the same period - Actual and
  forecasts are comparisons (the comparison filter, read from the year before).
- What each draws: **bullet** a bar per row, the target mark, the bands behind, value and % of target; **progress** a %
  bar (full = target reached, green; a cost over its target red), "no target" where the target reads 0; **gauge** a
  half-ring in the threshold colours, the needle, % of target and the change against the comparison; **combo** columns
  on the left axis, the line on its own right axis (a % line is read per point, never added up), months end at the last
  month with data; **kpi_tiles** value, change against the comparison (a % measure in pp) and a 12-month sparkline;
  **pareto** sorted largest first in the widget, cumulative % line, an 80 % mark, every bar in the version colour
  (negative values: no cumulative line, a note says why); **funnel** the stages in the spec's order, centred
  bars, the conversion from the stage before and overall; **ibcs_variance** absolute variance bars and % pins around
  zero, green better / red worse, a comparison of 0 shows "-".
- Labels are never cut where the spec check allows the card: the label column grows to two lines, x labels wrap or turn;
  `"labels": {member: "short text"}` shortens a long Name (`"short_labels"` is for the native charts and is refused here).
- Height: 300 (combo, Pareto 330 for the legend row); `"height"` overrides it within what the rows need (up to 900).
- Refused (each an `ERROR spec:` line): a missing target, thresholds, stages or `by`; a stage list given as a `root`;
  more members than the limit ("show a Top-N, or split the chart"); a card under the type's width (names the layouts that
  fit); `by` / `x` on time, version, or a dimension a filter selects; a Pareto of measures or of a ratio / average
  (shares need values that add up - the brief's semantics); a ratio or average read at the selected period that no cube
  rule calculates; a Pareto of a % / rate; measure rows of different kinds of number; Actual or a forecast as the
  target; a text measure; a measure named twice; `labels` for a member the panel does not list; unknown keys; an
  IBCS chart without a comparison filter; a feed of more than 300 reads.
- The native combo is `"type": "column_line"` (copied from a reference report's saved chart, `references/native-charts.md`); a native gauge is not built (no saved sample).
- Cases: `tests/test_group_charts.py`.

## Chart widgets, rounds 2 and 3 - analysis, hierarchy, operations

The same pattern as round 1: each type is a certified, **display only** widget `assets/widgets/jx-<type>-widget.html`
alone on its own hidden sheet. Its feed holds bare reads that follow the filters, captions through the Name attribute,
the comparison by the year rule, and month keys in column C. Hierarchies come from the model profile. **A threshold, a
plan, a band's two edges and a radar's series come from the user** - a spec without them is an ERROR that says to ask.

| Type | Keys (besides `title`, `q`, `height`, `cube`) | Limits | Example |
|---|---|---|---|
| `scatter` | `x`, `y`, `size` (optional: a bubble), `by`, `labels` | 2-40 points; card >= 340 | `{"type": "scatter", "x": "Net Sales", "y": "Gross Margin %", "size": "Quantity", "by": {"dim": "Customers", "elements": [...]}}` |
| `quadrant` | as scatter + `thresholds` (required: `{"x": <number> \| "mean", "y": ...}`), `quadrants` (4 labels) | card >= 400 | `{"type": "quadrant", ..., "thresholds": {"x": "mean", "y": 0.38}}` |
| `treemap` | `measure`, `by` `{"dim", "root", "levels": 1 \| 2}` (default 1) | <= 60 members, <= 20 groups at 2 levels; card >= 340 | `{"type": "treemap", "measure": "Net Sales", "by": {"dim": "Customers", "root": "All Customers", "levels": 2}}` |
| `sunburst` | `measure`, `by` `{"dim", "root", "levels": 2 \| 3}` | <= 60 members; card >= 300 | as treemap |
| `orgchart` | `measure`, `by` `{"dim", "root"}`, `open` (2 \| 3) | <= 60 members, 6 levels; a member's children fit one row (76 px a box); card >= 400 | `{"type": "orgchart", "measure": "Net Sales", "by": {"dim": "Customers", "root": "All Customers"}}` |
| `distribution` | `measure`, `by` `{"dim", "root"}` (its base members) | 5-200 base members (strict); card >= 340 | `{"type": "distribution", "measure": "Net Sales", "by": {"dim": "Customers", "root": "All Customers"}}` |
| `butterfly` | `by`, and `left` + `right` (two measures of one kind) or `measure` (version against comparison), `labels` | 1-15 rows; card >= 400 | `{"type": "butterfly", "measure": "Net Sales", "by": {...}}` |
| `slope` | `measure`, `by`, `between` (`"comparison"` default, or `{"periods": [P1, P2]}`), `cost`, `labels` | 1-15 rows, height >= 48 + 13 per row; card >= 340 | `{"type": "slope", "measure": "Net Sales", "by": {...}, "between": {"periods": ["2026", "2027"]}}` |
| `small_multiples` | `measure`, `by`, `comparison` (true: a grey comparison line) | 2-12 members, each mini chart >= 60 px high (else give `height`); card >= 340 | `{"type": "small_multiples", "measure": "Net Sales", "by": {...}, "comparison": true}` |
| `control_chart` | `measure` | the 12 months; card >= 440 | `{"type": "control_chart", "measure": "Quantity"}` |
| `calendar_heatmap` | `measure` | needs a time dimension with DAYS - this plugin's time model reads no day level yet, so every spec is refused (the message suggests the months heatmap) | - |
| `scurve` | `measure`, `plan` (required: `{"version": "Budget"}`), `cost` | 12 months; card >= 440 | `{"type": "scurve", "measure": "Net Sales", "plan": {"version": "Budget"}}` |
| `range_band` | `measure`, `low` + `high` (required: both `{"version": V}` - a plan or forecast, not Actual - or both `{"measure": M}`) | 12 months; card >= 440 | `{"type": "range_band", "measure": "Net Sales", "low": {"version": "Budget"}, "high": {"version": "Forecast"}}` |
| `capacity` | `demand`, `capacity` (two measures of one kind), `x` (`"months"` or `{"dim", "elements"}`), `labels` | 2-15 members; card >= 80 + 30 per bar | `{"type": "capacity", "demand": "Hours needed", "capacity": "Hours available"}` |
| `radar` | `measures` (3-8 axes) or `measure` + `axes` `{"dim", "elements"}`; `series` (required: 2-3 of `"version"`, `"comparison"`, a plan version) | card >= 300 | `{"type": "radar", "measures": ["Net Sales", "Gross Margin %", "Quantity"], "series": ["version", "comparison"]}` |

- What each draws:
  - **scatter / quadrant**: points (bubble area = the size measure), labels while they fit; the quadrant's dashed lines
    at the spec's thresholds (`"mean"` = the mean of the shown points) and its four labels.
  - **treemap / sunburst**: areas or angles are each member's share (squarified / its share of its parent), computed in
    the widget; members of 0 or below are left out, the note says how many.
  - **orgchart**: top-down boxes with one value each; it opens on `open` levels; a click on a box with + opens it (a
    redraw, nothing written); a level too wide for the card keeps one branch open, its boxes narrower.
  - **distribution**: a histogram and a box plot of the base members; an empty cell (exactly 0) is left out.
  - **butterfly**: back-to-back bars on one scale; a value below 0 in red.
  - **slope**: ranks on both sides and their change, green up / red down (cost turns it round).
  - **small_multiples**: one mini line chart per member, each on its own scale.
  - **control_chart**: an XmR chart of the months with data (an empty month, 0, is left out): mean and +/- 3 sigma with sigma =
    the mean moving range / 1.128 (6 months needed for the limits), a month beyond them red.
  - **scurve**: the version and the plan added up month by month, the version to date against the plan to date.
  - **range_band**: the band between the two edges and the version's line, a month outside the band marked.
  - **capacity**: demand columns against the capacity step line, a column over capacity red, the peak utilisation.
  - **radar**: every axis on its own scale (its largest value over the series is the rim) - it compares shapes.
- Refused (each an `ERROR spec:` line):
  - A missing threshold, plan, band edge or radar series.
  - Actual or a forecast as a plan or a named radar series (those are comparisons).
  - A root without children, or a tree over a filtered dimension.
  - A child with a weight other than +1 in a treemap or sunburst (no plain whole).
  - Over the member, node or base limits.
  - Two measures of different kinds on one scale (butterfly, capacity).
  - A ratio added up (treemap, sunburst, org chart shares; S-curve months).
  - A calendar heatmap without days.
  - A card under the type's width (the message names the layouts that fit).
  - Unknown keys.
- Cases: `tests/test_group_charts.py`.

## Chart widgets, Round I - `"dumbbell"`, `"ranked"`, `"donut"`, `"insight"` (opt-in)

`{"type": "dumbbell" | "ranked" | "donut" | "insight", "title", "q", "measure": M, "by": {"dim", "elements": [...]},
"cost": true | false, "labels": {member: "short text"}}` - certified display-only widgets (assets/widgets/jx-<type>-widget.html),
one feed: the version and the comparison per member (bare reads that follow the filters) and, for the donut and the
insight panel, the measure at the selection.

| Type | Shows | Members | Needs | Catalogue row |
|---|---|---|---|---|
| `dumbbell` | per member the comparison (hollow dot) and the version (filled dot) on a fitted scale, joined green / red; the biggest moves first | 2-15 | a comparison filter; a card of 400 px | What matters most? · How does it compare with the comparison? |
| `ranked` | members ranked by the version value: rank, bar, a tick at the comparison, the version AND the comparison values (the base values), the change | 2-15 | a card of 400 px (the comparison optional) | What matters most? |
| `donut` | 2-6 parts of one whole, the total in the centre, a legend table (value, share, change); in a card under 420 px the table goes below the donut (vertical mode); members at 0 or below are no parts and are named under the table | 2-6 | values that add up (never a %) | What is it made of? |
| `insight` | the headline value against the comparison (change, change %) and the members that drive it up / hold it back; a short card shows the headline only | 2-12 | a comparison filter; **at most once in a set of reports** (`wss_design.py --set` WARN) | How does it compare with the comparison? |

Rows fill their card; rows that do not fit are left out and named ("+N more") - never a cut row. Refused: a member list
outside the counts, a filtered dimension as "by", a % measure in a donut, a missing comparison filter for the dumbbell and the
insight panel (the ranked list and the donut show the change only when there is one). Cases: `tests/test_chart_look.py`.

**The look of every chart widget (Round F):** the JX-DRAW v2 block in every widget draws rects on whole pixels
and 1 px lines on the half pixel (crisp, as the native charts); the chart widget (`trend` / `tabs`) has no comment line,
a centred legend (line + marker for a line, a square for bars), 12 px axis text, the trend on a fitted scale with a
marker on every month and no value axis, grid or area, thick bars with the comparison above the version and value
labels on both or none (`"values": true` on the `"bars"` view), the members in the model's order unless the question is a
ranking. A report built before keeps
passing `wss_widget_check.py` (`assets/widgets/cert_history.json`: INFO "an older look - re-compile").

## Panel buttons - `"buttons"` on any panel (Round D, opt-in)

`{"title": "Revenue by Month", ..., "buttons": [{"text": "Show detail", "set": {"var": "varView", "value": "Detail"}},
{"text": "Sales Planning", "path": "//Models/Sales/Sales Planning"}, {"text": "Close", "close": true}]}`

Up to three buttons in the panel's own header, right of its title (field note: buttons sat only in the header banner; ui-spec:
action buttons in the header of the panel they act on). Each has a `"text"` (at most 28 characters, unique in the panel)
and exactly one action - only the click actions Jedox-saved files hold:

| Key | Does | Look | Saved form (source) |
|---|---|---|---|
| `"path": "//Models/..."` | opens that report | pink (navigation) | hyperlink `_self`, as the banner's navigation buttons (Dashboard_Head_of_Sales) |
| `"set": {"var", "value"}` | sets a filter's or the views' variable: an element its filter lists (a version list, the members of a hierarchy filter's root), or one of the views | the first action navy filled, the others white with a 1 px navy border (the canvas side keys) | setval with the value as its source (StylesheetSK's buttons), recalc on (OPEX_Forecast's buttons) |
| `"close": true` | closes the report | as an action | `wbcls` (OPEX_Planning "Close") |

Every button keeps the invisible icon object (without it Jedox cannot close the report). The panel needs a `"title"`.
Refused: more than three, unknown keys, no or two actions, a long or repeated text, a path not starting `//`, a variable
no filter or view of the report reads, a value its filter does not list, a title and buttons wider than the panel header. A `"set"` button acts: check-all asks for the
independent checker (`AGENT: needed`); a `"path"` gets the banner buttons' WARN to re-point the target after the import.
**Not built** (no Jedox-saved sample): a button that runs a macro. Cases: `tests/test_round_d.py`.

**When to offer which (Round D import, user 2026-12-02):**
- A `"set"` button with a **fixed value** ("Entity 11") is a **shortcut to one fixed state** the user names ("Show
  detail", "Group view", "Back to summary") - never a stand-in for a filter. To pick any entity the page has its ComboBox.
- A `"close"` button only in a **full-screen or hub app** (a report opened in its own frame or from a start page). In a
  report opened from the Jedox file tree the Jedox tab closes it already, so a Close button there is not offered.

## Attribute screen - `"type": "attributes"` (Round D, opt-in)

`{"type": "attributes", "title": "Product names", "q": "Q3", "rows": {"dim": "Product", "root": "All products"},
"attributes": ["Name", "Description"], "labels": {"Description": "Note"}, "language": "~"}`

Edit element attributes on screen (field note: attribute values are entered in reports - stop an attribute load
that would overwrite them). **An admin / master-data screen** (user 2026-12-02): offer it only for maintaining master data
(names, descriptions, mapping attributes) by the model owner - never as a panel of a business report or dashboard. The members of `"rows"` as a tree DynaRange (top down, the element itself in the first
column - its Name may be an edited column), one typed column per attribute: the bare
`PALO.DATAC(rngDB,"#_<dim>","<attribute>",<element>,"~")` in the attribute cube's order, open on every row (attributes
belong to consolidated members too), the Input class, text - or a number when every value the profile read is one.
`"language": "user"` writes the login language (`rngLanguage`) instead of the base value `"~"`. 1 to 6 attributes, each
one the model profile **proved** on that dimension: `Name` is always read; any other through `raw.json`
`"attributes": {"Product": ["Description"]}` (one more profile read per attribute, `<dim>_attr_<attribute>`; a profile
without the key reads as before). Refused: an attribute not proved or missing (it would show #VALUE!), a list of elements,
more than 300 members (paging), unknown keys, a row other than `1-up` (a tree table is never squeezed), a screen that
does not fit its card. The formula test reports the typed cells (`INFO attribute cells:`; they write the attribute cube,
not the write test's cube cells), check-all row 5 names them and asks for the independent checker (no script tests an
attribute write); a question answered only by attribute screens counts their text as data. Several cubes: the screen
may list a dimension of any report cube. Cases: `tests/test_round_d.py`.

**Not built in Round D, for want of proof:** the KPI comparison type 'Variance' (its KPIDATA code; the pp is shown through the label since Round G+J) and a 4th nested level.

## Finalise opt-ins - KPI stack, storytelling, planning hint (2026-12-03, opt-in)

Only when the brief asks for them - a standard report never uses them (their code is `scripts/wss_story.py`, loaded only
then). Every key is checked; a wrong value is a spec ERROR.

| Key | Where | What it builds | Refused |
|---|---|---|---|
| `"type": "kpi_stack"`, `"kpis": [{"title", "measure", "q", "cost"} x 2-3]` | a panel in the narrow card of `wide+narrow` / `narrow+wide`, or a `3-up` card | 2-3 native KPI cards stacked in one card (gap 8, at least 82 px each) beside a bridge, a chart or a table - the headline of a variance or scenario row (report-types *Grid rows*). The cards bind like the KPI row's (version, comparison with its year, cost colours; a measure of another cube binds that cube, as a KPI row card does) | 1 or 4+ cards, another card position, `"cube"`, other keys |
| `"subtitle": "<text or formula>"` \| `true` | report.json top level | one white 12 px line under the banner title (the banner grows by 10 px); `true` = live: the version against the comparison with their years ("Budget 2026 vs Actual 2025"), as a row subtitle | an empty value |
| `"refresh": true` | top level | "Last refresh dd.mm.yyyy hh:mm" right in the banner (`NOW` - Jedox recalculates it when the report opens or recalculates) | any other value |
| `"kpi_chain": true` | top level | a navy "→" between the KPI row's cards - a process chain (Revenue → Gross Profit → EBIT); the row keeps its width; not checked by D4 (a short row on purpose) | a row the arrows do not fit: 2-5 cards at 1144, 2-4 at 1288 |
| `"heading": "<text>"`, `"subtitle": "<text>" \| true` | a content row | a section heading (navy 14 px bold) above the row's cards, inside its band, with a muted subtitle beside it; `true` = live: the version against the comparison with their years ("Budget 2026 vs Actual 2025"; without a version filter the heading stands alone) | a subtitle without a heading |
| `"hint": "<one line>"` | any titled panel (a planning grid first) | one muted 12 px line under the card header ("Type the units in the light-blue cells - the closed months are locked"); the row grows by 22 px | an untitled card, more than 140 characters |

Not built (said to the user): a planning grid beside the chart of its effect in one row - a 12-month grid needs its
element and measure columns + 13 number columns (at least ~860 px with short Names), more than the wide card of
`wide+narrow` holds (732 px at 1144, 828 px at 1288); the compiler says the px it needs. Build the grid 1-up with its
effect chart in the row below (pattern `plan-entry`).

## The visual kit - `"visual_kit": "auto"` in the brief (2026-12-06)

The report intelligence records it in every new brief: the compiler (`scripts/wss_kit.py`, loaded only then) adds the
screen pattern's light features below - section headings with a live subtitle, the clean native bar look, ◆ comparison
markers with their card guide - at most 4, never a key the report.json already
sets, never a heavy feature, never "Last refresh" (user 2026-12-07; `"refresh": true` only when the user asks for it). `"off"` builds a plain screen. The table per pattern and when each feature is skipped:
`references/report-intelligence/references/screen-patterns.md`, *The visual kit*. `INFO design: visual kit ...` says what it
added; the mockup shows the same line above the canvas.

## Round G+J opt-ins (2026-12-03) - native charts, planning, tables, layouts, screen

Only when the brief asks for them; each block lives in its own lazy module, so a standard report never loads it.

**Native chart techniques** (`scripts/wss_native.py`, copied from the reference reports's reports in `assets/components/native/`):
`"type": "column_line"` (native combo: columns + a line on a second axis), `"type": "bubble"` (+ `"average"`),
`"compare": "markers"` (◆ comparison on native bars / columns), `"bridge": "stacked"` on a waterfall (stacked-column
bridge), `"look": "clean"` on a panel or `"chart_look": "clean"` on the report (data labels, no grid, the reference reports'
paddings), `"heat"` on a table (5 conditional-format steps + a legend chip row; the four thresholds are the user's - refused
without them). Not opt-in: every native `bar` now lists its members top-down, as the tables and widgets do. Keys, limits,
refusals and the element each is copied from: `references/native-charts.md`.

**Planning** (`scripts/wss_entry.py`):
- `"columns": "measures"` (input panel) - an entry table: rows = a DynaRange / listed rows, one typed column per
  `"measures"`, read-only `"show"`, optional `"comment"` (a TEXT measure), `"labels"`, `"row_header"`; `"time": "<base
  month | year>"` pins its time (else the period filter's year: an entry splashes into the months, locked like the
  12-month grid's year column). Sized for the wide card of wide+narrow (732 / 828 / 1036 px) or a 2-up card - beside the
  chart of its effect. Refused: rows = the measure dimension, a rate / C:-rule measure typed at a year, `"reference"`,
  `"splash"`, `"year"`, `"year_picker"`, too wide.
- `"paging": N` (input panel, 5-100) - one page of the base members under the root, the pager (First / Prev / "Page x of
  y" / Next / Last) under the table, the macro Module1 (one module with any macro buttons). One per report; not on line
  items; needs `"rows": {"dim", "root"}` and a card of at least 628 px (1-up, 2-up at 1288 / 1600, the wide card).
- `"reference"` now also on a line-item grid (rows = the measure dimension).

**Tables and KPI cards** (`scripts/wss_tk.py`, details in `references/table-options.md`): `"nest"` inside `"nest"` = a
3-level drill table (level 1 fixed sections, levels 2-3 the nested DynaRange pair; limits 6 sections / 60 / 300 members /
200 rows at open); `"collapsed": true` on a read-only tree table (opens at its root, the card as tall as what opens, a
guide line; not in a stacked split card or a hero). Not opt-in: a % KPI card shows its change in percentage points
("Budget 2025 +2.0pp", `references/kpi-percentage-points.md`).

**Layouts and screen** (`scripts/wss_screen.py`, the full table in `references/canvas-grid.md`, *Round J opt-ins*):
- Row `"layout"`: `"hero"` (first row, once, at most 1.25x the tallest other row) | `"split-narrow"` | `"split-wide"` (two
  stacked cards beside one) | `"4-up"`; report `"width": 1600` (never picked by itself).
- Panel `"guide"`: `"<text, at most 80 characters>"` | `"=<formula>"` - grey, right of the title (a formula takes all the
  room the title leaves); needs a `"title"`.
- Row `"steps": true` - the cards' titles numbered "N · title" across the step rows, an arrow → / ↓ in each step card's
  header but the last; at most one button per step card; not on a split row; at least 2 steps.
- Panel button `{"text", "macro": "Module1.<function>"}` - the function from the report's `"macro_code"` (PHP functions
  without "<?php", a text or a list of lines, no arguments), a certified one (`Module1.recalc_report`) or a pager
  function. Running a macro is unproven until the import - say so.

**Widget text (not opt-in):** every certified widget draws its axis, legend, label and value text at 12 px (the native
charts' size). A card too small for its rows shows "+N more" rather than a smaller font; a point label that would collide
is left out (hover the point); a long Name is shortened with "…". The minimum widths and heights are unchanged.

## Time-axis table - `"columns": "time"` (smart grid part A, 2026-12-06, opt-in)

A read-only tree table whose columns are the time axis - any time dimension, weeks included (rows may be the line items of
the measure dimension, each in its own number format - *Line items as rows over time*):
`{"type": "table", "columns": "time", "measure": "Net Orders", "rows": {"dim": "Category", "root": "All Categories"}}`.
The columns are ONE horizontal DynaRange over the time tree from the time filter's selection (the proven D25
mechanism: rows, formats, statement look, frame as every read-only table; the frame keeps THREE spare rows). The
compiler fits it to its card by itself (`wss_grid.py`, from the profile hierarchy and the column widths of the data)
and says what it chose in `INFO time axis`:

- **The whole year fits** - built exactly as D25 (HFILTER(@<time var>), the Month filter's regex, level 99, +/-); on a
  week model the regex keeps out the cumulative _STD / _STG elements, as the zoom does.
- **Zoom** (the Retail_MFP Category WSSI Plan v4 design) - the year + one band level for the whole year (weeks: the
  periods P1..P12) + only the children of the selected band element (that period's weeks), by a regex in the Parameter
  cell `rngGridRx_<tag>` (PALO.ECHILD with IFERROR, up to the largest child count) over `rngGridRoot_<tag>` (the
  year). Intermediate levels (half, quarter) stay when they fit; a level whose Names are all empty is skipped. The
  deepest band that fits wins, counted over EVERY selection the filter offers; +/- stays inside that set.
- **Neither fits** - a spec ERROR with the width needed: give `"width": 1600`, a 1-up card or shorter row Names. Never
  built cut (a Jedox frame never scrolls sideways).

Needs: the time dimension's hierarchy in the profile (raw.json `"hierarchy"`), rows as one tree, the time filter - its
`"default"` an element the filter lists (a year, half, quarter or period of a week model; never "All Weeks", a week or an
_STD element: a spec ERROR). The filter highlights its opening element through the hierarchy parents.
Refused with it: `"totals"`, `"variance"`, `"month_dynarange"`, `"hide_empty"`, `"heat"`, `"collapsed"`, `"nest"`,
`"blocks"` (a planning grid over the time axis is an input panel: *Planning across time*). **A week model** (Year > yyyy-H > yyyy-Q > yyyy-P > yyyy-W, wss_time) refuses every
months-only feature - a months table, year totals, a chart or heatmap over `"x": "months"`, the trend / tabs widgets, a
12-month planning grid - with a spec ERROR; its time filter lists years, halves, quarters and periods (no weeks, no _STD / _STG).
Proven offline only: the import must show the zoom opening a period's weeks and +/- on the band level.

**Worker D (user import 2026-12-07: "no week columns visible").** A week model's time filter without a `"default"` opens on
the CURRENT period - the profile's `CURRENT` line: the last period whose `#_Week` attribute "Actualised" is above 0 (a
period holds the count of its actualised weeks; Retail_MFP: 2021-W5 is the last actual week, so 2021-P2), else the latest
period with Actual data (probe `<cube>_ap`), else the year as before; a `"default"` in the spec is kept. The zoom opens the
weeks of a FOCUS period at every selection (Parameter `rngGridFocus_<tag>`): the selected period; at a year / half / quarter
the current period when it lies inside it, else its first period (PALO.ECHILD down) - so weeks always show. The DynaRange's
"Drill down, begin at level" is the depth of the filtered zoom (year, half, period, week = 4): level 99 opened the year
one level only (D25 import: year + quarters; G1 import: 2021 | SS 21 | AW 21 - the first half's periods sat under the
closed SS 21). Header: year | H1 | P1 .. P6 | H2 | P7 .. P12, the focus weeks right after their period, at most 20 columns.

## Balance sheet grids - `"base"`, `"columns": "members"`, `"show"` (smart grid part B, 2026-12-06, opt-in)

**Balances are never summed.** The model profile reads the cube rules: an element whose rule returns CONTINUE (or
STET) when the time element is consolidated - Example: `IF(OR(PALO.ETYPE("","Month",!'Month') == "consolidated",
...), CONTINUE, ...)` on Transaction Type Opening / Closing - is calculated on base months only, so Jedox ADDS the
monthly values up over a quarter or a year. Only when its rule ALSO carries the value forward - it reads the cube's
_YTD element, the year's first period (`CONCATENATE(LEFT(!'Month',4),"-01")`) or the previous period (a PreviousMonth
attribute, `PALO.EPREV`) - the profile records it as a BALANCE (`BALANCE` line, cube `"balance"`); an element that reads
a balance is one only when its name says so (Closing Check). A prior-year offset (`LEFT(..,4)-1`), a seasonal read and
a period difference (Delta ~ = ~ - previous ~) are movements and add up correctly; any other guarded element is
`BASE-ONLY` (a WARN where a year is read). Every read of a balance at a time element that can be consolidated is a
spec ERROR naming the element, the rule and the fix: the selected period of a time filter that can select a year,
`"totals"`, a time-axis table (`"month_dynarange"`, `"columns": "time"`), a widget that adds the 12 months, a planning
year total. A Name alone (Opening, Closing, Balance, Stock, Headcount, Inventory) with no rule evidence is a WARN at
most - and only in a report that uses a key below or on a profile that records balances.

**`"base": true` on the time filter** - the Month ComboBox lists only base periods (the Month filter's own subset with
a month-only regex: no years, quarters, YTD); it opens on the latest month of its year that holds Actual (the profile's
Actual months), else the year's last month; a given `"default"` must be a month. On a WEEK model it lists the weeks
and opens on the LAST week of its year (the profile holds no Actual weeks - give `"default"` for the latest week with
Actual). Refused with a year picker and on a planning template. The comparison still reads the same month a year back for Actual and forecasts.

**Members as columns** - `{"type": "table", "columns": "members", "members": {"dim": "Transaction Type", "elements":
["Opening", "Delta", "Closing"]}, "measure": "Adjusted and Posted", "labels": {"Delta": "Movement"}, "rows": {"dim": "BS
Account", "root": "100000"}}`: the measures table with the column dimension as a parameter - blocks version |
comparison | Var. %, each block the listed members (2-5 of a dimension that is not time, version or measure), every
value the ONE measure at the selected period; header = the block's version with its year, then the member Names (or
`"labels"`); formats and widths from the measure; the statement look; full numbers. Refused: no `"measure"`, rows over
the members' dimension, a filter on it, `"totals"` / `"variance"` / `"measures"`.

**Show / hide** - a members or measures table's `"show": {"label": "Show comparison", "block": "comparison"}` puts a
CheckBox in the card header (the Bottom-Up Revenue Plan's CheckBox1; its variable `"var"` or `varShow_<tag>` opens
FALSE by the workbook open event) and `HIDECOLUMN(@var=FALSE)` over the comparison and Var. % columns. The widths are
those of the widest state (ticked): a table too wide then is a spec ERROR (a Jedox frame never scrolls sideways). The
mockup draws the widest state with a note that the block hides. Proven offline only: the import must show the months
list, the CheckBox hiding and showing the columns, and the members' values.

## Monthly balance sheet - `"columns": "monthly"` (worker D, 2026-12-07, opt-in)

The reference BS report: `{"type": "table", "columns": "monthly", "members": {"dim": "Transaction Type",
"elements": ["Opening", "Increase", "Decrease", "Closing"]}, "measure": "Adjusted and Posted", "rows": {"dim": "BS
Account", "blocks": [{"root": "100000", "level": 2}, {"root": "200000", "level": 2}]}, "version_view": {"label":
"Monthly View", "columns": [{"version": "Actual", "year": -1}, {"version": "Forecast 3+9", "year": -1}, {"version":
"Budget", "year": 0}]}}` with the time filter `"picker": "year"`. Columns: the year, then Jan .. Dec, each a group of the
members with the month Name merged over it. **Balances at base months only**: a member that is a balance (the profile's
`BALANCE` rules, or its name) reads Opening at the period's FIRST month and Closing at its LAST month - the year column's
Opening = January Opening, Closing = December Closing, never the cube's year sum; a movement (Increase, Decrease) reads
the year element (the cube's own sum). The balance guard checks every column of it and still refuses a wrong read in the
same report (a KPI on Closing at the year, a members table at the year).
**Monthly View** CheckBox (card header, opens ticked): unticked it hides the year and months (HIDECOLUMN) and shows the
VERSION VIEW - the closing balance of each listed version at December of its year (`"year"`: 0 the selected year, -1 ..
-3 / 1); `"member"` names the closing member when its name does not say so. The version view must fit its card.
**Fit (plugin decides)**: a monthly view is wide by design - when it does not fit, the frame SCROLLS SIDEWAYS: Freeze
panes with the row Names column and the two header rows frozen, Scroll on the frame, Max width = the card, Max height
<= 1200 (Jedox KB *Freeze panes*; the keys isFrozen / frozenRows / maxHeight / maxWidth / scroll as the Bottom-Up
Revenue Plan saves them, `frozenColumns` by the KB's "Freeze columns" - **only an import proves the sideways scroll**).
`"compact": true` builds the year and four QUARTERS computed from their months (Opening = first month, Increase /
Decrease = the sum of three, Closing = last month; a Month dimension without quarter elements has nothing a +/- could
open) with the months behind a "Months" CheckBox (`"months_label"`, `"months_var"`); compact and the version view each
need the card's one CheckBox (an ERROR). Refused: no year picker, a week model, no `"members"` / `"measure"`, rows over
the members' dimension, `"totals"`, `"variance"`, `"show"`, `"nest"`.

## Planning across time - an input panel with `"columns": "time"` or `"monthly"` (2026-12-07, opt-in)

"A grid is a grid; reading and planning only differ by open and closed cells" (user). The smart-grid layouts are planning
grids when the panel is `"type": "input"` (`scripts/wss_plan.py`, loaded only then):
`{"type": "input", "columns": "time", "measures": ["Stock Intake"], "rows": {"dim": "Category", "root": "All Categories"},
"lock_attribute": "Actualised"}` - the time-axis table (the whole year with +/-, or the zoom with the focus period's weeks,
exactly as *Time-axis table*), or `"columns": "monthly"` with `"members"` (the monthly members grid).

- **ONE template cell.** On the time axis every value cell is one template cell of the two crossing DynaRanges. A hidden
  helper row under the rows' template row (`=HIDEROW(TRUE)` - a row hidden inside a DynaRange area needs it) holds the
  cell's state; the value cell is the stylesheet's `09|Input` class (unlocked, its own fill and border), and a conditional format over both template
  rows locks it where closed (the planning lock of every grid: NOT(open), white + locked, 2026-12-07). On a cube with an input layer (Value Type Input / Adjusted) the helper
  holds the layer the cell reads: Input where open, Adjusted where closed - the read stays a bare `PALO.DATAC`.
- **Plan at any level (2026-12-07, top-down or bottom-up):** a parent row, the total and a consolidated time column (year,
  half, quarter, period) are open and Jedox splashes the typed value, as in the classic planning grids. They stay locked
  for a rate / price / % measure (no splash of a ratio), a measure a C: rule calculates on consolidations, and a period
  whose children are not all plain periods with weight 1 (a reference model's "2026": 2026-00, 2026-~, the _YTD trees). A
  consolidated column is open only while none of its base periods is closed for the version. `"allow_splash"` is no
  longer needed (still accepted; refused on a rate or price).
- **Open only when every test holds:** the version
  is not Actual; no cube rule calculates the measure (or the member) for the selected version - the profile's rules, read
  per version as line-item grids do; a rule on an element of a page filter (Currency "LC > EUR") becomes a run-time test,
  a rule on rows the grid never shows does not apply, any other restriction locks conservatively; the period is not closed:
  `"lock_attribute"` on the VERSION (a demo model's "Actual Months": the first N months of the year) or on the TIME dimension
  (Retail_MFP #_Week "Actualised": a period above 0 is closed - a consolidated one holds the count of its closed weeks).
  A time attribute locks only the FORECAST versions (a forecast name, or "Actual Months" above 0 on the version) and a
  version a time-restricted cube rule calculates; Budget / plan versions stay open in every period. A C:-rule measure
  only where every coordinate is base.
- **The monthly grid** keeps its fixed columns: each month cell's flag sits in a hidden row above the header, the row's flag
  in a hidden column, one lock rule per cell; every row is open (a parent splashes); a movement's year opens (it splashes)
  unless every year of the model has non-period children; the quarters (a sum of months) and the balances stay
  read-only and read Adjusted when the measure is Input. Refused there: a cube with a separate input layer,
  `"version_view"`.
- **The time filter** stays the filter the layout needs (a period ComboBox for the time axis, the year picker for the
  monthly grid) - never the 12-month templates' forced year picker.
- **The write test** (check-all row 5) puts a base row of the rows' DynaRange together with the first and the last base
  period of the crossing time DynaRange into the template, in all three selections; a time lock attribute in the helper
  row is probed live (the profile reads it at the periods only).
- **Refused, each with what to do:** several measures, `"show"`, `"reference"`, `"comment"`, `"splash"`, `"year_picker"`,
  `"paging"`, `"base_only"`, `"version"` / `"year"` (use the 12-month grid), rows that are not a tree,
  an unknown lock attribute, closed periods without one, a measure every offered version calculates.
- **Only an import proves:** the HIDEROW helper row inside the crossing DynaRanges, the unlock over a horizontally copied
  template cell, typing into a week or month that the horizontal DynaRange wrote. Check-all lists the HIDEROW speed WARN:
  accept it with the reason (one hidden row per planning row).

### Line items as rows over time (2026-12-08)

`"rows": {"dim": <the measure dimension>, "root": <the top line>}` (Cost Type, PnL Account, KPI, a stock tree - any
line-item, account or cost-type dimension that is the cube's measure dimension) works with `"columns": "time"` (months
or weeks, the whole year or the zoom) and with `"columns": "monthly"`, read-only (`"type": "table"`) and planning
(`"type": "input"`). Give NO `"measure"` / `"measures"` / `"show"`: every row is its own measure.

- **Format per row:** the template row takes the tree's base format; a line item whose own format differs (a rate or
  average by the brief's semantics, its element name or its Name attribute: two decimals) gets a conditional format that
  sets only the number format (a dxf with `numFmt`; the look rewrite leaves it alone). Only an import proves it.
- **Lock per row (planning):** one hidden cell holds the line items closed in the SELECTED version (`;a;b;`, FIND -
  exact): the rows a cube rule calculates in that version (Salaries = FTE x Avg Salary in Actual / Budget) and every
  subtotal that cannot splash. A consolidated line item is open (Jedox splashes it) only when every child below it adds
  with weight 1, none is a rate / average / text item, no C: rule calculates it and no rule calculates an item below it
  in that version (311760 Marketing open; 311 Result with the -1 child Other income, All Cost Types, a weight-0 driver
  root closed). A rate / average row is typed on base periods only; a C:-rule item only on base periods and base
  coordinates. A rule that calculates an item only while a filter shows some element becomes a run-time test.
- **Totals over time per row:** the year (and on weeks the half / quarter / period) is a consolidated column - open for
  the splash on an amount row with no closed month in it, closed for a rate / average row. An average row that no cube
  rule consolidates over time is a spec ERROR (a year would show the sum of its months).
- **Colour:** an open base cell = 09|Input, an open consolidated row or period = 12|Input Total (bold); a row read-only
  in the selected version (rule row, subtotal that cannot splash) = the read-only grey F0F0F0, locked; a closed month of
  an open row (Actual, "Actual Months", "Actualised") = the white lock. Never a PALO function in a conditional format.
- **Monthly members:** the row flag is `"open"` (every column), `"base"` (base months only: a rate / C:-rule item) or
  `""` (read-only, grey); the column flags keep Actual, the member rules and the closed months. A rule that calculates a
  line item for SOME of the listed members only is a spec ERROR (plan it over the time axis); a cube with an input layer
  is a spec ERROR there (use `"columns": "time"`).
- **Round E applies unchanged:** every other coordinate from a page filter or a shown pin; a page filter on the line-item
  dimension itself is a spec ERROR.
- **Refused, each with what to do:** `"measure"` / `"measures"` / `"show"`, `"blocks"` / `"nest"` / `"elements"`, a base
  item as `"root"`, no hierarchy, no cube rules in the profile, closed periods without `"lock_attribute"`, every item
  closed in every offered version, too many closed items for one formula, and everything the planning grids over time
  refuse already.
- Cases: `tests/test_lineitems_time.py` (fixture: a live Cost Center cube, `tests/p1/plan/cc`). Test file
  `Test_pack_Planning/P3_Opex_Cost_Types.wss`.

## B1: filter order, ComboBox width, row column (2026-12-07)

- **Filter order:** the filter bar (and the breadcrumb) follow the spec's own order - Version before Month when the spec
  lists it so; the validator accepts the Version ComboBox right before the Month one. Before, the compiler always wrote
  time, version, comparison, the rest.
- **ComboBox width (opt-in, `"fit": true` on a filter):** the ComboBox is as wide as its longest Name (the drawing's
  measure + 44 px) within the filter row's room; a NOTE says when the row has none. Without `"fit"` every report builds as
  before.
- **Row column of a monthly grid:** never wider than 360 px. When the row Names with their indent need more, the column is
  the element code with +/- and indent plus a Name column shortened with "…" (both frozen when the frame scrolls sideways).

## Edit tools

- `wss_layout.py --from-file REPORT.wss [--sheet S] --out SPEC.json` (D31b): the layout spec of a built canvas, proven by
  rebuilding it (`identical`, or `geometry` after a Jedox save); REFUSED for a hand-made canvas. Edit it, then
  `wss_edit.py --layout S SPEC.json`.
- `wss_edit.py --insert-rows SHEET ROW N` (D31a): rows inserted as Jedox Designer does - every reference follows
  (formulas on every sheet, names, merges, conditional formats, validations, component anchors / sources / targets,
  DynaRange areas, dropdown cells, cell attributes, array formula ranges, hyperlink locations, a sheet-qualified
  reference stored as text). Runs first in its call. REFUSED inside a DynaRange area. A reference pushed past the last
  row becomes #REF!; PHP macros and an unqualified cell stored as text in component JSON are not rewritten (NOTE).
- `wss_edit.py --widget-target NAME CELL` (D29): the cell a widget's `__set` writes into - on its own sheet, outside its
  feed, no formula in it. A write to the cube from that cell follows the guarded pattern (`references/widget-data-flow.md`)
  and needs the user's approval.
- `wss_check_all.py ... --changed-only` (opt-in): keeps `WORK/check_state.json`; the next `--changed-only` run
  reuses the earlier formula test (no probes, no three selections) when the model profile, the options, the plugin's
  scripts and every part of the report are the same - except the look of embedded parts (canvas grid, styles, sizes:
  a `--layout` or look fix). Anything else = the full run, said in `INFO changed-only: full run - <why>`. Every other check
  runs again each time; without the option every check runs (the default).
