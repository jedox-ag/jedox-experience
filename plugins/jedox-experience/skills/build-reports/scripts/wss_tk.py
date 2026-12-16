#!/usr/bin/env python3
"""3.0.0 Round G+J (2026-12-03) - tables and KPI cards, opt-in abilities of wss_compile.py, loaded only when a report.json
uses one (or, for the pp fix, when a KPI card shows a percentage measure). The compiler sets C (itself) before the first
call. Keys and refusals: references/table-options.md (*Drill tables with three levels*, *Tree tables that open collapsed*)
and references/kpi-percentage-points.md.

  3 levels      "rows": {"dim": L1, "elements": [...] | "root": R1 (+ "level"), "nest": {"dim": L2, "root": R2, "level",
                "nest": {"dim": L3, "root": R3, "level"}}} - level 1 = one FIXED section per listed element (a bold
                UPPERCASE title row, the element pinned in every read of its section), levels 2 and 3 = the proven
                KB pair "two nested vertical DynaRanges" inside each section (Jedox supports at most two DynaRanges nested
                in one direction - KB "Constraints when using DynaRanges"). Limits for speed: SEC_MAX sections, L2_MAX /
                L3_MAX members in the full trees, OPEN_MAX rows at open; an INFO line says the rows at open / fully open.
  collapsed     a tree table "collapsed": true - opens at its root only (the DynaRange "level": 1, as the reference reports'
                Executive / Finance / People dashboards), the card as tall as what opens (frame_card_h, one spare row
                as their frame AE99:AQ101, no Max height), the guide line "collapsed · click to expand ...".
  pp            every KPI card on a percentage measure (format "0.0%", A8): the change against the comparison in
                percentage points - the card's own relative "% variance" text is switched off (indicator
                "showVariance": false; the ▲ / ▼ and its colour stay: the same sign as the pp difference) and the
                comparison label carries " · +2.0 pp" from two bare PALO.DATAC reads on the Parameter sheet."""
C = None
SEC_MAX = 6        # level-1 sections of a 3-level table (each one is a nested DynaRange pair of its own)
L2_MAX = 60        # members of the level-2 tree (fully opened, "~" left out)
L3_MAX = 300       # members of the level-3 tree (fully opened) - beyond it: paging (references/paging-large-dimensions.md)
OPEN_MAX = 200     # rows a 3-level table shows when it opens (titles + every level-2 row + its level-3 rows)
FULL_INFO = 2000   # fully opened rows above this: the INFO line says to keep the levels collapsed
NEST3_KEYS = ('dim', 'root', 'level', 'elements', 'nest')
L2_KEYS = ('dim', 'root', 'level', 'nest')
L3_KEYS = ('dim', 'root', 'level')
COLLAPSED_HINT = 'collapsed · click to expand %s'


# ------------------------------------------------------------------ 1  three levels
def _lvl_bad(x):
    return x is not None and (isinstance(x, bool) or not isinstance(x, int) or x < 1)


def _full(prof, dim, root):
    return len([e for e in C.tree_els(prof, dim, root) if not str(e).startswith('~')])


