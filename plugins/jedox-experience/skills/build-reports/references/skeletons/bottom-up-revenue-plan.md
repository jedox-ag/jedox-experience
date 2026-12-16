# Skeleton: Bottom_Up_Revenue_Plan.wss

## 1. Purpose and type

- **What it is:** a Sales bottom-up planning template — a planning input form plus a dashboard header.
- **Style family:** A (Application).
- **Matches screenshots:** "Bottom Up Revenue Planning" and "Bottom Up Input Template".
- **Users plan:** Units and Price per Product (DynaRange over the Product hierarchy) × 12 months for one Version / Year / Legal Entity / Customer.
- **The cube derives:** Revenue, Variable cost and Gross Profit.

## 2. Sheet architecture

| Sheet | State | Role |
|---|---|---|
| `Sales Mid-Term Planning Revenue` | visible | Canvas only: header, 6 ComboBoxes, 4 KPI cards, the grid (via Frame1) and 2 charts. Its single cell is empty. |
| `Tabelle1` | hidden | The planning grid. `Frame1` = `A6:AK29` is projected into the canvas. Also holds legacy duplicate ComboBoxes, `DVal1/3/4/5` and DynaRange1. |
| `Chart` | hidden | Chart source blocks: `C8:O11` (monthly revenue for 3 versions) and `B15:D17` (revenue by product group), for DChart1 and DChart3. |
| `Parameter` | hidden | Config hub: DB, cube, language, initial POV, dimension list, title builder, splash-command picklists, workflow block, navigation buttons. |

`hidesheet` is set at workbook level: `["Tabelle1","Chart","Parameter"]`.

## 3. Model binding

**Connection.**
- `palo_pres` = `["localhost","OnePlatform"]`.
- All data formulas use `rngDB`, which is `Parameter!C4` = `ResourcesSK!rngDB`. The DB name therefore comes from the resource workbook **ResourcesSK.wss**.
- The KPI ViewXML has a hard-coded `<connection>localhost/JedoxLive</connection>`.
- `_gendata` of the legacy ComboBoxes says `localhost/VisionDemo` / `OnePlatform`.
- Effective target is a JedoxLive-family DB.

**Cube** `rngCube` = `Parameter!C5` = `"Sales"`. Dimension order, from the KPI ViewXML and the DATAC argument order:

| # | Dimension | Notes |
|---|---|---|
| 1 | Version | |
| 2 | Month | Time-type, elements `2027`, `2027-01`… |
| 3 | Legal Entity | |
| 4 | Product | |
| 5 | Customer | |
| 6 | Sales Measure | `Units`, `Price`, `Revenue`, `Variable cost per unit`, `Variable cost`, `Gross Profit`; KPI paths `Gross Profit\Revenue` and `Gross Profit\Variable cost` |
| 7 | Value Type | `Input`; consolidation `Adjusted\Input` |

**Attribute cubes used:**
- `#_Version`: `Name`, `Label`, `Stylesheet` (IBCS code PY/AC/FC/BU) and `Actual Months` (number of closed months per forecast version).
- `#_Month`, `#_Product`, `#_Legal Entity`, `#_Sales Measure`.
- `#_Translations` (`Name` × `rngLanguage`) for every UI string.
- `#_Reports` (Name/Path for navigation).
- `#__WF Activity`, `#__WF Task`, `_WF Status (Customer)` (workflow).

**Hard-coded elements:**
- `"Input"`, `"Adjusted\Input"`, `"LC"` (legacy cube only), `"All Customers"`, `"All products"`.
- Measure names in `Tabelle1!AM22:AM27`.
- Picklist versions in each ComboBox.

**Defined names (key):**

| Name | Ref | Role |
|---|---|---|
| rngDB | Parameter!C4 | DB name ← `ResourcesSK!rngDB` |
| rngCube | Parameter!C5 | "Sales" |
| rngLanguage | Parameter!C6 | ← `ResourcesSK!rngLanguage` |
| rngInitialDimCustomer / rngInitialPlanningYear / rnglegalentity / rngDimproducts | Parameter!C7..C10 | Initial POV ← ResourcesSK |
| Dim1..Dim7 | Parameter!C14..C20 | Dimension captions (Version, Month, Legal Entity, Product, Customer, Sales Measure, Value Type) |
| rngReportTitle | Parameter!I14 | Italic header breadcrumb (aliases of all POV vars joined by " \| ") |
| rngTargetList | Parameter!B24:D29 | Splash-command picklist (value / localized label) |
| TIeCmb | Parameter!O26 | Comparison-version alias for KPI "vs" lines |
| rngForecast | constant "Forecast 3+9" | |
| rngWorkflow* (Task/Step/CurrentActivity/IsReadwrite/IsActive/…) | Parameter!C53..C72 | Workflow state that drives Budget input locking |
| rngCheck | Parameter!C92 = 0 | Initial value for `varUnit` |

