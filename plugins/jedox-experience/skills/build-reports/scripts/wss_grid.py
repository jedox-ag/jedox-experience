#!/usr/bin/env python3
"""Smart grid, part A (2026-12-06, opt-in): a read-only table whose columns are the TIME AXIS - any time dimension,
weeks included - fitted to its card by the compiler. Imported by wss_compile.py only when a panel says
"columns": "time" or the model's time dimension is a week model (wss_time.is_week); every other report never loads it.

  {"type": "table", "title": "Net Orders by week", "columns": "time", "measure": "Net Orders",
   "rows": {"dim": "Category", "root": "All Categories", "level": 2}}

The columns are ONE horizontal DynaRange over the time tree (the proven D25 mechanism: the rows' vertical DynaRange
crossing it at one value cell, the statement look, full numbers, every cell locked). The FIT PLANNER decides at compile
time, from the profile hierarchy and the card's real width (the compiler's own column widths: col_need, _tw, the
header Names), how the axis fits - in EVERY state the user can reach (every selection the time filter offers, every
+/- state; a Jedox frame never scrolls sideways, a wider grid is cut):
  a) FULL - the fully opened subtree of the largest selection (a year) fits: built exactly as D25 ("month_dynarange":
     HFILTER(@<time var>), the Month filter's regex, level 99, drill true);
  b) ZOOM (the approved Retail_MFP "Category WSSI Plan" v4 design): the year of the selection + ONE band level for the
     whole year (weeks: the periods P1..P12) + only the children of the selected band element (that period's weeks),
     through a dynamic TFILTER regex in a Parameter cell (rngGridRx_<tag>: PALO.ECHILD with IFERROR up to the largest
     child count in the profile) over HFILTER(rngGridRoot_<tag> = the year); intermediate levels (half, quarter) are
     kept when they fit and skipped when they do not (a level whose Names are all empty is skipped first); the deepest
     band that fits wins, counted over every element the filter can select; +/- stays (level 99, drill true) - the
     regex bounds every state;
  c) neither fits - a spec ERROR that names the width needed and the fix ("width": 1600, a 1-up card, shorter rows).
An INFO line says in plain words what was chosen and why.
On a WEEK model every months-only feature (a "columns": "months" table, "totals", "month_dynarange", a chart / heatmap
over "x": "months", the trend / tabs widgets, a planning grid, a months widget) is a spec ERROR (week_check): the 12
month keys of a year do not exist there and are never computed.
"""
import json, re

C = None   # wss_compile (set by the accessor GR() before every call)

GRID_REFUSED = ('totals', 'variance', 'month_dynarange', 'hide_empty', 'heat', 'collapsed')
WEEK_FILTER_LEVELS = ('year', 'half', 'quarter', 'period')   # what the time filter of a week model lists (no weeks)
SAFE_RX = re.compile(r'^[\w .\-/]+$')   # time element names the regex can take literally ('.' matches itself or more)


def used(spec):
    return any(isinstance(p, dict) and p.get('columns') == 'time' for r in spec.get('rows') or [] if isinstance(r, dict)
               for p in r.get('panels') or [])


def _what(ri, pi, p):
    return 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))


# ------------------------------------------------------------------ week models: the months-only features refused
def week_check(m, spec):
    """a week model (wss_time.is_week): every feature that needs the 12 months of a year is a spec ERROR."""
    desc = '%s is a WEEK dimension (%s) - it has no 12 months to show' % (m.tdim, ' > '.join(m.pat.get('levels') or []))
    fix = 'a table with "columns": "time" (the time axis over the weeks), "columns": "versions", or a chart over members ("x": {"dim", "elements"})'
    for ri, row in enumerate(spec.get('rows') or []):
        if not isinstance(row, dict): continue
        for pi, p in enumerate(row.get('panels') or []):
            if not isinstance(p, dict): continue
            t, bad = p.get('type'), None
            if t == 'table':
                cols = p.get('columns', 'months')
                if cols == 'months': bad = '"columns": "months" shows the 12 months of a year' + (' (the default)' if 'columns' not in p else '')
                elif p.get('totals'): bad = '"totals" are the year totals after the 12 months'
                elif p.get('month_dynarange'): bad = '"month_dynarange" opens a year over its 12 months'
            elif t == 'input' and p.get('columns') != 'time': bad = 'a planning grid plans the 12 months of a year'
            elif t in ('trend', 'tabs'): bad = 'the %s widget draws the 12 months of the year' % t
            else:
                try: kinds = [k for _, k in C.panel_measures(m, p)]
                except Exception: kinds = []
                if 'months' in kinds or 'total' in kinds:
                    bad = ('"x": "months"%s draws the 12 months of a year' % (' (the default)' if 'x' not in p else '')) if 'x' in p or t in C.CHART_KIND \
                        else 'the %s panel reads the 12 months of a year' % t
            if bad: m.err.append('%s: %s - %s; give %s' % (_what(ri, pi, p), bad, desc, fix))


