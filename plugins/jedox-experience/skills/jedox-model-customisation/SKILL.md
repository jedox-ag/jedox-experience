---
name: jedox-model-customisation
description: Customise the demo workbooks "Sales Planning 2024-2026.xlsx", "PnL Planning 2024-2026.xlsx" and "OPEX Planning 2025-2026.xlsx" for a named company by renaming legal entities, customers (real ones where possible), customer geography, products, measures, P&L accounts, cost centres, cost elements and booking texts, with the structure and every number unchanged. Use when the user says "customise the Sales Planning file for <Company>", "customise the P&L file for <Company>", "customise the OPEX file for <Company>", "customise the demo files for <Company>" or uploads one of these workbooks with a company name. Not for renaming elements in a live Jedox database (jl-full-customisation, jedoxlive-customisation-for-cloudteam) and not for building the model (jedox-model-building:model-building).
---

# Model customisation — Sales, P&L and OPEX demo files

Turns the three demo workbooks into company-specific copies. **Only names change.** Rows, headers, codes,
trees, weights, versions, months and every value stay exactly as they are, so each output still builds with
`jedox-model-building:model-building`. Bundled scripts do all the replacing and checking. This chat only
researches and writes the new names into JSON files.

**No review step.** The files are written right away. No Jedox calls. Target: done in about 6 tool rounds.

## Which file

| Request | Files |
|---|---|
| Names the Sales file only | Sales |
| Names the P&L file only | P&L |
| Names the OPEX file only | OPEX |
| Names several, or "the demo files" / "all files" | those named, or all three |
| Names none | **Ask once** (AskUserQuestion, multiSelect: Sales · P&L · OPEX), nothing else |

**Sales and P&L share the same 3 legal entities.** The script checks this by size rank: the biggest Sales entity
(most rows) is the biggest P&L entity (highest Actual value). The OPEX file has no legal entity; with other files
its cost centres follow the same markets and its cost lines the same industry.

## What changes and what does not

**Sales file** (1 sheet, 16,146 rows, 19 tagged headers):

| Part | Count | Changes | Stays |
|---|---|---|---|
| Measures | 3 | names, in role order: revenue, volume, price | values; Revenue = Volume × Price |
| Legal Entity | 3 | the company's real subsidiaries | — |
| Customer root | 1 | the company's market area (e.g. `Western Europe`, `North America`) | — |
| Countries | 3 | the company's 3 biggest markets, as ISO-2 codes (`NL`, `US`) | the number of regions and customers under each |
| Regions | 15 | real regions or states inside the new country | the parent country |
| Customers | 48 | real customers, distributors or partners of the company | each customer's region slot |
| Customer ID | 48 | made unique by the script (source ID 514 is shared) | all other IDs |
| Product group / subgroup | 2 / 5 | element name (`Product group 1` → `Beer`) and NameEN, both the same new name | IDs |
| Products | 15 | element name (`Product 01` → real product), NameEN (same name) and the SKU ID | — |

**P&L file** (sheets `PnL Data` 3,312 rows, `Account Structure` 23 rows, `Legal Entity` 3 rows):

| Part | Count | Changes | Stays |
|---|---|---|---|
| Legal Entity | 3 | Name and Country (same names as the Sales file when both run) | codes `LE01`–`LE03` |
| Posting accounts | 16 | Name in the company's wording (`Product Sales` → `Beer Sales`) | codes `1100`…`8000`, Parent, Weight, Account Type |
| Subtotals | 7 | — | Revenue, Cost of Sales, Gross Profit, Operating Expenses, EBITDA, EBIT, Profit before Tax |
| PnL Data | 3,312 | — | the whole sheet |

**OPEX file** (1 sheet `Source Export`, 6,846 bookings, 13 tagged headers, drill columns):

| Part | Count | Changes | Stays |
|---|---|---|---|
| Cost centre groups | 4 | element name (`Trading` → `Commercial`) | — |
| Cost centres | 13 | name (`Name_en`), fitting its group: markets, plants, services, functions | codes `1100`…`9400` |
| Cost element subgroups | 7 | element name (`Material expenses` → `Brewing Materials`) | — |
| Cost elements | 25 | name (`Name_en`) in the company's wording | codes `40100`…`40730` |
| Cost element totals | 2 | — | `Personnel Total`, `Admin. Total` |
| Booking texts, Actual | 48 phrases | the phrase, fitting the industry (`Aluminium sheet order` → `Malted barley delivery`) | the month in each text |
| Booking texts, Budget | all | rebuilt by the script as `Budget <Mon YYYY> <new cost element name>` | — |
| Booking Reference, User, Month, Version, Value | all | — | unchanged |

