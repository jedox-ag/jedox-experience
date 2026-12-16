# Skeleton: Integrated_Profit_and_Loss_FPA_Trial.wss

## 1. Purpose, type, family
This is a P&L comparison report: Actual PY vs Version vs Comparison, with a difference and %, an expandable Admin & General hierarchy, and the full **Driver Tree simulation widget** appended below. It is a Canvas screen in **family A** (navy header with italic POV subtitle, sticky filter row with magenta underline, white panel on a #F5F5F8 band).

It matches screenshot 2 ("Integrated Profit and Loss") for the header, filters and P&L table. **It differs below the table:** this skeleton embeds the Driver Tree widget (1508×1364) instead of the screenshot's "EBIT Trend" column chart.

**It is a merged workbook.** It is a P&L report workbook (itself cloned from "Sales Mid-Term Planning / Bottom-Up / Top-Down") plus every sheet of Driver_Tree.wss pasted in. Name clashes were resolved by Jedox's copy suffixes: `parameter (2)`, `Sheet1 (2)`; `Widget`, `Data` and `Canvas1` are unchanged. Proof:
- Widget!data is byte-identical to Driver_Tree Widget (md5 6ed7201c…) - so it bundles the same PptxGenJS / ExcelJS / JSZip: **reference only, never reuse that widget** (Non-negotiable 37; the checks fail it).
- `Data` has 115/115 identical cells.
- `Widget` has 145 cells with one diff (B46 → `'parameter (2)'!$B$4`).
- The visible sheet is still named "Sales Mid-Term Planning Revenue".

## 2. Sheet architecture
| Sheet | State | Role |
|---|---|---|
| Sales Mid-Term Planning Revenue | visible | **Live P&L canvas.** 11 formel, conf grid, res. Embeds frame Tabelle1!Frame2 and Widget!Widget1. |
| Tabelle1 | hidden | P&L table in **AM40:BE49** (Frame2 = B40:BE49). Also dead legacy blocks: rows 11–15 (Sales Planning bottom-up with `#REF!`) and AM25:BA33 (an older P&L, Frame1 "Bottom Up", not on canvas). |
| Chart | hidden | dChart1 ColumnClustered "Revenue (Budget)/(Actual)" over `Article` / @varBikesArticle, a OnePlatform leftover. **Not on canvas.** |
| Parameter | hidden | Connection, dims, translations, report navigation (references another workbook's names, see §11). |
| Widget / Data / parameter (2) / Sheet1 (2) / Canvas1 | hidden | Copied Driver Tree workbook (see driver-tree.md). Canvas1 is the Driver Tree's own canvas, orphaned here. |
| Sheet1 / Sheet2 | hidden | Paste view / empty. |

**Workbook-level elements:**
- `wbaction` open sets @varLegalEntity ← rngInitialDimLegalEntity, @varMonth ← rngInitialPlanningYear and @varCustomer ← rngInitialDimCustomer (`set_empty:true`).
- A `dict` with Monthly View and "Submit only on Customer Level" in EN/DE/FR.
- `hidesheet` lists 10 sheets.

## 3. Model binding
- **Connection:** palo_pres `["localhost","OnePlatform"]`, but `rngDB = Parameter!C4 = ResourcesSK!rngDB`. Several formulas hardcode `"localhost/JedoxLive"` (Parameter E14/E15, DynaRange4, the Widget/Data comboboxes). That makes three different connection sources.
- **Cubes:** `rngCube = "Sales"` (C5) and `rngpnlCube = "PnL"` (C7). The P&L table reads **PnL**, with dimensions Version, Month, Legal Entity, PnL Account, Value Type. The widget area reads Sales, Cost Center and PnL (see driver-tree.md).
- **Hardcoded PnL accounts:**
  - `100010` = Total revenue
  - `200010` = Cost of sales
  - `"Gross Profit"` and `"EBIT"` = consolidations
  - DynaRange root `"Admin and General"`
  - Value Type `"Input"`
- **Defined names:**

| Name | Ref |
|---|---|
| rngDB / rngCube / rngpnlCube / rngLanguage | Parameter C4 / C5 / C7 / C6 |
| rngInitialPlanningYear / rngInitialDimCustomer / rngInitialDimLegalEntity | Parameter C8 / C9 / C10 → ResourcesSK |
| rngReportTitle | I14 = `E14&" \| "&E15&" \| "&F16` |
| rngTargetList | B24:D28 (splash list) |
| rngToggle | C53 |
| rngForecast | `"Forecast 3+9"` (constant) |
| Dim1..Dim7 | C14:C20 |

- **Variables:**
  - @varCPVersion: the visible "Version" combo.
  - @varVersion: the hidden "Comparison" combo.
  - @varMonth, @varLegalEntity, @varCustomer.
  - Leftovers: @varProduct, @varPovSMT, @varBikesArticle, @varTargetReport.
- The PHP `__open` is commented out.

## 4. POV / filters (canvas r1, sticky, `borderBottom 3px solid #ED1979`)
| Combo | Source | Target | Default |
|---|---|---|---|
| Month | Month years, HFILTER level 2, TFILTER `[^2023,2024,2025]`, **PICKLIST({"2027"},3)** | @varMonth | 2027 |
| Version | Version, **PICKLIST({"Budget"},4)**, so effectively Budget only | @varCPVersion | Budget |
| JL_Trial_IPnL_cbComparisonVersion (**display:false**) | PICKLIST Strategic/Best/Worst | @varVersion | Strategic |
| JL_Trial_IPnL_cbLegalEntity | Legal Entity `[^~]` | @varLegalEntity | 11 |

Labels come from `#_Translations`. ComboBox style is identical to OPEX (Inter 12, #212B36, border #E5E7EB, 205×59). There are no cascades.

## 5. Canvas layout tree
Root: maxWidth 1545, bg #FFFFFF, gap 12, centred. Children in order:
- **r0: header.** #20355F, radius 8 8 0 0.
  - Home button (hidden).
  - LabTitle: Inter 22/600 white, "Integrated Profit and Loss" via #_Translations.
  - LabTitle_Copy: Inter 11 italic white = rngReportTitle.
  - Right: JL_Trial_BtnBottomUp (312×25, `display:false`) → Bottom Up Revenue Plan.
- **r1:** filters.
- **r2:** spacer label.
- **r3: table band.** #F5F5F8, radius 12, padding 12, justify space-around, containing a white column (radius 12, padding 8) with **frame Frame2** (1358×193).
- **r4:** spacer.
- **r5:** the **widget Widget1** (1508×1364, centred), i.e. the Driver Tree.

## 6. Components
**P&L table** (Tabelle1 AM40:BE49, shown through Frame2). Column widths alternate with 0.71-wide gutters, which gives the white gaps between header blocks.

**Row 40 (group headers):**
- AN40 = Actual name (greige s56 #F0EFE7).
- AR40 = @varCPVersion name (#F2F2F2 s58).
- AV40 = @varVersion name (greige s56).
- AZ40 = `"<Comp label> YY vs. <CP label> YY"` (s60). Bold Segoe UI 11, #20355F, centred.

**Row 41:** hidden version keys: Actual / @varCPVersion / @varVersion.

**Row 42 (column headers):**
- AM42 "Profit / Loss": Segoe UI 12 bold #20355F.
- Year cells AN/AV in **magenta #ED1979** with white text (s62); AR in **navy #20355F** (s64).
- "%" sub-columns; AZ "Difference" navy (s66); BB has sort icons `SHOWPICT(/pr/jedox/images/app_icons/pure/white/jx_arrow-up-16.png)` + arrow-down.

**Year logic:**
- AN42 = @varMonth−1 (Actual PY).
- AR42 = `IF(@varCPVersion="Budget",@varMonth,@varMonth-1)`.
- AV42 = @varMonth.

**Rows 43–47:**
- 43 = 100010 Total revenue: bold, label s70 #F2F2F2.
- 44 = 200010 Cost of sales: regular.
- 45 = Gross Profit: bold.
- **46 = DynaRange2** (PnL Account subset `HFILTER("Admin and General",…)`, level 1, drill, indent, alias Name). It expands the A&G children; BD46 = `PALO.ELEVEL(...)=0` flags consolidated rows.
- 47 = EBIT: bold.

Values are `PALO.DATAC(rngDB,rngpnlCube,<ver row 41>,<year row 42>,@varLegalEntity,<account>,"Input")`. The % columns are value / revenue of the same column (AP/AT/AX). The difference is AZ = AV−AR and BB = AZ/AR, with BC = ▲/▼/►.

**Conditional formatting (dxf indices verified with an XML parser):**
- BC43/45/46:47: ▲ green #4FB83C, ▼ red #DE3618, ► navy.
- BC44 (Cost of sales): **inverted**, ▲ red, ▼ green. This is correct cost semantics.
- Consolidated DynaRange rows (`$BD46=FALSE`) → bold #20355F on #F2F2F2 (or greige #F0EFE7 in the Actual column).

**Buttons:**
- JL_Trial_BtnBottomUp: #ED1979, hover #B2135B, press #770D3D.
- Parameter!"Top Down Plan_Button": #ED1979, hover #001C64, press #50248F, radius 4.

**Widget1:** see driver-tree.md (identical). Here its feed `B46` points to `'parameter (2)'!$B$4`.

## 7. Data, calculation and write-back
The P&L table is **read-only**; there are no unlocked cells in AM40:BE49. All arithmetic is in-sheet: % of revenue, difference and variance %.

The only write-back is the embedded Driver Tree simulation. It writes to `@varVersion` = the hidden Comparison combo, default **Strategic**, via `Widget!D62:D70 PALO.SETDATAIF`. See driver-tree.md.

**Splash list (rngTargetList B24:D28):** `#0`, `##5%`, `##10%`, `##15%`, "Copy Actual;<year>". It is attached via DVal3, whose location is `#REF!`, so it is dead.

## 8. Exact styling facts
- **Canvas:**
  - Header #20355F, radius 8 8 0 0; title Inter 22/600 white; subtitle Inter 11 italic 500 white.
  - Filter underline 3px #ED1979; band #F5F5F8 radius 12; inner white radius 12; maxWidth 1545.
- **Table:**
  - Segoe UI, ink **#20355F** (navy text, not black).
  - Header group fill greige #F0EFE7 / #F2F2F2; year cells #ED1979 / #20355F with white text.
  - Totals bold with an #F2F2F2 band; Actual column total band #F0EFE7.
  - `#,##0` for values, `0.0%` for %.
  - Variance colours green #4FB83C / red #DE3618.
  - Row height 18; header rows 16.5 / 14.25 / 18.

## 9. Macros (Module1)
- `setRange($rangeName,$newValue)` writes a value into the cell a named range refers to.
- `workflow_*_` wrappers (start/disable/suspend/initialize task, root/assignment step, current/next activities, proceed, history, assignments) are a Jedox workflow library stub. None of them is wired to a control on the canvas.
- `_cmbVersion_Select` sets G15 to Budget or "Forecast 3+9" depending on @varVersion == 'Bud revised'. It is not bound to any visible combo.
- `implode_array`, `ADD_STRING_TO_ARRAY` are helpers.
- `__open` and `_hide_op_Click` are commented out.

## 10. Retarget guide
1. Point Parameter C4 (rngDB), C5 and C7 (rngpnlCube) at the target DB and P&L cube. Replace every literal `"localhost/JedoxLive"`: Parameter E14:E15, DynaRange4 (AM56), and the Data/Widget sheet combos.
2. Map the accounts in Tabelle1 A43:A47 and the AM46 DynaRange root (`HFILTER("Admin and General")`) to the target PnL Account dimension. Keep consolidations (GP, EBIT) as model elements, not sheet sums.
3. If the P&L cube has more dimensions (e.g. Cost Center, Currency), insert them into every DATAC in AN43:AV47.
4. Re-enable or redefine the Version picklists. The Version combo currently offers Budget only and Comparison is hidden. Set the header year logic in AR42.
5. **Fix Parameter rows 4–11.** They reference names from a *different* workbook (`'Top Down Revenue Plan'!PrevPath`, `rngDB`, `rngLanguage`, `rngForecast`) and `ResourcesOnePlatform!…`. Repoint or delete them.
6. Decide whether you want the Driver Tree. If not, delete the sheets Widget, Data, Canvas1, parameter (2), Sheet1 (2) and canvas row r5. If yes, follow driver-tree.md §10 and make the write-back version visible.
7. Delete the legacy blocks (Tabelle1 rows 11–15, AM25:BA33/Frame1, the Chart sheet) to avoid `#REF!` recalculation noise.

## 11. Gotchas and defects
- **The write-back version is hidden.** The embedded simulation writes into @varVersion (the hidden Comparison combo, default Strategic), while the visible "Version" combo is @varCPVersion. Users cannot see which version they are writing to.
- **Cost-row sign semantics are wrong for the expandable section.** Row 46 (Admin & General, a cost) uses revenue-style colours (▲ green). The screenshot's "9.8% ▲ green" on Admin is exactly this defect. Only Cost of sales is inverted.
- **Broken references:**
  - Cross-workbook names `'Top Down Revenue Plan'!…` and `ResourcesOnePlatform!…` in Parameter.
  - `#REF!` in Tabelle1 rows 12/15 and in DVal3/DVal5 locations.
  - `K11` references `'Sales Bottom-Up incl Drivers rework'!rngDB`.
- **Mixed connections:** OnePlatform (palo_pres), ResourcesSK!rngDB and hardcoded localhost/JedoxLive.
- **Stale naming:**
  - Visible sheet "Sales Mid-Term Planning Revenue".
  - Frame2 label "BOTTOM_UP".
  - The Chart sheet bound to `Article`/@varBikesArticle.
  - ComboBox_Trial_Widget over dimension `AICubes`.
- **Default filter state differs from the screenshot.** The Month picklist is limited to 2027 and Version to Budget, so the screenshot's Actual / FC3+9 / Budget layout is not reproducible without editing the picklists.
- **Formula drift:** AV47 uses @varMonth instead of $AV$42 (same value today). AC12 tests `J12=0` but divides by I12 (legacy block).
- **Header buttons hidden** (`display:false`).
- **Gaps between table columns** are faked with 0.71-width columns.

## 12. Reuse value
**Harvest:**
- The **three-version P&L comparison table pattern**: a greige/grey group band, magenta/navy year cells, % of revenue, difference and %, a ▲▼► glyph column with per-row sign-aware conditional formatting, and a DynaRange for an expandable cost section with consolidated-row bolding via ELEVEL.
- The header/filter canvas rows (identical tokens to OPEX).

**Use when:** building an "Integrated P&L" or any account-row × version-column comparison screen. Prefer a clean copy without the Driver Tree sheets, and add a separate chart (column chart, EBIT Trend) to match the screenshot.
