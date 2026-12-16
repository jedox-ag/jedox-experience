# Skeleton: Overview_Dashboard.wss

## 1. Purpose and type
This is a **multi-cube CFO overview dashboard** on a native Canvas. A **"KPI" view switch** (Finance / Sales / Opex) shows or hides whole canvas rows. Each view has its own 4-card KPI row and its own chart panel(s):

| View | KPI cards | Charts |
|---|---|---|
| Finance | PnL KPIs | P&L EBIT waterfall + Budget-vs-Comparison account bars |
| Sales | Sales cube KPIs | Monthly Revenue/Cost overview with an in-panel Sales Measure selector |
| Opex | Cost Center cube KPIs | Monthly Opex overview with an in-panel Cost Type selector |

- **Style family:** A (Application).
- **Reference screenshot:** "Overview Dashboard" (Finance view: P&L Waterfall-EBIT + Budget vs Strategic). The header pill "Scenario Planning" in the screenshot is **not on the canvas** in this file (see §11).
- **Canvas resource:** the `res` element of kind canvas references `//Models/VisionDemo/Accelerator/Reports/3000/Persona/Head of Sales/Dashboard_Head of Sales.wss` (ghnt `com.jedox.soa.visiondemo` / `n362`). It was copied from that workbook's canvas resources; the reference is informational.

## 2. Sheet architecture
| Sheet | State | Role |
|---|---|---|
| `Overview Dashboard` | visible | Canvas host: `conf` grid, 16 Labels/ComboBoxes, 12 KPI cards, 1 `res` |
| `Parameter` | hidden | Binding (rngDB, cube names), arrow icons (SHOWPICT), dimension label lookups, the headline, the KPI view list `Kpi` (H38:H40), **legacy hidden ComboBoxes** (cmbMonth, cmbComparison, cmbVersion, cmbEntity, cmbProdLines, cmbKPIs), cube-dimension List boxes, the orphan "Scenario Planning" button, and 4 PNG images (one is used on the canvas) |
| `Sheet1` | hidden | Chart engine: Sales monthly block (C4:O14), Opex monthly block (D43:P51), product block (C86), P&L waterfall block (C106:E121), account comparison block (C128:F138); 4 dcharts and 2 frames, each with an in-frame ComboBox |
| `Tabelle` | hidden | Dead P&L DynaRange leftover (E8:K8) |

Workbook level:
- `wbaction` runs on open (setval, see §3).
- `Module1` is commented out; its note reads "Open Events were used since OP 22.2".
- Two `hidesheet` entries.
- **No `palo_pres`.** The connection comes only from `rngDB`.

## 3. Model binding
- **DB:** `rngDB` = `Parameter!C6` = `ResourcesSK!rngDB`. The Month ComboBox and the waterfall subset hard-code `"localhost/JedoxLive"`.
- **Cubes:**

| Name | Ref | Value |
|---|---|---|
| rngCubePnL | L6 | `PnL` |
| rngCubeSales | L7 | `Sales` |
| rngCC | L8 | `Cost Center` |
| rngPC | L9 | — |
| rngCF | L10 | — |

  Sheet1 and the KPIs mostly use the **literal** names `"PnL"` and `"Cost Center"`; `rngCubeSales` is used in the Sales block.
- **Dimensions:**
  - PnL: Version, Month, Legal Entity, PnL Account, Value Type.
  - Sales: Version, Month, Legal Entity, Product, Customer, Sales Measure, Value Type.
  - Cost Center: Version, Month, Legal Entity, Cost Center, Cost Type, Value Type.
- **Hardcoded members:**
  - PnL accounts `100010` (revenue), `200010` (cost of sales), `Gross Profit`, `311500`, `311800`, `311900`, `312700`, `312800`, `311710`–`311760`, `EBIT`, `Admin and General`;
  - Cost Types `399 Personnel cost drivers\399711` (FTE), `Sum Cost Type`, `All Cost Types\311\311760`;
  - `"All products"`, `"All Customers"`, `"All Cost Centers"`, `"Forecast 3+9"`, `"Actual"`;
  - Value Types `"Input"` / `"Adjusted"` / `"Adjusted\Input"`.
- **Key names:**

