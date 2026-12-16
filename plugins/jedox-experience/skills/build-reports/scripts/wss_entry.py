#!/usr/bin/env python3
"""3.0.0 Round G+J (2026-12-03) - opt-in planning abilities of wss_compile.py, loaded only when a report.json uses one (a
standard report never parses this file). The compiler sets C (itself) before the first call. Keys and refusals:
references/planning-entry.md.

  entry table   an input panel "columns": "measures" - one row per element (a DynaRange over "root", or listed rows), one
                TYPED column per measure, read-only "show" columns and an optional "comment" column (a TEXT measure), no
                months: the reference reports' "Rate & Cost Parameters" (Drivers and Rate Card, FR7) and "Office Commentary"
                (Actuals and Variance, FR17). Sized to fit the wide card of a wide+narrow row (732 / 828 px) or a 2-up
                card, so it sits beside the chart of its effect. The time coordinate is the period filter's selection
                (a year = an entry splashes into its months, as the 12-month grid's year column: the same lock and the
                same rate / C:-rule refusals) or a "time" pin (a base month or a year, shown in the header).
  paging        an input panel "paging": N (5-100 rows per page) - the DynaRange lists one page of the BASE members under
                its root (PALO.SORT Limit_count / Limit_start), with the reference reports' pager under the table (Salary Review /
                Workforce Plan: << First, < Prev, "Page x of y", Next >, Last >>) and its macro (Module1: _nv, pg_first,
                pg_prev, pg_next, pg_last - define_variable('varStart', ...) + __recalc()). The macro run is unproven
                until the user's import.
Reference columns on a LINE-ITEM grid (rows = the measure dimension) are built by wss_compile.input_lines itself."""
C = None
import json, re

ENTRY_REFUSED = {'reference': 'reference columns', 'splash': 'a splash dropdown', 'year': 'a grid "year"', 'year_picker': 'a grid Year ComboBox'}
PG_MIN, PG_MAX = 5, 100
PAGER_H = 40          # the pager row: 32 px buttons + 6 / 2 px padding (Salary Review r4ic0ir1ir2)
PG_BTN = (84, 32)     # the reference reports' pager buttons
PG_GAP = 10
PG_LABEL_W = 420
PG_BUTTONS = (('first', '«  First', 'pg_first', 'first page'), ('prev', '‹  Prev', 'pg_prev', 'previous page'),
              ('next', 'Next  ›', 'pg_next', 'next page'), ('last', 'Last  »', 'pg_last', 'last page'))
# Salary Review / Workforce Plan, Button "btn20" (the style as Designer saved it; its three greys #DCE7F3 / #D0D5DD / #6B7280
# are no design tokens - mapped to #E6E8EC / #E5E7EB / #637381; the icon is the plugin's blank icon, as every button of it)
PG_STYLE = {"bgColor": {"normal": "#FFFFFF", "hover": "#EDF5FA", "press": "#E6E8EC"},
            "icon": {"width": 16, "height": 16, "payload": None, "img_type": None, "align": "left", "gap": 8, "originalWidth": 16, "originalHeight": 16},
            "font": {"color": "#20355F", "family": "Segoe UI,sans-serif", "style": "normal", "weight": 700, "decoration": "none", "size": "12"},
            "padding": {"top": 4, "bottom": 4, "left": 10, "right": 10}, "textHorAlign": "center", "textVerAlign": "center",
            "borderTop": "1px solid #E5E7EB", "borderRight": "1px solid #E5E7EB", "borderBottom": "1px solid #E5E7EB",
            "borderLeft": "1px solid #E5E7EB", "borderRadius": {"topLeft": 6, "topRight": 6, "bottomRight": 6, "bottomLeft": 6}}
