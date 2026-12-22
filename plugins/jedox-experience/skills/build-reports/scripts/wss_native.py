#!/usr/bin/env python3
"""3.0.0 Round G+J (2026-12-03) - native Jedox chart techniques copied from Jedox professional-services set
(15 .wss, plan section 2.f P8-P12 + F3). Opt-in only: wss_compile.py imports this file only when a report.json uses one of
the keys below (a standard report never parses it). The compiler sets C (itself) before the first call. Keys, limits
and refusals: references/native-charts.md.

  native combo     {"type": "column_line", "measure": M, "line": L, "x": "months" | {"dim", "elements"}, "series":
                   ["version"(, "comparison")]} - dcColumnClustered: the version as columns, the comparison as a line on
                   the same axis, L (the version) as a dashed line on a SECOND axis (Executive_Dashboard chEbitdaTrend)
  ◆ markers        "compare": "markers" on a column / bar / column_line panel - the comparison drawn as diamonds on the
                   version's bars (a line series, lineWidth 0, diamond r6: Actuals_and_Variance _ch12)
  native bubble    {"type": "bubble", "measures": [X, Y, SIZE], "by": {"dim", "elements": [3-15]}, "average": true |
                   "<element>"} - dcBubble, the average highlighted pink (Executive_Dashboard chOfficeMatrix)
  stacked bridge   "bridge": "stacked" on a waterfall panel - the same points as dcColumnStacked: an invisible base +
                   increase / decrease / total (Finance_Dashboard chBridge)
                   "zoom": true (with "bridge": "stacked", 2026-12-16): the columns start at a floor just under the
                   smallest running total, so small steps between two large totals are readable; the value axis is
                   hidden and every category label carries its real value ("Actual 2025 24.8M", "Portland +0.2M");
                   the floor is 0 (no zoom) when a running total is 0 or below
  clean bars       "look": "clean" on a column / bar / column_line panel, or "chart_look": "clean" on the report - data
                   labels in M / K, no grid, the reference reports' pointPadding / groupPadding
  heat table       "heat": {"bands": [b1, b2, b3, b4], "labels": [5 texts], "caption": TEXT} on a months tree table of a
                   ratio / average measure - each month cell coloured by its distance to the tree's top row (the
                   total) and a 5-step legend chip row of Labels (Executive_Dashboard lgHeat*); the bands come from the
                   user, never assumed
The native bar order (every "bar": its members top-down, as tables and widgets list them) is in wss_compile.bar_top_down."""
import json, os, re
C = None
NX_TYPES = ('column_line', 'bubble')
NAVY, PINK, INK, MUTED, WHITE = '#20355F', '#ED1979', '#212B36', '#6E7881', '#FFFFFF'
UP, DOWN = '#16A34A', '#DC2626'
SRC = '../components/native/'   # relative to assets/skeletons (the compiler's copy() joins SKEL and src)
LIB = {
    'chart_column_line': {'src': SRC + 'Executive_Dashboard.wss', 'name': 'chEbitdaTrend', 'kind': 'dcColumnClustered'},
    'chart_column_markers': {'src': SRC + 'Actuals_and_Variance.wss', 'name': '_ch12', 'kind': 'dcColumnClustered'},
    'chart_bubble': {'src': SRC + 'Executive_Dashboard.wss', 'name': 'chOfficeMatrix', 'kind': 'dcBubble'},
    'chart_bridge': {'src': SRC + 'Finance_Dashboard.wss', 'name': 'chBridge', 'kind': 'dcColumnStacked'},
}
LOOKS = ('clean', 'default')
OPT_TYPES = ('column', 'bar', 'column_line')   # "compare" / "look"
# the reference reports' diff_hc_conf paddings (Executive_Dashboard / Actuals_and_Variance columns, Capacity+and+Work+Done ch30 bars)
PAD = {'column': {'grouping': True, 'borderWidth': 0, 'stacking': None, 'pointPadding': 0.08, 'groupPadding': 0.12},
       'bar': {'grouping': True, 'borderWidth': 0, 'pointPadding': 0.05, 'groupPadding': 0.12}}
MARKER = {'marker': {'enabled': True, 'radius': 6, 'symbol': 'diamond'}, 'dashStyle': 'Solid', 'lineWidth': 0,
          'states': {'hover': {'lineWidthPlus': 0}}}   # Actuals_and_Variance _ch12, series 2
FONT8 = lambda c: {'Type': 'Segoe UI', 'Size': 8, 'Color': c, 'Style': 'normal', 'Weight': 'normal', 'TextDecoration': ''}
# the heat table: 5 steps in the Design tokens (the reference reports' chip row and CF technique, Executive_Dashboard lgHeat* and
# dxf 1-5; his colours are not copied): far below dark pink, below pink, within band grey, above slate, far above navy
HEAT = (('FFB2135B', 'FFFFFFFF', '#B2135B', WHITE), ('FFED1979', 'FFFFFFFF', PINK, WHITE), ('FFF5F5F8', 'FF212B36', '#F5F5F8', INK),
        ('FF637381', 'FFFFFFFF', '#637381', WHITE), ('FF20355F', 'FFFFFFFF', NAVY, WHITE))
CHIP_W_MAX, CHIP_GAP = 124, 6


def q(x): return '"%s"' % str(x).replace('"', '""')


def _num(fmt):
    """a Jedox chart Number block from the compiler's number format."""
    if fmt == '0.0%': return {'DecimalPlaces': 0, 'HasSeparator': False, 'Type': 'percentage', 'Unit': ''}
    if 'M"' in fmt: return {'DecimalPlaces': 1, 'HasSeparator': True, 'Type': 'number', 'Unit': 'M'}
    if 'K"' in fmt: return {'DecimalPlaces': 1, 'HasSeparator': True, 'Type': 'number', 'Unit': 'K'}
    return {'DecimalPlaces': 2 if fmt.endswith('.00') else 0, 'HasSeparator': True, 'Type': 'number', 'Unit': ''}