def filter_kw(m):
    """the time filter of a week model lists years, halves, quarters and periods - never the weeks or the cumulative
    _STD / _STG trees (wss_ops.month_filter "regex")."""
    alts = [C.T.regex(m.pat, lv)[1:-1] for lv in WEEK_FILTER_LEVELS if m.pat.get(lv)]
    d = str((m.f_by_role.get('time') or {}).get('default') or '')
    pth = C.T.week_path(m.pat, d, (m.prof.get('hierarchy') or {}).get(m.tdim))   # the selpath from the hierarchy parents
    return dict({'regex': '^(%s)$' % '|'.join(alts)}, **({'path': pth} if pth else {}))


# ------------------------------------------------------------------ the time-axis table: checks before the build
def grid_check(m, spec, prof, f_by_role):
    """every panel with "columns": "time" - what it needs (a read-only tree table, the time filter, the time hierarchy)
    and what it is not built with; marks the panel (p["_grid"]) for st_table."""
    W_ = spec.get('width') or C.L.ROW_W
    for ri, row in enumerate(spec.get('rows') or []):
        if not isinstance(row, dict): continue
        for pi, p in enumerate(row.get('panels') or []):
            if not isinstance(p, dict) or p.get('columns') != 'time': continue
            what = _what(ri, pi, p)
            if p.get('type') == 'input' and not p.get('_plan'): continue   # planning across time: wss_plan.axis_check said why
            if p.get('type') not in ('table', 'input'):
                m.err.append('%s: "columns": "time" (the time axis) is built for tables ("type": "table") and planning grids ("type": '
                             '"input")' % what); continue
            r_ = p.get('rows') if isinstance(p.get('rows'), dict) else {}
            bad = [k for k in GRID_REFUSED if p.get(k)]
            if bad:
                m.err.append('%s: "columns": "time" with %s - the time axis is its own DynaRange (the year, its periods and the '
                             'opened ones are columns of it); drop %s' % (what, ', '.join('"%s"' % k for k in bad), ' / '.join('"%s"' % k for k in bad))); continue
            if r_.get('nest') or r_.get('blocks'):
                m.err.append('%s: "columns": "time" with "%s" rows is not built yet (one ability per table) - one tree: "rows": '
                             '{"dim", "root", "level"}' % (what, 'nest' if r_.get('nest') else 'blocks')); continue
            if not r_.get('_tree'):
                m.err.append('%s: "columns": "time" needs the rows as a DynaRange ("rows": {"dim", "root", "level"}) - %s has no tree to '
                             'open' % (what, r_.get('dim'))); continue
            if r_.get('dim') in (m.tdim, m.vdim):
                m.err.append('%s: the rows of a time-axis table are members of another dimension than time or version' % what); continue
            tf = f_by_role.get('time')
            if not tf: continue   # "a time filter is required" is said by resolve
            if tf.get('picker') == 'year':
                m.err.append('%s: "columns": "time" opens the period the time filter selects - a year picker ("picker": "year") '
                             'selects only years; drop "picker"' % what); continue
            d_ = tf.get('default')
            if d_ is not None and not tf.get('base') and _level(m, str(d_)) not in _filter_levels(m):
                # review 2026-12-07: a default the filter does not list ("All Weeks", a week, a _STD element) - the ComboBox
                # would open on an element the user can never pick again, and the zoom has no year to open
                lv_ = [_pl(lv) for lv in _filter_levels(m)]
                m.err.append('%s: "columns": "time" - the %s filter opens on %s, which it does not list (it lists %s only) - give an '
                             'element of one of those levels as its "default" (e.g. %s), or leave "default" out' % (
                                 what, tf.get('label') or m.tdim, json.dumps(d_), ', '.join(lv_),
                                 next((e for e in m.els[m.tdim] if _level(m, e) in _filter_levels(m)), '?'))); continue
            h = (prof.get('hierarchy') or {}).get(m.tdim) or {}
            years = _years(m, h)
            if not years:
                m.err.append('%s: "columns": "time" opens the %s tree - the profile has no hierarchy of %s with years over their '
                             'periods (raw.json "hierarchy" from schema_DimensionListElements2)' % (what, m.tdim, m.tdim)); continue
            if not C.year_key(m, '@' + tf['var']):
                m.err.append('%s: "columns": "time" - the time naming %s has no year expression' % (what, C.T.describe(m.pat))); continue
            unsafe = sorted({e for y in years for e in C.tree_els(prof, m.tdim, y) if _level(m, e) and not SAFE_RX.match(str(e))})
            if unsafe:
                m.err.append('%s: "columns": "time" - %s names hold characters a text filter would read as a pattern (%s) - '
                             'ASK THE USER (the time axis filters the periods by name)' % (what, m.tdim, ', '.join(unsafe[:4]))); continue
            cw = C.L.layouts(W_).get(row.get('layout')) if W_ in C.L.GRID_WIDTHS else None
            cw16 = C.L.layouts(1600).get(row.get('layout')) if 1600 in C.L.GRID_WIDTHS else None
            p['_grid'] = {'what': what, 'width': W_, 'layout': row.get('layout'), 'card1600': (cw16[pi] - 16) if cw16 and pi < len(cw16) else None,
                          'card': (cw[pi] - 16) if cw and pi < len(cw) else None}


