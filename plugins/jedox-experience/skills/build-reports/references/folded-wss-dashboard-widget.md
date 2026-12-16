# Folded reference: jedox-wss-dashboard-widget (PALO conventions, widget embedding, plain-sheet interactivity)

> **Provenance.** Folded on 2026-11-07 from the `jedox-wss-dashboard-widget` skill (retired), with one chart pattern from `jedox-ai-dashboard-session` (retired). Only content that no other file in this package carries is kept.
>
> **What wins.** SKILL.md wins on conflict. Its colours were dropped in favour of *Design tokens*. Its widget skeleton, TAG/VALUE scheme and `__exec` / `__set` contract are already in `widget-data-flow.md` and `assets/widget-template.html`, so they are not repeated. Its sample-data preview block is superseded by the database rule in SKILL.md.

## PALO conventions worth knowing

- **Wildcard.** `"~"` is the wildcard / consolidated coordinate for dimensions you do not filter. Use it only if the model uses `~`; many models want the explicit "All …" element instead. Read it from the schema.
- **Coordinates** can be a variable (`@varYear`), a cell reference (`$E$1`, `B14`), a literal (`"Actual"`), or **arithmetic** (`@varYear-1` for the prior year on a numeric Year dimension).
- **Prior year.** Use `@varYear-1` on a numeric year dimension, **or** the period attribute `PALO.DATAC(db,"#_Month","PreviousYear",<month>,"~")` (an attribute read always names the language, `"~"` for an attribute without translations). Use whichever the model supports.
- **Attribute lookups.**
  - Currency symbol: `PALO.DATAC(db,"#_Currency","Symbol",<cur>,"~")`.
  - Translations: `PALO.DATA(db,"#__Translation","Name","<id>",<lang>)`. The skeletons use `#_Translations` with `rngLanguage`, so check the model.
- **ComboBox / list subset with filters.** Keep the comma positions exactly:
  `PALO.SUBSET(db,"<Dim>",1,"Name"|"ID_Name",PALO.HFILTER("All …",0,TRUE,…),PALO.TFILTER("^((?!~).)*$",1,TRUE),,,,PALO.SORT(1,0,,0,,0,1,,))`
  - `TFILTER` with `~` hides technical elements; add `|All` to the regex to hide consolidations.
  - `SORT(1,2,…)` keeps definition order (Month in calendar order).
- **Element-by-index lists.** `PALO.ENAME` is not used in the reference reports. Instead, spill a `PALO.SUBSET` as an **array formula**: `<f … ref="E1:E15" t="array">PALO.SUBSET(…)</f>` in the first cell only. Then reference its cells from the feed rows.
- **Connection string.** Either a bare DB (`MyDB`) or host-prefixed (`localhost/MyDB`). Match the user's existing reports.
- **Cube names are exact.** Two cube names that differ only by a space (`"Sales Report"` vs `"SalesReport"`) are different cubes. A guessed name or dimension count produces `#VALUE!` everywhere. A real case: a guessed 12-dimension cube turned out to have 6, with "All" nodes and measure names that nobody could have guessed. Read every name.

## Embedding a widget in a single plain sheet (no canvas)

**Cell XML:**
- Formula cell: `<c r="B7" s="0" t="n"><f aca="false" bx="false" ca="false" del1="false" del2="false" dt2D="false" dtr="false" t="normal">PALO.DATAC(...)</f></c>`.
- Array cell: same, with `ref="E1:E15" t="array"` on the first cell only.

**Widget element properties:**
- `data`: JSON with the HTML, XML-escaped.
- `widget_type?ro=custom`
- `dsrc?=f` = `=$A$1:$B$N`
- `lctn?=f&amp;f:d&amp;f:f=7` (anchor)
- `pos_offsets`, `size`, `zindex`, `format`

**Package:**
- The `sheet1.xml.rels` Type is the literal `http://../oleObject`.
- Write `[Content_Types].xml` **first** in the zip.

**A native ComboBox on the same sheet as the widget.** This needs no canvas: both are just `worksheet_element`s in `embeddedObjectsheet1.xml`. The ComboBox writes an `@var`, the feed formulas read it, and the widget re-renders. Its shape:

```
type?ro=formel ; formel_type?ro=ComboBox ; formel_name=ComboBox1
lctn?=f&amp;f:d&amp;f:f=7 = =$B$1:$B$1                 (anchor cell)
dsrc?=f = =PALO.SUBSET("localhost/DB","<Dim>",1,,,,,,,PALO.SORT(1,0,,0,,0,1,,))
trgt?=f:l&amp;f:f=1 = =@var<Name>
data = {"srctype":"subset",...,"tvar":"var<Name>","selval":"<default>","selpath":"/root/<path>","showalias":true,"label_pos":"left","label_visible":false}
_gendata = [["localhost","DB","<Dim>","",0,[false]],{"subset":{...,"dimension":"<Dim>",...}}]
```

