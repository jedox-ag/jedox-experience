# OPEX Planning file: the messages of the fast path

Fill every `<...>` from `detect.json` (kind opex). Plain words, no contractions, no tool or file names, no words that
suggest the file was known before (SKILL.md, section 0). Numbers with thousands separators. Every message also follows
`references/experience-voice.md` (progress lines before every wait, business value, their own names, plain words).

## E3: analysis, model and gate (one message)

"**Step 2 of 4 - Your model.**"

"✓ **<file without .xlsx>** read: **<rows>** bookings, Actual <months.Actual[0] as Mon yyyy> to <months.Actual[1]>, Budget <months.Budget[0]> to <months.Budget[1]>, each with its booking reference, user and text."

| What | In your file |
|---|---|
| Cost centres | <cost_centers> in <cost_center_groups> groups: <group 1> (<n>), <group 2> (<n>), ... |
| Cost types | <cost_elements> cost elements in <cost_subgroups> subgroups under <cost type totals joined with "and"> |
| Totals | Actual <expected.by_version.Actual>, Budget <expected.by_version.Budget> |

"**What stands out:** in <last full year>, Actual operating costs were **<x.x%> <below / above>** Budget." (from `expected.by_year` of the last year `months.Actual` covers from January to December: (Actual - Budget) / Budget, one decimal; when it rounds to 0.0%, say instead "Actual operating costs landed **in line with** Budget", never "0.0% above")

"✓ Every booking carries its reference, user and text, so each number can be traced to the bookings behind it."

"**The model I will build.** Each line is a **dimension** (one way to look at your numbers)."

| Dimension | What you can do with it |
|---|---|
| Version | Actual against Budget, with the Variance |
| Month | Months add up to quarters and years (2024 to 2029) |
| Cost Center | Cost centres add up to your <n> groups |
| Cost Type | Cost elements add up to subgroups and to <totals> |
| Measures | The values you loaded |

"Everything sits in one **cube** (the one place where every number sits), **Cost Center**, with drill-through (from any total down to the single booking), in the new database **<database>**. The data loader **<project>** reads your file in Jedox, so next month's refresh is one click."

"**Next: put your file into Jedox.** The pictures below are examples. The names may differ, but the clicks are the same."

