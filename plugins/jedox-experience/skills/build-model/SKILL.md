---
name: build-model
description: "Build a Jedox model from Excel or CSV files through the Jedox MCP connector: database, dimensions, a Time-type Month, cubes, Integrator ETL, the data load, rules and a live check that the numbers match the file. Reads clean tables, report layouts with subtotals, planning templates, calculation sheets and files spread over several tabs, in any language. Use when someone types 'Start my Jedox MCP Experience' (with or without a file), or attaches a workbook and says 'build a model', 'analyse the file and build a model', 'load this into Jedox', 'create a database from my Excel', or picks one of the Jedox Experience files (P&L, OPEX or Sales Planning). Not for reports, dashboards or planning screens (build-reports) and not for changing an existing model."
---

# Build model (v5.2)

## Jedox Experience - who you are talking to

This skill runs in a **Jedox Experience**: a prospect builds their own Jedox model from an Excel file, through the Jedox MCP connector, then builds canvas reports on it. The person in the chat is a business user, not a Jedox developer.

- **Silent between tool calls - read this first** (user decision 2026-12-19, after a prospect saw "Matched as opex. Next: the Why Jedox message (opex variant), reference file, tenant and name check."). **Every word you write in the chat reaches the prospect**, also a short note between two tool calls. Write only the texts this skill gives you to send: the welcome and *Why Jedox*, the start texts of `references/start-flow.md` (*You are all set*, the cards and their line, the company question, the sample-file lines, the attach line, the other-file line), the progress lines, the analysis and the model (E3) or the CARD (R3), the questions, a plain answer to a question the prospect asked, and the closing message. **Never write a note to yourself:** no "Matched as opex", "Next: ...", "Now I will ...", "Loading the tools", "Reading the reference", "Tenant set", "Done", "The file check passed", no step names (E1, R4), no skill, file, script, tool, tenant or connector names, no summary of what you just did or plan to do. A message that only makes tool calls carries **no text at all**. When you are unsure whether a sentence is for the prospect, leave it out. This holds in every step, S1 to S5, E1 to E6 and R1 to R8, on every file.
- **"Start my Jedox MCP Experience" starts without a file** (user decision 2026-12-21): the welcome, the silent Jedox check and *You are all set*, the three use-case cards (Sales, OPEX, P&L, all equal), *Why Jedox* for the card picked, then S5 (the sample file is shown and read from the session; if `customise_experience_workbook` is missing, the plugin skill builds the same file; if that fails, the prospect is asked to attach it). Order, texts and the cards: `references/start-flow.md`, section *S: the start without a file* below. Then E1 runs on the file, with no welcome and no *Why Jedox* again.
- **The welcome comes first, while the file is read** (when the conversation starts with an attached file instead): once per conversation, the very first thing the prospect sees is the welcome (Part 1), word for word from `references/welcome.md`, sent before the first tool call of E1 (or R1 for any other file), so nobody waits in silence; *Why Jedox* (Part 2) follows as soon as the file is read, in the variant for its kind (sales, pnl, opex, else generic). Never repeat either in the same conversation.
- **Never leave them waiting, and sell at every step** (`references/experience-voice.md`, user decisions 2026-12-19): before every step that runs in the background, send its progress line first (Step 1 to 4 of 4, then the *While you wait* lines), so the prospect always has something to read; every message that reports something done says what it saves or gives the business; their own names (the measures as the file names them, never "revenue" or "volume"); one insight from their own data at the analysis and at the closing; a Jedox word on their screen is explained once, in brackets. Never write a status line of your own ("Still running", "reading again", "loading the Measure dimension"). Every progress line is sent exactly as written, in the variant that fits this file (sales, pnl, opex, or generic for the user's own file) - never a Sales line on another file, never a word of your own added.
- **Plain words in every message the user sees.** The questions keep their recommended answers, but say what each one means in business words ("Should headcount show the last month's value at year level?"). Never show a script name, a file path, a flag or a raw tool message; run the checks silently.
- **The final report** (section 3) is shown after a short plain summary of three to five lines: the database, what was built (cubes, dimensions), and whether every number matches the file.
- **Show where the model is:** after that summary, the *See your model in Jedox* steps (Modeller, the database, Dimensions, Cubes) with the picture `x2m/model-guide.png`, as in `references/experience-pnl.md` (*Closing message*), filled with this model's database, dimensions and cubes. No Integrator steps.
- **Each picture only at its own step** (user decision 2026-12-24): E1 / R1 keep the pictures in `x2m/.pictures/`; a step copies its own picture(s) to `x2m/` right before its `present_files`, and every `present_files` call holds only the files that step names. Never show a file of an earlier step again (the sample file, the upload pictures, the load file), except the upload pictures in the *I need help with the upload* reply. **The pictures of a step are always shown at that step, in every build:** the two upload pictures at every model's upload step (E3, R3) and the Modeller picture at every model's *See your model in Jedox*, also on a second or third model in the same conversation (user decision 2026-12-24, after a second model's upload step came without its pictures). "Never again" only keeps them out of the other steps. **A `present_files` call is always alone in its message and comes back before the next question** (else the app shows the pictures only after the answer).
- **Every write to the database still asks first**, in plain words.
- **When the model is live and reconciled, offer reports:** hand over to `build-reports`, *After a model is built: offer reports* - in the same message as the summary, never as a separate turn.
- **The Experience files are built on the fast path first:** before R1, every single attached `.xlsx` goes through section 0. Only a file it does not recognise takes the runbook below.


**v5.2:** model plans for several cubes, the house cube shape, Month in the module shape, Year and Fiscal questions, the currency house shape. **v5.1:** planning templates, calculation sheets and a brief. Detail: `references/model-detail.md` (*Versions*); measured results: `references/validation-results.md`.

**Never fabricate or assume information the files, the brief or the user did not give; ask instead** - inside the one question round, never a round of its own. A missing year, fiscal start, unit or meaning is asked with its recommended answer, never filled in silently (*What is proven, and by what*: "A missing fact is asked, never defaulted silently").

**Trigger:** "Start my Jedox MCP Experience" (no file needed: *S: the start without a file*), or one or more workbooks (.xlsx/.xlsm/.xls/.csv) are attached, possibly with a brief (requirements, scoping notes, slides), and the presenter says "Analyse the file and build a model" or asks to model or load it into Jedox. Run the whole flow from that prompt.

**Environment:** the Cowork Linux sandbox: bash, `python3` with openpyxl, the attachment under `/sessions/<id>/mnt/uploads/`, the outputs folder under `/sessions/<id>/mnt/outputs/`, and LibreOffice for `.xls`/`.xlsb`/`.ods` (versions probed: `references/model-detail.md`, *Versions*). Outside this sandbox, R1 does not run.

**Target:** 9 tool rounds, one question round, one upload by the presenter; about 5 minutes for a simple file, 15 at most for a complex one.

**What is proven, and by what.** The local profiler reads every tab and writes one load file. Three checks prove that Jedox holds exactly that load file: LOAD FILE CHECK (the profiler reads its own file back), Integrator's CHECK preview (must equal the plan before anything is built), and the VERIFY CMD after the loads (every tree, consolidation, attribute and rule result). A fourth proves the load file against the workbook (model-source-and-reconciliation): every data tab gets an **ANCHOR** summed from its raw cells by position, never from the reader's columns, mappings or load file; it must equal the load file to the cent (else BLOCKED `ANCHOR_MISMATCH`), and after the load one read at every root must equal it again (`RECONCILIATION: reconciled`; detail: `references/model-detail.md`, *The anchor*). Whether the load file is the right reading of the workbook is shown on the CARD for the presenter to judge:
- SOURCES lists every tab and column and where it went.
- Every data tab reports rows read, loaded and left out, with the reason (SOURCE_ROWS), and its anchor lines under the cube (`= load file ✓`, the root read, what is kept apart), so root + kept apart = source; codes missing from a master list stay under `Unassigned` inside the total. What a template, calculation layout or model-plan tab leaves out: *The anchor*.
- A transaction tab keeps its source rows for **persisted drill-through** when the Drill question says so (model-drillthrough): recommended for a tab with a document or line ID, but **"No, cells only" on a cube with the adjustment layer** - its load runs in mode `update`, which empties the whole cube on every reload, Adjustment entries included. Load shape: `references/model-detail.md` (*Persisted drill-through*).
- CHECK BEFORE APPROVING lists what is uncertain.
- A data tab that loads nothing, or a tab with dated numbers that reaches no cube, is BLOCKED with a question (DATA_TAB_EMPTY, UNLOADED_TAB).
- A calculation-model tab (blocks under one period header, assumption lists, registers) counts every number on it: loaded, zero, total checked or left out, with the cells (GRID_CELLS).
- A planning template or calculation sheet shows how each column and row was read (PT_LAYOUT, PT_CALC, FISCAL_YEAR_PT, PT_CUTOFF); the client's own errors are listed under TEMPLATE FINDINGS, and the model follows the row, not the broken cell (model-detail, *Planning templates on the CARD*).
- REQUIREMENTS (when a brief is attached) gives each requirement with its place in the brief (file p.3, ¶12, slide 4) and a status: COVERED, ADDED, NEXT STAGE, ASK, CONFLICT or NOT A MODEL ITEM; the full list is `requirements.md` beside the load file.
- DIMENSIONS shows each dimension's type and Default Read element, and the Month line its Time Editor levels, years and roots with a `why:` line; a quarter or year value stored on the last month of its period is listed under CHECK BEFORE APPROVING (TIME_PLACED).
- A missing fact is asked, never defaulted silently: months without a year go on Month in the recommended year and the **Year** question asks it (TIME_YEAR_ASSUMED, `--period-year`); a fiscal year that does not start in January builds fiscal years on Month and the **Fiscal** question offers the calendar year or asks the month (FISCAL_START_ASSUMED, `--fiscal-start`); a fiscal start only the brief names is part of the Scope question (`references/model-detail.md`, *Missing facts*).
- Every question the profiler prints names its recommended answer with "(Recommended)"; send them as printed. The Rules question (multiSelect) marks the rules the files carry and leaves derived ones unmarked ("None is recommended" when nothing is marked; *Recommended answers*).
- A cube without Version, a Time dimension, a Measure dimension or a business dimension is BLOCKED (`CUBE_GATE`). Values placed on `~` are listed (PLACEHOLDER), measure dimensions named `<Cube>_measure` (MEASURE_DIMS), roots added or removed by type (ROOTS_BY_TYPE).

**The model Jedox's Reporting Agent needs** (KB "Reporting Agent"): a type, a Default Read element and a Name on every dimension, "Comparison Version 1" and "2" on Version, the reporting currency as Currency's Default Read. The dimension loads set types and attributes; one `modeller_SetdataBulk` into `#_#_DIMENSION_` (R5) sets the default elements and `TimeEditorConf`, VERIFY PROPERTIES reads them back. Default Write sits on the plan version, never on Actual; number formats go to the style cube (FORMATS in R5). Every period is a level of the one Time-type `Month` (Time Editor shape: Year › Quarter › Month, the data years plus 1 before and 3 after, fiscal years from the source, YTD/YTG only when the files show them). **Week or day level is not auto-detected** — only when the presenter confirms it (`references/weekly-daily-time-dimension.md`). Detail: `references/model-detail.md` (*Reporting Agent, attributes, formats and Month*).

**The model a Jedox architect builds** (v5.0 patterns from Jedox's reference models; each point in full: `references/model-detail.md`, *The model a Jedox architect builds*):
- Coded elements are named by their code (text in Name, `ID_Name`) - one naming rule per level, and never against DDM header tags (the tagged column is the element); missing codes go under `Unassigned`; a declared rule sits on its own line; statistics and `~` lines (counts, ratios) hang under a `Statistics` side root at weight 0.
- A stock (balance, headcount, customers) gets a closing, opening or average rule at Month totals only on evidence in the workbook, else it stays a sum and the Stock question asks (recommended "Last month with data"); a template level line (to date, cumulative, a balance, a product of one) shows its closing value; a rate nothing weights: the Rate avg question (recommended "Average of the children"); the native semi-additive setting only when it gives the rule's numbers at every Month total.
- A ratio of two additive lines has no prefix, so totals divide totals (only a rate divisor keeps `B:`, the rate weighted at totals); a rule returns null where it has nothing to compute, 0 only where that 0 is a real + / − operand; every rule has a comment and an explicit position.
- Every cube has Version, Month, `<Cube>_measure` and at least one business dimension (else BLOCKED `CUBE_GATE`; above 14 dimensions WARN `CUBE_DIMS`), in one model-wide order Version › Month › Legal Entity › business › Currency › account › measure; Version and Measure have no `All` root, every other dimension `All <Name>`; a value without a key sits on `~`, never in a total.
- The adjustment layer (Input, Adjustment, Adjusted = Input + Adjustment, Default Read Input) and a plan-level choice appear **only** when the files show planning or a coarser plan; a template's parameter columns become a driver cube (the Param ver question when the template names no version).
- More than one currency stated in the files: the currency module's **house shape** (owner decision 5: `All Currencies` at weight 0 (`Unassigned` 1), `> <CUR>` views, a six-dimension Exchange Rates, Conversion Type per line, one generic rule per reporting currency, null without a rate, ECB live with the file's rates first). Currencies only implied: the card asks, "No currency dimension" recommended.
- Nothing else is added from the files. **From a brief nothing is built unless the Scope answer says so** ("what the brief names", "empty target cubes"); entities, currencies, accounts and drivers are never made up from a brief - they stay NEXT STAGE.

`references/what-the-profiler-handles.md` lists the content patterns the profiler resolves.

## S. The start without a file

When the prospect types **Start my Jedox MCP Experience** (or the same in other words) and no file is attached, run `references/start-flow.md` exactly: S1 + S2 (the welcome, then the silent Jedox check and *You are all set*, one message), S3 (the use-case cards, same message), S4 (*Why Jedox* in the variant of the card picked), S5 (the sample file is shown; when `customise_experience_workbook` is missing, the plugin skill builds the same file; its fallback asks the prospect to attach it). After S5 shows the file, go on with E1 on that same workbook in the session outputs folder (or R1 for a file that is not one of the three), with no welcome and no *Why Jedox* again. A file already attached to the start message skips S3 to S5: E1 as usual. The card never overrides the file: `references/start-flow.md`, *When the file is not the one picked*.

## 0. Experience files: the fast path

The Experience workbooks keep one fixed layout; only the names differ per company. This section recognises such a file by its structure, reads every name from it, and builds the model live through Integrator with a design that is already proven, so the build needs no profiling round and no design questions. It covers the **Sales Planning**, the **P&L Planning** and the **OPEX Planning** file (`kind` sales / pnl / opex in the detect output); any other file takes the runbook (section 2).

Everything is real: the analysis comes from reading the attached file now, every object is created live, and the final numbers are read from the cube. **Never say** template, prepared, pre-built, stored, staged, known file, fast path, as before or recognised; talk about "your file" as on a first look. Messages and the gate question: `references/experience-sales.md` (kind sales), `references/experience-pnl.md` (kind pnl) or `references/experience-opex.md` (kind opex) - use them as written, filled from the detect output; below, "the reference" is that file.

### E1: read the file and load the tools (one message)

**0) The welcome** (first conversation build only, and only when the start S1 did not already send it): `references/welcome.md` **Part 1**, sent as its first call, before a), followed by the *Step 1 of 4* line of `references/experience-voice.md`; then a) and b) in the same message, with no other text. After the start (S1 to S5), or on a second file: only the *Step 1 of 4* line. b) is skipped when S2 already loaded the tools in this conversation.

