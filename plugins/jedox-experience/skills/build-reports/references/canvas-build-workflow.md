# Folded reference: jedox-canvas-dashboard-build

> **Provenance.** This is the body of the `jedox-canvas-dashboard-build` skill, folded in verbatim on 2026-11-07 so that one install is enough. It covers the clone → remap-to-live-cube → verify → package workflow for Canvas .wss dashboards.
>
> **What wins.** Where this file disagrees with SKILL.md (design tokens, the database question, write approval, skeleton choice), SKILL.md wins. Where it says to take a skeleton "from the reporting skill", use this package's `assets/skeletons/`. Where it names `scripts/validate_wss.py`, use `scripts/wss_validate.py`. Its colours (`#0B2545`, `#2E5E8C`) are superseded by SKILL.md *Design tokens*.
>
> **Background only - never edit the XML by hand** . The steps below were written before the scripts existed and edit package parts directly (sharedStrings, sheet XML, re-zip). In this package every one of those changes is a script call: a new report is `scripts/wss_compile.py`, a skeleton moved to a live cube is `scripts/wss_retarget.py` (one call), any later change is `scripts/wss_edit.py`, and `scripts/wss_validate.py` / `wss_check_all.py` check the result. Read this file to understand what those scripts do, not to repeat it.

---


# Jedox Canvas Dashboard — full build walkthrough

Produce a native Jedox `.wss` (Web Spreadsheet) Canvas dashboard that imports directly into Jedox as a real, editable report. This skill covers the whole workflow end to end: clone a known-good skeleton, adapt every component to the *actual live cube*, prove the data coordinates return real values, then package and validate deterministically.

**The single most important rule:** never build the OOXML/.wss package from scratch. Always clone a validated skeleton and regenerate only the business content. Skeletons built by hand almost never import cleanly.

---

## Step 0 — Clarify before building

`.wss` dashboards can do a lot, which is a reason for restraint, not for cramming everything in. Before touching files, confirm with the user (via a question tool, not in prose):

- **Report type** — Canvas dashboard, cube report, dynamic (DynaRange) report, or input/write-back form. This skill is the Canvas path.
- **Data source** — which database and which cube. If a cube name is ambiguous (e.g. an old vs. new version), pin it down: they often have *different dimension counts and names*, and that difference is the #1 cause of dashboards that render zeros or fail to import.
- **Display-only vs. write-back** — comboboxes/KPIs/dcharts are read-only; a value the user types back into the cube needs a DynaRange or a plain `DATAC`-bound cell, never a `widget`.

Then create a task list (clone → wire → verify → package → present) and a final verification step.

---

## Step 1 — Get and extract the skeleton

You need a known-good `.wss` for the same *kind* of report. Take it from this package: the skeletons in `assets/skeletons/` (catalogue: `references/skeletons/README.md`). Do not ask the user for a skeleton. A user's own `.wss` is the base only when they ask to change that file. MCP can read the OLAP schema/data but **cannot fetch `.wss` files**, which is why the package ships them.

A `.wss` is an OOXML ZIP. Extract it to a working dir and inventory the parts:

```bash
cd /path/to/outputs && mkdir -p wss_probe && cd wss_probe
unzip -o ../SKELETON.wss >/dev/null && find . -type f | sort
```

Keep these **verbatim** — never regenerate them: `[Content_Types].xml`, every `*.rels`, `docProps/*`, `xl/styles.xml`, `xl/theme/*`. You only touch the parts that carry business content (below).

**Canvas anatomy.** The Canvas is the FIRST sheet; its grid is empty and its real content lives in the embedded object. Key parts:

- `xl/embeddings/embeddedObjectsheet1.xml` — **the canvas**: a `conf` element with a `grid` flexbox tree (root → rows/stacks → component cells) plus the worksheet elements for Label/ComboBox/KPI joined to grid cells by `name`.
- `xl/embeddings/embeddedObjectWorkbook.xml` — the **variable cache** (default values for `varMonth`, `varRegion`, etc.). Seed every `@Variable` here or KPIs hang on load.
- `xl/worksheets/sheet3.xml`, `sheet4.xml`, `sheet5.xml` … — the classic report sheets (KPIs / Tables / Charts) whose cells carry `PALO.DATAC` formulas. dcharts/frames live here on their home sheet and are *referenced* onto the canvas.
- `xl/sharedStrings.xml` — holds anchor strings like the DB connection (`localhost/DB`), cube name, and named-range labels. Read this directly to discover the skeleton's real anchors; cells are often PALO-formula-driven with no cached values, so don't rely on cell reads.

