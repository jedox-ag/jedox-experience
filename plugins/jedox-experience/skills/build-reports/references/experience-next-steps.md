# After a report is delivered: what comes next (Jedox Experience)

User decisions of 2026-12-18, a stronger closing added 2026-12-19; no "Talk to a Jedox expert" option in any question (2026-12-19: how Jedox contacts prospects is not decided - the only contact line is the one in the closing message). The delivery
message (*Build*, step 10, with `references/import-steps.md`) ends after step 7 of the import steps - no publish step,
no "send me a screenshot". Its text ends with, word for word, "Open your report in Jedox. When you are ready to go on, just say **next**." The report file and the
pictures follow, then nothing: no question in the delivery message (user decision 2026-12-24: the question box covered
the report and its steps). **The prospect's next message**, in any words ("next", "ok", "done", "uploaded"), gets one
`AskUserQuestion` (header "Next") that takes the user on; a message that says they want to stop gets the closing
message; a screenshot or a message about a problem gets the fix first.
Nothing waits for a screenshot (this replaces Non-negotiable 21 in a Jedox Experience); a user who sends one anyway
gets a one-line answer, or the fix when something looks wrong.

## The Next question

`<model>` = the sample use case of the database: P&L, Sales or OPEX (never "P&L Planning", "Sales Planning" or "OPEX Planning" in a message: the reports are read-only, user decision 2026-12-21; the file names stay as they are). The other two sample
use cases are the two not equal to `<model>`. Report options use the icon labels and short " · " descriptions of
SKILL.md, *After a model is built* (*The options in the question box*), with the model's own names. **Never a "Talk to a Jedox expert" option** (or any other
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

- **A report:** the same process as the first one - a report template goes straight to the build (no draft, no Build question),
  the build-time message (only its last line now), the delivery with the import steps, the "just say **next**" line and the pictures, then the Next question on the prospect's next message.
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
- **"I am done for now"** (or the user says they want to stop): the closing message below, then the contact
  picture, and nothing else.

## The closing message

**The closing is the last text written in the conversation, and the contact picture ends the turn** (user decisions
2026-12-19 and 2026-12-23): no summary, note or recap before or after it, and no text after the picture. Why: when a
reply ends with plain text, the app moves every picture shown in that reply (upload, Modeller, import, filter, AI
insights) to its end, under the closing. Ending the turn on the picture keeps each earlier picture at its own step,
and only the contact picture shows under the closing.

**The contact picture is required, never skipped**: the closing text says "see the picture below". In this order,
with no text between the calls:

1. bash, one call: `cp "<this skill's folder>/assets/contact-guide.png" "<OUT>/"` and the minutes count below.
2. When deferred, ToolSearch `select:mcp__cowork__send_user_message,mcp__cowork__present_files`, in a call of its own
   with no text; wait for its result before calling either tool.
3. `send_user_message` with the closing text, filled as below. If the send fails, send it once more.
4. `present_files` with exactly one file, `<OUT>/contact-guide.png` (step 1: the Explore Jedox icon at the bottom
   left; step 2: Talk to Jedox), and nothing else: never the sample file, a report, a draft or any earlier picture
   (user decision 2026-12-24, after a closing showed every picture of the Experience). This is the last call. If it
   fails, call it once more. Then end the turn with no text.

**After `present_files` the reply is complete: write nothing more** - not one word, not "Thank you for trying Jedox",
not "Enjoy", not "Your closing summary and the contact picture are above", not a sign-off, a summary or a note. Any text after the picture, even one short line, makes the app move
every picture of the whole Experience under the closing (seen in a test on 2026-12-24). The closing text sent in
step 3 is the goodbye.

If the copy in step 1 fails, send the closing text without the words "(see the picture below)" and skip step 4. If
`send_user_message` fails twice or does not exist: `present_files` first, then the closing text as the plain text of
the final reply.

Fill it from this conversation: the **model-building minutes** of each database (user decision 2026-12-24: from reading the file to the
live, checked model, not the reports), bash `cat <OUT>/x2m/.minutes_*` run before the reply (each file is named after
its database); leave the "in **<minutes> minutes**" words out when no file is there, every database built with
the size of its file (rows and its main counts from `x2m/detect.json` of that build, for example "16,146 rows, 3 legal
entities, 48 customers and 15 products"; left out when not known), and every report delivered.

---

**You have just seen the starting point of Jedox.**

✓ From an Excel file to a live model in your own Jedox in **<minutes> minutes**.
(several models: "✓ From your Excel files to <n> live models in your own Jedox." and each model's minutes in its row)

| What you built | |
|---|---|
| ✓ **Model** | <database> · <its size, the parts joined with " · "> · [several models: built in <minutes> minutes ·] every total matches your file to the cent |
| ✓ **Reports** | <report 1> · <report 2> ... · every number live from your model |

(one Model row per database; no report built: leave the Reports row out)

Normally this takes a spreadsheet per entity, totals rebuilt by hand and days of reconciling. Here it took minutes, and it stays right as your data changes.

**This was only one small part of Jedox.** On the same models you can:

- 🔮 **Plan and forecast:** budgets, rolling forecasts and what-if scenarios, typed straight into screens like your reports.
- 💠 **Connect your whole business:** sales, P&L, costs, workforce and cash in one model.
- 🧠 **Work with AI:** Data Insights, the Reporting Agent and the Planner Agent.
- 🔄 **Automate your data:** load from your ERP, CRM or data warehouse on a schedule.
- 👥 **Work the way your team does:** in the browser or in Excel, each person seeing only what they are allowed to.

Your models and reports stay in your Jedox, so you can come back to them at any time.

**Want to see Jedox with your own data? We would be glad to show you.**

- Fill in the **[contact form](https://share.hsforms.com/1eF6_whWOTZeny2TaQTeBgA7v2o)**, or
- In Jedox, click **Explore Jedox** (bottom left), then **Talk to Jedox** (see the picture below).

---
