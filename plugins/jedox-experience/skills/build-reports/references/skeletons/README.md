# Skeleton report catalogue

The source files are in `assets/skeletons/`; there is one analysis note per skeleton in this folder. The Navigation Panel and Lower Panel workbooks ship **inside** `Demo.pb` (`segments/files/pkgs/com.jedox.poc.development/n25/n69/n224/file.wss` and `.../n71/file.wss`). Unzip the bundle to use them standalone. The Lower Panel's customer hero images were replaced by placeholders, except the STL sheet, to keep the package small.

**The skeletons are references, not deliverables** (user decision, 2026-11-07). Use them for three things: the UI/UX look, the proven component XML (section 5), and the hidden machinery of the container (Parameter sheet, resources link, version and lock logic). Every report gets its own new layout (SKILL.md *Build*, step 3). The validator warns when a canvas layout is identical to a skeleton. This catalogue says what each one is good for. Inspect any file with `scripts/wss_inspect.py` and check it with `scripts/wss_validate.py`.

Analysed 2026-11-07 from the files themselves. Facts cite sheets, cells and element names in each note.

## 1. Catalogue

| Skeleton (.wss) | Type | Family | Cubes | Best used for (as reference and container) | Note |
|---|---|---|---|---|---|
| Sales_Dashboard | Executive dashboard (read-only) | A | Sales | Plain sales dashboard: 6 POV combos, 4 KPI, column / doughnut / Top-5 / 100 % stacked | sales-dashboard.md |
| Dashboard_Head_of_Sales | Persona dashboard | A | Sales | **Preferred A-dashboard base.** Same as Sales Dashboard, plus `#_Translations` localisation, plus Home and nav buttons on canvas | dashboard-head-of-sales.md |
| Overview_Dashboard | Multi-cube CFO overview | A | PnL, Sales, Cost Center | Finance / Sales / Opex view switch (row visibility), P&L EBIT waterfall, Budget-vs-Comparison bars | overview-dashboard.md |
| Bottom_Up_Revenue_Plan | Planning input form | A | Sales | Units × Price per Product × 12 months; DynaRange grid; splashing; lock / unlock by Actual Months | bottom-up-revenue-plan.md |
| Top_Down_Revenue_Plan | Target planning | A | Sales | 3-year targets by Customer; CAGR via PALO.SETDATA; trajectory widget | top-down-revenue-plan.md |
| OPEX_Planning | Cost planning form | A | Cost Center | Cost Type × month input, driver block, comments stored in cube | opex-planning.md |
| OPEX_Forecast | Rolling-forecast planning report | A | Cost Center | KPI cards, Variance / Trend / Bridge tabbed SVG widget, heatmap, IBCS version grid | opex-forecast.md |
| Integrated_Profit_and_Loss_FPA_Trial | P&L comparison + driver simulation | A | PnL (+ Sales, Cost Center via widget) | P&L AC-PY vs Version vs Comparison with Δ / %, then the Driver Tree widget appended. Delete the appended Driver Tree sheets when they are not needed | integrated-profit-and-loss.md |
| Driver_Tree | Driver-tree simulation widget | A palette, no header | Sales, Cost Center, PnL | HTML widget (1.7 MB, PptxGenJS + ExcelJS) with guarded SETDATAIF write-back | driver-tree.md |
| *Custom visual* (no native equivalent) | Widget host | A | any | Add a new widget with `scripts/wss_edit.py --add-widget` and original HTML, alone on its own new sheet (widget at B2, feed from row 25); Top_Down's Revenue Trajectory sheet shows the feed-block pattern only | top-down-revenue-plan.md |
| Navigation+Panel_Jedox+(With+Buttons) | Left nav frame (13 %) | Nav | — | Navy sidebar, grouped links, customer sheet variants | navigation-panel.md |
| Lower+Panel+Jedox | Right home frame (87 %) | Landing | — | Hero-image landing page per customer, optional Agenda widget (12 MB of images) | lower-panel.md |
| Demo.pb | Designer bundle | Shell | — | Imports the frameset "Demo" (rows 10 %, cols 13 % / 87 %) and both panel workbooks | demo-frameset-pb.md |
| StylesheetSK | Design resource | Older JDS theme | — | Authoritative **grid cell styles** (Segoe UI 9, levels, totals, input, delta, rules) | stylesheet-sk.md |
| ResourcesSK | Resource workbook | Older JDS theme | — | Central `rngDB` (CONFIG.GET), folder-relative link paths, language fallback, ~70 themable `i*` icons | resources-sk.md |

