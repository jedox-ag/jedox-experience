# Skeleton: Top_Down_Revenue_Plan.wss

## 1. Purpose and type

- **What it is:** a top-down revenue target-setting template.
- **Style family:** A (Application).
- **Matching screenshot:** "Top Down Revenue Targets".
- **What users do:**
  - Set 3 years of Target (year n, n+1, n+2) per Customer hierarchy node, against AC (n−2) and the Forecast (n−1).
  - Enter targets by typing a value or by picking a **splash command** (Increase 5/10/15 %, Copy Actual/Forecast/Target, Delete) on consolidated cells.
- **Supporting views:** the 3-year revenue trajectory widget with narrative and CAGR, growth by customer region (column chart), and revenue mix (doughnut).

## 2. Sheet architecture

| Sheet | State | Role |
|---|---|---|
| `Top Down revenue` | visible | Canvas: header with nav pill, 7 ComboBoxes, 4 KPI cards, plan-table frame, widget, 2 charts |
| `Tabelle1` | hidden | Plan table, `Frame_PlanTable` = `A8:Z14`; DynaRange1 on `B13:Y13`; splash picklists DVal1/4/8/10 |
| `Graphs` | hidden | DChart1 (`C7:F10`, region × 3 years); DChart2 (`C43:D46`, doughnut); DChart3 (`D24:G25`, area, **not placed** on the canvas) |
| `Parameter` | hidden | Config, navigation, title, splash lists (`rngTargetList*`), CAGR + **PALO.SETDATA** (rows 53–60) |
| `Revenue Trajectory` | hidden | Custom HTML widget `RevenueTrajectory` with a TAG/VALUE feed in `A1:B10` |

## 3. Model binding

**Connection and DB.**
- `palo_pres` = `["localhost","OnePlatform"]`.
- `rngDB` = `Parameter!C4` = `ResourcesSK!rngDB`.
- `rngCube` = `Parameter!C5` = `"Sales"`. The dimension order is the same 7-dimension Sales cube as Bottom-Up: Version, Month, Legal Entity, Product, Customer, Sales Measure, Value Type.
- Hard-coded `localhost/JedoxLive` appears in the KPI ViewXML, in `Tabelle1!F4` (`PALO.EALIAS`) and in `Graphs!C8:C10`.
- `Parameter!C64` points at another DB: `Emma Deluxe/VisionDemo`.

**Elements hard-coded:**
- Versions: `"Actual"`, `"Target"` (`Tabelle1!J4`, `N4`, `V4`), and forecast names in DVal2/DVal8.
- Customer nodes: `"External"` (HFILTER in Graphs).
- Measures: `"Revenue"`, `"CAGR"`.
- Value types: `"Input"`, `"Adjustment"`, `"Adjusted\Input"`.

**Defined names (key).** Most names are defined **twice**, because the workbook was merged from a copy.

| Name | Ref | Role |
|---|---|---|
| rngDB / rngCube / rngLanguage | Parameter!C4 / C5 / C10 | DB, cube, language ← ResourcesSK |
| rngInitialDimLegalEntity / rngInitialDimCustomer / rngInitialPlanningYear / rngDimproducts / rngInitialForecastYear | Parameter!C7 / C6 / C8 / C11 / C9 | Initial POV ← ResourcesSK |
| rngPrevYear / rngActualYear / rngTargetYear_n1 / rngTargetYear_n2 | Parameter!I21..I24 | `@varMonth-2` / `-1` / `+1` / `+2` |
| rngForecast | Tabelle1!G3 | Forecast version chosen in `Tabelle1!F9`, mapped back from alias to name |
| rngTargetList / rngTargetList_n / _n1 / _n2 | Parameter!B24:D29 / B32:D38 / B41:D48 | Splash-command lists per target year |
| rngBegining / rngEnding / rngCAGR | Parameter!C53 / C54 / C57 | CAGR inputs |
| rngReportTitle | Parameter!I14 | Breadcrumb: Version \| Month \| LE \| Product \| Customer |
| rngForecastMonth, rngForecastActualMonth | `#REF!` | Broken |

**Variable initialisation.**
- **wbaction `open`:** sets `varLegalEntity`, `varCustomer` (twice), `varMonth`, `varProduct`, and clears the name `forecast`.
- **`Module2.__open`:** contains `define_variable('varMonth',2014)`. This conflicts with the setval. Which one wins depends on the order in which they run (speculation). The likely symptom is an empty report showing 2014.
- `varMeasure`, `varVersion` and `varCPVersion` come only from the ComboBox defaults (Revenue, Target, Target).