**Variables and initialisation.**
- **wbaction `open` setval:**
  - `rnglegalentity` → `varLegalEntity`
  - `rngInitialPlanningYear` → `varMonth`
  - `rngInitialDimCustomer` → `varCustomer` (set_empty true)
  - `rngDimproducts` → `varProduct`
  - `rngCheck` → `varUnit`
- `__open` in Module1 is **commented out**, so `varMonthly` and `varWorkflowTask` are never defined.
- `varVersion` and `varCPVersion` come only from the ComboBox `selval` defaults: Budget and Forecast 3+9.

## 4. POV and filter mechanics

All six canvas ComboBoxes share these traits:
- They write `@var` targets (`trgt = @varX`).
- Their labels come from `#_Translations`.
- Style: 180×59, label above, Inter 12, border `#E5E7EB`, picker selected `#EDF5FA` / hover `#E6E8EC`.

| ComboBox | Source | Target | Default |
|---|---|---|---|
| Month | `PALO.SUBSET(rngDB,"Month",1,"Name",HFILTER(,0,FALSE,,,,,2,2,FALSE),TFILTER("[^2023,2024]",1,FALSE),…,SORT(1,2…))` — year level only, excluding 2023/24 | varMonth | 2027 |
| Version | PICKLIST {Budget, Budget Revised, Actual} | varVersion | Budget |
| LegalEntity | SUBSET Legal Entity, TFILTER `[^~]` | varLegalEntity | 11 |
| Customer | SUBSET Customer, TFILTER `[^~]` | varCustomer | All Customers |
| Product | SUBSET Product, HFILTER("All products"), TFILTER `[^~]` | varProduct | All products |
| Comparison Version | PICKLIST {Forecast 3+9, 6+6, 9+3, Target, Strategic, Best, Worst, Budget, Actual} | varCPVersion | Forecast 3+9 |

- **No cascades:** there are no dependent ComboBoxes.
- **Checkbox `CheckBox1` "Variable Cost"** → `varUnit`. It drives `HIDEROW(@varUnit=FALSE)` on rows 25–27 (variable cost rows).
- **Comparison month shift:** a single formula, `IF(OR(LEFT(@varCPVersion,4)="Fore","Actu"),@varMonth-1,@varMonth)`, appears in the KPI com1 ViewXML and in `com1_lbl`. Forecast and Actual comparisons are therefore taken from the **prior year**.

## 5. Canvas layout tree

Root: maxWidth 1400, gap 12, white.

- **r0 header row:**
  - navy `#20355F`, radius `8 8 0 0`, `space-between`
  - Home button 44×35 + LabTitle (22 px, 600, white) + LabTitle_Copy breadcrumb (11 px, italic, 500)
- **r1 filter column:**
  - white, `stickyTop`, **borderBottom 3px solid #ED1979**
  - 6 ComboBoxes at 180 wide, gap 8
- **r2 KPI band:**
  - `#F5F5F8`, radius 12, centred
  - 4 KPI cards of 312×124
- **r3, r5:** 10 px spacer labels (7 px white text = invisible spacers).
- **r4 band (`#F5F5F8`, r12):** CheckBox1 + `Frame1` (the grid), 1330×419, white, r12.
- **r6 band:** two white r12 panels.
  - Panel 1: title label (20 px, 700, `#ED1979`) + year label (14 px, 700 pink) + DChart1 911×300.
  - Panel 2: title (18 px, 600 pink) + year + DChart3 364×300 (≈70/30 split).

## 6. Components

