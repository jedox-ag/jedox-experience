# Roles, actions and navigation

> Moved verbatim from `SKILL.md` (2.0.0, 2026-11-19) to keep the skill text to the steps; the scripts enforce these rules (`wss_compile.py`, `wss_validate.py`, `wss_check_all.py`). SKILL.md wins on conflict. Section names below are the ones SKILL.md and the other references cite.

## Roles, actions and navigation

### Roles become plan.json

The design brief gives every cube dimension a role (`report-intelligence`, *Roles*). The container's dimensions have roles too, so the two lists pair up without guessing:
- a container dimension and a live dimension with the same role → `dim_rename` (container name → live name);
- `target_dims` = the live dimension order from the schema read;
- a live dimension whose role the container lacks (often a Fixed one, e.g. Currency) → `dim_defaults` with its element;
- a container dimension the cube lacks → left out of `target_dims`; the retarget drops it;
- filter defaults are top elements unless the brief names others → `resource_values`;
- the live elements of every dimension the report lists, top element first, from the step 2 read → `schema`. With it the retarget makes every ComboBox and dropdown picklist live, gives each ComboBox a live default (`combo_defaults` to choose one) and validates with `--schema`.

Keep the container's `@var` names **and their meaning** (*Filters, variables and dropdowns*). Example: the OPEX_Forecast container (Version · Month · Legal Entity · Cost Center · Cost Type · Value Type) on a cube Version · Month · Company · Department · Account → `"dim_rename": {"Legal Entity":"Company","Cost Center":"Department","Cost Type":"Account"}`, Value Type left out.

### Filters, variables and dropdowns

Jedox `@variables` are shared by every report open in the session. Two reports that give one name two meanings break each other: the second shows `#VALUE!` everywhere.

| Rule | How |
|---|---|
| A container variable keeps the meaning it has in the skeleton family. There `@varMonth` holds the **year** (2027), in every skeleton | Bind a year selector to `@varMonth`. A month-level selector (2026-10), and the Month tree, which writes a year, a quarter or a month, gets its own name, `@varPeriod`, through `rename_vars` in plan.json or `wss_edit.py --rename-var` |
| A ComboBox stays on the canvas while any formula reads its variable | `wss_edit.py --drop-element` refuses it. Without the ComboBox the report silently uses what another report set |
| Dropdowns (data validation) keep their machinery: the source cells on the Parameter sheet (`rngTargetList` splash commands, lists) and their cell bindings | Re-bind them, never blank them: `--picklist DIM "…"` for every picklist on a dimension, `--dval-list NAME DIM "…"` for one dropdown, `--dval-source NAME =range`. `--clear-range` keeps machinery cells by itself |
| Several reports of one solution | Validate them in one call: `wss_validate.py A.wss B.wss C.wss` |
| Reports that link to each other | Share the names: `@varVersion`, `@varCPVersion`, `@varLegalEntity`, `@varProduct` … mean the same in all of them. Only a selector with another meaning gets its own name (`@varPeriod` month-grain, `@varMonth` year, `@varFCVersion` forecast version) |

**Filters and defaults.** Set every filter with one `wss_edit.py` operation, never by editing `dsrc`, `_gendata` and `data` by hand.