## 4. POV and filter mechanics

All ComboBoxes are 180×59 with the label on top and caption text from `#_Translations`. Sources use `PALO.SUBSET(rngDB,…,{"Name","Name"},…)`.

| ComboBox | Source | Target | Default |
|---|---|---|---|
| Month | PICKLIST {2027, 2028, 2029, 2030} | varMonth | 2027 |
| Version | PICKLIST {Target} | varVersion | Target |
| LegalEntity | Legal Entity, TFILTER `[^~]` | varLegalEntity | 11 |
| Customer | Customer, TFILTER `[^~]` | varCustomer | All Customers |
| Product | Product, HFILTER("All products") | varProduct | All products |
| Sales Measure | PICKLIST {Revenue, Variable cost} | varMeasure | Revenue |
| Comparison Version | PICKLIST {Target, Strategic, Best, Worst, Budget, Actual} | varCPVersion | Target |

- **In-grid selector:** `Tabelle1!F9` is an unlocked cell (fill `#DFE3E8`) with data validation DVal2: Forecast 3+9 / 6+6 / 9+3. It sets which forecast is shown in column F and is the version behind KPI 2.
- **No cascading ComboBoxes.**
- **Inconsistent POV:**
  - `Graphs` and the widget ignore `@varMeasure` and always read `"Revenue"`.
  - The KPIs ignore `@varVersion` and `@varMeasure`; they use fixed Actual / rngForecast / Target plus `Gross Profit\Revenue`.

## 5. Canvas layout tree

- **r0 header:** navy `#20355F`, radius `8 8 0 0`, `space-between`.
  - Home 44×35 + LabTitle (22 px, 600) + breadcrumb (11 px, italic)
  - **nav pill `btnScenPlnning`:** 284×25, `#ED1979`, radius 8, Inter 12/500 white, linking to `…/FP&A Manager/Integrated Profit & Loss_FP&A`
- **r1 filters:** sticky, `borderBottom 3px solid #ED1979`, 7 ComboBoxes.
- **r2 KPI band:** `#F5F5F8`, radius 12, 4 KPI cards of 312×124.
- **r4 band:** a white r12 panel with title "Top Down Plan By Customer" (20/700 pink) and `Frame_PlanTable` 1296×133 (2 px white border).
- **r6 column band:**
  - `widget RevenueTrajectory` 1316×334
  - below it a row of 2 white r12 panels:
    - "Revenue Growth By Customer" + year tag, DChart1 770×300
    - "Revenue Mix" + year tag, DChart2 491×301 (≈60/40)
- **Spacers:** r3, r5 and r7 are 10 px invisible labels.

## 6. Components

**KPI cards (4).**
- **Primary values:**
  - `@varMonth-2` Actual
  - `@varMonth-1` rngForecast
  - `@varMonth` Target
  - `@varMonth+1` Target
- **Comparison (com1):** `@varCPVersion`, same year.
- **Titles:** built dynamically, e.g. `=@varMonth-2&" "&PALO.DATA(…"#_Version","Name","Actual"…)&" "&…"Revenue"`.
- **Style:** bg `#FFFFFF`, **radius 16**, border `1px #ECECEC`, padding 24.
- **Fonts:** title `#BFBFBF`/500, primary `#212B36`/600, comparison `#919EAB`/600.
- **Indicator colours:** `#3E8635` / `#BE0611` / `#BC7100`.
- **Comparison format:** `"0%"` (no decimal).

**Plan table** (`Tabelle1` row 13, repeated by DynaRange1).
- **DynaRange1:** vertical SUBSET over Customer with `HFILTER(@varCustomer,…,1,5)`, giving All Customers / External / Internal …
- **Columns:**
  - B: name
  - D: AC n−2 (`#E9ECEF`, locked)
  - F: Forecast n−1
  - G/H: Δ / Δ%
  - J: Target n (`#DBEEF3`, **unlocked**)
  - K/L: Δ / Δ%
  - N: Target n+1 (unlocked)
  - P/Q: Δ / Δ%
  - V: Target n+2 (unlocked)
  - X/Y: Δ / Δ%
- **Δ formatting:** CF colours positive values green `#4FB83C` and negative values red `#DE3618`.
- **Headers:**
  - Row 9: version labels.
  - Row 10: IBCS marker from `#_Version.Stylesheet`, using CF (AC `#3F3F3F` solid, PY `#A5A5A5`, BU outline, FC none).
  - Row 11: years and Δ captions (`"∆ "&…&" | "&…`).