**KPI cards** (Net Revenue, Variable Cost, Gross Profit, Units):
- **Data:** `KPIDATA(1,PALO.VIEW.TABLEXML(rngDB,"Sales",SELF("prim_viewxml")),<M/K format>,{PALO.VIEW.TABLEXML(...com1_viewxml),13,"0.0%"})`.
- **Primary view:** `@var*` POV + fixed Sales Measure + `Adjusted\Input`. The com1 view has the same POV with `@varCPVersion` and the shifted month.
- **Style:** bg `#FFFFFF`, radius 12, border `1px solid #ECECEC`, padding 24, contentHeight 74.
- **Fonts:** title `#BFBFBF`/500, primary `#212B36`/600, comparison `#919EAB`/600.
- **Indicator themes:** > `#3E8635`, < `#BE0611`, = `#BC7100`. Comparison type 1 (variance %, 1 decimal).
- **Number format:** `[>=1000000]#,##0.00,,"M";…"K"`.

**DChart1** (Monthly Net Revenue):
- **Base props:** `dcAreaMarkersStacked` with legacy colours `#057ACE` / `#DFE3E8` / `#094E8A`.
- **The visible look comes from `diff_hc_conf`:**
  - `chart.type: spline`, lineWidth 2, round linecap, markers off
  - series colours `#20355F` / `#ED1979` / `#A5A5A5`
  - `yAxis.gridLineWidth: 0`
- **Source** `Chart!C8:O11`:
  - Row 9: Actual or Forecast 3+9 for `varMonth-1`, depending on `YEAR(TODAY)`.
  - Row 10: the comparison version.
  - Row 11: the selected version. Measure `Revenue`, `Input`.
- **Fonts and legend:** Arial 8 `#445862`, legend at the bottom (-4107).

**DChart3** (Revenue by product group):
- `dcDoughnut`, source `Chart!C14:D17` (Product level-2 SUBSET, `Revenue`, year = `varMonth`).
- White bold labels in %.
- HC override: point colours `#20355F`, (default `#A5A5A5`), `#ED1979`.

**Other components:**
- **Frame1:** `Tabelle1!A6:AK29`, labelled "Bottom Up".
- **DynaRange1** (`Tabelle1!C22:W27`):
  - vertical
  - SUBSET Product with `HFILTER(@varProduct)` and TFILTER `[^~]`
  - drill true, level 2, indent, alias
  - The block repeats 6 measure rows per product.
- **Buttons:**
  - Home: icon PNG, navy r8, hyperlink to a Persona Navigation workbook.
  - Parameter-sheet buttons Dashboard / Top Down Planning: hyperlinks with `ghnt` node ids. These are not in the canvas.
- **Canvas `res` element:** lists `//Models/VisionDemo/…/Top Down Revenue Plan.wss`. This is probably the resource attachment that lets `Parameter` use `'Top Down Revenue Plan'!` names (speculation).

## 7. Data, calculation and write-back logic

**Grid formula pattern** (row 22 = Units, 23 = Price, 24 = Revenue, 25 = Var cost/unit, 26 = Var cost, 27 = Gross Profit):
- **Cell formula:** `J22 =PALO.DATAC(rngDB,rngCube,@varVersion,$J$11,@varLegalEntity,$C$22,@varCustomer,$AM22,"Input")`. `J11` is the year, `L17:W17` the months (`@varMonth&"-"&"01"`), `AM` the measure name and `E` its alias.
- **Write-back:** native DATAC write-back. **No PALO.SETDATA in the grid.** Typing into a DATAC cell writes to the cube.
  - On consolidated cells (year total J or a parent Product) Jedox **splashes** the value to base cells.
  - **Splash commands via data validation:**
    - `DVal1` on `J22,J23,J25` and `DVal3` on `J24` use `rngTargetList`. Values in `Parameter!B24:B30`: `#0` = clear, `##5%` / `##10%` / `##15%` = increase existing values by %, plus `copy …` commands.
    - Localized display labels come from `C24:C30` via `INDEX(R:U, langIdx)`.
- **Calculated rows:**
  - Revenue (row 24), Variable cost (26) and Gross Profit (27) are read straight from cube measures. Calculation is centralised in **cube rules**: Revenue = Units × Price, and so on. The rules are not in the file.
  - Δ columns `X = J−F` and `Y = X/F`; `AA = J−H` and `AB`.
  - **Bug:** AB uses `IF(I22=0,…)`, testing column I, while it divides by H.
- **Comparison columns:**
  - F (previous year) and H (Forecast) read a **different, legacy cube `"Sales Planning"`** with 9 arguments (`…,"LC",$AD22`) and lowercase measures `units` / `Unit price` / `Gross revenue`.
  - These columns are only visible when `@varMonthly` is FALSE.