def nest3(m, p, r_, what, h_all, filters, prof):
    """3 row levels, checked before anything is built; on success the panel's rows become the 2-level shape the
    compiler builds (L2 outer DynaRange, L3 inner DynaRange) plus "_sections" (L1, the fixed sections)."""
    err = m.err
    if p.get('type') != 'table':
        err.append('%s: a 3-level "nest" is built for read-only tables only - a planning grid takes one row dimension' % what); return
    l2 = r_.get('nest'); l3 = l2.get('nest') if isinstance(l2, dict) else None
    if not isinstance(l2, dict) or not isinstance(l3, dict) or not all(isinstance(d_.get('dim'), str) for d_ in (r_, l2, l3)) \
            or not isinstance(l2.get('root'), str) or not isinstance(l3.get('root'), str):
        err.append('%s: 3 levels are "rows": {"dim": L1, "elements": [...] (or "root"), "nest": {"dim": L2, "root": ..., '
                   '"nest": {"dim": L3, "root": ...}}}' % what); return
    for d_, keys, nm in ((r_, NEST3_KEYS, 'rows'), (l2, L2_KEYS, '"nest"'), (l3, L3_KEYS, 'the inner "nest"')):
        extra = [k for k in d_ if k not in keys and not str(k).startswith('_')]
        if extra:
            err.append('%s: %s of a 3-level table knows only %s - not %s' % (what, nm, ', '.join('"%s"' % k for k in keys),
                                                                               ', '.join('"%s"' % k for k in extra))); return
    if 'blocks' in r_ or p.get('month_dynarange'):
        err.append('%s: a 3-level table with "blocks" / "month_dynarange" is not built (one ability per table)' % what); return
    if p.get('columns', 'months') == 'measures':
        err.append('%s: a 3-level table works with "columns": "months" or "versions" - not with a measures table' % what); return
    if p.get('collapsed'):
        err.append('%s: "collapsed" is for a one-level tree table - a 3-level table opens each level at its own "level" '
                   '("level": 1 = that level\'s root only)' % what); return
    L1, L2, L3 = r_['dim'], l2['dim'], l3['dim']
    for d_ in (L1, L2, L3):
        if d_ not in m.dims:
            err.append('%s: "nest" dimension "%s" is not in cube %s (%s)' % (what, d_, m.cube, ', '.join(m.dims))); return
    if len({L1, L2, L3}) < 3:
        err.append('%s: a 3-level table nests three DIFFERENT dimensions (%s, %s, %s) - one tree shows the levels of one '
                   'dimension (give "root" and "level")' % (what, L1, L2, L3)); return
    for d_ in (L1, L2, L3):
        if d_ in (m.mdim, m.tdim, m.vdim):
            err.append('%s: nested rows over %s - a nested table nests dimensions other than the measures, the time and the '
                       'version (the measure is the panel\'s "measure", the months or versions are its columns)' % (what, d_)); return
    for k_, x_ in (('"level"', r_.get('level')), ('"nest" "level"', l2.get('level')), ('the inner "nest" "level"', l3.get('level'))):
        if _lvl_bad(x_):
            err.append('%s: %s is a whole number from 1 (1 = the root only)' % (what, k_)); return
    fd_ = {f.get('dim'): f for f in filters or [] if isinstance(f, dict) and f.get('dim') and not f.get('role')}
    if L1 in fd_:
        err.append('%s: level 1 (%s) is fixed sections, one per element, and would not follow the %s filter - ASK THE USER: '
                   'no filter on %s, or %s as level 2 / 3 (those DynaRanges follow a filter)' % (what, L1, L1, L1, L1)); return
    # level 1: the fixed sections
    if r_.get('_tree') and r_.get('root') is not None: r_.pop('elements', None)   # the compiler's own list of the root's tree
    if r_.get('elements') is not None and r_.get('root') is not None:
        err.append('%s: level 1 gives "elements" OR "root" (+ "level") - not both' % what); return
    if r_.get('elements') is not None:
        els = r_['elements']
        if not isinstance(els, list) or not els or not all(isinstance(e, str) for e in els):
            err.append('%s: level 1 "elements" lists the sections (1 to %d elements of %s)' % (what, SEC_MAX, L1)); return
        if any(not m.need(L1, e, what) for e in els): return
        if 'level' in r_:
            err.append('%s: level 1 lists its "elements" - "level" belongs to a "root"' % what); return
        secs = list(dict.fromkeys(els))
    elif isinstance(r_.get('root'), str):
        if not m.need(L1, r_['root'], what): return
        lv = int(r_.get('level') or 2)
        secs, cur = [], [r_['root']]
        h1 = (h_all.get(L1) or {})
        for _ in range(lv):
            cur = [e for e in cur if not str(e).startswith('~')]
            secs += cur
            cur = [c for e in cur for c in ((h1.get(e) or {}).get('children') or [])]
            cur = [c[0] if isinstance(c, (list, tuple)) else c for c in cur]
    else:
        err.append('%s: level 1 (%s) needs its sections: "elements": [...] or "root" (+ "level", default 2 = the root and '
                   'its children)' % (what, L1)); return
    if len(secs) > SEC_MAX:
        err.append('%s: level 1 opens %d sections of %s - at most %d (each section is a nested DynaRange pair of its own; '
                   'Jedox gets slow with many). ASK THE USER: fewer sections ("elements"), or %s as a filter on a 2-level table'
                   % (what, len(secs), L1, SEC_MAX, L1)); return
    if not m.need(L2, l2['root'], what + ' "nest"'): return
    if not ((h_all.get(L2) or {}).get(l2['root']) or {}).get('children'):
        err.append('%s: "nest" root "%s" is no consolidation of %s in the profile hierarchy - each section opens a tree under it '
                   '(raw.json "hierarchy" from schema_DimensionListElements2)' % (what, l2['root'], L2)); return
    # the sizes: what opens and the fully opened table, on the roots the DynaRanges will open (a filter's root, as auto_trees)
    def root_of(d_, r0):
        f_ = fd_.get(d_)
        if not f_: return r0
        fr = f_.get('root') or (m.prof.get('top') or {}).get(d_) or r0
        return fr if fr in (h_all.get(d_) or {}) else r0
    R2, R3 = root_of(L2, l2['root']), root_of(L3, l3['root'])
    lv2, lv3 = int(l2.get('level') or 99), int(l3.get('level') or 99)
    f2, f3 = _full(prof, L2, R2), _full(prof, L3, R3)
    if f2 > L2_MAX:
        err.append('%s: level 2 (%s under %s) has %d members - at most %d in a 3-level table (Jedox gets slow with deep nests). '
                   'ASK THE USER: a lower root, or %s as a filter' % (what, L2, R2, f2, L2_MAX, L2)); return
    if f3 > L3_MAX:
        err.append('%s: level 3 (%s under %s) has %d members - at most %d in a 3-level table; a larger list needs paging '
                   '(references/paging-large-dimensions.md). ASK THE USER: a lower root, or %s as a filter' % (what, L3, R3, f3, L3_MAX, L3)); return
    n = len(secs)
    o2, o3 = C.shown_rows(m, L2, R2, lv2), C.shown_rows(m, L3, R3, lv3)
    at_open = n * (1 + o2 * (1 + o3))
    full = n * (1 + f2 * (1 + f3))
    if at_open > OPEN_MAX:
        err.append('%s: the 3-level table opens with %d rows (%d sections x %d %s rows x (1 + %d %s rows)) - at most %d at open '
                   '(every row is a DynaRange copy with its reads; Jedox gets slow). ASK THE USER: a lower "level" (1 = the root '
                   'only, the user expands), fewer sections' % (what, at_open, n, o2, L2, o3, L3, OPEN_MAX)); return
    r_['_n3'] = {'secs': secs, 'L1': L1, 'at_open': at_open, 'full': full}
    p['_n3_info'] = ('%s: 3 levels - %d fixed %s section(s) (%s), each a nested DynaRange pair %s > %s; opens with %d rows, '
                     '%d fully expanded%s' % (what, n, L1, ', '.join(secs), L2, L3, at_open, full,
                                              ' - keep the levels collapsed ("level": 1), Jedox gets slow' if full > FULL_INFO else ''))