**Charts.**
- **DChart1** (`dcColumnClustered`):
  - Rows: External customer nodes at level 3 (regions), via `PALO.SUBSET(…HFILTER("External",0,FALSE,,,,,3,3…))`.
  - Columns: `@varMonth-2..@varMonth`, all in `@varVersion` (Target).
  - Labels "M", 0 decimals.
  - HC override colours: `#20355F` / `#ED1979` / `#A5A5A5`, gridLineWidth 0.
- **DChart2** (`dcDoughnut`): region revenue for `@varMonth`. HC point colours navy / pink / grey; white bold Segoe UI 8 % labels.
- **DChart3** (`dcAreaStacked`, grey `#A5A5A5`): an old trajectory chart that is not on the canvas (superseded by the widget).

**Widget `RevenueTrajectory`** (custom HTML, `cnttype: html`, no external libraries).
- **Feed:** `dsrc =$A$1:$B$10`, TAG/VALUE pairs Y0, Y1, Y2, V0, V1, V2, MEAS, LANG, VER, ENTITY.
- **Code:** `__exec(params)` → `render(parseParams(params))`, with a resilient `num` / `str` that maps `#VALUE` and similar to 0 or "".
- **Rendering:**
  - inline SVG area chart
  - a localized narrative in EN/DE/FR/ES (`momentumClause`, `narrative`)
  - total growth, CAGR `(V2/V0)^(1/2)−1`, and year-over-year deltas
- **CSS tokens:**
  - Navy `#22375E` / `#2E4A7A`, pink `#ED1979`, grey `#A5A5A5`, text `#212B36` / `#6B7280`.
  - Positive `#2F7D3E` on `#E4F3E7`, negative `#C12D32` on `#FDE7E8`.
  - Surfaces `#F3F4F6` / `#EEF0F3` / `#E7E9EE` / `#DDE1E7`.
  - Font `Inter, sans-serif`.

**Navigation.**
- `Parameter!E4:F4`: `HYPERLINK(PrevPath&"#Frame2", SHOWPICT(ResourcesOnePlatform!rngBackWhite), …, "@varTargetReport")`. This is the prev/next pattern driven by the `#_Reports` cube.
- Canvas: Home button and the pink nav pill.

## 7. Data, calculation and target write-back

- **Read pattern:** `PALO.DATAC(rngDB,rngCube,$J$4,$J$11,@varLegalEntity,@varProduct,$B13,@varMeasure,"Input")`, where `J4="Target"` and `J11=@varMonth`.
- **Target entry:**
  - Typing into a Target cell writes through DATAC. Cells on consolidated customers are **splashed** to base customers × months.
  - **Picklist commands** (data validation `rngTargetList*`; display labels localized through `INDEX(M:P, langIdx)`):

    | Command | Effect |
    |---|---|
    | `#0` | delete / zero |
    | `##5%`, `##10%`, `##15%` | increase the existing value by % |
    | `"copy Actual;"&(@varMonth-2)&" withrules"` | copy Actual of n−2 into the target, including rule-calculated values |
    | `"copy "&rngActualYear&";"&rngForecastList&" withrules"` | copy the forecast |
    | `"copy Target;"&@varMonth&" withrules"` (n+1, n+2 lists) | roll the prior target forward |

  - This is the canonical **Jedox top-down pattern**: consolidated input + splash or copy commands, with no macro.
- **CAGR** (`Parameter`):
  - `C59 = (Revenue@rngEnding / Revenue@rngBegining)^(1/3) − 1`, with Begin = n−2 and End = n.
  - `C60 = PALO.SETDATA($C$59,TRUE,rngDB,rngCube,@varVersion,@varMonth,@varLegalEntity,@varProduct,@varCustomer,"CAGR","Input")` writes CAGR into measure `CAGR` **on every recalculation**.
  - `D60` writes the prior-period CAGR into **Actual / "Adjustment"**.
- **Variance:** Δ = new − old; Δ% = Δ / old, with `IFERROR` and a `"-"` guard.

## 8. Exact styling facts

**Canvas:** the same tokens as Bottom-Up — navy `#20355F`, pink `#ED1979`, band `#F5F5F8` r12, divider `3px #ED1979`, Inter, title 22/600, breadcrumb 11 italic, panel titles 20/700 pink, year 14/700 pink. The KPI radius here is **16**, against 12 in Bottom-Up.

