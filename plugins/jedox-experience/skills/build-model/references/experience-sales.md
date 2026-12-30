# Sales Planning file: the messages of the fast path

Fill every `<...>` from `detect.json`. Plain words, no contractions, no tool or file names, no words that suggest the
file was known before (SKILL.md, section 0). Numbers with thousands separators. Every message also follows
`references/experience-voice.md` (progress lines before every wait, business value, their own names, plain words).

**Shares and insights** come from `expected.revenue_actual_by_entity_year` only: an entity's share = its Actual
<revenue> over all years / the sum of all entities, one decimal. The growth = (sum of all entities in the second
full year - sum in the first full year) / the first, one decimal; a full year is one that `months.Actual` covers from
January to December (never compare the part year).

## E3: analysis, model and gate (one message)

"**Step 2 of 4 - Your model.**"

"✓ **<file without .xlsx>** read: **<rows>** rows of sales, Actual <months.Actual[0] as Mon yyyy> to <months.Actual[1]>, Budget <months.Budget[0]> to <months.Budget[1]>, with three measures: **<revenue>**, **<volume>** and **<price>**."

| What | In your file |
|---|---|
| Legal entities | <n>: <entity 1> (<share>% of <revenue>), <entity 2> (<share>%), <entity 3> (<share>%) |
| Customers | <customers> in <regions> regions and <countries> countries, market <area> |
| Products | <products> products in <product_subgroups> product lines and <product_groups> groups |
| Measures | <revenue> = <volume> x <price> on every row |

"**What stands out:** **<revenue>** grew **<growth>%** from <first full year> to <second full year>, and **<largest entity>** brings **<its share>%** of it."

"✓ Every row is complete, and every customer and product sits in one group, so your file maps cleanly to a Jedox model."

"**The model I will build.** Each line is a **dimension** (one way to look at your numbers)."

| Dimension | What you can do with it |
|---|---|
| Version | Actual against Budget, with the Variance |
| Month | Months add up to quarters and years (2023 to 2029) |
| Legal Entity | Each of your <n> entities, or all together |
| Product | Products add up to product lines and groups (<group names>) |
| Customer | Customers add up to regions, countries and <area> |
| Measures | <revenue>, <volume> and <price>. At every total, <price> is <revenue> ÷ <volume>, never a sum of prices |

"Everything sits in one **cube** (the one place where every number sits), **Sales Planning**, in the new database **<database>**. The data loader **<project>** reads your file in Jedox, so next month's refresh is one click."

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
- "Yes, uploaded - start building" - "I check that Jedox can read your file, then create the database, its six dimensions, the Sales Planning cube and the Integrator project, load your file, and add the rule that shows the real average price at every total."
- "I need help with the upload" - "I walk you through it again, one step at a time."

"Yes, uploaded - start building" approves the build and the data load. "I need help with the upload": write nothing; reply
with the five upload steps again, one short line each, both pictures again (`present_files` with exactly `x2m/upload-guide.png` and `x2m/import-guide.png`, nothing else, in its own call before the question) and
"Most often the file lands in a sub-folder or under a new name: it must sit in Public Files itself, named exactly
**<file name>**.", then the same Upload question. "Something else" (the box adds it): answer in one or two
plain lines, write nothing, then the same Upload question.

When `company` is null, add a second question in the same call, header "Name", "Which company name should the database
carry?", options "<first word of the biggest entity> (Recommended)" and "Type it under Other"; the database becomes
`Sales_<answer without spaces>`. When the database exists already, the model text says so in one line and builds
`<database>_2` (E2).

## If the file is not in Jedox yet

The Upload question again (AskUserQuestion, header "Upload", the same options), its question starting with "I cannot
find "<file name>" in Public Files yet." followed by the same three steps and "Have you uploaded it?". Nothing is
written; on "Yes" repeat only the file check (E4 step 3).