# ------------------------------------------------------------------ the fit planner (at build time, inside st_table)
def _level(m, e):
    """the level of a time element ('year', 'half', 'quarter', 'period', 'week' / 'month'), None for every special one
    (cumulative _STD / _STG, YTD / YTG, "~", -00, fiscal years, the top)."""
    pat = m.pat or {}
    s = str(e)
    if s.startswith('~') or C.TIME_SPECIAL_RX.search(s): return None
    if C.T.is_week(pat):
        r = C.T.week_level(pat, s)
        return r[0] if r else None
    r = C.T.parse(pat, s)
    return r[0] if r and r[0] in ('year', 'quarter', 'month') else None


def _levels(m):
    return [lv for lv in ((m.pat or {}).get('levels') or []) if lv != 'fiscal']


def _years(m, h):
    return [e for e in m.els[m.tdim] if _level(m, e) == 'year' and (h.get(e) or {}).get('children')]


def _kids(h, e):
    return list((h.get(e) or {}).get('children') or [])


def _subtree(h, e):
    out, todo = [], [e]
    while todo:
        x = todo.pop(0)
        if x in out: continue
        out.append(x)
        todo[0:0] = _kids(h, x)
    return out


def _filter_levels(m):
    """the levels the time filter lists: a week model years, halves, quarters and periods (filter_kw); a month model its
    years, quarters and months (the Month filter's tree)."""
    return [lv for lv in _levels(m) if lv != 'week'] if C.T.is_week(m.pat) else _levels(m)


def _selectable(m, h, years):
    lv_ = set(_filter_levels(m))
    return [e for y in years for e in _subtree(h, y) if _level(m, e) in lv_]


def _year_of(m, h, e):
    cur, n = e, 0
    while _level(m, cur) != 'year' and n < 12:
        ps = [x for x in (h.get(cur) or {}).get('parents') or [] if _level(m, x)]
        if not ps: return None
        cur, n = ps[0], n + 1
    return cur


def _names(m):
    return ((m.prof.get('names') or {}).get(m.tdim) or {}) if C.has_attr(m, m.tdim, note=False) else {}


def _full_cols(m, h, sel):
    """D25: what HFILTER(sel) + the filter regex shows fully opened - the real periods of its subtree."""
    return [e for e in _subtree(h, sel) if _level(m, e)]


