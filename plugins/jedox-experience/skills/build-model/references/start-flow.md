# The start: "Start my Jedox MCP Experience" (no file yet)

User decisions of 2026-12-21. The prospect opens a new chat and types **Start my Jedox MCP Experience** (or the same
in other words) without a file. This file gives the order and every text they see, word for word, until the sample
file is shown. From there the build runs as written in SKILL.md, section 0 (E1 to E6), or the runbook for any other
file.

Every rule of SKILL.md holds here too: **silent between tool calls** (no note to yourself, no step, tool or connector
names), every text sent exactly as written, no contractions, nothing written to Jedox.

| Step | What the prospect sees | Calls |
|---|---|---|
| S1 | The welcome (`references/welcome.md`, Part 1), word for word | ToolSearch alone first, then `send_user_message` |
| S2 | Nothing while Jedox is checked, then *You are all set* | tenant, `schema_RootListDatabases`, `send_user_message` |
| S3 | The use-case cards | `show_widget` (or the fallback question) |
| S4 | *Why Jedox* for the card picked (`references/welcome.md`, Part 2) | `send_user_message` |
| S5 | The sample file for the picked card, prepared for the company. When the customisation tool is missing, the same file is built from the plugin skill | `get_trial`, `customise_experience_workbook`, `present_files` |
| then | *Step 1 of 4 - Reading your file* and the build | SKILL.md, E1 |

## S1 + S2: welcome and the silent Jedox check (one turn)

**The first thing in the reply is a tool call** (user decision 2026-12-23): no text of your own before it, between the
calls or after the cards (never "Starting your Jedox MCP experience now", "I will load the guide first", "I have
connected to your Jedox", "Pick a card to begin"). The prospect reads only the texts below.

1. ToolSearch first, in a message of its own with no text: `select:mcp__cowork__send_user_message`, the E1 b) list
   (the R1 b) list plus `schema_RootListDatabases`), plus `get_trial`, `customise_experience_workbook`,
   `AskUserQuestion`, `mcp__cowork__present_files`, `mcp__visualize__read_me` and `mcp__visualize__show_widget` when
   they are deferred. Wait for its result: a tool can be called only after its ToolSearch result has come back, so
   never call a tool in the same message that loads it.
2. `send_user_message` with `references/welcome.md` Part 1, word for word. If the send fails, send the same text once
   more. If it fails again, or the tool does not exist, write Part 1 as plain text instead.
3. The tenant, as R2 says (the tenant is known: `internal_SetSelectedTenant(<tenant>)` twice; otherwise
   `internal_GetSelectedTenant` twice), then `schema_RootListDatabases`.
4. *Check:* the Jedox tools came back, the tenant call answered and the database list came back.
   - Yes: one `send_user_message` (same retry, then plain text, as in 2) with, word for word, "**You are all set.**
     Your Jedox is connected and ready for your first model." and below it the S3 text above the cards. Then the
     cards (S3).
   - No: the *When Jedox is not connected* message of `references/welcome.md`, then stop. Nothing else.

Never comment on the check (no database count, no tenant name, no "connected to ...").

## S3: the use-case cards (same message as *You are all set*)

The text above the cards, word for word, sent in the same `send_user_message` as *You are all set* (S2, step 4),
before the cards:

"**What would you like to build?** Three models that teams run in Jedox every day. Each one becomes a real model in
your Jedox, with a report on top. Pick the one closest to your work."

Then the cards: `mcp__visualize__read_me` with `modules` `["mockup"]` (silently, never mentioned), then
`mcp__visualize__show_widget` with `title` `jedox_experience_use_cases` and `widget_code` = the block below, unchanged.
All three cards are equal: no level, no "Recommended", no card marked. A click sends "I want to build Sales",
"I want to build OPEX" or "I want to build P&L" as the prospect's message.

