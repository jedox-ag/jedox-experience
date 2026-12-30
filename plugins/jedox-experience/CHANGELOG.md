# Change history - Jedox Experience

## Pictures before the question, and the trial link (2026-12-24)

- build-model message files, `upload-steps.md`, `SKILL.md`: `present_files` goes in a call of its own and comes back
  before the Upload question (or the offer of reports); in the same message the pictures showed only after the answer.
- Upload step 1: "Download <file> from this chat, then [open your Jedox trial](<trial link>)." The link is the
  prospect's own Jedox from `get_trial` + `/ui/studio/designer` (opens Designer), never guessed; without it, "then
  open Jedox and sign in".

## Upload pictures on every model (2026-12-24)

- build-model `SKILL.md` and the three message files: the two upload pictures always show at the upload step, and the
  Modeller picture at *See your model in Jedox*, on every model of the conversation. "Never show again" keeps them
  out of other steps only (a second model's upload step came without its pictures).

## Closing: cleaner, and the model-building time only (2026-12-24)

- build-model `SKILL.md`: E1 and R1 write `x2m/.model_start` for each build; E6 (after the check) and R8 write
  `x2m/.minutes_<database>`, the minutes from reading the file to the live, checked model.
- `experience-next-steps.md`: the closing shows those minutes (never the time spent on reports), what was built as a
  small table with ✓, the five capabilities with the icons 🔮 💠 🧠 🔄 👥, and a shorter contact part. Locked by the
  user in chat.

## Closing: only the contact picture (2026-12-24)

- `experience-next-steps.md`: the closing's `present_files` holds exactly `contact-guide.png`, nothing of an earlier
  step; "Your closing summary and the contact picture are above" named as a line never to write after it.

## Import pictures with the first report only (2026-12-24)

- `import-steps.md` and build-reports `SKILL.md` (step 10): the first report gets the full import steps with their
  pictures; from the second report on, five short steps and no pictures. The Data Insights picture once per
  conversation.

## The 9 report templates build without a draft (2026-12-24)

- build-reports `SKILL.md`, `experience-templates/README.md`, `build-time-message.md`, `experience-next-steps.md`,
  `experience-voice.md`: a picked Experience report template goes straight to the build. The layout is still drawn in
  the background (`MOCKUP: OK`, the layout file for step 7), but no draft is shown and no Build question is asked; the
  pick is the approval. Every other report keeps the draft and the Build question.

## The report first, the next options after the prospect replies (2026-12-24)

- build-reports `SKILL.md` (step 10), `experience-next-steps.md`, `import-steps.md`: the delivery ends with
  "Open your report in Jedox. When you are ready to go on, just say **next**." and the report file and pictures, with no question. The Next question (the reports not built
  yet, and the rest) comes with the prospect's next message.

## Data Insights picture after the build (2026-12-24)

- `build-time-message.md`: no picture while the report is built; "(see the picture below)" removed from the AI line.
- `import-steps.md`: `ai-insights-guide.png` is the last picture of the delivery, only when the report has KPI cards.

## No pictures at the report pick (2026-12-24)

- build-reports `SKILL.md` and `import-steps.md`: when a report is picked, only its draft is shown; the import
  pictures come only with the delivery after the build; no file of an earlier step is shown again (a run showed the
  model's upload and Modeller pictures above the Build question).

## Report options with icons (2026-12-24)

- build-reports `SKILL.md` (*After a model is built*) and `experience-next-steps.md`: every report option in the Report
  and Next questions is "📊 / 📋 / 📉 <report> · <who it is for>" with a short " · " description, for P&L, Sales and
  OPEX. The Next question still offers only the reports not built yet. Other options carry no icon. Style D, chosen by
  the user in chat.

## Shorter build messages with ticks, each picture only at its own step (2026-12-24)

- `experience-pnl.md`, `experience-sales.md`, `experience-opex.md`: the analysis, the model, the upload steps (five
  instead of six), the progress lines, the closing (one ✓ column in place of four number columns, three ✓ lines under
  *What this means for you*, *One insight*, *Built for you* on one line) and *See your model in Jedox* (five steps) are
  shorter. A ✓ marks only what is already true, never a line sent before a load. The Upload question and its options
  are unchanged. Wording locked by the user in chat (P&L preview, the same style for Sales and OPEX).
- `experience-voice.md`: the Step 1 and Step 4 lines and the three generic (own file) lines are shorter.
- `upload-steps.md`: the same five steps; the load file keeps its download line first. The question-box form is
  unchanged.
- Pictures: E1 and R1 copy the pictures to `x2m/.pictures/`; each step copies only its own picture(s) to `x2m/` right
  before `present_files`, and shows nothing of an earlier step (after a run showed all four files at the Modeller step).

## Why Jedox shortened (2026-12-24)

- `welcome.md`, all four *Why Jedox* variants: the engine sentence and the eight points are replaced by three headings
  (One model, always up to date; Plan and stay in control; Open and connected) and seven short lines. Each variant
  keeps its own opening paragraph, now ending "one live model"; the P&L opening is shorter. The Claude plan note
  stays. Wording locked by the user in chat.

## Local sample file when the customisation tool is missing (2026-12-23)

- S5 (`start-flow.md`): when `customise_experience_workbook` is not available and Jedox is still connected, the
  company is taken from `get_trial` or asked once, then the plugin skill `jedox-model-customisation` builds the
  same sample file from the bundled templates and scripts. The attach line stays as the fallback.
- The plugin now ships `jedox-model-customisation` with the Sales, P&L and OPEX templates.

## Plugin description restored, under 500 characters (2026-12-22)

- `plugin.json` description again names the three skills and the report-checker agent, in 499 characters.

## Start without a file, use-case cards and two placeholders (2026-12-21)

- build-model: a new start, *S: the start without a file*, and `references/start-flow.md`. "Start my Jedox MCP
  Experience" in a new chat sends the welcome, checks Jedox silently, says *You are all set* and shows three equal
  use-case cards (Sales, OPEX, P&L; Jedox colours, inline icons; each "15 to 20 min, model to first report"; no
  level, no "Recommended"). A normal question with the same three options replaces the cards where they cannot show.
- *Why Jedox* goes out right after the card is picked, in that card's variant, and is not sent again after the file
  is read. A file of another kind than the card is followed, with one plain line.
- S5 (`start-flow.md`): `get_trial` supplies `company_name` for an MCP Experience trial. If the name is missing, the
  prospect is asked once. `customise_experience_workbook` builds the sample file for the picked card. The prospect
  sees the file card and can download it. The build then reads that same file from the session and starts, with no
  Import click. If that fails, the attach line remains.
- Placeholder 2 (build-model, E3): the colleague's tool puts the file into Jedox Designer. Until it is added, the
  manual upload steps, the two pictures and the Upload question run unchanged; the approval question stays either way.
- Wording: the welcome says "In about 15 to 20 minutes, an Excel file becomes a live model in your own Jedox ... and a
  first report on top of it"; "Not connected" ends with "then start again"; upload step 1 says "the same file you see
  here in the chat"; the Sales analysis says "a Jedox model"; the use cases are named Sales, OPEX and P&L in messages
  (cube and file names unchanged).
- build-reports: the first Report question marks no option "(Recommended)".

## No "Talk to a Jedox expert" option in any question (2026-12-19)

- build-reports: the Report question (after a model is built) and every Next question no longer offer "Talk to a Jedox
  expert". How Jedox contacts prospects is not decided, so contact is only the one generic line in the closing message.
- Next question after the second report: the fourth option is now "I am done for now".

## Silent between tool calls (2026-12-19)

- A prospect saw an internal note ("Matched as opex. Next: the Why Jedox message (opex variant), reference file, tenant
  and name check."). The text was not in any file; it was written between two tool calls, and the rules did not say
  that such text reaches the prospect.
- build-model and build-reports: a new first rule, *Silent between tool calls*: every word in the chat reaches the
  prospect; only the texts the skill gives are written; a message with only tool calls has no text.
- build-model rule 7 now covers every step (E1 to E6, R1 to R8); the "one-line status lines when something fails"
  allowance is replaced by one fixed plain sentence.
- E1: the detect result (match true or false) is never commented on.
- Decision table: the two "one status line" rows now say no line to the prospect.
- Both `experience-voice.md` files: a new section 0 with the same rule.
- OPEX analysis: a difference that rounds to 0.0% is said as "in line with Budget".

## Why Jedox explains the technology (2026-12-19)

- `welcome.md`, all four *Why Jedox* variants (sales, P&L, OPEX, generic): the file-specific opening paragraph stays; the
  five short bullets are replaced by a short explanation of the in-memory multidimensional engine and eight points:
  cubes and dimensions, totals calculated live, rules, planning built in (spreading a figure down), drill to the booking,
  security down to the cell, open and connected (Integrator, browser, Excel), AI on the user's own data. The Claude
  plan note stays at the end. Wording approved by the user in chat.

## Progress lines that fit the file, sent exactly as written (2026-12-19)

- The *While you wait* lines now come in four variants: P&L, Sales, OPEX and generic (the user's own file). A P&L
  build no longer says "sales report" or "product, customer".
- Step 1 of 4 no longer says "who sells what": it goes out before the file is read, so it fits every file.
- Every progress line is sent word for word: no counts of loads, no "still running", no sentence added before or after.
- A *While you wait* line goes out only after a history read shows a load still queued or running; a fast load gets none.
- Own-data builds (R5, R6) now send their own generic Step 3, dimension, data and Step 4 lines.
- OPEX: the dimension line names the cost type totals from the file instead of a fixed "Personnel and Admin".
- build-reports: the same word-for-word rule; the ranking line only on reports that rank customers or products.

## Welcome by file type, and a plain "not connected" message (2026-12-19)

- `welcome.md` now has two parts: the welcome goes out first, *Why Jedox* follows once the file is read, in the wording
  of its kind (Sales, P&L, OPEX, else generic).
- When the Jedox tools are missing, the prospect reads one plain sentence and what to do - no connector or tenant words.

## 1.0.0, messages that sell, and pictures at every step (2026-12-19)

- New `experience-voice.md` in both skills: a progress line before every background step (Step 1 to 4 of 4, then
  *While you wait* lines), so the prospect never waits in silence; business value in every message; their own names
  (Net Retail Sales, never "revenue"); one insight from their own data at the analysis, the model check and the
  report delivery; a Jedox word on screen is explained once, in brackets; no status lines of our own.
- Welcome rewritten: what they get in about 15 minutes, the four steps, a short "your data stays yours" line, the
  usage note as a friendly heads-up at the end.
- Analysis (E3): entity shares by revenue (not by rows), a "What stands out" insight, the model table in business
  words, why the file goes into Jedox. Upload step shows two pictures (Designer path, Import window).
- Model check (E6): what it means for the business, a second insight, the Modeller tour explains the measure list;
  the Sales flow shows a three-step Modeller picture (`model-guide-sales.png`).
- Reports: report offers name who each report is for, use the model's own names, the Overview recommended, and a
  "Talk to a Jedox expert" option; the mockup is cleaned of builder notes before the prospect sees it
  (`scripts/experience_mockup_clean.py`) and the Build question describes each section in plain words; the delivery
  opens with an insight from their numbers; the Data Insights picture only on reports with KPI cards.
- Import steps: pictures 1 to 7 follow the steps (new: the Import window with a report file, the report in Public
  Files, a filter open); every picture is introduced as an example.
- Next question: "Talk to a Jedox expert" in every round; the closing says this was one small part of Jedox, what else
  it does, a generic way to get in touch, and is the last thing written - no recap after it.

## 1.0.0, more to learn along the way, and a closing message (2026-12-18)

- Progress lines (`experience-*.md`) each teach one thing - Integrator reloads with one click, dimensions are
  hierarchies Jedox totals instantly, every number is stored once in the cube - sent word for word.
- The closing message of a build says why the totals check matters; *See your model in Jedox* adds "Look inside a
  dimension" (double-click PnL Account / Product / Cost Center).
- Import steps, step 7: "Now ask the AI" - right-click a KPI card > Data Insights.
- `experience-next-steps.md`: "I am done for now" in the Next question (after the first and third report, and on
  own-data models) and the closing message: minutes, models and reports built, what Jedox can do next, the Jedox
  contact. E1 / R1 note the start time (`x2m/.start`).

## 1.0.0, what comes next after a report (2026-12-18)

- `build-reports/references/experience-next-steps.md`: the delivery ends with a Next question instead of "send me a
  screenshot" (import steps 8 publish and 9 screenshot removed): after the first report the two remaining reports;
  after the second the last report, "Try the <other> file" (one option per remaining sample use case) and "Build with
  my own data"; after the third the same without the report. A sample file is asked for from the Jedox email; own data
  runs build-model's full runbook, then *See your model in Jedox*, the offer of reports and the same report process.
- build-reports SKILL.md step 10 and Non-negotiable 21 point to it.

## 1.0.0, report import steps: Designer preview and the filters explained (2026-12-18)

- `build-reports/references/import-steps.md`: step 6 is **Design > Designer preview** (was File > Preview), with
  `assets/preview-guide.png`; step 7 explains the ComboBox filters of the delivered report one by one and why one
  report answers many questions.

## 1.0.0, report import steps: Designer picture, drag and drop (2026-12-18)

- `build-reports/references/import-steps.md`: step 3 as in the upload steps (Designer, the second icon below the Jedox
  logo; DESIGNER > Default > Public Files); step 4 drags the report from Downloads onto the file list, then Upload file
  and Upload in the Import Assistant. Two pictures, `assets/upload-guide.png` and `assets/import-guide.png`, shown after
  the report file.

## 1.0.0, what a canvas report can do, while it is built (2026-12-18)

- `build-reports/references/build-time-message.md` + `assets/ai-insights-guide.png`: after "Build it", before the
  build starts, the user reads what a Jedox canvas report can do (free-form KPI cards, tables, filters and charts;
  live, connected, explorable; AI: right-click a KPI > Data Insights, the Reporting Agent and the Planner Agent;
  planning; publishing), with a picture of Data Insights. In full once per conversation, then one line.
- build-reports SKILL.md, *Jedox Experience*: points to it.

## 1.0.0, Report question: the three templates only (2026-12-18)

- build-reports SKILL.md, *After a model is built*: for the P&L, Sales and OPEX models the offer lists the three
  templates without "something else - describe it"; the Report question has the three as its options. "Something
  else" (added by the question box) gets a one-line answer and the same question again.

## 1.0.0, "See your model in Jedox" after the build (2026-12-18)

- `build-model/assets/model-guide.png`: the Modeller icon (the fourth below the Jedox logo) and a database opened at
  Dimensions and Cubes, from the user's Jedox Cloud screenshots. E1 and R1 copy it with the upload picture.
- The closing message (`experience-*.md`, and the summary of any other build) shows five beginner steps to see the model
  in Modeller - the database, its dimensions and its cube - with the picture, before the offer of reports. No Integrator steps.

## 1.0.0, Upload question: "I need help with the upload" (2026-12-18)

- `experience-sales.md`, `experience-pnl.md`, `experience-opex.md`, build-model SKILL.md E3: the Upload question's second
  answer "Not yet" is now "I need help with the upload" - the steps again, one line each, the picture again and the two
  usual mistakes (a sub-folder, a new name), then the same question. "Something else" (added by the question box) is
  answered in plain words, then the same question. Nothing is written before "Yes, uploaded - start building".

## 1.0.0, a picture of where to click in the upload steps (2026-12-18)

- `build-model/assets/upload-guide.png`: the Designer icon (the second below the Jedox logo) and the path
  DESIGNER > Default > Public Files, from the user's Jedox Cloud screenshots. E1 and R1 copy it next to the load file;
  the upload message shows it with `present_files` right after the steps, before the Upload question.
- Step 3 of the upload steps (`upload-steps.md`, `experience-*.md`, the profiler's Approve question, the "not found"
  row): click Designer, the second icon below the Jedox logo; if another folder shows, the arrow next to DESIGNER > Default.

## 1.0.0, shorter database names (2026-12-18)

- Experience databases are now `PnL_<Company>`, `Sales_<Company>` and `OPEX_<Company>` (were `PnLPlanning_`,
  `SalesPlanning_`, `OPEXPlanning_`); the Integrator project stays the database name + `_ETL`
  (`scripts/experience_files.py`, `experience-*.md`, build-reports SKILL.md, template README and `"model"` lines).
  The report templates find their model by its structure, not its name, so nothing else changes.

## 1.0.0, welcome and Why Jedox at the start of a build (2026-12-18)

- `build-model/references/welcome.md`: the welcome to the Jedox Model Building Experience and a short *Why Jedox*
  (multidimensional in-memory cubes and their business value), approved word for word. Sent once per conversation as
  the first thing the prospect sees, before the first tool call of E1 or R1, so the prospect reads it while the file is
  read in the background; it also says the usage counts towards the prospect's own Claude plan.
- `build-model` SKILL.md: the Experience section, E1 and R1 step 0 and rule 7 point to it.

## 1.0.0, OPEX Variance Analysis template, cost colours in measures tables, larger chart feeds (2026-12-16)

- `build-reports/references/experience-templates/opex-planning/opex-variance.report.json`: the locked OPEX Variance
  Analysis for controllers, 1288 wide: a grid of every cost centre (under its group) by cost subgroup with the gap to
  Budget in each cell (green under, red over, overspends solid red), the row gap and the gap by month; the budget used
  per cost subgroup (Actual as % of Budget, zoomed, 100 % line) beside a Gap at a Glance stack of native KPI cards;
  every cost centre (tree opened at the groups) with Personnel, Admin and Total OPEX in Actual, Budget and Var. %.
  Its two charts `gapgrid.html` and `budgetuse.html` sit next to the template (no number cards inside a chart).
- `scripts/experience_template.py`: `"_feed": "gapgrid" | "budgetuse"` on a custom panel builds its feed from the OPEX
  roles (cost centres by group, cost subgroups, the 12 months of the time default's year); a custom panel's `"html"`
  next to the template is copied next to the filled report.
- `scripts/wss_compile.py`: a measures table (`"columns": "measures"`) now honours the panel's `"cost": true` for its
  Var. % colours - on an OPEX model (all weights +1) an under-budget cost showed red.
- `scripts/wss_panels.py`: a custom chart's feed may hold up to 600 items (was 150).
- `build-reports` SKILL.md, *After a model is built*: OPEX Planning offers all three templates.

## 1.0.0, Cost Center Statement template, variance chart unit (2026-12-16)

- `build-reports/references/experience-templates/opex-planning/cost-center-statement.report.json`: the locked Cost
  Center Statement for cost centre owners, 1288 wide: a Cost Center filter (opens on the first cost centre); OPEX by
  month against Budget (full width); the cost subgroups against Budget in the certified variance chart (green under,
  red over, the gap in K) beside a Period at a Glance stack (Total OPEX, Personnel, Admin); the cost-type statement
  (tree opened at the subgroups) with Actual, Budget, Var. and Var. %. Opens on Actual against Budget of the same period.
- `scripts/experience_template.py`: OPEX roles `@CT_ALL` (every cost type) and `@CC_FIRST` (the first cost centre); a
  list token as a `"semantics"` key gives every element that aggregation (a cost type named "Employee Share Save" read as
  a rate and stopped the tree table).
- `scripts/wss_panels.py`: opt-in `"unit"` on an `ibcs_variance` panel - the widget's unit came from the all-company
  magnitude, so one cost centre's gaps showed "-0.0M". Without the key nothing changes.
- `build-reports` SKILL.md, *After a model is built*: OPEX Planning offers the Cost Center Statement; the Variance
  report note says a bridge cannot split by cost types (the compiler refuses a bridge over the measure dimension).

## 1.0.0, OPEX Overview template and four build-reports fixes (2026-12-16)

- `build-reports/references/experience-templates/opex-planning/opex-overview.report.json`: the locked OPEX Overview for
  the CFO, all native, 1288 wide: OPEX by month (Actual against Budget) beside a Period at a Glance stack (Total OPEX,
  Personnel, Admin); a zoomed Budget-to-Actual bridge by cost-centre group beside OPEX by cost-centre group; every cost
  centre (tree opened at the groups) with Actual, Budget, Var. and Var. %. Opens on Actual against Budget of the same
  period and quarter (user decision for OPEX: the big number is the spend, red = overspend).
- `scripts/experience_template.py`: OPEX roles `@CC_ROOT`, `@CC_GROUPS`, `@CT_ROOT`, `@CT_PERS`, `@CT_ADMIN`, `@CT_SUBGROUPS`.
- `scripts/wss_layout.py`: the filter bar is one full-width row centred like the bands, its ComboBoxes start at the
  band's inner edge - on a wide screen they no longer stick to the far left of the page (import 2026-12-16).
- `scripts/wss_compile.py`: a read-only tree table without its own `"level"` opens at the root and its groups, never
  fully expanded (user rule).
- `scripts/wss_native.py`: a zoomed bridge's category labels take the unit of their own size (a step of 31K under
  2.9M totals showed "-0M").
- `scripts/wss_formula_test.py`: an empty `"prior_year": []` on the comparison filter is honoured (it read as "no
  override" and failed a same-year Actual comparison).
- `build-reports` SKILL.md, *After a model is built*: OPEX Planning offers the OPEX Overview; no YTD features.

## 1.0.0, Sales Variance Analysis template and the zoomed bridge (2026-12-16)

- `build-reports/references/experience-templates/sales-planning/sales-variance.report.json`: the Sales Variance
  Analysis report, all native, no new rule: a zoomed Net Sales bridge by product line beside a Gap at a Glance stack
  (revenue, volume, price); revenue and price by month, volume by product line against the comparison, a volume x price
  bubble by product line; every product (group > line open) with volume, price and revenue against the comparison and
  Var. %. The Sales Planning set (Overview, Customer and Product Performance, Variance) is complete.
- `scripts/wss_native.py`: opt-in `"zoom": true` on a stacked bridge - the columns start at a floor just under the
  smallest running total, so steps of 0.1-1M between totals of 25-40M are readable; value axis hidden, real values in
  the category labels. Without the key nothing changes.
- `scripts/wss_formula_test.py`: the cells a chart source's formulas read on its sheet are probed too (`chart_feeders`,
  kind `feed`, never label-checked). Before, a stacked bridge's step reads were never probed and the drawing showed it
  empty or with its totals only.
- `scripts/wss_render.py`: with no probed values (the mockup) a label piece `ROUND(...)` is measured as "00.0" and a
  sign-only `IF(...)` as "+", so the zoomed bridge's labels are measured instead of failing the mockup.
- `scripts/experience_template.py`: token `@PROD_TOP` (the Product top).
- `build-reports` SKILL.md, *After a model is built*: Sales Planning offers all three templates.

## 1.0.0, Sales Customer and Product Performance template (2026-12-16)

- `build-reports/references/experience-templates/sales-planning/customer-product.report.json`: the approved Customer and
  Product Performance report, all native Jedox charts (no widgets): Revenue of the top 15 customers against the
  comparison (paired bars) beside Revenue and Price by Product Line (columns + a price line on a second axis); every
  customer in a tree opened at area > country > region (customers collapsed) with volume, price and revenue against the
  comparison and Var. %. No KPI row, no arrows, no diamond markers.
- `scripts/experience_template.py`: three Sales tokens - `@TOP_CUSTOMERS` (a live ranking read: the fill prints the read
  as `NEXT`, exit 4, and takes its output with `--ranking`; the default version and year come from `--profile`),
  `@CUST_AREA` (the market area under the Customer top, so the tree does not show the same total twice) and the label
  token `@PROD_LINE_SHORT` (drops the product group's words, then keeps the last word when still over 12 characters).
  Tested: filled for SalesPlanning_8c88743eCemexUSA it equals the approved spec (one label: "Specialty" for
  "Blended and Specialty Cement"), compiles and passes every check.
- `build-reports` SKILL.md, *After a model is built*: a Sales Planning model is offered Customer and Product Performance
  as the second report; the template step names `--profile` and the `NEXT` ranking read.

## 1.0.0, Sales Overview template and the price rule (2026-12-14)

- `build-reports/references/experience-templates/sales-planning/sales-overview.report.json`: the approved Sales
  Overview (1288 wide; Revenue and Volume by Month beside a Year at a Glance stack of Volume, Price and Revenue; Revenue
  by Product Group, by Legal Entity, and by Product Line and Country as a heatmap; section headings). No KPI-row arrows,
  no diamond markers.
- `scripts/experience_template.py`: Sales Planning roles (the three measures, product groups and lines, countries,
  legal entities) and `{@TOKEN}` inside titles. Tested: filled for SalesPlanning_8c88743eCemexUSA it compiles and
  passes every check; filled for a renamed second company (other measures, entities, groups, countries) it draws.
- `build-model` Sales path (`scripts/experience_files.py`): two cube rules loaded after the data
  (`cSales_Price_30_LR`): every consolidated price = revenue / volume, the price variance = price minus price. Before,
  Jedox added the prices at every total (Actual all months 854,393 instead of 328.47). The closing check now compares
  the average price, and the Upload gate's "start building" option names the price rule, so the one approval covers it. `references/experience-sales.md` says so in the model table. The rules were proven live on
  SalesPlanning_8c88743eCemexUSA (written directly); the Integrator rule load itself has not run live yet.
- `scripts/wss_layout.py`: Jedox draws a stacked native KPI card about 5 px taller than its size, so a 3-card KPI
  stack ended ~15 px below the chart beside it (seen in two imports). Each stacked card is now drawn 5 px smaller
  (`STACK_JEDOX_EXTRA`), and the equal-height check counts the 5 px.
- `build-reports` SKILL.md, *After a model is built*: a Sales Planning model is offered the Sales Overview by name.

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