| Name | Ref | Role |
|---|---|---|
| rngDB | Parameter!$C$6 | DB |
| rngInitialDimLegalEntity / rngInitialPlanningYear / rngInitialForecastYear / rngLanguage | Parameter!G11–G14 | From ResourcesSK (rngInitialForecastYear **does not exist** there → error) |
| rngHeadline | Parameter!$C$29 | Breadcrumb `@varVersion | @varMonth | <F22 LE name> | @varKPI` |
| rngTitle | Parameter!$C$30 | Report name from `#_Reports` |
| Kpi | Parameter!$H$38:$H$40 | View list Finance/Sales/Opex (KPI ComboBox source) |
| aDown/aRight/aUp × Dark/White/Red | Parameter!G6:I8 | `SHOWPICT("/pr/jedox/images/app_icons/pure/<color>/jx_arrow-*-16|24.png")`: built-in Jedox icon paths |
| rngScenarioVersion / rngScenarioComparison | L32/L33 | `IF(version∈{Strategic,Best,Worst},"Scenario","Adjusted")`: Value-Type switch for scenario versions (**not wired**; see §11) |
| rngKPI1..4 | L14:L17 | `#_Driver Tree` names (legacy) |
| ~45 others | #REF! | Dead (rngUnits, rngEbit, rngFTE, OpenKPI, …) |

- **Variables:**

| Variable | Set by |
|---|---|
| varVersion | wbaction "Budget" + canvas ComboBox Version |
| varCPVersion | wbaction "Forecast 3+9" + canvas Comparison |
| varMonth | wbaction "2027" + canvas Month |
| varKPI | wbaction "Finance" + canvas KPI |
| varLegalEntity | canvas LegalEntity only |
| varSalesMeasure | Sheet1 ComboBox1 |
| varCostType | Sheet1 ComboBox2 |

  `varEntity` ("11") is set by the wbaction but **not used by the canvas**. Used but never set: `varCostCenter`, `varShowFilter`, `varComparison`, `varProdLines`, `varKPIs`, `varFKPI`.

## 4. POV/filter mechanics
| ComboBox (200×59) | Source | Target | Default |
|---|---|---|---|
| Month | `PALO.SUBSET("localhost/JedoxLive","Month",1,,PALO.HFILTER(,0,FALSE,,,,,2,2,FALSE),PALO.TFILTER("[^2023,2024]",1,FALSE),…)` | @varMonth | 2027 |
| Version | `PICKLIST({"Budget","Actual","Strategic","Best","Worst","Target"},4)`, alias Name | @varVersion | Budget |
| LegalEntity | `TFILTER("^((?!~|Unassigned).)*$",1,TRUE)`, the best exclusion regex in the set | @varLegalEntity | 11 |
| Comparison | `PICKLIST({"Strategic","Best","Worst","Target","Budget","Actual"},4)` | @varCPVersion | Strategic |
| KPI | custom list `=Kpi` (Finance/Sales/Opex) | @varKPI | Finance |
| Sheet1 ComboBox1 (inside frame "Sales") | `PICKLIST({"Gross Profit","Revenue","Variable cost"},3)` on Sales Measure | @varSalesMeasure | Gross Profit |
| Sheet1 ComboBox2 (inside Frame1) | Cost Type `HFILTER("All Cost Types",0,…,2,4)` | @varCostType | 311 |

**View switching:** the canvas row visibility (conf `visibility_<uid>`) is driven by the KPI selector:

| Row | Visible when |
|---|---|
| r2 Finance KPIs, r6 Finance charts | `@varKPI="Finance"` |
| r3 Sales KPIs, r7 Sales chart | `@varKPI="Sales"` |
| r4 Opex KPIs, r8 Opex chart | `@varKPI="Opex"` |
| **r1 (the filter bar)** | `@varShowFilter` |

The KPI cards repeat the condition in their own `visibility` property. This is the reference pattern for **"one dashboard, several KPI families"** without tabs.

