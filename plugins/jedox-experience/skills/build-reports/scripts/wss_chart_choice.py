#!/usr/bin/env python3
"""3.0.0 (2026-12-01): the chart of every question comes from the chart catalogue
(references/report-intelligence/references/chart-catalogue.md - the same rows; tests/test_chart_choice.py compares the two).
wss_compile.brief_check calls check() for every brief whose report shows a chart (a small module: a standard build
stays as fast). A question records the catalogue row it asks and the types picked from it:
{"id": "Q2", "text": ..., "asks": "What matters most?", "charts": ["pareto"]}, the brief its "build_style".
A report.json written before 2026-12-01 records nothing: it is refused until its choices are recorded, or the user
waives it ("chart_choice_waived": "<the user's reason>" in the brief - shown as INFO). The maintainers' test suites
run their older specs with JX_LEGACY_BRIEFS=1."""
import os, re

CATALOGUE = (
    ('Are we on target?', ('bullet', 'gauge', 'progress', 'kpi_tiles')),
    ('How is it moving over time?', ('trend', 'line', 'area', 'column', 'column_line', 'combo', 'small_multiples', 'scurve', 'range_band')),
    ('How does it compare with the comparison?', ('trend', 'tabs', 'ibcs_variance', 'waterfall', 'column', 'bar', 'dumbbell', 'insight')),
    ('What matters most?', ('pareto', 'ibcs_variance', 'bar', 'column', 'tabs', 'slope', 'ranked', 'dumbbell')),
    ('What is it made of?', ('doughnut', 'stacked100', 'stacked', 'treemap', 'sunburst', 'orgchart', 'donut')),
    ('How does it flow?', ('funnel',)),
    ('How are things spread, and how do they relate?', ('heatmap', 'bubble', 'scatter', 'quadrant', 'distribution', 'butterfly')),
    ('Is the process stable?', ('control_chart', 'calendar_heatmap')),
    ('Do plan and capacity fit?', ('capacity',)),
    ('How do options compare?', ('whatif', 'radar')),
)
NATIVE_CHARTS = ('column', 'bar', 'stacked', 'stacked100', 'line', 'area', 'doughnut', 'waterfall', 'heatmap',
                 'column_line', 'bubble')   # Round G+J (2026-12-03): the native combo and bubble (wss_native.py)
CHART_ALIAS = {'pie': 'doughnut'}
BUILD_STYLES = {'1': 'native', 'native': 'native', 'native only': 'native',
                '2': 'native+widgets', 'native+widgets': 'native+widgets', 'native + widgets': 'native+widgets',
                '3': 'widget page', 'widget page': 'widget page', 'html widget page': 'widget page'}


def _ask_key(t):
    return re.sub(r'\s+', ' ', str(t or '')).strip().rstrip('?').strip().lower()


def chart_panel_types(g1_types):
    """every panel "type" that is a chart (a native dchart or a certified chart widget) - tables, planning grids, the
    Planner, the Auto Commentary and a custom widget are no catalogue charts."""
    return set(NATIVE_CHARTS) | set(CHART_ALIAS) | {'trend', 'tabs', 'whatif'} | set(g1_types)