# the page label "pg22" of Salary Review
PG_LABEL_STYLE = {"bgColor": "transparent", "borderRadius": {"topLeft": 0, "topRight": 0, "bottomRight": 0, "bottomLeft": 0},
                  "font": {"color": "#637381", "size": "12", "unit": "px", "family": "Segoe UI,sans-serif", "style": "normal", "weight": 400, "decoration": "none"},
                  "padding": {"top": 0, "bottom": 0, "left": 0, "right": 0}, "textHorAlign": "center", "textVerAlign": "middle",
                  "borderTop": "1px none #000000", "borderRight": "1px none #000000", "borderBottom": "1px none #000000",
                  "borderLeft": "1px none #000000", "borderColor": "transparent"}
# the reference reports' macro (Salary Review, Module1), the functions unchanged; only the comment line is ours
MACRO_SRC = """// Paging of a long list - the pager of Salary Review / Workforce Plan (jedox-experience, opt-in "paging").
function _nv($n)
{
  $v = activeworkbook()->names->item($n)->value;
  if ($v instanceof variant_error || $v === '' || $v === null) return 0;
  return intval($v);
}

function pg_first() { define_variable('varStart', 0); return __recalc(); }

function pg_prev()
{
  $s = _nv('rngPgStart') - _nv('rngPgSize');
  if ($s < 0) $s = 0;
  define_variable('varStart', $s);
  return __recalc();
}

function pg_next()
{
  $s = _nv('rngPgStart') + _nv('rngPgSize');
  if ($s > _nv('rngPgLast')) $s = _nv('rngPgLast');
  define_variable('varStart', $s);
  return __recalc();
}

function pg_last() { define_variable('varStart', _nv('rngPgLast')); return __recalc(); }
"""
MACRO_FUNCS = ["_nv", "pg_first", "pg_prev", "pg_next", "pg_last"]
PG_VAR = 'varStart'


def _info(m, line):
    m.grid_fixed_info = getattr(m, 'grid_fixed_info', []) + [line]


def _time_pin(m, p):
    """(element, kind) of the entry table's time coordinate: the "time" pin, else the period filter's selection (a year
    in a planning report): kind 'month' (a base element), 'year' (a consolidation: an entry splashes into its months)."""
    t = p.get('time')
    if isinstance(t, str):
        ty = ((m.prof.get('types') or {}).get(m.tdim) or {}).get(t)
        return t, ('year' if ty == 'consolidated' else 'month')
    return None, 'year'


# ------------------------------------------------------------------ checks (wss_compile.resolve, one per input panel)
def entry_check(m, p, rdim, what):
    """"columns": "measures" on an input panel - the measures as columns, no months."""
    if p.get('columns') != 'measures':
        m.err.append('%s: "columns" on an input panel is "measures" (an entry table: one typed column per measure, no months) - '
                     'a 12-month grid takes no "columns"' % what); return
    if rdim == m.mdim:
        m.err.append('%s: an entry table has the measures as columns - its rows are another dimension (offices, products), not '
                     'the line items of %s' % (what, m.mdim)); return
    for k, txt in ENTRY_REFUSED.items():
        if k in p: m.err.append('%s: %s on an entry table ("columns": "measures") is not available - it is built on the 12-month grid' % (what, txt))
    ms = p.get('measures')
    if not isinstance(ms, list) or not ms or not all(isinstance(x, str) for x in ms): return   # the compiler names it
    t, kind = _time_pin(m, p)
    if 'time' in p:
        if not isinstance(t, str) or not m.need(m.tdim, t, '%s "time"' % what): return
        if kind == 'year':
            py_ = C.T.parse(m.pat, t, 'year') if m.pat else None
            if not py_ or py_[0] != 'year':
                m.err.append('%s: "time" "%s" is a consolidation of %s but no year - pin a base month (e.g. "%s") or a year'
                             % (what, t, m.tdim, C.T.make(m.pat, 'month', 2027, 1) if m.pat else '2027-01')); return
    where = ('the year "%s"' % t) if t and kind == 'year' else ('"%s"' % t) if t else 'the year the period filter selects'
    for mm in ms:
        if kind != 'year': break
        if C.is_rate(m, mm) or C.rate_like(m, mm):
            m.err.append('%s: "%s" is a rate / price - typed at %s it would splash a sum over the months (the 12-month grid keeps a '
                         'rate\'s year total read-only too); show it as a read-only "show" column, or pin a base month ("time")' % (what, mm, where))
        elif C.c_rule_measure(m, mm):
            m.err.append('%s: "%s" is calculated by a C: rule on consolidated cells - at %s (a consolidation of %s) Jedox refuses the '
                         'entry; show it ("show"), or pin a base month ("time")' % (what, mm, where, m.tdim))
    cm = p.get('comment') if isinstance(p.get('comment'), str) else None
    _info(m, '%s: entry table - %s typed at %s%s%s, one row per %s element' % (
        what, ', '.join(ms), where, ' (an entry splashes into its months, the lock of the year total)' if kind == 'year' else '',
        (' + read-only %s' % ', '.join(p.get('show'))) if p.get('show') else '', rdim) + (' + comment "%s"' % cm if cm else ''))