## Progress lines (send each with `mcp__cowork__send_user_message` BEFORE the calls it announces, so the user reads it while Jedox works; plain text when that tool is missing; the stage lines and the *sales* variant of the *While you wait* lines of `references/experience-voice.md` fill every other wait; every line exactly as written, nothing added)

- after E4: "**Step 3 of 4 - Building in your Jedox.** Jedox reads your file, every month and every name. Next month you replace the file and refresh once."
- E5, before the dimension loads: "Building your dimensions... Months add up to quarters and years, products to product lines and groups, and customers to regions and countries, by themselves."
- E5, before the data load: "Loading your data... Every number is stored once, so the numbers in Jedox always agree, whoever opens them."
- E6, before the check reads: the *Step 4 of 4* line of `references/experience-voice.md`.

## Check reads (E6, one message)

1. Rows Sales Planning_measure [<revenue>, <volume>, <price>], columns Version [Actual, Budget], pov Month "All Months",
   Legal Entity "All Legal Entities", Product "All Products", Customer "All Customers".
2. Rows Legal Entity [the 3 entities], columns Month ["2024", "2025", "2026"], pov Version "Actual", measure <revenue>,
   Product "All Products", Customer "All Customers".
3. Cube `#_#_DIMENSION_`: rows `#_DIMENSION_` [Month, Version, Legal Entity, Product, Customer, Sales Planning_measure],
   columns `#_#_DIMENSION__` [Type], pov `#_LANGUAGE` "~". Expected: Time, Version, Business, Business, Business, Measure.

## Closing message (E6)

"✓ **Your <database> model is live, and every total matches your file to the cent.**"

| | Actual | Budget | File = Jedox |
|---|---:|---:|:---:|
| <revenue> | ... | ... | ✓ |
| <volume> | ... | ... | ✓ |
| <price> | ... | ... | ✓ |

(The <price> row compares the average price, <revenue> ÷ <volume>: `expected` holds it, rounded to 2 decimals. The ✓ only where the file and Jedox are equal. A difference is never hidden: E6.)

"✓ <revenue> by legal entity and year matches too." (a small table: entities x the years of `expected.revenue_actual_by_entity_year`)

"**What this means for you**

- ✓ The month-end check that takes days took seconds.
- ✓ Every total comes from the same stored numbers, so it stays right.
- ✓ No reconciliation spreadsheet, ever."

"**One insight:** **<entity>** grew its <revenue> fastest, **<growth>%** from <first full year> to <second full year>." (from `expected.revenue_actual_by_entity_year`, full years only, the entity with the highest growth; one decimal)

"**Built for you:** 6 dimensions · the Sales Planning cube · the data loader **<project>** (one-click refresh)."

"**See your model in Jedox** (about one minute). The picture below is an example.

1. Click **Modeller** (the fourth icon below the Jedox logo, just under the line).
2. Find **<database>** and click the arrow in front of it. **Dimensions** and **Cubes** open.
3. Open **Dimensions**: Version, Month, Legal Entity, Product, Customer and Sales Planning_measure. These are the ways you look at your numbers.
4. Open **Cubes**: **Sales Planning**, where every number from your file now sits.
5. Double-click **Product** to see your products as a tree: groups, product lines and products. Click the arrows to open or close a level.

Nothing needs changing here. Next comes a report your team would use every day."

Then, right after these steps and before the offer of reports, the picture (user decision 2026-12-24): bash `cp "<OUT>/x2m/.pictures/model-guide-sales.png" "<OUT>/x2m/"`, then `present_files` with exactly `x2m/model-guide-sales.png` (the Modeller icon, the database opened, and its dimensions and cube) and nothing else: never the sample file and never the two upload pictures again. In its own call: wait for its result before the offer of reports (its question would hold the picture back until it is answered). No steps for Integrator (user decision 2026-12-18: too technical for
this audience).

Then, in the same message, the offer of reports (build-reports, *After a model is built: offer reports*).
