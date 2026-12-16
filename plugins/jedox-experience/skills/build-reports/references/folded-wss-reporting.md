# Folded reference: jedox-wss-reporting (serialization reference)

> **Provenance.** Folded on 2026-11-07 from the `jedox-wss-reporting` skill, which is being retired. These are the format and serialization sections (its old sections 5–11), which no other file in this package carries: package parts, escaping, `localSheetId`, formula XML, ESELECT, combobox elements and binding modes, the `Canvas!Name` bridge, DynaRange `hb` / `hbdata` and subset patterns, Paste View ViewXML, the canvas grid and Stack schema, frames, native component element shapes, KPI ViewXML parameterisation, dcharts, the dchart-in-frame workaround, the native Chart `chartProps`, and styles.xml.
>
> **What wins.** SKILL.md wins on conflict. Its workflow, selection guide, critical rules and capability status are in `wss-format-guide.md` and are not repeated here. Its colour palette is dropped in favour of SKILL.md *Design tokens*. Retired MCP tool names were mapped to the current ones. Its embedded `validate_wss.py` checks are now part of `scripts/wss_validate.py`.
>
> **Check the file in front of you.** Values captured from sample files, such as gaps, fonts and ids, are examples. Read the actual skeleton with `scripts/wss_inspect.py --dump` before relying on one.

## WSS package format

A `.wss` is a ZIP (OOXML package). Rename to `.xlsx` and it opens as a normal workbook; the Jedox
behaviour lives in extra "embedded object" parts linked via the OOXML `oleObject` relationship.

### Parts of the package

```
[Content_Types].xml            # declares content types; needs one Override per worksheet
_rels/.rels                    # root relationships
docProps/{core,app,custom}.xml # metadata (reuse verbatim from skeleton)
xl/workbook.xml                # sheet list, bookViews, definedNames (named ranges)
xl/_rels/workbook.xml.rels     # rId -> sheetN.xml / styles.xml / sharedStrings.xml / embeddedObjectWorkbook.xml
xl/styles.xml                  # cellXfs, numFmts, fonts, fills (reuse verbatim; see Styling)
xl/sharedStrings.xml           # usually empty; Jedox uses formula strings ="text" instead
xl/worksheets/sheetN.xml       # the grid for sheet N (cells, cols, merges)
xl/worksheets/_rels/sheetN.xml.rels   # rId1 -> ../embeddings/embeddedObjectsheetN.xml (the oleObject)
xl/embeddings/embeddedObjectsheetN.xml   # THE JEDOX PART for sheet N (see below)
xl/embeddings/embeddedObjectWorkbook.xml # workbook-level extended_data (reuse verbatim)
```

The **rId → part order** in `xl/_rels/workbook.xml.rels` typically runs: sheets first
(`rId1`=sheet1, `rId2`=sheet2, …), then `styles`, then `embeddedObjectWorkbook`, then
`sharedStrings`. Keep whatever a working skeleton uses; just renumber consistently if you add sheets.

The oleObject relationship type is written as `Type="http://../oleObject"` in the skeletons (an
abbreviated/opaque type string). Copy it verbatim — do not "correct" it to a full schema URL.

### The Jedox part: `embeddedObjectsheetN.xml`

This is where all Jedox objects for a sheet live:

```xml
<?xml version="1.0" encoding="UTF-8" standalone="no" ?>
<extended_data xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <worksheet_elements>
    <worksheet_element><wse_properties> ... </wse_properties></worksheet_element>
    ...
  </worksheet_elements>
  <cell_attributes/>   <!-- optional; may be omitted or empty -->
</extended_data>
```

Each `<worksheet_element>` is one object (a Paste View, combobox, DynaRange, frame, chart, KPI, or
the canvas `conf`). Its properties are `<wse_property key="...">` entries wrapping a typed value:
`<vt_string>`, `<vt_number>`, or `<vt_bool>`. The object type is in `key="type?ro"` (values:
`paloview`, `formel`, `hb`, `frame`, `dchart`, `kpi`, `conf`). The sheet links to this part **only**
through `sheetN.xml.rels` (rId1 → the embedding); there is no `<oleObjects>` tag in the sheet XML.

### Escaping rules (get these wrong and the file won't parse or won't render)

1. **Inside `<vt_string>` text**, JSON and PALO formulas use **literal `"`**. Quotes are legal in XML
   *text content* (only `<`, `>`, `&` must be escaped there). So a grid or chart-props JSON blob is
   written with normal `"..."`, not `&quot;`.
2. **`&` in a property-key attribute** must be `&amp;`. Several Jedox keys embed format flags with
   `&`, e.g. `key="lctn?=f&amp;f:d&amp;f:f=7"`, `key="trgt?=f:l&amp;f:f=1"`. Reproduce these key
   strings **verbatim** including the `?=f…`/`?ro` suffixes — they encode behaviour.
3. **ViewXML is XML-inside-XML**, so it is **HTML-escaped**: `&lt;view&gt;…&lt;/view&gt;`. This
   applies to the `dfnt` property of a Paste View and to a KPI's `prim_viewxml`/`comN_viewxml`.
   Inside that escaped ViewXML, attribute quotes stay literal (`id="1"`), only the tag brackets are
   escaped. When editing ViewXML, operate on the escaped form or unescape → edit → re-escape.