def nest3_apply(prof, spec):
    """after the checks: every 3-level panel becomes the 2-level shape (+ "_sections") - before the trees are set up."""
    for row in spec.get('rows') or []:
        for p in row.get('panels') or []:
            r_ = p.get('rows') if isinstance(p, dict) and isinstance(p.get('rows'), dict) else None
            if not r_ or not r_.get('_n3'): continue
            n3 = r_.pop('_n3'); l2 = r_['nest']; l3 = l2['nest']
            new = {'dim': l2['dim'], 'root': l2['root'], 'nest': {k: v for k, v in l3.items() if k in L3_KEYS},
                   '_sections': {'dim': n3['L1'], 'els': n3['secs']}, '_tree': True,
                   'elements': C.tree_els(prof, l2['dim'], l2['root']), '_spec3': {k: v for k, v in r_.items() if not str(k).startswith('_')}}
            if l2.get('level') is not None: new['level'] = l2['level']
            r_.clear(); r_.update(new)


def depth4_error(what, n):
    return ('%s: "nest" asks for %d row levels - the most is 3: level 1 = fixed sections, levels 2 and 3 = the two nested '
            'DynaRanges Jedox supports in one direction (KB "Constraints when using DynaRanges": nesting more than two is not '
            'supported), so a 4th level has no DynaRange to go in (a macro DynaRange source is not available in this plugin). '
            'ASK THE USER: 3 levels, the other dimension as a filter' % (what, n))


