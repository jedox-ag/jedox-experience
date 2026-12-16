---
name: mcp-tools-guide
description: "Guide to the Jedox MCP connector's tools (Reporter, Schema, Modeller, ETL): which tool answers which question, how to call it and where its limits are. Use when choosing or troubleshooting a Jedox MCP tool call, planning a query, model or ETL call, or when the user asks what the Jedox connector can do. Not for carrying out a task end to end: a model from an Excel file is build-model, a report or dashboard is build-reports."
---

# MCP tools guide

In a Jedox Experience the person in the chat is a business user: use this guide to pick and fix tool calls, and describe tools to the user only in plain words when they ask.

This guide describes the tools an AI assistant can use when connected to the Jedox OLAP MCP Server. Use it to understand what kinds of questions and tasks are supported, and where the limits are.

**Never fabricate or assume information this guide, a live call or the user did not give; ask instead.** A tool, a parameter or a behaviour not listed here is checked against the live tool schema before it is used or described, and a result is reported as the server returned it - never completed from expectation (the server silently replaces an element it does not know, so a read is checked against what was asked).

The server exposes **46 tools per field notes 2026-10-29**: 44 in the four groups below (9 Reporter, 12 Schema, 10 Modeller, 13 ETL) plus the two session tools for the tenant (*Tenant tools*). The field notes count all 46; earlier versions of this guide said 44 because they left the tenant tools out. No dedicated delete, attribute or Time-Editor tool was among them on that date.

| Group | What it is for |
|-------|----------------|
| **Reporter** | Query cube data, build tables, drill down, and rank results |
| **Schema** | Look up databases, cubes, dimensions, and elements (read-only) |
| **Modeller** | Create or change model structures, rules, and cell values |
| **ETL** | Work with Jedox ETL Integrator projects and components |

This guide writes tool names as `group/Name`, for example `reporter/CreateView`. In the assistant's tool list they appear as `group_Name` behind the connector's prefix, for example `reporter_CreateView`.

**Field notes.** Lines marked *Field note* come from dated probes (Jedox 2026.1, probes P0–P7 of 2026-10-29 and earlier dated probes). They are observations of a tool version, not product properties: when a call behaves differently, trust what you observe and say which note it outdates.

Each tool below includes an **example prompt** — something you can type in plain language. The assistant chooses the right tool; you do not need to name it yourself.

---

## Reporter tools — query and analyze data

These tools read cube values. Most business questions — totals, tables, top products, comparisons — are answered with reporter tools.

### `reporter/GetCubeDataResponse`

Returns a table from a cube in a single request. You choose which dimensions appear as slicers, rows, and columns, and can optionally filter rows by value, sort by a column, and limit how many rows come back.

**Supported:** One-shot reports; filtered and sorted tables; fixed slicer combinations.

**Not supported:** Step-by-step drill or pivot without sending a new request; keeping layout state between calls; top-N ranking in one dimension while other slicers stay fixed (use `GetTopElems` instead); ad-hoc calculated elements (use `AddViewCalculation` on an open view).

*Field notes (2026-10-29):*
- `limit` defaults to **1000 rows and 1000 is the maximum**; longer results are **cut without a message**. Page the request, narrow the rows, or read the total at the root instead of 1000 leaves.
- Rows come back in the dimension's element order, not in the order requested: map every value by `rows.elements[i].name`, never by position.
- A POV `elements` list takes one element; `alias` shows the element name (the attribute `Name` does not become the alias).

**Example prompt:** *"Show me a table of products and monthly Units for Europe in 2024 Actual, sorted by February descending, and only include rows where Units are greater than 5."*

---

### `reporter/GetTopElems`

Finds the top N items in one dimension by value while other coordinates stay fixed — for example, "top 3 products by Units in Europe."

**Supported:** Ranking up to 100 elements; returning values for the winning combinations; holding slicers on all other dimensions.

**Not supported:** More than 100 ranked items; ranking two dimensions at once; working without a valid parent/root element in the hierarchy.

**Example prompt:** *"What are the top 5 products by Units sold in Europe for All Years, Actual?"*

---

### `reporter/CreateView`

Opens an interactive view on a cube for the current conversation session. Returns the current layout: slicers (POV), rows, columns, values, and row/column counts.

**Supported:** Starting exploratory analysis; building a layout step by step; sharing state with other view tools (`MoveDimensionInView`, `SelectElements`, `ExpandCollapse`, `SortByColumn`, `AddViewCalculation`) in the same session.

