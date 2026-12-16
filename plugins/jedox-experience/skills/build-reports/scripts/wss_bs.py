#!/usr/bin/env python3
"""Smart grid, part B (2026-12-06, opt-in): balance-sheet accuracy, members as columns and a show / hide CheckBox.
Imported by wss_model_profile.py only when a cube has rules (detect) and by wss_compile.py only when a report uses one
of the keys below or the profile records balance elements; every other report and profile never loads it.

1 BALANCE GUARD (user 2026-12-06: "Opening takes the first month and Closing takes the last, never a sum").
  The profile (detect) reads the cube rules: an element whose rule returns CONTINUE() / STET() when the time element is
  consolidated (IF(OR(PALO.ETYPE("","Month",!'Month') == "consolidated", ...), CONTINUE(), <body>)) is calculated on
  base periods only - on a quarter / year Jedox ADDS UP the monthly values. It is a BALANCE (CONSERVATIVE, review
  2026-12-07) only when its body also CARRIES A VALUE FORWARD: it reads this cube at its _YTD element, the year's first
  period (CONCATENATE(LEFT(!'Month',4),"-01")) or the previous period (a PreviousMonth attribute, PALO.EPREV) - or it
  reads a balance element of the same dimension AND its own name says balance (Closing Check). A prior-year offset
  (LEFT(..,4)-1), a seasonal read, a difference to another period (Delta ~ = ~ - previous ~, an EPREV delta) are
  movements (nothing recorded); any other guarded element is base-only (a WARN where it is read at a consolidated period). Recorded only when found: c["balance"] / c["base_only"] =
  [{"area": {dim: [elements]}, "pos": n, "how": ...}] - a profile without such rules is unchanged.
  The compiler (guard) refuses every read of a balance element at a time element that can be consolidated: a "totals"
  year column, a time-tree column ("month_dynarange", "columns": "time"), a widget that adds the 12 months, and every
  read at the selected period when the time filter can select a year or quarter. The fix: the time filter's
  "base": true - it lists only base periods (months / weeks) and opens on the latest Actual month of its year (a week
  model: the year's last week - the profile reads no Actual weeks; "default" names another).
  A Name only (Opening, Closing, Balance, Stock, Headcount, Inventory) without rule evidence is a WARN, never an ERROR
  (only in a report that uses a part-B key or on a profile that records balances: every older report stays silent).
2 MEMBERS AS COLUMNS ("columns": "members"): the proven measures table (st_measures: blocks version | comparison |
  Var. %) with the column dimension as a parameter - {"members": {"dim": "Transaction Type", "elements": ["Opening",
  "Delta", "Closing"]}, "measure": "Adjusted and Posted", "labels": {"Delta": "Movement"}, "rows": {"dim", "root", "level"}}.
3 SHOW / HIDE ("show": {"label": "Show comparison", "block": "comparison"}): a CheckBox in the card header (the
  Bottom-Up Revenue Plan's CheckBox1), its variable set FALSE by the workbook open event, HIDECOLUMN(@var=FALSE) over
  the comparison and Var. % columns. The widths are sized with the block SHOWN (the widest state) - a Jedox frame never
  scrolls sideways, so a table too wide when ticked is a spec ERROR.
"""
import json, re

C = None   # wss_compile (set by the accessor BS() before every call)

NAME_RX = re.compile(r'(?i)\b(opening|closing|balance|stock|headcount|head count|inventory|bestand|anfangsbestand|endbestand)\b')
BLOCKS = ('comparison',)
CHECKBOX_LIB = {'checkbox': {'src': 'Bottom_Up_Revenue_Plan.wss', 'name': 'CheckBox1', 'kind': 'CheckBox'}}
SHOW_LABEL_MAX = 28


# ------------------------------------------------------------------ text helpers (rule bodies)
def _split_top(s, seps=(',',)):
    """split s at the separators that are not inside () [] {} or a string."""
    out, cur, depth, q = [], [], 0, None
    i = 0
    while i < len(s):
        ch = s[i]
        if q:
            cur.append(ch)
            if ch == q:
                if i + 1 < len(s) and s[i + 1] == q: cur.append(s[i + 1]); i += 2; continue   # '' / "" inside a string
                q = None
        elif ch in '"\'':
            q = ch; cur.append(ch)
        elif ch in '([{':
            depth += 1; cur.append(ch)
        elif ch in ')]}':
            depth -= 1; cur.append(ch)
        elif depth == 0 and ch in seps:
            out.append(''.join(cur)); cur = []
        else:
            cur.append(ch)
        i += 1
    out.append(''.join(cur))
    return out


def _strip_comments(s):
    return re.sub(r'//[^\n]*', '', s)


def _call_args(s, name):
    """[[args] ...] of every call name( ... ) in s (nested calls included)."""
    out = []
    for mm in re.finditer(r'(?i)%s\s*\(' % re.escape(name), s):
        i, depth, q = mm.end(), 1, None
        j = i
        while j < len(s) and depth:
            ch = s[j]
            if q:
                if ch == q: q = None
            elif ch in '"\'': q = ch
            elif ch == '(': depth += 1
            elif ch == ')': depth -= 1
            j += 1
        if depth == 0: out.append([a.strip() for a in _split_top(s[i:j - 1])])
    return out


def _if_parts(body):
    """(condition, then, else) when body is ONE top-level IF( ... ), else None."""
    b = body.strip()
    mm = re.match(r'(?is)^IF\s*\((.*)\)$', b)
    if not mm: return None
    inner = mm.group(1)
    # the IF's own closing parenthesis must be the last character
    depth, q = 0, None
    for ch in inner:
        if q:
            if ch == q: q = None
            continue
        if ch in '"\'': q = ch
        elif ch == '(': depth += 1
        elif ch == ')':
            depth -= 1
            if depth < 0: return None
    args = _split_top(inner)
    return tuple(a.strip() for a in args) if len(args) == 3 else None


def _nows(s):
    """s without whitespace outside strings."""
    out, q = [], None
    for ch in s:
        if q:
            out.append(ch)
            if ch == q: q = None
        elif ch in '"\'':
            q = ch; out.append(ch)
        elif not ch.isspace():
            out.append(ch)
    return ''.join(out)


def _time_test(arg, tdim):
    """'cons' when arg tests that the time element is consolidated, 'base' when it tests it is a base element, else None."""
    t = _nows(arg)
    d = re.escape(tdim)
    ref = r'(?:"[^"]*","%s",!\'%s\')' % (d, d)
    if re.fullmatch(r'(?i)PALO\.ETYPE\(%s\)==?"consolidated"|"consolidated"==?PALO\.ETYPE\(%s\)' % (ref, ref), t): return 'cons'
    if re.fullmatch(r'(?i)PALO\.ELEVEL\(%s\)(?:>0|>=1|<>0|!=0)|PALO\.ECHILDCOUNT\(%s\)(?:>0|>=1|<>0|!=0)' % (ref, ref), t): return 'cons'
    if re.fullmatch(r'(?i)PALO\.ETYPE\(%s\)==?"numeric"|PALO\.ETYPE\(%s\)(?:<>|!=)"consolidated"|PALO\.ELEVEL\(%s\)==?0' % (ref, ref, ref), t): return 'base'
    return None


def _guard(rhs, tdim):
    """the body a rule calculates on BASE periods when it returns CONTINUE() / STET() on a consolidated time element;
    None when the rule has no such guard."""
    r = _strip_comments(rhs).strip()
    r = re.sub(r'(?is)^(B:|N:)\s*', '', r)
    if re.match(r'(?is)^C:', r): return None
    parts = _if_parts(r)
    if not parts: return None
    cond, then, els = parts
    cont = lambda x: re.fullmatch(r'(?i)(CONTINUE|STET)\(\s*\)', x.strip()) is not None
    cn = _nows(cond)
    mm = re.match(r'(?i)^OR\((.*)\)$', cn)
    tests = [_time_test(a, tdim) for a in (_split_top(mm.group(1)) if mm else [cond])]
    if 'cons' in tests and cont(then): return els
    if not mm and tests == ['base'] and cont(els): return then
    return None


def _same_cube_reads(body, cube, dims):
    """[[args]] of the PALO.DATA calls of body that read this cube (database "", cube "" or its own name)."""
    out = []
    for a in _call_args(body, 'PALO.DATA'):
        if len(a) == 2 + len(dims) and a[1].strip() in ('""', '"%s"' % cube): out.append(a)
    return out


def _balanced_call(t, fn):
    """the argument list of t when t is exactly ONE call fn( ... ) (nothing before or after it), else None."""
    mm = re.match(r'(?i)^%s\(' % re.escape(fn), t)
    if not mm: return None
    a = _call_args(t, fn)
    if not a: return None
    # the first call's closing parenthesis must be the last character
    depth, q = 0, None
    for i, ch in enumerate(t[mm.end() - 1:], mm.end() - 1):
        if q:
            if ch == q: q = None
            continue
        if ch in '"\'': q = ch
        elif ch == '(': depth += 1
        elif ch == ')':
            depth -= 1
            if depth == 0: return a[0] if i == len(t) - 1 else None
    return None


PREV_ATTR_RX = re.compile(r'(?i)(prev|previous|prior|last|vor)')


def _prev_period(t, tdim):
    """t (no white space) names the previous period of the cell's own: an attribute of the time dimension's attribute cube
    whose name says previous (PALO.DATA("","#_Month","PreviousMonth",!'Month')) - never a previous YEAR - or
    PALO.EPREV("", "Month", !'Month')."""
    d = re.escape(tdim)
    for a in _call_args(t, 'PALO.DATA'):
        if len(a) == 4 and re.fullmatch(r'"#_%s"' % d, _nows(a[1])) and re.fullmatch(r'"[^"]*"', a[2].strip()):
            at = a[2].strip()[1:-1]
            if PREV_ATTR_RX.search(at) and not re.search(r'(?i)year|jahr|yr|py', at): return True
    for a in _call_args(t, 'PALO.EPREV'):
        if len(a) >= 3 and re.fullmatch(r'"%s"' % d, _nows(a[1])): return True
    return False