def check(m, spec, b, qs, g1_types):
    """3.0.0 (2026-12-01): a NEW brief records, per question, the catalogue question it answers and the chart types picked
    from that row: {"id": "Q2", "text": ..., "asks": "What matters most?", "charts": ["pareto"]} ("asks" may list rows;
    "build_style": "native" | "native+widgets" | "widget page" on the brief). Refused: a row the catalogue does not
    have, a type its row(s) do not offer, a widget in a native-only build, and every chart panel whose type its
    question(s) do not record - the chart comes from the catalogue by the question, never from a recipe or a habit."""
    rows = {_ask_key(q_): (q_, ts) for q_, ts in CATALOGUE}
    style = b.get('build_style')
    if style is not None:
        style = BUILD_STYLES.get(str(style).strip().lower())
        if style is None:
            m.err.append('brief: "build_style" is "native" (1), "native+widgets" (2) or "widget page" (3) - the answer to *Which build style*')
    widgets = chart_panel_types(g1_types) - set(NATIVE_CHARTS) - set(CHART_ALIAS)
    rec = {}
    for q in qs:
        if 'asks' not in q and 'charts' not in q: continue
        asks = q.get('asks'); charts = q.get('charts')
        asks_l = asks if isinstance(asks, list) else [asks] if isinstance(asks, str) else None
        if not asks_l or not all(isinstance(a, str) and a.strip() for a in asks_l):
            m.err.append('brief: %s "asks" is the catalogue question it answers ("What matters most?") or a list of them - '
                         'report-intelligence references/chart-catalogue.md' % q['id']); continue
        bad = [a for a in asks_l if _ask_key(a) not in rows]
        if bad:
            m.err.append('brief: %s "asks" "%s" is no question of the chart catalogue - one of: %s'
                         % (q['id'], bad[0], ' | '.join(q_ for q_, _ in CATALOGUE))); continue
        if not isinstance(charts, list) or not charts or not all(isinstance(t, str) and t.strip() for t in charts):
            m.err.append('brief: %s "charts" lists the chart types picked from its catalogue row(s) (%s)'
                         % (q['id'], ', '.join(dict.fromkeys(t for a in asks_l for t in rows[_ask_key(a)][1])))); continue
        offer = [t for a in asks_l for t in rows[_ask_key(a)][1]]
        got = [CHART_ALIAS.get(t.strip().lower(), t.strip().lower()) for t in charts]
        off = [t for t in got if t not in offer]
        if off:
            m.err.append('brief: %s "charts" lists "%s", which its catalogue row "%s" does not offer (it offers: %s) - pick from the '
                         'row, or record the row that offers it' % (q['id'], off[0], '" / "'.join(rows[_ask_key(a)][0] for a in asks_l),
                                                                   ', '.join(dict.fromkeys(offer)))); continue
        if style == 'native':
            wd = [t for t in got if t in widgets]
            if wd:
                nat = [t for t in dict.fromkeys(offer) if t in NATIVE_CHARTS]
                m.err.append('brief: build style "native" (native components only) - %s records the widget "%s"; pick a native chart of '
                             'the same row (%s) or build style 2 (native + widgets)' % (q['id'], wd[0], ', '.join(nat) or 'none - say so to the user'))
                continue
        rec[q['id']] = set(got)
    kinds = chart_panel_types(g1_types)
    old_hint = [0]   # the hint for a report.json written before the record existed - once
    for ri, row in enumerate(spec.get('rows') or []):
        for pi, p in enumerate(row.get('panels') or []):
            t = p.get('type')
            if t not in kinds: continue
            t = CHART_ALIAS.get(t, t)
            what = 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))
            if style == 'native' and t in widgets:
                m.err.append('brief: %s is the widget "%s", but the build style is "native" (native components only)' % (what, t)); continue
            qq = p.get('q') if isinstance(p.get('q'), list) else [p.get('q')]
            qq = [x for x in qq if isinstance(x, str)]
            if any(t in rec.get(x, ()) for x in qq): continue
            have = sorted({c for x in qq for c in rec.get(x, ())})
            hint = ''
            if not rec and not old_hint[0]:   # nothing recorded at all: an older report.json - said once
                old_hint[0] = 1
                hint = (' (a report.json written before 2026-12-01: record its choices the same way, or - only on the user\'s word - '
                        '"chart_choice_waived": "<the user\'s reason>" in the brief)')
            m.err.append('brief: %s is a "%s" chart for %s, but %s - pick every chart from the chart catalogue by the question it answers '
                         '(report-intelligence references/chart-catalogue.md) and record it on the question: "asks": "<the catalogue '
                         'question>", "charts": ["%s"]%s' % (what, t, ', '.join(qq) or 'no question',
                                                             ('the brief records only %s there' % ', '.join(have)) if have else 'the brief records no catalogue choice for it', t, hint))


