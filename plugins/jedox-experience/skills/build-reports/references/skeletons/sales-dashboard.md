# Skeleton: Sales_Dashboard.wss

## 1. Purpose and type
This is an executive sales dashboard for the Sales cube, built on a native Canvas: a header bar, 6 POV ComboBoxes, 4 KPI cards, one full-width column chart, and 3 panels (doughnut, Top-5 bar with an in-panel selector, and 100% stacked by entity).

- **Style family:** A (Application). White KPI cards sit on a grey band, panel titles are magenta, and the header carries an italic POV breadcrumb.
- **Reference screenshot:** "Sales Dashboard" (the ACME set). One difference: the header nav button in the screenshot is **not on the canvas** in this file (see §11).
- **Sibling:** `dashboard-head-of-sales.md` is the localized, navigation-enabled copy of this file.

## 2. Sheet architecture
| Sheet | State | Role |
|---|---|---|
| `Sales Dahboard` (typo) | visible | Canvas host. It holds only the `conf` grid, 19 form elements (Labels and ComboBoxes) and 4 KPI cards. |
| `Tabelle1` | hidden | **Dead leftover** from the Integrated P&L template: a P&L variance mini-grid (D5:K8), DynaRange1 on `PnL Account` (connection `localhost/VisionDemo`) and 4 `dval`s pointing at `#REF!`. Not used by the canvas. |
| `Graphs` | hidden | Chart engine. It holds the source blocks plus 10 dcharts in 8 frames; the canvas embeds 4 of the frames. It also holds the in-panel ComboBox `ComboBox1` (`@cmbTop5`). |
| `Parameter` | hidden | Model binding (rngDB, rngCube), POV/label resolution, Prev/Next report links, an orphan "Sales Forecast" button at C51, and a leftover Bottom-Up data-validation list. |

Workbook level:
- `palo_pres` is `["localhost","OnePlatform"]`. This is stale; the real DB comes from `rngDB`.
- `hidesheet` hides `Tabelle1`, `Graphs` and `Parameter`.
- `wbaction` runs on open (setval, see §3).
- `Module1` is fully commented out.
- `Module2` contains `__open`, which sets `varMonth=2014`.

## 3. Model binding
- **Connection/DB:** `rngDB` = `Parameter!C4` = `ResourcesSK!rngDB`. That resolves in ResourcesSK to `_Server&"/"&_SolutionDatabase` (via CONFIG). The ComboBox `_gendata` and the KPI viewxml were saved against `localhost/JedoxLive`.
- **Cube:** `rngCube` = `Parameter!C5` = `Sales`. `rngPnl` = `C11` = `Pnl` (only used by the dead Tabelle1 grid). The `PALO.SUBCUBE("Sales",…)` calls in the Top-5 lists hard-code the cube name.
- **Sales cube dimensions as used in DATAC order:** Version, Month, Legal Entity, Product, Customer, Sales Measure, Value Type.
- **Hardcoded members:**
  - Sales Measure: `"Revenue"`, `"Variable Cost"`.
  - Value Type: `"Input"`.
  - Previous year version: `"Actual"`.
  - KPI viewxml paths: `Gross Profit\Variable cost`, `Units`, `Gross Profit`, `Adjusted\Input`.
  - Version picklists in each ComboBox.
- **Key defined names** (around 110 in total; many are duplicates or `#REF!` left over from Bottom-Up/Top-Down):

| Name | Ref | Role |
|---|---|---|
| rngDB | Parameter!$C$4 | DB string (from ResourcesSK) |
| rngCube | Parameter!$C$5 | Fact cube "Sales" |
| rngInitialDimCustomer / rngInitialDimLegalEntity / rngInitialPlanningYear / rngDimproducts | Parameter!C6/C7/C8/C12 | Default POV, all pulled from ResourcesSK (CONFIG.GET per model) |
| rngLanguage | Parameter!$C$10 | `~` (no translation) |
| rngReportTitle | Parameter!$I$14 | Header breadcrumb `Version | Month | LE-name | Product | Customer` |
| PrevReport/NextReport/PrevPath/NextPath/PrevName/NextName | Parameter!I4–I9 | Prev/next navigation via the `#_Reports` attribute cube |
| Dim1..Dim7 / Dim1Name.. | Parameter!D14:F20 | Dimension list and localized names (LOCALIZE) |
| rngTargetList_n / _n1 / _n2 | Parameter!B24:D44 | Bottom-Up "Increase by 5%/Copy Forecast" lists (**unused here**) |
| rngForecastMonth, rngForecastActualMonth, rngUser, rngCheck, rngBegining, rngEnding, rngCAGR… | #REF! | Dead |

