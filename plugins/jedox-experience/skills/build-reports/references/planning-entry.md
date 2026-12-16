# Entry tables, paged lists and line-item reference columns (Round G+J, opt-in)

> Only when the user asks for one of them - never added by default. A report.json without these keys compiles exactly as
> before (byte-identical, `tests/test_p.py` case A). Code: `scripts/wss_entry.py` (imported only when a spec uses
> `"columns"` or `"paging"` on an input panel) and `wss_compile.input_lines` (the line-item reference columns). Cases:
> `tests/test_p.py`. Source of every technique: Jedox professional-services reports (named below).

## 1 The entry table - measures as columns, no months (plan P14 "input beside output")

```json
{"type": "input", "title": "Rates per office", "columns": "measures",
 "rows": {"dim": "Office", "root": "All Offices", "level": 2},
 "measures": ["Rate Rise %", "On-cost %"], "show": ["Charge Rate Applied"], "comment": "Comment",
 "labels": {"Rate Rise %": "Rate rise"}, "time": "2027-01"}
```

Copied from *Drivers and Rate Card* frame FR7 (`Tabelle1!P7:Y19`: Office | Rate rise % | ... one row per office,
`PALO.DATAC(rngDB,"Plan",@varVersion,"~","London",...)`) and *Actuals and Variance* frame FR17 (`AR7:AW19`: Office |
EBITDA | Var | Commentary - a TEXT measure "Comment" written per office). What the compiler builds:

- **Rows**: a DynaRange over `"root"` (expand / collapse, as every grid) or listed rows of a flat dimension. Not the
  measure dimension (that is the line-item grid).
- **Columns**: one TYPED column per `"measures"` entry (a bare `PALO.DATAC(...,"Input")` in the input class, unlocked,
  closed by a lock rule - a conditional format, 2026-12-07), read-only `"show"` columns (the report's value layer, grey), an optional
  `"comment"` column (a TEXT measure of the cube - the 12-month grid's D26d rules), a spare column. Headers are the
  measures' Name attributes (or `"labels"`), the row header the dimension's Name (`"row_header"` replaces it).
  An editable cell always looks editable (2026-12-08, `planning-compile.md`): a typed cell is 09|Input, on a year pinned
  by `"time"` 12|Input Total; grey only on the read-only columns.
- **Every coordinate** follows Round E (`grid_coord_check`): the row, a ComboBox on the page, or a pin shown in the
  header - a pin over a filter and a written dimension falling back to a consolidation are spec ERRORs, as on the
  12-month grid. `"fixed"`, `"version"`, `"base_only"`, `"allow_splash"`, `"lock_attribute"` work as there.
- **Time**: the period filter's selection - in a planning report the year picker, so an entry at a year **splashes
  into its 12 months** (the 12-month grid's year column): open only while the version is not Actual and no month of
  the year is closed (`lock_attribute`); a rate / price (`is_rate`, the brief's "ratio") and a measure a C: rule
  calculates are spec ERRORs there (show them, or pin a base month). `"time": "<element>"` pins a base month
  (opened after the version's closed months; a C:-rule measure typed only where every coordinate is base) or a year;
  the pin is shown in the header. A model with a no-time element ("~" in Professional_Services) pins it the same
  way. (Every compiled report has a period filter - a cube without a time dimension is refused by the compiler.)
- **Width**: sized from the Names and the profile's magnitudes to fit its card - the wide card of wide+narrow (732 px at
  1144, 828 px at 1288) or a 2-up card - so it sits beside the native chart of its effect; the room left goes to its
  columns (no filler). Too wide = a spec ERROR that names the px per column. A rule-calculated measure as an input is
  refused (as on every grid). Not on an entry table (spec ERROR): `"reference"`, `"splash"`, `"year"`, `"year_picker"`.
- **The write test** of `wss_check_all.py` covers its cells like any planning DynaRange (the root row and the base rows,
  three selections).

## 2 Reference columns on a line-item grid

`"reference": [{"version": "Actual", "year": -1}]` on an input panel whose rows are the measure dimension (cost types,
P&L accounts) - before Round G+J a spec ERROR. Copied from *Overheads and Capex* FR7 (a line per cost type, the
comparison's FY read-only beside the plan). Each column is the line's own value in that version and year, in the
report's value layer (Adjusted), on the grid's pins; headed `<version Name> <year Name>`; left of the year total (the
D26c rule; the reference reports' sits right of FY), never typed. The months, flags, the per-row value-type key, the lock rules
and the splash cells move right with them. Widths: a spec ERROR names the reference columns when the grid no longer fits.

## 3 Paging a long entry list (plan P16)

`"paging": 20` on an input panel (the 12-month grid or an entry table) with `"rows": {"dim", "root"}`. Copied from
*Salary Review* / *Workforce Plan*:

- **The DynaRange** lists one page of the BASE members under the root (or under the row dimension's filter selection):
  `PALO.HFILTER(root,0,false,2,...)` (Hide 2 = no consolidated element - Salary Review's Location list),
  `PALO.SORT(1,4,,0,,0,1,rngPgSize,rngPgStart)` (Limit_count / Limit_start - its Employee list), flat (no drill, no
  indent). A page never scrolls (no freeze panes); the frame opens for one page.
- **Parameter cells** (Salary Review `Tabelle1!N176:N187`, here named cells of the Year Calculation block): `rngPgSize`,
  `rngPgReq` (= `@varStart`), `rngPgTotal` (`PALO.SUBSETSIZE` of the SAME subset without the two limits),
  `rngPgStart` (clipped to a page), `rngPgPages`, `rngPgPage`, `rngPgLast`, `rngPgLabel` ("Page 1 of 3 · rows 1–10 of 30").
  The workbook open event sets `@varStart` to 0 (`rngInit_varStart`).
- **The pager** under the table, inside its card (Salary Review row `r4ic0ir1ir2`): « First, ‹ Prev, the page label,
  Next ›, Last » - Buttons 84 x 32, 10 px apart, centred; each Button's click runs `Module1.pg_first / pg_prev /
  pg_next / pg_last` (the Button property `macros`, no hyperlink event). Its greys are mapped to design tokens.
- **The macro** `Module1` is written into the workbook as Salary Review stores it (`macromdl`, funclist `_nv, pg_first,
  pg_prev, pg_next, pg_last`, `define_variable('varStart', ...)` + `__recalc`). **The macro run is unproven until the
  user's import** - `wss_check_all.py` says `AGENT: needed - macros or buttons that act`.
- One paged list per report (one macro, one `@varStart`); not on line-item grids; 5 to 100 rows per page. A list that
  fits one page is said in an INFO line. The reference reports' "Rows per page" ComboBox reads a `Paging` dimension of its
  model - not built (the page size is fixed by the spec).

The general recipe (cook book, large dimensions, `assets/paging_macro.php`) is `paging-large-dimensions.md`; this opt-in is
its compiled form with the reference reports' simpler macro.
