
# Report intelligence (guide of build-reports)

This guide is part of the `build-reports` skill and is read by it with the Read tool at its steps 3 and 8 (never loaded as a skill of its own). In this file "this skill" means this guide.

This guide decides **what** a Jedox screen has to show and **why**, before `build-reports` decides how it looks and builds it. It owns two moments of that skill's Build: the **design brief** (its step 3) and the **business review** (its step 8). It never builds a file and never writes to a database.

Paths in this file are relative to its own folder. The screen's layout is chosen here (step 2b, `references/screen-patterns.md`); sizes, grid px, chart families, colours and the display rules for data live in the build skill: `${CLAUDE_PLUGIN_ROOT}/skills/build-reports/references/ui-spec.md` and that skill's *Design tokens*. They are not repeated here.

## Facts, proposals and logic

**Never fabricate or assume information that the user did not provide or the model did not show; ask for it instead.** Acting as the practitioner of a process is expert *advice*, not knowledge of this customer. So every definition and number rule in the brief is one of three kinds, and carries its tag:

| Kind | What it is | Tag in the brief |
|---|---|---|
| **Fact** | what only the customer or the model can know: their KPI definitions, targets, thresholds, fiscal year, which version is "the plan", what an element means | `[R2]` relayed by the user (its requirement number), `[model]` read from the schema, rules or profile, `[source]` a cited standard. A missing fact is asked in the build skill's existing question round, never a round of its own; when the user cannot answer yet, it goes on as a `[proposal]` |
| **Proposal** | expert advice: the report type, a practitioner KPI the customer did not ask for, a field-standard definition the customer did not give, a default threshold | `[proposal]`. Listed for the user at the mockup approval (build skill, step 3) for a yes or a change, and never written as the customer's own |
| **Logic** | how numbers behave: a ratio is never summed, a stock reads its closing month, a cost below budget is good | no tag (`references/number-semantics.md`). A wrong number is still never built (step 6) |

Done when every definition and number rule in the brief carries its tag and every `[proposal]` is in the list shown with the mockup.

## You may be in the wrong skill

| What was asked | Whose job it is |
|---|---|
| Build, retarget or fix a canvas report | `build-reports`. It reads this guide at its step 3; start there |
| A new model from Excel / CSV files | `build-model` |
| A change to an existing model: a rule, an element, a stored outlook | a model change (Jedox Experience builds new models and reports only; say so in plain words) |
| Forecast values to be produced | Not in this plugin. Say so and stop |

## Why this layer exists

Measured 2026-11-10 (sonnet, 2 arms × 3 reps, an OPEX rolling-forecast request "in the same layout as our budget variance report"): with and without the build skill, **6 of 6 designs kept the budget-variance structure because the request said so**, and none stated what a rolling forecast has to answer. The same reps got ratio aggregation, chart choice and cost colouring right 6 of 6. So this file spends its words on the decision and the report type; number rules sit in a reference.

Measured the same day on processes outside finance (sonnet, 14 reps: S&OP, procurement with workshop requirements, marketing planning, CSRD emissions, a SaaS board view, a 13-point logistics workshop list, a cost center template): the six steps gave domain-specific decisions, questions and number rules in every rep. What those reps did unprompted — framing the process as its practitioner, tracing every requirement, naming what the cube cannot give — is written down in *Any business process* and step 6, so it no longer depends on the run.

## Write the design brief

Correct output: a brief of at most 12 lines, plus one line per relayed requirement that is not built as asked, shown in the reply before the build skill's layout spec, naming the decision, the report type, each dimension's role, the questions the screen answers, how every non-additive number is computed, and each change against the request, with every definition and number rule tagged by its kind (*Facts, proposals and logic*).

1. **Name the process and the decision.** Name the business process the screen belongs to (FP&A, S&OP, procurement, warehouse operations, CSRD …) and frame it as its practitioner would (*Any business process*). Then one sentence: *<audience> uses this to <decision>, <cadence>.* Take it from the request, the requirements the user relays, the files and the cube. Done when the sentence exists. When nothing gives a purpose, this question joins the build skill's one question round (database, build style) and never gets a round of its own:
   > What decision should this screen support, and for whom?