## 2. Shared solution architecture (every family-A report)

**Workbook shape.** One visible Canvas sheet plus hidden sheets:
- `Tabelle` / `Tabelle1`: the grid, placed on the canvas through a **frame**.
- `Graphs` / `Chart`: chart source blocks and dcharts, placed on the canvas.
- `Parameter`: all `rng*` defined names, e.g. rngDB, rngCube, the dimension names, rngInitial*, version lists, NextPath / PrevReport.

**Connection.** The skeletons read `ResourcesSK!rngDB` from an attached resources workbook. Generated reports never do this: `scripts/wss_retarget.py` makes them self-contained (SKILL.md *Self-contained reports*).

**POV.**
- Native Canvas ComboBoxes write `@var` variables (varMonth, varVersion, varLegalEntity …).
- Sources are `PALO.SUBSET`, often with a `PALO.PICKLIST` of fixed members.
- Defaults are set by the **workbook open action** (`wbaction` setval), not by macros.
- There are no cascading combos.

**Labels.** UI strings come from the `#_Translations` attribute cube and `rngLanguage`. Element captions come from Name attributes.

**Version semantics.**
- The `#_Version` attributes are `Stylesheet` (AC / PY / BU / FC, which drives the IBCS markers), `Label` and `Actual Months`.
- `Actual Months` plus a workflow flag decide which forecast months are locked.
- Month elements follow `YYYY`, `YYYY-MM`, `YYYY-MM_YTG`: the skeletons were built on Year › Month. On a Year › Quarter › Month model (`YYYY-Qn` between them, models built since 2026-11-17) their year pickers (HFILTER levels 2 / `"All Months"` exclusive) still list years (a level-2 filter without a root also lists `YYYY_YTD` and `FYYYYY` when the model has those hierarchies: re-bind it with `--year-filter`), and their month columns (`@varMonth&"-"&MM`) still name base months; anything new that takes a year's children gets quarters (SKILL.md, `references/roles-filters-navigation.md`, *Every number follows the selection*).

**KPI cards.** Native kpi elements with `prim_viewxml` and `com1_viewxml`. The comparison is the prior year for Actual / Forecast, and the same year for plan scenarios.

**Charts.** dcharts on hidden sheets. The brand colours live in the per-chart **Highcharts override settings** (`diff_hc_conf`), not in the base properties.

**Write-back.**
- Users type into PALO.DATAC cells; Jedox splashes totals down to base cells.
- Target dropdowns offer `#0`, `##5%`, `copy …withrules`.
- SETDATA appears only in Top-Down (CAGR) and the Driver Tree (stamp-guarded `SETDATAIF`).

**Navigation.**
- Inside a report: magenta canvas buttons with hyperlinks.
- Shell: the frameset, where the left-frame buttons / hyperlinks open reports in Frame2.

## 3. Design values found in the files

This table records what the skeletons *contain*. What a build *uses* is SKILL.md *Design tokens*. Where the two differ, for example the indicator colours, the scenario palette or Inter versus Segoe UI, `scripts/wss_validate.py` reports the file value as a WARN and `scripts/wss_edit.py --recolor/--font` changes it.