# 3.0.0 (Round H, 2026-12-02): the BEST FIT by the data's shape (chart-catalogue.md, *Best fit*). Only for a brief that
# records its screen design (wss_design.recorded); it never blocks - a pick that ignores a better fit is an INFO line.
FIT_RULES = {
    'time-horizontal': 'months run horizontally - a column or line chart, never horizontal bars (IBCS: time horizontal, structure vertical)',
    'many-members': 'more than 20 members - a Top-N bar or a Pareto, never all of them in one chart',
    'few-for-ibcs': 'fewer than 5 members - IBCS variance bars need 5 or more; a column pair with labels or a bullet reads better',
    'one-part': 'a doughnut of one part shows nothing - a KPI card or a bar',
    'deep-hierarchy': 'parts of a whole over a hierarchy of 3+ levels - a treemap or sunburst (build style 2) shows every level',
    'two-units': 'two measures of different scale on one axis - a combo (columns + a line on a second axis: natively column_line)',
    'parts-small': '2-6 parts of one whole at one period - a doughnut or a sorted bar',
}


def _members(m, p):
    x = p.get('x')
    if isinstance(x, dict) and isinstance(x.get('elements'), list) and x['elements']: return len(x['elements']), x.get('dim'), x['elements']
    by = p.get('by') if isinstance(p.get('by'), dict) else None   # IBCS variance, Pareto, tabs bars: "by": {"dim", "elements"}
    if by and isinstance(by.get('elements'), list) and by['elements']: return len(by['elements']), by.get('dim'), by['elements']
    r = p.get('rows') if isinstance(p.get('rows'), dict) else None
    if r and isinstance(r.get('elements'), list) and r['elements']: return len(r['elements']), r.get('dim'), r['elements']
    return None, (x or {}).get('dim') if isinstance(x, dict) else None, []


def _depth(m, dim, els):
    h = (m.prof.get('hierarchy') or {}).get(dim) or {}
    def d(e, k=0):
        kids = (h.get(e) or {}).get('children') or []
        return k if not kids or k > 6 else max(d(c, k + 1) for c in kids)
    return max([d(e) for e in els] or [0]) + 1 if h else 0


def best_fit(m, spec, b, qs):
    """INFO lines (m.design_info) where a chart panel ignores a better fit for its data's shape; "fit": "<rule id>" on a
    question records the rule the pick follows (an unknown id is a spec ERROR)."""
    for q in qs:
        f = q.get('fit')
        if f is not None and (not isinstance(f, str) or f not in FIT_RULES):
            m.err.append('brief: %s "fit" "%s" is no best-fit rule - one of %s (chart-catalogue.md, *Best fit*)' % (q['id'], f, ', '.join(sorted(FIT_RULES))))
    style = BUILD_STYLES.get(str(b.get('build_style') or '').strip().lower())
    out = []
    for ri, row in enumerate(spec.get('rows') or []):
        for pi, p in enumerate(row.get('panels') or []):
            if not isinstance(p, dict): continue
            t = CHART_ALIAS.get(p.get('type'), p.get('type'))
            if t in ('table', 'input', 'planner', 'attributes', 'commentary', 'custom', 'whatif', 'kpi_stack', None): continue
            where = 'r%dp%d (%s, %s)' % (ri + 1, pi + 1, p.get('title'), t)
            n, dim, els = _members(m, p)
            rule = None
            if p.get('x', 'months') == 'months' and t == 'bar': rule = 'time-horizontal'
            elif n is not None and n > 20 and t in ('column', 'bar', 'doughnut', 'stacked', 'stacked100'): rule = 'many-members'
            elif n is not None and n < 5 and t == 'ibcs_variance': rule = 'few-for-ibcs'
            elif n == 1 and t == 'doughnut': rule = 'one-part'
            elif t == 'doughnut' and style != 'native' and isinstance(dim, str) and _depth(m, dim, [e for e in els if isinstance(e, str)]) >= 3: rule = 'deep-hierarchy'
            if rule: out.append('%s: %s - rule %s' % (where, FIT_RULES[rule], rule))
    m.design_info = getattr(m, 'design_info', []) + ['chart fit: ' + x for x in out]