- **Variables:**

| Variable | Set by |
|---|---|
| varMonth | ComboBox Month, plus wbaction from rngInitialPlanningYear = `YEAR(TODAY)+1` |
| varVersion | ComboBox Version |
| varLegalEntity | ComboBox LegalEntity, plus wbaction |
| varCustomer | ComboBox Customer, plus wbaction |
| varProduct | ComboBox Product, plus wbaction from rngDimproducts |
| varCPVersion | ComboBox Comparison Version |
| cmbTop5 | In-panel ComboBox1 (Product/Customer) |

  The wbaction also copies `varFCVersion` to `Tabelle1!F9`, but `varFCVersion` is never defined anywhere. `Module2.__open` sets `varMonth` to 2014, which conflicts with the wbaction default (speculation: the event setval wins because it runs as the "open" action).

## 4. POV/filter mechanics (all canvas ComboBoxes: 205×59, label on top, `srctype:"subset"`)
| ComboBox | Source | Target | Default |
|---|---|---|---|
| Month (label "Year") | `PALO.SUBSET(rngDB,"Month",1,,,,PALO.PICKLIST({"2025".."2030"},4),,,PALO.SORT(...))` | @varMonth | 2027 |
| Version | `PICKLIST({"Target","Budget Revised","Budget","Actual"},4)` | @varVersion | Budget |
| LegalEntity | `PALO.SUBSET(rngDB,"Legal Entity",1,{"Name","Name"},,PALO.TFILTER("[^~]",1,FALSE),...)`: whole hierarchy minus `~` elements, Name alias | @varLegalEntity | 11 (path /Total Group/11) |
| Customer | same pattern, alias "Name" | @varCustomer | All Customers |
| Product | `HFILTER("All products",0,…)` + `TFILTER("[^~]")` | @varProduct | All products |
| Comparison Version | `PICKLIST({"Actual","Forecast 3+9","Forecast 6+6","Forecast 9+3","Strategic","Best","Worst"},4)` | @varCPVersion | Forecast 3+9 |
| ComboBox1 (in panel, Graphs!X73) | `Graphs!$P$71:$P$72` (Product/Customer) | @cmbTop5 | Product |

There are no cascades. Every component reads all variables directly, so changing any filter refreshes every chart and KPI.

**Comparison-year rule** (used by the KPIs and chart rows): `IF(OR(LEFT(@varCPVersion,4)="Fore",LEFT(@varCPVersion,4)="Actu"),@varMonth-1,@varMonth)`. Forecast and Actual comparisons look at the prior year; plan scenarios look at the same year.

## 5. Canvas layout tree (`conf.grid`)
- **root:** maxWidth 1400, hgap/vgap 12, white, centred, wrap.
- **r0 Header:** row, bg `#20355F`, radius `8px`, padding `3px 15px 1px 10px`, justify space-between.
  - Inner row (align flex-end) holds:
    - `LabTitle` Label 325×36: "Sales Planning | Dashboard", Inter 22px/600, white, bottom-aligned.
    - `LabTitle_Copy` Label 399×30: `=rngReportTitle`, Inter 11px/500 **italic**, white.
- **r1 Filter bar:** column, white, padding `12px 12px 12px 40px`. One row (hgap 8) of 6 ComboBoxes, 205×59 each.
  - The magenta divider is **not** a canvas object here; it is absent in this file.
- **r2 KPI band:** row, bg `#F5F5F8`, radius 12px, padding 8, justify center. It holds 4 KPI cells of 312×124, cell padding 8.
- **r3 / r5 / r7 spacers:** 767×10 Labels with 7px white text, used purely as vertical spacing.
- **r4 Chart band:** bg `#F5F5F8`, radius 12, padding 12. It contains a white column (radius 12, padding 8) holding:
  - a title row (space-between) with `Label1` 767×46 ("Monthly Revenue Breakdown", 20px/700 `#ED1979`) and `Label4` 100×46 (`=@varMonth`, 14px/700 `#ED1979`, right/bottom);
  - frame `Monthly Revenue Breakdown_Copy` (Graphs) at 1311×361.
