# Navigation Panel_Jedox (With Buttons).wss — left navigation frame

## 1. Purpose / type / style family
This is the **left frame (Frame1, 13 % width)** of the "Demo" frameset (see demo-frameset-pb.md). It is a full-height navy sidebar:
- customer logo at the top
- grouped navigation links: *Business Insights / Integrated Planning / Reporting / Data Integration*
- a "Menu" (home) button

Every link opens a report in **Frame2**, the right content frame. It matches the "Navigation" screenshot (ST Logistics) and is the same navy as the Global standard.

## 2. Sheet architecture
- It has **15 sheets, one per customer demo**. Only one is visible (`STL`, activeTab 14). The other 14 are listed in the workbook `hidesheet` element: SMT (Project & AC REC), Superplannen, Partner, Jedox_Sales, EB, Sodexo, ChanceryGate, Dipo Star Finance, Federal Land, MoonPay, ProStrategy, Insighttec, Trip, TransPennine.
- No named ranges, no macros, no PALO formulas. It is pure navigation.

## 3. Model binding
None. The targets are absolute Designer paths. They span several packages (hierarchies):
- `com.jedox.presales.oneplatform`
- `com.jedox.soa.visiondemo`
- `com.jedox.model.cashflow`
- `com.jedox.model.financialconsolidation`
- the public groups `fgrp1` and `fgrp5`
- `com.jedox.poc.development` (home)

## 4. POV / selectors
None.

## 5. Layout (classic sheet, not canvas)
- **Background.** Every cell is filled navy **`#20355F`** (Arial 10 base, 1,300+ cells), so the frame reads as a solid sidebar.
- **Columns.** A = 1.43 (gutter), then 9.14-wide columns. Section headings are merged B:E.
- **Rows.** Default 15 pt; link rows 18–22.5 pt.
- **Logo.** `Picture1` sits at B2 (230×77 px, top-left). Its own `hl` hyperlink loads the home page (Lower Panel) into Frame2, tooltip "Home".
- **Section headings.** B9 *Business Insights*, B14 *Integrated Planning*, B21 *Reporting*, B28 *Data Integration*. Style: **Verdana 14 bold `#FFFFFF`**, centred, on `#20355F`. An alternative accent heading (K21, T21) uses Verdana 14 bold **`#E02C65`**. The screenshot "serif look" is actually Verdana bold.
- **Link items.** Verdana 12 regular white.

## 6. Components and the two link mechanisms

**A) Button formels (the "With Buttons" variant; STL, Superplannen, Trip, ProStrategy, TransPennine, Insighttec).**
- One `formel_type: Button` per menu entry, 258×27 px, anchored under each heading (e.g. B10 Overview Dashboard, B11 DSO and Inventory, B12 Sales Dashboard, B15–B19 Forecasting / Top Down / Monitor Process / Bottom Up / Workforce, B22–B26 P&L / Balance Sheet / Cashflow…, B29 Smart Connectors).
- Click action:
  `events = {"click":{"actions":[{"type":"hl","hl":{"link":{"type":"obj","cnt":{"type":"Frame2"},"value":{"type":"local","target":{"path":"//Models/…/<Report>","ghnt":{"g":"pkgs","h":"<hierarchy>","n":"n<id>","t":"workbook"}}}}}}],"ver":2}`.
- `cnt.type = "Frame2"` is what makes the left panel drive the right frame.
- Some targets use `cnt.type = "_new"` (new browser tab), e.g. the Financial Consolidation configuration pages.
- Style presets per customer variant:
  - STL: normal **`#20355F`** (same as the panel, so the button looks like a plain text link), hover **`#007A68`** (customer accent), Verdana 12 white, border = bg, r3. The active/featured entry (`Bottom Up Plan` at G17) is pre-coloured `#007A68`.
  - Superplannen: hover `#89338F` (purple).
  - Trip: pink tiles `#F9DEEC` with navy text, hover `#DA7A98`.