| Filter | Rule | How |
|---|---|---|
| Order | Month first, then Version, Comparison, then the other dimensions, in every report type (every skeleton) | the `filters` list of the layout spec |
| Month, in a dashboard or report | **Year roots › quarters › months**: previous, current and budget year from the Parameter sheet are the roots, each with its tree below exactly as the dimension is built: Year › Quarter › Month on a model with quarter elements (`yyyy` › `yyyy-Qn` › `yyyy-MM` in `build-model` models since 2026-11-17, or the model's own naming such as `2026` › `Q1 2026` › `Jan 2026` - read by `wss_time.py`, Non-negotiable 29); Year › Month without quarters. The dimension is the model's own (Month, Time, Periode …), read from the schema. **No** "All Months" level, no picklist. The regex removes YTD / YTG / QTD / QTG, the fiscal tree (`FY…`), `~` and `-00`, and **never** the quarters: a hidden quarter leaves its months without a parent. It opens on the **current year** (consolidated), never on a month; a quarter or a month default only when the user asks for one | `--month-levels plan.json --month-filter SHEET NAME varPeriod 2026`: the levels come from the step-2 schema read, and the selpath of a quarter or month default runs through its year and quarter (`/root/2026/2026-Q2/2026-06`). A report on fiscal years: the *Year Calculation* cells hold `="FY"&…` and the default is `FY2026`, which keeps the FY tree. The Parameter *Year Calculation* block holds `rngPlanningYear` `=""&rngInitialPlanningYear`, `rngActualYear` `-1`, `rngPrevYear` `-2` (`--set-cells` + `--define-name`). Other years when the user names them (e.g. only 2026 and 2027): `--month-filter-years SHEET NAME varPeriod 2026 "rngActualYear,rngPlanningYear"` |
| Year, in a planning template | Years only, from a Parameter list; opens on the planning year | `--year-filter SHEET NAME varMonth rngYearList 2027` |
| Period (YTD / Month on Month) | Only when the live Month dimension has YTD elements; otherwise there is no Period filter | step 2 schema read |
| Version | Budget first and the default, in dashboards and planning templates, unless the user says otherwise | `--version-filter SHEET NAME varVersion "Budget,Actual,…" Budget` |
| Every filter's label | **The live dimension's own name** - "Month", "Version", "Legal Entity", "Cost Center" (user rule 2026-11-21: "why are you calling the combobox period, when the dimension is called Month?"); only the second Version selector is "Comparison". Never a role word ("Period", "Entity", "Year" over Month) and never a skeleton's word left on a dimension the retarget remapped (a "Legal Entity" filter that selects Location) | the compiler sets it; `wss_retarget.py` fixes a skeleton's label (D8); the validator fails any other plain text (`filter label:`) |
| Comparison | Opens on Actual - or on the version the user names: `{"role": "comparison", "var": "varComparison", "default": "Forecast 3+9"}` (when Budget is empty or the customer compares with a forecast; never added unasked); the compile stops with an `ERROR spec:` when that default is not in the filter's `"list"`, holds no data for any measure the report shows, or none in the year the opening selection compares it at. **Actual and every forecast are always read from the year before** the selected one (user rules 2026-11-19 / 2026-11-21: Budget 2027 vs Actual 2026 / Forecast 9+3 2026; a month: the same month a year earlier); **every other version - Budget, Budget Revised, Target, Strategic, Best, Worst - from the same year** (a side-by-side comparison). A version counts as a forecast when its name says Forecast / FC / Fcst / Outlook / Prognose / Prediction / Latest Estimate or it carries an `Actual Months` value above 0 (`wss_time.reads_prior_year`); `"prior_year": [...]` on the comparison filter names them when the names do not. The compiler writes the Parameter cells `rngCmpPeriod` (`=IF(OR(@varComparison="Actual",@varComparison="Forecast 9+3",…),<the year before>,@varPeriod)`), `rngCmpYearTag` (" 2025" / " 2026" - **never empty**: the year is always shown) and `rngVerYearTag` (the version's year) - both " 2026 (Jan–Jun)" when the tagged version is the model's Actual, a year is selected and the Actual year it reads is only partly loaded (the profile's `actual_months`; a month needs no range) - and every comparison read, chart legend and table header uses them; a KPI card's comparison caption keeps the plain year (`rngKpiYearTag`, the tag without the range - "vs 154.9M Actual 2026 (Jan–Jun)" does not fit a 240 px card; the compiler's `INFO year:` line says the cards compare with a part year, for the brief). The tags are one workbook-wide set: in a multi-cube report a year gets its range only when every cube the report uses holds the same Actual months (else the plain year and an `INFO year:` line naming the cubes); a container build does the same with `--set-cells` + `--define-name` | `--version-filter …varCPVersion "Actual,Budget,…" Actual` |
| Entity, product, customer | From the top element (Total Group, All products …), the Name alias shown (entity names, not codes), `~` and Unassigned removed | `--tree-filter SHEET NAME varLegalEntity "Legal Entity" "Total Group"` |