"1. Download **<file name>** from this chat, then [open your Jedox trial](<trial link>).
2. In the left bar, click **Designer** (the second icon below the Jedox logo), then **Default > Public Files**. If another folder shows, click the arrow next to **DESIGNER** and pick **Default**.
3. Click **Import > Upload file** and pick **<file name>**.
4. Leave **Convert to Jedox WSS file** unticked and do **not** choose **Create database**.
5. ✓ Check that **<file name>** is now in **Public Files**."
(The steps for someone new to Jedox: `references/upload-steps.md`.) (`<trial link>`: the web address of the prospect's own Jedox from the `get_trial` result, its base such as `https://<name>.trial.jedox.cloud`, followed by `/ui/studio/designer`, which opens Designer. Never guess or build an address. When `get_trial` gave none, step 1 reads "Download **<file name>** from this chat, then open Jedox and sign in."; user decision 2026-12-24.)

**The pictures** (in the same message, right after these steps and before the question; user decision 2026-12-24): first bash `cp "<OUT>/x2m/.pictures/upload-guide.png" "<OUT>/x2m/.pictures/import-guide.png" "<OUT>/x2m/"`, then `present_files` with exactly these two files, `x2m/upload-guide.png` (picture 1: the Designer icon and the path DESIGNER > Default > Public Files) and `x2m/import-guide.png` (picture 2: the Import window, Upload file, Convert to Jedox WSS file unticked), and nothing else: never the sample file again, never the Modeller picture. Always shown here, on every model of the conversation, also when an earlier model already showed them. **Its own call, before the question:** `present_files` alone in a message of its own (no other tool call beside it); wait for its result, and only then send the Upload question in a new call. Calls in the same message show the pictures only after the question is answered (seen 2026-12-24). The question box cannot show a picture, so the question keeps the words "the second icon below the Jedox logo".

**Gate:** AskUserQuestion, header "Upload". The question box can cover the text above it, so the question itself
carries the steps, word for word: "Before I can build, your file must be in Jedox. 1) Open Jedox; in the left bar click Designer (the second icon below the Jedox logo), then Default > Public Files. 2) Click Import, choose Upload file and pick "<file name>". 3) Leave "Convert to Jedox
WSS file" unticked and do not choose "Create database"; keep the file name as it is. Have you uploaded it?", options:
- "Yes, uploaded - start building" - "I check that Jedox can read your file, then create the database, its five dimensions, the Cost Center cube with drill-through and the Integrator project, and load your file."
- "I need help with the upload" - "I walk you through it again, one step at a time."

"Yes, uploaded - start building" approves the build and the data load. "I need help with the upload": write nothing; reply
with the five upload steps again, one short line each, both pictures again (`present_files` with exactly `x2m/upload-guide.png` and `x2m/import-guide.png`, nothing else, in its own call before the question) and
"Most often the file lands in a sub-folder or under a new name: it must sit in Public Files itself, named exactly
**<file name>**.", then the same Upload question. "Something else" (the box adds it): answer in one or two
plain lines, write nothing, then the same Upload question.

When `company` is null, add a second question in the same call, header "Name", "Which company name should the database
carry?", options "Type it under Other" and "Stop"; the database becomes `OPEX_<answer without spaces>`. When the
database exists already, the gate says so in one line and builds `<database>_2` (E2).

## If the file is not in Jedox yet

The Upload question again (AskUserQuestion, header "Upload", the same options), its question starting with "I cannot
find "<file name>" in Public Files yet." followed by the same three steps and "Have you uploaded it?". Nothing is
written; on "Yes" repeat only the file check (E4 step 3).

## Progress lines (send each with `mcp__cowork__send_user_message` BEFORE the calls it announces, so the user reads it while Jedox works; plain text when that tool is missing; the stage lines and the *opex* variant of the *While you wait* lines of `references/experience-voice.md` fill every other wait; every line exactly as written, nothing added)

- after E4: "**Step 3 of 4 - Building in your Jedox.** Jedox reads your file, every booking with its reference and text. Next month you replace the file and refresh once."
- E5, before the dimension loads: "Building your dimensions... Months add up to quarters and years, cost centres to their groups, and cost types to <the names of `cost_type_totals` joined with "and">, by themselves."
- E5, before the data load: "Loading your bookings... Every booking is stored once, with its text, so from any total you can go down to the booking behind it."
- E6, before the check reads: the *Step 4 of 4* line of `references/experience-voice.md`.

## Check reads (E6, one message)

1. Cube `Cost Center`: rows Month ["All Months", the years of `expected.by_year`], columns Version [Actual, Budget],
   pov Cost Center "All Cost Centers", Cost Type "All Cost Types", Cost Center_measure "Input".
2. Cube `Cost Center`: rows Cost Center [the groups of `expected.by_cost_center_group`], columns Version [Actual,
   Budget], pov Month "All Months", Cost Type "All Cost Types", Cost Center_measure "Input".
3. Cube `Cost Center`: rows Cost Type [the totals of `expected.by_cost_type_total`], columns Version [Actual, Budget],
   pov Month "All Months", Cost Center "All Cost Centers", Cost Center_measure "Input".
4. Cube `#_#_DIMENSION_`: rows `#_DIMENSION_` [Month, Version, Cost Center, Cost Type, Cost Center_measure], columns
   `#_#_DIMENSION__` [Type], pov `#_LANGUAGE` "~". Expected: Time, Version, Business, Account, Measure.

## Closing message (E6)

"✓ **Your <database> model is live, and every total matches your file exactly.**"

| | Actual | Budget | File = Jedox |
|---|---:|---:|:---:|
| All costs, then each year, then each cost-centre group | ... | ... | ✓ |

(The ✓ only where the file and Jedox are equal. A difference is never hidden: E6.)

"**What this means for you**

- ✓ The month-end check that takes days took seconds.
- ✓ Every total comes from the same stored bookings, so it stays right.
- ✓ No reconciliation spreadsheet, ever."

"**One insight:** **<group>** carries **<share>%** of your Actual costs." (from `expected.by_cost_center_group`, the group with the largest Actual over the Actual of all groups; one decimal)

"**Built for you:** 5 dimensions · the Cost Center cube with drill-through to every booking · the data loader **<project>** (one-click refresh)."

"**See your model in Jedox** (about one minute). The picture below is an example.

1. Click **Modeller** (the fourth icon below the Jedox logo, just under the line).
2. Find **<database>** and click the arrow in front of it. **Dimensions** and **Cubes** open.
3. Open **Dimensions**: Version, Month, Cost Center, Cost Type and Cost Center_measure. These are the ways you look at your numbers.
4. Open **Cubes**: **Cost Center**, where every number from your file now sits.
5. Double-click **Cost Center** to see your cost centres as a tree, under their groups. Click the arrows to open or close a level.

Nothing needs changing here. Next comes a report your team would use every day."

Then, right after these steps and before the offer of reports, the picture (user decision 2026-12-24): bash `cp "<OUT>/x2m/.pictures/model-guide.png" "<OUT>/x2m/"`, then `present_files` with exactly `x2m/model-guide.png` (the Modeller icon and a database opened at Dimensions and Cubes) and nothing else: never the sample file and never the two upload pictures again. In its own call: wait for its result before the offer of reports (its question would hold the picture back until it is answered). No steps for Integrator (user decision 2026-12-18: too technical for
this audience).

Then, in the same message, the offer of reports (build-reports, *After a model is built: offer reports*).