- **Menu / Home button** (`Button1`, about L39 / B41–B45, 169×29): white bg, border **`#E02C65`**, Tahoma 10 bold `#E02C65` (hover bg `#20355F`). It reloads the Lower Panel home into Frame2.

**B) Cell hyperlinks (the older "text-link" variant; SMT, Partner, Jedox_Sales, EB, Sodexo, ChanceryGate, Dipo Star, Federal Land, MoonPay).**
- Each link cell shows `<span class="hl" …>Label</span>`.
- The target is stored in the sheet's embedding as `cell_attributes > cell_attribute(row,col) > attribute name="mousedown" value=["hl",{…same link JSON…}]`. Example: Jedox_Sales r13c1 "Top Down Plan" → `//Models/One Platform/Reports/Planning/Canvas/Sales Mid-Term Planning Revenue` in Frame2.
- Merged B:E cells give a full-width click target.
- The generic `dump.json` does not capture `cell_attributes`. `scripts/wss_inspect.py` lists them as `CELL_LINK` lines.

## 7. Data logic
None.

## 8. Exact styling

| Item | Value |
|---|---|
| Panel bg | `#20355F` |
| Headings | Verdana 14 bold white (accent variant `#E02C65`) |
| Links | Verdana 12 white |
| Nav button | 258×27, r3, border = bg, hover accent per customer |
| Menu button | white / `#E02C65` border + text, Tahoma 10 bold |
| Frame width | 13 % of the frameset (≈ 240–250 px at 1870 px) |

## 9. Macros
None. All navigation is declarative: hyperlink actions on buttons, images and cells.

## 10. Retarget / customise guide (creating a new customer variant)
1. Duplicate the closest sheet (button variant: copy `STL`). Rename it to the customer.
2. Replace the logo image `Picture1` at B2 (target about 230×77 px, PNG under 100 KB). Keep its `hl` to the Lower Panel home.
3. Edit the heading texts (B9/B14/B21/B28) and each button's label (`data.label`) and target (`events…target.path` + `ghnt`). It is easiest to re-pick each target in Designer (*Hyperlink > Object > Frame2*) so that `ghnt` resolves to the node IDs on *this* tenant.
4. Set the hover/accent colour in every button style to the customer's brand colour.
5. Unhide the new sheet and make it the active tab. Add all other sheets to the hide list (*Format > Sheet > Hide*). Save.
6. Do the same in **Lower Panel Jedox** (a matching sheet name). The two files are **not linked**: each frame shows whatever sheet was active when it was saved.

## 11. Gotchas
- **Dead links after import.** Targets point to packages that aren't in Demo.pb (One Platform, visiondemo/Accelerator, Cash Flow, Financial Consolidation, Published Reports). The `ghnt` node IDs (`n2080`, `n875`…) are tenant-specific. Only the *Lower Panel* home link (`n71`) ships with the bundle.
- Sheet names don't match between the two frames (`ChanceryGate` vs `Chancery Gate`, `Insighttec` vs `Insightec (2)`). Customer variants exist in one file but not the other (Partner, SMT, Federal Land, ProStrategy, Jedox_Sales vs Sheet1, Superplannen_New, MBS1, New Widget).
- Leftover off-screen link blocks sit in columns J–AD (old menu drafts). They are invisible at 13 % frame width but are still clickable through scrolling unless scrollbars are hidden. The frameset does hide them.
- Logo payloads are oversized: the STL logo is a 2172×724 PNG (≈ 0.95 MB) shown at 230×77. The file is 1.5 MB in total.
- Verdana is a third font (the Global standard says Segoe UI, max 2 fonts). It also uses a third pink, `#E02C65`, against `#ED1979`.

## 12. Reuse value
**High** as the sidebar pattern:
- navy full-height panel
- grouped headings
- Button-with-hyperlink-action into a named frame
- logo-as-home link
- per-customer sheets toggled by hide/active tab

Replace the cell-hyperlink variant with buttons, because buttons are easier to restyle and give a hover state.