## Workbook variables and defaults

`xl/embeddings/embeddedObjectWorkbook.xml` holds the variable defaults:

```
<variables><variable key="varVersion"><value><vt_string>Actual</vt_string></value></variable>…</variables>
```

It also holds the `macromdl` modules and the open-workbook action. ComboBox `trgt` writes these variables; KPI ViewXML and feed formulas read them. The skeletons set their defaults with a `wbaction` `setval` on open.

## KPI title and canvas Label recipes

- **KPI title as a formula:** `title?=f:l` = `=UPPER("Total Revenue")`. This puts the UPPERCASE label rule into the file itself. A static `data.title` does not follow a variable.
- **KPI value and comparison:** `dsrc?=f` = `=KPIDATA(1,PALO.VIEW.TABLEXML(rngDB,"<cube>",SELF("prim_viewxml")),"#,##0",{PALO.VIEW.TABLEXML(rngDB,"<cube>",SELF("com1_viewxml")),13,"0%"})`.
- **Label bound to a cell:** `text?=f:l` = `=rngTitle`, so the title is driven from Parameter.
- **Parameter sheet for a canvas package:** `rngDB`, `rngCube`, `rngTitle`, `rngDimN`, `rngLbl*` as cells surfaced through workbook `<definedNames>`.
- **Escape helper when generating elements.** Escape the property **key** as well: keys like `trgt?=f:l&f:f=1` contain `&`.

```
prop_s(k,v) = '<wse_property key="%s"><vt_value><vt_string>%s</vt_string></vt_value></wse_property>' % (html.escape(k,quote=True), html.escape(v,quote=True))
```

## Interactivity on a plain report (no canvas)

**Data-validation dropdowns.** These are Excel-style list dropdowns. They work on any plain sheet and recalculate PALO formulas.

1. Spill the `PALO.SUBSET` choices down helper columns (for example Parameter P:U).
2. Add the validation block in OOXML order, **after `</mergeCells>` and before `<printOptions>`**:

```xml
<dataValidations count="1"><dataValidation allowBlank="true" showDropDown="false" showErrorMessage="true" showInputMessage="false" sqref="B5" type="list"><formula1>Parameter!$P$2:$P$200</formula1></dataValidation></dataValidations>
```

**DynaRange with a text filter.** In the `_gendata` subset, the connection tuple can carry the `rngDB` link, and the `text` filter hides `~` elements:

`[["localhost","<DB>","<Dim>","",0,[true,"$rngDB","localhost/<DB>"]],{"subset":{"sorting":["1;0;;0;;0;1;;"],"basic":[],"structural":["\"<AllElem>\";0;false;;;;;;;"],"text":["\"^((?!~).)*$\";1;true"],"field":[],"data":[],"dimension":"<Dim>","indent":null,"alias1":"Name","alias2":null}},0]`

The anchored cell's `<f>` equals the `ss_func` without its leading `=`.

**True Top-N in a subset:** `PALO.DFILTER(PALO.SUBCUBE(...),rngZero,,,,<dimIdx>)` inside the subset. Ranking in the widget JavaScript is the more resilient alternative.

## Build-environment gotchas

- **Stale or truncated reads.** The VM mount can serve stale or truncated reads of host-edited files, and can refuse to delete them. Build under `/tmp`, write each output under a **new** filename, and check sizes with `wc -c` after a short wait.
- **Timestamps.** Files unzipped from a `.wss` can carry pre-1980 timestamps. Set them to now (`os.utime`) or zip with an explicit `ZipInfo(date_time=…)`.
- **String building.** Embedded JSON and ViewXML contain `%` and `{}`. Build them with concatenation or a JSON serializer, not `%` or `.format`.
- **Syntax checks.** Check widget JavaScript with `node --check` and XML with `xml.dom.minidom` before shipping.

## Forecast-band chart pattern for a widget (from jedox-ai-dashboard-session)

Use this for an Actual + Prediction timeline with a confidence band.

- **Series order:** `Actual`, `Prediction`, `Prediction_upper`, `Prediction_lower`.
- **Band:** the area between upper and lower, drawn in own SVG as one polygon (no chart library: SKILL.md Non-negotiable 37).
- **Forecast start:** a vertical divider at the last Actual month.

Colours come from *Design tokens*: Actual `actual`, Prediction `forecast`, band = `forecast` at low opacity.

**Dropped from that skill:**
- The **OData data route** (Basic-auth REST calls from a browser page). It is not a PALO feed, so it conflicts with the database rule. The facts in it (`or` filters return 0 rows, Basic auth only, CORS needs a served page) only matter outside Jedox Web.
- The **python-pptx / slide-restyling** material. It is not report building; the `pptx` skill owns slides. Its session-specific palettes and output paths conflict with the tokens and would not travel.