2. **Pick the report type by the decision, not by the wording.** Look the decision up in `references/report-types.md`. When the request names another type's layout ("like our budget variance report"), that type's *Not the same as* line says what changes. A process the catalogue does not list is its own type, named after the process (*S&OP executive review*); the closest catalogue type then lends only its rules and its container, said in one line. Done when the type is named.
2b. **Pick the page type and the screen pattern by the user's job** (`references/screen-patterns.md`): Monitor (read at a glance), Report (read and explain), Plan (type the plan) or Explore (find out why), then the pattern whose job matches the audience of step 1 - the type's *Pattern* line in `references/report-types.md` names its default and two alternatives, so two requests of one type for different users get different screens. This holds for every build style and for planning templates. Record `"page_type"`, `"pattern"` and `"pattern_reason"` (one line; the mockup shows it), and **`"visual_kit": "auto"`** - the pattern's light visual features, added by the compiler (`references/screen-patterns.md`, *The visual kit*); `"off"` only when the user asks for a plain / simple screen ("keep it simple"). **A layout the user describes is built exactly** (`"pattern": "user"`, `"user_layout": "<their words>"`): flag only business problems, with "as requested". Done when the brief names the page type, the pattern and its reason.
3. **Give every dimension a role** (table below). Done when each cube dimension has exactly one role and every Fixed dimension names its element.
4. **Write 3–5 questions the screen must answer**, adapted from the practitioner frame or the type's *Must answer* and covering the relayed requirements. In the layout spec every component carries the number of the question it answers; a component that answers none is cut. **Each question gets its chart from `references/chart-catalogue.md`** by the question it asks, recorded on it (`"asks"`, `"charts"`) - never from the type's *Grid rows* (layout only) and never only what the user named; with build style 2 or 3 the certified widgets are choices like the native charts. **Every table is designed for its reader here, not asked about** (*Tables a reader can read*): its rows, the measures its reader compares and the versions they are compared in come from the type's *Table* line. Done when each planned component has a question number, every chart its catalogue row and every table its rows, measures and columns.
5. **Check each number's semantics** with `references/number-semantics.md`: aggregation over time and over the hierarchy, direction, the actual/forecast cut-off, and whether the chosen component can express the binding. Facts the schema cannot give are settled with read-only reads in the build skill's step 2 batch; a fact no read can give (a target, a threshold, the customer's definition) is asked, or tagged `[proposal]` (*Facts, proposals and logic*). Done when every number that is not a plain sum has its computation and its tag in the binding table.
6. **List the changes against the request**, one line each, then continue (the build skill asks for the mockup approval at its step 3, once, for brief, layout and mockup together):
   - **A wrong number** (a summed ratio, a stock summed over months, a double count) is never built. State the fix.
   - **A shape that does not serve the decision** (another type's layout, a chart that cannot answer its question): build the fitting design, give the reason in one line and add *Say "as requested" to keep <the original>.*
   - **A preference with no business cost** (order, wording, one more filter): follow the request.
   - **The customer's own definition** (their OTIF, their savings %): follow it and say it is theirs. Only a wrong number overrides it.
   - **A requirement or practitioner KPI the model cannot serve** (a grain such as weeks, a measure, a text comment, a forecast snapshot, user rights): name it, the change it needs (a model change: a model change (Jedox Experience builds new models and reports only; say so in plain words); user rights: a Jedox admin task) and what is built meanwhile. Never approximated silently, and never offered with "as requested".

   Done when every deviation is listed and every relayed requirement appears either in a question or here. An unlisted deviation is a silent override; an unlisted requirement is a silent drop.

The build skill then writes its layout spec from this brief, and carries the brief into its `report.json` as data (2.0.0) - the compiler holds the build to it:
```
"brief": {"decision": "<the sentence of step 1>", "build_style": "native+widgets",
          "page_type": "monitor", "pattern": "exec-glance", "pattern_reason": "<one line of step 2b>", "visual_kit": "auto",
          "questions": [{"id": "Q1", "text": "<question 1>", "asks": "How is it moving over time?", "charts": ["column"]}, ...],
          "semantics": {"Revenue": "sum", "Headcount": "closing", "Price": "ratio", "Avg Salary": "average", "*": "sum"}}
```
and `"q": "Q1"` on every KPI and panel. **`page_type` / `pattern` / `pattern_reason` (step 2b) switch on the compiler's design check** (`screen-patterns.md`, *The design rules the compiler checks*: a KPI row of 4-6, no twins in a row, no meaningless chart, a Plan page with at most 2 charts, the pattern's skeleton - ERROR; order, one screen, balance, repetition - WARN); a brief without them (written before 2026-12-02) compiles as before, so every new brief records them. `asks` / `charts` (step 4) and `build_style` are required in every brief: the compiler refuses a chart panel whose type its question does not record, a type the row does not offer and a widget in a native-only build. A report.json written before 2026-12-01 gets its choices recorded the same way; only the user can waive it (`"chart_choice_waived": "<their reason>"`, shown as INFO). `semantics` is the aggregation class of step 5 per shown measure (`sum`, `closing`, `average`, `ratio`; `"*"` = the default). The compiler refuses a question nothing answers, a component that answers no question, a measure with no class, and a closing / average / ratio value read at a consolidated period that no cube rule calculates, shares or a bridge of one.

### Roles

| Role | Matched by meaning, e.g. | On screen |
|---|---|---|
| Version | Version, Scenario | filter and comparison filter; series colour by scenario |
| Time | Month, Period, Year, Day | filter; month columns; trend axis |
| Entity | Legal Entity, Company, Region | filter |
| Org unit | Cost Center, Department, Profit Center | filter or rows |
| Line items | Account, PnL Account, Cost Type, KPI | rows; KPI cards |
| Detail | Product, Customer, Employee, Asset, Project | rows, Top-N, planning rows |
| Measure | Measure, Value Type, `*_measure` | Amount, Quantity, Price, FTE per column or card |
| Fixed | everything else (Currency, Data Layer, Channel) | one element: its Default Read, else its top total. Currency is always the reporting currency, never a total of local currencies |

Source: Company Format template library (draft), *Roles*, built from 332 One Platform reports. Live names always come from the schema read. The build skill turns this map into `plan.json` (its *Roles, actions and navigation*).

### Worked example

Input, as it arrived: cube `Opex` = Version (Actual, Budget, Forecast 9+3, Forecast 6+6; `Actual Months` 9 / 6) · Month · Legal Entity · Cost Center · Cost Type · Measure (Amount, FTE at month end, Cost per FTE = rule). *"Build an OPEX rolling forecast report for the cost center managers, in the same layout as our budget variance report (KPIs Actual vs Budget, variance table). KPI cards for Total Opex, FTE and Cost per FTE for the full year; a pie chart of cost by cost type for each of the 12 months; a table that sums Cost per FTE over the cost centers."*

Output:

```
DESIGN BRIEF
Decision  Cost center managers revise the open months each forecast round and see whether the full year lands within budget.
Type      Rolling forecast (report-types.md) - not Variance analysis.
Roles     Version=Version (Forecast 9+3; compare Budget, Forecast 6+6) | Time=Month | Entity=Legal Entity | Org unit=Cost Center | Line items=Cost Type | Measure=Measure
Questions Q1 Where does the full-year outlook land against budget?  Q2 How much of the gap is booked (closed months) and how much is still forecast?
          Q3 What moved against the previous forecast?  Q4 Which cost types and cost centers drive the gap?  Q5 Which open months need revising?
Charts    Q1 Are we on target? -> KPI cards | Q2 How is it moving over time? -> column | Q3 How does it compare with the comparison? -> waterfall
          Q4 What matters most? -> ibcs_variance (build style 2) | Q5 table + input grid (no chart)   (chart-catalogue.md)
Numbers   Outlook = Actual for months 1..Actual Months [model] + forecast for the rest. Read 2027-01 in Actual and in Forecast 9+3 first: equal -> the version holds actuals and its year element is the outlook.
          FTE = December headcount (stock) [model: FTE at month end]; average FTE = sum of months / 12. Cost per FTE = Amount / average FTE [model: rule] at every level, never a sum. Costs: below budget = pos.
Changes   - Budget-variance layout -> rolling-forecast layout [proposal]: outlook KPIs vs Budget and vs Forecast 6+6, monthly variance split at the cut-off, bridge Forecast 6+6 -> Forecast 9+3, open-month (YTG) input. Say "as requested" to keep the variance layout.
          - 12 pies -> one stacked column by month (Q4, Q5).
          - Summed Cost per FTE -> ratio of totals (wrong number, not offered).
```

The layout spec then tags its components: KPI band (Q1) · monthly variance, actual | forecast (Q2, Q5) · bridge (Q3) · cost type × cost center table with Δ (Q4) · YTG grid (Q5).

### Required
- `decision sentence` — audience, decision, cadence. Wrong when it restates the request ("an OPEX report").
- `report type` — a row of `references/report-types.md`, or the process's own name with the type it borrows from. Wrong when taken from the layout the request named.
- `page type and pattern` — one of the four page types and a pattern of `references/screen-patterns.md` with its one-line reason, or `"user"` with the user's words. Wrong when the pattern is the type's default for every audience, or when a user's layout was swapped for a pattern.
- `role per dimension` — every cube dimension, with its live name.
- `questions` — 3–5, each answered by a named component.
- `chart per question` — the catalogue row it asks and the chart types picked from it (`"asks"`, `"charts"` in report.json), with the build style. Wrong when a chart comes from the *Grid rows* recipe or only from what the user named.
- `number semantics` — the computation of every non-additive or blended number, with the source of any definition that was searched.
- `kind tags` — `[R#]`, `[model]`, `[source]` or `[proposal]` on every definition and number rule. Wrong when a definition the customer never gave reads as theirs.
- `changes list` — every deviation from the request, in its case.
- `requirement trace` — every relayed requirement by its number, in a question or in the changes list.
- `table design` — per table: its rows, the measures it shows (named, in full numbers with their decimals by meaning), the versions and years of its columns, from the type's *Table* line. Wrong when a table shows one unnamed measure where its reader compares several, or when the user was asked which measure a table should show.

## Tables a reader can read

Correct output: every table in the layout spec can be read by its audience on its own, without asking what a number is.

Measured 2026-11-21 (a Sales Dashboard imported and reviewed by the user): a product table showed one measure, Revenue, under the header "Product · M", scaled from the group total - every product read 0.1 … 0.7 - and the build then asked the user whether the table should show revenue or units. The user: "fix your intelligence. its not clear for a sales leader." What a reader needs from a table is practitioner knowledge; it is designed here, for every report type, never asked.

1. **The columns are what the reader compares.** Take the type's *Table* line (`references/report-types.md`) and the questions: a sales reader compares volume, price, revenue and margin per product / customer / region against the comparison; a cost center manager cost by type against budget; an HR reader headcount, FTE and personnel cost per unit. Several measures per member are one table (the build skill's `"columns": "measures"`: the version | the comparison | Var. %, each block the measures). A measure the profile does not OFFER is named in the brief, never shown. Done when every table lists its measures and versions.
2. **The table names what it shows.** Each measure by its Name ("Revenue", "Guest Visits"), each value column by its version **and year** ("Budget 2026", "Actual 2025" - Actual and forecasts are compared from the year before, every other version from the same year). A header that names only the row dimension and a unit ("Product · M") is not readable. Done when no value column is unnamed.
3. **Every number in full, its decimals by what it means** (user 2026-11-23): `1,100,000` - never `1.1` with "M", never `1100000`; amounts, units and FTE without decimals, prices and rates with two (`10.52`), a % measure `0.0 %`. KPI cards and chart axes keep their short scale. Ratios (price, margin %) are read as the model calculates them on totals (a cube rule), never summed. A table whose full numbers do not fit its card is a question to the user (fewer columns, or the year totals in a second table), never a cut table. Done when every measure has its format by meaning.
4. **Trees open top down, and every table is dynamic.** A member table over a hierarchy is a tree the reader expands, each total above its members, and it follows the filters: when a filter selects the table's dimension, the tree opens at that selection (Total Group: every entity; one entity: only it). Never a fixed list (user 2026-11-23). Done when every table is a tree that follows its filters.
5. **The standard pair** (user 2026-11-23): where a reader reviews members over a year, design two tables of the same tree and filters - Table 1 the **yearly variance view** (version | comparison | Var. | Var. %), Table 2 the **monthly view** (the 12 months of the selected year). When the monthly view cannot fit in full numbers beside its row Names, ask the user (fewer columns, a shorter tree), never swap it for a list.

