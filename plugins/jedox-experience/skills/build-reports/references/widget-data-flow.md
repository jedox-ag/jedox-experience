# Folded reference: jedox-widgets

> **Provenance.** This is the body of the `jedox-widgets` skill, folded in verbatim on 2026-11-07 so that one install is enough. It covers the HTML widget data flow: source range → `params` → `__exec`, the TAG/VALUE feed, `__set` write-back, `__hyperlink`, `__macro` and filter reactivity.
>
> **What wins.** Where this file disagrees with SKILL.md (design tokens, the database question, write approval, skeleton choice), SKILL.md wins. Its colour comment (`#03848E` and friends) and its optional sample-data preview block are superseded. Colours come from SKILL.md *Design tokens*. Sample data is used only when the user has said there is no database.

---


# Jedox Widgets

## What this builds

A **widget** is a self-contained **HTML + JavaScript** mini-app embedded in a Jedox Web
Spreadsheet. Unlike native Canvas components, a widget renders arbitrary markup and script,
so it's how you build things the standard components can't: org charts, custom gauges,
tickers/marquees, bespoke visualizations drawn in own SVG / canvas code, or bespoke input forms. **No third-party
library** (d3, Chart.js …) and nothing loaded from outside: SKILL.md Non-negotiable 37, checked by `html_check.py`.

The single most important thing to understand is **how a widget touches the database — it
never talks to the cube directly.** It talks to *worksheet cells*, and those cells are
bound to the cube with PALO functions:

```
          reads                                   writes
cube cell ──PALO.DATA──▶ source cell ──▶ params ──▶ __exec   (render)
                                                       │
widget input ──▶ __set(value) ──▶ target cell ──PALO.SETDATA──▶ cube cell
```

So a widget "reading from the database" means: a source cell holds `PALO.DATA(...)`
addressing a cube cell; its value arrives in the widget as `params[n]`; and whenever a
filter or @variable changes that cell, the cell recalculates and Jedox re-runs `__exec`.
A widget "writing to the database" means: `__set(value)` pushes into a target cell backed
by `PALO.SETDATA(...)`. Everything in this skill hangs off that chain.

Value passing works **only for widgets whose content type is HTML.**

## Scope of this skill vs the .wss skills

- **This skill** owns the *authoring layer*: deciding widget-vs-native, designing the data
  flow, writing resilient widget HTML/JS, the `__set`/`__exec`/`__hyperlink`/`__macro`
  bridges, PHP macros, and the hand-off Wiring Spec.
- **Producing a ready-to-import `.wss` file** (cloning the OOXML skeleton, serializing the
  embedded widget object, escaping keys, deterministic re-zip, validating) is the job of
  **`jedox-wss-dashboard-widget`** (widget OR native Canvas) and **`jedox-wss-reporting`**
  (deep DynaRange / Paste View / Canvas / ViewXML format reference + validator). When the
  user wants a file, write the widget here, then package it there. The widget HTML/JS you
  produce is identical in both flows.

## When NOT to use a widget

Reach for a **native Canvas component** first — it's simpler, responsive, and maintainable:

- Standard KPI card, chart, data grid, or filter → use a native component, not a widget.
- Straight cube read/write on a button → the **Read/write value Action** already does that
  with no code.

Use a widget only when the requirement is genuinely custom markup/behaviour. Combining a
widget's custom visual with native components on the same Canvas is a good pattern — a
native ComboBox can sit on the same sheet and drive the widget's feed (see "Filter
reactivity").

## Step 0 — Discover your Jedox tools and choose the output mode

Find out what the MCP can do before you build:

1. **List/search the available Jedox MCP tools** (use tool discovery — don't assume tool
   names). Identify whether you can read OLAP metadata and cell values (almost always),
   write cell values/structure, and — the decisive one — **write spreadsheet/widget
   artifacts** (often not available).
