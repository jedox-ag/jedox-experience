# Skeleton: OPEX_Planning.wss

## 1. Purpose and type

- **What it is:** a cost-centre OPEX planning template (input form) with a KPI header.
- **Style family:** A (Application).
- **Matching screenshots:** none of the 17 match exactly. It is the sibling of "OPEX Forecast" (same header, filter bar and KPI band) and the planning counterpart of the OPEX dashboard.
- **What users plan:** monthly values per Cost Type for one Version / Year / Legal Entity / Cost Center.
- **Extras:** an optional **driver block** ("Adjust Drivers") and a **comment column** stored in the cube.

## 2. Sheet architecture

| Sheet | State | Role |
|---|---|---|
| `Canvas1` | visible | Canvas: header + nav button, 5 ComboBoxes, 3 KPI cards + mini trend chart, Driver frame, Input frame |
| `Tabelle` | hidden | Input grid (`Input` frame = `C8:Y14`), driver grid (`Driver` frame = `C15:X20`), DynaRanges 3/4/5, a legacy `paloview` |
| `Chart` | hidden | Trend chart source `E23:Q25`; legacy OnePlatform labels, ComboBox and close button (`wbcls`) |
| `Parameter` | hidden | DB, cube, initial POV (from ResourcesSK), dimension captions, title, splash lists, KPI names, workflow block |

## 3. Model binding

**Connection.** `palo_pres` = OnePlatform; `rngDB` = `ResourcesSK!rngDB`; KPI ViewXML `localhost/JedoxLive`. One unused KPI reads `@varDB` with a OnePlatform connection.

**Cube.** `rngCube` = `"Cost Center"`. Dimensions, in DATAC order:

| # | Dimension | Notes |
|---|---|---|
| 1 | Version | |
| 2 | Month | |
| 3 | Legal Entity | |
| 4 | Cost Center | |
| 5 | Cost Type | `All Cost Types` › `311` (OPEX lines), `311760` (Marketing), `312` (Finance), drivers `399711/399712/399713` |
| 6 | Value Type | `Input`, `Adjusted`, `Adjusted\Input`, and the string element `Comment` |

**Hard-coded elements:**
- Cost Type codes in `Tabelle!D11:D13`, `B17:B19` and the CF rules (`311710`, `311720`, `311730`, `311740`, `311750`).
- `"All Cost Types"`; `"Actual"`.
- KPI paths `All Cost Types\311\311760` and `…\312\312800`.

**Attribute cubes:**
- `#_Version` (`Actual Months`, `Label`, `Name`)
- `#_Month`, `#_Cost Type`, `#_Translations`, `#_Reports`
- `#_#_DIMENSION_` (dimension caption translation)
- `#__WF Activity`

**Defined names (key; most are duplicated):**

| Name | Ref | Role |
|---|---|---|
| rngDB / rngCube / rngLanguage | Parameter!C4 / C5 / C9 | DB / "Cost Center" / language |
| rngInitialDimLegalEntity / rngInitialPlanningYear / rngInitialDimCostCenter | Parameter!C7 / C8 / C10 | Initial POV ← ResourcesSK (`rngCostCentre`) |
| rngPrevYear / rngActualYear (`_RS`) | Parameter!I18..I22 | Year offsets |
| rngList | Parameter!B23:D29 | Splash list: `#0`, `##5%`, `##10%`, `##15%`, `copy <PY>;Actual withrules`, `copy <AY>;Actual withrules`, `copy <AY>;Budget withrules` |
| KPI1Name..KPI3Name | Parameter!I30..I32 | LOCALIZE("Total Costs"), Cost Type aliases 311070 / 311100 |
| rngWorkflowTask | Parameter!C36 | `"Cost Center Budget "&@varMonth`; workflow step = `@varCostCenter` |
| rngWorkflowActivityIsReadwrite | Parameter!C38 | `WORKFLOW_ACTIVITY_IS_READWRITE_(…)=0` (**inverted**, see §11) |

**Variable initialisation (wbaction `open`).** The setval sets:
- `varPovCC = 1`
- `varLegalEntity`, `varMonth`, `varCostCenter` from the initial ranges
- `varFilter = TRUE`
- `varDB = rngDB`

`__open` in Module1 is commented out.

**Workbook `dict`.** A LOCALIZE dictionary in EN/DE/FR/ES covering "Headcount to FTE Comparison", "Total Costs" and "PY" (VJ / AP / AA).

## 4. POV and filter mechanics

| ComboBox (205×59) | Source | Target | Default |
|---|---|---|---|
| Month | SUBSET Month, HFILTER("All Months",…,2,2) (years), TFILTER `[^2023,2024]` | varMonth | 2027 |
| Version | SUBSET Version (all elements) | varVersion | Target |
| LegalEntity | SUBSET Legal Entity, TFILTER `[^~,Unassigned]` | varLegalEntity | 11 |
| CostCenter | SUBSET Cost Center, **`HFILTER(@varLegalEntity)`**, TFILTER `[^~,Unassigned]` | varCostCenter | 111100 |
| Comparison Version | PICKLIST {Forecast 3+9, 6+6, 9+3, Actual} | varCPVersion | Forecast 3+9 |

