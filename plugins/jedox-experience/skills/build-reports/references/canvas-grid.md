# The grid - every size of a canvas

> Moved verbatim from `SKILL.md` (2.0.0, 2026-11-19) to keep the skill text to the steps; the scripts enforce these rules (`wss_compile.py`, `wss_validate.py`, `wss_check_all.py`). SKILL.md wins on conflict. Section names below are the ones SKILL.md and the other references cite.

## The grid

Every canvas is built by `wss_edit.py --layout` from a short layout spec (`python3 -I scripts/wss_layout.py --example`). The spec says **what** a row holds and which of five layouts it uses; every width and height is **derived** from one row width. Nothing is typed by hand, nothing comes from weights or from a skeleton's measurements (the skeletons' own bands differ by up to 89 px, so copying their sizes never lines up). This is what makes every report aligned, equally sized and evenly stacked.

A built report's spec can be read back from the file: `python3 -I scripts/wss_layout.py --from-file REPORT.wss [--sheet SHEET] --out SPEC.json` . It is proven before it is written - building it gives the canvas's own grid back (`identical`, or `geometry` when Jedox added keys on save) - and REFUSED, naming the first difference, for a canvas that was made or changed by hand (every skeleton). Edit the spec and apply it with `wss_edit.py --layout SHEET SPEC.json`.