4. **JSON string values that themselves contain quotes** (e.g. a chart's `ss_func` embedded in
   `hbdata`) use JSON escaping `\"` *within* the JSON, which then sits as literal text in the
   `<vt_string>`. Build the JSON with a real JSON serializer so this is handled correctly.

### Multi-sheet assembly and `localSheetId`

Adding a sheet (e.g. a Canvas in front of a report) means: add a `<sheet>` to `workbook.xml`, a
`Relationship` to `workbook.xml.rels`, an Override to `[Content_Types].xml`, a `sheetN.xml` +
`sheetN.xml.rels` + `embeddedObjectsheetN.xml`, and renumber rIds/sheetIds consistently.

**Named-range scoping matters.** A `<definedName>` with `localSheetId="K"` is scoped to the sheet at
index K (0-based, in workbook sheet order). Form-element ("Managed by form element X") named ranges
are scoped to the sheet the control lives on. If you reorder sheets, update `localSheetId` to match
the control's new index, or the control's `=NAME` reference breaks. A component on a *different*
sheet reads a scoped name via a qualified reference: `=Canvas1!MyRange` (see *Formulas, POV and comboboxes*).

### Deterministic re-zip

```python
import zipfile
parts = [ ... ]  # explicit list, skeleton parts + regenerated parts
with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for name, data_bytes in parts:
        zi = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))  # post-1980 or it errors
        zi.compress_type = zipfile.ZIP_DEFLATED
        zf.writestr(zi, data_bytes)
```

Include every part exactly once. Reuse skeleton bytes for anything you didn't regenerate.
`application/xml` is the Default content type, so `.xml` embeddings need no explicit Override; only
worksheets, styles, sharedStrings, workbook, and docProps get Overrides (copy the skeleton's set and
add one worksheet Override per extra sheet).

---

## Formulas, POV, and comboboxes

### Connection and cube anchors

Reserve two cells (conventionally in hidden column A) for the connection string and cube name, and
reference them absolutely everywhere:

- `$A$5` = connection, e.g. `="localhost/SimplePlanning"` (format is `server/database`; confirm the
  exact alias against the live instance — if wrong, changing this one cell fixes every formula).
- `$A$6` = cube, e.g. `="SP_Profit and Loss"`.

In OOXML a cell formula is stored in `<f>` **without** the leading `=`. A string literal cell is a
formula: `<f ...>"localhost/SimplePlanning"</f>`. Give `<f>` the Jedox attribute set
`aca="false" bx="false" ca="false" del1="false" del2="false" dt2D="false" dtr="false" t="normal"`.

### Data cells: `PALO.DATAC`

One `PALO.EL(dimension, element)` per cube dimension, **in the cube's dimension order** (read via
`schema_CubeListDimensions`). Example for a 7-dim cube ordered
`SP_Legal Entity, SP_Department, SP_Account, SP_Currency, SP_Version, SP_Month, SP_Measure`:

```
PALO.DATAC($A$5,$A$6,
  PALO.EL($F$5,$F$6),            # dim via (dim-name cell, element cell) pair
  PALO.EL($H$5,$H$6),
  PALO.EL("SP_Account",$B11),    # dim via (literal dim name, element cell) — used for row labels
  PALO.EL($J$5,$J$6),
  PALO.EL("SP_Version",C$10),    # element from a header cell
  PALO.EL("SP_Month",C$9),
  PALO.EL($L$5,$L$6))
```

`PALO.EL` accepts either `(dim-name cell, element cell)` or `("Literal Dim", element cell)`. Row/
column dimensions usually reference the DynaRange/header title cell (`$B11`, `C$9`) so the value
follows expansion; POV dimensions reference a fixed pill/anchor cell.

### Header and label cells: `PALO.ESELECT`

Displays a validated element name. Common forms (last arg is a mode):
`PALO.ESELECT($A$5,"<dim>","<element>",4)` for a row/column label,
`PALO.ESELECT($A$5,"<dim>","<element>",2)` for a POV selector,
`PALO.ESELECT($A$5,"Month","2026-01",6)` for a column header.

### POV anchors layout

Put dimension **names** in a hidden anchor row (e.g. row 5: `F5="SP_Legal Entity"`, `H5="SP_Department"`,
`J5="SP_Currency"`, `L5="SP_Month"`, `N5="SP_Measure"`) and the selected **values** in the row below
(row 6, via `PALO.ESELECT` or a combobox pill). `PALO.DATAC` then reads `PALO.EL($F$5,$F$6)` etc.

### POV comboboxes (worksheet dropdowns)

A combobox is three linked pieces:

1. A workbook `<definedName>` (the named range it writes to):
   ```xml
   <definedName comment="Managed by form element LE" function="false" hidden="false"
     localSheetId="0" name="LE" publishToServer="false" vbProcedure="false"
     workbookParameter="false" xlm="false">"Total Teracloud"</definedName>
   ```
