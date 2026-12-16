# OPEX Planning file: the messages of the fast path

Fill every `<...>` from `detect.json` (kind opex). Plain words, no contractions, no tool or file names, no words that
suggest the file was known before (SKILL.md, section 0). Numbers with thousands separators.

## E3: analysis, model and gate (one message)

"I have read your file **<file without .xlsx>**."

"It holds the operating costs of **<company>**: **<rows>** bookings, Actual from <months.Actual[0] as Mon yyyy> to
<months.Actual[1]>, Budget from <months.Budget[0]> to <months.Budget[1]>, each with its booking reference, the user who
posted it and the booking text."

| What | In your file |
|---|---|
| Cost centres | <cost_centers> in <cost_center_groups> groups: <group 1> (<n>), <group 2> (<n>), ... |
| Cost types | <cost_elements> cost elements in <cost_subgroups> subgroups under <cost type totals joined with "and"> |
| Totals | Actual <expected.by_version.Actual>, Budget <expected.by_version.Budget> |

"What stands out: every booking carries its reference, user and text, so each number in Jedox can be traced back to
the bookings behind it (drill-through), and every cost centre and cost element sits in exactly one group."

"Here is the model I will build in Jedox:"

| Dimension | Structure |
|---|---|
| Version | Actual, Budget, and Variance (Actual minus Budget) |
| Month | Time dimension: All Months > 2024 to 2029 > quarters > months |
| Cost Center | All Cost Centers > your <n> groups > cost centres, each with its code |
| Cost Type | All Cost Types > <totals> > subgroups > cost elements, each with its code |
| Measures | Input |

"One cube, **Cost Center**, over all five dimensions, with drill-through to every booking, in a new database
**<database>**. A new Integrator project, **<project>**, reads your file directly in Jedox and loads it."

"Here is the next step. **Put your file into Jedox**, so Integrator can read it there:
1. **Have the file ready.** It is the same file you attached here (**<file name>**).
2. **Open Jedox** in your browser and sign in.
3. **Go to the files.** In the bar on the left, click **Designer**, then open **Files**, then the folders **Default** and **Public Files**. At the top of the page you now see **DESIGNER > Default > Public Files**.
4. **Upload it.** In the bar at the top, click **Import**, choose **Upload file** and pick **<file name>**.
5. **Two settings:** leave **Convert to Jedox WSS file** unticked and do **not** choose **Create database**. Keep the file name exactly as it is.
6. **Check:** **<file name>** now appears in the list in **Public Files** (not inside a sub-folder)."
(The steps for someone new to Jedox: `references/upload-steps.md`.)

**Gate:** AskUserQuestion, header "Upload". The question box can cover the text above it, so the question itself
carries the steps, word for word: "Before I can build, your file must be in Jedox. 1) Open Jedox; in the left bar click
Designer, then Files > Default > Public Files. 2) Click Import, choose Upload file and pick "<file name>". 3) Leave "Convert to Jedox
WSS file" unticked and do not choose "Create database"; keep the file name as it is. Have you uploaded it?", options:
- "Yes, uploaded - start building" - "I check that Jedox can read your file, then create the database, its five dimensions, the Cost Center cube with drill-through and the Integrator project, and load your file."
- "Not yet" - "I wait. Nothing is written to Jedox until the file is there."

"Yes, uploaded - start building" approves the build and the data load. "Not yet": write nothing; on the user's next
message send the same Upload question again.

When `company` is null, add a second question in the same call, header "Name", "Which company name should the database
carry?", options "Type it under Other" and "Stop"; the database becomes `OPEXPlanning_<answer without spaces>`. When the
database exists already, the gate says so in one line and builds `<database>_2` (E2).

## If the file is not in Jedox yet

The Upload question again (AskUserQuestion, header "Upload", the same options), its question starting with "I cannot
find "<file name>" in Public Files yet." followed by the same three steps and "Have you uploaded it?". Nothing is
written; on "Yes" repeat only the file check (E4 step 3).

## Progress lines (one each, plain)

- after E4: "The Integrator project is set up and reads your file correctly."
- during E5: "Building the dimensions..." then "Loading your bookings..."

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

"Your **<database>** model is live in Jedox and loaded. Every total matches your file exactly."

| | Actual in your file | Actual in Jedox | Budget in your file | Budget in Jedox |
|---|---:|---:|---:|---:|
| All costs, then each year, then each cost-centre group | ... | ... | ... | ... |

"Built: 5 dimensions, each with its Jedox type, the Cost Center cube with drill-through to the bookings, and the
Integrator project <project>, which reloads the file whenever you run it."

Then, in the same message, the offer of reports (build-reports, *After a model is built: offer reports*).