def sec_caption(m, dim, el):
    """the section title: the element's Name (the user's language), UPPERCASE - level 1 reads apart from the level-2 titles."""
    c_ = C.caption(m, dim, '"%s"' % str(el).replace('"', '""'))
    return '=UPPER(%s)' % c_[1:]


def sec_name_px(m, dim, els):
    nm_ = ((m.prof.get('names') or {}).get(dim) or {}) if C.has_attr(m, dim, note=False) else {}
    return max([C._tw(str(nm_.get(e) or e).upper(), True) + C.NUM_PAD for e in els] or [0])


# ------------------------------------------------------------------ 2  collapsed tree tables
def collapsed_expand(spec):
    """checks "collapsed" on every panel, sets the DynaRange level 1 and the guide line (the panel "hint" - unless the spec
    gives one). Returns the spec errors. Idempotent."""
    if spec.get('_tk_col'): return spec['_tk_col_err']
    spec['_tk_col'] = True
    err = spec['_tk_col_err'] = []
    for ri, row in enumerate(spec.get('rows') or []):
        for pi, p in enumerate((row.get('panels') or []) if isinstance(row, dict) else []):
            if not isinstance(p, dict) or 'collapsed' not in p: continue
            what = 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))
            v = p['collapsed']
            if not isinstance(v, bool):
                err.append('%s: "collapsed" is true or false' % what); continue
            if not v: continue
            r_ = p.get('rows') if isinstance(p.get('rows'), dict) else {}
            if p.get('type') != 'table':
                err.append('%s: "collapsed" is built for read-only tree tables - a planning grid opens its rows to plan them' % what); continue
            if (row.get('layout'), pi) in (('split-narrow', 1), ('split-narrow', 2), ('split-wide', 0), ('split-wide', 1)) or row.get('layout') == 'hero':
                err.append('%s: "collapsed" grows as the user expands it - in a %s card it would push the row out of line; give it a '
                           '1-up / 2-up / wide+narrow card' % (what, 'stacked split' if row.get('layout') != 'hero' else 'hero')); continue
            if not isinstance(r_.get('root'), str) or r_.get('elements') is not None:
                err.append('%s: "collapsed" needs the rows as one tree ("rows": {"dim", "root"}) - it opens at that root' % what); continue
            if 'nest' in r_ or 'blocks' in r_ or p.get('month_dynarange'):
                err.append('%s: "collapsed" is for a one-level tree table - not with "nest" / "blocks" / "month_dynarange" '
                           '(a nested table opens each level at its own "level")' % what); continue
            if r_.get('level') not in (None, 1):
                err.append('%s: "collapsed" opens the tree at its root (level 1) - "level": %s says otherwise; give one of them'
                           % (what, r_.get('level'))); continue
            if p.get('columns', 'months') == 'measures':
                err.append('%s: "collapsed" works on a months or versions tree table - not on a measures table' % what); continue
            r_['level'] = 1
            p['_collapsed'] = True
            if 'hint' not in p:
                p['hint'] = COLLAPSED_HINT % ('the %s tree' % str(r_.get('dim') or '').replace('_', ' '))
    return err