2. A **pill cell** whose formula is `=LE` (reads the named range). `PALO.DATAC` reads the pill cell.
3. A `formel` worksheet element:
   ```xml
   <worksheet_element><wse_properties>
     <wse_property key="zindex"><vt_value><vt_number>50</vt_number></vt_value></wse_property>
     <wse_property key="size"><vt_value><vt_string>[150,22]</vt_string></vt_value></wse_property>
     <wse_property key="display"><vt_value><vt_bool>true</vt_bool></vt_value></wse_property>
     <wse_property key="macros"><vt_value><vt_string>{}</vt_string></vt_value></wse_property>
     <wse_property key="formel_name"><vt_value><vt_string>LE</vt_string></vt_value></wse_property>
     <wse_property key="lctn?=f&amp;f:d&amp;f:f=7"><vt_value><vt_string>=$F$6:$F$6</vt_string></vt_value></wse_property>
     <wse_property key="_gendata"><vt_value><vt_string>{GENDATA}</vt_string></vt_value></wse_property>
     <wse_property key="pos_offsets"><vt_value><vt_string>[21,3]</vt_string></vt_value></wse_property>
     <wse_property key="locked"><vt_value><vt_bool>false</vt_bool></vt_value></wse_property>
     <wse_property key="ui"><vt_value><vt_string>default</vt_string></vt_value></wse_property>
     <wse_property key="data"><vt_value><vt_string>{DATA}</vt_string></vt_value></wse_property>
     <wse_property key="formel_type?ro"><vt_value><vt_string>ComboBox</vt_string></vt_value></wse_property>
     <wse_property key="trgt?=f:l&amp;f:f=1"><vt_value><vt_string>=LE</vt_string></vt_value></wse_property>
     <wse_property key="dsrc?=f"><vt_value><vt_string>=PALO.SUBSET("localhost/DB","SP_Legal Entity",1,,,,,,,PALO.SORT(1,0,,0,,0,1,,))</vt_string></vt_value></wse_property>
     <wse_property key="type?ro"><vt_value><vt_string>formel</vt_string></vt_value></wse_property>
     <wse_property key="style"><vt_value><vt_string>{}</vt_string></vt_value></wse_property>
   </wse_properties></worksheet_element>
   ```
   - `_gendata`: `[["localhost","DB","<dim>","",0,[false]],{"subset":{"sorting":["1;0;;0;;0;1;;"],"basic":[],"structural":[],"text":[],"field":[],"data":[],"dimension":"<dim>","indent":1,"alias1":null,"alias2":null}},0]`
   - `data`: `{"srctype":"none","trange":"","tnamedrange":"LE","tvar":"","selval":"<default>","selpath":"/root/<default>","showalias":true,"haslargesrc":false,"qtip":"","label_pos":"left","label_visible":false,"label":"Please select"}`
   - `lctn` is the anchor cell the control floats on; `trgt`/`tnamedrange` is the named range it writes.

Reproduce the special key strings (`lctn?=f&amp;f:d&amp;f:f=7`, `trgt?=f:l&amp;f:f=1`, `dsrc?=f`,
`formel_type?ro`, `type?ro`) verbatim.

### Combobox binding modes (important for canvas)

A combobox can write to **either**:
- a **named range** — `data.tnamedrange:"NAME"`, `data.tvar:""`, `trgt:=NAME`. Read by **worksheet
  cell formulas** (`=NAME`, or `=Canvas1!NAME` from another sheet). Use this to drive `DATAC`/report
  cells and the dchart workaround.
- a **variable** — `data.tvar:"VarName"`, `data.tnamedrange:""`, `trgt:=@VarName`. Read by **ViewXML**
  components (KPI `<var name="@VarName"/>` + `<basic>$"@VarName";3</basic>`). Use this to drive KPIs.

### The `Canvas!Name` bridge

Named ranges are sheet-scoped (`localSheetId`). To let a **report on another sheet** read a value a
**canvas combobox** wrote, add a bridge cell on the report sheet: `A3 = Canvas1!SelDept`. Then report
formulas reference `$A$3` (`PALO.EL("SP_Department",$A$3)`). Use an **absolute** bridge reference
(`$A$3`) if the reading cell sits inside a DynaRange, so cloning doesn't shift it.

---

## DynaRanges (dynamic rows/columns)

A DynaRange is a template strip Jedox **clones** at runtime — one copy per element in a subset,
like an array that grows/shrinks with the data. It expands/collapses on drill.

### The `hb` worksheet element

```xml
<worksheet_element><wse_properties>
  <wse_property key="hbdata"><vt_value><vt_string>{HBDATA}</vt_string></vt_value></wse_property>
  <wse_property key="_gendata"><vt_value><vt_string>{GENDATA}</vt_string></vt_value></wse_property>
  <wse_property key="type?ro"><vt_value><vt_string>hb</vt_string></vt_value></wse_property>
  <wse_property key="lctn?=f&amp;f:d&amp;f:f=7"><vt_value><vt_string>=$C$9:$C$11</vt_string></vt_value></wse_property>
  <wse_property key="pos_offsets"><vt_value><vt_string>[0,0,0,0]</vt_string></vt_value></wse_property>
  <wse_property key="id"><vt_value><vt_string>DynaRange1</vt_string></vt_value></wse_property>
</wse_properties></worksheet_element>
```

