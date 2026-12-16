# build-model v5.0.1 — what changed and how it was tested (2026-11-08)

Base: v5.0, plus the safe parts of the external v5.0.1 candidate (failed modelling step blocks, unchecked rules reported NOT VERIFIED). Not yet run against a live Jedox tenant.

## Changes

1. **How a number totals over time comes from the workbook.** Strongest evidence first: the file's own year/total columns (sum / last / first / average of their periods), a note that names the measure (any tab, the clause right after the name), explicit wording in the label in EN/DE/FR/ES/IT/NL (closing, end of month, Endbestand, saldo final, fin de mois, eindsaldo; opening, Anfangsbestand, saldo inicial; average / Ø / moyen / medio / gemiddeld + a level noun). Movements (new, lost, hires, Zugänge, altas, adjustments), amounts (costs, salaries, revenue, interest, fees, taxes, "Saldo finanziario") and rates/ratios never get a stock rule. A level-type label alone (Headcount, FTE, Customers, Inventory, Balance, MRR, Plantilla, Voorraad) adds up and the CARD asks the Stock question; `--stock "Name=closing|average|opening|sum"` answers it (`*` = the listed ones only).
2. **Correct stock rules.** Recursive over the Month tree: closing = last child with data, opening = first, average = mean of the children with data; every child is reachable (v5.0 averaged only the first child when the data ended in December, and put closing rules on flows such as "Nouveaux clients"). A part-loaded year shows its last loaded month. No rule with YTD/YTG hierarchies, or when a name holds a quote character (both shown on the CARD).
3. **Reload.** Job J_Load_All (since 2026-11-17 `j_Standard_Load_All`) clears only the file's versions × exact months (Value Type Input, Currency LC), then loads. Not run during the first build (the cube is new), which saves one round.
4. **Reading fix found by the new tests.** Whole-number columns whose header names a quantity ("Active customers", "Headcount") were read as code dimensions; they are measures now.
5. **SKILL.md 38 KB → 22 KB** (about 4,000 tokens less in every round). Flags, issue codes, limits and the decision table are in `references/runbook-reference.md`, read only when something is not routine. The full v5.0 description is back. All files have LF line endings.

## Tests (Linux sandbox, Python 3.10, openpyxl 3.1.5, LibreOffice)

| Check | Result |
|---|---|
| All 62 fixture workbooks: profile + Integrator/Jedox simulator + CARD expectations | 62/62 OK |
| Independent answer keys (numbers computed outside the profiler) | 38/38 OK |
| Load files of the 55 v5.0 fixtures | byte-identical to v5.0 |
| New gen_fixtures16 (DE warehouse, ES bank, EN SaaS with notes, FR HR with and without an answer, NL negative control) | 6/6 keys OK |
| safety_check.py: generated rule text run by a rule interpreter on real Month trees, random data, part years; 82 labels in 6 languages; notes; year columns; `--stock` scope; reload slice; blocking | 19/19 OK |
| Overrides / several files | 30/30, 7/7 OK |
| Blind set (dev / holdout) | unchanged vs v5.0: 37/78 and 14/49 totals (inherited reading gaps on unfamiliar layouts; the CARD + approval stays the safeguard) |
| big_sales (120k rows) profile time | 59 s (v5.0: 57 s) |

An independent review of the change found 9 defects (wrong `*` scope, amount labels with "opening/closing" words, bare saldo/balance, note clauses, Dutch, quotes, override bookkeeping, an extra round); all fixed and covered by the tests above.

## Not proven yet

Live Jedox: the parser and engine for the stock rules (`PALO.ECHILD`, `null`), the CubeSlice `like` filter of the reload, and J_Load_All. Run the acceptance check in `references/jedox-safety-validation.md` on a disposable database.


## v5.1 (2026-11-11): planning templates, calculation sheets and a brief