**Not supported:** Saving a view permanently or reopening it in a different session; skipping this step when using the other view tools below.

**Example prompt:** *"Open the Sales cube in the Demo database so we can explore it interactively."*

---

### `reporter/MoveDimensionInView`

Places a dimension on slicers, rows, columns, or off the view. Use after `CreateView`.

**Supported:** Pivot-style layouts (e.g. Products on rows, Measures on columns, Region on slicers).

**Not supported:** Choosing specific elements (use `SelectElements`); expanding hierarchy nodes (use `ExpandCollapse`).

**Example prompt:** *"Put Products on rows, Measures on columns, and move Regions and Years to the slicers."*

---

### `reporter/SelectElements`

Sets which elements are active for a dimension on the current view — for example, Region = Europe, Version = Actual.

**Supported:** Changing slicers; selecting multiple slicer elements (values are summed); resetting a dimension to its default.

**Not supported:** Searching by name pattern (use `SearchElements` first); drilling into hierarchy (use `ExpandCollapse`).

**Example prompt:** *"Change the region to Europe and the version to Actual on the current view."*

---

### `reporter/ExpandCollapse`

Expands or collapses one consolidated element in the current view (drill down or up).

**Supported:** Exploring hierarchy one level at a time on rows, columns, or slicers.

**Not supported:** Expanding several elements in one step; changing slicer selections (use `SelectElements`).

**Example prompt:** *"Expand All Products on the rows so I can see the product breakdown."*

---

### `reporter/SearchElements`

Finds elements in a dimension whose names match a text pattern.

**Supported:** Looking up elements by partial name (e.g. products containing "Desk"); case-insensitive search; discovering exact element names before querying.

**Not supported:** Returning cell values or rankings; replacing a full element list when every element is needed (use `schema/DimensionListElements`).

**Example prompt:** *"Find all products in Demo whose name contains Desk."*

---

### `reporter/SortByColumn`

Sorts rows in the current view by a measure column. Use after `CreateView` with measures on columns.

**Supported:** Ascending or descending sort; limiting how many rows are returned; sorting on base (leaf) elements only.

**Not supported:** Sorting without an open view; sorting before the measure column is visible; the same fixed-slicer top-N pattern as `GetTopElems`.

**Example prompt:** *"Sort the current view by Units descending and show only the top 10 products."*

---

### `reporter/AddViewCalculation`

Adds a calculated element to a dimension on the current view — for example, a new measure `Margin` defined as `Revenue - Cost`. Use after `CreateView` when the target dimension is already on the view (slicers, rows, or columns).

**Parameters:**
- `name` — display name for the calculated element (must not match an existing element)
- `dimension` — dimension that contains both operands (e.g. `Measures`)
- `element1` — left operand (e.g. `Revenue`)
- `element2` — right operand (e.g. `Cost`)
- `operation` — `+`, `-`, `*`, or `/`; pass an empty string to remove all calculations on that dimension

**Supported:** Simple arithmetic between two elements in the same dimension; multiple calculated elements with distinct names; clearing all calculations for one dimension.

**Not supported:** Working without an open view; calculations across dimensions; names that match existing elements; complex formulas beyond one binary operation.

**Example prompts:**
- *"On the current view, add a calculated measure called Margin that is Revenue minus Cost."*
- *"Add Price per Unit as Revenue divided by Units on the Measures dimension in this view."*
- *"Remove all calculated measures from the Measures dimension on the current view."*

---

## Schema tools — explore the model (read-only)

These tools describe what exists in the OLAP model. They do not return cell values and do not change anything.

### `schema/RootListDatabases`

Lists all databases on the OLAP server.

**Supported:** Discovering which databases are available when the name is unknown. Optionally include system or userinfo databases via `list_system` and `list_userinfo`.

**Not supported:** Creating or modifying databases.

**Example prompt:** *"What databases are available on this server?"*

---

### `schema/DatabaseExists`

Checks whether a named database exists.

**Supported:** Confirming a database name before querying or building.

**Not supported:** Listing all databases (use `RootListDatabases`) or changing databases.

**Example prompt:** *"Does the Demo database exist on this server?"*

---

### `schema/CubeExists`

Checks whether a named cube exists in a database.

**Supported:** Confirming a cube name before querying or building.

**Not supported:** Listing cubes (use `DatabaseListCubes`) or modifying cubes.

**Example prompt:** *"Is there a cube called Sales in the Demo database?"*

---

### `schema/DimensionExists`

