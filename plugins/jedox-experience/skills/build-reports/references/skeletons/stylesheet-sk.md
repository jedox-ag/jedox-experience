# StylesheetSK.wss — Jedox Design System (JDS) style sheet for Starter-Kit reports

## 1. Purpose / type / style family
A reference workbook, not a report. It documents the **cell-style presets** and **colour scheme** of the Jedox Starter-Kit design system (JDS). These presets apply to classic spreadsheet reports: DynaRange grids, title rows and selectors.

Its family is *older Starter-Kit/JDS*:
- slate header bar `#454F5B`
- Segoe UI 9 pt grids
- a grey input fill

This is **not** the navy/magenta application style (family A) seen in the ACME screenshots. Use it as the authority for **grid/table cell styling**. Do not use it for page chrome. The connection is `palo_pres ["localhost","PlanningModels"]`.

## 2. Sheet architecture

| Sheet | State | Content |
|---|---|---|
| `Stylesheet` | visible | An annotated sample table (rows 5–16) with numbered callout icons. A legend at rows 22–42 (`C` = style name, `D` = sample, `E` = comment). UI-control samples at rows 46–63. |
| `Design System Colors` | visible | A colour-swatch grid of 41 Label formels named `_<HEX>`. A colour-number-format demo at F18:G27. A header bar. |

Sample-table geometry (column widths in Excel character units):
- A, B = 2.86 (gutter)
- C, D = 28.57 (row labels, two levels)
- E = 11.43 (value)
- F = 2.86 (spacer)
- G = 11.43
- H = 2.86
- I = 11.43
- J = 2.86

Row heights:
- data and header rows: 15 pt (20 px)
- **spacer rows: 3.75 pt (5 px)** between header levels and blocks (rows 6, 8, 10, 14, 15)
- title row: 17.25 pt

## 3. Model binding
None. The values in rows 11–13 are dummy `RAND` formulas.

The workbook-level names `database`, `ch_server` and `connection` all point to `'ds-resources'!…`, a sheet that does not exist. They are broken.

## 4. POV / selectors
- `DVal1` at M25 is a data-validation list `{"Selectors"}`. It demonstrates the *Selectors* cell style (style 17).
- Buttons `btnUploadTypeFile_Copy` (B46) and `btnUploadTypeSourceSystem_Copy_Copy` (C46) demonstrate a **tab-toggle pattern**. Each runs a click action `setval` that writes a constant to `@varSourceType`. Both show the same `visibility` formula, `=IF(@varSourceType="Upload from file",TRUE,FALSE)`.
- The selected tab has background `#F5F5F8` and the unselected one `#FFFFFF`. Both have border 1 and radius 3.

## 5. Canvas tree
None. This is a classic spreadsheet with no `conf` element.

## 6. Components
- **38 numbered callout images** (19×19 px violet circles numbered "1"–"23"). They link each legend row to its use in the sample table.
- **Label formels:** the swatches, plus the header `Label1_header_bg` (1484×74, bg `#454F5B`), the title `Label1` (Segoe UI 12 white) and the subtitle `Label2` (Segoe UI 9 white).
- **Buttons:**
  - `Jedox_Copy_Copy` (25 px icon on `#454F5B`, macro `Module1._Back_Click`)
  - `menuButton_…` (macro `Module1.Style_Sheet_Click`)
  - `btnDownload` (white, border `#637381`, r3, 150×25)

## 7. Data logic
The sample table shows the calculation pattern:
- Value = Units × Price (E13 = E11*E12)
- Delta % = (G−E)/E (I11–I13)
- Delta cells use number format `0.0%` (numFmt 164)

## 8. Exact styling (AUTHORITATIVE)

Every grid style uses Segoe UI. The bold flag below was read from `<b val>`.