| Rule | Value at row width 1144 (the default) | Why |
|---|---|---|
| Row width | **1144 px** for every band; `"width": 1288` in the spec only for an audience on large screens (no other width) | A 1920 × 1080 laptop at 150 % Windows scaling shows about 1265 px: 1144 never scrolls sideways |
| Wide skeleton tables | A skeleton grid built for ~1330 px (Bottom-Up, OPEX) is wider than a 1112 px card: `--layout` prints a NOTE with the px to take off; narrow the month columns with `--col-width` (numbers in M / K stay readable) or keep the table `1-up` | The grid never stretches a card for one table |
| Bands | grey `band`, radius 12, padding 12 top / bottom and **8** at the sides, 12 px between cards → content 1128 | One straight left and right edge down the page |
| Card layouts | `1-up` 1128 · `2-up` 558 + 558 · `wide+narrow` 748 + 368 · `narrow+wide` 368 + 748 · `3-up` 368 × 3 | A 3-column grid: a narrow card is exactly as wide as a 3-up card, so edges line up from row to row. 65 / 35, 70 / 30 and 60 / 40 all map to `wide+narrow` |
| White space | each band sits in a **white wrapper row**: padding 24 top on the first, 12 / 12 between, 16 under the last = 24 px between bands; justify center on wrapper and band | Jedox draws no canvas root gap and stretches a top-level row to the page: a band straight on the root touches its neighbours. Never a spacer Label |
| KPI rows | native KPI cards **240 × 106** (200 with 5 cards, 178 with 6), card padding 12 / 16; **balanced gaps**: the same space between the cards and at both ends (3 cards 106, 4 cards 36, 5 cards 24, 6 cards 10); 7–12 KPIs → balanced rows (8 → 4 + 4), with `"kpi_headings"` per row at 8+ | Fewer cards get wider gaps, more cards narrower ones; the row always spans the full width |
| KPI stack | `"kind": "kpi-stack"`: 2–3 compact KPI cards stacked in a narrow card, gap 8, at least 82 px each (compiled from a `"type": "kpi_stack"` panel, panel-options.md) | KPIs beside a bridge or table when a KPI row is not the first thing to read (variance, scenario) |
| Cards | white column, padding 8, a **30 px header row** (title left; the POV tag or the card's buttons right), vgap 4, content: **card height = content + 50**. Every card of a row has a title, or none | Equal headers keep equal heights |
| Heights | each card's content height is its own (`"height"`, `"frame"` = the `--fit-frame` size, `"rows": N` = 24 + 20 × N) or the layout's default (1-up 240 · 2-up 260 · wide+narrow / narrow+wide 280 · 3-up 200); a KPI stack needs at least 82 per card. The row takes the tallest; a row `"height"` that is too small is raised with a NOTE. In the mockup spec give a `"frame"` table its `"rows"` so the mockup draws it at the built height | Cards of one row are always equal; shorter content is top-aligned |
| Banner and filter bar | navy banner 52 high (title left, navigation buttons right), the white filter bar under it with the pink rule, sticky; they touch | — |
| Filters | ComboBox 59 high, width = min(240, what fits), 16 apart; a second filter row when a box would fall under 150 px | Labels are the exact dimension names |
| Buttons and titles | sized from their text: a button 7.3 px per character + 24, a title and a tag from their text | Nothing is cut off; `--layout` prints a NOTE for a title that does not fit |

**Which layout for what:**
- A hierarchy (tree) table, an entry grid, or a table with more than 8 data columns → `1-up`, alone.
- A chart with a smaller chart, a doughnut or a KPI stack beside it → `wide+narrow`.
- Two equal charts or two tables of the same kind → `2-up`.
- Three small visuals → `3-up`. A 3-up card is too narrow for status or description columns: use `2-up`.
- At most 5 content rows; more go on a second, linked screen. Recipes per report type are in `report-intelligence`, `references/report-types.md` (*Grid rows*).

**Charts are anchored, never stretched.** Jedox draws a dchart placed on the canvas from its **anchor** on its sheet (`lctn` minus `pos_offsets`), not from the cell. `--layout` anchors every chart over normal-width columns, a little larger than the chart, centred (proven in Jedox 2026-11-12). A copied chart keeps its skeleton anchor (it outgrows the card and the row wraps); one column widened to the chart's width draws a sliver. Never `--col-width` an anchor column.

**Tables are never squeezed.** A tree table keeps the skeleton's column widths, row heights and indent, gets a `1-up` row and opens expanded so its size is stable. A frame around a DynaRange covers the header, the template row and one spare row: the DynaRange inserts its rows inside the frame. A frame that ends on the template row stays one row high. `--fit-frame` does it and resets the frame offsets; then `"height": "frame"` in the spec.

**Tables fill their card's width.** A compiled table sizes its columns from the card (the label takes the rest, never narrower than a number needs); a planning grid (line items too) that would cover less than 85 % of its card - small numbers in a wide card, its label columns capped - gives the rest to its year total and 12 months (Round B: `NOTE fill:`; a frozen grid keeps the scrollbar's room; a grid already at 85 % is built as before); the validator warns on a table frame whose content covers less than 85 % of its card ("white space beside it", check-all row 2). The fix is content that answers a question of the brief (the months, the year totals, the variance) or a narrower layout - never filler. Every table and planning grid sits alone on its own sheet (`Table1`, `Table2` ...; the charts on `Chart`): a DynaRange inserts whole sheet rows when the user opens it, and a chart anchored across those rows was stretched by every opened product (import 2026-11-21) - the validator fails an element across the rows a DynaRange grows into (`sheet:`).