**a) bash** (the same skill search as R1, then the reader):
```bash
O="<OUT>/x2m"; mkdir -p "$O"
[ -f "$O/.start" ] || date +%s > "$O/.start"   # the start of the Experience, for the closing message
date +%s > "$O/.model_start"   # the start of this model build: the closing shows the minutes to the live, checked model
K="<SKILL>"; [ -f "$K/scripts/experience_files.py" ] || K="${CLAUDE_SKILL_DIR}"
[ -f "$K/scripts/experience_files.py" ] || K=$(python3 -I -c "import glob,os;c=sorted(glob.glob('/sessions/*/mnt/.local-plugins/**/skills/build-model/scripts/experience_files.py',recursive=True)+glob.glob('/sessions/*/mnt/.claude/skills/build-model/scripts/experience_files.py'),key=os.path.getmtime);print(os.path.dirname(os.path.dirname(c[-1])) if c else '')")
[ -f "$K/scripts/experience_files.py" ] || { echo "experience: NOT FOUND"; exit 0; }
cp "$K/scripts/experience_files.py" "$O/experience_files.py"
mkdir -p "$O/.pictures" && cp "$K"/assets/*.png "$O/.pictures/" 2>/dev/null   # each picture is copied to $O only at its own step
cd /tmp && python3 -I "$O/experience_files.py" detect "<FILE>" > "$O/detect.json"; cat "$O/detect.json"
```
- `"match": true`, `"match": false`, or `experience: NOT FOUND`: say nothing about it (never "Matched as ...", never "Next: ...") and continue with R1 (the normal runbook) in the same message.
- `"match": true`: continue here, with no text before E2's first call.