## The run

`${CLAUDE_SKILL_DIR}` is the folder containing this skill's scripts. When this skill is loaded from the plugin, the scripts and the templates are already in that folder. When using the MCP resource, read the selected scripts from `skill://jedox-model-customisation/scripts/<filename>` and save them in a writable local skill folder before running them. Run the selected scripts with `python3 -I` in an environment that has `openpyxl`. Use a separate working directory for each request. Write outputs into the session's outputs folder.

1. **Company and files:** take the company name from the request and pick the files from *Which file*. A missing
   company name and an unclear file choice go into one question.
2. **Source:** use an uploaded workbook with the same layout. Otherwise use the bundled templates in this skill and preserve their filenames:
   - Sales: `${CLAUDE_SKILL_DIR}/templates/Sales Planning 2024-2026.xlsx`
   - P&L: `${CLAUDE_SKILL_DIR}/templates/PnL Planning 2024-2026.xlsx`
   - OPEX: `${CLAUDE_SKILL_DIR}/templates/OPEX Planning 2025-2026.xlsx`

   If a bundled file is missing, download only the selected templates to a writable session directory and preserve their filenames:
   - Sales: https://raw.githubusercontent.com/martadragomir/jedox-experience-templates/main/Sales%20Planning%202024-2026.xlsx
   - P&L: https://raw.githubusercontent.com/martadragomir/jedox-experience-templates/main/PnL%20Planning%202024-2026.xlsx
   - OPEX: https://raw.githubusercontent.com/martadragomir/jedox-experience-templates/main/OPEX%20Planning%202025-2026.xlsx

   If the selected file cannot be found or downloaded, ask the user to upload it. Build the skeletons in one bash call:
   - `python3 -I "${CLAUDE_SKILL_DIR}/scripts/customise.py" template "<sales source>" "<work>/sales.json"`
   - `python3 -I "${CLAUDE_SKILL_DIR}/scripts/pnl_customise.py" template "<pnl source>" "<work>/pnl.json"`
   - `python3 -I "${CLAUDE_SKILL_DIR}/scripts/opex_customise.py" template "<opex source>" "<work>/opex.json"`

   Run only the lines of the chosen files. 
   Then read the JSON files. They list every slot with its context. Sales: rows per entity, customers and regions
   per country (biggest first), the region of each customer, the subgroup of each product. P&L: entities by size,
   and each account's parent, type and share of revenue. OPEX: the cost centres per group with rows, each cost element with its subgroup and its booking phrases. Report the actual error. Ask for a replacement only if the workbook does not match the template.
3. **Research the selected scenarios.** Use company reports and official sources first. Start with the relevant searches in parallel:
   - **Sales:** product portfolio and measures, main markets and customer channels.
   - **P&L:** financial statements, segment disclosures and legal entities where needed.
   - **OPEX:** operating sites and functions, and industry-specific cost categories.
   - **Sales + P&L:** research legal entities once and reuse the names by rank.
   Reuse evidence across scenarios. Search again only for material gaps in the mapping and disclose industry-typical names in the reply.
