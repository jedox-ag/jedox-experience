#!/usr/bin/env python3
"""3.0.0 (Round H, design intelligence, 2026-12-02): the design check of a report.json - one fast call, no agent.

wss_compile.brief_check calls check() for every brief that records its screen design (report intelligence step 2b):
    "brief": {..., "page_type": "monitor" | "report" | "plan" | "explore",
              "pattern": "<a pattern of references/report-intelligence/references/screen-patterns.md>" | "user",
              "pattern_reason": "<one line: why this screen for this job>",
              "user_layout": "<the user's own words>"   (only with "pattern": "user")}
A brief without "page_type" and "pattern" (every report.json written before 2026-12-02) is not checked - it compiles as
before. ERROR = the screen cannot serve its job (it is refused like any spec error); WARN = a design rule is broken, the
build goes on and the build and its mockup run print it; INFO = a better fit exists. With "pattern": "user" the user's layout is built
exactly: its structure rules are only WARN / INFO, a wrong chart (rule D10) stays an ERROR.

Rules (DESIGN_RESEARCH_Playbook A-F, import feedback F1-F15):
  D1  page type known                         D2  pattern known, its page type, a reason; "user" needs "user_layout"
  D3  the pattern's skeleton (e.g. plan-entry: the entry grid in the first content row)
  D4  a KPI row holds 4-6 cards (7-12 = balanced rows); 1-3 = ERROR (F2, A6), a WARN on a Plan page (the plan's totals);
      a KPI chain ("kpi_chain": true, finalise) is a short row on purpose - not checked
  D5  top-down order: no table-only row above every chart row on a Monitor / Report page (A2; not statement / plan-review) WARN
  D6  one screen: at most 3 content rows on screen at once below the KPIs on a Monitor page (A3; views count apart) WARN
  D7  no twins: two cards of one row never use the same chart type or family (F1, B1)          ERROR (two bridges: WARN)
  D8  a chart type at most once per report (F6; charts of different views are never on screen together) WARN
  D9  the same members in two cards only with another measure (F8)                                 WARN
  D10 no meaningless chart: stacked / stacked100 of versions, a doughnut of more than 6 parts (F4, B8) ERROR
  D11 no KPI-look HTML tiles under a native KPI row (F12)                                          WARN
  D12 a Plan page holds an entry grid (plan-review: a read-only grid; simulate-decide: the What-If) and at most 2 charts (E1) ERROR
  D13 an entry grid on a Monitor / Report / Explore page (E1: input pages are separate)          WARN
  D14 visual balance: chart rows within 1.25x of each other's height (a table / grid row sizes by its content); the narrow card of a wide+narrow row holds
      compact content (F14); Round J: the narrow cards of a split row too, and no chart by month in a 4-up card       WARN
  D15 a chart's title names its measure (C1)                                                        WARN
  D16 native first (user 12-03): a widget where Jedox draws the same chart natively - the trend widget (a line of the
      version and the comparison by month) or the donut (a doughnut); not on a widget page (build style 3)          WARN
Set check (F11, F6): python3 -I wss_design.py --set A.json B.json ... - no two reports of a set share a row structure
(ERROR); a chart type in more than a third of a set of 3+ (WARN).
Not checkable before the build, so not here (review step 8 of report intelligence): F9 data-aware encoding - the
members' values are only read by the build's formula test."""
import json, os, re, sys

PAGE_TYPES = ('monitor', 'report', 'plan', 'explore')
NATIVE = ('column', 'bar', 'stacked', 'stacked100', 'line', 'area', 'doughnut', 'pie', 'waterfall', 'heatmap',
          'column_line', 'bubble')   # Round G+J (opt-in): the native combo and bubble (wss_native.py)
FAMILY = {'bar': 'bar', 'column': 'bar', 'line': 'line', 'area': 'line', 'trend': 'line', 'stacked': 'stack', 'stacked100': 'stack',
          'doughnut': 'part', 'pie': 'part', 'column_line': 'combo', 'bubble': 'scatter'}   # G+J: the native combo = the combo widget's form
COMPACT_NARROW = ('doughnut', 'pie', 'bullet', 'gauge', 'progress', 'commentary', 'kpi_tiles', 'funnel', 'table', 'treemap', 'sunburst', 'radar',
                  'donut', 'insight', 'kpi_stack')   # Round I: the donut has its narrow vertical mode (the ranked list needs 400 px)