# ------------------------------------------------------------------ 3  percentage points on % KPI cards
PP_FMT = '0.0'
PP_SAMPLE = '▲   vs 100.0%  - -99.9 pp '   # kept for older callers; the fit check is pp_line_fits (import 2026-12-04)
# Import 2026-12-04 (IndustrialDishwasher, 240 px card): "vs 38.9% Actual 2026 · -0.3 pp" wrapped "pp" onto a second line.
# Jedox draws the KPI comparison line in bold ~13 px, about 13 % wider than the drawing's bold 13 px estimate (measured on
# the same screenshot: "vs 4.16M Actual 2026" 146 px drawn / 130 estimated, "vs 38.9% Actual 2026 · -0.3" 189 / 165).
# Import 2026-12-07 (a Sales Overview, 4 cards of 240 px, text width 208): "vs 43.7% FC 3+9 2026 −0.2pp" wrapped
# "−0.2pp" although the drawing measures it 180 px (x 1.15 = 207 <= 208), so Jedox draws it more than 1.156 x wider. The
# approved import of 12-04 (4_KPI_PP_IDW) drew "vs 38.9% Actual 2026 −0.3pp" (176 px measured) on ONE line, so the factor is
# at most 208/176 = 1.182. Calibrated: 1.18 (1.2 would cut that proven "Actual" line to "Act."). A version that cannot fit
# even shortened takes the short year on the pp line only: "FC 3+9 ’26 −0.2pp" (rngKpiYearTagS, wss_compile kpi_cmp_names).
PP_LINE_SCALE = 1.18
PP_LINE_SAMPLE = ('vs 99.9% ', ' −9.9pp')   # the value and the pp part around "<version> <year>" (the finance shorthand "+2.0pp": the
# bracketed "(−0.3 pp)" left a forecast version no room in a 240 px card; a change of 10 pp or more may wrap)


def pp_line_fits(t, iw, tw):
    """True when the % card's comparison line "vs 99.9% <t> (-19.9 pp)" fits ONE line of the card's text width iw."""
    return tw(PP_LINE_SAMPLE[0] + t + PP_LINE_SAMPLE[1], 13, True) * PP_LINE_SCALE <= iw


def pp_rows(m, models, spec, main):
    """the Parameter-sheet rows of every % KPI card: rngKpiPctV<i> / rngKpiPctC<i> (bare PALO.DATAC reads on the card's
    primary / comparison coordinates - the coord() of the KPI binding: the version / comparison filter, the period /
    rngCmpPeriod, every filter and pin) and rngKpiPP<i> = (V - C) x 100. -> ({kpi index: name}, rows)."""
    out, rows = {}, []
    cmp_names = dict(m.cmp)
    for i, k in enumerate(spec.get('kpis') or []):
        if not isinstance(k, dict) or not k.get('measure'): continue
        mk = models.get(k.get('cube') or main)
        if mk is None or C.number_format(mk, [k['measure']]) != '0.0%': continue
        ms_ = '"%s"' % str(k['measure']).replace('"', '""')
        ov_c = {mk.mdim: ms_}
        if 'comparison' in mk.f_by_role: ov_c[mk.vdim] = '@' + mk.f_by_role['comparison']['var']
        else:
            ce = next((v for v in mk.els[mk.vdim] if C.ACTUAL_RX.match(v)), None)
            if ce is None: continue
            ov_c[mk.vdim] = '"%s"' % ce.replace('"', '""')
        if 'rngCmpPeriod' in cmp_names: ov_c[mk.tdim] = 'rngCmpPeriod'
        n = i + 1
        rows += [('rngKpiPctV%d' % n, '=' + C.read(mk, {mk.mdim: ms_})), ('rngKpiPctC%d' % n, '=' + C.read(mk, ov_c)),
                 ('rngKpiPP%d' % n, '=(rngKpiPctV%d-rngKpiPctC%d)*100' % (n, n))]
        out[i] = 'rngKpiPP%d' % n
    return out, rows


def pp_label(lbl, name):
    """import 2026-12-04: "Actual 2026 −0.3pp" - a real minus, "+" for a rise, no sign at 0.0 (was " · -0.3 pp": the dot and the
    hyphen read as a double sign, and the line wrapped "pp" onto a second line in a 240 px card)."""
    return (lbl + '&" "&IF(ROUND(%s,1)>0,"+",IF(ROUND(%s,1)<0,"−",""))&TEXT(ABS(%s),"%s")&"pp"' % (name, name, name, PP_FMT))


def pp_style(st):
    """the card's own relative variance text off (the KB's "Show Variance" - variance in percentage); symbol + colour stay."""
    for c_ in (st.get('comparisons') or {}).values() if isinstance(st.get('comparisons'), dict) else (st.get('comparisons') or []):
        c_.setdefault('indicator', {}).setdefault('visibility', {})['showVariance'] = False
    return st