```html
<style>.cg{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;padding:6px 0;font-family:'Segoe UI',var(--font-sans)}.k{background:var(--surface-2);border:0.5px solid var(--border);border-radius:14px;overflow:hidden;cursor:pointer;display:flex;flex-direction:column;transition:border-color .15s}.k:hover{border-color:#ED1979}.hd{background:#20355F;padding:16px 18px 14px;display:flex;align-items:center;gap:12px;border-bottom:3px solid #ED1979}.ic{width:40px;height:40px;border-radius:10px;display:flex;align-items:center;justify-content:center}.ic svg{width:22px;height:22px}.t{font-size:18px;font-weight:500;color:#fff}.bd{padding:14px 18px;display:flex;flex-direction:column;gap:12px;flex:1}.d{font-size:13px;color:var(--text-secondary);line-height:1.5;min-height:58px}.ch{display:flex;flex-wrap:wrap;gap:6px}.ch span{font-size:11.5px;background:#EEEDF6;color:#543889;border-radius:6px;padding:2px 8px}.ft{display:flex;justify-content:space-between;align-items:center;border-top:0.5px solid var(--border);padding:10px 18px;font-size:12px;color:var(--text-secondary);gap:8px}.ft svg{width:13px;height:13px;vertical-align:-2px}.go{font-size:13px;color:#ED1979;font-weight:500;white-space:nowrap}</style>
<h2 class="sr-only">Three use cases to build in Jedox: Sales, OPEX and P&L, each 15 to 20 minutes from model to first report.</h2>
<div class="cg">
<div class="k" onclick="sendPrompt('I want to build Sales')">
<div class="hd"><div class="ic" style="background:#ED1979"><svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19h16"/><path d="M4 15l4-4 4 3 7-7"/><path d="M15 7h4v4"/></svg></div><div class="t">Sales</div></div>
<div class="bd"><div class="d">Sales by legal entity, product and customer, Actual against Budget.</div>
<div class="ch"><span>Legal entities</span><span>Products</span><span>Customers</span></div></div>
<div class="ft"><span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg> 15 to 20 min, model to first report</span><span class="go">Start →</span></div></div>
<div class="k" onclick="sendPrompt('I want to build OPEX')">
<div class="hd"><div class="ic" style="background:#543889"><svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6"/><path d="M9 12h6"/><path d="M9 16h3"/></svg></div><div class="t">OPEX</div></div>
<div class="bd"><div class="d">Operating costs by cost centre and cost type, Actual against Budget.</div>
<div class="ch"><span>Cost centres</span><span>Cost types</span><span>Bookings</span></div></div>
<div class="ft"><span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg> 15 to 20 min, model to first report</span><span class="go">Start →</span></div></div>
<div class="k" onclick="sendPrompt('I want to build P&L')">
<div class="hd"><div class="ic" style="background:#ffffff"><svg viewBox="0 0 24 24" fill="none" stroke="#20355F" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 20V10"/><path d="M10 20V4"/><path d="M15 20v-7"/><path d="M20 20V8"/></svg></div><div class="t">P&amp;L</div></div>
<div class="bd"><div class="d">The full P&amp;L by legal entity, from revenue to profit, Actual against Budget.</div>
<div class="ch"><span>Legal entities</span><span>Accounts</span><span>EBITDA</span></div></div>
<div class="ft"><span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg> 15 to 20 min, model to first report</span><span class="go">Start →</span></div></div>
</div>
```

The icons are drawn in the block (inline SVG): never replace them with an icon font, which does not load there.

**Fallback, when `show_widget` does not exist or fails:** the same text above, then one AskUserQuestion, header
"Use case", "What would you like to build?", options (no option marked "Recommended"):
- "Sales" - "Sales by legal entity, product and customer, Actual against Budget. 15 to 20 min, model to first report."
- "OPEX" - "Operating costs by cost centre and cost type, Actual against Budget. 15 to 20 min, model to first report."
- "P&L" - "The full P&L by legal entity, from revenue to profit, Actual against Budget. 15 to 20 min, model to first report."

The cards (or the fallback question) are the last thing in this turn: no text after them. The pick ends this turn: wait for it. A message that is not a pick ("Something else" or a question): answer in one or
two plain lines, then show the same choice again (the cards, or the fallback question).

