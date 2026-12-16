# Skeleton: Driver_Tree.wss

## 1. Purpose, type, family
This is an interactive **integrated-planning driver tree**: a custom HTML widget showing how operational plans feed business drivers, the P&L and the management view, with live values. It adds a **driver simulation** that writes Units, Personnel cost, Non-personnel cost and FTE back to the cubes, and client-side **PPTX/XLSX "board pack" export**.

It is a canvas screen without a Jedox header. The canvas has only a filter row and the widget, and the widget draws its own title. The palette is family A (navy #20355F / magenta #ED1979). There is no matching screenshot in the 17 references.

This widget is embedded verbatim in Integrated_Profit_and_Loss (see integrated-profit-and-loss.md).

## 2. Sheet architecture
| Sheet | Role |
|---|---|
| Canvas1 | Canvas: 4 ComboBoxes + Widget1. All sheets are visible; there is no hidesheet element. |
| Widget | Widget1 (custom HTML, 1.73 MB) plus its TAG/VALUE feed A1:B64 and the **write-back parser** D50:D70. |
| Data | All model reads: Sales, Cost Center and PnL cubes, plus translations. |
| parameter | `rngDB = B2 = "localhost/JedoxLive"` (literal), `rngCube = "Sales"`, rngLanguage = ResourcesSK!rngLanguage. |
| Sheet1 | Paste view (paloview) on Sales; scratch. |

The workbook has no palo_pres element, no macro module, no wbaction and no dict. Only `conf enableHTML:false` is present.

## 3. Model binding
**Cubes and coordinates (Data sheet):**
- **Sales:** Version, Month, Legal Entity, Product, Customer, Sales Measure, Value Type. Fixed coordinates: `"All products"`, `"All Customers"`, measures `Revenue` / `Units` / `Price` / `Variable Cost`, `"Input"`.
- **Cost Center:** Version, Month, LE, Cost Center, Cost Type, Value Type. Fixed coordinates: `"All Cost Centers"`, cost types `"All Cost Types"`, **311720 = "Personnel"**, **311710 = "Non-Personnel"**, 399711 = FTE, `"Input"`.
- **PnL:** Version, Month, LE, PnL Account, Value Type. Accounts 100010 revenue, 200010 COGS, `"Gross Profit"`, 311730 OpEx, `"EBIT"`.

**Fixed versions:**
- `"Budget"` (Cmp_*, PY_*)
- `"Target"` (D7)
- `"Best"`, `"Worst"`, `"Strategic"` (D23–D25)

**Variables:**
- **@varVersion** (hidden "Comparison" combo): the *planned / current* values and the write target.
- **@varCPVersion** (visible "Version" combo): the comparison set CP_* (Data P34:R46, year R7 = `IF(@varCPVersion="Budget",@varMonth,@varMonth-1)`).
- @varMonth (year), @varLegalEntity.

There is no `__open`. Defaults come from the ComboBox `selval`.

## 4. POV / filters (Canvas1, root backdrop #DFE3E8, padding 24, centred row)
| Combo | Source | Target | Default |
|---|---|---|---|
| Month | Month years, HFILTER level 2, `[^2023,2024,2025]` | @varMonth | 2027 |
| Version | `PICKLIST({"Budget","Forecast 3+9","Forecast 6+6","Forecast 9+3"},4)` | @varCPVersion | Budget |
| ComboBox1 "Comparison" (**display:false**) | `PICKLIST({"Budget","Target","Strategic","Best","Worst","Budget Revised"},4)` | @varVersion | Budget Revised |
| LegalEntity | Legal Entity `[^~]` | @varLegalEntity | 11 |

Labels are static text in `data.label`; there are no #_Translations formulas. The style is the standard combo (Inter 12, #212B36, 205×59, border #E5E7EB). The Data sheet has four more unstyled combos that duplicate the same variables.

## 5. Canvas layout tree
Root: bg #FFFFFF, backdrop #DFE3E8, padding 24, gap 12. It contains row r0 → a centred row of [Month, Version, Comparison (hidden), LegalEntity] and **Widget1, 1512×1204**, inside the same row and wrapping below.

## 6. Components (Widget1)
- **Data plumbing:** `srctype:"range"`, `dsrc =$A$1:$B$64`, `trange:"$D$50"` (the `__set` target), `cnttype:"html"`.
- **Bundled libraries:** three inline scripts: **PptxGenJS 4.0.1** (~460 KB), **ExcelJS** (~948 KB, with JSZip inside) and the app (~293 KB). There are two base64 PNGs (~76 KB). This is why the file is 555 KB zipped. There is no CDN.
- **Reference only - never reuse this widget (Non-negotiable 37, 2026-11-20).** The bundled PptxGenJS / ExcelJS / JSZip are third-party code; `html_check.py`, `wss_widget_check.py` and `wss_validate.py` fail any report that carries them. Take the feed and write-back *patterns* (multi-tab feed, guarded `__set`) and write the widget's own code new; an export goes through Jedox's own export.
- **Feed** (Widget!A:B, 64 tag/value pairs, each `IFERROR(Data!…,0)`):
  - `Planned_*`, `Revenue_Target`, `Forecast_Revenue`, `Average_Price`, `Variable_Cost`, `Gross_Profit`, `Planned_OPEX`, `FTE`, `Personnel_Cost`, `Non_Personnel_Cost`, `EBIT`, `Net_Profit`, `Best_EBIT`, `Worst_EBIT`
  - `Budget_*`, `PY_Budget_*`, `Cmp_Budget_*`, `Show_Variance`
  - `Sim_LiveStamp` (=D51), `Sim_Writable` (=D52), `Report_Language`
  - `Label_*`, `Sel_CPVersion`, `CP_*`
- **`updateFromParams`** auto-detects pair mode and walks the raw array in twos, so blanks can't shift pairs. Missing tags fall back to the in-code `defaultData` sample numbers.
- **UI:**
  - Header h1 "Integrated Planning - Driver Tree" (23px/750, #20355F) with subtitle (14px, #6f7b91).
  - Board: white, border #e2e6ec, radius 10, padding 22, shadow `0 1px 3px rgba(17,33,63,.05)`, max-width 1280.
  - **4-column grid** (gap 20): Operational Planning, Business Drivers, Integrated P&L, Management View. Column headers are 15/750 white on **navy (columns 1, 3) / magenta (columns 2, 4)**, radius 6.
  - 27 nodes (white cards, border #e2e6ec, radius 8, min-height 64, `strong` 14px plus `small` value 13.5/600 #334463).
  - SVG "wires" with arrow markers (#aeb9c8, accent #20355F) are drawn from `edgeDefinitions` using `getBoundingClientRect`.
- **KPI group selector:** `<select id="kpiGroup">` with Sales / Personnel / Non-Personnel / P&L. It highlights a path, with "Show all" and a "Planning Data Flow:" breadcrumb.
- **Driver Simulation modal:** opened by the slider icon button.
  - `SIM_DRIVERS` = units, pers, nonp, fte. Current values come from Planned_Units, Personnel_Cost, Non_Personnel_Cost and FTE; plan values from Cmp_Budget_*.
  - Read-only warning when `Sim_Writable≠1`: Budget/Actual cannot be written.
- **Export:**
  - "Create board pack": PPTX `Management_Board_Pack.pptx`, built client-side with insights and actions.
  - XLSX workbook: P&L / KPIs / Insights & Actions.
- **i18n:** a whole-widget dictionary (de_DE, fr_FR, es_ES) driven by `Report_Language`. Finance acronyms stay in English.
- **Tokens (CSS :root):**
  - `--bg #eef0f4`, `--panel/#card #fff`, `--text #12213f`, `--muted #6f7b91`, `--border #e2e6ec`, `--line #aeb9c8`
  - `--accent #20355F`, `--magenta #ED1979`, `--accent-soft #F5F5F8`
  - Status tints: #E4F3E7/#3D8A4A, #FDE7E8/#C12D32, #FBEFD9/#96600F
  - Font `"Segoe UI",Inter,ui-sans-serif,system-ui,…`

## 7. Data, calculation and write-back logic (the reusable pattern)
**Write-back is a guarded, idempotent token handshake:**
1. **Live stamp.** `Widget!D51 = @varVersion&"^"&@varMonth&"^"&@varLegalEntity`. **Writable flag:** `D52 = IF(OR(@varVersion="Budget",@varVersion="Actual"),0,1)`. Both are fed to the widget as Sim_LiveStamp and Sim_Writable.
2. **Apply.** On Apply the widget calls `window.__set(token+"~"+units+"~"+pers+"~"+nonp+"~"+fte)`, which writes into D50 (trange).
3. **Parse.** Cell formulas parse D50: `D53` text, the FIND positions `D54/D55/D56/D65`, then D57 token, D58 units, D59 pers, D60 nonp, D68 fte.
4. **Guard.** `D61 = IF(AND(EXACT($D$57,$D$51),$D$52=1),1,0)`. The write fires only if the payload's stamp equals the *current* POV and the version is writable. This prevents writing stale values after a filter change.
5. **Write**, with splash flag TRUE:
   - `D62 PALO.SETDATAIF($D$61=1,$D$58,TRUE,rngDB,"Sales",@varVersion,@varMonth,@varLegalEntity,"All products","All Customers","Units","Input")`
   - `D63 …"Cost Center",…,"All Cost Centers",311720,"Input"` ← pers
   - `D64 …311710…` ← nonp
   - `D70 …399711…` ← fte

   All four targets are **consolidated**, so Jedox splashes them proportionally onto base cells.
6. **Disarm.** 1.5 s later the widget sends `"__off~0~0~0~0"`, so the token no longer matches and recalculations don't re-fire. `handlePendingDisarm` also runs on the next `__exec`.

**Calculations in Data:**
- GM = (Revenue−Variable cost)/Revenue.
- "Net Profit" = Revenue − COGS (D22, Q44), which is really Gross Profit.
- Average Price = `AVERAGE(PALO.DATAC(...,"All products","All Customers","Price",...))`. That is a single value on a consolidated Price, so it is only correct if the model has a Price rule or weight 0.

## 8. Exact styling facts
- **Canvas:** backdrop #DFE3E8, root padding 24, combos Inter 12 #212B36 with border #E5E7EB.
- **Widget:** see the §6 tokens. Header #20355F; magenta #ED1979 alternate column headers; node radius 8; board radius 10.

## 9. Macros
None. All interactivity is widget JavaScript plus `PALO.SETDATAIF` cell formulas. The export comment says the old `__macro` stub was replaced by client-side generation.

## 10. Retarget guide
1. Set `parameter!B2` (rngDB) and the language link. Replace the literal `"localhost/JedoxLive"` in the Data-sheet combos.
2. Remap every Data!D/F/Q/R formula to the target cubes, dimension order and elements: products and customers top nodes, Sales Measures, cost-type codes, PnL accounts, Value Type.
3. Remap the **four SETDATAIF targets** (D62/D63/D64/D70). Prefer *base or input-enabled* coordinates, or accept splashing, and confirm the cost-type codes.
4. Keep the tag names in Widget!A1:A64 unchanged; the widget reads them by name. Changing node labels needs widget HTML edits (`I18N`, node `<strong>`).
5. **Make the write-target version visible.** Show the Comparison combo, or swap the roles so the visible combo is @varVersion. Set `D52` to the versions that are actually writable.
6. To embed elsewhere, copy the sheets Widget, Data and parameter together and fix the `B46` language reference (the Integrated P&L copy points to `'parameter (2)'`).

## 11. Gotchas and defects
- **The write version is hidden.** The visible "Version" combo only drives the comparison (CP_*). The hidden "Comparison" combo (@varVersion, default Budget Revised) drives the displayed values and **receives the write-back**.
- **Mislabelled feed:**
  - `Budget_*` tags (B16–B26) read the @varVersion values, the same as Planned_*. The real Budget values are `Cmp_Budget_*`.
  - `Net_Profit` is Gross Profit.
  - `Budget_Variable_Cost` reads Data!F6, which is Budget, inconsistent with its siblings.
- **Cost-type semantics conflict across skeletons.** Here 311720 = Personnel and 311710 = Non-Personnel. OPEX Forecast's bridge treats 311710+311720 together as Personnel. Verify against the model before reuse.
- **Writes onto consolidations.** "All products"/"All Customers"/"All Cost Centers" are splashed. That is acceptable for simulation versions, but distribution follows the existing data shape, and it fails on empty versions.
- **defaultData fallback.** The widget renders plausible sample numbers when tags are missing, which can mask a broken feed during a demo. Check `Show_Variance`/`Sim_*` before presenting.
- **Mixed and hardcoded connections:** a literal localhost/JedoxLive and ResourcesSK language. The workbook has no palo_pres element.
- **Weight.** At 1.7 MB of inline HTML (PptxGenJS + ExcelJS) the widget is slow to save, load and diff. The export libraries are not allowed in a delivered report anyway (Non-negotiable 37).
- **Price consolidation:** see §7.

## 12. Reuse value
**Harvest:**
- The **token-guarded widget write-back** (`__set` → delimited string → cell parser → `PALO.SETDATAIF` with a POV stamp and writable flag → disarm). This is the reference pattern for any HTML widget that writes to a cube.
- The **TAG/VALUE feed with pair-mode parsing**.
- The 4-column driver-tree layout with SVG wires.
- Client-side PPTX/XLSX export from a widget.

**Use when:** a demo needs an integrated-planning storyboard, or a "what-if" simulation that pushes driver changes into Sales and Cost Center versions.