def _carry_arg(t, tdim):
    """the time argument t of a same-cube read carries a value forward: the cumulative _YTD element, the first period of
    the year (CONCATENATE(LEFT(!'Month',4),"-01") - the year part of the cell's own period, never shifted), or the
    previous period (an attribute or PALO.EPREV). A prior-year offset (LEFT(..,4)-1) or a seasonal read is none."""
    t = _nows(t)
    if re.search(r'(?i)YTD"', t): return 'ytd'
    a = _balanced_call(t, 'CONCATENATE')
    if a and len(a) == 2 and _balanced_call(_nows(a[0]), 'LEFT') is not None and re.fullmatch(r'"[^"0-9]*0*1"', _nows(a[1])):
        return 'first'
    if _prev_period(t, tdim): return 'previous'
    return None


def _period_reads(body, cube, dims, tdim):
    """the time arguments of the same-cube reads of body at another period than the cell's own."""
    ti = dims.index(tdim) if tdim in dims else None
    if ti is None: return []
    return [a[2 + ti] for a in _same_cube_reads(body, cube, dims) if _nows(a[2 + ti]) != "!'%s'" % tdim]


def _is_difference(body, cube, dims, tdim):
    """the body is <value> - <a value at another period> (Delta ~ = ~ - previous ~, an EPREV delta, a change on the
    prior year): a movement, which adds up over time correctly."""
    terms = [t for t in _split_top(_strip_comments(body), seps=('-',)) if t.strip()]
    if len(terms) != 2: return False
    if any(_carry_arg(t, tdim) for t in _period_reads(terms[0], cube, dims, tdim)): return False
    return bool(_period_reads(terms[1], cube, dims, tdim))


def _carry(body, cube, dims, tdim):
    """how the body carries a value forward over time ('ytd' / 'first' / 'previous'), or None - see _carry_arg."""
    for t in _period_reads(body, cube, dims, tdim):
        k = _carry_arg(t, tdim)
        if k: return k
    return None


def _refs(body, cube, dims, dim):
    """the elements of dim that body reads by name: ['dim':'X'] references and the dim's argument of same-cube PALO.DATA."""
    out = set(e.replace("''", "'") for e in re.findall(r"'%s'\s*:\s*'((?:[^']|'')+)'" % re.escape(dim), body))
    di = dims.index(dim) if dim in dims else None
    if di is not None:
        for a in _same_cube_reads(body, cube, dims):
            mm = re.fullmatch(r'"((?:[^"]|"")*)"', a[2 + di].strip())
            if mm: out.add(mm.group(1).replace('""', '"'))
    return out


def detect(out, cube, dims, elements, tdim):
    """(balance, base_only) records of one cube's modeller_CubeRules output: [{"area": {dim: [elements]}, "pos": n,
    "how": "carry" | "reads <element>" | "base only"}] - see the module docstring. Empty lists when no rule qualifies."""
    import wss_model_profile as P
    if not tdim or not dims or tdim not in dims: return [], []
    recs = [r for r in P.rules_list(out) or [] if isinstance(r, dict)]
    status_known = any(P._rule_on(r.get('active')) is True for r in recs)
    cand = []
    for r in recs:
        d = r.get('definition') or ''
        if '${' in d or '=' not in d: continue
        if status_known and P._rule_on(r.get('active')) is not True: continue
        lhs, rhs = d.split('=', 1)
        body = _guard(rhs, tdim)
        if body is None: continue
        pr = P.parse_rules([dict(r, active=1)], dims, elements)
        if not pr: continue
        area = {k: list(v) for k, v in pr[0]['area'].items() if k not in (None, 'null', tdim)}
        if not area or pr[0].get('groups'): continue   # an element no single dimension holds: not judged
        cand.append({'area': area, 'pos': r.get('position', 0), 'body': body})
    # review 2026-12-07: CONSERVATIVE. A balance (an ERROR in a report) needs BOTH the guard above AND a body that
    # carries a value forward (_carry: the cube's _YTD, the year's first period, the previous period). Prior-year offsets,
    # EPREV deltas and seasonal reads are movements (nothing recorded); another guarded element is base-only (a WARN). An
    # element that reads a balance is one only when its own name says so (NAME_RX: Closing Check reads Closing).
    bal, base_only, done = [], [], set()
    for i, c in enumerate(cand):
        if _is_difference(c['body'], cube, dims, tdim): done.add(i); continue   # a movement: adds up correctly
        how = _carry(c['body'], cube, dims, tdim)
        if how: bal.append({'area': c['area'], 'pos': c['pos'], 'how': 'carry'}); done.add(i); continue
        if _period_reads(c['body'], cube, dims, tdim): done.add(i)   # reads another period, carries nothing: a movement
    changed = True
    while changed:   # a body that reads a balance element of the same dimension, named like a balance, is a balance too
        changed = False
        for i, c in enumerate(cand):
            if i in done or not any(NAME_RX.search(str(e)) for els in c['area'].values() for e in els): continue
            for dim_ in c['area']:
                hit = sorted(_refs(c['body'], cube, dims, dim_) & {e for b in bal for e in b['area'].get(dim_, [])})
                if hit:
                    bal.append({'area': c['area'], 'pos': c['pos'], 'how': 'reads ' + hit[0]}); done.add(i); changed = True; break
    for i, c in enumerate(cand):
        if i not in done: base_only.append({'area': c['area'], 'pos': c['pos'], 'how': 'base only'})
    return _dedupe(bal), _dedupe(base_only)


def _dedupe(recs):
    seen, out = {}, []
    for r in sorted(recs, key=lambda x: x['pos']):
        k = json.dumps({d: sorted(v) for d, v in r['area'].items()}, sort_keys=True)
        if k in seen: continue
        seen[k] = 1; out.append(r)
    return out


def words(recs):
    """'Transaction Type Opening, Closing' - the elements of the records' most general areas (one dimension)."""
    by = {}
    for r in recs:
        if len(r['area']) == 1:
            (d, els), = r['area'].items()
            for e in els: by.setdefault(d, []).append(e) if e not in by.get(d, []) else None
    if not by:
        for r in recs:
            for d, els in r['area'].items():
                for e in els:
                    if e not in by.get(d, []): by.setdefault(d, []).append(e)
    return '; '.join('%s %s' % (d, ', '.join(es)) for d, es in by.items())


def profile_lines(cube, c, tdim):
    out = []
    if c.get('balance'):
        out.append('  BALANCE %s (rules return CONTINUE() on a consolidated %s, positions %s): Jedox ADDS them up over a quarter / '
                   'year - a report reads them at base periods only (time filter "base": true)'
                   % (words(c['balance']), tdim, ', '.join(str(r['pos']) for r in c['balance'][:8])))
    if c.get('base_only'):
        out.append('  BASE-ONLY %s (calculated on base %s only, positions %s): Jedox adds them up over a quarter / year - right '
                   'for a movement, wrong for a balance or a rate' % (words(c['base_only']), tdim, ', '.join(str(r['pos']) for r in c['base_only'][:8])))
    return out


# ------------------------------------------------------------------ compiler side (C = wss_compile)
def used(spec):
    """a part-B key: the time filter's "base", a members or monthly table, a panel "show"."""
    if any(isinstance(f, dict) and 'base' in f for f in spec.get('filters') or []): return True
    return any(isinstance(p, dict) and (p.get('columns') in ('members', 'monthly') or 'show' in p)
               for r in spec.get('rows') or [] if isinstance(r, dict) for p in r.get('panels') or [])


def _what(ri, pi, p):
    return 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))


def base_level(m):
    return 'week' if C.T.is_week(m.pat) else 'month'


def base_setup(m, spec, f_by_role):
    """the time filter's "base": true - only base periods (months / weeks); its default a base period: the given one,
    else the latest month of the opening year that holds Actual (the profile's actual_months), else its last month."""
    tf = f_by_role.get('time')
    if not tf or 'base' not in tf: return
    if tf['base'] is not True and tf['base'] is not False:
        m.err.append('filter %s: "base" is true (the filter lists only base periods - months / weeks) or false' % tf.get('var')); return
    if tf['base'] is not True: return
    lv = base_level(m)
    if not m.pat or m.pat.get('unknown') or not m.pat.get(lv):
        m.err.append('filter %s: "base": true lists the base %ss of %s - its naming has none (%s)' % (tf['var'], lv, m.tdim, C.T.describe(m.pat))); return
    if tf.get('picker') == 'year':
        m.err.append('filter %s: "base": true lists months only - a year picker ("picker": "year") lists years; drop one of them' % tf['var']); return
    if any(isinstance(pn, dict) and pn.get('type') == 'input' for r_ in spec.get('rows') or [] for pn in r_.get('panels') or []):
        m.err.append('filter %s: "base": true - a planning template plans a year (its time filter is a year picker); "base" is for '
                     'display reports' % tf['var']); return
    els = m.els[m.tdim]
    def is_base(e):
        if lv == 'week': return C.T.week_level(m.pat, str(e)) and C.T.week_level(m.pat, str(e))[0] == 'week'
        r = C.T.parse(m.pat, str(e), 'month'); return bool(r and r[0] == 'month')
    auto = getattr(m, 'time_auto', None) is tf
    d = str(tf.get('default') or '')
    if not auto:
        if not is_base(d):
            m.err.append('filter %s: "base": true lists only %ss, but its "default" %s is none - give a %s (e.g. %s) or leave "default" out '
                         '(it opens on the latest month with Actual)' % (tf['var'], lv, d, lv, next((e for e in els if is_base(e)), '?'))); return
        tf['_base'] = lv; return
    yr = (C.T.parse(m.pat, d) or (None, None))[1]
    if lv == 'week':
        cand = [e for e in els if is_base(e) and (yr is None or str(e).startswith(str(yr)))]
        pick = cand[-1] if cand else None; why = 'the last week of %s' % yr
    else:
        am = sorted(set((m.c.get('actual_months') or {}).get(str(yr)) or []))
        pick, why = None, None
        if am:
            pick = C.T.make(m.pat, 'month', yr, am[-1]); why = 'the latest month of %s with Actual data' % yr
        if not pick or pick not in els:
            pick = next((C.T.make(m.pat, 'month', yr, n) for n in range(12, 0, -1) if C.T.make(m.pat, 'month', yr, n) in els), None)
            why = 'the last month of %s (no Actual month of it in the profile)' % yr
    if not pick:
        m.err.append('filter %s: "base": true - %s has no base %s in %s to open on; give "default"' % (tf['var'], m.tdim, lv, yr)); return
    tf['default'] = pick; tf['_base'] = lv
    m.base_info = 'the %s filter lists only %ss and opens on %s (%s)' % (tf.get('label') or m.tdim, lv, pick, why)