`hbdata` (a JSON object):
```json
{"dir":1,"drill":true,"level":2,"border":"1px none #000000","indent":false,
 "name":"DynaRange","alias":false,"order":true,
 "ss_func":"=PALO.SUBSET(\"localhost/DB\",\"SP_Month\",1,,PALO.HFILTER(\"2020\",0,false,,,,,,,),,,,,PALO.SORT(1,0,,0,,0,1,,))",
 "_preview_val":"2020","src":[3,9,3,11],"dcell":[0,0]}
```
- **`dir`**: `0` = vertical (expands **down** rows). `1` = horizontal (expands **across** columns).
  There is no `dir:2`.
- `level` = initial drill depth; `drill:true` lets the user expand/collapse. Under a year root, level 2 shows the
  year's children: its months on Year › Month, its **quarters** on Year › Quarter › Month (level 3 opens the months).
- `indent:true` for hierarchical dimensions (accounts) so the tree indents; `false` for flat.
- `ss_func` = the subset (the list of elements). Quotes are JSON-escaped `\"` inside `hbdata`
  (build with a JSON serializer). See subset patterns below.
- `_preview_val` = the top/first element shown in the designer (usually the subset's root).
- `src` = the template strip as `[col1,row1,col2,row2]` (1-based; A=1,B=2,C=3…).
- `dcell` = `[0,0]` (mirror this working default).

`_gendata` mirrors the combobox shape:
`[["localhost","DB","<dim>","",0,[false]],{"subset":{"sorting":["1;0;;0;;0;1;;"],"basic":[],
"structural":[<optional>],"text":[],"field":[],"data":[],"dimension":"<dim>","indent":1,
"alias1":null,"alias2":null}},0]`. For an HFILTER-from-root subset, `structural` holds one entry
`"<root>;0;false;;;;;;;"`; for a plain whole-dimension subset it is `[]`.

`lctn` = the template range (same as `src` in `=$C$9:$C$11` form). `id` = `DynaRange1`,
`DynaRange2`, … (auto-numbered by creation order; also usable as a referenceable name).

### Subset (`ss_func`) patterns

- **Drill from a hierarchy root** (best for account/time trees):
  `=PALO.SUBSET("localhost/DB","<dim>",1,,PALO.HFILTER("<root>",0,false,,,,,,,),,,,,PALO.SORT(1,0,,0,,0,1,,))`
- **Whole dimension, drillable** (the corrected pattern for accounts — plain, NOT a picklist):
  `=PALO.SUBSET("localhost/DB","SP_Account",1,,,,,,,PALO.SORT(1,0,,0,,0,1,,))` with `indent:true`,
  `drill:true`, and `_preview_val` = the dimension's root (e.g. `"Net Income (after tax)"`).

- **The months of a year** (a horizontal Month DynaRange, chart categories): an HFILTER from a year returns its whole
  tree, which on Year › Quarter › Month (`yyyy` › `yyyy-Qn` › `yyyy-MM`, Models since 2026-11-17) holds the
  quarters too. For the 12 months on either shape, add the base-month TFILTER and use `drill:false`:
  `=PALO.SUBSET("localhost/DB","Month",1,,PALO.HFILTER("2026",0,true,,,,,,,),PALO.TFILTER("^\d{4}-(0[1-9]|1[0-2])$",1,TRUE),,,,PALO.SORT(1,2,,0,,0,1,,))`.
  `PALO.ECHILD(db,"Month","2026",n)` gives the n-th **quarter** there; never use it for months.
- **Quarter view** (only when the schema has `yyyy-Qn` elements): the same HFILTER without the TFILTER, `drill:true`,
  `level:3` for a drillable Year › Quarter › Month tree, or `PALO.TFILTER("^\d{4}-Q[1-4]$",1,TRUE)` for the four
  quarters as flat columns.

Get the root from `schema_DimensionListElements` (the element with no parent / the top consolidation). Do not
hard-code an explicit element list unless the user specifically wants a fixed set.

### Title cell = placeholder

The DynaRange's title cell (first cell of the template) is a **placeholder** the DynaRange fills at
runtime. Set it to `<v>0</v>` (`t="s"`). Data cells reference it (`PALO.EL("SP_Month",C$9)`), and
Jedox substitutes each element as it clones. Do **not** leave a static `ESELECT` in the title cell.

### Vertical DynaRange (dimension down rows)

- Template = **one row** spanning the label column + the data cell(s): `lctn=$B$11:$C$11`,
  `src=[2,11,3,11]`.
- `dir:0`. Set the account label cell `B11` to the `<v>0</v>` placeholder; keep `C11` = `DATAC`.
- Remove the static rows below the template (the DynaRange regenerates them).

### Horizontal DynaRange (dimension across columns)

- Template = **one column** spanning the header row through the data row: `lctn=$C$9:$C$11`,
  `src=[3,9,3,11]`. `dir:1`. Header cell `C9` = placeholder; `C11` = `DATAC`.

### 2D DynaRange (dimension on rows AND columns)

Cross a horizontal + a vertical DynaRange. Collapse the static grid to the crossing template cells:
- Horizontal (e.g. Month): `lctn=$C$9:$C$11`, `src=[3,9,3,11]`, `dir:1`.
- Vertical (e.g. Account): `lctn=$B$11:$C$11`, `src=[2,11,3,11]`, `dir:0`.
- They cross at the data cell `C11`, whose `DATAC` reads the month header `C$9` and account label
  `$B11`. Remove the static rows/columns so only the crossing template remains.

### Multi-column static block on the horizontal axis (e.g. Actual|Budget per Month)

When each expanded column element carries a **static sub-block** of columns from another dimension:
- **Header row 9:** `C9` = month placeholder; `D9` = empty.
- **Sub-header row 10:** `C10 = ESELECT(...,"SP_Version","Actual",4)`, `D10 = ESELECT(...,"Budget",4)`
  (static; they live *inside* the horizontal template so they clone per month).
- **Data row 11:** `C11 = DATAC(...version=C$10...month=C$9...)`, `D11 = DATAC(...version=D$10...month=C$9...)`.
- **Horizontal Month DR:** `lctn=$C$9:$D$11`, `src=[3,9,4,11]`, `dir:1` (a **2-column** template).
- **Vertical Account DR:** `lctn=$B$11:$D$11`, `src=[2,11,4,11]`, `dir:0` — the vertical template
  spans the label **and both** data columns, so Budget clones down per account, not just Actual.
- The two cross over the 2-cell region `C11:D11`.

Both `Actual` and `Budget` reference the block's **left** header `C$9` for the month; when the
horizontal DR clones the block +2 columns, `C$9→E$9`, `C$10→E$10`, `D$10→F$10` shift correctly.

---

## Paste View (ViewXML)

A Paste View is a `type?ro=paloview` worksheet element whose definition is a **ViewXML** document
stored HTML-escaped in the `dfnt` property. Namespace: `https://www.jedox.com/palo/ViewXML`.

Use a Paste View when the user wants a cube-bound table region with Jedox's own layout engine (as
opposed to hand-written `DATAC` cells or DynaRanges). Note: for most generated reports, `DATAC` +
DynaRanges are simpler and were the primary validated path; the ViewXML structure is documented here
mainly because the **KPI card** (see *Canvas native components*) embeds ViewXML the same way.