Checks whether a named dimension exists in a database.

**Supported:** Confirming a dimension name before further steps.

**Not supported:** Listing dimensions or elements.

**Example prompt:** *"Does the Products dimension exist in Demo?"*

---

### `schema/DatabaseListCubes`

Lists user cubes in a database (not system or special internal cubes).

**Supported:** Discovering which cubes are available when the name is unknown.

**Not supported:** Returning dimension order, cell data, or rules.

**Example prompt:** *"What cubes are available in the Demo database?"*

---

### `schema/DatabaseListDimensions`

Lists all dimensions in a database.

**Supported:** Discovering dimension names before building queries or models.

**Not supported:** Listing elements or returning values.

**Example prompt:** *"List all dimensions in the Demo database."*

---

### `schema/CubeListDimensions`

Lists a cube's dimensions in the order required for queries and data loads.

**Supported:** Getting the correct dimension order for tables, slicers, and bulk writes.

**Not supported:** Listing elements within those dimensions.

**Example prompt:** *"What dimensions does the Sales cube use, and in what order?"*

---

### `schema/DimensionListElements`

Lists all elements in a dimension (base and consolidated).

**Supported:** Verifying element names; listing everything in a dimension.

**Not supported:** Extra element metadata (use `DimensionListElements2` if needed); cell values.

**Example prompt:** *"List all elements in the Products dimension in Demo."*

---

### `schema/DimensionListElements2`

Like `DimensionListElements`, but may include additional metadata per element (type, parent/child counts), depending on server settings.

**Supported:** Richer element information when the plain list is not enough.

**Not supported:** Value-based ranking or cell data. Prefer `DimensionListElements` when only names are needed.

**Example prompt:** *"Show me the Products dimension elements in Demo with their types and parent/child counts."*

---

### `schema/ElementListConsolidationElements`

Lists parent (consolidation) elements that roll up a given element.

**Supported:** Walking up the hierarchy to see how a base element is grouped.

**Not supported:** Listing children or consolidation weights.

**Example prompt:** *"Which consolidated parents roll up the product Desktop L in Demo?"*

---

### `schema/DimensionSimpleTopListElements`

Lists root elements at the top of a dimension hierarchy (e.g. `All Products`, `All Years`).

**Supported:** Finding hierarchy entry points for drill-down or top-N queries.

**Not supported:** Ranking by numeric value — despite the name, this tool does not sort by cell values. Use `GetTopElems` for that.

**Example prompt:** *"What are the top-level root elements in the Years dimension in Demo?"*

---

### `schema/ElementListChildren`

Lists the direct children of one element.

**Supported:** One-level drill-down in a hierarchy (e.g. children of `All Products`).

**Not supported:** Deeper levels in one call; cell values or weights.

**Example prompt:** *"What are the direct children of All Products in the Demo Products dimension?"*

---

## Modeller tools — build and change the model

These tools create or update databases, dimensions, elements, cubes, rules, and cell values. They change live model data — use with care. Because they write to a live Jedox database, confirm structural changes and any cell write-back with the user before running them.

### `modeller/RootAddDatabase`

Creates a new database.

**Supported:** New normal, system, or userinfo databases.

**Not supported:** Deleting, renaming, or copying an existing database.

**Example prompt:** *"Create a new database called PlanningDB on the OLAP server."*

---

### `modeller/DatabaseAddDimension`

Adds a new empty dimension to a database.

**Supported:** Creating a dimension ready for elements.

**Not supported:** Adding elements in the same step; attaching the dimension to a cube (use `DatabaseAddCube`); a dimension type. *Field note (2026-10-29):* the tool takes only `database` and `dimension`; a type (`Time`, `Version`, `Account`, `Measure`, …) is set by an Integrator Dimension Load in `-dimensionType`.

**Example prompt:** *"Add a new dimension called Cost Centers to the PlanningDB database."*

---

### `modeller/ElementsCreate`

Creates elements in a dimension — flat leaves or a full hierarchy in one call when child lists are provided.

**Supported:** Numeric and string base elements; consolidation hierarchies with weights.

**Not supported:** Updating or deleting existing elements (use `Eupdate`); grouping under an existing parent without creating new elements (use `ElementSetChildren`).

*Field notes:* two levels work without `weights`; **three levels need `weights` parallel to `children`** (`[]` per leaf), or the call fails with "missing parameter : missing weight" (2026-09-09). A child must be created in the same call ("child … is not in elements list", 2026-10-20). Pass `weights` of the same shape whenever `children` is passed.

