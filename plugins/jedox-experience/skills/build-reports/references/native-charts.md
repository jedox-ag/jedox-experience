# Native chart techniques (2026-12-03) - opt-in only

Seven techniques copied from Jedox professional-services reports (15 .wss, plugin v2; plan
*PLAN_Chart_Quality_and_Layout_Intelligence* section 2.f, P8-P12 and F3). The elements are copied, never written by hand:
`assets/components/native/` holds the reference reports' own files, `scripts/wss_native.py` copies one element from them and
re-binds every property that holds data, a range, a colour or a text (`wss_compile.py` imports the module only when a
report.json uses one of the keys below - a report without them is built byte for byte as before). Colours are the
Design tokens (the reference reports' own palette is not copied). Every value is a bare `PALO.DATAC` in the cube's dimension
order (the compiler's `read`), the comparison follows the year rule (Actual and forecasts from the year before), every
series name says its year.

| Technique | Key | Copied from (file / element) | Limits | Refused (`ERROR spec:`) |
|---|---|---|---|---|
| Native combo: columns + a line on a second axis | `"type": "column_line"`, `"measure"` (columns), `"line"` (the second axis), `"x"`: `"months"` or `{"dim", "elements"}`, `"series"`: `["version"]` / `["version", "comparison"]` | Executive_Dashboard.wss `chEbitdaTrend` (EBITDA & Margin Trend): dcColumnClustered, series 2-3 `dcLineMarkers`, the last on `Axis` 1, `diff_hc_conf` `type: line`, `yAxis: 1`, `opposite` | 3-15 members or the 12 months; the comparison is a line on the left axis (or ◆ with `"compare": "markers"`), the line measure the version only, dashed pink | no `line`, `line` = `measure`, 1-2 members, `series` with `prior`, a comparison without a filter, members of time / version / measure or of a filtered dimension |
| ◆ comparison markers | `"compare": "markers"` on `column`, `bar`, `column_line` | Actuals_and_Variance.wss `_ch12` (and Drivers+and+Rate+Card / People charts): series 2 `dcLineMarkers`, `diff_hc_conf` `lineWidth: 0`, `marker: {symbol: diamond, radius: 6}`, `states.hover.lineWidthPlus: 0` | bars = the version, a diamond = the comparison | another value, another panel type, no comparison filter, `series` other than `["version", "comparison"]` |
| Native bubble | `"type": "bubble"`, `"measures": [X, Y, SIZE]`, `"by": {"dim", "elements"}`, `"average"`: `true` or `"<element>"`, `"labels"` | Executive_Dashboard.wss `chOfficeMatrix` (utilisation x recovery, size = revenue): dcBubble, `GroupBy: cols`, the header row = the three measures, names outside the source, the last point pink | 3-15 bubbles; `true` = the mean of the bubbles; an element = X and Y read at that total (ratios / averages a rule calculates), the size the mean | not 3 measures, a ratio / average as the size, an element average with a summed X / Y, the average one of the bubbles |
| Stacked-column bridge | `"bridge": "stacked"` on a `waterfall` panel (walk or variance) | Finance_Dashboard.wss `chBridge` (and What-if+Studio `ch32`): dcColumnStacked, 4 series - the base white without tooltip, increase, decrease, total; its helper rows (running, previous) and MIN / MAX formulas | the waterfall's own points (start, steps, subtotal, residual, end); at least 4; `"cost": true` turns the colours round | another value, fewer than 4 points |
| Zoomed bridge (2026-12-16) | `"zoom": true` with `"bridge": "stacked"` on a `waterfall` | the stacked bridge above with a hidden floor row: MIN of the running totals minus the larger of 60 % of their span and 2 % of the largest; base and totals drawn above the floor, the value axis hidden (`diff_hc_conf` yAxis labels off), every category label carries its real value ("Actual 2025 37.1M", "Portland +0.3M") | small steps between two large totals (a variance bridge); the floor is 0 when a running total is 0 or below | `"zoom"` other than true |
| Clean native bars (F3) | `"look": "clean"` on `column`, `bar`, `column_line`; `"chart_look": "clean"` on the report (a panel's `"look": "default"` keeps its default) | the reference reports' `diff_hc_conf`: column `pointPadding 0.08 / groupPadding 0.12`, bar `0.05 / 0.12`, `borderWidth 0`; data labels in the series' unit (M / K); the Sales_Dashboard *Top 5 Products* skeleton's hidden value axis (`labels.enabled: false`, `gridLineWidth: 0`) | labels on the bar series (not on ◆ markers); the value axis keeps its labels when ◆ markers are drawn | another value, another panel type |
| Native bar order (a FIX of every `bar`) | none - every native `bar` | Jedox's bar skeleton writes the category axis `"Reversed": false`, which draws an inverted (bar) chart bottom-up; the reference reports' bar (Capacity+and+Work+Done `ch30`) carries no `Reversed` key | the members top-down in the order of the spec / model, as tables and widgets list them | - |
| Heat table + legend row | `"heat": {"bands": [b1, b2, b3, b4], "labels": [5 texts], "caption"}` on a `table` | Executive_Dashboard.wss (and People+&+Resourcing): the CF table `Q9:AC18` (5 `expression` rules on the distance to the firm average) and the Labels `lgHeatCaption`, `lgHeatVeryLow` .. `lgHeatVeryHigh` | a months tree table (`"rows": {"dim", "root"}`) of a ratio / average; each month cell against the tree's top row (the total) in the same month; the caption + 5 chips in one 22 px row under the card header | no `bands` (**ask the user - thresholds are never assumed**), bands not ascending around 0, a sum measure, not a months tree table, no title, more than 5 labels / longer than 24 characters, a legend wider than the card |

Rules that hold for every technique:

- **Opt-in.** Only the key builds it. A spec without these keys compiles as before (uid-normalised); the bar order is
  the one deliberate change of an existing build: a `bar` chart's category axis (props `Reversed` and `diff_hc_conf`
  `xAxis.reversed`) - nothing else changes (`tests/test_n.py` proves both).
- **The comparison year rule** holds in every series (the combo's comparison line, the markers, the bridge's start).
- **The mockup draws it** (`wss_mockup.py`: columns + dashed line, diamonds, bubbles, the stacked bridge, the chips) and
  `wss_render.py` draws the built file (the line series on their own axis, the diamonds, the bubbles; the bridge's
  invisible base is no scale question).
- **The heat thresholds are business facts** (chart-catalogue.md): the spec gives them in the measure's unit (0.02 = 2
  pts of a %); the default chip texts come from them ("over 2 pts below" ... "over 2 pts above"), `"labels"` replaces them.

What only Jedox's own drawing confirms at the import (the import checklist of the round says which screenshot):

1. The combo's second axis on the right with the line measure's format (props `Axes.Vertical[1]` + `diff_hc_conf`
   `yAxis[1]`), and a % line's axis labels (`{value:.0%}` copied from the reference reports).
2. ◆ markers on a **bar** chart (the reference reports proved them on columns only; a line series in an inverted chart).
3. The bar order: top-down after the fix (both the props key and the `diff_hc_conf` key say reversed).
4. The clean look's data labels: inside, white, turned 270° on columns (the reference reports' look); outside the bar end on
   bars (`Position 0`, ink) - not proven by a sample.
5. The bubble's point names (static names in `diff_hc_conf` series data, the model's default language) and the average's
   pink highlight (proven by the reference reports for the colour).
6. The stacked bridge: the base white and without tooltip; a bar that crosses zero is drawn from 0 (the reference reports' formula).
7. The heat CF rules over a DynaRange: every opened row compares with the top row (`$` on the row) and the heat colour
   wins over the row shade (its rules come first).