### Structure

```xml
<view xmlns="https://www.jedox.com/palo/ViewXML" schemaVersion="1.11">
  <cube type="0">SP_Profit and Loss</cube>
  <headers>
    <subset id="0"/> <subset id="1"/> ... <subset id="5"><aggr>SUM</aggr></subset> <subset id="6"/>
  </headers>
  <columns/>
  <rows/>
  <subsetDef id="0">
    <sorting>1;0;;0;;0;1;1;;2</sorting>
    <structural>;0;False;;;;;;;True</structural>
    <dimension id="31" default="true">SP_Legal Entity</dimension>
  </subsetDef>
  <subsetDef id="2">
    <sorting>1;4;;0;;0;1;1;;2</sorting>
    <dimension id="25" default="false">SP_Account</dimension>
    <basic>"Net Income (after tax)\Net Income (Pre-Tax)\Net Operating Income\Gross Profit\Revenue";3</basic>
  </subsetDef>
  <connection>localhost/SimplePlanning</connection>
  <pathMode>2</pathMode>
</view>
```

Key points:
- There is one `<subset id="k"/>` in `<headers>`/`<columns>`/`<rows>` per cube dimension, matched by
  a `<subsetDef id="k">`. **`<dimension id="…">` uses the live numeric dimension id** (from
  `schema_DatabaseListDimensions`) — these are database-specific, so read them; never guess.
- A dimension pinned to a **default** member: `<structural>;0;False;;;;;;;True</structural>` with
  `default="true"`.
- A dimension pinned to a **specific** member: `default="false"` + `<basic>"<path>";3</basic>`, where
  `<path>` is the backslash-separated drill path from the root (e.g. `Root\Level1\…\Target`).
- A dimension driven by a **variable** (for KPIs / parameterized views):
  `<vars><var name="@Month"/></vars>` + `<basic>$"@Month";3</basic>`, `default="false"`.
- `<connection>` and `<pathMode>` close the view.

### Editing ViewXML programmatically

Because it is HTML-escaped inside `<vt_string>`, either operate on the escaped form (e.g. replace
`&lt;subsetDef id="2"&gt;…&lt;/subsetDef&gt;` blocks) or unescape → edit as XML → re-escape. Always
re-check well-formedness after editing (the validator does this).

To convert a dimension from fixed → variable-driven, replace its `<basic>"<path>";3</basic>` with
`<vars><var name="@X"/></vars><basic>$"@X";3</basic>` and set the combobox to variable-binding mode.

---

## Canvas (dashboard composition)

A Canvas is a sheet with an **empty grid** (`<sheetData/>`, zero cells) whose content lives entirely
in its embedded object as a `conf` element carrying a `grid` flexbox layout. It composes **frames**
(regions of other sheets) and **native components** (Label, ComboBox, KPI, Chart) into a responsive
layout. It is a composition layer, not a data layer — data lives on the underlying report sheets.

