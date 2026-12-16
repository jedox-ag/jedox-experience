# Jedox UI specification: layout, components, tables, charts

Colours and fonts are **token names** from SKILL.md *Design tokens*. That table is their only home and is not repeated here.

**Sources:**
- *SK note* = `references/skeletons/<note>.md`, with values read from the skeleton file.
- *Screenshot* = `assets/screenshots/<file>.png`, used for look only; ignore its numbers and names.
- *Std* = `references/global-uiux-standard.md`.
- *User* = decision of 2026-11-07.

Sizes are px at a ~1100–1500 px canvas.

## 1. Page skeleton

Order from top to bottom:

1. Header label
2. Filter bar
3. Divider
4. KPI band
5. Content bands

The most important KPI goes top-left. Executive dashboards fit one screen; detail goes behind tabs or drill-through.

| Part | Spec | Source |
|---|---|---|
| Header label | `navy` bar, radius 8 8 0 0; canvas 52 px tall (padding 8 / 16 / 8 / 12, title Label 36 high, sized from its text), HTML ~40–46 px, left padding 16. Title 22 / 600 white. POV breadcrumb 11 / 500 italic white (`Version \| Year \| Entity \| Product \| Customer`) to the right of the title. The compiler builds it on every report with filters : a Label `=rngReportTitle` - the Names of every ComboBox's selected element in the order the filters stand (period first), joined " \| ", the comparison with its year ("Actual 2025") (Parameter sheet, Year Calculation block) - taking the rest of the header row; the spec's `"crumb"` text is not shown. Nav button at the right | SK note sales-dashboard §5, §8 |
| Logo | **None.** No logo, monogram, initial badge or brand block. A customer logo only when the user supplies the image | User |
| Page notes | **None.** No footnote, footer, caption, watermark or demo label | User |
| Filter bar | White, padding 12 / 16 / 12 / 32, sticky, touching the header. Label 12 / 600 above a ComboBox 12 / 500. Canvas: equal widths = min(240, what fits), 59 high, gap 16, a second row below 150 px (SKILL.md *The grid*). HTML kit: 205 × 59, gap 8 | SK note sales-dashboard §8; `assets/html-kit.css` `.jx-filterbar`; grid 2026-11-12 |
| Filter order | Time first (Month / Year, then Period when the Month dimension has YTD elements), Version, Comparison, Entity, Cost Center / Department, Product, Customer, then others (Measure, Currency) | Every skeleton; user decision 2026-11-12 |
| Month ComboBox (dashboards, reports) | **Year roots › quarters › months**: the previous, current and budget year (Parameter *Year Calculation*) as roots, the tree below them as the dimension is built: Year › Quarter › Month (`yyyy-Qn`, models built since 2026-11-17), Year › Month on older ones. No "All Months" level, no picklist. The regex hides YTD / YTG / QTD / QTG, `FY…`, `~` and `-00`, never the quarters. It opens on the current year; planning templates keep the year-only selector | User decisions 2026-11-12; Month shape 2026-11-17; `wss_edit.py --month-levels … --month-filter` |
| Month columns and quarter view | A monthly breakdown shows the 12 base months of the selected year (`yyyy-01` … `yyyy-12`), never the year's children, which are quarters on Year › Quarter › Month. Quarter columns (`yyyy-Q1` … `Q4`) only when the dimension has them | `references/roles-filters-navigation.md`, *Every number follows the selection* |
| Divider | 3 px `pink` rule under the filter bar, full width | SK note opex-planning §8 |
| Option checkboxes | Optional cluster right of the combos: Show Comment, Suppress Zeros, Year-to-date | Screenshot pnl-report-sidebar-navigation |
| KPI band | `band` background, radius 12, padding 16 top / bottom; canvas: cards 240 × 106 with **balanced gaps** (the same space between the cards and at both ends of the row). HTML kit: cards 312 wide | SKILL.md *The grid* |
| Content band | `band` background, radius 12, padding 12 top / bottom, 8 at the sides, 12 between cards. Holds white cards, radius 12, padding 8, a 30 px header row. **Cards in one row have equal height** | SKILL.md *The grid*; Screenshot sales-dashboard |
| Panel title | 20 / 700 `pink`, left. Year tag 14 / 700 `pink`, right | SK note sales-dashboard §8 |
| Row proportions | Canvas: the five grid layouts only - `1-up` 1128 · `2-up` 558 + 558 · `wide+narrow` 748 + 368 · `narrow+wide` 368 + 748 · `3-up` 368 × 3 (row width 1144). 60 / 40, 70 / 30 and 65 / 35 map to `wide+narrow`; a stacked KPI column beside a chart is a `kpi-stack` card in `narrow+wide` or `wide+narrow` | SKILL.md *The grid*; screenshots for the look |

