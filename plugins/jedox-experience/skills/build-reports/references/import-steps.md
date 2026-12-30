# Open the report in Jedox - the steps for someone new to Jedox

The person in the chat may never have used Jedox. Every delivered report (*Build*, step 10) ends with these steps,
**word for word**, in the final message - never inside a question box (it can hide the text above it), never shortened to
one line. Replace `<file>` with the delivered file name (without .wss in step 5). The steps end at step 7, then the line "Open your report in Jedox. When you are ready to go on, just say **next**."; the Next
question follows only on the prospect's next message (`references/experience-next-steps.md`). Screens confirmed by the user on 2026-12-14 (Jedox Cloud);
pictures renumbered 1 to 7 to follow the steps on 2026-12-19.

---

**See your report in Jedox** (about two minutes). The pictures below are examples: the report and file names in them may differ from yours, the clicks are the same.

1. **Download the report.** Click the file card above (**<file>**) and save it to your computer. It usually lands in your **Downloads** folder.
2. **Open Jedox** in your browser and sign in.
3. **Go to the files** (pictures 1 and 2). In the bar on the left, click **Designer** (where your files and reports live): the **second icon below the Jedox logo**. At the top of the page you now see **DESIGNER > Default > Public Files**. If another folder shows there, click the small arrow next to **DESIGNER**, pick **Default**, then open **Public Files**.
4. **Drag the file in** (picture 3). Open your **Downloads** folder, drag **<file>** onto the file list in Jedox and drop it there. The **Import Assistant** window opens: choose **Upload file** and click **Upload** at the bottom. Keep the file name as it is.
5. **Open it** (picture 4). The report now appears in the list as **<file without .wss>**. **Double-click it.** It opens in the **Jedox designer**, the workspace where reports are built and changed, with the menus **File, Design, Page Layout, Display, Help** at the top. The numbers take a few seconds to load the first time.
6. **See it as your users will** (pictures 5 and 6). In the **Design** tab, click **Designer preview**. The design tools disappear and you see the finished report, exactly as a business user will see it. The button stays highlighted while you are in preview; click **Designer preview** again to go back to the designer.
7. **Explore your data with the filters** (picture 7). The boxes at the top of the report (<the report's filters, e.g. Month, Version, Comparison and Legal Entity>) are Jedox **ComboBoxes** (filters that steer the whole page). Click one, pick a value, and every KPI card, chart and table recalculates at once, straight from your model. Try it:
   <one line per filter of the report, from its report.json "filters", in this order and wording:>
   - **Month**: pick a month, a quarter or the whole year.
   - **Version**: switch between Actual and Budget.
   - **Comparison**: choose what the report compares against.
   - **<other dimension filter, e.g. Legal Entity>**: pick **<one real element of it, e.g. the second entity>** and watch every number on the page change to it; pick **<its top element>** to see the whole <group / company> again.
   Then click the small arrow in front of a line in a table to open or close it, from the total down to the detail.

   **Now ask the AI.** <report with KPI cards:> Right-click any KPI card and choose **Data Insights**: Jedox AI explains in plain words what moved and why, on your own numbers. <report without KPI cards:> On the KPI cards of your other reports, right-click and choose **Data Insights**: Jedox AI explains in plain words what moved and why, on your own numbers.

   **Why this matters:** one report answers many questions. Instead of a spreadsheet for every entity, month or version, everyone opens the same page and picks their own view, and the numbers always agree because they all come from one model.

**Already imported an earlier version?** Import it again into the same **Public Files** folder; when Jedox asks, choose to **replace** the existing file.

**Something looks wrong?** (empty cards, an error message, a page that does not load) Send me a screenshot of exactly that - I fix it and send you a new file.

**The pictures** (first report of the conversation only; same message, right after these steps, in this order; only here, after the build - never at the report pick or with the draft, and never with a picture of the model build, user decision 2026-12-24): bash `cp "<this skill's folder>/assets/upload-guide.png" "<this skill's folder>/assets/import-guide.png" "<this skill's folder>/assets/report-in-files.png" "<this skill's folder>/assets/preview-guide.png" "<this skill's folder>/assets/filter-guide.png" "<OUT>/"` (plus `"<this skill's folder>/assets/ai-insights-guide.png"` when the report has KPI cards), then `present_files` with, after the report file:
- `upload-guide.png` - pictures 1 and 2: Designer, then DESIGNER > Default > Public Files;
- `import-guide.png` - picture 3: the Import Assistant with a report file, Upload file, Upload;
- `report-in-files.png` - picture 4: the report in Public Files, double-click it;
- `preview-guide.png` - pictures 5 and 6: Design tab > Designer preview, and the highlighted button in preview;
- `filter-guide.png` - picture 7: a filter open at the top of a report;
- `ai-insights-guide.png` - last, **only when the report has KPI cards**, once per conversation (with a later report when the first had no KPI cards): right-click a KPI > Data Insights (user decision 2026-12-24: shown here, after the build, never while the report is built).

**From the second report on** (user decision 2026-12-24): the prospect has done it once, so send the short form
below in place of steps 1 to 7, with **no pictures** - only the report file. The Data Insights picture is shown once per
conversation, with the first report that has KPI cards.

"**See your report in Jedox**, the same way as before:
1. Download **<file>** from the file card above.
2. In Jedox, click **Designer**, then **Default > Public Files**.
3. Drag **<file>** in, choose **Upload file** and click **Upload**.
4. Double-click **<file without .wss>**, then click **Designer preview** in the **Design** tab.
5. Try the filters at the top: <the report's filters, joined with commas>."

Then the line "Open your report in Jedox. When you are ready to go on, just say **next**." as after the full steps.

---

Why: the Experience prospects are new to Jedox (user, 2026-12-14). A one-line path assumes they know where Designer,
Files, the folder, Import, Preview and Publish are; they do not.