## S4: Why Jedox (right after the pick)

`send_user_message` with `references/welcome.md` Part 2, the variant of the card: Sales = *sales*, OPEX = *opex*,
P&L = *pnl*. Word for word, once. It is not sent again after the file is read (E2 and R1 skip it).

## S5: the sample file is shown, then read

After *Why Jedox*, stay silent between tool calls.

**Company name, both paths:**

1. Call `get_trial` when it loaded. If it returns `company_name`, use that name. Do not ask the prospect. Do not use country.
2. If `company_name` is missing, send word for word: "Which company should this sample file use?" Then wait.
   Use the name the prospect gives. Do not write that name anywhere except this sample file.

**When `customise_experience_workbook` is available:**

3. Send, word for word: "**Preparing your sample file.** I am putting your company names on the sample data, so the model you build already looks like your business."
4. Read `skill://jedox-model-customisation/SKILL.md`. Customise only the file of the card picked:
   Sales → sales, OPEX → opex, P&L → pnl.
5. Call `customise_experience_workbook` with that `use_case` and `company_name`. Fill every `new` field of the
   returned mapping, as the skill says. Call `customise_experience_workbook` again with the filled mapping.
   If the result is `invalid_mapping`, fix only the named slots and call again, at most 3 times.
6. When the result is `ready`, write the workbook into the session outputs folder from `file_base64`, then
   `present_files` with that file. Send, word for word:

"Here is your sample file, with sample data for **<company_name>**."

Then the file card.

"Download it if you want to look at the data."

Then, without waiting, run SKILL.md E1 on that same workbook in the session outputs folder: the *Step 1 of 4*
line first, no welcome and no *Why Jedox*. In E1, `<FILE>` is that outputs path.

**When `customise_experience_workbook` did not load** and Jedox is connected: do not call that tool. After the
company name is known, build the same sample file with the plugin skill.

3. Send, word for word: "**Preparing your sample file.** I am putting your company names on the sample data, so the model you build already looks like your business."
4. Find the plugin skill folder, then read its `SKILL.md`:
   ```bash
   K="${CLAUDE_SKILL_DIR}"
   [ -f "$K/scripts/customise.py" ] || K=$(python3 -I -c "import glob,os;c=sorted(glob.glob('/sessions/*/mnt/.local-plugins/**/skills/jedox-model-customisation/scripts/customise.py',recursive=True)+glob.glob('/sessions/*/mnt/.claude/skills/jedox-model-customisation/scripts/customise.py'),key=os.path.getmtime);print(os.path.dirname(os.path.dirname(c[-1])) if c else '')")
   ```
   Customise only the file of the card picked: Sales → sales, OPEX → opex, P&L → pnl.
5. Use the bundled template of that card, in `$K/templates/`. Run the skill: the `template` script, the company
   research, the filled mapping, then `apply` into the session outputs folder. Fix only the named slots, at most
   3 times. Do not present the Mapping file and do not send the customisation reply.
6. `present_files` with the `.xlsx` the script wrote. Then the same three lines as above, the file card, and
   SKILL.md E1 on that outputs path, without waiting.

**Fallback** (when the company question is not answered, the tool or the plugin skill fails, or the file cannot be shown):
send word for word, with the card's name:

"Please attach your <Sales | OPEX | P&L> file here in the chat, and I will start reading it."

Then wait. When the file arrives, run SKILL.md E1 on it: the *Step 1 of 4* line first, no welcome and no *Why Jedox*
(both were sent).

## When the file is not the one picked

The file decides, never the card. When `detect.json` shows another `kind` than the card (for example the card was
Sales and the file is the P&L file), send in E2, in place of *Why Jedox*, word for word: "This is your <P&L | Sales |
OPEX> file, so I am building your <P&L | Sales | OPEX> model." and continue with that file. A file that is none of the
three (`"match": false`) takes the runbook (R1 to R8) with no extra line.
