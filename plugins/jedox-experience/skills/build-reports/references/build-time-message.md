# While the report is built: what a Jedox canvas report can do

Sent right after the user approves the mockup ("Build it"), **before the first tool call of step 4**, so the user reads
it while the report is built and checked in the background. Approved by the user on 2026-12-18, value lines sharpened
on 2026-12-19: send it exactly as below; only `<report>` changes (the report's title, for example "P&L Overview"). The
Jedox team switches on AI insights and the Planner Agent on every Experience instance (user, 2026-12-18), so the AI
line is always shown.

**How to send it:** `mcp__cowork__send_user_message` (ToolSearch `select:mcp__cowork__send_user_message` if deferred)
with the text between the two lines as `message`; without that tool, plain text at the very start of the message.
In the same message, **only when the report has KPI cards**: bash `cp "<this skill's folder>/assets/ai-insights-guide.png"
"<OUT>/ai-insights-guide.png"`, then `present_files` with `ai-insights-guide.png` (right-click a KPI > Data Insights).
A report without KPI cards (for example Customer and Product Performance) gets no picture, and the AI line reads
"... choose **Data Insights** on the KPI cards of your other reports ..." instead of "(see the picture below)". Then the
build calls.

**Once per conversation in full.** For the second and third report send only the last line ("I am now building your
<report> and checking every number against your model. It takes a minute or two."), no picture.

---

**While I build your report: what a Jedox canvas report can do**

Your report is a **canvas report**: a free-form page where KPI cards, tables, filters and every kind of chart (columns, bars, lines, rings, bridges, heatmaps and combinations) are placed exactly where they serve the reader.

- **Live.** Every number reads straight from your Jedox model. New data shows up immediately: no exports, no copy-paste, no "which version is the latest?".
- **Connected.** Change the month, version or entity at the top, and every card, chart and table follows together. One report replaces a folder of spreadsheets.
- **Explorable.** Open a total to see the lines behind it, or right-click a number and choose **Drill by** to break it down. Questions get answered in the meeting, not after it.
- **AI built in.** Right-click any KPI and choose **Data Insights** to get an instant AI analysis of what moved and why (see the picture below). The Jedox agents go further: ask the **Reporting Agent** a question about your numbers in plain words, or let the **Planner Agent** help you build a budget or forecast.
- **Ready for planning.** The same canvas can become an input screen, where your team types its plan straight into the model, and every total updates as they type.
- **Shared safely.** Publish it once, and business users open it in their browser, each seeing only what their access rights allow.

I am now building your <report> and checking every number against your model. It takes a minute or two.

---
