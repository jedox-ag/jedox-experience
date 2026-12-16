# Lower Panel Jedox.wss — right content frame / customer landing page

## 1. Purpose / type / style family
This is the **right frame (Frame2, 87 % width)** of the "Demo" frameset. It is the **home / landing page** shown before the user picks a report. It also comes back when the logo or "Menu" button in the Navigation Panel is clicked.

Each customer sheet is a **full-bleed branded hero image**: an AI-generated scene with the customer logo, e.g. a truck for ST Logistics. Some sheets add an HTML *Agenda* widget and links to supporting documents.

## 2. Sheet architecture
- 15 sheets, visible = `STL` (activeTab 14). The other 14 are hidden via `hidesheet`: Sheet1, Jedox_Sales, Superplannen, Superplannen_New, EB, Sodexo, Chancery Gate, Dipo Star Finance, MoonPay, MBS1, New Widget, Trip, Insightec (2), TransPennine.
- Each customer sheet has:
  - one `img` `Picture1` anchored at A1 (sized about 1400–3700 px wide)
  - four Label formels left over from a German template (`SituationDE`, `CriticalDE`, `Probleme und Fähigkeiten`, `Geplanter Einsatz`)
- `Sheet1`, `MBS1` and `New Widget` are richer template sheets. They have:
  - background image `Picture4` (A1:AJ58, 2096×1151)
  - logo `Picture5` (B1:G8, 262×134; on MBS1 its `hl` opens `//Models/One Platform/MBS_new/welcome_Start` in `_new`)
  - three 64×64 icon images (B55, C55, D55) whose `hl` opens One Platform reports in Frame2: *00_Integrated Planning*, *Balance Sheet Budget*, *Cash Flow Budget*
  - three 80×80 Office buttons `xlsx`, `pptx` and `docx` (macros `Module1._xlsx_Click` etc.)
  - the *Agenda* HTML widget (T1 or AC1, about 507×698, transparent, no border)

## 3. Model binding
None. The defined names (`rngDB`, `rngLanguage`, `rngStartText`, `rngPlanning`, `rngReporting`, `rngAnalysis`, `rngAdmin`, `rngModelID`, `rngConfigCube` …) are **all `#REF!`**. They are left over from a Starter-Kit start page whose parameter sheet was deleted, and two sets of them are duplicated.

## 4. POV / selectors
None.

## 5. Canvas tree
None. This is a classic sheet: the image is the background and the elements are absolutely positioned.

## 6. Components
- **Hero image.** `img` with `display:true`, `zindex` 54 (above the template labels, zindex 50–53).
- **Template labels.**
  - Style: bg `#B6D1F2`, border `#006DF2`, Segoe UI 9–16 `#364251`.
  - Visibility: `=IF(USERLOCALE="de_DE",TRUE,…FALSE)`, so they show only for German users.
  - Content: placeholder text ("SPANSET INTER AG – DERZEITIGE SITUATION", "fasd", "asf").
- **Agenda widget** (HTML, `cnttype: html`):
  - collapsible agenda cards in jQuery (loaded from `//code.jquery.com/jquery-3.1.0.js`)
  - CSS palette `--pink:#ed1979; --purple:#543889; --navy:#20355f; --orchid:#a42881; --bg:#f5f5f8`
  - radius 18 px, drop shadows, gradient headers (navy → purple) with a pink→orchid accent bar
- **Office buttons.** `#F2F2F2` bg (press `#D8D8D8`), r3, a 72 px app icon.

## 7. Data logic
None.

## 8. Exact styling
Image-driven. The only design tokens are in the Agenda CSS above (it matches the Global-standard brand palette exactly) and the button fill `#F2F2F2`.

## 9. Macros
`Module1`:
```php
function _xlsx_Click{ return __hyperlink('../Files/OnePlatform.xlsx','One Platform (xlsx)','One Platform (xlsx)'); }
// _pptx_Click / _docx_Click: the same pattern for .pptx / .docx
```
These are relative links to designer *Files*. They download supporting collateral.

## 10. Retarget / customise guide (new customer landing page)
1. Duplicate a customer sheet. Rename it to **exactly** the same name as the matching Navigation Panel sheet.
2. Replace `Picture1` with a hero image sized to the frame (about 1650×900 px for 87 % of a 1920 screen). Use JPEG under 300 KB, and keep it anchored at A1.
3. Delete the four German template labels, or fill them and fix their visibility formula.
4. Optionally copy the *Agenda* widget from `Sheet1`. Edit its HTML items and **remove the jQuery CDN line and every jQuery call** - rewrite them in plain JavaScript (Non-negotiable 37: no external or third-party code; the checks fail it).
5. Unhide the sheet, make it active, hide the rest, then save.

## 11. Gotchas
- **File bloat: 12 MB.** It contains 15 embedded full-screen images, several over 1.5 MB, and some low-resolution images up-scaled (STL is a 1280×653 JPEG shown at 2252×1414, so it looks blurry). Load time in Frame2 suffers.
- Template labels with stale customer text show up **for German-locale users** on every sheet, though on STL they sit under the image.
- All defined names are `#REF!`.
- The Agenda widget depends on an external CDN (jQuery) - not allowed in a delivered report (Non-negotiable 37).
- The decorative radius, shadows and gradients go against the "no decorative shadows" rule. Keep it only as a landing page, never inside reports.
- The icon links target One Platform paths that aren't in the bundle.

## 12. Reuse value
**Medium.** It is a clean pattern for a branded landing frame: hero image, optional agenda widget, collateral download buttons through `__hyperlink`. Rebuild it lean (one sheet per customer, compressed image, no template leftovers) rather than cloning the 12 MB file.