**Grid:**
- Segoe UI 9–10, text `#212A36`.
- AC fill `#E9ECEF`; Target input `#DBEEF3`; forecast selector `#DFE3E8`.
- Hairlines `#F9FAFB` (medium); % text `#37474F`.
- Variance green `#4FB83C`, red `#DE3618`.
- Formats `#,##0`, `0%`, `0.0%`.

**Charts:** Arial 8 `#445862` axes; doughnut labels Segoe UI 8 bold white.

## 9. Macros

- **Module1:** fully commented out (old `__open`, `_hide_op_Click`).
- **Module2:** `__open` → `define_variable('varMonth',2014)`. This should be removed.

## 10. Retarget guide

1. Set `ResourcesSK` (rngDB / rngLanguage / initial POV) and `Parameter!C5`.
2. Check the Sales cube dimension order against the DATAC arguments in `Tabelle1` row 13, `Graphs` and `Revenue Trajectory`.
3. Update the hard-coded `localhost/JedoxLive` in `Tabelle1!F4`, `Graphs!C8:C10` and the KPI `<connection>`. Remove `Parameter!C64`.
4. Update the version names `J4` / `N4` / `V4` ("Target") and the DVal2/DVal8 forecast lists. Update the HFILTER `"External"` node and level 3 in `Graphs!B8` / `A44`.
5. Replace the `ResourcesOnePlatform!` references (rngBackWhite, rngEvenWhite, rngSeparator, Language, _ReportFolder) with ResourcesSK names, or attach that resource.
6. Delete `Module2.__open`.
7. Fix or remove `C59:D60`. If CAGR must be stored, write it once, from a button or an explicit action, using the correct exponent.
8. Re-point `btnScenPlnning` and the Home hyperlinks (`path` + `ghnt`).

## 11. Gotchas and defects

- **CAGR side-effect write:**
  - `PALO.SETDATA` in `Parameter!C60:D60` writes on every recalculation, including into **Actual / Adjustment**.
  - The exponent `1/3` spans 2 intervals (n−2 → n). The widget uses `1/2`, so the cube's CAGR and the displayed CAGR disagree.
- **Startup year conflict:** `Module2.__open` sets `varMonth=2014`, which fights the open-setval of `rngInitialPlanningYear`.
- **Trajectory version:** the widget, DChart1 and DChart3 read `@varVersion` (Target) for all three years. The "past" years therefore show **Target, not Actual or Forecast**. Use Actual (n−2), rngForecast (n−1) and Target (n).
- **Measure inconsistency:** `@varMeasure` only drives the plan table. KPIs, charts and the widget stay on Revenue.
- **Broken items:**
  - `#REF!` in `rngForecastMonth`, `rngForecastActualMonth`, DVal3/DVal9 locations, and `S13` (`…,"LC",#REF!` against the legacy 9-argument cube).
  - `Parameter!C14:C20` lists Product twice and includes Currency / Sales_measure — a stale OnePlatform dimension list.
- **Duplicate defined names** throughout (merge artefact). This risks ambiguous resolution.
- **Deviations from the UI standards:**
  - KPI comparison grey `#919EAB` (standard: `#6E7881`); radius 16 while Bottom-Up uses 12.
  - The widget uses navy `#22375E`; the canvas uses `#20355F`.
  - The comparison list includes scenario versions; Δ colours `#4FB83C`/`#DE3618` differ from the standard's `#16A34A`/`#DC2626`.
  - Grid font 9 px.

## 12. Reuse value

- **Use when:** you need target-setting, a multi-year plan, or a growth narrative.
- **What to harvest:**
  - **Top-down entry by splash/copy commands** on consolidated cells, with localized picklists — no macros needed.
  - **3-year AC | FC | Target ×3 comparison table** with Δ / Δ% columns and IBCS header markers.
  - **Custom HTML widget template:** TAG/VALUE feed, `parseParams` / `num`, inline SVG, i18n narrative, `__exec`. It is the best widget boilerplate in the set.
  - **Header nav pill and prev/next `#_Reports` hyperlink pattern.**
  - **Region doughnut and clustered column with `diff_hc_conf` brand overrides.**

> Build note (2026-11-10): the skeleton's extra input blues (`#DBEEF3`, `#E8F1F5`) are not copied. `wss_retarget.py` turns them into the one `input` token `#E9F3F7`, so every input and year cell has the same blue.
