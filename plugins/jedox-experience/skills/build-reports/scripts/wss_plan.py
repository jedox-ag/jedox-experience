#!/usr/bin/env python3
"""Planning across time (2026-12-07, opt-in): the smart-grid layouts as planning grids - "a grid is a grid; reading and
planning only differ by open and closed cells" (user). Imported by wss_compile.py only when an input panel says
"columns": "time" or "columns": "monthly"; every other report never loads it.

  {"type": "input", "title": "Stock intake plan", "columns": "time", "measures": ["Stock Intake"],
   "rows": {"dim": "Category", "root": "All Categories"}, "lock_attribute": "Actualised"}

"columns": "time" - the time-axis table of wss_grid.py (the whole year with +/-, or the zoom: the year + its periods + the
  focus period's weeks), built through the same st_table path; every value cell is ONE template cell of the two crossing
  DynaRanges. Its open / closed state is decided per cell at run time by a hidden helper row under the rows' template row
  (=HIDEROW(TRUE()) - a row hidden inside a DynaRange area needs it): the helper holds "Input" (or 1) when the cell is open
  and "Adjusted" (or 0) when not, the value cell reads that layer, and a conditional format on the value cell unlocks it
  (the planning lock pattern: the 09|Input class, locked, opened by the dxf with protection off).
"columns": "monthly" - the monthly members grid of wss_bs.py; its columns are fixed, so each column's flag sits in a
  hidden key row above the header and each row's flag in a hidden column (the 12-month grid's pattern).

A cell is OPEN only when every test holds (Round E: every coordinate from the rows, a ComboBox or a pin shown):
  * plan at any level, top-down or bottom-up (user 2026-12-07, the classic planning grids' rule): a consolidated row
    (a parent, the total) and a consolidated time column (year, half, quarter, period) are open and Jedox splashes the
    typed value into the base cells; "allow_splash" is no longer needed (still accepted). They stay locked for a rate /
    price / % measure (is_rate / rate_like: no splash of a ratio), for a measure a C: rule calculates on consolidations,
    and for a time element whose children are not all plain periods with weight 1 (a reference model's "2026" holds 2026-00,
    2026-~ and the _YTD trees - a splash would land there);
  * the version is not Actual, and no cube rule calculates the measure (or the member) in the selected version (the
    profile's rules, read per version as the line-item grids do - a rule restricted to other coordinates locks the
    measure in that version everywhere, conservatively);
  * the period is not closed: "lock_attribute" on the VERSION dimension (a demo model's "Actual Months": the first N months of
    the year are closed for that version; a consolidated column is open only when its first month is after them) or on
    the TIME dimension (Retail_MFP #_Week "Actualised": a period whose value is above 0 is closed - a consolidated period
    holds the count of its actualised weeks, so it is open only when none of its weeks is closed). A time attribute locks
    only FORECAST versions (wss_time.reads_prior_year: a forecast name, or an "Actual Months" value above 0) and the
    versions a time-restricted rule calculates; Budget / plan versions stay open in every period;
  * a measure a C: rule calculates on consolidations opens only where every coordinate is a base element.
LINE ITEMS as rows (2026-12-08, li_check): "rows": {"dim": <the measure dimension>, "root"} and no "measures" - every row is
  its own measure: the closed items of the selected version sit in one hidden cell (rule rows, subtotals that cannot
  splash), a rate / average / C:-rule row is typed on base periods only (a C: rule also on base coordinates only), a
  consolidated item opens for the splash only where every child below adds with weight 1 and no rule or rate sits below;
  a read-only row is grey (dxf_calc), a closed period white (the lock).
"""
import json, re

C = None   # wss_compile (set by the accessor PG() before every call)

AXIS = ('time', 'monthly')
REFUSED = {'reference': 'reference columns', 'comment': 'a comment column', 'splash': 'the splash dropdown',
           'year_picker': 'the grid\'s own Year ComboBox', 'paging': 'paging', 'base_only': '"base_only" (base cells only is '
           'already the rule here)', 'year': 'a fixed "year"', 'version': 'a fixed "version"', 'show': 'calculated "show" rows'}


def rule_state(P, rules, co, fvars, rdim=None, row_els=()):
    """whether a cube rule calculates the base cell co (rules in position order, as wss_model_profile.rule_for): None (never),
    'always', or a list of Excel conditions on the page filters (fvars {dim: var}) - the cell is calculated while any holds
    (Example: a rule on Currency "LC > EUR" calculates nothing while the Currency filter shows LC). A rule restricted to
    another dimension the grid does not fix (an unfiltered one) counts as calculating everywhere (conservative); one restricted to
    row elements the grid never shows (rdim, row_els: its tree) does not apply; one on rows it shows counts everywhere."""
    conds = []
    for r in rules or []:
        if r['kind'] == 'C': continue
        ok = P.unqualified_ok(r, co)
        fr = {}
        for d, els in r['area'].items():
            if not ok: break
            if d in (None, 'null'): continue
            if d in co and co[d] not in els: ok = False
            elif d == rdim and d not in co and not (set(els) & set(row_els)): ok = False   # rows the grid never shows
            elif d not in co and d in fvars: fr[d] = els
        if not ok: continue
        if not fr:
            if r.get('stet'): return conds or None
            return 'always'
        if r.get('stet'): continue   # a STET on some filter elements only: not counted as writable (conservative)
        conds.append(tuple(sorted((d, tuple(els)) for d, els in fr.items())))
    if not conds: return None
    # one test per dimension set: the rules on one filter dimension merge into ONE list (FIND: exact, no wildcards)
    merged = {}
    for c_ in conds:
        if len(c_) == 1: merged.setdefault((c_[0][0],), set()).update(c_[0][1])
        else: merged.setdefault(c_, None)
    q = lambda x: str(x).replace('"', '""')
    out = []
    for k, v in merged.items():
        if v is not None:
            out.append('NOT(ISERROR(FIND(";"&@%s&";","%s")))' % (fvars[k[0]], q(';' + ';'.join(sorted(v)) + ';')))
        else:
            out.append('AND(%s)' % ','.join('NOT(ISERROR(FIND(";"&@%s&";","%s")))' % (fvars[d], q(';' + ';'.join(els) + ';')) for d, els in k))
    return out