**Example prompt:** *"In PlanningDB, create numeric leaf elements CC100, CC200, and CC300 in the Cost Centers dimension."*

---

### `modeller/ElementSetChildren`

Creates a consolidation that groups existing child elements.

**Supported:** Building hierarchy levels bottom-up when children already exist: a **new** parent over existing elements (56 and 195 children in one call worked).

**Not supported:** Creating missing children; deleting elements; an **existing** parent. *Field note (2026-10-20, 2026-10-29):* on a parent that already exists the call fails with `MCP Error 2001 … element name is already in use` and changes nothing; add children to it with `Eupdate`, `append=1`. `weights` default 1.0.

**Example prompt:** *"Create a consolidation All Cost Centers in PlanningDB that groups CC100, CC200, and CC300."*

---

### `modeller/Eupdate`

Updates an existing element's type or child list.

**Supported:** Changing element type; replacing, adding, or removing children.

**Not supported:** Renaming elements; deleting elements entirely; updating many elements in one call.

*Field note (2026-10-29):* `append` decides what happens to the child list:
- `append=0`, the **default**, **replaces** the child list: children left out drop out of the sum and become orphans that keep their values;
- `append=1` appends the children given;
- `append=2` removes the children given (the elements stay).

So every "add a child" call passes `append=1`: `Eupdate(database="PlanningDB", dimension="Cost Centers", element="All Cost Centers", type="C", children=["CC400"], append=1)`.

**Example prompt:** *"Add CC400 as a child of All Cost Centers in PlanningDB without removing the existing children."* (→ `append=1`)

---

### `modeller/DatabaseAddCube`

Creates a new cube with an ordered list of dimensions.

**Supported:** New cubes when all dimensions already exist.

**Not supported:** Deleting cubes; changing dimension order after creation; loading data (use `SetdataBulk`).

**Example prompt:** *"Create a cube called Budget in PlanningDB using dimensions Years, Versions, Cost Centers, and Measures in that order."*

---

### `modeller/CubeRuleParse`

Checks a rule definition for syntax errors without saving it.

**Supported:** Validating rules before they are created.

**Not supported:** Saving the rule (use `CubeRuleCreate`); testing calculated results against live data.

**Example prompt:** *"Check whether this rule syntax is valid for the Budget cube in PlanningDB: `['Measures':'Revenue'] = ['Measures':'Units'] * ['Measures':'Price']`"*

---

### `modeller/CubeRuleCreate`

Creates a new calculation rule on a cube.

**Supported:** Adding rules with definition, comment, active flag, and position.

**Not supported:** Updating, deleting or activating an existing rule (no tool, 2026-10-14).

*Field notes:*
- `active` defaults to `true` (schema 2026-10-14, 2026-10-29): on a model someone reports from, pass `active: false` explicitly and let the user activate it.
- `position` (as `cookbook-rule-authoring` states it, probed 2026-10-09, confirmed 2026-10-27 at `-1` and `-2`): rules run in ascending position, a tie goes to the **older** rule, `0` appends at the end, and only a negative value (`-1`) gets ahead of an existing position-1 rule.
- The only MCP path that changes, deletes or activates existing rules is an Integrator **Rule Load, mode `update`**: it **replaces the whole rule set** of the cube; rules missing from its source are deleted and the kept ones come back with **new ids** (probe P5, 2026-10-29).

**Example prompt:** *"Add an active rule to the Budget cube in PlanningDB that calculates Revenue as Units times Price."*

---

### `modeller/CubeRules`

Lists all rules on a cube.

**Supported:** Reviewing existing rules before changes.

**Not supported:** Creating, updating, or deleting rules. *Field notes on `active`:* probe P5 (2026-10-29) read **0 in every state**, also while the rule calculated; a later read (2026-11-29, three databases, 12 rules) returned **1** for every calculating rule. The field is therefore not trusted on its own: `wss_model_profile.py` takes every rule as active when no rule of the cube reads 1 (fail safe), and leaves a rule out only when it reads 0 while others read 1. Prove a rule by reading a cell of its target area with `reporter/GetCubeDataResponse` (or by the `#` before the definition in a Rule extract `fromCube`).

**Example prompt:** *"Show me all calculation rules defined on the Sales cube in Demo."*

---

### `modeller/SetdataBulk`

Writes a batch of cell values in one call: **corrections, a driver cell, a seeded plan value**, not fact loads.

