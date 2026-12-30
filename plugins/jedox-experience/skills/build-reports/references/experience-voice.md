# How every message sounds in a Jedox Experience (reports)

The same four rules as build-model's `references/experience-voice.md` (keep the two files in step), for the report
part of the flow. User decisions of 2026-12-19.

## 0. Silent between tool calls (read first)

Every word written in the chat reaches the prospect, also a note between two tool calls (user decision 2026-12-19,
after a prospect read "Matched as opex. Next: the Why Jedox message (opex variant), reference file, tenant and name
check."). Write only the texts the skill gives you to send. Never a note to yourself: no "Matched as ...", "Next: ...",
"Now I will ...", "Loading ...", "Reading the reference", "Tenant set", "Done", no step, skill, file, script, tool,
tenant or connector names, no summary of what you just did or plan to do. A message that only makes tool calls has no
text at all. Unsure whether a sentence is for the prospect? Leave it out.

## 1. Never leave them waiting in silence

Before every step that runs in the background, send its line with `mcp__cowork__send_user_message` **first**, then make
the calls. Never write a status line of your own with technical words ("reading what your model holds", "adding the
measure and version roles", "ranking your customers", "running the probes", "still running").

**Each line is sent exactly as written - nothing added, nothing left out** (user decision 2026-12-19): no counts, no
"still running", no sentence of your own before or after it. A line names only what this report has: the ranking line
only for a report that ranks customers or products, never on a P&L or OPEX report, and never a sample model's names on
a model built from the user's own file.

| When | Line (send word for word, `<report>` = the report's title) |
|---|---|
| Before the reads of the model (Build, step 2) | "I am reading your model to see which numbers, versions and years hold data, so your report only shows what is really there." |
| Before a live ranking read (a template with top customers or products) | "I am finding your largest accounts straight from the model, so the report opens on the customers that matter most to you." |
| Before the mockup is drawn (not for a report template: it has no draft) | "I am laying out your <report> on the Jedox design grid, so every card lines up and nothing is cut off." |
| After "Build it", or the pick of a report template | `references/build-time-message.md` (in full the first time, then its last line) |
| Before the checks (Build, step 7) | "Your <report> is built. I am now testing every number on it against your model, in three different filter selections, before you see it." |
| A second round of checks | "Nearly there: I am reading the last numbers back from your model." |

## 2. Business value at every step

Each message says what the report gives the business and who uses it: "the sales director sees in one page who buys
the most and who is behind plan", not "the report has two charts and a table".

## 3. Their numbers, their names

- The measures, entities, products, customers, accounts and cost centres exactly as the model names them (**Net Retail
  Sales**, **Items Sold**, never "revenue" or "volume").
- One insight from their own numbers at the delivery, read through the report's own formulas (`WORK/check/ft/values.json`)
  or the ranking read - never invented. Name the version and year (Non-negotiable 39).

## 4. Plain words, a short explanation when a Jedox word is needed

On their screen they meet a few Jedox words; explain each once, in brackets, the first time: **Designer** (where your
files and reports live), **Designer preview** (the report exactly as your users see it), **ComboBox** (the filter boxes
at the top of a report), **canvas report** (a free-form page of cards, charts and tables, all live), **Data Insights**
(Jedox's AI explanation of a number).

## The pictures are examples

Every picture shows the path and what to click on an example report. Introduce the pictures with: "The pictures below
are examples: the report and file names in them may differ from yours, the clicks are the same."
