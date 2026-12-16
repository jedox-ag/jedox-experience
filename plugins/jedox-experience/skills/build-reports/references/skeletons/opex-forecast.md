# Skeleton: OPEX_Forecast.wss

## 1. Purpose, type, family
This is an OPEX rolling-forecast planning report: KPI cards, a tabbed variance/trend/bridge chart and three planning grids. It is a Canvas screen in **family A** (navy header with italic POV subtitle, magenta nav button, white KPI cards on a #F5F5F8 band).

It matches screenshots 6 and 7 ("OPEX Forecast", Bridge and Variance tabs). The file is the OPEX retarget of the Sales Forecast skeleton, and Sales leftovers remain (see §11).

## 2. Sheet architecture
| Sheet | State | Role |
|---|---|---|
| Opex Forecast | visible | Canvas only: 0 cells. Holds 14 formel, 3 kpi, 1 conf (grid) and 1 res. |
| Tabelle1 | hidden | Planning grids, embedded via 3 frames: OpexFC A18:T27, CustomerFC A29:T33, ArticleFC A34:T38. Also helper rows 8–17, splash helpers U–AM, and the legacy DChart1. |
| OPEX Charts | hidden | TAG/VALUE feed A25:B129 plus the **wgtOpexCharts** widget (the one on canvas). |
| Monthly Variance / YTD Trend / OPEX Bridge | hidden | Older single-chart widgets (wgtMonthlyVariance/wgtYTDTrend/wgtOpexBridge) with their own feeds. **Not on canvas.** |
| Heatmap | hidden | dcHeatmap DChart2_Copy, Top-10 cost centres × cost types. **Not on canvas.** |
| Chart1 | hidden | 6 legacy dcharts (Line, ColumnClustered, LineMarkers). **Not on canvas.** |
| Sheet1 / Sheet2 | hidden | Scratch: Month DynaRange, and a paste view on `$B$6`. |
| Parameter | hidden | Connection, dims, POV variables, splash lists, titles, KPI labels. |

The workbook `hidesheet` element hides 10 sheets. The `wbaction` open event runs `setval rngPlanningYear → @varMonth`.

## 3. Model binding
**Connection.** The palo_pres element is `["localhost","JedoxLive"]`. `rngDB = Parameter!C4 = ResourcesSK!rngDB`, an external name in the ResourcesSK resource workbook.

**Cube.** `rngCube = "Cost Center"`. From the KPI viewxml, its dimensions in order are Version, Month, Legal Entity, Cost Center, Cost Type, Value Type.

**Hardcoded elements:**
- Grid rows use Cost Type `"311"` and Value Type `"Input"`.
- KPIs use `All Cost Types`, `All Cost Types\311\311710` and `\311730`.
- Value Type is `Adjusted\Input` (KPI 1 and 3) or the default (KPI 2).
- The bridge uses cost types 311710+311720 (Personnel), 311730 (Operating Expenses), 311760 (Marketing), 311740 (Facilities) and 311750 (Utilities). "Other" is the residual.
- Version names are `Budget`, `Actual`, `Forecast 3+9/6+6/9+3`.
- Month elements are `YYYY` (year), `YYYY-MM`, `YYYY-MM_YTG` and `YYYY_RS`. `U13 = @varMonth&"-~"` refers to an element whose meaning is unverified.

**Attribute cubes used:**
- `#_Translations` (all labels)
- `#_Version` (Name, Stylesheet, Label, "Actual Months", AIssisted attributes)
- `#_Month` (Name, PreviousMonth)
- `#_#_DIMENSION_` (dimension captions)
- `#_Legal Entity` and `#_Cost Type` (Name)

**Key defined names (all on Parameter):**
| Name | Ref | Meaning |
|---|---|---|
| rngDB / rngCube | C4 / C5 | connection / cube |
| rngLanguage | C10 → ResourcesSK!rngLanguage | login language |
| rngInitialPlanningYear | C8 → ResourcesSK | default year |
| rngInitialForecastYear | C9 → **ResourcesOnePlatform**!rngInitialForecastYear | broken external |
| rngPlanningYear | C11 = rngInitialPlanningYear−1 | open-event value for @varMonth |
| Dim1..Dim7 / DimNName | D14:D20 / F14:F20 | translated dimension captions |
| rngForecastActualMonth | I19 = `#_Version."Actual Months"` of @varFCVersion | actuals split |
| rngForecastMonth / rngLastActualMonth | I20 / I21 | first forecast month / previous month |
| rngFC39 / rngFC66 / rngFC93 | B24:D28 / B31:D36 / B40:D46 | data-validation splash command lists |
| rngReportTitle | I14 = TleVersion & " \| " & TleYear & " \| " & TleLE | header POV subtitle |
| TIeCmb | I51 = comparison-version label | KPI comparison caption |
| SetValue | I25 = IF(I24,0,1) | toggle used by hide button |
| rngConVersion | B54:B56 | Budget / FC3+9 / FC6+6 list |

**Variables:** @varFCVersion, @varCPVersion, @varMonth, @varLegalEntity, @varCostCenter, @varPovSFT, @varYE, @varIncrease, @varTargetReport. The PHP `__open` is commented out, so initialisation comes only from the wbaction plus each ComboBox's stored `selval`.

## 4. POV / filters (canvas row r1, sticky, `borderBottom 3px solid #F15199`)
| ComboBox (name) | Source | Target | Default |
|---|---|---|---|
| Month | `PALO.SUBSET(rngDB,"Month",1,{"Name","Name"},PALO.HFILTER("All Months",0,TRUE,1,,,,1,2,FALSE),PALO.TFILTER("[^2023,2024,2025]",1,FALSE),…)`, i.e. years only, excluding 2023–25 | @varMonth | 2026 |
| Version | Version subset, `PICKLIST({"Forecast 3+9","Forecast 6+6","Forecast 9+3"},3)` plus a negative TFILTER | @varFCVersion | Forecast 3+9 |
| LegalEntity | Legal Entity, `TFILTER("[^~]")`, alias Name | @varLegalEntity | 11 (/Total Group/11) |
| **Measure** (caption: Cost Center) | Cost Center subset `[^~]` | @varCostCenter | All Cost Centers |
| Comparison Version | `PICKLIST({"Budget","Actual","Strategic","Best","Worst"},4)` | @varCPVersion | Budget |

Labels come from `PALO.DATA(rngDB,"#_Translations","Name","<key>",rngLanguage)`.

The hidden sheet also has combos (cmbPY, ComboBox1 Product, ComboBox2 Sales Measure) bound to @varProduct/@varSalesMeasure. These are dead (Sales leftovers). There are no cascades; all selectors are independent.

**ComboBox style (exact):**
- Size 205×59 (label on top).
- Font Inter 12, weight 500, #212B36; label weight 600, left-aligned.
- Border 1px #E5E7EB, background #FFFFFF.
- Picker states: selected #EDF5FA, hover #E6E8EC.

## 5. Canvas layout tree
Root: maxWidth 1400, bg #FFFFFF, hgap/vgap 12, centred, wrap. Children in order:
- **r0: header.**
  - Row bg #20355F, radius 8 8 0 0, padding 3 15 1 10, space-between, 1px #000 top/bottom borders.
  - Left group (align flex-end):
    - Home button (44×35, hidden): links to Persona Navigation.
    - lbl_Opex: Inter 22/600 white, text from the `#_Translations` key "OPEX Forecast".
    - lbl_Sbtitle: Inter 11 italic 500 white = rngReportTitle.
  - Right: btnOpxDashboard (207×25, `display:false`, i.e. hidden).
- **r1: filter row.** Padding 12 12 12 46, ComboBox gap 24, sticky top, 3px #F15199 underline.
- **r2: KPI + chart band.**
  - Band #F5F5F8, radius 12, padding 8.
  - A column of 3 kpi cards (240×124 each).
  - The widget `wgtOpexCharts` (1036×400).
- **r3, r5, r7, r9:** spacer Labels, 767×10 and hidden. A spacing hack.
- **r4, r6, r8:** each is a band (#F5F5F8, radius 12, padding 12) holding one frame:
  - **OpexFC** (1318×152): version grid.
  - **CustomerFC** (1320×69): Cost-Center DynaRange.
  - **ArticleFC** (1320×63): Cost-Type DynaRange.
  - Frame style: bg #FFFFFF, radius 12, `borderTop/Bottom 2px solid #F0EFE7`.

## 6. Components
**KPI cards** (kpi Total Opex / "Units" / "Units_Price"; the internal names are Sales leftovers).
- **Titles:** Total Opex / Personnel Costs / Operating Expenses, each from #_Translations. KPI 3 has an IFERROR fallback.
- **Data source (`dsrc`):**
  ```
  =KPIDATA(1,PALO.VIEW.TABLEXML(rngDB,"Cost Center",SELF("prim_viewxml")),
    "[>=1000000]#,##0.00,,""M"";…K…;#,##0.00",
    {PALO.VIEW.TABLEXML(rngDB,"Cost Center",SELF("com1_viewxml")),13,"0.0%"})
  ```
- **prim_viewxml** uses @varFCVersion. **com1_viewxml** is identical except for @varCPVersion.
- The comparison label `com1_lbl = TIeCmb&" "&@varMonth` yields "vs 19.89M Budget 2026".
- **Style:** bg #FFFFFF, radius 12, padding 24, border 1px #ECECEC.
  - Title #BFBFBF w500; primary #212B36 w600; comparison #919EAB w600.
  - Indicator themes: greaterThan #3E8635, lessThan #BE0611, equals #BC7100. Comparison shows indicator, symbol and variance with 1 decimal.

**Widget wgtOpexCharts** (custom HTML, `dsrc =$A$25:$B$129`, transparent).
- Pure inline SVG, no external library.
- One widget holds three charts. **The tab mechanism is client-side:** `var CHART='var', KEYS=['var','trend','bridge']`. `toggle(w)` draws a pill group: container #F1F3F6 with border #E6E8EC and rx 13; the active pill is #20355F with white 12/600 text; inactive text is #637381. `draw` binds `onclick` on `[data-chart]` and re-renders. There is no Jedox round-trip and no variable.
- **Feed:** `__exec(params)` → `parseParams` builds a tag→value map from the A/B pairs.
  - Tags FCV, CPV, ACTV, BUDV, YEAR, ACTM, M1..12, ACT1..12, FC1..12, BUD1..12, CP1..12, VAR1..12 (=FC−CP, blank if FC=0), CPT, FCT, L1..6/C1..6/F1..6/D1..6, LANG.
  - **ACTM is parsed from the version name** (`"Forecast 3+9"` → 3).
- **Variance view:** VARn bars. A dashed split line at ACTM, with "← Actuals / Forecast →" spans.
- **Bridge view:** CPT total → 6 deltas → FCT total, where the deltas are L1–L5 named cost types and "Other" = total − sum. The residual means it always reconciles.
  - Totals are navy #20355F with bold 15px labels.
  - Deltas: ≥0 green #2FA67A, <0 pink #E0478E. Connectors are #B8C0CA dashed.
  - Axis zoomed with `niceStep`. Units M/K come from `unitFor`.
- **Palette:** navy #20355F, bar #2E4C80, mag #ED1979, pink #E0478E, green #2FA67A, ink #212B36, sub #637381, muted #919EAB, grid #EEF0F3, zero #AEB6C1, budget #A0A8B4, cmp #7FB8E6, actBg #EEF1F6, fcBg #FDEFF5, border #E6E8EC, split #5B6B7F.
- **Card:** white, rx 12, stroke #E6E8EC. Title 20/700, subtitle 13.5 #637381. Legend 12.5px with swatches: box 22×12 rx 2, line 2.5px, dashed `6,4`.
- **Font:** `Inter,'Segoe UI','Hiragino Sans','Yu Gothic',Meiryo,'Noto Sans JP',Arial,sans-serif`.
- **i18n:** month names and strings in en/fr/es/it/ja via LANG=rngLanguage; decimal comma is supported.
- **Robustness:** `num` handles locale separators, `isBlank` treats `#…` errors as blank, there is a resize handler, and a try/catch shows an inline error.

**DynaRanges (hb):**
- DynaRange1: `B31:S31`, Cost Center subset `[^~]`, drill, indent, alias Name, level 1.
- DynaRange4: `B37:S37`, Cost Type `HFILTER("All Cost Types",…)`.

**Buttons:**
- btnOpxDashboard: #ED1979, hover #B2135B, press #770D3D, radius 8, Inter 12/500 white, 20px PNG icon. Its hyperlink action uses `ghnt` group/hierarchy/node ids.
- Tabelle1 also holds:
  - "Predictive Forecast": macro `Module1.Button_Hyperlink_Predictive`.
  - hide_op_Copy: `setval SetValue → @varPovSFT`.
  - CheckBox1/2: @varYE and @varIncrease, visible only if `@varMeasure="Units"`, which is a dead condition.
  - "copy to FC…" buttons: `setval Tabelle1!S25 → U29/U32/U35`.

## 7. Data, calculation and write-back
**Version grid (Tabelle1 rows 19–26):**
- Rows: Budget (A21/$A$21), Actual (B22), FC3+9 (Z24), FC6+6 (Z25), FC9+3 (Z26).
- Every cell is `PALO.DATAC(rngDB,rngCube,<ver>,F$15,@varLegalEntity,@varCostCenter,"311","Input")`, where F15:Q15 = `@varMonth&"-"&MM`. The Year column S uses `$C21 = @varMonth`.
- **Write-back** is plain cell entry into **unlocked** styles s32/s33/s34/s39, filled #E8F1F5:
  - FC3+9: I24:Q24 (Apr–Dec)
  - FC6+6: L25:Q25 (Jul–Dec)
  - FC9+3: O26:Q26 (Oct–Dec), plus the Year cells S24:S26, which splash
- **Splash helpers:** data-validation lists rngFC39/66/93 on the forecast cells offer:
  - `#0` (delete)
  - `##5%` / `##10%` / `##15%` (increase)
  - `copy Budget withrules`
  - `copy "Forecast 3+9" withrules`

  Labels are localised via INDEX(M:R, language column T24). The exact command semantics are Jedox's data-entry/splash syntax and should be verified against the Jedox KB before reuse.
- **Year-End goal seek** (columns U–X, shown when @varYE or @varIncrease is set):
  - U is the year-end value.
  - V = `HYPERLINK("SELF",rngStart,"Splash#simple", AH&" like Budget", AI, "#0", $U, 0, "@varYE")`, where AH = U−S (delta), AI = the YTG node (`YYYY-04_YTG`/`-07_YTG`/`-10_YTG`) and AF = the YTG element.
  - Interpretation (speculative on argument semantics): a HYPERLINK value-transfer pushes the delta onto the YTG consolidation as a proportional splash, then resets @varYE.

**IBCS markers:**
- Column D (and AB) = `PALO.DATAC(rngDB,"#_Version","Stylesheet",<version>)` in the skeleton; a build or retarget writes `PALO.DATAC(rngDB,"#_Version","Stylesheet",<version>,"~")` (the language argument, as every attribute read). Its style s21 has numFmt `;;;`, so the text is hidden.
- Conditional formatting paints the cell by code: AC = solid #3F3F3F, PY = solid #A5A5A5, BU = outlined #3F3F3F border, FC = lightDown hatch (black).
- The visual is therefore driven by the **Version attribute "Stylesheet"** in the model. New models must carry this attribute.

**Other conditional formatting:**
- Actual-month values are bold (`<>0` → dxf1).
- The selected forecast row's label is bold (`$Z24=@varFCVersion`).
- Actual months in the CC and Cost-Type rows get a white fill when `F$9<=0`, where F9 = month index − Actual Months. Forecast months keep the #E8F1F5 input blue.

**Visibility switches:** `HIDEROW`/`HIDECOLUMN` formulas in row 1 and column A drive POV toggles (@varPovSFT, @varYE, @varIncrease).

**Heatmap (unused):**
- Cost Centers are selected with `PALO.SUBSET(…HFILTER(,0,FALSE,2),…,PALO.DFILTER(PALO.SUBCUBE("Cost Center",@varFCVersion,@varMonth,@varLegalEntity,,"All Cost Types","Input"),,10,…))`, which gives a dynamic Top-10 plus a "Rest" column.
- Colour stops: 0.25 #F0EFE7 → 0.75 #D41C86 → 1.0 #5D3E98. Labels use `color:"contrast"`.

## 8. Exact styling facts
- **Canvas:** header #20355F; band #F5F5F8 with radius 12; frame borders 2px #F0EFE7; filter underline #F15199 (other skeletons use #ED1979); maxWidth 1400.
- **Grid cells:**
  - Segoe UI 9, #212A36, right-aligned, `#,##0`.
  - Input fill #E8F1F5, unlocked. Cell borders thin #F9FAFB.
  - Year total fill #F0F0F0, bold. Actual-row conditional format fill #F2F2F2, bold.
  - DynaRange cost-type rows #DFE3E8 (s50). Month headers Segoe UI 9, right. Title Segoe UI 12 #212A36.
- **KPI:** see §6.
- **Buttons:**
  - Magenta #ED1979, hover #B2135B, press #770D3D, r8.
  - Blue utility buttons #057ACE (hover #1984D2), Segoe UI 8–9.

## 9. Macros (Module1, PHP)
- `Button_Hyperlink_Predictive` → `__hyperlink('B8')`. B8 = HYPERLINK to "Sales Predictive Forecast.wss" in a new window. This is Sales-specific.
- `_Prediction_getVariables` builds the AIssisted variables from `#_Version` attributes ("AIssisted numValues", "AIssisted ForecastMonth", "AIssisted time_rollingForecast") plus `*_YTG` periods.
- `_Prediction_Click_first_col` calls `integrator_start_job('com.jedox.presales.oneplatform~Forecast_Adaptable_Dimension8','MainJob',vars,…,'http://127.0.0.1:7775')` and then `__recalc`.
- `_Prediction_Click_clear` runs ClearJob of `TimeSeries_SalesForecast_Prediction`.
- `return_msgbox` repeats the variable builder.
- **Defect:** `$statusCell` is undefined in the catch blocks.
- `__open` and `_hide_op_Click` are commented out.

## 10. Retarget guide
1. On Parameter, set C4 (or the ResourcesSK!rngDB link) and C5 = the target cube. Fix C9 (ResourcesOnePlatform link).
2. Confirm the cube has the dimension order Version, Month, LE, CostCenter, CostType, ValueType. Otherwise re-sequence every `PALO.DATAC` in Tabelle1 rows 21–37, OPEX Charts B43:B128 and Heatmap.
3. Replace the hardcoded Cost Type `"311"`, `"All Cost Types"`, 3117x0 codes and Value Type `"Input"` / `Adjusted\Input`. This applies in Tabelle1, the feed (rows 105–127, L1–L6 labels) and **all three KPI viewxml** (prim and com1).
4. Update the version names in Z21:Z26, the PICKLISTs, rngFC* labels and rngConVersion. Ensure `#_Version` has the attributes Stylesheet (AC/PY/BU/FC), Label and "Actual Months".
5. Month naming must be `YYYY`, `YYYY-MM`, `YYYY-MM_YTG`. Otherwise change F15:Q15, U13, AF24:AF26 and the feed rows 31–90.
6. Edit the `#_Translations` keys, or replace them with literals.
7. Retarget button hyperlinks (`ghnt` n-ids are server-specific) and the canvas `res` path.
8. Delete the unused sheets (Chart1, Heatmap, Monthly Variance, YTD Trend, OPEX Bridge, Sheet1/2) or keep them deliberately.

## 11. Gotchas and defects
- **The KPI cards and the version grid don't reconcile.** The KPIs use `All Cost Types`; the grid uses Cost Type `311`, and the CC and Cost-Type frames use `All Cost Types`. That explains the screenshot's 18.56M vs 18,172,898.
- **Cost semantics are inverted:**
  - The KPI indicator shows greaterThan as green #3E8635.
  - The bridge colours cost increases green and decreases pink.

  For OPEX both are adverse/favourable inverted, which breaks the Global standard's business-meaning rule.
- **ACTM is derived by text-parsing the version name.** Use `#_Version."Actual Months"`, which Parameter!I19 already reads.
- **Sales leftovers:**
  - KPI names "Units"/"Units_Price".
  - The combo named "Measure" that is really Cost Center.
  - Frames "CustomerFC"/"ArticleFC".
  - KPIGrossRevenue etc. on Parameter.
  - `#_Customer`/`#_Article` lookups (AH55, AH61), `@varSalesMeasure`/`@varMeasure` conditional formatting.
  - The Predictive button pointing to Sales Predictive Forecast.
  - Comparison dims list "Sales Measure".
- **Heatmap `S5`** passes the cost type (G5) into the Cost Center slot and `"All Cost Types"` into Cost Type. The arguments are swapped.
- **Broken external refs:** `ResourcesOnePlatform!rngInitialForecastYear`, and `rngForecastMonth` referenced but not defined consistently. The macro catch blocks use undefined `$statusCell`.
- **Hidden header button and spacers.** The nav button is `display:false`, so the screenshot's "OPEX Dashboard" pill is off in this skeleton. Spacer Labels (767×10) stand in for real gaps.
- **Inconsistencies:**
  - Filter underline #F15199 vs #ED1979 elsewhere.
  - The header row has 1px black top/bottom borders.
  - Two fonts: Inter (canvas/widget) and Segoe UI (grid). The Global standard allows two.
- **Version-row input ranges are hard-wired by column**, so changing Actual Months doesn't move them. The white-fill conditional format only applies to the CC and Cost-Type rows.

## 12. Reuse value
**Harvest:**
- The **tabbed SVG chart widget** (variance with actual/forecast split, YTD trend, residual-reconciled bridge) and its TAG/VALUE feed sheet. It is the best Jedox-native multi-view chart pattern.
- The **IBCS version-marker technique** (attribute + `;;;` + conditional format).
- The **version grid with forecast-month input styling**.
- Splash-command data-validation lists and the year-end goal-seek.
- The KPIDATA/viewxml KPI card with comparison.

**Use when:** building any rolling-forecast (3+9/6+6/9+3) planning screen over a cost or revenue cube with version comparison. Fix the cost-sign semantics and the KPI/grid anchor first.

> Build note (2026-11-10): the skeleton's extra input blues (`#DBEEF3`, `#E8F1F5`) are not copied. `wss_retarget.py` turns them into the one `input` token `#E9F3F7`, so every input and year cell has the same blue.