Typical sheet mapping (verify per file): Canvas=sheet1, Parameter=sheet2, Tables=sheet3, Charts=sheet4.

---

## Step 2 — Verify the live cube schema and data coordinates FIRST

This is the step that separates a working dashboard from one full of zeros. Before editing any ViewXML or `DATAC`, use the Jedox MCP tools to learn the *truth* about the cube:

1. **Dimension order.** `schema_CubeListDimensions` — `PALO.DATAC` coordinates must follow this order exactly. Record it.
2. **Root/All members per slicer dimension.** `schema_DimensionSimpleTopListElements` or `ElementListChildren` — find the real "All …" node names (e.g. `All Products`, `All Regions`). Combobox `selval`/`selpath` and fixed ViewXML pins reference these.
3. **Where the data actually lives — do a real query.** Use `reporter_GetCubeDataResponse` (or `GetTopElems`) to pull a slice and confirm it returns non-zero. **Watch out for `~` vs `All X` leaves:** in some cubes the recovered/aggregated data sits on the `All Channels`/`All Types`/… leaves, and pinning `~` reads **zero**. Query both and use whichever returns the real values. Reconcile a known total (e.g. an all-years grand total) so you *know* the coordinates are right.

4. **Pin the measure that reports read (fix pass 2026-11-17).** A cube with the adjustment layer has a measure dimension (`<Cube>_measure` in models from `build-model`, but take the name from step 1, never assume `Value Type`) holding `Input` (N), `Adjustment` (N) and `Adjusted` (C = Input + Adjustment), with Default Read = `Input`. A report wants the full figure, so every KPI ViewXML, `DATAC` read, chart source and widget feed pins `Adjusted` explicitly — not `Input`, and not the default (`default="true"` in a KPI `subsetDef`, an empty coordinate in a `DATAC`). Only the input cells of a planning template write into `Input`. `wss_validate.py --schema plan.json` reports a read-only read of `Input` or of the default as `Adjusted:`.

Write the confirmed dimension order, the All-node names, the measure you pin, and a reconciled control total into memory — you'll re-check them every edit.

If MCP is down ("Invalid Olap Session" / disconnected), you can partly proceed by deriving anchors and defaults from the skeleton's own `sharedStrings.xml`, `<definedName>`s, and the variable cache — but flag to the user that coordinates are unverified until MCP recovers, and re-verify when it does.

---

## Step 3 — Adapt the components to the live cube

Now edit only the business-content parts. The universal component pattern: a **grid cell** in the canvas `grid` tree joined by `name` to a **worksheet element**.