def _name(m, dim, e):
    return str(((m.prof.get('names') or {}).get(dim) or {}).get(e) or e)


def clean_on(spec, p):
    lk = p.get('look')
    if lk is None: lk = spec.get('chart_look')
    return lk == 'clean'


# ------------------------------------------------------------------ checks (before anything is built)
def spec_check(m, spec):
    if 'chart_look' in spec and spec['chart_look'] not in LOOKS:
        m.err.append('"chart_look" is "clean" (data labels in M / K, no grid, tighter bars on every native column / bar chart) or "default"')


def opt_check(m, spec, p, what, f_by_role):
    t = p.get('type')
    if 'heat' in p and t != 'table': m.err.append('%s: "heat" colours the month cells of a table - it belongs to a "table" panel' % what)
    if 'bridge' in p and t != 'waterfall': m.err.append('%s: "bridge": "stacked" belongs to a "waterfall" panel' % what)
    if 'look' in p and (t not in OPT_TYPES or p['look'] not in LOOKS):
        m.err.append('%s: "look" is "clean" or "default" on a native column, bar or column_line chart' % what)
    if 'compare' in p:
        if t not in OPT_TYPES or p['compare'] != 'markers':
            m.err.append('%s: "compare": "markers" draws the comparison as diamonds on a native column, bar or column_line chart' % what)
        elif 'comparison' not in f_by_role:
            m.err.append('%s: "compare": "markers" draws the comparison - the report needs a comparison filter' % what)
        elif list(p.get('series') or ['version']) != ['version', 'comparison']:
            m.err.append('%s: "compare": "markers" needs "series": ["version", "comparison"] (bars = the version, diamonds = the comparison)' % what)


def _members(m, x, what, f_by_dim, lo, hi, key='x'):
    if not isinstance(x, dict) or set(x) - {'dim', 'elements'} or not isinstance(x.get('dim'), str) \
            or not isinstance(x.get('elements'), list) or not all(isinstance(e, str) for e in x['elements']):
        m.err.append('%s: "%s" is {"dim", "elements": [%d to %d members]}' % (what, key, lo, hi)); return None
    if not lo <= len(x['elements']) <= hi:
        m.err.append('%s: "%s" lists %d members - this chart shows %d to %d (more: a Top-N, or split the chart)' % (what, key, len(x['elements']), lo, hi)); return None
    if len(set(x['elements'])) != len(x['elements']): m.err.append('%s: a "%s" member is listed twice' % (what, key)); return None
    if x['dim'] in (m.tdim, m.vdim, m.mdim):
        m.err.append('%s: "%s" lists members of another dimension than time, version or measure' % (what, key)); return None
    if x['dim'] in f_by_dim:
        m.err.append('%s: "%s" lists %s, which the filter %s also selects - drop that filter or list another dimension'
                     % (what, key, x['dim'], f_by_dim[x['dim']]['var'])); return None
    for e in x['elements']: m.need(x['dim'], e, what)
    return x


def _sem(m, mm):
    b = m.spec.get('brief') if isinstance(m.spec.get('brief'), dict) else {}
    s = b.get('semantics') or {}
    return s.get(mm) or s.get('*')


def check(m, p, what, f_by_role, f_by_dim):
    t = p['type']
    if 'version' not in f_by_role:
        m.err.append('%s: a native %s reads the version the Version filter selects - the report needs a version filter' % (what, t)); return
    if t == 'column_line':
        for k in ('measure', 'line'):
            if not isinstance(p.get(k), str) or not p[k].strip():
                m.err.append('%s: a "column_line" needs "measure" (the columns, left axis) and "line" (a second measure drawn as a line '
                             'on its own right axis: a margin %%, a price, a count)' % what); return
            m.measure_ok(p[k], what)
        if p['measure'] == p['line']: m.err.append('%s: "measure" and "line" name the same measure - one measure is a column chart' % what); return
        x = p.get('x', 'months')
        if x == 'months':
            if 'time' not in f_by_role or not (m.pat and m.pat.get('month')):
                m.err.append('%s: "x": "months" needs a time filter and a time dimension with months' % what); return
        elif _members(m, x, what, f_by_dim, 3, 15) is None: return
        ss = list(p.get('series') or ['version'])
        if ss not in (['version'], ['version', 'comparison']):
            m.err.append('%s: a column_line\'s "series" is ["version"] or ["version", "comparison"] (the line measure is read for the version)' % what); return
        if 'comparison' in ss and 'comparison' not in f_by_role:
            m.err.append('%s: series "comparison" needs a comparison filter' % what); return
    elif t == 'bubble':
        ms = p.get('measures')
        if not isinstance(ms, list) or len(ms) != 3 or not all(isinstance(x, str) and x.strip() for x in ms):
            m.err.append('%s: a "bubble" needs "measures": [X, Y, SIZE] - three measures (across, up, the bubble size)' % what); return
        if len(set(ms)) != 3: m.err.append('%s: a bubble measure is named twice (%s)' % (what, ', '.join(ms))); return
        for x in ms: m.measure_ok(x, what)
        if _sem(m, ms[2]) in ('ratio', 'average'):
            m.err.append('%s: the bubble size "%s" is a %s - the size is an amount (revenue, units, headcount); put the %s on an axis'
                         % (what, ms[2], _sem(m, ms[2]), _sem(m, ms[2]))); return
        if not isinstance(p.get('by'), dict):
            m.err.append('%s: a "bubble" needs "by": {"dim", "elements": [3 to 15 members]} (one bubble each)' % what); return
        if _members(m, p['by'], what, f_by_dim, 3, 15, 'by') is None: return
        av = p.get('average')
        if av is not None and av is not True:
            if not isinstance(av, str) or not av.strip():
                m.err.append('%s: "average" is true (the mean of the bubbles shown) or the element whose values are the average '
                             '(a total of %s, read where a rule calculates the ratio)' % (what, p['by']['dim'])); return
            if av in p['by']['elements']: m.err.append('%s: "average" "%s" is one of the bubbles - name the total it is compared with' % (what, av)); return
            m.need(p['by']['dim'], av, what)
            nr = [x for x in ms[:2] if _sem(m, x) not in ('ratio', 'average')]
            if nr:
                m.err.append('%s: "average": "%s" reads X and Y at the total - "%s" adds up there (a total, no average); use "average": true '
                             '(the mean of the bubbles), or put ratios / averages on the axes' % (what, av, nr[0])); return
    for k in ('compare', 'look'):
        if k in p and t == 'bubble': m.err.append('%s: "%s" belongs to a column, bar or column_line chart' % (what, k))


