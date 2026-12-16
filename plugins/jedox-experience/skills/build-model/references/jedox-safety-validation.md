# Jedox semantics behind v5.0.1, and the live acceptance check

## Jedox documentation the design rests on (read 2026-11-08)

- [Storing Zero Values](https://knowledgebase.jedox.com/jedox/in-memory-db/zero-values.htm): zero storage is off by default; a loaded 0 is no cell, and a rule comparison does not tell 0 from empty. The stock rules therefore treat "0" and "no data" alike: a child without a value is skipped.
- [Using Semi-Additive Measures](https://knowledgebase.jedox.com/jedox/modeling/cubes-semi-additive-measures.htm): Jedox itself offers average / first child / last child on a time dimension. Over the MCP (dynamic-subsets-and-semi-additive-measures, Chapter 1, probed 2026-10-27): the cube's `TimeDimension` and `MeasureDimension` in `#_#_CUBE_`, then `AggregationType` = `Avg` / `First` / `Last` on the element in `#_<dim>`; `Last` takes the last child by position (an empty one reads 0) and `Avg` counts empty children. v5.2 uses the setting only where it gives the rule's numbers at every Month total, and the C: rule otherwise.
- [Markers](https://knowledgebase.jedox.com/jedox/in-memory-db/markers.htm) (read 2026-11-17): markers are hints, rarely needed since 25.x and ignored on DDE-conformant rules; `PALO.MARKER` takes constants and variables only, `"X%"` marks all children of X, and a marker is allowed only on a rule that is 0 when its marked cells are 0. The KB notes that dynamic marker processing can be slower for indirect markers on aggregated cells - the stock rule's marked form (a C: rule) is therefore a live check.
- [Cube Load](https://knowledgebase.jedox.com/integration/loads/cube-load.htm): insert overwrites the coordinates it writes; delete removes what its source delivers.
- [CubeSlice Extract](https://knowledgebase.jedox.com/integration/extracts/cubeslice-extract.htm): the slice is the cross product of the accepted elements; `onlyBases` keeps base cells.

## How a number totals over time

Evidence, strongest first: the file's own year/total columns (sum, last, first or average of their periods), a note naming the measure, explicit wording in the label (closing, end of month, balance, opening, average + a level noun, new, lost, adjustment, costs ...). A level-type label alone (Headcount, FTE, Customers, MRR) is not evidence: it adds up and the Stock question asks. `--stock` decides per measure.

Rule semantics (C: on Month consolidations; every other dimension consolidates as usual):

- the target lists every consolidation of Month's main and fiscal hierarchies (`['<dim>':'<line>', 'Month':{'All Months','2025','2025-Q1',…}]`), so no base month - of any entity or product total - enters the rule (cookbook-rule-authoring, Restrict the target area); a year added to Month later must be added to that list;
- closing = the last child with data, opening = the first child with data, average = the mean of the children with data;
- each total looks at its own children (a year at its quarters, a quarter at its months), so a year loaded to June shows June;
- with quarters, the year average is the mean of the quarter averages (the monthly mean when the quarters are complete);
- no rule when Month has YTD/YTG hierarchies (their elements would be mixed into the children); the card says so;
- a stock that a weighted-average rule divides by (FTE under Average Salary) stays a sum, as the rate needs it;
- the native setting replaces the rule only when, for every version and every base series of the line, it gives the rule's number at every Month total (the root over the padded years included), Month has no YTD/YTG and no fiscal hierarchy, and no other rule targets the line; the CARD names the first total where it would differ.

## Rule texts (v5.2, cookbook-rule-authoring / cookbook-rule-performance)

- Attribute reads name the language: `PALO.DATA("","#_Month","PreviousMonth",!'Month',"~")` - the attribute cube is (#_Month_, Month, #_LANGUAGE).
- `null` where a rule has nothing to compute (an empty divisor, a month shift before the first month); a `0` stays where it is an operand of a sum, product or comparison, or where another template rule reads the target.
- A ratio of two additive lines has no prefix: every total divides its totals. `B:` only when the divisor is a rate (the quotient adds up).
- The Actual months after a template's cut-off are their own `STET` rule ahead of the body (target restriction, no AND across dimensions); a month-shift rule lists the template's months, so its chain stops at the first plan month.
- `PALO.DATA("", …)` for the current database, a DCR (`'Cube'['Dim':'El']`) when every coordinate is a constant or inherited; an explicit `position` on every rule, per cube in PLAN order (ascending, a tie goes to the older rule).
- A marked form only for a rule over 10,000 parameters with non-DDE syntax (ECHILD/ECHILDCOUNT, a lookup as a coordinate, string functions), the plain form as the fallback.
- RULE CHECK values are exact: 1e-6 relative, one cent on amounts, 1e-6 on rates and ratios.

## Reload contract

Job j_Standard_Load_All: dimension loads (elements add, consolidations update - an element the new file moves loses its old parent instead of counting twice; module P7 2026-10-29), then one delete per cube of the file's versions × exact months (`l_CubeSlice_Delete_<Cube>`: the module's CubeSlice recipe - slice mode exclude, filter mode onlyBases, values in `#text`, the delete load with `-splash default`; `Input` of the cube's `<Cube>_measure` adjustment layer, Currency LC when present), then the cube loads. Other versions, months, `Adjustment` and GC stay. A cube with a drill-through load has no delete load: its load runs in mode `update` and replaces the cube's data in full, `Adjustment` included. A row that disappeared from the new file is cleared when its version and month are still in the file; a month dropped entirely stays as it was. Run it after uploading the new load file under the same name, from a profile of the same workbook layout: a person runs the job in Jedox Web, or the agent runs its loads one by one in the order of the PLAN's `RELOAD` line, each followed by one history read (the MCP runs no job: `etl_ExecuteComponent` on a job answers "not a load", live 2026-11-18). The re-check reads (VERIFY, CONSOL, ANCHOR) are rule-safe: a stock-ruled line is read at the base months and added up by the verifier, a rule-written row (`LC > <CUR>` and above) is left out, so the R7 rules do not change their answers (live 2026-11-18 the year read of a closing line gave "not reconciled -651" before this). It is not transactional: a failed insert after the delete leaves those months empty until the job runs again. Every delete has no undo: preview its extract first (the PLAN's row count) and read the slice and its neighbours before and after.

### Field notes from live Integrator work (2026-11-30)

The reload contract above already covers the first two; the rest apply when a load reads FROM a cube (a copy, a
calculation step, an extract a person adds after the build) or when a report edits attributes.

| Trap | What to do |
|---|---|
| Cube load mode `update` empties the WHOLE cube before it writes | Reload a slice with the CubeSlice delete + `add` (the contract above), or mode `insert` to overwrite only the loaded cells; `update` only for a full replace, and say so |
| Mode `add` doubles on a rerun | Clear the slice first (the contract's delete load), or run the load once |
| A rule-calculated value can be invisible to the next extract in the same job | Write the values the next step needs as stored values, with a month-by-month loop, before that step reads them |
| An extract that skips empty and zero cells also skips a stored 0 | Where a 0 must be read back, write a tiny placeholder (e.g. 0.0000001) instead |
| Switching off "read rule-based values" on a cube extract loses every value a rule carries | Keep it on whenever the source cube has rules on the cells read |
| An Excel-based attribute load that keeps running overwrites attribute values entered in a report | Before go-live, stop it or limit it to the attributes the report does not edit |

## Live acceptance (on a disposable database, with the presenter's approval)

1. Build a workbook with: a closing stock (label "closing"), an average (label "average headcount"), a flow, one year complete and one loaded to June, an internal zero month. Approve the Stock question as recommended.
2. After R7, read the stock measures at month, quarter, year and the root, and one entity consolidation; compare with the RULE CHECK values (VERIFY RULES does this).
3. Enter a sentinel value in another version and in a month outside the file; reload (the job in Jedox Web, or its loads one by one); both sentinels must remain and the file's cells must equal the load file again (this also proves the CubeSlice recipe: `-splash default` and `#text` filter values, still a live check).
4. Remove one row from the source, re-profile with the same `--stamp`, upload, reload: that cell must be empty, and the `ANCHOR` read must equal the new anchor. Repeat once with a calculation layout or planning template (its anchor leaves out the total rows and formula rows, which Jedox computes): the `ANCHOR` read before R7 must equal its anchor too.
5. Move one element under another parent in the source, re-profile, upload, reload: VERIFY STRUCTURE shows the new parent only (consolidations mode update).
6. Record the Jedox version, the rule parse answers and the execution histories.