def _zoom_cols(m, h, sel, kept, band, focus=True):
    """the zoom's columns for a selection: its year, every element of the kept levels in that year, the selection itself
    (unless it sits on a skipped level - a quarter without Names shows the year as it is) and the children of the FOCUS
    band element (worker D, import 2026-12-07 "no week columns visible": the selected period; at a year / half / quarter
    the current period when it lies inside the selection, else the selection's first period - _focus). focus=False: the
    pre-D rule (children only when the selection sits on the band level) - used when the focus cannot be built."""
    y = _year_of(m, h, sel)
    if y is None: return []
    out = [y] + [e for e in _subtree(h, y) if _level(m, e) in kept]
    lvls = _levels(m)
    skipped = [lv for lv in lvls[1:lvls.index(band)] if lv not in kept] if band in lvls else []
    if sel not in out and not (_level(m, sel) in skipped and _band_test(m, _level(m, sel), 'S')): out.append(sel)
    f = _focus(m, h, sel, band) if focus else (sel if _level(m, sel) == band else None)
    if f is not None and _level(m, f) == band: out += [c for c in _kids(h, f) if _level(m, c) and c not in out]
    return out


def current(m):
    """the current period of the model (the profile's "current", wss_model_profile.current_period) or None."""
    c = ((m.prof.get('current') or {}).get(m.tdim) or {}).get('period')
    return str(c) if c and c in set(m.els.get(m.tdim) or []) else None


def _ancestors(m, h, e):
    out, cur, n = [], e, 0
    while n < 12:
        ps = [x for x in (h.get(cur) or {}).get('parents') or [] if _level(m, x)]
        if not ps: break
        cur = ps[0]; out.append(cur); n += 1
    return out


def _first_band(m, h, e, band):
    cur, n = e, 0
    while _level(m, cur) != band and n < 12:
        ks = [k for k in _kids(h, cur) if _level(m, k)]
        if not ks: return None
        cur, n = ks[0], n + 1
    return cur if _level(m, cur) == band else None


def _focus(m, h, sel, band):
    """the band element whose children the zoom opens (worker D): the selection on the band level itself; else the
    current period when the selection holds it; else the selection's first band element (first child, down)."""
    if _level(m, sel) == band: return sel
    cur = current(m)
    if cur and _level(m, cur) == band and sel in _ancestors(m, h, cur): return cur
    return _first_band(m, h, sel, band)


def current_default(m, prof, tf):
    """worker D (import 2026-12-07: "the Week filter opened on the year"): a week model's time filter without a "default"
    opens on the CURRENT period - the profile's "current" (the last period the "Actualised" attribute marks, else the latest
    period with Actual data). Kept as it was (the year) when the profile has none or the filter does not list it."""
    c = current(m)
    if not c or _level(m, c) not in _filter_levels(m): return
    was = tf.get('default')
    tf['default'] = c
    src = ((prof.get('current') or {}).get(m.tdim) or {}).get('source') or 'the profile'
    print('  INFO time: the %s filter opens on the current %s %s - %s (instead of %s)' % (tf.get('label') or m.tdim, _level(m, c), c, src, was))


def _band_test(m, band, sref):
    """an Excel test that the selection sits on the band level, from the band's naming (2022-P5: MID(S,5,2)="-P"); None
    when the naming has no literal that tells (then the children are always added - and counted)."""
    t = (m.pat or {}).get(band) or ''
    if t.startswith('{yyyy}'):
        lit = re.match(r'[^{]*', t[6:]).group(0)
        return 'MID(%s,5,%d)="%s"' % (sref, len(lit), lit) if lit else None
    if t.endswith('{yyyy}'):
        lit = re.match(r'[^{]*', t).group(0)
        return 'LEFT(%s,%d)="%s"' % (sref, len(lit), lit) if lit else None
    return None