- **Input locking:**
  - **Base styles:** months M..W are locked (`s43`/`s52`, fill `#E9F3F7`, `locked` default). Year J and January L are **unlocked** (`s42`/`s51`, `locked=false`). Row 25 (`s63`) is unlocked. Revenue and GP rows are locked grey `#F0F0F0`.
  - **Conditional formatting unlocks cells:** `L22:L23 … W22:W23` and `J22:J23` with rule `X$20=TRUE` → dxf `locked=false` + fill `#E9F3F7` (`#DBEEF3` for J and L).
  - **Lock matrix:**
    - row 15 = `#_Version."Actual Months"`
    - row 16 = month index − actual months
    - row 19 = `IF(@varVersion="Budget", rngWorkflowActivityIsReadwrite, monthIdx−actualMonths<1)`
    - row 20 = the CF flag
- **Version handling:**
  - Version picker: Budget / Budget Revised / Actual.
  - Forecast versions lock their actual months via the `Actual Months` attribute.
  - Budget is gated by the Jedox **workflow** (`WORKFLOW_ACTIVITY_IS_READWRITE_` on task `@varWorkflowTask`, step = `@varCustomer`).
- **IBCS scenario markers:**
  - Row 10 holds `PALO.DATAC(rngDB,"#_Version","Stylesheet",version)` → PY/AC/FC/BU. The skeleton reads it without the language argument; a build or retarget writes `PALO.DATAC(rngDB,"#_Version","Stylesheet",version,"~")`, because a `#_Version` with translated attributes has the `#_LANGUAGE` dimension.
  - CF on those cells:
    - PY: grey fill `#A5A5A5`
    - AC: solid `#3F3F3F`
    - FC: black/white
    - BU: thin or medium `#3F3F3F` outline

## 8. Exact styling facts

**Canvas:**
- Navy `#20355F`, pink `#ED1979`.
- Band `#F5F5F8`, radius 12, KPI band padding 8.
- Header radius `8 8 0 0`, filter divider `3px solid #ED1979`.
- Inter for all canvas UI. Title 22/600, breadcrumb 11/500 italic.
- Panel titles 20/700 or 18/600 pink. Year tag 14/700 pink.
- ComboBox text `#212B36` 500/12, label 600/12.

**Grid:**
- Segoe UI 9. Header row `#20355F` fill, white text.
- Page title "Bottom Up Input Template": Segoe UI 18 bold `#ED1979`.
- Input `#E9F3F7`, year input `#DBEEF3`, calculated rows `#F0F0F0` (labels bold).
- Gridlines `#F9FAFB` (thin/medium). Text `#212A36`, % text `#37474F`, % format `0.0%`, numbers `#,##0`.
- Column widths: C 27.3 (Product), E 23.3 (Measure), J 12.9 (Year), K 0.71 (gap), L–W 10.
- Row height 15.

**Charts:** Arial 8 `#445862` axes and legend, no y gridlines.

## 9. Macros (Module1, `require library('workflow')`)

- **`setRange($rangeName,$newValue)`:** writes a value into the cell behind a defined name.
- **`workflow_*_`:** thin wrappers around the Jedox Workflow library (start / disable / suspend / initialise task, root step, current activity, is_active, is_readwrite, next activities, proceed, last event, assignments, history).
  - `workflow_start_task_` reads `rngDB` and the `cmbWFTask` selection and then calls `__recalc`.
- **`implode_array`, `ADD_STRING_TO_ARRAY`:** helpers.
- **`_cmbVersion_Select`:** bound to the legacy `cmbVersion_Copy`. It writes the comparison version into `G15` (Budget when the version is "Bud revised", otherwise "Forecast 3+9").
- **`__open` / `_hide_op_Click`:** commented out.

## 10. Retarget guide

1. Point `ResourcesSK!rngDB` at the new DB (or overwrite `Parameter!C4` with a literal). Set `Parameter!C5` to the cube name.
2. Make the 7-dimension order match the DATAC arguments. Otherwise edit `Tabelle1` row 22–27 formulas and `Chart` rows 9–17. Fix the hard-coded `"Input"` / `"Adjusted\Input"` and the measure names in `AM22:AM27`.
3. In each KPI's `prim_viewxml` / `com1_viewxml`, update the `<cube>`, `<connection>`, dimension names and the measure `basic` paths. The `dsrc` also hard-codes `"Sales"`.
4. Update the ComboBox PICKLISTs (versions), the Month TFILTER (excluded years) and the HFILTER roots ("All products").
5. Make sure the target DB has the `#_Version` attributes `Stylesheet` and `Actual Months`, plus `#_Translations` and `#_Reports`. Otherwise replace those lookups.
6. Replace or remove legacy columns F/H (cube `Sales Planning`) and rows 30–34 (`#_Article`, `'Sales Bottom-Up incl Drivers rework'!`).
7. Re-point Home and nav hyperlinks (`path` + `ghnt` node ids). Fix `NextPath` / `PrevPath`, which still reference `'Top Down Revenue Plan'!`.
8. If no workflow is used, set `Tabelle1!J19:W19` to the version-only logic.