def base_filter(b, db, canvas, nm, f, m, roots, levels):
    """the base-period ComboBox: the Month filter's own subset (year roots, PALO.TFILTER) with a regex that keeps only
    the base level - a flat list of months (weeks); the selection path is the element itself."""
    rx = C.T.regex(m.pat, f.get('_base') or base_level(m))
    C.O.month_filter(b, db, canvas, nm, f['var'], str(f['default']), roots=roots, levels=levels, hide_r12=bool((m.pat or {}).get('r12')), regex=rx)
    b.set_prop(canvas, nm, 'data', merge={'selpath': '/root/%s' % f['default'], 'selval': str(f['default'])})


# ---- members as columns
MEMBERS_REFUSED = ('totals', 'variance', 'measures', 'month_dynarange', 'hide_empty', 'heat', 'collapsed')


def members_check(m, p, what, f_by_role, f_by_dim):
    mb = p.get('members')
    if not isinstance(mb, dict) or not isinstance(mb.get('dim'), str) or not isinstance(mb.get('elements'), list):
        m.err.append('%s: "columns": "members" lists the columns in "members": {"dim": <a dimension>, "elements": [2 to 5 elements]} '
                     '(e.g. Transaction Type: Opening, Delta, Closing)' % what); return
    cd, els = mb['dim'], mb['elements']
    if cd not in m.dims: m.err.append('%s: "members" dimension %s is not in cube %s (%s)' % (what, cd, m.cube, ', '.join(m.dims))); return
    if cd in (m.tdim, m.vdim, m.mdim):
        m.err.append('%s: "members" lists elements of %s - %s' % (what, cd, {m.tdim: 'the time axis is "columns": "months" or "time"',
                     m.vdim: 'versions are the blocks of the table (version | comparison) or "columns": "versions"',
                     m.mdim: 'measures as columns are "columns": "measures" with "measures"'}[cd])); return
    if not 2 <= len(els) <= 5 or not all(isinstance(e, str) for e in els):
        m.err.append('%s: "members" lists 2 to 5 elements of %s (what the reader compares per row)' % (what, cd)); return
    if len(set(els)) != len(els): m.err.append('%s: a member is listed twice' % what)
    ty = (m.prof.get('types') or {}).get(cd) or {}
    for e in els:
        if m.need(cd, e, what) and ty.get(e) == 'string': m.err.append('%s: "%s" is a text element - a members table shows numbers' % (what, e))
    if not isinstance(p.get('rows'), dict):
        m.err.append('%s: a members table needs its rows - "rows": {"dim", "root", "level"} (e.g. the BS Account tree)' % what); return
    r_ = p['rows']
    if r_.get('dim') in (cd, m.tdim, m.vdim, m.mdim):
        m.err.append('%s: the rows of a members table are members of another dimension than %s, time, version and measure' % (what, cd))
    if r_.get('nest') or r_.get('blocks'):
        m.err.append('%s: a members table takes one tree or list of rows ("rows": {"dim", "root", "level"}) - "%s" is not built '
                     'with it' % (what, 'nest' if r_.get('nest') else 'blocks'))
    if cd in f_by_dim:
        m.err.append('%s: the columns list %s, which the filter %s also selects - the table would ignore it; drop that filter or the '
                     'members' % (what, cd, f_by_dim[cd]['var']))
    bad = [k for k in MEMBERS_REFUSED if p.get(k)]
    if bad:
        m.err.append('%s: a members table shows the version, the comparison and Var. %% by itself - drop %s' % (what, ', '.join('"%s"' % k for k in bad)))
    if not isinstance(p.get('measure'), str):
        m.err.append('%s: a members table shows ONE measure in every column - give "measure" (e.g. the value type the statement '
                     'reports)' % what)
    if 'labels' in p and not isinstance(p.get('labels'), dict):
        m.err.append('%s: "labels" gives a column text per member - {"Delta": "Movement"}' % what)
    lab = p.get('labels') if isinstance(p.get('labels'), dict) else {}
    for k, t in lab.items():
        if k not in els: m.err.append('%s: "labels" names "%s", which is no listed member' % (what, k))
        elif not isinstance(t, str) or not t.strip() or re.search(r'[\t\n\r]', t):
            m.err.append('%s: "labels" "%s" is a column text (a non-empty string on one line, e.g. "Movement"), not %s' % (what, k, json.dumps(t)))


def members_kw(m, p):
    return {'cdim': p['members']['dim'], 'items': list(p['members']['elements']), 'vmeasure': p['measure']}


# ---- show / hide
def show_check(m, p, what, f_by_role, spec=None):
    s = p.get('show')
    if not isinstance(s, dict) or not isinstance(s.get('label'), str) or not s['label'].strip():
        m.err.append('%s: "show" is {"label": "Show comparison", "block": "comparison"} - a CheckBox in the card header that shows '
                     'or hides a block of columns' % what); return
    if p.get('type') != 'table' or p.get('columns') not in ('members', 'measures'):
        m.err.append('%s: "show" hides a block of a members or measures table ("columns": "members" | "measures")' % what); return
    if s.get('block', 'comparison') not in BLOCKS:
        m.err.append('%s: "show" hides the block %s - one of %s' % (what, json.dumps(s.get('block')), ', '.join('"%s"' % b for b in BLOCKS))); return
    if 'comparison' not in f_by_role:
        m.err.append('%s: "show" hides the comparison block - the report has no Comparison filter, so the table has none' % what); return
    t = s['label'].strip()
    if t.endswith('?') or len(t) > SHOW_LABEL_MAX or re.search(r'[\t\n\r]', t):
        m.err.append('%s: the CheckBox label "%s" is a short plain label (at most %d characters, never a question) - e.g. "Show '
                     'comparison"' % (what, t, SHOW_LABEL_MAX))
    v = s.get('var')
    if v is not None and not (isinstance(v, str) and re.fullmatch(r'[A-Za-z_]\w*', v)):
        m.err.append('%s: "show" "var" is a plain variable name (e.g. varShowCmp)' % what); return
    if v is not None and spec is not None:
        taken = _vars_taken(spec, p)
        if v.lower() in taken:
            m.err.append('%s: "show" "var" %s is a variable the report already uses (%s) - the CheckBox would write TRUE / FALSE '
                         'into it; give a variable of its own (e.g. varShowCmp) or leave "var" out (varShow_<panel>)' % (what, v, taken[v.lower()]))


def _vars_taken(spec, me):
    """{variable (lower case): what uses it} - every filter, the views, a planning grid's year, the pager, another
    panel's "show", every @variable a formula of the spec names (review 2026-12-07: "show" "var" may take none of them)."""
    out = {}
    for f in spec.get('filters') or []:
        if isinstance(f, dict) and isinstance(f.get('var'), str): out.setdefault(f['var'].lower(), 'the filter %s' % f['var'])
    vw = spec.get('views')
    if isinstance(vw, dict) and isinstance(vw.get('var'), str): out.setdefault(vw['var'].lower(), 'the views')
    out.setdefault('varstart', 'the pager')
    for ri, r_ in enumerate(spec.get('rows') or []):
        for pi, q in enumerate((r_ or {}).get('panels') or [] if isinstance(r_, dict) else []):
            if not isinstance(q, dict) or q is me: continue
            yp = q.get('_year_picker') or q.get('year_picker')
            if isinstance(yp, dict) and isinstance(yp.get('var'), str): out.setdefault(yp['var'].lower(), 'a planning grid\'s year')
            if isinstance(q.get('show'), dict):
                qv = q['show'].get('var') if isinstance(q['show'].get('var'), str) else 'varShow_r%dp%d' % (ri + 1, pi + 1)
                out.setdefault(qv.lower(), 'the "show" CheckBox of %s' % _what(ri, pi, q))
    for v_ in re.findall(r'@([A-Za-z_]\w*)', json.dumps(spec, ensure_ascii=False)):
        out.setdefault(v_.lower(), 'a formula of the report (@%s)' % v_)
    return out


def show_var(p, tag):
    return (p.get('show') or {}).get('var') or 'varShow_' + tag


def show_build(m, p, tag, panel, copy, post, canvas, spec):
    """the CheckBox in the card header (layout "checkbox"), its post item and its opening value FALSE."""
    nm = 'chk_' + tag
    var = show_var(p, tag)
    copy('checkbox', nm, canvas)
    post.append(('bs_checkbox', nm, var, p['show']['label'].strip()))
    panel['checkbox'] = {'name': nm, 'text': p['show']['label'].strip()}
    spec.setdefault('_show_vars', []).append(var)


