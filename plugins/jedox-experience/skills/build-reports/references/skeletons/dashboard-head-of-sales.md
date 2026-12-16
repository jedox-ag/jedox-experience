# Skeleton: Dashboard_Head_of_Sales.wss

## 1. Purpose and type
This is the **persona version** of the Sales Dashboard (Head of Sales). It has the same canvas, KPIs, charts and calculation engine as `sales-dashboard.md`, plus two things:
- **full localization:** every visible string comes from the `#_Translations` attribute cube or the element Name attributes in `rngLanguage`;
- **navigation:** a Home icon button and a magenta "Sales Forecast" button in the header.

- **Style family:** A (Application).
- **Reference screenshot:** "Sales Dashboard" (ACME). The header pill "Sales Forecast" exists here as `btnDashboard`.
- **Use it in preference to Sales_Dashboard** whenever the deliverable needs navigation or multiple languages.

## 2. Sheet architecture
Identical to Sales_Dashboard:
- `Sales Dahboard` (visible canvas);
- `Tabelle1` (dead P&L leftover);
- `Graphs` (chart engine, 10 dcharts, 8 frames, `ComboBox1` = @cmbTop5);
- `Parameter` (binding, translation lookups, orphan `Sales Forecast_Button` at C51).

The workbook-level items are also the same: `palo_pres ["localhost","OnePlatform"]`, `wbaction` open setval (the same 5 assignments, including the undefined `varFCVersion`), `Module1` (commented out), `Module2.__open` → `varMonth=2014`, and `hidesheet`.

## 3. Model binding (differences from Sales_Dashboard only)
- `rngLanguage` = `Parameter!C10` = **`ResourcesSK!rngLanguage`**. In ResourcesSK this resolves to the user locale if it exists in `#_Language`, otherwise `~`. The Sales Dashboard hard-codes `~`.
- **Extra translation names:**

| Name | Ref | Formula |
|---|---|---|
| TleVersion | Parameter!$I$48 | `PALO.DATAC(rngDB,"#_Version","Name",@varVersion,rngLanguage)` |
| TleYear | Parameter!$I$49 | `PALO.DATAC(rngDB,"#_Month","Name",@varMonth,rngLanguage)` |
| TleLE | Parameter!$I$50 | `PALO.DATAC(rngDB,"#_Legal Entity","Name",@varLegalEntity,rngLanguage)` |
| TIeFilter | Parameter!$I$51 | `PALO.DATAC(rngDB,"#_Translations","Name",@varKPI,rngLanguage)` (varKPI is unused here) |
| TIeCmb | Parameter!$I$52 | `PALO.DATAC(rngDB,"#_Version","Name",@varCPVersion,rngLanguage)`, used in the KPI comparison labels |
| TleProduct / TleCustomer | I53 / I54 | Product and Customer Name attributes |
| Month | `"2027"` (constant) | **Target of the Month ComboBox** (see §11) |

- **Extra cubes used:** the `#_Translations` attribute cube (keys "Sales Dashboard", "Monthly Revenue Breakdown", "Monthly Revenue Products", "Revenue Breakdown by Entity", "Top 5", "Product", "Customer", "Net Revenue", "Variable Cost", "Units", "Gross Profit", "Month", "Legal Entity", "Version", "Comparison", "Sales Forecast"), plus `#_Month`, `#_Product`, `#_Customer`, `#_Legal Entity` and `#_Version` Name attributes.

## 4. POV/filter mechanics
The six canvas ComboBoxes have the same sources and defaults as the Sales Dashboard, with these differences:
- **The labels are formulas,** e.g. `label = PALO.DATA(rngDB,"#_Translations","Name","Legal Entity",rngLanguage)`.
- **Version and Comparison** use alias `"Name"` (the dashboard uses none), and Comparison has its picklist reordered: `{"Forecast 3+9","Forecast 6+6","Forecast 9+3","Strategic","Best","Worst","Actual"}`.
- **Month targets the named range `Month`** (`tnamedrange:"Month"`, `trgt:=Month`), **not `@varMonth`**. Nothing in the workbook reads the name `Month`; every formula and viewxml uses `@varMonth`. As stored, the year selector is disconnected: `@varMonth` keeps its open-event value. Verify this in Jedox and re-target it to `@varMonth`.
- **The in-panel Top-5 switch** compares against the translated label: `R73 = IF(@cmbTop5=$P$71,B97,E71)`, where `P71 = PALO.DATA(...,"#_Translations","Name","Product",rngLanguage)`. Because of this, the ComboBox source (P71:P72) and the comparison stay consistent in every language.

## 5. Canvas layout tree (deltas)
**Header row r0** (`#20355F`, radius 8, padding `3px 15px 1px 10px`, justify **space-between**):
- inner row (align flex-end, gap 8):
  - `Home` Button 44×35: 35×35 PNG icon on `#20355F` (all states), no label;
  - `LabTitle` 366×36: `=PALO.DATA(rngDB,"#_Translations","Name","Sales Dashboard",rngLanguage)`, Inter 22px/600 white;
  - `LabTitle_Copy` 610×30: `=rngReportTitle`, 11px italic.