def _focus_formula(m, h, S, band):
    """the Parameter formula of the focus band element (rngGridFocus_<tag>, worker D): the selection on the band level;
    the current period when the selection is one of its ancestors (a literal list from the hierarchy); else the
    selection's first band element - PALO.ECHILD(..,1) once per level down, the level told by its naming
    (_band_test). None when a level above the band has no literal that tells it (then the pre-D zoom is built)."""
    lvls = _levels(m)
    if band not in lvls: return None
    bt = _band_test(m, band, S)
    if not bt: return None
    dq = m.tdim.replace('"', '""')
    def down(n):
        x = S
        for _ in range(n): x = 'PALO.ECHILD(rngDB,"%s",%s,1)' % (dq, x)
        return x
    above = [lv for lv in lvls[:lvls.index(band)] if lv in _filter_levels(m)]
    if not above or above[0] != lvls[0]: return None
    chain = down(lvls.index(band))   # the year (no literal names it): the innermost "else"
    for lv in above[1:]:             # half, quarter: each told by its naming
        t = _band_test(m, lv, S)
        if t is None: return None
        chain = 'IF(%s,%s,%s)' % (t, down(lvls.index(band) - lvls.index(lv)), chain)
    cur = current(m)
    if cur and _level(m, cur) == band:
        anc = [a for a in _ancestors(m, h, cur) if _level(m, a) in _filter_levels(m)]
        if anc:
            chain = 'IF(OR(%s),"%s",%s)' % (','.join('%s="%s"' % (S, a.replace('"', '""')) for a in anc), cur.replace('"', '""'), chain)
    return '=IF(%s,%s,%s)' % (bt, S, chain)


def _level_rx(m, lv, yexpr):
    """an Excel text expression: the regex of one level inside the year yexpr ('"&LEFT(@varWeek,4)&"-P([1-9]|1[0-3])')."""
    t = (m.pat or {}).get(lv)
    if not t or '{yyyy}' not in t: return None
    full = C.T.regex(dict(m.pat, **{lv: t.replace('{yyyy}', 'YYYYX')}), lv)[1:-1]
    return full.replace('YYYYX', '"&%s&"' % yexpr)


def _special_rx(m):
    if C.T.is_week(m.pat):
        return '|'.join('.*%s$' % re.escape(s.replace('{key}', '')) for s in (m.pat.get('special') or {}).get('cumulative') or []) or '.*~'
    return ('.*[Rr]12$|' if (m.pat or {}).get('r12') else '') + C.O.MONTH_REGEX[len('^(?!'):-1]   # as month_tfilter


def _count_txt(m, h, e, lvls):
    """'2 halves, 4 quarters, 12 periods, 52 weeks' - what a year holds below it."""
    out = []
    for lv in lvls[1:]:
        k = len([x for x in _subtree(h, e) if _level(m, x) == lv])
        if k: out.append('%d %s' % (k, _pl(lv) if k != 1 else lv))
    return ', '.join(out)


def _fits(m, c0, card, fz, n, head_px, need):
    tmp = C.DataSheet()
    for w_ in ([C.scroll_room(card, fz)] + ([card] if fz else [])):
        try:
            C.hm_widths(tmp, c0, w_, n, head_px, need); return True
        except C.SpecError: pass
    return False


def _need_px(need, n):
    """the card width n columns need: the row Names (with their indent) + n columns as wide as the largest value / header
    + the spare column (st_widths' own rule)."""
    return max(C.ST_LAB_MIN, need.get('lab', 0)) + n * max(56, need.get('mon', 0)) + C.ST_SPARE_PX


def _fmt(n): return '{:,}'.format(int(round(n)))