NOT_CHARTS = ('table', 'input', 'planner', 'attributes', 'commentary', 'custom', 'whatif', 'kpi_stack')
PART = ('doughnut', 'pie', 'stacked', 'stacked100', 'treemap', 'sunburst')
# D16 (finalise, user 12-03): native whenever Jedox has the chart - widget type -> the native chart that draws the same
NATIVE_TWIN = {'trend': 'line (the version and the comparison by month)', 'donut': 'doughnut (2-6 parts, its legend)',
               'combo': 'column_line (columns + a line on a second axis, Round G+J)'}


def _member_x(p):
    x = p.get('x')
    return x if isinstance(x, dict) else None


def _has(rows, pred):
    return any(pred(p) for r in rows for p in r.get('panels') or [] if isinstance(p, dict))


def _first(rows):
    return [p for p in (rows[0].get('panels') or []) if isinstance(p, dict)] if rows else []


def _t(p): return p.get('type')


MONTH_CAPABLE = ('column', 'bar', 'stacked', 'stacked100', 'line', 'area', 'combo', 'small_multiples', 'heatmap', 'column_line')


def _months_chart(p):   # a chart by month: a native chart on the months axis, or a widget that always draws months
    return (_t(p) in MONTH_CAPABLE and p.get('x', 'months') == 'months') or _t(p) in ('trend', 'scurve', 'range_band', 'capacity', 'control_chart')


def _views(r):
    v = r.get('view')
    return None if v is None else set(v if isinstance(v, list) else [v])


def _together(ra, rb):   # two rows on screen at the same time: either shows always, or they share a view
    a, b = _views(ra), _views(rb)
    return a is None or b is None or bool(a & b)


def _on_screen(R):   # the most content rows on screen at once (rows without a view + the largest view)
    vs = {v for r in R for v in (_views(r) or ())}
    return max([sum(1 for r in R if _views(r) is None or v in _views(r)) for v in vs] or [len(R)])


# pattern id -> (page types, one line for the error, a predicate over the content rows that is True when the skeleton holds)
PATTERNS = {
    'exec-glance': (('monitor',), 'a KPI row and at least one chart, no entry grid',
                    lambda s, R: bool(s.get('kpis')) and _has(R, lambda p: _t(p) not in NOT_CHARTS) and not _has(R, lambda p: _t(p) == 'input')),
    'monitor-status': (('monitor',), 'a KPI row, a status table and a chart',
                       lambda s, R: bool(s.get('kpis')) and _has(R, lambda p: _t(p) == 'table') and _has(R, lambda p: _t(p) not in NOT_CHARTS)),
    'variance-investigate': (('report',), 'a bridge (waterfall) or a variance table in the first content row',
                             lambda s, R: any(_t(p) in ('waterfall', 'ibcs_variance') or (_t(p) == 'table' and p.get('variance')) for p in _first(R))),
    'statement': (('report',), 'the statement table (a tree) in the first content row',
                  lambda s, R: any(_t(p) == 'table' and isinstance(p.get('rows'), dict) and p['rows'].get('root') for p in _first(R))),
    'forecast-outlook': (('report', 'monitor'), 'a chart by month (actual and forecast) in the first content row',
                         lambda s, R: any(_months_chart(p) for p in _first(R))),
    'ranking-performance': (('explore', 'report'), 'a chart over members (bar, pareto, slope, IBCS variance) and a member table',
                            lambda s, R: _has(R, lambda p: _member_x(p) is not None or _t(p) in ('pareto', 'slope', 'ibcs_variance', 'tabs'))
                            and _has(R, lambda p: _t(p) == 'table')),
    'structure-mix': (('explore', 'report'), 'a part-of-whole chart (doughnut, stacked, treemap, sunburst)',
                      lambda s, R: _has(R, lambda p: _t(p) in PART)),
    'flow-pipeline': (('report', 'monitor'), 'a stage chart (funnel or bar in the stage order)',
                      lambda s, R: _has(R, lambda p: _t(p) in ('funnel', 'bar'))),
    'capacity-fit': (('report', 'monitor'), 'demand against capacity by month',
                     lambda s, R: _has(R, lambda p: _t(p) == 'capacity' or _months_chart(p))),
    'simulate-decide': (('plan', 'explore'), 'the What-If simulator or a driver grid',
                        lambda s, R: _has(R, lambda p: _t(p) in ('whatif', 'input', 'planner'))),
    'plan-entry': (('plan',), 'the entry grid in the first content row',
                   lambda s, R: any(_t(p) in ('input', 'planner') for p in _first(R))),
    'plan-topdown': (('plan',), 'an entry grid on the upper levels and the gap beside or below it',
                     lambda s, R: _has(R, lambda p: _t(p) in ('input', 'planner'))),
    'plan-review': (('plan', 'report'), 'the read-only grid with the variance against the submitted version',
                    lambda s, R: _has(R, lambda p: _t(p) == 'table' and p.get('variance'))),
}


