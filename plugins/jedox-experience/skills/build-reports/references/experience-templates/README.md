# Report templates for the Experience models

Prebuilt, approved report designs for the Experience models. Each template is a `report.json` spec (the brief, the
filters, the KPI row, the content rows, the labels) in which every company-specific element - the database, the legal
entities, the P&L steps and lines - is a **role token** (`@DB`, `@LE_BASE`, `@REVENUE`, `@REVENUE_LINES` ...).
`scripts/experience_template.py` reads the roles from the user's live model (raw.json `"hierarchy"`, the consolidation
weights) and writes a normal report.json, so a prospect's renamed entities and accounts are picked up by themselves.

| Model | Template | Shows | Status |
|---|---|---|---|
| P&L Planning (`PnLPlanning_<Company>`) | `pnl-planning/pnl-overview.report.json` | P&L Overview: KPI cards Revenue, Gross Profit, EBITDA, Profit before Tax · Revenue by Month · Revenue by Business Line · Revenue-to-Profit bridge · EBITDA by Legal Entity | approved and imported 2026-12-14 |
| P&L Planning | `pnl-planning/pnl-statement.report.json` | P&L Statement (1288 wide): KPI cards Revenue, Cost of Sales, Operating Expenses, Profit before Tax · Revenue and EBITDA by Month · the P&L for the year against the comparison · the P&L by month (both trees open at the main steps) | approved and imported 2026-12-14 |
| P&L Planning | `pnl-planning/pnl-variance.report.json` | P&L Variance Analysis (no Legal Entity filter - the bridge splits by entity): KPI cards · Profit before Tax bridge by Legal Entity · Revenue by Business Line · EBITDA by Legal Entity and Month (heatmap) · every line with its variance (tree at the main steps) | approved and imported 2026-12-14 |

The P&L Planning set is complete: these three are offered after a P&L model is built (SKILL.md, *After a model is built*).

## Use

1. Build the model profile as usual (*Build*, step 2: raw.json with `"hierarchy"`, the probes, profile.json).
2. `python3 -I scripts/experience_template.py fill references/experience-templates/<model>/<template>.report.json WORK/raw.json WORK/report.json`
   - `STOP` (exit 3): the model is not an Experience model of that kind - design the report as usual.
3. Draw the mockup from WORK/report.json (*Build*, step 3) - it must print `MOCKUP: OK`; show it with the one-line
   description of the template and ask the one approval question (the brief and layout are already approved).
4. Compile, `wss_check_all.py`, deliver (*Build*, steps 4-10).

`python3 -I scripts/experience_template.py list` lists the templates.