**Proxy-RED** (the installed v5.0.1 on a prospect's two planning templates + PDF + scoping notes): the cost-centre template became one cube `<tab code> = Version x KPIs` with every year, version and budget summed into one Actual value ("No time column or month headers found"); the calculation sheet became dimensions `Line 2` … `Line 8` and summed running totals (103 M for a 1.3 M project); the PSR report became `Line 1 x Column group 1`; the PDF and notes were never read (SKILL.md: "Leave out only attachments that are not data (a PDF, an image)").

| Check | Result |
|---|---|
| The prospect's files (hold-out, not shipped): 25 values against the template (cost-centre Actual/Forecast/Budget/Run-rate by fiscal year, FTE, cost per FTE, PoC revenue, contract balance, cumulative cash at Sep-25 and Sep-26, no Actual payment after the cut-off) | 25/25 (FTE average 6.10 vs the template's 6.096: average of quarter averages) |
| Rules recomputed from the loaded values = the template's own cells | cost centre 32/32 cells; calculation sheet 23 rules, 13 differ only after the template's own breaks (the rule follows the row) |
| gen_fixtures17: German cost-centre template (fiscal July-June, two tabs, IST/PLAN/HR/VJ, a total break, Word brief), English project cash sheet (dates, lags, running totals, a break, RAND, PowerPoint brief), calendar negative control (PDF brief) | 3/3 keys OK (26 values, 32 CARD strings, card_absent) |
| The 61 earlier fixtures | 61/61 OK, load files byte-identical; CARD differs only by the Value Type provenance tag |
| Answer keys / overrides / several files / safety | 42/42, 30/30, OK, 19/19 |
| big_sales (120k rows) | 60 s (v5.0.1: 56 s) |

**Not proven live:** the rule text of template rules (`PALO.DATA("","#_Month","PreviousMonth",!'Month',"~")` month shifts, the Actual cut-off as its own `B:STET` rule ahead of the body - v5.2, before: `IF(AND(...MonthValue...))` -, parameter-cube reads as a DCR), the fiscal `All Fiscal Years` hierarchy beside the Time Editor shape, and empty `--scope target` cubes. R7 parses every rule before it is created; the RULE CHECK compares live values per version and year.


## v5.2 (2026-11-17): dimensions and cubes

Fix list B.14, B.15, B.20 (model plan), B.23b, D.29 (roots, `~`, 14 dimensions); owner decisions F.2 (the Accelerator shape) and F.4 (`<Cube>_measure`).

| Check | Result |
|---|---|
| All 66 fixture workbooks: profile + simulator + CARD expectations | 66/66 OK; 65 STATUS OK, u_pivot_export BLOCKED by `CUBE_GATE` with the Year question (months without a year: no Time dimension); with `--period-year 2026` (overrides_check) it builds |
| Independent answer keys | 41 keys, 155/155 values equal; every expected number unchanged, only the dimension names in the keys (and the `~` / parameter-version coordinates) |
| Every pair of cubes orders its shared dimensions the same way (new simulator check) | all fixtures |
| safety_check.py (+7 CubeShapeV52 tests) / overrides / several files | 26/26, 30/30, 7/7 |

**Not proven live:** the name the Time Editor gives its global data element (the reference models write `~` beside All Months and sets TimeEditorConf `DUMMYELEMENT` true); a Dimension Load of `<Cube> Account` / `<Cube>_measure` with the types Account / Measure (same mechanism as before).

## v5.2 (2026-11-17): time dimension, version attributes, Description, number formats, the Year and Fiscal questions

Fix list A.7, B.16, B.17, B.18, B.19; owner decision 1 (the module's Time shape).

| Check | Result |
|---|---|
| All 70 fixture workbooks (66 + gen_fixtures18: fy_periods_en, fy_periods_noanswer_en, fy_periods_april_en, months_title_de): profile + simulator + CARD expectations | 70/70 OK, every one STATUS OK; u_pivot_export builds now (Month 2026, the Year question in the normal round) |
| Independent answer keys | every expected number unchanged; key strings changed only for the padded years (`2025–2028` → `2024–2031`, `2026–2027` → `2025–2030`) and Year › Quarter › Month |
| Cube totals per part (CUBE / from / version lines) before and after, all 66 old workbooks | identical except u_pivot_export (was BLOCKED) |
| safety_check.py (+5 TimeAttrsV52 tests) / overrides (+6 cases: --time-levels, --fiscal-start, --period-year) / several files | 31/31, 36/36, 7/7 |

**Not proven live:** whether the Time Editor puts quarter elements into the YTD/YTG hierarchy of a `YEAR-QUARTER-MONTH` Month (the reference models keep `yyyy_YTD` › months + `yyyy-MM_YTD`); the fiscal elements' attributes (NextYear / PreviousYear on `FY` and `FY-Qn`); an all-empty `Description` column creating the attribute through the Dimension Load; `Actual Months` loaded as a string attribute; the style cube `#_#_STYLES` and its `#_STYLES` element naming (the element name, as in the module's call template) in a database the Dimension Loads just created.

## v5.2 rules (2026-11-17)