def checkbox_post(b, canvas, item):
    _, nm, var, label = item[:4]
    on = len(item) > 4 and item[4] is True   # worker D: the Monthly View CheckBox opens ticked
    b.set_prop(canvas, nm, 'data', merge={'tvar': var, 'selval': 'checked' if on else 'unchecked', 'trange': '', 'tnamedrange': '', 'label_pos': 'right',
                                          'label_visible': True})
    b.set_prop(canvas, nm, 'trgt', '=@' + var)
    b.set_prop(canvas, nm, 'label', label)
    st_ = json.loads(b.get_prop(canvas, nm, 'style') or '{}')
    st_.setdefault('font', {}).update({'family': 'Segoe UI,sans-serif', 'size': 12, 'weight': '500', 'color': '#212B36', 'unit': 'px'})
    b.set_prop(canvas, nm, 'style', json.dumps(st_, separators=(',', ':'), ensure_ascii=False))


def show_note(p):
    return 'the comparison and Var. %% columns hide while "%s" is unticked (drawn shown - the widest state)' % p['show']['label'].strip()


# ---- the mockup
def mock_table(m, p):
    ver, cmp_, _ = C.mock_names(m)
    cd = p['members']['dim']
    names = m.prof.get('names') or {}
    nm = lambda e: str(((names.get(cd) or {}).get(str(e)) if C.has_attr(m, cd, note=False) else None) or e)
    lab = p.get('labels') if isinstance(p.get('labels'), dict) else {}
    blocks = [ver] + ([cmp_] if cmp_ and 'comparison' in m.f_by_role else [])
    cols = []
    for b_ in blocks:
        for e in p['members']['elements']: cols.append([lab.get(e) or nm(e), C.mock_bar(b_[0]), b_[1]])
    if len(blocks) > 1:
        for e in p['members']['elements']: cols.append([lab.get(e) or nm(e), None, 'Var. %'])
    out = {'table': True, 'head': str(p.get('row_header') or (p.get('rows') or {}).get('dim') or ''), 'cols': cols}
    if p.get('show'): out['note'] = show_note(p)
    return out


def mock_note(p, mk):
    """a measures table with "show": the mockup's note (members tables get it from mock_table)."""
    if isinstance(mk, dict) and p.get('show'): mk['note'] = show_note(p)
    return mk


# ---- the balance guard
def _dim_sets(m, prof, comp, f_by_dim, fixed):
    """{dimension: elements a component can read} for every dimension but time and version: its explicit lists (rows,
    members, "x", "by", a bridge walk, a heatmap, a custom feed, the measures), a filter's whole tree, a pin, the top."""
    out = {}
    def add(d, els):
        if d and isinstance(els, (list, tuple, set)): out.setdefault(d, set()).update(str(e) for e in els if e is not None)
    p = comp
    r_ = p.get('rows') if isinstance(p.get('rows'), dict) else None
    if r_:
        add(r_.get('dim'), r_.get('elements') or ([r_['root']] if r_.get('root') else []))
        if r_.get('root') and r_.get('dim'): add(r_['dim'], C.tree_els(prof, r_['dim'], r_['root']))
        for b_ in r_.get('blocks') or []:
            if isinstance(b_, dict) and b_.get('root'): add(r_.get('dim'), C.tree_els(prof, r_.get('dim'), b_['root']))
        n_ = r_.get('nest')
        while isinstance(n_, dict):
            add(n_.get('dim'), n_.get('elements') or (C.tree_els(prof, n_.get('dim'), n_['root']) if n_.get('root') else []))
            n_ = n_.get('nest')
    mb = p.get('members')
    if isinstance(mb, dict): add(mb.get('dim'), mb.get('elements'))
    x = p.get('x')
    if isinstance(x, dict): add(x.get('dim'), x.get('elements'))
    for v in [p] + [v for v in p.get('views') or [] if isinstance(v, dict)]:
        by = v.get('by')
        if isinstance(by, dict): add(by.get('dim'), by.get('elements'))
    wk = p.get('walk')
    if isinstance(wk, dict): add(wk.get('dim') or m.mdim, [wk.get('start'), wk.get('end')] + list(wk.get('steps') or []))
    for f_ in p.get('feed') or []:
        if isinstance(f_, dict) and isinstance(f_.get('at'), dict):
            for d, e in f_['at'].items(): add(d, [e])
    try: ms = [mm for mm, _ in C.panel_measures(m, p)] if 'type' in p else [p.get('measure')]
    except Exception: ms = [p.get('measure')]
    add(m.mdim, [mm for mm in ms if mm])
    pf = p.get('fixed') if isinstance(p.get('fixed'), dict) else {}
    for d in m.dims:   # review 2026-12-07: the version too - a balance rule whose area names Version must still match
        if d == m.tdim or d in out: continue
        if d in pf: add(d, [pf[d]])
        elif d == m.vdim: add(d, m.els.get(d) or [])   # every version: the version and comparison filters, "versions" columns
        elif d in f_by_dim:
            f = f_by_dim[d]
            add(d, C.tree_els(prof, d, f.get('root')) if f.get('root') and ((prof.get('hierarchy') or {}).get(d) or {}).get(f.get('root')) else m.els[d])
        elif d in fixed: add(d, [fixed[d]])
        else: add(d, [(m.c.get('pov') or {}).get(d) or (prof.get('top') or {}).get(d) or (m.els[d][0] if m.els[d] else None)])
    return out


def _hits(recs, sets, m=None):
    """the records whose area a component's element sets meet (every area dimension shares an element). A dimension the
    sets do not hold (none should) counts with EVERY element of it - a component can read any of them."""
    def els_of(d):
        if d in sets: return sets[d]
        return set(str(e) for e in ((m.els.get(d) if m is not None and isinstance(getattr(m, 'els', None), dict) else None) or [])) or None
    return [r for r in recs if all((els_of(d) is None) or (set(els) & els_of(d)) for d, els in r['area'].items())]


def _named(sets, m, recs):
    """the elements read whose NAME says balance / stock (no rule evidence) - outside every recorded area."""
    covered = {(d, e) for r in recs for d, els in r['area'].items() for e in els}
    names = m.prof.get('names') or {}
    out = []
    for d, els in sets.items():
        for e in sorted(els):
            nm = str((names.get(d) or {}).get(e) or e)
            if (d, e) not in covered and (NAME_RX.search(e) or NAME_RX.search(nm)) and len(els) <= 60: out.append((d, e))
    return out


def guard(m, spec, prof, f_by_role, f_by_dim, fixed):
    """every read of a balance element (c["balance"]) at a time element that can be consolidated is a spec ERROR; a
    base-only element there (c["base_only"]) or a Name that says balance / stock without rule evidence a WARN."""
    bal, bo = m.c.get('balance') or [], m.c.get('base_only') or []
    tf = f_by_role.get('time') or {}
    tlabel = tf.get('label') or m.tdim
    cons_filter = not (tf.get('base') is True)
    lv = base_level(m) if m.pat and not m.pat.get('unknown') else 'month'
    fix_f = 'list only %ss in the %s filter ("base": true on the time filter - it opens on %s)' % (
        lv, tlabel, 'the latest month with Actual' if lv == 'month' else 'the last %s of its year, or its "default"' % lv)
    comps = [('KPI %d (%s)' % (i + 1, k.get('title')), dict(k, type='_kpi')) for i, k in enumerate(spec.get('kpis') or []) if isinstance(k, dict)]
    for ri, row in enumerate(spec.get('rows') or []):
        for pi, p in enumerate((row or {}).get('panels') or []):
            if isinstance(p, dict) and p.get('type') not in ('kpi_stack', 'attributes'): comps.append((_what(ri, pi, p), p))
    for what, p in comps:
        if p.get('columns') == 'monthly':   # worker D: every balance read at a BASE month (first / last month of the period) -
            # checked here column by column: a balance member read at the consolidated year would be refused like any other
            try: grs = _groups(m, p, 'chk')
            except Exception: grs = []
            sets = _dim_sets(m, prof, p, f_by_dim, fixed)
            cd_ = (p.get('members') or {}).get('dim')
            for g in grs:
                for e, t in g['cols']:
                    if t[0] != 'cons': continue
                    hit = _hits(bal, dict(sets, **{cd_: {e}}), m)
                    if hit:
                        m.err.append('%s: %s (%s) is a balance (rule %s) - its %s column would read the year element, which Jedox adds '
                                     'up; read it at the first / last month' % (what, e, cd_, hit[0]['pos'], g['id']))
            continue
        if p.get('type') == '_kpi': hows = ['period']
        if p.get('type') == '_kpi': hows = ['period']
        else:
            try: hows = [h for _, h in C.panel_measures(m, p)]
            except Exception: hows = []
        reasons = []
        if p.get('type') == 'table' and p.get('totals'):
            reasons.append(('its "totals" columns read the year', 'drop "totals" (show the months, or a members table at a month)'))
        if p.get('type') == 'table' and (p.get('month_dynarange') or p.get('columns') == 'time'):
            reasons.append(('its time axis opens years%s' % (' and quarters' if (m.pat or {}).get('quarter') else ''),
                            'show the months ("columns": "months") or a members table at a month'))
        if 'total' in hows:
            reasons.append(('the widget\'s comment adds the 12 months up', 'show it in a line or column chart'))
        if 'year_input' in hows:
            reasons.append(('the planning grid types and reads the year total', 'plan it by month only'))
        if cons_filter and any(h in ('period', 'share', 'stack', 'walk') for h in hows):
            reasons.append(('it reads them at the %s the %s filter selects, which can be a year%s' % (m.tdim, tlabel, ' or a quarter' if (m.pat or {}).get('quarter') else ''), fix_f))
        if not reasons: continue
        sets = _dim_sets(m, prof, p, f_by_dim, fixed)
        hit = _hits(bal, sets, m)
        if hit:
            r0 = sorted(hit, key=lambda r: (len(r['area']), r['pos']))[0]
            # the dimension that names the balance: never the version when another one holds it (an area {Version, Transaction Type})
            dname = next((d for d in r0['area'] if d not in (m.vdim, m.tdim)), next(iter(r0['area'])))
            els = ', '.join(sorted({e for r in hit for d, es in r['area'].items() if d == dname for e in es if e in sets.get(d, set())}))
            for why, fix in reasons:
                m.err.append('%s: %s (%s) %s in this model - rule %s returns CONTINUE() on a consolidated %s, so Jedox adds the '
                             'monthly balances up over a quarter / year - and %s; %s'
                             % (what, els, dname, 'are balances' if ',' in els else 'is a balance', r0['pos'], m.tdim, why, fix))
            continue
        hb = _hits(bo, sets, m)
        if hb:
            r0 = hb[0]
            m.warn_spec = getattr(m, 'warn_spec', []) + ['%s: reads %s, calculated by a rule on base %ss only (rule %s) - Jedox adds it up over '
                         'a quarter / year (%s): right for a movement, wrong for a balance or a rate; check it, or %s'
                         % (what, words([r0]), m.tdim, r0['pos'], reasons[0][0], reasons[0][1])]
            continue
        if bal or used(spec):
            nm_ = _named(sets, m, bal + bo)
            if nm_:
                m.warn_spec = getattr(m, 'warn_spec', []) + ['%s: reads %s - the name says balance / stock, but no cube rule marks it (no rule '
                             'evidence): if it is a balance, %s' % (what, ', '.join('%s (%s)' % (e, d) for d, e in nm_[:3]), reasons[0][1])]