**Every number follows the selection.** The Month tree writes a year (`2026`), a quarter (`2026-Q2`, only on Year › Quarter › Month) or a month (`2026-06`) into its variable.
- Formulas tell them apart with `LEN(@varPeriod)=4` (a year) and `MID(@varPeriod,6,1)="Q"` (a quarter), and take the year with `LEFT(@varPeriod,4)`.
- The same period a year earlier is `(LEFT(@varPeriod,4)-1)&MID(@varPeriod,5,9)`, for all three kinds, when the year comes first in the element name (`2026`, `2026-Q1`, `2026-01`); with the year at the end (`Jan 2026`, `FY2026`) it is `LEFT(@varPeriod,LEN(@varPeriod)-4)&(RIGHT(@varPeriod,4)-1)` (the compiler builds it from `wss_time.py`), or the `#_Month` attribute `PreviousYear`.
- A YTD read (`@varPeriod&"_YTD"`, only when Month has YTD elements) needs a year or a month. For a quarter, read the YTD of its last month: `LEFT(@varPeriod,4)&"-"&TEXT(RIGHT(@varPeriod,1)*3,"00")&"_YTD"`.
- Monthly-breakdown charts and tables always show the 12 **base** months of the selected year. Build them as `LEFT(@varPeriod,4)&"-01"` … `"-12"`, or list them with `PALO.SUBSET(rngDB,"Month",1,,PALO.HFILTER(LEFT(@varPeriod,4),0,TRUE,,,,,,,),PALO.TFILTER("^\d{4}-(0[1-9]|1[0-2])$",1,TRUE),,,,PALO.SORT(1,2,,0,,0,1,,))`. Never take them as the children of the year (`PALO.ECHILD`, an HFILTER from the year without that TFILTER, a level range that counted months one level higher): on Year › Quarter › Month the children of a year are its quarters.
- A **quarter view** is cheap on that shape: `LEFT(@varPeriod,4)&"-Q1"` … `"-Q4"` as columns or chart categories, or a drillable DynaRange from the year (`drill` true, `level` 3) for a Year › Quarter › Month tree. Offer it where `report-intelligence` (`references/report-types.md`, *Time grain*) says a quarterly comparison fits, and only when the schema has `yyyy-Qn` elements. An older Year › Month model has none: no quarter view, and never a report formula that adds three months.
- `wss_validate.py --schema plan.json` reports each of these on a quarter model as a `month tree:` WARN.

Stock measures (FTE, headcount) follow `${CLAUDE_PLUGIN_ROOT}/skills/references/report-intelligence/references/number-semantics.md`, row *Stock* (closing month, never a sum). Costs are colour-inverted, the sign taken from the account weights (`PALO.EWEIGHT` up to EBIT).

### Buttons and write-back: the proven patterns

Copy the pattern from the skeleton named, then change only its target or binding.

| Need | Pattern | Copy from | Note |
|---|---|---|---|
| Go to another report | Button with a hyperlink action | Dashboard_Head_of_Sales (`btnDashboard`); Navigation Panel (into Frame2) | Targets are tenant node ids (`ghnt`). The retarget clears them: re-pick them in Designer after import |
| Open a report in a new window | `HYPERLINK` cell + a button macro `__hyperlink('<cell>')` | OPEX_Forecast, `Module1.Button_Hyperlink_Predictive` | Macro-based |
| Switch a view or tab, show or hide a block | A ComboBox writing an `@variable` that visibility formulas read, or a sheet Button with a `setval` action on the grid sheet | Overview_Dashboard (`@varKPI` switches rows); OPEX_Forecast `Tabelle1` (`hide_op_Copy`); StylesheetSK (tab toggle) | No write. Overview has no canvas Button: copy the ComboBox, not a button |
| Spread, clear, raise by %, copy on input cells | Data-validation picklist (`dval`) of splash commands (`#0`, `##5%`, `copy …`) from `rngTargetList` on the Parameter sheet | Bottom_Up_Revenue_Plan, `DVal1` / `DVal3` | Native splashing in the database; no job, no macro |
| Run an Integrator job (calculate, copy, clear) | PHP macro `integrator_start_job(<project>, <job>, <vars>, …)`, then `__recalc` | OPEX_Forecast, `Module1._Prediction_Click_first_col` | Project, job and server URL are tenant-specific: list them for the user to set |
| A widget writes values | `__set` → parser cells → `PALO.SETDATAIF` guarded by a POV stamp and a writable-version flag, then disarm | Driver_Tree, note §7 | The reference pattern for every write from a widget or button. Many cells in one action (a row, a block, a macro loop): one `PALO.SETDATA_BULK` instead of many `SETDATA(IF)` calls, behind the same stamp and writable-version guard (`references/widget-data-flow.md`, *Writing many cells*) |
| A cell formula writes a value | `PALO.SETDATA` | Top_Down_Revenue_Plan | **Defect, do not copy:** it writes on every recalculation and into Actual, and `wss_validate.py` reports it as an ERROR. On the Top_Down container clear `Parameter!C60:D60` at step 5 (`--set-cell`); use the guarded pattern above |

