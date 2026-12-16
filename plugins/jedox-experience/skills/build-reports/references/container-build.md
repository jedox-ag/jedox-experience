# Container builds (machinery the compiler does not have): Build, steps 4-6

> Moved verbatim from `SKILL.md` (2.0.0, 2026-11-19) to keep the skill text to the steps; the scripts enforce these rules (`wss_compile.py`, `wss_validate.py`, `wss_check_all.py`). SKILL.md wins on conflict. Section names below are the ones SKILL.md and the other references cite.

## Prepare the container (Build, step 4, second path)

**Otherwise prepare the container in one call** (DynaRange trees, workflow, splash commands, restyles). Pick the skeleton whose hidden machinery is closest: Parameter sheet, version and lock logic for planning; the report type's container in `report-intelligence` is the first candidate. Map the dimensions by role (*Roles, actions and navigation*). The retarget makes it self-contained (*Self-contained reports*). Write `plan.json` (database, `cube_map`, `source_dims` from that skeleton's note, `target_dims`, `dim_rename`, `dim_defaults`, `element_map`, `schema`, `"profile"` (required: the retarget stops without it), and `rename_vars` for a selector whose meaning differs from the container's) and run `scripts/wss_retarget.py SKELETON OUT plan.json`. It reads the time naming from `schema` and rewrites the skeleton's time keys into it (`year&"-01"` → `"Jan "&year`, `"#_Month"` → `"#_Time"`); `STOP` (exit 3, nothing written) means an unknown naming or a `month_levels` that contradicts the elements - ask the user, never guess. Every `TIME KEYS NOT REWRITTEN` line is fixed in step 5. It also fixes the documented skeleton defects (`defects: FIXED …`; Non-negotiable 32) and turns inherited `#_Translations` captions into plain text (`"translations": "auto"`; Non-negotiable 33): every `NOT FIXED` line is answered before step 5. Done when its inspect output shows only the target database and cube, and its validator run shows no dropdown or ComboBox ERROR.

## Self-contained reports

> Moved verbatim from `SKILL.md`, *Self-contained reports* (2026-11-23). The rule this serves stays there (Non-negotiable 12).

`scripts/wss_retarget.py` does this by default:
- `rngDB` becomes `"localhost/<database>"` on the report's own Parameter sheet.
- `rngLanguage` follows the user's login language (`USERLOCALE`, falling back to `~`).
- Dimension defaults become top elements. Set them in `plan.json` → `resource_values` from the schema read.
- Resource icons and canvas resource links are removed.
- Navigation links to other reports are cleared. Re-point them after import if the tenant has those reports.

Any remaining reference to another workbook is a validator ERROR. A resources workbook is used only when the user says one exists on that tenant: `"self_contained": false` in the plan, then validate with `--resources <name>`.

## Build, steps 5 and 6

