# ResourcesSK.wss — Starter-Kit global resource file (named settings and icons)

## 1. Purpose / type / style family
This is a **resource workbook**. It is tagged as a Jedox *resource*, and other reports attach it under *Properties > Resources* and reference its named ranges. It centralises three things:
- connection and folder settings
- the user language
- a themable **icon library** from the Jedox "Pure" icon set

It uses the older JDS chrome: a `#454F5B` header label, Segoe UI 14 white.

## 2. Sheet architecture

| Sheet | Content |
|---|---|
| `GlobalResources` | A settings table. A: name, B: value/formula, C: icon or info tooltip, D: comment. Rows 8–42 hold settings; rows 44–116 hold icon names → path → `SHOWPICT` preview. |
| `Icons` | A catalogue of **94** Pure icons (16 px, black). Each has a `SHOWPICT("/pr/jedox/images/app_icons/pure/black/jx_<name>-16.png")` preview with its name below. The note says the icons exist at 16/24/32/48 px in black, black50, white, white50, blue and red. |
| `Description` | How-to text in English (rows 3–36) and German (rows 40–74). |

## 3. Model binding (named ranges, the important part)

| Name | Cell | Formula / value | Role |
|---|---|---|---|
| `_Server` | B8 | `=CONFIG.GET("System.connection",MODEL.ID)` | Connection, taken from *Administration > Settings > Starter Kit* |
| `_SolutionDatabase` | B9 | `=CONFIG.GET("system.database",MODEL.ID)` | Database |
| **`rngDB`** | B10 | `=_Server&"/"&_SolutionDatabase` | **First argument of every PALO formula** in all reports |
| `rngDBSys` | B11 | `localhost/System` | Access-rights lookups |
| `rngModel` / `rngIsModel` | B12 / B13 | `CONFIG.GET("system.designerrootfoldergroup" / "system.designerfoldergroup")` | Designer folder group + root |
| `rngModelETLGroupFolder` / `rngModelETLFolder` | B14 / B15 | `CONFIG.GET("system.etlmodelpath")` | ETL project path |
| `rngFolder`, `rngFolderNav`, `rngReportFolder`, `rngConfigReportFolder`, `rngFolderUpload` | B16–B20 | `"//"&rngIsModel&"/"&rngModel&"/Reports"` etc. | **Hyperlink targets**. They make navigation folder-relative, not hard-coded. |
| `rngLocale` | B21 | `=USERLOCALE` | User language |
| `rngLanguage` | B22 | `=IF(ISERROR(PALO.EINDEX(rngDB,"#_Language",rngLocale,"")),"~",rngLocale)` | Falls back to the default alias `~` when the locale isn't a DB language |
| (B26) | | `…PALO.DATA(rngDB,"#__Translation","Name","LanguageFilled",rngLanguage)="Yes"…` | Uses the language only if its translation is filled |
| `rngSeparator` | B25 | `" • "` | Separator in POV title strings (`Year • Entity • Currency`) |
| `rngInitialPlanningYear` | B29 / B34 | `YEAR(TODAY)+1`, then `CONFIG.GET("Planningyear")` | **Duplicate name.** Two rows define it. |
| `rngDimCustomer`, `rngDimproducts`, `rngCostCentre`, `rnglegalentity` | B33, B35–B37 | `CONFIG.GET("Dim…")` | Dimension names come from config, so reports are dimension-name agnostic |
| `rngNavigationOption1/2` (+ `…Logo`) | B31–32, B27–28 | `/Navigation1_WithSidebarAndFullScreen`, `/Navigation2_FullScreen` | Navigation variants |
| `rngTheme` | B42 | `blue` | **Icon colour theme** (black, black50, blue, red, white, white50) |
| `i*` icons | C44–C116 | e.g. `iHome24 = "/pr/jedox/images/app_icons/pure/"&rngTheme&"/jx_home-24.png"` | 70+ icon names |