## 5. Canvas layout tree
- **root:** hgap/vgap 15, white, centred, wrap.
- **r0 Header:** `#20355F`, radius `8px 8px 0 0` (top only), padding `3px 15px 1px 10px`, space-between. It contains `Titel1` 250×36 ("Overview Dashboard", Inter 22/600 white) and `Label1` 368×30 (`=rngHeadline`, 11px/500 italic white).
- **r1 Filter row:** white, padding `17px 12px`, gap 24. It holds 5 ComboBoxes of 200×59.
- **r2 / r3 / r4 KPI rows:** `#F5F5F8`, radius `0 0 12px 12px` (bottom only), padding 12. Each is a column containing a section Label (300×40, 20px/700 `#ED1979`: "Finance KPIs" / "Sales KPIs" / "Opex KPIs") and a row of 4 `kpi` cells of 312×124.
- **r5 spacer:** 767×10 Label.
- **r6 Finance charts:** `#F5F5F8`, radius 12, `scroll:true`. Two white panels (radius 12):
  - left panel:
    - title row: `waterfall` "P&L Waterfall-EBIT" + `Label4` `=@varVersion&" - "&@varMonth` (11px/700 magenta);
    - dchart cell `DChart1` 783×390;
    - img cell `Picture1_Copy` 458×44 from the Parameter sheet. This is a **static PNG placed under the waterfall**; speculation: a legend image (Revenue/EBIT, Favourable, Adverse);
  - right panel: `waterfall_Copy` `=@varVersion&" Vs "&@varCPVersion` + dchart `Accountchart` 430×473.
- **r7 Sales chart:** a white panel with `Label2` "Revenue vs Cost Monthly Overview" and frame `Sales` 1327×404 (Sheet1 A17:S37, which includes ComboBox1).
- **r8 Opex chart:** a white panel with `Label3` "Opex Costs Monthly Overview" and frame `Frame1` 1337×405 (Sheet1 A56:S76, which includes ComboBox2).

Charts are embedded **directly as `dchart` cells** (r6), **or via `frame` cells** (r7/r8) when an in-panel selector must travel with the chart.

## 6. Components
**KPI cards.** The style is identical to the Sales Dashboard: white, radius 16, padding 24, border `#ECECEC`, title `#BFBFBF`, value `#212B36`/600, comparison `#919EAB`/600, indicator `#3E8635`/`#BE0611`/`#BC7100`.

| Row | Card | Cube | Coordinate (primary) |
|---|---|---|---|
| Finance | KPI5 "EBIT" | PnL | PnL Account `EBIT`, Value Type `Adjusted\Input` |
| Finance | KPI5_Copy "Finance Costs" | PnL | `EBIT\Admin and General\312800` |
| Finance | KPI5_Copy_Copy_Copy "Marketing Expenses" | PnL | `EBIT\Admin and General\311760` |
| Finance | KPI5_Copy_Copy "Admin & General Expenses" | PnL | `EBIT\Admin and General` |
| Sales | KPI1_Copy_Copy "Units" | Sales | `Units`, All products / All Customers |
| Sales | KPI1 "Total Revenue" | Sales | `Gross Profit\Revenue` |
| Sales | KPI1_Copy "Cost of Sales" | **PnL** | `EBIT\Gross Profit\200010` (mixes cubes in one row) |
| Sales | KPI1_Copy_Copy_2 "Gross Profit" | Sales | `Gross Profit` |
| Opex | KPI1_Copy_2 "FTE" | Cost Center | Cost Center `@varCostCenter` (**never set**), Cost Type `399…\399711`, 0-decimal format |
| Opex | KPI1_Copy_2_Copy "Personnel Costs" | Cost Center | `Sum Cost Type` |
| Opex | KPI1_Copy_2_Copy_Copy "Personnel Costs" | Cost Center | `All Cost Types\311\311760` (duplicate title) |
| Opex | KPI1_ "Personnel Costs" | Cost Center | `Sum Cost Type`, Value Type `Adjusted` (duplicate title) |

The comparison view uses `@varCPVersion` + the comparison-year rule `IF(OR(LEFT(@varCPVersion,4)="Fore",LEFT(@varCPVersion,4)="Actu"),@varMonth-1,@varMonth)`; the label is `@varCPVersion&" "&year`.

**Charts** (Sheet1; rendered colours come from `diff_hc_conf`):

| dchart | Type | Source | Rendering |
|---|---|---|---|
| DChart1 (P&L waterfall) | dcWaterfall 783×390 | D106:E120 | Bars: start/end `#20355F`, positive `#4FB83C`, negative `#DE3618`, subtotal at index 2 (Gross Profit) `#20355F`. Labels Segoe UI 7, 2 dp, unit M. yAxis labels off, no grid, no legend (hence the PNG). |
| Accountchart (Budget vs Comparison) | dcBarClustered 430×473 | D129:F138 | Series `#20355F` and **`#F21D92`** (a different pink from `#ED1979`). Labels Segoe UI 9px, unit M, 2 dp. xAxis reversed, yAxis labels off, legend bottom. |
| DChart1_Copy_2 (Sales monthly) | dcColumnClustered 1322×390 | C9:O12 | Series `#E9E1CD` (prior year, beige), `#ED1979` (comparison), default (version). Legend **right** (-4152). Grid off. |
| DChart1_Copy_2_Copy (Opex monthly) | dcColumnClustered 1322×390 | D48:P51 | Same palette, legend right |

