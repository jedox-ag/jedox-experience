# Folded reference: jedox-pnl-dashboard (P&L dashboard recipe, Accelerator config keys, widget-on-canvas)

> **Provenance.** Folded on 2026-11-07 from the `jedox-pnl-dashboard` skill, which is being retired. Its bundled `jedox-pnl-dashboard-template.wss` was never shipped with the installed copy, so build from `assets/skeletons/` with the recipe below. The closest skeleton is `Integrated_Profit_and_Loss_FPA_Trial.wss` for the table, or `Dashboard_Head_of_Sales.wss` for the canvas shell.
>
> **What wins.** SKILL.md wins on conflict. The skill's **gradient header** is dropped as a look, because the tokens use a solid `navy` header. The **technique** it needed, a widget placed on a canvas, is kept below.

## What to collect first (P&L specifics)

These are on top of SKILL.md *Build* steps 1–2:

1. **Data-bearing POV members.** For example Currency = `LC`, Partner Entity = `All Partner Entities`, Measure = `Input`. A wrong POV shows zeros, not errors.
2. **The account root.** On an Accelerator model, read it from the model config key (below) instead of hardcoding it.
3. **The alias attribute** holding descriptive account names, for example `ID_Name`.
4. **Which three dimensions are filters.** Default: Version, Month, Legal Entity.
5. **The KPI accounts / measures and the comparison version.** Default comparison: Previous Year.

## Account root from the Accelerator config key

- **Where settings live:** the `pkgs` database.
- **Config dimension:** `{namespace}_com.jedox.{modelname}~config`. The namespace is optional, and `{modelname}` is the **technical** model name, which can differ from the display name.
  - Ask whether the model sits in a namespace, and for the technical name.
  - If either is unclear, list the `pkgs` dimensions and match the `*com.jedox.{modelname}~config` suffix.
- **Config cube:** `#_` + the config dimension name. Its dimensions, in order, are `#_<configdim>_` (columns value / type / desc / categ / show / perm), `<configdim>` (the setting keys) and `#_LANGUAGE`.
- **Read a key:** POV `#_LANGUAGE` = `~`; rows = `<configdim>` element = the key; columns = `#_<configdim>_` element `value`. Confirmed: `pnl_account` → `300000`.
- **Common keys:**
  - `pnl_account` — P&L rows root
  - `bs_signstandard` — balance-sheet sign convention
  - `system.database`, `system.connection`
  - `integrator.seq`
  - `system.etlmodelpath`
- **Wire the resolved root into the account DynaRange in all three places:** the `ss_func` HFILTER argument, `_preview_val`, and the `_gendata` `structural` entry.

## Build order (validated incrementally)

1. **Canvas shell:** header label, title, POV breadcrumb.
2. **Filter ComboBoxes:** each is a `<definedName>` + pill cell + `formel_type?ro=ComboBox` element, with the POV cells reading the pills.
3. **KPI cards:** four `kind:kpi` cells.
4. **The comparison version** (default Previous Year) on each KPI card.
5. **The account × month table** as a 2D DynaRange:
   - accounts on rows from the config-key root, with `level:1`, `indent:true`, `drill:true`;
   - months across in a horizontal DynaRange: the 12 base months of the year with the base-month TFILTER (`folded-wss-reporting.md`, *Subset patterns*), never the year's children, which are quarters on a Year › Quarter › Month dimension;
   - data cell = `PALO.DATAC(rngDB, …)` with one `PALO.EL` per dimension in cube order, reading the DynaRange label and header cells.
6. **A frame on the canvas** exposing the table range. Freeze the label column(s).
7. **Account aliases:**
   - set the account DynaRange `hbdata.alias: true`;
   - point its `_gendata` `alias1` at the alias attribute;
   - check that the values still populate. If they blank out, switch to a hidden key column plus a separate display column.

## A custom HTML widget on a canvas

A widget used as a canvas component lives on a **separate worksheet**. The canvas grid cell references it by `sheet` and an `id` of the form `<sheet>-widget-<name>-<index>`, in the same pattern as frames (`<sheet>-frame-<name>-<index>`).

Verified in this package's skeletons, where spaces in the sheet name become `_` in the id:

```
{"type":"cell","kind":"widget","name":"RevenueTrajectory","sheet":"Revenue Trajectory","id":"Revenue_Trajectory-widget-RevenueTrajectory-0","width":1316,"height":334,…}
```

This comes from Top_Down_Revenue_Plan. OPEX_Forecast (`OPEX_Charts-widget-wgtOpexCharts-0`) and Driver_Tree (`Widget-widget-Widget1-0`) follow the same pattern.

To drive the widget from a cell (for example an editable title), watch that cell through the widget's source range and target (`dsrc`, `data.trange`), and update it in `__exec(params)`. Live refresh only runs in the Jedox web client.

## Connection rule and its exception

- **Formulas:** every formula uses the named range `rngDB` (`PALO.SUBSET(rngDB,…)`, `PALO.DATAC(rngDB,…)`, `PALO.VIEW.TABLEXML(rngDB,…)`). Never hardcode the database in a formula.
- **Exception:** DynaRange `_gendata` and other subset-editor metadata carry the **literal** database name. The skeletons show the tuple form `[true,"$rngDB","localhost/<DB>"]`. When retargeting, replace the literal there too; `wss_inspect.py` lists it under `DB_REFERENCES`.

## Sizing and fit

- Tighten a frame's source range to the actual content: no empty leading column, no empty trailing rows; `--fit-frame` sizes a DynaRange frame, and the card height follows from the grid (SKILL.md *The grid*).
- If alias names are wider than the label column, widen that column and take the width off the month columns with `--col-width`, so the table still fits its card; a table that needs more width gets a `1-up` row. Never widen a frame beyond its card.

## Re-zip and edit details

- **Re-zip.** `ZipInfo(date_time=(2024,1,1,0,0,0))`, `external_attr=0o600<<16`, `[Content_Types].xml` first, `ZIP_DEFLATED`. `scripts/wss_edit.py` keeps the original entry order and info, which also works.
- **Escaping.** Embedded JSON (`hbdata`, `_gendata`, `grid`) sits in `<vt_string>` with **literal** quotes in the skeletons of this package. Edit it by plain-text replacement on unique anchors, and do not `html.escape` an already-stored value. The retired skill claimed `grid` is HTML-escaped. That is false for these skeletons, so check the actual file.
