# After a report is delivered: what comes next (Jedox Experience)

User decisions of 2026-12-18, a stronger closing added 2026-12-19; no "Talk to a Jedox expert" option in any question (2026-12-19: how Jedox contacts prospects is not decided - the only contact line is the one in the closing message). The delivery
message (*Build*, step 10, with `references/import-steps.md`) ends after step 7 of the import steps - no publish step,
no "send me a screenshot". Right after it, in the same message, one `AskUserQuestion` (header "Next") takes the user on.
Nothing waits for a screenshot (this replaces Non-negotiable 21 in a Jedox Experience); a user who sends one anyway
gets a one-line answer, or the fix when something looks wrong.

## The Next question

`<model>` = the sample use case of the database: P&L, Sales or OPEX (never "P&L Planning", "Sales Planning" or "OPEX Planning" in a message: the reports are read-only, user decision 2026-12-21; the file names stay as they are). The other two sample
use cases are the two not equal to `<model>`. Report options use the template names and one-line descriptions of
SKILL.md, *After a model is built*, with the model's own names. **Never a "Talk to a Jedox expert" option** (or any other
contact option) in a Next question: contact with Jedox is only the one line in the closing message.

**After the first report:** "Which report should I build next?", options = the two reports not built yet, and
- "I am done for now" - "I sum up what you built and what Jedox can do next."

**After the second report:** "What would you like to do next?", options:
- "<the last report>" - its one line.
- "Try another sample file" - "Build a <other 1> or <other 2> model from the other sample files, the same way."
- "Build with my own data" - "Attach an Excel file of your own and I build a model from it."
- "I am done for now" - "I sum up what you built and what Jedox can do next."

**After the third report:** "What would you like to do next?", options "Try another sample file", "Build with my own
data", and
- "I am done for now" - "I sum up what you built and what Jedox can do next."

A user who says in any words that they want to stop (under "Something else" or in a message) gets the closing message.

A sample file whose model was already built in this conversation is left out of "Try another sample file"; when both
are built, that option is left out. On a model built from the user's own file: after each report, "Which report should
I build next?" with the reports not built yet of the ones proposed, plus "Build with my own data" ("Attach another
Excel file") and "I am done for now" - never the sample files' templates.

"Something else" (the question box adds it): answer in one or two plain lines, then the same Next question.

## The answers

- **A report:** the same process as the first one - the picture of the report and the Build question (*Build*, step 3),
  the build-time message (only its last line now), the delivery with the import steps and pictures, the Next question.
- **"Try another sample file":** when only one sample file is left, go straight on with it; otherwise one
  AskUserQuestion (header "Sample file") with the files left. Then reply, with nothing else: "Great choice. Please attach
  the **<file name>** file (P&L: **PnL Planning 2024-2026**, Sales: **Sales Planning 2024-2026**, OPEX: **OPEX Planning
  2025-2026**) from the email you received from Jedox to this chat, and send it. I take it from there." When the file
  arrives, `build-model` starts at section 0 (no welcome: it was shown once). S5 of
  `build-model` (`references/start-flow.md`) brings this file the same way, and this reply is its fallback.
- **"Build with my own data":** reply: "Please attach your Excel file to this chat and send it. A file with one table
  per tab works best: one row per record, with columns such as month, version, entity, account or product, and the
  values. I read it, show you what I find and propose the model before anything is built." When the file arrives,
  `build-model` runs on it with its full abilities (the runbook, section 2): the card and the one question round, the
  upload steps with their pictures, the build and the check against the file, then *See your model in Jedox* (Modeller,
  the database, Dimensions, Cubes, with `x2m/model-guide.png`), then the offer of two or three reports that fit the
  model (SKILL.md, *After a model is built*, item 3) - each built with the same mockup, Build question, build-time
  message and delivery with the import steps and their pictures.
- **"I am done for now"** (or the user says they want to stop): the closing message below, and nothing else.

## The closing message

**The closing is the last thing written in the conversation** (user decision 2026-12-19): write it as the plain text
of your final reply - not with `send_user_message` - with no tool call after it and no summary, note or recap before
or after it.

Fill it from this conversation: the minutes since the start (bash `echo $(( ($(date +%s) - $(cat <OUT>/x2m/.start)) / 60 ))`,
run before the reply; leave the "In <minutes> minutes" words out when the file is missing), every database built with
the size of its file (rows and its main counts from `x2m/detect.json` of that build, for example "16,146 rows, 3 legal
entities, 48 customers and 15 products"; left out when not known), and every report delivered.

---

**You have just seen the starting point of Jedox.**

In <minutes> minutes you went from an Excel file to a live model in your own Jedox:

- **<n> model(s):** <database 1> (<its size>)[, <database 2> (<its size>) ...], every total checked against its file to the cent.
- **<n> report(s):** <report 1>[, <report 2> ...], every number read live from your model.

Normally this means a spreadsheet per entity, totals rebuilt by hand and days of reconciling before anyone trusts the numbers. Here it took minutes, and it stays right as your data changes.

**And this was only one small part of Jedox:** one model and read-only reports. On the same models, Jedox lets you:

- **Plan and forecast:** budgets, rolling forecasts and what-if scenarios, typed straight into input screens built like your reports, with every total updating as you type.
- **Connect your whole business:** link sales, profit and loss, costs, workforce and cash in one model, so a change in one shows up everywhere.
- **Work with AI:** Data Insights explains what moved and why; the Reporting Agent answers questions in plain words; the Planner Agent helps build a budget or forecast.
- **Automate your data:** load from your ERP, CRM or data warehouse on a schedule, not only from Excel.
- **Work the way your team does:** in the browser or in Excel, each person seeing only what their access rights allow.

Your models and reports stay in your Jedox, so you can come back to them at any time.

**To see what Jedox can do with your own data, get in touch with Jedox. We would be glad to show you.**

---