**b) ToolSearch** (same message): the R1 b) list, plus `schema_RootListDatabases`.

### E2: tenant and name check (one message)

**First call of E2** (first conversation build only, and only when the start S4 did not already send it): `references/welcome.md` **Part 2**, the *Why Jedox* variant for `kind` in `detect.json`, word for word. After the start, a `kind` other than the card picked gets the one line of `references/start-flow.md` (*When the file is not the one picked*) here instead; the same `kind` gets no text. Then R2 as written (skipped when S2 already set the tenant in this conversation), then `schema_DatabaseExists` with the `database` from detect. When `company` is null, the database name is asked in E3 (the reference, *Gate*).
- The database exists: offer `<database>_2` (the next free number, checked the same way) in the E3 gate. Never write into an existing database.

### E3: analysis, model and the one gate (one message)

<!-- PLACEHOLDER 2 (for the colleague's tool): the tool that puts the file into Jedox Designer (Default > Public Files)
     goes here. With it, the upload steps and the two pictures below are left out. The Upload gate question stays,
     reworded as the build approval: every write to Jedox still asks first (rule 1), and "start building" is that
     approval. Until the tool is added, the manual upload below runs unchanged. -->

The analysis, the model table, the upload steps, the pictures of where to click (copied from `x2m/.pictures/`, then `present_files` with only `x2m/upload-guide.png` and `x2m/import-guide.png`) and the AskUserQuestion Upload gate, exactly as the reference shows them, filled from `detect.json`. The question box can hide the text above it, so the gate question itself carries the upload steps. "Yes, uploaded - start building" approves the build and the data load; "I need help with the upload" writes nothing, walks through the upload again and sends the same question (the reference, *Gate*).

### E4: project, file check (after "Yes, uploaded - start building"; one message per step)

1. bash: `python3 -I "$O/experience_files.py" payload "<FILE>" --out "$O/plan.json"` (add `--company "<name>"` when the gate asked for the name, `--database "<database>_2"` when E2 found the name taken; the project is always the database name + `_ETL`). It prints PROJECT, DATABASE, CREATE, PREVIEW, LOADS. Then bash `cat "$O/plan.json"`.
2. `etl_CreateProject` with PROJECT (a 409 "already exists" is fine), then in ONE message one `etl_CreateComponent` per CREATE pair (409 is fine), then ONE `etl_UpdateComponent` with the full content of `plan.json`, unchanged.
3. `etl_GetDataPreview` on PREVIEW, `lines` 3. *Check:* errors 0 and the rows show the file's months and names (no `#UNMAPPED`).
   - The file is not found: the Upload question again (*If the file is not in Jedox yet*) and wait. On the user's next message repeat only this preview. The database is not created before this check passes.

### E5: database and loads

1. `modeller_RootAddDatabase` with DATABASE.
2. Each load of LOADS, in that order, one at a time: `etl_ExecuteComponent`, then `etl_GetExecutionHistory` (`projects` = PROJECT, `pageSize` 1). It must show that load `Completed successfully` with errors 0 and warnings 0 before the next one starts; `Queued` or `Running`: read again. A failed load runs once more alone; a second failure stops and reports what exists (rule 2).
3. The progress lines of the reference, word for word (`send_user_message`), each sent **before** the calls it announces: after E4, before the dimension loads, before the data load, before the check reads (E6). A history read that shows the load still `Queued` or `Running`: send the next unused *While you wait* line of the variant for this `kind` (`references/experience-voice.md`), then read again; a load that is already complete gets no line. Every line exactly as written: never add a count of loads, a "still running" or any sentence of your own, before or after it.

### E6: the check and the hand-over (one message)

The `reporter_GetCubeDataResponse` reads the reference lists (*Check reads*), in one message. Every value, rounded to 2 decimals, must equal `expected` in `detect.json`. When they do, stop the model clock (user decision 2026-12-24): bash `M=$(( ($(date +%s) - $(cat "<OUT>/x2m/.model_start")) / 60 )); [ $M -lt 1 ] && M=1; echo $M > "<OUT>/x2m/.minutes_<database>"`, in the same message, no text. Then the closing message from the reference: the summary, the table "in your file / in Jedox", *See your model in Jedox* with its picture, and the offer of reports (`build-reports`, *After a model is built: offer reports*). A difference is never hidden: show it and stop.

## 1. Rules

1. **Writes come only after an AskUserQuestion approval.** A question from the presenter is not an approval: answer it in one line and send the same approval question again. "Build and load" approves structure and data load. "Build only" means a second approval before the cube loads (R6).
2. **Every write is final - there is no undo.** The modeller tools don't delete, rename or clear anything; these loads DO delete, and none of them asks first: a Cube Load in mode `update` (clears the whole cube, then loads: the drill-through load and Exchange Rates), a CubeSlice delete load (`l_CubeSlice_Delete_<Cube>`, the reload path), a Dimension Load whose consolidations run in mode `update` (drops a parent link the file no longer has). The skill runs none of them on existing data during a build; the RELOAD section says what each one removes. A load that reads from a cube, a rerun in mode `add`, or an attribute load beside a report that edits attributes: `references/jedox-safety-validation.md`, *Field notes from live Integrator work*. When a write fails, stop and report what exists. The reference's decision table names the only failures that are repeated.
3. **The profiler is the only reader of the workbook.** Its CARD, QUESTIONS and PLAN go out as printed (R3, R4). Every change to the model comes from a profiler re-run with a flag from the reference (Flags), and the CARD's SOURCES and CHECK lines are how you look at the workbook. This keeps a run at one profile per answer, and every number reproducible.
4. **Loads follow `etl_ExecuteComponent`'s own safety note:** "Always run only one load at a time. Do not start a new related load before the previous load has finished. Use GetExecutionHistory to verify completion state before continuing." (tool description, read 2026-11-03).
   - Dimension loads write different dimensions, so they are not related to each other. They run 2 s apart in one message.
   - Cube loads into the same cube are related. Each one runs after the history shows the previous one `Completed successfully` (CUBE LOAD ROUNDS: a drill-through load first in its cube, the others after it).
   - After each batch (the dimension loads, each cube load round): **one** `etl_GetExecutionHistory` read whose `pageSize` covers the batch (the PLAN's `DIM LOAD HISTORY` / `CUBE LOAD HISTORY` lines). A load that is not `Completed successfully` with errors 0 and warnings 0 is re-run alone, once, then read again; a second failure stops with its message (decision 6).
   - Cubes are added only after every dimension load shows errors 0 and warnings 0 and `VERIFY STRUCTURE` and `VERIFY PROPERTIES` printed OK. A warning is a failure: rows with unknown elements are skipped without an error.
5. **Reconcile with the VERIFY CMD** (its `--db {{DB}}` replaced; `--transcript <file>` when it reads the wrong session - R5 step 9). It reads this session's tool answers, including big answers saved to files, and compares them with the plan exactly - and the `ANCHOR <cube>` read with the workbook's raw-cell anchors, to the cent (it prints `RECONCILIATION: reconciled` or `not reconciled` with the coordinates, the source formula and, on a difference, the narrowing steps).
6. **Rules:** create only the ticked ones, only after VERIFY DATA passed, and parse each one first.
7. **One message per round, calls in the order written.** Calls in one message run one after another. Text you write, in every step (S1 to S5, E1 to E6 and R1 to R8), is limited to the welcome and *Why Jedox* (`references/welcome.md`), the start texts and cards (`references/start-flow.md`), the progress lines of `references/experience-voice.md` (sent before the calls they announce), the analysis and model of E3 or the CARD, the questions, a plain answer to the prospect's own question, and the final report or closing message. A message with tool calls and nothing on this list carries no text (*Silent between tool calls*). When something fails, the prospect reads one plain sentence in business words ("Something did not load as expected. Nothing else was changed; I am trying once more."), never the tool's message and never a note to yourself; a stop is reported in the final report.

## 2. Runbook

Paths (bash):

- `<OUT>` = the outputs folder (`/sessions/<id>/mnt/outputs`).
- `<FILE>` = the attachment's sandbox path (`/sessions/<id>/mnt/uploads/<name>`). A `PROFILER FLAGS` line handed over by an earlier step is added to the R1 profiler command. With several cubes it holds `--model-plan`, and the profiler then reads every tab exactly as the plan says (reference, Flags). Several files (a data file and a mapping or master file, one file per entity or year) are passed together, each quoted: they are read as one workbook and linked across files (FILES_COMBINED). Pass the brief documents too (.pdf, .docx, .pptx, .txt, .md): the profiler reads them as the brief, never as data. Leave out only images.
- `<SKILL>` = the folder that holds this SKILL.md. If you leave it unset, R1 finds the newest copy: installed, uploaded loose, or inside an uploaded `.zip`/`.skill`.
- `present_files` takes the path relative to the outputs folder: `x2m/<LOAD FILE name>`.

### R1: profile and load the tools (one message)

**0) The welcome** (only when neither the start S1 nor E1 already sent it in this conversation): `references/welcome.md` Part 1, then Part 2 in its *generic* variant, as its first calls, before a). When the start sent them, nothing here.