def _say(m, level, text, user):
    """ERROR -> m.err; WARN -> m.warn_spec; with the user's own layout a structure ERROR is only a WARN."""
    if level == 'ERROR' and user: level = 'WARN'; text += ' (the user\'s own layout - built as asked; say so in the delivery)'
    if level == 'ERROR': m.err.append('design: ' + text)
    elif level == 'WARN': m.warn_spec = getattr(m, 'warn_spec', []) + ['design: ' + text]
    else: m.design_info = getattr(m, 'design_info', []) + [text]


def recorded(b):
    """True when the brief records its screen design (step 2b) - only then is the design checked."""
    return isinstance(b, dict) and ('page_type' in b or 'pattern' in b)


def check(m, spec, b):
    """the brief-level and spec-level rules D1-D13, D15 (D14 needs the built row heights: check_balance)."""
    pt, pat = b.get('page_type'), b.get('pattern')
    if pt not in PAGE_TYPES:
        m.err.append('design: "page_type" is one of %s (report intelligence step 2b - Monitor: read at a glance, Report: read '
                     'and explain, Plan: type the plan, Explore: find out why)' % ' / '.join(PAGE_TYPES)); return
    if not isinstance(pat, str) or (pat != 'user' and pat not in PATTERNS):   # a list / number: the message, not a traceback
        m.err.append('design: "pattern" "%s" is no screen pattern - one of %s, or "user" with "user_layout" (the user\'s own words) - '
                     'report-intelligence references/screen-patterns.md' % (pat, ', '.join(sorted(PATTERNS)))); return
    if not isinstance(b.get('pattern_reason'), str) or not b['pattern_reason'].strip():
        m.err.append('design: "pattern_reason" is the one line that says why this screen fits the user\'s job (the mockup shows it)')
    user = pat == 'user'
    if user and (not isinstance(b.get('user_layout'), str) or not b['user_layout'].strip()):
        m.err.append('design: "pattern": "user" needs "user_layout" - the user\'s own words for the layout, built exactly'); return
    R = [r for r in spec.get('rows') or [] if isinstance(r, dict)]
    if not user:
        types_, what_, pred_ = PATTERNS[pat]
        if pt not in types_:
            m.err.append('design: the pattern %s is a %s page, the brief says "%s" - pick the pattern by the job (screen-patterns.md)'
                         % (pat, ' or '.join(types_), pt))
        elif not pred_(spec, R):
            m.err.append('design: the pattern %s needs %s - build its skeleton (screen-patterns.md) or pick the pattern that fits '
                         'these rows' % (pat, what_))
    nk = len([k for k in spec.get('kpis') or [] if not (isinstance(k, dict) and k.get('_stack'))])   # finalise: a kpi_stack's cards are no KPI row
    if 1 <= nk <= 3 and not spec.get('kpi_chain'):   # D4 - on a Plan page the totals of the plan are context: a WARN; a KPI chain is a short row on purpose
        _say(m, 'ERROR' if pt != 'plan' else 'WARN', 'a KPI row of %d card(s) leaves its band mostly empty - a KPI row holds 4-6 cards: '
             'add the KPI the brief\'s questions ask for (never a filler), or show the %d number(s) in a chart or table instead' % (nk, nk), user)
    panels = [(ri, pi, p) for ri, r in enumerate(R) for pi, p in enumerate(r.get('panels') or []) if isinstance(p, dict)]
    charts = [(ri, pi, p) for ri, pi, p in panels if _t(p) not in NOT_CHARTS]
    if pt in ('monitor', 'report') and pat not in ('statement', 'plan-review'):   # D5 (a statement is its table first)
        first_chart = min([ri for ri, _, _ in charts] or [None]) if charts else None
        tbl_rows = [ri for ri, r in enumerate(R) if r.get('panels') and all(isinstance(p, dict) and _t(p) == 'table' for p in r['panels'])]
        if first_chart is not None and tbl_rows and min(tbl_rows) < first_chart:
            _say(m, 'WARN', 'row %d is a table above every chart - a %s page reads top down: the answer (KPIs, a chart) first, the '
                 'detail below' % (min(tbl_rows) + 1, pt.capitalize()), user)
    if pt == 'monitor' and _on_screen(R) > 3:   # D6 - rows of different views are never on screen together
        _say(m, 'WARN', 'a Monitor page is read at a glance on one screen - %d content rows at once; keep 3 and move the rest to a '
             'second report (a navigation button) or behind a View toggle' % _on_screen(R), user)
    for ri, r in enumerate(R):   # D7
        seen = {}
        for pi, p in enumerate(r.get('panels') or []):
            if not isinstance(p, dict) or _t(p) in NOT_CHARTS: continue
            f = FAMILY.get(_t(p), _t(p))
            if f in seen:   # two bridges cannot be merged (no tabbed bridge): a WARN
                _say(m, 'ERROR' if f != 'waterfall' else 'WARN', 'row %d: cards %d and %d are both %s charts - two cards side by side '
                     'answer in different forms; when they answer the same kind of question, merge them into one chart (tabs or both '
                     'series)' % (ri + 1, seen[f] + 1, pi + 1, f), user)
            seen.setdefault(f, pi)
    cnt = {}
    for ri, pi, p in charts: cnt.setdefault(str(_t(p)), []).append((ri, pi))
    for t, w0 in sorted(cnt.items()):   # D8 - only charts that are on screen together (views)
        w = ['r%dp%d' % (ri + 1, pi + 1) for ri, pi in w0 if any(_together(R[ri], R[rj]) for rj, _ in w0 if (rj, _) != (ri, pi))]
        if len(w) > 1:
            _say(m, 'WARN', 'the "%s" chart is used %d times (%s) - one chart type at most once per report; the chart catalogue row '
                 'offers others for the same question' % (t, len(w), ', '.join(w)), user)
    sig = {}
    for ri, pi, p in charts:   # D9
        x = _member_x(p)
        if not x: continue
        k = (str(x.get('dim')), json.dumps(x.get('elements') or [], sort_keys=True, default=str))
        if k in sig and sig[k][1] == p.get('measure'):
            _say(m, 'WARN', 'r%dp%d and r%dp%d show the same %s members with the same measure - one card per view of the members; '
                 'another measure or another dimension for the second' % (sig[k][0][0] + 1, sig[k][0][1] + 1, ri + 1, pi + 1, k[0]), user)
        sig.setdefault(k, ((ri, pi), p.get('measure')))
    for ri, pi, p in charts:   # D10 - a wrong chart stays an ERROR with the user's layout too
        what = 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))
        ser = p.get('series') if isinstance(p.get('series'), list) else ['version']
        if _t(p) in ('stacked', 'stacked100') and len(ser) > 1:
            m.err.append('design: %s stacks the versions (%s) over its members - the shares of versions mean nothing; stack the members '
                         'of one version (one series), or show the versions side by side (column)' % (what, ', '.join(str(x) for x in ser)))
        x = _member_x(p)
        if _t(p) in ('doughnut', 'pie') and x and isinstance(x.get('elements'), list) and len(x['elements']) > 6:
            m.err.append('design: %s is a doughnut of %d parts - a doughnut reads 2-5 parts of one whole (at most 6); a sorted bar shows '
                         'more' % (what, len(x['elements'])))
    if nk and any(_t(p) == 'kpi_tiles' for _, _, p in panels):   # D11
        _say(m, 'WARN', 'a KPI tiles widget under the native KPI row - headline numbers are native KPI cards; show a member breakdown '
             'as a chart (bars, doughnut, dumbbell) or a table', user)
    n_in = sum(1 for _, _, p in panels if _t(p) in ('input', 'planner'))
    if pt == 'plan':   # D12
        sim = pat == 'simulate-decide' and any(_t(p) == 'whatif' for _, _, p in panels)
        if not n_in and pat != 'plan-review' and not sim:
            _say(m, 'ERROR', 'a Plan page holds the entry grid the user types into - add it, or the page is a Report', user)
        if len(charts) > 2:
            _say(m, 'ERROR', 'a Plan page shows the grid, its context and at most 2 charts (the effect of the input) - %d charts; move '
                 'the analysis to a Report page' % len(charts), user)
    elif n_in:   # D13
        _say(m, 'WARN', 'an entry grid on a %s page - input pages are separate from reporting pages (page_type "plan")' % pt.capitalize(), user)
    names = (m.prof.get('names') or {}).get(getattr(m, 'mdim', None)) or {}
    for ri, pi, p in charts:   # D15
        mm = p.get('measure')
        if not isinstance(mm, str) or not isinstance(p.get('title'), str): continue
        nm = str(names.get(mm) or mm)
        if not re.search(r'(?i)(?<![0-9A-Za-z])(%s|%s)(?![0-9A-Za-z])' % (re.escape(mm), re.escape(nm)), p['title']):
            _say(m, 'WARN', 'row %d panel %d: the title "%s" does not name its measure (%s) - a card title says what it shows ("%s by '
                 'Month")' % (ri + 1, pi + 1, p['title'], nm, nm), user)
    style_ = str(b.get('build_style') or '').strip().lower()
    if style_ not in ('3', 'widget page', 'html widget page'):   # D16 - native first
        for ri, pi, p in charts:
            if _t(p) in NATIVE_TWIN:
                _say(m, 'WARN', 'row %d panel %d (%s) is the %s widget - Jedox draws this chart natively: a native %s; a widget only for '
                     'what native cannot draw (references/chart-catalogue.md, *Native first*)' % (ri + 1, pi + 1, p.get('title'), _t(p),
                                                                                                    NATIVE_TWIN[_t(p)]), user)
    m.design = {'page_type': pt, 'pattern': pat, 'reason': str(b.get('pattern_reason') or '').strip(),
                'user_layout': str(b.get('user_layout') or '').strip() if user else None}