def measures(m, p):
    """panel_measures of a native combo / bubble: every value is read per month or at the selected period."""
    if p.get('type') == 'column_line':
        per = 'months' if p.get('x', 'months') == 'months' else 'period'
        return [(mm, per) for mm in (p.get('measure'), p.get('line')) if mm]
    return [(mm, 'period') for mm in (p.get('measures') or []) if isinstance(mm, str)]


def bridge_check(m, p, what):
    if 'bridge' not in p: return
    if p['bridge'] != 'stacked':
        m.err.append('%s: "bridge": "stacked" draws the bridge as stacked columns (an invisible base + increase / decrease / total) '
                     'instead of the native waterfall' % what); return
    if 'zoom' in p and p['zoom'] is not True:
        m.err.append('%s: "zoom" is true or left out' % what)
    pts = p.get('_wf') or []
    if pts and len(pts) < 4:
        m.err.append('%s: a stacked bridge needs at least 4 points (a start, 2 steps, an end) - %d here' % (what, len(pts)))


def heat_check(m, p, what, f_by_role, card_w=None):
    h = p.get('heat')
    if p.get('type') != 'table':
        m.err.append('%s: "heat" colours the month cells of a table - it belongs to a "table" panel' % what); return
    rows_ = p.get('rows') or {}
    if p.get('columns', 'months') != 'months' or rows_.get('dim') == m.mdim or not rows_.get('_tree') \
            or rows_.get('nest') or rows_.get('blocks') or p.get('month_dynarange'):
        m.err.append('%s: "heat" needs a months table over a tree of members ("rows": {"dim", "root"}, "columns": "months") - each '
                     'month cell is compared with the tree\'s top row in the same month' % what); return
    if not isinstance(p.get('title'), str) or not p['title'].strip():
        m.err.append('%s: the heat legend chips sit under the card header - give the table a title' % what); return
    s_ = _sem(m, p.get('measure'))
    if s_ not in ('ratio', 'average'):
        m.err.append('%s: "heat" compares each member with the total - "%s" is %s, so the total is a sum, not a level to compare '
                     'with; show a ratio / average (a margin %%, a price, a utilisation) or use the heatmap chart' % (what, p.get('measure'), s_ or 'not stated')); return
    if not isinstance(h, dict) or set(h) - {'bands', 'labels', 'caption'}:
        m.err.append('%s: "heat" is {"bands": [b1, b2, b3, b4], "labels": [5 texts], "caption": TEXT}' % what); return
    bd = h.get('bands')
    if bd is None:
        m.err.append('%s: "heat" needs "bands": [b1, b2, b3, b4] - the four cut points of the five steps, as a difference to the '
                     'total in the measure\'s own unit (0.02 = 2 pts of a %%). They are a business fact: ASK THE USER (never assumed)' % what); return
    if not isinstance(bd, list) or len(bd) != 4 or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in bd) \
            or not all(a < b for a, b in zip(bd, bd[1:])) or not bd[1] <= 0 <= bd[2]:
        m.err.append('%s: "bands" lists 4 ascending cut points around 0 (b1 < b2 <= 0 <= b3 < b4, e.g. [-0.02, -0.005, 0.005, 0.02]) - '
                     'the user\'s thresholds' % what); return
    lb = h.get('labels')
    if lb is not None and (not isinstance(lb, list) or len(lb) != 5 or not all(isinstance(x, str) and x.strip() and len(x) <= 24 for x in lb)):
        m.err.append('%s: "heat" "labels" are 5 short texts (at most 24 characters), lowest step first' % what); return
    if 'caption' in h and (not isinstance(h['caption'], str) or not h['caption'].strip() or len(h['caption']) > 40):
        m.err.append('%s: "heat" "caption" is one short text (at most 40 characters) before the chips' % what); return
    if card_w:
        cap, capw, w, need = chip_sizes(m, p, card_w)
        if need > card_w:
            m.err.append('%s: the heat legend needs %d px (the caption + 5 chips of %d px), the card gives %d - shorten the "labels" / '
                         '"caption", or put the table in a wider card' % (what, need, w, card_w))


