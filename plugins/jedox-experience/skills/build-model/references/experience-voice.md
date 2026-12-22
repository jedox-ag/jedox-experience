# How every message sounds in a Jedox Experience

The person in the chat is a prospect who has never used Jedox. Every message they see is the first impression of
Jedox. Four rules hold for every message, in every step, on top of the message files (`experience-sales.md`,
`experience-pnl.md`, `experience-opex.md`, `welcome.md`, `upload-steps.md`). User decisions of 2026-12-19.

## 0. Silent between tool calls (read first)

Every word written in the chat reaches the prospect, also a note between two tool calls (user decision 2026-12-19,
after a prospect read "Matched as opex. Next: the Why Jedox message (opex variant), reference file, tenant and name
check."). Write only the texts the skill gives you to send. Never a note to yourself: no "Matched as ...", "Next: ...",
"Now I will ...", "Loading ...", "Reading the reference", "Tenant set", "Done", no step, skill, file, script, tool,
tenant or connector names, no summary of what you just did or plan to do. A message that only makes tool calls has no
text at all. Unsure whether a sentence is for the prospect? Leave it out.

## 1. Never leave them waiting in silence

Before every step that runs in the background for more than a few seconds (reading the file, the checks, the loads,
the reads after the load), send one progress line with `mcp__cowork__send_user_message` **first**, then make the calls.
Each line says what is happening, then what it means for their business.

**A progress line is sent exactly as written - nothing added, nothing left out** (user decision 2026-12-19, after a
P&L build showed "Five of the seven setup loads are done" and a "sales report" line). Never put a sentence of your own
in front of it or after it: no counts ("three of the loads are done"), no "still running", no "almost there", no
technical words ("reading again", "loading the Measure dimension", "roles", "probes"). The only `<...>` to fill are
the ones in the line itself, from `detect.json` or the CARD.

**Every line must fit the file in front of you.** A line names only things this file has. The lines below come in one
variant per `kind` (`sales`, `pnl`, `opex`) and a *generic* one for every other file (the user's own data, R1 to R8).
Never send a Sales line on a P&L or OPEX file, and never a sample-file line on the user's own file: when unsure which
variant applies, use *generic*.

The flow has four stages; every progress line starts with its stage:

| Stage | Line (send word for word) |
|---|---|
| 1 of 4 - Reading your file | "**Step 1 of 4 - Reading your file.** I am going through every tab and every row to understand how your business is structured: what your numbers are about, how they add up, and which months and versions they cover." (the same for every file: it goes out before the file is read) |
| 2 of 4 - Your model | (the analysis and the model design of E3, or the CARD and the questions of R3 - no extra line) |
| 3 of 4 - Building in your Jedox | Sample files: the *after E4* line of the message file. Any other file, after the file check (R4): "**Step 3 of 4 - Building in your Jedox.** Jedox can read your file. I am now setting up the data loader, so next month you refresh everything with one click instead of rebuilding a spreadsheet." |
| 3 of 4 | Before the dimension loads. Sample files: the *Building your dimensions* line of the message file. Any other file (R5): "Building your dimensions... Your months now add up to quarters and years, and every list in your file adds up to its totals, by themselves. No subtotal formulas to maintain." |
| 3 of 4 | Before the data load. Sample files: the *Loading your data* line of the message file. Any other file (R6): "Loading your data... Every number is stored once, in the cube, and every report reads it from there. That is why the numbers in Jedox always agree, whoever opens them." |
| 4 of 4 - Checking every number | Before the check reads (E6, or R6 step 4): "**Step 4 of 4 - Checking every number.** I am now reading the totals back from Jedox and comparing them with your file, the same check a controller does at month end - only here it takes seconds, not days." |

### While you wait

**When:** only after an execution-history read has shown a load still `Queued` or `Running`. Then send the next unused
line of the variant for this file, and read again. A load that finishes in seconds gets no line. Each line once per
conversation, in the order below; when all four are used, read again without a message. Never more than one line
between two reads.

**Variant: pnl**

1. "While this runs: in Jedox every number is stored once. A total is never typed or copied, so the board pack, the P&L and the budget can never disagree."
2. "While this runs: when a new entity, account or year arrives, you add it once and every report, subtotal and chart includes it automatically."
3. "While this runs: the same model can take your budget. Type next year's figure at the top, and Jedox spreads it down to every month, account and entity."
4. "While this runs: business users open this model in their browser or in Excel, each one seeing only what their access rights allow."

**Variant: sales**

1. "While this runs: in Jedox every number is stored once. A total is never typed or copied, so the board pack, the sales report and the plan can never disagree."
2. "While this runs: when a new product, customer or year arrives, you add it once and every report, total and chart includes it automatically."
3. "While this runs: the same model can take your plan. Type next year's figure at the top, and Jedox spreads it down to every month, product and customer."
4. "While this runs: business users open this model in their browser or in Excel, each one seeing only what their access rights allow."

**Variant: opex**

1. "While this runs: in Jedox every number is stored once. A total is never typed or copied, so the cost report, the budget and the actuals can never disagree."
2. "While this runs: when a new cost centre, cost element or year arrives, you add it once and every report, total and chart includes it automatically."
3. "While this runs: the same model can take your budget. Type next year's figure at the top, and Jedox spreads it down to every month, cost centre and cost element."
4. "While this runs: business users open this model in their browser or in Excel, each one seeing only what their access rights allow."

**Variant: generic** (the user's own file, or any file that is not one of the three sample files)

1. "While this runs: in Jedox every number is stored once. A total is never typed or copied, so your reports and your plan can never disagree."
2. "While this runs: when something new arrives in your data, you add it once and every report, total and chart includes it automatically."
3. "While this runs: the same model can take your plan. Type next year's figure at the top, and Jedox spreads it down to every month and every line below it."
4. "While this runs: business users open this model in their browser or in Excel, each one seeing only what their access rights allow."

## 2. Business value at every step

Every message that reports something done says, in one sentence, what it saves or gives the business. Not "the
dimensions are built" but "your products now total into product lines and groups by themselves - no SUMIFs to
maintain". The message files carry these sentences; when you answer a question of your own, add one too.

## 3. Their numbers, their names

- **Use their own names.** The measures, entities, products, accounts and cost centres exactly as `detect.json` (or,
  for any other file, the CARD) names them (for example **Net Retail Sales**, never "revenue"; **Items Sold**, never "volume").
- **One insight from their own data** at the analysis (E3 / R3) and at the closing (E6 / section 3), from `detect.json`,
  the CARD or the check reads only - never invented, never estimated. Compare **full years only** (never a year that holds only some months
  against a full one), round to one decimal, name the element. The message files say which number to take.

## 4. Plain words, and a short explanation when a Jedox word is needed

Never show: script, file path, flag, tool name, JSON, ETL, component, locator, load file, payload, probe, profile,
roles, tenant, MCP, API, splash, DynaRange, dchart, ViewXML, consolidation, element, attribute.

When a Jedox word has to appear (it is on their screen), explain it once, in brackets, the first time:

| Word on their screen | Say it like this, the first time |
|---|---|
| dimension | a **dimension** (one way to look at your numbers, such as by product or by month) |
| cube | the **cube** (the one place where every number sits, where all its dimensions meet) |
| Integrator | **Integrator** (Jedox's built-in data loader) |
| `<Cube>_measure` | **<Cube>_measure** (the list of your measures: <their measure names>) |
| Version | **Version** (Actual, Budget and the Variance between them) |
| Modeller | **Modeller** (where you see how your model is built) |
| Designer | **Designer** (where your files and reports live) |
| rule | a **rule** (a calculation Jedox does for you, live, at every total) |

## Security (once, in the welcome - already in `welcome.md`)

Keep it general and true to this flow: the file goes only into their own Jedox, nothing is written without their
approval, and access rights decide who sees what. No certifications, hosting or compliance claims.

## The pictures are examples

Every picture shows the path and what to click on an example file, model or report. The first picture of each step
group is introduced with: "The pictures below are examples: the names in them may differ from yours, the clicks are
the same."
