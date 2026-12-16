# Paging a large dimension in a report

> **Source.** The recipe of the 2021 Jedox Cook Book (
> *Performance in Jedox WEB Reports*, chapter *Handling large dimensions*, rated RED), adapted to this skill's Parameter
> sheet and `@variables`. The Jedox KB has no paging article; it confirms the mechanism the recipe stands on, the
> `Limit_count` / `Limit_start` arguments of `PALO.SORT` (https://knowledgebase.jedox.com/jedox/planning/subset-editor-sort-tab.htm,
> re-checked by the module 2026-09-11). No bundled skeleton carries paging: list the first build as **not import-tested**.

**Compiled (Round G+J, opt-in):** a planning grid or entry table takes `"paging": N` and the compiler builds all
of this - the limited subset, the Parameter cells, the pager and the macro of the reference reports' Salary Review / Workforce
Plan (`define_variable('varStart', ...)`, no `setRange`, so the active-sheet trap below does not apply): see
`planning-entry.md`. The recipe below stays the hand-built route (a read-only table, or a report not compiled).

Use it when a table runs over a dimension that can return thousands of elements: products, customers, articles,
cost objects. `wss_validate.py --schema plan.json` reports `paging:` for a DynaRange whose dimension has more than
~1,000 elements (the schema list, or `"dim_sizes": {"Product": 25000}` in plan.json from the step-2 element count)
and no `PALO.SORT` limit.

## Decide first: paging, combobox, or search

| Situation | Build |
|---|---|
| The table must list a dimension with thousands of elements | **Paging** (this file): a window of *n* rows, independent of the hierarchy |
| The elements sit under consolidations with fewer than ~3,000 children each, and the layout is fixed (print list, no macros allowed) | A ComboBox of the consolidated elements + a DynaRange of the chosen one's children. No guarantee: 3,000 children under one parent is slow again |
| The user needs to *find* one element among thousands | A search instead of scrolling: a text filter (`PALO.TFILTER`) or a DFilter on the measure, driven by a ComboBox / variable |

Hard ceiling: an element list from OLAP into a spreadsheet stops at **65,536** elements by default (raisable only by
Jedox Support on Cloud, `max_result_size` on-prem). Anything near it must be paged.

## Step 1 — six named ranges, on the Parameter sheet

The Parameter sheet keeps them out of the DynaRange's way: a vertical DynaRange pushes everything below it down, and a
named range that its own subset reads must not move (the validator's `speed YELLOW placement` WARN). `rngDB` is the
connection the report already has.

| Named range | Meaning | Value / formula |
|---|---|---|
| `rPaging` | rows per page | fixed `25`, or `=@varPaging` when a ComboBox lets the user choose |
| `rStart` | offset of the current page, **0 = first element** | `=@varStart` |
| `rSubsetsize` | element count of the **same** subset as the DynaRange | `=PALO.SUBSETSIZE(rngDB,"Product",1,,PALO.HFILTER(…),,,,,PALO.SORT(1,0,,0,,0,1,,))` |
| `rmaxPage` | number of pages | `=ROUNDUP(rSubsetsize/rPaging,0)` |
| `rcurrentPage` | page number for the header | `=IFERROR(rStart/rPaging+1,"1")` |
| `rlastpage` | offset of the last page | `=rmaxPage*rPaging-rPaging` |

`rSubsetsize` copies the DynaRange's subset **exactly** (same `HFILTER`, same `Whole`, same `Show_duplicates`) and
leaves the two limit arguments **empty** (`…,1,,)`). With them filled it returns the page size, and the page count
collapses to 1. Create the names with `wss_edit.py --define-name` and the cells with `--set-cells Parameter`.

## Step 2 — the limit arguments in the DynaRange's subset

```
PALO.SORT(Whole, Criteria, Attribute, Type_limitation, Level, Reverse, Show_duplicates, Limit_count, Limit_start)
=PALO.SUBSET(rngDB,"Product",1,,PALO.HFILTER(…),,,,,PALO.SORT(1,0,,0,,0,1,rPaging,rStart))
```

`Limit_count` = rows per page, `Limit_start` = the offset, 0 for the first element (which is why `rcurrentPage` adds 1).
In the DynaRange dialog that is Sort tab › *Subset limitation* › *Number of elements* / *Start with position*.
Variables (`@varPaging`, `@varStart`) keep the page across a hyperlink jump into the report; named ranges do not.

## Step 3 — the macro and the four buttons

`assets/paging_macro.php` is the module's corrected macro. `wss_edit.py` has no macro operation: hand it over as an
import step (Designer › the report › Macro Editor, paste it as-is; do not retype it, do not "improve" the two
comparisons marked FIX). Four action buttons in the table card's header (ui-spec §3 *Buttons*), assigned left to right:

| Position | Label | Handler |
|---|---|---|
| leftmost | First | `_firstpage_Click` |
| second | Previous | `_btnPrevious_Click` |
| third | Next | `_btnNext_Click` |
| rightmost | Last | `_lastpage_Click` |

Optionally a ComboBox on `@varPaging` for the page size, and a tag "Page `rcurrentPage` of `rmaxPage`" in the card's
POV tag.

## Traps

- **`rlastpage`, one spelling.** The cook book defines `rlastpage` but reads `'rlastPage'`; the asset reads
  `rlastpage`. Keep the report and the macro on one spelling.
- **`>=` on Next.** The cook book's `>` allows an offset equal to the element count: with 20 elements and 10 per page,
  Next from offset 10 opens an empty page. The asset uses `>=`.
- **SUBSETSIZE = the DynaRange's subset without the limit arguments.** A different `Show_duplicates` or `Whole` gives a
  wrong `rmaxPage` and a Last button that jumps past the end; parallel hierarchies are the usual cause.
- **`setRange` writes to `activesheet`.** With the names on the Parameter sheet the write lands on the canvas sheet
  silently: address the Parameter sheet in `setRange`, or keep `rStart` a variable (`=@varStart`) and set it with
  `define_variable` in the handlers. Needs a live check either way.
- **A first-open flag.** `@varPaging` / `@varStart` need values before the DynaRange expands: set them in `__open` /
  `__before_open` or on the calling page, guarded by a first-open flag so the user's page is not reset on every
  navigation.
- **No `HIDEROW` in the same DynaRange.** It calculates the DynaRange twice and undoes the gain (validator:
  `speed YELLOW HIDEROW/HIDECOLUMN`).
- **The 65,536 cap** applies to the whole subset, not to the page: a larger dimension needs a search or a narrower root.

## Step 4 — verify (three failure modes are silent)

1. First open: exactly `rPaging` rows, page 1.
2. `rSubsetsize` equals the dimension's element count; equal to `rPaging` means the limit arguments are still in it.
3. Next on the last page: the message, no empty page.
4. Previous on page 1: the message, `rStart` stays 0.
5. Last lands on a full or partly filled page; First returns to offset 0.
6. Changing the page size recalculates `rmaxPage`; send the user back to page 1 when `rStart` is no longer a multiple of it.

Then time opening and stepping. Paging that still opens slowly points at the subset itself (DFilter, AFilter):
a model change (Jedox Experience builds new models and reports only; say so in plain words), report speed.