def check_balance(m, spec, info):
    """D14 on the built row heights (wss_layout.build info["rows"]: (layout, widths, height))."""
    d = getattr(m, 'design', None)
    if not d: return
    user = d.get('pattern') == 'user'
    rows_ = [r for r in spec.get('rows') or [] if isinstance(r, dict)]
    if len(rows_) != len((info or {}).get('rows') or []): return   # not the built rows (never expected)
    # rows with a chart only: a table or grid row sizes by its content and scrolls (the detail row of a report)
    hs = [h for (_, _, h), r in zip((info or {}).get('rows') or [], rows_)
          if h and any(isinstance(p, dict) and _t(p) not in NOT_CHARTS for p in r.get('panels') or [])]
    if len(hs) >= 2 and max(hs) > 1.25 * min(hs) + 0.5:
        _say(m, 'WARN', 'the chart rows are %s px high - keep one or two heights within 1.25x of each other (an even rhythm, no '
             'massive chart next to a small one)' % ' / '.join(str(h) for h in hs), user)
    for ri, r in enumerate(rows_):
        lay = r.get('layout'); ps = [p for p in r.get('panels') or [] if isinstance(p, dict)]
        if lay in ('split-narrow', 'split-wide', '4-up'):   # Round J (opt-in): the narrow cards of the new layouts
            _j_balance(m, ri, lay, ps, user); continue
        k = {'wide+narrow': 1, 'narrow+wide': 0}.get(lay)
        if k is None or len(ps) < 2: continue
        p = ps[k]
        if _t(p) in NOT_CHARTS or _t(p) in COMPACT_NARROW: continue
        _say(m, 'WARN', 'row %d: the narrow card holds a %s chart - a narrow card fits compact content (a doughnut with its legend, a '
             'short list, a bullet); prefer 2-up for two charts of equal weight' % (ri + 1, _t(p)), user)


