# Folded reference: jedox-reporting-v4

> **Provenance.** This is the body of the `jedox-reporting-v4` skill, folded in verbatim on 2026-11-07 so that one install is enough. It covers the .wss file format, PALO formulas, DynaRanges, Paste Views, Canvas components, KPI cards, dcharts and widget insertion.
>
> **What wins.** Where this file disagrees with SKILL.md (design tokens, the database question, write approval, skeleton choice), SKILL.md wins. Its own skeleton library ("six bundled .wss files", `assets/skeletons/README.md`), its `references/*.md` files and `scripts/validate_wss.py` were never shipped. Any mention of them below is void. Use this package's `assets/skeletons/` with the catalogue `references/skeletons/README.md`, `scripts/wss_inspect.py` and `scripts/wss_validate.py` instead.
>
> **Where the files it names live in this package** (open these, never search for the old names):
>
> | Named below | Read instead |
> |---|---|
> | `wss-format.md` | `folded-wss-reporting.md` → *WSS package format* |
> | `formulas-and-pov.md` | `folded-wss-reporting.md` → *Formulas, POV, and comboboxes* |
> | `dynaranges.md` | `folded-wss-reporting.md` → *DynaRanges*; the compiler's table options: `table-options.md` |
> | `paste-view.md` | `folded-wss-reporting.md` → *Paste View (ViewXML)* |
> | `canvas.md`, `canvas-components.md` | `folded-wss-reporting.md` → *Canvas* and *Canvas native components*; sizes: `canvas-grid.md` |
> | `styling.md` | `folded-wss-reporting.md` → *Styling*; the tokens: `ui-spec.md`, SKILL.md *Design tokens* |
> | `widgets.md` | `widget-data-flow.md` |
> | `macros-and-workflow.md` | `roles-filters-navigation.md` → *Buttons and write-back: the proven patterns* |
> | `scripts/validate_wss.py` | `scripts/wss_validate.py` |
> | the six sample `.wss` files | `assets/skeletons/` (catalogue `references/skeletons/README.md`) |

---


# Jedox WSS Reporting (v5)

A `.wss` (Jedox Web Spreadsheet) is an **OOXML package** (a ZIP, like `.xlsx`) with Jedox-specific
extensions hooked in through the OOXML `oleObject` relationship. This skill encodes the exact
serialization of those extensions — formulas, DynaRanges, Paste Views, Canvas components, charts,
custom HTML widgets, PHP macros, and workflow integration — so you can generate working files
instead of reverse-engineering the format each time.

**Every serialization pattern here was validated by round-tripping through a live Jedox instance,
or cross-checked against two or more independently captured real `.wss` files.** Items explicitly
marked *open question* or *out of scope* were either never captured at all, or captured once with
unexplained details; flag those to the user when you use them.

> **Not shipped:** the six skeleton files named in this section and the table below belonged to the original skill. In this package, use the skeletons in `assets/skeletons/` (catalogue: `references/skeletons/README.md`). The cloning advice still holds.

The original skill shipped with a **skeleton library** — six real, working `.wss` files
covering the common component combinations, including the full canvas-hub pattern (label +
comboboxes + KPIs + a framed table + a chart + a custom widget, all together, all interactive from
one row of dropdowns). Cloning one of these is dramatically more reliable than generating the OOXML
wrapper from the written spec, because the spec is necessarily a lossy description of bytes that
were captured from real renders. Prefer cloning; fall back to generating from the reference docs
only when no skeleton is close enough.

## The non-negotiable workflow

Follow these steps in order. Skipping step 1, 2, 3, or 7 is the most common cause of a broken or
over-built file.

0. **Read `MEMORY.md` first.** It holds confirmed, render-tested learnings and corrections that may
   supersede the reference files. Where MEMORY and a reference disagree, MEMORY wins.
1. **Scope the request before anything else — build the minimum that satisfies it.** Translate the
   request into an explicit, small list of components (see "Scope discipline" below) and stop there.
   Additional components need their own justification *from the request*, not "this would look
   nicer" or "the skill supports this." When genuinely ambiguous, ask one lightweight question
   rather than guessing toward the larger build.