def rule_cond(m, pl, member=None):
    """the open test of the rules: NOT(OR(AND(@ver="Budget", <calculated there>), ...)) - None when no rule calculates it."""
    vv = '@' + m.f_by_role['version']['var']
    alts = []
    for v, per in pl['versions'].items():
        st = per.get(member)
        if not st: continue
        test = 'TRUE()' if st == 'always' else ('OR(%s)' % ','.join(st) if len(st) > 1 else st[0])
        alts.append('AND(%s="%s",%s)' % (vv, str(v).replace('"', '""'), test))
    return 'NOT(OR(%s))' % ','.join(alts) if alts else None


def is_axis(p):
    return isinstance(p, dict) and p.get('type') == 'input' and p.get('columns') in AXIS


def used(spec):
    return any(is_axis(p) for r in spec.get('rows') or [] if isinstance(r, dict) for p in r.get('panels') or [])


def only_axis(spec):
    """True when every planning grid of the report is a time-axis / monthly one (its time filter is then the filter those
    grids need - a period ComboBox or the year picker - never the planning templates' forced year picker)."""
    ins = [p for r in spec.get('rows') or [] if isinstance(r, dict) for p in r.get('panels') or [] if isinstance(p, dict) and p.get('type') == 'input']
    return bool(ins) and all(is_axis(p) for p in ins)


def vt_dim(m):
    """the input layer dimension (Input / Adjusted) - never the measure dimension itself (Example: Balance Sheet_measure
    holds Input and Adjusted; the grid then types its measure "Input" directly)."""
    return next((d for d in m.dims if d != m.mdim and {'input', 'adjusted'} <= {e.lower() for e in m.els[d]}), None)


def lock_kind(m, attr):
    """'version' | 'time' | None: which dimension holds the lock attribute (the profile read it), or None when unknown."""
    ex = m.prof.get('attr_exists') or {}
    av = m.prof.get('attr_values') or {}
    for kind, d in (('time', m.tdim), ('version', m.vdim)):
        if ((ex.get(d) or {}).get(attr)) or (av.get(d) or {}).get(attr): return kind
    return None


