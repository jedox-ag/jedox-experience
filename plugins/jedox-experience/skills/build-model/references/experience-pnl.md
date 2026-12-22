# P&L Planning file: the messages of the fast path

Fill every `<...>` from `detect.json` (kind pnl). Plain words, no contractions, no tool or file names, no words that
suggest the file was known before (SKILL.md, section 0). Numbers with thousands separators. Every message also follows
`references/experience-voice.md` (progress lines before every wait, business value, their own names, plain words).

## E3: analysis, model and gate (one message)

"**Step 2 of 4 - Your model.** I have read your file **<file without .xlsx>**."

"It holds the profit and loss of **<company>**: **<rows>** monthly values, Actual from <months.Actual[0] as Mon yyyy>
to <months.Actual[1]>, Budget from <months.Budget[0]> to <months.Budget[1]>, on three tabs: the data, the account
structure and the legal entities."

| What | In your file |
|---|---|
| Legal entities | <n>: <entity 1> (<country>), <entity 2> (<country>), <entity 3> (<country>) |
| Accounts | <accounts> lines: <posting_accounts> posting accounts and <subtotals> subtotals, from Revenue down to Profit before Tax |
| Revenue | <revenue_lines joined with commas> |
| Cost of sales | <cost_of_sales_lines> |
| Operating expenses | <opex_lines> |

"What stands out: Profit before Tax went from **<amount first full year>** in <first full year> to **<amount second full
year>** in <second full year> (<+/-x.x%>). The account structure carries the signs itself - cost of sales, operating
expenses, depreciation and financial expenses are subtracted on the way to Profit before Tax - and every account and
entity code in the data is defined, so your file maps cleanly to a P&L model." (the amounts: the sum over entities of
`expected.actual_by_entity_year` for the two full years `months.Actual` covers; leave the % out when a year is 0 or
below)

"Here is the model I will build in Jedox. Each line is a **dimension** (one way to look at your numbers):"

| Dimension | What you can do with it |
|---|---|
| Version | Compare Actual with Budget, and see the Variance between them, everywhere |
| Month | Months add up to quarters and years by themselves (2023 to 2029, room for your next plans) |
| Legal Entity | See each of your <n> entities, each with its code and country, or all of them together |
| PnL Account | Your P&L as a tree: posting accounts add up to Gross Profit, EBITDA, EBIT and Profit before Tax, each line with its code |
| Measures | The values you loaded |