Building a button is not a database write. Testing one that writes, splashes or runs a job is, and *Writing to the database* applies.

**Field notes from builds outside Designer (2026-11-30)** - the scripts enforce them; a container build follows them by hand:

| Rule | Why | Enforced by |
|---|---|---|
| A Button's label is in ONE place: plain text in `data.label`, a formula in `label?=f:l` - never both | Jedox shows `data.label`; the formula beside it is ignored | `wss_ops.set_text` writes it so; `wss_validate.py` ERROR `button label:` |
| Every canvas Button keeps an icon object in its style; a navigation button gets the invisible `wss_ops.BLANK_ICON` | without it Jedox fails to create the button on open (`reading 'align'`) and the report can never be closed (`reading 'destroy'`) - import + console test 2026-11-30 | the compiler; `wss_validate.py` ERROR `button icon:` |
| A copied Button starts clean - its old click actions, macros and label formula are removed; set the new ones | they point at the source report's targets and names | `wss_edit.py --copy-element` |
| Every `@variable` a formula reads gets a default in the open event; a number is read as `IFERROR(VALUE(@var),0)`, never tested with `IF(@var="",…)` | a never-set variable is `#VALUE!`, which `=""` does not catch - and a visibility formula that errors hides its button | `wss_validate.py` ERROR "read but never set", WARN `unset variable test:`; `wss_defects.py` sets the defaults |
| Every visibility formula is written as `=IFERROR(<formula>,TRUE)` - an error shows the element; to keep one hidden until a click, give its `@variable` a FALSE default in the open event | Jedox hides an element whose visibility formula errors - a button disappears (field note #6) | the compiler (canvas rows, `"views"`); `wss_validate.py` WARN `visibility formula:` when one without IFERROR reads an `@variable` the open event does not set, or a cell, a name or a function other than AND / OR / NOT / IF |

**Placement and style:** navigation buttons are `pink` (ui-spec §2), labelled with the target report's plain name, at most three, top-right of the header. Action buttons (Calculate, Submit, Copy) are `navy` filled, the secondary one white with a `navy` border (ui-spec §3 *Buttons*), 8 px apart, in the header of the panel they act on, never in the header label. Source: Company Format library, tab 9.

### Navigation between reports

| Pattern | Use it for | Build | Source |
|---|---|---|---|
| Header buttons | up to three related reports | pink nav buttons, hyperlink action | Dashboard_Head_of_Sales |
| Sequence (Prev / Next) | a planning flow across several screens | `PrevPath` / `NextPath` on the Parameter sheet and two nav buttons | Bottom_Up_Revenue_Plan (the names exist; their `'Top Down Revenue Plan'!` references are stale and must be re-pointed) |
| Hub | a solution of several reports | the frameset pattern of `Demo.pb` (cols 13 % / 87 %), with a **new** Navigation Panel in the tokens (Segoe UI, no logo, no icons) that opens each report in Frame2 | skeleton notes demo-frameset-pb, navigation-panel |

### Not proven: build only on request, and say so

- **Popup forms** (add or edit an element, bulk change, 450 × 400 window): no skeleton contains one.
- **Native button action chains** (add or delete an element, confirm dialog, send mail, upload, up to four steps): seen in the One Platform package (Company Format library, tab 9), absent from every skeleton, so their saved format is unknown here.
- **Carrying the filter selections** into the target report on navigation.
- **JedoxAI** (Reporting Agent, Planning Agent) and **AIssisted Planning**: tenant features the MCP cannot read. List them as admin to-dos in the delivery. Models built by `build-model` already carry the Reporting Agent prerequisites (dimension types, Default Read, Name attributes).
- **The native Canvas Dynatable:** documented in the Jedox KB, used in none of the 332 One Platform reports. Tables stay a DynaRange in a frame.