- **Cascade:** the **only cascading filter** across the three planning skeletons is Cost Center, which is restricted to descendants of the selected Legal Entity. The file does not reset an invalid `varCostCenter` when the Legal Entity changes.
- **CheckBox1 "Adjust Drivers"** (magenta `#ED1979` box) → `varFilter`. `HIDEROW(IF(@varFilter)<>TRUE)` on rows 16–21 shows or hides the driver block.

## 5. Canvas layout tree

- **r0 header:**
  - navy `#20355F`, radius `8 8 0 0`, 1 px border `#F0EFE7` (top, left, right)
  - Home + title "OPEX Planning" (22/600) + breadcrumb (11 italic)
  - nav `Button1` "OPEX Dashboard" 154×22, **`#F32472`**, radius 8, font 12/400, linking to `…/OPEX Planner/OPEX Dashboard`
- **r1 filters:** sticky, padding-left 52, divider `3px #ED1979`, 5 ComboBoxes.
- **r2 KPI band:** `#F5F5F8` r12. Total Opex, Finance Costs and Marketing Expenses KPIs at 312×122, plus **`Trend Chart` dchart 312×120 in the 4th KPI slot** (as in the Sales Forecast screenshot).
- **r4:** a **white** row containing a column with a 1 px `#F0EFE7` border: CheckBox1 + `Driver` frame 1358×112, r8.
- **r6 band:** `#F5F5F8` with the `Input` frame 1371×344, white r12.
- **Spacers:** r3 and r5 are 10 px.

## 6. Components

**KPI cards.**
- **Measures:** Version / Month / Legal Entity / Cost Center from `@vars`; Cost Type = all (Total Opex), `311\311760` (Marketing) or `312\312800` (Finance); Value Type `Adjusted\Input`.
- **Comparison:** `@varCPVersion` for `@varMonth-1`, **always the prior year**.
- **Style:** bg `#FFFFFF`, radius 12, no border, padding 24. Title `#BFBFBF`/500, primary `#212B36`/600, **comparison `#6E7881`/500** (matching the Global standard). Indicator `#4FB83C`.
- **Unused greige variant** `Personnel_cost_Copy_Copy_3` (not on the canvas): bg **`#F0EFE7`**, title `#6E7881` — the Global-standard KPI look.

**Trend Chart** (dchart).
- Base `dcLineMarkers` with series colours `#20355F` / `#ED1979`.
- `diff_hc_conf`: `chart.type spline`, **x and y labels disabled** (sparkline style), legend at the bottom.
- **Source** `Chart!E23:Q25`: monthly All Cost Types `Adjusted` for `@varVersion` and `@varCPVersion`.

**DynaRanges** on `Tabelle`, vertical, alias and indent:

| DynaRange | Row | Members |
|---|---|---|
| DR5 | 11 | `HFILTER("311",…,2,3)` + TFILTER `[^Marketing Expenses]` (OPEX lines, levels 2–3) |
| DR4 | 12 | `HFILTER("311760")` (Marketing) |
| DR3 | 13 | `HFILTER("312")` (Finance), drill level 3 |

**Other:**
- `paloview` (legacy OnePlatform paste-view definition, area `C11:Q27`) — not used.
- `res` points to the OnePlatform Sales Dashboard v3 (copy origin).

## 7. Data, calculation and write-back logic

**Grid columns.**
- E: Actual for `@varMonth-1`, read-only.
- G..R: 12 months (`T7&"-01"`…).
- T: year total.
- V: variance %.
- X: **comment**.
- Y: base-level flag `PALO.ELEVEL(…"Cost Type",$D)=0`.
- AA: comparison-version year value (hidden helper).

**Write-back.**
- Native DATAC write-back: `PALO.DATAC(rngDB,rngCube,@varVersion,G$7,@varLegalEntity,@varCostCenter,$D11,"Input")`. Year (T) and consolidated rows splash.
- `rngList` splash commands are attached by DVal1 to `T11:T13`.
- **Comments** are written as text into Value Type `"Comment"` (`X11`, unlocked, text format `@`). This is a cell-comment-in-cube pattern.

**Drivers.**
- Rows 17–19 hold Cost Types `399711..399713`, as DATAC inputs on `Input`.
- Rule-driven accounts `311710` / `311720` are locked white in the input grid (CF), which implies cube rules derive them from the drivers. The rules are not in the file (speculation).

**Locking: an inverse pattern to Bottom-Up.**
- The input base style is **unlocked**: `s24`/`s25`/`s31`/`s36` with fill `#E9F3F7` and `locked=false`.
- **CF rules lock cells** (dxf `locked=true`):