A table still open after these steps is a business fact only the customer can give (their own KPI list, a threshold): ask it in the existing question round or show it as a `[proposal]` with the mockup (*Facts, proposals and logic*) - never as a separate design question.

## Review the finished report

Correct output: a review table in the delivery, one row per question, followed by what is confirmed and what is not verified.

It runs at the end of the build skill's step 8, after the validators and the reconciliation, and uses the values that reconciliation read. It adds no tool round.

1. **Answer each question.** For every question in the brief, name the component that answers it and its value at the reconciled POV. Done when no question is left without a component and a value.
2. **Confirm each change.** Every line of the brief's step 6 is visible in the file or in a value, e.g. no `SUM` over a ratio column, the outlook split at the cut-off. Done when each change has its evidence.
3. **Cross-check one number** that two components show (a KPI and a table total, a chart point and a table cell). Done when both values are in the table and equal.
3b. **Read every table as its reader** (*Tables a reader can read*): the measures named, every value column with its version and year, full numbers with decimals by meaning, the columns the type's *Table* line names. Done when each table has a row in the review with its header and one detail value.
3c. **Read the screen as its designer** - the 10-point design review (`references/screen-patterns.md`; IBCS, Few, SAP Analytics Cloud, Anaplan): (1) the page states its message (crumb or subtitle), (2) top-down order, (3) a Monitor page fits one screen, (4) importance by position - the main answer top-left, sizes in modest steps, (5) no twins and one visual vocabulary, (6) charts labelled - a legend only when it adds value, centred below, (7) one scale per measure and unit, bars from zero, (8) each card title says what (measure, unit, by) and its tag says when and against what, (9) **data-aware encoding**: values within 25 % of each other show the change, never equal-looking bars, (10) on a Plan page the effect of the input is visible. Done when each point has yes / no / n.a. in the review, and every "no" a fix or a reason.
4. **Separate confirmed from not verified.** Confirmed: read back, validated, reconciled. Not verified: anything this environment cannot show, such as the rendered .wss canvas, the Jedox import or tenant rights - and every `[proposal]` the user has not confirmed, by name. Done when every claim in the delivery sits in one of the two.