def axis_check(m, p, what, spec, prof, f_by_role, f_by_dim):
    """an input panel with "columns": "time" | "monthly" - what it needs and what it is not built with; sets p["_plan"]
    and the table keys the st_table / monthly paths read ("measure", the rows' tree). Every refusal says what to do."""
    import wss_model_profile as P
    cols = p['columns']
    r_ = p.get('rows') if isinstance(p.get('rows'), dict) else {}
    rdim = r_.get('dim')
    bad = [k for k in REFUSED if k in p]
    if bad:
        m.err.append('%s: a planning grid over %s is not built with %s - drop %s' % (
            what, 'the time axis' if cols == 'time' else 'the monthly members', ', '.join(REFUSED[k] for k in bad), ' / '.join('"%s"' % k for k in bad)))
        return
    if rdim == m.mdim and rdim is not None:   # 2026-12-08: line items as rows - each row is its own measure (li_check)
        return li_check(m, p, what, spec, prof, f_by_role, f_by_dim)
    ms = p.get('measures')
    if not isinstance(ms, list) or len(ms) != 1 or not isinstance(ms[0], str):
        m.err.append('%s: a planning grid over %s types ONE measure in every cell - give "measures": [<one measure>] (one grid per '
                     'measure; the 12-month grid takes several)' % (what, 'the time axis' if cols == 'time' else 'the monthly members'))
        return
    mm = ms[0]
    if 'measure' in p and p['measure'] != mm:
        m.err.append('%s: "measure" and "measures" name different measures - give only "measures": ["%s"]' % (what, mm)); return
    if rdim in (m.tdim, m.vdim):
        m.err.append('%s: the rows of a planning grid over time are members of another dimension than time or version' % what); return
    if r_.get('nest') or r_.get('blocks'):
        m.err.append('%s: a planning grid over time takes ONE tree of rows - "rows": {"dim", "root", "level"}' % what); return
    if not r_.get('root'):
        m.err.append('%s: a planning grid over time needs its rows as a tree - "rows": {"dim", "root"} (a DynaRange)' % what); return
    if not m.need(rdim, r_['root'], what) or not m.need(m.mdim, mm, what): return
    h = (prof.get('hierarchy') or {}).get(rdim) or {}
    if r_['root'] not in h:
        m.err.append('%s: the rows need the hierarchy of %s in the profile (raw.json "hierarchy" from schema_DimensionListElements2) '
                     'with "%s" as a consolidated element' % (what, rdim, r_['root'])); return
    ty = (prof.get('types') or {}).get(m.mdim) or {}
    if ty.get(mm) == 'string':
        m.err.append('%s: "%s" is a text element - a planning grid over time types numbers' % (what, mm)); return
    if ty.get(mm) == 'consolidated':
        m.err.append('%s: "%s" is a consolidated measure - it is calculated from its children; type a base measure' % (what, mm)); return
    # plan at any level (user 2026-12-07): consolidated rows and periods are open (Jedox splashes), as in the classic grids;
    # a rate / price / % never splashes - its consolidations stay locked. "allow_splash" is accepted, no longer needed.
    rate = bool(C.is_rate(m, mm) or C.rate_like(m, mm))
    if p.get('allow_splash') and rate:
        m.err.append('%s: "allow_splash" asks to type the consolidated rows and periods, but "%s" is a rate / price - a splash would '
                     'spread it as a sum; drop "allow_splash" (a rate is typed on base rows and base periods only; every other '
                     'measure is open at every level without it)' % (what, mm)); return
    splash = not rate
    rules = (prof.get('rules') or {}).get(m.cube)
    if rules is None:
        m.err.append('%s: the model profile has no cube rules - add modeller_CubeRules to raw.json "rules" and rebuild the profile, '
                     'so no input lands on a rule-calculated cell' % what); return
    vf = f_by_role.get('version') or {}
    vlist = [v for v in (vf.get('list') or m.els[m.vdim])]
    acts = [v for v in m.els[m.vdim] if C.ACTUAL_RX.match(v)]
    vt = vt_dim(m)
    gf = p.get('fixed') if isinstance(p.get('fixed'), dict) else {}
    base = {m.mdim: mm}
    if vt: base[vt] = next(e for e in m.els[vt] if e.lower() == 'input')
    for d, e in list(gf.items()) + list((spec.get('fixed') or {}).items()):
        if d in m.dims and d not in base and d not in f_by_dim: base[d] = e
    members = []
    if cols == 'monthly':
        mb = p.get('members') if isinstance(p.get('members'), dict) else {}
        members = [e for e in (mb.get('elements') or []) if isinstance(e, str)]
    calc, part = {}, set()
    norule = [x for x in rules if m.tdim not in x['area']]
    fvars = {d: f_['var'] for d, f_ in f_by_dim.items() if d not in base}
    for v in vlist:
        if v in acts: continue
        for e in (members or [None]):
            co = dict(base, **{m.vdim: v})
            if e is not None: co[mb['dim']] = e
            st = rule_state(P, norule, co, fvars, rdim, C.tree_els(prof, rdim, (f_by_dim.get(rdim) or {}).get('root') or r_['root']))
            if st: calc.setdefault(v, {})[e] = st
        for x in rules:
            if m.tdim in x['area'] and v in (x['area'].get(m.vdim) or []) and (mm in (x['area'].get(m.mdim) or [mm])): part.add(v)
    always = lambda v: any(v == v_ for v_ in calc) and all(calc[v].get(e) == 'always' for e in (members or [None]))
    open_v = [v for v in vlist if v not in acts and not always(v)]
    if not open_v:
        m.err.append('%s: "%s" is calculated by a cube rule (or is Actual) in every version the Version filter offers (%s) - planners '
                     'cannot type it; plan its driver, or offer a version where it is typed' % (what, mm, ', '.join(vlist))); return
    if vf.get('default') is not None and vf['default'] not in open_v:
        m.grid_fixed_info = getattr(m, 'grid_fixed_info', []) + [
            '%s: the Version filter opens on %s, where every cell is closed (%s) - the grid opens read-only until a planning version '
            '(%s) is picked' % (what, vf['default'], 'Actual' if vf['default'] in acts else 'a cube rule calculates "%s"' % mm, ', '.join(open_v))]
    la = p.get('lock_attribute') or spec.get('lock_attribute')
    kind = None
    if la is not None:
        if not isinstance(la, str) or not la.strip():
            m.err.append('%s: "lock_attribute" is the name of an attribute (e.g. "Actual Months" on %s)' % (what, m.vdim)); return
        kind = lock_kind(m, la)
        if kind is None:
            m.err.append('%s: "lock_attribute" "%s" is no attribute of %s or %s that the model profile read - Jedox would show #VALUE! '
                         'and nothing would lock; name the version attribute that holds the closed months ("Actual Months") or the time '
                         'attribute that marks closed periods ("Actualised"), and rebuild the profile' % (what, la, m.vdim, m.tdim)); return
        if kind == 'version' and (not m.pat or m.pat.get('unknown') or not m.pat.get('month') or C.T.is_week(m.pat)
                                  or C.year_expr(m.pat, 'x') is None or C.T.build_expr(m.pat, 'month', 'Y', 1) is None):
            m.err.append('%s: "lock_attribute" "%s" on %s counts closed MONTHS - the time naming %s has no months built from a year; '
                         'give a time attribute that marks closed periods instead' % (what, la, m.vdim, C.T.describe(m.pat) if m.pat else 'unknown')); return
    elif part:
        m.err.append('%s: some periods of %s are calculated by a cube rule (closed periods) - set "lock_attribute" ("Actual Months" on '
                     '%s, or a time attribute such as "Actualised") so the grid locks them' % (what, ', '.join(sorted(part)), m.vdim)); return
    # the table keys the build paths read
    p['measure'] = mm
    fl = f_by_dim.get(rdim)
    root = r_['root']
    if fl:
        froot = fl.get('root') or (prof.get('top') or {}).get(rdim) or root
        if froot in h: root = froot
        r_['_follow'] = '@' + fl['var']
        r_['root'] = root
    r_['_tree'] = True
    r_['elements'] = C.tree_els(prof, rdim, r_['root'])
    # a time lock attribute closes periods of the FORECASTS only (user 2026-12-07: Budget is never locked by "Actualised"),
    # and of every version a time-restricted cube rule calculates (closed periods by a rule, whatever its name)
    import wss_time as T_
    tlock = [v for v in vlist if v not in acts and (T_.reads_prior_year(v, prof, m.vdim) or v in part)] if kind == 'time' else []
    bad_t, bad_long = cons_time_bad(m, prof) if splash else ([], False)
    p['_plan'] = {'measure': mm, 'versions': {v: calc[v] for v in calc}, 'acts': acts, 'lock': la, 'lock_kind': kind,
                  'splash': splash, 'rate': rate, 'vt': vt, 'open_versions': open_v, 'what': what, 'members': members,
                  'tlock': tlock, 'cons_bad': bad_t, 'cons_bad_long': bad_long,
                  # a year column may splash only when some year of the model is a plain tree of periods (the monthly grid)
                  'year_ok': bool(splash and not bad_long and m.pat and not m.pat.get('unknown') and any(
                      str(e) not in set(bad_t) for e in m.els[m.tdim] if C.T.parse(m.pat, str(e), 'year')))}
    if cols == 'monthly':
        if vt:
            m.err.append('%s: a planning grid over the monthly members of a cube with an input layer (%s: Input / Adjusted) is not built '
                         'yet - each cell would need its own layer cell; use "columns": "time" or the 12-month grid' % (what, vt)); return
        C.BS().monthly_check(m, p, what, f_by_role, f_by_dim, spec)
        if p.get('version_view') is not None:
            m.err.append('%s: a planning grid over the monthly members is not built with "version_view" (the CheckBox switches to '
                         'read-only closing balances) - drop "version_view"' % what)


# ------------------------------------------------------------------ the open test of one cell
def regular_time(m, e):
    """True when e is a plain period of the time naming (year / half / quarter / period / month / week)."""
    if C.T.is_week(m.pat): return C.T.week_level(m.pat, str(e)) is not None
    return C.T.parse(m.pat, str(e)) is not None


def cons_time_bad(m, prof):
    """the consolidated periods a splash must never reach: a plain period (year, half, quarter, period) with a child
    that is no plain period or has a weight other than 1 (a reference model's "2026": 2026-00, 2026-~, the _YTD trees), and every
    parent of one. ([elements], too_long): too long for one FIND list - then every consolidated period stays locked."""
    h = (prof.get('hierarchy') or {}).get(m.tdim) or {}
    if not m.pat or m.pat.get('unknown'): return [], True
    def kids(v):   # the profile: {"children": [names], "weights": {name: w}} (raw form [[name, w]] read too)
        out = []
        for c in (v or {}).get('children') or []:
            if isinstance(c, (list, tuple)): out.append((str(c[0]), float(c[1]) if len(c) > 1 and c[1] is not None else 1.0))
            else: out.append((str(c), float(((v or {}).get('weights') or {}).get(c, 1.0))))
        return out
    bad = set()
    for e, v in h.items():
        ch = kids(v)
        if ch and regular_time(m, e) and any(not regular_time(m, c) or w != 1.0 for c, w in ch): bad.add(str(e))
    grew = True
    while grew:
        grew = False
        for e, v in h.items():
            if str(e) in bad or not regular_time(m, e): continue
            if any(c in bad for c, _ in kids(v)): bad.add(str(e)); grew = True
    out = sorted(bad)
    return out, len(';'.join(out)) > 2000