| Rule | Range | Locked look |
|---|---|---|
| `$Y11=FALSE` (consolidated) | G11:R11, T11 and G13:R13, T13 | grey `#F0F0F0` |
| `$D11="311710"` / `"311720"` (driver-calculated) | | white |
| Forecast actual months, **hard-coded** per version (FC 3+9 → G:I, 6+6 → G:L, 9+3 → G:O) | rows 311730/40/50 and the Marketing row 12 | `#F9FAFB` |
| `G$3=TRUE` | driver rows G17:R19 | lock flag from row 3: `IF(Budget, rngWorkflowActivityIsReadwrite, monthIdx−ActualMonths<1)` |

**Variance.** `V11 = IFERROR(IF(E11=0,0,(T11-AA11)/T11),0)` — the guard and the denominator are wrong (see §11).

## 8. Exact styling facts

- **Canvas:** navy `#20355F`; divider `#ED1979`; band `#F5F5F8` r12; panel border `#F0EFE7`. Nav pill `#F32472` (differs from `#ED1979`). Inter.
- **Grid:**
  - Segoe UI 9. Header row 9: white fill, bold `#212236`, **1 px black bottom border** (s14/s18) — the OPEX Forecast screenshot header style.
  - Input `#E9F3F7` with **white medium gridlines**; locked consolidated `#F0F0F0`; locked actuals `#F9FAFB`.
  - Formats `#,##0` and `0.0%`.
  - Default row height **27.75**, a roomier grid than Bottom-Up's 15.

## 9. Macros (Module1)

- `require library('workflow')`, with the same `workflow_*_` wrappers and `implode_array` / `ADD_STRING_TO_ARRAY` as Bottom-Up.
- `__open` and `_hide_op_Click` (varPovCC) are commented out.

## 10. Retarget guide

1. Point ResourcesSK (`rngDB`, `rngCostCentre`, language, initial year/LE) at the new DB; set `Parameter!C5`.
2. Check the 6-dimension order of the Cost Center cube and the Value Type elements `Input`, `Adjusted`, `Comment`.
3. Replace the Cost Type codes in `Tabelle!D11:D13` (DynaRange roots), `B17:C19` (drivers), the CF formulas, the KPI ViewXML paths and `Parameter!I31:I32`.
4. **Replace the hard-coded forecast-month CF** with the `Actual Months` flag already computed in `Tabelle!G2:T3`, using one rule `G$3=TRUE` for all rows.
5. Update the `localhost/JedoxLive` literals (`Tabelle!D17:D19`, KPI `<connection>`). Remove the `paloview`, the legacy `Chart` form elements and `Chart!E20:Q21` (9-argument legacy cube).
6. Re-point the Home and OPEX Dashboard hyperlinks. Adjust the workflow task naming in `Parameter!C36`.

## 11. Gotchas and defects

- **Inverted workflow flag:** `rngWorkflowActivityIsReadwrite` here is `…=0` (TRUE = *not* writable), while Bottom-Up's identically named range is `…=1`. The CF lock logic compensates, so it works, but copying the range between skeletons silently inverts locking.
- **Hard-coded actual-month locks** for specific Cost Types only. The Finance row 13 never locks actual months. Forecast versions are matched by name strings.
- **Variance %** (`V11:V13`) divides by the plan (T) instead of the comparison (AA), and guards on Actual (E).
- **Cost Center reset:** CostCenter is filtered by Legal Entity, but a stale `varCostCenter` is not reset when the Legal Entity changes.
- **Odd hide formula:** `HIDEROW(IF(@varFilter)<>TRUE)` (an IF with one argument) works but is fragile; use `HIDEROW(NOT(@varFilter))`.
- **Broken or legacy items:**
  - many `#REF!` names (`rTextFilter`, `rngPrevVersion`, `rngComparisonKPI`, `rngVersionKPI`, DVal1 location)
  - `Chart!B2:Q2 HIDECOLUMN(#REF!)`
  - `@Monthly` (undefined variable) in `Chart!B12`
- **Deviations from the UI standards:**
  - Nav pill `#F32472` instead of `#ED1979`.
  - The comparison year is always n−1, even for Actual or Budget comparisons.
  - Grid font 9 px.
  - Version ComboBox lists every Version element, including scenarios, with no picklist.

## 12. Reuse value

- **Use when:** you need a cost-centre or OPEX planning grid with an optional driver block and comments.
- **What to harvest:**
  - **Cascading Cost Center ComboBox** (`HFILTER(@varLegalEntity)`).
  - **Three stacked DynaRanges** for sectioned account blocks.
  - **Comment-in-cube column** (Value Type `Comment`).
  - **Show/hide driver block** via a checkbox variable.
  - **Unlocked-base + CF-lock pattern.** It is more robust than Bottom-Up's lock-by-default plus CF unlock.
  - **Sparkline dchart** in a KPI slot (`diff_hc_conf` labels disabled).
  - **LOCALIZE dictionary (`dict`)** and `#_#_DIMENSION_` caption translation.