| # | Style (legend cell) | Font | Fill | Border / other |
|---|---|---|---|---|
| 1 | Main Title (C25) | Segoe UI **12 regular**, `#212B36` | white | left-aligned; sample text `" 2020 \| <Entity> \| <Product> \| <Region>"`, i.e. the POV breadcrumb is the title |
| 2 | Col. 1st level (C26) | 9 **bold** `#212A36` | none | right, wrap |
| 3 | Col. 2nd level (C27) | 9 regular `#212A36` | none | right, wrap |
| 4 | Row 1st level (C28) | 9 **bold** | none | left; border below |
| 5 | Row 2nd level (C29) | 9 regular | white | left |
| 6 | Row Sub Total (C30) | 9 regular | white | **thin top border `#637381`** |
| 7 | Row Total (D31) | 9 **bold** | white | thin top border `#637381` |
| 8 | Regular value (C32) | 9 regular, `#,##0` | none | medium border `#F9FAFB` all sides (white grid) |
| 9 | **Input** (C33) | 9 regular, `#,##0` | **`#DFE3E8`** | thin `#F9FAFB`; **unlocked** (`locked=false`) |
| 10 | Delta (C34) | 9 regular **`#37474F`**, `0.0%` | none | thin `#F9FAFB` |
| 11 | Regular Total (C35) | 9 **bold** | **`#F5F8F8`** | thin `#F9FAFB` |
| 12 | Input Total (C36) | 9 **bold** | `#DFE3E8` | unlocked |
| 13 | Delta Total (C37) | 9 bold `#37474F` | `#F5F8F8` | — |
| 14 | Table Spacer (C38) | 8 | none | **medium top `#637381`** |
| 15 | Table Spacer II (C39) | 8 | none | thin top `#637381` |
| 16 | Blue Header (C40) | 8 white | **`#094E8A`** | thin left/top `#094E8A` |
| 17 | Selectors (C41) | 9 `#212A36` | `#DFE3E8` | unlocked |
| 18 | Target (C42) | 8 white | **`#B4E1FA`** | — |
| 19 | Background | — | **`#F5F5F8`** | rows 49–52 |
| 22 | Template | text `#F5F5F8` on `#F5F5F8` | `#F5F5F8` | hidden-text block |
| 23 | **Subtitle** (C63) | Segoe UI **12 bold `#ED1979`** | none | — |

**Colour scheme** (sheet *Design System Colors*). It is a Polaris-style 3-tone ramp (dark / base / light) per hue, read from the swatch positions in rows 8, 9 and 12:

| Hue | Dark | Base | Light |
|---|---|---|---|
| Ink (text) | `#212B36` | `#454F5B` | `#637381` |
| Sky (lines / greys) | `#919EAB` | `#C4CDD4` | `#DFE3E8` |
| Purple | `#50248F` | `#9C6ADE` | `#E3D0FF` |
| Blue | `#094E8A` | `#057ACE` | `#B4E1FA` |
| Teal | `#03848E` | `#47C1BF` | `#B6ECEC` |
| Green | `#108043` | `#4FB83C` | `#BAE6B3` |
| Yellow | `#9B6F1A` | `#F2D415` | `#FFEA8A` |
| Orange | `#C15718` | `#F5A623` | `#FFC58B` |
| Red | `#BE0611` | `#DE3618` | `#FEAD9B` |
| Backgrounds | `#F5F5F8` | `#F9FAFB` | `#FFFFFF` |

**Header / control presets:**
- Header bar `#454F5B` with a Segoe UI 12 white title.
- Section labels: Segoe UI 9 bold `#333333`.
- Hint text: Segoe UI 8 `#637381`.
- Icon buttons: `#454F5B`, r3.
- Secondary button: white, 1 px `#637381`, r3.

**Colour number formats.** numFmt 166–173 have the form `#,##0.00;[Red](#,##0.00);-`, with variants for Green, Magenta, Yellow, White, Cyan, Blue and Black. These are the only colour names Jedox (and Excel) support inside a number format.

## 9. Macros
None. `Module1._Back_Click` and `Module1.Style_Sheet_Click` are referenced by the buttons, but the workbook has no `macromdl`. **The buttons are dead.**

## 10. Retarget / customise guide
1. Copy the style rows (C25:E42) into the target workbook, or apply the same fonts, fills and borders.
2. When copying the cells, also copy the `#F9FAFB` borders. They create the "white grid" look.
3. Keep the 5 px spacer rows and the 2.86-width gutter columns.
4. Remove the broken `ds-resources` names.
5. Replace or delete the dead buttons.

## 11. Gotchas
- The design system shown here (slate `#454F5B` header, grey `#DFE3E8` inputs) **conflicts** with the screenshots and the Global standard (navy header, light-blue inputs). Use it for grid typography and borders only.
- The C31 label cell itself is unstyled (Arial 10).
- The "Row 1st level" comment says "border below", but no border is defined on C28/D28.
- The two toggle buttons share the same visibility formula. A real tab pair needs inverse conditions.
- The sample negatives use parentheses `(1,000.00)`, while the Global standard prefers a leading minus.