### Composition

What one screen may hold. The report type behind it is chosen by `report-intelligence`.

| Rule | Spec | Source |
|---|---|---|
| Canvas root | `maxWidth` 1249 (row width + 105), centred, root gap 0: Jedox draws no root gap. **Every band sits in a white wrapper row** whose padding draws the 24 px between bands | SKILL.md *The grid* (Company Format template v12, checked on imports) |
| KPI row | as many cards as the user asked for - never add one to fill the row; 3–6 per row (240 × 106; 200 with 5, 178 with 6), balanced gaps; 7–12 KPIs → balanced rows (8 → 4 + 4) with a heading per row; more → a KPI scorecard table | SKILL.md *The grid* |
| Entry grids, hierarchy (DynaRange tree) tables, and tables with more than 8 numeric columns | `1-up`, alone in their row, with the skeleton's column widths, row heights and indent; never squeezed beside another card | Company Format library tab 11; §5b column limit; user review 2026-11-12 |
| Entry blocks per screen | One recommended, two at most | Company Format library tab 11 |
| Content rows | KPI row + 2–5 content rows; more than 5 → two linked screens | Company Format library tab 11 |
| Cards in one row | Equal height, set by the tallest content; card = content + 50 with a title row (content + 16 without); every card of a row has a title, or none | SKILL.md *The grid* |
| Sizing | By content, on the grid: a card's width is its layout's, its height the row's (the tallest content or the layout's default); a chart is never stretched beyond its card | User brief 2026-11-10; SKILL.md *The grid* |
| Built and checked by | `scripts/wss_layout.py` holds the grid as code: `wss_mockup.py` draws it before the build, `wss_edit.py --layout` builds the canvas from it (every band 1144 px, every size written once), `wss_validate.py` measures any canvas against it, `wss_preview.py` draws it as Jedox does | 2026-11-12 |
| Superseded values | The skeleton measurements (bands 1288–1377 px, root gap 12, KPI 312 × 124 on the canvas, the pairs 911 + 364 / 770 + 491 / 3 × 400) are no longer used for canvas sizes: the skeletons' own bands differ by up to 89 px, so copying them never lines up. Skeletons stay the reference for components, colours and fonts | User decision 2026-11-12 (Company Format grid at 1144, reverses 2026-11-10 "skeletons win" for sizes) |

## 2. Navigation

| Pattern | Spec | Source |
|---|---|---|
| In-report nav button | `pink` filled, hover `pink-hover`, pressed `pink-pressed`, radius 8, Segoe UI 12 / 500 white text with the target report's name and **no icon** (Non-negotiable 10; the skeleton's icon is not copied), top-right of the header. Target = another report, re-pointed per tenant | SK note dashboard-head-of-sales §6; SKILL.md Non-negotiables |
| Frameset shell | `Demo.pb`: rows 10 %, cols 13 % / 87 %. The left frame (Navigation Panel) opens reports in the right frame | SK note demo-frameset-pb |
| Left sidebar | `navy` full height. No logo unless the user supplies one. Grouped headings with links underneath | SK note navigation-panel; Screenshot pnl-report-sidebar-navigation |
| Tree nav | White, ~175 px. Report selector + search. UPPERCASE root groups with `›`; the selected row is highlighted | Screenshot tree-navigation |
| Tabs inside a panel | Segmented control: grey rounded container; the active option is a `navy` pill with white text | Screenshot opex-forecast-bridge; SK note opex-forecast §6 |

## 3. Components

| Component | Spec | Source |
|---|---|---|
| ComboBox | `card` background, 1 px `line` border, radius 4, text `ink`. Picker selected `select`, hover `hover`. Source = `PALO.SUBSET` (+ PICKLIST / TFILTER). Target = an `@variable` | SK note sales-dashboard §4, §8 |
| KPI card | **White** (`card`), canvas **240 × 106** (200 / 178 with 5 / 6 cards), radius 12, padding 12 / 16, contentHeight 82, set by `--layout`; HTML kit 312 × 124, radius 16, padding 24; 1 px `#ECECEC` border, no shadow. Title **UPPERCASE 13 / 500** `muted`; value **28 / 600** `ink`; delta pill 11 / 600 (arrow + signed % 1 dec., `pos`/`neg`/`neu` text on the native tints); "vs <value> <Comparison> <Year>" **13 / 500** `muted`. HTML: `assets/html-kit.css` `.jx-kpi` | SK canvas JSON; measured from `standard-kpi-card-sample.png`; User |
| KPI comparison year | **Actual and every forecast are compared from the year before** the Month filter (Budget 2027 vs Actual 2026 / Forecast 9+3 2026); **every other version - Budget, Budget Revised, Target, Strategic, Best, Worst - from the same year** (a side-by-side comparison). The comparison line always names the version WITH its year ("vs 154.9M Actual 2025", "Strategic 2026"), never a bare version name; chart legends and table headers too | User rules 2026-11-19, 2026-11-21 (SKILL.md Non-negotiable 39) |
| Delta colour | Good = `pos`, bad = `neg`, flat (\|Δ\| < 0.05 %) = `neu`. **Costs invert**: a lower cost is good. Always with an arrow, never colour alone | Std §3, §11; SK README §4 class 5 |
| Checkbox | 12 px label right of the box. Checked fill `navy` or `pink` | Screenshots |
| Tag pill | Upsell `pos` on a tint, Downsell `neg` on a tint; 11 / 700, radius 8 | Screenshot scenario-planning-initiatives |
| Narrative box | Right column of a chart panel. 2 px `pink` left border, a delta pill, 12 px text | Screenshot top-down-revenue-targets; SK note top-down-revenue-plan §6 |
| Buttons | Actions: primary `navy` filled; secondary white with a 1 px `navy` border. `pink` is reserved for navigation (§2). No icons on navigation | Screenshots; Company Format library tab 9; SKILL.md Non-negotiable 10 |