2. **Pick the output mode:**
   - **Direct-build mode** — MCP can author the spreadsheet/widget → create the widget and
     its backing cells directly.
   - **Code + wiring spec mode** (default; assume this if unsure) — MCP can't author report
     files → deliver the widget's HTML/JS plus a precise **Wiring Spec** (source range,
     target cell, and the PALO formulas that back them) for a person to drop into the
     spreadsheet, and use the MCP to verify/create the cubes, dimensions, and elements those
     formulas reference and to read back sample values. To ship an actual `.wss`, hand the
     HTML/JS + Wiring Spec to `jedox-wss-dashboard-widget`.

The widget code is identical either way; only delivery differs.

## Step 1 — Ground formulas in the REAL cube schema (root cause of #VALUE! errors)

The #1 source of value errors is guessing the cube name, dimension count/order, "All"
element names, or measure names. **Never ship placeholder names** — derive the actual
schema from the live model (via the MCP) or from a report the user already runs cleanly,
then build every `PALO.DATA`/`PALO.DATAC` coordinate from it.

A real case showing how wrong guesses look vs reality: the placeholder `"SalesReport"` (no
space) with a **12-dim** order and measures `Sales/Cost` produced errors everywhere; the
real model was the cube **`"Sales Report"` (WITH a space), only 6 dimensions**, order
`Year, Version, Legal Entity, Region, Product Category, <measure>`, "All" nodes
`All Entities / All Regions / All Categories` (not `All Legal Entities`/`All Products`),
measures `"Turnover (local)"` and `"Quantity"` (not `Sales/Cost`), and prior-year computed
by **arithmetic on the Year dimension** `@varYear-1` (not a lookup). None of that was
guessable. Two cube names differing only by a space (`"Sales Report"` vs `"SalesReport"`)
are different cubes — match spelling, spacing, and casing exactly.