```
| Q | Component | Value (POV) | OK |
|---|---|---|---|
| Q1 | KPI TOTAL OPEX, outlook vs Budget | 12.84M vs 12.10M, +6.1 % (Forecast 9+3, 2027, All) | yes |
Cross-check: KPI TOTAL OPEX = table total 12.84M | Confirmed: validators 0 error, 3 POVs reconciled | Not verified: rendered canvas, import
```

### Required
- `one row per question` — the component and its live value.
- `changes confirmed` — each brief change with its evidence.
- `one cross-check` — the same number in two components, equal.
- `confirmed / not verified` — nothing called tested that was not.
- `design review` — the 10 points of step 3c, each yes / no / n.a.

## Any business process

Correct output: the brief's Decision, Questions and Numbers lines read as a practitioner of the process would write them, and every requirement the user relays from a customer or prospect is numbered for step 6.

The catalogue in `references/report-types.md` is a shortcut, not a boundary. S&OP, procurement, logistics, marketing, IT service, CSRD, SaaS metrics, healthcare or public-sector screens go through the same six steps.

1. **Frame the process as its practitioner.** Its cycle (S&OP: demand review → supply review → executive review, monthly, over a 12–24-month horizon); who decides what; the KPIs people in the field use, with their standard definitions - each a `[proposal]` until the customer gives or confirms theirs (*Facts, proposals and logic*); the traps they know (the recurring ones: `references/number-semantics.md`, *Traps that recur across processes*). Done when every KPI the brief uses has a definition, its tag and an aggregation class from `references/number-semantics.md`.
2. **Take the relayed requirements as the first input.** Workshop notes, a KPI list, the customer's definitions, a report they use today: number them as given (R1, R2 …). The frame fills what they leave open; what it adds is a `[proposal]`, listed in step 6 when it changes the screen they asked for. A fact they leave open that the screen needs (a target, a threshold, their definition of a KPI) is asked, never filled in. Done when the requirements are numbered.
3. **Search only for what you cannot state.** When the request names a standard, regulation or industry framework whose definitions you cannot quote with confidence (a disclosure standard's datapoints, an ISO KPI set, an industry body's metric), run one round of web searches before writing the brief, if the session has a search tool, and name the source in the Numbers line. A well-known process needs no search: it adds a round and no accuracy. Done when every definition is `[R#]`, `[source]` or `[proposal]` - never an untagged one.