4. **Fill the JSON files in one Write call each.** Fill every `new*` field and keep the order and the count. The rules:
   - **Legal entities:** rank 1 (biggest) is the company's main operating entity. Use the full legal form
     (`B.V.`, `GmbH`, `Inc.`). With both files, use the **same 3 names in the same rank order**. P&L
     `new_country` is the entity's full country name (`Netherlands`). A company with fewer than 3 entities gets
     realistic regional entity names.
   - **Measures (Sales):** use the company's own words, in role order (revenue, volume, price). Examples:
     `Net Revenue · Hectolitres · Price per Hectolitre`, `Room Revenue · Room Nights · Average Daily Rate`.
   - **Geography (Sales):** the country with the most customers is the company's biggest market. Each region
     really lies in its new country. A slot that is a channel (`Franchise`, 14 customers) may become a channel
     name such as `Key Accounts`. Countries and regions may keep their old names when the company really sells there.
   - **Customers (Sales):** use real names where possible: retailers, distributors, airlines, hospitals, whatever
     the industry buys through. Each one should plausibly sit in its region slot. Use plausible industry names only
     where research finds too few, and say so in the reply.
   - **Products (Sales):** use real products of the company. Each product must fit its subgroup, and each subgroup
     its group. New IDs are SKU-style codes without spaces and are all unique (`HNK-ORG-33`).
   - **Accounts (P&L):** the 3 revenue lines become the company's real revenue streams. The biggest share
     goes to the main stream, in the slot with the largest `share_of_revenue`. Cost lines get the company's wording where
     it differs (`Raw Materials and Packaging`, `Brewery and Facilities`). Generic lines (`Insurance`,
     `Professional Fees`) may keep their name. Each line stays a member of its parent: a cost-of-sales line stays a
     cost of sales.
   - **Cost centres (OPEX):** each fits its group's role. `Trading` slots become sales markets or channels,
     `Production` slots real plants or sites, `Services` slots service units, `Administration` slots corporate
     functions. Group names use the company's wording. Codes stay; they are numbers in the JSON.
   - **Cost elements (OPEX):** use the company's wording where it differs. Material, rent and depreciation lines
     fit the industry (`Brewing ingredients`, `Bottling line lease`). Generic lines (`Base salary`, `Bonus`) may
     keep their name. Each stays a member of its subgroup.
   - **Booking phrases (OPEX):** one new phrase per old phrase. It reads like a real booking of that cost element
     in this industry (an invoice, a lease, an order), contains **no month or year**, and has at most 100 characters.
     Generic phrases (`payroll run`) may stay.
   - **Every name:** unique within its dimension (Sales Customer: root, countries, regions and customers
     together; Sales Product: all group, subgroup and product names together; P&L Account: all 23 names
     including the subtotals; OPEX: cost centre names, group names, subgroup names, cost element names). Maximum 80 characters. None of the characters `;` `"` `'` `[` `]` `|` `\`
     (drop apostrophes: `Sainsburys`). No leading `=` `+` `-` `@`, and not digits only.
5. **Apply in one bash call:**
   - `python3 -I "${CLAUDE_SKILL_DIR}/scripts/customise.py" apply "<sales source>" "<work>/sales.json" "<outputs>" --company "<Company>"`
   - `python3 -I "${CLAUDE_SKILL_DIR}/scripts/pnl_customise.py" apply "<pnl source>" "<work>/pnl.json" "<outputs>" --company "<Company>" --sales-mapping "<work>/sales.json"`
     (leave out `--sales-mapping` when the P&L runs without the Sales file).
   - `python3 -I "${CLAUDE_SKILL_DIR}/scripts/opex_customise.py" apply "<opex source>" "<work>/opex.json" "<outputs>" --company "<Company>"`

   Run only the lines of the chosen files.

   `RESULT FAIL`: fix only the slots the ERROR lines name, with an Edit of the JSON, and run again (at most 3 runs).
   A script writes nothing until every check passes.
6. **Hand over:** present each `.xlsx` and its `- Mapping.md`. The reply is 3 to 6 lines: the company, the
   totals the scripts printed as unchanged, and any name that is industry-typical instead of researched.

## What the scripts check (no need to repeat by hand)

**Sales:**

- Template headers and a single sheet; no empty cells; every slot filled.
- Name safety and uniqueness; unique product and customer IDs.
- Row count, unchanged columns, totals per version and measure.
- The hierarchy shape at every level and one parent per element.
- No duplicate cube cells; Revenue = Volume × Price on every cell; no old name left.
- The written file read back.

**P&L:**

- The 3 sheets and their headers; every account and entity used in the data defined.
- Name safety; names unique across the whole account tree.
- The `PnL Data` sheet identical.
- Codes, parents, weights, types and the 7 subtotal names unchanged.
- Entities equal the Sales names by rank (when both run).
- The written file read back before it replaces anything.

**OPEX:**

- Template headers and a single sheet; no empty cells; every slot filled.
- Name safety and uniqueness; no month inside a new phrase.
- Codes, totals, references, users, months, versions and values unchanged; totals per version.
- The hierarchy shape at every level; the month kept in every booking text.
- The written file read back before it replaces anything.

## Decision tree

| Situation | Do this | Reference |
|---|---|---|
| A company name and a clear file choice | The run, steps 1–6 | *The run* |
| No company name, or the file choice is unclear | Ask once, in one question | *Which file* |
| Sales and P&L together | Same 3 entities by rank, `--sales-mapping` on the P&L | *The run*, steps 4–5 |
| OPEX with other files | Cost centres follow the same markets, cost lines the same industry | *The run*, step 4 |
| An uploaded file fails `template` | It is not the template. Say so and stop | *The run*, step 2 |
| Research finds few real customers or entities | Industry-typical names, flagged in the reply | *The run*, step 4 |
| `apply` prints ERROR | Fix those slots only, then run again | *The run*, step 5 |
| Rename elements in a live Jedox database | Not this skill | `jl-full-customisation` |
| Build a customised file into Jedox | Not this skill | `jedox-model-building:model-building` |