Other components:
- **Images:** `Picture1_Copy` is on the canvas. `Picture1/2/3` on Parameter are labelled "germen/french/spanish" (speculation: language-specific legend images, unused).
- **Buttons:** `Scenario Planning` (Parameter!F50, frame `ScenP`) is **not on the canvas**.
  - Style: bg `#ED1979`, hover `#001C64`, press `#50248F`.
  - Link: `//Models/Jedox Live/Accelerator/Reports/3000/Persona/CFO/Scenario Planning`.
- **Legacy controls on Parameter:**
  - List boxes `list1*` showing `PALO.CUBE_LIST_DIMENSIONS` per cube (a developer aid);
  - CheckBox `cmbFinanceKPI` (@varFKPI);
  - ComboBox `cmbKPIs` with a select-event setval chain to `KPIs!K3` (that sheet does not exist).

## 7. Data and calculation logic (Sheet1)
- **Month keys:** `D4:O4 = "01".."12"`; `D5 = @varMonth&"-"&D4`; `D6..D8` = years −1, −2 and −3. `D9` = translated month name.
- **Sales block:**
  - `D10 = DATAC(rngDB,rngCubeSales, IF($Q$11<=(@varMonth-1),"Forecast 3+9","Actual"), IF(@varMonth="2025",D$5,D$6), @varLegalEntity,"All products","All Customers",@varSalesMeasure,"Input")`. This is the prior year, using **`Q11 = YEAR(TODAY)`** to choose between Forecast 3+9 and Actual.
  - `D11` = comparison and `D12` = version, both on the same year.
  - Labels C10:C12 are built from `#_Version` Label attributes.
- **Opex block:** `E49:E51` follow the same three-series pattern on `"Cost Center"` with `"All Cost Centers"` and `@varCostType`, Value Type `"Adjusted"`.
- **Waterfall:**
  - `C106 = PALO.SUBSET("localhost/JedoxLive","PnL Account",1,,,,PALO.PICKLIST({15 accounts},4),…)` spills the account list. `D106` is the Name attribute.
  - `E106 = DATAC("PnL",@varVersion,@varMonth,@varLegalEntity,$C106,"Input")`; from **E107 onward the value is ×−1** (costs negated so they fall); `E121` uses `"Adjusted"`.
  - The end bar is EBIT. The bridge only ties if the 15 listed accounts are the complete set of EBIT children. Speculation: this explains the screenshot's EBIT 7.02M vs KPI 7.63M (missing accounts and the Input-vs-Adjusted mix). Add a residual "Other (net)" step.
- **Account comparison:**
  - `E128 = @varVersion`, `F128 = @varCPVersion`, `U136` = comparison-year rule.
  - `E130 = DATAC("PnL",$E$128,@varMonth,…,$C130,"Input")`, `F130 = …,$F$128,$U$136,…`.
  - Cost rows are negated (`-DATAC` / `*-1`) so all bars point right.
- **Write-back:** none.

## 8. Exact styling facts
- Inter on the canvas. The header is `#20355F`, with radius **top-only** `8 8 0 0`, matched by KPI bands with radius **bottom-only** `0 0 12 12`. Together they form a "card stack" under the header.
- Section titles are 20/700 `#ED1979`; secondary tags are 11/700 `#ED1979`.
- ComboBoxes are identical to the Sales Dashboard (Inter 12/500 `#212B36`, border `#E5E7EB`, picker `#EDF5FA`/`#E6E8EC`).
- **Chart palette:** `#20355F`, `#ED1979`, `#E9E1CD` (prior year), `#F21D92` (account bars), `#4FB83C`/`#DE3618` (waterfall). Axes Arial 8 `#445862`; gridlines off.

## 9. Macros
`Module1` is fully commented out. It shows the pre-22.2 `__open` defining varEntity, varMonth, varComparison = "Forecast 3+9", varProdLines and varVersion. All initialization now happens in the wbaction open setval: varEntity=11 (set_empty TRUE), varVersion=Budget, varCPVersion=Forecast 3+9, varMonth=2027, varKPI=Finance.

