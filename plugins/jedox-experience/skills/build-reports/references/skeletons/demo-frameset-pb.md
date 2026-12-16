# Demo.pb — Jedox package bundle: "Demo" frameset (left navigation + right content)

## 1. Purpose / type
This is a **Designer export bundle**. A `.pb` file is a zip containing `bundle.xml` plus `segments/files/pkgs/...`. It packages one **frameset** with its two workbooks, so a navigation shell for customer demos can be imported in one step.

## 2. Structure (node tree, from `bundle.xml`)
```
pkgs  "Models" (group)
└─ com.jedox.poc.development  "Development" (hierarchy; backend local /storage/pkgs)
   └─ n25  "Standard" (folder)
      ├─ n28  "Demo"  (frameset, leaf)
      └─ n69  "Frameset" (folder)
         ├─ n224 "Navigation Panel_Jedox (With Buttons)"  (workbook → file.wss)
         └─ n71  "Lower Panel Jedox"                      (workbook → file.wss)
```
Each node has `item.xml` (metadata) and `perms.xml`. The permissions grant the groups admin, designer, sales, marketing, etl, controlling, board and Analyst.

The two `file.wss` files are **byte-identical** (md5) to the standalone `Navigation+Panel_Jedox+(With+Buttons).wss` and `Lower+Panel+Jedox.wss`.

## 3. Frameset definition (`n28/item.xml`)
```xml
<frameset rows="10%" cols="13%,87%">
  <frame name="Frame1" group="pkgs" hierarchy="com.jedox.poc.development" node="n224" type="workbook">
    hideSheetSelector=yes, hideHorScrollbar=yes, hideVertScrollbar=yes, forExport=yes
  <frame name="Frame2" … node="n71" type="workbook">
    hideSheetSelector=yes, hideHorScrollbar=no, hideVertScrollbar=no, forExport=yes
</frameset>
```
- **Frame1 (13 %)** is the navigation sidebar, with no scrollbars or sheet tabs.
- **Frame2 (87 %)** is the content area. It starts with the landing page, and every navigation link loads its target here: link JSON `cnt.type = "Frame2"`.
- `rows="10%"` is effectively unused, because there is only one row of frames.
- `referrers`: `com.jedox.poc.development~reports / n5`. Some report in the source tenant links to this frameset, and that report is **not** in the bundle.

## 4–9. Model binding / POV / canvas / components / data / macros
Not applicable at bundle level. See navigation-panel.md and lower-panel.md.

## 10. Import / customise guide
1. In Jedox Web, open **Designer > Reports** (or *Administration > Import*). Import `Demo.pb`. It recreates the *Development* report hierarchy → *Standard* → *Demo* + *Frameset* folder. The target hierarchy name `com.jedox.poc.development` must not clash; if it exists, the import merges into it.
2. Open the frameset *Demo*. Frame1 shows the visible Navigation sheet and Frame2 shows the visible Lower Panel sheet.
3. **Re-point every navigation target** to reports that exist on the new tenant. Open each button's or cell's hyperlink and re-select the report so that `ghnt` updates. Only the home link (`n71`) resolves out of the box.
4. To switch customer, unhide and activate the same-named sheet in **both** workbooks, then save each one.
5. To publish, give users access to the frameset node, not just the workbooks. The frame workbooks inherit through perms.xml.

## 11. Gotchas
- The bundle contains **no target reports**. Expect every menu entry except Home to break on another tenant (see navigation-panel.md §11).
- Node IDs (`n224`, `n71`) are rewritten on import if they collide. Hyperlinks inside the workbooks that reference `ghnt.n="n71"` then need re-picking as well.
- Bundle size is about 13.5 MB, mostly the Lower Panel images.
- The `forExport=yes` parameter on both frames allows PDF export of each frame separately. A frameset itself is not exportable as one document.

## 12. Reuse value
**High** as the standard *application shell* for HTML recreations:
- 13 / 87 split
- left navy sidebar driving a single content target
- a home page in the content frame

In an HTML build, model it as one page with a fixed left nav (≈ 13 % / 240 px) and a content area whose "frame" is swapped by the nav, with the same `Frame2` semantics.
