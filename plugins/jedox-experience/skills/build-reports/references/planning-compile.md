# Planning templates: the compile spec and what the compiler builds

> Moved verbatim from `SKILL.md` (2.0.0, 2026-11-19) to keep the skill text to the steps; the scripts enforce these rules (`wss_compile.py`, `wss_validate.py`, `wss_check_all.py`). SKILL.md wins on conflict. Section names below are the ones SKILL.md and the other references cite.

## What the compiler builds (Build, step 4)

**A planning template is compiled too**: a panel `{"type": "input", "rows": {"dim", "root"}, "measures": [typed], "show": [calculated], "lock_attribute": "Actual Months"}`. `"root"` makes the rows a **DynaRange over the planned hierarchy** (expand / collapse, plan at any level; an entry on a parent splashes into its children, and a measure a C: rule calculates on parents - Price = Revenue / Units - opens on base rows only). Listed `"elements"` become one too (user 2026-11-23: every table, a planning grid too, is a DynaRange that follows the filters): the tree of their lowest common consolidation, opened down to the deepest listed row (`INFO tree: input panel … built as a DynaRange` - it lists every member under that consolidation, not only the named rows) and, with a filter on the row dimension, at the filter's selection (the INFO line then says it opens its levels there); `"root"` and `"elements"` together are a spec ERROR that asks the user which rows (never silently the fixed list); `"fixed": true`, rows in no common tree and a dimension without a profiled hierarchy are spec ERRORs that ask the user; only a flat dimension (no consolidated element) keeps its listed rows. Every grid cell format is **linked to a style class of the stylesheet workbook** `StylesheetOnePlatform` (`assets/stylesheet/`, `scripts/wss_stylesheet.py`: inputs "09|Input" / "12|Input Total", calculated rows "11|Regular Total", rows "04|Row 1st lev." / "05|Row 2nd lev.", values "08|Regular", `#,##0`; a price / rate `#,##0.00`, user 2026-11-23) - an unlinked input cell shows a corner mark in Jedox. **No grid cell has a border**: the class border is overridden (the user's rule: the header lines, a grey line above every total and a grid round the inputs are not wanted); fill, font, number format and lock still come from the class. **Every caption reads the Name attribute** (measures, months, elements, versions) in the user's language; keys sit in hidden rows / columns. `"fixed": {dimension: element}` on the input panel (opt-in - only when the user asks for it, never added by default) makes the grid read and write that base element whatever the report pins (Order Status "Planned"; the version, period, rows, measures and input layer stay the grid's own - pinning them, or a consolidation, is a spec ERROR; **a pin on a dimension a page filter selects is a spec ERROR** since Round E - see *Every coordinate the grid writes*; the panel header shows the pin). `"version": "Budget"` and / or `"year": "2027"` on the input panel (opt-in - only when the user asks for it, never added by default) make the grid always show and write that version / year - its month keys, its lock (Actual months of that version) and its splash "copy" list too - while KPI cards, charts and tables keep following the filters; an Actual version, a month instead of a year, a year without months and line-item grids are spec ERRORs. `"reference": [{"version": "Actual", "year": -1}]` on the input panel (opt-in - only when the user asks for it, never added by default) adds one read-only column per entry left of the year total: the year total of that version and year (`"year"`: years from the grid's year, or a year element) on the grid's own rows and pins, headed `<version Name> <year Name>`; `"fixed": {dimension: element}` inside an entry reads another element of a pinned dimension (the grid writes Order Status "Planned", the Actual sits on "All Order Status" - a consolidation is fine, the column is never typed). The columns take card width first - a spec ERROR names them when the grid no longer fits; on line-item grids too since Round G+J (each line's own value in that version and year, `planning-entry.md`). `"comment": "Comment"` on the input panel (opt-in - only when the user asks for it, never added by default) adds a note column right of the months: one typed note per element and year in a TEXT measure of the cube (a string element - the model profile lists them), at the grid's version, year and pins, in the Input layer, open wherever the version is (not Actual), on the element's first row; a number measure as the comment, a cube without a text measure and line-item grids are spec ERRORs, and so is a text measure among the typed `"measures"` (a typed number row cannot hold it). It takes 168 px of the card; a note longer than its column shows in full when the cell is clicked. `"base_only": true` on the input panel (opt-in - only when the user asks for it, never added by default) opens every typed cell only where its row and every filter / pin it writes are base elements, so no entry splashes into children; the year total stays open on base rows (it spreads over its months) and a note is not gated; an `INFO grid:` line says when a filter opens on a consolidation (nothing is open until a base element is picked); a dimension pinned to a consolidation with no filter, a consolidated typed measure or version, `"allow_splash"` next to it and line-item grids are spec ERRORs. `"labels": {measure: "short text"}`  gives a measure a short caption in the grid ("Price": "Avg Spend") and `"measure_header"` / `"row_header"` replace the header texts - both count in the column widths, so a grid with long Names fits. `"splash": {"cells": "year" | "months" | "all", "measures": [...]}` adds the Jedox splash dropdown (: an unknown key, a `"cells"` value other than these three, a measure that the grid does not type and `"commands"` that are not [command, label] pairs are spec ERRORs - they were read silently as "all" or left out; an empty `"measures"` / `"commands"` means every typed measure / the default list, a line-item grid ignores `"measures"`, and a splash no typed cell can take gets a `NOTE splash:` line) (`#0`, `##5%`, `copy <year>;<version> withrules`, labels through `LOCALIZE`) where the user wants it. **The Parameter sheet is built in the planning-template structure**, never as loose cells: "Database, Cube, Language" (rngDB, rngCube, rngLanguage, then `rngInit_<var>` = each filter's opening value, set by the workbook open event); the dimension table `rng | Dimension | DimTranslation | Dimension Variable | Attribute Name` (names `DimN` = the dimension's own Name, `DimNName` = the selected element's Name; the grid headers read `=DimN`); one "Data Validation List" block per splash list (`rngTargetList_<panel>`: value | label | 0); "Year Calculation" on the right (rngInitialPlanningYear, rngPrevYear, rngActualYear, rngPlanningYear, `rngYearList`). **The frame fits the opened DynaRange**: its range has two spare rows and the card height is the root plus its descendants down to the expand level (from the profile hierarchy - add `schema_DimensionListElements2` of the planned dimension to `raw.json` → `"hierarchy"`). The canvas sheet is named after the template (`"sheet"` or the title), never "Dashboard"; the grid sits **alone on its own sheet** `Table1` (its DynaRange inserts whole sheet rows when it opens - nothing else may sit across them, 2026-11-21), the charts of the template on `Chart`. Add `modeller_CubeRules` of the cube to `raw.json` → `"rules"` first (step 2): the compiler refuses an input on a consolidation (splash, Non-negotiable 9) and on a measure a cube rule calculates (input the drivers, show the result), and asks for a `lock_attribute` when rules calculate closed months. It writes inputs as bare `PALO.DATAC(…,"Input")` - in the stylesheet's Input class itself (unlocked, the input blue, thin #F9FAFB lines - the reference method, no corner marks, 2026-12-07) and closed per month by a lock rule: a conditional format that locks and paints white where the cell is closed, NOT(<open>) (an Actual version, the version's closed months); a cell no rule covers keeps a locked style - the year total left of the months (a price / rate year total stays read-only), calculated rows grey, a bare `PALO.DATAC(…"Adjusted")` in a locked cell, and turns the Month filter into a year picker (labelled with the dimension's own name, Non-negotiable 19). The formula test then also runs the **write test**: every cell open for input in any selection is checked against the cube rules, the element types and the Input layer. A DynaRange writes its elements at run time, so its template row is tested twice in each of the three selections: with its root (a consolidation) and with a base element of its tree (the first leaf under the root in the profile hierarchy) - an input that opens on a base row under a consolidated filter (a C: rule cell) is a `write:` ERROR like any other. One `INFO write rows:` line per planning DynaRange says what was covered. One `INFO write reach:` line per planned cube lists the active, non-STET cube rules whose area holds open input cells that none of the three selections reached - another entity, version, year, element of a filter or of the rows (a B: rule on Units for Legal Entity 13 when the selections use 11 and 12, a C: rule on Total Group) - leaving out what the template can never write: a fixed dimension at another element, a version the filter does not offer, a B: area pinned to a consolidation, and months its own lock closes for every version the rule names (the "Actual Months" rules, evaluated per year). Both lines decide whether the input cells need the report-checker (SKILL.md, *Build*, step 9): a base row not tested, a rule area not reached, or no cube rules of the cube in the profile → `AGENT: needed`.

## An editable cell always looks editable (2026-12-08, every planning grid)

The user's rule, for every planning grid type (classic input grids, line-item grids, entry tables, `"columns": "time"`
and `"columns": "monthly"` planning grids): a cell that can be typed into shows the stylesheet's **09|Input** look (the
input blue, thin #F9FAFB lines) on a base cell and the **12|Input Total** look (the same, bold) on a consolidated cell -
a parent or total row, a year / half / quarter / period column. Grey (F0F0F0, "11|Regular Total", the statement shades
F5F5F8 / F0EFE7) is ONLY for a cell that cannot be typed into. The compiler does it in `wss_lockcf.look` after the lock
form: every look rule of the sheet (the statement row shade, its variance colours, a heat colour, the read-only grey
`dxf_calc`) is kept unchanged on the other cells, ANDed with the closed condition `NOT(<open>)` on a lock-covered input
cell and dropped on an always open one - so it paints a closed cell only; a consolidated row's shade gives the open cell
the bold-only `dxf_in_tot` rule with `AND(<shade>, <open>)`. The rules are split by column over the template's full rows
(a rule inside a DynaRange must span its full rows) and use only the plain cell / flag references the rules already held -
**never a PALO function in a conditional format** (it crashed an import). A consolidated column known at compile time
(the monthly grid's open year, an entry table pinned to a year) is written in the Input Total class; on the time axis
the column's level is a plain test of its header (`wss_plan.base_test`: LEN / MID / VALUE from the model's time naming,
checked against every period of the profile; a naming it cannot tell - month names - keeps the Input look, never grey).
Lock states never change (`tests/lock_state.py`); `tests/input_look_eff.py` evaluates every cell's effective look for
every flag value (`tests/test_input_total_1208.py`).