def paging_check(m, p, rdim, what, spec, fdims):
    """"paging": N on an input panel (a DynaRange over "root"): N rows per page."""
    n = p.get('paging')
    if isinstance(n, bool) or not isinstance(n, int) or not PG_MIN <= n <= PG_MAX:
        m.err.append('%s: "paging" is the number of rows per page, %d to %d (e.g. 20)' % (what, PG_MIN, PG_MAX)); return
    rows_ = p.get('rows') or {}
    if rdim == m.mdim:
        m.err.append('%s: "paging" on a line-item grid (rows = %s) - a line-item tree is short and expands; page a long list of '
                     'members (employees, customers, products)' % (what, m.mdim)); return
    if not rows_.get('root') or rows_.get('elements'):
        m.err.append('%s: "paging" pages a DynaRange - give the rows a "root" (the members under it are listed, a page at a time)' % what); return
    pg = [q for r_ in spec.get('rows') or [] for q in r_.get('panels') or [] if isinstance(q, dict) and 'paging' in q]
    if len(pg) > 1 and pg[0] is not p:
        m.err.append('%s: a second paged list - one paged list per report (one pager macro, one @varStart)' % what); return
    if p.get('freeze'):
        m.err.append('%s: "paging" and "freeze" - a page is short; drop "freeze"' % what)
    W_ = spec.get('width') or C.L.ROW_W   # merge review 12-03: the pager row (4 buttons + the page label) must fit its card
    loc_ = [(r_.get('layout'), i_) for r_ in spec.get('rows') or [] if isinstance(r_, dict) for i_, q in enumerate(r_.get('panels') or []) if q is p]
    if loc_ and W_ in C.L.GRID_WIDTHS and loc_[0][0] in C.L.layouts(W_):
        ws_ = C.L.layouts(W_)[loc_[0][0]]; cw_ = ws_[min(loc_[0][1], len(ws_) - 1)] - 2 * C.L.CARD_PAD
        lab_ = C.L.text_px('Page 10 of 10  ·  rows 191–200 of 200', 'hint')
        need_ = 4 * C.L.PAGER_BTN[0] + 4 * C.L.PAGER_GAP + lab_
        if cw_ < need_:
            m.err.append('%s: the pager (4 buttons and the page label) needs %d px, its card gives %d - put the paged list in a wider '
                         'card (1-up, 2-up, the wide card of wide+narrow)' % (what, need_, cw_))
    if not m.need(rdim, rows_['root'], what): return
    bases = page_bases(m, rdim, rows_['root'])
    f_ = (fdims or {}).get(rdim)
    if f_:
        _info(m, '%s: paged list (%d per page) of the base members under the %s filter\'s selection (@%s) - the root "%s" holds %d'
              % (what, n, rdim, f_['var'], rows_['root'], len(bases)))
    elif len(bases) <= n:
        _info(m, '%s: "paging" %d - the %d base members under "%s" fit one page; the pager shows "Page 1 of 1"' % (what, n, len(bases), rows_['root']))
    else:
        _info(m, '%s: paged list - %d base members under "%s", %d per page (%d pages): << First, < Prev, "Page x of y", Next >, '
              'Last >> under the table (macro Module1, run unproven until the import)' % (what, len(bases), rows_['root'], n, -(-len(bases) // n)))


def page_bases(m, dim, root):
    types = (m.prof.get('types') or {}).get(dim) or {}
    return [e for e in C.tree_els(m.prof, dim, root) if types.get(e) != 'consolidated']


def page_rows(m, p):
    """the rows a page shows at the start: the page size, fewer when the root holds fewer base members."""
    r_ = p['rows']
    return max(1, min(int(p['paging']), len(page_bases(m, r_['dim'], r_['root'])) or int(p['paging'])))


# ------------------------------------------------------------------ the entry table (wss_compile.input_block)
def entry_widths(m, p, rdim, rows_, cols, cm, card):
    """[px] of the label column, of every measure column, of the comment column - from the Names (bold header, rows with
    their indent) and the profile's magnitudes (as plan_widths); the room left in the card goes to the columns (TABLE_FILL)."""
    try:
        import wss_render as R
        tw = R.text_w
    except Exception:
        tw = lambda t, px, b=False: C.L.label_px(t, px * 3 / 4, b) - 8
    names = m.prof.get('names') or {}
    nm_of = lambda d, e: ((names.get(d) or {}).get(e) or e)
    lb_ = p.get('labels') if isinstance(p.get('labels'), dict) else {}
    pad, spare = 6, 14
    def sample(mm):
        v = C.mag_max(m, mm) or 9999999
        d = max(1, len('%d' % max(1, round(abs(v)))))
        return ('-' if C.can_be_negative(m, mm) else '') + '{:,}'.format(10 ** d - 1) + ('.99' if C.rate_like(m, mm) else '')
    h = (m.prof.get('hierarchy') or {}).get(rdim)
    if rows_.get('elements'): els = [(e, 0) for e in rows_['elements']]
    elif p.get('paging'): els = [(e, 0) for e in page_bases(m, rdim, rows_['root'])]   # a flat page of base members
    elif h and rows_.get('root') in h:
        els = []
        def walk(e, dp, seen):
            if e in seen or str(e).startswith('~'): return
            seen.add(e); els.append((e, dp))
            for ch in (h.get(e) or {}).get('children', []): walk(ch, dp + 1, seen)
        walk(rows_['root'], 0, set())
    else: els = [(rows_.get('root') or 'Product Group 10', 0)]
    b_px = max([tw(nm_of(rdim, e), 12, True) + 12 * dp + pad for e, dp in els] + [tw(p.get('row_header') or rdim, 12, True) + pad, 90])
    c_px = [max(tw(str(lb_.get(mm) or nm_of(m.mdim, mm)), 12, True) + pad, tw(sample(mm), 12, True) + pad, 60) for mm in cols]
    com = C.COMMENT_PX if cm else 0
    need = b_px + sum(c_px) + com + spare
    if need > card:
        L_ = C.L
        wide = {W_: L_.layouts(W_)['wide+narrow'][0] - 16 for W_ in L_.GRID_WIDTHS}
        raise C.SpecError('the entry table "%s" needs %d px (rows %d + %s%s + %d), its card has %d - shorter "labels" for the '
                          'measures, fewer columns, or a wider card (the wide card of wide+narrow: %s; 1-up)'
                          % (p.get('title'), need, b_px, ' + '.join('%s %d' % (mm, w_) for mm, w_ in zip(cols, c_px)),
                             (' + comment %d' % com) if com else '', spare, card,
                             ', '.join('%d at %d' % (v, k) for k, v in sorted(wide.items()))))
    used = need - spare
    full = p.get('_card') or card
    if used < C.L.TABLE_FILL * full:   # Round B: a table ends on its card edge - the room goes to its columns (no filler)
        add = card - spare - used
        b_add = min(add // 3, 120)
        b_px += b_add; add -= b_add
        k = len(c_px) + (1 if com else 0)
        each = add // max(1, k)
        c_px = [w_ + each for w_ in c_px]
        if com: com += add - each * len(c_px)
    return int(round(b_px)), [int(round(x)) for x in c_px], int(round(com))


def entry_block(m, p, tag, lbl, ds, fmts, copy, post, bindings, sheet='Data'):
    """the entry table: B = the row element (its Name), C.. one column per measure (typed, then "show"), a comment column,
    a spare column; hidden: the key row (time key in A, a measure key above each column), the flag row (B = closed months,
    a flag per typed column: the version open and the time open), the row's base flag. Typed cells are bare
    PALO.DATAC(..,"Input") in a locked input class, opened by a conditional format; "show" cells read the report's value
    layer, locked and grey; the comment cell writes the TEXT measure in the Input layer."""
    rows_ = p['rows']; rdim = rows_['dim']
    dyn = bool(rows_.get('root')) and not rows_.get('elements')
    rel = [None] if dyn else list(rows_['elements'])
    ins, shows = list(p.get('measures') or []), list(p.get('show') or [])
    cols = ins + shows
    cm = p.get('comment') if isinstance(p.get('comment'), str) else None
    vv = '@' + m.f_by_role['version']['var']
    if p.get('version'): vv = C.qs(p['version'])
    tpin, tkind = _time_pin(m, p)
    tv = C.qs(tpin) if tpin else '@' + m.f_by_role['time']['var']
    vt = next((d for d in m.dims if {'input', 'adjusted'} <= {e.lower() for e in m.els[d]}), None)
    vt_in = next((e for e in m.els[vt] if e.lower() == 'input'), 'Input') if vt else None
    fmt_of = {mm: ('0.0%' if C.number_format(m, [mm], 'period') == '0.0%' else C.PLAN_FMT_RATE if C.rate_like(m, mm) else C.PLAN_FMT) for mm in cols}
    fmts.update(fmt_of.values())
    if cm: fmts.add(C.TEXT_FMT)
    C0 = 3
    MC = list(range(C0, C0 + len(cols)))
    CC = C0 + len(cols) if cm else None
    SP = (CC or MC[-1]) + 1
    FB = SP + 1
    col = C.col
    r0 = ds.block(len(rel) + 4)
    kr, fr, hr = r0, r0 + 1, r0 + 2
    ds.put(1, kr, '=' + tv, 'label')                                  # A: the time key
    for c, mm in zip(MC, cols): ds.put(c, kr, mm, 'label')            # the measure keys
    if cm: ds.put(CC, kr, cm, 'label')
    attr = p.get('lock_attribute') or m.spec.get('lock_attribute')
    ds.put(2, fr, ('=VALUE("0"&PALO.DATA(rngDB,"#_%s","%s",%s,"~"))' % (m.vdim, attr, vv)) if attr else 0, 'label')
    acts = [v for v in m.els[m.vdim] if C.ACTUAL_RX.match(v)]
    open_ = 'NOT(OR(%s))' % ','.join('%s="%s"' % (vv, a) for a in acts) if acts else 'TRUE()'
    if tkind == 'year': t_open = '$B$%d=0' % fr                       # a year: open only while no month of it is closed (the year column's lock)
    else:
        pm = C.T.parse(m.pat, tpin, 'month') if m.pat else None
        t_open = ('%d>$B$%d' % (pm[2], fr)) if pm and pm[0] == 'month' and len(pm) > 2 and pm[2] else 'TRUE()'
    for c in MC[:len(ins)]: ds.put(c, fr, '=AND(%s,%s)' % (open_, t_open), 'label')
    if cm: ds.put(CC, fr, '=AND(%s)' % open_, 'label')                 # a note is open whenever the version is
    ds.put(2, hr, p.get('row_header') or '=Dim%d' % (m.dims.index(rdim) + 1), 'head')
    lb_ = p.get('labels') if isinstance(p.get('labels'), dict) else {}
    for c, mm in zip(MC, cols):
        ds.put(c, hr, ('="%s"' % str(lb_[mm]).replace('"', '""')) if lb_.get(mm) else C.caption(m, m.mdim, '%s$%d' % (col(c), kr)), 'head_r')
    if cm: ds.put(CC, hr, C.caption(m, m.mdim, '%s$%d' % (col(CC), kr)), 'head')
    ds.hidden_rows.update({kr, fr}); ds.hidden_cols.update({1, FB})
    guard = p.get('base_only') is True
    need_base = guard or (tkind == 'month' and any(C.c_rule_measure(m, mm) for mm in ins))
    r = t0 = hr + 1
    based_cols = [c for c, mm in zip(MC[:len(ins)], ins) if guard or (tkind == 'month' and C.c_rule_measure(m, mm))]
    fixed_rows = []
    for e in rel:
        if dyn:
            el_ref = '$B$%d' % t0
            ds.cells[(2, r)] = ('', 'el_label')
        else:
            ds.put(1, r, e, 'label'); el_ref = '$A%d' % r
            ds.put(2, r, C.caption(m, rdim, '$A%d' % r), 'el_label')
        for c, mm in zip(MC, cols):
            ov = {rdim: el_ref, m.mdim: '%s$%d' % (col(c), kr), m.tdim: '$A$%d' % kr}
            if mm in ins:
                if vt: ov[vt] = C.qs(vt_in)
                cons_ = (bool(tpin) and tkind == 'year') or (not dyn and bool(((m.prof.get('hierarchy') or {}).get(rdim) or {}).get(e, {}).get('children')))
                ds.put(c, r, '=' + C.read(m, ov), ('in_tot:' if cons_ and c not in based_cols else 'in:') + fmt_of[mm])   # 12-08: a consolidated row / a year = Input Total
            else:
                ds.put(c, r, '=' + C.read(m, ov), 'calc:' + fmt_of[mm])
        if cm:
            ov = {rdim: el_ref, m.mdim: '%s$%d' % (col(CC), kr), m.tdim: '$A$%d' % kr}
            if vt: ov[vt] = C.qs(vt_in)
            ds.put(CC, r, '=' + C.read(m, ov), 'in_text')
        ds.put(FB, r, ('=' + C.base_coord_flag(m, rdim, el_ref, vt)) if need_base else 1, 'label')
        fixed_rows.append(r)
        r += 1
    t1 = r - 1
    for c in MC[:len(ins)]:
        if c in based_cols: ds.cf.append(('%s%d:%s%d' % (col(c), t0, col(c), t1), 'AND(%s$%d,$%s%d=1)' % (col(c), fr, col(FB), t0)))
        else: ds.cf.append(('%s%d:%s%d' % (col(c), t0, col(c), t1), '%s$%d=TRUE()' % (col(c), fr)))
    if cm: ds.cf.append(('%s%d:%s%d' % (col(CC), t0, col(CC), t1), '%s$%d=TRUE()' % (col(CC), fr)))
    paged = bool(p.get('paging')) and dyn
    if dyn:
        hb = 'dr_' + tag
        copy('dynarange', hb, sheet)
        filt = m.f_by_dim.get(rdim)
        root = '@' + filt['var'] if filt else C.qs(rows_['root'])
        d_ = {'dim': rdim, 'root': root, 'root_el': rows_['root'], 'alias': C.has_attr(m, rdim),
              'src': [2, t0, FB, t1], 'lctn': '=$B$%d:$%s$%d' % (t0, col(FB), t1), 'level': int(rows_.get('level', 2)), 'sheet': sheet}
        if paged: d_['pg'] = True
        post.append(('dynarange', hb, d_))
        shown = page_rows(m, p) if paged else C.shown_rows(m, rdim, rows_['root'], int(rows_.get('level', 2)))
        content, spare_px = 20 * (1 + shown), 2 * 20
    else:
        content, spare_px = 20 * (1 + len(rel)), 20
    fz_ = None if paged or not dyn else C.freeze_for(m, rdim, rows_['root'], 1, 20, 20, 1)
    card = p.get('_card') or (C.L.layouts(C.L.ROW_W)['2-up'][0] - 16)
    wb_, wc_, wcm_ = C.fit_scroll(m, p, fz_, card, lambda w_: entry_widths(m, p, rdim, rows_, cols, cm, w_))
    u = lambda px: round(px / 7.0, 2)
    ds.widths[1] = max(ds.widths.get(1, 0), 16)
    ds.widths[2] = max(ds.widths.get(2, 0), u(wb_))
    for c, w_ in zip(MC, wc_): ds.widths[c] = max(ds.widths.get(c, 0), u(w_))
    if cm: ds.widths[CC] = max(ds.widths.get(CC, 0), u(wcm_))
    ds.widths[SP] = max(ds.widths.get(SP, 0), 2)
    ds.widths[FB] = max(ds.widths.get(FB, 0), 12)
    fr_name = 'frm_' + tag
    copy('frame', fr_name, sheet)
    rng = '=$B$%d:$%s$%d' % (hr, col(SP), t1 + 2)
    post.append(('frame', fr_name, rng, sheet))
    bindings.append((tag, 'input (entry table: measures as columns%s)' % (', DynaRange over %s' % rdim if dyn else ''), '%s!%s' % (sheet, rng[1:])))
    return C.framed(C.table_panel({'title': {'name': lbl, 'text': C.grid_title(p)}, 'kind': 'frame', 'sheet': sheet, 'name': fr_name}, content, spare_px), fz_)


# ------------------------------------------------------------------ paging: the subset, the Parameter cells, the pager, the macro
def paged_subset(d_, alias, tf_):
    """(ss_func, _gendata structural, _gendata sorting) of a paged DynaRange: the base members under the root (HFILTER
    Hide 2 = no consolidated element - the Location list of Salary Review), one page (PALO.SORT Limit_count = rngPgSize,
    Limit_start = rngPgStart - the Employee list of Salary Review). The SAME subset without the two limits is rngPgTotal."""
    ss = ('=PALO.SUBSET(rngDB,"%s",1,%s,PALO.HFILTER(%s,0,false,2,,,,,,),PALO.TFILTER(%s),,,,PALO.SORT(1,4,,0,,0,1,rngPgSize,rngPgStart))'
          % (d_['dim'].replace('"', '""'), alias, d_['root'], tf_[0]))
    struct = ('$"%s";0;false;2;;;;;;' % d_['root'].lstrip('@')) if d_['root'].startswith('@') else ('"%s";0;false;2;;;;;;' % str(d_['root_el']).replace('"', '""'))
    return ss, struct, '1;4;;0;;0;1;$rngPgSize;$rngPgStart'


def total_formula(m, rdim, root):
    al = '"Name"' if C.has_attr(m, rdim) else ''
    return ('=PALO.SUBSETSIZE(rngDB,"%s",1,%s,PALO.HFILTER(%s,0,false,2,,,,,,),PALO.TFILTER("[^~]",1,false),,,,PALO.SORT(1,4,,0,,0,1,,))'
            % (rdim.replace('"', '""'), al, root))


def pager_build(m, p, ri, pi, lpanel, copy, post, canvas, hold):
    """the pager under the paged table (inside its card): First, Prev, the page label, Next, Last - Buttons whose click runs
    Module1.pg_*; the Parameter cells and the macro are written by params() / macro_post()."""
    rdim = p['rows']['dim']
    filt = m.f_by_dim.get(rdim)
    root = '@' + filt['var'] if filt else C.qs(p['rows']['root'])
    n = int(p['paging'])
    tot = len(page_bases(m, rdim, p['rows']['root']))
    items = []
    for k, (key, txt, fn, tip) in enumerate(PG_BUTTONS):
        nm = 'btnPg_%s' % key
        copy('button_nav', nm, canvas)
        post.append(('pgbtn', canvas, nm, txt, fn, tip))
        items.append({'name': nm, 'text': txt, 'kind': 'Button'})
        if k == 1:
            ln = 'lblPgPage'
            copy('panel_title', ln, canvas)
            post.append(('pglabel', canvas, ln))
            sample = 'Page 1 of %d  ·  rows 1–%d of %d' % (max(1, -(-tot // n)), min(n, tot), tot) if tot else 'No rows'
            items.append({'name': ln, 'text': sample, 'kind': 'Label'})
    lpanel['pager'] = items   # wss_layout.build: the row under the frame (the card grows by PAGER_H + CARD_VGAP)
    hold._pg = {'size': n, 'root': root, 'dim': rdim, 'model': m}


def params(hold):
    """the Parameter rows of the pager (Salary Review Tabelle1!N176:N187, as named Parameter cells): page size, the asked
    start (@varStart), the list's size, the start clipped to a page, pages, the page, the last start, the label."""
    pg = getattr(hold, '_pg', None)
    if not pg: return []
    return [('rngPgSize', '=%d' % pg['size']),
            ('rngPgReq', '=IFERROR(VALUE(@%s&""),0)' % PG_VAR),
            ('rngPgTotal', total_formula(pg['model'], pg['dim'], pg['root'])),
            ('rngPgStart', '=IF(OR(rngPgReq<0,rngPgReq>=rngPgTotal),0,FLOOR(rngPgReq/rngPgSize,1)*rngPgSize)'),
            ('rngPgPages', '=MAX(1,ROUNDUP(rngPgTotal/rngPgSize,0))'),
            ('rngPgPage', '=rngPgStart/rngPgSize+1'),
            ('rngPgLast', '=(rngPgPages-1)*rngPgSize'),
            ('rngPgLabel', '=IF(rngPgTotal=0,"No rows","Page "&rngPgPage&" of "&rngPgPages&"  ·  rows "&(rngPgStart+1)&"–"&MIN(rngPgTotal,rngPgStart+rngPgSize)&" of "&rngPgTotal)')]


def pager_post(b, item, pnames):
    """a pager Button (the reference reports' label, style and macro click; no hyperlink event) or the page label."""
    O = C.O
    if item[0] == 'pgbtn':
        _, sh, nm, txt, fn, tip = item
        O.set_text(b, sh, nm, 'label', txt)
        d = json.loads(b.get_prop(sh, nm, 'data') or '{}')
        d.update({'label_visible': True, 'qtip': tip})
        b.set_prop(sh, nm, 'data', json.dumps(d, separators=(',', ':'), ensure_ascii=False))
        b.set_prop(sh, nm, 'style', json.dumps(dict(PG_STYLE, icon=dict(O.BLANK_ICON)), separators=(',', ':'), ensure_ascii=False))
        b.del_prop(sh, nm, 'events')
        b.set_prop(sh, nm, 'macros', json.dumps({'click': 'Module1.%s' % fn}, separators=(',', ':')))
    else:
        _, sh, nm = item
        O.set_text(b, sh, nm, 'text', '=' + pnames['rngPgLabel'])
        b.set_prop(sh, nm, 'style', json.dumps(PG_LABEL_STYLE, separators=(',', ':'), ensure_ascii=False))


def macro_post(b):
    """the macro module in the workbook part, as Salary Review stores it (funclist, name Module1, type macromdl, src)."""
    import html
    wp = 'xl/embeddings/embeddedObjectWorkbook.xml'
    w = b.f[wp]
    el = ('<worksheet_element><wse_properties><wse_property key="funclist"><vt_value><vt_string>%s</vt_string></vt_value></wse_property>'
          '<wse_property key="name"><vt_value><vt_string>Module1</vt_string></vt_value></wse_property>'
          '<wse_property key="type?ro"><vt_value><vt_string>macromdl</vt_string></vt_value></wse_property>'
          '<wse_property key="src"><vt_value><vt_string>%s</vt_string></vt_value></wse_property></wse_properties></worksheet_element>'
          % (html.escape(json.dumps(MACRO_FUNCS), quote=False), html.escape(MACRO_SRC, quote=False)))
    if '</worksheet_elements>' in w: w = w.replace('</worksheet_elements>', el + '</worksheet_elements>', 1)
    else: raise C.SpecError('the workbook part has no element list - the pager macro cannot be written')
    b.f[wp] = w