def cons_time_test(m, pl, tref):
    """the open test of a consolidated period that may splash: None (none is excluded), or the Excel condition."""
    q = lambda x: str(x).replace('"', '""')
    if pl['cons_bad_long']: return 'PALO.ETYPE(rngDB,"%s",%s)<>"consolidated"' % (q(m.tdim), tref)
    if pl['cons_bad']: return 'ISERROR(FIND(";"&%s&";","%s"))' % (tref, q(';' + ';'.join(pl['cons_bad']) + ';'))
    return None


def tlock_test(m, pl, tref):
    """the time lock attribute's test: only in the forecast versions (pl["tlock"]) - None when no version is locked by it."""
    q = lambda x: str(x).replace('"', '""')
    if not pl['tlock']: return None
    vv = '@' + m.f_by_role['version']['var']
    t = 'VALUE("0"&PALO.DATA(rngDB,"#_%s","%s",%s,"~"))=0' % (q(m.tdim), q(pl['lock']), tref)
    return 'OR(NOT(OR(%s)),%s)' % (','.join('%s="%s"' % (vv, q(v)) for v in pl['tlock']), t)


def first_month_index(m, tref):
    """an Excel expression: the number (1-12) of the FIRST month of the time element in tref - a month itself, a quarter
    3q-2, the year 1 - and 0 when it is none of them (then it opens only while no month is closed)."""
    Y = C.year_expr(m.pat, tref)
    expr = '0'
    if C.T.build_expr(m.pat, 'year', Y, 1) is not None and m.pat.get('year'):
        expr = 'IF(%s=%s,1,%s)' % (tref, C.T.build_expr(m.pat, 'year', Y, 1), expr)
    if m.pat.get('quarter') and C.T.build_expr(m.pat, 'quarter', Y, 1) is not None:
        for q_ in range(4, 0, -1):
            expr = 'IF(%s=%s,%d,%s)' % (tref, C.T.build_expr(m.pat, 'quarter', Y, q_), 3 * q_ - 2, expr)
    for n in range(12, 0, -1):
        expr = 'IF(%s=%s,%d,%s)' % (tref, C.T.build_expr(m.pat, 'month', Y, n), n, expr)
    return expr


def month_index(m, tref):
    """an Excel expression: the month number (1-12) of the time element in tref, 0 when it is no month of its year."""
    Y = C.year_expr(m.pat, tref)
    expr = '0'
    for n in range(12, 0, -1):
        expr = 'IF(%s=%s,%d,%s)' % (tref, C.T.build_expr(m.pat, 'month', Y, n), n, expr)
    return expr


def open_conds(m, p, tref, eref, member=None, cons_time=None):
    """the tests (a list of Excel conditions) that a cell at time tref and row element eref is open. cons_time: True / False
    when the column's level is known at compile time (the monthly grid), None when the cell reads it (the time axis)."""
    pl = p['_plan']
    if pl.get('li'): return li_open_conds(m, p, tref, eref)   # 2026-12-08: line items as rows
    vv = '@' + m.f_by_role['version']['var']
    rdim = p['rows']['dim']
    q = lambda x: str(x).replace('"', '""')
    out = []
    if pl['acts']: out.append('NOT(OR(%s))' % ','.join('%s="%s"' % (vv, q(a)) for a in pl['acts']))
    crule = C.c_rule_measure(m, pl['measure'])
    if not pl['splash']:   # a rate / price / %: base rows and base periods only
        out.append('PALO.ETYPE(rngDB,"%s",%s)<>"consolidated"' % (q(rdim), eref))
        if cons_time is None: out.append('PALO.ETYPE(rngDB,"%s",%s)<>"consolidated"' % (q(m.tdim), tref))
    elif cons_time is None:   # plan at any level: a consolidated period splashes - never one a C: rule calculates
        if crule: out.append('PALO.ETYPE(rngDB,"%s",%s)<>"consolidated"' % (q(m.tdim), tref))
        else:
            ct = cons_time_test(m, pl, tref)
            if ct: out.append(ct)
    rc = rule_cond(m, pl, member)
    if rc: out.append(rc)
    la = pl['lock']
    if la and pl['lock_kind'] == 'time':
        tl = tlock_test(m, pl, tref)
        if tl: out.append(tl)
    elif la and pl['lock_kind'] == 'version':
        n = 'VALUE("0"&PALO.DATA(rngDB,"#_%s","%s",%s,"~"))' % (q(m.vdim), q(la), vv)
        if cons_time is None:
            idx = first_month_index(m, tref)
            out.append('IF(%s=0,%s=0,%s>%s)' % (idx, n, idx, n))
        elif cons_time is True: out.append('%s=0' % n)
        else: out.append('%s>%s' % (month_index(m, tref), n))
    if crule:
        out.append('%s=1' % C.base_coord_flag(m, rdim, eref, pl['vt']))
    return out


def col_conds(m, p, tref, member=None, cons_time=False):
    """the monthly grid's COLUMN tests (its time and member are fixed per column): the version, the rules per member, the lock."""
    pl = p['_plan']
    vv = '@' + m.f_by_role['version']['var']
    q = lambda x: str(x).replace('"', '""')
    out = []
    if pl['acts']: out.append('NOT(OR(%s))' % ','.join('%s="%s"' % (vv, q(a)) for a in pl['acts']))
    if cons_time:   # a consolidated period that splashes: never one whose children are no plain periods
        ct = cons_time_test(m, pl, tref)
        if ct: out.append(ct)
    rc = rule_cond(m, pl, member)
    if rc: out.append(rc)
    la = pl['lock']
    if la and pl['lock_kind'] == 'time':
        tl = tlock_test(m, pl, tref)
        if tl: out.append(tl)
    elif la and pl['lock_kind'] == 'version':
        n = 'VALUE("0"&PALO.DATA(rngDB,"#_%s","%s",%s,"~"))' % (q(m.vdim), q(la), vv)
        out.append('%s=0' % n if cons_time else '%s>%s' % (month_index(m, tref), n))
    return out