# ------------------------------------------------------------------ 4 the MONTHLY balance sheet (worker D, 2026-12-07)
# The reference BS report (import 12-07, "Both, plugin decides"): the time filter selects a YEAR; the columns are
# the year, then Jan .. Dec, EACH a group of the listed members (Opening | Increase | Decrease | Closing), the month Name
# over its group; balances are read at BASE months only (the cube adds them up over a consolidated month): Opening of a
# year / quarter = its first month's Opening, Closing = its last month's Closing, a movement = the year element (the
# cube's own sum) or, for a computed quarter, the sum of its months. A "Monthly View" CheckBox switches to the VERSION
# VIEW (closing balances of fixed versions at the year: Actual <year-1> | Forecast 3+9 <year-1> | Budget <year>).
# Fit (plugin decides): a monthly view is wide by design - the frame SCROLLS SIDEWAYS (Freeze panes: the label column and
# the two header rows frozen, Scroll on the frame; Jedox KB "Freeze panes" - the keys isFrozen / frozenRows / maxHeight /
# maxWidth / scroll as the Bottom-Up Revenue Plan saves them, frozenColumns by the KB's name "Freeze columns" - IMPORT MUST
# PROVE it). "compact": true - the year and four computed QUARTERS (first / last month, sum of three), their months
# behind a "Months" CheckBox (no quarter elements in such a Month dimension: nothing for a native +/- to open).
MONTHLY_REFUSED = ('totals', 'variance', 'measures', 'month_dynarange', 'hide_empty', 'heat', 'collapsed', 'show')
OPEN_RX = re.compile(r'(?i)\b(opening|open|anfang\w*|begin\w*|start\w*|eröffnung\w*)\b')
VV_KEYS = ('label', 'columns', 'member', 'var')
MONTHLY_KEYS = ('compact', 'version_view', 'months_label', 'months_var')
SCROLL_BAR_PX = 16      # the horizontal scrollbar under a frame that scrolls sideways
LAB_CAP = 360           # B1 (user import 2026-12-07): the frozen row column of a monthly grid is at most this wide (it was
                        # ~800 px for the longest BS Account Name); longer Names show shortened with "…"
CODE_MIN, NAME_MIN = 64, 150
FROZEN_MAX_H = 1200     # Jedox KB: Max height of a frame with Freeze panes is at most 1200 px


def monthly_used(spec):
    return any(isinstance(p, dict) and p.get('columns') == 'monthly' for r in spec.get('rows') or [] if isinstance(r, dict)
               for p in r.get('panels') or [])


def member_kind(m, cdim, e):
    """how a member column reads a period that is not one base month: 'first' (an opening balance - the first base month),
    'last' (a closing balance / stock - the last base month) or 'sum' (a movement - the consolidated period, the cube's
    own sum, or the sum of the months of a computed quarter). A balance by the cube rules (c["balance"]) or by its name."""
    names = (m.prof.get('names') or {}).get(cdim) or {}
    nm = str(names.get(e) or e)
    bal = any(cdim in r_.get('area', {}) and e in r_['area'][cdim] for r_ in (m.c.get('balance') or []))
    if bal or NAME_RX.search(str(e)) or NAME_RX.search(nm):
        return 'first' if (OPEN_RX.search(str(e)) or OPEN_RX.search(nm)) else 'last'
    return 'sum'


def monthly_check(m, p, what, f_by_role, f_by_dim, spec):
    """"columns": "monthly" - what it needs (a members list, ONE measure, a row tree, a YEAR time filter with months)
    and what it is not built with. Every refusal says what to do."""
    mb = p.get('members')
    if not isinstance(mb, dict) or not isinstance(mb.get('dim'), str) or not isinstance(mb.get('elements'), list):
        m.err.append('%s: "columns": "monthly" groups the listed members under every month - give "members": {"dim": <a dimension>, '
                     '"elements": [2 to 5 elements]} (e.g. Transaction Type: Opening, Increase, Decrease, Closing)' % what); return
    cd, els = mb['dim'], mb['elements']
    if cd not in m.dims: m.err.append('%s: "members" dimension %s is not in cube %s (%s)' % (what, cd, m.cube, ', '.join(m.dims))); return
    if cd in (m.tdim, m.vdim, m.mdim):
        m.err.append('%s: "members" of a monthly table are members of another dimension than time, version and measure (%s)' % (what, cd)); return
    if not 2 <= len(els) <= 5 or not all(isinstance(e, str) for e in els):
        m.err.append('%s: "members" lists 2 to 5 elements of %s (one group per month)' % (what, cd)); return
    if len(set(els)) != len(els): m.err.append('%s: a member is listed twice' % what)
    ty = (m.prof.get('types') or {}).get(cd) or {}
    for e in els:
        if m.need(cd, e, what) and ty.get(e) == 'string': m.err.append('%s: "%s" is a text element - a monthly table shows numbers' % (what, e))
    if cd in f_by_dim:
        m.err.append('%s: the columns list %s, which the filter %s also selects - drop that filter or the members' % (what, cd, f_by_dim[cd]['var']))
    li = isinstance(p.get('rows'), dict) and p['rows'].get('dim') == m.mdim   # 2026-12-08: line items as rows - each row is its measure
    if li and p.get('measure') is not None:
        m.err.append('%s: the rows are the line items of %s - each row is its own measure; leave out "measure"' % (what, m.mdim))
    elif not li and not isinstance(p.get('measure'), str):
        m.err.append('%s: a monthly table shows ONE measure in every column - give "measure" (e.g. the value type the statement reports)' % what)
    bad = [k for k in MONTHLY_REFUSED if p.get(k) and not (k == 'measures' and p.get('_plan'))]   # a planning grid types its one "measures"
    if bad:
        m.err.append('%s: "columns": "monthly" builds its own columns (the year and its months, the version view behind the CheckBox) - '
                     'drop %s' % (what, ', '.join('"%s"' % k for k in bad)))
    r_ = p.get('rows') if isinstance(p.get('rows'), dict) else None
    if not r_ or not (r_.get('_tree') or r_.get('_blocks')):
        m.err.append('%s: a monthly table needs its rows as a tree - "rows": {"dim", "root", "level"} or stacked "blocks" '
                     '[{"root", "level"}] (e.g. the BS Account tree)' % what); return
    if r_.get('dim') in (cd, m.tdim, m.vdim):
        m.err.append('%s: the rows of a monthly table are members of another dimension than %s, time and version (or the line items of '
                     '%s)' % (what, cd, m.mdim))
    if li and r_.get('_blocks'):
        m.err.append('%s: line items as rows of a monthly table take ONE tree - "rows": {"dim": "%s", "root", "level"}' % (what, m.mdim))
    if r_.get('nest'): m.err.append('%s: a monthly table takes one tree (or stacked blocks) of rows - "nest" is not built with it' % what)
    if 'labels' in p:
        lab = p.get('labels')
        if not isinstance(lab, dict): m.err.append('%s: "labels" gives a column text per member - {"Delta": "Movement"}' % what)
        else:
            for k, t in lab.items():
                if k not in els: m.err.append('%s: "labels" names "%s", which is no listed member' % (what, k))
                elif not isinstance(t, str) or not t.strip() or re.search(r'[\t\n\r]', t):
                    m.err.append('%s: "labels" "%s" is a column text (a non-empty string on one line), not %s' % (what, k, json.dumps(t)))
    tf = f_by_role.get('time')
    if not tf: return
    if tf.get('picker') != 'year' or tf.get('base'):
        m.err.append('%s: "columns": "monthly" shows the 12 months of the YEAR the %s filter selects - give that filter "picker": "year" '
                     '(it lists years only)%s' % (what, tf.get('label') or m.tdim, ' and drop "base"' if tf.get('base') else ''))
    if not m.pat or m.pat.get('unknown') or not m.pat.get('month') or C.T.is_week(m.pat) or C.year_expr(m.pat, '@x') is None \
            or C.T.build_expr(m.pat, 'month', 'Y', 1) is None:
        m.err.append('%s: "columns": "monthly" builds the month keys from the year - the time naming %s has no months built from a '
                     'year (a "columns": "time" table shows a week model)' % (what, C.T.describe(m.pat) if m.pat else 'unknown')); return
    taken = _vars_taken(spec, p)
    vv = p.get('version_view')
    if vv is not None:
        if not isinstance(vv, dict) or not isinstance(vv.get('columns'), list) or not 1 <= len(vv['columns']) <= 4:
            m.err.append('%s: "version_view" is {"label": "Monthly View", "columns": [{"version": "Actual", "year": -1}, ... 1 to 4]} - '
                         'the CheckBox switches the months to these closing balances' % what); return
        extra = [k for k in vv if k not in VV_KEYS]
        if extra: m.err.append('%s: "version_view" knows only %s - not %s' % (what, ', '.join('"%s"' % k for k in VV_KEYS), ', '.join('"%s"' % k for k in extra)))
        for c_ in vv['columns']:
            if not isinstance(c_, dict) or not isinstance(c_.get('version'), str) or not isinstance(c_.get('year', 0), int) \
                    or isinstance(c_.get('year', 0), bool) or not -3 <= c_.get('year', 0) <= 1:
                m.err.append('%s: a "version_view" column is {"version": <a version>, "year": 0 (the selected year) or -1 .. -3 / 1}, not %s'
                             % (what, json.dumps(c_))); continue
            m.need(m.vdim, c_['version'], what)
        if any(isinstance(c_, dict) and isinstance(c_.get('year', 0), int) and c_.get('year', 0) < 0 for c_ in vv['columns']):
            m.next_view_year = True   # the year filter also offers the year after the latest data year (year_roots)
        mem = vv.get('member')
        lasts = [e for e in els if member_kind(m, cd, e) == 'last']
        if mem is not None and mem not in els: m.err.append('%s: "version_view" "member" %s is no listed member' % (what, json.dumps(mem)))
        elif mem is None and not lasts:
            m.err.append('%s: the version view shows the closing balance - none of the members reads as one (%s); give "version_view" '
                         '"member"' % (what, ', '.join(els)))
        t = vv.get('label', 'Monthly View')
        if not isinstance(t, str) or not t.strip() or t.strip().endswith('?') or len(t.strip()) > SHOW_LABEL_MAX or re.search(r'[\t\n\r]', t):
            m.err.append('%s: the CheckBox label "%s" is a short plain label (at most %d characters, never a question) - e.g. "Monthly View"'
                         % (what, t, SHOW_LABEL_MAX))
        v = vv.get('var')
        if v is not None and not (isinstance(v, str) and re.fullmatch(r'[A-Za-z_]\w*', v)):
            m.err.append('%s: "version_view" "var" is a plain variable name (e.g. varMonthly)' % what)
        elif v is not None and v.lower() in taken:
            m.err.append('%s: "version_view" "var" %s is a variable the report already uses (%s) - give one of its own or leave "var" out'
                         % (what, v, taken[v.lower()]))
    if 'compact' in p and p['compact'] is not True and p['compact'] is not False:
        m.err.append('%s: "compact" is true (the year and its four quarters, the months behind a CheckBox) or false' % what)
    if p.get('compact') and vv is not None:
        m.err.append('%s: "compact" and "version_view" each need the card\'s one CheckBox (the months of the quarters / the version '
                     'view) - ASK THE USER which one; the monthly view scrolls sideways without "compact"' % what)
    if p.get('compact'):
        t = p.get('months_label', 'Months')
        if not isinstance(t, str) or not t.strip() or t.strip().endswith('?') or len(t.strip()) > SHOW_LABEL_MAX:
            m.err.append('%s: "months_label" is a short plain label (e.g. "Months")' % what)
        v = p.get('months_var')
        if v is not None and (not (isinstance(v, str) and re.fullmatch(r'[A-Za-z_]\w*', v)) or v.lower() in taken):
            m.err.append('%s: "months_var" is a plain variable name of its own (e.g. varMonths)' % what)