Convention: make the Canvas the **first** sheet (matches known-good files). The report source
sheet(s) follow.

### The `conf` element and `grid` tree

```xml
<worksheet_element><wse_properties>
  <wse_property key="type?ro"><vt_value><vt_string>conf</vt_string></vt_value></wse_property>
  <wse_property key="kind"><vt_value><vt_string>canvas</vt_string></vt_value></wse_property>
  <wse_property key="grid"><vt_value><vt_string>{GRID}</vt_string></vt_value></wse_property>
</wse_properties></worksheet_element>
```

`grid` JSON is a three-level flexbox tree: **root → Stacks (rows/columns) → Component cells.** The example below shows the format only; Pro canvases are written by `--layout` (root gap 0, every band in a white wrapper row - SKILL.md *The grid*).

```json
{"type":"root","hgap":12,"vgap":12,"padding":24,"align":"center",
 "backdropColor":"#DFE3E8","bgcolor":"#FFFFFF","wrap":true,"cells":[
  {"type":"row","cells":[ {CELL}, {CELL} ],
   "padding":12,"justify":"flex-start","vgap":12,"hgap":12,"bgcolor":"transparent",
   "uid":"<unique>","id":"r0",
   "_wrap":true,"_hgap":12,"_vgap":12,"_padding":12,"_bgcolor":"transparent"},
  {"type":"row","cells":[ {CELL} ], ... "id":"r1"}
 ],"id":""}
```

- **root**: canvas-level `padding`, `align`, `backdropColor` (outer fill), `bgcolor` (inner fill),
  `wrap`.
- **Stack** (`"type":"row"` or `"column"`): one horizontal/vertical band. Properties: `justify`,
  `padding`, `hgap`/`vgap`, `bgcolor`, `uid` (unique string), `id` (`r0`,`r1`,…), and `_`-prefixed
  shadow copies of the effective values. **Multiple cells in one Stack lay out side by side**
  (in a `row`); separate Stacks stack vertically. To put two comboboxes in one row, put both cells
  in one Stack's `cells` array.
- **Cell** (a Component): `{"type":"cell","kind":"<Kind>","width":W,"height":H,"local":true,
  "id":"<Kind>-<name>","name":"<name>","bgcolor":"","padding":"0px 0px 0px 0px"}`.

### Stack styling (full schema)

When styled in the designer, a Stack also gets: `padding` as an `"Npx Npx Npx Npx"` string,
`radius:"0px 0px 0px 0px"`, `borderTop/Right/Bottom/Left` (null or `"1px <style> <color>"`),
`backdropColor`, `stickyTop`/`stickyBottom` (pinned header/footer), and `display`. A minimal Stack
(gaps + `bgcolor` + `uid`/`id` + shadows) renders fine; add these for rounded corners, borders,
sticky rows, or a per-row background band. **Row background color = the Stack's `bgcolor`;** the
canvas backdrop = root `backdropColor`/`bgcolor`.

### Frames (surfacing a report region on the canvas)

A frame exposes a rectangular region of a **source sheet** on the canvas. Two halves:

**1. The frame object** — a `type?ro=frame` worksheet element on the **source sheet**:
```xml
<worksheet_element><wse_properties>
  <wse_property key="frame_name"><vt_value><vt_string>Frame1</vt_string></vt_value></wse_property>
  <wse_property key="data"><vt_value><vt_string>{"label":"Frame1","qtip":""}</vt_string></vt_value></wse_property>
  <wse_property key="type?ro"><vt_value><vt_string>frame</vt_string></vt_value></wse_property>
  <wse_property key="style"><vt_value><vt_string>{}</vt_string></vt_value></wse_property>
  <wse_property key="locked"><vt_value><vt_bool>false</vt_bool></vt_value></wse_property>
  <wse_property key="lctn?=f&amp;f:d&amp;f:f=7"><vt_value><vt_string>=$B$2:$N$24</vt_string></vt_value></wse_property>
  <wse_property key="zindex"><vt_value><vt_number>50</vt_number></vt_value></wse_property>
  <wse_property key="pos_offsets"><vt_value><vt_string>[0,2,0,0]</vt_string></vt_value></wse_property>
  <wse_property key="size"><vt_value><vt_string>[1200,420]</vt_string></vt_value></wse_property>
</wse_properties></worksheet_element>
```
`lctn` = the wrapped cell range; `size` = pixel dimensions.

**2. The frame cell** in the canvas `grid`, referencing it by **sheet name + frame name**:
```json
{"type":"cell","kind":"frame","name":"Frame1","sheet":"SP_PnL",
 "id":"SP_PnL-frame-Frame1-0","width":1200,"height":420,
 "bgcolor":"transparent","padding":0,"radius":"0px 0px 0px 0px",
 "maxWidth":"unset","maxHeight":"unset"}
```
The `id` is `"<sheet>-frame-<name>-<index>"`. Binding is by **name**, so renaming the source sheet
breaks it. To capture a DynaRange or Paste View on a canvas you **must** wrap it in a frame. Frames
must not overlap, and their edges must not coincide in both rows and columns at once (same rule as 2D
DynaRanges). A form element's macro only runs if it is in the same workbook as the canvas.