def row_conds(m, p, eref):
    """the monthly grid's ROW tests: every row is open (a parent splashes), a rate / price on base rows only; every
    coordinate base for a C:-rule measure."""
    pl = p['_plan']
    if pl.get('li'): return ['NOT(OR(%s))' % ','.join('@%s="%s"' % (m.f_by_role['version']['var'], str(a).replace('"', '""')) for a in pl['acts'])] * bool(pl['acts']) + li_row_conds(m, p, eref)
    rdim = p['rows']['dim']
    out = []
    if not pl['splash']: out.append('PALO.ETYPE(rngDB,"%s",%s)<>"consolidated"' % (rdim.replace('"', '""'), eref))
    if C.c_rule_measure(m, pl['measure']): out.append('%s=1' % C.base_coord_flag(m, rdim, eref, pl['vt']))
    return out


_FIX = {'yyyy': 4, 'yy': 2, 'MM': 2, 'ww': 2, 'pp': 2}
_VAR = ('M', 'w', 'p', 'q', 'h')


def base_test(m, tref):
    """12-08 (an editable cell always looks editable): a PLAIN Excel test - LEN / MID / VALUE on the header cell tref, no
    PALO function, so a conditional format may hold it - that is TRUE exactly when the time-axis column shows a BASE
    period (a week / a month), built from the model's time naming and checked against every period of the profile's
    hierarchy (a regular period passes it exactly when it has no children). None when the naming cannot be told this
    way (month names, a token in the middle of variable width) or the check fails: the consolidated columns then keep
    the Input look (never grey)."""
    pat = m.pat
    if not pat or pat.get('unknown') or not pat.get('levels'): return None
    t = pat.get(pat['levels'][-1])
    if not t: return None
    parts = [x for x in re.split(r'(\{\w+\})', t) if x]
    conds, checks, pos = [], [], 1
    for i, x in enumerate(parts):
        tok = x[1:-1] if x.startswith('{') and x.endswith('}') else None
        if tok is None:
            conds.append('MID(%s,%d,%d)="%s"' % (tref, pos, len(x), x.replace('"', '""')))
            checks.append(lambda e, p_=pos, x_=x: e[p_ - 1:p_ - 1 + len(x_)].lower() == x_.lower()); pos += len(x)
        elif tok in _FIX:
            k = _FIX[tok]
            conds.append('ISNUMBER(VALUE(MID(%s,%d,%d)))' % (tref, pos, k))
            checks.append(lambda e, p_=pos, k_=k: len(e[p_ - 1:p_ - 1 + k_]) == k_ and e[p_ - 1:p_ - 1 + k_].isdigit()); pos += k
        elif tok in _VAR and i == len(parts) - 1:
            conds += ['LEN(%s)>=%d' % (tref, pos), 'LEN(%s)<=%d' % (tref, pos + 1), 'ISNUMBER(VALUE(MID(%s,%d,2)))' % (tref, pos)]
            checks.append(lambda e, p_=pos: p_ <= len(e) <= p_ + 1 and e[p_ - 1:].isdigit()); pos = None
        else: return None
    if pos is not None:
        conds.append('LEN(%s)=%d' % (tref, pos - 1)); checks.append(lambda e, n_=pos - 1: len(e) == n_)
    h = (m.prof.get('hierarchy') or {}).get(m.tdim) or {}
    seen = 0
    for e in m.els.get(m.tdim) or []:
        e = str(e)
        if not regular_time(m, e): continue
        if all(ck(e) for ck in checks) != (not (h.get(e) or {}).get('children')): return None
        seen += 1
    return 'AND(%s)' % ','.join(conds) if seen else None


def helper_formula(m, p, conds, flag=False):
    """the helper cell: the input layer ("Input" / "Adjusted") when the cube has one, else "open" / "" - flag=True: always
    "open" / "" (the monthly grid's column flag)."""
    pl = p['_plan']; vt = pl['vt']
    test = 'AND(%s)' % ','.join(conds) if conds else 'TRUE()'
    if vt and not flag:
        vi = next(e for e in m.els[vt] if e.lower() == 'input'); vr = next((e for e in m.els[vt] if e.lower() == 'adjusted'), vi)
        return '=IF(%s,"%s","%s")' % (test, vi.replace('"', '""'), vr.replace('"', '""'))
    return '=IF(%s,"open","")' % test   # a text no value cell holds (the rule also covers the helper row below)


def open_value(p):
    vt = p['_plan']['vt']
    return '"Input"' if vt else '"open"'


def info(m, p, mode):
    pl = p['_plan']
    if pl.get('li'): return li_info(m, p, mode)
    rdim = p['rows']['dim']
    crule = C.c_rule_measure(m, pl['measure'])
    if not pl['splash']: bits = ['base %s rows and base periods only ("%s" is a rate / price - no splash)' % (rdim, pl['measure'])]
    elif crule: bits = ['base %s rows and base periods only (a C: rule calculates "%s" on consolidations)' % (rdim, pl['measure'])]
    else:
        bits = ['every %s row, the parents and the total too (an entry on a consolidation splashes)' % rdim]
        if mode == 'time': bits.append('every period, the consolidated ones too')
        else: bits.append('the months and the year of a movement (the quarters and the balances read-only)')
        if pl['cons_bad_long']: bits.append('consolidated periods locked (the time tree holds non-period children - no splash)')
        elif pl['cons_bad']: bits.append('locked: %d consolidated period(s) whose children are no plain periods (e.g. %s - a splash would '
                                         'reach them)' % (len(pl['cons_bad']), ', '.join(pl['cons_bad'][:3])))
    if pl['lock'] and pl['lock_kind'] == 'version': bits.append('closed by the version attribute "%s"' % pl['lock'])
    elif pl['lock']:
        bits.append(('closed by the %s attribute "%s" in %s only (%s open in every period)' % (
            m.tdim, pl['lock'], ', '.join(pl['tlock']), ', '.join(v for v in pl['open_versions'] if v not in pl['tlock']) or 'no other version'))
                    if pl['tlock'] else 'the %s attribute "%s" locks no offered version (no forecast)' % (m.tdim, pl['lock']))
    cv = ['%s (%s)' % (v, ', '.join('%s%s' % (x or pl['measure'], '' if st == 'always' else ' while a filter shows a rule\'s element')
                                     for x, st in es.items())) for v, es in pl['versions'].items()]
    if cv: bits.append('rule-calculated, read-only: %s' % '; '.join(cv))
    if pl['acts']: bits.append('%s read-only' % '/'.join(pl['acts']))
    print('  INFO plan grid %s: "%s" typed in %s; open: %s' % (pl['what'], pl['measure'], ', '.join(pl['open_versions']), '; '.join(bits)))