def monthly_var(p, tag):
    vv = p.get('version_view')
    if vv is not None: return vv.get('var') or 'varMonthly_' + tag, True
    if p.get('compact'): return p.get('months_var') or 'varMonths_' + tag, False
    return None, None


def _groups(m, p, tag):
    """the column groups, left to right: [{"id", "head" (formula or text), "cols": [(member, ('one', expr) | ('sum', [exprs]))],
    "ver" (version expression), "hide" (HIDECOLUMN formula or None), "kind": 'year' | 'month' | 'quarter' | 'version'}]."""
    cdim = p['members']['dim']; items = list(p['members']['elements'])
    tf = m.f_by_role['time']; S = '@' + tf['var']
    Y = C.year_expr(m.pat, S)
    yk = C.year_key(m, S)
    vv = '@' + m.f_by_role['version']['var']
    mk = lambda n, y=None: C.T.build_expr(m.pat, 'month', y or Y, n)
    kinds = {e: member_kind(m, cdim, e) for e in items}
    var, monthly_on = monthly_var(p, tag)
    vw = p.get('version_view')
    hide_m = ('=HIDECOLUMN(@%s=FALSE)' % var) if var else None   # the months hide when the CheckBox is unticked
    out = []
    def period(gid, kind, head, months, single=None, hide=None):
        cols = []
        for e in items:
            k = kinds[e]
            if k == 'first': t = ('one', mk(months[0]))
            elif k == 'last': t = ('one', mk(months[-1]))
            elif single: t = ('cons', single)   # a movement at the consolidated year: the cube's own sum (never a balance)
            elif len(months) == 1: t = ('one', mk(months[0]))
            else: t = ('sum', [mk(n) for n in months])
            cols.append((e, t))
        out.append({'id': gid, 'kind': kind, 'head': head, 'cols': cols, 'ver': vv, 'hide': hide})
    if vw:   # the version view (left of the year, hidden while the CheckBox is ticked)
        mem = vw.get('member') or [e for e in items if kinds[e] == 'last'][-1]
        for i, c_ in enumerate(vw['columns']):
            off = int(c_.get('year', 0))
            yo = Y if off == 0 else 'TEXT(VALUE(%s)%+d,"0")' % (Y, off)
            vlit = '"%s"' % c_['version'].replace('"', '""')
            head = C.caption(m, m.vdim, vlit)[1:] + '&" "&' + yo
            out.append({'id': 'v%d' % (i + 1), 'kind': 'version', 'head': '=' + head, 'cols': [(mem, ('one', mk(12, yo)))], 'ver': vlit,
                        'hide': '=HIDECOLUMN(@%s=TRUE)' % var})
    labels = C.month_labels(m)
    period('y', 'year', '=' + yk, list(range(1, 13)), single=yk, hide=hide_m if vw else None)
    if p.get('compact'):
        for q in range(1, 5):
            ms = [3 * q - 2, 3 * q - 1, 3 * q]
            period('q%d' % q, 'quarter', 'Q%d' % q, ms)
            for n in ms: period('m%02d' % n, 'month', labels[n - 1], [n], hide=hide_m)
    else:
        for n in range(1, 13): period('m%02d' % n, 'month', labels[n - 1], [n], hide=hide_m if vw else None)
    return out