def chip_sizes(m, p, card_w):
    """(caption, caption width, chip width, total px) of the legend chip row: 5 equal chips (at most 124 px, the reference reports'
    size), each wide enough for its text (Segoe UI 11 px bold + 14)."""
    labs = heat_labels(m, p)
    cap = p['heat'].get('caption') or 'Each month vs %s:' % _name(m, p['rows']['dim'], p['rows']['root'])
    capw = C.L.text_px(cap, 'hint') + 12
    need = [C.L.label_px(t, 11, True) + 14 for t in labs]
    w = max(min(CHIP_W_MAX, (card_w - capw - CHIP_GAP * 5) // 5), max(need))
    return cap, capw, w, capw + 5 * w + CHIP_GAP * 5


def heat_labels(m, p):
    h = p['heat']
    if h.get('labels'): return list(h['labels'])
    b1, b2, b3, b4 = h['bands']
    pct = C.number_format(m, [p['measure']], 'months') == '0.0%'
    f = (lambda v: '%g' % round(abs(v) * 100, 2)) if pct else (lambda v: '%g' % round(abs(v), 4))
    u = ' pts' if pct else ''
    mid = ('within ±%s%s' % (f(b3), u)) if abs(b2) == abs(b3) else ('%s to +%s%s' % (('-' + f(b2)) if b2 else '0', f(b3), u))
    return ['over %s%s below' % (f(b1), u), '%s–%s%s below' % (f(b2), f(b1), u), mid, '%s–%s%s above' % (f(b3), f(b4), u), 'over %s%s above' % (f(b4), u)]


# ------------------------------------------------------------------ build (the Chart sheet blocks and the post items)
def chart_opts(m, p, spec, kind, series):
    """the opt-in look of a native column / bar: ◆ markers and / or the clean look -> {"component", "markers", "clean"}."""
    mk = p.get('compare') == 'markers'
    cl = clean_on(spec, p) and kind in ('column', 'bar')
    if not (mk or cl): return None
    return {'component': 'chart_column_markers' if (mk and kind == 'column') else None, 'markers': mk, 'clean': cl, 'kind': kind}


def build(m, p, spec, tag, lbl, ds, fmts, copy, post, bindings, lrow, CMP_T, CMP_TAG, VER_TAG):
    if p['type'] == 'column_line': return _combo_build(m, p, spec, tag, lbl, ds, fmts, copy, post, bindings, lrow, CMP_T, CMP_TAG, VER_TAG)
    return _bubble_build(m, p, tag, lbl, ds, fmts, copy, post, bindings, lrow, VER_TAG)


def _mock(lbl, entry):
    if C.MOCKUP_RUN[0]: C.MOCK[lbl] = entry


def _combo_build(m, p, spec, tag, lbl, ds, fmts, copy, post, bindings, lrow, CMP_T, CMP_TAG, VER_TAG):
    x = p.get('x', 'months'); months = x == 'months'; per = 'months' if months else 'period'
    fmt = C.number_format(m, [p['measure']], per); lfmt = C.number_format(m, [p['line']], per)
    fmts.update([fmt, lfmt])
    keys = ['=%s' % k for k in C.month_keys(m, 'version')] if months else list(x['elements'])
    ss = list(p.get('series') or ['version'])
    rows = [('version', p['measure'])] + ([('comparison', p['measure'])] if 'comparison' in ss else []) + [('line', p['line'])]
    r0 = ds.block(len(rows) + 2); kr, hr = r0, r0 + 1
    for j, k_ in enumerate(keys):
        ds.put(3 + j, kr, k_, 'label')
        ds.put(3 + j, hr, C.cap(m, p, m.tdim if months else x['dim'], None if months else x['elements'][j], '%s$%d' % (C.col(3 + j), kr)), 'head_r')
    vv = '@' + m.f_by_role['version']['var']
    cv = '@' + m.f_by_role['comparison']['var'] if 'comparison' in m.f_by_role else None
    for si, (s, mm) in enumerate(rows):
        r = hr + 1 + si
        ver = cv if s == 'comparison' else vv
        mc = C.caption(m, m.mdim, q(mm))[1:]
        ds.put(2, r, '=%s&" "&%s%s' % (mc, ver, CMP_TAG if s == 'comparison' else VER_TAG), 'label_b')
        for j in range(len(keys)):
            ov = {m.vdim: ver, m.mdim: q(mm)}
            kref = '%s$%d' % (C.col(3 + j), kr)
            if months: ov[m.tdim] = C.cmp_key(m, kref) if (s == 'comparison' and CMP_T) else kref
            else:
                ov[x['dim']] = kref
                if s == 'comparison' and CMP_T: ov[m.tdim] = CMP_T
            ds.put(3 + j, r, '=' + C.read(m, ov), 'num:' + (lfmt if s == 'line' else fmt))
    ch = 'ch_' + tag
    copy('chart_column_line', ch, 'Chart')
    src = '=Chart!$B$%d:$%s$%d' % (hr, C.col(2 + len(keys)), hr + len(rows))
    unit = 'M' if 'M"' in fmt else 'K' if 'K"' in fmt else ''
    unit = C.axis_unit(m, p, x, unit)
    cols = C.series_colors(m, ['version', 'comparison'] if 'comparison' in ss else ['version'])
    cols = cols + [PINK if PINK not in cols else MUTED]
    nx = {'combo': True, 'rows': [s for s, _ in rows], 'line_num': _num(lfmt), 'line_pct': lfmt == '0.0%',
          'markers': p.get('compare') == 'markers', 'clean': clean_on(spec, p), 'npts': len(keys)}
    cspec = {'source': src, 'legend': 'bottom', 'unit': unit, 'decimals': 1, 'kind': 'column_line', 'colors': cols, '_nx': nx}
    post.append(('chart', ch, cspec))
    m.native_colour_tags = (getattr(m, 'native_colour_tags', None) or []) + [tag]
    mv_ = dict(zip(('version', 'comparison'), C.mock_names(m))) if C.MOCKUP_RUN[0] else {}
    _mock(lbl, {'chart': 'column_line', 'markers': nx['markers'], 'clean': nx['clean'],
                'series': [[('%s %s' % (_name(m, m.mdim, mm), (mv_.get(s) or (None, s))[1])) if s != 'line' else '%s (right axis)' % _name(m, m.mdim, mm), c_]
                           for (s, mm), c_ in zip(rows, cols)]})
    lrow['panels'].append({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'dchart', 'sheet': 'Chart', 'name': ch,
                           'height': int(p.get('height') or 300)})
    bindings.append((tag, 'column_line (%s columns, %s line on a second axis)' % (p['measure'], p['line']), src))


def _bubble_build(m, p, tag, lbl, ds, fmts, copy, post, bindings, lrow, VER_TAG):
    ms = p['measures']; d = p['by']['dim']; els = list(p['by']['elements']); av = p.get('average')
    fm = [C.number_format(m, [mm], 'period') for mm in ms]
    fmts.update(fm)
    n = len(els) + (1 if av else 0)
    r0 = ds.block(n + 1); hr = r0
    for j, mm in enumerate(ms): ds.put(3 + j, hr, C.caption(m, m.mdim, q(mm)), 'head_r')
    for i, e in enumerate(els):
        r = hr + 1 + i
        ds.put(2, r, e, 'label')
        for j, mm in enumerate(ms):
            ds.put(3 + j, r, '=' + C.read(m, {d: '$B%d' % r, m.mdim: q(mm)}), 'num:' + fm[j])
    if av:
        r = hr + 1 + len(els)
        rs = range(hr + 1, hr + 1 + len(els))
        if av is True:
            ds.put(2, r, 'Average', 'label')
            for j in range(3):
                cl = C.col(3 + j)
                ds.put(3 + j, r, '=(%s)/%d' % ('+'.join('%s%d' % (cl, x) for x in rs), len(els)), 'num:' + fm[j])
        else:
            ds.put(2, r, av, 'label')
            for j, mm in enumerate(ms[:2]):
                ds.put(3 + j, r, '=' + C.read(m, {d: '$B%d' % r, m.mdim: q(mm)}), 'num:' + fm[j])
            ds.put(5, r, '=(%s)/%d' % ('+'.join('E%d' % x for x in rs), len(els)), 'num:' + fm[2])
    ds.widths[2] = max(ds.widths.get(2, 0), 14)
    ch = 'ch_' + tag
    copy('chart_bubble', ch, 'Chart')
    src = '=Chart!$C$%d:$E$%d' % (hr, hr + n)
    lb = p.get('labels') if isinstance(p.get('labels'), dict) else {}
    names = [str(lb.get(e) or _name(m, d, e)) for e in els]
    avn = None if not av else ('Average' if av is True else str(lb.get(av) or _name(m, d, av)))
    nx = {'bubble': True, 'names': names, 'avg': avn, 'xnum': _num(fm[0]), 'ynum': _num(fm[1]),
          'xcap': _name(m, m.mdim, ms[0]), 'ycap': _name(m, m.mdim, ms[1]), 'zcap': _name(m, m.mdim, ms[2])}
    post.append(('nx', 'bubble', ch, {'source': src, '_nx': nx}))
    _mock(lbl, {'chart': 'bubble', 'series': [[x_, NAVY] for x_ in names] + ([[avn, PINK]] if avn else [])})
    lrow['panels'].append({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'dchart', 'sheet': 'Chart', 'name': ch,
                           'height': int(p.get('height') or 300)})
    bindings.append((tag, 'bubble (%s x %s, size %s, by %s)' % (ms[0], ms[1], ms[2], d), src))


def bridge_build(m, p, tag, lbl, ds, pts, r0, fmt, copy, post, bindings, lrow):
    """the stacked-column bridge over the waterfall's own points (column D of its block, rows r0..): a header of the point
    captions, then Base (invisible), Increase, Decrease, Total and two helper rows (running total, the one before) - the
    reference reports' formulas (Finance_Dashboard chBridge, rows 61-68)."""
    n = len(pts)
    zoom = p.get('zoom') is True
    R = ds.block(8 if zoom else 7); hr, BA, UPr, DNr, TO, RU, PR = R, R + 1, R + 2, R + 3, R + 4, R + 5, R + 6
    FL = R + 7 if zoom else None
    for r_, t_ in ((BA, 'Base'), (UPr, 'Increase'), (DNr, 'Decrease'), (TO, 'Total'), (RU, 'running'), (PR, 'previous')) + (((FL, 'floor'),) if zoom else ()):
        ds.put(2, r_, t_, 'label')
    unit_ = 'M' if 'M"' in fmt else 'K' if 'K"' in fmt else ''
    div_ = {'M': '1000000', 'K': '1000'}.get(unit_, '1')
    if zoom:   # the floor: under the smallest running total by 60 % of the span (at least 2 % of the largest), never below 0
        rng_ = ','.join('$%s$%d' % (C.col(3 + j), RU) for j in range(n))   # cells, not a range: Jedox and the offline checks read both
        lo_, hi_ = 'MIN(%s)' % rng_, 'MAX(%s)' % rng_
        ds.put(3, FL, '=IF(%s<=0,0,MAX(0,%s-MAX((%s-%s)*0.6,ABS(%s)*0.02)))' % (lo_, lo_, hi_, lo_, hi_), 'num:' + fmt)
    FLc = '$C$%d' % FL if zoom else None
    for i, (k_, e, w) in enumerate(pts):
        c = 3 + i; cl, pl = C.col(c), C.col(c - 1); v = 'D%d' % (r0 + i)
        step = k_ in ('step', 'residual')
        if zoom:   # the real value goes into the category label - the bars start at the floor
            # 2026-12-16 (OPEX import): each label takes the unit of ITS OWN size - a step of 31K under 2.9M totals showed
            # "-0M"; amounts from a million on keep M, smaller ones K, under a thousand the plain number
            sz_ = lambda x: ('IF(ABS(%s)>=1000000,ROUND(ABS(%s)/1000000,1)&"M",IF(ABS(%s)>=1000,ROUND(ABS(%s)/1000,1)&"K",ROUND(ABS(%s),0)))'
                             % (x, x, x, x, x)) if unit_ else 'ROUND(ABS(%s),0)' % x
            if step and i:
                ds.put(c, hr, '=C%d&" "&IF(%s<0,"-","+")&%s' % (r0 + i, v, sz_(v)), 'head_r')
            else:
                ds.put(c, hr, '=C%d&" "&IF(%s<0,"-","")&%s' % (r0 + i, v, sz_(v)), 'head_r')
        else:
            ds.put(c, hr, '=C%d' % (r0 + i), 'head_r')
        ds.put(c, RU, ('=%s%d+%s' % (pl, RU, v)) if step and i else '=' + v, 'num:' + fmt)
        ds.put(c, PR, ('=%s%d' % (pl, RU)) if step and i else 0, 'num:' + fmt)
        a, b_ = '%s%d' % (cl, PR), '%s%d' % (cl, RU)
        lo, hi = 'MIN(%s,%s)' % (a, b_), 'MAX(%s,%s)' % (a, b_)
        span = 'IF(%s>=0,%s-%s,IF(%s<=0,%s-%s,%s-%s))' % (lo, hi, lo, hi, lo, hi, b_, a)
        if step and i:
            ds.put(c, BA, ('=IF(%s>=0,%s-%s,IF(%s<=0,%s,0))' % (lo, lo, FLc, hi, hi)) if zoom
                   else '=IF(%s>=0,%s,IF(%s<=0,%s,0))' % (lo, lo, hi, hi), 'num:' + fmt)
            ds.put(c, UPr, '=IF(%s>=%s,%s,0)' % (b_, a, span), 'num:' + fmt)
            ds.put(c, DNr, '=IF(%s<%s,%s,0)' % (b_, a, span), 'num:' + fmt)
            ds.put(c, TO, 0, 'num:' + fmt)
        else:
            for r_ in (BA, UPr, DNr): ds.put(c, r_, 0, 'num:' + fmt)
            ds.put(c, TO, ('=%s%d-%s' % (cl, RU, FLc)) if zoom else '=%s%d' % (cl, RU), 'num:' + fmt)
    ds.hidden_rows.update([RU, PR] + ([FL] if zoom else []))
    ch = 'ch_' + tag
    copy('chart_bridge', ch, 'Chart')
    src = '=Chart!$B$%d:$%s$%d' % (hr, C.col(2 + n), TO)
    unit = 'M' if 'M"' in fmt else 'K' if 'K"' in fmt else ''
    up, dn = (DOWN, UP) if p.get('cost') else (UP, DOWN)
    post.append(('nx', 'bridge', ch, {'source': src, '_nx': {'unit': unit, 'up': up, 'down': dn, 'npts': n, 'zoom': zoom}}))
    _mock(lbl, {'chart': 'bridge', 'series': [['Increase', up], ['Decrease', dn], ['Total', NAVY]]})
    lrow['panels'].append({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'dchart', 'sheet': 'Chart', 'name': ch,
                           'height': int(p.get('height') or 300)})
    bindings.append((tag, 'bridge (stacked columns over %d points)' % n, src))


def heat_dxfs():
    out = []
    for i, (bg, fg, _, _) in enumerate(HEAT):
        out.append(('nx_heat%d' % i, '<dxf><font><b val="true"/><color rgb="%s" tint="0"/></font><fill><patternFill patternType="solid">'
                                     '<fgColor tint="0"/><bgColor rgb="%s" tint="0"/></patternFill></fill></dxf>' % (fg, bg)))
    return out


def heat_cf(ds, p, V0, first, cf0, cf1):
    """five CF rules over the 12 month cells: the cell minus the top row's cell of the same month (the total, the first
    row of the tree - $ on its row, so every row the DynaRange opens compares with it); empty cells stay plain."""
    b1, b2, b3, b4 = p['heat']['bands']
    c0, c1 = C.col(V0), C.col(V0 + 11)
    cell = '%s%d' % (c0, cf0); top = '%s$%d' % (c0, first)
    dd = '(%s-%s)' % (cell, top)
    base = 'ISNUMBER(%s),%s<>0' % (cell, cell)
    conds = ['%s<%r' % (dd, b1), 'AND(%s>=%r,%s<%r)' % (dd, b1, dd, b2), 'AND(%s>=%r,%s<=%r)' % (dd, b2, dd, b3),
             'AND(%s>%r,%s<=%r)' % (dd, b3, dd, b4), '%s>%r' % (dd, b4)]
    for i, c_ in enumerate(conds):
        ds.cf.append(('%s%d:%s%d' % (c0, cf0, c1, cf1), 'AND(%s,%s)' % (base, c_), 'nx_heat%d' % i))
    if not any(k == 'nx_heat0' for k, _ in C.EXTRA_DXFS): C.EXTRA_DXFS.extend(heat_dxfs())


def chips_build(m, p, panel, ri, pi, copy, post, canvas, card_w):
    """the 5-step legend chip row (caption + 5 Labels, the reference reports' lgHeat* look) above the table, in the card."""
    labs = heat_labels(m, p)
    cap, capw, w, _ = chip_sizes(m, p, card_w)
    items = []
    nm = 'lblHeatCap_r%dp%d' % (ri + 1, pi + 1)
    copy('panel_title', nm, canvas); post.append(('text', canvas, nm, cap))
    post.append(('nx', 'chip', canvas, {'name': nm, 'bg': None, 'fg': MUTED, 'weight': 400}))
    items.append({'name': nm, 'text': cap, 'width': capw})
    for i, t in enumerate(labs):
        nm = 'lblHeat%d_r%dp%d' % (i + 1, ri + 1, pi + 1)
        copy('panel_title', nm, canvas); post.append(('text', canvas, nm, t))
        post.append(('nx', 'chip', canvas, {'name': nm, 'bg': HEAT[i][2], 'fg': HEAT[i][3], 'weight': 600}))
        items.append({'name': nm, 'text': t, 'width': w, 'bg': HEAT[i][2], 'fg': HEAT[i][3]})
    panel['chips'] = items


# ------------------------------------------------------------------ bind (after the components are copied)
def _hc(b, sh, nm):
    return json.loads(b.get_prop(sh, nm, 'diff_hc_conf') or '{}')


def _set(b, sh, nm, props=None, hc=None):
    if props is not None: b.set_prop(sh, nm, 'props', json.dumps(props, separators=(',', ':'), ensure_ascii=False))
    if hc is not None: b.set_prop(sh, nm, 'diff_hc_conf', json.dumps(hc, separators=(',', ':'), ensure_ascii=False))


def chart_post(b, sh, nm, cspec):
    """after O.chart + clean_chart: the combo's series and second axis, the ◆ markers, the clean look."""
    nx = cspec['_nx']
    p = json.loads(b.get_prop(sh, nm, 'props') or '{}')
    hc = _hc(b, sh, nm)
    kind = cspec.get('kind')
    unit = cspec.get('unit', '')
    num = {'DecimalPlaces': 1, 'HasSeparator': True, 'Unit': unit, 'Type': 'number'}
    cols = cspec.get('colors') or []
    if nx.get('combo'):
        rows = nx['rows']; ser, hs = [], []
        for i, s in enumerate(rows):
            c_ = cols[i % len(cols)] if cols else NAVY
            if s == 'version':
                ser.append({'General': {'Property': 'dcColumnClustered', 'Color': c_, 'Axis': 0, 'Border': 'none', 'Name': ''}, 'Number': dict(num),
                            'Font': FONT8('0xFFFFFF'), 'Labels': {'HasLabels': bool(nx.get('clean')), 'Position': 1, 'Orientation': 270}})
                hs.append({'color': c_, 'type': 'column', 'borderWidth': 0})
            elif s == 'comparison':
                ser.append({'General': {'Property': 'dcLineMarkers', 'Color': c_, 'Axis': 0, 'Border': 'none', 'Name': ''}, 'Number': dict(num),
                            'Font': FONT8('0x445862'), 'Labels': {'HasLabels': False, 'Position': 0, 'Orientation': 0}})
                hs.append(dict({'color': c_, 'type': 'line'}, **(MARKER if nx.get('markers') else {'marker': {'enabled': True, 'radius': 3}, 'dashStyle': 'Solid'})))
            else:
                ser.append({'General': {'Property': 'dcLineMarkers', 'Color': c_, 'Axis': 1, 'Border': 'none', 'Name': ''}, 'Number': dict(nx['line_num']),
                            'Font': FONT8('0x000000'), 'Labels': {'HasLabels': False, 'Position': 1, 'Orientation': 0}})
                hs.append({'color': c_, 'type': 'line', 'marker': {'enabled': True, 'radius': 3}, 'dashStyle': 'Dash', 'yAxis': 1})
        p['Series'] = ser
        ax = p.setdefault('Axes', {})
        vert = ax.get('Vertical') or [{}]
        v0 = vert[0]; v0.setdefault('Number', {}).update(num)
        v0.setdefault('General', {})['HasGrid'] = not nx.get('clean')
        v1 = json.loads(json.dumps(vert[1])) if len(vert) > 1 else json.loads(json.dumps(v0))
        v1.setdefault('General', {}).update({'HasGrid': False, 'Opposite': True, 'HasAxis': True})
        v1['Number'] = dict(nx['line_num'])
        ax['Vertical'] = [v0, v1]
        y1 = {'opposite': True, 'title': {'text': None}, 'gridLineWidth': 0}
        if nx.get('line_pct'): y1.update({'min': 0, 'labels': {'format': '{value:.0%}'}})
        hc = {'series': hs, 'legend': {'enabled': True}, 'plotOptions': {'column': dict(PAD['column'])}, 'chart': {'borderWidth': 0},
              'yAxis': [({'gridLineWidth': 0} if nx.get('markers') else {'labels': {'enabled': False}, 'gridLineWidth': 0}) if nx.get('clean') else {}, y1]}
        p.setdefault('Title', {}).setdefault('General', {}).update({'Name': '=""', 'HasTitle': False})
        _set(b, sh, nm, p, hc); return
    ser = p.get('Series') or []
    if nx.get('markers') and len(ser) > 1:   # bars = the version, ◆ = the comparison (a line series without a line)
        ser[1].setdefault('General', {})['Property'] = 'dcLineMarkers'
        ser[1].setdefault('Labels', {})['HasLabels'] = False
        hs = hc.get('series') or []
        while len(hs) < 2: hs.append({})
        hs[1].update(json.loads(json.dumps(MARKER)))
        hc['series'] = hs
    if nx.get('clean'):
        k = 'bar' if kind == 'bar' else 'column'
        for i, se in enumerate(ser):
            if nx.get('markers') and i == 1: continue
            se['Labels'] = {'HasLabels': True, 'Position': 0 if k == 'bar' else 1, 'Orientation': 0 if k == 'bar' else 270}
            se['Font'] = FONT8('0x212B36' if k == 'bar' else '0xFFFFFF')
            se.setdefault('Number', {}).update({'Unit': unit, 'DecimalPlaces': 1, 'HasSeparator': True, 'Type': 'number'})
        for ax in (p.get('Axes', {}).get('Vertical') or []): ax.setdefault('General', {})['HasGrid'] = False
        hc['yAxis'] = [{'gridLineWidth': 0} if nx.get('markers') else {'labels': {'enabled': False}, 'gridLineWidth': 0}]
        hc.setdefault('plotOptions', {})[k] = dict(PAD[k])
    p['Series'] = ser
    _set(b, sh, nm, p, hc)


def post(b, item, sheet):
    kind = item[1]
    if kind == 'chip':
        _, _, sh, st = item
        s_ = json.loads(b.get_prop(sh, st['name'], 'style') or '{}')
        s_['padding'] = {'top': 0, 'bottom': 0, 'left': 6, 'right': 6}
        s_['textVerAlign'] = 'middle'; s_['textHorAlign'] = 'center' if st['bg'] else 'left'
        s_['bgColor'] = st['bg'] or 'transparent'
        r_ = 4 if st['bg'] else 0
        s_['borderRadius'] = {'topLeft': r_, 'topRight': r_, 'bottomRight': r_, 'bottomLeft': r_}
        s_.setdefault('font', {}).update({'size': '11', 'unit': 'px', 'weight': st['weight'], 'color': st['fg'], 'family': 'Segoe UI,sans-serif'})
        b.set_prop(sh, st['name'], 'style', json.dumps(s_, separators=(',', ':'), ensure_ascii=False))
        return
    _, _, nm, cs = item
    nx = cs['_nx']; src = cs['source']
    p = json.loads(b.get_prop(sheet, nm, 'props') or '{}')
    p.setdefault('SourceData', {}).setdefault('General', {})['Source'] = src
    p.setdefault('Title', {}).setdefault('General', {}).update({'Name': '=""', 'HasTitle': False})
    p['Legend'] = dict(p.get('Legend') or {}, General={'HasLegend': False, 'IncludeInLayout': True, 'Position': -4107})
    for k in ('ChartArea', 'PlotArea'): p.setdefault(k, {}).setdefault('Fill', {})['BackColor'] = '0xFFFFFF'
    p.setdefault('ChartArea', {}).setdefault('Border', {})['Color'] = '0xFFFFFF'
    p.setdefault('ChartArea', {}).setdefault('SizePosition', {})['frm'] = '=TRUE'
    if kind == 'bubble':   # Executive_Dashboard chOfficeMatrix: GroupBy cols, the header row = the three measures
        p['SourceData']['General']['GroupBy'] = 'cols'
        p['Series'] = [{'General': {'Property': 'dcBubble', 'Color': NAVY, 'Axis': 0, 'Border': 'none', 'Name': ''},
                        'Number': {'DecimalPlaces': 0, 'HasSeparator': True, 'Unit': '', 'Type': 'number'}, 'Font': FONT8('0x445862'),
                        'Labels': {'HasLabels': False, 'Position': 0, 'Orientation': 0}}]
        ax = p.setdefault('Axes', {})
        for k_, nn in (('Horizontal', nx['xnum']), ('Vertical', nx['ynum'])):
            for a_ in ax.get(k_) or []: a_['Number'] = dict(nn)
        data = [{'name': x_} for x_ in nx['names']]
        if nx.get('avg'): data.append({'name': nx['avg'], 'color': PINK, 'marker': {'fillOpacity': 0.9, 'lineColor': PINK}})
        hc = {'plotOptions': {'bubble': {'minSize': 10, 'maxSize': 40, 'dataLabels': {'enabled': True, 'format': '{point.name}',
                                                                                     'style': {'fontSize': '10px', 'fontWeight': 'normal', 'color': INK, 'textOutline': 'none'}}}},
              'series': [{'marker': {'fillOpacity': 0.55, 'lineColor': NAVY, 'lineWidth': 1}, 'data': data}],
              'xAxis': [{'title': {'text': nx['xcap']}}], 'yAxis': [{'title': {'text': nx['ycap']}}], 'legend': {'enabled': False}}
        _set(b, sheet, nm, p, hc)
        b.set_prop(sheet, nm, 'dsrc', src)
        b.set_prop(sheet, nm, 'has_srs_lbls', 'true'); b.set_prop(sheet, nm, 'has_ctg_lbls', 'false'); b.set_prop(sheet, nm, 'plot_by', '2')
    elif kind == 'bridge':   # Finance_Dashboard chBridge: 4 stacked series, the base white and without tooltip
        p['SourceData']['General']['GroupBy'] = 'auto'
        num = {'DecimalPlaces': 1, 'HasSeparator': True, 'Unit': nx['unit'], 'Type': 'number'}
        cols = [WHITE, nx['up'], nx['down'], NAVY]
        p['Series'] = [{'General': {'Property': 'dcColumnStacked', 'Color': c_, 'Axis': 0, 'Border': 'none', 'Name': ''}, 'Number': dict(num),
                        'Font': FONT8('0xFFFFFF'), 'Labels': {'HasLabels': False, 'Position': 1, 'Orientation': 0}} for c_ in cols]
        for a_ in (p.get('Axes', {}).get('Vertical') or []): a_.setdefault('Number', {}).update(num)
        hc = {'plotOptions': {'column': {'grouping': False, 'borderWidth': 0, 'pointPadding': 0.06, 'groupPadding': 0.08, 'dataLabels': {'enabled': False}}},
              'legend': {'enabled': False},
              'series': [{'color': c_, 'borderWidth': 0, 'enableMouseTracking': i > 0} for i, c_ in enumerate(cols)]}
        if nx.get('zoom'):   # a zoomed bridge: no value axis (its numbers would be the floor's), the values sit in the category labels
            hc['yAxis'] = [{'labels': {'enabled': False}, 'gridLineWidth': 0, 'title': {'text': None}}]
            hc['xAxis'] = [{'labels': {'style': {'fontSize': '10px', 'color': '#445862'}}}]
        _set(b, sheet, nm, p, hc)
        b.set_prop(sheet, nm, 'dsrc', src)
        b.set_prop(sheet, nm, 'has_srs_lbls', 'true'); b.set_prop(sheet, nm, 'has_ctg_lbls', 'true'); b.set_prop(sheet, nm, 'plot_by', '2')
    C.O.set_text(b, sheet, nm, 'lbl', '')
