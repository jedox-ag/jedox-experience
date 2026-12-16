# Read-only table options (chunk 2) - opt-in only

Each key below is **only used when the user asks for it** - never added by default, never chosen by the compiler for a
simple table (a spec without these keys compiles exactly as before). One ability per table. `scripts/wss_compile.py`
checks every key before anything is built (`ERROR spec:` lines that say what to ask the user). Cases:
`tests/test_group_d.py` (D24, D25, E1, E2).

## Nested rows - `"nest"` (D24)

`"rows": {"dim": "Products", "root": "Machines", "level": 2, "nest": {"dim": "Customers", "root": "All Customers", "level": 2}}`

- What it builds: one **section per element of the outer tree** - a bold title row (the outer element's Name), the inner
  tree under it (its root = the section total, shaded like any tree total), a thin spacer row. Every value reads the
  outer element from its title cell and the inner element from its row.
- Jedox pattern: the KB "two nested vertical DynaRanges" - the outer DynaRange's template is the title row + the inner
  DynaRange's one-row template + the spacer row, and its area is one column wider on each side, so the inner area lies
  strictly inside it (no shared edge). The outer element goes into the title row's label cell (`dcell [1,0]`).
- Both trees follow a filter on their dimension (`_follow`), as a plain tree table does. Columns `"months"` or
  `"versions"` (`"totals"` / `"variance"` work as on any tree table).
- Refused: 4+ levels (3 levels: the next section), a planning grid, the measure / time / version dimension
  as a level, the same dimension twice, an inner root that is no consolidation, a measures table, `"blocks"`,
  `"elements"`, unknown keys in `"nest"`, together with `"month_dynarange"`.

## Drill tables with three levels - `"nest"` inside `"nest"` (Round G+J, 2026-12-03)

`"rows": {"dim": "Customer", "elements": ["111", "211", "321"], "nest": {"dim": "Legal Entity", "root": "Total Group", "level": 2,
"nest": {"dim": "Product", "root": "All products", "level": 1}}}`

- What it builds: **level 1 = fixed sections**, one per listed element (`"elements"`, 1 to 6) or per element of a
  `"root"`'s tree opened to its `"level"` (default 2 = the root and its children): a bold UPPERCASE title row (the
  element's Name in the user's language). Inside each section **levels 2 and 3 are the nested pair of D24** (the outer
  DynaRange's section titles over the inner tree, a spacer), and every read of the section pins its level-1 element.
  The user expands levels 2 and 3; level 1 is fixed. Code: `scripts/wss_tk.py` (loaded only for such a table).
- Why level 1 is fixed: the Jedox KB (*DynaRanges*, *Constraints when using DynaRanges*): "Nesting more than two
  DynaRanges in the same direction is currently not supported." The two allowed ones are levels 2 and 3; the sections
  are stacked pairs on their own rows (the stacked-blocks rule: no two vertical DynaRanges in the same rows unless one is
  inside the other, no shared edge - one title row lies between two pairs). Put the dimension with the FEWEST members
  at level 1 (the KB best practice: the smaller DynaRange outside).
- Speed limits (each a spec ERROR that says what to change): at most **6 sections**; level 2 at most **60 members**
  (its full tree), level 3 at most **300** (more = paging); at most **200 rows at open** (titles + every level-2 row +
  its level-3 rows; `"level": 1` opens a level at its root only). The compile prints
  `INFO ...: 3 levels - N fixed <dim> section(s) (...), each a nested DynaRange pair A > B; opens with R rows, F fully
  expanded` (and asks to keep the levels collapsed above 2,000 fully expanded rows).
- Levels 2 and 3 follow a filter on their dimension (as D24); `"hide_empty"`, `"columns": "versions"`, `"variance"`
  work as on a nested table (each section's data filters pin its element; the inner one names its own outer DynaRange,
  whose sheet-local name is written per section). The card scrolls (Freeze rows = the header above the first section,
  Max height 600) when the fully expanded table is taller than that.
- Refused: 4+ levels (no DynaRange for a 4th level - the KB limit above; a macro DynaRange source is not available),
  a filter on the level-1 dimension (fixed sections would not follow it - make it level 2 / 3 or drop the filter), the
  same dimension twice, the measure / time / version dimension as a level, `"elements"` and `"root"` together, a level-2
  root that is no consolidation, unknown keys, `"blocks"` / `"month_dynarange"` / `"collapsed"`, a planning grid, a
  measures table.
- A level-2 / level-3 dimension needs its tree in the profile (raw.json `"hierarchy"`). A sample database's raw.json
  holds none for Customer, so there Customer can only be level 1 ("elements"); with its tree read, the order
  Legal Entity > Product > Customer compiles too (`tests/test_t.py`).
- Not yet import-tested: stacked nested pairs (several outer DynaRanges, each with its inner one) on one sheet.

## Tree tables that open collapsed - `"collapsed": true` (Round G+J, P13)

`{"type": "table", "measure": "Revenue", "rows": {"dim": "Product", "root": "All products"}, "collapsed": true}`

- What it builds: the tree opens at its root only (the DynaRange `"level": 1`, as the reference reports' Executive / Finance /
  People dashboards: "collapsed · click to expand regions and offices"); the card is as tall as what opens - the header,
  the root row and ONE spare row (their frame F1 = AE99:AQ101, 48 px, Max height unset), no 100 px floor
  (`wss_layout.frame_card_h(..., min_h=0)`); the guide line under the card header (the finalise `"hint"`) says
  `collapsed · click to expand the <dim> tree` unless the spec gives its own `"hint"`. A large tree keeps Freeze rows +
  Max height 600 (it grows as the user expands, then scrolls); a small one has Max height unset, exactly as F1.
- Refused: `"collapsed"` that is no true / false, with a `"level"` other than 1, on listed rows (`"elements"`), with
  `"nest"` / `"blocks"` / `"month_dynarange"`, on a planning grid, on a measures table. `"collapsed": false` builds
  exactly what no key builds.

## Months as one horizontal DynaRange - `"month_dynarange": true` (D25)

`{"type": "table", "measure": "Quantity", "month_dynarange": true, "rows": {"dim": "Products", "root": "Machines"}}`

- What it builds: the columns are **one horizontal DynaRange over the time dimension from the selected period**
  (`PALO.HFILTER(@varPeriod)`): the year, its quarters and months, opened fully, top down (the year left of its months;
  "parents below" is never used - Jedox mis-draws it), each column header the period. The user collapses / expands
  periods like rows. A month selected shows that month only.
- Jedox pattern: the KB basic pattern - the horizontal area (its header cell + the rows' template row + one row below)
  crosses the rows' DynaRange at ONE value cell. The row-kind helper moves LEFT of the rows (column A) - nothing of the
  rows sits right of the inserted columns. Its text filter is the Month filter's own regex (no YTD / YTG / QTD / QTG,
  no "~", no fiscal or R12 elements).
- Widths: every copy takes the template column's width, so it is sized for the **fully opened year** (label + every
  column + spare = the card); a table that does not fit is refused (12 fixed months, a wider card, shorter rows).