**The mockup draws each table as tall as the build opens it** (Round B, R20 - Rohan: "the mockup drew 664 px while the build made 616 px"). One rule sizes a table frame (`wss_layout.frame_card_h`): in the compiler the card = the rows the table opens with (header + the DynaRange's rows from the profile hierarchy) + the empty spare rows of its range + 4 px, at least 100 (a frozen large tree: its Max height, 600); `--fit-frame` uses it as header + rows + one spare row, no edge. The compiler writes the rows' height into the layout as `"_content_h"`; the mockup draws the table at that height and leaves the rest of the card white, as Jedox shows it. `wss_render.py --mockup` (check-all row 2) fails when the build's opened table differs from the approved mockup by more than 2 px (`look: mockup - frame ...: the mockup draws its table N px tall, the build's opened table is M px`); a DynaRange opened without the profile hierarchy is not judged. A nested table's mockup approved before Round B is drawn again (its spacer rows are 6 px now, not 8).

**Text is measured before the build.** `--layout` and `wss_mockup.py` estimate every title, tag, button and KPI caption (Segoe UI) and print a NOTE / CHECK for any that will not fit; the validator measures the finished file again. Shorten the text, never let it wrap: put a long period ("vs Budget · Aug YTD") in the KPI row heading or the card's POV tag instead. A compiled KPI card's comparison line ("▲ 4.3%   vs 196.07K Forecast 3+9 2025") is measured by the compiler itself: a comparison version whose Name does not fit one line of the narrowest KPI card gets a short form (finance abbreviations first - Forecast → FC, Budget → Bud. - then the short-label rule), read through `rngKpiCmpName` on the Parameter sheet, and an `INFO KPI comparison:` line lists every change; versions that fit keep their Name. On cards narrower than ~240 px (5 or 6 cards in a 1144 px row) not even a short form fits - the INFO line says so: give the KPIs rows of at most 4 cards or `"width": 1288`.

## Round J opt-ins (2026-12-03): hero, split, 4-up, 1600, card guide, numbered steps, macro buttons

Every key below is **opt-in**: a report.json without them builds byte for byte as before (`wss_screen.py` is imported only
then). The geometry is `wss_layout.py`'s, so the mockup, `--layout`, the validator, the drawing and `--from-file` agree.

| Key | What it builds | px (1144 · 1288 · 1600) | Refused / said |
|---|---|---|---|
| row `"layout": "hero"` | one full-width card on top: the main answer, a little taller than the rest (F14: importance by position, size steps modest) | 1128 · 1272 · 1584 wide; without a height of its own: as tall as the tallest other chart row, up to **1.25 x** the lowest, at most 360 (no other row: 360); a native chart's 300 px default is dropped so the rule sizes it | ERROR spec: not the first content row, two heroes. NOTE: its own height over 1.25 x the others (the mockup flags it) |
| `"layout": "split-narrow"` | the **wide** card left + the **narrow** column split into two stacked cards (panels: wide, top, bottom) | 748 + [368 / 368] · 844 + [416 / 416] · 1052 + [520 / 520] | the stacked cards share the row: (h1 + 50) + 12 + (h2 + 50) = h + 50; a stacked card without a height of its own needs 100 and takes the spare px (a table keeps its exact height) |
| `"layout": "split-wide"` | the **wide** column split into two stacked cards + the **narrow** card right (panels: top, bottom, narrow) | [748 / 748] + 368 · [844 / 844] + 416 · [1052 / 1052] + 520 | as split-narrow. Both sit on the wide+narrow columns, so their edges line up with every other row |
| `"layout": "4-up"` | four equal cards (the reference reports' equal-rhythm rows) | 273 · 309 · 387 each | edges do not line up with 3-column rows (accepted, as KPI rows). The widget minimum widths refuse wide widgets; the design check WARNs on a chart by month in a 4-up card |
| `"width": 1600` | the reference reports' grid (Executive Dashboard, Actuals and Variance: canvas maxWidth 1705) for large screens / 100 % scaling - **never auto-picked**, one width per report | cards 1584 · 786 + 786 · 1052 + 520 · 520 x 3 · 387 x 4; KPI cards widen: 336 (1-4 cards), 280 (5), 249 (6) | release gate: one import at 1600 on a laptop at its normal scaling AND a large monitor |
| panel `"guide": TEXT or FORMULA` | a grey guide right of the card title (P2, every reference report: "bars = actual · ◆ = comparison", "INPUT · one comment per office per month", "collapsed · click to expand"): a Label 28 px high, 12 px Segoe UI 400, `#637381`, `textHorAlign` right | sized from its text; the title keeps its room - a guide that does not fit beside it gets what is left (at least 40 px) and a NOTE | ERROR spec: no card title, empty, over 80 characters (a formula: 400). Coexists with the tag, the CheckBox and the buttons (order: title, guide, CheckBox, tag, buttons). The finalise `"hint"` (a line under the header) is unchanged |
| row `"steps": true` | numbered step cards (P15, What-if Studio: "1 · Start the Scenario" ... "3 · Promote the Winner"): the titles "N · title" across every step row of the report, an arrow Label (navy 14 px bold, 20 px) at the right end of each step card's header - `→` to the next card of the row, `↓` to the next step row; the last step has none | the arrow takes 20 + 8 px of the header | ERROR spec: a split row (it stacks cards), a step card without a title, two or more buttons on a step card (one action per step), fewer than 2 step cards, a value other than true |
| panel button `{"text", "macro": "Module1.<function>"}` | a Button whose `macros` property is `{"click":"Module1.<function>"}` and whose click actions are empty (`events` `{}`) - the reference reports' macro buttons (What-if Studio btn1..btnCalcAll, Workforce Plan's pager) - and the workbook's macro module `Module1` (a `macromdl` element: `funclist`, `name`, `type`, `src`) holding the spec's `"macro_code"` (PHP functions, a text or a list of lines) and the certified macros it uses | a panel button, sized from its text | ERROR spec: a module other than Module1, a function the workbook will not contain (not in `"macro_code"`, not certified), a function with arguments, `"<?php"` in the code, unbalanced braces, a function defined twice or named like a certified one. The validator fails a Button that calls a module or function the file does not hold |

