# Change history - Jedox Experience

## 1.0.0, P&L report templates and billions on KPI cards (2026-12-14)

- `build-reports/references/experience-templates/pnl-planning/pnl-overview.report.json`: the approved P&L Overview
  (4 KPI cards, Revenue by Month, Revenue by Business Line, Revenue-to-Profit bridge, EBITDA by Legal Entity, section
  headings) as a template; every company-specific element is a role token.
- `.../pnl-planning/pnl-statement.report.json`: the approved P&L Statement (KPI cards, Revenue and EBITDA by Month,
  the P&L for the year with variance, the P&L by month; trees open at the main P&L steps; 1288 wide).
- `.../pnl-planning/pnl-variance.report.json`: the approved P&L Variance Analysis (profit bridge by legal entity,
  revenue by business line, EBITDA heatmap by entity and month, every line with its variance).
- `build-reports` SKILL.md, *After a model is built*: a P&L Planning model is offered the three templates by name.
- `build-reports/references/import-steps.md`: step-by-step instructions for someone new to Jedox (download, Designer >
  Files > Default > Public Files > Import, open, File > Preview, try a filter, optional Publish, screenshot, replace on
  re-import), sent with every delivered report.
- `build-model/references/upload-steps.md`: the same beginner steps for putting a file into Jedox, used by the P&L,
  OPEX and Sales files, by the load file of any other workbook (the Approve question now carries the steps) and by the
  re-upload question. build-reports *Jedox Experience*: every Jedox instruction is step by step.
- Templates tested on a second, renamed company (other entities, revenue and cost lines): all three fill and draw;
  the Variance template no longer carries Cemex revenue-line labels (short labels are made from the user's own names),
  and two entities that would get the same short label keep their full Names.
- `scripts/experience_template.py`: fills a template from the live model's hierarchy (P&L steps by their weights,
  legal entities, short entity labels) into a normal report.json. Proven: filled for PnLPlanning_CemexUSA it equals
  the imported report's spec.
- `scripts/wss_ops.py`: KPI cards show billions ("1.71B") from 1,000,000,000 up; before, they showed "1,710.41M".
- `build-reports` SKILL.md, *Report templates*: the fill step.

## 1.0.0, clearer upload step for the Experience files (2026-12-14)

- `build-model` section 0, `references/experience-pnl.md`, `experience-sales.md`, `experience-opex.md`: after the file
  summary and the model, the upload step stands on its own (Designer > Files > Default > Public Files > Import >
  Upload file, "Convert to Jedox WSS file" unticked, not Create database, name unchanged). The gate is now one clear
  question, "Have you uploaded it?" (Yes, uploaded - start building / Not yet), and the question itself carries the
  steps, because the question box can hide the text above it. A file not found, or "Not yet", sends the same question
  again; nothing is written before Jedox can read the file.
- `scripts/experience_files.py`: a chat upload can add "-<8 hex>" to the file name; it is removed before the company,
  database and Jedox file name are read (clean_name).
- Tested in chat on the P&L file: summary, upload step and question shown as the prospect sees them; file check passed.

## 1.0.0, version number (2026-12-11)

- First release number of Jedox Experience set to 1.0.0.

## 1.0.0, OPEX Planning file built straight away (2026-12-11)

- `build-model` section 0 now also recognises an OPEX Planning workbook (tab Source Export, the 13 tagged headers,
  6,846 bookings, the control totals). One Integrator project reads it directly from Public Files: Cost Center
  (All Cost Centers > group > cost centre, ID = code), Cost Type (All Cost Types > total > subgroup > cost element,
  ID = code), Month 2024-2029 without YTD, Version with Variance, Input, every dimension typed, and the cube Cost Center
  with persisted drill-through (Booking Reference, User, Booking Text). Database OPEXPlanning_<Company>, project + _ETL.
- Proven live on a renamed file: 8 loads, 0 errors, totals by version, year, cost-centre group and cost-type total
  equal to the file.
- `references/experience-opex.md`: the messages of that path.

## 1.0.0, P&L Planning file built straight away (2026-12-11)

- `build-model` section 0 now also recognises a P&L Planning workbook (tabs PnL Data, Account Structure, Legal Entity;
  3,312 values, 23 accounts, 3 entities, the 7 subtotals, the control totals). One Integrator project reads all three
  tabs directly from Public Files and turns the codes into the names: Legal Entity (name, ID = code, Country), PnL
  Account as the file's parent-child tree with its +1/-1 weights (name, ID = code, Account Type) under All PnL
  Accounts, Month without YTD, Version with Variance, Input, every dimension typed, then the data load and a check of
  all 7 subtotals and Profit before Tax by entity and year. Database PnLPlanning_<Company>, project + _ETL.
- Proven live on a renamed file: 8 loads, 0 errors, every subtotal equal to the file to the cent.
- `references/experience-pnl.md`: the messages of that path. README unchanged in meaning (it names the Experience files).

## 1.0.0, Sales Planning file built straight away (2026-12-11)

- `build-model` section 0 (E1-E6) and `scripts/experience_files.py`: a Sales Planning workbook (sheet Sales, the 19
  tagged headers, 16,146 rows, Revenue = Volume x Price, the control totals) is recognised by its structure, whatever
  its names. Its model is built live through one Integrator project that reads the Excel file directly from Public
  Files: Month (2023-2029, quarters, no YTD), Version with Variance, Legal Entity, Product (names as elements, the code
  as attribute ID), Customer (area > country > region > customer), the measures with the price format, every
  dimension typed, then the data load and a check of every total against the file. Database SalesPlanning_<Company>,
  project SalesPlanning_<Company>_ETL. One gate; the file is checked in Jedox before the database is created.
- Proven live on a renamed file: 10 loads, 0 errors, totals equal to the file to the cent.
- `references/experience-sales.md`: the messages of that path. Any other file takes the runbook unchanged.

## 1.0.0, neutral wording (2026-12-11)

- Internal names (tenants, connectors, demo databases, people, other plugins) replaced by neutral wording in the
  skills, references and script comments; the capture step that needed a specific connector is removed. The bundled
  sample reports and their notes keep the database names they hold. Licence: Proprietary. No behaviour changed.

## 1.0.0, no hooks (2026-12-11)

- Removed `hooks/`. A hook runs on the user's own PC before Jedox write calls; when PowerShell is slow or held back
  (antivirus, AppLocker), the app showed "a hook gave no usable answer". The report-checker agent stays read-only
  through its own rules (only read tools, every write tool named as forbidden).

## 1.0.0 (2026-12-10)

- First release of Jedox Experience: three skills (`build-model`, `build-reports`, `mcp-tools-guide`) and the
  `report-checker` agent.
- Reports are native first; a hybrid chart only for a visual native Jedox cannot draw.
- Every message the user sees is in plain words; the plugin offers reports as soon as a model is built.
- A folder for ready report templates of the Experience models (`build-reports/references/experience-templates/`).
