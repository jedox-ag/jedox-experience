# Weekly / daily Time dimension (rare case)

**When this applies.** Almost every model this skill builds uses a Month-type Time dimension in the module's default shape (`Year-Quarter-Month` for monthly data, the data years plus 1 before and 3 after, `…_YTD` only when the files show year-to-date figures; `--time-levels year-month` without quarters). Use this note only when the source files, or the presenter, make it explicit that planning or reporting happens at **week** or **day** level — not as a default, and not guessed from the file layout, since the profiler has no detection logic for this yet (see *Open gap* below).

**What the asset is.** `assets/time-dimension/Day-with-weeks.jds` is a real Jedox-exported dimension script for a **Day**-type Time dimension (Template = Day in the New Dimension dialog) with the **Weeks** option switched on. It is a ground-truth reference for what Jedox actually writes — read it before building anything at week or day grain, rather than inventing the shape.

**What it proves, read from the file itself:**

- `TimeEditorConf` for this shape:
  `{"LEVELTYPE":"YEAR-MONTH-DAY","STARTYEAR":2026,"ENDYEAR":2028,"ADDITIONALELEMENTYEAR":false,"ADDITIONALELEMENTMONTH":false,"OPENINGPERIOD":false,"DUMMYELEMENT":true,"SEPARATEHIERARCHIES":false,"CURRENTYEARHIERARCHIES":"000000","WEEKFIRSTDAY":"Monday","WEEKMINIMALDAYS":4}`
  Written the same way every other Time dimension is: `CELL_REPLACE` into `#_#_DIMENSION_`, attribute `TimeEditorConf`, cell `~` — i.e. via `modeller_SetdataBulk` in this skill's own flow, not a UI click.
- Weeks are a **separate parallel hierarchy**, not inserted into the Year>Month>Day tree: root `All Days (Week)` → year nodes `2026 (Week)`, `2027 (Week)`, `2028 (Week)` → week elements `2026-W00` … `2026-W53` (ISO week numbering, zero-padded two digits, up to 53).
- Each week element consolidates its actual days, weight 1 each, e.g. `2026-W01` = `2026-01-01`, `2026-01-02`, `2026-01-03`, `2026-01-04` (partial first week because the year doesn't start on Monday).
- Week elements get full attribute coverage the same as any other Time element: `Name`/`Description` in four languages (`"2026 wk1"` / `"2026 KW1"` / `"2026 sem1"` / `"2026 sem1"`), plus the standard traversal attributes (`NextYear`, `PreviousYear`, `YearValue`, `MonthValue`, etc.) reused at week grain.

**Open gap — not yet solved by this note:**

1. This file only proves **Day-type + Weeks**. It does not prove whether Jedox can build Weeks on a plain **Month**-type dimension (weekly buckets with no day level underneath). Don't assume that shape works the same way — check a live example first if a presenter needs weekly without daily detail.
2. `profile_excel.py` has no detection logic for weekly- or daily-laid-out source data (no equivalent of the existing month/quarter/YTD evidence rules). This note is reference material for a human-confirmed requirement, not an automatic path yet. If this comes up often enough to be worth automating, that is separate follow-up work: teach the profiler to recognise weekly/daily column layouts (e.g. `2027-W01` headers, day-level dates) and add a `CHECK BEFORE APPROVING` line plus a flag, the same way it already handles currency and YTD/YTG.

**If a presenter confirms weekly or daily is required:** read this note and the `.jds` file for the exact shape, build the Time dimension as Day-type (per the New Dimension template) or Month-type (unverified for Weeks — confirm live first), and write `TimeEditorConf` and the hierarchy the same way R5 already writes the Month dimension's configuration, substituting the values above.