- **r6 Three-panel band:** bg `#F5F5F8`, radius 12, padding 12, hgap 30, justify center. It holds 3 white columns (radius 12), each a title row plus a frame of 400×270:
  1. `Monthly revenue Products` (doughnut);
  2. `Frame1` (Top-5 bar plus in-panel ComboBox; title `=Graphs!$R$71` → `"Top 5 "&LOCALIZE(@cmbTop5)`);
  3. `Revenue BreakDown By Entity_Copy` (100% stacked).

**How it is built:**
- The header is a coloured row with Labels; there is no logo.
- The filter bar is a white column of label-on-top ComboBoxes.
- The KPI row is a grey band of 4 `kpi` cells.
- Each panel is grey band → white rounded column → title row (title Label left, year Label right) → `frame` cell that embeds a hidden-sheet range containing a dchart.

## 6. Components
**KPI cards** (all 312×124, `KPIDATA(1, PALO.VIEW.TABLEXML(rngDB,"Sales",SELF("prim_viewxml")), <fmt>, {PALO.VIEW.TABLEXML(...com1_viewxml),13,"0.0%"})`):

| Card | Title | Sales Measure |
|---|---|---|
| KPI1 | ="Revenue " | default element (structural default) |
| KPI1_Copy | Variable Cost | `Gross Profit\Variable cost` |
| KPI1_Copy_Copy_2 | Gross Profit | `Gross Profit` |
| KPI1_Copy_Copy | Units | `Units` |

- **Primary view:** Version=@varVersion, Month=@varMonth, LE, Product, Customer = variables; Value Type `Adjusted\Input`.
- **Comparison view:** the same, with @varCPVersion and the comparison-year rule. The comparison label is `=@varCPVersion&" "&<year>`. Comparison type 1 (variance %), 1 decimal.
- **Format:** `[>=1000000]#,##0.00,,"M";[<=-1000000]…;[>=1000]#,##0.00,"K";…;#,##0.00`. The Gross Profit card drops the K tier.
- **KPI1_Copy** uses a hardcoded `"localhost/JedoxLive"` instead of `rngDB`, so it breaks on retarget.

**Charts** (all on `Graphs`). Colours are applied through `diff_hc_conf`; the `props` colours are Jedox defaults and are overridden.

| dchart | Type | Source | On canvas | Rendered series colours / notes |
|---|---|---|---|---|
| Monthly Revenue Breakdown | dcColumnClustered 1310×358 | V5:AH7 | yes (r4) | `#20355F` (Version), `#ED1979` (Comparison); yAxis gridLineWidth 0; legend bottom (-4107) Arial 8 `#445862`; no labels; unit K |
| Monthly revenue Products | dcDoughnut 400×277 | B45:C48 | yes | points `#20355F/#ED1979/#A5A5A5`; % labels Segoe UI 10 bold white; legend bottom |
| Revenue BreakDown By Entity | dcColumnStacked100 400×277 | N61:Q64 | yes | `#20355F/#ED1979/#A5A5A5`; inside labels Arial 8 white, unit M; years @varMonth-2..@varMonth |
| Top 5 Customers_Copy_2 | dcBarStacked 400×277 | R72:S77 | yes (Frame1) | `#20355F`; xAxis reversed; yAxis labels off; white inside labels Segoe UI 8, unit K |
| Top 5 Customers / Top 5 Products / KPI Top5_Copy / DChart1 | bar | F70:G75 / C96:D101 / R73:S77 | **no** | spare variants (Top 5 Products uses `#ED1979`; KPI Top5_Copy has Calibri overrides) |
| DChart7 "Variable Cost Monthly Breakdown" | dcAreaMarkers 878×353 | V10:AH11 | **no** | `#20355F` |
| Revenue YOY | dcWaterfall 400×324 | U43:AG44 | **no** | Bar: start `#637381`, end/positive `#20355F`, negative `#DE3618`, subtotal `#DFE3E8`; % labels Segoe UI 7 |

Other components:
- **Frames** (Graphs): `Monthly Revenue Breakdown_Copy` V14:AM32, `Monthly revenue Products` D43:J56, `Revenue BreakDown By Entity_Copy` K43:Q56, `Frame1` U73:Z87, plus 4 unused frames.
- **Buttons:** `Sales Forecast_Button` sits only on `Parameter!C51`, **not placed on the canvas**.
  - Style: bg `#ED1979`, hover `#001C64`, press `#50248F`, radius 4, 16px PNG icon left, 9px white font.
  - Link: `//Models/Jedox Live/Accelerator/Reports/3000/Persona/FP&A Manager/Sales Forecast_FP&A` (ghnt `com.jedox.soa.visiondemo/n434`).