- Refused: `"totals"` / `"variance"` (the year is a column of its own), `"columns"` other than months, a planning grid,
  rows that are no DynaRange, `"blocks"`, `"nest"`, a time dimension whose years cannot be told.

## Rows with data only - `"hide_empty": true` (E1, a table)

- What it builds: every DynaRange of the table gets a data filter as the 9th `PALO.SUBSET` argument -
  `PALO.DFILTER(PALO.SUBCUBE("<cube>", ...),{"<>",0},,,,0)` - on the SAME coordinates as its values (the version filter,
  every filter variable and pin, the table's measure, the year of the selected period - D25: the period itself), its
  own dimension left open. Nested: the outer filter reads the inner root, the inner one names the outer DynaRange
  (`dr_<tag>`, the KB rule: a dependent DynaRange names its parent, never a cell) - and that name is written into the
  file as a sheet-local name holding the outer root (or its filter's opening element), as Jedox saves it (import
  2026-11-26: without it the FIRST section showed #NAME?, the later ones worked). Stacked blocks: each block.
- Refused: a planning grid (it would hide the rows nobody has planned yet), a versions table, `"totals"` /
  `"variance"` (the comparison can hold data on a row the version leaves empty), a fixed list (no DynaRange).
- The data filter lives in the DynaRange formula; Designer's Subset Editor does not show it - edit the formula.

## A filter that lists elements with data - filter `"hide_empty": true, "measure": M` (E2)

`{"dim": "Products", "var": "varProduct", "root": "Machines", "hide_empty": true, "measure": "Quantity"}`

- The ComboBox subset gets the same `PALO.DFILTER(PALO.SUBCUBE(...))`: only the elements with data in that measure in
  the selected version and the YEAR of the selected period (what the months tables show; a selected month is part of
  it, so no element with data on screen is dropped) - every other filter / pin as the values read it. Several cubes:
  the report's main cube.
- Refused: a filter with a role (time / version / comparison), a filter on the measure, time or version dimension, no
  `"measure"`, a measure that is unknown or has no data.

## Import status

Built 2026-11-26 from the Jedox KB patterns and the user's nested DynaRange samples (mechanics only). The validator
accepts exactly the two KB shapes: a DynaRange of the other direction CROSSING (each reaching past the other on both
sides) and one of the same direction STRICTLY inside the other (no shared edge). **Not yet import-tested** - the first
import confirms: the sections and the inner tree open in user mode, the months open and close as columns with the
shades following, the empty rows / filter elements are gone, and the nested inner data filter that names the outer
DynaRange (`dr_<tag>`) resolves (the user's own sample names them the other way round - not the KB pattern).