| Token | Value from the files | Spec estimate was |
|---|---|---|
| Navy (header, series 1) | `#20355F`; header radius 8 (8 8 0 0) | `#22375E` |
| Pink / magenta (button, divider, titles, series 2) | `#ED1979`; hover `#B2135B`, pressed `#770D3D` | `#E5007E` |
| Grey series | `#A5A5A5`; prior year `#E9E1CD` | `#A6A6A6` |
| Band | `#F5F5F8`, radius 12; panels white, radius 12 | `#F3F4F6`, radius 8 |
| Canvas font | **Inter**: title 22 / 600 white, breadcrumb 11 / 500 italic, panel title 20 / 700 `#ED1979`, year tag 14 / 700 | 18 / 9 / 14 px |
| Filter divider | 3 px `#ED1979` (OPEX uses `#F15199`) | 2 px |
| ComboBox | Inter 12 / 500 `#212B36`, label 12 / 600, border `#E5E7EB`, selected `#EDF5FA`, hover `#E6E8EC`, element 205 × 59 | 10 px |
| KPI card (A) | white, radius 12–16, padding 24, border `#ECECEC`; title `#BFBFBF` / 500, value `#212B36` / 600, comparison `#919EAB` / 600 (`#6E7881` in OPEX) | — |
| KPI indicators | up `#3E8635`, down `#BE0611`, equal `#BC7100` | — |
| Grid font | **Segoe UI 9 pt (≈ 12 px)**; bold for level 1 and totals; rules `#637381` | 10 px |
| Input cells | reports: `#E8F1F5` / `#E9F3F7` / `#DBEEF3` (light blue); StylesheetSK: `#DFE3E8` (grey). A build uses the one `input` token; `wss_retarget.py` converts the other two blues, `wss_validate.py` reports any left | `#E8F1F8` |
| Calculated rows / total fill | `#F0F0F0` (reports); `#F5F8F8` (StylesheetSK) | `#EFEFEF` |
| Greige headers | `#F0EFE7`, `#F2F2F2` | `#EFEDE6` |
| Waterfall | adverse `#DE3618`, favourable `#4FB83C` | `#E2482D` / `#4CAF50` |
| Heatmap | `#F0EFE7` → `#D41C86` → `#5D3E98` | 4 stops |
| Charts | axes / legend Arial 8 `#445862`; data labels Segoe UI bold; gridlines off | brown / blue axis |
| Sidebar | Verdana 14 bold headings, links 12 (not serif) | serif |
| Brand extras | purple `#543889`, orchid `#A42881`, nav pink `#E02C65` | — |

All of these conflicts were decided by the user on 2026-11-07. The decisions are in SKILL.md *Design tokens*.

## 4. Defects to fix whenever a skeleton is reused (automatically, user decision 2026-11-07)

1. **Broken dependencies.**
   - `ResourcesOnePlatform!…` and `'Top Down Revenue Plan'!…` references.
   - `ds-resources` names.
   - Many `#REF!` / duplicate defined names.
   - Menu targets point to tenant-specific node IDs and packages that aren't in the bundle.
2. **Stale macros.** `__open` sets `varMonth` = 2014 (Sales Dashboard, Top-Down). Dead buttons call macros that don't exist.
3. **Undefined variables.** `varMonthly`, `varWorkflowTask` and the Overview visibility vars are never set, so their filters or cards do nothing.
4. **Calculation errors.**
   - YoY divides by the wrong year.
   - The entity chart reads Budget for past years.
   - Top-5 is not ranked by value.
   - Top-Down CAGR uses exponent 1/3 in SETDATA but 1/2 in the widget, and writes on every recalc, including into Actual.
5. **Cost sign semantics inverted.** The OPEX KPIs and bridge, and the Admin & General ▲ green. Cost-type codes 311710 / 311720 are used inconsistently.
6. **Reconciliation.** OPEX KPIs use All Cost Types while the grid uses "311".
7. **Hidden write-back combos.** Integrated P&L and Driver Tree write to a hidden version combo (default Strategic / Budget Revised).
8. **Date-dependent defaults** (`YEAR(TODAY)`): demos change behaviour with the calendar.
9. **Lock logic inconsistent.** Bottom-Up compares two columns to the left; OPEX uses inverse logic under the same range name `rngWorkflowActivityIsReadwrite`.