- **Parameter links:** HYPERLINK Prev/Next report formulas at E4/F4 use `SHOWPICT(ResourcesOnePlatform!rngBackWhite)`. That workbook is **not** in the skeleton set.
- **DynaRange:** only the dead one in Tabelle1.

## 7. Data and calculation logic (Graphs)
- **Month keys:**
  - Row 2: `W2 = IF(AND(@varMonth>=2027,LEFT(@varVersion,4)="Fore"),@varMonth-1,…)` gives the version year.
  - Row 1 does the same for the comparison version.
  - Rows 3 and 4 are `W2&"-01"`…`"-12"` (version months) and `W1&"-01"`… (comparison months).
  - Element names are `YYYY-MM`.
- **Monthly revenue block:**
  - `V6 = DATAC(rngDB,"#_Version","Label",@varVersion,rngLanguage)&" "&W2` is the series label.
  - `W6 = PALO.DATAC(rngDB,rngCube,@varVersion,W$3,@varLegalEntity,@varProduct,@varCustomer,"Revenue","Input")`.
  - Row 7 is the same with @varCPVersion and W$4.
- **Doughnut:** `A46 = PALO.SUBSET(rngDB,"Product",1,,PALO.HFILTER(,0,FALSE,,,,,2,2,FALSE),PALO.TFILTER("[^~]"),…)` returns the level-2 product groups as a spilled list. `B46` is the Name attribute and `C46` is DATAC on the year `@varMonth` (C45).
- **Entity 100%:** `M62` is the level-2 Legal Entities and `O61:Q61 = @varMonth-2…@varMonth`. The cube read uses `@varVersion` for **all three years** (see §11).
- **Top 5:**
  - Customers: `F71 = PALO.SUBSET(…"Customer"…, PALO.DFILTER(PALO.SUBCUBE("Sales",@varVersion,@varMonth,@varLegalEntity,@varProduct,,"Revenue","Input"),,5,,,0), PALO.SORT(0,1,…))`. This is a true data-driven top 5.
  - Products: `C97` uses HFILTER levels 3–4 plus `DFILTER(...{">",0}...)` with **no top-N**, so it returns the first 5 non-zero products in sort order (explains the unsorted bars in the screenshot).
  - Switch: `R73 = IF(@cmbTop5="Product",C97,F71)`, `S73 = IF(@cmbTop5="Customer",G71,D97)`.
- **YoY waterfall:** `V40` = current-year months, `V41` = Actual prior year, `V44 = IFERROR((V40-V41)/V40,0)`.
- **Header breadcrumb:** `Parameter!I14 = E14&" | "&E15&" | "&F16&" | "&E17&" | "&E18`. F16 is the Legal Entity Name attribute via `#_Legal Entity`.
- **Write-back:** none. This is a read-only dashboard.

## 8. Exact styling facts (from the file)
- **Font:** `Inter,sans-serif` on every canvas element. Charts use Arial 8 for axes and legend (`#445862`) and Segoe UI for data labels.
- **Header:** `#20355F`, radius 8. Title 22px/600 white. Breadcrumb 11px/500 italic white.
- **ComboBox:**
  - bg `#FFFFFF`, border 1px `#E5E7EB`.
  - Font `#212B36` 12px/500, label 12px/600, labelWidth 90.
  - Picker selected `#EDF5FA`, hover `#E6E8EC`.
- **KPI card:**
  - bg `#FFFFFF`, radius **16**, padding 24, border 1px solid `#ECECEC`.
  - Title `#BFBFBF`/500, value `#212B36`/600, comparison `#919EAB`/600.
  - Indicator greaterThan `#3E8635`, lessThan `#BE0611`, equals `#BC7100`.
- **Bands and panels:** bands `#F5F5F8` radius 12; panels `#FFFFFF` radius 12.
- **Text:** panel title 20px/700 `#ED1979`; year tag 14px/700 `#ED1979`.
- **Chart palette:** `#20355F`, `#ED1979`, `#A5A5A5`; waterfall negative `#DE3618`; gridlines off (`gridLineWidth:0`).

## 9. Macros
- `Module1`: entirely commented. It shows the legacy pattern: an `__open` reading the `rngInitial*` names into `define_variable`, plus `_hide_op_Click` toggling `varPovSMT`.
- `Module2`: `__open` runs `define_variable('varMonth',2014)`. This is a stale hard-coded year; delete it on reuse.
- Real initialization is done by the **workbook open event** (`wbaction` setval v4).