## Entry tables, paged lists, line-item references (Round G+J, opt-in)

`"columns": "measures"` (an entry table: one typed column per measure, no months - beside the chart of its effect),
`"paging": N` (one page of base members with the reference reports' pager and macro) and `"reference"` on a line-item grid:
`planning-entry.md`. Every coordinate rule below applies to them unchanged.

## Planning across time (2026-12-07, opt-in)

An input panel with `"columns": "time"` (weeks or months across, the whole year with +/- or the zoom) or `"columns":
"monthly"` (members per month) plans across time: one typed measure, open at every level like the classic grids (a parent
row or a consolidated period splashes; a rate / price on base cells only), locked by `"lock_attribute"` (a version
attribute, or a time attribute such as #_Week "Actualised" - that one in forecast versions only) and by the rules per version:
`panel-options.md`, *Planning across time*. Every coordinate rule below applies to it unchanged. Since 2026-12-08 the rows
may be the LINE ITEMS (rows = the measure dimension, no `"measures"`): each row is its own measure with its own number
format and lock - a rule row grey and read-only in the version a rule calculates it in, a rate / average row on base
periods only, a consolidated line item open for the splash only when no rule or rate applies below it
(`panel-options.md`, *Line items as rows over time*).

## Every coordinate the grid writes (Round E, 2026-12-02)

The rule (user, Round A import: the grid kept writing Legal Entity 11 / Customer 331 while the page showed another entity):
**every coordinate of a planning cell comes from the DynaRange row, a ComboBox on the page (`@variable`), or a deliberate
pin shown on screen.** The compiler enforces it (`wss_compile.grid_coord_check`, `grid_fixed_check`):

- **A grid pin over a page filter is a spec ERROR** - `"fixed": {"Legal Entity": "11"}` on the grid while the page has a
  Legal Entity ComboBox: the KPI cards would follow the filter and the grid would not. Remove the pin (the grid follows the
  filter) or remove the filter.
- **A written dimension with no filter that falls back to a consolidation is a spec ERROR** - the report's `"fixed"`,
  the cube's POV or the top ("All Customers"): every entry would splash into all its children without the user seeing
  it. The fix: a ComboBox for it opening on one base element, or a pin of one base element on the grid, or
  `"allow_splash": true` when planning the total is meant (top-down).
- **Every other pin is shown in the panel header** - a coordinate no filter selects (the grid's own `"fixed"` and
  `"version"`, the report's `"fixed"`, the POV, on a dimension of more than one element) is added to the card title,
  "Units plan · Customer 331" (the element's Name; its code when the Names do not fit beside the header's buttons),
  unless the title names it already (its Name as a word, or the code next to its dimension - a bare "12" never counts).
  An `INFO grid:` line lists them. A pinned grid without a title, or a title too long to show the pin even as a code, is
  a spec ERROR (it names the px to free).
- **A ComboBox of a written dimension that opens on a consolidation** compiles with an `INFO grid:` line - the first entry
  would splash into all its children (top-down planning); give it a base `"default"` unless that is meant.

**Build instructions (step 3, the spec):** a planning grid gets **a ComboBox for each dimension it writes**, apart from
its rows, the measure, the version and the time (and the input layer). Each opens on **one base element** (`"default"`),
so the first entry never splashes; the user picks a parent only to plan top-down. **A large dimension's ComboBox
lists only members with data** - `"hide_empty": true, "measure": "<a measure of the grid>"` - so it follows the other
filters (A sample database: each customer belongs to one legal entity; a Korean customer under Queensway Hotels Ltd is
an empty grid), and its `"default"` is a member that holds data at the opening selection - read it in step 2, never
picked from the list order. Without `hide_empty` on a dimension of more than 20 members the compiler prints an `INFO
grid:` line. Pin a dimension only when the user
asks for one fixed element - the header then says which.

## Line items as rows (2026-11-23)

When the planned lines ARE the cube's measure dimension (cost types in a Cost Center cube, P&L accounts, KPIs), write the panel as `{"type": "input", "rows": {"dim": "<measure dimension>", "root": "<top line>"}}` with **no** `"measures"` / `"show"` (giving them is a spec ERROR). The compiler builds one DynaRange over that tree with the year total left of the 12 months and **no measure column**; every other dimension (entity, cost center, version) comes from its filter, so nothing repeats per org unit. Each row decides by itself at run time: a base line item is input where no cube rule calculates it for the selected version (the rule list per version sits in a hidden cell, read with `SEARCH`), a C:-rule item only on base filter coordinates; a subtotal or a rule-calculated row (Salaries = FTE × Avg Salary in Budget; every scenario line in Strategic) is grey and read-only. Inputs write `Input`, read-only rows read `Adjusted` - the value-type coordinate is a hidden cell of the row, so every read stays a bare `PALO.DATAC`. The write test then puts **every** base line item (trees up to 25 base rows) into the template, in all three selections. Never build cost center planning as Cost Center rows × listed cost types: the user rejected it (import 2026-11-23).


## Chunk 4 grid options (opt-in - only when the user asks for them, never added by default)

A grid without these keys compiles exactly as before. Cases: `tests/test_group_d3.py`.

- **Spread an amount like another version** - `"splash": {"cells": "all", "like": true}` (or 1-3 sources
  `[{"version": "Actual", "year": -1}, {"version": "Budget", "year": "2026"}]`; `"year"` = years from the grid's year, -5..5,
  or a year element; `true` = the Actual of the year before). Jedox's like command needs a number (`60000 like Actual;2026`,
  KB *Splashing Commands: Like*), so the grid gets ONE "Amount to spread" cell above its header (inside the frame, frozen with
  the header) and the dropdown one entry per source, "Spread amount like Actual 2026": it spreads that amount over the cell's
  base cells in the shares of the source. The amount is sent whole (rounded, no decimal separator: locale-safe); an empty,
  zero or negative amount sends `##0%` (nothing changes). A source year that is no element is a spec ERROR on a fixed grid
  year, an `INFO grid:` line for the years of a picker where it is missing. The entries sit
  before the copy entry, which stays last.
- **Copy only when the Actual holds data** - `"splash": {"copy_if_data": true}`: the default list's "Copy Actual <year
  before>" copies only while that Actual holds data on the grid's rows root and pins (one bare read per typed measure on
  the Parameter sheet, `rngCopyData_<panel>_<n>`, `rngCopyOk_<panel>`); otherwise the same line reads "No Actual <year> to
  copy" and sends `##0%` (nothing changes). The line's value and label are `IF(rngCopyOk_<panel>, ..., ...)` cells; the
  dropdown keeps its plain list source `=rngTargetList_<panel>` - a formula as the list source shows no dropdown in Jedox
  (import 2026-11-27). A copy from an empty Actual empties the plan (IndustrialDishwasher: Actual sits on Delivered /
  Confirmed, a grid on Order Status "Planned" copies nothing - the line says so there). The test is on the rows' root over
  the typed measures: a single row whose own Actual is empty still copies; a year before that is no element = no copy.
- Refused for both: line-item grids, a year naming without the full year, a bad shape; for "like": a source equal to the
  grid's own version and year, a source twice, more than 3; for "copy_if_data": own `"commands"` (no copy entry to guard),
  no Actual version, rows without a root. An `INFO grid:` line names what was added.
- **The grid's own Year ComboBox** - `"year_picker": true` or `{"var": "varGridYear", "default": "2027", "label":
  "Planning year"}` (D27): one more ComboBox at the end of the filter bar, listing the report's years (`rngYearList`); the
  grid shows and writes the year it selects - its months, its lock, its reference columns' years, its splash list - while
  KPI cards, charts and tables keep following the Time filter (D26b's fixed `"year"`, made selectable). It opens on its
  `"default"` (else the planning year); its widths are sized for that year. Two grids on one variable share one ComboBox.
  Refused: with `"year"`, on line-item grids, on a variable a filter or the View ComboBox uses, a default not in the list,
  two grids on one variable with another default or label, a label over 20 characters.
- **One splash dropdown per report** (import 2026-11-27): with two planning grids that each have a `"splash"` dropdown, Jedox
  showed the first grid's list on the second grid. The compiler prints a `NOTE splash:` line then - give one grid the
  dropdown, or put each splashing grid in its own report.