**ComboBox (slicer).** In `embeddedObjectsheet1.xml`, for each slicer remap:
- `data.selval` → the real default (e.g. `All Products`) and `data.selpath` → `/root/All Products` (one path segment per hierarchy level between the dimension's root and the default).
- `dsrc?=f` PALO.SUBSET → the live dimension: `=PALO.SUBSET(rngDB,"<Dim>",1,,,,,,,PALO.SORT(1,0,,0,,0,1,,))`.
- the visible label string.
- Variable mode: `data.tvar:"VarName"`, `srctype:"simple"`, `trgt:=@VarName`, and register a workbook `<definedName>` named after the control. Named-range mode: `data.tnamedrange:"NAME"`, `trgt:=NAME`.

**KPI card.** Each KPI element carries `prim_viewxml` (+ optional `comN_viewxml`). The ViewXML must pin **every** dimension in the live cube, in cube order. If the skeleton targets a cube with fewer/renamed dimensions, rebuild the ViewXML: a `<headers>` block (`<subset id="0"/>` + one `<subset id="N"><aggr>SUM</aggr></subset>` per remaining dim), then one `<subsetDef>` per dimension. Fix pins as members `<basic>"Member";3</basic>`; variable-driven dims as `<vars><var name="@Var"/></vars><basic>$"@Var";3</basic>` with `default="false"`. Trailer: `<connection>localhost/DB</connection><pathMode>2</pathMode></view>`. Do this in the primary AND every comparison ViewXML. `com_count:0` (no comparison) is a valid, working config.

**dchart / DATAC report sheets.** On the Charts/Tables sheets, the `PALO.DATAC(...)` coordinate list must match the live dimension order and use the *data-bearing* leaves you proved in Step 2. If the skeleton pins `~` where the data actually sits on `All X`, swap them (a formula edit inside your own deliverable — this does not violate any "don't add `~` members" rule; you're changing coordinates, not creating dimension members).

**Placing a chart/table on the canvas** — the object stays on its home sheet and the canvas gets a `cell` node referencing it cross-sheet. For a dchart that is **not** enough: Jedox draws it from its anchor (`lctn` minus `pos_offsets`) on its sheet, so `wss_edit.py --layout` sets the anchor as well (SKILL.md, *The grid*, *Charts are anchored*; import 2026-11-12). Never hand-write the cell below for a chart:
```
{"type":"cell","kind":"dchart","name":"<dchart_name>","sheet":"Charts",
 "id":"Charts-dchart-<name_with_spaces->underscores>-0","width":W,"height":H,
 "bgcolor":"transparent","padding":0,"radius":"0px 0px 0px 0px","_padding":0}
```
Local canvas objects (Label/ComboBox/kpi) use `"local":true` and no `sheet`; cross-sheet objects use `"sheet":"<Sheet>"` and no `local`.

**Escaping discipline** (gets people every time):
- The `grid` lives in a `<vt_string>` as JSON with **literal** `"` (not `&quot;`). Re-serialize with `json.dumps(g,separators=(',',':'),ensure_ascii=False)` and assert no bare `<`/`>`/`&` slipped in.
- ViewXML is HTML-escaped (`&lt;`, `&gt;`, `&amp;`) where it sits inside an attribute/value.
- Ampersands in formulas → `&amp;`.

---

## Step 3b — Adding a NEW chart to an existing canvas (dchart)

Common follow-up request: "add a chart to the dashboard." You are *not* rebuilding — you clone one existing chart element, feed it a new data range, and reference it into the grid. Four edits, always in this order. **Confirmed against a real Jedox file for `dcLineMarkers`; other subtypes are built by analogy — flag that to the user (see Step 5).**

**Anatomy of a dchart worksheet_element** (in `xl/embeddings/embeddedObjectsheet<ChartsSheet>.xml`). Clone an existing `<worksheet_element>` whose `type?ro` is `dchart`, then change these keys:
- `props` — a JSON string (HTML-escaped: `&quot;`/`&amp;`/`&lt;`/`&gt;`) holding `ChartType.General.Type`, `SourceData.General.Source` (`=Charts!$B$12:$D$24`), `Title.General.{HasTitle,Name}` (Name is a formula string like `="My Title"`), `Legend.General.HasLegend`, `Axes`, `ChartArea`/`PlotArea` fills, and a `Series` array (one object per data series). Deep-copy the template's props, then override Type / Source / Title / Legend / Series.
- `size` — `[width,height]` string.
- `lctn?=f&amp;f:d&amp;f:f=7` — the chart's **home-sheet anchor** range (e.g. `=$J$30:$P$44`). Put it on an empty part of the Charts sheet, clear of the data block.
- `dchart_name` — unique name; this is what the grid cell references.
- `dsrc?=f:l` — the data source range again (`=Charts!$J$12:$K$24`), must match `props.SourceData.Source`.
- `subtype` — mirrors `ChartType.General.Type`.
- `plot_by` — `2` for series-in-columns (line/area with category labels down col A), `1` for a single-category pie/doughnut.

**Chart-type values** (`ChartType.General.Type` and `subtype`): line = `dcLineMarkers`; area = `dcArea`; column = `dcColumnClustered`; bar = `dcBarClustered`; doughnut = `dcDoughnut`; pie = `dcPie`. Set `Series[i].General.Property` to the same token.

**A Series object** (copy and recolor per series):
```json
{"General":{"Property":"dcArea","Name":"Cumulative Opens","Color":"#2E5E8C","Axis":0,"Border":"none"},
 "Number":{"DecimalPlaces":0,"HasSeparator":true,"Unit":"","Type":"number"},
 "Font":{"Type":"Arial","Size":8,"Color":"#0B2545","Style":"normal","Weight":"normal","TextDecoration":""},
 "Labels":{"HasLabels":false,"Position":0,"Orientation":0}}
```

**Step-by-step:**

1. **Build the data block on the Charts sheet** (`xl/worksheets/sheet<N>.xml`). A chart source range is a rectangle: first column = category labels (shared-string cells `t="s"`), following columns = numeric series (usually `PALO.DATAC` formulas or arithmetic over them). Put it in free columns/rows (e.g. J:K, rows 12+) so it can't collide with the existing block. Examples:
   - *Cumulative area:* col J = month labels, col K = running total `SUM($C$13:C{row})` over an existing monthly measure column.
   - *Doughnut (2 slices):* J27/K27 = "Unique Opens" + `PALO.DATAC(...,"Daily Unique Opens")`; J28/K28 = "Repeat Opens" + `DATAC(Total) - DATAC(Unique)`. Header row J26/K26 = category/value labels.
   Keep formulas var-driven (`@varMonth`, `@varRegion`, `@varVersion`) so the new chart reacts to the slicers.

2. **Add any new label strings to `xl/sharedStrings.xml`.** Append `<si><t>...</t></si>` before `</sst>`, note the new zero-based indices (they follow the current `uniqueCount`), and **bump both `count` and `uniqueCount`** in the `<sst>` attributes. Reference them from cells with `t="s"` and `<v>INDEX</v>`.

3. **Clone the dchart element** in the Charts embed and override the keys above. Insert the new `<worksheet_element>` right after the template one. Re-parse the whole embed with an XML parser to prove it's well-formed, and re-parse each `props` JSON.

4. **Reference it into the canvas grid** (`embeddedObjectsheet1.xml`): add a cross-sheet `dchart` cell (the pattern in Step 3) to a grid row — either an existing row's `cells` or a brand-new row appended to `root.cells`. Re-serialize the grid with literal quotes and only `&`/`<`/`>` escaped.

**Editor-cache note:** unlike ComboBox/DynaRange, a dchart's `props` JSON is authoritative and self-contained — there's no separate `_gendata` block to keep in sync. If a helper `formel`/Label element sits beside the template chart, you don't need to clone it.

---

## Step 4 — Package deterministically and validate

Re-zip with a fixed layout so the package is reproducible and Jedox-readable:

```python
import zipfile, os
names = [...]  # [Content_Types].xml MUST be first
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for n in names:
        zi = zipfile.ZipInfo(n, date_time=(2026,1,1,0,0,0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        with open(os.path.join(root,n),"rb") as f: z.writestr(zi, f.read)
```

Then validate — run `scripts/wss_validate.py` (always shipped with this skill), plus these self-checks:
- every part is well-formed XML;
- the `grid` JSON re-parses;
- every cross-sheet `(sheet,name)` in the grid resolves to a real `dchart_name`/`frame_name`/element on that sheet;
- each KPI ViewXML has exactly one subsetDef per live dimension;
- no leftover references to the *old* schema's dimension names;
- the data-bearing pins (not `~`, if that's where the data is) are present across KPIs, tables, and charts;
- **for added charts:** every new chart's data cells exist on its home sheet, each new `dchart_name` is present, `dsrc`/`props.Source` agree, and `sharedStrings` `count`/`uniqueCount` were bumped.

Confirm the counts inside the *packaged* zip, not just the working dir.

---

## Step 5 — Present, and flag what's experimental

Give the user a direct link to the `.wss` and a concise summary of what you built and *what you changed vs. the skeleton* (e.g. schema remap, `~`→`All X` pin fix, charts added). Then be honest about limits:

- **Structural validation ≠ render confirmation.** The file passing validation does not guarantee KPI cards and dcharts render in a live Jedox client. Ask the user to import it and confirm rendering — that's the one thing you can't verify yourself.
- Note any component built by analogy rather than confirmed against a real captured file. **In particular: only `dcLineMarkers` has been confirmed from a real file. When you add `dcArea`, `dcDoughnut`, `dcColumnClustered`, etc. by analogy, say so and ask the user to verify that specific subtype renders.**
- If totals were recovered onto aggregate leaves, drill-downs will look flat until the source ETL is re-run — say so.

Capture the delivery in memory: file name, cube targeted, confirmed dimension order, reconciled control total, and anything left render-unverified.
