# The welcome: the first thing the prospect sees

Sent **once per conversation**, in two parts, so nobody waits in silence and the *Why Jedox* text still fits the file
(rewritten 2026-12-19; made file-specific with the user the same day; the technology list added 2026-12-19 in place of the five short bullets; shortened 2026-12-24 to three headings and seven lines, wording locked by the user).

- **Started with "Start my Jedox MCP Experience"** (no file yet; user decision 2026-12-21): Part 1 goes out first,
  then the silent Jedox check and *You are all set*, then the use-case cards; Part 2 goes out right after the prospect
  picks a card, in the variant of that card (Sales `sales`, OPEX `opex`, P&L `pnl`). The order and the texts:
  `references/start-flow.md`. When the file arrives later, neither part is sent again.
- **Started with an attached file** (no start message before): **Part 1 (below)** goes out as the very first call of
  E1 (or R1 for any other file), before any tool call, word for word, the same for every file. Then the *Step 1 of 4*
  line, then the file is read. **Part 2 (*Why Jedox*)** goes out right after the file is read: the first call of E2,
  with the variant that matches `kind` in `detect.json` (`sales`, `pnl`, `opex`). Any other file, or
  `"match": false`: the *generic* variant.
- Never mix two variants, never change the words, never repeat either part in the same conversation.

Send both with `mcp__cowork__send_user_message`. When it is deferred, load it first with ToolSearch
`select:mcp__cowork__send_user_message`, in a call of its own with no text, and wait for the result: a tool loaded in
the same message cannot be called yet. If the send fails, send the same text once more. If it fails again, or the
tool does not exist, write the text as plain text instead.

## Part 1

---

**Welcome to the Jedox Model Building Experience**

In about 15 to 20 minutes, an Excel file becomes a live model in your own Jedox, with every total checked against the file, and a first report on top of it. No coding and no formulas.

**How it works**

1. **Reading your file:** I find out how your business is structured: entities, products or accounts, customers or cost centres, months and versions.
2. **Your model:** I show you what I found and the model I propose. You approve it.
3. **Building in your Jedox:** I create the model live and load your data.
4. **Checking every number:** every total in Jedox is compared with your file, to the cent.

You stay in control throughout: nothing is written to Jedox until you say so.

**Your data stays yours.** Your file goes only into your own Jedox, where you decide who can see what.

---

## Part 2: Why Jedox (one variant, by `kind`)

### Variant: generic (any other file)

---

**Why Jedox**

Most finance teams still plan and report in spreadsheets: one file per entity, totals rebuilt by hand, and days spent reconciling versions that never quite agree. Jedox replaces that with one live model.

**One model, always up to date**

- Every number is stored once, in a **cube** (one place for all your numbers).
- Totals, variances and margins are calculated live. Change one number, and every report is up to date.

**Plan and stay in control**

- Type a figure at any level, and Jedox spreads it down to the detail.
- Drill from any total down to the booking behind it.
- Access rights decide who sees and who may change what.

**Open and connected**

- Load data from Excel, databases and business systems.
- Work in the browser or in Excel, with AI forecasts built from your own history.

*A quick note: this Experience runs in your own Claude account, so it uses some of your Claude plan.*

---

### Variant: pnl

---

**Why Jedox**

Most finance teams still build the P&L in spreadsheets: one file per entity, subtotals rebuilt by hand every month, and days spent reconciling Actual and Budget. Jedox replaces that with one live model.

**One model, always up to date**

- Every number is stored once, in a **cube** (one place for all your numbers).
- Totals, variances and margins are calculated live. Change one number, and every report is up to date.

**Plan and stay in control**

- Type a figure at any level, and Jedox spreads it down to the detail.
- Drill from any total down to the booking behind it.
- Access rights decide who sees and who may change what.

**Open and connected**

- Load data from Excel, databases and business systems.
- Work in the browser or in Excel, with AI forecasts built from your own history.

*A quick note: this Experience runs in your own Claude account, so it uses some of your Claude plan.*

---

### Variant: sales

---

**Why Jedox**

Most sales teams still plan in spreadsheets: one file per region or team, prices and volumes copied between tabs, and a forecast nobody can trace back to the customer. Jedox replaces that with one live model.

**One model, always up to date**

- Every number is stored once, in a **cube** (one place for all your numbers).
- Totals, variances and margins are calculated live. Change one number, and every report is up to date.

**Plan and stay in control**

- Type a figure at any level, and Jedox spreads it down to the detail.
- Drill from any total down to the booking behind it.
- Access rights decide who sees and who may change what.

**Open and connected**

- Load data from Excel, databases and business systems.
- Work in the browser or in Excel, with AI forecasts built from your own history.

*A quick note: this Experience runs in your own Claude account, so it uses some of your Claude plan.*

---

### Variant: opex

---

**Why Jedox**

Most finance teams still manage operating costs in spreadsheets: one file per cost centre, budget and actuals pasted together by hand, and overspends found weeks after they happened. Jedox replaces that with one live model.

**One model, always up to date**

- Every number is stored once, in a **cube** (one place for all your numbers).
- Totals, variances and margins are calculated live. Change one number, and every report is up to date.

**Plan and stay in control**

- Type a figure at any level, and Jedox spreads it down to the detail.
- Drill from any total down to the booking behind it.
- Access rights decide who sees and who may change what.

**Open and connected**

- Load data from Excel, databases and business systems.
- Work in the browser or in Excel, with AI forecasts built from your own history.

*A quick note: this Experience runs in your own Claude account, so it uses some of your Claude plan.*

---

## When Jedox is not connected

Never show connector, tenant or tool words to a prospect. When the Jedox tools are missing (the start check S2, E1 b) /
R1 b), or a tenant call fails), send exactly: "**Jedox is not connected to this chat yet, so I cannot build your
model.** Please ask your Jedox contact to switch your Jedox connection on, then start again. Nothing has been written
anywhere." Then stop. The presenter-facing wording (connector, tenant) is only for the person who set the Experience
up, and only when they ask.