## Token comparison: skeleton files vs the first draft spec vs the Global UI/UX standard docx (historical; decisions are in SKILL.md *Design tokens*)

Sources:
- **SK** = StylesheetSK
- **NAV** = Navigation Panel
- **AGD** = Lower Panel "Agenda" HTML widget, whose CSS `:root` holds the brand palette

| Token | Skeleton value | Draft spec | Global docx | Verdict |
|---|---|---|---|---|
| Font family | SK: Segoe UI everywhere. NAV: **Verdana** (headings 14 bold, links 12). Labels sometimes Tahoma. AGD: Arial. | Inter first | Segoe UI, max 2 fonts | SK = docx ✔. Spec ✖ (put Segoe UI first). NAV ✖ (Verdana). |
| Body text | `#212A36` / `#212B36` | `#1F2430` | KPI value `#212B36` | SK = docx ✔. Spec ≈ (adopt `#212B36`). |
| Secondary text / rules | `#637381` (rules, hints, button border); delta text `#37474F` | `#9AA0A8` | `#6E7881` | All three differ. `#637381` for rules, `#6E7881` for labels. |
| Navy | NAV `#20355F`; AGD `#20355f` | `#22375E` | `#20355F` | NAV = AGD = docx ✔. Spec ✖ (use `#20355F`). |
| Header bar | SK `#454F5B` (slate) | navy | navy | SK ✖. It belongs to the older JDS theme. |
| Pink / magenta | SK subtitle `#ED1979`; AGD `#ed1979`; NAV Menu / "AIssisted" `#E02C65` | `#E5007E` | `#ED1979` | SK = AGD = docx ✔. Spec ✖. NAV uses a third pink, `#E02C65`. |
| Purple | AGD `#543889`; orchid `#a42881`; NAV hover `#89338F` | `#5B3FA6` | `#543889` | AGD = docx ✔. Spec ✖. |
| Page / band background | SK & AGD `#F5F5F8`; cell grid `#F9FAFB` | `#F3F4F6` | `#F5F5F8` | SK = AGD = docx ✔. Spec ✖. |
| Input cell | SK **`#DFE3E8`** (grey), unlocked | `#E8F1F8` (light blue, from the screenshots) | "clearly marked" (no colour given) | **Conflict.** SK uses grey, the screenshots use light blue. |
| Total row fill | SK `#F5F8F8` | `#EFEFEF` | — | Spec ≈. Adopt `#F5F8F8`. |
| Table text size | 9 pt (= 12 px), headers 8–9 pt | 9.5–10 px | 12 pt; nothing below 12 px | SK 9 pt = 12 px ✔ with docx in px. Spec underestimated. |
| Title | SK 12 pt regular `#212B36` (POV string as the title); subtitle 12 pt bold `#ED1979` | 18 px bold white in a navy bar | section 20 pt, chart title 15 pt | Different systems. Keep the spec for canvas chrome and SK for in-grid titles. |
| Positive / negative | SK green `#108043` / `#4FB83C`, red `#BE0611` / `#DE3618` | `#2E7D32` / `#C62828` | `#16A34A` / `#DC2626` | **Three-way conflict.** The docx is the mandatory one. |
| Amber | SK `#F5A623` | `#C2600C` | `#F59E0B` | Docx wins. |
| Blue | SK `#094E8A` (blue header), `#B4E1FA` (Target) | utility `#2F80ED` | — | Not covered elsewhere. |
| Negative number format | `#,##0.00;[Red](#,##0.00);-` (parentheses) | leading minus | not stated | Spec choice stands. Parentheses are allowed only as a colour-format demo. |
| Corner radius / shadow | SK buttons r2–3, no shadow. AGD **r18 + drop shadows + gradients**. | r ≤ 12, no shadows | KPI r16 | AGD ✖ against the spec and docx (decorative). |
| Nav buttons | NAV bg = panel navy `#20355F`, hover customer accent (`#007A68` / `#89338F` / `#DA7A98`), r3 | — | — | New pattern, see navigation-panel.md. |

## 12. Reuse value
**High** for grid and table micro-typography:
- 9 pt Segoe UI levels
- bold for levels 1 and totals
- `#637381` rule lines
- the `#F9FAFB` cell grid
- locked versus unlocked input styles
- 5 px spacer rows
- pink 12 bold subtitle

**Medium** for the status-colour ramps. **Low** for chrome: the header and buttons belong to the older slate theme.