def monthly_build(m, p, tag, lbl, ds, fmts, copy, post, bindings, card, sheet, spec, canvas):
    """the monthly balance-sheet table (one sheet of its own): key rows (version, member, up to three month keys), the
    HIDECOLUMN row, the group header (month Name merged over its members), the member header, one DynaRange template row
    per row block; widths per member (its header and largest value); the fit: the card, else the frame scrolls sideways
    with the label column and the header frozen. Returns the layout panel."""
    rows_ = p['rows']; rdim = rows_['dim']; rel = rows_['elements']
    blocks = rows_.get('_blocks') or [{'root': rows_['root'], 'level': int(rows_.get('level', 99)), 'els': rel}]
    cdim = p['members']['dim']; vmeasure = p.get('measure')
    li = rdim == m.mdim   # 2026-12-08: line items as rows - each row reads itself (no measure coordinate), in its own format
    lab = p.get('labels') if isinstance(p.get('labels'), dict) else {}
    names = m.prof.get('names') or {}
    mname = lambda e: lab.get(e) or ((names.get(cdim) or {}).get(e) if C.has_attr(m, cdim, note=False) else None) or e
    groups = _groups(m, p, tag)
    var, monthly_on = monthly_var(p, tag)
    nd = C.detail_count(m, rdim, rel, True, blocks[0]['root'])
    if li:
        fm, un = C.statement_format(C.rows_format(C.table_format(m, e, 'period', 1) for e in rel if not str(e).startswith('~')))
        li_nf = C.li_formats(m, rel, fm, 'period'); fmts.add(fm)
        big = max([C._tw(C._sample(C.mag_max(m, e), fm, C.can_be_negative(m, e))) + 14 for e in rel if not str(e).startswith('~')] or [56])
    else:
        li_nf = None
        fm, un = C.statement_format(C.table_format(m, vmeasure, 'period', nd)); fmts.add(fm)
        big = C._tw(C._sample(C.mag_max(m, vmeasure), fm, C.can_be_negative(m, vmeasure))) + 14
    vnames = (names.get(m.vdim) or {}) if C.has_attr(m, m.vdim, note=False) else {}
    def head_px(g):
        if g['kind'] == 'version':
            v_ = g['ver'].strip('"'); return C._tw('%s 2026' % (vnames.get(v_) or v_)) + 14
        if g['kind'] == 'year': return C._tw('2026') + 14
        return C._tw(str(g['head'])) + 14
    wcol = {}
    for g in groups:
        for e, _ in g['cols']:
            wcol[(g['id'], e)] = max(56, C._tw(mname(e) + ((' · ' + un) if un else '')) + 14, big)
        need_ = head_px(g); have_ = sum(wcol[(g['id'], e)] for e, _ in g['cols'])
        if need_ > have_:
            for e, _ in g['cols']: wcol[(g['id'], e)] += int((need_ - have_) / len(g['cols'])) + 1
    h = (m.prof.get('hierarchy') or {}).get(rdim) or {}
    rnames = (names.get(rdim) or {}) if C.has_attr(m, rdim, note=False) else {}
    blk_of = {e: b_['root'] for b_ in blocks for e in b_['els']}
    def depth(e):
        d_, cur = 0, e
        top_ = blk_of.get(e)
        while cur != top_ and (h.get(cur) or {}).get('parents') and d_ < 12: cur = h[cur]['parents'][0]; d_ += 1
        return d_
    rhead = p.get('row_header') or C.filter_label(rdim)
    lab_need = max([C._tw(rnames.get(e) or e, True) + 12 * depth(e) + 12 for e in rel if not str(e).startswith('~')]
                   + [C._tw(rhead) + 12, C._tw('%s 2026' % max([str(vnames.get(v) or v) for v in (m.f_by_role['version'].get('list') or m.els[m.vdim])] or ['Actual'], key=len)) + 12])
    lab_need = max(lab_need, C.ST_LAB_MIN)
    cap = None   # B1 (2026-12-07): a row column wider than LAB_CAP - the element code column (+/-, indent) and a short Name column
    if lab_need > LAB_CAP and C.has_attr(m, rdim, note=False):
        code_px = max([C._tw(str(e), bool((h.get(e) or {}).get('children'))) + 12 * depth(e) + 12 for e in rel if not str(e).startswith('~')]
                      + [C._tw(rhead, True) + 12, CODE_MIN])
        name_px = max(NAME_MIN, LAB_CAP - code_px)
        def fits(n):
            for e in rel:
                if str(e).startswith('~'): continue
                t = str(rnames.get(e) or e); t = t if len(t) <= n else t[:n - 1].rstrip() + '…'
                if C._tw(t, bool((h.get(e) or {}).get('children'))) + 12 > name_px: return False
            return True
        n = max([len(str(rnames.get(e) or e)) for e in rel] or [1])
        while n > 8 and not fits(n): n -= 1
        cap = {'code': code_px, 'name': name_px, 'chars': n,
               'cut': sorted({str(rnames.get(e) or e) for e in rel if len(str(rnames.get(e) or e)) > n})}
        lab_need = code_px + name_px
        print('  INFO %s: the row column is capped at %d px (the longest %s Name with its indent needs more) - the %s code with +/- '
              '(%d px) and its Name, shortened with "…" after %d characters (%d Name(s), e.g. "%s")' % (
                  _what_p(p), lab_need, rdim, rdim, code_px, n, len(cap['cut']), (cap['cut'] or [''])[0][:60]))
    # the states the user can reach: the monthly view (the months shown, the version view hidden), the version view, and
    # (compact) the quarters without / with their months
    def width(ids): return sum(wcol[(g['id'], e)] for g in groups if g['id'] in ids for e, _ in g['cols'])
    st_month = [g['id'] for g in groups if g['kind'] != 'version']
    st_ver = [g['id'] for g in groups if g['kind'] == 'version']
    st_quart = [g['id'] for g in groups if g['kind'] in ('year', 'quarter')]
    spare_px = C.ST_SPARE_PX
    widest = max(width(st_month), width(st_ver) if st_ver else 0)
    scroll = lab_need + widest + spare_px > card
    if st_ver and lab_need + width(st_ver) + spare_px > card:
        raise C.SpecError('%s: the version view does not fit its card (%d px for %d column(s) plus %d for the row Names, the card has %d) - '
                          'list fewer "version_view" columns or use a wider layout' % (_what_p(p), width(st_ver), len(st_ver), lab_need, card))
    lab_px = lab_need if scroll else card - widest - spare_px
    c0 = C.st_band(ds, m, None)
    K, L_, V0 = c0, c0 + 1, c0 + 2
    NM = None
    if cap: NM, V0 = c0 + 2, c0 + 3   # B1: the short Name column right of the code column
    cols = []   # (column, group, member, time)
    c = V0
    for g in groups:
        for e, t in g['cols']: cols.append((c, g, e, t)); c += 1
    spare = c; KIND = spare + 1
    ds.widths[c0] = max(ds.widths.get(c0, 0), 2)
    ds.widths[L_] = max(ds.widths.get(L_, 0), round((cap['code'] if cap else lab_px) / 7.0, 2))
    if cap: ds.widths[NM] = max(ds.widths.get(NM, 0), round((lab_px - cap['code']) / 7.0, 2))
    RN = KIND + 1 if cap else None   # B1: the hidden cell of the full Name (a bare attribute read inside the DynaRange row)
    pl_ = p.get('_plan')   # 2026-12-07 (opt-in): a planning grid over the monthly members (wss_plan)
    RF = (RN or KIND) + 1 if pl_ else None   # planning (opt-in): the hidden row flag (base row, C:-rule coordinates) in the DynaRange row
    if pl_: ds.hidden_cols.add(RF); ds.widths[RF] = max(ds.widths.get(RF, 0), 4)
    if cap: ds.hidden_cols.add(RN); ds.widths[RN] = max(ds.widths.get(RN, 0), 4)
    for cc, g, e, _ in cols: ds.widths[cc] = max(ds.widths.get(cc, 0), round(wcol[(g['id'], e)] / 7.0, 2))
    ds.widths[spare] = max(ds.widths.get(spare, 0), round(spare_px / 7.0, 2))
    ds.hidden_cols.add(KIND); ds.widths[KIND] = max(ds.widths.get(KIND, 0), 4)
    nrows = len(blocks)
    r0 = ds.block(nrows + 10 + (1 if pl_ else 0))
    kp = r0 if pl_ else None   # planning: the hidden row of each column's open flag (above the key rows)
    kv, km, kt1, kt2, kt3, hc, gr, hr = range(r0 + (1 if pl_ else 0), r0 + 8 + (1 if pl_ else 0))
    if pl_: ds.hidden_rows.add(kp)
    first = hr + 1; last = first + nrows - 1
    ds.hidden_rows.update({kv, km, kt1, kt2, kt3, hc})
    ds.row_ht[gr] = C.ST_HEAD_PT; ds.row_ht[hr] = C.ST_HEAD_PT
    vv = '@' + m.f_by_role['version']['var']
    Y = C.year_expr(m.pat, '@' + m.f_by_role['time']['var'])
    vcap = C.caption(m, m.vdim, vv)[1:] + '&" "&' + Y
    ds.put(L_, gr, ('=IF(@%s,%s,"")' % (var, vcap)) if (var and monthly_on) else '=' + vcap, 'st_grp')   # "Actual 2026" over the label
    ds.put(L_, hr, rhead, 'st_head')
    if cap: ds.put(NM, hr, '', 'st_head'); ds.put(NM, gr, '', 'st_grp')   # B1: the header rule runs on over the Name column
    for cc, g, e, t in cols:
        ds.put(cc, kv, '=' + g['ver'], 'label')
        ds.put(cc, km, e, 'label')
        ks = [t[1]] if t[0] in ('one', 'cons') else t[1]
        for kr_, k_ in zip((kt1, kt2, kt3), ks): ds.put(cc, kr_, '=' + k_, 'label')
        base_ = '="%s"' % str(lab[e]).replace('"', '""') if lab.get(e) else C.caption(m, cdim, '"%s"' % str(e).replace('"', '""'))
        ds.put(cc, hr, base_ + (('&" · %s"' % un) if un else ''), 'st_head_r')
        if g['hide']: ds.put(cc, hc, g['hide'], 'label')
    for g in groups:
        gc = [cc for cc, g_, _, _ in cols if g_ is g]
        ds.put(gc[0], gr, g['head'], 'st_grp')
        if len(gc) > 1: ds.merges.append('%s%d:%s%d' % (C.col(gc[0]), gr, C.col(gc[-1]), gr))
        if g['kind'] == 'version':
            for sc in C.SCEN_BAR:
                ds.cf.append(('%s%d:%s%d' % (C.col(gc[0]), gr, C.col(gc[-1]), gr), 'ISNUMBER(SEARCH("%s",$%s$%d))' % (sc, C.col(gc[0]), kv), 'st_bar_' + sc))
    kinds = {}
    for b_ in blocks: kinds.update(C.row_kinds(m, rdim, b_['els'], b_['root'], False))
    for i, b_ in enumerate(blocks):
        r = first + i
        ds.row_ht[r] = C.ST_ROW_PT
        ds.cells[(L_, r)] = ('', 'st_label')
        el_ref = ('$%s%d' if len(blocks) > 1 else '$%s$%d') % (C.col(L_), r)
        if pl_ and pl_.get('li'):   # 2026-12-08: line items - "open" (every period), "base" (base months only: a rate / C: rule) or ""
            pl_['li']['ref'] = '$%s$%d' % (C.col(K), kv)
            if i == 0: ds.put(K, kv, pl_['li']['expr'], 'label')
            bo_ = C.PG().li_baseonly(m, pl_, el_ref)
            rc_ = C.PG().li_row_conds(m, p, el_ref)   # the row in the selected version (Actual and the closed months: the column flags)
            ds.put(RF, r, '=IF(AND(%s),%s,"")' % (','.join(rc_), ('IF(%s,"base","open")' % bo_) if bo_ else '"open"'), 'label')
            ds.cf.append(('%s%d:%s%d' % (C.col(cols[0][0]), r, C.col(cols[-1][0]), r), '$%s%d=""' % (C.col(RF), r), 'dxf_calc'))   # a read-only row: grey (before the lock rules)
        elif pl_: ds.put(RF, r, C.PG().helper_formula(m, p, C.PG().row_conds(m, p, el_ref)), 'label')   # planning: the row's open flag
        if cap:   # B1: the full Name (hidden) and the Name shown, shortened with "…" past cap["chars"] characters
            ds.put(RN, r, C.caption(m, rdim, el_ref), 'label')
            rn_ = '$%s%d' % (C.col(RN), r)
            ds.put(NM, r, '=IF(LEN(%s)>%d,LEFT(%s,%d)&"…",%s)' % (rn_, cap['chars'], rn_, cap['chars'] - 1, rn_), 'st_label')
        for cc, g, e, t in cols:
            ov = {rdim: el_ref, cdim: '%s$%d' % (C.col(cc), km), m.mdim: '"%s"' % str(vmeasure).replace('"', '""'), m.vdim: '%s$%d' % (C.col(cc), kv)}
            if li: ov[m.mdim] = el_ref   # line items: the row is the measure
            reads = [C.read(m, dict(ov, **{m.tdim: '%s$%d' % (C.col(cc), kr_)})) for kr_ in (kt1, kt2, kt3)[:1 if t[0] in ('one', 'cons') else len(t[1])]]
            # planning: a base month, and (plan at any level, 2026-12-07) a movement's year - it splashes; never for a rate or a
            # measure a C: rule calculates on consolidations (a quarter of the compact view is a sum of months: read-only)
            can_ = pl_ and ((g['kind'] == 'month' and t[0] == 'one') or (pl_['year_ok'] and g['kind'] == 'year' and t[0] == 'cons'
                                                                         and not (pl_.get('measure') and C.c_rule_measure(m, pl_['measure']))))
            if pl_ and not can_ and str(vmeasure).lower() == 'input':   # planning: a read-only column shows the full figure (Adjusted)
                adj_ = next((x for x in m.els[m.mdim] if str(x).lower() == 'adjusted'), None)
                if adj_:
                    ov_ = dict(ov, **{m.mdim: '"%s"' % adj_.replace('"', '""')})
                    reads = [C.read(m, dict(ov_, **{m.tdim: '%s$%d' % (C.col(cc), kr_)})) for kr_ in (kt1, kt2, kt3)[:1 if t[0] in ('one', 'cons') else len(t[1])]]
            if can_:   # planning (opt-in): a bare read of one base month (or a movement's year, which splashes) - open by its flags
                if i == 0:
                    ds.put(cc, kp, C.PG().helper_formula(m, p, C.PG().col_conds(m, p, '%s$%d' % (C.col(cc), kt1), e, g['kind'] == 'year'), flag=True), 'label')
                if pl_.get('li') and g['kind'] == 'month':   # line items: a base month opens on "open" and "base" rows
                    ds.cf.append(('%s%d' % (C.col(cc), r), 'AND(%s$%d="open",OR($%s%d="open",$%s%d="base"))' % (C.col(cc), kp, C.col(RF), r, C.col(RF), r)))
                else: ds.cf.append(('%s%d' % (C.col(cc), r), 'AND(%s$%d="open",$%s%d=%s)' % (C.col(cc), kp, C.col(RF), r, C.PG().open_value(p))))
            ds.put(cc, r, '=' + '+'.join(reads), ('in_tot:' if can_ and g['kind'] == 'year' else 'in:' if can_ else 'st_num:') + fm)   # 12-08: an open year = Input Total
        if li_nf:   # 2026-12-08: each line item in its own number format (a CF number format over the row's value cells)
            for f_, els_ in li_nf:
                fmts.add(f_)
                ds.cf.append(('%s%d:%s%d' % (C.col(cols[0][0]), r, C.col(cols[-1][0]), r), 'OR(%s)' % ','.join('%s="%s"' % (el_ref, str(e_).replace('"', '""')) for e_ in els_), C.li_nf_key(f_)))
        brel = b_['els']; broot = b_['root']
        ks = [k for k in (2, 1) if any(kinds[x] == k for x in brel)]
        kf = '=IF(%s="%s",%d,%s)' % (el_ref, broot.replace('"', '""'), kinds[broot], ''.join(
            'IF(OR(%s),%d,' % (','.join('%s="%s"' % (el_ref, x.replace('"', '""')) for x in brel if kinds[x] == k), k) for k in ks)
            + '0' + ')' * len(ks))
        ds.put(KIND, r, kf, 'label')
    cK = C.col(KIND); lastc = C.col(cols[-1][0])
    for k in C.ST_KINDS:
        ds.cf.append(('%s%d:%s%d' % (C.col(L_), first, lastc, last), '$%s%d=%d' % (cK, first, k), 'st_k%d' % k))
    fr = 'frm_' + tag
    copy('frame', fr, sheet)
    for i, b_ in enumerate(blocks):
        hb = ('dr_%s_b%d' % (tag, i + 1)) if len(blocks) > 1 else 'dr_' + tag
        copy('dynarange', hb, sheet)
        post.append(('dynarange', hb, {'dim': rdim, 'root': (rows_.get('_follow') if len(blocks) == 1 else None) or C.qs(b_['root']), 'root_el': b_['root'],
                                       'alias': C.has_attr(m, rdim) and not cap, 'src': [L_, first + i, RF or RN or KIND, first + i],
                                       'lctn': '=$%s$%d:$%s$%d' % (C.col(L_), first + i, C.col(RF or RN or KIND), first + i), 'level': b_['level'], 'reverse': 0, 'sheet': sheet}))
    rng = '=$%s$%d:$%s$%d' % (C.col(L_), gr, C.col(spare), last + 2)
    shown = sum(C.shown_rows(m, rdim, b_['root'], b_['level']) for b_ in blocks)
    content, spare_rows_px = 56 + 24 * shown, 2 * 20
    nmon = len([g for g in groups if g['kind'] == 'month'])
    bindings.append((tag, 'table (monthly: %d month groups x %d members of %s, %s; %d DynaRange(s) over %s)' % (nmon, len(p['members']['elements']), cdim, vmeasure or 'line items', len(blocks), rdim),
                     '%s!%s' % (sheet, rng[1:])))
    post.append(('frame', fr, rng, sheet))
    ds.st_band_next = max(ds.st_band_next or 22, (RF or RN or KIND) + 2, 22)
    fz = None
    if scroll:   # the monthly view is wide by design: the frame scrolls sideways - label column + header frozen
        # Max height: the fully opened tree (every + clicked), at most the house Max height of a large tree (600, it opens
        # at that height - the framed() rule); a small tree keeps its own height. Both + the horizontal scrollbar
        full_ = 56 + 24 * len([e for e in rel if not str(e).startswith('~')]) + spare_rows_px + SCROLL_BAR_PX
        fz = {'rows': 2, 'cols': 2 if cap else 1, 'scroll': True, 'max_h': min(C.FREEZE_MAX_H, FROZEN_MAX_H, max(full_, content + spare_rows_px + SCROLL_BAR_PX))}
        ncol_ = len([1 for g in groups if g['kind'] != 'version' for _ in g['cols']])
        print('  INFO %s: the monthly view is %s px wide (%d columns + the row Names), the card %s - the frame SCROLLS SIDEWAYS with the '
              'row Names and the two header rows frozen (Freeze panes)%s' % (_what_p(p), '{:,}'.format(lab_need + widest + spare_px), ncol_, '{:,}'.format(card),
              '; the version view (%d columns) fits the card' % len(st_ver) if st_ver else ''))
    else:
        fz = C.freeze_for(m, rdim, blocks[0]['root'], 1, 56, 24, 2) if len(blocks) == 1 else ({'rows': 2, 'max_h': C.FREEZE_MAX_H} if 56 + 24 * len(rel) > C.FREEZE_MAX_H else None)
        print('  INFO %s: the monthly view fits its card (%s px of %s)' % (_what_p(p), '{:,}'.format(lab_px + widest + spare_px), '{:,}'.format(card)))
    if p.get('compact'):
        qw = lab_need + width(st_quart) + spare_px
        print('  INFO %s: compact - the year and its quarters (%s px%s); the "%s" CheckBox opens the months beside each quarter (the '
              'Month dimension has no quarter elements a +/- could open)%s' % (_what_p(p), '{:,}'.format(qw), '' if qw <= card else ', wider than the card - it scrolls too',
              p.get('months_label', 'Months'), ''))
    panel = C.framed(C.table_panel({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'frame', 'sheet': sheet, 'name': fr}, content, spare_rows_px), fz)
    if var:
        nm = 'chk_' + tag
        text = (p['version_view'].get('label') or 'Monthly View') if monthly_on else p.get('months_label', 'Months')
        copy('checkbox', nm, canvas)
        post.append(('bs_checkbox', nm, var, text.strip(), monthly_on))
        panel['checkbox'] = {'name': nm, 'text': text.strip()}
        spec.setdefault('_switch_vars', []).append((var, '=TRUE()' if monthly_on else '=FALSE()'))
    return panel