**A doughnut in a short card** (import 2026-12-04): a stacked split card is short (504 x 139 at 1600); with its legend
below and the slice labels' 30 px distance Jedox drew a ~25 px ring. Below 200 px chart height the compiler puts a
doughnut's legend on the right and drops the slice labels (the shares stay in the tooltip); `wss_render.py` flags a ring
under 80 px (`look: chart`). Prefer a bar or a short list in a stacked card; a doughnut fits a full-height card better.

**Certified macros** (`wss_screen.CERTIFIED`, harmless - no cube write, no job): `Module1.recalc_report` =
`function recalc_report { return __recalc; }` (Workforce Plan's `refresh_list`). A `"macro_code"` that writes or
runs (`palo_setdata`, `->value =`, `integrator_start_job` ...) is built with an `INFO macro:` line - say it in the delivery
and test it on a copy. **Running a macro is unproven until the import**: `wss-format-guide.md` records that canvas-local
buttons could not run PHP macros in an earlier import, while the reference reports' Workforce Plan holds canvas-local macro
buttons (its pager) - the first import of a macro button decides it (click it once; the effect must show).

**Read back:** `--from-file` reads a split row (a transparent column of two white cards beside a card), a 4-up row, the
guide (the 28 px Label after the title) and a step arrow (the 20 px Label last in the header) back and rebuilds the canvas
identically; the first content row reads back as `hero` when it is one full-width card taller than every other row and at
most 1.25 x the lowest (the rebuild is the same either way); `"steps"` reads back as the numbered titles and arrows it
built.

## Freeze panes (large trees only, 2026-11-23)

A frame on the canvas (the Worksheet element) can scroll inside itself with its top rows fixed - Designer: *Freeze panes*, *Max width*, *Max height*, *Freeze rows*; saved on the canvas cell as `"isFrozen": true, "frozenRows": n, "maxWidth": w, "maxHeight": h` (read from the Bottom_Up Revenue Plan report: Frame1 = `Tabelle1!A6:AK29`, Freeze rows 6 = sheet rows 6-11, the title down to the month header - **Freeze rows count from the first row of the frame's range**). The compiler uses it only where it helps:

- **Large tree** - the table's or planning grid's tree, fully expanded (root and every descendant x rows per element), is taller than **600 px**: Freeze panes on, Freeze rows = the header rows at the top of the frame range (1 for a statement table and a planning grid, 2 for a measures table: version block + measure names), Max height 600, Max width = the card width, and the frame opens at its table's height capped at 600. 600 px fits below the filters and KPI cards on a ~965 px screen, so the user scrolls once, inside the frame, with the header in view (user decision 2026-11-23; the Bottom_Up reference uses 1000, which runs off that screen).
- **Small tree** - unchanged: no freeze, Max width / height unset, the frame shows the whole table.
- Freeze *columns* is not used: no reference shows how Jedox saves it.

Checks: `wss_render.py` accepts a frame shorter than its tree only when it is frozen and as tall as its Max height (otherwise `frame cut`); `wss_validate.py --profile` WARNs on a large tree without frozen header rows, on freeze panes over a small tree, and on Freeze rows that do not match the header above the DynaRange.