`scripts/wss_validate.py` detects defect classes 1–3 and 7 mechanically. Classes 4–6, 8 and 9 need the per-skeleton note, so read it before reusing that skeleton.


## 5. Component map: where to copy each native component from

**2.0.0:** a display report no longer copies components by hand: `scripts/wss_compile.py` copies the certified ones listed in `assets/components/library.json` (title, crumb, panel title, ComboBox, KPI card, frame, seven dchart types) and re-binds them. Use this map for what the compiler does not have (buttons, CheckBoxes, Lists, DynaRanges, Paste Views, dropdowns).

Read from the files on 2026-11-07 with `scripts/wss_inspect.py`. Copy a component, including its style JSON, from the first skeleton listed and change only its binding: source, target, ViewXML, range. Never write a component's XML from scratch.

| Component | Copy from | Also in |
|---|---|---|
| ComboBox (`@variable`, PALO.SUBSET + PICKLIST / TFILTER) | Dashboard_Head_of_Sales | every report skeleton |
| KPI card (`prim_viewxml` / `com1_viewxml`) | Sales_Dashboard | Head of Sales, Overview, Bottom-Up, Top-Down, OPEX Planning, OPEX Forecast |
| Label (header title, breadcrumb, panel title, year tag) | Dashboard_Head_of_Sales | all |
| Button with a hyperlink action (nav pill, Home) | Dashboard_Head_of_Sales | Bottom-Up, Top-Down, OPEX ×2, Integrated P&L |
| Button with a `setval` action (tabs, view switch) | OPEX_Forecast (`Tabelle1`, sheet buttons on the grid sheet) | StylesheetSK (tab-toggle demo). Overview_Dashboard has no canvas Button: its view switch is the `@varKPI` ComboBox |
| CheckBox | OPEX_Planning | Bottom-Up, OPEX Forecast, Overview |
| List | Overview_Dashboard | — |
| DynaRange (`hb`), read-only report | Sales_Dashboard (Tabelle1) | Head of Sales, Overview, Integrated P&L |
| DynaRange, planning input (splash, lock by Actual Months) | Bottom_Up_Revenue_Plan | OPEX Planning, OPEX Forecast |
| Frame (grid or chart placed on the canvas) | Sales_Dashboard | all report skeletons |
| Paste View (`paloview`) | OPEX_Planning | OPEX Forecast, Integrated P&L, Driver Tree |
| Data-validation dropdown in a grid (`dval`) | Bottom_Up_Revenue_Plan | most report skeletons |
| Resource link (`res`) | OPEX_Planning | Bottom-Up, Overview, OPEX Forecast |
| dchart: clustered column | Sales_Dashboard | 5 others |
| dchart: clustered / stacked bar | Sales_Dashboard | Head of Sales, Overview (clustered) |
| dchart: 100 % stacked column | Sales_Dashboard | Head of Sales |
| dchart: doughnut | Sales_Dashboard | Head of Sales, Bottom-Up, Top-Down |
| dchart: waterfall | Overview_Dashboard | Sales Dashboard, Head of Sales |
| dchart: line / line with markers | OPEX_Forecast | OPEX Planning |
| dchart: area (markers, stacked) | Sales_Dashboard | Head of Sales, Bottom-Up, Top-Down |
| dchart: heatmap | OPEX_Forecast | — |
| HTML widget | **Not copied:** new widgets use `wss_edit.py --add-widget` (neutral wrapper) with original HTML, each alone on its own sheet like every skeleton widget. The skeleton widgets show only the feed / write-back patterns | Driver Tree, OPEX Forecast |

**Not in any skeleton:**
- **Native Canvas Chart** (a `chartProps` grid cell), **dchart pie**, scatter, bubble, radar, polar, stock and meter. Use the closest dchart above; doughnut stands in for pie.
- Build any of these only if the user asks for that type, and say it is not import-tested.