def _what_p(p):
    return 'table "%s"' % p.get('title')


def mock_monthly(m, p):
    """the mockup's header of a monthly table as it opens: the year group and every shown month group (the version view
    and a compact table's months hidden behind the CheckBox), each member under its group."""
    groups = _groups(m, p, 'mock')
    cdim = p['members']['dim']
    names = m.prof.get('names') or {}
    lab = p.get('labels') if isinstance(p.get('labels'), dict) else {}
    nm = lambda e: str(lab.get(e) or ((names.get(cdim) or {}).get(str(e)) if C.has_attr(m, cdim, note=False) else None) or e)
    y0 = str((m.f_by_role.get('time') or {}).get('default') or '')
    cols = []
    for g in groups:
        if g['kind'] == 'version' or (p.get('compact') and g['kind'] == 'month'): continue
        head = y0 if g['kind'] == 'year' else str(g['head'])
        for e, _ in g['cols']: cols.append([nm(e), None, head])
    out = {'table': True, 'head': str(p.get('row_header') or (p.get('rows') or {}).get('dim') or ''), 'cols': cols}
    vw = p.get('version_view')
    note = 'scrolls sideways in Jedox, the row Names and the header frozen' if len(cols) > 20 else ''
    yn = int(y0[:4]) if y0[:4].isdigit() else None
    if vw:
        note += ('; ' if note else '') + '"%s" unticked: %s' % (vw.get('label') or 'Monthly View', ' | '.join('%s %s' % (c_['version'], (yn + int(c_.get('year', 0))) if yn else 'year %+d' % int(c_.get('year', 0))) for c_ in vw['columns']))
    if p.get('compact'): note += ('; ' if note else '') + '"%s" ticked: the months beside each quarter' % p.get('months_label', 'Months')
    if note: out['note'] = note
    return out
