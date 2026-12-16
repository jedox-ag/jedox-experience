# Sales Planning file: the messages of the fast path

Fill every `<...>` from `detect.json`. Plain words, no contractions, no tool or file names, no words that suggest the
file was known before (SKILL.md, section 0). Numbers with thousands separators; a share is rows of that entity / rows.

## E3: analysis, model and gate (one message)

"I have read your file **<file without .xlsx>**."

"It holds **<rows>** rows of sales for **<company>**: Actual from <months.Actual[0] as Mon yyyy> to <months.Actual[1]>,
Budget from <months.Budget[0]> to <months.Budget[1]>, with three measures: **<revenue>**, **<volume>** and **<price>**."

| What | In your file |
|---|---|
| Legal entities | <n>: <entity 1> (<share>%), <entity 2> (<share>%), <entity 3> (<share>%) |
| Customers | <customers> in <regions> regions, <countries> countries (<country 1> <n>, <country 2> <n>, <country 3> <n>), market <area> |
| Products | <products> products in <product_subgroups> product lines and <product_groups> groups (<group names>) |
| Measures | <revenue>, <volume>, <price> (<revenue> = <volume> x <price> on every row) |

"What stands out: every row is complete, every customer belongs to one region and every product to one product line, so
the file maps cleanly to a planning model."

"Here is the model I will build in Jedox:"

| Dimension | Structure |
|---|---|
| Version | Actual, Budget, and Variance (Actual minus Budget) |
| Month | Time dimension: All Months > 2023 to 2029 > quarters > months |
| Legal Entity | All Legal Entities > your <n> entities |
| Product | All Products > groups > product lines > products, each with its product ID |
| Customer | All Customers > <area> > countries > regions > customers |
| Measures | <revenue>, <volume>, <price> (<price> shown with two decimals) |

"One cube, **Sales Planning**, over all six dimensions, in a new database **<database>**. A new Integrator project,
**<project>**, reads your file directly in Jedox and loads it."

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
- "Yes, uploaded - start building" - "I check that Jedox can read your file, then create the database, its six dimensions, the Sales Planning cube and the Integrator project, and load your file."
- "Not yet" - "I wait. Nothing is written to Jedox until the file is there."

"Yes, uploaded - start building" approves the build and the data load. "Not yet": write nothing; on the user's next
message send the same Upload question again.

When `company` is null, add a second question in the same call, header "Name", "Which company name should the database
carry?", options "<first word of the biggest entity> (Recommended)" and "Type it under Other"; the database becomes
`SalesPlanning_<answer without spaces>`. When the database exists already, the model text says so in one line and builds
`<database>_2` (E2).

## If the file is not in Jedox yet

The Upload question again (AskUserQuestion, header "Upload", the same options), its question starting with "I cannot
find "<file name>" in Public Files yet." followed by the same three steps and "Have you uploaded it?". Nothing is
written; on "Yes" repeat only the file check (E4 step 3).

## Progress lines (one each, plain)

- after E4: "The Integrator project is set up and reads your file correctly."
- during E5: "Building the dimensions..." then "Loading your data..."

## Check reads (E6, one message)

1. Rows Sales Planning_measure [<revenue>, <volume>, <price>], columns Version [Actual, Budget], pov Month "All Months",
   Legal Entity "All Legal Entities", Product "All Products", Customer "All Customers".
2. Rows Legal Entity [the 3 entities], columns Month ["2024", "2025", "2026"], pov Version "Actual", measure <revenue>,
   Product "All Products", Customer "All Customers".
3. Cube `#_#_DIMENSION_`: rows `#_DIMENSION_` [Month, Version, Legal Entity, Product, Customer, Sales Planning_measure],
   columns `#_#_DIMENSION__` [Type], pov `#_LANGUAGE` "~". Expected: Time, Version, Business, Business, Business, Measure.

## Closing message (E6)

"Your **<database>** model is live in Jedox and loaded. Every total matches your file to the cent."

| | Actual in your file | Actual in Jedox | Budget in your file | Budget in Jedox |
|---|---:|---:|---:|---:|
| <revenue> | ... | ... | ... | ... |
| <volume> | ... | ... | ... | ... |
| <price> | ... | ... | ... | ... |

"<revenue> by legal entity and year (Actual) matches too." (a small table: entities x 2024, 2025, 2026)

"Built: 6 dimensions, each with its Jedox type, the Sales Planning cube, and the Integrator project <project>, which
reloads the file whenever you run it."

Then, in the same message, the offer of reports (build-reports, *After a model is built: offer reports*).