def _j_balance(m, ri, lay, ps, user):
    """Round J: a split-narrow row's two stacked narrow cards (and split-wide's narrow card) hold compact content, as the
    narrow card of wide+narrow; a 4-up card (273 px at 1144) holds no chart by month (12 groups squeezed) - members or a
    compact chart."""
    if lay == '4-up':
        for pi, p in enumerate(ps):
            if _months_chart(p):
                _say(m, 'WARN', 'row %d card %d: a 4-up card holds a %s chart by month - 12 groups do not read in a quarter of the row; '
                     'show members (a few bars, a doughnut) or move the months chart to a 2-up / 1-up row' % (ri + 1, pi + 1, _t(p)), user)
        return
    for pi in {'split-narrow': (1, 2), 'split-wide': (2,)}[lay]:
        if pi >= len(ps): continue
        p = ps[pi]
        if _t(p) in NOT_CHARTS or _t(p) in COMPACT_NARROW: continue
        _say(m, 'WARN', 'row %d card %d: the narrow card of the split row holds a %s chart - a narrow card fits compact content (a '
             'doughnut with its legend, a short list, a bullet, a KPI-like chart)' % (ri + 1, pi + 1, _t(p)), user)


def structure(spec):
    """the row structure of a report for the set check: the KPI row's presence + per row its layout and component kinds."""
    kind = lambda t: 'grid' if t in ('input', 'planner') else 'table' if t == 'table' else 'widget' if t in ('whatif', 'commentary', 'custom') else str(t)
    rows = spec.get('rows') if isinstance(spec.get('rows'), list) else []
    return (any(not (isinstance(k, dict) and k.get('_stack')) for k in spec.get('kpis') or []),) + tuple((str(r.get('layout')), tuple(kind(p.get('type')) for p in (r.get('panels') if isinstance(r.get('panels'), list) else []) if isinstance(p, dict)))
                                             for r in rows if isinstance(r, dict))