## 10. Retarget guide
1. Make sure a `ResourcesSK` workbook (or your own resource workbook) exists and exposes `rngDB`, `rngDimcustomer`, `rnglegalentity`, `rngInitialPlanningYear`, `rngDimproducts` and `rngLanguage`. Alternatively, replace `Parameter!C4/C6/C7/C8/C12` with literals (e.g. `"localhost/MyDB"`).
2. Set `Parameter!C5` (rngCube) to the fact cube. Replace the hardcoded `"Sales"` in `Graphs!F71` and `C97` (`PALO.SUBCUBE`), and `"localhost/JedoxLive"` in KPI1_Copy.
3. Remap the DATAC argument order in Graphs rows 6, 7, 11, 40, 41, C46, O62:Q64, G71, D97 to the new cube's dimension order. Replace the members `"Revenue"`, `"Variable Cost"`, `"Input"` and `"Actual"`.
4. Re-point each ComboBox `dsrc` dimension name and picklist (Version members, year list 2025–2030). Re-select defaults so `selpath` is valid.
5. Edit each KPI's `prim_viewxml` and `com1_viewxml` (cube, dimension names, measure paths, Value Type path). In the UI, open KPI → Data.
6. Remove the dead objects: Tabelle1 contents, Module2 `__open`, the wbaction `varFCVersion` line and the `#REF!` names.
7. Confirm the Month element naming (`YYYY-MM`) and the level-2 years in your time dimension.

## 11. Gotchas and defects
- **Nav button missing on the canvas:** `Sales Forecast_Button` lives on hidden `Parameter!C51` and is not in `conf.grid`. Add a Button cell to header row r0 to match the screenshot (see the Head of Sales variant).
- **Stale defaults:**
  - `Module2.__open` sets varMonth=2014.
  - rngInitialPlanningYear = `YEAR(TODAY)+1`, so the demo year drifts with the calendar.
  - `Graphs!W1:W2` hard-code `>=2027`.
- **Entity 100% chart:** O62:Q64 read **@varVersion for past years**. Budget 2025 likely does not exist, so the bars become proportions of empty data. Use Actual for years before the plan year.
- **YoY formula:** `V44` divides by the current year instead of the prior year; the correct formula is `(V40-V41)/V41`. The chart is unused but will be copied.
- **Variable Cost row (Graphs row 11):** uses the **comparison-year** month keys (`W$4`) with `@varVersion`; it should use `W$3`.
- **Product Top-5:** not ranked; it needs `DFILTER(...,,5,...)` top-N plus a value sort. The Global standard says to sort bars by value.
- **Hard-wired connections:** KPI1_Copy uses `"localhost/JedoxLive"`; Tabelle1 uses `localhost/VisionDemo`.
- **External dependency:** `ResourcesOnePlatform!…` names (Prev/Next arrows, `_ReportFolder`, `Language`) do not exist in the skeleton set. The Parameter I41:I43 cached values are `#VALUE!`.
- **Cost indicator semantics:** the Variable Cost KPI uses the same "greater = green" indicator theme as revenue. A cost increase shows green, which conflicts with the Global standard (favourable/unfavourable). Invert the themes for cost KPIs.
- **Design deviations:** Inter font (the standard prefers Segoe UI); KPI title colour `#BFBFBF` is low contrast (the standard uses `#6E7881`); no magenta divider under the filters.
- **Typos and leftovers:** sheet "Sales Dahboard"; spacer Labels with hidden text; ~40 duplicate or `#REF!` defined names; Bottom-Up target lists in Parameter.

## 12. Reuse value / when to use
Use this skeleton as the **base for any single-cube executive dashboard** (Family A).

**What to harvest:**
- the header row (title plus breadcrumb Label driven by `rngReportTitle`);
- the 6-ComboBox filter row and its subset formulas (`TFILTER("[^~]")`, `HFILTER` level filters, PICKLIST version lists);
- the KPI card JSON (white/16/24/#ECECEC);
- the comparison-year rule;
- the band → white panel → title row → frame pattern;
- the doughnut, 100% stacked and switchable Top-5 (in-panel ComboBox + IF switch) patterns;
- the diff_hc_conf colour overrides.

For a translated or navigable version, start from `dashboard-head-of-sales.md` instead.