### Component wiring

Native components (Label/ComboBox/KPI) pair a **grid cell** with a **worksheet element**, joined by
`name`. The Chart component is grid-cell-only. See *Canvas native components* for each component's element
serialization and the combobox→KPI variable binding.

---

## Canvas native components

### The universal pattern

Every native component is a **grid cell** joined by `name` to a **worksheet element** (except the
Chart, which is grid-cell-only). The grid cell is
`{"type":"cell","kind":"<Kind>","name":"<name>","id":"<Kind>-<name>","width":W,"height":H,"local":true,...}`
and the element carries `formel_type?ro` (or its own `type?ro`), `formel_name`/`<x>_name`, `ui:"flex"`,
`display:false`, `size:[W,H]`, `pos_offsets:[0,0]`. What differs is the extra keys:

| Component | Element type | Distinguishing keys |
|---|---|---|
| Label | `formel` (`formel_type?ro=Label`) | `data{text}` + `style` (no data binding) |
| ComboBox | `formel` (`formel_type?ro=ComboBox`) | `dsrc` (PALO.SUBSET), `trgt`, `data{...}`, `_gendata` |
| KPI | `kpi` (its own `type?ro`) | `prim_viewxml` + `comN_viewxml` + `dsrc` (KPIDATA) + `data` + `style` |
| Chart | *(none — grid cell only)* | `chartProps` inside the grid cell |

### Label

Grid cell `kind:"Label"`. Element:
```
formel_type?ro=Label   type?ro=formel   formel_name=Label1
data  = {"text":"New Label "}
style = {"bgColor":"#F2F2F2","borderRadius":{"topLeft":0,...},"font":{"color":"#212B36","size":16,
         "unit":"px","family":"Inter,sans-serif" (captured; builds use Segoe UI),"style":"normal","weight":500,"decoration":"none"},
         "padding":{"top":12,"bottom":12,"left":12,"right":12},"textHorAlign":"left",
         "textVerAlign":"top","borderTop":"1px none #000000","borderRight":"1px none #000000",
         "borderBottom":"1px none #000000","borderLeft":"1px none #000000"}
ui=flex   display=false   size=[1200,46]   pos_offsets=[0,0]   locked=false
```
No `lctn`, no `dsrc`/`trgt`, no `_gendata`. *(Captured from a real file, not yet emitted-and-rendered
by this skill — flag it.)*

### ComboBox (native canvas)

Grid cell `kind:"ComboBox"`. Element is like a worksheet combobox but with **no `lctn`**, `ui:"flex"`,
`display:false`, `_gendata:[]`, and a rich `style` JSON (fonts, `pickerBgColor`, `labelWidth`,
`borderColor`, `labelAlignment`). Binding (see *Formulas, POV and comboboxes*):
- **Named range:** `data.tnamedrange:"NAME"`, `data.tvar:""`, `trgt:=NAME`. Read by worksheet cells.
- **Variable:** `data.tvar:"VarName"`, `data.tnamedrange:""`, `trgt:=@VarName`. Read by ViewXML/KPI.

`dsrc` = `=PALO.SUBSET("localhost/DB","<dim>",1,,,,,,,PALO.SORT(1,0,,0,,0,1,,))` (plain), or with a
`PALO.PICKLIST({...},3)` in the 7th arg slot for an explicit member list. `data` also has
`selval` (default) and `selpath` (`/root/…` path to the default). A workbook `<definedName>` named
after the control (`localSheetId` = the canvas sheet index) is registered too.

### KPI card