2. **Ground in the live schema.** If a Jedox MCP connector is available, read the target cube
   *before* writing any formula: `jedox_get_cubes` (→ the cube's **dimension order**), then
   `jedox_get_dimensions` / `jedox_get_elements` for member names and **hierarchy roots**. Verify one
   real value with `jedox_get_cell`. Never invent a dimension name, member name, dimension order,
   hierarchy root, or dimension `id` — read them. **Dimension IDs, connection strings, and hashed
   `cube` properties are instance/database-specific — never copy them from a skeleton into a
   different database's report.**
3. **Clone a known-good skeleton.** Check `assets/skeletons/README.md` for a file whose component
   mix is close to what step 1 called for, and clone it — keep its `[Content_Types].xml`, all
   `.rels`, `docProps/`, and `xl/styles.xml` **verbatim**, and regenerate only the business content.
   If nothing in the library is close enough, build from `references/wss-format.md` instead, but say
   so — that path has produced real, confirmed bugs before (see `MEMORY.md`).
4. **Decide what to build** (selection guide below) and generate the content by following the
   matching reference file's serialization templates.
5. **Re-zip deterministically**, with an explicit post-1980 `ZipInfo(date_time=...)` per part.
6. **Validate before delivering.** Run `scripts/wss_validate.py <file>` — ZIP integrity, XML
   well-formedness, JSON validity of every embedded blob, ViewXML well-formedness.
7. **Be honest about confidence.** Present the file and tell the user which parts, if any, are *open
   question*/*out of scope* rather than *confirmed*, and suggest a live-render check in Jedox. If
   something fails to render, ask whether the user can fix it in Jedox's own UI and re-export — that
   turns a guess into a confirmed sample for next time.

## Scope discipline — build only what's asked

This skill now covers a lot of ground (DynaRanges, Paste Views, Canvas, KPI, `dchart`, custom
`widget`s, PHP macros, workflow). That is a reason for *more* restraint, not less — a request for
"a report" should not turn into a DynaRange, wrapped in a Canvas, with a KPI card and a chart, just
because all of those are available and would look good together. Match the request to exactly the
rows below whose trigger words are present, and build only those:

| Words in the request | Minimal build | Do NOT add unless separately asked |
|---|---|---|
| "report," "table," "show me the numbers for X" | Static `DATAC` grid | DynaRange, comboboxes, canvas, KPI, chart, widget |
| "that expands / drills into," "sub-accounts" | DynaRange | Canvas, KPI, chart, widget |
| "let me filter by," "dropdown for" | + comboboxes (bare `=@Var` cell by default; named-range only if a literal named range is wanted) | KPI, chart, widget |
| "dashboard," "landing page," or 2+ pieces need combining | Canvas + whatever's already been asked for | Nothing extra just because Canvas invites it |
| "KPI," "big number," "at a glance" | KPI card | Chart, comboboxes (unless filtering was also asked) |
| "chart," "visualize," "graph" | `dchart` (direct or framed) | Widget, KPI |
| "custom look," "exactly like this design," bespoke branding, **read-only** | `widget` (see the write-back gate below) | Everything else |
| "let users enter/override," "planning," "writeback," "input" | DynaRange / plain `DATAC`-bound cell — **never** `widget` | — |
| "submit button," "workflow," "status" | PHP macro button on spreadsheet sheet + workflow library | Nothing extra |

Deliver the minimal version, then *offer* — don't fold in — anything extra that would genuinely
help, the same way any Claude response offers a follow-up rather than doing unrequested work.

**Display-only vs. data-entry gate.** If the request doesn't already say or clearly imply which,
ask before picking components: *"Should this report just display numbers, or does it also need to
let users type in values (planning/input)?"* This determines whether `widget` is even a candidate —
its only confirmed data path is inbound (see `references/widgets.md`); it cannot write back to a
cube. Get this wrong and the fix isn't a tweak, it's rebuilding that region with a different
mechanism entirely.

**Canvas is a composition layer, not a default wrapper.** Reach for Canvas when there are 2+ pieces
to bring together or the user explicitly asked for a dashboard/landing page — not for a single plain
table. This is grounded in Jedox's own documentation, not just an internal preference: a single-sheet
Report is a complete, normal deliverable on its own in Jedox (no sheet selector even shows when
there's only one sheet), while Canvas's stated purpose throughout Jedox's docs is combining content
and responsiveness. See `references/canvas.md` for the fuller reasoning.

**When Canvas *is* the right call, prefer the hub pattern:** content-producing sheets (a report
table, a DynaRange, a chart's source block, a widget's data) each live on their own sheet, built
however each needs to be; one Canvas sheet is the single presentation surface — a Label, comboboxes
in **variable mode**, and `frame`/`dchart`/`widget`/KPI cells pulling in each piece. Default the
comboboxes to variable mode with a bare `=@Var` cell on each content sheet (workbook-global, no
bridge needed) rather than the named-range bridge — see `references/formulas-and-pov.md`.

**Single-workbook constraint:** everything this skill builds is one self-contained `.wss`. Jedox's
own Canvas can reference components from a genuinely separate `.wss` file (a "bundle" export), but
this skill has no mechanism to produce that. If a request seems to need pulling in an existing,
separate `.wss` the user already has, say so as a real limitation rather than attempting it.

## What to build — selection guide

| The user wants… | Build | Read | Closest skeleton (original names, not shipped) |
|---|---|---|---|
| A cube report with fixed rows/columns | `DATAC`/`ESELECT` grid (+ optional Paste View) | `formulas-and-pov.md`, `paste-view.md` | `multi-kpi-pasteview-dynarange-chart.wss` |
| Rows/columns that expand & drill | **DynaRange** report | `dynaranges.md` | `pov-comboboxes-dynarange-chart.wss` or `full-hub-canvas-widget-frame-kpi-dynarange-chart.wss` |
| A 2D grid (dimension on rows *and* columns) | 2D crossing DynaRange | `dynaranges.md` | `pov-comboboxes-dynarange-chart.wss` |
| Filter dropdowns on a report | POV comboboxes (bare `=@Var` cell by default) | `formulas-and-pov.md` | `full-hub-canvas-widget-frame-kpi-dynarange-chart.wss` |
| Write-back / planning input | DynaRange or plain `DATAC`-bound cell — never `widget` | `dynaranges.md`, `formulas-and-pov.md` | `pov-comboboxes-dynarange-chart.wss` |
| A dashboard combining 2+ pieces | **Canvas** hub | `canvas.md`, `canvas-components.md` | `full-hub-canvas-widget-frame-kpi-dynarange-chart.wss` |
| A KPI value card driven by dropdowns | Canvas **KPI** + comboboxes (variable mode) | `canvas-components.md` | `canvas-combobox-kpi.wss` |
| A chart | **`dchart`** (direct or framed) | `canvas-components.md` | `pov-comboboxes-dynarange-chart.wss` (columns), `multi-kpi-pasteview-dynarange-chart.wss` (area), or the full-hub file (direct reference, no frame) |
| A bespoke custom-designed visual, **read-only** | **`widget`** (custom HTML/JS) | `widgets.md` | `html-widget-live-refresh.wss` |
| Colors / number formats / total lines | Styling | `styling.md` | — |
| Submit/workflow button | PHP macro button on spreadsheet sheet, exposed via frame in canvas | `macros-and-workflow.md` (below) | — |

Most non-trivial requests combine several of these — but only the ones the request actually named or
clearly implied (see "Scope discipline" above). Build the underlying report(s) first, confirm each
validates, then compose on a Canvas only if step 1 called for that.

## Critical rules that prevent broken files

These are mistakes that actually happened during development. Internalize them.

- **Cube dimension order is law.** `PALO.DATAC(conn, cube, PALO.EL(...), ...)` lists one `PALO.EL`
  per dimension in the cube's dimension order (from `jedox_get_cubes`).
- **Escaping inside `<vt_string>`:** JSON/formula blobs use literal `"`. Only `&` needs escaping (as
  `&amp;`), mainly in property-key attributes. **ViewXML** is HTML-escaped (`&lt;`, `&gt;`) and
  **must include its own `<?xml ...?>` declaration** before `<view>`, escaped along with everything
  else — omitting it makes the component hang on a loading state forever instead of erroring.
- **The workbook-level `embeddedObjectWorkbook.xml`'s `<variables>` block is required** for any
  `@Variable` in use, or the variable is unresolved on load and the dependent component hangs.
- **Variable wrapper tag in `<variables>`:** use `<value>` (not `<vt_value>`) as the inner wrapper:
  `<variable key="varFoo"><value><vt_string>...</vt_string></value></variable>`. Using `<vt_value>`
  causes "Unable to load workbook" at load time.
- **DynaRange direction:** `dir:0` = vertical, `dir:1` = horizontal. No `dir:2`.
- **DynaRange account/row subsets:** a **plain** `PALO.SUBSET` with `indent:true`, drilling from the
  hierarchy root — not an explicit element list.
- **Prefer bare `=@Var` cells over the named-range bridge** for wiring a combobox to a report —
  workbook-global, no `localSheetId` scoping, no `=Canvas1!Name` bridge needed. Reserve named-range
  mode for when a literal Excel named range is specifically wanted.
- **Merged cells are not allowed inside DynaRanges or overlapping frames.**
- **`dchart`'s `props` JSON is deeply nested** — nearly every section wraps in a `General` (and
  often `Font`/`Border`/`Fill`) sub-object, and `Axes.Horizontal`/`Vertical` are **arrays**. A flatter
  guessed shape causes Jedox's own "Select source data" dialog to hang on save. Set `props:{}` and
  let Jedox populate it via its own UI when a genuinely new chart config isn't already covered.
- **`widget` is display-only.** Never propose it for write-back/data-entry — see the gate above.
- **A `widget` can't watch a cross-sheet range directly** — mirror the source range locally on the
  widget's own sheet first (`references/widgets.md`).
- **Canvas is for composing 2+ pieces or an explicit dashboard ask** — not a default wrapper.
- **Native canvas `Chart` (distinct from `dchart`) still cannot bind combobox variables** and has no
  captured real sample at all. Use `dchart` (direct-referenced or framed) instead.
- **styles.xml `<xf>` entries with child elements** (`<alignment>`, `<protection>`) must use
  explicit `</xf>` closing tags — never self-closing `<xf .../>`. Never use regex to reconstruct
  cellXfs entries; always use exact literal string replacement.
- **Never rename a `.wss` file** — the title/subtitle resolve via `CELL("filename")` and go
  `#VALUE!` if the filename changes.
- **sharedStrings `count=` must be recomputed** after any edit — a wrong count crashes load with
  error 104. Count all `<c t="s">` cells across all sheets; never hand-increment.

## PHP Macros — confirmed patterns

### Where macros live

Macros are stored as a `macromdl` worksheet element in `embeddedObjectWorkbook.xml`:

```xml
<worksheet_element><wse_properties>
  <wse_property key="name"><vt_value><vt_string>Module1</vt_string></vt_value></wse_property>
  <wse_property key="type?ro"><vt_value><vt_string>macromdl</vt_string></vt_value></wse_property>
  <wse_property key="src"><vt_value><vt_string>ESCAPED_PHP_SOURCE</vt_string></vt_value></wse_property>
  <wse_property key="funclist"><vt_value><vt_string>["fn1","fn2"]</vt_string></vt_value></wse_property>
</wse_properties></worksheet_element>
```

The PHP source must be XML-escaped (`&amp;`, `&lt;`, `&gt;`). The `funclist` is a JSON array of
all function names (also XML-escaped).

### Button placement — CRITICAL

**Canvas-local buttons cannot execute PHP macros.** Only buttons placed on a **spreadsheet sheet**
(with an `lctn` cell reference) can trigger macros. Pattern confirmed from reference files:

> **Round J (2026-12-03), to settle on the next import:** Jedox professional-services set holds BOTH forms -
> What-if Studio's macro buttons sit on the sheet `Tabelle1` (with `lctn`, shown in a frame), Workforce Plan's and Salary
> Review's pager buttons (`{"click":"Module1.pg_next"}`) are canvas-local cells. The compiler's panel `"macro"` buttons
> are canvas-local (the card header, `canvas-grid.md` *Round J opt-ins*); their running is unproven until the import.

1. Add the Button element to `embeddedObjectsheet2.xml` (the spreadsheet sheet), not sheet1 (canvas):
```xml
<worksheet_element><wse_properties>
  <wse_property key="zindex"><vt_value><vt_number>70</vt_number></vt_value></wse_property>
  <wse_property key="size"><vt_value><vt_string>[150,30]</vt_string></vt_value></wse_property>
  <wse_property key="display"><vt_value><vt_bool>true</vt_bool></vt_value></wse_property>
  <wse_property key="macros"><vt_value><vt_string>{"click":"Module1._submit_Click"}</vt_string></vt_value></wse_property>
  <wse_property key="formel_name"><vt_value><vt_string>btnSubmit</vt_string></vt_value></wse_property>
  <wse_property key="lctn?=f&amp;f:d&amp;f:f=7"><vt_value><vt_string>=$B$7:$D$8</vt_string></vt_value></wse_property>
  <wse_property key="locked"><vt_value><vt_bool>false</vt_bool></vt_value></wse_property>
  <wse_property key="ui"><vt_value><vt_string>default</vt_string></vt_value></wse_property>
  <wse_property key="data"><vt_value><vt_string>{"qtip":"Save and close","label":"Submit","label_visible":true}</vt_string></vt_value></wse_property>
  <wse_property key="formel_type?ro"><vt_value><vt_string>Button</vt_string></vt_value></wse_property>
  <wse_property key="type?ro"><vt_value><vt_string>formel</vt_string></vt_value></wse_property>
  <wse_property key="style"><vt_value><vt_string>{"bgColor":{"normal":"#057ACE","hover":"#094E8A","press":"#212836"},"borderColor":"#057ACE","borderWidth":1,"borderRadius":3,"font":{"size":11,"color":"#FFFFFF","family":"Segoe UI,sans-serif","style":"normal","weight":"bold","decoration":"none"}}</vt_string></vt_value></wse_property>
</wse_properties></worksheet_element>
```

2. To expose the button region in the canvas, **extend the existing Frame element's `lctn` upward**
   to include the button rows — do NOT create a separate Frame2 in a new canvas row (that won't
   render). For example if the button is at `$B$7:$D$8` and the data frame covers `$A$9:$R$13`,
   extend Frame1 to `$A$7:$R$13` and increase its `size` height accordingly (+~20px per extra row).
   Update the canvas Frame1 cell `height` to match.

3. A `Frame` element on the spreadsheet sheet uses `frame_name` (not `formel_name`) and has no
   `type?ro=formel`:
```xml
<worksheet_element><wse_properties>
  <wse_property key="frame_name"><vt_value><vt_string>Frame1</vt_string></vt_value></wse_property>
  <wse_property key="data"><vt_value><vt_string>{"label":"Frame1","qtip":""}</vt_string></vt_value></wse_property>
  <wse_property key="lctn?=f&amp;f:d&amp;f:f=7"><vt_value><vt_string>=$A$7:$R$13</vt_string></vt_value></wse_property>
  <wse_property key="locked"><vt_value><vt_bool>false</vt_bool></vt_value></wse_property>
  <wse_property key="style"><vt_value><vt_string>{}</vt_string></vt_value></wse_property>
  <wse_property key="type?ro"><vt_value><vt_string>frame</vt_string></vt_value></wse_property>
  <wse_property key="zindex"><vt_value><vt_number>51</vt_number></vt_value></wse_property>
  <wse_property key="pos_offsets"><vt_value><vt_string>[0,0,0,2]</vt_string></vt_value></wse_property>
  <wse_property key="size"><vt_value><vt_string>[1780,126]</vt_string></vt_value></wse_property>
</wse_properties></worksheet_element>
```

4. The canvas grid cell for a frame uses `kind="frame"`, `sheet="<SheetName>"`, `name="Frame1"`:
```json
{"type":"cell","kind":"frame","name":"Frame1","sheet":"FTE_Planning",
 "id":"FTE_Planning-frame-Frame1-0","width":1780,"height":560,
 "bgcolor":"transparent","padding":0,"radius":"0px 0px 0px 0px",
 "maxWidth":"unset","maxHeight":"unset","_padding":0}
```

### Confirmed macro API calls

- `close_workbook` — closes the workbook. **Do not use** `activeworkbook->save` or
  `activeworkbook->close` — those methods do not exist and throw fatal PHP errors.
- `__recalc` — recalculates the workbook.
- `__msgbox($msg, $title, $type)` — shows a message box.
- `__hyperlink($url, ...)` — navigates to a URL or sheet.
- `retrieve_variable('varName')` — reads a workbook variable.
- `define_variable('varName', $value)` — sets a workbook variable.
- `activeworkbook->names->item('rangeName')->value` — reads a named range value.
- `activeworkbook->names->item('rangeName')->refers_to` — reads the cell reference a named range points to.
- `activesheet->range('A1')->value = $val` — writes to a cell.
- `activeworkbook->worksheets('SheetName')->range('A1')->value = $val` — writes to a cell on a named sheet.
- `getFormElementSelection('elementName')` — reads the current selection of a form element.
- **`worksheet->protection->enabled`** — **does NOT exist** in Jedox macro API. Throws
  "Couldn't find implementation for method worksheet::protection". Use conditional formats instead.

### setRange helper (confirmed pattern)

```php
function setRange($rangeName, $newValue, $workbook = null) {
    if ($workbook == null) $workbook = activeworkbook;
    $rangeReference      = $workbook->names->item($rangeName)->refers_to;
    $rangeReferenceParts = explode("!", $rangeReference);
    $worksheetname       = str_replace("=", "", $rangeReferenceParts[0]);
    $cellReference       = str_replace("$", "", $rangeReferenceParts[1]);
    $workbook->worksheets($worksheetname)->range($cellReference)->value = $newValue;
}
```

## Workflow integration — confirmed patterns

### Overview

Jedox workflow is driven by the `workflow` PHP library (`require library('workflow')`). The key
concepts are:

- **task** — the workflow process instance, e.g. `"HR Budget 2026"`. Task names are configured in
  Jedox's workflow admin; read them from the user or the `_WF Task` cube — never invent them.
- **step** — the step dimension (e.g. legal entity `"11"`). The step dimension is configured per
  workflow — ask the user if unknown.
- **activity** — the current state within a step, e.g. `"Entry"`, `"Review"`, `"Approved"`.

### Confirmed workflow API calls

```php
require library('workflow');

// Get current activity for a task/step
$activity = workflow_get_current_activity($db, $task, $step);

// Get available next activities from the current activity
$nextActivities = workflow_next_activities($db, $task, $step, $currentActivity);
// Returns an array; $nextActivities[0] is the first/default transition

// Advance the workflow to the next activity
workflow_proceed_activity($db, $task, $step, $nextActivity, $comment);

// Check if the current step is in a read-write (editable) state for current user
$isRW = workflow_activity_is_readwrite($db, $task, $step);
// Returns true/false — use this to drive conditional formatting

// Check if active at all
$isActive = workflow_activity_is_active($db, $task, $step);

// Other wrappers (all take $db, $task args):
workflow_start_task($db, $task);       // Start a task — ONLY call if the task is not yet started.
                                        // workflow_start_task($db, $task) passes NULL as the step
                                        // internally; if the workflow has a step dimension defined,
                                        // this CRASHES with "Task X has no step dimension defined".
                                        // In most cases the task is already configured in Jedox —
                                        // do NOT call workflow_start_task from a submit button.
workflow_disable_task($db, $task);
workflow_suspend_task($db, $task);
workflow_initialize_task($db, $task);
workflow_root_step($db, $task);
workflow_assignment_level_step($db, $task, $step);
workflow_last_event($db, $task, $step);
workflow_activity_assignements($db, $task, $step, $activity);
workflow_history($db, $task, $step, $measure, $event);
```

### Submit button — confirmed pattern

The `$db` value comes from the `rngDB` named range (the connection string cell on the Parameter
sheet). Task and step come from POV variables. **Never concatenate POV variables into a multi-part
task key** — the task name is exactly as configured in Jedox's workflow admin (e.g. `"HR Budget
2026"`, not `"Budget 2026/11/All Cost Centers"`).

```php
function _submit_Click {
    $awb  = activeworkbook;
    $db   = $awb->names->item('rngDB')->value;
    $task = 'HR ' . retrieve_variable('varVersion');  // prefix matches WF task naming convention
    $step = retrieve_variable('varLegalEntity');       // step dimension

    $currentActivity = workflow_get_current_activity($db, $task, $step);

    if ($currentActivity == '' || $currentActivity instanceof variant_error) {
        return __msgbox('Workflow not active for "' . $task . '" / "' . $step . '".', 'Submit', 'Warning');
    }

    $nextActivities = workflow_next_activities($db, $task, $step, $currentActivity);

    if (!is_array($nextActivities) || count($nextActivities) == 0) {
        return __msgbox('No further transition available. Current status: "' . $currentActivity . '".', 'Submit', 'Info');
    }

    workflow_proceed_activity($db, $task, $step, $nextActivities[0], '');
    _updateProtection;   // re-apply conditional format state
}
```

### Conditional format–based cell locking (replaces sheet protection)

Since `worksheet->protection->enabled` does not exist in the Jedox macro API, use a status cell +
conditional format to visually lock editable cells after submit:

1. **Add a status cell** on the Parameter sheet (e.g. `C4`, named `rngWFStatus`, default=1).
2. **Add a `dxf`** in `styles.xml` with grey fill (index = existing dxf count, 0-based):
```xml
<dxf>
  <fill><patternFill patternType="solid">
    <fgColor rgb="FFE8E8E8" tint="0"/>
  </patternFill></fill>
</dxf>
```
3. **Add `<conditionalFormatting>`** to `sheet2.xml` covering the editable ranges, using a
   `cellIs equal` rule referencing the status cell:
```xml
<conditionalFormatting sqref="E10:E1048576 G10:R1048576">
  <cfRule dxfId="1" operator="equal" priority="1" stopIfTrue="false" type="cellIs">
    <formula>Parameter!$C$4</formula>
    <formula>0</formula>
  </cfRule>
</conditionalFormatting>
```
4. **`_updateProtection` macro** writes 1 (editable) or 0 (locked) to `rngWFStatus` based on
   `workflow_activity_is_readwrite`. Call it from `__open` and after submit:
```php
function _updateProtection {
    $awb  = activeworkbook;
    $db   = $awb->names->item('rngDB')->value;
    $task = 'HR ' . retrieve_variable('varVersion');
    $step = retrieve_variable('varLegalEntity');
    $isReadWrite = workflow_activity_is_readwrite($db, $task, $step);
    setRange('rngWFStatus', $isReadWrite ? 1 : 0);
    return __recalc;
}
```

## Reference files

Open only what the task needs (progressive disclosure):

- `MEMORY.md` (skill root) — confirmed learnings/corrections; **read first**, commit-gated.
- `assets/skeletons/README.md` — inventory of the six bundled working `.wss` files, and the
  guardrail on what never to copy literally.
- `references/wss-format.md` — package anatomy, escaping rules (incl. the ViewXML declaration
  requirement), the workbook `<variables>` cache, deterministic re-zip.
- `references/formulas-and-pov.md` — `DATAC`/`ESELECT`, connection/cube anchors, cube-order
  coordinates, POV comboboxes, the three combobox-to-variable wiring patterns (ViewXML, bare cell,
  inside a formula argument) and when to use each.
- `references/dynaranges.md` — `hbdata` schema, all DynaRange shapes, variable-filtered subsets, the
  write-back-vs-display-only note.
- `references/paste-view.md` — ViewXML structure, the `paloview` element's other properties.
- `references/canvas.md` — `conf`/`grid` flexbox tree, Stacks, frames, when to use Canvas at all,
  the single-workbook constraint.
- `references/canvas-components.md` — Label, ComboBox, KPI, `dchart` (both surfacing methods), a
  component-selection table, the still-uncaptured native `Chart`.
- `references/widgets.md` — the custom HTML `widget`: schema, the `__exec(params)` callback
  contract, the three-hop data relay, when (not) to use it.
- `references/styling.md` — `styles.xml`, number formats, palette, hidden anchors.

## Memory & learnings (commit-gated)

`MEMORY.md` (skill root) is the running log of confirmed, user-approved learnings. Read it at the
start of a task (step 0). It is **append-mostly** and **must not be modified on your own initiative.**

- **During a session, do not write to memory.** Hold new discoveries as a *proposed learning* and
  surface them to the user at a natural point ("I found X; want me to commit it to the skill's
  memory?"). Never silently edit `MEMORY.md`.
- **Commit only on an explicit request** ("commit this to memory", "save that learning"). When the
  user commits: append a dated entry at the top of "Confirmed learnings" — exact serialization/rule/
  correction, and whether it was render-confirmed or only observed. Don't delete/rewrite existing
  entries unless asked.
  - **A real, working `.wss` file is worth more than a written description of one.** When a session
    produces or receives a new real file demonstrating a pattern not yet in `assets/skeletons/`,
    propose adding it there (with an inventory line in that folder's README) alongside the memory commit.
  - **On Claude.ai / Cowork the installed skill is read-only at runtime** — a `.skill` file is a ZIP;
    "commit" means regenerating the package and handing it back for **re-upload** (same skill name →
    updates in place). If the skill's files aren't in the session, output the exact `MEMORY.md` entry
    text and tell the user to add it manually.
  - **In Claude Code / any filesystem install**, write the updated `MEMORY.md` directly into the
    skill folder.
- If asked to review or prune memory, propose changes and let the user approve them.

## Capability status (be honest with the user)

- **Confirmed (built-and-rendered, or cross-checked against 2+ independently captured real files):**
  static grids, `DATAC`/`ESELECT`, styling, POV comboboxes (bare-cell, named-range-bridge, and
  in-formula-argument variable usage), all DynaRanges (incl. variable-filtered subsets), canvas +
  frames, Stack layout, ComboBox (both binding modes), KPI cards (single & multi-combobox, with/
  without comparisons), native Label, **`dchart` (both frame-wrapped and direct-referenced) including
  its full `chartProps` schema**, **`frame` wrapping a plain DynaRange/table (not just a chart)**,
  **the custom HTML `widget` and its `__exec(params)` callback**, **the full canvas-hub composition**
  (all of the above coexisting on one canvas), multi-sheet assembly, the workbook `<variables>` cache,
  the ViewXML XML-declaration requirement, **PHP macros on spreadsheet buttons**, **workflow
  integration (`workflow_get_current_activity`, `workflow_next_activities`,
  `workflow_proceed_activity`, `workflow_activity_is_readwrite`)**, **conditional format–based cell
  locking driven by a macro-written status cell**.
- **Open questions (captured once, not fully understood — flag when used):** the `paloview`
  element's hashed `cube` property (confirmed to vary per view, derivation unknown); the `clpb` key
  (better-supported hypothesis: marks a duplicated element, not confirmed functionally); whether a
  missing `<definedName>` for a variable-mode combobox ever matters; the advanced
  `PALO.DFILTER(PALO.SUBCUBE(...))` DynaRange pattern; exact workflow task name convention (prefix
  varies per customer — always ask the user to confirm the exact WF task name).
- **Out of scope (not reverse-engineered, no real sample captured):** native canvas `Chart` (distinct
  from `dchart` — grid-cell `chartProps` with `pivotInfo`), a genuine native Dynatable (distinct from
  a DynaRange-in-frame), the `hchart` variant, `LOCALIZE`/translation cubes, advanced layout
  (nested Groups, scroll regions), cross-`.wss` bundle export,
  `worksheet->protection->enabled` (does not exist — use conditional formats instead).
- **Corrected (2026-11-29):** visibility expressions are NOT out of scope - they are in
  real files. A canvas component carries one `visibility_<uid>` property per condition, holding a
  formula: the Overview_Dashboard skeleton switches its KPI rows with `=@varKPI="Finance"`,
  `="Sales"`, `="Opex"` and shows its filter row with `=@varShowFilter` (39 such keys across the
  shipped skeletons); the compiler's E3 view switch writes the same keys. What is still unknown is
  the "Keep space" option of a hidden component: it appears in none of the 14 shipped files - capture
  one saved in Designer before building on it.

When you use anything outside "Confirmed," say so and suggest the user open the result in Jedox to
verify it renders. If it doesn't render, ask if they can fix it in Jedox's UI and re-export — that's
how every "Confirmed" entry above got there in the first place.