Fix list A.1-A.4, B.12, B.22, D.28.

| Check | Result |
|---|---|
| All 72 fixture workbooks (70 + gen_fixtures19: ratio_discount_en, ratio_marge_fr) with the sim's new class checks on every rule text (5-argument attribute reads, `""` database, no AND/OR, null results, stock targets, restricted month shifts, markers only where needed, positions) and exact RULE CHECKs | 72/72 OK |
| Independent answer keys, incl. the ratios of totals in gen_fixtures19 | every expected number unchanged |
| safety_check.py (+17: RulesV52, NativeSemiAdditive incl. an end-to-end native build with Month unpadded) / overrides / several files | 48/48, 36/36, 7/7 |
| A percentage written as the old `B:` rule | FAILS its RULE CHECK now (it passed the old check, which added the base ratios) |

**Not proven live:** DDE eligibility of the rules (whether the stock rule's ECHILD and the template rules' attribute lookups fall back off DDE above 10,000 parameters), the marked forms (`@PALO.MARKER(... "All Months%" ...)` on a C: rule; the KB notes indirect markers on aggregated cells can be slower), the native setting written through `#_#_CUBE_` on a Time-type Month, the DCR to the parameter cube inside a B: rule, and the default `position` of `modeller_CubeRuleCreate` (every rule now passes one).

## v5.2 currency (2026-11-17)

Fix list A.6, F.5, owner decision 5 (the house shape of the currency-conversion module).

| Check | Result |
|---|---|
| All 75 fixture workbooks (72 + gen_fixtures20: fx_group_en, ventes_fr, konzern_de) | sim OK; finance_multitab now builds `> EUR` (asked: the files name no group currency) |
| Independent answer keys of gen_fixtures20 (converted values by hand: LC / the rate the line's type names) | fx_group_en 21/21 (with the ECB file: April from the ECB mean, a hole filled by the last fixing, the file's January winning), ventes_fr 9/9 (the product rule ahead of the conversion rule), konzern_de 8/8 (inverted rates, Budget empty, Historic empty) |
| sim_jedox.py evaluates the currency rules from their TEXT (a small rule engine) and emulates the ECB chain (Xml, DateFormat, Dimension extracts, joins, sorted avg / last, the anti-join, update load) | the profiler's RULE CHECKs equal the emulation; a multiply, a missing null guard, a named entity, the conversion rule ahead of a product rule and a lost treasury precedence each FAIL |
| safety_check.py (+6 CurrencyV53: Conversion Type in six languages, orientation, weights, ECB payload, rule order, mutations) / overrides (+10: --reporting-currency, --entity-currency, --conversion-type, --fx-orientation, unknown names BLOCK) | 55/55, 46/46 |