Grid cell `kind:"kpi"`, `id:"kpi-KPI1"`. Element `type?ro=kpi`, richest component:
- `kpi_name` = `KPI1`
- `data` = `{"com_count":1,"title":"Revenue","com1_lbl":""}` (title is a **static string** — it does
  not follow a variable; tell the user the heading won't change with a selection).
- `style` = card JSON (bgColor, borderRadius, per-part fonts `title/primary/comparison/indicator`,
  padding, `contentHeight`, indicator themes/thresholds, `comparisons`).
- `prim_viewxml` = full ViewXML (all dims, HTML-escaped; see *Paste View (ViewXML)*) for the **primary value**.
- `comN_viewxml` = ViewXML for each comparison value (`com1_viewxml`, `com2_viewxml`, …).
- `dsrc` = `=KPIDATA(1, PALO.VIEW.TABLEXML(conn,cube,SELF("prim_viewxml")), "#,##0",
  {PALO.VIEW.TABLEXML(conn,cube,SELF("com1_viewxml")),13,"0%"})`.
- `ui:flex`, `display:false`, `size:[310,122]`.

**Driving a KPI from a combobox (variable binding):** set the combobox to variable mode
(`tvar:"Department"` → `@Department`), and in the KPI ViewXML(s) parameterize that dimension's
subsetDef: replace its fixed `<basic>` with `<vars><var name="@Department"/></vars>` +
`<basic>$"@Department";3</basic>` and `default="false"`. Do this in **both** `prim_viewxml` and every
`comN_viewxml` (otherwise the variable is unresolved and the KPI errors). **Multiple comboboxes** can
drive one KPI — parameterize one dimension per combobox (validated with Department + Account). Keep
other dimensions fixed. `@variables` need no separate declaration; usage defines them.

### Worksheet chart `dchart` (and surfacing it on a canvas)

A `dchart` (`type?ro=dchart`) plots a **cell range** and is surfaced on a canvas as a direct `dchart` cell or via a frame. On the canvas it is drawn from its float anchor (`lctn` minus `pos_offsets`), so bind it with `wss_edit.py --chart` and size it with `--layout` (SKILL.md, *The grid*); the shape below is for reading files, not for hand edits.
```
dchart_name=DChart1   subtype=dcColumnClustered
dsrc?=f:l   = =$B$5:$C$17          # the data range it plots
lctn?=f&amp;f:d&amp;f:f=7 = =$E$5:$N$25   # float anchor
size=[699,300]   pos_offsets=[26,10,21,13]   plot_by=2 (series from columns)
has_srs_lbls=true   has_ctg_lbls=true   lbl?=f:l&amp;f:f=1&amp;v:f = =""
props = { ChartType, SourceData{Source,SourceType:"range",...}, Title, Legend, Axes{Horizontal,
          Vertical}, ChartArea, PlotArea, Series:[{General:{Name,Color},Number,Font,Labels}], version }
```
`props.SourceData.General.Source` must equal `dsrc`. One `Series` entry per data column.

### Dynamic canvas chart — the workaround

Native canvas `Chart` **cannot bind to combobox variables yet** (product limitation). To make a chart
on a canvas react to a combobox **today**, drive the chart's *data* (not its config):

1. Combobox → **named range** (`tnamedrange:"SelDept"`, `trgt:=SelDept`).
2. Bridge cell on the source sheet: `A3 = Canvas1!SelDept`.
3. `DATAC` data block using `$A$3` as that dimension's coordinate (e.g. a month × value table).
4. `dchart` with `dsrc` over that block.
5. Frame around the chart's float region, placed as a grid cell next to the combobox.

Changing the selection → named range → bridge → `DATAC` recalcs → `dchart` re-plots. Trade-off: it's
the older `dchart` look inside a frame, not the native chart styling. Add more bridge cells
(`SelAcct`, …) and widen the `DATAC` references to make more dimensions combobox-driven.

### Native canvas `Chart` (captured, not confirmed; evolving)

Grid-cell-only (`kind:"Chart"`, `id:"Chart-0"`, `name:"Chart1"`) with a `chartProps` object:
- `formattingInfo`: `chartType` (`column`/`bar`/`line`/`waterfall`…), `styles` (XAxis/YAxis/Title/
  Description), `title`, `colorPaletteId`, `fontFamily`, legend/gridline/label settings, `autoFit`.
- `pivotInfo`: a **pivot data model** (not ViewXML) — `dbId`, `cubeId`, `dbName`, `cubeName`, then
  `povs` / `rows` / `columns` / `source` arrays, each a dimension with `selectedElements` (backslash
  paths), `rootElements`, `alias`, `aggregationFunction`, `sortingMetadata`; plus `flags`, `sorting`,
  `lists`, `databaseParameter`.

It embeds internal `dbId`/`cubeId` and per-dimension root/alias metadata, so generating one needs
deeper live-schema reads than any other component, its selections are **fixed** (no variable hook
today — hence the workaround above), and the product team is still building it. If you must emit one,
regenerate the `chartProps` from a **fresh sample** exported from the target instance and flag it as
unverified.

---

## Styling

### styles.xml

Reuse the skeleton's `xl/styles.xml` verbatim and reference styles by their `cellXfs` **index** via
the cell `s="N"` attribute. To find which index does what, inspect the skeleton:
- `numFmt` `#,##0;[Red](#,##0)` (or `#,##0;[Red]`) → the standard financial number format
  (thousands separators, red negatives) used by data cells.
- Locate a data style (its `<xf>` has `applyNumberFormat="true"` and points at that `numFmt`), a
  header/label style, a title style, and a plain default (`s="0"`).

Map cells accordingly, e.g. title `s=1`, subtitle `s=3`, header `s=8`, account label `s=18`, data
`s=10` — but confirm indices against the actual skeleton, they are file-specific.

If the skeleton lacks a style you need, add an `<xf>` to `cellXfs` (and bump its `count`) plus any
new `numFmt`/`font`/`fill` it references. Prefer reusing existing styles to minimize risk.

### Colours

Use SKILL.md *Design tokens*. The palette that was here (`#03848E`, `#094E8A`, `#108043`, `#BE0611`, backdrop `#DFE3E8`) is superseded.

### Hidden anchors

Keep the connection/cube cells and dimension-name anchors out of sight: put connection in `$A$5`,
cube in `$A$6`, hide **column A**; put dimension-name anchors in a row you hide (or a row whose
labels you actually want visible). `PALO.DATAC`/`PALO.EL` still reference hidden cells fine.

### Number formats in components

- KPI cards format via their `dsrc` `KPIDATA(..., "#,##0", ...)` argument and `style.indicator.decimals`.
- dchart formats via `props` `Axes[].Number` and `Series[].Number` (`DecimalPlaces`, `HasSeparator`).

---