# ------------------------------------------------------------------ line items as rows (2026-12-08)
LI_REFUSED = {'measures': '"measures" (each row IS its measure)', 'measure': '"measure" (each row IS its measure)',
              'show': '"show" rows (a rule row of the tree shows itself, grey and read-only)'}
LI_NOSUM = ('ratio', 'average', 'closing')


def li_rate(m, e):
    """a line item that is never split or summed over time: a price / rate / average / closing by the brief's semantics, its
    element name or its Name attribute ("Average Salary cost per FTE" on element 399712) - typed on base periods only."""
    sem = C.sem_of(m, e)
    if sem in LI_NOSUM: return True
    if (((m.spec.get('brief') or {}) if isinstance(m.spec.get('brief'), dict) else {}).get('semantics') or {}).get(e) == 'sum': return False
    nm = ((m.prof.get('names') or {}).get(m.mdim) or {}).get(e) if C.has_attr(m, m.mdim, note=False) else None
    return bool(C.rate_like(m, e) or C.is_rate(m, e) or (nm and C.FMT_RATE_RX.search(str(nm))))


def _kids(h, e):
    v = h.get(e) or {}
    out = []
    for c in v.get('children') or []:
        if isinstance(c, (list, tuple)): out.append((str(c[0]), float(c[1]) if len(c) > 1 and c[1] is not None else 1.0))
        else: out.append((str(c), float((v.get('weights') or {}).get(c, 1.0))))
    return out


