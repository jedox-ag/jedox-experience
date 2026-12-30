# Report templates for the Experience models

Prebuilt, approved report designs for the Experience models. Each template is a `report.json` spec (the brief, the
filters, the KPI row, the content rows, the labels) in which every company-specific element - the database, the legal
entities, the P&L steps and lines - is a **role token** (`@DB`, `@LE_BASE`, `@REVENUE`, `@REVENUE_LINES` ...).
`scripts/experience_template.py` reads the roles from the user's live model (raw.json `"hierarchy"`, the consolidation
weights) and writes a normal report.json, so a prospect's renamed entities and accounts are picked up by themselves.

| Model | Template | Shows | Status |
|---|---|---|---|
| P&L Planning (`PnL_<Company>`) | `pnl-planning/pnl-overview.report.json` | P&L Overview: KPI cards Revenue, Gross Profit, EBITDA, Profit before Tax · Revenue by Month · Revenue by Business Line · Revenue-to-Profit bridge · EBITDA by Legal Entity | approved and imported 2026-12-14 |
| P&L Planning | `pnl-planning/pnl-statement.report.json` | P&L Statement (1288 wide): KPI cards Revenue, Cost of Sales, Operating Expenses, Profit before Tax · Revenue and EBITDA by Month · the P&L for the year against the comparison · the P&L by month (both trees open at the main steps) | approved and imported 2026-12-14 |
| P&L Planning | `pnl-planning/pnl-variance.report.json` | P&L Variance Analysis (no Legal Entity filter - the bridge splits by entity): KPI cards · Profit before Tax bridge by Legal Entity · Revenue by Business Line · EBITDA by Legal Entity and Month (heatmap) · every line with its variance (tree at the main steps) | approved and imported 2026-12-14 |

| Sales Planning (`Sales_<Company>`) | `sales-planning/sales-overview.report.json` | Sales Overview (1288 wide): Revenue and Volume by Month (columns + a line on a second axis) beside a Year at a Glance stack of Volume, Price and Revenue · Revenue by Product Group · by Legal Entity · by Product Line and Country (heatmap). Needs the price rule on the cube (build-model writes it) | approved and imported 2026-12-14 |
| Sales Planning | `sales-planning/customer-product.report.json` | Customer and Product Performance (1288 wide, all native - no widgets): Revenue of the top 15 customers against the comparison (paired bars, largest first, from a live ranking read) beside Revenue and Price by Product Line (columns + a price line on a second axis, short line labels) · every customer, the tree opened at area > country > region, customers collapsed, with volume, price and revenue against the comparison and Var. % | approved and imported 2026-12-16 |
| Sales Planning | `sales-planning/sales-variance.report.json` | Sales Variance Analysis (1288 wide, all native, no new rule): a zoomed Net Sales bridge by product line (`"bridge": "stacked", "zoom": true` - the steps readable between two large totals, the real values in the category labels) beside a Gap at a Glance stack of Revenue, Volume and Price · Revenue and Price by Month, Volume by Product Line against the comparison, a Volume x Price bubble by product line · every product, the tree opened at group > line, with volume, price and revenue against the comparison and Var. % | locked 2026-12-16 |

| OPEX Planning (`OPEX_<Company>`) | `opex-planning/opex-overview.report.json` | OPEX Overview (1288 wide, all native, for the CFO): OPEX by Month (Actual against Budget) beside a Period at a Glance stack of Total OPEX, Personnel and Admin · a zoomed Budget-to-Actual bridge by cost-centre group beside OPEX by cost-centre group (doughnut) · every cost centre, the tree opened at the groups, with Actual, Budget, Var. and Var. % (costs: under budget green). Opens on Actual against Budget of the same period (`"prior_year": []`), on the last full quarter with Actual; check-all takes the `_template.accept` line | locked 2026-12-16 |
| OPEX Planning | `opex-planning/cost-center-statement.report.json` | Cost Center Statement (1288 wide, for cost centre owners, one certified chart): the Cost Center filter opens on the first cost centre (`@CC_FIRST`) · OPEX by Month (Actual against Budget, full width) · Cost Groups against Budget (variance chart over `@CT_SUBGROUPS`, green under / red over, `"unit": "K"`) beside a Period at a Glance stack · the cost-type statement, tree opened at the subgroups, with Actual, Budget, Var. and Var. %. Opens on Actual against Budget of the same period; check-all takes `--native` and the `_template.accept` line | locked 2026-12-16 |
| OPEX Planning | `opex-planning/opex-variance.report.json` | OPEX Variance Analysis (1288 wide, for controllers, two of the template's own charts `gapgrid.html` and `budgetuse.html` next to it - the fill copies them next to report.json, `"_feed"` builds their feeds from the live hierarchy): a grid of every cost centre under its group by cost subgroup, each cell the gap to Budget (green under, red over, overspends solid red), the row gap and the gap by month of the time default's year · the budget used per cost subgroup (Actual as % of Budget on a zoomed scale, 100 % line) beside a Gap at a Glance stack of native KPI cards · every cost centre (tree opened at the groups) with Personnel, Admin and Total OPEX in Actual, Budget and Var. %. Opens on Actual against Budget, 2026-Q3 |

The P&L Planning and Sales Planning sets are complete: these three are offered after a P&L model is built (SKILL.md, *After a model is built*). OPEX Planning: the Overview, the Cost Center Statement and the Variance Analysis are locked - all three sets are complete.

## Use

1. Build the model profile as usual (*Build*, step 2: raw.json with `"hierarchy"`, the probes, profile.json).
2. `python3 -I scripts/experience_template.py fill references/experience-templates/<model>/<template>.report.json WORK/raw.json WORK/report.json --profile WORK/profile.json`
   - `NEXT` (exit 4): the template ranks members live (`@TOP_CUSTOMERS`) - run the one read it prints, save the output, run the fill again with `--ranking <file>`.
   - `STOP` (exit 3): the model is not an Experience model of that kind - design the report as usual.
3. Draw the mockup from WORK/report.json (*Build*, step 3) in the background - it must print `MOCKUP: OK` (step 7
   compares with its layout file). Do not show it and ask no question: picking the report is the approval (user decision 2026-12-24).
   Send the build-time message, then go on.
4. Compile, `wss_check_all.py`, deliver (*Build*, steps 4-10).

`python3 -I scripts/experience_template.py list` lists the templates.