## 4. Tables and planning grids

General: Segoe UI 9 pt (~12 px); numbers right-aligned with thousand separators; labels left-aligned. Hierarchy is bold for level 0–1 with a 12–16 px indent per level. No zebra stripes - a shade marks a row's TYPE (a total), never every other row.

| Grid | Spec | Source |
|---|---|---|
| Planning input (Bottom-Up) | Page title 20/700 `pink`; version label bold above the year column. One `navy` header row (18 px, white 600). Columns: member · measure · **year total (70 px, left of the months)** · 3 px gap · 12 months (54 px). 2 px white gaps, rows 18–20 px. Inputs and year total `input` `#E9F3F7`; calculated rows (Revenue = Units × Price) `calc` grey with a bold measure label and regular numbers, read-only. No borders, legend, subtitle or coloured focus ring; the cell cursor is a thin dark outline. Consolidated members drill (▸ / ▾, muted); parents consolidate and edits on parents splash to base. HTML: `.jx-plan` + `jxGrid` (`assets/html-kit.js`); .wss: DynaRange | Measured from `bottom-up-input-template.png`; SK note bottom-up-revenue-plan §6–7 |
| Version grid (OPEX) | Built to Non-negotiable 8 (one `navy` header row, year total left of the months); the skeleton's bold header with a 1 px underline and its Year column on the right are not copied. Version · marker · Year · Jan–Dec. IBCS markers: Budget outlined, Actual solid, Forecast hatched (from the `#_Version` attribute `Stylesheet`). Actual months bold, forecast months `input` | SK note opex-forecast §7 |
| Table header | A table says what it shows: rows over another dimension than the measures name the measure in the header ("Revenue"), every value column its version and year ("Budget 2026"); a table of several measures per member (`"columns": "measures"`) heads each block with its version and year (merged across the block's columns - Jedox cuts a header at its own cell edge) and each column with the measure Name. Numbers in full (`1,100,000`; no K / M in a table - KPI cards and charts keep it), decimals by meaning | User 2026-11-21, 2026-11-23 (SKILL.md Non-negotiable 40) |
| P&L comparison | Group header on `greige`. Year cells filled with the **scenario colour** of that column, white text, plus a % column. Totals bold on `#F2F2F2`. Variance % with a ▲ / ▼ in `pos` / `neg` (cost-aware) | SK note integrated-profit-and-loss §6; User (scenario colours) |
| Borderless statement | PY / BU / AC headers with a 3 px underline bar in each **scenario colour**. Hairline `rule` lines. Final total ruled above and below | Screenshot pnl-report-sidebar-navigation; SK note stylesheet-sk §8 |
| Read-only table - every compiled table (the statement look) | Header: bold `ink` on white with a 2 px `navy` rule, a 3 px bar in the scenario colour of the version a column shows. Rows 24 px with a 1 px `line` hairline; no vertical lines, no boxes. Row-type shade + bold by conditional format (it survives expand / collapse): group total `band`, result (it nets a child with weight −1) `greige`, final total `greige` - with a `navy` rule above when it sits below its lines. Full numbers with thousands separators (`#,##0`, a price / rate `#,##0.00`), zero blank, every cell locked (bare `PALO.DATAC` reads - Non-negotiable 24), each column as wide as its largest value; Var. % `muted` italic; the variance in `pos` / `neg` / `neu` with ▲ ▼ ► (costs invert). The table fills its card (at least 85 % of its width). A flat list (no totals among its rows) gets no shade. Planning grids keep their own rows above | User, Finance P&L imports 2026-11-20 ("it looks so nice ... shades, conditional formatting"); `scripts/wss_compile.py` (`st_table`) |
| Ratios | Recomputed from totals (EBIT / Revenue), never summed across months. Stocks (headcount, balances): §5b | Std §8 |
| Negatives | Leading minus, no parentheses | Std §8 |
| Splash guard (every input grid) | Only base cells, or consolidations whose base count is small and that already hold data (a year total, a group of a dozen members), are light-blue and unlocked. Never an empty consolidation over a large dimension: one entry there creates a base cell under every child, potentially millions. A top root (`All …`, `Total …`) of a non-Month dimension only when the design brief states it is small and filled; `wss_validate.py` reports every such input as `splash guard` | cookbook web-report-performance (*Slow data entry*, splashing); SKILL.md *Planning input splashes only where it is safe* |
| Long lists | A table over a dimension with thousands of elements is paged, never fully expanded | `references/paging-large-dimensions.md` |

## 5. Charts

Allowed types:
- **Web Spreadsheet dcharts:** Area, Bar, Bubble, Column, Doughnut, Line, Meter, Pie, Polar, Radar, Scatter, Stock, Heatmap, Waterfall.
- **Canvas native:** Bar, Line, Waterfall, Pie — in no skeleton (SK README §5), so not proven: build them only on request and say so.

Never use 3D. Avoid gauges; use a KPI card with a threshold instead. In dcharts, colours go in the per-chart Highcharts override (`diff_hc_conf`), not only in the base props.

| Rule | Spec | Source |
|---|---|---|
| Series colours | **By scenario**: Actual `actual`, Budget `budget`, Forecast `forecast`, Best `best`, Worst `worst`, Strategic `strategic`. Non-scenario series: `navy` → `pink` → `grey` | Std §4; User |
| Axes / legend | Segoe UI 8–11, `axis`. Legend bottom-centre with square markers. No vertical gridlines; horizontal gridlines off or very light | SK note sales-dashboard §8 |
| Variance bars | `pos` / `neg` by favourability (cost-aware), with value labels. Never brand pink | Std §6; User |
| Waterfall | Totals `navy`; favourable `pos`, adverse `neg`; dotted connectors. Add a residual "Other (net)" bar so the bridge always ties | SK note opex-forecast §7; Std §6 |
| Doughnut / pie | 3–5 slices, inner radius ~40 %, white % labels inside | Std §6; Screenshot sales-dashboard |
| Top-N bars | Sorted by value, descending | Std §6; SK README §4 class 4 |
| Heatmap | Scale `greige` → `heat-mid` → `heat-high`; gradient legend | SK note opex-forecast §7 |
| HTML-widget charts | Own code only: the certified chart widget (`assets/widgets/jx-chart-widget.html`) or original inline SVG / canvas. **No library, pasted or loaded** (Chart.js, d3 …), nothing from a CDN, no web font (SKILL.md Non-negotiable 37). Same colour rules. Redraw on resize | `assets/widget-template.html`; `html_check.py` |

## 5b. Jedox data rules for every screen

(Kept from the retired build-dashboard skill.)

| Rule | Why |
|---|---|
| Point-in-time measures (headcount, FTE, balances) read the period-end month, or an average over the months (Σ months ÷ months, e.g. average FTE as a cost-per-FTE divisor); never a YTD or year sum. The label says which | Summed months give 12× headcount |
| Titles, labels and filter captions use element names (`Name` attribute), not codes; filter labels are the exact dimension names | Readability |
| When allocations move cost to one cost center, compare before allocations (e.g. a "Total Before Allocations" layer) | Otherwise the chart is flat |
| A frame drops the last row and column of its range: end each framed range with a 1 px spacer row | Otherwise the last data row disappears |
| Narrow (≈350 px) tables take at most 2 numeric columns; full-width tables at most 8 | Readability |

## 6. Number formats

| Context | Format | Source |
|---|---|---|
| KPI value | 2 decimals + suffix: `65.18M`, `846.50K` | SK note sales-dashboard; Screenshots |
| Delta pill | Arrow + signed % with 1 decimal | Screenshots |
| Tables | `#,##0`; % `0.0%`; ratio variance in "pts" | SK note stylesheet-sk §7; Std §8 |
| Currency | No currency symbol unless the model defines one | User house rule |

## What this does not answer

- **Values for a specific cube:** element names, dimension order, attribute names. Read them live with the schema tools (the `mcp-tools-guide` skill in this plugin). Never copy them from a skeleton.
- **Font metrics for Inter-only canvases:** not covered. Builds use Segoe UI.
- **Native Canvas chart JSON keys:** not reverse-engineered. Clone a chart from a skeleton rather than guessing keys (`references/wss-format-guide.md` lists this as out of scope).