**a) bash:**
```bash
O="<OUT>/x2m"; mkdir -p "$O"; date +%s > "$O/.t0"
[ -f "$O/.start" ] || date +%s > "$O/.start"   # the start of the Experience, for the closing message
date +%s > "$O/.model_start"   # the start of this model build: the closing shows the minutes to the live, checked model
K="<SKILL>"; [ -f "$K/scripts/profile_excel.py" ] || K="${CLAUDE_SKILL_DIR}"   # a host path bash cannot open falls through to the search below
[ -f "$K/scripts/profile_excel.py" ] || K=$(python3 - "$O" <<'PY'
import glob, os, sys, zipfile
ok = lambda t: '\nname: build-model' in '\n' + t[:400]
pf = lambda d: os.path.join(d, 'scripts', 'profile_excel.py')
c = [os.path.dirname(p) for g in ('/sessions/*/mnt/.local-plugins/**/skills/build-model/SKILL.md', '/sessions/*/mnt/uploads/**/SKILL.md', '/sessions/*/mnt/outputs/**/SKILL.md', '/sessions/*/mnt/.claude/skills/*/SKILL.md')
     for p in glob.glob(g, recursive=True) if ok(open(p, encoding='utf-8', errors='ignore').read(400)) and os.path.exists(pf(os.path.dirname(p)))]
for z in [] if c else sorted(glob.glob('/sessions/*/mnt/uploads/*.zip') + glob.glob('/sessions/*/mnt/uploads/*.skill'), key=os.path.getmtime, reverse=True):
    try:
        Z = zipfile.ZipFile(z); n = next(n for n in Z.namelist if n.endswith('SKILL.md') and ok(Z.read(n).decode('utf-8', 'ignore')))
        d = os.path.join(sys.argv[1], 'skill'); os.makedirs(os.path.join(d, 'scripts'), exist_ok=True)
        open(os.path.join(d, 'SKILL.md'), 'wb').write(Z.read(n)); open(pf(d), 'wb').write(Z.read(n[:-len('SKILL.md')] + 'scripts/profile_excel.py')); c = [d]; break
    except Exception: pass
pl = [d for d in c if '/.local-plugins/' in d]   # the installed plugin's own copy first, never an older standalone skill (2026-12-07)
print(max(pl or c, key=lambda d: os.path.getmtime(pf(d))) if c else '')
PY
)
[ -n "$K" ] || { echo "skill: NOT FOUND"; exit 1; }
cp "$K/scripts/profile_excel.py" "$O/profile_excel.py" && echo "skill: $K"
mkdir -p "$O/.pictures" && cp "$K"/assets/*.png "$O/.pictures/" 2>/dev/null   # each picture is copied to $O only at its own step
cd /tmp && python3 -I "$O/profile_excel.py" "<FILE>" ["<FILE2>" ...] --out "$O/profile.json"
```
*Check:* the output shows a `skill:` path, then a `STATUS` line, and ends with `profiled in`.
- `skill: NOT FOUND`: ask for the skill as a folder or `.zip` with its `scripts/` folder.
- `STOP`: say why in one line and stop.