- `btnDashboard` Button 235×25, pushed to the right by space-between. This is the **reference pattern for the magenta nav pill**.

**Other differences:**
- KPI cells are renamed `KPI_Revenue`, `KPICost`, `KPIGP` and `KPI1_Units`, and reordered to Revenue, Cost, GP, Units.
- Panel titles are renamed `LblProducts`, `LblTop` and `LblEntity`, and their text is translated.
- The doughnut frame is 424×270 (400 in the dashboard).

Everything else matches Sales_Dashboard §5: the filter column, the `#F5F5F8` bands with radius 12, the white panels with radius 12, and the spacer Labels.

## 6. Components (deltas)
- **KPI titles:** `=PALO.DATA(rngDB,"#_Translations","Name","Net Revenue"|"Variable Cost"|"Gross Profit"|"Units",rngLanguage)`.
- **KPI comparison label:** `=TIeCmb&" "&<comparison-year rule>`, which is the translated version name.
- **KPI views:** all four reference `rngDB`. The hardcoded-connection defect from the dashboard is fixed here.
- **`btnDashboard` style:**
  - bg normal `#ED1979`, hover `#B2135B`, press `#770D3D`;
  - radius **8**, 20×20 PNG icon on the left;
  - Inter 12px/500 white, text centred;
  - label translated "Sales Forecast";
  - link `//Models/Jedox Live/Accelerator/Reports/3000/Persona/Head of Sales/Sales Forecast_FP&A` (ghnt `com.jedox.soa.visiondemo` / `n687`).
- **`Home` link:** `//Models/Jedox Live/Accelerator/Navigation/Persona Navigation/Persona Navigation (Debs)` (n592).
- **Charts:** the same 10 dcharts, types, sources and `diff_hc_conf` colours as the dashboard (`#20355F`, `#ED1979`, `#A5A5A5`, waterfall `#637381`/`#20355F`/`#DE3618`/`#DFE3E8`).

## 7. Data and calculation logic (deltas in Graphs)
- **Month category labels** (rows 5 and 10) are `PALO.DATAC(rngDB,"#_Month","Name",W$4,rngLanguage)`, i.e. translated month names (the dashboard uses the literal "Jan…Dec"). They are keyed on row 4, the comparison-year months; the names are identical across years.
- **Element labels:** `B46:B48`, `N62:N64`, `B97:B101` and `E71:E75` use the Name attribute in `rngLanguage` (the dashboard uses `"~"`).
- **Everything else** (DATAC grid, Top-5 DFILTER, 100% entity block, YoY) is cell-for-cell identical to the dashboard, including its defects.

## 8. Exact styling facts
These are the same as `sales-dashboard.md` §8, plus:
- the Home button: `#20355F` in all states, Inter 12/600;
- the nav pill: `#ED1979` / `#B2135B` / `#770D3D`, radius 8, Inter 12/500, white.

## 9. Macros
Identical to the dashboard. `Module1` is commented out; `Module2.__open` sets varMonth=2014 (stale). Initialization is done by the wbaction setval.

## 10. Retarget guide
Follow `sales-dashboard.md` §10 first, then:
1. Provide a `#_Translations`-style attribute dimension (a "Translations" dimension with a `Name` attribute per language) containing every key listed in §3. Otherwise replace each `PALO.DATA(...,"#_Translations",...)` with literals.
2. Make sure each dimension has a `Name` attribute with language columns matching `rngLanguage`, or set `Parameter!C10` to `"~"`.
3. **Fix the Month ComboBox target** to the variable `varMonth` (Format → Target → Variable).
4. Re-point `btnDashboard` and `Home` hyperlinks to the new report paths (the ghnt node ids are tenant-specific).

## 11. Gotchas and defects
- **Disconnected Month ComboBox:** it writes to the named range `Month` (constant `"2027"`), and nothing reads that name. This is critical by our "every ComboBox must work" rule.
- **Inherited defects** (see the dashboard note): Entity 100% reads @varVersion for past years; the YoY denominator; the Variable Cost row using the comparison-year keys; the unranked Product Top-5; `Module2` 2014; `varFCVersion`; the dead Tabelle1; `ResourcesOnePlatform` references; `#REF!` names; the "Sales Dahboard" typo.
- **Orphan button:** `Parameter!C51 Sales Forecast_Button` duplicates `btnDashboard` and can be deleted.
- **Hyperlink targets** use tenant node ids (`n592`, `n687`) and break on import into another tenant. Re-pick the targets.
- **Translation lookups** are uncached `PALO.DATA` calls (~40 cells). Acceptable at this size.

## 12. Reuse value
This is the **preferred Family-A dashboard skeleton**. Harvest:
- the header pattern Home icon + translated title + breadcrumb + right-aligned magenta pill (`justify: space-between`);
- the translated ComboBox labels;
- the `#_Translations` lookup convention;
- language-safe in-panel switches (compare against the translated label cell, not a literal).