**Not proven live:** the ECB component shapes (XmlFile `location -type HTTP` / `validation` and the Xml extract `e_Xml_ECB_Rates` are PROVEN live 2026-11-18 - namespace entries `{"-name": prefix, "#text": uri}`, `outputs` at the extract's top level with `-input`, accepted and previewed 5 rows; `-prefix` was rejected; and the whole chain ran in the live run of ProFix_Finance_1117 (2026-11-18, PASSED through R8) after three corrections now in the generator: `-unique` / `-allColumns` on the join element (`allOutputColumns` on the transform and `-unique` on a source fail at run time), the sorter `{"input":[{"-nameref":…,"-order":"ascending"}]}` (not `sort` / `asc`), explicit target columns Day, Month, Currency, Value on the Dimension-extract joins (else "Completed with Warnings"); the `FX CHAIN PREVIEW` of `t_TableUnion_Exchange_Rates` catches each of them before the rate load) - written from the module's wording, in their own payload with a fallback; the `[['Currency':'LC']]` marker inside the conversion rule above 10,000 parameters; a TreePC row giving EUR and XXX their second parent under `> EUR` (the module built it with a ConstantTree); `~` read with a rate of 1 (KB; no model read it back); the SDMX comparison.

## v5.2 ETL, loads and reconciliation (2026-11-17)

Fix list A.8 (the anchor), B.21 (reloads, drill-through), C.24 (previews, deleting), D.26 (ETL names), D.29 (the connection copied); owner decisions 6 (load timing) and 7 (names); two classes found by the rule and currency passes (weight / sign headers in FR/IT/ES/NL, equity without historic rates).

| Check | Result |
|---|---|
| All 77 fixture workbooks (75 + gen_fixtures19: conto_peso_it, resultaat_nl) through the chunked runner: profile + simulator + CARD expectations | 77/77 OK; the simulator now also fails a component name outside `c_/e_/t_/l_/j_<Type>_<Topic>`, a delete load without `-splash default` / `#text` / onlyBases, and a drill load that is not persisted + update with annex columns |
| Anchors | every data tab of the table readers on every fixture (70 tabs) equals its load file per version and year to the cent; the `ANCHOR <cube>` read on the emulated cube gives `RECONCILIATION: reconciled` everywhere (the verifier runs end to end inside the simulator) |
| A deliberately broken mapping (safety_check `AnchorA8`: a period read one year late in the multi-tab reader and in the single-table reader, a row dropped without a reason) | LOAD FILE CHECK OK, the simulator's CHECK / VERIFY OK (the old checks pass) - but BLOCKED `ANCHOR_MISMATCH` and, loaded anyway, `RECONCILIATION: not reconciled` with the difference per year |
| Independent answer keys | 52 keys, 196/196 values; ratio_marge_fr +1 (Résultat = Ventes - Charges: "Poids" is a weight now), conto_peso_it 2/2, resultaat_nl 2/2 (both without a hierarchy on the old profiler); fx_group_en / konzern_de equity at the month-end rate (the Equity rate answer) instead of empty |
| safety_check.py (+11: EtlNamesAndLoads 5, AnchorA8 5, EquityFallback 1; ReloadScope extended) / overrides (+5: Equity rate, Drill-through) / several files | 66/66, 51/51, 7/7 |
| txn_en (Order lines: Order no / Line ID) | the drill load keeps 7,200 source rows (1,800 lines × 4 measures) with Order no, Line ID, Order date; Credit notes loads in mode add after it; the drill check cell has 5 rows |

**Not proven live:** the CubeSlice delete with `-splash default` and `#text` filter values (the module's sandbox recipe of 2026-10-15; the reference models used `disabled` / `#cdata-section` before), `consolidations.-mode update` on a reload (module P7: `add` keeps an old parent), the persisted drill-through node over the MCP on this tenant (the OLAP `drillthrough-mode` may be off: the DRILL CHECK proves it), the annex column names with spaces through a TableView, the drill check extract's filter, the copied OLAP connection, and the equity fallback rule text (`IF(ct == "Historic", IF(rate == 0, Month End rate, rate), rate)`) - parse it in R6.

## v5.2 the anchor for calculation layouts, templates and model plans (2026-11-18)

Fix list A.8, second half: the anchor of model-source-and-reconciliation (*The anchor*, *Reconciling after a writing step*) for the three families the table-reader anchor left out.

| Check | Result |
|---|---|
| All 77 fixture workbooks through the chunked runner + multifile, overrides, safety | 80/80 OK (77 workbooks, multifile 7/7, overrides 51/51, safety 71/71) |
| Anchors on the fixtures | 111 parts anchored (89 table tabs, 18 calculation-layout parts: blocks, line items, assumption lists, registers; 4 planning-template sheets), all = load file per version and year to the cent; 96 `ANCHOR <cube>` reads, none skipped, all `RECONCILIATION: reconciled` on the emulated cube; 2 parts without anchor, each with its reason (the Acme template's parameter columns, konzern_de's rate tab) |
| Formula rows, subtotals, running totals | left out and listed with amounts as the model computes them: total rows / SUM rows / year and total columns (consolidations), template formula rows and running totals (rules after the load), parameter columns and rate lines (not additive); calculation-layout formula cells loaded as values are in the anchor (calc_plan_de Investitionen: 4) |
| A deliberately broken mapping per family (safety_check `AnchorFamilies`) | calculation layout (calc_plan_de: a block's March column read one year late), planning template (Store Budget Template: the Budget cells loaded as Forecast), model plan (single_pnl: the plan reader puts March a year late): LOAD FILE CHECK OK, the simulator's CHECK / VERIFY OK - but BLOCKED `ANCHOR_MISMATCH` and, loaded anyway, `RECONCILIATION: not reconciled` / `MISMATCH ANCHOR`; a workbook edited after html_to_model (one shown month changed) is BLOCKED although its cell anchor equals the load file |

**Not proven live:** the R6 `ANCHOR <cube>` reads of the new families on a real tenant (the reads use the same shape as the table-reader reads: Version rows, the years as columns, every other dimension at its root(s), the layer at Input; a read that selects the anchored lines of a separating dimension when rate lines sit beside them is new).