How to obtain it:
- **Best:** read the live model with the MCP (list cubes → the cube's dimension order → each
  dimension's elements and hierarchy roots), and verify one real cell value so you know the
  connection string and coordinate order are right; OR extract a full `PALO.DATAC` from a
  clean report and copy its cube name + coordinate list verbatim, swapping only the
  variable-driven coords.
- **Otherwise:** ask the user for the exact cube name, dimension order, the "All"/top element
  per dimension, the measure element names, and how prior-year is derived. State these as
  assumptions and offer to regenerate once confirmed.

Skipping this and hardcoding numbers into the HTML produces a widget that looks right and
shows stale/wrong data. Don't.

## Step 2 — Design the data flow (source range + target as cube coordinates)

Decide the reads and writes as cube coordinates, using the MCP to confirm everything is real:

1. **Reads.** List every value the widget needs to display. For each, identify the exact
   cube cell — `connection` (`server/database`), cube, and one element per dimension — and
   confirm those elements exist via the MCP. These become the **source range** cells, each
   holding a `PALO.DATA(connection, cube, elem1, elem2, ...)` formula. Order them
   deliberately: `params[0]` is the first source cell, `params[1]` the next, and so on
   (row-major across the range), so the widget code can index them predictably.
   - If several source cells share a cube, prefer `PALO.DATAC` (it batches same-cube reads
     and is faster for reports).
   - To make the widget react to a user filter, back a source cell with a `PALO.DATA` whose
     coordinate is a cell/@variable the filter drives — when the filter changes, the source
     recalculates and `__exec` fires automatically (see "Filter reactivity").
2. **Writes.** If the widget submits values, identify the target cube cell(s) and confirm
   they're **writable base cells** (not consolidated/calculated). The **target cell** in
   widget properties should be backed by `PALO.SETDATA(...)` (or a `PALO.DATA` cell that
   writes back on edit). `__set(value)` sends the widget's value there.
3. Write down this mapping — it *is* the Wiring Spec, and it's what makes the widget
   maintainable.

### Feed scheme: TAG / VALUE pairs (the robust, scalable layout)

For anything beyond a couple of scalars, structure the source range as **two columns read as
pairs** — col A = a literal *tag*, col B = the PALO value — so `params` arrives as
`[tag, value, tag, value, …]`. This makes the widget order-independent and lets you feed
variable-length lists (tables, trends) without renumbering `params` indices:

- **Scalars** — one row each: `kpi_revenue`, `title_region`, `currency_symbol`.
- **Repeating groups** — a marker tag then its fields, repeated: `PROD` then
  `p_rev, p_qty, p_margin`; `MON` then `m_val`; `REG` then `r_val`.
- Percentages as decimals. Empty trailing cells are skipped by the parser.

Col A holds literal tags; col B holds PALO formulas built from the **real schema**. For
element lists (product names, months), spill a `PALO.SUBSET(...)` as an **array formula** in
a helper column and have the tag/value rows reference those cells — then do Top-N / sorting
**in the widget JS** so a mis-sorted or short list never breaks the layout.

Example element-list subset (adjust to the model — some models want the explicit "All …"
element rather than `~`):
```
=PALO.SUBSET("localhost/DB","Product",1,,PALO.HFILTER("All Products",0,TRUE,,,,,,,),
             PALO.TFILTER("^((?!~).)*$",1,TRUE),,,,PALO.SORT(1,0,,0,,0,1,,))
```
`TFILTER ~` hides technical elements; `SORT(1,0,…)` = alphabetical, `SORT(1,2,…)` =
definition order (use for Month → calendar order). The months of a year come from the year with the
base-month regex `PALO.TFILTER("^\d{4}-(0[1-9]|1[0-2])$",1,TRUE)`: on a Year › Quarter › Month dimension the
year's own children are its quarters.

## Step 3 — Write the widget (HTML + JavaScript)

### params — worksheet → widget

Values reach the widget in a pre-defined JavaScript array named **`params`**. You first
define a **data source** range in widget properties. For a source of `A1:B2`, the cell
value from `A1` is `params[0]`, `B1` is `params[1]`, and so on (row-major across the range).

Because each source cell can hold a `PALO.DATA(...)` formula, `params` is effectively a
snapshot of specific cube cells at render time.

### __exec — the render entry point

Define `function __exec(params) { ... }`. Jedox executes it **by default every time the
source values change**, so the widget refreshes automatically when a filter or @variable
moves a source cell. Do **not** rename it.

Minimal dump (useful only to inspect what's arriving):
```html
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml">
 <head></head>
 <body>
  <script type="text/javascript">
    function __exec(params) {
      var vCont = document.getElementById('valContainer');
      var out = '<br>';
      for (var p in params) { out = out.concat(params[p], '<br>'); }
      vCont.innerHTML = out;
    }
  </script>
  <b>Source data:</b><br />
  <div id="valContainer" style="width:200px; height:200px;"></div>
 </body>
</html>
```

### Production skeleton — TAG/VALUE parse + resilient render

This is the shape to ship for real dashboards. The `num` coercion is **load-bearing**: it
turns `#VALUE!`/`#N/A`/empty into `0`, so a few mis-targeted feed cells render as blank/zero
instead of throwing and blanking the whole widget.

```html
<!DOCTYPE html><html><head><meta charset="UTF-8">
<style>/* keep to ~3 colors: ink #212A36, accent #03848E, positive #108043, negative #BE0611 */</style>
</head><body><div id="board"></div>
<script type="text/javascript">
function num(v){ if(v===''||v==null) return 0;
  var n = (typeof v==='number') ? v : parseFloat(String(v).replace(/[^0-9.\-]/g,''));
  return isNaN(n)?0:n; }
function parseParams(p){
  var m={scalars:{},products:[],months:[],regions:[]};
  if(!p) return m;
  var cp=null, lm=null, lr=null;
  for(var i=0;i+1<p.length;i+=2){
    var t=p[i], v=p[i+1];
    if(t==null||t==='') continue;
    t=String(t).trim;
    switch(t){
      case 'PROD': cp={name:v,rev:0,qty:0,margin:0}; m.products.push(cp); break;
      case 'p_rev':   if(cp) cp.rev=num(v);   break;
      case 'p_qty':   if(cp) cp.qty=num(v);   break;
      case 'p_margin':if(cp) cp.margin=num(v);break;
      case 'MON': lm={name:v,value:0}; m.months.push(lm); break;
      case 'm_val': if(lm) lm.value=num(v); break;
      case 'REG': lr={name:v,value:0}; m.regions.push(lr); break;
      case 'r_val': if(lr) lr.value=num(v); break;
      default: m.scalars[t]=v;   // scalars: kpi_*, title_*, currency_symbol …
    }
  }
  return m;
}
function topN(a,n){ return a.filter(function(x){return x.name&&num(x.rev)!==0;})
  .sort(function(a,b){return b.rev-a.rev;}).slice(0,n||10); }
function render(m){
  // build innerHTML from m.scalars + topN(m.products) + m.months + m.regions
  document.getElementById('board').innerHTML = '...';
}
function drill(dim,el){ if(typeof __set==='function') __set(dim+'|'+el); } // click row → push selection
function __exec(params){ render(parseParams(params)); }  // Jedox entry point; do not rename
// Optional: DOMContentLoaded block calling __exec([...]) with sample data for browser preview only
</script></body></html>
```

Practical notes:
- Index `params` explicitly only when you use a fixed positional range; with TAG/VALUE, the
  parser is order-independent — prefer it.
- On first load a source cell may briefly be empty or `#N/A`; the `num`/guard pattern above
  handles it so the widget doesn't throw before data arrives.
- Keep the widget self-contained and defensive, and render into a container `div` you
  control. No external or third-party library (d3, Chart.js …), pasted or loaded, and no
  `fetch` / `import` / web font: draw with own SVG / canvas code (SKILL.md Non-negotiable 37).

### __set — widget → worksheet

Call the built-in **`__set(value)`** with the single value to write back to the **target**
defined in widget properties. The target must be specified for the write to land.

```html
<input type="text" id="inputval" />
<input type="button" value="Update target"
       onclick="__set(document.getElementById('inputval').value);" />
```

If the target cell is backed by `PALO.SETDATA(...)` (or is a `PALO.DATA` cell that writes
back on edit), the value flows through to the cube. Target only writable **base** cells. A
common pattern is **drill-down**: clicking a row calls `__set("Dim|Element")` into a
selection cell, which a report/other formulas re-filter on.

In this package every write from a widget follows the guarded pattern of SKILL.md (*Buttons and
write-back*): `__set` → parser cells → a write guarded by a **POV stamp** (the payload's stamp equals
the current `@variable` selection) and a **writable-version flag**, then a disarm token
(`references/skeletons/driver-tree.md` §7).

### Writing many cells: `PALO.SETDATA_BULK` (fix pass 2026-11-17)

When one action writes more than a handful of cells (a row of 12 months, a block of drivers, a macro
loop), use **one** `PALO.SETDATA_BULK` instead of one `PALO.SETDATA` / `SETDATAIF` per cell: many
single writes in a macro or script are a known slow-down (cook book *Performance in Jedox WEB Reports*,
YELLOW, via the Jedox Cook Book *web-report-performance*).

```
PALO.SETDATA_BULK(Server/Database, Cube, Cells, Values, Splashmode, Check Splash Thr, Wait)
```

(Jedox KB 2026.1, *Jedox data functions*, read 2026-11-17.) `Cells` is a range or array with one row
per cell and one column per cube dimension in cube order; `Values` a one-column range of the same
length. `Splashmode` 0 = no splashing, 1 = standard (`#`), 2 = set the value on the base cells (`!`),
3 = add it (`!!`). The result is TRUE. It works in Jedox Web but is not listed in its function wizard,
and the writes appear in the audit trail like manual entries.

Keep the guard around it; there is no `…_BULKIF`, so the guard decides whether the call runs:

```
D51  =@varVersion&"^"&@varMonth&"^"&@varLegalEntity                 live POV stamp
D52  =IF(OR(@varVersion="Budget",@varVersion="Actual"),0,1)         writable-version flag
D61  =IF(AND(EXACT($D$57,$D$51),$D$52=1),1,0)                       payload stamp = live stamp, version writable
F51:L62  one row per target cell: the coordinates (parsed from the payload, base elements)
M51:M62  the values (parsed from the payload)
D62  =IF($D$61=1,PALO.SETDATA_BULK(rngDB,rngCube,$F$51:$L$62,$M$51:$M$62,0),FALSE)
```

- Splash mode **0** for base cells. A consolidation as a target follows the splash guard of SKILL.md
  (*Planning input splashes only where it is safe*): never an empty one over a large dimension, never
  an `All …` root; pass `Check Splash Thr` TRUE where a splash is intended (the KB's splash safety net).
- On a cube with the adjustment layer the write goes into `Input` (a base element), never into
  `Adjusted` (a consolidation).
- Disarm after the write exactly as the Driver Tree does (the widget sends a token that no longer
  matches), so a recalculation never writes twice.
- Whether the spreadsheet engine evaluates the `IF` lazily, so that a disarmed guard really skips the
  call, is a **live check** before the first delivery; until then test it on a scratch version.
- Testing it is a database write: ask first (SKILL.md, *Writing to the database*).

### __hyperlink — open a report

`__hyperlink('/path/to/report'[, 'link text'])` navigates to a Jedox report/location.

```html
<button type="input" onclick="__hyperlink('/Jedox/Financials/charts');">Open</button>
```

You can also return it from a function: `return __hyperlink('/path', 'label');`. If the link
path lives in a cell, reference that cell instead of hardcoding.

### __macro — call PHP macros

`__macro(...)` invokes PHP macros from the widget. Pass an array of macro calls; a single
macro doesn't require the outer (double) array.

| Call | Effect |
|---|---|
| `__macro([['msg', '<level>', '<title>', '<message>']])` | Show a message box (level e.g. `warn`) |
| `__macro([['hl', '/path/to/report']])` | Hyperlink |
| `__macro([['logo']])` | Log the user out |

```html
<button onclick="__macro([['msg','warn','Test title','Test msg']]);">Show message</button>
<button onclick="__macro([['hl','/Jedox/Financials/charts']]);">Link via macro</button>
<button onclick="__macro([['logo']]);">Logout</button>
```

For anything beyond these built-ins — querying or modifying cubes server-side — call a real
PHP macro (see below).

## Filter reactivity — make the widget respond to a selection

Two ways to make `__exec` re-fire with new data when the user picks something:

1. **Native ComboBox → @variable → feed formula.** Put a native ComboBox on the same sheet
   (it can coexist with the HTML widget). The ComboBox writes an `@var`; a source cell's
   `PALO.DATA`/`DATAC` coordinate references that `@var` (or a cell that reads it). Picking a
   value recalculates the source cell → Jedox re-runs `__exec` with fresh `params`. The
   ComboBox list itself is a `PALO.SUBSET(...)`.
2. **In-widget selection → `__set` → selection cell → feed formula.** The widget's own click
   handler calls `__set("Dim|Element")` into a target cell that a source formula reads,
   producing the same recalc → `__exec` loop (self-driving drill-down).

Either way the rule is the same: **the filter must change a source cell** for the widget to
refresh.

## Step 4 — Insert and wire it

**Insert > Custom Widget** opens the dialog:
- **Size / position** — in pixels.
- **Visibility** — `=TRUE` (visible), `=FALSE` (hidden), or any formula. Hidden widgets can
  be revealed via **Display > Hidden Objects**.
- **Data source** — the range whose cells become `params`.
- **Target** — the cell `__set` writes to.

The widget's stored definition is an embedded object whose `data` property holds JSON like
`{"srctype":"range","trange":"","tnamedrange":"","tvar":"","cnttype":"html","cnt":"<full HTML>","ver":3}`,
with the source range in a separate property (e.g. `dsrc?=f = =$A$1:$B$120`). You rarely hand-
write this — `jedox-wss-dashboard-widget` serializes it when producing a `.wss`.

Then confirm refresh: change a driving filter/@variable and verify `__exec` re-runs with new
`params`; test `__set` writes to the target and (via `PALO.SETDATA`) to the cube.

## Step 5 — Deliver

**Direct-build mode:** create the widget and its backing PALO cells via the MCP; read back
the target cube cell after a test `__set` to confirm the write path.

**Code + wiring spec mode (default):** provide the widget HTML/JS and the Wiring Spec below,
having verified/created the referenced structure via the MCP. To ship an importable file,
pass this to `jedox-wss-dashboard-widget`.

### Wiring Spec template

```
WIDGET: <name / purpose>        CONTENT TYPE: HTML
PLACEMENT: workbook <name>, sheet <name>, position/size <px>

SOURCE RANGE: <e.g. A1:B40>   → params[0..n]  (TAG in col A, VALUE in col B, read as pairs)
  A1 = "kpi_revenue"                                               → params[0] (tag)
  B1 = PALO.DATAC("<server/db>","<cube>","<elem1>","<elem2>",...)  → params[1] (value)
  A2 = "PROD" ; B2 = <product name from PALO.SUBSET array cell>    → params[2],[3]
  ...
  (helper cols hold PALO.SUBSET spilled as array formulas; tag/value rows reference them)

TARGET CELL: <e.g. D1>        ← __set(value)
  D1 backed by PALO.SETDATA("<server/db>","<cube>","<elem...>")    (writable base cell)

FILTER LINKS (optional):
  ComboBox writes @<variable>; source cell <ref> coordinate uses @<variable>
  (or in-widget __set → selection cell <ref> that a source formula reads)

DATA PREREQUISITES (verified via MCP):
  - connection "<server/db>" reachable; one sample value read back OK
  - cube "<cube>" exists ✓  (exact spelling/spacing/casing)
  - dimension order: [dim1, dim2, ...]
  - "All"/top element per dim: [...]  ; measure element names: [...]
  - dimension <dim> elements [...] ✓/created
```

## PHP macros (when the widget needs real OLAP access)

The **Macro Engine** runs PHP inside Jedox Web's core runtime and exposes Jedox-specific
classes, functions, and globals. Use it when spreadsheet PALO functions and the JS bridges
aren't enough (server-side OLAP logic, bulk operations, using the logged-in user's rights).

Connect with the **session pattern**, not hardcoded credentials, so the code is portable and
respects the current user's access rights:

```php
// portable, rights-aware connection
$connection = palo_init(
    $_JEDOX['OLAP_HOST'],
    $_JEDOX['OLAP_PORT'],
    $_JEDOX['OLAP_SESSION_ID']
);

// ... use the PHP Palo API to read/create/modify cube data ...

// always close the connection at the end — leaving it open can cause
// performance side effects
```

The **PHP Palo API** provides everything needed to connect, retrieve data, and create or
modify database contents — more than spreadsheet PALO functions offer. Connections can be
passed as a **connection string** or a **resource ID**; the resource ID form is recommended.

Restriction: some PHP functions are limited for customers onboarded since **November 2024**.
Confirm availability in the target environment before relying on them.

(For lightweight structural changes, Jedox also has **database scripts** — scripted commands
executed against an OLAP database, parametrizable via variables — as an alternative to full
PHP.)

## The PALO data chain

The widget is only as good as the cells behind it:

- **Read:** `PALO.DATA(connection, cube, elem_dim1, elem_dim2, ...)` — one cube cell.
  `connection` is `server/database` (e.g. `localhost/Demo`). Use `PALO.DATAC` for multiple
  same-cube reads (batched, faster). Each function is a live link to one unique cell. A
  coordinate can be a **literal** (`"Actual"`), a **cell ref** (`$E$1`), an **@variable**
  (`@varYear`), or **arithmetic** (`@varYear-1` for prior year on a numeric Year dim).
- **Element lists:** `PALO.SUBSET(...)` spilled as an **array formula**; reference its cells
  from tag/value rows. Do Top-N / sort in the widget JS to stay resilient.
- **No `IFERROR` around a read (fix pass 2026-11-17):** a `PALO.DATA*` on an empty cell returns 0
  and one with an empty coordinate returns "", never an error (KB 2026.1, *Jedox data functions*),
  so `IFERROR(PALO.DATAC(...),0)` costs time on every cell and catches nothing; `num` already turns
  "" and error strings into 0. Keep `IFERROR` only where a coordinate comes from free text or a
  variable that can name a missing element, with a one-line reason next to it.
- **Measure:** on a cube with the adjustment layer (Input / Adjustment / Adjusted, Default Read =
  Input) a read-only feed pins `Adjusted`.
- **Write:** `PALO.SETDATA(value, splash, [check splash thr,] connection, cube, elem_dim1, ...)` writes a cube cell;
  editing a `PALO.DATA` cell also writes back (Jedox restores the formula afterward — never
  clear the cell first, or you delete the formula). Many cells in one action: one
  `PALO.SETDATA_BULK` (*Writing many cells*), behind the same guard.

So: source cells = `PALO.DATA`/`DATAC` (feed `params`); target cell = `PALO.SETDATA` (receives
`__set`). Drive a source cell's coordinate from an @variable/cell to make the widget
filter-reactive.

## Gotchas

- **HTML content type only** — value passing doesn't work for non-HTML widgets.
- **Ground in the real schema** — a wrong cube name/dim order/"All" element = every cell
  errors. Read it via MCP; never invent it.
- **First-load empties** — handle empty/`#N/A` params before rendering; the `num` coercion
  in the skeleton is what keeps the dashboard clean if a few feed cells error.
- **Never clear a PALO.DATA cell before typing** — it deletes the formula and breaks the
  binding.
- **Write to base cells** — `__set` → `PALO.SETDATA` must target writable base cells, not
  consolidated ones.
- **Locale** — some Jedox expression output renders in English locale regardless of user
  settings; format explicitly if it matters.
- **Prefer named ranges** over raw cell references for source/target so inserting rows/cols
  doesn't silently break the wiring.
- **Do Top-N/sort in JS**, not in fragile spreadsheet formulas, so a short or reordered feed
  never breaks the layout.

## Validation checklist

- [ ] The cube name, dimension order, "All"/top elements, and measure names were read from
      the **live model or a clean report** (not guessed), and one sample value reads back OK.
- [ ] Every source cell's `PALO.DATA`/`DATAC` addresses a **real** cube cell, and the
      TAG/VALUE tags match the `switch` cases in `parseParams`.
- [ ] The widget handles empty/error params on first load without breaking (`num` guard).
- [ ] `__set` targets a **writable base cell** backed by `PALO.SETDATA`; a test write reaches
      the cube.
- [ ] Filters/@variables (native ComboBox or in-widget `__set`) that should refresh the
      widget actually change a source cell (so `__exec` re-fires).
- [ ] Content type is HTML; source range and target are set in widget properties.
- [ ] JS validated (e.g. `node --check`) and the HTML round-trips (`__exec` present, closes
      `</html>`).
- [ ] A native component wasn't the better tool for this (sanity check).
- [ ] If a `.wss` file is required, handed off to `jedox-wss-dashboard-widget` for packaging
      and validation.