A finance structure (P&L lines, Actual vs Budget) is used only when the decision is financial.

```
Type      IT service desk review (own type; rules and container from KPI scorecard)
Numbers   SLA met % = resolved within SLA ÷ resolved [R2, their definition]; MTTR = resolution hours ÷ tickets resolved [proposal], never an average of averages; backlog = open tickets at month end (stock) [proposal].
Changes   - R4 CSAT per agent: no Agent dimension -> per support group meanwhile; Agent dimension = model change.
```

## Decision tree

| Situation | Do this | Reference |
|---|---|---|
| A report, dashboard or planning template is about to be designed (build skill, step 3) | Write the design brief | *Write the design brief* |
| The brief needs a fact nobody gave and no read shows (a target, a threshold, a KPI definition, the fiscal year, which version is "the plan") | Ask it in the build skill's existing question round; unanswered, tag it `[proposal]` and list it with the mockup. Never fill it in | *Facts, proposals and logic* |
| The request names another report's layout or a type that does not fit its purpose | Pick the type by the decision; list the change with "as requested" | `references/report-types.md`; step 6 |
| Nothing says what the screen is for | One purpose question, inside the build skill's question round | step 1 |
| A number is a ratio, price, %, stock or a blend of versions | Check its semantics before binding it | `references/number-semantics.md` |
| The design step picks a chart | Pick it by the question it answers, then by the data's shape (*Best fit*) | `references/chart-catalogue.md` |
| A requested number would be wrong | Do not build it; state the fix | step 6 |
| The outlook is not stored and a native KPI card must show it | Model change; until then show it where a calculation range can feed it | `references/number-semantics.md`; a model change (Jedox Experience builds new models and reports only; say so in plain words) |
| A dimension has to be mapped to the container | Role table, then the build skill's plan.json | *Roles*; build skill `references/roles-filters-navigation.md` |
| The process is not in the catalogue (S&OP, procurement, ESG, IT …) | Frame it as its practitioner; name the type after the process; borrow only rules and container | *Any business process*; step 2 |
| The user relays customer or prospect requirements | Number them; each lands in a question or in step 6 | *Any business process*; step 6 |
| The customer defines a KPI their own way | Follow it and say so, unless the number would be wrong | step 6 |
| A standard or framework is named whose definitions you cannot state | One round of web searches before the brief; source in the brief | *Any business process* |
| A requirement or KPI needs a grain, measure, text field, snapshot or right the model lacks | List it with the change it needs; build the rest | step 6; a model change (Jedox Experience builds new models and reports only; say so in plain words) |
| The screen's layout: which rows, what comes first, KPI row or not | Pick the page type and the screen pattern by the job (step 2b); a layout the user describes is built exactly (`"pattern": "user"`) | `references/screen-patterns.md` |
| Sizes, grid px, chart type rules, colours | Not here | `${CLAUDE_PLUGIN_ROOT}/skills/build-reports/references/ui-spec.md` |
| A table is planned (products, customers, cost centers, employees, accounts) | Design its rows, measures and columns for its reader from the type's *Table* line - never ask the user which measure it shows | *Tables a reader can read* |
| The report is built, validated and reconciled (build skill, step 8) | Business review | *Review the finished report* |
| Only advice or a review is wanted, no build | Brief or review alone, in the chat | this file |