def plan(m, p, ds, c0, card, fz, head_px, need, ms_, fmt_v, tag):
    """the fit planner: decides FULL / ZOOM (or raises the ERROR), sizes the columns on ds, writes the zoom's Parameter
    cells (m.cmp), prints the INFO line. Returns the spare column (as hm_widths)."""
    g = p['_grid']
    h = (m.prof.get('hierarchy') or {}).get(m.tdim) or {}
    years = _years(m, h)
    sels = _selectable(m, h, years)
    tn = _names(m)
    lvls = _levels(m)
    # every column copy takes the template column's width: the largest value of any level (a year) and every Name shown
    shown = {e for y in years for e in _subtree(h, y) if _level(m, e)}
    need['mon'] = max(need.get('mon', 0), C.col_need(m, ms_, 'period', fmt_v),
                      max([C._tw(str(tn.get(e) or e)) + C.NUM_PAD for e in shown] or [0]))
    tf = m.f_by_role['time']; S = '@' + tf['var']
    title = p.get('title')
    full_n = max([len(_full_cols(m, h, s)) for s in sels] or [0])
    big = max(years, key=lambda y: len(_full_cols(m, h, y))) if years else None
    lvl_txt = lambda e: _count_txt(m, h, e, lvls)
    g['need'] = {'lab': max(C.ST_LAB_MIN, need.get('lab', 0)), 'col': max(56, need.get('mon', 0)), 'spare': C.ST_SPARE_PX, 'card': card}
    if _fits(m, c0, card, fz, full_n, head_px, need):
        g.update(mode='full', ncols=full_n, level=99)
        if C.T.is_week(m.pat):   # review 2026-12-07: a week model's cumulative _STD / _STG elements never show (the zoom's own rule)
            sx = '^(?!%s)' % _special_rx(m)
            g['tfilter'] = ('"%s",1,TRUE' % sx, '"%s";1;TRUE' % sx)
            g['level'] = len(lvls)   # worker D: "Drill down, begin at level" = every level open (99 opened root + 1 level only)
        spare = C.fit_scroll(m, p, fz, card, lambda w_: C.hm_widths(ds, c0, w_, full_n, head_px, need))
        print('  INFO time axis "%s": the whole year fits - %s fully open is %d columns (%s px of the card\'s %s): built as the D25 '
              'DynaRange (the selected period fully open, +/- on every level)' % (title, big, full_n, _fmt(_need_px(need, full_n)), _fmt(card)))
        return spare
    base = lvls[-1]
    bands = [lv for lv in reversed(lvls[1:-1])]   # deepest band first (weeks: period, quarter, half; months: quarter)
    empty = {lv for lv in lvls if tn and all(not str(tn.get(e) or '').strip() for e in shown if _level(m, e) == lv)
             and any(_level(m, e) == lv for e in shown)} if C.has_attr(m, m.tdim, note=False) else set()
    tried = []
    for band in bands:
        kid_lv = lvls[lvls.index(band) + 1]
        if band in empty or kid_lv in empty: continue   # its columns would show blank headers: never a band
        inter = lvls[1:lvls.index(band)]
        named = [lv for lv in inter if lv not in empty]   # a level whose Names are all empty would show blank headers
        cands = []
        for k_ in (named, []):
            if k_ + [band] not in cands: cands.append(k_ + [band])
        fz_ok = _focus_formula(m, h, S, band) is not None
        for kept in cands:
            per = {s: _zoom_cols(m, h, s, set(kept), band, fz_ok) for s in sels}
            n = max([len(v) for v in per.values()] or [0])
            tried.append((band, kept, n))
            if not _fits(m, c0, card, fz, n, head_px, need): continue
            # the zoom: the Parameter cells and the DynaRange's root / regex
            yk = C.year_key(m, S)
            alts = ['"&%s&"' % yk] + [_level_rx(m, lv, yk) for lv in kept]
            maxk = max([len(_kids(h, s)) for s in sels if _level(m, s) == band] or [0])
            kids = ''.join('&IFERROR("|"&PALO.ECHILD(rngDB,"%s",%s,%d),"")' % (m.tdim.replace('"', '""'), S, i + 1) for i in range(maxk))
            test = _band_test(m, band, S)
            fn = 'rngGridFocus_' + tag
            if fz_ok:   # worker D: the children of the focus period at EVERY selection (a year / half / quarter included)
                kids = ''.join('&IFERROR("|"&PALO.ECHILD(rngDB,"%s",%s,%d),"")' % (m.tdim.replace('"', '""'), fn, i + 1) for i in range(maxk))
                kid_part = kids
            else:
                kid_part = ('&IF(%s,""%s,"")' % (test, kids)) if (test and kids) else kids
            skip_t = [t_ for t_ in (_band_test(m, lv, S) for lv in lvls[1:lvls.index(band)] if lv not in kept) if t_]
            sel_part = ('"&IF(OR(%s),"","|"&%s)' % (','.join(skip_t), S)) if skip_t else '|"&%s' % S   # a skipped level's selection adds no column
            rx = '="^(?!%s)(%s%s%s&")$"' % (_special_rx(m), '|'.join(alts), sel_part, kid_part)
            rn, xn = 'rngGridRoot_' + tag, 'rngGridRx_' + tag
            m.cmp.append((rn, '=' + yk))
            if fz_ok: m.cmp.append((fn, _focus_formula(m, h, S, band)))
            m.cmp.append((xn, rx))
            y0 = _year_of(m, h, str(tf.get('default') or '')) or (years[0] if years else '')
            # worker D: the DynaRange opens every level of the zoom (the year, the kept levels, the focus period's weeks) -
            # "Drill down, begin at level" counts the levels of the FILTERED subset (v3: season level 2 = season + periods)
            lvl_ = 1 + len(kept) + 1 if fz_ok else 99
            g.update(mode='zoom', ncols=n, level=lvl_, band=band, kept=kept, root=rn, root_el=y0, struct='$"%s";0;false;;;;;;;' % rn,
                     tfilter=('%s,1,TRUE' % xn, '$"%s";1;TRUE' % xn), max_children=maxk, per=per, names=(rn, xn) + ((fn,) if fz_ok else ()),
                     focus=fz_ok)
            spare = C.fit_scroll(m, p, fz, card, lambda w_: C.hm_widths(ds, c0, w_, n, head_px, need))
            skipped = [lv for lv in lvls[1:lvls.index(band)] if lv not in kept]
            print('  INFO time axis "%s": %s open for the selected %s - %s fully open (the year, %s = %d columns) would need %s px, '
                  'the card has %s; built as the year + %s%s + the selected %s\'s %s (at most %d columns, %s px, the most any '
                  'selection of the %s filter shows; +/- inside them)' % (
                      title, _pl(kid_lv), band, big, lvl_txt(big), full_n, _fmt(_need_px(need, full_n)), _fmt(card),
                      ' + '.join('its %s' % _pl(lv) for lv in kept), (' (%s skipped%s)' % (', '.join(_pl(lv) for lv in skipped),
                      ' - no Names' if any(lv in empty for lv in skipped) else ' to fit')) if skipped else '', band, _pl(kid_lv),
                      n, _fmt(_need_px(need, n)), m.tdim))
            if fz_ok:
                print('  INFO time axis "%s": the %s always show - those of the selected %s; at a %s the current %s inside it%s, else its '
                      'first %s; every level opens (DynaRange level %d)' % (title, _pl(kid_lv), band, ' / '.join(lv for lv in lvls[:lvls.index(band)]),
                      band, ' (%s)' % current(m) if current(m) else '', band, lvl_))
            return spare
    # c) nothing fits: the ERROR names the width that is needed and the fix
    best = min(tried, key=lambda x: x[2]) if tried else (None, [], full_n)
    nmin = best[2]
    need_px = _need_px(need, nmin)
    c16 = g.get('card1600')
    fix = []
    if g.get('width') != 1600 and c16 and need_px <= c16: fix.append('"width": 1600 (its card then has %s px)' % _fmt(c16))
    elif g.get('width') != 1600 and c16: fix.append('"width": 1600 is not enough either (%s px)' % _fmt(c16))
    fix += (['a 1-up card'] if g.get('layout') != '1-up' else []) + ['shorter row Names and header (they need %s px)' % _fmt(max(C.ST_LAB_MIN, need.get('lab', 0)))]
    raise C.SpecError('%s: the time axis does not fit its card even as a zoom - the smallest zoom (%s) needs %s px for %d columns '
                      '(each %s px for the largest value or Name), the card has %s; it is never built cut - give %s' % (
                          g.get('what') or 'table "%s"' % title,
                          ('the year + its %s + the selected %s\'s %s' % (_pl(best[0]), best[0], _pl(lvls[lvls.index(best[0]) + 1]))) if best[0] else 'the year fully open',
                          _fmt(need_px), nmin, _fmt(max(56, need.get('mon', 0))), _fmt(card), ', or '.join(fix)))