5. **Assemble the new layout in one `scripts/wss_edit.py` call.** Write every widget's HTML and feed (step 6 says how) **before** this call, because `--layout` can only place what exists. The call holds, in this order:
   - `--copy-element` each component of the design from the skeleton that has it (component map: `references/skeletons/README.md`, section 5); `--add-widget` each new widget with its `--set-cells` feed;
   - `--drop-element` every container component the design does not use. A ComboBox whose variable is still read stays;
   - `--clear-range` for container content the design does not use (an unused table, a stray band). It keeps machinery cells by itself; never blank a whole sheet;
   - `--set-cells` for the feed and grid rows; `--kpi` to bind each KPI card; `--chart` to bind each dchart (data range, colours by scenario, legend, unit); `--month-levels plan.json` with `--month-filter` / `--year-filter` / `--version-filter` / `--tree-filter` for the filters (*Filters and defaults*); `--set-text` for every title, label and tag; `--picklist` / `--dval-list` to re-bind a dropdown;
   - `--fit-frame` for every frame around a DynaRange table, then `"height":"frame"` for that panel;
   - the skeleton's cube reads stay the bare `PALO.DATAC` / `PALO.DATA` formulas (Non-negotiable 24 - never wrapped; `--wrap-reads` is gone); a read-only cell keeps its locked style, only the light-blue inputs are unlocked;
   - `--drop-sheet` for every sheet the design does not use, and `--rename-sheet` for a sheet that gets its role name. Never delete or rename sheet parts any other way;
   - `--layout CANVAS layout.json` last: the **approved** `layout.json` of step 3, now with the container's element names added (`"name"`, `"title"`, `"tag"`; the display texts may stay). Rows, layouts and the order of the cards stay exactly as approved. It writes every size once from *The grid*: canvas cells, element sizes and KPI card padding, the chart inside each frame, the anchor of every chart placed straight on the canvas, and the white wrapper rows. A NOTE that a table is wider than its card → `--col-width` in the same call, or a `1-up` row; a NOTE that a text will not fit → shorten it with `--set-text`.
   - Every run of `wss_edit.py` also renumbers duplicate `zindex` values (a copied element keeps its source's; duplicates draw frames as grey lines).
   - Sheet names: in this one call every operation uses the sheet names from **before** `--rename-sheet` / `--drop-sheet`, which run last.

   Done when the inspect output lists exactly the designed components and `--layout` printed no NOTE.
6. **Style and wire (prepared before the step-5 call, applied in it).** Chart series go by scenario with `--chart` (`"colors"`); a block with one value column is one series, so one colour per bar needs `"color_by_point":true`; KPI cards are white with UPPERCASE labels; there are no logos. Each widget is new: `--add-widget NEWSHEET NAME HTML '=$A$25:$B$90'` creates its own hidden sheet and puts your own HTML into a neutral wrapper; its feed goes on that sheet from row 25 (`--set-cells NEWSHEET feed.tsv`), and the layout spec places it (`"kind":"widget","sheet":NEWSHEET`). The HTML, CSS and JS are an original design for this report. Never reuse another skeleton's widget visual. `assets/widget-template.html` gives only the feed-parsing code (`parseParams`, `num`, `__exec`, no-data state). Feed: one `PALO.DATAC(…,@var…)` per tag, without `IFERROR` (an empty cell reads 0, and `num` handles a non-number), libraries inlined (`references/widget-data-flow.md`). Done when every widget tag has a feed row.

## Worked example

*"Sales dashboard on Retail, cube Sales, native + widgets."* The schema returns Version · Month · Region · Product · Customer · Sales Measure.

Brief: sales leadership tracks revenue and margin against budget each month → report type *Sales performance*; Q1 revenue and margin vs budget, Q2 the monthly trend, Q3 which regions, Q4 which products.

Design: header + breadcrumb · filters Month, Version, Comparison, Region, Customer, Product · 3 KPI cards (Revenue, Gross Margin %, Units) · row 1 `wide+narrow` (748 + 368): monthly AC-BU-FC widget with variance narrative | region doughnut · row 2 `2-up` (558 + 558): top-5 customers | revenue by product. `wss_mockup.py` draws it with these texts; the user approves the mockup; then the element names are added to the same file.

`plan.json` (the year filter stays `@varMonth`, which holds the year in this family):
```json
{"database":"Retail","profile":"WORK/profile.json","cube_map":{"Sales":"Sales"},
 "source_dims":["Version","Month","Legal Entity","Product","Customer","Sales Measure","Value Type"],
 "target_dims":["Version","Month","Region","Product","Customer","Sales Measure"],
 "dim_rename":{"Legal Entity":"Region"},"element_map":{"All products":"All Products"},
 "schema":{"Version":["Actual","Budget","Forecast"],"Month":["All Months","2025","2026","2027"],
           "Region":["All Regions","North","South"],"Product":["All Products","..."]}}
```

`layout.json` after approval (the approved rows, now with the container's element names; the texts stay for the mockup):
```json
{"header":{"title":"LabTitle","crumb":"LabTitle_Copy","buttons":["btnDashboard"]},
 "filters":["Month","Version","Comparison Version","LegalEntity","Customer","Product"],
 "kpis":["KPI_Revenue","KPIGP","KPI1_Units"],
 "rows":[{"layout":"wide+narrow","panels":[
            {"title":"Label1","title_text":"Revenue by Month","tag":"Label4","kind":"widget","sheet":"Monthly Trend","name":"wgtMonthly","height":330},
            {"title":"LblEntity","title_text":"Revenue by Region","kind":"frame","sheet":"Graphs","name":"Revenue BreakDown By Entity_Copy"}]},
         {"layout":"2-up","panels":[
            {"title":"LblTop","title_text":"Top 5 Customers","kind":"frame","sheet":"Graphs","name":"Frame1"},
            {"title":"LblProducts","title_text":"Revenue by Product","kind":"frame","sheet":"Graphs","name":"Monthly revenue Products"}]}]}
```

```
python3 -I "${CLAUDE_SKILL_DIR}/scripts/wss_retarget.py" "${CLAUDE_SKILL_DIR}/assets/skeletons/Dashboard_Head_of_Sales.wss" base.wss plan.json --native
python3 -I "${CLAUDE_SKILL_DIR}/scripts/wss_edit.py" base.wss Retail_Sales.wss --add-widget "Monthly Trend" wgtMonthly monthly.html '=$A$25:$B$90' --set-cells "Monthly Trend" feed.tsv --drop-element "Sales Dahboard" KPICost --drop-element "Sales Dahboard" Home --layout "Sales Dahboard" layout.json
python3 -I "${CLAUDE_SKILL_DIR}/scripts/wss_validate.py" Retail_Sales.wss --native --schema plan.json
python3 -I "${CLAUDE_SKILL_DIR}/scripts/wss_check_all.py" Retail_Sales.wss WORK/profile.json WORK/check --plan plan.json --mockup layout.json --native
```

`monthly.html` is written new for this report. `--add-widget` creates the hidden sheet `Monthly Trend` and puts the widget alone at B2; its feed rows start at A25 on the same sheet. `KPICost` and the icon button `Home` are dropped (the spacer Labels too, in the same call: white space now comes from the wrapper rows); `KPIGP` is re-bound to Gross Margin % with `--replace`. Customer and Product stay as filters: their variables are read, so `--drop-element` would refuse them. `--layout` puts the three KPI cards at 240 × 106 with balanced 106 px gaps, gives the `wide+narrow` row cards of 748 and 368 px, both 380 px tall (330 content + 50), and the `2-up` row two 558 px cards, each band in a white wrapper row. The retarget has already made the file self-contained and every picklist live. What remains is the container's own defects, here `@var` reads that nothing sets: set them in the open action, or delete the formulas. Then run `wss_check_all.py` (SKILL.md *Build*, step 7) until `CHECK-ALL: PASS`, compare `look.png` with the approved mockup, and call the report-checker when it prints `AGENT: needed`.