**Supported:** Numeric and string values on base cells; attribute values (`#_<Dim>` with `#_LANGUAGE` = `~`) and dimension properties (`#_#_DIMENSION_`).

**Not supported:** Fact loads (the payload is inline, so every cell costs context twice: a fact load goes through an Integrator **Cube Load**); bulk deletion of values; reading data back (use reporter tools); writing without correct dimension order and element names.

*Field notes:*
- `splash_mode` has no default in the schema: **pass `0`** (2026-10-29). Insert mode rejects consolidated coordinates: write base cells and let OLAP aggregate.
- A write onto a cell under a **`B:` rule** reports "1 cell(s) written", but the rule wins on read and the value sits hidden underneath (writing 0 removes it). Read `modeller/CubeRules` of the target area first, and read the cells back after the write (2026-10-29).

**Example prompt:** *"Correct the Units for Laptops in the Sales cube in Demo, Europe, Actual, December 2024, to 120."*

---

### General modeller limits — and what does delete

*Field note (2026-10-29):* no `modeller/*` or `etl/*` tool deletes a database, dimension, cube, element or rule. But several **Integrator loads delete**, none of them asks first, and **nothing has an undo**:

| Path | What it removes |
|---|---|
| `modeller/Eupdate`, `append=2` (or `append=0` with a shorter list) | children from a consolidation; the elements stay, as orphans with their values |
| Dimension Load, elements mode `update` | every element missing from the source, with its data |
| Dimension Load, mode `create` | the dimension, and the cubes that use it |
| Cube Load, mode `create` | the cube and every rule on it |
| Cube Load, mode `update` | all data of the cube before it loads the source |
| CubeSlice extract + Cube Load, mode `delete` | every cell of the slice the filters name |
| Rule Load, mode `update` | every rule missing from the source; the kept rules get new ids |

Plan and confirm structural changes before running modeller tools; before any of these loads, show the user what it will remove and say that it cannot be undone. Which load and mode to build with belongs to the skill that does the task (`build-model`, a model change (Jedox Experience builds new models and reports only; say so in plain words)).

---

## ETL tools

These tools work with Jedox ETL Integrator.

### `etl/GetProjectSummaries`

**Example prompt:** *"List all ETL Integrator projects on this server."*

---

### `etl/GetComponentConfigs`

**Example prompt:** *"Show me the configuration for the source component MyProject.sources.SalesDB in JSON."*

---

### `etl/GetComponentLocators`

**Example prompt:** *"What connection and extract components exist in the MyProject ETL project?"*

---

### `etl/GetComponentTypes`

Lists the valid component type names per scope (connections, extracts, transforms, loads, jobs, functions, variables), names only. Call it first, then `etl/GetComponentSchemas` for the types you need.

**Example prompt:** *"Which load types can an Integrator project use?"*

---

### `etl/CreateComponent`

Creates a new blank component. Required: `locator` (`Project.scope.Name`, or the project name alone) and `type`, taken from `etl/GetComponentTypes`.

**Example prompt:** *"Create a new blank RelationalTable extract called CustomerExport under MyProject.extracts."*

---

### `etl/CreateProject`

**Example prompt:** *"Create a new ETL project called DataWarehouse."*

---

### `etl/UpdateComponent`

*Field note (probe P6, 2026-10-29):* on the project locator it is rejected (`MCP Error 400: '<project>' is not a valid component locator`) and the project stays unchanged; update components by their own locator.

**Example prompt:** *"Update the MySQL connection in MyProject.connections.SourceDB to use host db.example.com and database sales."*

---

### `etl/RenameProjectComponent`

Renames a project or component by its locator; only the last segment of the locator changes. `updateReferences` defaults to true. With false, every reference to the old name breaks.

**Example prompt:** *"Rename MyProject.extracts.CustomerExport to CustomerExtract."*

---

### `etl/GetComponentSchemas`

**Example prompt:** *"What fields and types are required to configure a RelationalTable extract?"*

---

### `etl/TestComponent`

*Field note (2026-10-29):* `waitForTermination` defaults to `false`: pass `true` to get the result in the same call.

**Example prompt:** *"Test the connection MyProject.connections.SourceDB and tell me if it succeeds."*

---

### `etl/GetDataPreview`

*Field note (2026-10-29):* `lines` defaults to **20, maximum 200**, and longer output is **cut without a message**; page with `startLine`, which is **1-based** (startLine 0 and 1 both return row 1, 2 returns row 2; proven live 2026-11-18), so pages of 200 start at 1, 201, 401. Set `lines` to what you need to see (e.g. the number of groups you check, at most 200), never trust a short preview as complete.