def _pl(lv):
    return {'half': 'halves', 'quarter': 'quarters', 'period': 'periods', 'week': 'weeks', 'month': 'months', 'year': 'years'}.get(lv, lv)


def mock_cols(m, p):
    """the mockup's header columns of a time-axis table at the filter's opening selection, as the build opens them."""
    g = p.get('_grid') or {}
    h = (m.prof.get('hierarchy') or {}).get(m.tdim) or {}
    tn = _names(m)
    d = str((m.f_by_role.get('time') or {}).get('default') or '')
    if g.get('mode') == 'zoom': cols = _zoom_cols(m, h, d, set(g.get('kept') or []), g.get('band'), bool(g.get('focus')))
    else: cols = _full_cols(m, h, d)
    order = {e: i for i, e in enumerate(_subtree(h, _year_of(m, h, d) or d))}
    cols = sorted(cols, key=lambda e: order.get(e, 1e9))
    return [[str(tn.get(e) or e), None, None] for e in cols]


def states(m, p):
    """every state the user can reach: {selection: [the columns it shows fully opened]} - the width proof's input (tests)."""
    g = p.get('_grid') or {}
    h = (m.prof.get('hierarchy') or {}).get(m.tdim) or {}
    sels = _selectable(m, h, _years(m, h))
    if g.get('mode') == 'zoom': return {s: _zoom_cols(m, h, s, set(g['kept']), g['band'], bool(g.get('focus'))) for s in sels}
    return {s: _full_cols(m, h, s) for s in sels}