"All of it lives in one **cube** (the one place where every number sits), **Profit and Loss**, in a new database
**<database>**. A new **Integrator** project (Jedox's built-in data loader), **<project>**, reads your file directly in
Jedox and translates the codes into your names, so next month's refresh is one click."

"Here is the next step: **put your file into Jedox.** Jedox keeps its own copy of your file in your Jedox, so the data
loader reads it there today, and next month you only replace the file and refresh."

"The pictures below are examples: the names in them may differ from yours, the clicks are the same."

"1. **Have the file ready.** It is the same file you see here in the chat (**<file name>**).
2. **Open Jedox** in your browser and sign in.
3. **Go to the files** (the first picture). In the bar on the left, click **Designer** (where your files and reports live): the **second icon below the Jedox logo**. At the top of the page you now see **DESIGNER > Default > Public Files**. If another folder shows there, click the small arrow next to **DESIGNER**, pick **Default**, then open **Public Files**.
4. **Upload it** (the second picture). In the bar at the top, click **Import**. In the window that opens, choose **Upload file** and pick **<file name>**.
5. **Two settings:** leave **Convert to Jedox WSS file** unticked and do **not** choose **Create database**. Keep the file name exactly as it is.
6. **Check:** **<file name>** now appears in the list in **Public Files** (not inside a sub-folder)."
(The steps for someone new to Jedox: `references/upload-steps.md`.)

**The pictures** (in the same message, right after these steps and before the question): `present_files` with `x2m/upload-guide.png` (picture 1: the Designer icon and the path DESIGNER > Default > Public Files) and `x2m/import-guide.png` (picture 2: the Import window, Upload file, Convert to Jedox WSS file unticked); E1 / R1 copied both from `assets/`. The question box cannot show a picture, so the question keeps the words "the second icon below the Jedox logo".

**Gate:** AskUserQuestion, header "Upload". The question box can cover the text above it, so the question itself
carries the steps, word for word: "Before I can build, your file must be in Jedox. 1) Open Jedox; in the left bar click Designer (the second icon below the Jedox logo), then Default > Public Files. 2) Click Import, choose Upload file and pick "<file name>". 3) Leave "Convert to Jedox
WSS file" unticked and do not choose "Create database"; keep the file name as it is. Have you uploaded it?", options:
- "Yes, uploaded - start building" - "I check that Jedox can read your file, then create the database, its five dimensions, the Profit and Loss cube and the Integrator project, and load your file."
- "I need help with the upload" - "I walk you through it again, one step at a time."

"Yes, uploaded - start building" approves the build and the data load. "I need help with the upload": write nothing; reply
with the six upload steps again, one short line each, both pictures again (`present_files` `x2m/upload-guide.png` and `x2m/import-guide.png`) and
"Most often the file lands in a sub-folder or under a new name: it must sit in Public Files itself, named exactly
**<file name>**.", then the same Upload question. "Something else" (the box adds it): answer in one or two
plain lines, write nothing, then the same Upload question.

When `company` is null, add a second question in the same call, header "Name", "Which company name should the database
carry?", options "<first word of the biggest entity> (Recommended)" and "Type it under Other"; the database becomes
`PnL_<answer without spaces>`. When the database exists already, the model text says so in one line and builds
`<database>_2` (E2).

## If the file is not in Jedox yet

The Upload question again (AskUserQuestion, header "Upload", the same options), its question starting with "I cannot
find "<file name>" in Public Files yet." followed by the same three steps and "Have you uploaded it?". Nothing is
written; on "Yes" repeat only the file check (E4 step 3).

## Progress lines (send each with `mcp__cowork__send_user_message` BEFORE the calls it announces, so the user reads it while Jedox works; plain text when that tool is missing; the stage lines and the *pnl* variant of the *While you wait* lines of `references/experience-voice.md` fill every other wait; every line exactly as written, nothing added)

- after E4: "**Step 3 of 4 - Building in your Jedox.** Jedox reads your file correctly and translates your account and entity codes into your names. The data loader is set up, so next month you replace the file, refresh once, and every report is up to date."
- E5, before the dimension loads: "Building your dimensions... Your months now add up to quarters and years, and your accounts to Gross Profit, EBITDA and Profit before Tax, with the right signs, by themselves. No subtotal formulas to maintain."
- E5, before the data load: "Loading your data... Every number is stored once, in the cube, and every report reads it from there. That is why the P&L in Jedox always agrees, whoever opens it."
- E6, before the check reads: the *Step 4 of 4* line of `references/experience-voice.md`.

## Check reads (E6, one message)

1. Cube `Profit and Loss`: rows PnL Account [the 7 subtotals of `expected.by_subtotal`], columns Version [Actual,
   Budget], pov Month "All Months", Legal Entity "All Legal Entities", Profit and Loss_measure "Input".
2. Cube `Profit and Loss`: rows Legal Entity [the 3 entities], columns Month ["2024", "2025", "2026"], pov Version
   "Actual", PnL Account "Profit before Tax", Profit and Loss_measure "Input" (compare with
   `expected.actual_by_entity_year`).
3. Cube `#_#_DIMENSION_`: rows `#_DIMENSION_` [Month, Version, Legal Entity, PnL Account, Profit and Loss_measure],
   columns `#_#_DIMENSION__` [Type], pov `#_LANGUAGE` "~". Expected: Time, Version, Business, Account, Measure.

## Closing message (E6)

"**Your <database> model is live in Jedox, and every subtotal matches your file to the cent.**"

| | Actual in your file | Actual in Jedox | Budget in your file | Budget in Jedox |
|---|---:|---:|---:|---:|
| Revenue ... Profit before Tax (the 7 subtotals) | ... | ... | ... | ... |

"Profit before Tax by legal entity and year (Actual) matches too." (a small table: entities x 2024, 2025, 2026)

"**What this means for you:** the check a controller spends days on at month end took seconds here. Gross Profit, EBITDA and Profit before Tax are calculated from the same stored numbers, with the right signs, so they stay right as your data changes: no reconciliation spreadsheet, ever."

"**One thing your numbers already show:** **<entity>** contributed most to Profit before Tax in <last full year>, with **<amount>**." (from `expected.actual_by_entity_year`, the last year `months.Actual` covers from January to December; the amount in full with thousands separators)

"Built for you: 5 dimensions, the Profit and Loss cube, and the data loader **<project>**, which refreshes the model from your file in one click."

"**See your model in Jedox** (about one minute). The picture below is an example: the names in it may differ from yours, the clicks are the same.
1. **Open Modeller** (where you see how your model is built). In Jedox, in the bar on the left, click **Modeller**: the **fourth icon below the Jedox logo**, just under the line.
2. **Find your database.** In the list, find **<database>** and click the small arrow in front of its name. Two folders open: **Dimensions** and **Cubes**.
3. **See the dimensions.** Click the arrow in front of **Dimensions**: Version, Month, Legal Entity, PnL Account and **Profit and Loss_measure** (the list of your measures: here the values you loaded). These are the ways you can look at your numbers; Jedox totals each of them for you.
4. **See the cube.** Click the arrow in front of **Cubes**: **Profit and Loss**. This is the one place where every number of your file now sits, where all its dimensions meet.
5. **Look inside a dimension.** Double-click **PnL Account**: Jedox shows your P&L as a tree, from Profit before Tax down to each posting account. Click the small arrows to open or close a level. A new account is added here once, and every report includes it.
6. Nothing needs changing here; this is only to see what was built. Next comes the part your team would use every day: a report."

Then `present_files` with `x2m/model-guide.png` (E1 copied it there from `assets/`): the Modeller icon and a database
opened at Dimensions and Cubes. No steps for Integrator (user decision 2026-12-18: too technical for this audience).

Then, in the same message, the offer of reports (build-reports, *After a model is built: offer reports*).