The icon names fall into these groups:
- **Basic:** iLogo, iMenu, iHome24, iReporting16, iPlaning16, iDashboard16, iInfo, iOption, iCustomer, iUncheck/iCheck/iCheckFull, iFilter, iRight/LeftDouble, iCancel, iLock/iUnlock, iEdit, iExpand/iReduce, iConfirm, iHelp, iComment, iPlus/iMinus, iSearch, iRefresh, iList, iComparison, iPencil, iBasket
- **32 px set:** iUpdate, iRefresh32, iUser32 …
- **Status:** waitGif, warning_redGif, traffic green/red/yellow, iUp/DownGreen/Red, iEven
- **Disabled checkboxes:** iCheckInactive / iUncheckInactive (black50)
- **Brand edit icons:** rngEdit (blue), rngEditMagenta (svg)

## 4. POV / selectors
None in the UI. The workbook `__open` macro seeds the default POV variables when they are empty or in error:
- `varShowPovWidget = 1`
- `varLegalEntity = "11"`
- `varVersion = "Budget"`

It also contains a commented-out catalogue of the full variable family: varFCVersion, varMonth, varCostCenter, varCurrency, varConversionType, varTargetCurrency, varFCVersionComparison, varWorkflowTask/Step and others.

## 5. Canvas tree
None. This is a classic sheet.

## 6. Components
On each sheet, a header Label (`#454F5B`, Segoe UI 14 white, 870×45). Buttons:
- "How do I use the resources…" (macro `Module1.goto_configurtion`)
- a Jedox logo button (`Module1._Back_Click`)
- a back button (`Module1._Jedox_resource_Click`)

## 7. Data logic
- Path building through string concatenation of the config values.
- Images are rendered with `SHOWPICT(path)`. A path that starts with `@//<group>/<folder>/Files/…` points to a designer file. A path under `/pr/jedox/images/…` is a server-shipped asset.
- The workbook dictionary (`dict`) has sample translation keys `Test_en/_de/_fr`.

## 8. Exact styling
- Header: `#454F5B`, Segoe UI 14 white, left/middle.
- Description headings: Segoe UI 12 bold `#454F5B`.

## 9. Macros
`Module1`: `__open` (POV defaults) and `GetLocale`. The button macros `goto_configurtion`, `_Back_Click` and `_Jedox_resource_Click` **do not exist**, so the buttons are dead.

## 10. Retarget / customise guide
Usage, as stated in the Description sheet:
1. Copy the file next to your reports.
2. Tag it with *Mark/Tag > As resource*.
3. In the target report, open *Properties > Resources* and add it.
4. Reference the icons as `=ResourcesSK!iCheck` or `=SHOWPICT(ResourcesSK!iLogo)`.

To customise:
- Set `rngTheme` to recolour every icon.
- Create the Starter-Kit config keys (System.connection, system.database, Dim…, Planningyear, Configuration.logo), or overwrite B8/B9 with literals for a model that isn't a Starter Kit.
- Change B27/B28/B44 to the customer's logo files.

## 11. Gotchas
- `CONFIG.GET(..., MODEL.ID)` only works for reports installed as part of a *model* (Starter Kit). In a plain folder these return errors, and `rngDB` breaks. Hard-code it for demos.
- Duplicate definitions:
  - `rngInitialPlanningYear` (B29 and B34)
  - `ResourcesSK!iVersion` labelled twice (rows 91–92)
  - `rngNavigation` = `#REF!`
  - `iLogoLarge` = `#REF!`
- Hard-coded foreign folder paths in B46 (`@//Models/Accelerator/…superplännen-logo…svg`) and B115/B116 (`@//Models/Jedox Live/Accelerator/Files/Images/…`). These break on another tenant.
- Some designer-file icons lack the `.png` extension (B90, B92).
- The Description refers to `ResourcesSPSK!rngTheme` and `ResourcesIconsetPure!…`, which are stale file names.

## 12. Reuse value
**High.** This is the canonical pattern for a central `rngDB`, folder-relative hyperlinks, language fallback, and a themable icon path library. Every skeleton report should reference `rngDB` and the icon names from here instead of hard-coding them.