def check_set(specs):
    """(errors, warnings) of a set of report.json: no two share a row structure (F11); a chart type in more than a third of a
    set of 3 or more (F6)."""
    err, warn = [], []
    by = {}
    for n, s in specs:
        by.setdefault(structure(s), []).append(n)
    for st, ns in by.items():
        if len(ns) > 1:
            err.append('%s share one row structure (%s) - every report of a set gets its own screen (screen-patterns.md)' % (' and '.join(ns), _show(st)))
    ins = [n for n, s in specs if any(isinstance(p, dict) and p.get('type') == 'insight' for r in (s.get('rows') if isinstance(s.get('rows'), list) else [])
                                      if isinstance(r, dict) for p in (r.get('panels') if isinstance(r.get('panels'), list) else []))]
    if len(ins) > 1:   # Round I: the insight panel is the set's one headline panel (F11: the hero at most once per set)
        warn.append('the insight panel is in %d reports (%s) - at most once in a set; the other reports answer in other forms' % (len(ins), ', '.join(ins)))
    if len(specs) >= 3:
        use = {}
        for n, s in specs:
            rows = s.get('rows') if isinstance(s.get('rows'), list) else []
            for t in {str(p.get('type')) for r in rows if isinstance(r, dict) for p in (r.get('panels') if isinstance(r.get('panels'), list) else [])
                      if isinstance(p, dict) and p.get('type') not in NOT_CHARTS}:
                use.setdefault(t, []).append(n)
        for t, ns in sorted(use.items()):
            if len(ns) * 3 > len(specs):
                warn.append('the "%s" chart is in %d of %d reports (%s) - at most a third of a set unless its question demands it' % (t, len(ns), len(specs), ', '.join(ns)))
    return err, warn


def _show(st):
    return ('KPI row · ' if st[0] else '') + ' · '.join('%s: %s' % (l, '+'.join(k)) for l, k in st[1:])


def main(a):
    if len(a) < 2 or a[0] != '--set':
        print(__doc__); return 0
    specs = [(os.path.basename(f), json.load(open(f, encoding='utf8'))) for f in a[1:]]
    err, warn = check_set(specs)
    for n, s in specs: print('  %-28s %s' % (n, _show(structure(s))))
    for w in warn: print('WARN set: ' + w)
    for e in err: print('ERROR set: ' + e)
    print('DESIGN SET: %s - %d report(s), %d structure(s)' % ('FAIL' if err else 'PASS', len(specs), len({structure(s) for _, s in specs})))
    return 1 if err else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