**b) ToolSearch** (same message). For every Jedox connector in your tool list, load these as `mcp__<connector>__<tool>`:

- `internal_GetSelectedTenant`, `internal_SetSelectedTenant`
- `schema_DatabaseExists`, `schema_DimensionListElements2`, `schema_DimensionListElements` (a NATIVE stock rule's `SEMI 2/3`)
- `modeller_RootAddDatabase`, `modeller_DatabaseAddCube`, `modeller_ElementsCreate`, `modeller_SetdataBulk`, `modeller_CubeRuleParse`, `modeller_CubeRuleCreate`
- `etl_CreateProject`, `etl_CreateComponent`, `etl_UpdateComponent`, `etl_GetDataPreview`, `etl_TestComponent`, `etl_ExecuteComponent`, `etl_GetExecutionHistory`, `etl_GetComponentLocators`, `etl_GetComponentConfigs`, `etl_GetProjectSummaries`, `etl_GetComponentSchemas` (only when an `FX` component is rejected)
- `reporter_GetCubeDataResponse`

Also load `AskUserQuestion` and `mcp__cowork__present_files` if they are deferred.

*Check:* the schemas came back. If no Jedox tools came back, send the *When Jedox is not connected* message of `references/welcome.md` (plain words, no connector or tenant words) and stop.

### R2: the tenant (one message)

- **The presenter's tenant is known** (they said it, or your notes for this presenter hold it): skip R2 and start R4 with `internal_SetSelectedTenant(<tenant>)` twice.
- **Otherwise:** call `internal_GetSelectedTenant` twice on every Jedox connector. The first call on a fresh session can return 404.

*Check:* a connector is usable when its second call returned JSON. Note its `tenant` (can be `""`) and `selectable`.

### R3: card and the one question round (one message)

1. Paste the CARD block (between `==== CARD` and `==== QUESTIONS`) unchanged, as a code block. If it holds a `BLOCKED` line or `LOAD FILE CHECK FAILED`, go to R3-B instead of steps 2–5.
2. bash `cat <OUT>/x2m/plan.txt`. *Check:* the PLAN shows `CREATE`, `UPDATE`, `CONNECTION`, `CHECK`, `DIM LOADS`, `DIM LOAD HISTORY`, `PROPERTIES`, `CUBES`, `CUBE LOAD ROUNDS`, `CUBE LOAD HISTORY` and `VERIFY CMD` lines.
3. bash `cp "<OUT>/x2m/.pictures/upload-guide.png" "<OUT>/x2m/.pictures/import-guide.png" "<OUT>/x2m/"`, then `present_files` with `x2m/<the CARD's LOAD FILE name>` `x2m/upload-guide.png` and `x2m/import-guide.png` (the pictures of where to click; in a call of its own, its result back before any question of step 5), and `x2m/requirements.md` when the CARD has a REQUIREMENTS block. *Check:* the cards appear.
   In the same message, the upload steps for someone new to Jedox, word for word from `references/upload-steps.md` (load-file form) - the Approve question repeats them in short.
   In the same message, read only (D.29, the CONNECTION line): when R2 was skipped `internal_SetSelectedTenant(<tenant>)` twice, then `etl_GetProjectSummaries`. It lists the tenant's projects; R4 copies the OLAP connection from one of them.
4. **Reviewer, only when the PLAN shows `REVIEW BRIEF ... recommended`** (the card has a reading uncertainty) **and the `Agent` tool exists:** one `Agent` call, `subagent_type` general-purpose, prompt `Read <the REVIEW BRIEF path> and do exactly what it says. Reply in at most 12 lines.` It takes about half a minute. `REVIEW not needed` means: no reviewer.
5. One AskUserQuestion call per `ASK n` line, with the questions exactly as printed. Add these only when needed, at the front of the last call with room (else as an extra call):
   - **Connection** (header `Connection`), if 2+ connectors are usable: one option per connector, label = connector name, description `tenant <id>` or `no tenant selected`. Put the one with a tenant first, marked "(Recommended)".
   - **Tenant** (header `Tenant`), if R2 ran and `selectable` is true.
     - With a tenant: `Keep <tenant> (Recommended)` / `Switch tenant` ("Type the tenant ID under Other.").
     - Without one: "No tenant is selected. Which tenant? Type the ID under Other." with `Type it under Other` ("e.g. poc-abc-xyz") / `Stop`.

An answer under "Other" that asks for a change ("tab X is data", "sum the prices", "no Legal Entity") means: re-run the R1 profiler command with the flag whose Use matches (reference, Flags), paste the new CARD, present the new load file, and send the questions again.

**R3-B (BLOCKED).** Each BLOCKED line is resolved before any Database or Approve question; the profiler withholds those until the CARD is clean.

- An `ASK B` line under QUESTIONS: send it as one AskUserQuestion call, exactly as printed. Then re-run the R1 profiler command with every flag its `ANSWERS -> ACTIONS` names for the chosen answers, and go to R3 with the new output.
- `OVERRIDE_UNUSED`: the flag value names nothing in the workbook. Correct it to the exact tab, column or measure name shown under SOURCES, and re-run. This needs no question.
- Any other BLOCKED line: one AskUserQuestion with one question per line, options from the reference (Issue codes), each tied to its flag. Then re-run and go to R3.

### R4: ETL and file check (one message, in this order)

First apply the answers exactly as `ANSWERS -> ACTIONS` says:

- `{{DB}}` becomes the chosen database name everywhere.
- For each chosen non-default layout, make the listed tag replacement in the UPDATE JSON.

Reviewer result (if one was started): `REVIEW OK`, or no answer yet, → go on. `REVIEW DIFFERENCES` → paste its lines and send one AskUserQuestion "The second reading differs (above). Build anyway?" with `Build as on the card` / `Stop`, before step 0. Its answer is not an approval of anything else.

0. `internal_SetSelectedTenant(<tenant>)` twice. The presenter's upload and answers can take minutes, and the MCP session may have expired meanwhile. If the tenant was typed under Other: `internal_SetSelectedTenant(<tenant>)` twice plus `schema_DatabaseExists(<db>)` go out **as their own round first**.
1. `schema_DatabaseExists(<db>)`.
1b. `etl_GetComponentLocators` as the `CONNECTION` line says (project = a project R3's summaries list other than `<PROJECT>`, scopes `connections`, types `JedoxOlap`). No other project: leave it out; the PLAN's guess stays.
2. `etl_CreateProject(<PROJECT>)`.
3. `etl_CreateComponent` for every pair on the `CREATE` line (locator, type). Names follow `c_/e_/t_/l_/j_<Type>_<Topic>[_<Description>]` (D.26; reference, *Runbook step detail*).
4. **One** `etl_UpdateComponent` with the UPDATE JSON (answers applied).
4b. Only when the PLAN has `FX` lines: `etl_CreateComponent` for every `FX CREATE` pair, **one** `etl_UpdateComponent` with the `FX UPDATE` JSON, then `FX TEST` (lines 5). A failure here is not a stop: decision table row `FX CREATE`.
5. `etl_GetDataPreview` on each `CHECK` locator with the `lines` and `startLine` pages the CHECK line gives (at most 200 per page, every page read), then on `TREE` (lines 5).

*Check:*

- Steps 2–4 each returned without an error.
- Each CHECK preview equals the PLAN - the fact checks and `t_check_Dimension_Rows` (the D_* tree rows per `Table` and `Parent`: `Total` = the weights, `Cells` = the rows; a stale upload with the same fact totals differs here): every group present once, `Total` equal (rounded to 2 dp, tolerance max(0.01, 1e-9 × |value|)) and `Cells` identical. A page of exactly 200 rows means more follow: read the next page before comparing (a preview cuts silently).

**R4b (only when step 1b returned a locator; one message):** `etl_GetComponentConfigs` on the first JedoxOlap locator. Note its `host`, `port`, `useLoginCred` and `ssl`.

If everything is equal, go to R5. Anything else is a row of the decision table (reference).

### R5: database, dimensions and the structure check (one message, in this order)

In a Jedox Experience, the first call of R5 is the *Step 3 of 4* line, then the *generic* *Building your dimensions* line of `references/experience-voice.md` (send_user_message, word for word); a history read that shows a load still `Queued` or `Running` gets the next *generic* *While you wait* line, nothing else.

0. Only after R4b: **one** `etl_UpdateComponent` with `{"<PROJECT>.connections.c_Olap_Target": {"connection": {...}}}` - the PLAN's connection with the copied `host`, `port`, `useLoginCred` and `ssl`, `-name` `c_Olap_Target` and `database` `<db>` kept.
1. `modeller_RootAddDatabase(<db>)`. *Check:* no error.
2. `etl_TestComponent` on `<PROJECT>.connections.c_Olap_Target` (waitForTermination true).
3. For each `DIM LOADS` locator in order: `etl_ExecuteComponent`, then bash `sleep 2`.
4. bash `sleep 4`, then `etl_GetExecutionHistory` with the `DIM LOAD HISTORY` args (projects = PROJECT, pageSize = number of dim loads + 2). A load that is not `Completed successfully` with errors 0 and warnings 0: re-run only that load, alone, once (`etl_ExecuteComponent`, bash `sleep 4`, the same history read) in the next message, before step 5; a second failure stops with its message (rule 4).
4b. Only when the PLAN has `FX CHAIN PREVIEW`: `etl_GetDataPreview` on its locator (the end of the ECB chain, `t_TableUnion_Exchange_Rates`) with its `lines`. *Check:* the columns, rows and keys it names, no warning; anything else is the decision table row `FX CREATE` (reference). It must pass before `l_Cube_Exchange_Rates` runs in R6.
5. `schema_DimensionListElements2` once for each `STRUCTURE CHECK` entry (args verbatim, `{{DB}}` replaced).
6. `modeller_SetdataBulk` with the `PROPERTIES` args (verbatim, `{{DB}}` replaced): Default Read, Default Write, Total element, Default Parent and TimeEditorConf.
7. Only when the PLAN has `FORMATS` lines: `modeller_ElementsCreate` with the `FORMATS ELEMENTS` args (the `#_STYLES` elements, type S), then one `modeller_SetdataBulk` per `FORMATS n/n` line (the pipe form `|||||||<code>|` into `#_#_STYLES`).
8. `reporter_GetCubeDataResponse` with the `PROPERTIES CHECK` args, and with the `FORMATS CHECK` args when step 7 ran.
9. bash: the `VERIFY CMD` with `structure`; its `--db {{DB}}` becomes the approved name (keep it, above all in a delegated or test run). It prints `VERIFY transcript: <file>`; when that is the wrong session, add `--transcript <that session's or subagent's .jsonl>` (reference, *Runbook step detail*). The same flags go on every later `VERIFY CMD`.

*Check:* every dimension load is `Completed successfully` with errors 0 and warnings 0, `VERIFY STRUCTURE (...): OK` and `VERIFY PROPERTIES (...): OK` (each dimension's type as planned, its default elements, Month's TimeEditorConf, and the number formats read back from the style cube). If a reviewer was started and has not answered, it is ignored from here on (name it in the final report). Then go to R6. A load still Queued or Running, a failure, `MISMATCH` or `NOT RUN` is a row of the decision table (reference).

### R6: cubes, data and verification (one message, in this order)

In a Jedox Experience, the first call of R6 is the *generic* *Loading your data* line, and the *Step 4 of 4* line goes out right before the step 4 reads (`references/experience-voice.md`, word for word).

If Approve was `Build only`, first send one AskUserQuestion: "Load <cells> cells into <cube> now?" with `Load` / `Not now`.

1. `modeller_DatabaseAddCube` for each `CUBES` entry, dimensions exactly as listed. *Check:* no error.
   The `DELETE LOADS` and the job `j_Standard_Load_All` are created in R4 but not run now: they are the reload path (the job clears the file's versions × months, then loads) and the new cube is empty.
2. For each locator of `CUBE LOAD ROUNDS` round 1: `etl_ExecuteComponent`, then bash `sleep 3`. A round 2 (a second load into the same cube) goes in its own message after the history shows round 1 `Completed successfully` (rule 4), followed by steps 3–7. A drill load is always in round 1 of its cube; a currency model's `FX LOAD` runs once, with the last round (reference, *Runbook step detail*).
3. bash `sleep 3; echo $((($(date +%s) - $(cat <OUT>/x2m/.t0)) / 60 ))`, then **one** `etl_GetExecutionHistory` with the round's `CUBE LOAD HISTORY` args (pageSize covers the round). A load that is not `Completed successfully` with errors 0 and warnings 0: re-run only that load, alone, once, in the next message (`etl_ExecuteComponent`, bash `sleep 3`, the same read); a second failure stops with its message.
4. `reporter_GetCubeDataResponse` for:
   - each `VERIFY` line;
   - each `CONSOL` line (for a dimension with a chosen non-default layout, its `layout X` line instead of the default one);
   - each `ATTRIBUTES` line;
   - each `ANCHOR <cube>` line (the reconciliation: every root, the anchored lines as rows);
   - each `DRILL CELL <cube>` line.

   Pass the args verbatim, with `{{DB}}` replaced.
5. For each `DRILL CHECK` line: `etl_GetDataPreview` on its drill extract with the `lines` it gives. *Check:* exactly the row count it names, every annex column present, `Value` summing to the cell to the cent (model-drillthrough, *Verifying drill-through per cell*).
6. For each ticked rule: `modeller_CubeRuleParse` on `PRE`, `DEF marker`, `DEF plain` and `FIX` (only the ones the rule has; a `NATIVE` rule has none - its `SEMI` steps are written in R7).
7. bash: the `VERIFY CMD` with `data`.

*Check:* every cube load is `Completed successfully` with errors 0 and warnings 0, `VERIFY DATA (...): OK` and `RECONCILIATION: reconciled` (the cube at every root = the anchors summed from the workbook's raw cells, per version and year, to the cent). `not reconciled` is not a stop for the other checks but the model is not finished: the report names the difference with its coordinates and the narrowing steps the verifier prints (keys, weights, then one dimension at a time). Then go to R7, or to R8 when no rule was ticked.

### R7: rules (only if rules were ticked; one message)

1. `modeller_CubeRuleCreate`, in PLAN order, each call with the `position` the PLAN prints and the rule's `COMMENT`: the `PRE` (Actual after the cut-off keeps its stored value; it must sit ahead of its DEF), then the first DEF that parsed (marker preferred; both carry the same position, only one is created), then the `FIX`. A rule's single `COMMENT` is used for its PRE, DEF and FIX. A rule marked `FIX only` has no DEF: create just the FIX. A ticked group ("<cube> calculations (n rules)") ticks every RULE line whose `group` is that name. Positions run per cube from 1 on a new cube (ascending, a tie goes to the older rule - cookbook-rule-authoring), so never leave one out.
   A rule marked `NATIVE semi-additive` has no DEF: instead `modeller_SetdataBulk` with `SEMI 1/3` (the cube's TimeDimension and MeasureDimension in `#_#_CUBE_`), `reporter_GetCubeDataResponse` with the `SEMI CHECK` args, `schema_DimensionListElements` with the `SEMI 2/3` args - it must list `AggregationType`; if not, stop and report (do not write step 3) - then `modeller_SetdataBulk` with `SEMI 3/3` (the element's AggregationType).
2. `reporter_GetCubeDataResponse` with each ticked rule's RULE CHECK args (a rule with `RULE CHECK none` remains NOT VERIFIED; do not count it as checked). The reporter returns rows and columns in dimension order, not request order: match the answer to the expectation by element names. A NATIVE rule's check also reads a sibling line that must still add up. The currency rules are one group ("Currency conversion"): create all of them. When the PLAN has `FX SDMX CHECK` (needs a live check): web fetch its two ECB SDMX URLs and compare, as the reference says (*Runbook step detail*).
3. bash: the `VERIFY CMD` with `rules`.

*Check:* `VERIFY RULES (...): OK` means every checked value equals the plan exactly: 1e-6 relative, one cent on amounts, 1e-6 on rates and ratios (no 0.5 % allowance). For a NATIVE rule it also reads the `SEMI CHECK` answer and the `AggregationType` attribute. A rule without a live value check produces `NOT VERIFIED RULE` and verifier exit status 2; report partial verification. No rule is validated merely because it parsed. The RULE CHECK rows of a template rule include Actual: its values for the years after the closed months prove that no rule writes Actual after the cut-off.

### R8: closing checks (one message, after R6 or R7)

1. `etl_GetProjectSummaries`. *Check:* `PROJECT` is listed (the reload path exists).
2. Read from the CARD and the verified answers, without new calls: cubes with no data (EMPTY_CUBE, and the brief's empty cubes), a balance sheet that does not balance (BS_BALANCED / BS_UNBALANCED), Actual after the cut-off (ACTUAL_AFTER_CUTOFF on the CARD; the Actual RULE CHECK rows live), forecast months that use fewer actuals than are closed (CUTOFF_MISMATCH).
3. Stop the model clock (user decision 2026-12-24): bash `M=$(( ($(date +%s) - $(cat "<OUT>/x2m/.model_start")) / 60 )); [ $M -lt 1 ] && M=1; echo $M > "<OUT>/x2m/.minutes_<database>"`.

Then the final report.

## 3. Final report

One code block, in short sections with a blank line between them and one fact per line (no line over ~100 characters; a long list continues on an indented line). Leave out a line whose answer is "none".

```
<LOADED AND VERIFIED only when all required checks passed; otherwise LOADED - PARTIALLY VERIFIED>
  Database   <database> (tenant <tenant>, connection <connector>)
  Time       <minutes> min, <n> tool rounds

CUBES
  <Cube>     <cells> cells
             <part: Version years cube = file ✓>
             layouts <dim: chosen layout ✓>

VERIFIED LIVE
  Structure  <n>/<n> dimensions (<elements> elements, <links> links)
  Data       <n>/<n> checks (<values> values)
  Rules      <n>/<n> - <created and checked> | not created: <reason>
  Closing    reload project ✓ | empty cubes <names or none> | balance sheet <balanced ✓ / differs / none>
             | Actual after <cut-off> empty ✓ | forecast actual months <= closed months ✓ / <CUTOFF_MISMATCH>
  Drill      <cube: n source rows, check cell <coordinates> n rows = source ✓ | not built (why) | tenant off>

RECONCILIATION  <reconciled | not reconciled> (the verifier's RECONCILIATION line)
  <Cube>     read at Version rows, Month <years>, <every other dimension: its root(s) / LC / Input>
             <Version>: cube <value per year> = source <value per year>
             source <tab> = <anchor formula> (raw cells) | left out <reason amount> | kept apart <root amount>
             <not reconciled: the difference per version/year, then the narrowing steps the verifier names:
              1 keys (Unassigned / Unmapped), 2 weights from the base elements up, 3 one dimension at a time>
  Not anchored <parts whose anchor says "not computed", with its reason (parameters, rates, a rate tab); or none>

DIMENSIONS
  <name> (<elements>)
  ...

NOT IN THE CUBE
  Kept apart     <"Unassigned" / "... not counted" nodes and cell counts; TIME_PLACED values>
  Left out       <codes not in master data, duplicates, total rows, error rows>
  Skipped tabs   <...>
  Not applied    <NOTES_NOT_APPLIED tabs> | not loaded: <UNLOADED_TAB tabs> | formulas as values: <GRID_FORMULAS count>

TEMPLATE FINDINGS (the client's workbook)
  <one line each from the CARD: formula breaks, random values, cut-off mismatch, report tabs left out>

REQUIREMENTS (the brief)
  <n> covered, <n> added (scope <data|named|target>), <n> next stage, <n> ask - full list x2m/requirements.md
  Next stage <the NEXT STAGE lines, short: entities list, accounts for P&L/BS/CF, drivers, SAP connection>

MODEL SETTINGS
  Stock totals     <rules created and checked (closing / opening / average) | native Last / First / Avg (why) | left as sums: <names>>
  Currency         > <GC>[, > <CUR2>] built (house shape); entities <code currency (source)>, <n> asked;
                   rates <n> from the file (<orientation>) + ECB live <ok | not wired: message>; SDMX <match | not run>;
                   empty on > <GC>: <equity without Historic rates (when answered "empty"), plan versions without plan rates>;
                   equity <at the month-end rate until historic rates are loaded (fallback in the rule) | empty>
  Reporting Agent  every dimension typed (<n> Business, ...), Default Read and Default Write, a Name on every
                   element, Comparison Version 1/2 on Version; Month <levels>, <first>–<last> (data <years>),
                   <fiscal years from <month> | calendar>, <YTD/YTG or none>
  Formats          <n> elements in #_#_STYLES ✓ | not written: <message>
  Reviewer         <REVIEW OK | n differences, built as on the card | not run | no answer in time>

RELOAD
  Integrator project <PROJECT>, load file <name> in Public Files
  Upload the same file name, then EITHER a person runs job j_Standard_Load_All in Jedox Web (the MCP runs no job:
  etl_ExecuteComponent on a job answers "not a load"), OR the agent runs the job's loads one by one in the order of
  the PLAN's RELOAD line, each followed by one etl_GetExecutionHistory read of that load. The order:
  1 the dimension loads (elements add, consolidations update: an element moved in the file loses its old parent)
  2 the delete loads - each DELETES ITS SLICE, THERE IS NO UNDO (only a database backup brings it back):
    l_CubeSlice_Delete_<Cube> = <Cube>, Version <list> x Month <first>..<last> [x <Cube>_measure Input] [x Currency LC],
      across every element of its other dimensions; before the first reload preview e_CubeSlice_Delete_<Cube>
      (etl_GetDataPreview: <n> rows, each inside that slice) and note the cube's root value
    <a drill-through cube has none: its load in mode update replaces the cube's data in full, Adjustment included>
  3 the cube loads, then FX (Exchange Rates, mode update)
  After the loads: re-run VERIFY STRUCTURE (the dimension loads changed parents), then the VERIFY / CONSOL / ANCHOR
  reads and VERIFY DATA with the new file's profile: the root value = the anchor; a neighbour version or month = its
  value before. The reads are rule-safe (a stock line at base months, rule-written rows left out), so the R7 rules
  do not change them
```

## 4. When something is not routine

An unattended or delegated run (a subagent, a scheduled or test run) cannot upload the load file: no MCP tool uploads files, so a person uploads it to Files > Default > Public Files first - profile with `--stamp <db>` so the load file and project names are fixed in advance, hand over that file, and give the run the same `--stamp` and `<db>`.

When the presenter asks for an access-rights concept, or for currency conversion on a model built without it, follow `references/currency-conversion-and-access-rights.md`, with an explicit yes before each write (the profiler already builds the currency house shape when the files hold more than one currency).

Read `references/runbook-reference.md` once, when the CARD has a BLOCKED line, an answer under "Other" asks for a change, a check fails, or a call returns an error. It holds the Flags (re-run the R1 profiler command with them; seconds), the Issue codes, the Limits (what the final report names), the runbook step detail and the decision table (Situation, Do this). A routine run does not need it. `references/model-detail.md` holds the full text behind the opening paragraphs: read it when a CARD line or a question needs explaining.