**Example prompt:** *"Run a data preview on MyProject.sources.SalesDB and show me the first 50 rows."*

---

### `etl/ExecuteComponent`

Runs a load and writes its data to the database, so it needs the user's yes first.

**Supported:** Cube, CubeSliceCopy, Dimension and Rule loads.

**Not supported:** Running any other component type - a job answers "not a load" (live 2026-11-18): run its loads one by one in job order, or a person runs the job in Jedox Web; several related loads at the same time. Run one load, confirm with `etl/GetExecutionHistory` that it has finished, and stop the chain when a load fails.

**Example prompt:** *"Run the load MyProject.loads.Sales_Cube and tell me when it has finished."*

---

### `etl/GetExecutionHistory`

Paged run history of ETL components, optionally filtered by `projects` and `componentNames` (comma-separated). Page size 20 by default, at most 100.

**Example prompt:** *"Did the last run of MyProject.loads.Sales_Cube succeed?"*

---

## Tenant tools

Two session tools outside the four groups.

### `internal/GetSelectedTenant`

Returns the tenant this session is connected to, if any. It also works where the tenant cannot be changed.

### `internal/SetSelectedTenant`

Selects the tenant for this session. Not every environment allows it: check with `internal/GetSelectedTenant` first. The server cannot list tenants, so the tenant name comes from the user.

---

## Quick reference — which tool to use

| If you want to… | Use |
|-----------------|-----|
| Get a table in one request | `reporter/GetCubeDataResponse` |
| Drill and pivot step by step | `reporter/CreateView`, then the other view tools |
| Top N by value with fixed slicers | `reporter/GetTopElems` |
| Sort an open view | `reporter/SortByColumn` |
| Add a calculated element on an open view | `reporter/AddViewCalculation` |
| Find elements by name | `reporter/SearchElements` |
| List all elements in a dimension | `schema/DimensionListElements` |
| See a cube's dimension order | `schema/CubeListDimensions` |
| Find hierarchy top-level elements | `schema/DimensionSimpleTopListElements` |
| Check a rule before saving | `modeller/CubeRuleParse`, then `modeller/CubeRuleCreate` |
| Find valid ETL component types | `etl/GetComponentTypes`, then `etl/GetComponentSchemas` |
| Run a load and confirm it finished | `etl/ExecuteComponent`, then `etl/GetExecutionHistory` |
| Correct a few cells | `modeller/SetdataBulk` with `splash_mode` 0, then read them back; a fact load is a Cube Load |
| Add a child to an existing parent | `modeller/Eupdate` with `append=1` |
| Prove a rule works | Read a cell of its target with `reporter/GetCubeDataResponse`; `CubeRules.active` alone proves nothing (it has read 0 for calculating rules) |
| See or switch the Jedox tenant | `internal/GetSelectedTenant`, `internal/SetSelectedTenant` |

---

## Tips for working with an AI assistant

- Ask in **business terms** (product, region, measure, year) — you do not need to know internal parameter names or tool names.
- For **exploration and drill-down**, the assistant will use the interactive view tools in sequence within one session.
- For **simple tables or exports**, a single `GetCubeDataResponse` call is often enough.
- **Modeller and ETL write tools** change live configuration and data. Confirm before applying structural changes or writing back to the database.
- If a tool fails because the database, cube, or element does not exist, use **schema tools** first to discover valid names.

## Decision tree

| Situation | Do this | Reference |
|---|---|---|
| Data has to be read or analysed | Reporter tools | *Reporter tools* |
| Names of databases, cubes, dimensions or elements are unknown | Schema tools first | *Schema tools* |
| The model has to change | Modeller tools, after the user confirms the write | *Modeller tools* |
| Something has to be removed, or a load runs in `update` / `create` / `delete` mode | Name what the load removes and that there is no undo, then ask | *General modeller limits — and what does delete* |
| A read-back or preview shows fewer rows than expected | The 1000-row and 200-line caps cut silently: page, narrow or read at the root | *`reporter/GetCubeDataResponse`*, *`etl/GetDataPreview`* |
| An Integrator project has to be built or run | ETL tools | *ETL tools* |
| The tenant is unknown or has to change | Tenant tools | *Tenant tools* |
| Which tool for which question | Lookup table | *Quick reference* |
| A task has to be carried out end to end | Name the owning skill and hand over | `build-model`, `build-reports` |
