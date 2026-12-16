# Jedox Lists

A Jedox **List** is a selection of elements that a view (a Paste View, a DynaTable) can put on an axis, instead of a dimension subset. These facts come from the 2026-11-25 review (Driton, Rohan) and the Jedox Knowledge Base. They are the only facts the plugin holds about Lists. **Nothing here is compiled**: `wss_compile.py` has no List component, and no List has been import-tested from this plugin.

| Fact | What it means for a build |
|---|---|
| Lists are created and edited in the **Modeler** only | A report cannot create a List. If a report needs one, the user creates it in the Modeler first, or the report uses a DynaRange subset instead (the plugin's default: every table is a DynaRange that follows the filters). |
| **One List per view** (KB on DynaTables: one List per axis, and a List cannot be expanded) | Do not plan two Lists in one Paste View / DynaTable. A List is no tree, so a table that must expand and collapse is a DynaRange, never a List. |
| A List of **fixed elements cannot share a view with the dimensions of its elements** | When the List's elements come from Product, the same view cannot also hold Product on another axis or in its POV. |

**When a user asks for a List:**
1. Say in one line that the plugin does not build Lists yet.
2. Ask which they want: a DynaRange table over the same elements (compiled, expands and collapses, follows the filters), or a List the user creates in the Modeler, with a sample report captured first.
3. Never guess the List XML.