## 10. Retarget guide
1. Set `Parameter!C6` (rngDB) and the cube names in `L6:L8`. **Replace the literals** `"PnL"` and `"Cost Center"` in Sheet1 E49:E51 and E106:F138, and in every KPI viewxml, with `rngCubePnL` / `rngCC`.
2. Replace `"localhost/JedoxLive"` in the Month ComboBox and `Sheet1!C106` with `rngDB`.
3. Rebuild the waterfall account picklist (`C106`) and the account comparison list (`C130:C138`) from your PnL Account codes. Keep the sign convention (negate costs) and set the `Subtotal.Indices` to your Gross-Profit position.
4. Edit the 12 KPI viewxml coordinates (account, Cost Type and Sales Measure paths; the Value Type path).
5. Replace `Q11 = YEAR(TODAY)` and the `"2025"` / `"Forecast 3+9"` literals with a parameter (e.g. `rngLastActualYear`) so the demo is date-stable.
6. Rename the views in `Parameter!H38:H40` and update the row visibility expressions if you change the KPI families.

## 11. Gotchas and defects
- **The filter bar's visibility depends on `@varShowFilter`, which nothing sets.** The bar displays only if Jedox treats an undefined variable as TRUE. Remove the expression, or initialize `varShowFilter=1` in the open event.
- **Stale headline:** `rngHeadline` uses `F22` = the name of `@varEntity`, but the canvas Legal Entity ComboBox sets `@varLegalEntity`, so the breadcrumb entity never changes. Repoint F22/E22 to `@varLegalEntity`.
- **FTE KPI:** reads `@varCostCenter`, which is never set. Use `"All Cost Centers"` or add a Cost Center ComboBox.
- **Scenario Value-Type switch** (`rngScenarioVersion`/`rngScenarioComparison`) is keyed on `@varVersion`/`@varComparison` and **not used** by any KPI or chart. Strategic/Best/Worst therefore read `Adjusted\Input` and may show zero if scenario data lives under a `Scenario` value type.
- **Month regex bug:** `TFILTER("[^2023,2024]")` is a character class, not a list. It drops every year made only of the characters `0,2,3,4` (2023, 2024, **2030**, 2032…). Use `^(?!2023$|2024$).*$` or a PICKLIST.
- **Time-dependent logic:** `YEAR(TODAY)` in Sheet1!Q11, plus `@varMonth="2025"` literals.
- **Inconsistent units of measure:**
  - Value Types are mixed ("Input" in the waterfall vs "Adjusted" at E121 and in the Opex block vs `Adjusted\Input` in the KPIs).
  - The "Sales KPIs" row mixes the Sales and PnL cubes.
  - Three Opex cards are titled "Personnel Costs" with different coordinates.
- **Orphans:**
  - the `Scenario Planning` button (Parameter);
  - 6 legacy ComboBoxes on Parameter;
  - `ComboBox3` (a Month duplicate) on Sheet1;
  - Tabelle;
  - `KPIs!K3` targets;
  - ~45 `#REF!` names;
  - `rngInitialForecastYear` → ResourcesSK name missing.
- **Waterfall legend** is a static PNG. It won't translate or recolour; prefer a Label row or the chart legend.
- **Two pinks:** `#ED1979` and `#F21D92`. Standardize on `#ED1979` (Global standard pink).
- **Cost indicators:** the same up = green theme is used for cost KPIs (Finance Costs, Personnel Costs). Invert for costs to follow the standard's favourable/unfavourable rule.

## 12. Reuse value
Use this skeleton as the **base for a multi-cube "overview" dashboard** that switches KPI families inside one screen. Harvest:
- the **KPI-family view switch** (custom-list ComboBox → row visibility per family);
- the **header + card-stack radius trick** (8-8-0-0 header, 0-0-12-12 bands);
- the **P&L waterfall block** (account picklist, cost negation, subtotal index, unit M);
- the **Budget-vs-Comparison horizontal bar** block;
- **frames that carry their own in-panel ComboBox** (Sales Measure / Cost Type);
- the built-in Jedox icon paths (`/pr/jedox/images/app_icons/pure/<colour>/jx_arrow-*-16.png`);
- the regex `^((?!~|Unassigned).)*$` for clean entity lists.
