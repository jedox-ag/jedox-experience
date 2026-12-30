# Put a file into Jedox - the steps for someone new to Jedox

Every flow of build-model that needs a file in Jedox (the Experience P&L, OPEX and Sales files, the load file of any
other workbook, a re-upload) shows these steps **word for word** - in the message AND inside the Upload / Approve
question, because the question box can hide the text above it. Never shorten them to one line ("upload to Files >
Default > Public Files"). Replace `<file>` with the exact file name. Shortened to five steps with the user 2026-12-24. Screens confirmed by the user 2026-12-14 (Jedox Cloud).

---

**Next: put your file into Jedox.** The pictures below are examples. The names may differ, but the clicks are the same.

<Experience file: the five steps 1 to 5 below, step 1 as "1. Download **<file>** from this chat, then [open your Jedox trial](<trial link>)." (the message files say where the link comes from). | Load file: the line "0. Click the file card above (**<file>**) and save it to your computer (usually your **Downloads** folder). Do not open or re-save it in Excel." first, then the five steps.>

1. Open Jedox and sign in.
2. In the left bar, click **Designer** (the second icon below the Jedox logo), then **Default > Public Files**. If another folder shows, click the arrow next to **DESIGNER** and pick **Default**.
3. Click **Import > Upload file** and pick **<file>**.
4. Leave **Convert to Jedox WSS file** unticked and do **not** choose **Create database**.
5. ✓ Check that **<file>** is now in **Public Files**. Then answer the question below.

**The pictures** (in the same message, right after these steps and before the question; user decision 2026-12-24): first bash `cp "<OUT>/x2m/.pictures/upload-guide.png" "<OUT>/x2m/.pictures/import-guide.png" "<OUT>/x2m/"`, then `present_files` with `x2m/upload-guide.png` (picture 1: the Designer icon and the path DESIGNER > Default > Public Files) and `x2m/import-guide.png` (picture 2: the Import window - Upload file, Convert to Jedox WSS file unticked, not Create database), and no file of an earlier step (the load file goes in the same call only in the runbook, R3). **Its own call, before the question:** `present_files` alone in a message of its own (no other tool call beside it); wait for its result, and only then send the Upload question in a new call. Calls in the same message show the pictures only after the question is answered (seen 2026-12-24). The question box cannot show a picture, so the question keeps the words "the second icon below the Jedox logo".

---

**Inside the question box** (short form, same steps): "Before I can build, <file> must be in Jedox. 1) <Have it ready: the
file you see here in the chat | click the file card above and save it>. 2) Open Jedox; in the left bar click Designer (the second icon below the Jedox logo), then Default > Public Files. 3) Click Import, choose Upload file, pick <file>. 4) Leave "Convert to Jedox WSS file" unticked,
do not choose "Create database", keep the name. Have you uploaded it?"

Why: the Experience prospects are new to Jedox (user, 2026-12-14); the same holds for every use case.