## 11. Gotchas and defects

- **Lock-flag column offset (likely defect):**
  - `Tabelle1!L20 =IF(J$18=J$19…)` and `M20 =IF(K$18=K$19…)`: each month compares the flag **two columns to the left**.
  - Row 18 holds the number `1`, while row 19 returns TRUE/FALSE. A strict comparison makes `1=TRUE` FALSE.
  - Verify the unlock behaviour live. The fix is `L20 =AND($J$18,L$19)`.
- **Base styles bypass the CF lock:** J (year) and L (January) in rows 22–23 are permanently unlocked. Row 25 (var cost per unit) is always open. This matches the earlier "row 25 open" finding.
- **`varMonthly` is never initialised** because `__open` is commented out. It drives every `HIDECOLUMN` toggle in row 12.
- **Lock rows, fixed generically in 1.1 builds:** row 19 = the editable flag of each column, `=AND(OR(@varVersion="Budget",@varVersion="Budget Revised",@varVersion="Target"),L$16>=1)` (J19 without the month test), and row 20 = `=L$19` in the same column. The skeleton compares two columns to the left and Budget depends on a workflow task; without a workflow on the tenant set `rngWorkflowActivityIsReadwrite` (Parameter C58) to `=TRUE` and say so in the delivery.
- **`varWorkflowTask` is never initialised** either. `cmb_WF.selval` is `#¡VALOR!`, so `rngWorkflowActivityIsReadwrite` may error and leave Budget months locked.
- **Unresolved resource references:**
  - `ResourcesOnePlatform!…` (rngComparison icon, rngSeparator, Language, _ReportFolder) is used, but only ResourcesSK is the intended resource.
  - `'Top Down Revenue Plan'!` names appear in `Parameter!I6:I11`, `I31`, `B37:B46`, and `I42:I44` shows `#VALUE!`.
- **Connections conflict:** OnePlatform (`palo_pres`), JedoxLive (KPI ViewXML) and VisionDemo (`_gendata`, `cmb_WF`).
- **Divide check error:** `AB22:AB24` guard on column I but divide by H.
- **Dead or residual content:**
  - `X25:AJ25` uses `$D22` (empty)
  - rows 30–34 are outside the frame
  - legacy ComboBoxes on `Tabelle1` and `Parameter`
  - DVal5 references the undefined name `rngList`
  - `AC21:AC24` uses the undefined `rngHideBikes`
- **Deviations from the UI standards:**
  - Header title is 22 px; KPI comparison grey is `#919EAB` (the standard says `#6E7881`).
  - Hard-coded "Revenue By Products Group" title.
  - Doughnut legend font is Arial while the canvas uses Inter.
  - Grid font Segoe UI 9 is below the standard's 12 px.
  - Comparison picklist mixes forecast and scenario versions.

## 12. Reuse value

- **Use when:** you need an editable Jedox planning grid (Measure × Month per hierarchy member) with KPI header and charts.
- **What to harvest:**
  - **Canvas shell** (r0–r2): header, sticky filter bar with the pink divider, KPI band.
  - **DynaRange multi-row-per-member planning block:** Units / Price / derived rows.
  - **CF-based unlock pattern:** `Actual Months` + workflow gate. Fix the offset first.
  - **IBCS marker CF** driven by the `#_Version.Stylesheet` attribute.
  - **Splash-command picklists** (`#0`, `##5%`, `copy …`) with localized labels.
  - **KPI card JSON** (KPIDATA + 2 ViewXMLs).
  - **dchart + `diff_hc_conf` override** for brand colours and spline lines.

> Build note (2026-11-10): the skeleton's extra input blues (`#DBEEF3`, `#E8F1F5`) are not copied. `wss_retarget.py` turns them into the one `input` token `#E9F3F7`, so every input and year cell has the same blue.