# ------------------------------------------------------------------ the zoom's regex, evaluated offline (drawing, tests)
def _split(f, sep):
    out, cur, depth, q = [], '', 0, False
    for ch in f:
        if ch == '"': q = not q
        if not q:
            if ch == '(': depth += 1
            elif ch == ')': depth -= 1
            elif ch == sep and depth == 0: out.append(cur); cur = ''; continue
        cur += ch
    out.append(cur)
    return out


def eval_text(f, var, kids, ref=None):
    """the text the zoom's Parameter formula gives (rngGridRx_<tag> as plan writes it): string literals joined by &,
    @variables (var(name) -> value), LEFT / RIGHT / MID, IF(a="b", x, y), IFERROR(x, y) and PALO.ECHILD(rngDB, dim, el, i)
    (kids(el) -> the children in the profile hierarchy; past the last child = an error). Anything else raises ValueError."""
    f = f.strip()
    if f.startswith('='): f = f[1:].strip()
    parts = _split(f, '&')
    if len(parts) > 1: return ''.join(eval_text(x, var, kids, ref) for x in parts)
    if re.fullmatch(r'"((?:[^"]|"")*)"', f): return f[1:-1].replace('""', '"')
    mv = re.fullmatch(r'@(\w+)', f)
    if mv: return str(var(mv.group(1)))
    if ref is not None and re.fullmatch(r'rngGrid\w+', f):   # worker D: another Parameter cell of the zoom (rngGridFocus_<tag>)
        return eval_text(ref(f), var, kids, ref)
    mf = re.fullmatch(r'([A-Z][A-Z.]*)\((.*)\)', f, re.S)
    if not mf: raise ValueError('not evaluated: %s' % f[:60])
    fn, args = mf.group(1).upper(), _split(mf.group(2), ',')
    if fn == 'LEFT': return eval_text(args[0], var, kids, ref)[:int(args[1])]
    if fn == 'RIGHT': return eval_text(args[0], var, kids, ref)[-int(args[1]):]
    if fn == 'MID': return eval_text(args[0], var, kids, ref)[int(args[1]) - 1:int(args[1]) - 1 + int(args[2])]
    if fn == 'IFERROR':
        try: return eval_text(args[0], var, kids, ref)
        except LookupError: return eval_text(args[1], var, kids, ref)
    if fn == 'OR':
        return 'TRUE' if any(_cond(x, var, kids, ref) for x in args) else 'FALSE'
    if fn == 'IF':
        return eval_text(args[1] if _cond(args[0], var, kids, ref) else args[2], var, kids, ref)
    if fn == 'PALO.ECHILD':
        ks = kids(eval_text(args[2], var, kids, ref)); i = int(args[3])
        if not 1 <= i <= len(ks): raise LookupError('no child %d' % i)
        return str(ks[i - 1])
    raise ValueError('not evaluated: %s' % fn)


def _cond(f, var, kids, ref=None):
    f = f.strip()
    if re.match(r'OR\(', f, re.I): return eval_text(f, var, kids, ref) == 'TRUE'
    a, b = _split(f, '=')
    return eval_text(a, var, kids, ref) == eval_text(b, var, kids, ref)


def zoom_regex(formula, var, h, ref=None):
    """the compiled regex of a zoom at the selection var() gives (the drawing's and the tests' reading of rngGridRx_);
    ref(name) -> the formula of another zoom Parameter cell (rngGridFocus_<tag>)."""
    return re.compile(eval_text(formula, var, lambda e: list((h.get(e) or {}).get('children') or []), ref))