def li_check(m, p, what, spec, prof, f_by_role, f_by_dim):
    """an input panel over the time axis ("columns": "time") or the monthly members ("columns": "monthly") with LINE ITEMS as
    rows ("rows": {"dim": <the measure dimension>, "root"}): every row is its own measure, so each row locks by itself -
    the per-version rules of the line item, a rate row on base periods only, a C:-rule item only on base coordinates, a
    consolidated item open (it splashes) only when every child below it adds with weight 1, none is a rate / text item, no
    C: rule calculates it and no rule calculates an item below it in the selected version. Sets p["_plan"] with "li"."""
    import wss_model_profile as P
    cols = p['columns']
    r_ = p.get('rows') if isinstance(p.get('rows'), dict) else {}
    md = m.mdim
    bad = [k for k in LI_REFUSED if k in p]
    if bad:
        m.err.append('%s: its rows are the line items of %s - leave out %s: every base line item is typed where no rule calculates it, '
                     'a rule row shows grey and read-only' % (what, md, ', '.join(LI_REFUSED[k] for k in bad))); return
    if r_.get('nest') or r_.get('blocks') or r_.get('elements'):
        m.err.append('%s: line items over time take ONE tree of rows - "rows": {"dim": "%s", "root": <the top line>, "level"} (two trees: '
                     'one grid each)' % (what, md)); return
    if not r_.get('root'):
        m.err.append('%s: line items over time need the top line of the tree - "rows": {"dim": "%s", "root": <a consolidated line item>}'
                     % (what, md)); return
    if md in f_by_dim:
        m.err.append('%s: the rows are the line items of %s and a page filter selects %s too - drop that filter (the grid shows every line '
                     'item of the tree)' % (what, md, md)); return
    if not m.need(md, r_['root'], what): return
    h = (prof.get('hierarchy') or {}).get(md) or {}
    if r_['root'] in h and not (h.get(r_['root']) or {}).get('children'):
        m.err.append('%s: "%s" is a base line item - "root" is the top line of the tree to plan (a consolidated %s element, e.g. %s)'
                     % (what, r_['root'], md, ', '.join(e for e, v in list(h.items()) if (v or {}).get('children') and not (v or {}).get('parents'))[:120] or '?')); return
    if r_['root'] not in h:
        m.err.append('%s: the line items need the hierarchy of %s in the profile (raw.json "hierarchy" from schema_DimensionListElements2) '
                     'with "%s" as a consolidated element' % (what, md, r_['root'])); return
    rules = (prof.get('rules') or {}).get(m.cube)
    if rules is None:
        m.err.append('%s: the model profile has no cube rules - add modeller_CubeRules to raw.json "rules" and rebuild the profile, '
                     'so no input lands on a rule-calculated line item' % what); return
    if cols == 'monthly' and vt_dim(m):
        m.err.append('%s: a planning grid over the monthly members of a cube with an input layer (%s: Input / Adjusted) is not built '
                     'yet - each cell would need its own layer cell; use "columns": "time" (the same line items, months across) or the '
                     '12-month line-item grid' % (what, vt_dim(m))); return
    ty = (prof.get('types') or {}).get(md) or {}
    items = C.tree_els(prof, md, r_['root'])
    cons = [e for e in items if ty.get(e) == 'consolidated' or (h.get(e) or {}).get('children')]
    base = [e for e in items if e not in cons]
    text = [e for e in items if ty.get(e) == 'string']
    rate = [e for e in base if e not in text and li_rate(m, e)]
    crule = [e for e in base if C.c_rule_measure(m, e)]
    # a consolidated item never splashes when anything below it would take a wrong share (static: every version)
    def below(e, seen=None):
        out = []
        for c, w in _kids(h, e):
            out.append((c, w)); out += below(c)
        return out
    static = set(text)
    for e in cons:
        sub = below(e)
        if any(w != 1.0 for _, w in sub) or any(c in text or (c not in cons and li_rate(m, c)) for c, _ in sub) \
                or li_rate(m, e) or C.c_rule_measure(m, e):
            static.add(e)
    vf = f_by_role.get('version') or {}
    vlist = list(vf.get('list') or m.els[m.vdim])
    acts = [v for v in m.els[m.vdim] if C.ACTUAL_RX.match(v)]
    vt = vt_dim(m)
    gf = p.get('fixed') if isinstance(p.get('fixed'), dict) else {}
    co0 = {}
    if vt: co0[vt] = next(e for e in m.els[vt] if e.lower() == 'input')
    for d, e in list(gf.items()) + list((spec.get('fixed') or {}).items()):
        if d in m.dims and d not in co0 and d not in f_by_dim and d != md: co0[d] = e
    mb = p.get('members') if isinstance(p.get('members'), dict) else {}
    members = [e for e in (mb.get('elements') or []) if isinstance(e, str)] if cols == 'monthly' else []
    norule = [x for x in rules if m.tdim not in x['area']]
    fvars = {d: f_['var'] for d, f_ in f_by_dim.items() if d not in co0}
    closed, cond, colst, part = {}, {}, {}, set()
    for v in vlist:
        if v in acts: continue
        for x in rules:
            if m.tdim in x['area'] and v in (x['area'].get(m.vdim) or []) and set(x['area'].get(md) or items) & set(items): part.add(v)
        st = {}
        for e in items:
            for mem in (members or [None]):
                co = dict(co0, **{m.vdim: v, md: e})
                if mem is not None: co[mb['dim']] = mem
                st[(e, mem)] = rule_state(P, norule, co, fvars)
        cl, cd_, cs_ = set(), {}, {}
        if members:   # the monthly grid: a rule must close a whole row (every member) or a whole member column (every line item)
            for mem in members:
                col_ = [st[(e, mem)] for e in items]
                if all(x == 'always' for x in col_): cs_[mem] = 'always'
                elif col_ and all(x == col_[0] for x in col_) and col_[0]: cs_[mem] = col_[0]
            for e in items:
                row_ = [st[(e, mem)] for mem in members if mem not in cs_]
                if row_ and all(x == 'always' for x in row_): cl.add(e)
                elif row_ and all(x == row_[0] for x in row_) and row_[0]: cd_[e] = row_[0]
                elif any(row_):
                    m.err.append('%s: in %s a cube rule calculates line item "%s" for some of the listed %s members only - one grid cannot lock '
                                 'that cell by cell; plan it over the time axis ("columns": "time", each member its own grid) or list only the '
                                 'members the rule leaves open' % (what, v, e, mb['dim'])); return
        else:
            for e in items:
                x = st[(e, None)]
                if x == 'always': cl.add(e)
                elif x: cd_[e] = x
        # a consolidated item whose subtree holds a rule-calculated item in this version never splashes there
        for e in cons:
            if any(c in cl or c in cd_ for c, _ in below(e)): cl.add(e)
        closed[v] = sorted(cl | static)
        if cd_: cond[v] = cd_
        if cs_: colst[v] = cs_
    def open_in(v):
        if v in acts: return False
        if members and len((colst.get(v) or {})) == len(members) and all(x == 'always' for x in colst[v].values()): return False
        return any(e not in closed.get(v, []) for e in items)
    open_v = [v for v in vlist if open_in(v)]
    if not open_v:
        m.err.append('%s: every line item of "%s" is calculated by a cube rule, a subtotal that cannot splash or Actual in every version the '
                     'Version filter offers (%s) - planners cannot type any row; plan the drivers, or offer a version where the items are '
                     'typed' % (what, r_['root'], ', '.join(vlist))); return
    if vf.get('default') is not None and vf['default'] not in open_v:
        m.grid_fixed_info = getattr(m, 'grid_fixed_info', []) + [
            '%s: the Version filter opens on %s, where every line item is closed - the grid opens read-only until a planning version (%s) '
            'is picked' % (what, vf['default'], ', '.join(open_v))]
    la = p.get('lock_attribute') or spec.get('lock_attribute')
    kind = None
    if la is not None:
        if not isinstance(la, str) or not la.strip():
            m.err.append('%s: "lock_attribute" is the name of an attribute (e.g. "Actual Months" on %s)' % (what, m.vdim)); return
        kind = lock_kind(m, la)
        if kind is None:
            m.err.append('%s: "lock_attribute" "%s" is no attribute of %s or %s that the model profile read - Jedox would show #VALUE! '
                         'and nothing would lock; name the version attribute that holds the closed months ("Actual Months") or the time '
                         'attribute that marks closed periods ("Actualised"), and rebuild the profile' % (what, la, m.vdim, m.tdim)); return
        if kind == 'version' and (not m.pat or m.pat.get('unknown') or not m.pat.get('month') or C.T.is_week(m.pat)
                                  or C.year_expr(m.pat, 'x') is None or C.T.build_expr(m.pat, 'month', 'Y', 1) is None):
            m.err.append('%s: "lock_attribute" "%s" on %s counts closed MONTHS - the time naming %s has no months built from a year; '
                         'give a time attribute that marks closed periods instead' % (what, la, m.vdim, C.T.describe(m.pat) if m.pat else 'unknown')); return
    elif part:
        m.err.append('%s: some periods of %s are calculated by a cube rule (closed periods) - set "lock_attribute" ("Actual Months" on '
                     '%s, or a time attribute such as "Actualised") so the grid locks them' % (what, ', '.join(sorted(part)), m.vdim)); return
    # the closed list of the selected version sits in ONE hidden cell (";a;b;" - FIND: exact, no wildcards)
    q = lambda x: str(x).replace('"', '""')
    dflt = ';' + ';'.join(sorted(static)) + ';' if static else ''
    expr = '"%s"' % q(dflt)
    for v in reversed([v for v in vlist if v not in acts]):
        lst = closed.get(v) or []
        val = ';' + ';'.join(lst) + ';' if lst else ''
        if val != dflt: expr = 'IF(@%s="%s","%s",%s)' % (m.f_by_role['version']['var'], q(v), q(val), expr)
    if len(expr) > 7000:
        m.err.append('%s: the closed line items of %d version(s) do not fit one lock formula (%d characters) - offer fewer versions in the '
                     'Version filter ("list") or a smaller "root"' % (what, len(vlist), len(expr))); return
    r_['_tree'] = True
    r_['elements'] = items
    import wss_time as T_
    tlock = [v for v in vlist if v not in acts and (T_.reads_prior_year(v, prof, m.vdim) or v in part)] if kind == 'time' else []
    bad_t, bad_long = cons_time_bad(m, prof)
    p['_plan'] = {'measure': None, 'versions': {}, 'acts': acts, 'lock': la, 'lock_kind': kind, 'splash': True, 'rate': False, 'vt': vt,
                  'open_versions': open_v, 'what': what, 'members': members, 'tlock': tlock, 'cons_bad': bad_t, 'cons_bad_long': bad_long,
                  'year_ok': bool(not bad_long and m.pat and not m.pat.get('unknown') and any(
                      str(e) not in set(bad_t) for e in m.els[m.tdim] if C.T.parse(m.pat, str(e), 'year'))),
                  'li': {'items': items, 'base': base, 'cons': cons, 'rate': rate, 'crule': crule, 'static': sorted(static),
                         'closed': closed, 'cond': cond, 'colst': colst, 'expr': '=' + expr, 'ref': None}}
    if colst: p['_plan']['versions'] = {v: dict(cs) for v, cs in colst.items()}   # the monthly grid's member columns (rule_cond)
    if cols == 'monthly':
        C.BS().monthly_check(m, p, what, f_by_role, f_by_dim, spec)
        if p.get('version_view') is not None:
            m.err.append('%s: a planning grid over the monthly members is not built with "version_view" (the CheckBox switches to '
                         'read-only closing balances) - drop "version_view"' % what)


