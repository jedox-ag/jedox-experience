#!/usr/bin/env python3
"""Compile a display report from a spec (2.0.0, fixes 3, 5 and 7). Replaces cloning a whole skeleton.

  python3 -I wss_compile.py REPORT.json PROFILE.json --mockup Report_Mockup.html   (Build step 3: the mockup to approve)
  python3 -I wss_compile.py REPORT.json PROFILE.json OUT.wss [--check-only]       (Build step 4: the report)

Why: retargeting a whole skeleton left its leftovers (sheet "Sales Dahboard", a "P&L Snapshot" frame, hidden rows,
old chart blocks, element names KPIGP / LegalEntity), forced wrong dimension pairs (Legal Entity -> Career_Level,
Customer -> Gender) and kept its translation keys (Strategic_WFP, 2026-11-18). The compiler starts from the
certified empty base (assets/base/Report_Base.wss, wss_base.py), copies only the certified components of
assets/components/library.json, and binds EVERY cube read from the spec and the live cube's own dimension order
(PROFILE.json from wss_model_profile.py) - no skeleton formula, dimension name or lookup key is inherited.

REPORT.json (texts are plain text - never #_Translations keys). Every key, with an example of each panel type.
SEVERAL CUBES (2026-11-23, confirmed in Jedox): "cube" is the report's main cube; any KPI or panel may carry its own
"cube" - without one it reads the profile's cube that holds its measures (the main cube first; INFO cubes: ...). Any
number of cubes, a row may mix them; the filters are shared by dimension NAME (a cube without a filter's dimension reads
it at its top); a measure only in several other cubes, a cube without the main cube's time / version dimension and a
look-alike dimension under another name are spec ERRORs that ask the user (split_cubes). Nothing is ever dropped:
{"database": "Sales_Demo", "cube": "Sales", "title": "Sales Overview", "crumb": "Sales · Monthly review",   # 3.0.0 (A20): the
 # breadcrumb shows the filter selections ("2026 | Budget | Actual 2025 | ACME Germany GmbH", =rngReportTitle) - "crumb" is not shown
 "brief": {"decision": "the sales director reviews monthly whether sales are on plan",            # REQUIRED (item 14)
           "questions": [{"id": "Q1", "text": "Are we on plan?"}, {"id": "Q2", "text": "Which month and entity?"}],
           "semantics": {"Price": "ratio", "Headcount": "closing", "*": "sum"}},                    # sum|closing|average|ratio
           # 3.0.0 (2026-12-01) every brief records each question's chart from the catalogue and the build style:
           # {"id": "Q2", ..., "asks": "What matters most?", "charts": ["pareto"]}, "build_style": "native+widgets" -
           # a chart panel whose type its question does not record is refused (wss_chart_choice.check); an older
           # report.json only with the user's "chart_choice_waived": "<reason>"
 "nav": [{"text": "Sales Planning", "path": "//Models/.../Sales Planning"}],                       # <= 3 header buttons; path optional
 "filters": [{"role": "time", "var": "varPeriod"},                          # a period: @varPeriod (never varMonth = a year)
             {"role": "version", "var": "varVersion"},                       # opens on Budget when it holds the data
             {"role": "comparison", "var": "varComparison", "actual": "Actual"},   # "actual" only if the Actual version has
                                                                             # another name; "prior_year": [...] names the versions
                                                                             # read from the year before when "Forecast" is not in
                                                                             # their names (default: Actual + every forecast);
                                                                             # "default": "Forecast 3+9" opens on that version
                                                                             # (ERROR when not in "list" or without data)
             {"dim": "Legal Entity", "var": "varEntity", "root": "Total Group"}],   # + "visible": "=@varView=\"Detail\""
             # (opt-in) shows that ComboBox only while TRUE (references/panel-options.md, Views)
             # every filter is LABELLED with its live dimension's name (Month, Version, Legal Entity - user rule 2026-11-21);
             # a "label" that differs is a spec ERROR; the comparison is "Comparison" (its own word allowed)
 "fixed": {"Value Type": "Adjusted"},                                       # pins (else the profile's top / pov)
 "kpis": [{"title": "Revenue", "measure": "Revenue", "q": "Q1"}, {"title": "Cost", "measure": "Variable cost", "cost": true, "q": "Q1"}],
 "rows": [{"layout": "1-up | 2-up | wide+narrow | narrow+wide | 3-up", "panels": [ ...one panel per card... ]}]}
Views (3.0.0, E3, opt-in): "views": {"var": "varView", "list": ["Overview", "Detail"], "default", "label": "View"} = one
more ComboBox in the filter bar; a row with "view": "Detail" (or a list of views) shows only while that view is selected
(the canvas row's visibility formula =IFERROR(@varView="Detail",TRUE), the Overview Dashboard pattern - an error shows
the row, field note #6); rows without "view" always show.
Panels (every panel has "title" and "q"; "height" in px optional; a bridge, an element chart or a heatmap may carry
"labels": {element: "short text"} where a Name is too long for its slot - --mockup lists those - or (3.0.0, D30, opt-in)
"short_labels": true | N: the compiler shortens every Name that does not fit its slot (or N characters); series are coloured by
scenario: Actual navy, Budget grey, Forecast purple ... - charts by the filters' opening values, the widget live):
  chart   {"type": "column|bar|stacked|stacked100|line|area|doughnut", "measure": M, "x": "months" | {"dim", "elements"},
           "series": ["version", "comparison", "prior"]}   - "x" may list measures ({"dim": <measure dim>, "elements"}; no
           "measure" then); measures more than x1000 apart are refused (item 15; "scale": "accept" on the user's word)
  table   {"type": "table", "rows": {"dim", "elements"}, "columns": "months" | "versions", "measure": M (rows not measures)}
          a TREE table (expand / collapse, read-only): "rows": {"dim", "root", "level" (opens to this depth, default: fully
          open)} - always TOP DOWN and in CONSOLIDATION order (PALO.SORT criteria 4, 2026-11-23); a tree taller than 600 px
          fully expanded gets Freeze panes on its header rows, Max height 600 (tables and planning grids alike) and its columns leave the
          16 px scrollbar room (fit_scroll; a NOTE when only the full card fits); "parents_below" is a spec ERROR (import 2026-11-21: Jedox
          mis-drew a drillable, indented tree in that order - the first group lost its indent, the last group's lines hid)
          a MEASURES table (2026-11-21, what a reader compares per member): "columns": "measures", "measures": [2..5],
          "rows": a tree or a list over another dimension than the measures; blocks Version | Comparison | Var. % (the
          version only without a Comparison filter), each block the measures; header = the version + its year (merged
          across the block's columns - Jedox does not run a header on over empty cells, import 2026-11-30), then the
          measure Names; "labels": {measure: "short text"} shortens a long measure Name
          every table NAMES what it shows: rows over another dimension than the measures get the measure Name in the
          header ("Revenue"), every version column its year; every number in FULL (user 2026-11-23: 1,100,000 - never 1.1
          with "M" in the header): amounts, units and FTE without decimals, prices / rates two (10.52), a % measure 0.0 %
          (table_format); every column as wide as the largest value any filter can show (col_needs), the 12 months one width
          every read-only table has the statement look: light header with a navy rule, hairline rows, the row-type shade
          (group total / result / final total, from the hierarchy weights) + bold, full numbers, zero blank, every cell
          LOCKED (a bare PALO.DATAC: drill-through, data insights work; Jedox takes no typing in a locked cell in User
          Mode), the table filling its card; every table (and planning grid) ALONE on its own sheet Table1, Table2 ...
          (a DynaRange inserts whole sheet rows - a chart anchored across them stretched, import 2026-11-21); the native
          charts and their sources on the sheet "Chart" (a report without charts has none)
          EVERY table is a DynaRange that follows the filters (user 2026-11-23): listed "elements" become the tree of
          their lowest common consolidation ("INFO tree: built as a DynaRange"); a table whose row dimension has a
          filter opens at the filter's selection; "fixed": true, rows in no common tree and a tree mixing kinds of
          number are spec ERRORs that ask the user; only a FLAT dimension (no consolidation) keeps its listed rows
          STACKED blocks (opt-in, 2026-11-24): "rows": {"dim", "blocks": [{"root": "Revenue"}, {"root": "Cost of Sales"},
          {"root": "Operating Expenses", "level": 1}]} - one one-row DynaRange per block on adjacent rows, each its own tree
          (the OPEX Planning skeleton's pattern); 2 to 6 consolidations whose trees do not overlap, columns "months" or
          "versions", no filter on the row dimension, read-only tables only - anything else is a spec ERROR
          OPT-IN table options (3.0.0 chunk 2 - only when the user asks; references/table-options.md):
          NESTED rows "rows": {"dim", "root", "level", "nest": {"dim", "root", "level"}} - a section per outer element (a bold
          title row, the inner tree, a spacer; two nested vertical DynaRanges, KB pattern); 3 levels (Round G+J, wss_tk):
          "nest" inside "nest" - level 1 = fixed sections ("elements" or "root"), each the nested pair; 4+ = spec ERROR;
          "collapsed": true - a tree table that opens at its root (Round G+J); "month_dynarange": true - the months
          as ONE horizontal DynaRange from the selected period (the year, its quarters, its months); "hide_empty": true -
          only rows with data (PALO.DFILTER on the values' coordinates; months tables); a filter's "hide_empty": true +
          "measure" - the ComboBox lists only elements with data (nest_check, table_opts_check say what is refused)
          "totals": true (columns "months"): the year totals after the 12 months - FY <version> | FY <comparison>
          "variance": true (columns "versions", or "months" with "totals"; a Comparison filter): Var. | arrow | Var. % after
          the two version / year-total columns -
          the arrow shows the direction (up / down / flat < 0.05 %), green = good, red = bad, amber = flat; a line entering the
          top of the measure hierarchy with weight -1 (a cost) is good when it goes down; other dimensions: "cost": true
  heatmap {"type": "heatmap", "measure": M, "rows": {"dim", "elements"} (<= 15), "x": "months" | {"dim", "elements"} (<= 13)}
  bridge  {"type": "waterfall", "walk": {"dim" (default the measure dimension), "start", "steps": [...] (<= 12),
           "subtotal": {"after": STEP, "element": E | "label": TEXT}, "end"}, "measure": M (only when dim is not the measure
           dimension)}  or  {"type": "waterfall", "variance": {"measure": M, "by": {"dim", "elements"}}}; "residual": true |
           false, "cost": true. Signs come from the consolidation weights: raw.json "hierarchy" of the walk / "by" dimension.
  widget  {"type": "trend", "measure": M}  or  {"type": "tabs", "measure": M, "views": [{"view": "trend", "label": "Trend"},
           {"view": "variance", "label": "Variance"}, {"view": "bars", "label": "By Entity", "by": {"dim", "elements"}}]}
  what-if (3.0.0, D29, opt-in - only when the user asks): {"type": "whatif", "sales": M, "discount": M, "cost": M, "volume": M,
           "levers": {"volume": 20, "price": 10, "discount": 5, "cost": 10}, "net_label", "profit_label"} - sliders on the
           selection's own numbers, DISPLAY ONLY (nothing is written); a card of at least 540 px
  comment (3.0.0, D29, opt-in): {"type": "commentary", "measure": M, "by": {"dim", "elements"} (<= 12), "volume": M,
           "margin": {"sales": M, "profit": M}, "cost": true} - sentences computed from the feed alone, against the comparison
  attributes (Round D, opt-in): {"type": "attributes", "rows": {"dim", "root"}, "attributes": [<proved attributes>],
          "labels", "language": "~" | "user"} - an attribute editing screen (references/panel-options.md)
  buttons (Round D, opt-in, any panel with a title): "buttons": [{"text", "path" | "set": {"var", "value"} | "close": true}]
          - up to 3 in the panel header (references/panel-options.md)
  custom  (3.0.0, D28, opt-in): {"type": "custom", "html": "my_widget.html" (next to the report json), "feed": [{"tag": T,
           "measure": M, "series": "version" | "comparison", "at": {dim: element}} | {"tag", "label": "version" | "comparison"}
           | {"tag", "text": "..."} | {"tag", "caption": {"dim", "element"}}]} - the user's own widget HTML, the compiler writes
           its feed (tag | value from row 25, every measure a bare read that follows the filters)
  planner (3.0.0, opt-in): {"type": "planner", "cube": "Pricing", "dim": "Products", "measures": [1-4], "version", "reference",
           "fixed", "labels"} - the certified write-back Planner: the values of the element the "dim" filter selects in a cube
           without time, written with no splash through the guarded pattern (references/panel-options.md)
  input   (3.0.0, opt-in, references/planning-compile.md: "splash" "like" / "copy_if_data" (E4), "year_picker" (D27))
          {"type": "input", "rows": {"dim", "root"} (a DynaRange) | {"dim", "elements"}, "measures": [typed], "show":
           [calculated], "lock_attribute": "Actual Months", "splash": {"cells": "year" | "months" | "all", "measures": [...]}}
          a planning grid is a DynaRange too (user 2026-11-23): listed "elements" become the tree of their lowest common
          consolidation, opened down to the deepest listed row ("INFO tree: input panel ... built as a DynaRange");
          "fixed": true, rows in no common tree, a dimension without a profiled hierarchy and "root" together with
          "elements" are spec ERRORs that ask the user; only a FLAT dimension (no consolidated element) keeps its listed rows
          LINE ITEMS as rows (2026-11-23): "rows": {"dim": <the MEASURE dimension>, "root"} and no "measures" / "show" -
          one DynaRange over the line items (Cost Type, PnL Account, KPI), no measure column, every other dimension from
          its filter; each row locks by itself: base items typed where no cube rule calculates them for the selected
          version, subtotals and rule rows grey and read-only (Opex / cost center planning: rows = Cost Type)
          EVERY COORDINATE (Round E): from the rows, a page ComboBox or a pin shown in the header (" · Customer 331");
          a grid "fixed" over a page filter and a written consolidation no filter selects are spec ERRORs
          ("allow_splash": true when planning the total is meant) - give the grid a ComboBox per written dimension
  Real example files: tests/p1/compile/*.json.
Run it as: python3 -I wss_compile.py REPORT.json PROFILE.json --mockup Report_Mockup.html   (the mockup to approve, and
  Report_Mockup.layout.json = the approved geometry for wss_check_all.py --mockup), then the same REPORT.json to OUT.wss.
Checks BEFORE anything is built (ERROR, exit 1): cube and dimensions exist in the profile; every element exists; every
measure is an OFFER measure (has data); version defaults and lists hold data; a KPI needs the database dimension list
(raw.json "db_dimensions") for its ViewXML ids; the time naming is known; layouts and panel counts match.
Then: base -> components -> Chart sheet + one sheet per table (every read the BARE Jedox formula PALO.DATAC(rngDB,"<cube>",
<coordinates in cube order>) - never wrapped in N() or &""; tables in full numbers, charts and KPI cards scaled) ->
filters, KPI cards, charts, plain-text titles -> workbook open event sets every filter default -> --layout on the grid -> wss_validate.py. Run wss_formula_test.py next (Build
step 7). The comparison (rngCmpPeriod): Actual and every forecast from the year before, every other version from the
same year; rngCmpYearTag / rngVerYearTag put the year after every version name (KPI comparison line, legends, headers),
and " 2026 (Jan–Jun)" when that Actual year is only partly loaded and a YEAR is selected (the profile's actual_months;
with several cubes only where every cube the report uses agrees). A KPI card's comparison caption keeps the plain year
(rngKpiYearTag, the tag without the range - it does not fit a 240 px card; "INFO year:" says so for the brief).
A % KPI card's pp line that cannot fit even with the short version name takes the short year " ’26" (rngKpiYearTagS, only
for those comparison versions; import 2026-12-07).
VISUAL KIT (2026-12-06, wss_kit.py, only when the brief records "visual_kit"): "auto" adds the screen pattern's light
features (headings + live subtitle, clean bars, markers + guide; at most 4; never "Last refresh", user 12-07), "off" none.
FINALISE OPT-INS (2026-12-03, wss_story.py, only when used): a panel {"type": "kpi_stack", "title", "kpis": [2-3 KPI cards]}
in a narrow / 3-up card; top-level "subtitle", "refresh": true, "kpi_chain": true; a row "heading" + "subtitle" (text or
true = live); a panel "hint". A native chart's series keep the colours of the opening versions ("INFO colours:").
NATIVE CHART TECHNIQUES (Round G+J 2026-12-03, wss_native.py, only when used; references/native-charts.md): "type":
"column_line" (columns + a line on a second axis), "type": "bubble", "compare": "markers", "look" / "chart_look": "clean",
a waterfall's "bridge": "stacked", a months table's "heat"; every native "bar" lists its members top-down (bar_top_down).
TIME-AXIS TABLE (smart grid part A, 2026-12-06, wss_grid.py, only when used; references/panel-options.md): a read-only tree
table with "columns": "time" - ONE horizontal DynaRange over the time tree, fitted at compile time: the whole year (D25),
a zoom (the year + a band level + the selected band element's children, regex in Parameter rngGridRx_<tag>) or a spec
ERROR naming the width; "INFO time axis" says which. A WEEK model (wss_time.is_week) refuses every months-only feature.
BALANCE SHEET GRIDS (smart grid part B, 2026-12-06, wss_bs.py, only when used or when the profile records balances;
references/panel-options.md): a read of a balance element (the profile's "balance": rules that return CONTINUE() on a
consolidated time element and carry the value forward: _YTD, the year's first period, the previous period) at a time
element that can be consolidated is a spec ERROR; the time filter's "base": true lists only months (weeks) and opens on
the latest Actual month (weeks: the year's last week); "columns": "members" ({"members": {"dim", "elements"},
"measure"}) is the measures table over a non-measure dimension; a panel "show":
{"label", "block": "comparison"} adds a header CheckBox and HIDECOLUMN over the comparison and Var. % columns (the
widths are those of the shown state).
WORKER D (2026-12-07, user import): a week model's time filter opens on the profile's CURRENT period and the zoom always
opens a focus period's weeks (rngGridFocus_<tag>, DynaRange level = the zoom's depth); "columns": "monthly" (wss_bs.py)
is the monthly balance sheet - the year and Jan .. Dec, each a group of "members", balances at base months (Opening = the
first month, Closing = the last), a "version_view" Monthly View CheckBox, "compact" quarters; wider than its card it
scrolls sideways (Freeze panes: the row Names column and the header frozen - import must prove it).
PLANNING ACROSS TIME (2026-12-07, wss_plan.py, only when an input panel says "columns": "time" | "monthly";
references/panel-options.md, *Planning across time*): the time-axis table and the monthly members grid as planning grids -
ONE typed measure ("measures": [M]), rows a tree, open at every level (parents and consolidated periods splash; a rate /
price only on base cells; a time lock attribute closes forecast periods only), never Actual, a rule-calculated cell for the selected version (per version and filter, from the profile's rules) or a
period closed by "lock_attribute" (a version attribute counting closed months, or a time attribute such as #_Week
"Actualised"); on the time axis a hidden helper row (=HIDEROW(TRUE())) under the rows' template decides each cell and the
Input / Adjusted layer it reads. LINE ITEMS OVER TIME (2026-12-08): rows = the measure dimension (no "measure(s)") on the
time axis and the monthly members, read-only or planning - each row its own measure: its number format (a CF number format
per other format, li_formats), its lock (wss_plan.li_check: the closed items of the selected version in one hidden cell,
a rule row grey, a rate row on base periods only, a subtotal open only where it can splash). B1 (2026-12-07): the filter bar keeps the spec's own filter order; a filter's "fit": true
widens its ComboBox to its longest Name; a monthly grid's row column is capped at 360 px (code + short Name with "…").
"""
import html, json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wss_ops as O  # noqa: E402
import wss_time as T  # noqa: E402
import wss_layout as L  # noqa: E402

BASE = os.path.join(HERE, '..', 'assets', 'base', 'Report_Base.wss')
LIB = os.path.join(HERE, '..', 'assets', 'components', 'library.json')
WIDGET_HTML = os.path.join(HERE, '..', 'assets', 'widgets', 'jx-chart-widget.html')   # the certified DB-fed chart widget
SKEL = os.path.join(HERE, '..', 'assets', 'skeletons')
SCEN = {'version': '#20355F', 'comparison': '#9CA3AF', 'prior': '#ED1979'}   # by role: only when the version is no known scenario
# design tokens: series are coloured BY SCENARIO (ui-spec section 5, Global standard 4) - Actual navy, Budget grey ...
SCEN_TOKENS = [(re.compile(r'(?i)^(actuals?|ist)$'), '#20355F'), (re.compile(r'(?i)^(budget|plan)$'), '#9CA3AF'),
               (re.compile(r'(?i)^(forecast|fc|prognose)\b'), '#543889'), (re.compile(r'(?i)^best'), '#16A34A'),
               (re.compile(r'(?i)^worst'), '#DC2626'), (re.compile(r'(?i)^(strategic|target|ziel)'), '#ED1979')]
NON_SCEN = ['#20355F', '#ED1979', '#9CA3AF', '#543889']
COLOUR_WORD = {'#20355F': 'navy', '#9CA3AF': 'grey', '#543889': 'purple', '#16A34A': 'green', '#DC2626': 'red', '#ED1979': 'pink'}


def scen_color(el):
    return next((c for rx, c in SCEN_TOKENS if el and rx.match(str(el))), None)


def series_colors(m, series):
    """one colour per series of a chart, by the scenario its filter opens on (Budget grey, Actual navy ...); the prior
    year of the version is pink. A colour already taken, or a version that is no scenario, falls back by role."""
    dv = (m.f_by_role.get('version') or {}).get('default'); dc = (m.f_by_role.get('comparison') or {}).get('default')
    out = []
    for s_ in series:
        c = SCEN['prior'] if s_ == 'prior' else scen_color(dc if s_ == 'comparison' else dv) or SCEN.get(s_, NON_SCEN[0])
        if c in out: c = next((x for x in NON_SCEN if x not in out), c)
        out.append(c)
    return out


def scen_color_f(m, var, fallback):
    """a feed formula that gives the scenario colour of whatever the filter selects (the widget follows the filter)."""
    f = '"%s"' % fallback
    for el in reversed(m.els.get(m.vdim) or []):
        c = scen_color(el)
        if c: f = 'IF(%s="%s","%s",%s)' % (var, str(el).replace('"', '""'), c, f)
    return '=' + f
POINT_COLORS = ['#20355F', '#ED1979', '#9CA3AF', '#543889', '#16A34A', '#F59E0B', '#637381', '#B2135B']
CHART_KIND = {'column': 'column', 'bar': 'bar', 'stacked': 'stacked', 'stacked100': 'stacked100', 'line': 'line', 'area': 'area',
              'doughnut': 'doughnut', 'pie': 'doughnut', 'waterfall': 'waterfall', 'heatmap': 'heatmap', 'trend': 'trend', 'tabs': 'tabs'}
DOUGHNUT_SHORT_H = 200   # import 12-04: below this chart height a doughnut gets its legend on the right and no slice labels
LAYOUT_N = {'1-up': 1, '2-up': 2, 'wide+narrow': 2, 'narrow+wide': 2, '3-up': 3,
            'hero': 1, 'split-narrow': 3, 'split-wide': 3, '4-up': 4}   # Round J (opt-in): wss_layout.layouts, wss_screen.py


class SpecError(Exception):
    pass


def col(n): return L.colname(n)


def esc(s): return html.escape(str(s), quote=False)


# ------------------------------------------------------------------ resolve the spec against the profile
class Model:
    def __init__(self, spec, prof):
        self.spec, self.prof = spec, prof
        self.err = []
        cube = spec.get('cube')
        cubes = prof.get('cubes') or {}
        if cube not in cubes:
            raise SpecError('cube "%s" is not in the model profile (cubes: %s) - profile it first (wss_model_profile.py)' % (cube, ', '.join(cubes) or 'none'))
        self.c = cubes[cube]; self.cube = cube
        self.dims = self.c['dims']
        self.roles = self.c['roles']
        self.els = {d: prof['elements'].get(d) or [] for d in self.dims}
        self.tdim, self.vdim, self.mdim = self.roles['time'], self.roles['version'], self.roles['measure']
        miss = [k for k, d in (('time', self.tdim), ('version', self.vdim)) if not d]
        if miss:   # 3.0.0 (A6): the profile reads such a cube; a report opens on a period and a version
            raise SpecError('cube "%s" has no %s dimension (model profile: %s) - a compiled report opens on a period and a version; '
                            'ASK THE USER which cube the report is on - this cube\'s measures can sit on it as a second cube when its '
                            'dimensions match' % (cube, ' and no '.join(miss), ' x '.join(self.dims or [])))
        self.pat = (prof.get('time') or {}).get(self.tdim)
        if not self.pat or self.pat.get('unknown'):
            self.err.append('time naming of %s is unknown - answer the question first (plan "time_pattern")' % self.tdim)
        self.db_dims = prof.get('db_dimensions')

    def has(self, dim, el):
        return el in self.els.get(dim, [])

    def need(self, dim, el, what):
        if dim not in self.dims: self.err.append('%s: dimension "%s" is not in cube %s (%s)' % (what, dim, self.cube, ', '.join(self.dims))); return False
        if not self.has(dim, el): self.err.append('%s: "%s" is no element of %s' % (what, el, dim)); return False
        return True

    def measure_ok(self, m, what):
        if not self.need(self.mdim, m, what): return
        if m in self.c.get('text_measures', []):   # 3.0.0 (A5): a string element - comments, no number
            self.err.append('%s: measure "%s" is a TEXT measure (a string element: comments) - a KPI, chart, heatmap or number column '
                            'cannot show it; pick one of the OFFER measures: %s' % (what, m, ', '.join(self.c['offer'][:8])))
        elif m in self.c.get('empty_measures', []):
            self.err.append('%s: measure "%s" has no data anywhere (model profile EMPTY) - pick one of the OFFER measures: %s'
                            % (what, m, ', '.join(self.c['offer'][:8])))


def kpi_ids(m):
    """{dimension: ViewXML id} of a KPI card: the live ids read from a saved view (profile "dimension_ids", 3.0.0 A7)
    when there are any, else the position in schema_DatabaseListDimensions (right on a young database, wrong where
    dimensions were deleted - a live model: Version 63 by position, 49 live)."""
    ids = m.prof.get('dimension_ids') or {}
    if ids: return {d: ids[d] for d in m.dims if d in ids}
    return {d: i for i, d in enumerate(m.db_dims or [])}


def year_expr(pat, ref):
    """the year (text) of whatever a period variable holds - year, quarter or month - in the model's naming."""
    temps = [pat.get(k) for k in ('year', 'quarter', 'month') if pat.get(k)]
    if all(t.endswith('{yyyy}') for t in temps): return 'RIGHT(%s,4)' % ref
    if all(t.startswith('{yyyy}') for t in temps): return 'LEFT(%s,4)' % ref
    return None


def tree_els(prof, dim, root):
    """a tree table's rows: the root and every descendant in hierarchy order (parents above children), "~" left out."""
    h = (prof.get('hierarchy') or {}).get(dim) or {}
    out = []
    def walk(e):
        if str(e).startswith('~') or e in out: return
        out.append(e)
        for c in (h.get(e) or {}).get('children', []): walk(c)
    walk(root)
    return out


def auto_tree_root(prof, dim, els):
    """the tree a fixed list sits in: (root, level) - the lowest element every listed row is (or sits under), and the
    level that opens down to the deepest listed row - or (None, reason)."""
    h = (prof.get('hierarchy') or {}).get(dim) or {}
    if not h: return None, 'no hierarchy of %s in the profile' % dim
    def ups(e):
        out, cur = [e], [e]
        while cur:
            nxt = []
            for x in cur:
                for par in (h.get(x) or {}).get('parents', []):
                    if par not in out: out.append(par); nxt.append(par)
            cur = nxt
        return out
    common = None
    for e in els:
        a = set(ups(e)); common = a if common is None else common & a
    if not common: return None, 'the rows sit under no common top'
    common = {c for c in common if (h.get(c) or {}).get('children')} or common   # a tree opens from a consolidation
    def depth_below(top, e):
        lvl, cur, seen = 0, [top], {top}
        while cur:
            if e in cur: return lvl
            nxt = [c for x in cur for c in (h.get(x) or {}).get('children', []) if c not in seen]
            seen.update(nxt); cur = nxt; lvl += 1
        return None
    # the lowest common element: the one deepest under the others
    root = max(common, key=lambda c: sum(1 for o in common if o != c and depth_below(o, c) is not None))
    lv = max((depth_below(root, e) or 0) for e in els) + 1
    return root, lv


def auto_trees(m, spec, prof):
    """EVERY read-only table is a DynaRange (user 2026-11-23: "It always need to be dynamic and links with the comboboxes"):
    a listed set of rows becomes the tree of their lowest common consolidation (every member under it, expand / collapse),
    and a table whose row dimension has a filter opens its tree at the FILTER'S selection (Total Group -> every entity,
    one entity -> only it; `_follow`), sized for the filter's whole tree. The compiler never falls back to a fixed list:
    "fixed": true, rows in no common tree, a dimension without a profiled hierarchy and a tree that mixes kinds of number
    (a DynaRange row has one number format) are spec ERRORs that ask the user."""
    m.auto_tree_info = []
    fdim = {}
    for f in spec.get('filters') or []:
        if f.get('dim') and f.get('var') and not f.get('role'): fdim[f['dim']] = f
    for row in spec.get('rows') or []:
        for p in row.get('panels') or []:
            r_ = p.get('rows') if isinstance(p.get('rows'), dict) else None
            if p.get('type') == 'input' and r_:
                auto_input_tree(m, p, r_, prof, fdim); continue
            if p.get('type') != 'table' or not r_: continue
            dim = r_.get('dim'); what = 'table "%s"' % p.get('title')
            if dim not in m.dims: continue                                       # the spec check names the bad dimension
            if r_.get('fixed'):
                m.err.append('%s: "fixed": true - a fixed list is never built: every table is a DynaRange that follows the filters '
                             '(user 2026-11-23). Drop "fixed"; if only these rows may show, ASK THE USER' % what); continue
            if not r_.get('_tree'):
                els = list(r_.get('elements') or [])
                if not els or not all(m.has(dim, e) for e in els): continue      # the spec check names the bad element
                root, lv = auto_tree_root(prof, dim, els)
                types_ = (prof.get('types') or {}).get(dim) or {}
                if root is None and lv.startswith('no hierarchy') and types_ and not any(t == 'consolidated' for t in types_.values()):
                    # a FLAT dimension (no consolidated element in the model): there is no tree to open - the listed rows
                    # are all it has, so the table lists them (said in one line; nothing to follow, nothing to expand)
                    m.auto_tree_info.append('%s: %s has no hierarchy in the model (no consolidated element) - the %d listed rows '
                                            'are shown as they are; there is no tree to expand' % (what, dim, len(els)))
                    continue
                if root is None:
                    m.err.append('%s: its rows cannot be one DynaRange (%s) - %s' % (what, lv, (
                        'add the hierarchy of %s to raw.json "hierarchy" (schema_DimensionListElements2) and rebuild the profile' % dim)
                        if lv.startswith('no hierarchy') else 'ASK THE USER: one table per tree, or a "root" that holds them all'))
                    continue
                r_.update({'root': root, 'level': r_.get('level') or lv, '_tree': True, '_auto_from': els})
                m.auto_tree_info.append('%s: built as a DynaRange from %s (opens %d levels, top down) - it lists every member under '
                                        '%s, not only the %d named rows' % (what, root, r_['level'], root, len(els)))
            filt = fdim.get(dim) if not r_.get('_blocks') else None   # stacked blocks: rows_checks refuses a filter on their dimension
            if filt:   # the tree opens at the filter's selection; sized and typed for the filter's whole tree
                froot = filt.get('root') or (m.prof.get('top') or {}).get(dim) or r_.get('root')
                if froot and froot in ((prof.get('hierarchy') or {}).get(dim) or {}):
                    if froot != r_.get('root'):
                        m.auto_tree_info.append('%s: its tree follows the %s filter (@%s) - it opens at the selected element, '
                                                'not at %s' % (what, dim, filt['var'], r_.get('root')))
                    r_['root'] = froot
                r_['_follow'] = '@' + filt['var']
            if not r_.get('_blocks'): r_['elements'] = tree_els(prof, dim, r_['root'])
            nst = r_.get('nest') if isinstance(r_.get('nest'), dict) and r_['nest'].get('_ok') else None
            if nst:   # 3.0.0 (D24): the inner tree - it follows a filter on its dimension as the outer tree does
                nf = fdim.get(nst['dim'])
                if nf:
                    nroot = nf.get('root') or (m.prof.get('top') or {}).get(nst['dim']) or nst['root']
                    if nroot in ((prof.get('hierarchy') or {}).get(nst['dim']) or {}):
                        if nroot != nst['root']:
                            m.auto_tree_info.append('%s: its inner %s tree follows the %s filter (@%s) - each section opens at the '
                                                    'selected element, not at %s' % (what, nst['dim'], nst['dim'], nf['var'], nst['root']))
                        nst['root'] = nroot
                    nst['_follow'] = '@' + nf['var']
                nst['_els'] = tree_els(prof, nst['dim'], nst['root'])
            # one DynaRange row = one number format: a tree over the measure dimension must not mix KINDS of number
            def kind_(e):
                if COUNT_RX.search(e) and not rate_like(m, e): return 'count'
                if rate_like(m, e) or re.search(r'(?i)%|percent', e): return 'ratio'
                return 'amount'
            fm = {kind_(e) for e in r_['elements']} if dim == m.mdim else set()
            if len(fm) > 1:
                m.err.append('%s: its tree under %s mixes kinds of number (%s) and a DynaRange row has ONE number format - ASK THE '
                             'USER: one table per kind (amounts / counts / rates), or a "root" whose tree holds one kind'
                             % (what, r_['root'], ', '.join(sorted(fm))))


def auto_input_tree(m, p, r_, prof, fdim=None):
    """a PLANNING grid is a DynaRange too (user 2026-11-23: "every table is a DynaRange", planning included): listed rows
    ({"dim", "elements"}) become the tree of their lowest common consolidation (auto_tree_root), opened down to the
    deepest listed row - the grid then takes the DynaRange planning path of rows {"dim", "root"} unchanged (expand /
    collapse, an entry on a parent splashes, a C:-rule measure open on base rows only, the root from the row dimension's
    filter). "fixed": true, rows in no common tree and a dimension without a profiled hierarchy are spec ERRORs that ask
    the user (as for tables); only a FLAT dimension (no consolidated element) keeps its listed rows (the fixed-list grid).
    With a filter on the row dimension the grid opens at the filter's selection (input_block) - as for tables, it is then
    sized for the filter's whole tree (its root) and said in a second INFO line."""
    dim = r_.get('dim'); what = 'input panel "%s"' % p.get('title')
    if r_.get('root') and r_.get('elements'):   # M4 (review 2026-11-23): never silently the fixed list of "elements"
        m.err.append('%s: an input panel gives "root" OR "elements", not both - a fixed list is never built (ASK THE USER which rows)' % what)
        return
    if dim not in m.dims: return                                          # the spec check names the bad dimension
    if r_.get('fixed'):
        m.err.append('%s: "fixed": true - a fixed list is never built: every table, a planning grid too, is a DynaRange that '
                     'follows the filters (user 2026-11-23). Drop "fixed"; if only these rows may be planned, ASK THE USER' % what)
        return
    if r_.get('root'): return                                             # a DynaRange already (the spec's "root")
    els = list(r_.get('elements') or [])
    if not els or not all(m.has(dim, e) for e in els): return             # the spec check names the bad element
    root, lv = auto_tree_root(prof, dim, els)
    types_ = (prof.get('types') or {}).get(dim) or {}
    if root is None and lv.startswith('no hierarchy') and types_ and not any(t == 'consolidated' for t in types_.values()):
        m.auto_tree_info.append('%s: %s has no hierarchy in the model (no consolidated element) - the %d listed rows are '
                                'planned as they are; there is no tree to expand' % (what, dim, len(els)))
        return
    if root is None:
        m.err.append('%s: its rows cannot be one DynaRange (%s) - %s' % (what, lv, (
            'add the hierarchy of %s to raw.json "hierarchy" (schema_DimensionListElements2) and rebuild the profile' % dim)
            if lv.startswith('no hierarchy') else 'ASK THE USER: one planning grid per tree, or a "root" that holds them all'))
        return
    r_.pop('elements', None)
    r_.update({'root': root, 'level': r_.get('level') or lv, '_auto_from': els})
    filt = (fdim or {}).get(dim)
    froot = (filt.get('root') or (m.prof.get('top') or {}).get(dim) or root) if filt else None
    follow = bool(filt) and froot in ((prof.get('hierarchy') or {}).get(dim) or {}) and froot != root
    if follow:   # the N levels open from the FILTER'S selection, not from the listed rows' tree (review 2026-11-23)
        m.auto_tree_info.append('%s: built as a DynaRange - the %d named rows sit in the tree of %s; it opens at the %s filter\'s '
                                'selection (%d levels, top down) and lists every member under it' % (what, len(els), root, dim, r_['level']))
    else:
        m.auto_tree_info.append('%s: built as a DynaRange from %s (opens %d levels, top down) - it lists every member under %s, '
                                'not only the %d named rows' % (what, root, r_['level'], root, len(els)))
    if follow:   # input_block roots the DynaRange at @filter: size it for the filter's whole tree
        m.auto_tree_info.append('%s: its tree follows the %s filter (@%s) - it opens at the selected element, not at %s'
                                % (what, dim, filt['var'], root))
        r_['root'] = froot


def filter_label(dim):
    """what a filter shows above its ComboBox: the dimension's own name ("Legal_Entity" -> "Legal Entity")."""
    return str(dim).replace('_', ' ').strip()


def year_key(m, ref):
    """the YEAR element of whatever a period reference holds, in the model's naming ('LEFT(@varPeriod,4)' for 2026 / 2026-01)."""
    y = year_expr(m.pat, ref)
    t = (m.pat or {}).get('year') or '{yyyy}'
    if y is None: return None
    if t == '{yyyy}': return y
    a, _, b = t.partition('{yyyy}')
    return '&'.join(x for x in (('"%s"' % a) if a else '', y, ('"%s"' % b) if b else '') if x)


BLOCKS_MAX = 6   # stacked DynaRanges in one table (OPEX Planning skeleton: three, rows 11-13 of "Tabelle")


def blocks_setup(prof, r_):
    """STACKED DynaRanges in ONE table (opt-in, 2026-11-24): "rows": {"dim", "blocks": [{"root", "level"}, ...]} - one
    one-row DynaRange per block, the templates on adjacent rows, each opening its own tree (Revenue / Cost of Sales /
    Operating Expenses), the pattern of the OPEX Planning skeleton (three stacked DynaRanges, Tabelle rows 11-13, each
    its own HFILTER root). The table is a tree table whose rows are every block's tree in block order; rows_checks
    says what is wrong with the spec. A spec without "blocks" never comes here."""
    bl = r_.get('blocks')
    if not isinstance(bl, list) or not bl or not all(isinstance(b_, dict) and isinstance(b_.get('root'), str) for b_ in bl):
        return
    if r_.get('root') or r_.get('elements'): return
    dim = r_.get('dim')
    r_['_blocks'] = []
    els = []
    for b_ in bl:
        lv = b_.get('level', 99)
        be = tree_els(prof, dim, b_['root'])
        r_['_blocks'].append({'root': b_['root'], 'level': int(lv) if isinstance(lv, int) and lv > 0 else 99, 'els': be})
        els += [e for e in be if e not in els]
    r_.update({'_tree': True, 'root': bl[0]['root'], 'elements': els})


def nest_depth(r_):
    """how many row levels a spec asks for: 1 + every "nest" inside "nest" (Entity > Product > Customer = 3)."""
    n, cur = 1, r_
    while isinstance(cur, dict) and isinstance(cur.get('nest'), dict) and n < 20:
        n += 1; cur = cur['nest']
    return n


NEST_KEYS = ('dim', 'root', 'level')


def nest_check(m, p, r_, inner, what, h_all):
    """3.0.0 (D24, opt-in - only when the user asks for rows inside rows): "rows": {"dim", "root", "level", "nest": {"dim",
    "root", "level"}} - a section per element of the outer tree (its Name as a bold title row) with the inner tree under
    it, the Jedox KB pattern "two nested vertical DynaRanges" (the outer DynaRange's template = title row + the inner
    DynaRange's one-row template + a spacer row, the inner one strictly inside it). Read-only tables only; both row
    dimensions are others than the measures, the time and the version; one ability per table for now."""
    if p.get('type') != 'table':
        m.err.append('%s: "nest" (rows inside rows) is built for read-only tables only - a planning grid takes one row dimension '
                     '("root"). ASK THE USER: one grid with %s as a filter, or one grid per %s' % (what, (inner or {}).get('dim') or 'the second dimension', r_.get('dim')))
        return
    if not isinstance(inner, dict) or not isinstance(inner.get('dim'), str) or not isinstance(inner.get('root'), str):
        m.err.append('%s: "nest" is {"dim": <second row dimension>, "root": <the top of its tree>, "level": <optional>}' % what); return
    extra = [k for k in inner if k not in NEST_KEYS and not str(k).startswith('_')]
    if extra:
        m.err.append('%s: "nest" knows only %s - not %s' % (what, ', '.join('"%s"' % k for k in NEST_KEYS), ', '.join('"%s"' % k for k in extra))); return
    if 'blocks' in r_ or not r_.get('root') or not r_.get('_tree'):
        m.err.append('%s: "nest" needs the outer rows as one tree - "rows": {"dim", "root", "level", "nest": {...}} (no "elements", '
                     'no "blocks")' % what); return
    odim, ndim = r_.get('dim'), inner['dim']
    if odim not in m.dims: return                                          # the spec check names the bad dimension
    if ndim not in m.dims:
        m.err.append('%s: "nest" dimension "%s" is not in cube %s (%s)' % (what, ndim, m.cube, ', '.join(m.dims))); return
    if ndim == odim:
        m.err.append('%s: "nest" names %s again - one tree table over %s shows its levels (give "root" and "level")' % (what, odim, odim)); return
    for d_ in (odim, ndim):
        if d_ in (m.mdim, m.tdim, m.vdim):
            m.err.append('%s: nested rows over %s - a nested table nests two dimensions other than the measures, the time and the '
                         'version (the measure is the panel\'s "measure", the months or versions are its columns)' % (what, d_)); return
    if p.get('columns', 'months') == 'measures':
        m.err.append('%s: "nest" works with "columns": "months" or "versions" - not with a measures table' % what); return
    for k_, x_ in (('"level"', r_.get('level')), ('"nest" "level"', inner.get('level'))):
        if x_ is not None and (isinstance(x_, bool) or not isinstance(x_, int) or x_ < 1):
            m.err.append('%s: %s is a whole number from 1 (1 = the root only)' % (what, k_)); return
    if p.get('month_dynarange'):
        m.err.append('%s: "nest" and "month_dynarange" together are not built yet (one ability per table) - ASK THE USER which one' % what); return
    if not m.need(ndim, inner['root'], what + ' "nest"'): return
    if not ((h_all.get(ndim) or {}).get(inner['root']) or {}).get('children'):
        m.err.append('%s: "nest" root "%s" is no consolidation of %s in the profile hierarchy - each section opens a tree under it '
                     '(raw.json "hierarchy" from schema_DimensionListElements2)' % (what, inner['root'], ndim)); return
    inner['_ok'] = True


def table_opts_check(m, spec, prof):
    """3.0.0 (chunk 2, opt-in - only when the user asks): the keys of D25 / E1 / E2 checked before anything is built.
      "month_dynarange": true (a read-only months table) - the columns are ONE horizontal DynaRange over the time
          dimension from the selected period (the year and its months, expand / collapse), crossing the rows' DynaRange
          (the Jedox KB basic pattern); no "totals" / "variance" (the year is a column of its own), rows a tree;
      "hide_empty": true (a read-only months table: every value reads the selected version) - every DynaRange of the
          table lists only the rows with data: PALO.DFILTER(PALO.SUBCUBE(...),{"<>",0}) on the SAME version / period /
          pins as its values; not on a planning grid (it would hide the rows to plan), not with a comparison column;
      a filter's "hide_empty": true + "measure" - the ComboBox lists only the elements with data in that measure at the
          selected version and period (the same DFILTER)."""
    for ri, row in enumerate(spec.get('rows') or []):
        for pi, p in enumerate(row.get('panels') or []):
            what = 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))
            r_ = p.get('rows') if isinstance(p.get('rows'), dict) else {}
            for key in ('month_dynarange', 'hide_empty'):
                if key not in p: continue
                v = p[key]
                if not isinstance(v, bool):
                    m.err.append('%s: "%s" is true or false' % (what, key)); continue
                if not v: continue
                if p.get('type') != 'table':
                    m.err.append('%s: "%s" is built for read-only tables%s' % (what, key, ' - on a planning grid it would hide the rows '
                                 'nobody has planned yet; ASK THE USER: a read-only table next to the grid' if key == 'hide_empty' and
                                 p.get('type') == 'input' else '')); continue
                if p.get('columns', 'months') != 'months':
                    m.err.append('%s: "%s" works on a months table ("columns": "months")%s' % (what, key, ' - a versions table shows '
                                 'the comparison too, and a row the version leaves empty can hold comparison data' if key == 'hide_empty' else '')); continue
                if p.get('totals') or p.get('variance'):
                    m.err.append('%s: "%s" with "totals" / "variance" - %s; ASK THE USER: drop "totals" / "variance", or no "%s"'
                                 % (what, key, 'the year is a column of the DynaRange itself' if key == 'month_dynarange' else
                                    'the comparison\'s year total can hold data on a row the version leaves empty', key)); continue
                if not r_.get('_tree'):
                    m.err.append('%s: "%s" needs the rows as a DynaRange ("rows": {"dim", "root"}) - %s has no tree to open'
                                 % (what, key, r_.get('dim'))); continue
                if key == 'month_dynarange':
                    if r_.get('_blocks'):
                        m.err.append('%s: "month_dynarange" with stacked "blocks" is not built yet (one ability per table) - ASK THE USER' % what); continue
                    if not month_cols(m):
                        m.err.append('%s: "month_dynarange" opens the %s tree from the selected period - the profile has no hierarchy of %s '
                                     'with years over their months (raw.json "hierarchy")' % (what, m.tdim, m.tdim)); continue
                    if 'time' in m.f_by_role and not year_key(m, '@' + m.f_by_role['time']['var']):
                        m.err.append('%s: "month_dynarange" - the time naming %s has no year expression' % (what, T.describe(m.pat))); continue
                if key == 'hide_empty' and 'time' in m.f_by_role and not year_key(m, '@' + m.f_by_role['time']['var']):
                    m.err.append('%s: "hide_empty" reads the year of the selected period - the time naming %s has no year expression'
                                 % (what, T.describe(m.pat))); continue
    if spec.get('_part') and spec.get('_main') not in (None, m.cube): return   # several cubes: the filters are checked on the main one
    for f in spec.get('filters') or []:
        if not isinstance(f, dict) or 'hide_empty' not in f: continue
        what = 'filter %s' % f.get('var')
        if not isinstance(f['hide_empty'], bool):
            m.err.append('%s: "hide_empty" is true or false' % what); continue
        if not f['hide_empty']: continue
        if f.get('role'):
            m.err.append('%s: "hide_empty" is for a filter on a dimension ("dim") - the %s filter lists every %s' % (what, f['role'], f.get('dim'))); continue
        if f.get('dim') not in m.dims: continue                                 # named by the filter check
        if not isinstance(f.get('measure'), str):
            m.err.append('%s: "hide_empty" lists the elements with data - name the measure whose data decides ("measure": ...)' % what); continue
        if f['dim'] in (m.mdim, m.tdim, m.vdim):
            m.err.append('%s: "hide_empty" on the %s dimension %s - it is for a filter on another dimension; drop "hide_empty"'
                         % (what, 'measure' if f['dim'] == m.mdim else 'time' if f['dim'] == m.tdim else 'version', f['dim'])); continue
        if 'time' in m.f_by_role and not year_key(m, '@' + m.f_by_role['time']['var']):
            m.err.append('%s: "hide_empty" reads the year of the selected period - the time naming %s has no year expression'
                         % (what, T.describe(m.pat))); continue
        m.measure_ok(f['measure'], what)


TIME_SPECIAL_RX = re.compile(r'(?i)(YTD|YTG|QTD|QTG|[Rr]12)$')


def month_cols(m):
    """D25: the most columns the horizontal time DynaRange shows fully open - the largest year (the year, its quarters,
    its months; "~", YTD / YTG / QTD / QTG and R12 elements left out, as the Month filter's regex): from the profile
    hierarchy of the time dimension, else from its element list read in the model's time naming (wss_time: the year,
    quarter and month of each element - how the Month filter builds its tree too); 0 when neither tells."""
    h = (m.prof.get('hierarchy') or {}).get(m.tdim) or {}
    best = 0
    for e in m.els[m.tdim]:
        if not (h.get(e) or {}).get('children'): continue
        if T.parse(m.pat or {}, str(e), 'year') is None: continue
        best = max(best, len([x for x in tree_els(m.prof, m.tdim, e) if not TIME_SPECIAL_RX.search(str(x))]))
    if best or not m.pat or m.pat.get('unknown') or not m.pat.get('month'): return best
    per_year = {}
    for e in m.els[m.tdim]:
        if str(e).startswith('~') or TIME_SPECIAL_RX.search(str(e)): continue
        p_ = T.parse(m.pat, str(e))
        if p_ and p_[0] in ('year', 'quarter', 'month') and p_[1] is not None: per_year.setdefault(p_[1], set()).add((p_[0], p_[2]))
    return max([len(v) for v in per_year.values() if ('year', None) in v and any(k == 'month' for k, _ in v)] or [0])


def bad_level(x):
    """a "level" the compile cannot read: what int() refuses ("two", [2]) - it crashed the compile before. Everything
    int() reads ("2", 2.0, 0) is built exactly as before (a spec without the new keys must not change); null = not given."""
    if x is None: return False
    try: int(x); return False
    except (TypeError, ValueError): return True


def level_check(m, r_, what):
    """3.0.0: "level": null in a panel's rows (or its "nest" / a block) means not given - the default depth, as if the key
    were missing (it crashed the compile before: int(None)); a level int() cannot read ("two") is a spec ERROR here,
    before anything is built, instead of a traceback (a nest's own levels are checked by nest_check; a block's level
    was always read leniently and stays so). False = stop this panel."""
    inner = r_.get('nest') if isinstance(r_.get('nest'), dict) else None
    blocks = [b_ for b_ in r_.get('blocks') or [] if isinstance(b_, dict)] if isinstance(r_.get('blocks'), list) else []
    for d_ in [r_, inner] + blocks:
        if d_ is not None and 'level' in d_ and d_['level'] is None: d_.pop('level')
    if 'nest' in r_: return True
    if bad_level(r_.get('level')):
        m.err.append('%s: "level" is a whole number from 1 (1 = the root only; leave it out to open the tree fully)' % what)
        return False
    return True


def rows_checks(m, spec, prof):
    """the opt-in row shapes (2026-11-24, Driton's review of the plugin), checked before anything is built. Without
    "nest" or "blocks" in a panel's rows this adds nothing:
      * "nest" (a second row dimension inside the first): 2 levels = a nested DynaRange (3.0.0 D24, opt-in: nest_check);
        3 levels (Round G+J, opt-in: wss_tk.nest3) = fixed level-1 sections, each one nested pair; 4 or more is a spec
        ERROR that says Jedox supports at most two DynaRanges nested in one direction (KB) - no DynaRange for a 4th level;
      * "blocks" (stacked DynaRanges in one read-only table): 2 to BLOCKS_MAX blocks, each a consolidation of the row
        dimension's hierarchy, no element in two blocks, no filter on the row dimension (the blocks are fixed sections -
        they would not follow it), columns "months" or "versions", not with "root" / "elements", not on a planning grid."""
    fdims = {f.get('dim') for f in spec.get('filters') or [] if f.get('dim') and not f.get('role')}
    h_all = prof.get('hierarchy') or {}
    for ri, row in enumerate(spec.get('rows') or []):
        for pi, p in enumerate(row.get('panels') or []):
            r_ = p.get('rows') if isinstance(p.get('rows'), dict) else None
            if not r_: continue
            what = 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))
            if not level_check(m, r_, what): continue
            if 'nest' in r_:
                n = nest_depth(r_)
                inner = r_.get('nest') if isinstance(r_.get('nest'), dict) else {}
                if n <= 2:   # 3.0.0 (D24, opt-in): two levels = a nested DynaRange (the Jedox KB pattern), checked here
                    nest_check(m, p, r_, r_.get('nest'), what, h_all)
                elif n == 3:   # Round G+J (opt-in): level 1 = fixed sections, levels 2 + 3 = the KB nested pair (wss_tk)
                    TK().nest3(m, p, r_, what, h_all, spec.get('filters'), prof)
                    if r_.get('_n3'):
                        TK().nest3_apply(prof, {'rows': [{'panels': [p]}]})
                        nest_check(m, p, r_, r_.get('nest'), what, h_all)
                else:
                    m.err.append(TK().depth4_error(what, n))
                continue
            if 'blocks' not in r_: continue
            bl = r_.get('blocks')
            if p.get('type') != 'table':
                m.err.append('%s: "blocks" (stacked DynaRanges) is built for read-only tables only - a planning grid takes one "root" '
                             '(stacked planning blocks are not available yet)' % what); continue
            if r_.get('root') and not r_.get('_blocks') or r_.get('elements') and not r_.get('_blocks'):
                m.err.append('%s: "blocks" replaces "root" / "elements" - give only "blocks"' % what); continue
            if not isinstance(bl, list) or not 2 <= len(bl) <= BLOCKS_MAX or not all(isinstance(b_, dict) and isinstance(b_.get('root'), str) for b_ in bl):
                m.err.append('%s: "blocks" lists 2 to %d blocks, each {"root": <consolidation>, "level": <optional>} (one block = '
                             'one tree: give "root" instead)' % (what, BLOCKS_MAX)); continue
            dim = r_.get('dim')
            if dim not in m.dims: continue                                   # the spec check names the bad dimension
            if p.get('columns', 'months') == 'measures':
                m.err.append('%s: "blocks" works with "columns": "months" or "versions" - not with a measures table' % what)
            if dim in fdims:
                m.err.append('%s: %s has a filter, and stacked blocks are fixed sections that would not follow it - ASK THE USER: one '
                             'tree table that follows the filter, or no filter on %s' % (what, dim, dim))
            h = h_all.get(dim) or {}
            seen = {}
            for b_ in bl:
                if not m.need(dim, b_['root'], what): continue
                if not (h.get(b_['root']) or {}).get('children'):
                    m.err.append('%s: block "%s" is no consolidation of %s in the profile hierarchy - a block opens a tree (raw.json '
                                 '"hierarchy" from schema_DimensionListElements2)' % (what, b_['root'], dim)); continue
                if dim == m.mdim: m.measure_ok(b_['root'], what)
                for e in tree_els(prof, dim, b_['root']):
                    if e in seen and seen[e] != b_['root']:
                        m.err.append('%s: "%s" sits in block "%s" and in block "%s" - a row would show twice; give blocks whose '
                                     'trees do not overlap' % (what, e, seen[e], b_['root'])); break
                    seen.setdefault(e, b_['root'])


def resolve(spec, prof):
    for row in spec.get('rows') or []:
        for p in row.get('panels') or []:
            r_ = p.get('rows') if isinstance(p.get('rows'), dict) else None
            if p.get('type') == 'table' and r_ and 'blocks' in r_:   # stacked DynaRanges (opt-in, 2026-11-24)
                blocks_setup(prof, r_); continue
            if p.get('type') == 'table' and r_ and r_.get('root') and not r_.get('elements'):
                r_['_tree'] = True
                r_['elements'] = tree_els(prof, r_.get('dim'), r_['root'])
    m = Model(spec, prof)
    if not spec.get('_part') or spec.get('cube') == spec.get('_main'):   # finalise (opt-in): the opt-in key errors, once
        m.err.extend(spec.get('_fin_err') or [])
        m.err.extend(spec.get('_scr_err') or [])   # Round J (opt-in): the layout / guide / steps / macro key errors, once
    m.planning = False
    if any(isinstance(p, dict) and p.get('type') == 'input' and p.get('columns') in ('time', 'monthly')
           for r_ in spec.get('rows') or [] if isinstance(r_, dict) for p in r_.get('panels') or []):
        m.plan_axis_only = PG().only_axis(spec)   # 2026-12-07 (opt-in): planning across time keeps its own time filter
    rows_checks(m, spec, prof)
    auto_trees(m, spec, prof)
    f_by_role, f_by_dim = {}, {}
    m.f_by_role = {}
    for f in spec.get('filters') or []:
        role = f.get('role')
        if role == 'time': f['dim'] = m.tdim
        elif role in ('version', 'comparison'): f['dim'] = m.vdim
        if not f.get('dim') or not f.get('var'): m.err.append('filter %s: needs "dim" (or a role) and "var"' % json.dumps(f)); continue
        if not re.fullmatch(r'[A-Za-z_]\w*', f['var']): m.err.append('filter %s: variable "%s" is not a plain name' % (f.get('label'), f['var']))
        if 'visible' in f:   # Round A (Prakash, opt-in): this ComboBox is shown only while the formula is TRUE
            fv_ = f['visible']
            if not (isinstance(fv_, str) and fv_.strip().startswith('=') and len(fv_.strip()) > 1):
                m.err.append('filter %s: "visible" is a formula, e.g. "=@varView=\\"Detail\\"" (shown while TRUE)' % f['var'])
            else:
                known_ = {str(x.get('var')).lower() for x in spec.get('filters') or [] if isinstance(x, dict) and x.get('var')} | \
                         ({str(spec['views'].get('var')).lower()} if isinstance(spec.get('views'), dict) and spec['views'].get('var') else set())
                used_ = [x for x in re.findall(r'@(\w+)', fv_)]
                if f['var'].lower() in {x.lower() for x in used_}:
                    m.err.append('filter %s: "visible" reads its own @%s - once hidden it could never be shown again; drive it by '
                                 'another filter or the View ComboBox' % (f['var'], f['var']))
                miss_ = [x for x in used_ if x.lower() not in known_]
                if miss_:
                    m.err.append('filter %s: "visible" reads @%s, which no filter and no View ComboBox of this report sets - the rule '
                                 'would never change' % (f['var'], ', @'.join(miss_)))
                if not used_:
                    m.err.append('filter %s: "visible" reads no @variable - it never changes; leave the filter out instead' % f['var'])
        if 'fit' in f and f['fit'] is not True and f['fit'] is not False:   # B1 (2026-12-07, opt-in): combo_fit
            m.err.append('filter %s: "fit" is true (the ComboBox as wide as its longest Name, within the filter row) or false' % f['var'])
        if role: f_by_role[role] = f
        else: f_by_dim[f['dim']] = f
        if f['dim'] not in m.dims: m.err.append('filter %s: dimension %s is not in cube %s' % (f['var'], f['dim'], m.cube)); continue
        # a filter carries the LIVE dimension's name (user rule 2026-11-21: "why are you calling the combobox period, when the
        # dimension is called Month?") - Month, Version, Legal Entity; only the second Version selector is "Comparison"
        if role == 'comparison':
            f.setdefault('label', 'Comparison')
        else:
            dn = filter_label(f['dim'])
            if f.get('label') not in (None, '', f['dim'], dn):
                m.err.append('filter %s: label "%s" is not the name of its dimension "%s" - a filter shows the live dimension name '
                             '(Month, not "Period"; Legal Entity, not "Entity"); drop "label" from the spec' % (f['var'], f['label'], f['dim']))
            f['label'] = dn
        if role in ('version', 'comparison'):
            f.setdefault('list', [v for v in m.els[m.vdim] if v not in m.c.get('empty_versions', [])])
            shown = [k.get('measure') for k in spec.get('kpis') or []] + [p.get('measure') for r_ in spec.get('rows') or [] for p in r_.get('panels') or [] if p.get('measure')]
            vwd = m.c.get('versions_with_data') or {}
            holds = lambda v: all(v in vwd.get(x, []) for x in shown if x in vwd)
            bud = next((v for v in f['list'] if v.lower() in ('budget', 'plan') and holds(v)), None)
            act = next((v for v in f['list'] if v.lower() in ('actual', 'actuals', 'ist') and holds(v)), None)
            if role == 'version': want = bud or (m.c.get('defaults') or {}).get('version')   # house rule: Budget first, if it has the data
            else: want = act if bud and (m.f_by_role.get('version') or {}).get('default', bud) == bud else (m.c.get('defaults') or {}).get('comparison')
            f.setdefault('default', want if want in f['list'] else f['list'][0])
            if role == 'version': m.f_by_role = dict(getattr(m, 'f_by_role', {}), version=f)
            for v in f['list']: m.need(m.vdim, v, 'filter %s list' % f['var'])
            if f['default'] in m.c.get('empty_versions', []):
                m.err.append('filter %s opens on %s "%s", which has no data (model profile) - open on %s'
                             % (f['var'], m.vdim, f['default'], (m.c.get('defaults') or {}).get('version')))
        elif role == 'time':
            if 'default' not in f: m.time_auto = f   # A3: moved below to a year the opening version holds data for
            f.setdefault('default', (m.c.get('defaults') or {}).get('year'))
            if f['var'].lower() == 'varmonth' and not any(pn.get('type') == 'input' for r_ in spec.get('rows') or [] for pn in r_.get('panels') or []):
                m.err.append('filter varMonth: in this report family @varMonth holds a YEAR (the planning templates) - a Period filter that '
                             'can hold a year, a quarter or a month is @varPeriod; reports that link to each other share the meaning')
            m.f_by_role = dict(m.f_by_role, time=f)
        else:
            f.setdefault('root', prof.get('top', {}).get(f['dim']) or m.els[f['dim']][0])
            f.setdefault('default', f['root'])
            m.need(f['dim'], f['root'], 'filter %s root' % f['var'])
        if f.get('default') is not None: m.need(f['dim'], str(f['default']), 'filter %s default' % f['var'])
    for r in ('time', 'version'):
        if r not in f_by_role: m.err.append('a "%s" filter is required (role "%s")' % (r, r))
    tf_, vf_ = getattr(m, 'time_auto', None), f_by_role.get('version')
    plans_ = any(pn.get('type') == 'input' for r_ in spec.get('rows') or [] for pn in r_.get('panels') or [])
    if tf_ is not None and vf_ and vf_.get('default') and tf_.get('default') is not None and not plans_:
        # 3.0.0 (A3): a display report opens on a year its opening version holds data for (a planning template keeps the
        # profile's year: the year being planned is empty in the planned version)
        import wss_model_profile as P
        ywd_ = m.c.get('years_with_data') or {}
        ys_ = ywd_.get(vf_['default']) or []
        if ys_ and tf_['default'] not in ys_:
            y_ = P.year_for(m.c, m.pat, vf_['default'], tf_['default'])
            cf0 = f_by_role.get('comparison') or {}
            cv_ = cf0.get('default')
            if cv_ and cv_ in ywd_:   # prefer a year whose comparison has data too (Actual: the year before)
                ov_ = cf0.get('prior_year') if isinstance(cf0.get('prior_year'), list) else None
                prior_ = T.reads_prior_year(cv_, prof, m.vdim, ov_) or (cv_ in (getattr(m, 'actual_els', None) or []) and (ov_ is None or cv_ in ov_))
                key_ = lambda y: (T.parse(m.pat or {}, y) or (0, 0))[1] or 0
                def cmp_ok(y):
                    yc = T.make(m.pat, 'year', key_(y) - 1) if prior_ else y
                    return yc in ywd_[cv_]
                good_ = [y for y in ys_ if cmp_ok(y)]
                if good_ and not cmp_ok(y_):
                    y_ = min(good_, key=lambda y: (abs(key_(y) - key_(tf_['default'])), key_(y)))
            tf_['default'] = y_
    if T.is_week(m.pat) and tf_ is not None and tf_ is f_by_role.get('time') and 'base' not in tf_:
        GR().current_default(m, prof, tf_)   # worker D: a week model's time filter opens on the CURRENT period (profile "current")
    if 'base' in (f_by_role.get('time') or {}): BS().base_setup(m, spec, f_by_role)   # smart grid part B (opt-in): base periods only
    fixed = dict(spec.get('fixed') or {})
    for d, e in fixed.items(): m.need(d, e, 'fixed')
    if m.pat and not m.pat.get('unknown') and m.pat.get('month') and 'time' in f_by_role and not year_expr(m.pat, 'x'):
        m.err.append('time naming %s mixes year positions - "months" axes cannot be built; use an element list' % T.describe(m.pat))
    nav = spec.get('nav') or []
    if len(nav) > 3: m.err.append('navigation: %d buttons - at most three in the header; a solution of more reports gets the Hub (Demo.pb frameset)' % len(nav))
    for nv in nav:
        if not isinstance(nv, dict) or not isinstance(nv.get('text'), str) or not nv['text'].strip():
            m.err.append('navigation: every button needs "text" - the target report\'s plain name (%s)' % json.dumps(nv))
        elif len(nv['text']) > 28: m.err.append('navigation: "%s" is too long for a header button - the report\'s short name' % nv['text'])
    for i, k in enumerate(spec.get('kpis') or []):
        m.measure_ok(k.get('measure'), 'KPI %d' % (i + 1))
        if not m.db_dims and not prof.get('dimension_ids'):
            m.err.append('KPI cards need the database dimension list for their ViewXML ids: add the '
                         'schema_DatabaseListDimensions output to raw.json "db_dimensions" and rebuild the profile'); break
        lack_ = [d for d in m.dims if d not in kpi_ids(m)]
        if lack_:   # 3.0.0 (A7): a crash (KeyError) before - and with saved-view ids every dimension needs its own
            m.err.append('KPI cards: no ViewXML id for %s - %s' % (', '.join(lack_), 'add a saved view of cube %s to raw.json '
                         '"dimension_ids" (#_VIEW_GLOBAL) and rebuild the profile' % m.cube if prof.get('dimension_ids') else
                         'the database dimension list (raw.json "db_dimensions") does not hold it')); break
    for ri, row in enumerate(spec.get('rows') or []):
        lay = row.get('layout')
        if lay not in LAYOUT_N: m.err.append('row %d: layout "%s" - use one of %s' % (ri + 1, lay, ', '.join(LAYOUT_N))); continue
        if not spec.get('_part') and len(row.get('panels') or []) != LAYOUT_N[lay]:   # a multi-cube part: checked on the whole spec
            m.err.append('row %d: layout %s needs %d panel(s)' % (ri + 1, lay, LAYOUT_N[lay]))
        for pi, p in enumerate(row.get('panels') or []):
            what = 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))
            t = p.get('type')
            if 'buttons' in p:   # Round D (D1, opt-in): panel buttons (the card width for the header check)
                W_b = spec.get('width') or L.ROW_W
                cw_b = (L.layouts(W_b).get(lay) or [None] * 3)[min(pi, 2)] if W_b in L.GRID_WIDTHS and lay in LAYOUT_N else None
                PN().buttons_check(m, p, what, spec, f_by_role, f_by_dim, (p.get('_card_w') or cw_b))
            if 'labels' in p and t not in ('planner', 'attributes') and t not in G1_TYPES and p.get('columns') not in ('members', 'monthly'): label_check(m, p, what)   # members: wss_bs   # a Planner / attribute screen checks its own (wss_panels)
            if t == 'input':
                m.planning = True
                rows_ = p.get('rows') or {}
                rdim = rows_.get('dim')
                grid_fixed_check(m, p, rdim, what, f_by_dim)   # 3.0.0 (D26a, opt-in): "fixed" on the grid itself
                grid_vy_check(m, p, rdim, what)               # 3.0.0 (D26b, opt-in): the grid's own "version" / "year"
                if 'year_picker' in p: PN().d27_check(m, p, rdim, what, f_by_role, f_by_dim, spec)   # 3.0.0 (D27, opt-in)
                grid_ref_check(m, p, rdim, what)              # 3.0.0 (D26c, opt-in): read-only "reference" columns
                grid_comment_check(m, p, rdim, what)          # 3.0.0 (D26d, opt-in): a "comment" column (a TEXT measure)
                grid_base_check(m, p, rdim, what, f_by_dim)   # 3.0.0 (D26e, opt-in): "base_only" - no entry on a consolidation
                grid_splash_check(m, p, rdim, what)           # 3.0.0 (D26f): the "splash" keys spelled as the compiler reads them
                if p.get('columns') in ('time', 'monthly'):   # 2026-12-07 (opt-in): planning across time (wss_plan.py)
                    PG().axis_check(m, p, what, spec, prof, f_by_role, f_by_dim); continue
                if 'columns' in p: EN().entry_check(m, p, rdim, what)   # 3.0.0 (Round G+J, opt-in): an entry table, measures as columns
                if 'paging' in p: EN().paging_check(m, p, rdim, what, spec, f_by_dim)   # 3.0.0 (Round G+J, opt-in): a paged list
                types_ = (prof.get('types') or {}).get(rdim) or {}
                if rows_.get('root'): m.need(rdim, rows_['root'], what)
                if not rows_.get('root') and not rows_.get('elements'):
                    m.err.append('%s: input rows need "root" (a DynaRange over the hierarchy) or "elements"' % what)
                for e in rows_.get('elements') or rows_.get('_auto_from') or []:   # listed rows (a DynaRange now: auto_input_tree)
                    if m.need(rdim, e, what) and types_.get(e) == 'consolidated' and not p.get('allow_splash'):
                        m.err.append('%s: input row "%s" is a consolidation of %s - an entry splashes into every child (Non-negotiable 9); '
                                     'list base elements, or set "allow_splash": true when that is meant' % (what, e, rdim))
                lines_ = rdim == m.mdim and m.mdim is not None
                if lines_:   # line items as rows (2026-11-23): each row is typed or calculated by itself - no measure list
                    if p.get('measures') or p.get('show'):
                        m.err.append('%s: its rows are the line items of %s - leave out "measures" / "show": every base line item is '
                                     'typed where no cube rule calculates it, subtotals and rule-calculated rows are shown read-only' % (what, rdim))
                    if not rows_.get('root'):
                        m.err.append('%s: its rows are the line items of %s and need a "root" (the top of the tree to plan); %s has %s - '
                                     'ASK THE USER which consolidation to plan' % (what, rdim, rdim, 'no hierarchy that holds these rows'
                                     if rows_.get('elements') else 'none given'))
                    kinds_ = {('rate' if rate_like(m, e) else 'amt') for e in tree_els(prof, rdim, rows_.get('root'))} if rows_.get('root') else set()
                    if len(kinds_) > 1:
                        m.err.append('%s: its tree under %s mixes amounts and rates / prices - a DynaRange row has ONE number format; '
                                     'ASK THE USER: one planning grid per kind, or a "root" whose tree holds one kind' % (what, rows_.get('root')))
                elif not p.get('measures'): m.err.append('%s: an input panel needs "measures" (the measures planners type)' % what)
                import wss_model_profile as P
                rules = (prof.get('rules') or {}).get(m.cube)
                vdef = [f for f in spec.get('filters') or [] if f.get('role') == 'version']
                vlist = (vdef[0].get('list') if vdef and vdef[0].get('list') else [v for v in m.els[m.vdim] if v not in m.c.get('empty_versions', [])])
                if isinstance(p.get('version'), str): vlist = [p['version']]   # D26b: the grid writes only its own version
                for mm in (p.get('measures') or []) if not lines_ else [] if not rows_.get('root') else [e for e in tree_els(prof, rdim, rows_.get('root'))
                                                                          if ((prof.get('types') or {}).get(rdim) or {}).get(e) != 'consolidated'][:1]:
                    if not m.need(m.mdim, mm, what): continue
                    if rules is None: continue
                    calc, part = [], []
                    for v in vlist:
                        r_ = P.rule_for([x for x in rules if m.tdim not in x['area']], dict(grid_pins(m, spec, f_by_dim, p), **{m.mdim: mm, m.vdim: v}), True)
                        if r_ and not r_.get('stet'): calc.append(v)
                        if any(m.tdim in x['area'] and v in (x['area'].get(m.vdim) or []) for x in rules): part.append(v)
                    la_ = p.get('lock_attribute') or spec.get('lock_attribute')
                    if la_ and (((prof.get('attr_exists') or {}).get(m.vdim)) or {}).get(la_) is False:
                        m.err.append('%s: "lock_attribute" "%s" does not exist on %s (the model profile read it) - Jedox shows #VALUE! '
                                     'and no month locks; name the version attribute that holds the closed months, or add it to '
                                     'the model (a model change (not part of Jedox Experience))' % (what, la_, m.vdim))
                    if part and not la_:
                        m.err.append('%s: some months of %s are calculated by a cube rule (closed months) - set "lock_attribute" '
                                     '(e.g. "Actual Months") so the template locks them' % (what, ', '.join(sorted(set(part))[:4])))
                    if calc and not lines_:   # line items: a rule-calculated row is locked per version at run time
                        m.err.append('%s: input measure "%s" is calculated by a cube rule in %s - planners cannot type it; input its drivers '
                                     'and show it as a calculated row ("show")' % (what, mm, ', '.join(calc[:4])))
                for mm in p.get('show') or []: m.need(m.mdim, mm, what)
                if rules is None:
                    m.err.append('%s: the model profile has no cube rules - add modeller_CubeRules to raw.json "rules" and rebuild the '
                                 'profile, so no input lands on a rule-calculated cell' % what)
                continue
            if t == 'table':
                rows_ = p.get('rows') or {}
                if rows_.get('parents_below'):
                    m.err.append('%s: "parents_below" - a tree table opens top down (each total above its lines): Jedox mis-draws a '
                                 'drillable, indented tree in "lines first, totals below" order - the first group\'s lines lose their '
                                 'indent and the last group\'s lines are hidden (import 2026-11-21); drop "parents_below"' % what)
                if rows_.get('_tree'):   # a tree table: the root must exist and open into a hierarchy the profile holds
                    m.need(rows_.get('dim'), rows_.get('root'), what)
                    if rows_.get('root') not in ((m.prof.get('hierarchy') or {}).get(rows_.get('dim')) or {}):
                        m.err.append('%s: a tree table needs the hierarchy of %s in the profile (raw.json "hierarchy" from '
                                     'schema_DimensionListElements2) with "%s" as a consolidated element' % (what, rows_.get('dim'), rows_.get('root')))
                    if rows_.get('dim') == m.mdim: m.measure_ok(rows_.get('root'), what)
                    elif p.get('columns') != 'measures': m.measure_ok(p.get('measure'), what)
                else:
                    for e in rows_.get('elements') or []: m.need(rows_.get('dim'), e, what)
                    if rows_.get('dim') == m.mdim:
                        for e in rows_.get('elements') or []: m.measure_ok(e, what)
                    elif p.get('columns') != 'measures': m.measure_ok(p.get('measure'), what)
                if p.get('columns', 'months') not in ('months', 'versions', 'measures', 'time', 'members', 'monthly'):   # "time" / "members" / "monthly": smart grid (opt-in)
                    m.err.append('%s: columns must be "months", "versions" or "measures"' % what)
                cols_ = p.get('columns', 'months')
                if cols_ == 'members': BS().members_check(m, p, what, f_by_role, f_by_dim)   # smart grid part B (opt-in)
                if cols_ == 'monthly': BS().monthly_check(m, p, what, f_by_role, f_by_dim, spec)   # worker D (opt-in): the monthly balance sheet
                if 'show' in p: BS().show_check(m, p, what, f_by_role, spec)                     # smart grid part B (opt-in)
                if cols_ == 'measures':   # several measures per member (volume, price, revenue ...): version | comparison | Var. %
                    ms_ = p.get('measures')
                    if not isinstance(ms_, list) or not 2 <= len(ms_) <= 5 or not all(isinstance(x, str) for x in ms_):
                        m.err.append('%s: "columns": "measures" lists 2 to 5 "measures" (what the reader compares per member: '
                                     'volume, price, revenue, margin ...)' % what)
                    else:
                        for mm in ms_: m.measure_ok(mm, what)
                        if len(set(ms_)) != len(ms_): m.err.append('%s: a measure is listed twice' % what)
                    if rows_.get('dim') == m.mdim:
                        m.err.append('%s: "columns": "measures" shows measures as columns - its rows are members of another dimension' % what)
                    if p.get('totals') or p.get('variance') or p.get('measure'):
                        m.err.append('%s: a measures table takes "measures" only - it shows the version, the comparison and Var. %% '
                                     'by itself ("totals" / "variance" / "measure" belong to the months and versions tables)' % what)
                elif rows_.get('dim') != m.mdim and not p.get('measure'):
                    m.err.append('%s: which measure does the table show? Give "measure" (or "columns": "measures" with "measures")' % what)
                if p.get('totals') and cols_ != 'months':
                    m.err.append('%s: "totals" (the year totals after the 12 months) needs "columns": "months"' % what)
                if p.get('totals') and 'comparison' not in f_by_role:
                    m.err.append('%s: "totals" needs a Comparison filter (FY <version> | FY <comparison>)' % what)
                if p.get('variance') and (not (cols_ == 'versions' or (cols_ == 'months' and p.get('totals'))) or 'comparison' not in f_by_role):
                    m.err.append('%s: "variance" needs "columns": "versions" (or "months" with "totals") and a Comparison filter '
                                 '(Var. = version - comparison)' % what)
                if 'heat' in p:   # Round G+J (opt-in): the heat table (its legend chips must fit the card)
                    W_ = spec.get('width') or L.ROW_W
                    cw_ = L.layouts(W_).get(lay) if W_ in L.GRID_WIDTHS else None
                    NX().heat_check(m, p, what, f_by_role, (cw_[min(pi, len(cw_) - 1)] - 16) if cw_ else None)
            elif t == 'waterfall':
                wf_plan(m, p, what, f_by_role, f_by_dim, fixed)
                if 'bridge' in p: NX().bridge_check(m, p, what)   # Round G+J (opt-in): the stacked-column bridge
            elif t in ('trend', 'tabs'):
                m.measure_ok(p.get('measure'), what)
                if 'comparison' not in f_by_role:
                    m.err.append('%s: a %s widget compares the version with the comparison version - it needs a comparison filter' % (what, t))
                views = [{'view': 'trend'}] if t == 'trend' else p.get('views') or []
                if not isinstance(views, list) or not all(isinstance(v, dict) for v in views):
                    m.err.append('%s: "views" is a list of objects ({"view": "trend", "label": "Trend"})' % what); views = []
                if t == 'tabs' and not 2 <= len(views) <= 4:
                    m.err.append('%s: a tabbed panel holds 2 to 4 views ("views": [{"view": "trend" | "variance" | "bars", "label"}])' % what)
                kinds = [v.get('view') for v in views if isinstance(v, dict)]
                bad_v = [k for k in kinds if k not in ('trend', 'variance', 'bars')]
                if bad_v or len(kinds) != len(views): m.err.append('%s: views are "trend", "variance" or "bars" (%s)' % (what, ', '.join(map(str, bad_v)) or 'not a list of objects'))
                if kinds.count('bars') > 1: m.err.append('%s: one "bars" view per panel (the feed holds one member list)' % what)
                if t == 'tabs':
                    for v in views:
                        if re.search(r'[\t\n\r]', str(v.get('label') or '')): m.err.append('%s: a tab label is one line of text' % what)
                        if not str(v.get('label') or '').strip() or len(str(v.get('label'))) > 18:
                            m.err.append('%s: every tab needs a short "label" (at most 18 characters): %s' % (what, json.dumps(v)))
                for v in views:
                    if isinstance(v, dict) and v.get('view') == 'bars':
                        by = v.get('by') or {}
                        if not isinstance(by, dict) or not by.get('dim') or not isinstance(by.get('elements'), list) or not by['elements']:
                            m.err.append('%s: the "bars" view needs "by": {"dim", "elements": [...]}' % what); continue
                        for e in by['elements']: m.need(by['dim'], e, what)
                        if len(by['elements']) > 12: m.err.append('%s: %d bars - at most 12 stay readable' % (what, len(by['elements'])))
                        if 'values' in v and not isinstance(v['values'], bool):   # Round F (C7, opt-in): value labels on both bars
                            m.err.append('%s: the "bars" view\'s "values" is true or false (value labels on both bars of a member, or none)' % what)
                        if by['dim'] in (m.tdim, m.vdim, m.mdim): m.err.append('%s: bars list members of another dimension than time, version or measure' % what)
                        if f_by_dim.get(by['dim']): m.err.append('%s: the bars list %s, which the filter %s also selects - drop that filter or list another dimension'
                                                                 % (what, by['dim'], f_by_dim[by['dim']]['var']))
                p['_views'] = views
            elif t == 'custom':    # 3.0.0 (D28, opt-in): the user's own widget HTML, the compiler writes its feed
                PN().custom_check(m, p, what, f_by_role)
            elif t in D29_TYPES:   # 3.0.0 (D29, opt-in): the certified What-If / Auto Commentary widgets
                W_ = spec.get('width') or L.ROW_W
                cw_ = L.layouts(W_)[lay] if W_ in L.GRID_WIDTHS else None   # a width off the grid is an ERROR of its own
                if cw_: PN().d29_check(m, p, what, f_by_role, f_by_dim, (p.get('_card_w') or cw_[min(pi, len(cw_) - 1)]) - 16)
            elif t == 'planner':   # 3.0.0 (opt-in): the certified write-back Planner (one element, a cube without time, no splash)
                W_ = spec.get('width') or L.ROW_W
                cw_ = L.layouts(W_)[lay] if W_ in L.GRID_WIDTHS else None
                if cw_: PN().planner_check(m, p, what, f_by_role, f_by_dim, (p.get('_card_w') or cw_[min(pi, len(cw_) - 1)]) - 16)
            elif t in G1_TYPES:   # 3.0.0 chart round 1 (opt-in): the certified chart widgets (wss_panels.g1_check)
                W_ = spec.get('width') or L.ROW_W
                cw_ = L.layouts(W_)[lay] if W_ in L.GRID_WIDTHS else None
                if cw_: PN().g1_check(m, p, what, f_by_role, f_by_dim, (p.get('_card_w') or cw_[min(pi, len(cw_) - 1)]) - 16)
            elif t == 'heatmap':
                m.measure_ok(p.get('measure'), what)
                rows_ = p.get('rows') or {}
                if not rows_.get('dim') or not rows_.get('elements'): m.err.append('%s: a heatmap needs "rows": {"dim", "elements"}' % what)
                else:
                    for e in rows_['elements']: m.need(rows_['dim'], e, what)
                    if len(rows_['elements']) > 15: m.err.append('%s: %d heatmap rows - at most 15 stay readable (a Top-N list, or a second chart)' % (what, len(rows_['elements'])))
                    if rows_['dim'] in (m.tdim, m.mdim): m.err.append('%s: heatmap rows are members of another dimension than time or measure' % what)
                    if f_by_dim.get(rows_['dim']): m.err.append('%s: the heatmap rows list %s, which the filter %s also selects - the rows '
                                                                'would ignore it; drop that filter or list another dimension' % (what, rows_['dim'], f_by_dim[rows_['dim']]['var']))
                x = p.get('x', 'months')
                if isinstance(x, dict):
                    for e in x.get('elements') or []: m.need(x.get('dim'), e, what)
                    if not x.get('elements') or len(x['elements']) > 13: m.err.append('%s: heatmap "x" needs 1 to 13 "elements"' % what)
                    if rows_.get('dim') and x.get('dim') == rows_.get('dim'): m.err.append('%s: heatmap rows and columns need two different dimensions' % what)
                elif x != 'months': m.err.append('%s: heatmap "x" must be "months" or {"dim", "elements"}' % what)   # checks the spec and stores the points (start, steps, subtotal, residual, end)
            elif t in NX_TYPES:   # Round G+J (opt-in): the native combo / bubble
                NX().check(m, p, what, f_by_role, f_by_dim)
                if any(k_ in p for k_ in NX_PANEL_KEYS): NX().opt_check(m, spec, p, what, f_by_role)
            elif t in CHART_KIND:
                if any(k_ in p for k_ in NX_PANEL_KEYS): NX().opt_check(m, spec, p, what, f_by_role)   # Round G+J (opt-in)
                x = p.get('x', 'months')
                if isinstance(x, dict) and x.get('dim') == m.mdim:   # measures on the axis: each one must hold data
                    for e in x.get('elements') or []: m.measure_ok(e, what)
                else: m.measure_ok(p.get('measure'), what)
                if isinstance(x, dict):
                    for e in x.get('elements') or []: m.need(x.get('dim'), e, what)
                    if not x.get('elements'): m.err.append('%s: "x" needs "elements"' % what)
                elif x != 'months': m.err.append('%s: "x" must be "months" or {"dim", "elements"}' % what)
                for s in p.get('series') or ['version']:
                    if s not in ('version', 'comparison', 'prior'): m.err.append('%s: series "%s" - use version, comparison, prior' % (what, s))
                    if s == 'comparison' and 'comparison' not in f_by_role: m.err.append('%s: series "comparison" needs a comparison filter' % what)
            elif t == 'kpi_stack': pass   # finalise (opt-in): its cards are KPIs (checked with spec["kpis"])
            elif t == 'attributes':   # Round D (D2, opt-in): an attribute editing screen
                PN().attr_check(m, p, what, lay)
            else:
                m.err.append('%s: type "%s" - use table or one of %s' % (what, t, ', '.join(sorted(list(CHART_KIND) + list(D29_TYPES) + ['custom']))))
    m.f_by_role, m.f_by_dim, m.fixed = f_by_role, f_by_dim, fixed
    grid_coord_check(m, spec, f_by_dim, fixed)   # 3.0.0 (Round E, E1/E3): every coordinate a planning grid writes
    # an Actual or forecast comparison reads the year before (user rules): the default year's prior year must exist, and
    # a "months" axis needs its months too (Strategic_WFP holds 2025 only as a year) - checked for the year the report
    # opens on; a later year the user picks reads what the model has
    cmp_f = f_by_role.get('comparison')
    acts = [v for v in (cmp_f or {}).get('list') or [] if ACTUAL_RX.match(v)]
    if cmp_f and cmp_f.get('actual'):
        acts = [cmp_f['actual']]; m.need(m.vdim, cmp_f['actual'], 'comparison "actual"')
    elif cmp_f and not acts:
        near = [v for v in cmp_f.get('list') or [] if re.search(r'(?i)\bact|\bist\b|ist-', v)]
        if near: m.err.append('comparison: "%s" looks like the Actual version but is not named Actual - say so with "actual": "%s" '
                              'in the comparison filter (Actual and forecast comparisons are read from the year before)' % (near[0], near[0]))
    m.actual_els = acts
    if cmp_f and cmp_f.get('prior_year') is not None:
        pyl = cmp_f['prior_year']
        if not isinstance(pyl, list) or not all(isinstance(x, str) for x in pyl):
            m.err.append('comparison: "prior_year" is a list of the versions read from the year before (["Actual", "Forecast 9+3"])')
        else:
            for v in pyl: m.need(m.vdim, v, 'comparison "prior_year"')
    # Actual and every forecast are read from the year before (user rule 2026-11-21): the check below covers all of them
    acts = prior_versions(m, (cmp_f or {}).get('list')) if cmp_f else acts
    tf = f_by_role.get('time')
    if acts and m.pat and not m.err and tf and tf.get('default'):
        els = set(m.els[m.tdim])
        yy = T.parse(m.pat, str(tf['default']), 'year') or T.parse(m.pat, str(tf['default']))
        y0 = yy[1] if yy else None
        if y0:
            py = T.make(m.pat, 'year', y0 - 1)
            if py and py not in els:
                m.err.append('comparison: %s %s read from the year before, but %s has no "%s" (the year before the default %s) - '
                             'open on a later year, or take %s out of the comparison list'
                             % (', '.join(acts[:4]), 'is' if len(acts) == 1 else 'are', m.tdim, py, tf['default'], 'it' if len(acts) == 1 else 'them'))
            elif m.pat.get('month'):
                miss = [T.make(m.pat, 'month', y0 - 1, mo) for mo in (1, 12) if T.make(m.pat, 'month', y0 - 1, mo) not in els]
                if miss:
                    for ri, row in enumerate(spec.get('rows') or []):
                        for pi, p in enumerate(row.get('panels') or []):
                            if (p.get('type') in tuple(CHART_KIND) + NX_TYPES and p.get('type') not in ('waterfall', 'heatmap', 'trend', 'tabs', 'bubble')
                                    and p.get('x', 'months') == 'months' and 'comparison' in (p.get('series') or [])) \
                                    or (p.get('type') in ('trend', 'tabs') and any(isinstance(v, dict) and v.get('view') in ('trend', 'variance')
                                                                                   for v in (p.get('views') or [{'view': 'trend'}]))):
                                m.err.append('row %d panel %d (%s): an Actual or forecast comparison reads the year before, but %s has no '
                                             '%s (the year %d before %s) - drop "comparison" from this monthly series, or take %s out of '
                                             'the comparison list' % (ri + 1, pi + 1, p.get('title'), m.tdim, ' / '.join(miss), y0 - 1,
                                                                      tf['default'], ', '.join(acts[:4])))
    am = m.c.get('actual_months') or {}
    tf_, vf_, cf_ = f_by_role.get('time') or {}, f_by_role.get('version') or {}, f_by_role.get('comparison') or {}
    yd = str(tf_.get('default') or '')
    if yd in am and 0 < len(set(am[yd])) < 12 and ACTUAL_RX.match(str(vf_.get('default') or '')) and not ACTUAL_RX.match(str(cf_.get('default') or 'Actual')):
        m.warn_spec = getattr(m, 'warn_spec', []) + ['the report opens on Actual %s, which holds %d of 12 months, against %s for the full year - '
                                                     'open on Budget (compared with Actual of the year before) or on a month / YTD period'
                                                     % (yd, len(set(am[yd])), cf_.get('default'))]
    table_opts_check(m, spec, prof)   # 3.0.0 (D25 / E1 / E2, opt-in): "month_dynarange", "hide_empty"
    if T.is_week(m.pat): GR().week_check(m, spec)   # smart grid: a week model refuses every months-only feature
    if any(isinstance(p, dict) and p.get('columns') == 'time' for r_ in spec.get('rows') or [] for p in r_.get('panels') or []):
        GR().grid_check(m, spec, prof, f_by_role)   # smart grid (opt-in): "columns": "time" - the time-axis table
    if m.c.get('balance') or m.c.get('base_only') or bs_used(spec):   # smart grid part B: only with balances or a part-B key
        BS().guard(m, spec, prof, f_by_role, f_by_dim, fixed)
    if 'chart_look' in spec: NX().spec_check(m, spec)   # Round G+J (opt-in): the clean look of every native column / bar
    panels_ = [p for r_ in spec.get('rows') or [] for p in r_.get('panels') or [] if isinstance(p, dict)]
    if any('short_labels' in p for p in panels_): PN().short_labels_setup(m, spec)   # 3.0.0 (D30, opt-in): "short_labels"
    if 'views' in spec or any('view' in r_ for r_ in spec.get('rows') or []):
        PN().views_check(m, spec, f_by_role, f_by_dim)   # 3.0.0 (E3, opt-in): "views" + a row's "view"
    brief_check(m, spec)     # item 14: the design brief - every question answered, every number added up the right way
    scale_check(m, spec)     # item 15: no measures more than x1000 apart on one chart axis
    return m


# ------------------------------------------------------------------ the design brief (item 14) and the scale (item 15)
SEMANTICS = ('sum', 'closing', 'average', 'ratio')


def panel_measures(m, p):
    """[(measure, how it is read)] of a panel: 'months' (base months), 'period' (the selected period - a consolidation when
    it is a year), 'share' (parts of a whole), 'stack' (values stacked on each other), 'walk' (a bridge), 'year_input'
    (a planning year total that is typed and splashes), 'total' (a widget note that adds the 12 months)."""
    t = p.get('type'); out = []
    if t in ('attributes', 'kpi_stack'): return []   # Round D (D2): attributes, no measure; finalise: a stack's cards are KPIs
    if t == 'input':
        r_ = p.get('rows') or {}
        if r_.get('dim') == m.mdim and r_.get('root'):   # line items as rows: a base item's year total is typed (it splashes),
            # a subtotal's year is read - the brief refuses a closing / average item there, as for any planning grid
            ty_ = (m.prof.get('types') or {}).get(m.mdim) or {}
            if p.get('columns') in ('time', 'monthly'):   # 2026-12-08: line items over time - a rate / average row is typed on base
                # periods only and its consolidated periods are READ (the brief asks for the rule that consolidates it)
                return [(e, 'period' if ty_.get(e) == 'consolidated' or PG().li_rate(m, e) else 'year_input') for e in tree_els(m.prof, m.mdim, r_['root'])]
            return [(e, 'period' if ty_.get(e) == 'consolidated' else 'year_input') for e in tree_els(m.prof, m.mdim, r_['root'])]
        ins = list(p.get('measures') or [])
        return [(mm, 'year_input') for mm in ins] + [(mm, 'period') for mm in p.get('show') or []]
    if t == 'table':
        rows_ = p.get('rows') or {}
        if p.get('columns') == 'measures':
            return [(mm, 'period') for mm in (p.get('measures') or []) if isinstance(mm, str)]
        ms = (rows_.get('elements') or []) if rows_.get('dim') == m.mdim else [p.get('measure')]
        return [(mm, 'months' if p.get('columns', 'months') == 'months' else 'period') for mm in ms if mm]
    if t == 'waterfall':
        wk = p.get('walk') or {}
        if wk and (wk.get('dim') or m.mdim) == m.mdim:
            return [(e, 'walk') for e in [wk.get('start'), wk.get('end')] + list(wk.get('steps') or []) if e]
        mm = p.get('measure') or (p.get('variance') or {}).get('measure')
        return [(mm, 'walk')] if mm else []
    if t in ('trend', 'tabs'):
        views = [{'view': 'trend'}] if t == 'trend' else [v for v in p.get('views') or [] if isinstance(v, dict)]
        hows = (['total'] if any(v.get('view') in ('trend', 'variance') for v in views) else []) + \
               (['period'] if any(v.get('view') == 'bars' for v in views) else [])
        return [(p.get('measure'), h) for h in hows] if p.get('measure') else []
    if t == 'custom':
        return [(f_['measure'], 'period') for f_ in p.get('feed') or [] if isinstance(f_, dict) and isinstance(f_.get('measure'), str)]
    if t in D29_TYPES:   # every value of the two widgets is read at the selected period
        return [(mm, 'period') for mm in PN().d29_measures(p)]
    if t in G1_TYPES: return PN().g1_measures(m, p)   # 3.0.0 chart round 1 (opt-in)
    if t in NX_TYPES: return NX().measures(m, p)   # Round G+J (opt-in): native combo / bubble
    if t == 'heatmap':
        x = p.get('x', 'months')
        return [(p.get('measure'), 'months' if x == 'months' else 'period')] if p.get('measure') else []
    x = p.get('x', 'months')
    shares = t in ('doughnut', 'pie', 'stacked100')
    ms = list(x.get('elements') or []) if isinstance(x, dict) and x.get('dim') == m.mdim else ([p.get('measure')] if p.get('measure') else [])
    how = 'share' if shares else 'stack' if t == 'stacked' else ('months' if x == 'months' else 'period')
    out = [(mm, how) for mm in ms]
    if how in ('share', 'stack') and x != 'months': out += [(mm, 'period') for mm in ms]   # and each part is read at the period
    return out


def tree_rows_over(m, p):
    """a table whose rows are a tree (a DynaRange over a consolidation) of another dimension than the measures."""
    r_ = p.get('rows') if isinstance(p.get('rows'), dict) else None
    return bool(p.get('type') == 'table' and r_ and r_.get('_tree') and r_.get('dim') and r_.get('dim') != m.mdim)


def any_consolidated_rule(m, mm):
    """C19: SOME active cube rule (no prefix or C:, not STET) calculates mm on consolidated cells - restricted or not; the
    group rows are judged only when no rule that NAMES the measure does (one limited to some months or versions is the
    user's design; a rule over every measure - the Actual-months copies - is no calculation of this one)."""
    for r in (m.prof.get('rules') or {}).get(m.cube) or []:
        if r.get('kind') == 'B' or r.get('stet'): continue
        els = (r['area'].get(m.mdim) or []) + (r['area'].get(None) or []) + (r['area'].get('null') or [])
        if mm in els: return True
    return False


def consolidated_by_rule(m, mm):
    """a cube rule (no prefix or C:) calculates the measure on consolidated cells, for every version the report can show
    (version and comparison lists) at the coordinates it reads (fixed pins such as Value Type "Adjusted"), and for every
    period (a rule restricted to some months does not cover a year). Rules are taken in position order: the first one
    that covers the coordinate decides (a STET there means: not calculated)."""
    rules = (m.prof.get('rules') or {}).get(m.cube) or []
    vs = list(dict.fromkeys(((m.f_by_role.get('version') or {}).get('list') or []) + ((m.f_by_role.get('comparison') or {}).get('list') or [])))
    pins = dict((m.c.get('pov') or {}), **(m.fixed or {}))
    import wss_model_profile as P
    def covers(r, coord):
        if not P.unqualified_ok(r, coord): return False   # unqualified elements ['Price'] (JSON: key "null"): every part
        for d, els in r['area'].items():
            if d in (None, 'null'): continue
            if d not in coord or coord[d] not in els: return False   # restricted on a dimension the report varies: partial
        return True
    for v in vs or [None]:
        coord = dict(pins, **{m.mdim: mm}); coord.pop(m.tdim, None)
        if v: coord[m.vdim] = v
        hit = next((r for r in rules if r['kind'] != 'B' and covers(r, coord)), None)
        if not hit or hit.get('stet'): return False
    return True


def brief_check(m, spec):
    """the design brief travels in report.json: "brief": {"decision", "questions": [{"id", "text"}], "semantics":
    {measure: "sum" | "closing" | "average" | "ratio", "*": default}} and every KPI and panel says which question it answers
    ("q": "Q1"). Refused: a question nothing answers, a component that answers no listed question, a shown measure whose
    aggregation the brief does not state, a closing / average / ratio value read at a consolidated period that no rule
    calculates (the year would show the SUM of its months), shares or a bridge of a closing / average / ratio value.
    "brief_waived": "<the user's reason>" only on the user's word."""
    b = spec.get('brief')
    if b is not None and not isinstance(b, dict):
        m.err.append('brief: "brief" is an object {"decision", "questions", "semantics"}'); return
    if not b:
        if not spec.get('brief_waived'):
            m.err.append('brief: report.json has no "brief" - write the design brief first (report-intelligence): "brief": '
                         '{"decision", "questions": [{"id": "Q1", "text"}], "semantics": {measure: "sum" | "closing" | "average" | '
                         '"ratio"}} and "q": "Q1" on every KPI and panel. Only the user can waive it ("brief_waived": "<reason>")')
        return
    if not isinstance(b.get('questions'), list) or not isinstance(b.get('semantics', {}), dict):
        m.err.append('brief: "questions" is a list of {"id", "text"} and "semantics" an object {measure: class}'); return
    qs = [q for q in b.get('questions') or [] if isinstance(q, dict) and isinstance(q.get('id'), str) and q.get('id')]
    if not qs: m.err.append('brief: "questions" is empty - a report answers at least one question'); return
    ids = {q['id'] for q in qs}
    if len(ids) != len(qs): m.err.append('brief: question ids repeat')
    sem = b.get('semantics') or {}
    bad = {k: v for k, v in sem.items() if v not in SEMANTICS}
    if bad: m.err.append('brief: semantics are %s (%s)' % (' / '.join(SEMANTICS), ', '.join('%s: %s' % kv for kv in bad.items())))
    used = {}
    m.semantics = {}
    comps = [('KPI %d (%s)' % (i + 1, k.get('title')), k, [(k.get('measure'), 'period')]) for i, k in enumerate(spec.get('kpis') or [])]
    for ri, row in enumerate(spec.get('rows') or []):
        for pi, p in enumerate(row.get('panels') or []):
            comps.append(('row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title')), p, panel_measures(m, p)))
    for what, c, ms in comps:
        q = c.get('q')
        qq = q if isinstance(q, list) else [q] if q else []
        if not all(isinstance(x, str) for x in qq):
            m.err.append('brief: %s - "q" is a question id ("Q1") or a list of them' % what); continue
        if not qq: m.err.append('brief: %s answers no question - give it "q": one of %s, or drop it' % (what, ', '.join(sorted(ids))))
        for x in qq:
            if x not in ids: m.err.append('brief: %s answers "%s", which is not a question of the brief' % (what, x))
            used.setdefault(x, []).append(what)
        for mm, how in ms:
            if not mm: continue
            how_ = sem.get(mm) or sem.get('*')
            if not how_:
                m.err.append('brief: how does "%s" add up? Say it in "semantics" (sum / closing / average / ratio) - %s' % (mm, what)); continue
            if how_ == 'sum' or how_ not in SEMANTICS: continue      # an unknown class is reported above
            word = {'closing': 'a closing value (a stock such as headcount)', 'average': 'an average', 'ratio': 'a ratio'}[how_]
            m.semantics[mm] = how_
            if how in ('share', 'stack') and how_ != 'closing':   # a stock adds up over members at one period; an average or ratio never
                m.err.append('brief: %s %s "%s", %s - parts of a whole only for values that add up' % (what, 'shows shares of' if how == 'share' else 'stacks', mm, word))
            elif how == 'walk':
                m.err.append('brief: %s bridges "%s", %s - a bridge adds its steps; show it as a trend or a table' % (what, mm, word))
            elif how == 'total':
                m.err.append('brief: %s - the widget\'s comment adds up the 12 months of "%s", %s - show it in a line or column chart' % (what, mm, word))
            elif how == 'year_input' and how_ in ('closing', 'average'):
                m.err.append('brief: %s - "%s" is %s: an entry on its year total would splash over the 12 months - plan it by month only '
                             '(a closing / average input has no year total)' % (what, mm, word))
            elif how in ('period', 'year_input') and not consolidated_by_rule(m, mm):
                m.err.append('brief: %s reads "%s" at the selected period, but it is %s and no cube rule calculates it on consolidated '
                             'cells - a year would show the sum of its months. Show it by month, or add the rule (model-building)'
                             % (what, mm, word))
            elif how == 'months' and how_ in ('average', 'ratio') and tree_rows_over(m, c) and not any_consolidated_rule(m, mm):
                # 3.0.0 (C19): a tree table's group rows are consolidated in its row dimension - Jedox adds the children's
                # prices / rates up there unless a rule calculates the measure on consolidated cells
                r_ = c.get('rows') or {}
                m.err.append('brief: %s shows "%s" (%s) on the group rows of its %s tree, but no cube rule calculates it on consolidated '
                             'cells - Jedox adds up the children\'s values there (a price of 3 products shows their sum). ASK THE USER: '
                             'show the amounts it is made of, a list of base %s only, or add the rule (model-building)'
                             % (what, mm, word, r_.get('dim'), r_.get('dim')))
    # 3.0.0 (2026-12-01): every chart's question records its catalogue choice (wss_chart_choice.py, small: loaded only
    # when the report shows a chart or the brief records something); only the user can waive it for an older report.json
    rec_ = 'build_style' in b or any('asks' in q or 'charts' in q for q in qs)
    has_chart_ = any(isinstance(p, dict) and p.get('type') in CHART_KIND or (isinstance(p, dict) and p.get('type') in G1_TYPES + NX_TYPES + ('whatif',))
                     for row in spec.get('rows') or [] for p in row.get('panels') or [])
    waived_ = b.get('chart_choice_waived')
    if waived_ is not None and (not isinstance(waived_, str) or not waived_.strip()):
        m.err.append('brief: "chart_choice_waived" is the user\'s reason in their words - only on the user\'s word, never by default')
    elif rec_ or (has_chart_ and not waived_ and os.environ.get('JX_LEGACY_BRIEFS') != '1'):
        import wss_chart_choice as CC_
        CC_.check(m, spec, b, qs, G1_TYPES)
    elif waived_ and has_chart_:
        m.chart_waived = waived_.strip()
    import wss_design as DZ_   # 3.0.0 (Round H): the design check - only for a brief that records page type and pattern
    if DZ_.recorded(b) and not spec.get('_part'):   # several cubes: checked once on the whole spec (compile_report)
        DZ_.check(m, spec, b)
        import wss_chart_choice as CC_
        CC_.best_fit(m, spec, b, qs)
    for q in qs:
        if q['id'] not in used and not spec.get('_part'):   # a multi-cube part answers only some questions: checked on the whole spec
            m.err.append('brief: question %s ("%s") is answered by nothing on the screen - add the component, or drop the question'
                         % (q['id'], str(q.get('text') or '')[:60]))
    m.questions = {q['id']: {'text': q.get('text'), 'components': []} for q in qs}


def scale_check(m, spec):
    """measures more than x1000 apart on ONE chart axis (Revenue ~186 next to Cost ~286M): the small one draws as a flat
    line. Refused unless the user decided otherwise ("scale": "accept")."""
    mag = m.c.get('magnitude') or {}
    for ri, row in enumerate(spec.get('rows') or []):
        for pi, p in enumerate(row.get('panels') or []):
            if p.get('type') in ('table', 'input', 'waterfall', 'doughnut', 'pie', 'stacked100', 'heatmap', 'custom') + D29_TYPES + G1_TYPES + NX_TYPES or p.get('scale') == 'accept': continue   # a combo's line / a bubble: own axes
            ms = [mm for mm, how in panel_measures(m, p) if mm]
            vals = [(abs(mag.get(mm) or 0), mm) for mm in dict.fromkeys(ms)]
            vals = [v for v in vals if v[0] > 0]
            if len(vals) < 2: continue
            lo, hi = min(vals), max(vals)
            if hi[0] / lo[0] > 1000:
                m.err.append('row %d panel %d (%s): "%s" (~%s) and "%s" (~%s) are more than x1000 apart on one axis - "%s" would draw '
                             'as a flat line. Ask the user: two charts, or keep it ("scale": "accept")'
                             % (ri + 1, pi + 1, p.get('title'), lo[1], fmt_mag(lo[0]), hi[1], fmt_mag(hi[0]), lo[1]))


def fmt_mag(v):
    for d, u in ((1e9, 'B'), (1e6, 'M'), (1e3, 'K')):
        if v >= d: return '%.0f%s' % (v / d, u)
    return '%.0f' % v


# ------------------------------------------------------------------ the comparison year (user rules 2026-11-19, 2026-11-21)
# Actual AND every forecast version are ALWAYS read from the year before the selected one (Budget 2027 vs Actual 2026 /
# Forecast 9+3 2026; a month: the same month a year earlier); every other version (Budget, Budget Revised, Target,
# Strategic, Best, Worst ...) from the SAME year - a side-by-side comparison (wss_time.reads_prior_year, shared with the
# formula test). One named cell on the Parameter sheet, rngCmpPeriod, holds the comparison period; every comparison
# read, KPI card and label uses it (a workbook name in a KPI ViewXML is the skeletons' named-range binding). The YEAR is
# always shown next to a version name: rngCmpYearTag (" 2025" / " 2026") after the comparison, rngVerYearTag after the
# version - never a bare "Strategic" (import 2026-11-21: the KPI cards showed the year only for Actual).
def prior_expr(m, v):
    """the same period one year earlier, as an Excel expression on v, in the model's time naming; None when the year
    does not sit at one end of every level's name."""
    pat = m.pat or {}
    temps = [pat.get(k) for k in ('year', 'quarter', 'month') if pat.get(k)]
    if temps and all(t.startswith('{yyyy}') for t in temps): return '(LEFT(%s,4)-1)&MID(%s,5,99)' % (v, v)
    if temps and all(t.endswith('{yyyy}') for t in temps): return 'LEFT(%s,LEN(%s)-4)&(RIGHT(%s,4)-1)' % (v, v, v)
    return None


def prior_year_expr(m, v):
    pat = m.pat or {}
    temps = [pat.get(k) for k in ('year', 'quarter', 'month') if pat.get(k)]
    if temps and all(t.startswith('{yyyy}') for t in temps): return '(LEFT(%s,4)-1)' % v
    if temps and all(t.endswith('{yyyy}') for t in temps): return '(RIGHT(%s,4)-1)' % v
    return None


def prior_versions(m, versions=None):
    """the versions (of the comparison list, or all) a comparison reads from the year before: Actual and every forecast
    (wss_time.reads_prior_year - the spec may name them itself: "prior_year": [...] on the comparison filter)."""
    cf = (getattr(m, 'f_by_role', None) or {}).get('comparison') or {}
    ov = cf.get('prior_year') if isinstance(cf.get('prior_year'), list) else None
    vs = versions if versions is not None else (cf.get('list') or m.els[m.vdim])
    out = [v for v in vs if T.reads_prior_year(v, m.prof, m.vdim, ov)]
    for a in getattr(m, 'actual_els', None) or []:   # an Actual named otherwise ("actual": "IST 2") is always one of them
        if a not in out and (ov is None or a in ov): out.append(a)
    return out


def actual_test(m, cv):
    """OR(@varComparison="Actual",@varComparison="Forecast 9+3",...): the comparison reads the year before."""
    pv = prior_versions(m)
    return ('OR(%s)' % ','.join('%s="%s"' % (cv, a.replace('"', '""')) for a in pv)) if pv else None


def part_years(m):
    """{year: " (Jan–Jun)"} for every year whose Actual the model holds only in part (the profile's "actual_months" of
    the cube: fewer than 12 months with Actual data), the range in the model's own short month names (month_labels).
    The year tags are workbook-wide (one set, driven by the shared filters): with several cubes (m.year_cubes, set by
    compile_report: the cubes the report USES) a year gets its range only when every used cube holds the same Actual
    months that year; when they disagree the year keeps the plain tag and m.part_info says why (review 2026-11-23, M3)."""
    names = month_labels(m) if m.pat else T.MONTH_NAMES['en']
    cs = getattr(m, 'year_cubes', None) or {m.cube: m.c}
    per = {}
    for cube, c in cs.items():
        for y, ms in ((c.get('actual_months') or {}).items()):
            try: yi, ms_ = int(y), tuple(sorted({int(x) for x in ms or [] if 1 <= int(x) <= 12}))
            except (TypeError, ValueError): continue
            per.setdefault(yi, {})[cube] = ms_
    rng = lambda ms_: ' (%s)' % names[ms_[0] - 1] if names[ms_[0] - 1] == names[ms_[-1] - 1] else ' (%s–%s)' % (names[ms_[0] - 1], names[ms_[-1] - 1])
    out = {}
    for yi in sorted(per):
        sets = {cube: per[yi].get(cube, ()) for cube in cs}
        if not any(0 < len(v) < 12 for v in sets.values()): continue
        if len(set(sets.values())) > 1:   # the used cubes disagree: no range for this year (the plain tag)
            if not hasattr(m, 'part_info'): m.part_info = {}
            m.part_info[yi] = ('the cubes disagree on the Actual months of %d (%s) - the year tags show the plain year " %d", no '
                               'part-year range' % (yi, ', '.join('%s: %s' % (c_, rng(v).strip(' ()') if v else 'none')
                                                                 for c_, v in sets.items()), yi))
            continue
        out[yi] = rng(next(iter(sets.values())))
    return out


def part_year_tag(m, body, vref, vlist, prior, role):
    """a year tag that says when the Actual it labels is a PART year (B6, user 2026-11-23: "vs 81.29M Actual 2026" compared
    a full-year Budget with six months): " 2026 (Jan–Jun)" instead of " 2026", only when (a) the tagged version is the
    model's Actual (the profile's actual_version - the version whose months it read), (b) the year it is read from is a
    partial year of actual_months and (c) the selected period IS that year (EXACT on the year element: a month needs no
    range, and EXACT compares a number and a text alike). vref: the filter that picks the version (None: the tag always
    labels Actual - the planning template); vlist: what that filter offers; prior: Actual is read from the year before
    the selected one. Any other selection keeps `body`, the tag as it was (never empty); no partial year (or no Actual
    to pick) leaves `body` unchanged. The suffixes put in are kept on m.part_tags (role -> the longest) for the widths."""
    av = m.c.get('actual_version') or next((v for v in m.els[m.vdim] if ACTUAL_RX.match(v)), None)
    py_ = part_years(m)
    if not av or not py_ or not m.pat or (vlist is not None and av not in vlist): return body
    tv = '@' + m.f_by_role['time']['var']
    els = set(m.els[m.tdim])
    for y in sorted(py_):
        sel = T.make(m.pat, 'year', y + 1 if prior else y)
        if not sel or sel not in els: continue
        cond = 'EXACT(%s,"%s")' % (tv, sel.replace('"', '""'))
        if vref: cond = 'AND(%s="%s",%s)' % (vref, av.replace('"', '""'), cond)
        body = 'IF(%s," %d%s",%s)' % (cond, y, py_[y], body)
        pt = m.part_tags.setdefault(role, '')
        if len(py_[y]) > len(pt): m.part_tags[role], m.part_tags[role + '_year'] = py_[y], y
    if m.part_tags: m.part_tags['av'] = av
    return body


def tag_sfx(m, v, roles=('cmp', 'ver')):
    """the part-year range a version's year tag can carry (" (Jan–Jun)" for the model's Actual, part_year_tag), '' for
    every other version and in every report without a partial Actual year - so a header is sized for it."""
    pt = getattr(m, 'part_tags', None) or {}
    if not pt or v != pt.get('av'): return ''
    return max([pt.get(r) or '' for r in roles], key=len)


def cmp_rows(m):
    """[(name, formula)] for the Parameter sheet: rngCmpPeriod (the comparison period), rngCmpYearTag (" 2025" after
    an Actual or forecast comparison, " 2026" after every other one - the year is ALWAYS shown) and rngVerYearTag (the
    selected period's year after the version). The planning template compares with Actual (no comparison filter):
    always the year before. An Actual of a year the model holds only in part says so: " 2026 (Jan–Jun)" (part_year_tag)."""
    tv = '@' + m.f_by_role['time']['var']
    pr, py, yy = prior_expr(m, tv), prior_year_expr(m, tv), year_expr(m.pat, tv)
    out = []
    m.part_tags = {}
    m.plain_tags = {}   # name -> the tag WITHOUT the part-year range (the pre-B6 formula): the KPI captions' rngKpiYearTag (M2)
    if 'comparison' in m.f_by_role:
        cf = m.f_by_role['comparison']
        a = actual_test(m, '@' + cf['var'])
        cav = m.c.get('actual_version') or next((v for v in m.els[m.vdim] if ACTUAL_RX.match(v)), None)
        cprior = cav in prior_versions(m)   # the Actual is read from the year before (unless "prior_year" says otherwise)
        if a and pr:
            out = [('rngCmpPeriod', '=IF(%s,%s,%s)' % (a, pr, tv)), ('rngCmpYearTag', ('=' + part_year_tag(m, '" "&IF(%s,%s,%s)' % (a, py, yy), '@' + cf['var'], cf.get('list') or m.els[m.vdim], cprior, 'cmp')) if yy else '=IF(%s," "&%s,"")' % (a, py))]
            m.plain_tags['rngCmpYearTag'] = ('=" "&IF(%s,%s,%s)' % (a, py, yy)) if yy else '=IF(%s," "&%s,"")' % (a, py)
        else:   # no version of the list reads the year before: the comparison is the selected period
            out = [('rngCmpPeriod', '=' + tv)] + ([('rngCmpYearTag', '=' + part_year_tag(m, '" "&%s' % yy, '@' + cf['var'], cf.get('list') or m.els[m.vdim], cprior, 'cmp'))] if yy else [])
            if yy: m.plain_tags['rngCmpYearTag'] = '=" "&%s' % yy
    elif any(ACTUAL_RX.match(e) for e in m.els[m.vdim]) and pr:
        # the planning template compares with the first Actual of the dimension (the KPI cards' comp_el), the year before
        first_act = next(e for e in m.els[m.vdim] if ACTUAL_RX.match(e))
        out = [('rngCmpPeriod', '=' + pr), ('rngCmpYearTag', '=' + part_year_tag(m, '" "&%s' % py, None, [first_act], True, 'cmp'))]
        m.plain_tags['rngCmpYearTag'] = '=" "&%s' % py
    if yy:   # every report: a version shown says its year
        vf = m.f_by_role['version']
        out.append(('rngVerYearTag', '=' + part_year_tag(m, '" "&%s' % yy, '@' + vf['var'], vf.get('list') or m.els[m.vdim], False, 'ver')))
        m.plain_tags['rngVerYearTag'] = '=" "&%s' % yy
    if out and 'comparison' in m.f_by_role:   # the versions this report reads from the year before - the formula test judges by them
        out.append(('rngCmpPriorList', '="%s"' % '|'.join(prior_versions(m)).replace('"', '""')))
    return out


def cmp_key(m, keyref):
    """a month / period key cell as the comparison reads it: one year back when the comparison is Actual or a forecast."""
    pr = prior_expr(m, keyref)
    if not pr: return keyref
    if 'comparison' in m.f_by_role:
        a = actual_test(m, '@' + m.f_by_role['comparison']['var'])
        return 'IF(%s,%s,%s)' % (a, pr, keyref) if a else keyref
    return pr


# ------------------------------------------------------------------ waterfall / bridge (2.0.0, chunk A)
WF_MAX_STEPS = 12


def path_weight(h, el, top):
    """the factor el adds into top with, through the consolidation weights (+1 / -1 ...); None when el is not under top."""
    if el == top: return 1.0
    for par in (h.get(el) or {}).get('parents', []):
        w = ((h.get(par) or {}).get('weights') or {}).get(el, 1.0)
        up = path_weight(h, par, top)
        if up is not None: return w * up
    return None


def leaves(h, el):
    kids = (h.get(el) or {}).get('children') or []
    if not kids: return {el}
    out = set()
    for k in kids: out |= leaves(h, k)
    return out


def wf_plan(m, p, what, f_by_role, f_by_dim, fixed):
    """check a waterfall panel and store its points in p["_wf"]: [(kind, element or None, factor)], kind in start / step /
    subtotal / residual / end. Two forms:
      "walk":     {"dim": D (default the measure dimension), "start": E, "steps": [E ...], "subtotal": {"after": E,
                  "element": E}, "end": E} - a P&L walk: every step enters with the sign its consolidation weights give it
                  towards the end (a cost under Gross Profit with -1 falls), at most ONE subtotal (proven in Jedox:
                  Overview_Dashboard DChart1)
      "variance": {"measure": M, "by": {"dim": D, "elements": [E ...]}} - the comparison version -> the version, one step per
                  element (version - comparison); needs a comparison filter
    "residual": true / false (default: an "Other" step only when the listed steps do not cover the end), "cost": true
    (an increase is bad: colours swapped), "other_label" (default "Other")."""
    wk, vr = p.get('walk'), p.get('variance')
    pts = []
    if bool(wk) == bool(vr):
        m.err.append('%s: a waterfall takes "walk" (start, steps, end along a consolidation) or "variance" (comparison -> version '
                     'by elements), exactly one of them' % what); return
    if wk:
        d = wk.get('dim') or m.mdim
        st, steps, end = wk.get('start'), list(wk.get('steps') or []), wk.get('end')
        sub = wk.get('subtotal')
        if isinstance(sub, list):
            if len(sub) > 1: m.err.append('%s: one subtotal at most (two are not proven in Jedox) - split the walk into two charts' % what)
            sub = sub[0] if sub else None
        if not st or not end or not steps: m.err.append('%s: a walk needs "start", "steps" and "end"' % what); return
        if len(steps) > WF_MAX_STEPS: m.err.append('%s: %d steps - at most %d stay readable; group the rest under one consolidation' % (what, len(steps), WF_MAX_STEPS))
        ok = all(m.need(d, e, what) for e in [st, end] + steps + ([sub.get('element')] if sub and sub.get('element') else []))
        if d == m.mdim:
            for e in [st, end] + steps: m.measure_ok(e, what)
        else:   # a walk over another dimension (entities, cost centres) reads ONE measure (review 2026-11-19)
            if not p.get('measure'):
                m.err.append('%s: a walk over %s needs the "measure" it shows (it is not the measure dimension)' % (what, d)); return
            m.measure_ok(p['measure'], what)
            if f_by_dim.get(d):
                m.err.append('%s: the walk runs over %s, which the filter %s also selects - drop that filter or walk over another '
                             'dimension' % (what, d, f_by_dim[d]['var'])); return
        h = (m.prof.get('hierarchy') or {}).get(d)
        if not h:
            m.err.append('%s: the signs of a walk come from the consolidation weights of %s - add schema_DimensionListElements2 of '
                         '%s to raw.json "hierarchy" and rebuild the profile' % (what, d, d)); return
        if not ok: return
        if any((v or {}).get('children') and 'weights' not in (v or {}) for v in h.values()):
            miss_w = [k_ for k_, v in h.items() if (v or {}).get('children') and 'weights' not in (v or {})]
            m.err.append('%s: the hierarchy of %s has no consolidation weights for %s - save every child with its weight from '
                         'schema_DimensionListElements2 ({"%s": {"children": [["<child>", 1], ["<child>", -1]]}}) and rebuild the '
                         'profile: without them every step would be added' % (what, d, ', '.join(miss_w[:3]), miss_w[0] if miss_w else 'parent')); return
        ws = path_weight(h, st, end)
        if ws is None or ws < 0:
            m.err.append('%s: the start "%s" %s - a walk starts with what the end is built from (Revenue towards EBIT)'
                         % (what, st, 'is not part of "%s"' % end if ws is None else 'enters "%s" with a minus sign' % end))
        if sub and sub.get('after') not in steps:
            m.err.append('%s: the subtotal comes "after" one of the steps (%s)' % (what, ', '.join(steps[:6])))
        pts.append(('start', st, 1.0))
        for e in steps:
            w = path_weight(h, e, end)
            if w is None:
                m.err.append('%s: step "%s" is not part of "%s" - it cannot be a step of this walk' % (what, e, end)); continue
            pts.append(('step', e, w))
            if sub and sub.get('after') == e: pts.append(('subtotal', sub.get('element'), 1.0))
        covered, seen_ = set(), {}
        for e in [st] + steps:
            lf = leaves(h, e)
            dup = covered & lf
            if dup:
                m.err.append('%s: "%s" overlaps an earlier step (%s sit in both) - every base element may enter the walk once'
                             % (what, e, ', '.join(sorted(dup)[:3]))); return
            covered |= lf; seen_[e] = set(covered)
        if sub and sub.get('element') and sub.get('after') in seen_ and leaves(h, sub['element']) != seen_[sub['after']]:
            m.err.append('%s: the subtotal "%s" is not what the walk has added up after "%s" - name the subtotal after the step that '
                         'completes it, or give it a "label" instead of an element' % (what, sub['element'], sub['after']))
        exact = leaves(h, end) <= covered
        need_res = not exact
        if p.get('residual') is False and not exact:
            m.err.append('%s: "residual": false, but the steps do not cover "%s" - the bridge would not tie' % (what, end))
        p['_dim'] = d
    else:
        if 'comparison' not in f_by_role:
            m.err.append('%s: a variance bridge goes from the comparison version to the version - it needs a comparison filter' % what); return
        mm = vr.get('measure') or p.get('measure'); by = vr.get('by') or {}
        m.measure_ok(mm, what)
        d, els = by.get('dim'), list(by.get('elements') or [])
        if not d or not els: m.err.append('%s: "variance" needs "by": {"dim", "elements"}' % what); return
        if d in (m.vdim, m.tdim, m.mdim): m.err.append('%s: a variance bridge splits by another dimension than version, time or measure' % what); return
        if len(els) > WF_MAX_STEPS: m.err.append('%s: %d steps - at most %d stay readable' % (what, len(els), WF_MAX_STEPS))
        for e in els: m.need(d, e, what)
        pts.append(('start', None, 1.0))
        pts += [('step', e, 1.0) for e in els]
        # the total the bridge is read at: the dimension's filter (changes at run time) or its pin / top
        filt = f_by_dim.get(d)
        if filt:
            m.err.append('%s: the bridge splits by %s, which the filter %s also selects - its start and end would follow the filter '
                         'while the steps stay fixed; drop that filter or split by another dimension' % (what, d, filt['var'])); return
        h = (m.prof.get('hierarchy') or {}).get(d) or {}
        if not h and p.get('residual') is None:
            m.err.append('%s: whether the steps add up to the total comes from the hierarchy of %s - add schema_DimensionListElements2 '
                         'of %s to raw.json "hierarchy" and rebuild the profile (or set "residual": true / false yourself)' % (what, d, d)); return
        tot = fixed.get(d) or (m.c.get('pov') or {}).get(d) or (m.prof.get('top') or {}).get(d)
        if h and tot:
            if not (h.get(tot) or {}).get('children'):
                m.err.append('%s: the bridge is read at %s "%s", a base element - its steps cannot sit under it' % (what, d, tot)); return
            outside = [e for e in els if path_weight(h, e, tot) is None]
            if outside:
                m.err.append('%s: %s not under "%s", which the bridge is read at' % (what, ', '.join(outside[:4]), tot)); return
        kids = (h.get(tot) or {}).get('children') or [] if h and tot else []
        # +1 weights only when the hierarchy SAYS so: a consolidation saved without weights is never assumed to add up
        # (review 2026-11-19) - the "Other" step then ties the bridge whatever the real signs are
        unit_w = 'weights' in (h.get(tot) or {}) and all(abs(((h.get(tot) or {}).get('weights') or {}).get(k, 1.0) - 1.0) < 1e-9 for k in kids)
        need_res = not (kids and set(els) == set(kids) and unit_w)   # the listed children ARE the total: it ties without "Other"
        p['_dim'] = d; p['_measure'] = mm
    if p.get('residual') is not None: need_res = bool(p['residual'])
    if need_res: pts.append(('residual', None, 1.0))
    pts.append(('end', end if wk else None, 1.0))
    p['_wf'] = pts


# ------------------------------------------------------------------ cube reads bound by spec (fix 5)
def qs(x):
    """a formula text argument: "x" with every quote in x doubled (Round E, E7: a DynaRange over Pro"duct broke its formula)."""
    return '"%s"' % str(x).replace('"', '""')


def read(m, overrides, cube=None):
    """PALO.DATAC(rngDB,"cube", ...) - ALWAYS the bare Jedox formula (user + Rohan Kapil, 2026-11-23): a read wrapped in
    N() or &"" is no cube cell for Jedox - no data insights, drill-through, drill by or write-back. A read-only cell is
    protected by its LOCKED cell style instead (Jedox lets a user type only into unlocked cells, User Mode); an input
    is unlocked by its lock rule. One coordinate per cube dimension, in the cube's own order:
    overrides (axis cells / measure / period expressions) > filter variable > fixed pin > the profile's top / pin."""
    args = []
    gf = getattr(m, '_grid_fixed', None) or {}   # D26a: an input grid's own "fixed" (set only while its block is built)
    for d in m.dims:
        if d in overrides: args.append(overrides[d]); continue
        if d in gf: args.append('"%s"' % gf[d].replace('"', '""')); continue
        if d == m.vdim and 'version' in m.f_by_role: args.append('@' + m.f_by_role['version']['var']); continue
        if d == m.tdim and 'time' in m.f_by_role: args.append('@' + m.f_by_role['time']['var']); continue
        if d in m.f_by_dim: args.append('@' + m.f_by_dim[d]['var']); continue
        if d in m.fixed: args.append('"%s"' % m.fixed[d].replace('"', '""')); continue
        pin = (m.c.get('pov') or {}).get(d) or (m.prof.get('top') or {}).get(d) or m.els[d][0]
        args.append('"%s"' % pin.replace('"', '""'))
    return 'PALO.DATAC(rngDB,"%s",%s)' % (cube or m.cube, ','.join(args))


def period_expr(m, which):
    """the time coordinate: the selected period, or the same period one year back ("prior")."""
    v = '@' + m.f_by_role['time']['var']
    if which != 'prior': return v
    y = year_expr(m.pat, v)
    return None if not y else None   # prior of a month/quarter is built per axis cell (see month_cells)


def month_keys(m, series):
    """12 Excel expressions: the months of the selected period's year (series "prior": one year back)."""
    v = '@' + m.f_by_role['time']['var']
    y = year_expr(m.pat, v)
    if series == 'prior': y = 'TEXT(VALUE(%s)-1,"0")' % y
    return [T.build_expr(m.pat, 'month', y, n) for n in range(1, 13)]


def year_roots(m):
    """up to three years for the period filter: years whose months exist in the dimension (a months axis needs them) and
    that hold data in any version, around the default year."""
    els = set(m.els[m.tdim])
    years = [e for e in m.els[m.tdim] if (T.parse(m.pat, e, 'year') or (None,))[0] == 'year']
    yd = m.c.get('years_with_data') or {}
    plan_y = None
    if getattr(m, 'planning', False) and yd:
        # 3.0.0 (A4): a planning template keeps the year AFTER the latest year with data - the year being planned is
        # empty until planners type it, and it is the picker's planning year (rngPlanningYear)
        dy = [p_[1] for p_ in (T.parse(m.pat, y, 'year') for y in years if any(y in v for v in yd.values())) if p_ and p_[1] is not None]
        if dy: plan_y = T.make(m.pat, 'year', max(dy) + 1)
    elif getattr(m, 'next_view_year', False) and yd:   # worker D (opt-in): a monthly table whose version view reads the year
        # before also offers the year after the latest year with data (the user's BS report at 2027: Actual 2026 | Budget 2027)
        dy = [p_[1] for p_ in (T.parse(m.pat, y, 'year') for y in years if any(y in v for v in yd.values())) if p_ and p_[1] is not None]
        if dy: plan_y = T.make(m.pat, 'year', max(dy) + 1)
    d = str((m.f_by_role.get('time') or {}).get('default') or '')
    # 3.0.0 (A13): a display report whose comparison reads the year before (Actual, forecasts) does not offer a year whose
    # year before is not in the dimension - Jedox reads another element for the missing one and the KPI cards showed this
    # year's Actual labelled "Actual 2024" (IndustrialDishwasherDemoData, import 2026-11-25); the opening year stays
    no_prior = not getattr(m, 'planning', False) and 'comparison' in (m.f_by_role or {}) and bool(prior_versions(m))
    def prior_missing(p):   # the KPI cards and year totals read the year element itself
        if not no_prior or p[1] is None: return False
        return T.make(m.pat, 'year', p[1] - 1) not in els
    m.no_prior_years = []
    def ok(y):
        p = T.parse(m.pat, y, 'year')
        if not p or (m.pat.get('month') and T.make(m.pat, 'month', p[1], 1) not in els): return False
        if y != d and prior_missing(p) and (not yd or any(y in v for v in yd.values())):
            m.no_prior_years.append(y); return False
        return not yd or any(y in v for v in yd.values()) or y == plan_y
    good = sorted([y for y in years if ok(y)], key=lambda y: T.parse(m.pat, y, 'year')[1])
    if d in good:
        i = good.index(d); st = max(0, min(i - 1, len(good) - 3)); good = good[st:st + 3]
    return good[-3:] or [d]


def axis_unit(m, p, x, unit):
    """3.0.0 (A15): a chart axis in K whose largest value reaches 10,000 K ("100,000.0K", IndustrialDishwasherDemoData
    2026-11-25: the median picked K, Budget 2027 peaks at 71.7M in one month) is drawn in M. The largest value is the
    profile's largest year value of the measures shown (mag_max), a month a sixth of it (a seasonal peak - the column
    width rule); a K axis below that stays K."""
    if unit != 'K' or x != 'months': return unit   # a months axis only: a bar over members is a part of the total
    peak = mag_max(m, p.get('measure')) / 6.0 if p.get('measure') else 0
    return 'M' if peak >= 1e7 else unit


def month_labels(m):
    """short month names for an axis or a header (the keys stay in the key row): Jan … Dec in the model's language."""
    names = m.pat.get('month_names') or T.MONTH_NAMES['en']
    return [names[i] for i in range(12)]


def has_attr(m, dim, attr='Name', note=True):
    """True only when the model profile READ that the element attribute exists (wss_model_profile.py "attr_exists", or
    its values). Not every model carries a Name: Finance (2026-11-20) has none - #_Account_ holds "GL Accounts",
    #_Month_ "MonthValue", #_Version_ nothing - and Jedox answers a read of a missing attribute with #VALUE!, which the
    IF(...="") fallback does not catch. Unknown (the probe not run) counts as missing: the element itself is shown."""
    ex = (((m.prof.get('attr_exists') or {}).get(dim)) or {}).get(attr)
    if ex is not None: return bool(ex)
    if attr == 'Name':
        if (m.prof.get('names') or {}).get(dim): return True
        if note:   # a label the user sees: said once at the end of the compile (INFO labels); hidden helper cells stay quiet
            if not hasattr(m, 'name_unknown'): m.name_unknown = set()
            m.name_unknown.add(dim)
        return False
    return bool((((m.prof.get('attr_values') or {}).get(dim)) or {}).get(attr))


def caption(m, dim, keyref):
    """what a row / axis / header shows for an element: its Name attribute in the user's language when the model has
    one (a missing language falls back to the element itself, so nothing shows blank), else the element itself."""
    if not has_attr(m, dim): return '=' + keyref
    a = 'PALO.DATA(rngDB,"#_%s","Name",%s,rngLanguage)' % (dim, keyref)   # bare: no &"" (user 2026-11-23)
    return '=IF(%s="",%s,%s)' % (a, keyref, a)


# ------------------------------------------------------------------ 3.0.0 opt-in panel abilities (wss_panels.py)
D29_TYPES = ('whatif', 'commentary')   # the certified What-If / Auto Commentary widget panels (D29)
G1_TYPES = ('bullet', 'gauge', 'combo', 'kpi_tiles', 'pareto', 'funnel', 'ibcs_variance', 'progress',   # chart round 1 (opt-in)
            'scatter', 'quadrant', 'treemap', 'orgchart', 'distribution', 'butterfly', 'slope', 'small_multiples', 'control_chart', 'calendar_heatmap', 'scurve', 'range_band', 'capacity', 'radar', 'sunburst',   # chart rounds 2 and 3 (opt-in)
            'dumbbell', 'ranked', 'donut', 'insight')   # 3.0.0 Round I (opt-in)
SPEC_DIR = [None]   # the folder of the report json: a custom panel's "html" is found next to it (D28)


def KT():
    """3.0.0 visual kit (2026-12-06): the screen pattern's light visual features - wss_kit.py, imported only when the brief
    records "visual_kit"."""
    import wss_kit as K_
    K_.C = sys.modules[__name__]
    return K_


def FZ():
    """finalise opt-ins (2026-12-03): the kpi_stack panel, the storytelling and planning keys - wss_story.py, imported only
    when a spec uses one."""
    import wss_story as S_
    S_.C = sys.modules[__name__]
    return S_


NX_TYPES = ('column_line', 'bubble')   # Round G+J (opt-in): the native combo and bubble (wss_native.py)
NX_PANEL_KEYS = ('compare', 'look', 'heat', 'bridge')   # Round G+J (opt-in): the panel keys wss_native.py checks
EXTRA_DXFS = []   # Round G+J (opt-in): dxfs an opt-in adds to the styles (the heat table) - empty for every other report


def NX():
    """Round G+J native chart techniques (2026-12-03, opt-in): the native combo, the bubble, ◆ comparison markers, the
    stacked-column bridge, the clean bar look and the heat table - wss_native.py, imported only when a spec uses one."""
    import wss_native as N_
    N_.C = sys.modules[__name__]
    return N_


def GR():
    """smart grid part A (2026-12-06, opt-in): the time-axis table ("columns": "time") and the week model's refusals -
    wss_grid.py, imported only when a panel says "columns": "time" or the time dimension is a week model."""
    import wss_grid as G_
    G_.C = sys.modules[__name__]
    return G_


def PG():
    """planning across time (2026-12-07, opt-in): an input panel with "columns": "time" | "monthly" - wss_plan.py, imported
    only when a spec has one."""
    import wss_plan as P_
    P_.C = sys.modules[__name__]
    return P_


def bs_used(spec):
    """smart grid part B (opt-in): the time filter's "base", a "columns": "members" table or a panel "show" (wss_bs.used)."""
    if any(isinstance(f, dict) and 'base' in f for f in spec.get('filters') or []): return True
    return any(isinstance(p, dict) and (p.get('columns') in ('members', 'monthly') or 'show' in p)
               for r in spec.get('rows') or [] if isinstance(r, dict) for p in r.get('panels') or [])


def BS():
    """smart grid part B (2026-12-06, opt-in): the balance guard, the time filter's "base", "columns": "members" and a
    panel's "show" CheckBox - wss_bs.py, imported only when a spec uses one of them or the profile records balances."""
    import wss_bs as B_
    B_.C = sys.modules[__name__]
    return B_


def bar_top_down(b, nm, sheet='Chart'):
    """Round G+J (user 12-03): a native horizontal bar lists its members TOP-DOWN in the model's order, as the tables and
    widgets do. Jedox writes the bar skeleton's category axis as "Reversed": false, which Highcharts draws bottom-up on a
    bar (an inverted chart); the category axis is reversed in the props and in diff_hc_conf (xAxis reversed: true)."""
    p = json.loads(b.get_prop(sheet, nm, 'props') or '{}')
    for ax in (p.get('Axes', {}).get('Horizontal') or []): ax.setdefault('General', {})['Reversed'] = True
    b.set_prop(sheet, nm, 'props', json.dumps(p, separators=(',', ':'), ensure_ascii=False))
    hc = json.loads(b.get_prop(sheet, nm, 'diff_hc_conf') or '{}')
    xa = hc.get('xAxis')
    if isinstance(xa, dict): xa['reversed'] = True
    elif isinstance(xa, list) and xa: xa[0]['reversed'] = True
    else: hc['xAxis'] = [{'reversed': True}]
    b.set_prop(sheet, nm, 'diff_hc_conf', json.dumps(hc, separators=(',', ':'), ensure_ascii=False))


NX_USED = [False]   # Round G+J: set per compile - the reference reports' native chart elements join the component library only then


def nx_used(spec):
    """True when a report.json uses a Round G+J key (the compiler imports wss_native.py only then)."""
    if not isinstance(spec, dict): return False
    if 'chart_look' in spec: return True
    return any(isinstance(p, dict) and (p.get('type') in NX_TYPES or any(k in p for k in ('compare', 'look', 'bridge', 'heat')))
               for r in spec.get('rows') or [] if isinstance(r, dict) for p in r.get('panels') or [])
def EN():
    """3.0.0 Round G+J planning opt-ins (the entry table "columns": "measures", "paging"): wss_entry.py, imported only when a
    spec uses one."""
    import wss_entry as E_
    E_.C = sys.modules[__name__]
    return E_
def TK():
    """Round G+J (opt-in): 3-level drill tables, collapsed tree tables, percentage points on % KPI cards - wss_tk.py,
    imported only when a spec uses one (or a KPI card shows a % measure)."""
    import wss_tk as K_
    K_.C = sys.modules[__name__]
    return K_
def SJ():
    """Round J opt-ins (2026-12-03): the hero / split / 4-up rows, the card guide, numbered steps, macro buttons -
    wss_screen.py, imported only when a spec uses one (scr_used)."""
    import wss_screen as J_
    J_.C = sys.modules[__name__]
    return J_


def scr_used(spec):
    """True when the report.json uses a Round J key (wss_screen.uses, without importing it)."""
    if 'macro_code' in spec: return True
    for r in spec.get('rows') or []:
        if not isinstance(r, dict): continue
        if r.get('layout') in ('hero', 'split-narrow', 'split-wide', '4-up') or 'steps' in r: return True
        for p in r.get('panels') or []:
            if isinstance(p, dict) and ('guide' in p or any(isinstance(b, dict) and 'macro' in b for b in p.get('buttons') or [])):
                return True
    return False


def PN():
    """the opt-in panel abilities (D28 custom, D29 What-If / Commentary, D30 short labels, E3 views): wss_panels.py,
    imported only when a spec uses one, so a simple report never parses that code."""
    import wss_panels as P_
    P_.C = sys.modules[__name__]
    return P_



def label_check(m, p, what):
    """"labels": {element: "short text"} - only on a bridge, an element chart or a heatmap, only for its own elements."""
    lb = p.get('labels'); t = p.get('type')
    if not isinstance(lb, dict) or not all(isinstance(k, str) and isinstance(v, str) and v.strip() for k, v in lb.items()):
        m.err.append('%s: "labels" is an object {element: "short text"}' % what); return
    if any(v.strip().startswith(('=', '+', '@')) for v in lb.values()):
        m.err.append('%s: a "labels" text starts with = / + / @ - it would become a formula; plain text only' % what); return
    own = set()
    w = p.get('walk') if isinstance(p.get('walk'), dict) else {}
    for k in ('start', 'end'):
        if w.get(k): own.add(str(w[k]))
    own |= {str(x) for x in w.get('steps') or []}
    if isinstance(w.get('subtotal'), dict) and w['subtotal'].get('element'): own.add(str(w['subtotal']['element']))
    va = p.get('variance') if isinstance(p.get('variance'), dict) else {}
    own |= {str(x) for x in ((va.get('by') or {}).get('elements') or [])} if isinstance(va.get('by'), dict) else set()
    if isinstance(p.get('x'), dict): own |= {str(x) for x in p['x'].get('elements') or []}
    if t == 'heatmap' and isinstance(p.get('rows'), dict): own |= {str(x) for x in p['rows'].get('elements') or []}
    if t == 'bubble' and isinstance(p.get('by'), dict):   # Round G+J (opt-in): the bubbles' names (and the average's element)
        own |= {str(x) for x in p['by'].get('elements') or []} | ({str(p['average'])} if isinstance(p.get('average'), str) else set())
    if t == 'table':   # a table: the Name of the measure(s) it shows in its header ("Price": "Avg Spend")
        own |= {str(x) for x in (p.get('measures') or []) if isinstance(x, str)} | ({str(p['measure'])} if p.get('measure') else set())
    if t == 'input' and isinstance(p.get('rows'), dict) and p['rows'].get('dim') != m.mdim:   # 3.0.0 (A18): a planning grid's measure captions
        own |= {str(x) for x in list(p.get('measures') or []) + list(p.get('show') or []) if isinstance(x, str)}
    if t not in ('waterfall', 'heatmap', 'column', 'bar', 'stacked', 'stacked100', 'line', 'area', 'doughnut', 'table', 'input') + NX_TYPES or not own:
        m.err.append('%s: "labels" shortens the element captions of a bridge, an element chart or a heatmap, or the measure '
                     'Names in a table header - this panel lists no elements' % what); return
    bad = sorted(k for k in lb if k not in own)
    if bad: m.err.append('%s: "labels" names %s, which the panel does not show (its elements: %s)' % (what, ', '.join(bad[:4]), ', '.join(sorted(own)[:8])))


def cap(m, p, dim, el, keyref):
    """caption of an element on an axis / bridge step / heatmap row: the panel's short "labels" text when the spec gives one
    (a Name too long for its slot - wss_compile.py --mockup names them), else (D30) the compiler's short form of a Name that
    does not fit ("short_labels"), else the Name attribute."""
    t = (p.get('labels') or {}).get(str(el)) if isinstance(p.get('labels'), dict) else None
    if not t and el is not None: t = (p.get('_short') or {}).get(str(el))
    return str(t) if t else caption(m, dim, keyref)


KPI_COUNT_RX = re.compile(r'(?i)\bunits?\b|\bqty\b|\bquantity\b|\bfte\b|headcount|\bhc\b|\bcount\b|\bemployees\b|\bpieces\b|\borders\b|\bcustomers\b|\bvisits\b')   # A14: whole words ("Discount" is no count)
COUNT_RX = re.compile(r'(?i)\bunits?\b|qty|quantity|\bfte\b|headcount|\bhc\b|count|employees|pieces|orders|customers')


def number_format(m, measures, period='period'):
    """from the magnitude of what a cell SHOWS: the profile magnitude is per year, a month shows about a twelfth."""
    mags = [m.c.get('magnitude', {}).get(x, 0) for x in measures]
    mx = max(mags) if mags else 0
    if period == 'months': mx = mx / 12.0
    if measures and all(COUNT_RX.search(x) for x in measures) and mx < 1e7:
        return '#,##0'
    if measures and all(re.search(r'(?i)%|percent|ratio|rate|gap|share|margin %', x) for x in measures) and mx <= 2:
        return '0.0%'
    if mx >= 1e6: return '#,##0.0,,"M"'
    if mx >= 1e4: return '#,##0.0,"K"'
    if mx >= 100: return '#,##0'
    return '#,##0.00'


# ------------------------------------------------------------------ the Data sheet
class DataSheet:
    def __init__(self):
        self.cells = {}   # (col, row) -> (content, style key)
        self.row = 2
        self.widths = {1: 2}
        self.hidden_rows, self.hidden_cols = set(), set()
        self.row_ht = {}         # row -> height in points (the statement tables: 18 pt rows, a 21 pt header)
        self.st_band_next = None   # the next free column band for a further table (st_band)
        self.lists = []   # (name, [(value, label)]): the splash lists for the Parameter sheet
        self.cf = []   # (sqref, formula[, dxf key]): the planning lock (dxf_unlock) - an input cell opens when its flag is TRUE;
                       # the statement tables (st_k*, st_bar_*: statement_dxfs)
        self.merges = []   # 3.0.0 (2026-12-01): merged ranges ("C4:F4") - a block header spans its block's columns

    def put(self, c, r, content, style):
        self.cells[(c, r)] = (content, style)

    def block(self, nrows):
        r0 = self.row; self.row += nrows + 2; return r0


def sheet_xml(ds, styles):
    rows = {}
    for (c, r), (content, st) in sorted(ds.cells.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        s = styles.get(st, 0)
        ref = '%s%d' % (col(c), r)
        if content == '':
            cell = '<c r="%s" s="%d"/>' % (ref, s)          # styled, empty (the DynaRange writes its element here)
        elif isinstance(content, (int, float)):
            cell = '<c r="%s" s="%d"><v>%s</v></c>' % (ref, s, content)
        else:
            f = content[1:] if str(content).startswith('=') else '"%s"' % str(content).replace('"', '""')
            cell = '<c r="%s" s="%d"><f>%s</f></c>' % (ref, s, esc(f))
        rows.setdefault(r, []).append(cell)
    cols = ''.join('<col min="%d" max="%d" width="%s" customWidth="true"%s/>' % (c, c, w, ' hidden="true"' if c in ds.hidden_cols else '')
                   for c, w in sorted(ds.widths.items()))
    body = ''.join('<row r="%d"%s%s>%s</row>' % (r, ' hidden="true"' if r in ds.hidden_rows else '',
                                                (' ht="%s" customHeight="true"' % ds.row_ht[r]) if r in ds.row_ht else '', ''.join(cs))
                   for r, cs in sorted(rows.items()))   # default rows: chart anchors count them
    return ('<?xml version="1.0" encoding="UTF-8" standalone="no" ?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheetPr filterMode="false"><pageSetUpPr fitToPage="false"/>'
            '</sheetPr><dimension ref="A1"/><sheetViews><sheetView tabSelected="false" workbookViewId="0"/></sheetViews>'
            '<sheetFormatPr defaultColWidth="9.140625" defaultRowHeight="15"/>%s<sheetData>%s</sheetData>%s</worksheet>'
            % (('<cols>%s</cols>' % cols) if cols else '', body,
               (('<mergeCells count="%d">%s</mergeCells>' % (len(ds.merges), ''.join('<mergeCell ref="%s"/>' % m_ for m_ in ds.merges)))
                if getattr(ds, 'merges', None) else '') +   # Designer's place: right after sheetData, before the rules
               ''.join('<conditionalFormatting sqref="%s"><cfRule type="expression" dxfId="%d" priority="%d" stopIfTrue="false">'
                       '<formula>%s</formula></cfRule></conditionalFormatting>' % (c_[0], styles[c_[2] if len(c_) > 2 else 'dxf_unlock'], i + 1, esc(c_[1]))
                       for i, c_ in enumerate(ds.cf))))


PLAN_FMT = '#,##0'   # the stylesheet's planning number format (Input / Regular / Regular Total)
PLAN_FMT_RATE = '#,##0.00'   # a price / rate in a planning grid (user 2026-11-23)
TEXT_FMT = '@'   # D26d: the text format of a comment cell (a typed "123" stays text)
COMMENT_PX = 168   # D26d: the comment column (24 units): room for a short note, the rest shows in the cell on click


DXF_CALC = '<dxf><fill><patternFill patternType="solid"><fgColor tint="0"/><bgColor rgb="FFF0F0F0" tint="0"/></patternFill></fill></dxf>'   # a read-only line-item row (calc token)


def add_styles(b, formats, calc_dxf=False, inputs=False, lock=False, derived=(), in_tot_dxf=False):
    """every grid cell format is LINKED to a style class of the stylesheet workbook StylesheetOnePlatform (the user's
    reports do it; an unlinked input cell showed a corner mark in Jedox). -> {key: xf index, 'dxf_unlock': dxf index}
    lock (2026-12-07, a report with planning cells, wss_lockcf): the input xfs are the Input class itself - its fill, its
    thin #F9FAFB border, UNLOCKED - and the dxf LOCKS a closed cell (white, protection locked): {.., 'dxf_lock': index};
    derived: the keys wss_lockcf.plan asked for - 'lk|<input key>' (an input cell outside every lock range: the locked
    input xf as before) and 'ul|<key>' (that style unlocked)
    in_tot_dxf (12-08): add the dxf_in_tot dxf (bold only - over the static Input class it is the Input Total look)"""
    import wss_stylesheet as SS
    w = SS.StyleWriter(b.f['xl/styles.xml'])
    out = {}
    # NO border on any grid cell (user, import 2026-11-19: the class borders drew black header lines, a grey line above
    # every total row and a grid round the inputs; "if it is contradicting with the stylesheet, then just overwrite
    # this"). The cells stay linked to their class - fill, font, number format and lock come from it.
    out['head'] = w.xf('16|Blue Header', fill='20355F', size=9, bold=True, halign='left', border='none')        # navy header row
    out['head_r'] = w.xf('16|Blue Header', fill='20355F', size=9, bold=True, halign='right', border='none')
    # row / measure labels: linked to the row classes with their border OFF (as the reference reports do;
    # with the class border the DynaRange showed dark boxes around every label - import 2026-11-19)
    out['label'] = w.xf('05|Row 2nd lev.', border='none')                                        # keys and helper cells
    out['label_b'] = w.xf('04|Row 1st lev.', border='none')
    out['grid_label'] = w.xf('05|Row 2nd lev.', border='none')
    out['el_label'] = w.xf('04|Row 1st lev.', border='none')                                     # the planned element
    out['calc_label'] = w.xf('11|Regular Total', numfmt='General', halign='left', border='none')
    hair = '<border><left/><right/><top/><bottom style="thin"><color rgb="FFE5E7EB"/></bottom><diagonal/></border>'   # token line
    rule = '<border><left/><right/><top/><bottom style="medium"><color rgb="FF20355F"/></bottom><diagonal/></border>'  # navy rule
    out['st_head'] = w.xf('05|Row 2nd lev.', fill='none', bold=True, halign='left', border=rule, color='212B36')
    out['st_head_r'] = w.xf('05|Row 2nd lev.', fill='none', bold=True, halign='right', border=rule, color='212B36')
    out['st_label'] = w.xf('05|Row 2nd lev.', fill='none', bold=False, border=hair, color='212B36')
    out['st_grp'] = w.xf('05|Row 2nd lev.', fill='none', bold=True, halign='left', border='none', color='212B36')   # a block header (version + year)
    nums_ = [f for f in formats if f != TEXT_FMT]   # D26d: '@' = a comment column's text cells (their own class below)
    for f in nums_:
        out['st_num:' + f] = w.xf('08|Regular', numfmt=f, fill='none', bold=False, border=hair, color='212B36')
        out['st_pct:' + f] = w.xf('08|Regular', numfmt=f, fill='none', bold=False, border=hair, color='6E7881', italic=True)
    if TEXT_FMT in formats:   # a typed comment: the Input class as text, left aligned, locked until the lock rule opens it
        out['in_text'] = w.xf('09|Input', numfmt=TEXT_FMT, locked=True, fill='none', border='none', halign='left') if not lock else \
            w.xf('09|Input', numfmt=TEXT_FMT, locked=False, halign='left')   # 12-07 lock: the class look, unlocked; the lock rule closes it
    for f in nums_:
        out['num:' + f] = w.xf('08|Regular', numfmt=f, border='none')
        # an input cell: the stylesheet's Input class, LOCKED with no fill while closed - the lock CF opens it (fill +
        # protection), which is then exactly the class look
        bd_ = None if inputs else 'none'   # 12-07: a report with input cells - the class's own thin white border (StylesheetOnePlatform row 31)
        if lock:   # 12-07: the stylesheet's Input / Input Total class itself (fill, thin #F9FAFB border, unlocked) - the lock rule closes it
            out['in:' + f] = w.xf('09|Input', numfmt=f, locked=False)
            out['in_tot:' + f] = w.xf('12|Input Total', numfmt=f, locked=False)
        else:
            out['in:' + f] = w.xf('09|Input', numfmt=f, locked=True, fill='none', border=bd_)
            out['in_tot:' + f] = w.xf('12|Input Total', numfmt=f, locked=True, fill='none', border=bd_)
        out['calc:' + f] = w.xf('11|Regular Total', numfmt=f, border='none')
    # the Parameter sheet (structured like the Jedox planning templates): navy section headers, bold names, values, a navy
    # outline around each block and white inner lines
    navy, white, grid_c = '20355F', 'FFFFFF', 'F9FAFB'
    f_head = '<font><name val="Segoe UI"/><b val="true"/><color rgb="FF%s" tint="0"/><sz val="8"/></font>' % white
    f_name = '<font><name val="Segoe UI"/><b val="true"/><color rgb="FF212A36" tint="0"/><sz val="9"/></font>'
    f_val = '<font><name val="Segoe UI"/><b val="false"/><color rgb="FF212A36" tint="0"/><sz val="9"/></font>'
    fill_n = '<fill><patternFill patternType="solid"><fgColor rgb="FF%s" tint="0"/><bgColor auto="true" tint="0"/></patternFill></fill>' % navy
    fill_0 = '<fill><patternFill patternType="none"/></fill>'
    def bord(l, r, t, b_):
        side = lambda nm, outer: '<%s style="thin"><color rgb="FF%s" tint="0"/></%s>' % (nm, navy if outer else grid_c, nm)
        return '<border outline="true">%s%s%s%s</border>' % (side('left', l), side('right', r), side('top', t), side('bottom', b_))
    for role, font, fill in (('p_head', f_head, fill_n), ('p_th', f_head, fill_n), ('p_name', f_name, fill_0), ('p_val', f_val, fill_0)):
        for edges in range(16):
            l, r, t, b_ = [(edges >> k) & 1 for k in range(4)]
            out['%s:%d' % (role, edges)] = w.raw(font, fill, bord(l, r, t, b_), 'General', '<alignment horizontal="left" vertical="center"/>')
    for k_ in sorted(derived):   # wss_lockcf: an input cell no lock rule covers stays locked; another cell a rule may open, unlocked
        if k_.startswith('lk|'):
            k0 = k_[3:]
            if k0 == 'in_text': out[k_] = w.xf('09|Input', numfmt=TEXT_FMT, locked=True, fill='none', border='none', halign='left')
            else:
                cls_, f_ = ('12|Input Total', k0[7:]) if k0.startswith('in_tot:') else ('09|Input', k0[3:])
                out[k_] = w.xf(cls_, numfmt=f_, locked=True, fill='none', border=None)
        elif k_.startswith('ul|'):
            i_ = out[k_[3:]] - w.base['xf']
            if i_ < 0: raise SpecError('internal: the lock form cannot derive an unlocked %s' % k_[3:])
            x_ = w.new['xf'][i_]
            if '<protection' in x_: x_ = re.sub(r'<protection[^>]*/>', '<protection locked="false"/>', x_)
            elif '<extLst>' in x_: x_ = x_.replace('<extLst>', '<protection locked="false"/><extLst>', 1)
            else: x_ = x_.replace('</xf>', '<protection locked="false"/></xf>') if x_.endswith('</xf>') else x_[:-2] + '><protection locked="false"/></xf>'
            out[k_] = w._add('xf', x_)
    b.f['xl/styles.xml'] = w.styles_xml()
    st = b.f['xl/styles.xml']
    blue = SS.load()['09|Input']['fill']
    rgb = (re.search(r'rgb="FF([0-9A-F]{6})"', blue) or [0, 'E8F1F5'])[1]
    wb_ = '<color rgb="FFF9FAFB" tint="0"/>'   # 12-07 (user): the opened input cell = the stylesheet's Input look - blue + thin white lines
    unlock = ('<dxf><fill><patternFill patternType="solid"><fgColor rgb="FF%s" tint="0"/><bgColor rgb="FF%s" tint="0"/></patternFill></fill>'
              '<border><left style="thin">%s</left><right style="thin">%s</right><top style="thin">%s</top><bottom style="thin">%s</bottom></border>'
              '<protection locked="false"/></dxf>' % (rgb, rgb, wb_, wb_, wb_, wb_)) if inputs else \
             ('<dxf><fill><patternFill patternType="solid"><fgColor tint="0"/><bgColor rgb="FF%s" tint="0"/></patternFill></fill>'
              '<protection locked="false"/></dxf>' % rgb)
    if lock:   # 12-07 (the reference reports): the rule LOCKS a closed cell and paints it white
        unlock = ('<dxf><fill><patternFill patternType="solid"><fgColor rgb="FFFFFFFF" tint="0"/><bgColor rgb="FFFFFFFF" tint="0"/></patternFill></fill>'
                  '<protection locked="true"/></dxf>')
    dx = re.search(r'(<dxfs[^>]*>)(.*?)(</dxfs>)|<dxfs[^>]*/>', st, re.S)
    if dx and dx.group(1):
        ndx = len(re.findall(r'<dxf>|<dxf/>', dx.group(2)))
        st = st[:dx.start(3)] + unlock + st[dx.start(3):]
        st = re.sub(r'<dxfs count="\d+"', '<dxfs count="%d"' % (ndx + 1), st, count=1)
    else:
        ndx = 0
        st = (st[:dx.start()] + '<dxfs count="1">%s</dxfs>' % unlock + st[dx.end():]) if dx else st.replace('</styleSheet>', '<dxfs count="1">%s</dxfs></styleSheet>' % unlock)
    for key, xml_ in statement_dxfs() + ([('dxf_calc', DXF_CALC)] if calc_dxf else []) + list(EXTRA_DXFS) + \
            ([('dxf_in_tot', '<dxf><font><b val="true"/></font></dxf>')] if in_tot_dxf else []):   # 12-08: an open consolidated input cell = Input Total (bold)   # Round G+J: the heat table's 5   # the statement tables: row-type shades, variance colours on each shade, scenario bars
        dx = re.search(r'(<dxfs[^>]*>)(.*?)(</dxfs>)', st, re.S)
        n_ = len(re.findall(r'<dxf>|<dxf/>', dx.group(2)))
        st = st[:dx.start(3)] + xml_ + st[dx.start(3):]
        st = re.sub(r'<dxfs count="\d+"', '<dxfs count="%d"' % (n_ + 1), st, count=1)
        out[key] = n_
    b.f['xl/styles.xml'] = st
    out['dxf_lock' if lock else 'dxf_unlock'] = ndx
    return out


# 3.0.0 (12-01, Round A item 2): a KPI card's comparison line "▲ 4.3%   vs 196.07K Forecast 3+9 2025" must fit ONE line of
# its card (canvas-grid.md: shorten, never wrap). The compiler measures it (Segoe UI, the drawing's text_w) with a wide
# variance and value ("▲ 99.9%   vs 999.99M "); a version Name that does not fit gets a short form - finance
# abbreviations first (Forecast -> FC), then the D30 shortening - read through rngKpiCmpName on the Parameter sheet.
# Versions that fit keep their own text, so a report whose captions fit is built exactly as before.
KPI_CAP_SAMPLE = '▲ 99.9%   vs 999.99M '
VERSION_ABBR = (('forecast', 'FC'), ('budget', 'Bud.'), ('actuals', 'Act.'), ('actual', 'Act.'), ('previous', 'Prev.'),
                ('prior', 'Pr.'), ('rolling', 'Roll.'), ('adjusted', 'Adj.'), ('strategic', 'Strat.'), ('scenario', 'Scen.'),
                ('version', 'Ver.'), ('outlook', 'Outl.'), ('quarter', 'Q'), ('target', 'Tgt.'))
KPI_SHORT_MIN = 3   # a short form below 3 characters says nothing: the label stays and the validator / drawing says it wraps
# printable ASCII advances at 12 px (x100) of the drawing's font (Liberation Sans = Arial metrics, Segoe UI within ~2 %):
# a caption clearly inside or outside its room is decided without loading the drawing's fonts (PIL, ~60 ms on every
# compile); only a text near the edge, or one with other characters, is measured by wss_render.text_w
ADV12 = [333, 333, 427, 667, 667, 1067, 800, 230, 400, 400, 467, 702, 333, 400, 333, 333, 667, 667, 667, 667, 667, 667, 667, 667,
         667, 667, 333, 333, 702, 702, 702, 667, 1219, 800, 800, 867, 867, 800, 733, 933, 867, 333, 600, 800, 667, 1000, 867, 933,
         800, 933, 867, 800, 733, 867, 800, 1133, 800, 800, 733, 333, 333, 333, 562, 667, 400, 667, 667, 600, 667, 667, 333, 667,
         667, 267, 267, 600, 267, 1000, 667, 667, 667, 667, 400, 600, 333, 667, 600, 867, 600, 600, 600, 402, 312, 402, 702]
VERSION_PHRASES = (('latest estimate', 'LE'), ('prior year', 'PY'), ('previous year', 'PY'), ('best case', 'Best'), ('worst case', 'Worst'))


def _adv_w(t):
    """the ASCII table's width of t at 12 px (▲ = 11.9), None when t holds another character."""
    n = 0
    for ch in str(t):
        if ch == '▲': n += 1188; continue
        o = ord(ch)
        if o < 32 or o > 126: return None
        n += ADV12[o - 32]
    return n / 100.0


def short_version(name, fits):
    """the shortest change of a version Name that fits(text) - abbreviations word by word (longest word first), then
    wss_panels.shorten at fewer and fewer characters (never below KPI_SHORT_MIN). None when nothing readable fits."""
    if fits(name): return name
    low_ = name.lower()
    for ph, ab in VERSION_PHRASES:   # whole phrases first: Latest Estimate -> LE (never "La. Esti.")
        if ph in low_:
            i_ = low_.index(ph); cand = (name[:i_] + ab + name[i_ + len(ph):]).strip()
            if fits(cand): return cand
            name = cand; low_ = name.lower()
    words = name.split()
    order = sorted(range(len(words)), key=lambda i: -len(words[i]))
    cur = list(words)
    for i in order:
        ab = dict(VERSION_ABBR).get(words[i].lower())
        if ab is None: continue
        cur[i] = ab
        if fits(' '.join(cur)): return ' '.join(cur)
    t = ' '.join(cur)
    sh = PN().shorten
    keep_ = [w_ for w_ in t.split() if re.search(r'\d', w_)]   # a word with a digit (3+9, 2026, v2) is never cut
    for n in range(len(t) - 1, KPI_SHORT_MIN - 1, -1):
        x = sh(t, n)
        if all(w_ in x.split() for w_ in keep_) and len(x.rstrip('.…')) >= KPI_SHORT_MIN and fits(x): return x
    return None


def kpi_cmp_names(m, spec, tag_name, pp=False, short_year=None):
    """(Parameter-sheet formula of rngKpiCmpName, [INFO lines]) when a comparison version's caption does not fit the
    narrowest KPI card of the report - else (None, [INFO lines]). tag_name: the year tag the caption adds (its sample
    is " <year>"). short_year (pp only, a list): import 2026-12-07 - a version that cannot fit even shortened with
    " 2026" is tried with the short year " ’26" ("FC 3+9 ’26 −0.2pp"); those versions are appended to the list."""
    kp = [k for k in spec.get('kpis') or [] if not (isinstance(k, dict) and k.get('_stack'))]   # finalise: the KPI row only (a stack card is wider)
    if not kp: return None, []
    W_ = spec.get('width') or L.ROW_W
    try: cws = [L.kpi_spacing(len(r_), W_)[0] for r_ in L.split_kpis(kp)]
    except Exception: return None, []
    if not cws: return None, []
    cw = min(cws)
    iw = cw - L.KPI_PAD[1] - L.KPI_PAD[3]
    TW_ = []
    def tw(t, px):   # the drawing's own measure, loaded only for a text near the edge
        if not TW_:
            try:
                import wss_render as R
                TW_.append(R.text_w)
            except Exception:
                TW_.append(lambda t_, px_, b=False: int(len(str(t_)) * px_ * 0.55))
        return TW_[0](t, px)
    tf = m.f_by_role.get('time') or {}
    yp = (T.parse(m.pat, str(tf.get('default') or '')) or (None, None))[1] if m.pat and tf.get('default') else None
    ys = (' %s' % (T.make(m.pat, 'year', yp - 1) or (yp - 1))) if (tag_name and yp) else (' 2025' if tag_name else '')
    cap_ = TK().PP_SAMPLE if pp else KPI_CAP_SAMPLE   # Round G+J: a % KPI card's line is "▲  vs 30.0% <label> · +2.0 pp"
    room_e = iw - _adv_w(cap_)
    YS_ = [ys]
    def fits(t):
        if pp:   # import 2026-12-04: the % card's whole line as Jedox draws it (bold ~13 px) - the ASCII estimate let it wrap
            tw('x', 12)   # loads the drawing's measure into TW_
            return TK().pp_line_fits(t + YS_[0], iw, TW_[0])
        e = _adv_w(t + ys)
        if e is not None:   # clearly inside / outside (12 % + 4 px either side of the edge): no font needed
            if e * 1.12 + 4 <= room_e: return True
            if e >= (room_e + 4) * 1.12: return False
        return tw(t + ys, 12) <= iw - tw(cap_, 12)
    room = int(room_e)
    if pp:   # import 12-04: the room the pp line leaves for "<version> <year>" (the INFO line says it)
        tw('x', 12); K_ = TK()
        room = int(iw / K_.PP_LINE_SCALE - TW_[0](K_.PP_LINE_SAMPLE[0] + K_.PP_LINE_SAMPLE[1], 13, True))
    cf = m.f_by_role.get('comparison')
    vers = list(cf.get('list') or []) if cf else [v for v in m.els[m.vdim] if ACTUAL_RX.match(v)][:1]
    short, info, nofit = {}, [], []
    sy_ = {}
    for v in vers:
        if fits(v): continue
        x = short_version(v, fits)
        if x is None and pp and short_year is not None and len(ys) > 3 and ys[-2:].isdigit():
            YS_[0] = ' \u2019' + ys[-2:]   # import 2026-12-07: the short year on the pp line only - the year stays labelled
            x = v if fits(v) else short_version(v, fits)
            YS_[0] = ys
            if x is not None: sy_[v] = x
        if x is None: nofit.append(v)
        elif x != v: short[v] = x
    seen = {}
    for v, x in list(short.items()):   # two versions alike after shortening: both keep their Name (never a wrong label)
        if x in seen or any(x == o for o in vers if o != v):
            info.append('KPI comparison: "%s" and "%s" would both read "%s" - both keep their Name' % (seen.get(x, x), v, x))
            short.pop(v, None); short.pop(seen.get(x), None)
        seen[x] = v
    for v, x in sy_.items():   # a short-year version keeps its place only with the short name it was measured with
        if x == v or short.get(v) == x: short_year.append(v)
        else: nofit.append(v)
    if nofit:
        info.append('KPI comparison: %s cannot fit one line of a %d px card even shortened - it wraps; KPI rows of at most 4 cards ("kpis" as a list '
                    'of rows, [[...], [...]]) or "width": 1288 give every card 240 px' % (', '.join('"%s"' % v for v in nofit), cw))
    if short_year:
        info.append('KPI comparison: %s with the short year on the pp line (%s) - "<version>%s" does not fit one line of a %d px card' % (
            ', '.join('"%s"' % v for v in short_year), '; '.join('"%s%s"' % (short.get(v, v), ' \u2019' + ys[-2:]) for v in short_year), ys, cw))
    if not short: return None, info
    info.append('KPI comparison: %s (a %d px KPI card holds about %d px of label on one line)' % (
        '; '.join('%s -> %s' % (v, x) for v, x in short.items()), cw, room))
    if cf:
        var = '@' + cf['var']
        f_ = var
        for v, x in reversed(list(short.items())):
            f_ = 'IF(%s="%s","%s",%s)' % (var, v.replace('"', '""'), x.replace('"', '""'), f_)
        return '=' + f_, info
    v0 = vers[0]
    return '="%s"' % short.get(v0, v0).replace('"', '""'), info


def default_splash(m, tref=None):
    """the planning commands of the Jedox planning templates: delete, +5/10/15 %, copy the previous year's Actual (with rules),
    in the model's own time naming. Labels through LOCALIZE: translated when the tenant has the translation. tref: the
    grid's own year ("2027", D26b) instead of the period filter."""
    out = [('#0', '=LOCALIZE("Delete value")')]
    for p_ in (5, 10, 15): out.append(('##%d%%' % p_, '=LOCALIZE("Increase by %d%%")' % p_))
    acts = [v for v in m.els[m.vdim] if ACTUAL_RX.match(v)]
    y = year_expr(m.pat, tref or ('@' + m.f_by_role['time']['var'])) if m.pat else None
    if acts and y and m.pat.get('year'):
        prev = T.build_expr(m.pat, 'year', '(VALUE(%s)-1)' % y, None) if '{yyyy}' in m.pat['year'] else None
        if prev:
            out.append(('="copy "&%s&";%s withrules"' % (prev, acts[0]), '=LOCALIZE("Copy %s")&" "&%s' % (acts[0].replace('"', '""'), prev)))   # 3.0.0 (12-01): no "|" key - Jedox showed "Copy Actual|2026" (E4 form, import-proven)
    return out


def grid_fixed_check(m, p, rdim, what, fdims):
    """3.0.0 (D26a, opt-in): an input panel's own "fixed": {dimension: element} - the grid reads and WRITES that element
    (the hackathon grid: Order Status "Planned"), whatever the report's pin or filter of that dimension says. The element is
    written, so it must be a base element; the measure, version, time, row and input-layer dimensions are the grid's own."""
    gf = p.get('fixed')
    if gf is None: return
    if not isinstance(gf, dict) or not gf or not all(isinstance(k, str) and isinstance(v, str) for k, v in gf.items()):
        m.err.append('%s: "fixed" on an input panel is an object {dimension: element}' % what); return
    vt = next((d for d in m.dims if {'input', 'adjusted'} <= {e.lower() for e in m.els[d]}), None)
    own = {m.mdim: 'its measures', m.vdim: 'the Version filter', m.tdim: 'the period filter', rdim: 'its rows', vt: 'the input layer'}
    for d, e in gf.items():
        if d in own and d:
            m.err.append('%s: "fixed" pins %s, which is %s - pin another dimension (e.g. "Order Status": "Planned")' % (what, d, own[d])); continue
        if not m.need(d, e, '%s "fixed"' % what): continue
        if ((m.prof.get('types') or {}).get(d) or {}).get(e) == 'consolidated':
            m.err.append('%s: "fixed" %s "%s" is a consolidation - the grid writes it, an entry would splash into every child; pin a base '
                         'element' % (what, d, e))
        elif d in fdims:   # 3.0.0 (Round E, E2 - user 12-02: the grid kept writing Legal Entity 11 while the filter showed 12)
            m.err.append('%s: "fixed" pins %s "%s", but the page has a %s filter - the grid would ignore it and keep writing "%s" '
                         'whatever the user picks, while the KPI cards and charts follow the filter. Remove the pin so the grid '
                         'follows the filter, or remove the %s filter' % (what, d, e, d, e, d))


def grid_written_dims(m, p):
    """3.0.0 (Round E): the dimensions whose element an input panel's cells get from the page, not from the grid itself -
    every cube dimension except the measure, the version, the time, the rows and the input layer (Input / Adjusted)."""
    rdim = (p.get('rows') or {}).get('dim')
    vt = next((d for d in m.dims if {'input', 'adjusted'} <= {e.lower() for e in m.els[d]}), None)
    cdim = (p.get('members') or {}).get('dim') if p.get('columns') == 'monthly' and isinstance(p.get('members'), dict) else None   # 2026-12-07: its column members
    return [d for d in m.dims if d not in (m.mdim, m.vdim, m.tdim, rdim, vt, cdim)]


def pin_label(m, d, e, code=False):
    """"Customer 331": the dimension and the element's Name (the element itself without one, or when the Names do not fit
    the header: code=True); the Name alone when it names the dimension as a word ("All Customers"), and a version alone
    ("Budget")."""
    nm = str(e) if code else str(((m.prof.get('names') or {}).get(d) or {}).get(e) or e)
    named = re.search(r'(?i)(?<![0-9A-Za-z])%s(?:s|es)?(?![0-9A-Za-z])' % re.escape(d), nm)   # "All Customers" names it
    return nm if d == m.vdim or named else '%s %s' % (d, nm)


def pin_shown(title, d, e, nm):
    """True when the panel title already names the pinned element: its Name as a whole word (a Name of 4+ characters that
    is not a bare number), or its code next to the dimension ("Customer 331") - a bare short code ("12" in "top 12
    products") never counts (Round E review)."""
    t = str(title or '')
    word = lambda x: re.search(r'(?i)(?<![0-9A-Za-z])%s(?![0-9A-Za-z])' % x, t)
    if nm and len(str(nm)) >= 4 and not str(nm).replace('.', '').isdigit() and word(re.escape(str(nm))): return True
    return bool(word(r'%s\s+%s' % (re.escape(d), re.escape(str(e)))))


def header_room(spec, row, pi, p):
    """the px the card header gives the title (wss_layout.build: the card less its padding, its buttons and its tag);
    None off the grid."""
    W_ = spec.get('width') or L.ROW_W
    cw = (L.layouts(W_).get(row.get('layout')) or [None] * 3)[min(pi, 2)] if W_ in L.GRID_WIDTHS else None
    if not cw: return None
    room = cw - 2 * L.CARD_PAD
    bs = [b for b in p.get('buttons') or [] if isinstance(b, dict)]
    if bs: room -= sum(L.text_px(str(b.get('text') or ''), 'button') for b in bs) + 8 * (len(bs) - 1) + 8
    return room


def grid_coord_check(m, spec, fdims, fixed):
    """3.0.0 (Round E, user 2026-12-02 - "the logic of combo is incorrect, you should also include a customer combobox"):
    E1 - every coordinate of a planning cell comes from the DynaRange row, a ComboBox on the page (@variable) or a
    deliberate pin shown on screen. E3 - a written dimension with no filter that falls back to a consolidation (the
    report pin, the POV or the top: "All Customers") is a spec ERROR: every entry would splash into all its children,
    silently ("allow_splash": true says it is meant). Every other coordinate that no filter selects - the grid's own
    "fixed" and "version", the report's "fixed", the POV - is a pin and is shown in the panel header: the compiler adds
    " · Customer 331" to the title unless the title names it already (p["_pins"]); a pin that cannot fit the header is a
    spec ERROR. A ComboBox of a written dimension that opens on a consolidation gets an INFO line (the first entry splashes)."""
    types = m.prof.get('types') or {}
    names = m.prof.get('names') or {}
    for ri, row in enumerate(spec.get('rows') or []):
        for pi, p in enumerate(row.get('panels') or []):
            if not isinstance(p, dict) or p.get('type') != 'input' or not isinstance(p.get('rows'), dict): continue
            what = 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))
            gf = p.get('fixed') if isinstance(p.get('fixed'), dict) else {}
            pins = []
            gv = p.get('version')   # D26b: the grid's own version - the Version ComboBox may show another one
            if isinstance(gv, str) and gv in m.els.get(m.vdim, []): pins.append((m.vdim, gv))
            if p.get('columns') == 'measures' and isinstance(p.get('time'), str) and p['time'] in m.els.get(m.tdim, []):
                pins.append((m.tdim, p['time']))   # Round G+J (opt-in): an entry table's own time element is a pin, shown in its header
            for d in grid_written_dims(m, p):
                if d in gf:
                    if d not in fdims and isinstance(gf[d], str) and gf[d] in m.els.get(d, []): pins.append((d, gf[d]))
                    continue   # wrong pins are reported by grid_fixed_check (E2: a pin over a filter)
                if d in fdims:
                    f_ = fdims[d]; o_ = f_.get('default') if f_.get('default') is not None else f_.get('root')
                    if not f_.get('hide_empty') and len(m.els.get(d) or []) > 20:   # user 12-03: South Korea under an entity that never sells there
                        m.grid_fixed_info = getattr(m, 'grid_fixed_info', []) + [
                            '%s: the %s ComboBox lists every member - also those with no data for the other filters (a customer of another '
                            'entity), and the grid then shows nothing. Give it "hide_empty": true, "measure": "<a measure of the grid>" so it '
                            'lists only members with data in the selection, and open it ("default") on one that holds data (one read in step 2)'
                            % (what, d)]
                    if o_ is not None and (types.get(d) or {}).get(str(o_)) == 'consolidated' and not p.get('base_only'):
                        m.grid_fixed_info = getattr(m, 'grid_fixed_info', []) + [
                            '%s: the %s ComboBox opens on "%s", a consolidation - the first entry splashes into all its children; '
                            'open it on one base element ("default") unless top-down planning is meant' % (what, d, o_)]
                    continue
                src = 'the report pins it ("fixed")' if d in fixed else 'no filter selects it'
                e = fixed.get(d) or (m.c.get('pov') or {}).get(d) or (m.prof.get('top') or {}).get(d) or (m.els.get(d) or [None])[0]
                if e is None or e not in m.els.get(d, []): continue   # an unknown pin is reported by m.need
                if (types.get(d) or {}).get(e) == 'consolidated' and not p.get('allow_splash'):   # "allow_splash": planning the total, on purpose
                    if p.get('base_only'): continue   # grid_base_check reports it ("pinned to a consolidation")
                    base_ = example_base(m, d, e)
                    m.err.append('%s: the grid writes %s "%s", a consolidation - %s, so every entry would splash into all its '
                                 'children without the user seeing it. Add a ComboBox filter for %s (opening on one base element that holds data%s; '
                                 '"hide_empty": true lists only members with data), or '
                                 'pin one base element on the grid ("fixed": {"%s": "%s"} - the panel header then shows it), or set '
                                 '"allow_splash": true when planning the total is meant' % (what, d, e, src, d,
                                 ', e.g. "%s"' % base_ if base_ else '', d, base_ or '<base element>'))
                elif len(m.els.get(d) or []) > 1: pins.append((d, e))   # a one-element dimension has nothing to choose
            todo = [(d, e) for d, e in pins if not pin_shown(p.get('title'), d, e, str((names.get(d) or {}).get(e) or e))]
            p.pop('_pins', None)
            if not todo: continue
            if not p.get('title'):
                m.err.append('%s: the grid writes %s, which no filter selects - give the panel a "title"; its header shows the pin'
                             % (what, ' and '.join(pin_label(m, d, e, code=True) for d, e in todo))); continue
            shown = [pin_label(m, d, e) for d, e in todo]
            room = header_room(spec, row, pi, p)
            if room and L.text_px(' · '.join([p['title']] + shown), 'title') > room:
                shown = [pin_label(m, d, e, code=True) for d, e in todo]   # long Names: the elements themselves ("Customer 331")
                need = L.text_px(' · '.join([p['title']] + shown), 'title')
                if need > room:
                    m.err.append('%s: its header must show what the grid writes ("%s") and needs ~%d px, the header gives %d - shorten '
                                 'the title by ~%d px' % (what, ' · '.join(shown), need, room, need - room)); continue
            p['_pins'] = shown
            m.grid_fixed_info = getattr(m, 'grid_fixed_info', []) + ['%s: the grid writes %s - pinned, shown in its header'
                                                                     % (what, ' and '.join(shown))]


def example_base(m, d, e):
    """a base element under the consolidation e for the error's example: its first leaf in the profile's hierarchy, else the
    first base element listed after it (a word or code, never a placeholder such as "~")."""
    types = (m.prof.get('types') or {}).get(d) or {}
    h = (m.prof.get('hierarchy') or {}).get(d) or {}
    lv = leaves(h, e) if e in h else set()
    cand = [x for x in m.els[d] if x in lv] + m.els[d][m.els[d].index(e) + 1:] + m.els[d]
    return next((x for x in cand if types.get(x) != 'consolidated' and re.search(r'[0-9A-Za-z]', str(x))), None)


def grid_title(p):
    """the input panel's header text: its title, then every pin it writes (" · Customer 331", grid_coord_check)."""
    t = p.get('title')
    return ' · '.join([t] + list(p.get('_pins') or [])) if t and p.get('_pins') else t


def grid_vy_check(m, p, rdim, what):
    """3.0.0 (D26b, opt-in): "version" / "year" on an input panel - the grid always shows and writes that version / year
    (the hackathon grid: Budget of the planning year), whatever the Version and period filters select; KPI cards, charts
    and tables keep following the filters. An Actual version is never open for input; the year must be a year element
    whose 12 months exist; line-item grids (rows = the measure dimension) do not take them yet."""
    gv, gy = p.get('version'), p.get('year')
    if gv is None and gy is None: return
    if rdim == m.mdim:
        m.err.append('%s: "version" / "year" on a line-item grid (rows = %s) are not available yet - set them by the filters' % (what, m.mdim)); return
    said = []
    if gv is not None:
        if not isinstance(gv, str) or not m.need(m.vdim, gv, '%s "version"' % what): pass
        elif ACTUAL_RX.match(gv):
            m.err.append('%s: "version" "%s" is the Actual version - it is never open for input; plan a Budget or forecast version' % (what, gv))
        else: said.append(gv)
    if gy is not None:
        py_ = T.parse(m.pat, str(gy), 'year') if m.pat and isinstance(gy, str) else None
        if not py_ or py_[0] != 'year' or py_[1] is None:
            m.err.append('%s: "year" "%s" is no year element of %s (e.g. "%s")' % (what, gy, m.tdim, T.make(m.pat, 'year', 2027) if m.pat else '2027'))
        elif any(T.make(m.pat, 'month', py_[1], n_) not in m.els[m.tdim] for n_ in (1, 12)) if m.pat.get('month') else False:
            m.err.append('%s: "year" %s has no months in %s - a grid plans 12 months' % (what, gy, m.tdim))
        elif m.need(m.tdim, str(gy), '%s "year"' % what): said.append(str(gy))
    if said:
        m.grid_fixed_info = getattr(m, 'grid_fixed_info', []) + ['%s: the grid always shows and writes %s - the %s filter%s change the rest of '
                            'the report only' % (what, ' '.join(said), ' and '.join(x for x, k in (('Version', gv), (m.tdim, gy)) if k is not None),
                                                 's' if gv is not None and gy is not None else '')]


REF_KEYS = ('version', 'year', 'fixed')


def grid_ref_check(m, p, rdim, what):
    """3.0.0 (D26c, opt-in): "reference": [{"version": "Actual", "year": -1}, ...] on an input panel - read-only columns
    LEFT of the year total (the hackathon grid: Actual of the year before and of the planning year), each the year total
    of its version and year on the grid's own rows and pins. "year": a number of years from the grid's year (its own
    "year" or the period filter's) or a year element; "fixed": {dimension: element} reads another element of a pinned
    dimension (the grid writes Order Status "Planned", the Actual sits on "All Order Status") - a consolidation is fine,
    the column is never typed. Line-item grids (rows = the measure dimension) take them too (Round G+J): each line's own
    value in that version and year, in the value layer of the report."""
    refs = p.get('reference')
    if refs is None: return
    if not isinstance(refs, list) or not refs or not all(isinstance(x, dict) for x in refs):
        m.err.append('%s: "reference" on an input panel is a list of {"version": ..., "year": ...} objects' % what); return
    # Round G+J (2026-12-03): line-item grids take them too (the reference reports' Overheads and Capex: the comparison's FY per line)
    vt = next((d for d in m.dims if {'input', 'adjusted'} <= {e.lower() for e in m.els[d]}), None)
    own = {m.mdim: 'the grid\'s measures', m.vdim: 'its "version"', m.tdim: 'its "year"', rdim: 'the grid\'s rows', vt: 'the input layer'}
    gy = p.get('year') if isinstance(p.get('year'), str) else None
    gyn = (T.parse(m.pat, gy, 'year') or (None, None))[1] if gy and m.pat else None
    dflt = str((m.f_by_role.get('time') or {}).get('default') or '')
    if p.get('_year_picker'): dflt = str(p['_year_picker']['default'])   # D27: the grid's own ComboBox opens on its year
    dyn_ = (T.parse(m.pat, dflt, 'year') or (None, None))[1] if m.pat and dflt else None
    ywd = m.c.get('years_with_data') or {}
    seen, said, ok_all = set(), [], True
    for i, rf in enumerate(refs):
        w_ = '%s "reference" %d' % (what, i + 1)
        bad = [k for k in rf if k not in REF_KEYS]
        if bad:
            m.err.append('%s: unknown key(s) %s - a reference column takes %s' % (w_, ', '.join(bad), ', '.join('"%s"' % k for k in REF_KEYS))); ok_all = False; continue
        v, y, fx = rf.get('version'), rf.get('year'), rf.get('fixed')
        if not isinstance(v, str) or not v:
            m.err.append('%s: needs "version" (the version it shows, e.g. "Actual")' % w_); ok_all = False; continue
        if not m.need(m.vdim, v, '%s "version"' % w_): ok_all = False; continue
        target = None   # the year element it shows when the grid's year is known (its own "year", else the opening year)
        if isinstance(y, bool) or not isinstance(y, (int, str)):
            m.err.append('%s: needs "year" - a number of years from the grid\'s year (-1 = the year before, 0 = the same year) '
                         'or a year element' % w_); ok_all = False; continue
        if isinstance(y, str):
            py_ = T.parse(m.pat, y, 'year') if m.pat else None
            if not py_ or py_[0] != 'year' or py_[1] is None:
                m.err.append('%s: "year" "%s" is no year element of %s' % (w_, y, m.tdim)); ok_all = False; continue
            if not m.need(m.tdim, y, '%s "year"' % w_): ok_all = False; continue
            target = y
        else:
            if not -5 <= y <= 5:
                m.err.append('%s: "year" %d - a reference is at most 5 years from the grid\'s year' % (w_, y)); ok_all = False; continue
            if not m.pat or not m.pat.get('year') or (gyn is None and y != 0 and (not year_expr(m.pat, 'x') or '{yyyy}' not in m.pat['year'])):
                m.err.append('%s: the time naming %s cannot build a year %+d from the period filter - give a year element ("year": '
                             '"2026")' % (w_, T.describe(m.pat) if m.pat else '(unknown)', y)); ok_all = False; continue
            base_y = gyn if gyn is not None else dyn_
            if base_y is not None:
                target = T.make(m.pat, 'year', base_y + y)
                if target not in m.els[m.tdim]:
                    m.err.append('%s: the year %+d of %s is %s, which is no element of %s - the column would show an error' %
                                 (w_, y, gy or 'the opening year %s' % dflt, target, m.tdim)); ok_all = False; continue
            if gyn is None and y:   # the period filter picks the year: years whose reference year is missing (INFO only)
                miss = [x for x in year_roots(m) if (T.parse(m.pat, x, 'year') or (None, None))[1] is not None
                        and T.make(m.pat, 'year', T.parse(m.pat, x, 'year')[1] + y) not in m.els[m.tdim]]
                if miss:
                    m.grid_fixed_info = getattr(m, 'grid_fixed_info', []) + ['%s: in %s the year %+d is no element of %s - the column '
                                                                             'shows an error there' % (w_, ', '.join(miss), y, m.tdim)]
        if fx is not None:
            if not isinstance(fx, dict) or not fx or not all(isinstance(a, str) and isinstance(b, str) for a, b in fx.items()):
                m.err.append('%s: "fixed" is an object {dimension: element}' % w_); ok_all = False; continue
            stop = False
            for d, e in fx.items():
                if d in own and d:
                    ex_ = next((x for x in m.dims if x not in own), None)
                    m.err.append('%s: "fixed" pins %s, which is %s - pin another dimension%s' % (w_, d, own[d], (' (e.g. %s)' % ex_) if ex_ else ''))
                    stop = True
                elif not m.need(d, e, '%s "fixed"' % w_): stop = True
            if stop: ok_all = False; continue
        key = (v, target or y, json.dumps(fx or {}, sort_keys=True))
        if key in seen:
            m.err.append('%s: the same column as an earlier reference' % w_); ok_all = False; continue
        if isinstance(p.get('version'), str) and v == p['version'] and not fx and (y == 0 if gyn is None else target == gy):
            m.err.append('%s: %s %s is the grid\'s own year total - a reference shows another version or year' % (w_, v, target or gy or 'of the same year'))
            ok_all = False; continue
        seen.add(key)
        nod = target and v in ywd and target not in (ywd.get(v) or [])
        said.append('%s %s%s%s' % (v, target or ('%+d' % y), (' at %s' % ', '.join('%s "%s"' % kv for kv in fx.items())) if fx else '',
                                   ' (no data in the model profile)' if nod else ''))
    if said and ok_all:
        m.grid_fixed_info = getattr(m, 'grid_fixed_info', []) + ['%s: reference column(s) %s - read-only, left of the year total, on the '
                                                                 'grid\'s rows and pins' % (what, '; '.join(said))]


def grid_comment_check(m, p, rdim, what):
    """3.0.0 (D26d, opt-in): "comment": "<text measure>" on an input panel - one typed note per element and year in a column
    RIGHT of the months (the hackathon grid's Comment column), at the grid's own version, year and pins, in the Input layer.
    The measure must be a TEXT measure of the cube (a string element; the model profile lists them). A text measure among
    the typed "measures" / calculated "show" is a spec ERROR: it would be built as a number cell."""
    tm = (m.c or {}).get('text_measures') or []
    for mm in p.get('measures') or []:   # typed as a number: wrong (a calculated "show" row of a text measure reads it as before)
        if mm in tm:
            m.err.append('%s: "%s" is a TEXT measure (a string element) - a typed number row cannot hold it; give it as "comment": "%s" '
                         '(a note per element, right of the months)' % (what, mm, mm))
    cm = p.get('comment')
    if cm is None: return
    if not isinstance(cm, str) or not cm.strip():
        m.err.append('%s: "comment" is the name of a TEXT measure (e.g. "%s")' % (what, tm[0] if tm else 'Comment')); return
    if rdim == m.mdim:
        m.err.append('%s: a "comment" column on a line-item grid (rows = %s) is not available yet' % (what, m.mdim)); return
    if not m.need(m.mdim, cm, '%s "comment"' % what): return
    if cm not in tm:
        m.err.append('%s: "comment" "%s" is a number measure - a comment column needs a TEXT measure (a string element of %s)%s'
                     % (what, cm, m.mdim, ': %s' % ', '.join(tm) if tm else '; the cube has none - add one to the model '
                        '(a model change (not part of Jedox Experience)) or leave the comment out')); return
    if cm in (p.get('measures') or []): return   # said above
    if cm in (p.get('show') or []):
        m.err.append('%s: "%s" is both a "show" row and the "comment" - give it once' % (what, cm)); return
    m.grid_fixed_info = getattr(m, 'grid_fixed_info', []) + ['%s: comment column "%s" - one note per element and year, typed '
                                                             'where the version is open (not Actual)' % (what, cm)]


def grid_base_check(m, p, rdim, what, fdims):
    """3.0.0 (D26e, opt-in): "base_only": true on an input panel - every typed cell of the grid opens only where its row AND
    every other coordinate it writes (filters, pins, the grid's "fixed") are base elements, so no entry ever splashes into
    children (the hackathon grid's ETYPE flags). The year total stays open on base rows - typing it spreads over its
    months, the standard planning input; a note ("comment") is never a splash and is not gated. A pin on a consolidation
    with no filter of that dimension would close the grid for good - a spec ERROR; a filter that opens on a consolidation
    is said in an INFO line (nothing is open until a base element is selected)."""
    g = p.get('base_only')
    if g is None: return
    if not isinstance(g, bool):
        m.err.append('%s: "base_only" is true or false' % what); return
    if not g: return
    if rdim == m.mdim:
        m.err.append('%s: "base_only" on a line-item grid (rows = %s) is not available yet - its subtotals are read-only already' % (what, m.mdim)); return
    if p.get('allow_splash'):
        m.err.append('%s: "base_only" and "allow_splash" contradict each other - ASK THE USER whether an entry on a consolidation may '
                     'splash into its children' % what); return
    vt = next((d for d in m.dims if {'input', 'adjusted'} <= {e.lower() for e in m.els[d]}), None)
    types = m.prof.get('types') or {}
    gf = p.get('fixed') if isinstance(p.get('fixed'), dict) else {}
    cons_f, cons_pin = [], []
    for d in m.dims:
        if d in (m.mdim, m.vdim, m.tdim, vt, rdim): continue
        if d in gf: continue   # D26a: a grid's "fixed" element is base (its own check)
        if d in fdims:
            e = fdims[d].get('default') or fdims[d].get('root')
            if e is not None and (types.get(d) or {}).get(str(e)) == 'consolidated': cons_f.append('%s "%s"' % (d, e))
            continue
        fx_ = getattr(m, 'fixed', None) or (m.spec.get('fixed') or {})   # the report's pins (m.fixed is set after the checks)
        e = fx_.get(d) if d in fx_ else ((m.c.get('pov') or {}).get(d) or (m.prof.get('top') or {}).get(d) or (m.els[d] or [None])[0])
        if e is not None and (types.get(d) or {}).get(e) == 'consolidated': cons_pin.append('%s "%s"' % (d, e))
    cm_ = [x for x in (p.get('measures') or []) if (types.get(m.mdim) or {}).get(x) == 'consolidated']
    vf_ = m.f_by_role.get('version') or {}
    vl_ = [p['version']] if isinstance(p.get('version'), str) else (vf_.get('list') or [])
    cv_ = [x for x in vl_ if (types.get(m.vdim) or {}).get(x) == 'consolidated']
    if cm_ or cv_:   # the base test covers rows, filters and pins - a typed measure / version is the grid's own: base by the spec
        m.err.append('%s: "base_only" with %s - a consolidation splashes into its children; type base %s only' % (
            what, ', '.join(['measure "%s"' % x for x in cm_] + ['version "%s"' % x for x in cv_]),
            'measures and versions' if cm_ and cv_ else 'measures' if cm_ else 'versions')); return
    if cons_pin:
        m.err.append('%s: "base_only" with %s pinned to a consolidation - no cell could ever be typed; add a filter of %s or pin a base '
                     'element (the grid\'s "fixed")' % (what, ', '.join(cons_pin), 'that dimension' if len(cons_pin) == 1 else 'those dimensions')); return
    m.grid_fixed_info = getattr(m, 'grid_fixed_info', []) + ['%s: "base_only" - input opens only on base rows with every filter on a base '
                        'element (no entry splashes; the year total still spreads over its months)%s' % (what, (
                        '; it opens with %s, a consolidation - nothing is open until a base element is selected' % ', '.join(cons_f)) if cons_f else '')]


SPLASH_KEYS = ('cells', 'measures', 'commands')


def grid_splash_check(m, p, rdim, what):
    """3.0.0 (D26f): "splash": true | {"cells": "year" | "months" | "all", "measures": [typed measures], "commands": [[value,
    label], ...]} - a misspelt value was read as "all" (any "cells" other than year / months) and a measure that is not typed
    got no dropdown, both silently."""
    sp = p.get('splash')
    if not sp or sp is True: return   # no splash (None, false, 0, "", {}) or the default
    if not isinstance(sp, dict):
        m.err.append('%s: "splash" is true or {"cells": "year" | "months" | "all", "measures": [...]}' % what); return
    bad = [k for k in sp if k not in SPLASH_KEYS and k not in ('like', 'copy_if_data')]   # 3.0.0 (E4, opt-in): wss_panels
    if bad: m.err.append('%s: "splash" key(s) %s unknown - it takes %s' % (what, ', '.join(bad), ', '.join('"%s"' % k for k in SPLASH_KEYS)))
    if 'like' in sp or 'copy_if_data' in sp: PN().e4_check(m, p, rdim, what)
    if sp.get('cells', 'year') not in ('year', 'months', 'all'):
        m.err.append('%s: "splash" "cells" "%s" - use "year" (the year total), "months" or "all"' % (what, sp.get('cells')))
    ms = sp.get('measures')
    if ms and rdim != m.mdim:   # [] = every typed measure (as before); a line-item grid reads no "measures" (as before)
        if not isinstance(ms, list) or not all(isinstance(x, str) for x in ms):
            m.err.append('%s: "splash" "measures" is a list of the typed measures' % what)
        else:
            off = [x for x in ms if x not in (p.get('measures') or [])]
            if off: m.err.append('%s: "splash" "measures" %s are not typed in this grid (its "measures": %s) - a dropdown sits on typed '
                                 'cells only' % (what, ', '.join(off), ', '.join(p.get('measures') or []) or 'none'))
    cmds = sp.get('commands')
    if cmds and not (isinstance(cmds, list) and all(isinstance(c_, (list, tuple)) and len(c_) == 2
                                                                         and all(isinstance(x, str) for x in c_) for c_ in cmds)):
        m.err.append('%s: "splash" "commands" is a list of [command, label] pairs (e.g. ["##5%%", "Increase by 5%%"])' % what)


COMBO_PAD = 38 + 6   # the ComboBox's text room is its width less 38 px (the drawing's rule) + 6 px of air (B1 import: a Name
                     # the drawing measured at 205 px of a 202 px room was cut ~3 px in Jedox)


def combo_names(m, f):
    """every Name a filter's ComboBox can show: a dimension filter's tree under its root (else the dimension), the version
    and comparison lists; the time filter keeps its short period Names (None)."""
    d = f.get('dim'); role = f.get('role')
    if role == 'time' or not d or not has_attr(m, d, note=False): return []
    names = (m.prof.get('names') or {}).get(d) or {}
    if role in ('version', 'comparison'): els = list(f.get('list') or [])
    else:
        h = (m.prof.get('hierarchy') or {}).get(d) or {}
        els = tree_els(m.prof, d, f.get('root')) if f.get('root') in h else list(m.els.get(d) or [])
    return [str(names.get(e) or e) for e in els if not str(e).startswith('~')]


def combo_fit(m, spec, order, layout):
    """B1 (user import 2026-12-07: "Bikers Best Fahrradmanufaktur GmbH" cut ~3 px in a 240 px ComboBox), opt-in per filter
    ("fit": true - so every report built before keeps its file): a filter whose
    longest Name does not fit the standard ComboBox width gets "min_w" in the layout spec - wss_layout widens it within the
    filter row's room. A report whose Names all fit is built as before (no key is added); a Name too long even for the
    row's room is said in a NOTE (the ComboBox shows the Name the model holds - it is never shortened by the report)."""
    W = spec.get('width') or L.ROW_W
    n = len(layout['filters'])
    if not n: return
    cw = L.combo_width(n, W)
    room = W - L.FILTER_PAD[1] - L.FILTER_PAD[3] - 16 - L.COMBO_GAP * (n - 1)
    by_nm = {'cmb_' + f['var']: f for f in order if f.get('fit') is True}   # opt-in per filter: "fit": true
    if not by_nm: return
    wants = {}
    for it in layout['filters']:
        f = by_nm.get(it.get('name'))
        if not f: continue
        nms = combo_names(m, f)
        if not nms: continue
        need = max(_tw(x, False, 12) for x in nms) + COMBO_PAD
        if need > cw: wants[it['name']] = (need, max(nms, key=lambda x: _tw(x, False, 12)))
    if not wants: return
    if L.combo_width(n, W) < L.COMBO_MIN_W: return   # several filter rows: the layout's own rule (unchanged)
    spare = room - cw * n
    for it in layout['filters']:
        if it.get('name') not in wants: continue
        need, longest = wants[it['name']]
        give = min(need, cw + max(0, spare))
        spare -= give - cw
        it['min_w'] = int(give)
        print('  INFO filter: %s is %d px wide (the standard %d) - its longest Name "%s" needs %d px' % (it['name'], give, cw, longest, need))
        if give < need:
            m.scroll_notes = getattr(m, 'scroll_notes', []) + ['NOTE filter: %s - the Name "%s" needs %d px, the filter row leaves %d - it '
                             'shows cut; use fewer filters in the row or a wider report ("width": 1600)' % (it['name'], longest, need, give)]


def filter_order(m):
    """the filters in the SPEC'S own order (B1, user 2026-12-07: "Version before Month must be possible" - the filter bar
    was always time, version, comparison, the rest). A spec that lists them in that standard order builds as before."""
    std = [x for x in [m.f_by_role.get(r) for r in ('time', 'version', 'comparison')] + list(m.f_by_dim.values()) if x]
    own = [f for f in (m.spec.get('filters') or []) if any(f is x for x in std)]
    return own + [x for x in std if not any(x is y for y in own)]


def report_title(m):
    """3.0.0 (A20): (formula, sample) of the breadcrumb - the Name of every filter's selected element, in the filter order
    (the spec's own order since B1, 2026-12-07: filter_order), joined " | "; the element itself where its dimension has no Name attribute.
    sample = the opening selection's Names (the layout's width check, the mockup). None without filters."""
    fl = filter_order(m)   # B1 (2026-12-07): the spec's own order
    if not fl: return None
    names = m.prof.get('names') or {}
    tags = dict(getattr(m, 'cmp', None) or [])
    parts, sample = [], []
    for f in fl:
        d = f.get('dim') or (m.tdim if f.get('role') == 'time' else m.vdim)
        v = '@' + f['var']
        if has_attr(m, d, note=False):   # an empty selection shows nothing (a read of "" would turn the whole line into an error)
            a = 'PALO.DATA(rngDB,"#_%s","Name",%s,rngLanguage)' % (d.replace('"', '""'), v)
            pt = 'IF(%s="","",IF(%s="",%s,%s))' % (v, a, v, a)
        else: pt = v
        if f.get('role') == 'comparison' and 'rngCmpYearTag' in tags: pt += '&rngCmpYearTag'   # the comparison year rule: "Actual 2025"
        parts.append(pt)
        e = f.get('default') if f.get('default') is not None else f.get('root')
        sample.append(str((names.get(d) or {}).get(str(e)) or e or d))
    return '=' + '&" | "&'.join(parts), ' | '.join(sample)


def ref_year_key(m, rf, tv, gy):
    """D26c: the Excel expression of a reference column's year key - a year element, or the grid's year moved by "year"."""
    y = rf.get('year', 0)
    if isinstance(y, str): return '"%s"' % y.replace('"', '""')
    if gy is not None: return '"%s"' % T.make(m.pat, 'year', gy + y)
    if not y: return tv
    ye = year_expr(m.pat, tv)
    out = T.build_expr(m.pat, 'year', 'TEXT(VALUE(%s)%+d,"0")' % (ye, y), None) if ye else None
    if not out: raise SpecError('a reference column cannot build the year %+d in the time naming %s' % (y, T.describe(m.pat)))
    return out


def plan_year(m, p):
    """the grid's own year as a number (D26b "year": "2027" -> 2027), None when the period filter picks it (D27: the opening
    year of the grid's own Year ComboBox - its widths are sized for that year)."""
    if (p or {}).get('_year_picker') and m.pat: return (T.parse(m.pat, str(p['_year_picker']['default']), 'year') or (None, None))[1]
    return (T.parse(m.pat, str(p['year']), 'year') or (None, None))[1] if (p or {}).get('year') and m.pat else None


def ref_col_px(m, refs, meas, gy):
    """D26c: [px] per reference column - the largest year value of the grid's measures (as the year total column,
    plan_widths) or its own header "<version Name> <year Name>", whichever is wider. gy: the grid's year (None: the
    period filter's opening year)."""
    try:
        import wss_render as R
        tw = R.text_w
    except Exception:
        tw = lambda t, px, b=False: L.label_px(t, px * 3 / 4, b) - 8
    def sample(v, mm):
        d = max(1, len('%d' % max(1, round(abs(v)))))
        return ('-' if can_be_negative(m, mm) else '') + '{:,}'.format(10 ** d - 1) + ('.99' if rate_like(m, mm) else '')
    names = m.prof.get('names') or {}
    nm_of = lambda d, e: ((names.get(d) or {}).get(e) or e)
    pad = 6
    val = max(tw(sample(mag_max(m, mm) or 9999999, mm), 12, True) + pad for mm in meas)
    if gy is None:
        d_ = str((m.f_by_role.get('time') or {}).get('default') or '')
        gy = ((T.parse(m.pat, d_, 'year') or (None, None))[1] if m.pat and d_ else None) or 2026
    out = []
    for rf in refs:
        y = rf.get('year', 0)
        ys = y if isinstance(y, str) else (T.make(m.pat, 'year', gy + y) if m.pat else None) or str(gy + y)
        out.append(int(round(max(val, tw('%s %s' % (nm_of(m.vdim, rf['version']), nm_of(m.tdim, ys)), 12, True) + pad))))
    return out


def base_coord_flag(m, rdim, el_ref, vt):
    """'IF(OR(PALO.ETYPE(..)="consolidated", ...),0,1)': 1 only when every coordinate a C: rule can find consolidated is
    a base element - the row element and each filter / pin of the other dimensions (2026-11-23, report-checker on
    A sample database: Price at a base product under "All Customers" is still Price = C: Revenue / Units, so Jedox
    refuses the entry - a rule-calculated cell is never open). Measure, version, time (base months) and the input layer
    are base by construction."""
    tests = []
    for d in m.dims:
        if d in (m.mdim, m.vdim, m.tdim, vt): continue
        if d == rdim: e = el_ref
        elif d in (getattr(m, '_grid_fixed', None) or {}): e = '"%s"' % m._grid_fixed[d].replace('"', '""')   # D26a
        elif d in m.f_by_dim: e = '@' + m.f_by_dim[d]['var']
        elif d in m.fixed: e = '"%s"' % m.fixed[d].replace('"', '""')
        else:
            pin = (m.c.get('pov') or {}).get(d) or (m.prof.get('top') or {}).get(d) or m.els[d][0]
            e = '"%s"' % pin.replace('"', '""')
        tests.append('PALO.ETYPE(rngDB,"%s",%s)="consolidated"' % (d, e))
    return ('IF(OR(%s),0,1)' % ','.join(tests)) if tests else '1'


def c_rule_measure(m, mm):
    """True when a C: (consolidated-only) rule calculates the measure - it can be typed on base elements only."""
    for r in (m.prof.get('rules') or {}).get(m.cube) or []:
        els = (r['area'].get(m.mdim) or []) + (r['area'].get(None) or []) + (r['area'].get('null') or [])
        if r['kind'] == 'C' and mm in els and not r.get('stet'): return True
    return False


RATE_RX = re.compile(r'(?i)price|rate|per unit|per hc|per fte|%|ratio|average|avg|margin|share')
ACTUAL_RX = re.compile(r'(?i)^(actuals?|ist)$')


def plan_widths(m, rdim, rows_, meas, card, p=None, fill=True):
    """(B, C, year, month) column widths (Excel units, 7 px each) of a planning grid that fits a card of `card` px:
    numbers sized from the profile's magnitude per measure (the year total at the top of the model - an upper bound;
    a month at a sixth of it, for seasonal peaks) in the planning format, bold where the row or the year total is bold;
    the element column from the Names of the planned subtree with their indent, the measure column from the measure
    Names. Label columns get what is left, up to 26 / 22 units. SpecError when even the minimum does not fit.
    fill=False: the widths the data needs, without Round B's fill of a grid under 85 % of its card (the maintainers' tests)."""
    try:
        import wss_render as R
        tw = R.text_w
    except Exception:   # no Pillow: the layout's own estimate
        tw = lambda t, px, b=False: L.label_px(t, px * 3 / 4, b) - 8
    # the largest value any selection can show (mag_max: the profile's largest year value at the top), its decimals (a
    # price / rate) and its minus sign where the data can be negative (user 2026-11-23: sized from the data, never ####)
    def sample(v, mm):
        d = max(1, len('%d' % max(1, round(abs(v)))))
        return ('-' if can_be_negative(m, mm) else '') + '{:,}'.format(10 ** d - 1) + ('.99' if rate_like(m, mm) else '')
    pad = 6
    year_px = max([tw(sample(mag_max(m, mm) or 9999999, mm), 12, True) + pad for mm in meas] + [tw('2026', 12, True) + pad])
    mon_px = max([tw(sample((mag_max(m, mm) or 9999999) / (1 if rate_like(m, mm) else 6), mm), 12, True) + pad for mm in meas]   # a rate does not split
                 + [tw('Sep', 12, True) + pad])
    names = (m.prof.get('names') or {})
    # 3.0.0 (A19): where the time dimension has NO Name attribute the headers show the keys ("2027-01") - a grid of small
    # numbers sized its months for "Sep" and cut them (IndustrialDishwasherDemoData 2026-11-26). With a Name attribute the
    # header shows the Name (not read by the profile): sized as before
    hy_ = (plan_year(m, p) or (T.parse(m.pat, str((m.f_by_role.get('time') or {}).get('default') or ''), 'year') or (None, None))[1]) \
        if m.pat and m.tdim and not has_attr(m, m.tdim, note=False) else None
    if hy_:
        mh_ = [T.make(m.pat, 'month', hy_, n_) for n_ in range(1, 13)] if m.pat.get('month') else []
        mon_px = max([mon_px] + [tw(k_, 12, True) + pad for k_ in mh_ if k_])
        yk_ = T.make(m.pat, 'year', hy_)
        if yk_: year_px = max(year_px, tw(yk_, 12, True) + pad)
    nm_of = lambda d, e: ((names.get(d) or {}).get(e) or e)
    lb_ = ((p or {}).get('labels') if isinstance((p or {}).get('labels'), dict) else None) or {}   # A18: short measure captions
    mhead_ = (p or {}).get('measure_header') if isinstance((p or {}).get('measure_header'), str) else None
    rhead_ = (p or {}).get('row_header') if isinstance((p or {}).get('row_header'), str) else None
    h = (m.prof.get('hierarchy') or {}).get(rdim)
    els = []
    if rows_.get('elements'): els = [(e, 0) for e in rows_['elements']]
    elif h and rows_.get('root') in h:
        def walk(e, dp, seen):
            if e in seen or str(e).startswith('~'): return
            seen.add(e); els.append((e, dp))
            for ch in (h.get(e) or {}).get('children', []): walk(ch, dp + 1, seen)
        walk(rows_['root'], 0, set())
    else: els = [(rows_.get('root') or 'Product Group 10', 0), ('Product Group 10', 1)]   # no hierarchy: a typical name
    # the header row shows the dimensions' own Names (bold): the column needs room for them too
    b_need = max([tw(nm_of(rdim, e), 12, True) + 12 * dp + pad for e, dp in els] + [tw(rhead_ or rdim, 12, True) + pad])
    if rdim == m.mdim:   # line items as rows (2026-11-23): the row IS the measure - no measure column
        c_need = 0; b_min, c_min = max(b_need, 90), 0
    else:
        c_need = max([tw(lb_.get(mm) or nm_of(m.mdim, mm), 12, True) + pad for mm in meas] + [tw(mhead_ or m.mdim, 12, True) + pad])
        b_min, c_min = max(b_need, 90), max(c_need, 60)
    spare = 14
    refs_ = list((p or {}).get('reference') or [])   # D26c: the read-only reference columns come first
    refs_px = sum(ref_col_px(m, refs_, meas, plan_year(m, p))) if refs_ else 0
    com_px = COMMENT_PX if isinstance((p or {}).get('comment'), str) else 0   # D26d: the comment column right of the months
    opt_px = refs_px + com_px   # the opt-in columns take their room first
    avail = card - year_px - 12 * mon_px - spare - opt_px
    if avail < b_min + c_min:
        need_ = b_min + c_min + year_px + 12 * mon_px + spare + opt_px
        w1288 = L.layouts(1288)['1-up'][0] - 16
        opt_txt = (('%d reference column(s) %d + ' % (len(refs_), refs_px)) if refs_px else '') + (('comment %d + ' % com_px) if com_px else '')
        what_ = ' and '.join(x for x, k in (('reference columns', refs_px), ('comment column', com_px)) if k)
        raise SpecError('the planning grid needs %d px (element %d + measure %d + %syear %d + 12 months x %d), its card has %d - '
                        '%s' % (need_, b_min, c_min, opt_txt,
                                year_px, mon_px, card,
                                ('use a wider row ("width": 1288), fewer measures per row or shorter Names'
                                 if need_ <= w1288 else
                                 'no grid width fits it with its %s (1288 gives %d) - ASK THE USER: %s, fewer measures per row, '
                                 'or shorter Names' % (what_, w1288, ' or '.join(x for x, k in (('fewer "reference" columns', refs_px),
                                                                                        ('no "comment" column', com_px)) if k))
                                 if opt_px and need_ - opt_px <= w1288 else
                                 'no grid width fits it (1288 gives %d) - ASK THE USER: fewer measures per row, or shorter Names'
                                 % w1288)))
    extra = avail - b_min - c_min
    # the caps (182 / 154 px) only limit the EXTRA a label column gets - never below what its Names need (2026-11-23:
    # a 292 px product Name was cut at 182, "The Sloane Club & Experiences" on a sample database)
    b_px = max(b_min, min(182, b_min + int(extra * 0.6))); c_px = max(c_min, min(154, c_min + (extra - (b_px - b_min))))
    if rdim == m.mdim: b_px, c_px = max(b_min, min(360, b_min + extra)), 0   # line items: the label column takes the room
    # Round B (item 4, "tables fill their card"): a grid of small numbers in a wide card ended at ~79 % of it (the validator's
    # TABLE_FILL WARN, "white space beside it") - the room the capped label columns leave goes to the year total and the 12
    # months (the grid's own content, never a filler column), so the grid ends on the card edge. A grid that already
    # covers TABLE_FILL of its card is built exactly as before.
    used_ = b_px + c_px + opt_px + year_px + 12 * mon_px
    full_ = (p or {}).get('_card') or card   # the frame's width, as the validator measures it (card is less the scrollbar when it scrolls)
    if fill and used_ < L.TABLE_FILL * full_:
        add_ = max(0, (card - spare - used_) // 13)   # within `card`: a frozen grid keeps the scrollbar's room
        year_px += add_; mon_px += add_
        m.scroll_notes = getattr(m, 'scroll_notes', []) + [
            'NOTE fill: "%s" - the grid covered %d %% of its %d px card; the year total and the 12 months are %d px wider each, '
            'so it ends on the card edge (no filler column)' % ((p or {}).get('title'), round(100.0 * used_ / full_), full_, add_)]
    u = lambda px: round(px / 7.0, 2)
    return u(b_px), u(c_px), u(year_px), u(mon_px)


def shown_rows(m, dim, root, level):
    """how many elements a DynaRange over dim shows when it opens: the root and its descendants down to the expand
    level (level 1 = the root only), "~" elements left out. From the profile hierarchy; without one, a guess from
    the element count."""
    h = (m.prof.get('hierarchy') or {}).get(dim)
    if not h or root not in h:
        return min(10, max(3, sum(1 for e in m.els[dim] if not e.startswith('~')) // 3))
    n, cur = 0, [root]
    for _ in range(max(1, level)):
        cur = [e for e in cur if not str(e).startswith('~')]
        n += len(cur)
        cur = [c for e in cur for c in (h.get(e) or {}).get('children', [])]
    return max(1, n)


FREEZE_MAX_H = 600   # Max height of a frame over a LARGE tree (user 2026-11-23: fits below filters + KPI cards on a ~965 px screen)


def freeze_for(m, dim, root, per_el, head_px, row_px, head_rows):
    """Freeze panes for a frame over a LARGE tree (user 2026-11-23): when the FULLY expanded tree (the root and every
    descendant, "~" left out, x per_el sheet rows each) is taller than FREEZE_MAX_H, the frame scrolls inside itself with
    its header rows frozen - {"rows": the header rows at the top of the frame range, "max_h": FREEZE_MAX_H}. A small
    tree gets None: its frame shows the whole table and nothing scrolls (no freeze, as before). Jedox counts Freeze rows
    from the FIRST row of the frame's range (Bottom_Up Revenue Plan: Frame1 = A6:AK29, Freeze rows 6 = rows 6-11)."""
    n = len(tree_els(m.prof, dim, root)) if root else 0
    if not n or head_px + row_px * n * max(1, per_el) <= FREEZE_MAX_H: return None
    return {'rows': head_rows, 'max_h': FREEZE_MAX_H}


SCROLL_PX = 16   # a frame that scrolls (Freeze panes, Max height) shows a vertical scrollbar INSIDE its width: the columns
                 # leave it room, or it covers the last column (import 2026-11-24: Var. % under the scrollbar)


def scroll_room(card, fz):
    """the width the columns may fill: the card, less the scrollbar when the frame scrolls (fz); unchanged otherwise."""
    return card - SCROLL_PX if fz else card


def fit_scroll(m, p, fz, card, size):
    """size(width) with the scrollbar's room when the frame scrolls; a table that only fits WITHOUT that room is built as
    before (never refused for it) and a NOTE says the scrollbar covers the right edge of its last column."""
    if not fz: return size(card)
    try: return size(card - SCROLL_PX)
    except SpecError:
        out = size(card)
        scroll_note(m, p)
        return out


def scroll_note(m, p):
    m.scroll_notes = getattr(m, 'scroll_notes', []) + [
        'NOTE scroll: "%s" scrolls (Freeze panes) and its columns fill the card - the scrollbar covers about %d px of the '
        'last column; a wider row ("width": 1288), fewer columns or shorter Names give it room' % (p.get('title'), SCROLL_PX)]


def framed(panel, fz):
    """the layout panel of a frame, with its freeze panes when the tree is large (height capped at Max height)."""
    if fz:   # a large tree: the frame opens at its Max height even when the tree opens collapsed (review 2026-11-23: a
        # collapsed tree gave a 100 px frame; whether Jedox grows a frozen frame on expand is not proven) - the fully
        # expanded tree is taller than Max height by definition, so the frame is never taller than what it can show
        panel['freeze'] = fz
        panel['height'] = fz['max_h']
        if '_content_h' in panel: panel['_content_h'] = min(panel['_content_h'], fz['max_h'])   # R20: it scrolls inside the card
    return panel


def table_panel(panel, content, spare):
    """Round B (R20): a table frame's layout panel - the card height from the shared rule (wss_layout.frame_card_h: the
    rows the table opens with + its spare rows + 4 px, at least 100) and "_content_h", the table height the mockup draws
    (the rest of the card stays white, as in the build; wss_render.py --mockup fails when the build's table differs)."""
    panel['height'] = L.frame_card_h(content, spare)
    panel['_content_h'] = int(content)
    return panel


def is_rate(m, mm):
    """a rate / price whose year total is never typed: the brief says ratio, or its name says so."""
    return bool(RATE_RX.search(mm)) or (getattr(m, 'semantics', {}) or {}).get(mm) == 'ratio'


def grid_pins(m, spec=None, f_by_dim=None, p=None):
    """the coordinates a planning grid always writes besides its rows, measure, version and time (2026-12-08): the cube's
    POV / top element of every dimension no filter selects, then the report's "fixed", then the grid's own "fixed" (the
    later one wins), and the input layer at "Input". A cube rule restricted to another element of one of these dimensions
    never calculates a grid cell - A Cost Center cube: 44 B: rules on Currency "LC > EUR", "AUD > EUR" ... greyed out
    every cost type of a grid that writes LC, because the rule check saw no Currency at all. Dimensions a filter selects
    stay out (they vary at run time: a rule on one of their elements still counts, conservative)."""
    spec = spec if spec is not None else (getattr(m, 'spec', None) or {})
    fby = f_by_dim if f_by_dim is not None else (getattr(m, 'f_by_dim', None) or {})
    skip = {m.vdim, m.mdim, m.tdim}
    vt = next((d for d in m.dims if d != m.mdim and {'input', 'adjusted'} <= {e.lower() for e in m.els[d]}), None)
    out = {}
    src = list(((m.c or {}).get('pov') or {}).items())
    src += list((spec.get('fixed') or {}).items())
    src += list(((p or {}).get('fixed') or {}).items()) if isinstance((p or {}).get('fixed'), dict) else []
    for d, e in src:
        if d in m.dims and d not in skip and d not in fby and d != vt and isinstance(e, str): out[d] = e
    if vt: out[vt] = next(e for e in m.els[vt] if e.lower() == 'input')
    return out


def line_rule_sets(m, els):
    """line items as planning rows: {version: [base line items a cube rule calculates there]} - one entry per version the
    grid offers. Rules restricted by the time dimension are the closed months (the lock attribute), not a row lock.
    Conservative: a rule restricted to other coordinates (a cost center, an entity) locks the row everywhere."""
    import wss_model_profile as P
    rules = [x for x in ((m.prof.get('rules') or {}).get(m.cube) or []) if m.tdim not in x['area']]
    vdef = m.f_by_role.get('version') or {}
    vlist = vdef.get('list') or [v for v in m.els[m.vdim] if v not in m.c.get('empty_versions', [])]
    pins = grid_pins(m)   # 2026-12-08: the pins, the POV and the input layer the grid writes (a Currency "LC > EUR" rule never hits LC)
    out = {}
    for v in vlist:
        co = dict(pins, **{m.vdim: v})
        calc = []
        for e in els:
            co[m.mdim] = e
            r_ = P.rule_for(rules, co, True)
            if r_ and not r_.get('stet'): calc.append(e)
        out[v] = calc
    return out


def line_items(m, p):
    """the tree of a line-item planning grid: [(element, 'n' | 'c')] - the root and every descendant ("~" left out)."""
    rows_ = p['rows']; types_ = (m.prof.get('types') or {}).get(m.mdim) or {}
    return [(e, 'c' if types_.get(e) == 'consolidated' else 'n') for e in tree_els(m.prof, m.mdim, rows_['root'])]


def input_lines(m, p, tag, lbl, ds, fmts, copy, post, bindings, sheet='Data'):
    """the planning grid with LINE ITEMS as rows (2026-11-23, user: "I just want the cost type for planning" - a cube
    whose line items are its measure dimension: Cost Type, PnL Account, KPI, HR line): rows {"dim": <the measure
    dimension>, "root"} is ONE DynaRange over that tree - no second row dimension, no measure column, every other
    dimension from its filter. Each row decides by itself, at run time (the DynaRange writes the element into B):
      * input (light blue when its month is open) - a BASE line item that no cube rule calculates for the selected
        version (and, for a C:-rule item, only where every filter coordinate is base);
      * read-only, grey (calc) - a consolidated line item (a subtotal: it adds its children with their weights, a
        splash through a -1 weight would be wrong) or a rule-calculated one (Salaries = FTE x Avg Salary in Budget);
    the year total left of the months, never open for a rate / average / closing item (it would splash a wrong sum).
    Inputs are bare PALO.DATAC into "Input" and read-only rows a bare PALO.DATAC of "Adjusted": the value-type
    coordinate is a hidden cell of the row (U), so every read stays the bare Jedox formula (Non-negotiable 24)."""
    rows_ = p['rows']; rdim = rows_['dim']
    items = line_items(m, p)
    base = [e for e, k in items if k == 'n']
    tv = '@' + m.f_by_role['time']['var']; vv = '@' + m.f_by_role['version']['var']
    vt = next((d for d in m.dims if {'input', 'adjusted'} <= {e.lower() for e in m.els[d]}), None)
    vt_in = next((e for e in m.els[vt] if e.lower() == 'input'), 'Input') if vt else None
    vt_rd = next((e for e in m.els[vt] if e.lower() == 'adjusted'), vt_in) if vt else None
    kinds = {('rate' if rate_like(m, e) else 'amt') for e, _ in items}
    fmt = PLAN_FMT_RATE if kinds == {'rate'} else PLAN_FMT
    fmts.add(fmt)
    r0 = ds.block(1 + 4)
    kr, fr, hr = r0, r0 + 1, r0 + 2
    # Round G+J (opt-in, D26c on line items): read-only reference columns LEFT of the year total - every column moves right
    # by their number (none: the columns as before, D year | E-P months | Q | R S T U)
    refs = list(p.get('reference') or [])
    n_ = len(refs)
    Y, M0, SP, FR, FS, FT, FU = (c_ + n_ for c_ in (4, 5, 17, 18, 19, 20, 21))
    mk = ['=%s' % k for k in month_keys(m, 'version')]
    ds.put(Y, kr, '=' + tv, 'label')
    for j, k_ in enumerate(mk): ds.put(M0 + j, kr, k_, 'label')
    for j, rf_ in enumerate(refs): ds.put(4 + j, kr, '=' + ref_year_key(m, rf_, tv, None), 'label')
    # U (hidden, key row): the base line items a cube rule calculates in the SELECTED version (";a;b;")
    sets = line_rule_sets(m, base)
    q_ = lambda x: str(x).replace('"', '""')
    expr = '""'
    for v, calc in reversed(list(sets.items())):
        if calc: expr = 'IF(%s="%s","%s",%s)' % (vv, q_(v), q_(';' + ';'.join(calc) + ';'), expr)
    if len(expr) > 7000:   # a cell formula stops at 8,192 characters (review 2026-11-23): never a silently broken lock
        raise SpecError('input panel "%s": the rule-calculated line items of %d version(s) do not fit one lock formula (%d characters) - '
                        'ASK THE USER: fewer versions in the Version filter ("list"), or a smaller "root"' % (p.get('title'), len(sets), len(expr)))
    ds.put(FU, kr, '=' + expr if expr != '""' else '', 'label')
    attr = p.get('lock_attribute') or m.spec.get('lock_attribute')
    ds.put(2, fr, ('=VALUE("0"&PALO.DATA(rngDB,"#_%s","%s",%s,"~"))' % (m.vdim, attr, vv)) if attr else 0, 'label')
    acts = [v for v in m.els[m.vdim] if ACTUAL_RX.match(v)]
    open_ = 'NOT(OR(%s))' % ','.join('%s="%s"' % (vv, a) for a in acts) if acts else 'TRUE()'
    ds.put(Y, fr, '=AND(%s,$B$%d=0)' % (open_, fr), 'label')
    for j in range(12): ds.put(M0 + j, fr, '=AND(%s,%d>$B$%d)' % (open_, j + 1, fr), 'label')
    ds.put(2, hr, p.get('row_header') or '=Dim%d' % (m.dims.index(rdim) + 1), 'head')
    ds.put(3, hr, '', 'head')
    for c in range(Y, M0 + 12): ds.put(c, hr, caption(m, m.tdim, '%s$%d' % (col(c), kr)), 'head_r')
    for j, rf_ in enumerate(refs):   # "<version Name> <year Name>", as on the 12-month grid
        ds.put(4 + j, hr, '=%s&" "&%s' % (caption(m, m.vdim, '"%s"' % rf_['version'].replace('"', '""'))[1:],
                                         caption(m, m.tdim, '%s$%d' % (col(4 + j), kr))[1:]), 'head_r')
    ds.hidden_rows.update({kr, fr}); ds.hidden_cols.update({1, 3, FR, FS, FT, FU})
    r = t0 = t1 = hr + 1
    el_ref = '$B$%d' % r
    # R: the row is open for input (base, no rule in the selected version, a C:-rule item only on base coordinates)
    crule = [e for e in base if c_rule_measure(m, e)]
    conds = ['PALO.ETYPE(rngDB,"%s",%s)<>"consolidated"' % (rdim, el_ref),
             'ISERROR(FIND(";"&%s&";",$%s$%d))' % (el_ref, col(FU), kr)]   # FIND: exact, no wildcards (* ? ~ in a name)
    if crule:
        conds.append('OR(ISERROR(FIND(";"&%s&";","%s")),%s=1)' % (el_ref, q_(';' + ';'.join(crule) + ';'), base_coord_flag(m, rdim, el_ref, vt)))
    ds.put(FR, r, '=IF(AND(%s),1,0)' % ','.join(conds), 'label')
    # S: its year total is open (not a rate / average / closing item - its year is no sum to splash)
    sem = getattr(m, 'semantics', {}) or {}
    noyear = [e for e, _ in items if rate_like(m, e) or is_rate(m, e) or sem.get(e) in ('closing', 'average', 'ratio')]
    RC = col(FR)
    ds.put(FS, r, ('=IF(AND($%s%d=1,ISERROR(FIND(";"&%s&";","%s"))),1,0)' % (RC, r, el_ref, q_(';' + ';'.join(noyear) + ';')))
           if noyear else '=$%s%d' % (RC, r), 'label')
    ds.put(FT, r, '', 'label')
    if vt: ds.put(FU, r, '=IF($%s%d=1,"%s","%s")' % (RC, r, vt_in, vt_rd), 'label')
    ds.cells[(2, r)] = ('', 'el_label')
    ds.put(3, r, '', 'grid_label')
    for j, rf_ in enumerate(refs):   # read-only: the row's line item, the reference's version / year / "fixed", the value layer
        ov = dict({d_: '"%s"' % e_.replace('"', '""') for d_, e_ in (rf_.get('fixed') or {}).items()},
                  **{rdim: el_ref, m.tdim: '%s$%d' % (col(4 + j), kr), m.vdim: '"%s"' % rf_['version'].replace('"', '""')})
        if vt and vt not in (rf_.get('fixed') or {}): ov[vt] = '"%s"' % vt_rd.replace('"', '""')
        ds.put(4 + j, r, '=' + read(m, ov), 'calc:' + fmt)   # a locked class: never typed
    for c in range(Y, M0 + 12):
        ov = {rdim: el_ref, m.tdim: '%s$%d' % (col(c), kr)}
        if vt: ov[vt] = '$%s%d' % (col(FU), r)
        ds.put(c, r, '=' + read(m, ov), ('in_tot:' if c == Y else 'in:') + fmt)   # bare PALO.DATAC; opened by the lock CF
    sp = p.get('splash')
    if sp:
        if sp is True: sp = {}
        where = sp.get('cells', 'year')
        cols_ = [Y] if where == 'year' else list(range(M0, M0 + 12)) if where == 'months' else list(range(Y, M0 + 12))
        ds.lists.append(('rngTargetList_%s' % tag, sp.get('commands') or default_splash(m)))
        post.append(('splash', 'dv_' + tag, {'name': 'rngTargetList_%s' % tag, 'cells': ['%s%d' % (col(c), r) for c in cols_], 'sheet': sheet}))
    # the read-only rows grey (calc), the open cells blue and unlocked - one rule per block over the template row
    yc_, m0_, m1_ = col(Y), col(M0), col(M0 + 11)
    ds.cf.append(('B%d:%s%d' % (t0, m1_, t1), '$%s%d=0' % (RC, t0), 'dxf_calc'))
    ds.cf.append(('%s%d:%s%d' % (yc_, t0, yc_, t1), 'AND($%s$%d,$%s%d=1)' % (yc_, fr, col(FS), t0)))
    ds.cf.append(('%s%d:%s%d' % (m0_, t0, m1_, t1), 'AND(%s$%d,$%s%d=1)' % (m0_, fr, RC, t0)))
    hb = 'dr_' + tag
    copy('dynarange', hb, sheet)
    filt = m.f_by_dim.get(rdim)
    root = '@' + filt['var'] if filt else qs(rows_['root'])   # Round E (E7): a quote in an element is doubled
    post.append(('dynarange', hb, {'dim': rdim, 'root': root, 'root_el': rows_['root'], 'alias': has_attr(m, rdim),
                                   'src': [2, t0, FU, t1], 'lctn': '=$B$%d:$%s$%d' % (t0, col(FU), t1), 'level': int(rows_.get('level', 9)),
                                   'sheet': sheet}))
    shown = shown_rows(m, rdim, rows_['root'], int(rows_.get('level', 9)))
    content, spare_px = 20 * (1 + shown), 2 * 20   # R20: header + the rows open at the start | the two spare rows
    fz_ = freeze_for(m, rdim, rows_['root'], 1, 20, 20, 1)
    wb_, wc_, wy_, wm_ = fit_scroll(m, p, fz_, p.get('_card') or (L.layouts(L.ROW_W)['1-up'][0] - 16),
                                    lambda w_: plan_widths(m, rdim, rows_, [e for e, _ in items], w_, p))
    ds.widths[1] = max(ds.widths.get(1, 0), 16)
    ds.widths[2] = max(ds.widths.get(2, 0), wb_); ds.widths[3] = max(ds.widths.get(3, 0), 1)
    for j, w_ in enumerate(ref_col_px(m, refs, [e for e, _ in items], None) if refs else []): ds.widths[4 + j] = max(ds.widths.get(4 + j, 0), round(w_ / 7.0, 2))
    ds.widths[Y] = max(ds.widths.get(Y, 0), wy_)
    for c in range(M0, M0 + 12): ds.widths[c] = max(ds.widths.get(c, 0), wm_)
    ds.widths[SP] = max(ds.widths.get(SP, 0), 2)
    for c in (FR, FS, FT, FU): ds.widths[c] = max(ds.widths.get(c, 0), 12)
    fr_name = 'frm_' + tag
    copy('frame', fr_name, sheet)
    rng = '=$B$%d:$%s$%d' % (hr, col(SP), t1 + 2)
    post.append(('frame', fr_name, rng, sheet))
    bindings.append((tag, 'input (line items: DynaRange over %s)' % rdim, '%s!%s' % (sheet, rng[1:])))
    fz = freeze_for(m, rdim, rows_['root'], 1, 20, 20, 1)   # the frame range starts at the header row
    m.auto_tree_info = getattr(m, 'auto_tree_info', []) + [
        'input panel "%s": line items as rows - one DynaRange over %s from %s; %d base item(s) typed where no rule calculates '
        'them (rule-calculated per version: %s), subtotals and rule rows grey and read-only'
        % (p.get('title'), rdim, rows_['root'], len(base),
           '; '.join('%s %s' % (v, ', '.join(c)) for v, c in sets.items() if c) or 'none')]
    return framed(table_panel({'title': {'name': lbl, 'text': grid_title(p)}, 'kind': 'frame', 'sheet': sheet, 'name': fr_name}, content, spare_px), fz)


def input_block(m, p, tag, lbl, ds, fmts, copy, post, bindings, sheet='Data'):
    """the planning grid. Rows: a DynaRange over the planned dimension (rows {"dim", "root"}: expand / collapse the
    hierarchy, plan at any level - an entry on a parent splashes into its children; listed rows become one, auto_input_tree)
    or a fixed list (rows {"dim", "elements"} - a FLAT dimension only). Each element is a block of the typed measures, then the calculated "show" measures. Columns: the year
    total left of the months (Non-negotiable 8) and the 12 months of the selected year. Input cells are bare PALO.DATAC
    into "Input", locked by their style and opened by a conditional format when their month is open (not an Actual
    version, after the version's closed months, "lock_attribute"); calculated rows read "Adjusted" (a bare PALO.DATAC in a
    locked cell), grey. Number formats by meaning: amounts and counts #,##0, prices / rates #,##0.00 (user 2026-11-23)."""
    if p.get('columns') == 'measures': return EN().entry_block(m, p, tag, lbl, ds, fmts, copy, post, bindings, sheet)   # Round G+J (opt-in)
    rows_ = p['rows']; rdim = rows_['dim']
    if rdim == m.mdim and rows_.get('root'):   # line items as rows (no measure column, each row typed or calculated by itself)
        return input_lines(m, p, tag, lbl, ds, fmts, copy, post, bindings, sheet)
    dyn = bool(rows_.get('root')) and not rows_.get('elements')
    rel = [None] if dyn else rows_['elements']
    ins, shows = list(p.get('measures') or []), list(p.get('show') or [])
    meas = ins + shows
    tv = '@' + m.f_by_role['time']['var']; vv = '@' + m.f_by_role['version']['var']
    # 3.0.0 (D26b, opt-in): the grid's own version / year - it shows and writes them whatever the filters select
    if p.get('version'): vv = '"%s"' % str(p['version']).replace('"', '""')
    gy_ = (T.parse(m.pat, str(p['year']), 'year') or (None, None))[1] if p.get('year') and m.pat else None
    if gy_ is not None: tv = '"%s"' % str(p['year']).replace('"', '""')
    yp_ = p.get('_year_picker')   # 3.0.0 (D27, opt-in): the grid's own Year ComboBox (wss_panels.d27_check) - its @variable
    if yp_: tv = '@' + yp_['var']
    vt = next((d for d in m.dims if {'input', 'adjusted'} <= {e.lower() for e in m.els[d]}), None)
    # 3.0.0 (D26c, opt-in): read-only reference columns (the Actual of the year before ...) LEFT of the year total - every
    # column of the grid moves right by their number (none: the columns of 2.0.0, B C | D year | E-P months | Q | R S T)
    refs = list(p.get('reference') or [])
    Y, M0, SP, FR, FS, FT = (c_ + len(refs) for c_ in (4, 5, 17, 18, 19, 20))
    # 3.0.0 (D26d, opt-in): a comment column RIGHT of the months (a TEXT measure, one note per element and year) - the
    # spare and hidden columns move right by one, a further hidden flag (1 = the element's first row holds the note)
    cm = p.get('comment') if isinstance(p.get('comment'), str) else None
    CC = M0 + 12 if cm else None
    if cm: SP, FR, FS, FT = SP + 1, FR + 1, FS + 1, FT + 1
    FC = FT + 1 if cm else None
    LAST = FC or FT
    # the stylesheet's planning format #,##0 - a price / rate with two decimals (10.52; user 2026-11-23: decimals by what
    # the measure means, the same as every table)
    fmt_of = {mm: ('0.0%' if number_format(m, [mm], 'period') == '0.0%' else PLAN_FMT_RATE if rate_like(m, mm) else PLAN_FMT) for mm in meas}
    fmts.update(fmt_of.values())
    if cm: fmts.add(TEXT_FMT)
    md, td = m.mdim, m.tdim
    nrows = len(rel) * len(meas)
    # 3.0.0 (E4, opt-in): "splash" "like" - one "Amount to spread" row between the hidden flag row and the header
    like_ = isinstance(p.get('splash'), dict) and bool(p['splash'].get('like'))
    r0 = ds.block(nrows + 4 + (1 if like_ else 0))
    kr, fr, hr = r0, r0 + 1, r0 + 2
    ar = None
    if like_: ar, hr = r0 + 2, r0 + 3
    mk = ['=%s' % k for k in month_keys(m, 'version')] if gy_ is None and not yp_ else \
        ['=%s' % T.build_expr(m.pat, 'month', year_expr(m.pat, tv), n_) for n_ in range(1, 13)] if yp_ else \
        ['="%s"' % T.make(m.pat, 'month', gy_, n_) for n_ in range(1, 13)]   # D26b: the grid's own year (D27: its own picker)
    if ar:   # E4: the amount the "like" entries spread - a plain cell (no cube read), always open (its own unlock rule)
        ds.put(2, ar, 'Amount to spread', 'grid_label')
        ds.put(3, ar, '', 'in:' + fmt_of[ins[0]])
        ds.cf.append(('C%d' % ar, 'TRUE()'))
    ds.put(Y, kr, '=' + tv, 'label')
    for j, k_ in enumerate(mk): ds.put(M0 + j, kr, k_, 'label')
    for j, rf_ in enumerate(refs):   # D26c: the reference column's year key (hidden key row), its version in its reads
        ds.put(4 + j, kr, '=' + ref_year_key(m, rf_, tv, gy_), 'label')
    attr = p.get('lock_attribute') or m.spec.get('lock_attribute')
    # an attribute is text ("3"): "0"& keeps an empty one at 0, VALUE makes it a number (a hidden helper flag, no N())
    ds.put(2, fr, ('=VALUE("0"&PALO.DATA(rngDB,"#_%s","%s",%s,"~"))' % (m.vdim, attr, vv)) if attr else 0, 'label')
    acts = [v for v in m.els[m.vdim] if ACTUAL_RX.match(v)]
    open_ = 'NOT(OR(%s))' % ','.join('%s="%s"' % (vv, a) for a in acts) if acts else 'TRUE()'
    ds.put(Y, fr, '=AND(%s,$B$%d=0)' % (open_, fr), 'label')
    for j in range(12): ds.put(M0 + j, fr, '=AND(%s,%d>$B$%d)' % (open_, j + 1, fr), 'label')
    if cm: ds.put(CC, fr, '=AND(%s)' % open_, 'label')   # D26d: a note is open whenever the version is (closed months do not lock it)
    # headers: the dimension's own Name (Parameter dimension table DimN = #_#_DIMENSION_ Name), never typed text
    ds.put(2, hr, p.get('row_header') or '=Dim%d' % (m.dims.index(rdim) + 1), 'head')
    ds.put(3, hr, p.get('measure_header') or '=Dim%d' % (m.dims.index(md) + 1), 'head')
    for c in range(Y, M0 + 12): ds.put(c, hr, caption(m, td, '%s$%d' % (col(c), kr)), 'head_r')   # year / month Name attributes
    for j, rf_ in enumerate(refs):   # D26c: "<version Name> <year Name>" - the reader sees what each reference shows
        ds.put(4 + j, hr, '=%s&" "&%s' % (caption(m, m.vdim, '"%s"' % rf_['version'].replace('"', '""'))[1:],
                                         caption(m, td, '%s$%d' % (col(4 + j), kr))[1:]), 'head_r')
    if cm: ds.put(CC, hr, caption(m, md, '"%s"' % cm.replace('"', '""')), 'head')   # D26d: the text measure's own Name
    ds.hidden_rows.update({kr, fr}); ds.hidden_cols.update({1, FR, FS, FT})          # keys and flags stay out of sight
    if cm: ds.hidden_cols.add(FC)
    com_rows = []   # D26d: the rows that hold a note (fixed list: their own lock rule)
    r = hr + 1
    t0 = r
    open_cells = {c: [] for c in range(Y, M0 + 12)}
    base_rows = set()   # fixed list: rows of a C:-rule measure (their flag in R)
    guard = p.get('base_only') is True   # 3.0.0 (D26e, opt-in): no entry on a consolidated coordinate
    guard_rows = set()   # fixed list: rows gated by "base_only" (their flag in R)
    TK = col(FT)   # the hidden measure-key column (T; further right with reference columns)
    for e in rel:
        top = r
        for i, mm in enumerate(meas):
            ds.put(FT, r, mm, 'label')                      # T: the measure key (hidden); the row shows its Name attribute
            if dyn:
                el_ref = '$B$%d' % t0                       # the DynaRange writes each element here (and rewrites the reference)
                # R / S: is this row open for input (month / year total)? A measure a C: rule calculates on consolidated
                # elements (Price = Revenue / Units) is typed on base elements only - on a parent row it stays locked
                base_only = mm in ins and c_rule_measure(m, mm)
                opn = base_coord_flag(m, rdim, el_ref, vt)   # the row AND every filter coordinate a base element
                gd_ = guard and mm in ins   # D26e: every typed cell gated by the same base test
                ds.put(FR, r, ('=' + opn) if (base_only or gd_) else (1 if mm in ins else 0), 'label')                         # R: month input (hidden)
                # S: the year total - consolidated in time, so a C:-rule measure is calculated there: never open
                ds.put(FS, r, 0 if base_only else (('=' + opn) if (gd_ and not is_rate(m, mm)) else (1 if (mm in ins and not is_rate(m, mm)) else 0)), 'label')
                if i: ds.put(2, r, '', 'grid_label' if mm in ins else 'calc_label')
                else: ds.cells[(2, r)] = ('', 'el_label')
            else:
                ds.put(1, r, e, 'label'); el_ref = '$A%d' % r
                ds.put(2, r, caption(m, rdim, '$A%d' % r) if i == 0 else '', 'el_label' if i == 0 else ('grid_label' if mm in ins else 'calc_label'))
                if mm in ins and c_rule_measure(m, mm):   # a C:-rule measure: open only on base coordinates (R, hidden)
                    ds.put(FR, r, '=' + base_coord_flag(m, rdim, el_ref, vt), 'label'); base_rows.add(r)
                elif guard and mm in ins:   # D26e: the same base flag; its year total stays an input (gated by the flag too)
                    ds.put(FR, r, '=' + base_coord_flag(m, rdim, el_ref, vt), 'label'); guard_rows.add(r)
            lbl_ = (p.get('labels') or {}).get(mm) if isinstance(p.get('labels'), dict) else None   # A18: the spec's short caption
            ds.put(3, r, ('="%s"' % str(lbl_).replace('"', '""')) if lbl_ else caption(m, md, '$%s%d' % (TK, r)), 'grid_label' if mm in ins else 'calc_label')
            for j, rf_ in enumerate(refs):   # D26c: read-only - the grid's rows and pins, the reference's version / year / "fixed"
                ov = dict({d_: '"%s"' % e_.replace('"', '""') for d_, e_ in (rf_.get('fixed') or {}).items()},
                          **{rdim: el_ref, m.mdim: '$%s%d' % (TK, r), m.tdim: '%s$%d' % (col(4 + j), kr),
                             m.vdim: '"%s"' % rf_['version'].replace('"', '""')})
                ds.put(4 + j, r, '=' + read(m, ov), ('num:' if mm in ins else 'calc:') + fmt_of[mm])   # a locked class: never typed
            for c in range(Y, M0 + 12):
                tkey = '%s$%d' % (col(c), kr)
                ov = {rdim: el_ref, m.mdim: '$%s%d' % (TK, r), m.tdim: tkey}
                if mm in ins and not (c == Y and (is_rate(m, mm) or (not dyn and r in base_rows))):   # a rate / price year total (or a C:-rule one) is never an input
                    if vt: ov[vt] = '"Input"'
                    ds.put(c, r, '=' + read(m, ov), ('in_tot:' if c == Y else 'in:') + fmt_of[mm])   # bare PALO.DATAC writes
                    open_cells[c].append(r)
                else:
                    ds.put(c, r, '=' + read(m, ov), 'calc:' + fmt_of[mm])
            if cm:   # D26d: the element's note on its first row (the year, the grid's pins, the Input layer), blank below
                if i == 0:
                    ov = {rdim: el_ref, m.mdim: '"%s"' % cm.replace('"', '""'), m.tdim: '%s$%d' % (col(Y), kr)}
                    if vt: ov[vt] = '"Input"'
                    ds.put(CC, r, '=' + read(m, ov), 'in_text'); com_rows.append(r)
                else: ds.put(CC, r, '', 'grid_label' if mm in ins else 'calc_label')
                if dyn: ds.put(FC, r, 1 if i == 0 else 0, 'label')   # the note flag travels with the DynaRange
            r += 1
    t1 = r - 1
    sp = p.get('splash')
    if sp:   # the splash dropdown (2.0.0): a list of Jedox splash commands, placed where the spec says
        if sp is True: sp = {}
        where = sp.get('cells', 'year')
        on = set(sp.get('measures') or ins)
        cols_ = [Y] if where == 'year' else list(range(M0, M0 + 12)) if where == 'months' else list(range(Y, M0 + 12))
        targets = ['%s%d' % (col(c), rr) for rr in range(t0, t1 + 1) for c in cols_
                   if rr in open_cells.get(c, []) and ds.cells.get((FT, rr), ('',))[0] in on]
        if not targets:   # 3.0.0 (D26f): asked for, but no typed cell takes it (a rate's year total, C:-rule measures only)
            m.scroll_notes = getattr(m, 'scroll_notes', []) + ['NOTE splash: "%s" - no typed cell takes the splash dropdown (%s on %s) - '
                             'nothing is added; "cells": "months" or "all", or another measure' % (p.get('title'), where, ', '.join(sorted(on)))]
        cmds = sp.get('commands') or default_splash(m, tv if (p.get('year') or yp_) else None)
        if 'like' in sp or 'copy_if_data' in sp:   # 3.0.0 (E4, opt-in): "like" entries, the copy entry only while its Actual holds data
            root_ = '@' + m.f_by_dim[rdim]['var'] if rdim in m.f_by_dim else '"%s"' % str(rows_.get('root')).replace('"', '""')
            cmds, src_ = PN().e4_commands(m, p, tag, cmds, tv, "'%s'!$C$%d" % (sheet, ar) if ar else None, sheet, rdim, root_, ins)
            ds.lists.append(('rngTargetList_%s' % tag, cmds, {'base': len(cmds) - 1} if src_ else {}))
            post.append(('splash', 'dv_' + tag, dict({'name': 'rngTargetList_%s' % tag, 'cells': targets, 'sheet': sheet}, **({'src': src_} if src_ else {}))))
        else:
            # the list lives on the Parameter sheet (value | label | 0, as in the Jedox planning templates) - never below a DynaRange
            ds.lists.append(('rngTargetList_%s' % tag, cmds))   # placed on Parameter by build_parameter (a "Data Validation List" block)
            post.append(('splash', 'dv_' + tag, {'name': 'rngTargetList_%s' % tag, 'cells': targets, 'sheet': sheet}))
    if dyn:
        # one rule per column block over the WHOLE template (a part-covering CF is cloned on every expand); the row-type
        # flags in R / S travel with the DynaRange
        yc_, m0_, m1_ = col(Y), col(M0), col(M0 + 11)
        ds.cf.append(('%s%d:%s%d' % (yc_, t0, yc_, t1), 'AND($%s$%d,$%s%d=1)' % (yc_, fr, col(FS), t0)))
        ds.cf.append(('%s%d:%s%d' % (m0_, t0, m1_, t1), 'AND(%s$%d,$%s%d=1)' % (m0_, fr, col(FR), t0)))
        if cm: ds.cf.append(('%s%d:%s%d' % (col(CC), t0, col(CC), t1), 'AND($%s$%d,$%s%d=1)' % (col(CC), fr, col(FC), t0)))   # D26d
        hb = 'dr_' + tag
        copy('dynarange', hb, sheet)
        filt = m.f_by_dim.get(rdim)
        root = '@' + filt['var'] if filt else qs(rows_['root'])
        names = has_attr(m, rdim)   # the DynaRange shows the Name alias only where the model has a Name attribute
        post.append(('dynarange', hb, dict({'dim': rdim, 'root': root, 'root_el': rows_['root'], 'alias': names,
                                       'src': [2, t0, LAST, t1], 'lctn': '=$B$%d:$%s$%d' % (t0, col(LAST), t1), 'level': int(rows_.get('level', 2)),
                                       'sheet': sheet}, **({'pg': True} if p.get('paging') else {}))))   # Round G+J (opt-in): one page
        shown = EN().page_rows(m, p) if p.get('paging') else shown_rows(m, rdim, rows_['root'], int(rows_.get('level', 2)))
        content, spare_px = 20 * (1 + shown * len(meas)), 2 * 20   # header + the rows open at the start | the two spare rows
    else:
        for c, rows_open in open_cells.items():
            plain = [x for x in rows_open if x not in base_rows and x not in guard_rows]
            based = [x for x in rows_open if x in base_rows or x in guard_rows]
            if plain: ds.cf.append((' '.join('%s%d' % (col(c), x) for x in plain), '%s$%d=TRUE()' % (col(c), fr)))
            for x in based:   # one rule per cell: it also needs its row's base flag (R)
                ds.cf.append(('%s%d' % (col(c), x), 'AND(%s$%d=TRUE(),$%s%d=1)' % (col(c), fr, col(FR), x)))
        if com_rows: ds.cf.append((' '.join('%s%d' % (col(CC), x) for x in com_rows), '%s$%d=TRUE()' % (col(CC), fr)))   # D26d
        content, spare_px = 20 * (t1 - hr + 1), 20   # the header .. the last row | one spare row
    hd_ = 2 if ar else 1   # E4: the amount row sits in the frame above the header (frozen with it)
    if ar: content += 20
    # column widths from what the cells show (the model's magnitudes, the element and measure Names) and the card width:
    # the table must fit its card - wider, Jedox widens the card past the grid; a number wider than its column is cut
    # ("72,074,74", import 2026-11-19)
    fz_ = freeze_for(m, rdim, rows_['root'], len(meas), 20 * hd_, 20, hd_) if dyn and not p.get('paging') else None   # a page never scrolls
    wr_ = ref_col_px(m, refs, meas, gy_ if gy_ is not None else plan_year(m, p)) if refs else []   # D26c: each reference column, in px (plan_widths leaves it room)
    wb_, wc_, wy_, wm_ = fit_scroll(m, p, fz_, p.get('_card') or (L.layouts(L.ROW_W)['1-up'][0] - 16),
                                    lambda w_: plan_widths(m, rdim, rows_, meas, w_, p))
    ds.widths[1] = max(ds.widths.get(1, 0), 16)
    ds.widths[2] = max(ds.widths.get(2, 0), wb_); ds.widths[3] = max(ds.widths.get(3, 0), wc_)
    for j, w_ in enumerate(wr_): ds.widths[4 + j] = max(ds.widths.get(4 + j, 0), round(w_ / 7.0, 2))
    ds.widths[Y] = max(ds.widths.get(Y, 0), wy_)
    for c in range(M0, M0 + 12): ds.widths[c] = max(ds.widths.get(c, 0), wm_)
    if cm: ds.widths[CC] = max(ds.widths.get(CC, 0), round(COMMENT_PX / 7.0, 2))   # D26d
    ds.widths[SP] = max(ds.widths.get(SP, 0), 2)            # the spare column inside the frame: narrow
    for c in (FR, FS, FT) + ((FC,) if cm else ()): ds.widths[c] = max(ds.widths.get(c, 0), 12)
    fr_name = 'frm_' + tag
    copy('frame', fr_name, sheet)
    # two spare rows and one column: the frame is sized from this range, which grows with the DynaRange; with one
    # spare row the last block was cut (import 2026-11-19)
    rng = '=$B$%d:$%s$%d' % (ar or hr, col(SP), t1 + 2)
    post.append(('frame', fr_name, rng, sheet))
    bindings.append((tag, 'input (DynaRange over %s)' % rdim if dyn else 'input', '%s!%s' % (sheet, rng[1:])))
    fz = freeze_for(m, rdim, rows_['root'], len(meas), 20 * hd_, 20, hd_) if dyn and not p.get('paging') else None   # the frame range starts at the header row (E4: the amount row)
    return framed(table_panel({'title': {'name': lbl, 'text': grid_title(p)}, 'kind': 'frame', 'sheet': sheet, 'name': fr_name}, content, spare_px), fz)


PCT_FMT = '0.0%;-0.0%;""'   # Var. %: blank where there is no base
ST_ROW_PT, ST_HEAD_PT = 18, 21   # 24 px rows, a 28 px header (the statement look, user 2026-11-20)
ST_SHADE = {1: 'F5F5F8', 2: 'F0EFE7', 3: 'F0EFE7', 4: 'F0EFE7'}   # group = band, result = greige, final total = greige (tokens)
ST_KINDS = (1, 2, 3, 4)   # 3 = the final total BELOW its lines (a navy rule above it), 4 = the final total on top (no rule)
ST_FONT = {'pos': '16A34A', 'neg': 'DC2626', 'neu': 'F59E0B'}   # good / bad / flat (tokens pos / neg / neu)
SCEN_BAR = {'actual': '20355F', 'budget': '9CA3AF', 'forecast': '543889'}   # version header bar (scenario tokens)
ST_ARROW_PX, ST_SPARE_PX = 26, 14


def statement_dxfs():
    """(key, dxf xml) of the statement look. st_k1..3: the row-type shade + bold (k3 adds a navy rule above);
    st_k<0..3>_<pos|neg|neu>: that shade WITH the variance colour - one rule per cell and state, never two rules that
    Jedox would have to merge; st_bar_<scenario>: a 3 px scenario-colour bar under a version header."""
    out = []
    def dxf(fill, color=None, top=False):
        f = '<font><b val="true"/>%s</font>' % ('<color rgb="FF%s"/>' % color if color else '')
        fi = ('<fill><patternFill patternType="solid"><fgColor tint="0"/><bgColor rgb="FF%s" tint="0"/></patternFill></fill>' % fill) if fill else ''
        bo = '<border><top style="medium"><color rgb="FF20355F"/></top></border>' if top else ''
        return '<dxf>%s%s%s</dxf>' % (f, fi, bo)
    for k in ST_KINDS: out.append(('st_k%d' % k, dxf(ST_SHADE[k], top=(k == 3))))
    for k in (0,) + ST_KINDS:
        for st_, c in ST_FONT.items(): out.append(('st_k%d_%s' % (k, st_), dxf(ST_SHADE.get(k), c, top=(k == 3))))
    for sc, c in SCEN_BAR.items():
        out.append(('st_bar_%s' % sc, '<dxf><border><bottom style="thick"><color rgb="FF%s"/></bottom></border></dxf>' % c))
    return out


def statement_format(fmt):
    """a cell format of the statement look: a scaled format loses its unit on every cell ('#,##0.0,,"M"' ->
    '#,##0.0,,' - the unit goes into the header) and zero shows blank. -> (format, unit)"""
    unit = 'M' if ',,"M"' in fmt else 'K' if ',"K"' in fmt else ''
    base = fmt.replace('"M"', '').replace('"K"', '')
    return '%s;-%s;""' % (base, base), unit


def blank_zero(fmt):
    """the row's own format (unit kept - the rows mix units), zero blank."""
    return fmt if ';' in fmt else '%s;-%s;""' % (fmt, fmt)


def row_kinds(m, rdim, rel, root=None, below=None):
    """0 = a line, 1 = a group total (adds its children), 2 = a result (nets a child with weight -1), 3 = the final total
    below its lines (parents below children: a rule above it), 4 = the final total on top (no rule) -
    from the profile hierarchy [model], never from a typed list. A tree: the root is the final total. A fixed list: the
    one listed consolidation that every other listed row sits under. Rows without a hierarchy: all 0 (a flat list)."""
    h = (m.prof.get('hierarchy') or {}).get(rdim) or {}
    def under(e, top):
        seen, cur = set(), [e]
        while cur:
            nxt = []
            for x in cur:
                for par in (h.get(x) or {}).get('parents', []):
                    if par == top: return True
                    if par not in seen: seen.add(par); nxt.append(par)
            cur = nxt
        return False
    out = {}
    for e in rel:
        d = h.get(e) or {}
        if not d.get('children'): out[e] = 0
        else: out[e] = 2 if any(w < 0 for w in (d.get('weights') or {}).values()) else 1
    top = root
    if top is None:
        tops = [e for e in rel if out.get(e) and not any(under(e, o) for o in rel if o != e)]
        if len(tops) == 1 and len(rel) > 1 and all(under(e, tops[0]) for e in rel if e != tops[0]): top = tops[0]
    if top in out: out[top] = 3 if (below if below is not None else rel.index(top) == len(rel) - 1) else 4
    return out


def line_sign(m, p, rdim, e, root):
    """+1 when a line is good going UP, -1 when it is good going DOWN (a cost): from the consolidation weights on the
    way to root (a tree table) or to the element's top (a fixed list) [model]; rows over another dimension: the panel's
    "cost" flag."""
    if p.get('cost'): return -1
    if rdim != m.mdim: return 1
    h = (m.prof.get('hierarchy') or {}).get(rdim) or {}
    top = root
    if top is None:
        top = e
        while (h.get(top) or {}).get('parents'): top = h[top]['parents'][0]
    w = path_weight(h, e, top)
    return -1 if (w is not None and w < 0) else 1


def st_band(ds, m, spec):
    """the first column of a table's block: a table on its own sheet (every table since 2026-11-21) keeps column A (its
    key) - B (its labels); a further table on the same sheet gets its own column band from V, so two tables never
    share (and fight over) their column widths."""
    if not ds.cells:
        ds.st_band_next = 22
        return 1
    c0 = ds.st_band_next or 22
    return c0


# ------------------------------------------------------------------ readable tables (user 2026-11-21: "fix your intelligence")
# A table must be readable by its audience on its own: it NAMES its measure(s), every value column names its version and
# year. Every number in FULL (user + Rohan Kapil, 2026-11-23): 1,100,000 - never 1.1 with "M" in the header, never
# 1100000; KPI cards and chart axes keep their short scale (number_format). The columns come from the report type
# (report-intelligence).
TABLE_FMT = {'N0': '#,##0', 'N2': '#,##0.00'}
NUM_PAD = 7    # a number column / row Name: the renderer's 6 px cell padding (Jedox pads ~3 px a side) + 1 px of air


def detail_count(m, dim, rel, tree, root):
    """how many parts of the measure's total (read at the dimension's top) a typical row of the table is: a tree - the
    base elements under its root; a fixed list - for each listed row the base elements of its top divided by its own
    base elements (3 of 30 products are each 1/30, a group of 10 of them 1/3), the median of them; without a hierarchy
    the dimension's base elements when the rows are base elements (review 2026-11-21: counting only the LISTED rows
    put 3 products of 30 in M - a Top-5 of 2,000 customers would have shown 0.0 M)."""
    h = (m.prof.get('hierarchy') or {}).get(dim) or {}
    nb = lambda e: max(1, len([x for x in leaves(h, e) if not str(x).startswith('~')]))
    if tree and root in h: return nb(root)
    if h:
        def top_of(e):
            seen = {e}
            while (h.get(e) or {}).get('parents') and h[e]['parents'][0] not in seen: e = h[e]['parents'][0]; seen.add(e)
            return e
        rs = sorted(nb(top_of(e)) / float(nb(e)) for e in rel)
        if rs: return max(1, int(round(rs[len(rs) // 2])))
    types = (m.prof.get('types') or {}).get(dim) or {}
    base = [e for e in m.els.get(dim) or [] if types.get(e) == 'numeric' and not str(e).startswith('~')]
    if base and rel and all(types.get(e) == 'numeric' for e in rel): return len(base)
    return max(1, len(rel))


# a price / rate / average by its NAME, for its number format only - whole words (2026-11-23: RATE_RX, which the planning
# year-total logic keeps, finds "rate" in "Operating Expenses" / "Corporate" and "margin" in "Gross Margin", an amount)
FMT_RATE_RX = re.compile(r'(?i)\bprices?\b|\brates?\b|\bper\b|%|\bratios?\b|\baverages?\b|\bavg\b|\bshares?\b|\bmargin\s*(%|rate|ratio|pct|percent)')


def rate_like(m, mm):
    """True when mm shows as a price / rate / average (two decimals, never split over months): the brief's own word for
    the measure wins (ratio / average = yes, sum / closing = no), else its name (FMT_RATE_RX)."""
    b_ = m.spec.get('brief') if isinstance(m.spec.get('brief'), dict) else {}   # a bad brief is brief_check's ERROR, never a crash
    sm_ = b_.get('semantics') if isinstance(b_.get('semantics'), dict) else {}
    how = sm_.get(mm)
    if how: return how in ('ratio', 'average')
    return bool(FMT_RATE_RX.search(str(mm)))


def sem_of(m, mm):
    """sum | ratio | average | closing: the brief's semantics for the measure (an explicit "sum" too), else a price /
    rate name means a ratio (rate_like), else a sum."""
    b_ = m.spec.get('brief') if isinstance(m.spec.get('brief'), dict) else {}
    sm_ = b_.get('semantics') if isinstance(b_.get('semantics'), dict) else {}
    how = sm_.get(mm)
    return how or (getattr(m, 'semantics', {}) or {}).get(mm) or ('ratio' if rate_like(m, mm) else 'sum')


def table_format(m, mm, per, n_detail):
    """the number format of a table column showing measure mm (user 2026-11-23): the FULL number with thousands
    separators - 1,100,000, never 1.1 "M" - its decimals by what the measure MEANS, not by the raw data: an amount and a
    count (units, quantity, FTE, headcount) none (1,100,000 · 12, even when the data has decimals), a price / rate /
    average two (10.52; one above 100,000 none - an amount whose name only says "margin"), a percentage measure 0.0 %.
    An amount whose typical row (a row standing for ~1/n_detail of the total, a month for a twelfth) is under 100 keeps
    two decimals (12.40, never 12)."""
    if number_format(m, [mm], per) == '0.0%': return '0.0%'
    sem = sem_of(m, mm)
    top = abs((m.c.get('magnitude') or {}).get(mm) or 0)
    if COUNT_RX.search(str(mm)) and sem not in ('ratio', 'average'): return TABLE_FMT['N0']
    if sem in ('ratio', 'average'): return TABLE_FMT['N2'] if top < 1e5 else TABLE_FMT['N0']
    v = top / float(max(1, n_detail))
    if per == 'months' and sem == 'sum': v /= 12.0
    return TABLE_FMT['N0'] if v >= 100 else TABLE_FMT['N2']


def li_formats(m, rel, fmt_one, per='months'):
    """2026-12-08 (line items as rows over time / the monthly members): [(statement format, [line items])] for every line item
    whose own format (table_format: decimals by what it means) differs from the template row's fmt_one - each becomes a
    conditional format that sets only the number format (dxf numFmt). None when every row shares fmt_one."""
    by = {}
    for e in rel:
        if str(e).startswith('~'): continue
        raw_ = table_format(m, e, per, 1)
        if raw_ == TABLE_FMT['N0'] and not sem_of(m, e) in ('sum', 'closing') and PG().li_rate(m, e) \
                and abs((m.c.get('magnitude') or {}).get(e) or 0) < 1e5: raw_ = TABLE_FMT['N2']   # a rate by its Name: two decimals
        f_ = statement_format(raw_)[0]
        if f_ != fmt_one: by.setdefault(f_, []).append(e)
    if not by: return None
    out = sorted(by.items())
    for f_, _ in out:
        k = li_nf_key(f_)
        if not any(k_ == k for k_, _ in EXTRA_DXFS):
            EXTRA_DXFS.append((k, '<dxf><numFmt numFmtId="%d" formatCode="%s"/></dxf>' % (190 + len([1 for k_, _ in EXTRA_DXFS if k_.startswith('dxf_nf_')]),
                                                                                      html.escape(f_, quote=True))))
    return out


def li_nf_key(f_):
    import hashlib
    return 'dxf_nf_' + hashlib.md5(f_.encode()).hexdigest()[:8]


def rows_format(fmts_):
    """ONE format for a table whose rows are measures and share one template row (a tree): 0.0 % when every row is a %,
    two decimals when every row has them, else none."""
    fs = set(fmts_)
    if fs and fs == {'0.0%'}: return '0.0%'
    if fs and fs <= {TABLE_FMT['N2']}: return TABLE_FMT['N2']
    return TABLE_FMT['N0']


def mag_max(m, mm):
    """the largest |value| the profile read for mm - any version, any year, every other dimension at its TOP: the most
    any filter selection can show (a column sized for it never shows ####); the median magnitude without year values.
    Versions the per-year probe never read (it reads Actual, Budget and the default forecast; Target, Best, Worst ... -
    A sample database: Target Price ~470 against ~74 for Budget) count with their estimate (year_estimates)."""
    by = (m.c.get('by_year') or {}).get(mm) or {}
    xs = [abs(x) for v in by.values() if isinstance(v, dict) for x in v.values() if isinstance(x, (int, float))]
    base = max(xs) if xs else abs((m.c.get('magnitude') or {}).get(mm) or 0)
    return max([base] + year_estimates(m, mm))


def year_estimates(m, mm):
    """[|per-year estimate|] of mm for every version the per-year probe ('my') did not read, from the profile's 'mv' probe
    (c["data"][mm][v]: the version at the time dimension's TOP, i.e. ALL years together) - no extra probe (B7, 2026-11-23).
    A sum (and a closing value: Jedox adds it up over the months unless a rule says otherwise) is divided by the number of
    years the version holds data for (years_with_data), else by the number of years the profiled versions hold data for
    (at least 1). A ratio / average (rate_like / sem_of) does not add up over years: its top value is used AS IT IS (never
    divided), and only when it is plausible - the profile shows that the measure's top value stays within the range of its
    year values (a profiled version with two or more years whose top value is at most 1 % above its largest year: a
    ratio of sums is a weighted mean of the years); a ratio whose top adds the years up, or one the profile cannot judge,
    gets no estimate (its year values decide, as before)."""
    data = ((m.c.get('data') or {}).get(mm)) or {}
    by = (m.c.get('by_year') or {}).get(mm) or {}
    miss = {v: x for v, x in data.items() if v not in by and isinstance(x, (int, float)) and x}
    if not miss: return []
    if rate_like(m, mm) or sem_of(m, mm) in ('ratio', 'average'):
        judged = [(abs(data[v]), max(abs(x) for x in ys.values() if isinstance(x, (int, float))))
                  for v, ys in by.items() if isinstance(ys, dict) and isinstance(data.get(v), (int, float))
                  and len([x for x in ys.values() if isinstance(x, (int, float))]) >= 2]
        if not judged or any(top > 1.01 * ymax for top, ymax in judged): return []
        return [abs(x) for x in miss.values()]
    ywd = m.c.get('years_with_data') or {}
    known = len({y for ys in ywd.values() for y in (ys or [])})
    return [abs(x) / float(max(1, len(ywd.get(v) or []) or known)) for v, x in miss.items()]


def can_be_negative(m, mm):
    """True when mm can show a minus: the profile read a negative value for it, or it nets a child with weight -1 (a
    result such as EBIT or Gross Profit can turn negative) - its column then needs room for the sign."""
    by = (m.c.get('by_year') or {}).get(mm) or {}
    if any(isinstance(x, (int, float)) and x < 0 for v in by.values() if isinstance(v, dict) for x in v.values()): return True
    if any(isinstance(x, (int, float)) and x < 0 for x in ((m.c.get('data') or {}).get(mm) or {}).values()): return True
    h = ((m.prof.get('hierarchy') or {}).get(m.mdim) or {}).get(mm) or {}
    return any(w < 0 for w in (h.get('weights') or {}).values())


BAD_DATA_X = 1000   # C20: a year value this many times the measure's typical year value


def bad_data(m, ms_):
    """'<measure> <version> <year> = <value>, <n>x its typical year (~<median>)' for the first shown measure whose largest
    year value is more than BAD_DATA_X times the median of its year values (the profile's by_year) - else None."""
    for mm in ms_:
        by = (m.c.get('by_year') or {}).get(mm) or {}
        pts = [(abs(x), v, y) for v, ys in by.items() if isinstance(ys, dict) for y, x in ys.items() if isinstance(x, (int, float)) and x]
        if len(pts) < 3: continue
        import statistics
        med = statistics.median(p_[0] for p_ in pts)
        top = max(pts)
        if med > 0 and top[0] > BAD_DATA_X * med:
            return '"%s" %s %s = %s is %s times its typical year (~%s)' % (mm, top[1], top[2], '{:,.0f}'.format(top[0]),
                                                                         '{:,.0f}'.format(top[0] / med), '{:,.0f}'.format(med))
    return None


def col_need(m, ms_, per, fmt_of, signed=False):
    """px a value column needs for the largest number it can show (user 2026-11-23: "check the size of the data first"):
    over the measures ms_, the profile's largest year value (mag_max; a month a sixth of it - a seasonal peak; a ratio,
    average or closing value does not split), all nines of its digit count, its decimals, its minus sign (signed: a
    variance; else where can_be_negative), bold (a total row) + NUM_PAD."""
    out = 0
    for mm in ms_:
        v = mag_max(m, mm)
        if per == 'months' and sem_of(m, mm) == 'sum': v /= 6.0
        out = max(out, _tw(_sample(v, fmt_of(mm), signed or can_be_negative(m, mm))) + NUM_PAD)
    return out


def measure_head(m, mm, unit, label=None):
    """the header text that names a measure (its Name attribute, or the panel's short label) and its unit."""
    base = '="%s"' % str(label).replace('"', '""') if label else caption(m, m.mdim, '"%s"' % str(mm).replace('"', '""'))
    return base + (('&" · %s"' % unit) if unit else '')


ST_LAB_MIN = 120   # the label column never gets less: the row Names must stay readable


def st_widths(ds, c0, card, nvals, variance, months, totals=False, head_px=0, need=None):
    """column widths in px for a table that fills its card (the frame inside the card): label, values, the variance
    columns, the spare column. Sized from the DATA (user 2026-11-23, `need` from col_need): every value column holds the
    largest number any filter can show and its header; the 12 month columns ONE width, the year totals (a year's
    magnitude) their own; the old widths (months 48 / 56, year totals 84, Var. 62, Var. % 54, versions 80) stay the
    minimum. The label column takes the rest, so the table ends on the card edge; SpecError when full numbers leave it
    under ST_LAB_MIN - never a cut number."""
    need = need or {}
    L_, V0 = c0 + 1, c0 + 2
    lab_min = max(ST_LAB_MIN, need.get('lab', 0))   # the longest row Name with its indent (col_need's caller)
    def too_wide(used):
        # user 2026-11-23 ("Stop and ask"): never a cut table and never a fallback to K / M - the agent asks the user
        opts = (['drop "totals" (the year totals)'] if totals else []) + (['drop "variance"'] if variance else []) + \
               (['show them in a second table ("columns": "versions", "variance": true)'] if (totals or variance) else []) + \
               ['fewer or shorter rows'] + (['a wider card (1-up)'] if card < L.layouts(L.ROW_W)['1-up'][0] - 16 else [])
        bad_ = need.get('bad_data')
        if bad_:   # 3.0.0 (C20): one value far off the rest - the data first; the layout options stay in the message
            raise SpecError('table "%s" does not fit in full numbers (%d px, its card has %d) - check the data first: %s (a load in '
                            'cents, a duplicated load, a test value); the columns are sized for it. ASK THE USER whether it is right; '
                            'if it is: %s' % (need.get('title') or '', used, card, bad_, ', or '.join(opts)))
        raise SpecError('table "%s" does not fit in full numbers: its columns need %d px (each sized for the largest value any '
                        'filter can show%s), its card has %d - the row Names would keep %d px and need %d. ASK THE USER (never '
                        'build it cut, never scale it to K / M): %s' % (need.get('title') or '', used, need.get('note') or '', card,
                                                                       card - used, lab_min, ', or '.join(opts)))
    if totals:   # 12 equal month columns, the two year totals, Var., the arrow 22, Var. %; the label the rest
        mon = max(48, need.get('mon', 0)); tot = max(84, need.get('tot', 0))
        px = {V0 + j: mon for j in range(12)}
        px.update({V0 + 12: tot, V0 + 13: tot})
        spare = V0 + 14
        if variance:
            px.update({V0 + 14: max(62, need.get('var', 0)), V0 + 15: 22, V0 + 16: max(54, need.get('pct', 0))}); spare = V0 + 17
        px[spare] = ST_SPARE_PX
        used = sum(px.values())
        if card - used < lab_min: too_wide(used)
        px[L_] = card - used   # the rest: the table ends on the card edge
        for c, v in px.items(): ds.widths[c] = max(ds.widths.get(c, 0), round(v / 7.0, 2))
        ds.widths[c0] = max(ds.widths.get(c0, 0), 2)
        return spare
    avail = card - ST_SPARE_PX - (ST_ARROW_PX if variance else 0)
    nnum = nvals + (2 if variance else 0)
    if months:
        lab = max(180, min(300, int(round(card * 0.22))), lab_min)
        each = max(56, need.get('mon', 0), (avail - lab) // max(1, nnum))
    else:
        lab = max(200, min(520, int(round(avail * 0.40))), lab_min)
        each = max(80, head_px, need.get('val', 0), need.get('var', 0) if variance else 0, (avail - lab) // max(1, nnum))
    if lab + each * nnum > avail:   # the number columns keep what their numbers and header need, the label gives way
        lab = avail - each * nnum
        if lab < lab_min: too_wide(card - lab)
    lab = max(lab, avail - each * nnum)   # the rounding rest goes to the label column: the table ends on the card edge
    px = {L_: lab}
    for j in range(nvals): px[V0 + j] = each
    if variance:
        VAR = V0 + nvals; px[VAR] = each; px[VAR + 1] = ST_ARROW_PX; px[VAR + 2] = each
        spare = VAR + 3
    else: spare = V0 + nvals
    px[spare] = ST_SPARE_PX
    for c, v in px.items(): ds.widths[c] = max(ds.widths.get(c, 0), round(v / 7.0, 2))
    ds.widths[c0] = max(ds.widths.get(c0, 0), 2)
    return spare


def st_table(m, p, tag, lbl, ds, fmts, copy, post, bindings, CMP_T, CMP_TAG, card, spec, sheet='Data', VER_TAG=''):
    """every read-only table in the statement look (user, 2026-11-20): a tree (rows {"dim", "root", ...}: a DynaRange
    the user expands and collapses, always top down) or a fixed list (rows {"dim", "elements"}); columns the 12 months
    of the selected year, or Version | Comparison (+ Var. | arrow | Var. % with "variance"). Light header with a navy rule
    (and a bar in the scenario colour of the version a column shows), hairline rows, the row-type shade + bold by
    conditional format (it survives expand / collapse), FULL numbers (2026-11-23: 1,100,000, decimals by meaning -
    table_format), zero blank, every cell locked, the table filling its card, each column as wide as the largest value
    any filter can show (col_need; the 12 months one width). Readable on its own (2026-11-21): rows over another
    dimension than the measures NAME the measure in the header ("Revenue"), every version column says its year. The table sits ALONE on its own sheet (`sheet`): a DynaRange inserts whole rows when it opens."""
    rows_ = p['rows']; rdim = rows_['dim']; rel = rows_['elements']
    tree = bool(rows_.get('_tree')); root = rows_.get('root') if tree else None
    blocks = rows_.get('_blocks') if tree else None   # stacked DynaRanges (opt-in "blocks"): one template row per block
    blk_of = {e: b_['root'] for b_ in blocks for e in b_['els']} if blocks else {}
    nest = rows_.get('nest') if tree and isinstance(rows_.get('nest'), dict) and rows_['nest'].get('_els') else None   # D24
    hm = bool(p.get('month_dynarange') or p.get('_grid'))   # D25: the months as ONE horizontal DynaRange from the selected period (smart grid: "columns": "time")
    hide = bool(p.get('hide_empty'))      # E1: every DynaRange of the table lists only rows with data
    secs = rows_.get('_sections') if nest else None   # Round G+J (opt-in): 3 levels - fixed level-1 sections, each a nested pair
    pl_ = p.get('_plan') if hm and tree and not nest and not blocks else None   # 2026-12-07 (opt-in): a planning grid over the time axis
    if nest:   # D24: what follows builds the INNER rows (the one-row template); the outer tree adds a title row above it
        odim, oroot, orel = rdim, root, rel
        rdim, rel, root = nest['dim'], nest['_els'], nest['root']
    colsx = p.get('columns', 'months'); months = colsx == 'months' or bool(p.get('_grid'))   # smart grid: the D25 path
    per = 'months' if months else 'period'
    if rdim != m.mdim:   # one measure over members: full numbers, its decimals by what it means (table_format)
        nd = detail_count(m, rdim, rel, tree, max(blocks, key=lambda b_: len(b_['els']))['root'] if blocks else root)
        fmt_one, unit = statement_format(table_format(m, p['measure'], per, nd))   # unit '': full numbers carry none
        raw_fmt = {e: fmt_one for e in rel}; uniform = True; row_fmt = dict(raw_fmt)
    else:
        nd = 1
        raw_fmt = {e: table_format(m, e, per, 1) for e in rel}
        uniform = tree or len(set(raw_fmt.values())) == 1
        if uniform:
            fmt_one, unit = statement_format(rows_format(raw_fmt.values()) if tree else next(iter(raw_fmt.values())))
            row_fmt = {e: fmt_one for e in rel}
        else:
            unit = ''; row_fmt = {e: blank_zero(f_) for e, f_ in raw_fmt.items()}
    fmts.update(row_fmt.values())
    li_nf = li_formats(m, rel, fmt_one) if (rdim == m.mdim and tree and p.get('_grid') and not nest and not blocks) else None   # 2026-12-08
    totals = months and bool(p.get('totals')) and 'comparison' in m.f_by_role
    vv_, cv_ = '@' + m.f_by_role['version']['var'], ('@' + m.f_by_role['comparison']['var']) if 'comparison' in m.f_by_role else None
    if months and hm:
        keys = [None]; hdim = m.tdim   # D25: one template column - the DynaRange writes the year, quarters and months
    elif months:
        keys = ['=%s' % k for k in month_keys(m, 'version')]; hdim = m.tdim
        if totals:   # the year totals: the selected year in the version, the comparison's year in the comparison
            keys += ['=' + year_key(m, '@' + m.f_by_role['time']['var']), '=' + year_key(m, 'rngCmpPeriod' if 'rngCmpPeriod' in dict(m.cmp) else '@' + m.f_by_role['time']['var'])]
    else:
        keys = [('=' + vv_)] + ([('=' + cv_)] if cv_ else [])
        hdim = m.vdim
    variance = bool(p.get('variance')) and ((len(keys) == 2 and not months) or totals)
    if variance: fmts.add(PCT_FMT)
    # the two columns Var. compares: the version / comparison columns, or the two year totals
    VI, CI = (12, 13) if totals else (0, 1)
    c0 = st_band(ds, m, spec)
    K, L_, V0 = c0, c0 + 1, c0 + 2
    nv = len(keys)
    VAR, ARR, PCT = V0 + nv, V0 + nv + 1, V0 + nv + 2
    # what a version header needs: the longest version name, its year " 2025" (every version says its year), " · M" (bold 9 pt)
    # 3.0.0 (A17): the versions the header CAN show - the Version and Comparison filters' lists - not every element of the
    # dimension (Accelerator 2026-11-24: an empty "Imported from Travel Tool" made a table "not fit" that fitted)
    shown_v = list(dict.fromkeys(list((m.f_by_role.get('version') or {}).get('list') or []) + list((m.f_by_role.get('comparison') or {}).get('list') or []))) or m.els[m.vdim]
    nv_ = (m.prof.get('names') or {}).get(m.vdim) or {}
    head_px = 0 if months else int(6.4 * (max([max(len(v), len(str(nv_.get(v) or ''))) for v in shown_v] or [6]) + (5 if 'rngVerYearTag' in dict(m.cmp) else 0) + (4 if unit else 0))) + 10
    pt_, part_note = getattr(m, 'part_tags', None) or {}, None
    av_ = pt_.get('av')
    if not months and tag_sfx(m, av_):   # B6: "Actual 2026 (Jan–Jun)" - the header of a part-year Actual
        nav_ = (((m.prof.get('names') or {}).get(m.vdim) or {}).get(av_) if has_attr(m, m.vdim, note=False) else None) or av_
        sfx_ = tag_sfx(m, av_)
        h_av = '%s %s%s' % (nav_, next((pt_[r + '_year'] for r in ('cmp', 'ver') if pt_.get(r) == sfx_), ''), sfx_)
        h_px = _tw(h_av + ((' · ' + unit) if unit else '')) + NUM_PAD
        if h_px > head_px: head_px, part_note = h_px, ' and the header "%s" of a part-year Actual' % h_av
    fmt_y, unit_y = None, ''
    if totals:   # the year totals: a year's magnitude (the months show a twelfth) - their own format
        fy_raw = table_format(m, p['measure'], 'period', nd) if rdim != m.mdim else rows_format(table_format(m, e, 'period', 1) for e in rel)
        fmt_y, unit_y = statement_format(fy_raw) if uniform else (blank_zero(fy_raw), '')
        fmts.add(fmt_y)
    # every value column as wide as the largest number any filter can show, with its header (user 2026-11-23)
    ms_ = [p['measure']] if rdim != m.mdim else [e for e in rel if not str(e).startswith('~')]
    fmt_v = lambda mm: row_fmt.get(mm, fmt_one if uniform else TABLE_FMT['N0']) if rdim == m.mdim else fmt_one
    fmt_t = lambda mm: (fmt_y if uniform else blank_zero(table_format(m, mm, 'period', 1))) if totals else fmt_v(mm)
    names_v = (m.prof.get('names') or {}).get(m.vdim) or {} if has_attr(m, m.vdim, note=False) else {}
    ysample = str((m.c.get('defaults') or {}).get('year') or '2026')
    vlist = list(m.f_by_role['version'].get('list') or m.els[m.vdim]) + list(((m.f_by_role.get('comparison') or {}).get('list')) or [])
    # the label column must hold every row Name the table can show (a tree: every level, when expanded) with its indent -
    # bold on a total row (one with children), the renderer's 6 px padding + 4; a cut Name is a cut table too (2026-11-23)
    h_ = (m.prof.get('hierarchy') or {}).get(rdim) or {}
    rn_ = ((m.prof.get('names') or {}).get(rdim) or {}) if has_attr(m, rdim, note=False) else {}
    def depth_(e):
        d_, cur = 0, e
        top_ = blk_of.get(e, root) if blocks else root
        while tree and cur != top_ and (h_.get(cur) or {}).get('parents') and d_ < 12: cur = h_[cur]['parents'][0]; d_ += 1
        return d_
    lab_need = max([_tw(rn_.get(e) or e, bool((h_.get(e) or {}).get('children'))) + 12 * depth_(e) + NUM_PAD
                    for e in rel if not str(e).startswith('~')] or [0])
    if nest:   # D24: the section titles (the outer tree, bold, indented by their depth under the outer root)
        oh_ = (m.prof.get('hierarchy') or {}).get(odim) or {}
        on_ = ((m.prof.get('names') or {}).get(odim) or {}) if has_attr(m, odim, note=False) else {}
        def odepth_(e):
            d_, cur = 0, e
            while cur != oroot and (oh_.get(cur) or {}).get('parents') and d_ < 12: cur = oh_[cur]['parents'][0]; d_ += 1
            return d_
        lab_need = max([lab_need] + [_tw(on_.get(e) or e, True) + 12 * odepth_(e) + NUM_PAD for e in orel if not str(e).startswith('~')])
    if secs: lab_need = max(lab_need, TK().sec_name_px(m, secs['dim'], secs['els']))   # the level-1 titles (bold, UPPERCASE)
    # ... and the header above it, bold: the measure (or dimension) Name, on a months table with " · <version> <year>"
    mn_ = (((m.prof.get('names') or {}).get(m.mdim) or {}).get(p.get('measure')) if has_attr(m, m.mdim, note=False) else None)
    h_txt = p.get('row_header') or ((p.get('labels') or {}).get(p.get('measure')) if isinstance(p.get('labels'), dict) else None) \
        or (mn_ or p.get('measure') if rdim != m.mdim else rdim.replace('_', ' '))
    if months and VER_TAG: h_txt = '%s · %s' % (h_txt, max(['%s %s%s' % (names_v.get(v) or v, ysample, tag_sfx(m, v, ('ver',))) for v in vlist] or [' ' + ysample], key=len))
    lab_need = max(lab_need, _tw(str(h_txt), True) + NUM_PAD)
    need = {'title': p.get('title'), 'note': part_note, 'lab': lab_need, 'mon': col_need(m, ms_, per, fmt_v), 'val': col_need(m, ms_, per, fmt_v),
            'tot': max(col_need(m, ms_, 'period', fmt_t), max([_tw('%s %s' % (names_v.get(v) or v, ysample)) + NUM_PAD for v in vlist] or [0])) if totals else 0,
            'var': col_need(m, ms_, 'period' if totals else per, fmt_t, True), 'pct': _tw('-100.0%') + NUM_PAD, 'bad_data': bad_data(m, ms_)}
    if hm:   # D25: every copy of the template column takes its width - the year's value, a month's, the period Names
        tn_ = ((m.prof.get('names') or {}).get(m.tdim) or {}) if has_attr(m, m.tdim, note=False) else {}
        heads_ = [tn_.get(e) or e for e in m.els[m.tdim] if T.parse(m.pat or {}, str(e)) and not TIME_SPECIAL_RX.search(str(e))]
        need['mon'] = max(need['mon'], col_need(m, ms_, 'period', fmt_v), max([_tw(str(x)) + NUM_PAD for x in heads_] or [0]))
    if nest:   # D24: the fully opened table = every section (title + its inner tree + a spacer)
        n_full = len([e for e in orel if not str(e).startswith('~')]) * (1 + len(rel))
        if secs: n_full = len(secs['els']) * (1 + n_full)   # 3 levels: every section (its title + its nested pair)
        fz_ = {'rows': 1, 'max_h': FREEZE_MAX_H} if 28 + 24 * n_full > FREEZE_MAX_H else None
    else:
        fz_ = ({'rows': 1} if 28 + 24 * len(rel) > FREEZE_MAX_H else None) if blocks else freeze_for(m, rdim, root, 1, 28, 24, 1) if tree else None
    if hm and p.get('_grid'):   # smart grid (opt-in): the fit planner - the whole year (D25), a zoom, or the ERROR
        spare = GR().plan(m, p, ds, c0, card, fz_, head_px, need, ms_, fmt_v, tag)
        SIGN, KIND = None, K
        ds.hidden_cols.add(KIND)
    elif hm:
        ncols = month_cols(m)
        spare = fit_scroll(m, p, fz_, card, lambda w_: hm_widths(ds, c0, w_, ncols, head_px, need))
        SIGN, KIND = None, K   # D25: the row-kind helper LEFT of the rows (column A, inside the rows' DynaRange): the
        ds.hidden_cols.add(KIND)   # horizontal DynaRange inserts its columns to the right - nothing of the rows' sits there
    else:
        spare = fit_scroll(m, p, fz_, card, lambda w_: st_widths(ds, c0, w_, nv, variance, months, totals, head_px, need))
        SIGN, KIND = spare + 1, spare + 2
        for c_ in (SIGN, KIND): ds.hidden_cols.add(c_); ds.widths[c_] = max(ds.widths.get(c_, 0), 4)
    nrows = len(blocks) if blocks else 1 if tree else len(rel)
    r0 = ds.block(nrows + 5 + (2 if nest else 0) + (4 * len(secs['els']) - 3 if secs else 0) + (1 if pl_ else 0))
    kr = r0
    kv = r0 + 1 if totals else None    # totals: a second key row - the version each year-total column reads
    hr = r0 + (2 if totals else 1)
    first = hr + (3 if secs else 2 if nest else 1); last = first + nrows - 1
    H, S = (first - 1, first + 1) if nest else (None, None)   # D24: the section title row above the inner template, a spacer below
    # header: what the rows show - the MEASURE when the rows are members of another dimension ("Revenue"), else the
    # dimension name - (+ the unit on a months table), the captions (+ the unit), the scenario bars
    utag = ('&" · %s"' % unit) if unit and not months else ''
    if p.get('row_header'):
        head = p['row_header'] + ((' · %s' % unit) if unit and months else '')
    elif rdim != m.mdim:
        head = measure_head(m, p['measure'], unit if months else '', (p.get('labels') or {}).get(p['measure']) if isinstance(p.get('labels'), dict) else None)
    else:
        head = rdim.replace('_', ' ') + ((' · %s' % unit) if unit and months else '')
    if months and VER_TAG:   # the 12 month columns all show the VERSION: the header says which, with its year ("Revenue · Budget 2026")
        head = '=' + (head[1:] if str(head).startswith('=') else '"%s"' % str(head).replace('"', '""')) + '&" · "&' + \
               caption(m, m.vdim, vv_)[1:] + VER_TAG
    utag_y = ('&" · %s"' % unit_y) if unit_y else ''
    for j, k_ in enumerate(keys):
        if k_ is not None: ds.put(V0 + j, kr, k_, 'label')
    if totals:
        ds.put(V0 + VI, kv, '=' + vv_, 'label'); ds.put(V0 + CI, kv, '=' + cv_, 'label'); ds.hidden_rows.add(kv)
    ds.put(L_, hr, head, 'st_head')
    for j in range(nv):
        if totals and j in (VI, CI):   # the year totals: "Budget 2026" / "Actual 2025" (+ their unit when it differs)
            ds.put(V0 + j, hr, '=%s$%d&" "&%s$%d%s' % (col(V0 + j), kv, col(V0 + j), kr, utag_y if unit_y != unit else ''), 'st_head_r')
            bar_key = '%s$%d' % (col(V0 + j), kv)
        elif months and hm:   # D25: the period the horizontal DynaRange writes here (the opening year as its value)
            ds.put(V0 + j, hr, str(m.f_by_role['time'].get('default') or ''), 'st_head_r')
            bar_key = None
        elif months:   # the months: Jan ... Dec (the year is in the filter and the year totals; the keys stay in the key row)
            ds.put(V0 + j, hr, month_labels(m)[j], 'st_head_r')
            bar_key = None
        else:   # "Budget 2026" | "Actual 2025": every version column says its year (user rule 2026-11-21)
            ds.put(V0 + j, hr, caption(m, hdim, '%s$%d' % (col(V0 + j), kr)) + ((CMP_TAG if j == 1 else VER_TAG) if not months else '') + utag, 'st_head_r')
            bar_key = '%s$%d' % (col(V0 + j), kr)
        if bar_key:
            for sc in SCEN_BAR:
                ds.cf.append(('%s%d' % (col(V0 + j), hr), 'ISNUMBER(SEARCH("%s",%s))' % (sc, bar_key), 'st_bar_' + sc))
    if variance:
        ds.put(VAR, hr, 'Var.', 'st_head_r'); ds.put(ARR, hr, '', 'st_head_r'); ds.put(PCT, hr, 'Var. %', 'st_head_r')
    ds.hidden_rows.add(kr)
    ds.row_ht[hr] = ST_HEAD_PT
    if blocks:   # each block's root is the final total of its own tree (on top)
        kinds = {}
        for b_ in blocks: kinds.update(row_kinds(m, rdim, b_['els'], b_['root'], False))
    else:
        kinds = row_kinds(m, rdim, rel, root, bool(rows_.get('parents_below')) if tree else None)
    for si_ in range(len(secs['els']) if secs else 1):   # Round G+J: one block of rows per level-1 section (else once, as before)
        if secs:
            T_ = hr + 1 + 4 * si_; H, first, S = T_ + 1, T_ + 2, T_ + 3; last = first + nrows - 1
            sec_el = secs['els'][si_]
            ds.put(L_, T_, TK().sec_caption(m, secs['dim'], sec_el), 'st_head'); ds.row_ht[T_] = ST_ROW_PT
            ds.put(KIND, T_, 9, 'label')
        for i in range(nrows):
            broot, brel = (blocks[i]['root'], blocks[i]['els']) if blocks else (root, rel)
            r = first + i
            ds.row_ht[r] = ST_ROW_PT
            if tree:
                ds.cells[(L_, r)] = ('', 'st_label')           # the DynaRange writes each element here
                # stacked blocks read their element row-relative ($B5), as the OPEX Planning skeleton's stacked DynaRanges do ($D12)
                el_ref = ('$%s%d' if blocks else '$%s$%d') % (col(L_), r)
                fmt = row_fmt[rel[0]] if rel else 'General'
            else:
                e = rel[i]
                ds.put(K, r, e, 'label')                      # the key (outside the frame)
                ds.put(L_, r, caption(m, rdim, '$%s%d' % (col(K), r)), 'st_label')
                el_ref = '$%s%d' % (col(K), r); fmt = row_fmt[e]
            for j in range(nv):
                ov = {rdim: el_ref}
                if nest: ov[odim] = '$%s$%d' % (col(L_), H)   # D24: the section's outer element (its title cell)
                if secs: ov[secs['dim']] = '"%s"' % str(sec_el).replace('"', '""')   # 3 levels: the section's level-1 element
                if rdim != m.mdim: ov[m.mdim] = '"%s"' % p['measure']
                cf_ = fmt
                if months and hm:
                    ov[m.tdim] = '%s$%d' % (col(V0), hr)        # D25: the period in the DynaRange's header cell
                    if pl_ and pl_.get('li'):   # 2026-12-08: line items as rows - the closed list of the selected version (one hidden cell)
                        pl_['li']['ref'] = '$%s$%d' % (col(K), kr)
                        ds.put(K, kr, pl_['li']['expr'], 'label')
                        ds.put(L_, r + 1, PG().li_grey_flag(m, p, el_ref), 'label')   # 1 = a read-only ROW in this version: grey
                        ds.cf.append(('%s%d:%s%d' % (col(V0), r, col(V0), r + 1), '$%s%d=1' % (col(L_), r + 1), 'dxf_calc'))   # before the lock rule: the grey wins
                    if pl_:   # planning across time (opt-in): the hidden helper row under the template row decides open / closed
                        ds.put(V0, r + 1, PG().helper_formula(m, p, PG().open_conds(m, p, '%s$%d' % (col(V0), hr), el_ref)), 'label')
                        ds.put(K, r + 1, '=HIDEROW(TRUE())', 'label')   # a row hidden inside a DynaRange area needs HIDEROW(TRUE())
                        if pl_['vt']: ov[pl_['vt']] = '%s%d' % (col(V0), r + 1)   # open: Input, closed: Adjusted (bare read, its layer in a cell)
                        ds.cf.append(('%s%d:%s%d' % (col(V0), r, col(V0), r + 1), '%s%d=%s' % (col(V0), r + 1, PG().open_value(p))))   # the planning lock (dxf_unlock) over both template rows
                        bt_ = PG().base_test(m, '%s$%d' % (col(V0), hr))   # 12-08: an open consolidated period (year, half, quarter, period) = Input Total
                        if bt_: ds.cf.append(('%s%d:%s%d' % (col(V0), r, col(V0), r + 1), 'AND(%s%d=%s,NOT(%s))' % (col(V0), r + 1, PG().open_value(p), bt_), 'dxf_in_tot'))   # the full template rows (as the lock rule)
                elif months:
                    ov[m.tdim] = '%s$%d' % (col(V0 + j), kr)
                    if totals and j in (VI, CI):
                        ov[m.vdim] = '%s$%d' % (col(V0 + j), kv)
                        cf_ = fmt_y if uniform else blank_zero(table_format(m, rel[i] if rdim == m.mdim else p['measure'], 'period', 1))
                        fmts.add(cf_)
                else:
                    ov[m.vdim] = '%s$%d' % (col(V0 + j), kr)
                    if j == 1 and CMP_T: ov[m.tdim] = CMP_T          # the comparison column: Actual / forecast = the year before
                ds.put(V0 + j, r, '=' + read(m, ov), ('in:' if pl_ else 'st_num:') + cf_)
                if li_nf and months and hm:   # 2026-12-08: each line item in its own number format (a CF number format over the template cell)
                    for f_, els_ in li_nf:
                        fmts.add(f_)
                        ds.cf.append(('%s%d:%s%d' % (col(V0), r, col(V0), r + (1 if pl_ else 0)), 'OR(%s)' % ','.join('%s="%s"' % (el_ref, str(e_).replace('"', '""')) for e_ in els_), li_nf_key(f_)))
            if totals: fmt = cf_   # Var. follows the year totals' format
            cV, cC, cE = col(V0 + VI), col(V0 + VI + 1 if not totals else V0 + CI), col(VAR)
            if variance:
                ds.put(VAR, r, '=%s%d-%s%d' % (cV, r, cC, r), 'st_num:' + fmt)
                ds.put(ARR, r, '=IF(AND(%s%d=0,%s%d=0),"",IF(ABS(%s%d)<=0.0005*ABS(%s%d),"►",IF(%s%d<0,"▼","▲")))'
                       % (cV, r, cC, r, cE, r, cC, r, cE, r), 'st_num:' + fmt)
                ds.put(PCT, r, '=IF(%s%d=0,"",(%s%d-%s%d)/ABS(%s%d))' % (cC, r, cV, r, cC, r, cC, r), 'st_pct:' + PCT_FMT)
                costs = [x for x in brel if line_sign(m, p, rdim, x, None if blocks else root) < 0]   # blocks: the weight to the top
                if tree:
                    if p.get('cost') or rdim != m.mdim: sign = -1 if p.get('cost') else 1
                    elif costs: sign = '=IF(OR(%s),-1,1)' % ','.join('%s="%s"' % (el_ref, x.replace('"', '""')) for x in costs)
                    else: sign = 1
                else: sign = line_sign(m, p, rdim, rel[i], None)
                ds.put(SIGN, r, sign, 'label')
            if tree:
                ks = [k for k in (2, 1) if any(kinds[x] == k for x in brel)]
                kf = '=IF(%s="%s",%d,%s)' % (el_ref, broot.replace('"', '""'), kinds[broot], ''.join(
                    'IF(OR(%s),%d,' % (','.join('%s="%s"' % (el_ref, x.replace('"', '""')) for x in brel if kinds[x] == k), k) for k in ks)
                    + '0' + ')' * len(ks))
                ds.put(KIND, r, kf, 'label')
            else:
                ds.put(KIND, r, kinds[rel[i]], 'label')
        # conditional formats over the whole block (one rule each; anchored on its first row, so a DynaRange copies them)
        cK, cS = col(KIND), col(SIGN) if SIGN else None
        lastv = col(spare) if hm else col(V0 + nv - 1)
        if hm: ds.put(spare, hr, '', 'st_head_r')   # D25: the row shades reach the spare column - the header rule does too
        cf0, cf1 = (H, S) if nest else (first, last + (1 if pl_ else 0))   # D24: every rule spans the outer template's full rows (title .. spacer); planning: + its helper row
        if nest:   # D24: the bold section title (the outer DynaRange writes its element there) and a thin spacer row; their
            # row-kind cell holds 9 (no rule matches: no shade, no variance colour)
            ds.put(L_, H, '', 'st_grp'); ds.row_ht[H] = ST_ROW_PT; ds.row_ht[S] = NEST_SPACER_PT
            ds.put(KIND, H, 9, 'label'); ds.put(KIND, S, 9, 'label')
        if p.get('heat'): NX().heat_cf(ds, p, V0, first, cf0, cf1)   # Round G+J (opt-in): before the shades - the heat colour wins
        for k in ST_KINDS:
            ds.cf.append(('%s%d:%s%d' % (col(L_), cf0, lastv, cf1), '$%s%d=%d' % (cK, cf0, k), 'st_k%d' % k))
        if variance:
            cV, cC, cE, cP = col(V0 + VI), col(V0 + CI), col(VAR), col(PCT)
            empty = 'AND($%s%d=0,$%s%d=0)' % (cV, cf0, cC, cf0)
            flat = 'ABS($%s%d)<=0.0005*ABS($%s%d)' % (cE, cf0, cC, cf0)
            good = '$%s%d*$%s%d>0' % (cE, cf0, cS, cf0); bad = '$%s%d*$%s%d<0' % (cE, cf0, cS, cf0)
            rng_v = '%s%d:%s%d' % (cE, cf0, cP, cf1)
            for k in (0,) + ST_KINDS:
                kk = '$%s%d=%d' % (cK, cf0, k)
                if k: ds.cf.append((rng_v, 'AND(%s,%s)' % (kk, empty), 'st_k%d' % k))
                ds.cf.append((rng_v, 'AND(%s,NOT(%s),%s)' % (kk, empty, flat), 'st_k%d_neu' % k))
                ds.cf.append((rng_v, 'AND(%s,NOT(%s),NOT(%s),%s)' % (kk, empty, flat, good), 'st_k%d_pos' % k))
                ds.cf.append((rng_v, 'AND(%s,NOT(%s),NOT(%s),%s)' % (kk, empty, flat, bad), 'st_k%d_neg' % k))
    fr = 'frm_' + tag
    copy('frame', fr, sheet)
    if blocks:   # one DynaRange per block on its own template row, top down; the frame holds them all + two spare rows
        for i, b_ in enumerate(blocks):
            hb = 'dr_%s_b%d' % (tag, i + 1)
            copy('dynarange', hb, sheet)
            post.append(('dynarange', hb, {'dim': rdim, 'root': qs(b_['root']), 'root_el': b_['root'], 'alias': has_attr(m, rdim),
                                           'src': [L_, first + i, KIND, first + i], 'lctn': '=$%s$%d:$%s$%d' % (col(L_), first + i, cK, first + i),
                                           'level': b_['level'], 'reverse': 0, 'sheet': sheet,
                                           'dfilter': hide_filter(m, p, {rdim: ''}) if hide else None}))
        rng = '=$%s$%d:$%s$%d' % (col(L_), hr, col(spare), last + 2)
        shown = sum(shown_rows(m, rdim, b_['root'], b_['level']) for b_ in blocks)
        content, spare_px = 28 + 24 * shown, 2 * 20
        bindings.append((tag, 'table (%d stacked DynaRanges over %s)' % (len(blocks), rdim), '%s!%s' % (sheet, rng[1:])))
        fz = {'rows': 1, 'max_h': FREEZE_MAX_H} if 28 + 24 * len(rel) > FREEZE_MAX_H else None
    elif nest:   # D24: the Jedox KB pattern "two nested vertical DynaRanges" - the outer template (title row, the inner
        # template row, a spacer row; columns A .. one past the row-kind helper) holds the inner one strictly inside it
        RM = KIND + 1; ds.hidden_cols.add(RM); ds.widths[RM] = max(ds.widths.get(RM, 0), 4)   # the outer area's right edge
        olv, nlv = int(rows_.get('level') or 99), int(nest.get('level') or 99)
        oroot_x, nroot_x = rows_.get('_follow') or qs(oroot), nest.get('_follow') or qs(root)
        ofollow_ = next((f_ for f_ in m.f_by_dim.values() if '@' + f_['var'] == rows_.get('_follow')), None)
        for si_ in range(len(secs['els']) if secs else 1):   # Round G+J: one nested pair per level-1 section (else once, as before)
            if secs:
                T_ = hr + 1 + 4 * si_; H, first, S = T_ + 1, T_ + 2, T_ + 3
                pin_ = {secs['dim']: '"%s"' % str(secs['els'][si_]).replace('"', '""')}
                hb, hbn = 'dr_%s_s%d' % (tag, si_ + 1), 'dr_%s_s%d_n' % (tag, si_ + 1)
            else:
                pin_ = {}
                hb, hbn = 'dr_' + tag, 'dr_%s_n' % tag
            copy('dynarange', hb, sheet); copy('dynarange', hbn, sheet)
            # E1: the inner data filter names this DynaRange - its sheet-local name must exist BEFORE the first section opens
            # (import 2026-11-26: without it the first section showed #NAME?, the later ones worked; Jedox saves every
            # DynaRange's current element as a sheet-local name - the user's nested sample: DynaRange6 = "External")
            post.append(('dynarange', hb, {'dim': odim, 'root': oroot_x, 'root_el': oroot, 'alias': has_attr(m, odim),
                                           'src': [K, H, RM, S], 'lctn': '=$%s$%d:$%s$%d' % (col(K), H, col(RM), S), 'dcell': [L_ - K, 0],
                                           'level': olv, 'reverse': 0, 'sheet': sheet,
                                           'dfilter': hide_filter(m, p, dict({odim: '', rdim: nroot_x}, **pin_)) if hide else None,
                                           'local_value': str((ofollow_ or {}).get('default') or oroot) if hide else None}))
            post.append(('dynarange', hbn, {'dim': rdim, 'root': nroot_x, 'root_el': root, 'alias': has_attr(m, rdim),
                                            'src': [L_, first, KIND, first], 'lctn': '=$%s$%d:$%s$%d' % (col(L_), first, cK, first),
                                            'level': nlv, 'reverse': 0, 'sheet': sheet,   # E1: the section's outer element = the outer DynaRange's NAME (KB)
                                            'dfilter': hide_filter(m, p, dict({rdim: '', odim: hb}, **pin_)) if hide else None}))
        rng = '=$%s$%d:$%s$%d' % (col(L_), hr, col(spare), S + 2)   # header + one section + the spare rows it grows in
        shown = shown_rows(m, odim, oroot, olv) * (1 + shown_rows(m, rdim, root, nlv))
        # Round B (R20): each section's spacer row is NEST_SPACER_PT (6 px) - the old 8 px per section made the card and the
        # mockup's table 2 px per section taller than the opened table
        content, spare_px = 28 + 24 * shown + round(NEST_SPACER_PT * 4 / 3.0) * shown_rows(m, odim, oroot, olv), 2 * 20
        if secs:   # 3 levels: every section = its title row + its nested pair as it opens
            content = 28 + len(secs['els']) * (24 + (content - 28))
            print('  INFO ' + str(p.get('_n3_info') or ''))
        bindings.append((tag, ('table (3 levels: %d %s sections x nested DynaRanges %s > %s)' % (len(secs['els']), secs['dim'], odim, rdim)) if secs else
                         'table (nested DynaRanges: %s sections over %s rows)' % (odim, rdim), '%s!%s' % (sheet, rng[1:])))
        fz = fz_
    elif tree:
        hb = 'dr_' + tag
        copy('dynarange', hb, sheet)
        level = int(rows_.get('level', 99))
        v_src = [K, first, spare, first + (1 if pl_ else 0)] if hm else [L_, first, KIND, first]   # D25: the rows' area crosses the months' one (planning: + its helper row)
        post.append(('dynarange', hb, {'dim': rdim, 'root': rows_.get('_follow') or qs(root), 'root_el': root, 'alias': has_attr(m, rdim),
                                       'src': v_src, 'lctn': '=$%s$%d:$%s$%d' % (col(v_src[0]), first, col(v_src[2]), v_src[3]),
                                       'level': level, 'reverse': 0, 'sheet': sheet,   # always top down (import 2026-11-21)
                                       'dcell': [L_ - v_src[0], 0], 'dfilter': hide_filter(m, p, {rdim: ''}) if hide else None}))
        if hm:   # D25: the months = ONE horizontal DynaRange over the time dimension from the selected period (the KB basic
            # pattern: its header cell + the rows' template row + one row below, crossing the rows' DynaRange at one cell)
            hbm = 'dr_%s_m' % tag
            copy('dynarange', hbm, sheet)
            tf_ = m.f_by_role['time']
            gz_ = (p.get('_grid') or {}) if (p.get('_grid') or {}).get('mode') == 'zoom' else {}   # smart grid: the zoom's root / regex
            post.append(('dynarange', hbm, dict({'dim': m.tdim, 'root': gz_.get('root') or '@' + tf_['var'], 'root_el': str(gz_.get('root_el') or tf_.get('default') or ''),
                                            'alias': has_attr(m, m.tdim), 'src': [V0, hr, V0, first + 1 + (1 if pl_ else 0)],
                                            'lctn': '=$%s$%d:$%s$%d' % (col(V0), hr, col(V0), first + 1 + (1 if pl_ else 0)), 'level': (p.get('_grid') or {}).get('level') or 99, 'reverse': 0,
                                            'sheet': sheet, 'dir': 1, 'indent': False, 'tfilter': gz_.get('tfilter') or (p.get('_grid') or {}).get('tfilter') or month_tfilter(m)},
                                            **({'struct': gz_['struct']} if gz_ else {}))))
        sp_rows_ = 3 if p.get('_grid') else 2   # smart grid: THREE spare rows (Jedox sizes the frame before the DR header grows, v4)
        rng = '=$%s$%d:$%s$%d' % (col(L_), hr, col(spare), first + sp_rows_ + (1 if pl_ else 0))   # header + template (+ its helper row) + the spare rows it grows in
        shown = shown_rows(m, rdim, root, level)
        content, spare_px = 28 + 24 * shown, sp_rows_ * 20
        bindings.append((tag, '%s (DynaRange over %s%s)' % ('input' if pl_ else 'table', rdim, ' x a horizontal DynaRange over %s' % m.tdim if hm else ''), '%s!%s' % (sheet, rng[1:])))
        fz = freeze_for(m, rdim, root, 1, 28, 24, 1)   # the frame range starts at the header row
        if p.get('_collapsed'):   # Round G+J (opt-in "collapsed"): the reference reports' collapsed table (Executive Dashboard F1 =
            # AE99:AQ101, 48 px, Max height unset): the header, the root row, ONE spare row; the card grows as the user expands
            rng = '=$%s$%d:$%s$%d' % (col(L_), hr, col(spare), first + 1)
            spare_px = 20
            bindings[-1] = (tag, bindings[-1][1], '%s!%s' % (sheet, rng[1:]))
            print('  INFO %s: opens collapsed - the header and %s only (%d px), %d rows fully expanded; the card grows as the user '
                  'expands%s' % ('table "%s"' % p.get('title'), root, content, len([e for e in rel if not str(e).startswith('~')]),
                                 ' up to its Max height %d px, then scrolls with the header frozen' % fz['max_h'] if fz else ''))
    else:
        fz = None
        rng = '=$%s$%d:$%s$%d' % (col(L_), hr, col(spare), last + 1)    # one spare row: Jedox does not draw the frame's last row
        content, spare_px = 28 + 24 * nrows, 20
        bindings.append((tag, 'table', '%s!%s' % (sheet, rng[1:])))
    post.append(('frame', fr, rng, sheet))
    ds.st_band_next = max(getattr(ds, 'st_band_next', 22) or 22, KIND + 2, 22)
    if p.get('_collapsed'):   # Round G+J: the card as tall as what opens - no 100 px floor (the reference reports' 48 px frame)
        pn_ = table_panel({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'frame', 'sheet': sheet, 'name': fr}, content, spare_px)
        pn_['height'] = L.frame_card_h(content, spare_px, min_h=0)
        if fz: pn_['freeze'] = fz   # a large tree: Freeze rows + Max height as before - only the height at open is smaller
        return pn_
    return framed(table_panel({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'frame', 'sheet': sheet, 'name': fr}, content, spare_px), fz)


NEST_SPACER_PT = 4.5   # D24: the thin row that closes each section of a nested table (6 px)


def hm_widths(ds, c0, card, ncols, head_px, need):
    """D25: the widths of a table whose months are ONE horizontal DynaRange column: sized as the FULLY opened table (the
    label + ncols equal columns - the largest year: the year, its quarters and months - + the spare column = the card;
    every copy Jedox makes takes the template column's width), the too-wide refusal of st_widths. -> the spare column."""
    tmp = DataSheet()
    try: sp = st_widths(tmp, c0, card, ncols, False, True, False, head_px, need)
    except SpecError as e:
        raise SpecError('%s, or the 12 fixed month columns (no "month_dynarange": fully opened, the year has %d columns here)' % (e, ncols))
    L_, V0 = c0 + 1, c0 + 2
    for c, src in ((L_, L_), (V0, V0), (V0 + 1, sp)):
        ds.widths[c] = max(ds.widths.get(c, 0), tmp.widths[src])
    ds.widths[c0] = max(ds.widths.get(c0, 0), 2)
    return V0 + 1


def hide_filter(m, p, ov):
    """E1: PALO.DFILTER(PALO.SUBCUBE(...),{"<>",0},,,,0) - only the rows of a DynaRange that hold data, read on the SAME
    coordinates as the table's values (read(): the version filter, every filter variable, pin and top), its measure,
    and the year of the selected period (a months table shows that year's 12 months; D25: the selected period itself,
    as the horizontal DynaRange opens it). ov: {dimension: expression}, '' = the DynaRange's own dimension (the pattern
    of the user's nested sample and the Jedox KB data filter; a dependent DynaRange names its parent DynaRange)."""
    ov = dict(ov)
    if m.mdim not in ov and p.get('measure'): ov[m.mdim] = '"%s"' % str(p['measure']).replace('"', '""')
    tv = '@' + m.f_by_role['time']['var']
    if m.tdim not in ov: ov[m.tdim] = tv if p.get('month_dynarange') else year_key(m, tv)
    sub = read(m, ov)
    return 'PALO.DFILTER(PALO.SUBCUBE(%s),{"<>",0},,,,0)' % sub[len('PALO.DATAC(rngDB,'):-1]


def month_tfilter(m):
    """D25: the text filter of the horizontal time DynaRange - the Month filter's own regex (no YTD / YTG / QTD / QTG,
    no "~", no -00, no fiscal years; no R12 element where the model has them): (formula arguments, _gendata text)."""
    rx = O.MONTH_REGEX
    if (m.pat or {}).get('r12'): rx = rx.replace('^(?!', '^(?!.*[Rr]12$|', 1)
    return ('"%s",1,TRUE' % rx, '"%s";1;TRUE' % rx)


def _tw(t, bold=True, px=12):
    """the width Segoe UI needs for a table text at 9 pt (12 px) - the renderer's own measure (wss_render.text_w)."""
    try:
        import wss_render as R
        return R.text_w(t, px, bold)
    except Exception:
        return int(len(str(t)) * px * (0.6 if bold else 0.55))


def _sample(v, fmt, neg=True):
    """the widest text a value up to |v| shows in its full (statement) format - all nines of its digit count, its
    decimals, its minus sign - for the column width."""
    v = abs(v or 0)
    if '%' in fmt: return '-100.0%'
    d = len('%d' % round(v)) if v >= 1 else 1
    s = '{:,}'.format(10 ** d - 1) + ('.99' if '0.00' in fmt else '')
    return ('-' if neg else '') + s


def st_measures(m, p, tag, lbl, ds, fmts, copy, post, bindings, CMP_T, CMP_TAG, VER_TAG, card, sheet, cdim=None, items=None, vmeasure=None, show=None):
    """a table with SEVERAL measures ("columns": "measures", 2026-11-21 - what a reader of a sales, cost or workforce
    report reads per member: volume, price, revenue, margin / FTE, cost ...): rows = members of a dimension (a tree
    DynaRange, top down, or a fixed list), columns in blocks read at the selected period - the version | the comparison
    | Var. % (without a Comparison filter: the version only), each block the listed measures. Header: the block's
    version WITH its year ("Budget 2026", "Actual 2025", bar in its scenario colour) and "Var. %" above the measure
    Names ("Revenue"). Each measure in full numbers, its decimals by meaning (table_format), its column as wide as its
    largest value (2026-11-23); Var. % green when good, red
    when bad - a cost (weight -1 into its top) is good going down. Alone on its own sheet (`sheet`).
    Smart grid part B (opt-in, wss_bs): cdim / items / vmeasure - the columns are the listed members of cdim ("columns":
    "members"), every value the ONE measure vmeasure; show - the CheckBox variable that hides the comparison and Var. %
    blocks (HIDECOLUMN in a hidden row); the widths are those of the widest state (every block shown)."""
    rows_ = p['rows']; rdim = rows_['dim']; rel = rows_['elements']
    tree = bool(rows_.get('_tree')); root = rows_.get('root') if tree else None
    meas = list(p['measures']) if cdim is None else list(items)
    vm_ = (lambda mm: mm) if cdim is None else (lambda mm: vmeasure)   # the measure a column reads
    lab = p.get('labels') if isinstance(p.get('labels'), dict) else {}
    cmp_on = 'comparison' in m.f_by_role
    vv = '@' + m.f_by_role['version']['var']; cv = ('@' + m.f_by_role['comparison']['var']) if cmp_on else None
    nd = detail_count(m, rdim, rel, tree, root)
    fm, un = {}, {}
    for mm in meas:
        fm[mm], un[mm] = statement_format(table_format(m, vm_(mm), 'period', nd)); fmts.add(fm[mm])
    if cmp_on: fmts.add(PCT_FMT)
    blocks = [('version', vv)] + ([('comparison', cv), ('pct', None)] if cmp_on else [])
    names = m.prof.get('names') or {}
    hdim = m.mdim if cdim is None else cdim   # the dimension the column headers name
    mname = lambda mm: lab.get(mm) or ((names.get(hdim) or {}).get(mm) if has_attr(m, hdim, note=False) else None) or mm
    # widths (px): each measure column fits its header Name and its largest value; each block fits its version
    # header with the year; the label column takes the rest and must hold the longest row Name with its indent
    wcol = {mm: max(56, _tw(mname(mm) + ((' · ' + un[mm]) if un[mm] else '')) + 14,
                    _tw(_sample(mag_max(m, vm_(mm)), fm[mm], can_be_negative(m, vm_(mm)))) + 14) for mm in meas}   # the largest value (2026-11-23)
    vers = [v for v in (m.f_by_role['version'].get('list') or m.els[m.vdim])] + ([v for v in (m.f_by_role['comparison'].get('list') or [])] if cmp_on else [])
    vnames = (names.get(m.vdim) or {}) if has_attr(m, m.vdim, note=False) else {}
    vhead = max([_tw('%s 2026%s' % (vnames.get(v) or v, tag_sfx(m, v))) + 14 for v in vers] + [_tw('Var. %') + 14])
    bw = sum(wcol.values())
    if vhead > bw:   # a long version name: the block's columns share the extra width
        extra = vhead - bw
        for mm in meas: wcol[mm] += int(round(extra * wcol[mm] / float(bw))) + 1
    h = (m.prof.get('hierarchy') or {}).get(rdim) or {}
    rnames = (names.get(rdim) or {}) if has_attr(m, rdim, note=False) else {}
    def depth(e):
        d_, cur = 0, e
        while tree and cur != root and (h.get(cur) or {}).get('parents') and d_ < 12: cur = h[cur]['parents'][0]; d_ += 1
        return d_
    # a row Name needs its text (bold on a total row) + 6 px padding + 12 px per tree level (the renderer's measure)
    lab_need = max([_tw(rnames.get(e) or e, True) + 12 * depth(e) + 12 for e in rel if not str(e).startswith('~')] + [_tw(filter_label(rdim)) + 12])
    nblk = len(blocks)
    used = sum(wcol.values()) * nblk + ST_SPARE_PX
    if tree and freeze_for(m, rdim, root, 1, 56, 24, 2):   # the frame scrolls: leave the scrollbar room when it fits
        if card - SCROLL_PX - used >= lab_need: card -= SCROLL_PX
        else: scroll_note(m, p)
    lab_px = card - used
    if lab_px < lab_need and show:   # smart grid part B: the widest state (the CheckBox ticked) must fit - a frame never scrolls sideways
        raise SpecError('table "%s" does not fit in full numbers with its comparison shown (the "%s" CheckBox ticked - a Jedox frame '
                        'never scrolls sideways, so the table must fit in its widest state): %d column(s) x %d block(s) need %d px plus %d '
                        'px for the longest row Name, its card has %d. ASK THE USER: list fewer %s, give a long Name a short "labels" '
                        'text, use a wider layout, or drop "show" and the comparison' % (p.get('title'), (p.get('show') or {}).get('label'),
                        len(meas), nblk, used, lab_need, card, 'members' if cdim else 'measures'))
    if lab_px < lab_need and bad_data(m, meas if cdim is None else [vmeasure]):   # 3.0.0 (C20): one value far off the rest - the data first, the options kept
        raise SpecError('table "%s" does not fit in full numbers (%d px plus %d for the row Names, its card has %d) - check the data '
                        'first: %s (a load in cents, a duplicated load, a test value). ASK THE USER whether it is right; if it is: list '
                        'fewer measures, give a long measure Name a short "labels" text, or use a wider layout'
                        % (p.get('title'), used, lab_need, card, bad_data(m, meas)))
    if lab_px < lab_need:
        raise SpecError('table "%s" does not fit in full numbers: %d measure(s) x %d block(s) need %d px plus %d px for the longest '
                        'row Name, its card has %d. ASK THE USER (never build it cut, never scale it to K / M): list fewer measures, '
                        'give a long measure Name a short "labels" text, or use a wider layout'
                        % (p.get('title'), len(meas), nblk, used, lab_need, card))
    c0 = st_band(ds, m, None)
    K, L_, V0 = c0, c0 + 1, c0 + 2
    cols = []   # (column, block kind, measure)
    c = V0
    for bk, _ in blocks:
        for mm in meas: cols.append((c, bk, mm)); c += 1
    spare = c; KIND = spare + 1
    ds.widths[c0] = max(ds.widths.get(c0, 0), 2)
    ds.widths[L_] = max(ds.widths.get(L_, 0), round(lab_px / 7.0, 2))
    for cc, bk, mm in cols: ds.widths[cc] = max(ds.widths.get(cc, 0), round(wcol[mm] / 7.0, 2))
    ds.widths[spare] = max(ds.widths.get(spare, 0), round(ST_SPARE_PX / 7.0, 2))
    ds.hidden_cols.add(KIND); ds.widths[KIND] = max(ds.widths.get(KIND, 0), 4)
    nrows = 1 if tree else len(rel)
    r0 = ds.block(nrows + 6 + (1 if show else 0))
    kv, km, gr, hr = r0, r0 + 1, r0 + 2, r0 + 3          # key rows (version / measure per column, hidden), 2 header rows
    if show: hc, gr, hr = r0 + 2, r0 + 3, r0 + 4         # smart grid part B: one more hidden row - the HIDECOLUMN formulas
    first = hr + 1; last = first + nrows - 1
    ds.hidden_rows.update({kv, km})
    if show: ds.hidden_rows.add(hc)
    ds.row_ht[gr] = ST_HEAD_PT; ds.row_ht[hr] = ST_HEAD_PT
    ds.put(L_, hr, p.get('row_header') or filter_label(rdim), 'st_head')
    ver_of = {'version': vv, 'comparison': cv}
    for cc, bk, mm in cols:
        if bk in ver_of: ds.put(cc, kv, '=' + ver_of[bk], 'label')
        ds.put(cc, km, mm, 'label')
        if cdim is None: ds.put(cc, hr, measure_head(m, mm, '' if bk == 'pct' else un[mm], lab.get(mm)), 'st_head_r')   # a % column has no unit
        else:   # a member column: its Name (or the short label) and the measure's unit
            u_ = '' if bk == 'pct' else un[mm]
            base_ = '="%s"' % str(lab[mm]).replace('"', '""') if lab.get(mm) else caption(m, cdim, '"%s"' % str(mm).replace('"', '""'))
            ds.put(cc, hr, base_ + (('&" · %s"' % u_) if u_ else ''), 'st_head_r')
        if show and bk in ('comparison', 'pct'): ds.put(cc, hc, '=HIDECOLUMN(@%s=FALSE)' % show, 'label')   # the block hides when unticked
    for bi, (bk, vref) in enumerate(blocks):
        bcols = [cc for cc, b_, _ in cols if b_ == bk]
        txt = 'Var. %' if bk == 'pct' else caption(m, m.vdim, '%s$%d' % (col(bcols[0]), kv)) + (CMP_TAG if bk == 'comparison' else VER_TAG)
        ds.put(bcols[0], gr, txt, 'st_grp')   # left-aligned in the block's first column ...
        if len(bcols) > 1:   # ... and MERGED across the block's columns (C4:F4): Jedox cut it at its own cell edge ("Budget 202",
            ds.merges.append('%s%d:%s%d' % (col(bcols[0]), gr, col(bcols[-1]), gr))   # import 2026-11-30) - it does not run on
        if bk != 'pct':   # a bar in the scenario colour of the block's version under its header
            for sc in SCEN_BAR:
                ds.cf.append(('%s%d:%s%d' % (col(bcols[0]), gr, col(bcols[-1]), gr), 'ISNUMBER(SEARCH("%s",$%s$%d))' % (sc, col(bcols[0]), kv), 'st_bar_' + sc))
    kinds = row_kinds(m, rdim, rel, root, False if tree else None)
    colv = {(bk, mm): cc for cc, bk, mm in cols}
    for i in range(nrows):
        r = first + i
        ds.row_ht[r] = ST_ROW_PT
        if tree:
            ds.cells[(L_, r)] = ('', 'st_label'); el_ref = '$%s$%d' % (col(L_), r)
        else:
            e = rel[i]; ds.put(K, r, e, 'label')
            ds.put(L_, r, caption(m, rdim, '$%s%d' % (col(K), r)), 'st_label'); el_ref = '$%s%d' % (col(K), r)
        for cc, bk, mm in cols:
            if bk == 'pct':
                cV, cC = col(colv[('version', mm)]), col(colv[('comparison', mm)])
                ds.put(cc, r, '=IF(%s%d=0,"",(%s%d-%s%d)/ABS(%s%d))' % (cC, r, cV, r, cC, r, cC, r), 'st_pct:' + PCT_FMT)
                continue
            ov = {rdim: el_ref, m.mdim: '%s$%d' % (col(cc), km), m.vdim: '%s$%d' % (col(cc), kv)}
            if cdim is not None:   # members: the column's member, the ONE measure pinned
                ov = {rdim: el_ref, cdim: '%s$%d' % (col(cc), km), m.mdim: '"%s"' % str(vmeasure).replace('"', '""'), m.vdim: '%s$%d' % (col(cc), kv)}
            if bk == 'comparison' and CMP_T: ov[m.tdim] = CMP_T   # Actual and forecasts: the year before
            ds.put(cc, r, '=' + read(m, ov), 'st_num:' + fm[mm])
        if tree:
            ks = [k for k in (2, 1) if any(kinds[x] == k for x in rel)]
            kf = '=IF(%s="%s",%d,%s)' % (el_ref, root.replace('"', '""'), kinds[root], ''.join(
                'IF(OR(%s),%d,' % (','.join('%s="%s"' % (el_ref, x.replace('"', '""')) for x in rel if kinds[x] == k), k) for k in ks)
                + '0' + ')' * len(ks))
            ds.put(KIND, r, kf, 'label')
        else:
            ds.put(KIND, r, kinds[rel[i]], 'label')
    cK = col(KIND); lastc = col(cols[-1][0])
    for k in ST_KINDS:
        ds.cf.append(('%s%d:%s%d' % (col(L_), first, lastc, last), '$%s%d=%d' % (cK, first, k), 'st_k%d' % k))
    if cmp_on:   # Var. %: one rule per cell state, the measure's own sign (a cost is good going down)
        for mm in meas:
            cP, cV, cC = col(colv[('pct', mm)]), col(colv[('version', mm)]), col(colv[('comparison', mm)])
            sg = line_sign(m, p, m.mdim, vm_(mm), None)   # 12-16: the panel's "cost" flag counts (a cost model with +1 weights showed under-budget red)
            rng_v = '%s%d:%s%d' % (cP, first, cP, last)
            empty = 'AND($%s%d=0,$%s%d=0)' % (cV, first, cC, first)
            flat = 'ABS($%s%d-$%s%d)<=0.0005*ABS($%s%d)' % (cV, first, cC, first, cC, first)
            good = '($%s%d-$%s%d)*%d>0' % (cV, first, cC, first, sg); bad = '($%s%d-$%s%d)*%d<0' % (cV, first, cC, first, sg)
            for k in (0,) + ST_KINDS:
                kk = '$%s%d=%d' % (cK, first, k)
                if k: ds.cf.append((rng_v, 'AND(%s,%s)' % (kk, empty), 'st_k%d' % k))
                ds.cf.append((rng_v, 'AND(%s,NOT(%s),%s)' % (kk, empty, flat), 'st_k%d_neu' % k))
                ds.cf.append((rng_v, 'AND(%s,NOT(%s),NOT(%s),%s)' % (kk, empty, flat, good), 'st_k%d_pos' % k))
                ds.cf.append((rng_v, 'AND(%s,NOT(%s),NOT(%s),%s)' % (kk, empty, flat, bad), 'st_k%d_neg' % k))
    fr = 'frm_' + tag
    copy('frame', fr, sheet)
    if tree:
        hb = 'dr_' + tag
        copy('dynarange', hb, sheet)
        level = int(rows_.get('level', 99))
        post.append(('dynarange', hb, {'dim': rdim, 'root': rows_.get('_follow') or qs(root), 'root_el': root, 'alias': has_attr(m, rdim),
                                       'src': [L_, first, KIND, first], 'lctn': '=$%s$%d:$%s$%d' % (col(L_), first, cK, first),
                                       'level': level, 'reverse': 0, 'sheet': sheet}))
        rng = '=$%s$%d:$%s$%d' % (col(L_), gr, col(spare), first + 2)
        content, spare_px = 56 + 24 * shown_rows(m, rdim, root, level), 2 * 20
        bindings.append((tag, ('table (%d measures, DynaRange over %s)' % (len(meas), rdim)) if cdim is None else
                         ('table (%d members of %s, %s, DynaRange over %s)' % (len(meas), cdim, vmeasure, rdim)), '%s!%s' % (sheet, rng[1:])))
        fz = freeze_for(m, rdim, root, 1, 56, 24, 2)   # the frame range starts at the block row: block + measure header
    else:
        fz = None
        rng = '=$%s$%d:$%s$%d' % (col(L_), gr, col(spare), last + 1)
        content, spare_px = 56 + 24 * nrows, 20
        bindings.append((tag, ('table (%d measures)' % len(meas)) if cdim is None else ('table (%d members of %s, %s)' % (len(meas), cdim, vmeasure)),
                         '%s!%s' % (sheet, rng[1:])))
    post.append(('frame', fr, rng, sheet))
    ds.st_band_next = max(ds.st_band_next or 22, KIND + 2, 22)
    return framed(table_panel({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'frame', 'sheet': sheet, 'name': fr}, content, spare_px), fz)


def build_parameter(b, m, db, roots, inits, lists, sty, extra=None, views=None):
    """the Parameter sheet in the structure of the Jedox planning templates, replacing the base one:
      left   "Database, Cube, Language" (rngDB, rngCube, rngLanguage) and the "Initial values" of every filter (rngInit_<var>,
             set by the workbook open event); the dimension table (rng | Dimension | DimTranslation | Dimension Variable |
             Attribute Name - Dim1..n, the dimension's own Name from #_#_DIMENSION_, the element Name of the selection); one
             "Data Validation List" block per splash list (value | label | 0)
      right  "Year Calculation" (rngInitialPlanningYear, rngPrevYear, rngActualYear, rngPlanningYear; rngYearList)
    Navy section headers, bold names, a navy outline round each block. Returns {name: 'Parameter!$X$n[:$Y$m]'}."""
    cells, blocks, names = {}, [], {}
    def put(c, r, v, role): cells[(c, r)] = (v, role)
    def nm(n, c, r, c2=None, r2=None):
        names[n] = 'Parameter!$%s$%d' % (col(c), r) + ((':$%s$%d' % (col(c2), r2)) if c2 else '')
    r = 3
    put(2, r, 'Database, Cube, Language', 'p_head'); put(3, r, '', 'p_head')
    rows_ = [('rngDB', '="localhost/%s"' % db), ('rngCube', '="%s"' % m.cube),
             ('rngLanguage', '=IF(ISERROR(PALO.EINDEX(rngDB,"#_Language",USERLOCALE(),"")),"~",USERLOCALE())')]
    rows_ += [('rngInit_%s' % v, val) for v, val in inits]
    for i, (n_, v_) in enumerate(rows_):
        put(2, r + 1 + i, n_, 'p_name'); put(3, r + 1 + i, v_, 'p_val'); nm(n_, 3, r + 1 + i)
    blocks.append((2, r, 3, r + len(rows_))); r += len(rows_) + 2
    heads = ['rng', 'Dimension', 'DimTranslation', 'Dimension Variable', 'Attribute Name']
    for j, h in enumerate(heads): put(2 + j, r, h, 'p_th')
    for i, d in enumerate(m.dims):
        rr = r + 1 + i
        f = m.f_by_dim.get(d) or (m.f_by_role.get('time') if d == m.tdim else m.f_by_role.get('version') if d == m.vdim else None)
        sel = ('=@' + f['var']) if f else ('="%s"' % m.fixed[d] if d in m.fixed else '="%s"' % ((m.c.get('pov') or {}).get(d) or (m.prof.get('top') or {}).get(d) or ''))
        put(2, rr, 'Dim%d' % (i + 1), 'p_name'); put(3, rr, d, 'p_val')
        # a dimension / element without a Name in this language shows its own name, never a blank header
        dn = 'PALO.DATA(rngDB,"#_#_DIMENSION_","Name",C%d,rngLanguage)' % rr
        en = 'PALO.DATA(rngDB,"#_"&C%d,"Name",E%d,rngLanguage)' % (rr, rr)
        put(4, rr, '=IF(%s="",C%d,%s)' % (dn, rr, dn), 'p_val')   # #_#_DIMENSION_ is a system cube: its Name always exists
        put(5, rr, sel, 'p_val')
        # the element's Name only where the model has that attribute (else Jedox shows #VALUE!): else the element itself
        put(6, rr, ('=IF(C%d="","",IF(%s="",E%d,%s))' % (rr, en, rr, en)) if has_attr(m, d, note=False) else '=IF(C%d="","",E%d)' % (rr, rr), 'p_val')
        nm('Dim%d' % (i + 1), 4, rr); nm('Dim%dName' % (i + 1), 6, rr)
    blocks.append((2, r, 6, r + len(m.dims))); r += len(m.dims) + 2
    for lst_ in lists:
        lname, cmds = lst_[0], lst_[1]
        put(2, r, 'Data Validation List', 'p_th'); put(3, r, lname, 'p_th'); put(4, r, '', 'p_th')
        for i, (val, lab) in enumerate(cmds):
            put(2, r + 1 + i, val, 'p_val'); put(3, r + 1 + i, lab, 'p_val'); put(4, r + 1 + i, 0, 'p_val')
        nm(lname, 2, r + 1, 4, r + len(cmds))
        if len(lst_) > 2 and lst_[2].get('base'):   # 3.0.0 (E4 "copy_if_data"): the same block without its last (copy) row
            nm(lname + '_base', 2, r + 1, 4, r + lst_[2]['base'])
        blocks.append((2, r, 4, r + len(cmds))); r += len(cmds) + 2
    if views:   # 3.0.0 (E3): the views the View ComboBox lists (its source: rngViewList, one column)
        put(2, r, 'Views', 'p_th')
        for i, v_ in enumerate(views): put(2, r + 1 + i, '="%s"' % v_.replace('"', '""'), 'p_val')
        nm('rngViewList', 2, r + 1, 2, r + len(views))
        blocks.append((2, r, 2, r + len(views))); r += len(views) + 2
    # right: the year calculation (the Period / Year filter's roots and the planning year picker)
    put(8, 3, 'Year Calculation', 'p_head'); put(9, 3, '', 'p_head')
    yrows = [('rngInitialPlanningYear', '=YEAR(TODAY())')] + list(zip(('rngPrevYear', 'rngActualYear', 'rngPlanningYear'),
                                                                         ['="%s"' % y for y in (roots + roots[-1:] * 3)[:3]]))
    yrows += list(extra or [])        # rngCmpPeriod / rngCmpYearTag / rngVerYearTag / rngCmpPriorList: the comparison year rule
    for i, (n_, v_) in enumerate(yrows):
        put(8, 4 + i, n_, 'p_name'); put(9, 4 + i, v_, 'p_val'); nm(n_, 9, 4 + i)
    nm('rngYearList', 9, 5, 9, 4 + max(1, len(roots)))
    blocks.append((8, 3, 9, 3 + len(yrows)))
    # cells -> sheet XML (edges: a navy line where the cell sits on its block's outline)
    def edge(c, r_):
        for c1, r1, c2, r2 in blocks:
            if c1 <= c <= c2 and r1 <= r_ <= r2: return (c == c1) | (c == c2) << 1 | (r_ == r1) << 2 | (r_ == r2) << 3
        return 0
    rowsx = {}
    for (c, r_), (v, role) in sorted(cells.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        st_ = sty.get('%s:%d' % (role, edge(c, r_)), 0); ref = '%s%d' % (col(c), r_)
        if v == '': x = '<c r="%s" s="%d"/>' % (ref, st_)
        elif isinstance(v, (int, float)): x = '<c r="%s" s="%d"><v>%s</v></c>' % (ref, st_, v)
        else: x = '<c r="%s" s="%d"><f>%s</f></c>' % (ref, st_, esc(v[1:] if str(v).startswith('=') else '"%s"' % str(v).replace('"', '""')))
        rowsx.setdefault(r_, []).append(x)
    widths = {1: 2, 2: 26, 3: 30, 4: 22, 5: 22, 6: 24, 7: 3, 8: 24, 9: 20}
    colsx = ''.join('<col min="%d" max="%d" width="%s" customWidth="true"/>' % (c, c, w) for c, w in sorted(widths.items()))
    body = ''.join('<row r="%d">%s</row>' % (r_, ''.join(xs)) for r_, xs in sorted(rowsx.items()))
    b.f[b.sheets['Parameter'][0]] = ('<?xml version="1.0" encoding="UTF-8" standalone="no" ?><worksheet xmlns="http://schemas.openxmlformats.org/'
                                     'spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                                     '<sheetPr filterMode="false"><pageSetUpPr fitToPage="false"/></sheetPr><dimension ref="A1"/><sheetViews>'
                                     '<sheetView tabSelected="false" workbookViewId="0"/></sheetViews><sheetFormatPr defaultColWidth="9.140625" '
                                     'defaultRowHeight="15"/><cols>%s</cols><sheetData>%s</sheetData></worksheet>' % (colsx, body))
    wb = b.f['xl/workbook.xml']
    keep = re.sub(r'<definedName[^>]*\bname="(%s)"[^>]*>[^<]*</definedName>' % '|'.join(re.escape(n_) for n_ in names), '', wb)
    add = ''.join('<definedName name="%s">%s</definedName>' % (n_, ref) for n_, ref in names.items())
    b.f['xl/workbook.xml'] = keep.replace('</definedNames>', add + '</definedNames>', 1)
    return names


def add_dval(b, sheet, name, d_):
    """a list data validation (the format of the Jedox planning templates): a dval element (lctn, dsrc = the list name) and
    the per-cell attribute every target cell carries; the list is a workbook name (value | label | flag)."""
    if not d_['cells']: return
    emb = b.sheets[sheet][1]; x = b.f[emb]
    lctn = '=' + ','.join('$%s$%s' % re.match(r'([A-Z]+)(\d+)', c).groups() for c in d_['cells'])
    el = ('<worksheet_element><wse_properties><wse_property key="name"><vt_value><vt_string>%s</vt_string></vt_value></wse_property>'
          '<wse_property key="lctn?=f&amp;f:d&amp;f:f=7"><vt_value><vt_string>%s</vt_string></vt_value></wse_property>'
          '<wse_property key="type?ro"><vt_value><vt_string>dval</vt_string></vt_value></wse_property>'
          '<wse_property key="dsrc?=f:l"><vt_value><vt_string>=%s</vt_string></vt_value></wse_property></wse_properties></worksheet_element>'
          % (name, lctn, d_.get('src') or d_['name']))   # E4 "copy_if_data": src = IF(<Actual holds data>, list, list_base)
    x = x.replace('</worksheet_elements>', el + '</worksheet_elements>', 1) if '</worksheet_elements>' in x else x.replace('<worksheet_elements/>', '<worksheet_elements>%s</worksheet_elements>' % el, 1)
    val = json.dumps(['dval', {'type': 'list', 'style': {}, 'wselName': name, 'msgShow': True, 'msgTitle': '', 'msgText': '', 'errShow': False,
                               'errStyle': '', 'errTitle': '', 'errText': '', '_gendata': [[-1, '', 'FN']], 'formula1': '=' + (d_.get('src') or d_['name']),
                               'formulaEnabled': True, 'showalias': True, 'usealias': False, 'allowBlank': True}], separators=(',', ':'))
    attrs = ''
    for c in d_['cells']:
        cl, rw = re.match(r'([A-Z]+)(\d+)', c).groups()
        attrs += ('<cell_attribute col="%d" row="%d"><attributes><attribute name="&quot;dval&quot;" value="%s"/></attributes></cell_attribute>'
                  % (L.colnum(cl) - 1, int(rw) - 1, html.escape(val, quote=True)))
    if '</cell_attributes>' in x: x = x.replace('</cell_attributes>', attrs + '</cell_attributes>', 1)
    elif '<cell_attributes/>' in x: x = x.replace('<cell_attributes/>', '<cell_attributes>%s</cell_attributes>' % attrs, 1)
    else: x = x.replace('</extended_data>', '<cell_attributes>%s</cell_attributes></extended_data>' % attrs, 1)
    b.f[emb] = x


def bind_heatmap(b, nm, w, sheet='Chart'):
    """the native dcHeatmap (copied from OPEX_Forecast DChart2_Copy): rows are the series (GroupBy rows), the first row the
    column labels, the first column the row labels; the colour scale from the Design tokens (greige -> heat-mid ->
    heat-high), data labels in contrast colour, every category shown (the skeleton capped the x axis at 10)."""
    p = json.loads(b.get_prop(sheet, nm, 'props') or '{}')
    p.setdefault('SourceData', {}).setdefault('General', {}).update({'Source': w['source'], 'SourceType': 'range', 'GroupBy': 'rows',
                                                                     'SeriesLabels': 'auto', 'CategoryLabels': 'auto'})
    p['Legend'] = {'General': {'HasLegend': False}}
    p.setdefault('Title', {}).setdefault('General', {}).update({'Name': '=""', 'HasTitle': False})
    font = {'Type': 'Segoe UI', 'Size': 9, 'Color': '0x212B36', 'Weight': 'normal', 'Style': 'normal', 'TextDecoration': ''}
    num = {'DecimalPlaces': w.get('decimals', 0), 'HasSeparator': True, 'Type': 'number', 'Unit': w.get('unit', '')}
    ser = (p.get('Series') or [{}])[0]
    ser.setdefault('General', {}).update({'Property': 'dcHeatmap', 'Axis': 0, 'Border': 'none'})
    ser['Number'] = dict(num); ser['Font'] = dict(font); ser['Labels'] = {'HasLabels': True, 'Position': 1, 'Orientation': 0}
    p['Series'] = [ser]
    p.setdefault('Template', {})['Series'] = {'Labels': dict(ser['Labels']), 'Number': dict(num), 'Font': dict(font), 'General': {'Border': 'none'}}
    for ax in (p.get('Axes', {}).get('Horizontal') or []):
        ax.setdefault('General', {}).update({'MaximumScaleIsAuto': True, 'MaximumScale': None, 'MinimumScale': None})
    for ax in (p.get('Axes', {}).get('Horizontal') or []) + (p.get('Axes', {}).get('Vertical') or []):
        ax.setdefault('Font', {}).update({'Type': 'Segoe UI', 'Size': 9, 'Color': '#445862'})
    ca = p.setdefault('ColorAxis', {})
    ca.setdefault('General', {}).update({'ShowColorAxis': True, 'Position': 2,
                                         'Stops': [{'position': 0, 'color': '#F0EFE7'}, {'position': 0.6, 'color': '#D41C86'}, {'position': 1, 'color': '#5D3E98'}]})
    ca.setdefault('Font', {}).update({'Type': 'Segoe UI', 'Size': 9, 'Color': '0x445862'})
    for k in ('ChartArea', 'PlotArea'): p.setdefault(k, {}).setdefault('Fill', {})['BackColor'] = '0xFFFFFF'
    p.setdefault('ChartArea', {}).setdefault('Border', {})['Color'] = '0xFFFFFF'
    p.setdefault('ChartArea', {}).setdefault('SizePosition', {})['frm'] = '=TRUE'
    b.set_prop(sheet, nm, 'props', json.dumps(p, separators=(',', ':'), ensure_ascii=False))
    b.set_prop(sheet, nm, 'dsrc', w['source'])
    b.set_prop(sheet, nm, 'has_srs_lbls', 'true'); b.set_prop(sheet, nm, 'has_ctg_lbls', 'true'); b.set_prop(sheet, nm, 'plot_by', '1')
    b.set_prop(sheet, nm, 'diff_hc_conf', json.dumps({'plotOptions': {'series': {'dataLabels': {'style': {'color': 'contrast'}}}},
                                                       'series': [{'dataLabels': {'style': {'color': 'contrast', 'textOutline': 'none'}},
                                                                   'data': [None] * int(w.get('cells') or 1)}]}, separators=(',', ':')))


def bind_waterfall(b, nm, w, sheet='Chart'):
    """the native dcWaterfall (copied from Overview_Dashboard DChart1, proven in Jedox): its source, the point colours from
    the Design tokens (start / end / subtotal navy, an increase green and a decrease red - swapped for a cost), the
    subtotal indices, data labels in Segoe UI with the unit, no legend, no title, no y-axis labels or grid."""
    p = json.loads(b.get_prop(sheet, nm, 'props') or '{}')
    p.setdefault('SourceData', {}).setdefault('General', {}).update({'Source': w['source'], 'SourceType': 'range', 'GroupBy': 'auto',
                                                                     'SeriesLabels': 'auto', 'CategoryLabels': 'auto'})
    p['Legend'] = {'General': {'HasLegend': False}}
    p.setdefault('Title', {}).setdefault('General', {}).update({'Name': '=""', 'HasTitle': False})
    font = {'Type': 'Segoe UI', 'Size': 9, 'Color': '0x445862', 'Weight': 'normal', 'Style': 'normal', 'TextDecoration': ''}
    num = {'DecimalPlaces': w.get('decimals', 1), 'HasSeparator': True, 'Type': 'number', 'Unit': w.get('unit', '')}
    ser = (p.get('Series') or [{}])[0]
    ser.setdefault('General', {}).update({'Property': 'dcWaterfall', 'Name': '', 'Axis': 0, 'Border': 'none'})
    ser['Number'] = dict(num); ser['Font'] = dict(font); ser['Labels'] = {'HasLabels': True, 'Position': 0, 'Orientation': 0}
    p['Series'] = [ser]
    p.setdefault('Template', {})['Series'] = {'Labels': dict(ser['Labels']), 'Number': dict(num), 'Font': dict(font), 'General': {'Border': 'none'}}
    for ax in (p.get('Axes', {}).get('Horizontal') or []) + (p.get('Axes', {}).get('Vertical') or []):
        ax.setdefault('Font', {}).update({'Type': 'Segoe UI', 'Size': 9, 'Color': '#445862'})
    for ax in (p.get('Axes', {}).get('Vertical') or []):
        ax.setdefault('Number', {}).update({'Unit': w.get('unit', ''), 'DecimalPlaces': 0, 'HasSeparator': True, 'Type': 'number'})
        ax.setdefault('General', {})['HasGrid'] = False
    up, down = ('#DC2626', '#16A34A') if w.get('cost') else ('#16A34A', '#DC2626')
    p['Bar'] = {'General': {'StartBarColor': '#20355F', 'StartBarBorder': None, 'EndBarColor': '#20355F', 'EndBarBorder': None,
                            'PositiveColor': up, 'PositiveBorder': None, 'NegativeColor': down, 'NegativeBorder': None}}
    p['Subtotal'] = {'General': {'Indices': list(w.get('subtotals') or []), 'SubtotalColor': '#20355F', 'SubtotalBorder': None}}
    for k in ('ChartArea', 'PlotArea'): p.setdefault(k, {}).setdefault('Fill', {})['BackColor'] = '0xFFFFFF'
    p.setdefault('ChartArea', {}).setdefault('Border', {})['Color'] = '0xFFFFFF'
    sa = p.setdefault('ChartArea', {}).setdefault('SizePosition', {})
    sa['frm'] = '=TRUE'
    b.set_prop(sheet, nm, 'props', json.dumps(p, separators=(',', ':'), ensure_ascii=False))
    b.set_prop(sheet, nm, 'dsrc', w['source'])
    b.set_prop(sheet, nm, 'has_srs_lbls', 'false'); b.set_prop(sheet, nm, 'has_ctg_lbls', 'true'); b.set_prop(sheet, nm, 'plot_by', '2')
    b.set_prop(sheet, nm, 'diff_hc_conf', json.dumps({'chart': {'borderWidth': 0}, 'yAxis': [{'labels': {'enabled': False}, 'gridLineWidth': 0}]},
                                                      separators=(',', ':')))


def clean_chart(b, nm, cspec, sheet='Chart'):
    """no skeleton series / point names (AMER, ACME Germany GmbH ...), one entry per series, the point colours of a
    by-point chart (doughnut) written where Jedox reads them (Series.Points), white areas, legend and axis per type."""
    p = json.loads(b.get_prop(sheet, nm, 'props') or '{}')
    src = cspec['source']
    rows, cols = O._range_shape(src)
    n = max(1, (rows - 1) if rows <= cols else (cols - 1))
    npts = max(1, (cols - 1) if rows <= cols else (rows - 1))
    ser = p.get('Series') or [{}]
    tpl = json.loads(json.dumps(ser[0]))
    out = []
    colors = cspec.get('colors') or []
    kind = cspec.get('kind')
    for i in range(1 if cspec.get('color_by_point') else n):
        e = json.loads(json.dumps(ser[i] if i < len(ser) else tpl))
        e.setdefault('General', {})['Name'] = ''
        if colors and not cspec.get('color_by_point'): e['General']['Color'] = colors[i % len(colors)]
        if cspec.get('color_by_point'):
            e['Points'] = [{'General': {'Name': '', 'Color': colors[j % len(colors)]}} for j in range(npts)]
        else:
            e.pop('Points', None)
        lab = kind == 'doughnut' and not cspec.get('_dn_short')   # a doughnut shows its shares on the slices (not in a short card: import 12-04)
        e.setdefault('Labels', {})['HasLabels'] = lab
        e.setdefault('Number', {}).update({'Unit': '' if lab else cspec.get('unit', ''), 'DecimalPlaces': 0 if lab else cspec.get('decimals', 1)})
        if lab: e['Number']['Type'] = 'percentage'
        out.append(e)
    p['Series'] = out
    for k in ('ChartArea', 'PlotArea'): p.setdefault(k, {}).setdefault('Fill', {})['BackColor'] = '0xFFFFFF'
    if cspec.get('legend') and cspec['legend'] != 'none':
        p.setdefault('Legend', {}).setdefault('General', {}).update({'HasLegend': True, 'IncludeInLayout': True, 'Position': O.LEGEND_POS.get(cspec['legend'], -4107)})
    if kind == 'stacked100':
        for ax in (p.get('Axes', {}).get('Vertical') or []):
            ax.setdefault('Number', {}).update({'Unit': '', 'DecimalPlaces': 0, 'Type': 'number'})
    b.set_prop(sheet, nm, 'props', json.dumps(p, separators=(',', ':'), ensure_ascii=False))
    hc = json.loads(b.get_prop(sheet, nm, 'diff_hc_conf') or '{}')
    if cspec.get('legend') and cspec['legend'] != 'none': hc['legend'] = {'enabled': True}
    if isinstance(hc.get('chart'), dict) and hc['chart'].get('borderColor'): hc['chart']['borderColor'] = '#FFFFFF'   # a skeleton's border colour
    b.set_prop(sheet, nm, 'diff_hc_conf', json.dumps(hc, separators=(',', ':'), ensure_ascii=False))


# ------------------------------------------------------------------ compile
def part_measures(x):
    """the measures (or measure-dimension elements) a KPI / panel shows - to find the cube that holds them."""
    if x.get('type') in G1_TYPES: return PN().g1_part_measures(x)   # 3.0.0 chart round 1 (opt-in)
    out = [x.get('measure')] + list(x.get('measures') or [])
    r_ = x.get('rows') if isinstance(x.get('rows'), dict) else {}
    xx = x.get('x') if isinstance(x.get('x'), dict) else {}
    roots_ = [b_.get('root') for b_ in r_['blocks'] if isinstance(b_, dict)] if isinstance(r_.get('blocks'), list) and not r_.get('_blocks') else None
    return [e for e in out if e], [(r_.get('dim'), roots_ if roots_ else [r_['root']] if r_.get('root') else list(r_.get('elements') or [])),
                                   (xx.get('dim'), list(xx.get('elements') or []))]


def panel_cube(p):
    """the cube a panel reads with the report's filters: its "cube" - a Planner's "cube" is the cube it WRITES (no time
    dimension), the Planner itself sits with the report's own cube (3.0.0, opt-in)."""
    return None if p.get('type') == 'planner' else p.get('cube')


def split_cubes(spec, prof):
    """MULTI-CUBE reports (user 2026-11-23, tested in Jedox): every KPI and panel reads ONE cube - its own "cube", else the
    cube of the profile that holds its measures (the report's "cube" first; a measure held by several other cubes and by
    not the report's own is a question to the user), else the report's cube. The filters are shared by dimension NAME:
    each cube must have the time and version dimensions of the report's cube; a dimension filter a cube lacks leaves that
    cube at its top - unless the cube holds a look-alike dimension (most of the same elements under another name): then
    ASK. -> (cubes in order, errors, info lines). Any number of cubes; nothing is ever dropped."""
    cubes = prof.get('cubes') or {}
    main = spec.get('cube'); errs, info = [], []
    if main not in cubes: return [main], errs, info
    def holds(c, x):
        cc = cubes[c]; dims = set(cc.get('dims') or [])
        ms, axes = part_measures(x)
        if any(m_ not in (cc.get('offer') or []) for m_ in ms): return False
        for d, els in axes:
            if not d: continue
            if d not in dims: return False
            if d == (cc.get('roles') or {}).get('measure') and any(e not in (prof.get('elements') or {}).get(d, []) and
                                                                   e not in (cc.get('offer') or []) for e in els): return False
        return True
    parts = [('KPI %d (%s)' % (i + 1, k.get('title')), k) for i, k in enumerate(spec.get('kpis') or [])] + \
            [('row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title')), p) for ri, r in enumerate(spec.get('rows') or [])
             for pi, p in enumerate(r.get('panels') or []) if not (isinstance(p, dict) and p.get('type') == 'planner')]   # a Planner writes its own cube (wss_panels)
    for what, x in parts:
        c = x.get('cube')
        if c:
            if c not in cubes: errs.append('%s: "cube": "%s" is not in the model profile (cubes: %s)' % (what, c, ', '.join(cubes)))
            continue
        if not part_measures(x)[0] and not any(d for d, _ in part_measures(x)[1]) or holds(main, x): continue
        cand = [c_ for c_ in cubes if c_ != main and holds(c_, x)]
        if len(cand) == 1:
            x['cube'] = cand[0]; info.append('%s reads cube %s (it holds %s)' % (what, cand[0], ', '.join(part_measures(x)[0]) or 'its rows'))
        elif len(cand) > 1:
            errs.append('%s: its measures are in several cubes (%s) and not in %s - ASK THE USER which cube it reads ("cube": ...)'
                        % (what, ', '.join(cand), main))
    used = [main] + [c for c in dict.fromkeys(x.get('cube') for _, x in parts) if c and c != main and c in cubes]
    rm = (cubes[main].get('roles') or {})
    for c in used[1:]:
        cc = cubes[c]; dims = set(cc.get('dims') or [])
        for role in ('time', 'version'):
            if rm.get(role) and rm.get(role) not in dims:
                errs.append('cube %s has no %s dimension "%s" (the %s filter of %s) - ASK THE USER how its %s matches' % (c, role, rm[role], role, main, role))
        for f in spec.get('filters') or []:
            d = f.get('dim')
            if not d or f.get('role') or d in dims: continue
            fe = set((prof.get('elements') or {}).get(d) or [])
            alike = [o for o in dims if fe and len(fe & set((prof.get('elements') or {}).get(o) or [])) >= 0.5 * len(fe)]
            if alike:
                errs.append('cube %s has no "%s" but "%s" holds most of the same elements - one dimension under two names? ASK THE USER '
                            '(the filter is shared by dimension name only)' % (c, d, alike[0]))
            else: info.append('cube %s has no %s: its parts read it at their top, the %s filter does not change them' % (c, d, d))
    return used, errs, info


def comparison_default_check(m, spec, given):
    """Round A item 3: the Comparison filter's own "default" ({"role": "comparison", "default": "Forecast 3+9"}, the version
    the report opens on) - only when the spec names one; the compiler's own choice is checked as before. ERROR when it is
    not in the filter's list, holds no data for any measure the report shows, or none in the year the opening selection
    compares at (Actual and forecasts: the year before) - the cards and series would open empty."""
    cf = m.f_by_role.get('comparison') or {}
    v = str(given)
    if v in (m.c.get('empty_versions') or []): return []   # said already ("opens on ..., which has no data")
    lst = [str(x) for x in cf.get('list') or []]
    if lst and v not in lst:
        return ['filter %s: "default" "%s" is not in its list (%s) - the ComboBox would open on a version it does not offer'
                % (cf.get('var'), v, ', '.join(lst))]
    vwd = m.c.get('versions_with_data') or {}
    main = spec.get('cube')
    shown = [k.get('measure') for k in spec.get('kpis') or [] if (k.get('cube') or main) == main] + \
            [p.get('measure') for r_ in spec.get('rows') or [] for p in r_.get('panels') or [] if p.get('measure') and (panel_cube(p) or main) == main]
    shown = [x for x in dict.fromkeys(shown) if x in vwd]
    if shown and not any(v in (vwd.get(x) or []) for x in shown):
        ok_ = [x for x in lst if any(x in (vwd.get(y) or []) for y in shown)]
        return ['filter %s: "default" "%s" holds no data for %s (model profile) - the comparison would open empty; open on %s'
                % (cf.get('var'), v, ', '.join(shown), ' or '.join(ok_) or 'a version with data')]
    ywd = m.c.get('years_with_data') or {}
    tdef = (m.f_by_role.get('time') or {}).get('default')
    if ywd.get(v) and tdef is not None and m.pat:
        yr = (T.parse(m.pat, str(tdef)) or (None, None))[1]
        ov_ = cf.get('prior_year') if isinstance(cf.get('prior_year'), list) else None
        prior_ = T.reads_prior_year(v, m.prof, m.vdim, ov_) or (v in (getattr(m, 'actual_els', None) or []) and (ov_ is None or v in ov_))
        yc = T.make(m.pat, 'year', yr - 1 if prior_ else yr) if yr else None
        if yc and yc not in ywd[v]:
            return ['filter %s: "default" "%s" holds no data in %s - the year the report compares it at (it opens on %s%s) - it holds %s; '
                    'pick another comparison or open the time filter on another year' % (cf.get('var'), v, yc, tdef,
                    ', %s reads the year before' % v if prior_ else '', ', '.join(ywd[v]))]
    return []


def compile_report(spec, prof, out, check_only=False):
    # 2026-12-16 (user rule, repeated): a read-only TREE table never opens fully expanded - without its own "level" it opens
    # at the root and its first level below (the groups), the lines collapsed under them; the spec's "level" still wins
    for r_ in spec.get('rows') or []:
        for p_ in (r_.get('panels') or []) if isinstance(r_, dict) else []:
            rw_ = p_.get('rows') if isinstance(p_, dict) and p_.get('type') == 'table' else None
            if isinstance(rw_, dict) and rw_.get('root') and 'level' not in rw_ and 'nest' not in rw_ and not p_.get('collapsed'):
                rw_['level'] = 2
    if isinstance(spec.get('brief'), dict) and 'visual_kit' in spec['brief']: KT().apply(spec, prof)   # 3.0.0 visual kit (opt-in, FIRST: it adds the light keys the modules below read)
    MOCK.clear(); EXTRA_DXFS.clear(); NX_USED[0] = nx_used(spec)
    tk_err_ = TK().collapsed_expand(spec) if any(isinstance(p_, dict) and 'collapsed' in p_ for r_ in spec.get('rows') or []
                                                 if isinstance(r_, dict) for p_ in r_.get('panels') or []) else []   # Round G+J (opt-in)
    if any(isinstance(p_, dict) and p_.get('type') == 'kpi_stack' for r_ in spec.get('rows') or [] if isinstance(r_, dict)
           for p_ in r_.get('panels') or []) or any(k_ in spec for k_ in ('subtitle', 'refresh', 'kpi_chain')) or \
       any(isinstance(r_, dict) and ('heading' in r_ or 'subtitle' in r_ or any(isinstance(p_, dict) and 'hint' in p_
           for p_ in r_.get('panels') or [])) for r_ in spec.get('rows') or []):
        FZ().finalise_expand(spec)   # finalise (opt-in): the kpi_stack cards join spec["kpis"]; the opt-in keys are checked
    scr_ = scr_used(spec)
    if scr_: SJ().expand(spec)   # Round J (opt-in): the new layouts, guide, steps and macro keys checked; step titles numbered
    cf_given_ = next((f.get('default') for f in spec.get('filters') or [] if isinstance(f, dict) and f.get('role') == 'comparison'
                      and f.get('default') is not None), None)   # Round A item 3: the spec's own choice (read before resolve() fills one in)
    for row in spec.get('rows') or []:   # D29: a widget's card width from the WHOLE row (a multi-cube part keeps some panels)
        cw_ = L.layouts(spec.get('width') or L.ROW_W).get(row.get('layout')) if (spec.get('width') or L.ROW_W) in L.GRID_WIDTHS else None
        for pi, p in enumerate(row.get('panels') or []):
            if cw_ and isinstance(p, dict) and (p.get('type') in D29_TYPES + G1_TYPES or 'short_labels' in p) and pi < len(cw_): p['_card_w'] = cw_[pi]
    cubes_, cerr, cinfo = split_cubes(spec, prof)
    main = spec['cube']
    if len(cubes_) == 1 and not cerr:
        models = {main: resolve(spec, prof)}
    else:   # one resolved model per cube - each part checked against its own cube; the filters are the report's
        import copy as _cp
        def part_spec(c):
            s2 = dict(spec); s2['cube'] = c; s2['_part'] = True; s2['_main'] = main
            if c != main: s2['filters'] = _cp.deepcopy(spec.get('filters') or [])
            if c != main and any(f_.get('dim') and not f_.get('role') and f_['dim'] not in (((prof.get('cubes') or {}).get(c) or {}).get('dims') or [])
                                 for f_ in s2['filters'] if isinstance(f_, dict)):   # Round G+J: a filter this cube lacks reads it at its top
                s2['filters'] = [f_ for f_ in s2['filters'] if not (isinstance(f_, dict) and f_.get('dim') and not f_.get('role')
                                 and f_['dim'] not in (((prof.get('cubes') or {}).get(c) or {}).get('dims') or []))]   # (split_cubes says so)
            s2['kpis'] = [k for k in spec.get('kpis') or [] if (k.get('cube') or main) == c]
            s2['rows'] = [dict(r, panels=[p for p in r.get('panels') or [] if (panel_cube(p) or main) == c]) for r in spec.get('rows') or []]
            s2['rows'] = [r for r in s2['rows'] if r['panels']]
            return s2
        # a cube without the report's time / version dimension is already a question in cerr (split_cubes): not resolved
        lacks = lambda c: c != main and any(not ((prof.get('cubes') or {}).get(c, {}).get('roles') or {}).get(k) for k in ('time', 'version'))
        models = {c: resolve(part_spec(c), prof) for c in cubes_ if not lacks(c)}
        for c in cubes_:
            if lacks(c) and not any(('cube %s has no' % c) in e for e in cerr):
                cerr.append('cube %s has no time or no version dimension (model profile) - ASK THE USER how it matches the report\'s filters' % c)
        if 'views' in spec or any('view' in r_ for r_ in spec.get('rows') or []):   # E3: the views on the WHOLE report
            mm_ = models.get(main)
            if mm_ is not None:
                n0_ = len(mm_.err); PN().views_check(mm_, dict(spec, _part=False), mm_.f_by_role, mm_.f_by_dim)
                cerr.extend(mm_.err[n0_:]); del mm_.err[n0_:]
        b_ = spec.get('brief') if isinstance(spec.get('brief'), dict) else None
        mm_ = models.get(main)
        import wss_design as DZ_
        if b_ is not None and mm_ is not None and DZ_.recorded(b_):   # Round H: the design check on the WHOLE report
            n0_ = len(mm_.err)
            DZ_.check(mm_, spec, b_)
            import wss_chart_choice as CC_
            CC_.best_fit(mm_, spec, b_, [q for q in b_.get('questions') or [] if isinstance(q, dict) and isinstance(q.get('id'), str)])
            cerr.extend(mm_.err[n0_:]); del mm_.err[n0_:]
        for ri, row in enumerate(spec.get('rows') or []):   # the layout and the questions, on the WHOLE report
            if row.get('layout') in LAYOUT_N and len(row.get('panels') or []) != LAYOUT_N[row['layout']]:
                cerr.append('row %d: layout %s needs %d panel(s)' % (ri + 1, row['layout'], LAYOUT_N[row['layout']]))
        qs_ = ((spec.get('brief') or {}).get('questions') or []) if isinstance(spec.get('brief'), dict) else []
        used_q = set()
        for x in list(spec.get('kpis') or []) + [p for r in spec.get('rows') or [] for p in r.get('panels') or []]:
            used_q.update(x.get('q') if isinstance(x.get('q'), list) else [x.get('q')])
        for q in qs_:
            if isinstance(q, dict) and q.get('id') not in used_q:
                cerr.append('brief: question %s ("%s") is answered by nothing on the screen - add the component, or drop the question'
                            % (q.get('id'), str(q.get('text') or '')[:60]))
    m = models[main]
    errs = cerr + [e for c in cubes_ if c in models for e in models[c].err]
    if cf_given_ is not None and 'comparison' in m.f_by_role and not errs: errs += comparison_default_check(m, spec, cf_given_)
    th_, terr_ = theme_for(spec)   # 3.0.0 customer theme (opt-in): only when report.json names one - else nothing is loaded
    errs += terr_ + tk_err_
    if errs:
        for e in dict.fromkeys(errs): print('ERROR spec: ' + e)
        print('COMPILE: FAIL - %d spec error(s), nothing was built' % len(errs)); return 1
    for line_ in cinfo: print('  INFO cubes: ' + line_)
    if check_only:
        print('COMPILE: spec OK (check only)'); return 0
    lib = json.load(open(LIB, encoding='utf8'))
    if NX_USED[0]: lib.update(NX().LIB)   # Round G+J (opt-in): the reference reports' native chart elements (assets/components/native)
    if any(isinstance(p_, dict) and ('show' in p_ or (p_.get('columns') == 'monthly' and ('version_view' in p_ or p_.get('compact'))))
           for r_ in spec.get('rows') or [] for p_ in r_.get('panels') or []):
        lib.update(BS().CHECKBOX_LIB)   # smart grid part B (opt-in): the Bottom-Up Revenue Plan's CheckBox1
    db = spec['database']; canvas = 'Dashboard'
    m.year_cubes = {c_: models[c_].c for c_ in cubes_}   # M3: the part-year ranges from the cubes the report uses (when they agree)
    m.cmp = cmp_rows(m)              # the comparison period on the Parameter sheet (Actual and forecasts: the year before)
    for c_ in cubes_:
        if c_ != main: models[c_].cmp, models[c_].part_tags = m.cmp, m.part_tags   # one comparison period for every cube (the same time / version filters)
    cmp_names = dict(m.cmp)
    CMP_T = 'rngCmpPeriod' if 'rngCmpPeriod' in cmp_names else None
    CMP_TAG = '&rngCmpYearTag' if 'rngCmpYearTag' in cmp_names else ''     # " 2025" after the comparison - always a year
    VER_TAG = '&rngVerYearTag' if 'rngVerYearTag' in cmp_names else ''     # " 2026" after the version
    # M2 (review 2026-11-23): a KPI card's comparison caption keeps the PLAIN year tag - "vs 154.9M Actual 2026 (Jan–Jun)" needs
    # 231 px of a 240 px card's 208; the part-year range stays in table headers and chart legends (sized for it). A second
    # name on the Parameter sheet (rngKpiYearTag, the pre-B6 formula), only when the tag carries a range
    KPI_TAG, kpi_part = CMP_TAG or VER_TAG, []
    kn_ = 'rngCmpYearTag' if CMP_TAG else 'rngVerYearTag' if VER_TAG else None
    plain_ = (getattr(m, 'plain_tags', None) or {}).get(kn_) if kn_ else None
    if spec.get('kpis') and plain_ and plain_ != cmp_names.get(kn_):
        m.cmp.append(('rngKpiYearTag', plain_)); cmp_names = dict(m.cmp); KPI_TAG = '&rngKpiYearTag'
        kpi_part = sorted(part_years(m).items())
    pp_ = {}   # Round G+J: % KPI cards show the change in percentage points (wss_tk) - a report without one is unchanged
    if any(isinstance(k_, dict) and k_.get('measure') and (k_.get('cube') or main) in models and
           number_format(models[k_.get('cube') or main], [k_['measure']]) == '0.0%' for k_ in spec.get('kpis') or []):
        pp_, pp_rows_ = TK().pp_rows(m, models, spec, main)
        m.cmp.extend(pp_rows_); cmp_names = dict(m.cmp)
    kcn_, kcn_info = kpi_cmp_names(m, spec, KPI_TAG)   # Round A item 2: a comparison version too long for its card's one line
    kcp_ = None
    if pp_:   # Round G+J: the % cards' line is longer (" · +2.0 pp") - their own short names, the other cards keep theirs
        kcp_sy = []   # import 2026-12-07: versions whose pp line needs the short year (" ’26")
        kcp_, kcp_info = kpi_cmp_names(m, spec, KPI_TAG, pp=True, short_year=kcp_sy)
        if kcp_ and kcp_ != kcn_: m.cmp.append(('rngKpiCmpNamePP', kcp_)); cmp_names = dict(m.cmp)
        elif not kcp_ and kcn_: kcp_ = kcn_
        for line_ in kcp_info:
            if line_ not in kcn_info: print('  INFO % KPI cards: ' + line_)
    kcp_sy_tag = None
    if pp_ and kcp_sy and KPI_TAG:   # import 2026-12-07: the short year " ’26" on the % cards' line, only for the versions that need it
        tn_ = KPI_TAG[1:]
        sy_f = '=IF(%s="",""," \u2019"&RIGHT(%s,2))' % (tn_, tn_)
        cf_ = m.f_by_role.get('comparison')
        if cf_ and len(kcp_sy) < len(cf_.get('list') or [None, None]):
            c_ = ['@%s="%s"' % (cf_['var'], v.replace('"', '""')) for v in kcp_sy]
            sy_f = '=IF(%s,IF(%s="",""," \u2019"&RIGHT(%s,2)),%s)' % (c_[0] if len(c_) == 1 else 'OR(%s)' % ','.join(c_), tn_, tn_, tn_)
        m.cmp.append(('rngKpiYearTagS', sy_f)); cmp_names = dict(m.cmp); kcp_sy_tag = '&rngKpiYearTagS'
    if kcn_: m.cmp.append(('rngKpiCmpName', kcn_)); cmp_names = dict(m.cmp)
    for line_ in kcn_info: print('  INFO ' + line_)
    tmp = tempfile.mkdtemp()
    ds = DataSheet()   # the CHART sheet: the native charts, their sources and anchors - never a table or a DynaRange; built
                       # as "Data" and renamed "Chart" at the end (a report without charts drops it)
    tsheets = []       # [(sheet, DataSheet)]: every table and planning grid ALONE on its own sheet "Table<n>" (import
                       # 2026-11-21: a tree table on the charts' sheet stretched both charts when the user expanded it -
                       # a DynaRange inserts whole sheet rows)
    CHART_SHEET = 'Chart'   # the base's "Data" sheet, renamed before anything is written into the workbook
    def table_sheet():
        nm_ = 'Table%d' % (len(tsheets) + 1); t_ = DataSheet(); tsheets.append((nm_, t_)); return nm_, t_
    comps, ops_copy, post, layout = [], [], [], {'header': {}, 'filters': [], 'kpis': [], 'rows': []}
    if spec.get('width'): layout['width'] = spec['width']   # the row width reaches the grid layout too (it sized the cards, never the canvas)
    widget_ops = []   # --add-widget / --set-cells of the certified chart widgets (step 2)
    def copy(kind, new, sheet):
        src = lib[kind]
        ops_copy.extend(['--copy-element', os.path.join(SKEL, src['src']), src['name'], new, sheet])
    # header
    copy('title', 'lblTitle', canvas); post.append(('text', canvas, 'lblTitle', spec.get('title') or 'Report'))
    layout['header']['title'] = {'name': 'lblTitle', 'text': spec.get('title') or 'Report'}
    # 3.0.0 (A20, user 2026-11-26): the breadcrumb under the title shows what the filters select - the Names of every
    # ComboBox's element in the filter order, joined " | " (Global standard "POV breadcrumb", the Bottom-Up skeleton's
    # =rngReportTitle); the spec's "crumb" text is no longer shown (every compiled report has a period and a version filter)
    pov_ = report_title(m)
    if pov_:
        copy('crumb', 'lblCrumb', canvas); post.append(('text', canvas, 'lblCrumb', '=rngReportTitle'))
        layout['header']['crumb'] = {'name': 'lblCrumb', 'text': pov_[1], 'fill': True}
        m.cmp.append(('rngReportTitle', pov_[0]))
    elif spec.get('crumb'):
        copy('crumb', 'lblCrumb', canvas); post.append(('text', canvas, 'lblCrumb', spec['crumb']))
        layout['header']['crumb'] = {'name': 'lblCrumb', 'text': spec['crumb']}
    fin_ = FZ().story_header(spec, m, copy, post, layout, canvas, VER_TAG, CMP_TAG) if (spec.get('subtitle') or spec.get('refresh')) else None   # finalise (opt-in)
    # navigation buttons (pink, top-right of the header, the target report's plain name, no icon, at most three)
    for i, nv in enumerate(spec.get('nav') or []):
        nm = 'btnNav%d' % (i + 1)
        copy('button_nav', nm, canvas); post.append(('nav', nv, nm))
        layout['header'].setdefault('buttons', []).append([nm, nv.get('text')])
    # filters, in the spec's own order (B1, 2026-12-07; before: time, version, comparison, the rest)
    order = filter_order(m)   # B1 (2026-12-07): the spec's own order - Version before Month when the spec says so
    for f in order:
        nm = 'cmb_' + f['var']
        copy('combobox', nm, canvas)
        post.append(('filter', f, nm))
        layout['filters'].append(dict({'name': nm, 'text': f.get('label') or f['dim']}, **({'visible': f['visible']} if f.get('visible') else {})))
        if f.get('visible'):   # Round A (Prakash): what a hidden ComboBox still does - said once, for the brief
            print('  INFO filter: %s is shown only while %s - while hidden its selection (opening on %s) still filters every read '
                  'that uses @%s' % (nm, f['visible'].lstrip('='), f.get('default') or f.get('root'), f['var']))
    if spec.get('views'):   # 3.0.0 (E3, opt-in): the View ComboBox, last in the filter bar
        nm = 'cmb_' + spec['views']['var']
        copy('combobox', nm, canvas); post.append(('views', spec['views'], nm))
        layout['filters'].append({'name': nm, 'text': spec['views']['label']})
    grid_years = []   # 3.0.0 (D27, opt-in): a planning grid's own Year ComboBox, last in the filter bar (one per variable)
    for p_ in [p_ for r_ in spec.get('rows') or [] for p_ in r_.get('panels') or [] if isinstance(p_, dict) and p_.get('_year_picker')]:
        yp_ = p_['_year_picker']
        if any(g_['var'] == yp_['var'] for g_ in grid_years): continue
        grid_years.append(yp_); nm = 'cmb_' + yp_['var']
        copy('combobox', nm, canvas); post.append(('grid_year', yp_, nm))
        layout['filters'].append({'name': nm, 'text': yp_['label']})
    combo_fit(m, spec, order, layout)   # B1 (2026-12-07): a ComboBox as wide as the longest Name it can show, within the row's room
    # KPI cards
    kpi_names = []   # finalise: every KPI card's element name, in the order of spec["kpis"] (a kpi_stack's cards included)
    for i, k in enumerate(spec.get('kpis') or []):
        nm = 'kpi%d' % (i + 1); copy('kpi', nm, canvas); post.append(('kpi', k, nm)); kpi_names.append(nm)
        if k.get('_stack'): continue   # finalise (opt-in): a card of a kpi_stack panel - placed in its row, not in the KPI row
        layout['kpis'].append({'name': nm, 'text': k.get('title')})
    if spec.get('kpi_chain') and layout['kpis']: FZ().kpi_chain_build(spec, layout, copy, post, canvas)   # finalise (opt-in)
    # rows
    fmts = set()
    bindings, warns = [], []
    for ri, row in enumerate(spec.get('rows') or []):
        lrow = {'layout': row['layout'], 'panels': []}
        if spec.get('views') and row.get('view') is not None: lrow['visible'] = PN().view_formula(spec['views'], row['view'])   # E3
        if row.get('heading'): FZ().story_row(m, row, ri, lrow, copy, post, canvas, VER_TAG, CMP_TAG)   # finalise (opt-in)
        for pi, p in enumerate(row['panels']):
            m = models[panel_cube(p) or main]   # multi-cube: the panel's own cube (its dimension order, measures, profile)
            tag = 'r%dp%d' % (ri + 1, pi + 1)
            lbl = 'lbl_' + tag
            copy('panel_title', lbl, canvas); post.append(('text', canvas, lbl, (grid_title(p) if p.get('type') == 'input' else p.get('title')) or ''))   # Round E: a grid's pins
            post.append(('title_style', canvas, lbl))
            if p['type'] == 'kpi_stack':   # finalise (opt-in): 2-3 native KPI cards stacked in one card
                lrow['panels'].append({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'kpi-stack',
                                       'kpis': [kpi_names[i_] for i_ in p['_kpi_idx']]})
                continue
            # every block: a KEY row / KEY column (element names the reads use) OUTSIDE what is shown, and display labels
            # inside it - short month names, element Name attributes - so a chart axis or a table shows text, not keys
            if p['type'] == 'input':
                card = L.layouts(spec.get('width') or L.ROW_W)[row['layout']][pi] - 16   # the frame inside its card (8 px padding)
                tn, tds = table_sheet()
                m._grid_fixed = dict(p.get('fixed') or {}, **({m.vdim: p['version']} if p.get('version') else {}))   # D26a / D26b: only while this grid is built
                try:
                    if p.get('_plan'):   # 2026-12-07 (opt-in): planning across time - the time-axis / monthly table, its cells open by lock
                        pp_ = dict(p, title=grid_title(p))
                        PG().info(m, p, p['columns'])
                        if p['columns'] == 'monthly':
                            lrow['panels'].append(BS().monthly_build(m, pp_, tag, lbl, tds, fmts, copy, post, bindings, card, tn, spec, canvas))
                        else:
                            lrow['panels'].append(st_table(m, pp_, tag, lbl, tds, fmts, copy, post, bindings, CMP_T, CMP_TAG, card, spec, sheet=tn, VER_TAG=VER_TAG))
                        if MOCKUP_RUN[0]:
                            try: MOCK[lbl] = mock_table(m, pp_)
                            except Exception: pass
                    else: lrow['panels'].append(input_block(m, dict(p, _card=card), tag, lbl, tds, fmts, copy, post, bindings, sheet=tn))
                finally: m._grid_fixed = {}
                if p.get('paging'): EN().pager_build(m, p, ri, pi, lrow['panels'][-1], copy, post, canvas, models[main])   # Round G+J (opt-in)
                continue
            if p['type'] == 'attributes':   # Round D (D2, opt-in): an attribute editing screen (wss_panels)
                card = L.layouts(spec.get('width') or L.ROW_W)[row['layout']][pi] - 16
                tn, tds = table_sheet()
                lrow['panels'].append(PN().attr_block(m, p, tag, lbl, tds, fmts, copy, post, bindings, card, tn))
                continue
            if p['type'] == 'table':
                card = L.layouts(spec.get('width') or L.ROW_W)[row['layout']][pi] - 16   # the frame inside its card (8 px padding)
                tn, tds = table_sheet()
                if p.get('columns') == 'monthly':   # worker D (opt-in): the monthly balance sheet (wss_bs.monthly_build)
                    lrow['panels'].append(BS().monthly_build(m, p, tag, lbl, tds, fmts, copy, post, bindings, card, tn, spec, canvas))
                elif p.get('columns') == 'measures' and 'show' not in p:
                    lrow['panels'].append(st_measures(m, p, tag, lbl, tds, fmts, copy, post, bindings, CMP_T, CMP_TAG, VER_TAG, card, tn))
                elif p.get('columns') in ('measures', 'members'):   # smart grid part B (opt-in): members as columns, the show CheckBox
                    kw_ = BS().members_kw(m, p) if p.get('columns') == 'members' else {}
                    if 'show' in p: kw_['show'] = BS().show_var(p, tag)
                    lrow['panels'].append(st_measures(m, p, tag, lbl, tds, fmts, copy, post, bindings, CMP_T, CMP_TAG, VER_TAG, card, tn, **kw_))
                    if 'show' in p: BS().show_build(m, p, tag, lrow['panels'][-1], copy, post, canvas, spec)
                else:
                    lrow['panels'].append(st_table(m, p, tag, lbl, tds, fmts, copy, post, bindings, CMP_T, CMP_TAG, card, spec, sheet=tn, VER_TAG=VER_TAG))
                    if p.get('heat'): NX().chips_build(m, p, lrow['panels'][-1], ri, pi, copy, post, canvas, card)   # Round G+J: the legend chips
                if MOCKUP_RUN[0]:   # Round A item 13: the mockup draws the header and scenario bars the build shows
                    try: MOCK[lbl] = mock_table(m, p)
                    except Exception: pass
            elif p['type'] in ('trend', 'tabs'):
                # the certified DB-fed chart widget (assets/widgets/jx-chart-widget.html) alone on its own hidden sheet, its feed
                # (tag | value) from row 25: every value a read that follows the filters; the comparison per the year rule
                views = p['_views']; mm = p['measure'].replace('"', '""')
                wsheet = 'W_' + tag; wname = 'wgt_' + tag
                fmt = number_format(m, [mm], 'months')
                unit = 'M' if 'M"' in fmt else 'K' if 'K"' in fmt else ''
                vv = '@' + m.f_by_role['version']['var']; cv_ = '@' + m.f_by_role['comparison']['var']
                feed = [('VIEWS', '="%s"' % ','.join(v['view'] for v in views))]
                feed += [('TAB', '="%s"' % str(v.get('label') or v['view'].title()).replace('"', '""')) for v in views]
                feed += [('UNIT', '="%s"' % unit), ('COST', '=%d' % (1 if p.get('cost') else 0)),
                         ('SER_V', caption(m, m.vdim, vv) + VER_TAG), ('SER_C', caption(m, m.vdim, cv_) + CMP_TAG),
                         ('COL_V', scen_color_f(m, vv, '#20355F')), ('COL_C', scen_color_f(m, cv_, '#9CA3AF'))]
                keycells = {}   # month keys in column C of the MON row (outside the feed range): one key, read by the label and both values
                if any(v['view'] in ('trend', 'variance') for v in views):
                    for k_ in month_keys(m, 'version'):
                        r_ = 25 + len(feed); kref = '$C%d' % r_; keycells[r_] = '=' + k_
                        feed.append(('MON', caption(m, m.tdim, kref)))
                        feed.append(('m_v', '=' + read(m, {m.tdim: kref, m.mdim: '"%s"' % mm})))
                        feed.append(('m_c', '=' + read(m, {m.tdim: cmp_key(m, kref) if CMP_T else kref, m.vdim: cv_, m.mdim: '"%s"' % mm})))
                bv = next((v for v in views if v['view'] == 'bars'), None)
                if bv:
                    bd = bv['by']['dim']
                    # 3.0.0 Round F (C9): the members in the model's order (the hierarchy, as Jedox lists them) - in the spec's
                    # order only when the panel answers a ranking ("What matters most?")
                    qa_ = {q_['id']: q_.get('asks') for q_ in ((spec.get('brief') or {}).get('questions') or []) if isinstance(q_, dict)}
                    asks_ = [a_ for x_ in (p.get('q') if isinstance(p.get('q'), list) else [p.get('q')]) for a_ in
                             (qa_.get(x_) if isinstance(qa_.get(x_), list) else [qa_.get(x_)]) if isinstance(a_, str)]
                    els_ = list(bv['by']['elements'])
                    if not any('matters most' in a_.lower() for a_ in asks_):
                        pos_ = {e_: i_ for i_, e_ in enumerate(m.els.get(bd) or [])}
                        els_ = sorted(els_, key=lambda e_: (pos_.get(e_, len(pos_)), els_.index(e_)))
                    if bv.get('values') is True: feed.append(('LABELS', '=1'))   # Round F (C7): value labels on both bars
                    for e in els_:
                        ek = '"%s"' % e.replace('"', '""')
                        feed.append(('EL', caption(m, bd, ek)))
                        feed.append(('e_v', '=' + read(m, {bd: ek, m.mdim: '"%s"' % mm})))
                        feed.append(('e_c', '=' + read(m, dict({bd: ek, m.vdim: cv_, m.mdim: '"%s"' % mm}, **({m.tdim: CMP_T} if CMP_T else {})))))
                tsv = os.path.join(tmp, wsheet + '.tsv')
                with open(tsv, 'w', encoding='utf8') as fh:
                    for i, (tg, val) in enumerate(feed):
                        fh.write('A%d\t="%s"\nB%d\t%s\n' % (25 + i, tg, 25 + i, val))
                    for r_, kv in keycells.items(): fh.write('C%d\t%s\n' % (r_, kv))
                rng = '=$A$25:$B$%d' % (24 + len(feed))
                widget_ops.extend(['--add-widget', wsheet, wname, WIDGET_HTML, rng, '--set-cells', wsheet, tsv])
                lrow['panels'].append({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'widget', 'sheet': wsheet, 'name': wname,
                                       'height': int(p.get('height') or (330 if p['type'] == 'tabs' else 300))})
                bindings.append((tag, '%s widget (%s; %d feed rows)' % (p['type'], ', '.join(v['view'] for v in views), len(feed)), "%s!%s" % (wsheet, rng[1:])))
            elif p['type'] in D29_TYPES + ('custom',):
                # 3.0.0 (D29 / D28, opt-in): the certified What-If / Auto Commentary widget, or the user's own HTML (custom),
                # alone on its own hidden sheet, its feed (tag | value) from row 25 - every value a read that follows the
                # filters; display only (no target, no write - a target cell is wss_edit --widget-target, on the user's word)
                wsheet = 'W_' + tag; wname = 'wgt_' + tag
                feed = PN().custom_feed(m, p, VER_TAG, CMP_T, CMP_TAG) if p['type'] == 'custom' else PN().d29_feed(m, p, VER_TAG, CMP_T, CMP_TAG)
                tsv = os.path.join(tmp, wsheet + '.tsv')
                with open(tsv, 'w', encoding='utf8') as fh:
                    for i, (tg, val) in enumerate(feed): fh.write('A%d\t="%s"\nB%d\t%s\n' % (25 + i, tg, 25 + i, val))
                rng = '=$A$25:$B$%d' % (24 + len(feed))
                widget_ops.extend(['--add-widget', wsheet, wname, PN().custom_html_path(p) if p['type'] == 'custom' else PN().D29_HTML[p['type']], rng, '--set-cells', wsheet, tsv])
                lrow['panels'].append({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'widget', 'sheet': wsheet, 'name': wname,
                                       'height': int(p.get('height') or 300)})
                bindings.append((tag, '%s widget (display only; %d feed rows)' % ({'whatif': 'What-If', 'commentary': 'Auto Commentary'}.get(p['type'], 'custom'), len(feed)),
                                 "%s!%s" % (wsheet, rng[1:])))
            elif p['type'] in G1_TYPES:
                # 3.0.0 chart round 1 (opt-in): a certified chart widget alone on its own hidden sheet, its feed (tag | value)
                # from row 25 - every value a bare read that follows the filters; the month keys in column C; display only
                wsheet = 'W_' + tag; wname = 'wgt_' + tag
                feed, keycells = PN().g1_feed(m, p, VER_TAG, CMP_T, CMP_TAG)
                tsv = os.path.join(tmp, wsheet + '.tsv')
                with open(tsv, 'w', encoding='utf8') as fh:
                    for i, (tg, val) in enumerate(feed): fh.write('A%d\t="%s"\nB%d\t%s\n' % (25 + i, tg, 25 + i, val))
                    for r_, kv in keycells.items(): fh.write('C%d\t%s\n' % (r_, kv))
                rng = '=$A$25:$B$%d' % (24 + len(feed))
                widget_ops.extend(['--add-widget', wsheet, wname, PN().G1_HTML[p['type']], rng, '--set-cells', wsheet, tsv])
                lrow['panels'].append({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'widget', 'sheet': wsheet, 'name': wname,
                                       'height': PN().g1_height(p)})
                bindings.append((tag, '%s widget (display only; %d feed rows)' % (PN().G1_NAME[p['type']], len(feed)), "%s!%s" % (wsheet, rng[1:])))
            elif p['type'] == 'planner':
                # 3.0.0 (opt-in): the certified write-back Planner, alone on its own hidden sheet - its feed from row 25, its
                # guarded write cells from D50 (the target of __set stays empty), the target set with --widget-target
                wsheet = 'W_' + tag; wname = 'wgt_' + tag
                feed, wcells = PN().planner_cells(m, p, tag)
                tsv = os.path.join(tmp, wsheet + '.tsv')
                with open(tsv, 'w', encoding='utf8') as fh:
                    for i, (tg, val) in enumerate(feed): fh.write('A%d\t="%s"\nB%d\t%s\n' % (25 + i, tg, 25 + i, val))
                    for ref_, val in wcells.items(): fh.write('%s\t%s\n' % (ref_, val))
                rng = '=$A$25:$B$%d' % (24 + len(feed))
                widget_ops.extend(['--add-widget', wsheet, wname, PN().PLANNER_HTML, rng, '--set-cells', wsheet, tsv,
                                   '--widget-target', wname, 'D%d' % PN().PLANNER_ROW])
                lrow['panels'].append({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'widget', 'sheet': wsheet, 'name': wname,
                                       'height': int(p.get('height') or (150 + 30 * len(p['measures'])))})
                bindings.append((tag, 'Planner widget (writes %s, %s; %d feed rows, guarded write cells D%d)' % (p['_planner']['cube'], ', '.join(p['measures']),
                                 len(feed), PN().PLANNER_ROW), "%s!%s" % (wsheet, rng[1:])))
            elif p['type'] == 'heatmap':
                # rows = members (Name in column B, key in A), columns = months or members (keys in a hidden key row), every
                # value read for the version; the native dcHeatmap colours them on the token scale greige -> pink -> purple
                rdim, rel = p['rows']['dim'], p['rows']['elements']
                x = p.get('x', 'months')
                keys = ['=%s' % k for k in month_keys(m, 'version')] if x == 'months' else list(x['elements'])
                xdim = m.tdim if x == 'months' else x['dim']
                fmt = number_format(m, [p['measure']], 'months' if x == 'months' else 'period')
                fmts.add(fmt)
                r0 = ds.block(len(rel) + 2)
                kr, hr = r0, r0 + 1
                for j, k_ in enumerate(keys):
                    ds.put(3 + j, kr, k_, 'label')
                    ds.put(3 + j, hr, cap(m, p, xdim, x['elements'][j] if x != 'months' else None, '%s$%d' % (col(3 + j), kr)), 'head_r')
                for i, e in enumerate(rel):
                    r = hr + 1 + i
                    ds.put(1, r, e, 'label')
                    ds.put(2, r, cap(m, p, rdim, e, '$A%d' % r), 'label_b')
                    for j in range(len(keys)):
                        ds.put(3 + j, r, '=' + read(m, {rdim: '$A%d' % r, xdim: '%s$%d' % (col(3 + j), kr), m.mdim: '"%s"' % p['measure']}), 'num:' + fmt)
                ds.widths[1] = max(ds.widths.get(1, 0), 16); ds.widths[2] = max(ds.widths.get(2, 0), 26)
                ch = 'ch_' + tag
                copy('chart_heatmap', ch, CHART_SHEET)
                src = '=Chart!$B$%d:$%s$%d' % (hr, col(2 + len(keys)), hr + len(rel))
                unit = 'M' if 'M"' in fmt else 'K' if 'K"' in fmt else ''
                post.append(('heatmap', ch, {'source': src, 'unit': unit, 'decimals': 1 if unit else 0, 'cells': len(rel) * len(keys)}))
                lrow['panels'].append({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'dchart', 'sheet': CHART_SHEET, 'name': ch,
                                       'height': int(p.get('height') or max(200, 70 + 30 * len(rel)))})
                bindings.append((tag, 'heatmap (%s x %s)' % (rdim, xdim), src))
            elif p['type'] == 'waterfall':
                # one column of points (labels C, values D, the element keys in B, outside the chart source): the start,
                # the signed steps, the subtotal, the residual, the end - read in the cube's own dimension order
                pts = p['_wf']; d = p['_dim']; wf_var = 'variance' in p
                meas = [p['_measure']] if wf_var else ([e for k_, e, _ in pts if k_ in ('start', 'end')] if d == m.mdim else [p.get('measure')])
                fmt = number_format(m, [x for x in meas if x], 'period')
                fmts.add(fmt)
                r0 = ds.block(len(pts))
                vv = '@' + m.f_by_role['version']['var']
                cv_ = '@' + m.f_by_role['comparison']['var'] if 'comparison' in m.f_by_role else None
                rows_at, sub_idx = {}, []
                for i, (k_, e, w) in enumerate(pts):
                    r = r0 + i; rows_at.setdefault(k_, []).append(r)
                    if wf_var:
                        mm = p['_measure']
                        if k_ in ('start', 'end'):
                            ds.put(2, r, '=' + (cv_ if k_ == 'start' else vv), 'label')
                            ds.put(3, r, caption(m, m.vdim, '$B%d' % r) + (CMP_TAG if k_ == 'start' else VER_TAG), 'label')
                            ov_ = {m.vdim: '$B%d' % r, m.mdim: '"%s"' % mm}
                            if k_ == 'start' and CMP_T: ov_[m.tdim] = CMP_T    # Actual / forecast: the year before
                            ds.put(4, r, '=' + read(m, ov_), 'num:' + fmt)
                        elif k_ == 'step':
                            ds.put(2, r, e, 'label'); ds.put(3, r, cap(m, p, d, e, '$B%d' % r), 'label')
                            cov = {d: '$B%d' % r, m.mdim: '"%s"' % mm, m.vdim: cv_}
                            if CMP_T: cov[m.tdim] = CMP_T
                            ds.put(4, r, '=%s-%s' % (read(m, {d: '$B%d' % r, m.mdim: '"%s"' % mm}), read(m, cov)), 'num:' + fmt)
                    else:
                        if k_ in ('start', 'end', 'step'):
                            ds.put(2, r, e, 'label'); ds.put(3, r, cap(m, p, d, e, '$B%d' % r), 'label')
                            f_ = read(m, dict({d: '$B%d' % r}, **({m.mdim: '"%s"' % p['measure']} if d != m.mdim else {})))
                            ds.put(4, r, '=' + (('-' + f_) if (k_ == 'step' and w < 0) else f_) if abs(w) == 1 else '=%s*%s' % (f_, w), 'num:' + fmt)
                        elif k_ == 'subtotal':
                            if e: ds.put(2, r, e, 'label'); ds.put(3, r, cap(m, p, d, e, '$B%d' % r), 'label')
                            else: ds.put(3, r, (p.get('walk') or {}).get('subtotal', {}).get('label') if isinstance((p.get('walk') or {}).get('subtotal'), dict) and (p.get('walk') or {})['subtotal'].get('label') else (p.get('subtotal_label') or 'Subtotal'), 'label')
                            ds.put(4, r, '=' + '+'.join('D%d' % x for x in [r0] + [r0 + j for j, pt in enumerate(pts[:i]) if pt[0] == 'step']), 'num:' + fmt)
                            sub_idx.append(i)
                    if k_ == 'residual':
                        ds.put(3, r, p.get('other_label') or 'Other', 'label')
                        parts = [r0] + [r0 + j for j, pt in enumerate(pts) if pt[0] == 'step']
                        ds.put(4, r, '=D%d-(%s)' % (r0 + len(pts) - 1, '+'.join('D%d' % x for x in parts)), 'num:' + fmt)
                ds.widths[2] = max(ds.widths.get(2, 0), 16); ds.widths[3] = max(ds.widths.get(3, 0), 26)
                ds.widths[4] = max(ds.widths.get(4, 0), 14)
                if p.get('bridge'):   # Round G+J (opt-in): the same points as a stacked-column bridge (Finance_Dashboard chBridge)
                    NX().bridge_build(m, p, tag, lbl, ds, pts, r0, fmt, copy, post, bindings, lrow)
                else:
                    ch = 'ch_' + tag
                    copy('chart_waterfall', ch, CHART_SHEET)
                    src = '=Chart!$C$%d:$D$%d' % (r0, r0 + len(pts) - 1)
                    unit = 'M' if 'M"' in fmt else 'K' if 'K"' in fmt else ''
                    post.append(('waterfall', ch, {'source': src, 'subtotals': sub_idx, 'unit': unit, 'decimals': 1, 'cost': bool(p.get('cost'))}))
                    lrow['panels'].append({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'dchart', 'sheet': CHART_SHEET, 'name': ch,
                                           'height': int(p.get('height') or 300)})
                    bindings.append((tag, 'waterfall (%s)' % ('variance by %s' % d if wf_var else 'walk over %s' % d), src))
            elif p['type'] in NX_TYPES:   # Round G+J (opt-in): the native combo / bubble (wss_native.py)
                NX().build(m, p, spec, tag, lbl, ds, fmts, copy, post, bindings, lrow, CMP_T, CMP_TAG, VER_TAG)
            else:
                kind = CHART_KIND[p['type']]
                series = p.get('series') or ['version']
                x = p.get('x', 'months')
                fmt = number_format(m, (list(x['elements']) if isinstance(x, dict) and x.get('dim') == m.mdim else [p['measure']]), 'months' if x == 'months' else 'period')
                if x == 'months':
                    keys = ['=%s' % k for k in month_keys(m, 'version')]; labels = None
                else:
                    keys = list(x['elements']); labels = None
                    types_ = (m.prof.get('types') or {}).get(x['dim']) or {}
                    base_ = [e for e in m.els[x['dim']] if types_.get(e) == 'numeric' and not e.startswith('~')
                             and not re.search(r'(?i)unassigned|not assigned', e)]
                    miss = [e for e in base_ if e not in x['elements']]
                    if miss and all(e in base_ for e in x['elements']) and kind in ('doughnut', 'stacked100', 'stacked'):
                        warns.append('row %d panel %d (%s): lists %d of %d base elements of %s (missing: %s) - a share then shows '
                                     'only part of the total; list them all, or say so in the title' % (ri + 1, pi + 1, p.get('title'),
                                     len(x['elements']), len(base_), x['dim'], ', '.join(miss[:5])))
                if kind == 'doughnut': series = series[:1]
                r0 = ds.block(len(series) + 2)        # key row (outside the chart source), label row, series rows
                kr, hr = r0, r0 + 1
                for j, k_ in enumerate(keys):
                    ds.put(3 + j, kr, k_, 'label')
                    ds.put(3 + j, hr, cap(m, p, m.tdim if x == 'months' else x['dim'], None if x == 'months' else x['elements'][j],
                                          '%s$%d' % (col(3 + j), kr)), 'head_r')   # Name attributes (or the spec's short labels)
                for si, s in enumerate(series):
                    r = hr + 1 + si
                    vv = '@' + (m.f_by_role['comparison']['var'] if s == 'comparison' else m.f_by_role['version']['var'])
                    # the series names say their year (user rule 2026-11-21): "Budget 2026", "Actual 2025", the prior year "Budget 2025"
                    py_ = prior_year_expr(m, '@' + m.f_by_role['time']['var'])
                    ds.put(2, r, (('=%s&" "&%s' % (vv, py_)) if py_ else ('=%s&" prior year"' % vv)) if s == 'prior'
                           else '=' + vv + (CMP_TAG if s == 'comparison' else VER_TAG), 'label_b')
                    pkeys = month_keys(m, 'prior') if (x == 'months' and s == 'prior') else None
                    for j in range(len(keys)):
                        ov = {m.vdim: vv}
                        if p.get('measure'): ov[m.mdim] = '"%s"' % p['measure']
                        kref = '%s$%d' % (col(3 + j), kr)
                        if x == 'months': ov[m.tdim] = pkeys[j] if pkeys else (cmp_key(m, kref) if (s == 'comparison' and CMP_T) else kref)
                        else:
                            ov[x['dim']] = kref
                            if s == 'comparison' and CMP_T: ov[m.tdim] = CMP_T
                        ds.put(3 + j, r, '=' + read(m, ov), 'num:' + fmt)
                fmts.add(fmt)
                ch = 'ch_' + tag
                nx_ = NX().chart_opts(m, p, spec, kind, series) if ('compare' in p or 'look' in p or 'chart_look' in spec) else None   # Round G+J (opt-in)
                copy((nx_ or {}).get('component') or 'chart_' + kind, ch, CHART_SHEET)
                src = '=Chart!$B$%d:$%s$%d' % (hr, col(2 + len(keys)), hr + len(series))
                one = len(series) == 1
                unit = 'M' if 'M"' in fmt else 'K' if 'K"' in fmt else ''
                unit = axis_unit(m, p, x, unit)
                cspec = {'source': src, 'legend': 'none' if one else 'bottom', 'unit': unit, 'decimals': 1, 'kind': kind}
                if kind == 'stacked100': cspec.update(unit='', decimals=0)
                if one and (kind in ('doughnut', 'bar') or x != 'months'): cspec.update(color_by_point=True, colors=POINT_COLORS[:len(keys)])
                else:
                    cspec['colors'] = series_colors(m, series)
                    if any(s_ in ('version', 'comparison') for s_ in series):   # finalise (user 12-03: "why is the comparison purple?")
                        m.native_colour_tags = (getattr(m, 'native_colour_tags', None) or []) + [tag]
                if kind == 'doughnut': cspec['legend'] = 'bottom'
                if MOCKUP_RUN[0] and cspec.get('colors') and not cspec.get('color_by_point'):   # Round A item 13 (mockup only)
                    try:
                        mv_ = dict(zip(('version', 'comparison', 'prior'), mock_names(m)))
                        MOCK[lbl] = {'chart': kind, 'series': [[(mv_.get(s_) or (None, s_))[1], c_] for s_, c_ in zip(series, cspec['colors'])]}
                    except Exception: pass
                if nx_:   # Round G+J (opt-in): ◆ markers / the clean look - bound after the chart (wss_native.chart_post)
                    cspec['_nx'] = nx_
                    if lbl in MOCK and MOCK[lbl].get('chart'): MOCK[lbl].update(markers=nx_['markers'], clean=nx_['clean'])
                post.append(('chart', ch, cspec))
                lrow['panels'].append({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'dchart', 'sheet': CHART_SHEET, 'name': ch,
                                       'height': int(p.get('height') or 300)})
                bindings.append((tag, kind, src))
        if any(isinstance(p_, dict) and p_.get('buttons') for p_ in row['panels']):   # Round D (D1, opt-in): panel buttons
            PN().buttons_build(models[main], row, lrow, ri, copy, post, canvas)
        if any(isinstance(p_, dict) and p_.get('hint') for p_ in row['panels']): FZ().hint_build(row, lrow, ri, copy, post, canvas)   # finalise
        if scr_: SJ().row_build(row, lrow, ri, copy, post, canvas)   # Round J (opt-in): guide, step arrows, hero / split heights
        layout['rows'].append(lrow)
    m = models[main]
    # ---- 1) base + its own sheets (Chart, one per table / grid) + Data sheet + styles + connection
    import wss_edit, contextlib, io
    has_charts = any(it[0] in ('chart', 'heatmap', 'waterfall') for it in post)
    new_sheets = [n_ for n_, _ in tsheets]
    base_ = BASE
    if new_sheets:
        base_ = os.path.join(tmp, 's0.wss'); wss_edit.add_sheets(BASE, base_, new_sheets)
    b = O.Book(base_)
    # the base's "Data" sheet becomes the charts' sheet "Chart" BEFORE any title or text is in the workbook (a rename at the
    # end replaced the text "Data!" everywhere - also inside a title, review 2026-11-21)
    O.rename_sheet(b, 'Data', CHART_SHEET)
    inputs_ = any(len(c_) <= 2 or c_[2] == 'dxf_unlock' for d_ in [ds] + [t_ for _, t_ in tsheets] for c_ in d_.cf)   # 12-07: only a report with planning cells gets the new input look
    lock_, derived_ = False, set()
    if inputs_:   # 12-07: static input look + a LOCK rule (wss_lockcf; every cell keeps its lock state, else the unlock form stays)
        import wss_lockcf as LK
        pl_ = LK.plan([ds] + [t_ for _, t_ in tsheets])
        if pl_ is not None: derived_ = LK.apply(pl_); lock_ = True
        LK.look([ds] + [t_ for _, t_ in tsheets], lock_)   # 12-08: no look rule paints an open input cell (Input / Input Total look)
    sty = add_styles(b, sorted(fmts), calc_dxf=any(len(c_) > 2 and c_[2] == 'dxf_calc' for d_ in [ds] + [t_ for _, t_ in tsheets] for c_ in d_.cf),
                     inputs=inputs_, lock=lock_, derived=derived_,
                     in_tot_dxf=any(len(c_) > 2 and c_[2] == 'dxf_in_tot' for d_ in [ds] + [t_ for _, t_ in tsheets] for c_ in d_.cf))
    b.f[b.sheets[CHART_SHEET][0]] = sheet_xml(ds, sty)
    for n_, t_ in tsheets:
        b.f[b.sheets[n_][0]] = sheet_xml(t_, sty)
        ds.lists.extend(t_.lists)   # a grid's splash lists go to the Parameter sheet
    roots = year_roots(m)
    inits = [(f['var'], str(f['default'])) for f in [m.f_by_role.get(r) for r in ('time', 'version', 'comparison')] + list(m.f_by_dim.values())
             if f and f.get('default') is not None]
    vw_ = spec.get('views')
    if vw_: inits.append((vw_['var'], str(vw_['default'])))   # E3: the view the report opens on
    for g_ in grid_years: inits.append((g_['var'], str(g_['default'])))   # D27: the year the grid's own ComboBox opens on
    for v_ in spec.get('_show_vars') or []: inits.append((v_, '=FALSE()'))   # smart grid part B (opt-in): a show CheckBox opens unticked
    for v_, i_ in spec.get('_switch_vars') or []: inits.append((v_, i_))   # worker D (opt-in): the Monthly View / Months CheckBox
    pg_rows = EN().params(m) if getattr(m, '_pg', None) else []   # Round G+J (opt-in): the pager's Parameter cells
    if pg_rows: inits.append((EN().PG_VAR, '0'))   # the list opens on its first page
    pnames = build_parameter(b, m, db, roots, inits, ds.lists, sty, extra=(list(m.cmp or []) + pg_rows) if pg_rows else m.cmp, views=vw_['list'] if vw_ else None)
    if pg_rows and not scr_: EN().macro_post(b)   # Module1 (Salary Review's pager macro); with Round J keys add_module writes ONE Module1 holding both
    wp = 'xl/embeddings/embeddedObjectWorkbook.xml'
    b.f[wp] = b.f[wp].replace('["localhost","DATABASE"]', json.dumps(['localhost', db]))
    s1 = os.path.join(tmp, 's1.wss'); b.save(s1)
    # ---- 2) certified components
    s2 = os.path.join(tmp, 's2.wss')
    buf = io.StringIO()
    import wss_base
    tok = ['--font', 'Inter', 'Segoe UI', '--font', 'Arial', 'Segoe UI']
    for o_, n_ in wss_base.TOKEN_MAP.items(): tok += ['--recolor', o_, n_]
    with contextlib.redirect_stdout(buf): rc = wss_edit.main([s1, s2] + ops_copy + widget_ops + tok)
    if rc not in (0, None, 2) or not os.path.exists(s2):
        print(buf.getvalue()); print('COMPILE: FAIL - component copy'); return 1
    # ---- 3) bind: filters, KPIs, charts, frames, texts (wss_ops, one call per component)
    b = O.Book(s2)
    nav_notes = []
    lvf = {'schema': {m.tdim: m.els[m.tdim], m.vdim: m.els[m.vdim]}, 'time_dim': m.tdim, 'version_dim': m.vdim}
    levels = O.month_levels(lvf)
    root_names = ('rngPrevYear', 'rngActualYear', 'rngPlanningYear')[:max(1, len(roots))]
    spec_kpi_i_ = lambda k_: next((i_ for i_, x_ in enumerate(spec.get('kpis') or []) if x_ is k_), None)
    DN_SIZES = []   # import 12-04: the layout's sizes, read only when a doughnut is bound
    for item in post:
        if item[0] == 'text':
            _, sh, nm, txt = item
            O.set_text(b, sh, nm, 'text', str(txt))
        elif item[0] == 'filter':
            _, f, nm = item
            role = f.get('role')
            if role == 'time' and f.get('_base'):   # smart grid part B (opt-in): base periods only
                BS().base_filter(b, db, canvas, nm, f, m, root_names, levels)
            elif role == 'time' and ((m.planning and not getattr(m, 'plan_axis_only', False)) or f.get('picker') == 'year'):
                O.year_filter(b, db, canvas, nm, f['var'], 'rngYearList', str(f['default']))   # planning: one year, never a month
            elif role == 'time':
                O.month_filter(b, db, canvas, nm, f['var'], str(f['default']), roots=root_names, levels=levels, hide_r12=bool((m.pat or {}).get('r12')),
                               **(GR().filter_kw(m) if T.is_week(m.pat) else {}))   # smart grid: a week model lists years, halves, quarters, periods
            elif role in ('version', 'comparison'):
                O.version_filter(b, db, canvas, nm, f['var'], f['list'], f['default'])
            else:
                al = f.get('alias', 'Name' if (m.prof.get('names') or {}).get(f['dim']) and has_attr(m, f['dim']) else None)   # names, not codes, when the model has them
                df_ = None
                if f.get('hide_empty') is True:   # 3.0.0 (E2, opt-in): only the elements with data in its measure in the
                    # selected version and the YEAR of the selected period (a superset of what any period of the report shows:
                    # the months tables show that year) - every other filter / pin as the values read it; its own dimension open
                    df_ = 'PALO.DFILTER(PALO.SUBCUBE(%s),{"<>",0},,,,0)' % read(m, {f['dim']: '', m.mdim: '"%s"' % f['measure'].replace('"', '""'),
                                                                                   m.tdim: year_key(m, '@' + m.f_by_role['time']['var'])})[len('PALO.DATAC(rngDB,'):-1]
                O.tree_filter(b, db, canvas, nm, f['var'], f['dim'], f['root'], f.get('default'), alias=al, dfilter=df_)
            b.set_prop(canvas, nm, 'label', f.get('label') or filter_label(f['dim']))   # the live dimension's name
        elif item[0] == 'grid_year':   # D27: the planning year picker of the templates (rngYearList), on the grid's own variable
            _, yp_, nm = item
            O.year_filter(b, db, canvas, nm, yp_['var'], 'rngYearList', str(yp_['default']))
            b.set_prop(canvas, nm, 'label', yp_['label'])
        elif item[0] == 'views':   # E3: a custom-list ComboBox (Overview Dashboard's KPI switch: srctype custom, dsrc = a named range)
            _, vw, nm = item
            b.set_prop(canvas, nm, 'dsrc', '=rngViewList')
            b.set_prop(canvas, nm, 'data', merge={"srctype": "custom", "tvar": vw['var'], "tnamedrange": "", "selval": vw['default'],
                                                  "selpath": "/root/%s" % vw['default'], "showalias": False})
            b.set_prop(canvas, nm, 'trgt', '=@' + vw['var'])
            b.set_prop(canvas, nm, 'label', vw['label'])
            b.set_prop(canvas, nm, '_gendata', O._gendata(db, m.vdim))   # this database's (the copied library one names its skeleton's)
            e_, el_ = b.find_el(canvas, nm)   # the key as the Overview Dashboard's custom list saves it: dsrc?=f:l
            b.f[e_] = b.f[e_].replace(el_, re.sub(r'key="dsrc\?=f"', 'key="dsrc?=f:l"', el_, count=1), 1)
        elif item[0] == 'kpi':
            _, k, nm = item
            mk = models[k.get('cube') or main]   # multi-cube: the KPI card binds its own cube
            idx = kpi_ids(mk)
            dims = [[idx[d], d] for d in mk.dims]
            def coord(which):
                out_ = []
                for d in mk.dims:
                    if d == mk.mdim: out_.append(['el', k['measure']])
                    elif d == mk.vdim and which == 'com' and 'comparison' not in mk.f_by_role and comp_el:
                        out_.append(['el', comp_el])   # no Comparison filter (planning): compare with Actual
                    elif d == mk.vdim: out_.append(['var', mk.f_by_role['comparison' if which == 'com' and 'comparison' in mk.f_by_role else 'version']['var']])
                    elif d == mk.tdim and which == 'com' and 'rngCmpPeriod' in cmp_names: out_.append(['var', 'rngCmpPeriod'])   # Actual / forecast: the year before
                    elif d == mk.tdim: out_.append(['var', mk.f_by_role['time']['var']])
                    elif d in mk.f_by_dim: out_.append(['var', mk.f_by_dim[d]['var']])
                    elif d in mk.fixed: out_.append(['el', mk.fixed[d]])
                    else: out_.append(['el', (mk.c.get('pov') or {}).get(d) or (mk.prof.get('top') or {}).get(d) or mk.els[d][0]])
                return out_
            comp_el = None if 'comparison' in mk.f_by_role else next((v for v in mk.els[mk.vdim] if ACTUAL_RX.match(v)), None)
            lbl = ('=rngKpiCmpName' if kcn_ and (mk is m or 'comparison' in mk.f_by_role) else
                   '=@%s' % mk.f_by_role['comparison']['var'] if 'comparison' in mk.f_by_role else '="%s"' % (comp_el or mk.f_by_role['version']['default'])) + \
                  KPI_TAG   # always with its year: "Actual 2025", "Strategic 2026" (user rule 2026-11-21); never the range (M2)
            kspec = {'title': k.get('title') or k['measure'], 'cube': mk.cube, 'dims': dims, 'primary': coord('prim'),
                     'comparison': coord('com'), 'label': lbl, 'cost': bool(k.get('cost'))}
            if number_format(mk, [k['measure']]) == '0.0%': kspec['format'] = '"0.0%"'   # 3.0.0 (A8): a % measure, never "0.00"/K/M
            if spec_kpi_i_(k) in pp_:   # Round G+J: "Budget 2025 · +2.0 pp" (its own short name when the line needs one)
                lbl_ = lbl
                if kcp_ and kcp_ != kcn_ and (mk is m or 'comparison' in mk.f_by_role):
                    lbl_ = '=rngKpiCmpNamePP' + KPI_TAG
                elif kcp_ and not kcn_ and (mk is m or 'comparison' in mk.f_by_role): lbl_ = '=rngKpiCmpName' + KPI_TAG
                if kcp_sy_tag and lbl_.endswith(KPI_TAG) and (mk is m or 'comparison' in mk.f_by_role):
                    lbl_ = lbl_[:-len(KPI_TAG)] + kcp_sy_tag   # import 2026-12-07: "FC 3+9 ’26 −0.2pp" - the year stays labelled
                kspec['label'] = TK().pp_label(lbl_, pp_[spec_kpi_i_(k)])
            elif KPI_COUNT_RX.search(str(k['measure'])) and sem_of(mk, k['measure']) not in ('ratio', 'average'):
                kspec['format'] = O.FMT_MK_COUNT   # 3.0.0 (A14): a count below 1,000 shows 338, never 338.00
            O.kpi(b, db, canvas, nm, kspec)
            st_ = json.loads(b.get_prop(canvas, nm, 'style') or '{}')   # the skeleton's comparison dimension list (Version, Month ...)
            for c_ in (st_.get('comparisons') or {}).values(): c_['dimensions'] = [mk.vdim]
            if spec_kpi_i_(k) in pp_: TK().pp_style(st_)   # Round G+J: the card's relative "% variance" off on a % KPI
            b.set_prop(canvas, nm, 'style', json.dumps(st_, separators=(',', ':'), ensure_ascii=False))
        elif item[0] == 'label_style':   # finalise (opt-in): a heading / subtitle / hint / arrow / refresh Label
            FZ().label_style_post(b, item)
        elif item[0] == 'scr_halign':   # Round J (opt-in): a guide / step arrow Label's alignment
            SJ().halign_post(b, item)
        elif item[0] == 'title_style':
            _, sh, nm = item
            st_ = json.loads(b.get_prop(sh, nm, 'style') or '{}')
            st_['padding'] = {'top': 2, 'bottom': 2, 'left': 12, 'right': 12}   # the card header is 30 px: 20 px text + 4
            st_['textVerAlign'] = 'middle'
            st_.setdefault('font', {}).update({'size': '18', 'unit': 'px', 'weight': 700, 'color': '#ED1979', 'family': 'Segoe UI,sans-serif'})
            b.set_prop(sh, nm, 'style', json.dumps(st_, separators=(',', ':'), ensure_ascii=False))
        elif item[0] == 'chart':
            _, nm, cspec = item
            if cspec.get('kind') == 'doughnut':   # import 12-04: a doughnut in a short card (a stacked split card) drew a 25 px ring
                if not DN_SIZES: DN_SIZES.append(L.build(layout)[1])   # the built sizes, once per report (only when it has a doughnut)
                dh_ = (DN_SIZES[0].get(('dchart', CHART_SHEET, nm)) or (0, 0))[1]
                if dh_ and dh_ < DOUGHNUT_SHORT_H: cspec = dict(cspec, legend='right', _dn_short=True)   # the legend beside the ring, no slice labels
            O.chart(b, CHART_SHEET, nm, cspec)
            O.set_text(b, CHART_SHEET, nm, 'lbl', '')
            clean_chart(b, nm, cspec, CHART_SHEET)
            if cspec.get('_nx'): NX().chart_post(b, CHART_SHEET, nm, cspec)   # Round G+J (opt-in): combo / markers / clean look
            if cspec.get('kind') == 'bar': bar_top_down(b, nm, CHART_SHEET)   # Round G+J: every native bar lists its members top-down
        elif item[0] == 'nav':
            _, nv, nm = item
            O.set_text(b, canvas, nm, 'label', nv['text'])
            st_ = json.loads(b.get_prop(canvas, nm, 'style') or '{}')
            st_['icon'] = dict(O.BLANK_ICON)   # navigation shows no icon (NN 10), but the icon object must exist: without it Jedox never closes the report (2026-11-30)
            st_.setdefault('font', {}).update({'family': 'Segoe UI,sans-serif', 'size': '12', 'weight': 600, 'color': '#FFFFFF'})
            st_['bgColor'] = {'normal': '#ED1979', 'hover': '#B2135B', 'press': '#770D3D'}
            b.set_prop(canvas, nm, 'style', json.dumps(st_, separators=(',', ':'), ensure_ascii=False))
            if nv.get('path'):   # a report path in the tenant's Designer tree; the tenant's node id is picked on import
                ev = {'click': {'actions': [{'type': 'hl', 'hl': {'dyn': False, 'link': {'type': 'obj', 'cnt': {'type': '_self', 'pref': ''},
                      'value': {'type': 'local', 'target': {'path': nv['path'], 'sheet': None, 'range': 'A1'}}},
                      'text': {'type': 'string', 'value': ''}, 'tip': {'type': 'string', 'value': '', 'format': 'default'}, 'trans': []},
                      'err_msg': True, 'err_continue': False}]}}
            else:
                ev = {}
                nav_notes.append('NOTE navigation button "%s": no target path in the spec - pick its report in Designer after the import '
                                 '(Button > Properties > Action > Hyperlink)' % nv['text'])
            b.set_prop(canvas, nm, 'events', json.dumps(ev, separators=(',', ':'), ensure_ascii=False))
        elif item[0] == 'bs_checkbox':   # smart grid part B (opt-in): a show CheckBox
            BS().checkbox_post(b, canvas, item)
        elif item[0] == 'pbtn':   # Round D (D1, opt-in): a panel button
            PN().button_post(b, canvas, item)
        elif item[0] == 'nx':   # Round G+J (opt-in): bubble, stacked bridge, heat legend chips
            NX().post(b, item, CHART_SHEET)
        elif item[0] in ('pgbtn', 'pglabel'):   # Round G+J (opt-in): the pager of a paged list
            EN().pager_post(b, item, pnames)
        elif item[0] == 'heatmap':
            _, nm, hspec = item
            bind_heatmap(b, nm, hspec, CHART_SHEET)
            O.set_text(b, CHART_SHEET, nm, 'lbl', '')
        elif item[0] == 'waterfall':
            _, nm, wspec = item
            bind_waterfall(b, nm, wspec, CHART_SHEET)
            O.set_text(b, CHART_SHEET, nm, 'lbl', '')
        elif item[0] == 'splash':
            _, nm, d_ = item
            add_dval(b, d_.get('sheet') or 'Data', nm, dict(d_, ref=pnames[d_['name']]))
        elif item[0] == 'dynarange':
            _, nm, d_ = item
            dsh = d_.get('sheet') or 'Data'
            alias = '"Name"' if d_['alias'] else ''
            rv = d_.get('reverse', 0)   # PALO.SORT 6th argument 1 = parents below their children (Jedox import 2026-11-20)
            # PALO.SORT criteria 4 = "Consolidation" (the order of the hierarchical view in the Modeler, Jedox KB "Sort Tab in the
            # Subset Editor"): siblings in their consolidation order. Criteria 0 = "Definition" put them in CREATION order - a
            # Cost Type tree showed Variable Costs / Depreciation first and an element added later last (user, import 2026-11-23)
            # 3.0.0 (chunk 2, opt-in): "tfilter" (D25: the Month filter's regex), "dfilter" (E1: rows with data only, the
            # 9th argument of PALO.SUBSET - the user's nested sample), "dir" 1 (D25: horizontal), "dcell" (the element
            # cell inside the area: D24 / D25 areas start left of the label column) - without them the DynaRange is as before
            tf_ = d_.get('tfilter') or ('"[^~]",1,false', '"[^~]";1;false')
            ss = ('=PALO.SUBSET(rngDB,"%s",1,%s,PALO.HFILTER(%s,0,false,,,,,,,),PALO.TFILTER(%s),,,%s,PALO.SORT(1,4,,0,,%d,1,,))'
                  % (d_['dim'].replace('"', '""'), alias, d_['root'], tf_[0], d_.get('dfilter') or '', rv))   # Round E (E7): the dimension's quotes doubled
            pg_ = EN().paged_subset(d_, alias, tf_) if d_.get('pg') else None   # Round G+J (opt-in): one page of the base members
            if pg_: ss = pg_[0]
            hbd = json.loads(b.get_prop(dsh, nm, 'hbdata') or '{}')
            hbd.update({'dir': d_.get('dir', 0), 'drill': True, 'level': d_['level'], 'indent': d_.get('indent', True), 'alias': bool(d_['alias']), 'ss_func': ss,
                        '_preview_val': d_['root_el'], 'src': d_['src'], 'dcell': d_.get('dcell') or [0, 0], 'name': nm})
            if pg_: hbd.update({'drill': False, 'indent': False, 'level': 1})   # a flat page (Salary Review's lists)
            b.set_prop(dsh, nm, 'hbdata', json.dumps(hbd, separators=(',', ':'), ensure_ascii=False))
            struct = d_.get('struct') or (('$"%s";0;false;;;;;;;' % d_['root'].lstrip('@')) if d_['root'].startswith('@') else ('"%s";0;false;;;;;;;' % str(d_['root_el']).replace('"', '""')))   # smart grid: its own
            gd = [["localhost", db, d_['dim'], "", 0, [True, "$rngDB", "localhost/" + db]],
                  {"subset": {"sorting": ["1;4;;0;;%d;1;;" % d_.get('reverse', 0)], "basic": [], "structural": [struct], "text": [tf_[1]], "field": [], "data": [],
                              "dimension": d_['dim'], "indent": "1", "alias1": "Name" if d_['alias'] else None, "alias2": None}}, 0]
            if pg_: gd[1]['subset'].update({'structural': [pg_[1]], 'sorting': [pg_[2]]})
            b.set_prop(dsh, nm, '_gendata', json.dumps(gd, separators=(',', ':'), ensure_ascii=False))
            b.set_prop(dsh, nm, 'lctn', d_['lctn'])
            if d_.get('local_value') is not None:   # D24 + E1: the DynaRange's name, sheet-local, holding the element it opens with
                wb_ = b.f['xl/workbook.xml']
                dn_ = ('<definedName comment="" function="false" hidden="false" localSheetId="%d" name="%s" publishToServer="false" '
                       'vbProcedure="false" workbookParameter="false" xlm="false">"%s"</definedName>'
                       % (b.order.index(dsh), nm, html.escape(d_['local_value'].replace('"', '""'), quote=False)))
                b.f['xl/workbook.xml'] = wb_.replace('</definedNames>', dn_ + '</definedNames>', 1) if '</definedNames>' in wb_ \
                    else wb_.replace('</sheets>', '</sheets><definedNames>' + dn_ + '</definedNames>', 1)
        elif item[0] == 'frame':
            _, nm, rng, fsh = item
            b.set_prop(fsh, nm, 'lctn', rng)
            b.set_prop(fsh, nm, 'pos_offsets', '[0,0,0,0]')
            b.set_prop(fsh, nm, 'data', merge={'label': '', 'qtip': ''})
    if scr_: SJ().add_module(b, spec)   # Round J (opt-in): the macro module Module1 the macro buttons call
    s3 = os.path.join(tmp, 's3.wss'); b.save(s3)
    # the workbook open event sets every filter default (the skeletons' own setval pattern)
    import wss_defects
    b = O.Book(s3); outl = []
    wss_defects.open_event_setval(b, [('rngInit_%s' % v, v) for v, _ in inits], outl)   # from the Parameter "Initial values" cells
    s4 = os.path.join(tmp, 's4.wss'); b.save(s4)
    if th_ and th_.get('logo'):   # customer theme: the logo element on the Parameter sheet, its cell left of the banner title
        import wss_theme as TH_
        layout['header']['logo'] = TH_.add_logo(s4, th_)
    # ---- 4) the grid
    if getattr(m, 'design', None):   # 3.0.0 (Round H): the screen design - the mockup prints it; D14 on the built row heights
        import wss_design as DZ_
        layout['design'] = dict(m.design)
        if spec.get('_kit_done') and spec.get('_kit'): layout['design']['kit'] = [KT().WORDS[f_] for f_ in spec['_kit']]   # visual kit: the mockup lists it
        try: DZ_.check_balance(m, spec, L.build(layout)[2])
        except ValueError: pass   # a layout the build refuses is reported by wss_edit below
    lj = os.path.join(tmp, 'layout.json'); json.dump(layout, open(lj, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    buf = io.StringIO()
    sheet_name = spec.get('sheet') or (re.sub(r'[\\/?*\[\]:&]', ' ', spec.get('title') or '').strip()[:31] if m.planning else '') or canvas
    ren = ['--rename-sheet', canvas, sheet_name] if sheet_name != canvas else []
    if not has_charts and not ds.cells: ren += ['--drop-sheet', CHART_SHEET]   # no chart: no chart sheet
    with contextlib.redirect_stdout(buf): rc = wss_edit.main([s4, out, '--layout', canvas, lj] + ren)
    notes = [l for l in buf.getvalue().splitlines() if 'NOTE' in l]
    shutil.copy(lj, os.path.splitext(out)[0] + '.layout.json')
    qpath_ = os.path.splitext(out)[0] + '.questions.json'
    if os.path.exists(qpath_): os.remove(qpath_)      # never a stale map from an earlier build
    if getattr(m, 'questions', None):   # item 14: which component answers which question - wss_check_all.py checks each shows data
        qmap = m.questions
        for k, kn_ in zip(spec.get('kpis') or [], kpi_names):   # finalise: a kpi_stack's cards included
            for q in (k.get('q') if isinstance(k.get('q'), list) else [k.get('q')]):
                if q in qmap: qmap[q]['components'].append(kn_)
        for row, lr in zip(spec.get('rows') or [], layout['rows']):
            for pn, lp in zip(row.get('panels') or [], lr['panels']):
                if pn.get('type') == 'kpi_stack': continue   # finalise: its cards are mapped with the KPIs above
                for q in (pn.get('q') if isinstance(pn.get('q'), list) else [pn.get('q')]):
                    if q in qmap: qmap[q]['components'].append(lp['name'])
                    if q in qmap and pn.get('type') == 'attributes':   # Round D (D2): an attribute screen shows text, not numbers
                        qmap[q].setdefault('text_components', []).append(lp['name'])
        acc_ = [lp['name'] for row, lr in zip(spec.get('rows') or [], layout['rows'])
                for pn, lp in zip(row.get('panels') or [], lr['panels']) if pn.get('scale') == 'accept']
        json.dump({'decision': (spec.get('brief') or {}).get('decision'), 'questions': qmap, 'scale_accept': acc_},
                  open(os.path.splitext(out)[0] + '.questions.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    if not os.path.exists(out):
        print(buf.getvalue()); print('COMPILE: FAIL - layout'); return 1
    tpath_ = os.path.splitext(out)[0] + '.theme.json'
    if os.path.exists(tpath_): os.remove(tpath_)      # never a stale theme from an earlier build
    if th_:   # customer theme: every Jedox colour of the built report in its role (wss_theme.apply_wss); the checks read the sidecar
        import wss_theme as TH_
        TH_.apply_wss(out, out, th_)
        json.dump(TH_.sidecar(th_), open(tpath_, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('compiled %s: %d filter(s), %d KPI(s), %d panel(s); every read bound to %s (%s); time %s'
          % (out, len(layout['filters']), len(layout['kpis']), sum(len(r['panels']) for r in layout['rows']), m.cube, ' x '.join(m.dims), T.describe(m.pat)))
    if len(cubes_) > 1: print('  cubes: %s - each part bound to its own cube, the filters shared by dimension name' % ', '.join('%s (%s)' % (c, ' x '.join(models[c].dims)) for c in cubes_))
    for tag, kind, src in bindings: print('  %s %s <- %s' % (tag, kind, src))
    if th_: print('  INFO theme: %s -> %s' % (TH_.summary(th_), tpath_))
    if getattr(m, 'chart_waived', None): print('  INFO charts: the user waived the chart catalogue choice ("%s")' % m.chart_waived)
    for n in notes + nav_notes: print('  ' + n.strip())
    if getattr(m, 'name_unknown', None):
        print('  INFO labels: whether %s %s a Name attribute was not read (no attribute probe output in the profile) - the labels '
              'show the element names; save the <dimension>_names probe outputs, build the profile and compile again to show Names'
              % (', '.join(sorted(m.name_unknown)), 'has' if len(m.name_unknown) == 1 else 'have'))
    nm_ex = sorted(d for d, av in (prof.get('attr_exists') or {}).items() if (av or {}).get('Name') is False)
    if nm_ex:
        print('  INFO labels: %s %s no Name attribute in this model - the labels show the element names' % (', '.join(nm_ex), 'has' if len(nm_ex) == 1 else 'have'))
    for line_ in getattr(m, 'auto_tree_info', []) or []: print('  INFO tree: ' + line_)
    if getattr(m, 'base_info', None): print('  INFO time: ' + m.base_info)   # smart grid part B (opt-in)
    for line_ in getattr(m, 'short_info', []) or []: print('  INFO short labels: ' + line_)   # D30
    for line_ in getattr(m, 'scroll_notes', []) or []: print('  ' + line_)
    spl_ = [p_.get('title') for r_ in spec.get('rows') or [] for p_ in r_.get('panels') or [] if isinstance(p_, dict) and p_.get('type') == 'input' and p_.get('splash')]
    if len(spl_) > 1:   # 3.0.0: import 2026-11-27 - the second grid's dropdown showed the FIRST grid's list in Jedox
        print('  NOTE splash: %d planning grids of this report each have a splash dropdown (%s) - in Jedox the later grids showed the '
              'first grid\'s list (import 2026-11-27); give one grid the dropdown, or put each splashing grid in its own report'
              % (len(spl_), '; '.join('"%s"' % str(t_) for t_ in spl_)))
    for _, line_ in sorted((getattr(m, 'part_info', None) or {}).items()): print('  INFO year: ' + line_)   # M3
    for line_ in getattr(m, 'grid_fixed_info', None) or []: print('  INFO grid: ' + line_)   # D26a
    for line_ in getattr(m, 'attr_info', None) or []: print('  INFO attributes: ' + line_)   # Round E (E7)
    for line_ in getattr(m, 'design_info', None) or []: print('  INFO design: ' + line_)   # Round H
    if isinstance(spec.get('brief'), dict) and 'visual_kit' in spec['brief'] and KT().info(spec): print('  INFO design: ' + KT().info(spec))   # visual kit
    for line_ in (SJ().macro_info(spec) if scr_ else []): print('  INFO macro: ' + line_)   # Round J (opt-in)
    m.native_colour_tags = [t_ for mm_ in models.values() for t_ in (getattr(mm_, 'native_colour_tags', None) or [])]   # every cube's charts
    if m.native_colour_tags:   # finalise: a native chart's series colours are fixed when it is built
        dv_ = (m.f_by_role.get('version') or {}).get('default'); dc_ = (m.f_by_role.get('comparison') or {}).get('default')
        print('  INFO colours: the native chart(s) %s keep the series colours of the versions the report opens on (%s) - after a '
              'switch in the filter the names and values follow, the colours stay; HTML widgets recolour with the filter'
              % (', '.join(m.native_colour_tags), ', '.join('%s %s' % (str(v_), COLOUR_WORD.get(scen_color(v_), 'by role')) for v_ in (dv_, dc_) if v_) or 'by role'))
    if getattr(m, 'design', None):
        d_ = m.design
        print('  INFO design: %s page, pattern %s - %s' % (d_['page_type'].capitalize(), d_['pattern'], d_['reason'] or '(no reason)'))
    for line_ in getattr(m, 'e4_info', None) or []: print('  INFO grid: ' + line_)   # E4 / D27 (opt-in)
    if getattr(m, 'no_prior_years', None):   # A13
        print('  INFO year: %s not offered in the %s filter - the comparison reads the year before, which %s does not hold'
              % (', '.join(m.no_prior_years), m.tdim, m.tdim))
    if kpi_part:   # M2: the KPI cards compare with a part year without saying so on the card - the brief says it
        print('  INFO year: %s - the KPI cards compare with that part year; say so in the brief'
              % ', '.join('%s %d holds %s only' % ((m.part_tags or {}).get('av') or 'Actual', y_, r_.strip(' ()')) for y_, r_ in kpi_part))
    for row in spec.get('rows') or []:   # (since 2026-11-23 only a flat dimension keeps a list - nothing to expand there)
        for pn in row.get('panels') or []:
            r_ = pn.get('rows') if isinstance(pn.get('rows'), dict) else {}
            if pn.get('type') != 'table' or r_.get('_tree'): continue
            h_ = (prof.get('hierarchy') or {}).get(r_.get('dim')) or {}
            par_ = [e for e in r_.get('elements') or [] if (h_.get(e) or {}).get('children')]
            if par_:
                print('  INFO tree: table "%s" lists %d element(s) with children (%s) as fixed rows - "rows": {"dim": "%s", "root": '
                      '"<top>"} makes it a DynaRange the user can expand and collapse (top down)'
                      % (pn.get('title'), len(par_), ', '.join(par_[:3]) + (' ...' if len(par_) > 3 else ''), r_.get('dim')))
    for w_ in warns + list(getattr(m, 'warn_spec', [])): print('WARN ' + w_)
    print('  layout spec -> %s' % (os.path.splitext(out)[0] + '.layout.json'))
    return 0


THEME_ARG = [None]    # 3.0.0 customer theme: --theme PATH on the command line (report.json "theme" wins)
MOCK = {}   # Round A item 13 (mockup only): card title name -> the scenario look of its table / chart, for wss_mockup.py --mock


def mock_names(m):
    """(version text, comparison text, prior text) of the opening selection - "Budget 2026", "Actual 2025" (the year rule),
    and the scenario keys behind them; the mockup's stand-ins for the captions the build reads live."""
    names = m.prof.get('names') or {}
    nm = lambda d, e: str(((names.get(d) or {}).get(str(e)) if has_attr(m, d, note=False) else None) or e)
    tf = m.f_by_role.get('time') or {}
    yr = (T.parse(m.pat, str(tf.get('default') or '')) or (None, None))[1] if (m.pat and tf.get('default')) else None
    ymk = lambda y: (T.make(m.pat, 'year', y) if m.pat else None) or str(y)
    vd = (m.f_by_role.get('version') or {}).get('default')
    cf = m.f_by_role.get('comparison') or {}
    cd = cf.get('default')
    ov_ = cf.get('prior_year') if isinstance(cf.get('prior_year'), list) else None
    prior_ = bool(cd) and (T.reads_prior_year(cd, m.prof, m.vdim, ov_) or (cd in (getattr(m, 'actual_els', None) or []) and (ov_ is None or cd in ov_)))
    ver = (vd, '%s %s' % (nm(m.vdim, vd), ymk(yr)) if yr else nm(m.vdim, vd)) if vd else None
    cmp_ = (cd, '%s %s' % (nm(m.vdim, cd), ymk(yr - 1 if prior_ else yr)) if yr else nm(m.vdim, cd)) if cd else None
    pri = (vd, '%s %s' % (nm(m.vdim, vd), ymk(yr - 1)) if yr else nm(m.vdim, vd) + ' prior year') if vd else None
    return ver, cmp_, pri


def mock_bar(key):
    """the scenario bar a table header shows under a version (st_bar_*: SEARCH of actual / budget / forecast in the key)."""
    k = str(key or '').lower()
    return next(('#' + c for sc, c in SCEN_BAR.items() if sc in k), None)


def mock_table(m, p):
    """the header of a read-only table as the build writes it - row header, then the value columns (text, scenario bar,
    block): months, the year totals and versions with their bars, Var. / Var. %; a measures table in version blocks."""
    ver, cmp_, _ = mock_names(m)
    names = m.prof.get('names') or {}
    mn = lambda e: str(((names.get(m.mdim) or {}).get(str(e)) if has_attr(m, m.mdim, note=False) else None) or e)
    if p.get('columns') == 'members': return BS().mock_table(m, p)   # smart grid part B (opt-in)
    if p.get('columns') == 'monthly': return BS().mock_monthly(m, p)   # worker D (opt-in)
    rows_ = p.get('rows') or {}
    rdim = rows_.get('dim') or ''
    lab = p.get('labels') if isinstance(p.get('labels'), dict) else {}
    cols = []
    if p.get('columns') == 'measures':
        blocks = [ver] + ([cmp_] if cmp_ and 'comparison' in m.f_by_role else [])
        for b in blocks:
            for mm in p.get('measures') or []: cols.append([lab.get(mm) or mn(mm), mock_bar(b[0]), b[1]])
        if len(blocks) > 1:
            for mm in p.get('measures') or []: cols.append([lab.get(mm) or mn(mm), None, 'Var. %'])
        head = p.get('row_header') or rdim
    elif p.get('_grid'):   # smart grid (opt-in): the time axis as it opens on the filter's opening selection
        cols = GR().mock_cols(m, p)
        head = p.get('row_header') or (mn(p.get('measure')) if (p.get('measure') and rdim != m.mdim) else rdim)
        if ver: head = '%s · %s' % (head, ver[1])
    else:
        months = p.get('columns', 'months') == 'months'
        if months:
            cols = [[x, None, None] for x in month_labels(m)]
            if p.get('totals') and 'comparison' in m.f_by_role:
                cols += [[ver[1], mock_bar(ver[0]), None], [cmp_[1], mock_bar(cmp_[0]), None]] if ver and cmp_ else []
        else:
            cols = [[x[1], mock_bar(x[0]), None] for x in (ver, cmp_) if x]
        if p.get('variance') and cmp_: cols += [['Var.', None, None], ['', None, None], ['Var. %', None, None]]
        head = p.get('row_header') or (mn(p.get('measure')) if (p.get('measure') and rdim != m.mdim) else rdim)
        if months and ver: head = '%s · %s' % (head, ver[1])
    if 'show' in p: return BS().mock_note(p, {'table': True, 'head': str(head), 'cols': cols})   # smart grid part B (opt-in)
    return {'table': True, 'head': str(head), 'cols': cols}


MOCKUP_RUN = [False]  # the mockup's scratch build may show a "proposal" theme ([proposal] on the page); a real build may not


def theme_for(spec):
    """(theme, errors) of the report's customer theme - None when it names none (the Jedox standard: wss_theme.py is
    then never imported). "theme" = the path of a theme.json, relative to report.json."""
    p = spec.get('theme') if 'theme' in spec else THEME_ARG[0]
    if p is None: return None, []
    if not isinstance(p, str) or not p.strip(): return None, ['theme: "theme" is the path of a theme.json (skill jedox-customer-theme)']
    path = p if os.path.isabs(p) else os.path.join(SPEC_DIR[0] or os.getcwd(), p)
    import wss_theme as TH_
    th, err, _ = TH_.load(path, build=not MOCKUP_RUN[0])
    return (th if not err else None), [e if e.startswith('theme') else 'theme: ' + e for e in err]


def mockup(spec, prof, html):
    """the mockup the user approves, drawn from the SAME report.json the build compiles (timing test 2026-11-19: a
    hand-written layout.json and the compiler disagreed on tags and heights, so the approved mockup never matched).
    Compiles to a scratch file, keeps its layout as <html>.layout.json - the approved geometry wss_check_all.py
    --mockup compares the build with - and draws it with wss_mockup.py."""
    tmpd = tempfile.mkdtemp()
    out = os.path.join(tmpd, 'mockup.wss')
    buf = __import__('io').StringIO()
    import contextlib
    MOCKUP_RUN[0] = True
    try:
        with contextlib.redirect_stdout(buf):
            rc = compile_report(spec, prof, out)
    finally:
        MOCKUP_RUN[0] = False
    text = buf.getvalue()
    if rc != 0 or not os.path.exists(os.path.splitext(out)[0] + '.layout.json'):
        print(text); print('MOCKUP: FAIL - the spec does not compile (fix the ERROR lines above)'); return 1
    lay = os.path.splitext(html)[0] + '.layout.json'
    os.makedirs(os.path.dirname(os.path.abspath(html)), exist_ok=True)
    shutil.copy(os.path.splitext(out)[0] + '.layout.json', lay)
    for l in text.splitlines():
        if l.startswith(('WARN', '  NOTE')): print(l)
    mock_ = []
    if MOCK:   # Round A item 13: the scenario look of the tables and charts (headers, bars, series colours) for the drawing
        if 'theme' in spec or THEME_ARG[0]:   # a customer theme: the scenario colours in its roles, as apply-wss writes them
            MOCKUP_RUN[0] = True
            try: thm_, _ = theme_for(spec)
            finally: MOCKUP_RUN[0] = False
            if thm_:
                rm_ = {'#20355F': thm_.get('actual'), '#9CA3AF': thm_.get('budget'), '#543889': thm_.get('forecast')}
                def rc_(c):   # apply_mockup recolours the page's #20355F / #ED1979 / #F5F5F8 by header / accent / background:
                    if not c or str(c).upper() not in rm_ or not rm_[str(c).upper()]: return c   # (the prior year's pink follows the accent, as apply-wss)
                    x = rm_[str(c).upper()]   # a SCENARIO colour mapped to its role; one equal to a page colour is written as rgb()
                    return 'rgb(%d,%d,%d)' % tuple(int(str(x)[i:i + 2], 16) for i in (1, 3, 5)) if str(x).upper() in ('#20355F', '#ED1979', '#F5F5F8') else x
                for v_ in MOCK.values():
                    for c_ in v_.get('cols') or []: c_[1] = rc_(c_[1])
                    for s_ in v_.get('series') or []: s_[1] = rc_(s_[1])
        mj_ = os.path.splitext(html)[0] + '.mock.json'
        json.dump(MOCK, open(mj_, 'w', encoding='utf8'), ensure_ascii=False, indent=1); mock_ = ['--mock', mj_]
    r = subprocess.run([sys.executable, '-I', '-B', os.path.join(HERE, 'wss_mockup.py'), lay, html] + mock_, capture_output=True, text=True)
    if r.returncode == 0 and os.path.isfile(html) and ('theme' in spec or THEME_ARG[0]):   # customer theme: the page in its colours
        MOCKUP_RUN[0] = True
        try: th_, _ = theme_for(spec)
        finally: MOCKUP_RUN[0] = False
        if th_:
            import wss_theme as TH_
            page_ = open(html, encoding='utf8').read()   # read first: open(..., 'w') empties the file
            open(html, 'w', encoding='utf8').write(TH_.apply_mockup(page_, th_))
    look = None
    # the drawing's checks that need no cube values - a caption, title or axis label cut, a frame too small - on the
    # scratch build with the profile's Names, so they come up BEFORE the approval (timing test 2026-11-19: CHECKS: OK,
    # then check-all cut the bridge labels and the approved design had to change)
    look = mockup_look(out, prof, tmpd)
    txt = r.stdout.strip()
    if look: txt = re.sub(r'CHECKS: OK[^\n]*', 'CHECKS: NOT OK - the drawing finds what is cut (the ! lines below)', txt)
    print(txt)
    for l in look: print('! ' + l)
    if look:
        print('  fix: a shorter "labels": {element: "text"} on the panel, a wider layout (1-up / wide+narrow), fewer steps, '
              'or a shorter title - in report.json, then draw the mockup again')
    ok = r.returncode == 0 and not look
    print('MOCKUP: %s - %s; the approved geometry = %s (wss_check_all.py --mockup)' % ('OK' if ok else 'FAIL', html, lay))
    return 0 if ok else 1


MOCK_LOOK = ('text cut', 'axis labels', 'frame cut', 'icon', 'white space')


def mockup_look(wss, prof, tmpd):
    """the look checks of wss_render.py that do not depend on cube values, on a compiled scratch file: captions come from
    the profile's Name attributes (wss_formula_test.py evaluates them offline), the cube values stay empty."""
    pp = os.path.join(tmpd, 'profile.json'); json.dump(prof, open(pp, 'w', encoding='utf8'), ensure_ascii=False)
    ftd = os.path.join(tmpd, 'ft')
    for mode in ('extract', 'check'):
        subprocess.run([sys.executable, '-I', '-B', os.path.join(HERE, 'wss_formula_test.py'), mode, wss, pp, ftd], capture_output=True, text=True)
    vals = os.path.join(ftd, 'values.json')
    if not os.path.isfile(vals):
        return ['the formula test did not finish on the scratch build - the captions (Names) are unknown, so cut labels cannot be '
                'checked; run wss_formula_test.py extract / check on it to see why']
    args = [sys.executable, '-I', '-B', os.path.join(HERE, 'wss_render.py'), wss, os.path.join(tmpd, 'look.png'), '--profile', pp] + \
           (['--values', vals] if os.path.isfile(vals) else [])
    r = subprocess.run(args, capture_output=True, text=True)
    if 'LOOK:' not in r.stdout:
        return ['the drawing did not finish (%s)' % ((r.stderr.strip().splitlines() or ['no output'])[-1][:140])]
    out = []
    for l in r.stdout.splitlines():
        mm = re.match(r'(ERROR|WARN)\s+(.*look: (%s) - .*)' % '|'.join(MOCK_LOOK), l)
        if mm: out.append(mm.group(2))
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 3 or a[0] in ('-h', '--help'): print(__doc__); sys.exit(0)
    spec = json.load(open(a[0], encoding='utf8')); prof = json.load(open(a[1], encoding='utf8'))
    SPEC_DIR[0] = os.path.dirname(os.path.abspath(a[0]))   # D28: a custom panel's "html" next to the report json
    if '--theme' in a:   # customer theme (opt-in): a path from the current folder
        if a.index('--theme') + 1 >= len(a): print('ERROR spec: --theme needs the path of a theme.json'); sys.exit(1)
        THEME_ARG[0] = os.path.abspath(a[a.index('--theme') + 1])
    try:
        if a[2] == '--mockup': rc = mockup(spec, prof, a[3])
        else: rc = compile_report(spec, prof, a[2], '--check-only' in a)
    except SpecError as e:
        print('ERROR spec: %s' % e); print('COMPILE: FAIL'); rc = 1
    sys.exit(rc)
