# HTML looks native

> Moved verbatim from `SKILL.md` (2.0.0, 2026-11-19) to keep the skill text to the steps; the scripts enforce these rules (`wss_compile.py`, `wss_validate.py`, `wss_check_all.py`). SKILL.md wins on conflict. Section names below are the ones SKILL.md and the other references cite.

## HTML looks native

Every HTML deliverable looks like the native Jedox components in `assets/screenshots/`. This applies to DB-fed widgets and to no-database pages alike.

1. **Inline `assets/html-kit.css` and build every native-looking part from its classes:**
   - `.jx-header` (title + POV breadcrumb + nav pill);
   - `.jx-filterbar` with `.jx-combo` (205 × 59);
   - `.jx-band`;
   - `.jx-kpi` (312 × 124);
   - `.jx-panel`;
   - `.jx-table`;
   - `.jx-sidebar` (starts with the first navigation group);
   - `.jx-tabs`;
   - `.jx-pagetitle` + `.jx-plan` for planning grids: one navy header row, year-total column left of the months, light-blue inputs, grey calculated rows, a thin dark cell cursor;
   - `.jx-tree` for the white tree navigation.

   **Hierarchies drill like Jedox.** Any grid or table whose members have children uses `assets/html-kit.js` (`jxGrid`, inlined):
   - a triangle on every consolidated member expands or collapses it;
   - parents consolidate their children (sum, or weighted by `parentCalc`, e.g. price = rev/units);
   - calculated rows recompute;
   - typing into a parent or year cell splashes the value down to the base cells: additive rows in proportion to their current values; weighted rows (`parentCalc`, e.g. price) and averages set every base cell to the typed value.

   In a native .wss the same behaviour comes from a DynaRange. In a DB-fed widget, `onChange` passes edits to `__set`, and a database write still needs approval.

   Do not restyle these classes. Done when no native-looking part has its own CSS.
2. **Keep the page clean:**
   - No logo or monogram, and no footnote, caption or demo label (*Design tokens*).
   - No legend or subtitle explaining cells ("blue cells are inputs").
   - No pink or coloured focus borders.
   - Short Title Case titles; the period goes in the year tag or breadcrumb, not in the title.
   - **Navigation** uses one native style: the navy sidebar (Title Case group headings, centred links) or the white tree (UPPERCASE root groups with a chevron). Group and link names are the reports the solution actually has; do not invent sections such as "Workflows". **No icons.**
3. **Check it:** `scripts/html_check.py PAGE.html`; for widget HTML inside a .wss add `--widget`. Done at zero ERROR. A page with no html-kit classes, a colour outside the *Design tokens* and a font other than Segoe UI are each an ERROR, and so is any external or third-party code (Non-negotiable 37): a pasted library (Chart.js, d3, jQuery …) or anything loaded from outside (script, style, web font, image, iframe, `@import`, `url(http…)`, `fetch`, `import`). The skeleton widgets predate the tokens and fail this check: take their feed code, never their look.
4. **Compare it visually:** present the file, take `screenshot_file_preview`, and put it next to the closest screenshot (KPI band → `standard-kpi-card-sample.png`, `kpi-cards.png`; dashboard → `sales-dashboard.png`; navigation → `pnl-report-sidebar-navigation.png`). Fix any difference in size, font, spacing or colour. Done when the components match.