def li_cond_test(m, pl, eref):
    """the rules that calculate a line item only while a filter shows some element: NOT(OR(AND(@ver="v",eref="e",<cond>), ...))."""
    li = pl['li']
    vv = '@' + m.f_by_role['version']['var']
    q = lambda x: str(x).replace('"', '""')
    alts = []
    for v, es in li['cond'].items():
        for e, st in es.items():
            alts.append('AND(%s="%s",%s="%s",%s)' % (vv, q(v), eref, q(e), 'OR(%s)' % ','.join(st) if len(st) > 1 else st[0]))
    return 'NOT(OR(%s))' % ','.join(alts) if alts else None


def li_row_conds(m, p, eref):
    """the tests that hold for the ROW of line item eref in the selected version (no period, no Actual): not in the closed
    list (rule-calculated here, a subtotal that cannot splash, a text item), no filter-dependent rule, and a C:-rule item
    only on base coordinates."""
    pl = p['_plan']; li = pl['li']
    q = lambda x: str(x).replace('"', '""')
    out = ['ISERROR(FIND(";"&%s&";",%s))' % (eref, li['ref'])]
    ct = li_cond_test(m, pl, eref)
    if ct: out.append(ct)
    if li['crule']:
        out.append('OR(ISERROR(FIND(";"&%s&";","%s")),%s=1)' % (eref, q(';' + ';'.join(li['crule']) + ';'), C.base_coord_flag(m, m.mdim, eref, pl['vt'])))
    return out


def li_baseonly(m, pl, eref):
    """TRUE for a line item typed on base periods only (a rate / average / closing item, a C:-rule item) - None when none is."""
    li = pl['li']
    lst = sorted(set(li['rate']) | set(li['crule']))
    if not lst: return None
    return 'NOT(ISERROR(FIND(";"&%s&";","%s")))' % (eref, (';' + ';'.join(lst) + ';').replace('"', '""'))


def li_open_conds(m, p, tref, eref):
    """the time axis: the full open test of the cell at period tref and line item eref (the helper cell under it)."""
    pl = p['_plan']
    vv = '@' + m.f_by_role['version']['var']
    q = lambda x: str(x).replace('"', '""')
    out = []
    if pl['acts']: out.append('NOT(OR(%s))' % ','.join('%s="%s"' % (vv, q(a)) for a in pl['acts']))
    out += li_row_conds(m, p, eref)
    bo = li_baseonly(m, pl, eref)
    if bo: out.append('OR(NOT(%s),PALO.ETYPE(rngDB,"%s",%s)<>"consolidated")' % (bo, q(m.tdim), tref))
    ct = cons_time_test(m, pl, tref)
    if ct: out.append(ct)
    la = pl['lock']
    if la and pl['lock_kind'] == 'time':
        tl = tlock_test(m, pl, tref)
        if tl: out.append(tl)
    elif la and pl['lock_kind'] == 'version':
        n = 'VALUE("0"&PALO.DATA(rngDB,"#_%s","%s",%s,"~"))' % (q(m.vdim), q(la), vv)
        idx = first_month_index(m, tref)
        out.append('IF(%s=0,%s=0,%s>%s)' % (idx, n, idx, n))
    return out


def li_grey_flag(m, p, eref):
    """the row flag of a line-item grid: 1 when the ROW is read-only in the selected version (a rule row, a subtotal that cannot
    splash, a text item) - the read-only grey; 0 otherwise (Actual and closed periods keep the white lock look)."""
    li = p['_plan']['li']
    t = ['ISERROR(FIND(";"&%s&";",%s))' % (eref, li['ref'])]
    ct = li_cond_test(m, p['_plan'], eref)
    if ct: t.append(ct)
    return '=IF(AND(%s),0,1)' % ','.join(t)


def li_info(m, p, mode):
    pl = p['_plan']; li = pl['li']
    bits = ['every base line item where no rule calculates it; subtotals splash where every child adds with weight 1 and no rule or rate '
            'sits below (%s)' % (', '.join(e for e in li['cons'] if e not in li['static']) or 'none here')]
    if li['static']: bits.append('read-only in every version: %s' % ', '.join(li['static'][:8]))
    if li['rate']: bits.append('base periods only (a rate / average): %s' % ', '.join(li['rate']))
    if li['crule']: bits.append('base periods and base coordinates only (a C: rule): %s' % ', '.join(li['crule']))
    cv = ['%s: %s' % (v, ', '.join(x for x in lst if x not in li['static'])) for v, lst in li['closed'].items() if [x for x in lst if x not in li['static']]]
    if cv: bits.append('rule rows grey and read-only - %s' % '; '.join(cv))
    if li['cond']: bits.append('read-only while a filter shows a rule\'s element: %s' % '; '.join('%s %s' % (v, ', '.join(es)) for v, es in li['cond'].items()))
    if pl['lock'] and pl['lock_kind'] == 'version': bits.append('closed by the version attribute "%s"' % pl['lock'])
    elif pl['lock'] and pl['tlock']: bits.append('closed by the %s attribute "%s" in %s only' % (m.tdim, pl['lock'], ', '.join(pl['tlock'])))
    if pl['acts']: bits.append('%s read-only' % '/'.join(pl['acts']))
    print('  INFO plan grid %s: line items of %s as rows (%d, %d base) typed in %s %s; open: %s' % (
        pl['what'], m.mdim, len(li['items']), len(li['base']), ', '.join(pl['open_versions']),
        'across the time axis' if mode == 'time' else 'over the monthly members', '; '.join(bits)))
