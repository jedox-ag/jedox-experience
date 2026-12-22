#!/usr/bin/env python3
"""Formula test: run the REPORT'S OWN formulas against the live model, for three selections (2.0.0, fix 1). Read-only.

  python3 -I wss_formula_test.py extract REPORT.wss PROFILE.json WORK/      # static test + WORK/probes.json
  python3 -I wss_formula_test.py check   REPORT.wss PROFILE.json WORK/      # + the saved probe outputs -> WORK/values.json

Why: about 120 #VALUE! cells passed the validator and the checker agent (Strategic_WFP, 2026-11-18): the checker read
the cube directly, never through the report. This script evaluates every PALO.DATA / DATAC / DATAV cell formula,
every KPI card's ViewXML and every formula property the way the report does - @variables from the ComboBox
defaults, cell references, defined names, &, LEFT / RIGHT / TEXT / IF ... - and checks each cube read:

  ERROR  parse error (unbalanced quotes / brackets, a ComboBox target that is no @variable, e.g. =@=Month)
  ERROR  a name the workbook does not define (#NAME?), a read of a cube the model does not have
  ERROR  wrong number of coordinates for the cube (its dimensions + 2) - the #VALUE! of a mis-mapped skeleton
  ERROR  a coordinate that is no element of its dimension ("2026-01" in a Time dimension of "Jan 2026")
  ERROR  a coordinate that is empty because its @variable is never set
  ERROR  a cached #VALUE! / #NAME? / #REF! in the file
  ERROR  (check) the server REPLACED a coordinate (it silently reads another element for a name it does not know)
  ERROR  (check) a KPI card that reads 0 / empty in the default selection
  ERROR  comparison year: a KPI compares with Actual / a forecast of the same year, or another version of another year
         (2026-11-21: Actual and every forecast from the year before, every other version from the same year)
  ERROR  comparison label: a KPI comparison caption without its year ("vs ... Strategic"), or with another year than it reads
  ERROR  version label: a chart series or table header that shows a version without its year
  WARN   reads the script cannot resolve (PALO.ENAME, DynaRange rows ...): counted, tested by element lists only
  WARN   (check) a shown read (KPI, chart source, frame table, widget feed) that is 0 in all three selections

Selections: 1 = the ComboBox defaults; 2 = Version -> the profile's comparison version and the year one back;
3 = every other filter -> another element with data (its first base element), and the Comparison -> a forecast it
offers (so the three selections cover Actual, a same-year version and a forecast). The probes (extract) are the reads of
the SHOWN cells - KPI cards, chart sources, frame tables, widget feeds - grouped into few
reporter_GetCubeDataResponse calls that ask few cells the report does not read (Round C: a group whose cross product holds
many unread cells is split into smaller rectangles with the same POV and axes - group_probes / split_rects). Run them in ONE batch; save each output to
WORK/res/<id>.json, either raw or compact as {"rows": [[names]], "columns": [[names]], "pov": {dim: name},
"values": [[...]]} (names exactly as returned, in the returned order). Then run check: it maps every value by name,
writes WORK/values.json (what each shown cell / KPI shows per selection) for wss_preview.py --values, and prints
FORMULA TEST: PASS | FAIL. Exit 1 on any ERROR.

Probes are always read live: serving probe cells from the model profile (A1) is OFF (review 2026-11-23: a wrong KPI
value passed - one check cell per cube, version and year does not cover a changed measure, check cells could come from
earlier kept outputs, and the 6 h guard reads a file time that a rebuild or a copy resets). The code stays as an
EXPERIMENTAL opt-in that the skill's workflow never uses: only with JX_SERVE_PROFILE=1 in the environment is a
coordinate the model profile READ itself - same cube, measure and version, a year element (by_year) or the time
dimension's top (data), every other dimension at exactly the profile's pov element - served from the profile and left
out of probes.json (WORK/served.json lists it), and only from a profile at most PROFILE_SESSION_H (6) hours older than
the report file; per cube, version and year one served coordinate stays in the probes as a check, and a different
answer there turns the serving off ("probes: profile values OFF", kept in served.json). Without the variable no
served.json is written or read, and probes.json / values.json are exactly those of an all-live run.

Planning DynaRanges (B5, 2026-11-23): a DynaRange writes its elements at run time, so its template row is tested with
its root (a consolidation) AND with a base element of its tree (the first leaf under the root in the profile's
hierarchy), in all three selections - an input that opens on a base row under a consolidated filter (a C: rule
cell) is a write ERROR like any other. One INFO line per planning DynaRange says what was covered ("write rows: ...").

Crossing DynaRanges (2026-12-07, planning across time): a planning DynaRange of rows crossed by a horizontal time
DynaRange is also tested with its base rows at the first and the last base period under the time root (cells open only
where both are base); a time lock attribute read in a hidden =HIDEROW(TRUE()) helper row is probed live, and such a row's
cells are never "shown" cells.

Rule areas (H1, review 2026-11-23): one INFO line per planned cube ("write reach: ...", write_reach) lists the active,
non-STET cube rules whose area covers an open input measure and restricts a dimension the user changes (version, time,
a filter, the DynaRange rows) although no selection reached it - unless the template can never write there (a fixed
dimension at another element, a version the filter does not offer, a B: area pinned to a consolidation, months its own
lock closes, evaluated per year). wss_check_all.py then needs the report-checker for the input cells.
"""
import html, json, math, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wss_inspect as I  # noqa: E402
import wss_layout as L  # noqa: E402
import wss_mcp as M  # noqa: E402
import wss_time as T  # noqa: E402
import wss_checks as CHK  # noqa: E402

ERRV = ('#VALUE!', '#NAME?', '#REF!', '#N/A', '#DIV/0!', '#NULL!', '#NUM!')


class U:
    """an unresolved value (with the reason)."""
    def __init__(self, why): self.why = why
    def __repr__(self): return '<?%s>' % self.why


class XErr(Exception):
    pass


# ------------------------------------------------------------------ tokenizer / parser / evaluator
TOK = re.compile(r'''\s*(?:
   (?P<str>"(?:[^"]|"")*")
  |(?P<num>\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)
  |(?P<ref>(?:(?:'(?:[^']|'')+'|[A-Za-z_][\w.]*)!)?\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?(?![\w(]))
  |(?P<var>@[A-Za-z_]\w*)
  |(?P<name>[A-Za-z_][\w.]*)
  |(?P<op><>|<=|>=|[-+*/^&=<>(),;{}:%])
)''', re.X)


def tokenize(f):
    out, i = [], 0
    f = f.strip()
    if f.startswith('='): f = f[1:]
    while i < len(f):
        if f[i].isspace(): i += 1; continue
        m = TOK.match(f, i)
        if not m or m.end() == i: raise XErr('cannot read "%s"' % f[i:i + 12])
        k = m.lastgroup; out.append((k, m.group(k))); i = m.end()
    return out


class Parser:
    def __init__(self, toks): self.t, self.i = toks, 0
    def peek(self): return self.t[self.i] if self.i < len(self.t) else (None, None)
    def take(self, v=None):
        k, x = self.peek()
        if v is not None and x != v: raise XErr('expected %s, found %s' % (v, x or 'the end'))
        self.i += 1; return k, x
    def parse(self):
        e = self.cmp()
        if self.i != len(self.t): raise XErr('unexpected "%s"' % self.peek()[1])
        return e
    def cmp(self):
        e = self.cat()
        while self.peek()[1] in ('=', '<>', '<', '>', '<=', '>='):
            op = self.take()[1]; e = ('op', op, e, self.cat())
        return e
    def cat(self):
        e = self.add()
        while self.peek()[1] == '&':
            self.take(); e = ('op', '&', e, self.add())
        return e
    def add(self):
        e = self.mul()
        while self.peek()[1] in ('+', '-'):
            op = self.take()[1]; e = ('op', op, e, self.mul())
        return e
    def mul(self):
        e = self.un()
        while self.peek()[1] in ('*', '/'):
            op = self.take()[1]; e = ('op', op, e, self.un())
        return e
    def un(self):
        if self.peek()[1] in ('-', '+'):
            op = self.take()[1]; return ('neg', self.un()) if op == '-' else self.un()
        e = self.pw()
        if self.peek()[1] == '%': self.take(); e = ('op', '/', e, ('num', 100.0))
        return e
    def pw(self):
        e = self.prim()
        while self.peek()[1] == '^':
            self.take(); e = ('op', '^', e, self.prim())
        return e
    def prim(self):
        k, x = self.peek()
        if k is None: raise XErr('formula ends too early')
        if k == 'str': self.take(); return ('str', x[1:-1].replace('""', '"'))
        if k == 'num': self.take(); return ('num', float(x))
        if k == 'ref': self.take(); return ('ref', x)
        if k == 'var': self.take(); return ('var', x[1:])
        if x == '(':
            self.take(); e = self.cmp(); self.take(')'); return e
        if x == '{':
            self.take(); items = []
            while self.peek()[1] != '}':
                items.append(self.cmp())
                if self.peek()[1] in (',', ';'): self.take()
            self.take('}'); return ('arr', items)
        if k == 'name':
            self.take()
            if self.peek()[1] == '(':
                self.take(); args = []
                while self.peek()[1] != ')':
                    if self.peek()[1] in (',', ';'): args.append(('empty',)); self.take(); continue
                    args.append(self.cmp())
                    if self.peek()[1] in (',', ';'):
                        self.take()
                        if self.peek()[1] == ')': args.append(('empty',))
                self.take(')'); return ('fn', x.upper(), args)
            if x.upper() in ('TRUE', 'FALSE'): return ('num', 1.0 if x.upper() == 'TRUE' else 0.0)
            return ('name', x)
        raise XErr('unexpected "%s"' % x)


def _s(v):
    if isinstance(v, float): return ('%d' % v) if v == int(v) else repr(v)
    return '' if v is None else str(v)


def _n(v):
    if v is None or v == '': return 0.0
    if isinstance(v, float): return v
    try: return float(v)
    except (TypeError, ValueError): raise XErr('#VALUE! - "%s" is not a number' % v)


class Book:
    def __init__(self, path, prof):
        self.path, self.prof = path, prof or {}
        self.ib = I.load(path)
        self.lb = L.load_book(path)
        self.cells = {}
        for s in self.ib['sheets']:
            for c in s['cells']: self.cells[(s['name'], c['r'])] = c
        for sn, sh in self.lb['sheets'].items():   # a DynaRange writes its elements at run time: test with the root it starts from
            for _, q in sh.elements:
                if q.get('type') != 'hb': continue
                try: hd = json.loads(q.get('hbdata') or '{}')
                except ValueError: continue
                src, dc, pv = hd.get('src'), hd.get('dcell') or [0, 0], hd.get('_preview_val')
                if src and pv and len(src) == 4:
                    ref = '%s%d' % (L.colname(src[0] + dc[0]), src[1] + dc[1])
                    if not (self.cells.get((sn, ref)) or {}).get('f'):
                        self.cells[(sn, ref)] = {'r': ref, 'f': None, 'v': pv, 't': 's', 's': 0}
        self.names = {}
        for d in self.ib['definedNames']:
            if d['localSheetId'] is None or d['name'] not in self.names: self.names[d['name'].lower()] = d['ref']
        self.sheets = [s['name'] for s in self.ib['sheets']]
        self.db = self.prof.get('database')
        # cube -> dimension list; dimension -> element set (lower)
        self.cdims = {c.lower(): v['dims'] for c, v in (self.prof.get('cubes') or {}).items() if v.get('dims')}
        for c, v in (self.prof.get('cube_dims') or {}).items(): self.cdims[c.lower()] = v
        self.els = {d.lower(): {e.lower() for e in v} for d, v in (self.prof.get('elements') or {}).items()}
        self.elcase = {d.lower(): {e.lower(): e for e in v} for d, v in (self.prof.get('elements') or {}).items()}
        # which element attributes exist ({dim: {attr: True | False}}, read by wss_model_profile.py); unknown = not listed
        self.attr_ex = {d.lower(): {a.lower(): v for a, v in (av or {}).items()} for d, av in (self.prof.get('attr_exists') or {}).items()}

    def _protection(self):
        if hasattr(self, '_unlocked_xf'): return
        st = self.lb['styles']
        cx = re.search(r'<cellXfs[^>]*>(.*?)</cellXfs>', st, re.S)
        xfs = re.findall(r'<xf [^>]*/>|<xf [^>]*>.*?</xf>', cx.group(1) if cx else '', re.S)
        self._unlocked_xf = {i for i, x in enumerate(xfs) if re.search(r'<protection[^>]*locked="(false|0)"', x)}
        dx = re.search(r'<dxfs[^>]*>(.*?)</dxfs>', st, re.S)
        dxfs = re.findall(r'<dxf>.*?</dxf>|<dxf/>', dx.group(1) if dx else '', re.S)
        self._unlock_dxf = {i for i, x in enumerate(dxfs) if re.search(r'<protection[^>]*locked="(false|0)"', x)}
        # 12-07: the static input look - the input style is unlocked and a rule LOCKS the closed cell (locked="true")
        self._lock_dxf = {i for i, x in enumerate(dxfs) if re.search(r'<protection[^>]*locked="(true|1)"', x)}
        self._cf = {}; self._lock_cf = {}
        for sn, sh in self.lb['sheets'].items():
            for m in re.finditer(r'<conditionalFormatting[^>]*sqref="([^"]+)"[^>]*>(.*?)</conditionalFormatting>', sh.xml, re.S):
                anchor = m.group(1).split()[0]   # Excel: a rule's references are relative to its FIRST range
                for r in re.finditer(r'<cfRule[^>]*dxfId="(\d+)"[^>]*>.*?<formula>(.*?)</formula>', m.group(2), re.S):
                    if int(r.group(1)) in self._unlock_dxf:
                        for rng in m.group(1).split():
                            self._cf.setdefault(sn, []).append((rng, html.unescape(r.group(2))))
                    elif int(r.group(1)) in self._lock_dxf:
                        for rng in m.group(1).split():
                            self._lock_cf.setdefault(sn, []).append((rng, html.unescape(r.group(2)), anchor))

    def input_cell(self, sheet, ref, cell):
        """True when the cell CAN take input in some selection - an unlocked style, or inside a conditional format that
        unlocks it (the planning lock). Since 2026-11-23 every cube read is bare (read-only cells are locked), so a bare
        PALO.DATAC no longer marks an input by itself."""
        self._protection()
        if (cell or {}).get('s') in self._unlocked_xf: return True
        m = re.match(r'([A-Z]+)(\d+)$', ref.replace('$', ''))
        if not m: return False
        cc, rr = L.colnum(m.group(1)), int(m.group(2))
        for rng, _ in self._cf.get(sheet, []):
            pr = L.parse_range('=' + rng if ':' in rng else '=%s:%s' % (rng, rng))
            if pr and pr[1] <= cc <= pr[3] and pr[2] <= rr <= pr[4]: return True
        return False

    def open_for_input(self, sheet, ref, cell, env):
        """True when a user can type into the cell in this selection: its style is unlocked, or a conditional format that
        unlocks it is TRUE (the planning lock pattern: CF dxf locked=false when the month is open)."""
        self._protection()
        m = re.match(r'([A-Z]+)(\d+)$', ref); cc, rr = L.colnum(m.group(1)), int(m.group(2))
        if cell.get('s') in self._unlocked_xf:
            # 12-07: an unlocked input style is open unless a lock rule over it is TRUE (unknown = assume open, strict)
            for rng, f, anc in self._lock_cf.get(sheet, []):
                pr = L.parse_range('=' + rng if ':' in rng else '=%s:%s' % (rng, rng))
                pa = L.parse_range('=' + anc if ':' in anc else '=%s:%s' % (anc, anc))
                if not pr or not pa: continue
                _, c1, r1, c2, r2 = pr
                if not (c1 <= cc <= c2 and r1 <= rr <= r2): continue
                v = self.eval_formula('=' + _shift_col(f, cc - pa[1], rr - pa[2]), sheet, env, frozenset(), where='%s!%s(cf)' % (sheet, ref))
                if not isinstance(v, U) and v not in (0, 0.0, '', None, False): return False
            return True
        for rng, f in self._cf.get(sheet, []):
            pr = L.parse_range('=' + rng if ':' in rng else '=%s:%s' % (rng, rng))
            if not pr: continue
            _, c1, r1, c2, r2 = pr
            if not (c1 <= cc <= c2 and r1 <= rr <= r2): continue
            v = self.eval_formula('=' + _shift_col(f, cc - c1, rr - r1), sheet, env, frozenset(), where='%s!%s(cf)' % (sheet, ref))
            if isinstance(v, U) or (v not in (0, 0.0, '', None, False)): return True   # unknown = assume open (strict)
        return False

    def value(self, sheet, ref, env, stack):
        ref = ref.replace('$', '')
        key = (sheet, ref)
        if key in stack: return U('circular')
        if key in env['memo']: return env['memo'][key]
        c = self.cells.get(key)
        if not c: v = U('empty cell')   # filled at run time (DynaRange rows, macros): not a defect by itself
        elif c['f']:
            v = self.eval_formula('=' + c['f'], sheet, env, stack | {key}, where='%s!%s' % key)
        else:
            v = c['v']
            if c.get('t') not in ('s', 'str', 'inlineStr'):   # a text cell "01" stays text (Bottom-Up month suffixes)
                try: v = float(v)
                except (TypeError, ValueError): pass
        env['memo'][key] = v
        return v

    def eval_formula(self, f, sheet, env, stack=frozenset(), where=None):
        try:
            tree = Parser(tokenize(f)).parse()
        except XErr as e:
            env['parse_err'].append((where, str(e), f[:80])); return U('parse')
        try:
            return self.ev(tree, sheet, env, stack, where)
        except XErr as e:
            env['eval_err'].append((where, str(e))); return U('error')
        except RecursionError:
            return U('deep')

    def ref(self, x, sheet):
        if '!' in x:
            sh, r = x.rsplit('!', 1); sh = sh.strip("'").replace("''", "'")
        else:
            sh, r = sheet, x
        return sh, r

    def ev(self, n, sheet, env, stack, where):
        k = n[0]
        if k == 'num': return n[1]
        if k == 'str': return n[1]
        if k == 'empty': return None
        if k == 'arr': return [self.ev(x, sheet, env, stack, where) for x in n[1]]
        if k == 'var':
            v = env['vars'].get(n[1].lower())
            if v is None and n[1].lower() not in env['vars']:
                env['unset'].setdefault(n[1], set()).add(where); return ''
            return v
        if k == 'ref':
            sh, r = self.ref(n[1], sheet)
            if sh not in self.sheets: raise XErr('#REF! - sheet %s is not in the file' % sh)
            if ':' in r: return U('range')
            return self.value(sh, r, env, stack)
        if k == 'name':
            nm = n[1]
            if nm.lower() in self.names:
                tgt = self.names[nm.lower()].lstrip('=')
                if '#REF!' in tgt: raise XErr('#REF! - name %s points to #REF!' % nm)
                m = re.fullmatch(r"('?[^'!]+'?|[^!]+)!\$?([A-Z]{1,3})\$?(\d+)", tgt)
                if m: return self.value(m.group(1).strip("'"), m.group(2) + m.group(3), env, stack)
                if re.fullmatch(r'"(?:[^"]|"")*"|[\d.]+', tgt): return self.eval_formula('=' + tgt, sheet, env, stack, where)
                return U('name range')
            env['noname'].setdefault(nm, set()).add(where); return U('#NAME?')
        if k == 'neg':
            v = self.ev(n[1], sheet, env, stack, where)
            return v if isinstance(v, U) else -_n(v)
        if k == 'op':
            op, a, b = n[1], self.ev(n[2], sheet, env, stack, where), self.ev(n[3], sheet, env, stack, where)
            if isinstance(a, U): return a
            if isinstance(b, U): return b
            if isinstance(a, list) or isinstance(b, list): return U('array')
            if op == '&': return _s(a) + _s(b)
            if op in ('=', '<>', '<', '>', '<=', '>='):
                if isinstance(a, float) and isinstance(b, float): x, y = a, b
                else: x, y = _s(a).lower(), _s(b).lower()
                return float({'=': x == y, '<>': x != y, '<': x < y, '>': x > y, '<=': x <= y, '>=': x >= y}[op])
            x, y = _n(a), _n(b)
            if op == '+': return x + y
            if op == '-': return x - y
            if op == '*': return x * y
            if op == '/': return U('div0') if y == 0 else x / y
            if op == '^': return x ** y
        if k == 'fn':
            return self.fn(n[1], n[2], sheet, env, stack, where)
        return U(k)

    def fn(self, name, args, sheet, env, stack, where):
        ev = lambda i: self.ev(args[i], sheet, env, stack, where) if i < len(args) else None
        nm = name.replace('_XLL.', '')
        if nm in ('PALO.DATA', 'PALO.DATAC', 'PALO.DATAV', 'PALO.DATAX'):
            vals = [ev(i) for i in range(len(args))]
            return self.read(vals, env, where)
        if nm.startswith('PALO.SETDATA'): return U('write')
        if nm == 'PALO.ETYPE' and len(args) >= 3:   # element type from the model profile
            d_, e_ = ev(1), ev(2)
            if not isinstance(d_, U) and not isinstance(e_, U):
                t_ = ((self.prof.get('types') or {}).get(_s(d_)) or {}).get(_s(e_))
                if t_: return t_
            return U('etype')
        if nm.startswith('PALO.'): return U(nm.lower())
        if nm == 'IF':
            c = ev(0)
            if isinstance(c, U): return c
            return ev(1) if _n(c) else (ev(2) if len(args) > 2 else 0.0)
        if nm in ('IFERROR',):
            v = ev(0)
            return ev(1) if isinstance(v, str) and v in ERRV else v
        if nm in ('ISERROR', 'ISERR', 'ISNA'):
            v = ev(0); return U('iserror') if isinstance(v, U) else float(isinstance(v, str) and v in ERRV)
        vals = [ev(i) for i in range(len(args))]
        if any(isinstance(v, U) for v in vals): return next(v for v in vals if isinstance(v, U))
        s = lambda i: _s(vals[i]) if i < len(vals) else ''
        try:
            if nm == 'N': return float(vals[0]) if isinstance(vals[0], (int, float)) and not isinstance(vals[0], bool) else 0.0
            if nm == 'T': return vals[0] if isinstance(vals[0], str) else ''
            if nm == 'LEFT': return s(0)[:int(_n(vals[1])) if len(vals) > 1 else 1]
            if nm == 'RIGHT':
                k = int(_n(vals[1])) if len(vals) > 1 else 1; return s(0)[-k:] if k else ''
            if nm == 'MID': st = int(_n(vals[1])); return s(0)[st - 1:st - 1 + int(_n(vals[2]))]
            if nm == 'LEN': return float(len(s(0)))
            if nm in ('CONCATENATE', 'CONCAT'): return ''.join(_s(v) for v in vals)
            if nm == 'TRIM': return ' '.join(s(0).split())
            if nm == 'UPPER': return s(0).upper()
            if nm == 'LOWER': return s(0).lower()
            if nm == 'PROPER': return s(0).title()
            if nm == 'SUBSTITUTE': return s(0).replace(s(1), s(2))
            if nm == 'VALUE': return _n(vals[0])
            if nm == 'TEXT':
                v, fmt = vals[0], s(1)
                if re.fullmatch(r'0+', fmt): return ('%0' + str(len(fmt)) + 'd') % int(_n(v))
                return _s(v)
            if nm == 'TODAY': return U('today') if env.get('today') is None else env['today']
            if nm == 'YEAR':
                v = vals[0]; return float(env['year']) if v == 'TODAY' or v is None else float(env['year'])
            if nm in ('INT', 'TRUNC'): return float(math.floor(_n(vals[0])) if nm == 'INT' else int(_n(vals[0])))
            if nm == 'ROUND': return round(_n(vals[0]), int(_n(vals[1])) if len(vals) > 1 else 0)
            if nm == 'ABS': return abs(_n(vals[0]))
            if nm in ('SUM', 'MAX', 'MIN'):
                xs = [_n(v) for v in vals if not isinstance(v, list)]
                return float({'SUM': sum, 'MAX': max, 'MIN': min}[nm](xs)) if xs else 0.0
            if nm in ('TRUE', 'FALSE') and not vals: return 1.0 if nm == 'TRUE' else 0.0
            if nm == 'AND': return float(all(_n(v) for v in vals))
            if nm == 'OR': return float(any(_n(v) for v in vals))
            if nm == 'NOT': return float(not _n(vals[0]))
            if nm == 'CHOOSE': return vals[int(_n(vals[0]))]
            if nm == 'EXACT': return float(s(0) == s(1))
            if nm in ('FIND', 'SEARCH'):
                h = s(1) if nm == 'FIND' else s(1).lower(); nd = s(0) if nm == 'FIND' else s(0).lower()
                i = h.find(nd); return float(i + 1) if i >= 0 else '#VALUE!'
            if nm == 'USERLOCALE': return env.get('locale', 'en')
        except (IndexError, ValueError, ZeroDivisionError):
            return U('args')
        return U(nm.lower())

    # ---- one cube read
    def read(self, vals, env, where):
        if len(vals) < 3:
            env['bad'].append((where, 'PALO.DATA with %d argument(s)' % len(vals), None)); return '#VALUE!'
        if any(isinstance(v, U) for v in vals[:2]):
            env['unresolved'].append(where); return U('cube')
        db, cube = _s(vals[0]), _s(vals[1])
        db = db.split('/', 1)[1] if db.lower().startswith('localhost/') else db
        coords = vals[2:]
        rec = {'where': where, 'cube': cube, 'coords': coords}
        if self.db and db and db.lower() != self.db.lower():
            env['bad'].append((where, 'reads database "%s", the model is "%s"' % (db, self.db), None)); return '#VALUE!'
        if cube.startswith('#_'):
            dim = cube[2:]
            if self.els and dim.lower() not in self.els and dim.upper() != dim and dim.lower() not in ('language', 'translations'):
                env['bad'].append((where, 'attribute cube "%s" - %s is no dimension of the model' % (cube, dim), ('cube', cube)))
                return '#VALUE!'
            if len(coords) >= 2 and not isinstance(coords[1], U) and dim.lower() in self.els:
                e = _s(coords[1])
                if e and e.lower() not in self.els[dim.lower()]:
                    env['bad'].append((where, '"%s" is no element of %s (attribute read %s)' % (e, dim, cube), (dim, e)))
                    return '#VALUE!'
            # the attribute itself must exist: a model without a Name attribute (Finance, 2026-11-20) answers every
            # Name caption with #VALUE! - IF(...="") does not catch it, and the report showed #VALUE! labels in Jedox
            if coords and not isinstance(coords[0], U):
                at = _s(coords[0])
                if at and self.attr_ex.get(dim.lower(), {}).get(at.lower()) is False:
                    env['bad'].append((where, 'attribute "%s" does not exist on %s (the model profile read it) - Jedox shows #VALUE!; '
                                       'show the element itself (=<key cell>) or a real attribute' % (at, dim), ('attr', dim, at)))
                    return '#VALUE!'
            av = ((self.prof.get('attr_values') or {}).get(dim) or {}).get(_s(coords[0]) if coords else '')
            # 2026-12-07 (planning across time): a lock attribute read in a planning grid's hidden helper row decides whether a
            # cell is open - an element the profile did not read (it reads the periods, not the weeks) is probed live, never
            # taken as empty (= 0 = open). Only reads from such a row (helper_rows): every other read is unchanged
            hrow_ = bool(getattr(self, 'helper_rows', None)) and bool(re.match(r"(.+)!([A-Z]+)(\d+)", where or '')) and \
                (re.match(r"(.+)!([A-Z]+)(\d+)", where).group(1), int(re.match(r"(.+)!([A-Z]+)(\d+)", where).group(3))) in self.helper_rows
            hrow_ = hrow_ and dim.lower() in {str(d_).lower() for d_ in (self.prof.get('time') or {})}   # the profile reads a TIME attribute at the periods only
            if hrow_ and av is not None and len(coords) >= 2 and not isinstance(coords[1], U) and _s(coords[1]) not in av:
                av = None
            if hrow_ and av is None and len(coords) >= 2 and not any(isinstance(x, U) for x in coords[:2]) and dim.lower() in self.els:
                at_, el_ = _s(coords[0]), _s(coords[1])
                ac_ = {'#_%s_' % dim: at_, dim: self.elcase.get(dim.lower(), {}).get(el_.lower(), el_), '#_LANGUAGE': '~'}
                env.setdefault('attr_reads', []).append({'where': where, 'cube': cube, 'coord': ac_, 'helper': True})
                got = env['probe'](cube, ac_) if env.get('probe') else None
                if got is not None and not isinstance(got, (dict, list)): return got if isinstance(got, str) else str(got)
                return U('attribute')
            if av is not None and len(coords) >= 2 and not isinstance(coords[1], U):   # read by the model profile
                v = av.get(_s(coords[1]))
                return '' if v is None else (str(v) if not isinstance(v, str) else v)
            # Field note (Round A, 12-01): an attribute the model profile never looked at (no attr_exists entry - a Currency, a
            # Description, an attribute a person added) is probed live like a cube cell - only the reads a SHOWN cell makes;
            # its own list, so the write test and the comparison-year checks never see it. One the profile checked on purpose
            # without its values (the time dimension's Name, "exists only") stays as before: a standard build asks nothing more.
            # The shape of the profile's own attribute probes (#_LANGUAGE "~")
            seen_ = _s(coords[0]).lower() in self.attr_ex.get(dim.lower(), {}) if coords and not isinstance(coords[0], U) else True
            if not seen_ and len(coords) >= 2 and not any(isinstance(x, U) for x in coords[:2]) and dim.lower() in self.els:
                at_, el_ = _s(coords[0]), _s(coords[1])
                if at_ and el_:
                    # always the profile's probe shape (#_LANGUAGE "~", whatever language the read passes): one key set per
                    # attribute cube, so reads with and without the language argument group into one probe
                    ac_ = {'#_%s_' % dim: at_, dim: self.elcase.get(dim.lower(), {}).get(el_.lower(), el_), '#_LANGUAGE': '~'}
                    env.setdefault('attr_reads', []).append({'where': where, 'cube': cube, 'coord': ac_})
                    got = env['probe'](cube, ac_) if env.get('probe') else None
                    if got is not None and not isinstance(got, (dict, list)):
                        return got if isinstance(got, str) else str(got)   # as the profile's attr_values (str(v))
            return U('attribute')
        dims = self.cdims.get(cube.lower())
        if dims is None:
            if self.cdims:
                env['bad'].append((where, 'cube "%s" is not in the model profile (does it exist? add it to RAW "cubes")' % cube, ('cube', cube)))
            return U('cube unknown')
        if len(coords) != len(dims):
            env['bad'].append((where, '%d coordinate(s) for cube %s, which has %d dimensions (%s) - #VALUE!'
                               % (len(coords), cube, len(dims), ', '.join(dims)), ('count', cube)))
            return '#VALUE!'
        coord = {}
        for d, v in zip(dims, coords):
            if isinstance(v, U):
                env['unresolved'].append(where); return U('coord')
            e = _s(v)
            if e == '':
                env['bad'].append((where, 'empty coordinate for %s (an @variable that is never set, or an empty cell)' % d, ('empty', d)))
                return '#VALUE!'
            if '\\' in e and where and '/' in where and 'viewxml' in where:   # KPI ViewXML pathMode 2: "Parent\Child" paths
                parts = e.split('\\')
                if d.lower() in self.els and any(x.lower() not in self.els[d.lower()] for x in parts):
                    env['bad'].append((where, '"%s" is no element path of %s - #VALUE!' % (e, d), (d, e))); return '#VALUE!'
                e = parts[-1]
            if d.lower() in self.els and e.lower() not in self.els[d.lower()]:
                env['bad'].append((where, '"%s" is no element of %s - #VALUE!' % (e, d), (d, e)))
                return '#VALUE!'
            coord[d] = self.elcase.get(d.lower(), {}).get(e.lower(), e)
        rec['coord'] = coord
        env['reads'].append(rec)
        got = env['probe'](cube, coord) if env.get('probe') else None
        return got if got is not None else U('cube value')


WRITE_RX = re.compile(r'(?:_xll\.)?PALO\.DATAC?\(.*\)', re.I | re.S)   # a bare cube read: writes when typed into AND unlocked (input_cell)


def _shift_col(formula, dc, dr=0):
    """shift the relative columns / rows of a conditional-format formula (written for the range's first cell)."""
    if not dc and not dr: return formula
    def rep(m):
        cabs, cl, rabs, rw = m.group(1), m.group(2), m.group(3), m.group(4)
        c = cl if cabs else L.colname(L.colnum(cl) + dc)
        r = rw if rabs else str(int(rw) + dr)
        return cabs + c + rabs + r
    return re.sub(r'(?<![A-Za-z_"$])(\$?)([A-Z]{1,3})(\$?)(\d+)(?![\w(])', rep, formula)


def write_checks(book, prof, writes, err, warn, skip=(), keys=None):
    """every open input cell: not on a rule-calculated cell (STET counts as writable), not into the Adjusted / derived
    layer, not splashing into a top consolidation. Returns the number of coordinates checked. keys (a set) collects
    what was found; a finding in skip is not reported again (the base rows of a DynaRange, B5: only what the root row
    did not already show)."""
    import wss_model_profile as P
    if not writes: return 0
    types = prof.get('types') or {}
    els = prof.get('elements') or {}
    vt_dims = {d for d, v in els.items() if {'input', 'adjusted'} <= {e.lower() for e in v}}
    tdims = set((prof.get('time') or {}).keys())
    rules = prof.get('rules') or {}
    found, n = {}, 0
    for (sn, ref), recs in writes.items():
        for label, cube, coord in recs:
            n += 1
            cons = [d for d, e in coord.items() if (types.get(d) or {}).get(e) == 'consolidated']
            base = not cons
            txt_ = any((types.get(d) or {}).get(e) == 'string' for d, e in coord.items())
            rr = P.rule_for(rules.get(cube) or [], coord, base) if rules.get(cube) else None
            if txt_ and not rr and rules.get(cube):   # D26d: a text cell is stored where it is typed - an N: / B: rule on it counts too
                rr = P.rule_for(rules.get(cube) or [], coord, True)
            if rr and not rr.get('stet'):
                found.setdefault(('rule', json.dumps(rr['area'], sort_keys=True)), []).append('%s!%s (%s)' % (sn, ref, label))
            for d in vt_dims & set(coord):
                if coord[d].lower() != 'input':
                    found.setdefault(('vt', d, coord[d]), []).append('%s!%s' % (sn, ref))
            if txt_:
                cons = []   # 3.0.0 (D26d): a text cell (a comment) is stored where it is typed - Jedox never splashes a string
            for d in cons:
                if d in tdims: continue   # a year total splashes into its months: the standard planning input
                big = len(els.get(d) or []) > 1000
                kind = 'top' if big and re.search(r'(?i)^(all|total|alle|gesamt)\b|\btotal$', coord[d]) else 'cons'
                found.setdefault((kind, d, coord[d]), []).append('%s!%s' % (sn, ref))
    for k, places in found.items():
        if keys is not None: keys.add(k)
        if k in skip: continue
        pl = sorted(set(places))
        if k[0] == 'rule':
            area = json.loads(k[1])
            short = ', '.join("%s: %s" % (d or '*', ', '.join(v[:3]) + (' … (%d)' % len(v) if len(v) > 3 else '')) for d, v in area.items())
            err.append('write: %d input cell(s) are calculated by a cube rule [%s] - Jedox refuses the entry (or it is overwritten); lock '
                       'them or input the driver instead, e.g. %s' % (len(pl), short, ', '.join(pl[:3])))
        elif k[0] == 'vt':
            err.append('write: %d input cell(s) write into %s "%s" - inputs go into "Input" (the adjustment layer adds on top), e.g. %s'
                       % (len(pl), k[1], k[2], ', '.join(pl[:3])))
        elif k[0] == 'top':
            err.append('write: %d input cell(s) on the top element %s "%s" of a large dimension - one entry splashes into every '
                       'child (splash guard); input on base elements, e.g. %s' % (len(pl), k[1], k[2], ', '.join(pl[:3])))
        else:
            warn.append('write: %d input cell(s) on the consolidated %s "%s" - an entry splashes into its children (planning at any '
                        'level); fine when meant, e.g. %s' % (len(pl), k[1], k[2], ', '.join(pl[:3])))
    return n


# ------------------------------------------------------------------ B5: the base rows of a planning DynaRange
def _first_base(h, root, types, els):
    """the first base element under root, depth first in the hierarchy's child order ("~" elements skipped): a
    numeric element without children that the dimension lists. None when the tree holds none."""
    seen = set()
    def walk(e):
        if e in seen or str(e).startswith('~'): return None
        seen.add(e)
        kids = (h.get(e) or {}).get('children') or []
        typ = types.get(e) or (h.get(e) or {}).get('type')
        if e != root and not kids and typ == 'numeric' and e in els: return e
        for k in kids:
            r = walk(k)
            if r: return r
        return None
    return walk(root)


BASES_MAX = 25   # a tree with at most this many base rows has every one tested (line items lock row by row)


def _all_bases(h, root, types, els):
    """every base element under root, depth first (as _first_base, "~" skipped)."""
    out, seen = [], set()
    def walk(e):
        if e in seen or str(e).startswith('~'): return
        seen.add(e)
        kids = (h.get(e) or {}).get('children') or []
        typ = types.get(e) or (h.get(e) or {}).get('type')
        if e != root and not kids and typ == 'numeric' and e in els: out.append(e)
        for k in kids: walk(k)
    walk(root)
    return out


def dyn_templates(book, prof):
    """every DynaRange whose template row holds an input cell (a bare read that a style or conditional format can open):
    [{sheet, name, ref (the element cell), range (c1, r1, c2, r2), dim, root, base, why}]. base = the element the write
    test also puts into the element cell; why = the reason it cannot (then only the root row is tested)."""
    out = []
    hier = prof.get('hierarchy') or {}
    for sn, sh in book.lb['sheets'].items():
        for _, q in sh.elements:
            if q.get('type') != 'hb': continue
            try: hd = json.loads(q.get('hbdata') or '{}')
            except ValueError: continue
            src, dc, pv = hd.get('src'), hd.get('dcell') or [0, 0], hd.get('_preview_val')
            if not (isinstance(src, list) and len(src) == 4): continue
            c1, r1, c2, r2 = src
            def inside(ref):
                mm = re.match(r'([A-Z]+)(\d+)$', ref)
                return bool(mm) and c1 <= L.colnum(mm.group(1)) <= c2 and r1 <= int(mm.group(2)) <= r2
            if not any(csn == sn and c.get('f') and inside(ref) and WRITE_RX.fullmatch(c['f'].strip()) and book.input_cell(sn, ref, c)
                       for (csn, ref), c in list(book.cells.items())):
                continue   # a read-only DynaRange (a report table): nothing to write
            t = {'sheet': sn, 'name': hd.get('name') or L.el_name(q) or '?', 'ref': '%s%d' % (L.colname(src[0] + dc[0]), src[1] + dc[1]), 'range': (c1, r1, c2, r2),
                 'dim': None, 'root': pv, 'base': None, 'why': None, 'dir': int(hd.get('dir') or 0)}
            mm = re.search(r'PALO\.SUBSET\(\s*[^,]*,\s*"((?:[^"]|"")+)"', hd.get('ss_func') or '')
            dim = mm.group(1).replace('""', '"') if mm else None
            dim = next((d for d in (prof.get('elements') or {}) if dim and d.lower() == dim.lower()), dim)
            t['dim'] = dim
            types = ((prof.get('types') or {}).get(dim) or {}) if dim else {}
            els = set((prof.get('elements') or {}).get(dim) or []) if dim else set()
            if not pv: t['why'] = 'its root element is not in the file (no preview value in the DynaRange)'
            elif not dim: t['why'] = 'its dimension cannot be read from the DynaRange subset'
            elif dim not in hier: t['why'] = 'no hierarchy of %s in the model profile (raw.json "hierarchy")' % dim
            elif (types.get(pv) or (hier[dim].get(pv) or {}).get('type')) != 'consolidated':
                t['why'] = 'its root "%s" is no consolidation of %s - no consolidated row to test' % (pv, dim)
            else:
                t['base'] = _first_base(hier[dim], pv, types, els)
                if not t['base']: t['why'] = 'no base element under "%s" in the profile hierarchy of %s' % (pv, dim)
                else:   # a small tree (line items as rows, 2026-11-23): EVERY base row - each row locks by itself
                    t['bases'] = _all_bases(hier[dim], pv, types, els)
                    if len(t['bases']) > BASES_MAX: t['bases'] = [t['base']]
            out.append(t)
    cross_templates(out, hier, prof)
    return out


def cross_templates(dyn_t, hier, prof):
    """2026-12-07 (planning across time): a vertical planning DynaRange crossed by a horizontal one on its sheet (the time
    axis) has its cells open only where BOTH elements are base - so its base rows are also tested with base columns: the
    first and the last base element under the horizontal one's root (t["cross"]). A file without crossing planning
    DynaRanges: nothing is added."""
    for t in dyn_t:
        if t['dir'] != 0 or not t['base']: continue
        c1, r1, c2, r2 = t['range']
        for h in dyn_t:
            if h is t or h['dir'] != 1 or h['sheet'] != t['sheet'] or not h['dim'] or h['dim'] not in hier: continue
            hc1, hr1, hc2, hr2 = h['range']
            if not (c1 <= hc1 <= c2 and hr1 <= r1 <= hr2): continue
            types = (prof.get('types') or {}).get(h['dim']) or {}
            bs = _all_bases(hier[h['dim']], h['root'], types, set((prof.get('elements') or {}).get(h['dim']) or [])) if h['root'] else []
            if bs: t['cross'] = {'ref': h['ref'], 'name': h['name'], 'dim': h['dim'], 'bases': list(dict.fromkeys([bs[0], bs[-1]]))}


def base_row_writes(book, t, env, label, out, base=None, extra=None):
    """the template of DynaRange t with its BASE element in the element cell, in one selection (env: its variables, a
    fresh memo): every bare read of the template that is open for input goes into out {(sheet, "E6 [row Prod 1-1]"):
    [(label, cube, coord)]}. Returns the number of open cells. The cell is put back afterwards."""
    sn, key = t['sheet'], (t['sheet'], t['ref'])
    c1, r1, c2, r2 = t['range']
    saved = book.cells.get(key)
    base = base or t['base']
    book.cells[key] = {'r': t['ref'], 'f': None, 'v': base, 't': 's', 's': (saved or {}).get('s', 0)}
    xsaved = {}
    for (xsn, xref), xv in (extra or {}).items():   # 2026-12-07: the crossing DynaRange's element cell (a base column)
        xsaved[(xsn, xref)] = book.cells.get((xsn, xref))
        book.cells[(xsn, xref)] = {'r': xref, 'f': None, 'v': xv, 't': 's', 's': (xsaved[(xsn, xref)] or {}).get('s', 0)}
    tag = base + ('' if not extra else ' x %s' % ', '.join(str(v) for v in extra.values()))
    n = 0
    try:
        tpl = []
        for (csn, ref), c in list(book.cells.items()):
            mm = re.match(r'([A-Z]+)(\d+)$', ref)
            if csn != sn or not mm or not c.get('f') or not WRITE_RX.fullmatch(c['f'].strip()): continue
            if c1 <= L.colnum(mm.group(1)) <= c2 and r1 <= int(mm.group(2)) <= r2: tpl.append(ref)
        for ref in tpl: book.value(sn, ref, env, frozenset())
        for r in env['reads']:
            m = re.match(r"(.+)!([A-Z]+\d+)$", r['where'] or '')
            if not m or not r.get('coord') or m.group(1) != sn or m.group(2) not in tpl: continue
            c_ = book.cells.get((sn, m.group(2)))
            if not book.open_for_input(sn, m.group(2), c_, env): continue
            out.setdefault((sn, '%s [row %s]' % (m.group(2), tag)), []).append((label, r['cube'], r['coord'])); n += 1
    finally:
        if saved is None: book.cells.pop(key, None)
        else: book.cells[key] = saved
        for k_, v_ in xsaved.items():
            if v_ is None: book.cells.pop(k_, None)
            else: book.cells[k_] = v_
    return n


# ------------------------------------------------------------------ H1: rule areas the three selections do not reach
REACH_MAX_EVAL = 150   # extra lock evaluations (selection x version x period) at most; more = the lock is not proven (needed)


def _open_coords(book, dyn_t, env_of):
    """[(cube, coord)] of every input cell OPEN in one selection (env_of(): a fresh env of it): the template's own cells
    and the base row of every planning DynaRange (base_row_writes) - what the write test collects, for one selection."""
    env = env_of()
    for (sn, ref), c in list(book.cells.items()):
        if c.get('f') and WRITE_RX.fullmatch(c['f'].strip()) and book.input_cell(sn, ref, c): book.value(sn, ref, env, frozenset())
    out = []
    for r in env['reads']:
        m = re.match(r"(.+)!([A-Z]+\d+)$", r['where'] or '')
        if not m or not r.get('coord'): continue
        c_ = book.cells.get((m.group(1), m.group(2)))
        if c_ and WRITE_RX.fullmatch((c_['f'] or '').strip()) and book.open_for_input(m.group(1), m.group(2), c_, env):
            out.append((r['cube'], r['coord']))
    bw = {}
    for t in dyn_t:
        for b_ in (t.get('bases') or [t['base']] if t['base'] else []):
            base_row_writes(book, t, env_of(), '', bw, b_)
            for xb in (t.get('cross') or {}).get('bases') or []:   # 2026-12-07: a base column of the crossing time axis
                base_row_writes(book, t, env_of(), '', bw, b_, {(t['sheet'], t['cross']['ref']): xb})
    return out + [(cu, co) for v in bw.values() for _, cu, co in v]


def write_reach(book, prof, cmb, dyn_t, sels, written, mkenv):
    """H1 (review 2026-11-23: a B: rule on Units for Legal Entity 13 and a C: rule on Total Group passed, the selections
    used entities 11 / 12 only): one INFO line per cube the template writes to - which active, non-STET cube rules
    (profile "rules", parsed by wss_model_profile.parse_rules) can calculate an open input cell the three selections never
    reached. A rule counts when its area covers an open input measure (or does not restrict the measure dimension) AND
    restricts a dimension the user changes (the version, the time, a filter, the rows of a planning DynaRange), unless
    the report can never write there: a fixed dimension restricted to elements it never writes, versions the version
    filter does not offer, time elements of a level it never writes, a B: area pinned to consolidated elements, or the
    template's own lock closes every cell of the area (evaluated: the closed months of each version the area names, per
    year - the "Actual Months" rules). In the PASS case an area the selections reached would have failed the write test,
    so every rule counted is one no selection tested. Unknown = counted (the agent decides)."""
    types = prof.get('types') or {}
    allels = prof.get('elements') or {}
    rules_all = prof.get('rules') or {}
    cubes = prof.get('cubes') or {}
    by = {}
    for cube, coord in written: by.setdefault(cube, []).append(coord)
    evals, lines = {}, []
    base_vars = dict(sels[0][1]) if sels else {}   # the defaults: what the time filter shows (a year or a month)
    for cube, coords in by.items():
        rk = next((c for c in rules_all if str(c).lower() == str(cube).lower()), None)
        if rk is None:
            lines.append('write reach: %s: the model profile holds no cube rules of %s (raw.json "rules") - no rule area could be '
                         'checked beyond the three selections' % (cube, cube)); continue
        cc = next((v for c, v in cubes.items() if str(c).lower() == str(cube).lower()), None) or {}
        dims = list(cc.get('dims') or sorted({d for c in coords for d in c}))
        lc = {d.lower(): d for d in dims}
        roles = cc.get('roles') or {}
        md, vd, td = roles.get('measure'), roles.get('version'), roles.get('time')
        inputs = {c.get(md) for c in coords if md and c.get(md) is not None}
        used = {d: {c.get(d) for c in coords if d in c} for d in dims}
        chg = {lc[str(x).lower()] for x in [c_.get('dim') for c_ in cmb] + [t.get('dim') for t in dyn_t] if x and str(x).lower() in lc}
        chg |= {d for d in (vd, td) if d} | {d for d in dims if len(used.get(d) or ()) > 1}
        chg.discard(md)
        vcmb = next((c_ for c_ in cmb if c_.get('var') and vd and str(c_.get('dim') or '').lower() == vd.lower()), None)
        tcmb = next((c_ for c_ in cmb if c_.get('var') and td and str(c_.get('dim') or '').lower() == td.lower()), None)
        offered = [e for e in (vcmb or {}).get('items') or [] if e in (allels.get(vd) or [])] or list(allels.get(vd) or [])
        pat = (prof.get('time') or {}).get(td) if td else None
        pat = pat if pat and not pat.get('unknown') else None
        tkinds = {(T.parse(pat, c.get(td)) or ('?',))[0] for c in coords if td in c} if pat else set()
        tdef = base_vars.get(tcmb['var'].lower()) if tcmb else None
        tdk = (T.parse(pat, _s(tdef)) or ('?',))[0] if pat and tdef is not None and not isinstance(tdef, U) else None

        def tval(t):   # what the time filter is set to, to show time element t (the year of a month in a year picker)
            p_ = T.parse(pat, t) if pat else None
            if not p_ or tdk not in ('year', 'month'): return None
            if tdk == 'year': return T.make(pat, 'year', p_[1]) if p_[1] is not None else None
            return str(t) if p_[0] == 'month' else None

        def locked(V, TA, A):
            """True when the template's lock closes every cell of the area: no open input cell for a version of V and a
            period of TA (every period the time filter offers when the area names none), with the other filters of each
            of the three selections (the base elements of selection 3 open what only base cells open)."""
            if not (vcmb and tcmb and tdk): return False
            tvals = sorted({tval(t) for t in TA}, key=str) if TA is not None else \
                sorted({e for e in allels.get(td) or [] if (T.parse(pat, e) or ('?',))[0] == tdk})
            todo = [(si, v, tv) for si in range(len(sels)) for v in V for tv in tvals]
            if not tvals or None in tvals or len(set(todo) - set(evals)) + len(evals) > REACH_MAX_EVAL: return False
            for k in todo:
                if k not in evals:
                    vars_ = dict(sels[k[0]][1], **{vcmb['var'].lower(): k[1], tcmb['var'].lower(): k[2]})
                    try: evals[k] = _open_coords(book, dyn_t, lambda: mkenv(vars_))
                    except Exception: return False   # the lock could not be evaluated: not proven
                for cu, c in evals[k]:
                    if str(cu).lower() != str(cube).lower() or c.get(vd) != k[1]: continue
                    if TA is not None and c.get(td) not in TA: continue
                    if md in A and c.get(md) not in A[md]: continue
                    return False
            return True

        flagged = []
        for r in rules_all[rk] or []:
            if r.get('stet'): continue
            A, doubt = {}, []
            for d, els in (r.get('area') or {}).items():
                if d in (None, 'null'):   # an element without its dimension: the one dimension of the cube that holds it
                    for e in els:
                        hit = [x for x in dims if str(e).lower() in {str(y).lower() for y in allels.get(x) or []}]
                        if len(hit) == 1:
                            e_ = next(y for y in allels[hit[0]] if str(y).lower() == str(e).lower())
                            A.setdefault(hit[0], []).append(e_)
                        else: doubt.append(e)
                elif str(d).lower() in lc:   # the element names as the dimension spells them (Jedox ignores the case)
                    dd = lc[str(d).lower()]
                    cs_ = {str(y).lower(): y for y in allels.get(dd) or []}
                    A.setdefault(dd, []).extend(cs_.get(str(e).lower(), e) for e in els)
                else: doubt.append('%s: %s' % (d, ', '.join(els[:2])))
            if md and md in A and not (set(A[md]) & inputs) and not any(str(e) in {str(i) for i in inputs} for e in doubt):
                continue                                              # no open input measure in the area
            short = ('%s[%s]' % ({'B': 'B: ', 'C': 'C: '}.get(r.get('kind'), ''), ', '.join(
                '%s: %s' % (d, ', '.join(map(str, es[:3])) + (' … (%d)' % len(es) if len(es) > 3 else '')) for d, es in A.items())
                + (', ?: %s' % ', '.join(map(str, doubt[:2])) if doubt else '')))
            if doubt: flagged.append(short); continue                  # an element of no / several dimensions: not judged
            if not any(d in chg for d in A): continue                 # no filter restricted: the selections' cells judged it
            if any(d not in chg and d != md and not (set(A[d]) & used.get(d, set())) for d in A): continue   # never written there
            if r.get('kind') == 'B' and any(all((types.get(d) or {}).get(e) == 'consolidated' for e in es) for d, es in A.items()):
                continue                                              # a B: area pinned to consolidated elements holds no base cell
            if r.get('kind') == 'C' and set(A) >= set(dims) - {None} and \
                    all(all((types.get(d) or {}).get(e) != 'consolidated' for e in es) for d, es in A.items()):
                continue                                              # a C: area of base elements only holds no consolidated cell
            V = [v for v in offered if v in A[vd]] if vd in A else list(offered)
            if vd and not V: continue                                 # the version filter never offers these versions
            TA = None
            if td in A:
                TA = [t for t in A[td] if not pat or (T.parse(pat, t) or ('?',))[0] in tkinds]
                if not TA: continue                                   # a level of time the template never writes
            if (vd in A or td in A) and locked(V, TA, A): continue     # the template's lock closes every cell of the area
            flagged.append(short)
        n_r = len([r for r in rules_all[rk] or [] if not r.get('stet')])
        if flagged:
            lines.append('write reach: %s: %d rule area(s) on open input cells that the three selections do not reach (another '
                         'filter element, version or year than the write test used): %s' % (cube, len(flagged), '; '.join(flagged)))
        else:
            lines.append('write reach: %s: no rule area beyond the three selections - each of the %d active rule(s) misses the open '
                         'input measures (%s), restricts no filter, is closed by the template\'s lock or lies where it never writes'
                         % (cube, n_r, ', '.join(sorted(map(str, inputs)))))
    return lines


# ------------------------------------------------------------------ report structure
def combos(book):
    out = []
    for sn, sh in book.lb['sheets'].items():
        for _, p in sh.elements:
            if p.get('formel_type') != 'ComboBox': continue
            tr = (p.get('trgt') or '').strip()
            sl = CHK.subset_lists(p.get('dsrc') or '')
            try: d = json.loads(p.get('data') or '{}')
            except ValueError: d = {}
            tv = d.get('tvar') if re.fullmatch(r'\w+', str(d.get('tvar') or '')) else None
            var = tv or (re.fullmatch(r'=@(\w+)', tr).group(1) if re.fullmatch(r'=@(\w+)', tr) else None)
            out.append({'sheet': sn, 'name': L.el_name(p), 'trgt': tr, 'var': var, 'dim': sl[0][0] if sl else None,
                        'default': d.get('selval'), 'items': sl[0][1] if sl else []})
    return out


def macro_vars(book):
    out = {}
    for e in book.ib.get('workbook_elements') or []:
        if e.get('type') == 'macromdl':
            for m in re.finditer(r"define_variable\(\s*'(\w+)'\s*,\s*('[^']*'|\"[^\"]*\"|-?\d+(?:\.\d+)?|[^)]*)\s*\)", e.get('src') or ''):
                v = m.group(2).strip()
                if re.fullmatch(r"'[^']*'|\"[^\"]*\"", v): out.setdefault(m.group(1).lower(), v[1:-1])
                elif re.fullmatch(r'-?\d+(?:\.\d+)?', v): out.setdefault(m.group(1).lower(), v)
                else: out.setdefault(m.group(1).lower(), U('macro value %s' % v))   # set at run time ($InitialPlanningYear)
    return out


def shown_ranges(book):
    """(sheet, c1, r1, c2, r2, kind, name) of every cell range the canvas shows: frames, chart sources, widget feeds."""
    out = []
    for sn, sh in book.lb['sheets'].items():
        for _, p in sh.elements:
            t = p.get('type'); nm = L.el_name(p)
            if t == 'frame' and p.get('lctn'):
                r = L.parse_range(p['lctn'])
                if r: out.append((sn, r[1], r[2], r[3], r[4], 'table', nm))
            if t in ('dchart', 'widget'):
                for key in ('dsrc', 'src_range', 'params'):
                    v = p.get(key) or ''
                    m = re.fullmatch(r"=?(?:'?([^'!]+)'?!)?\$?([A-Z]{1,3})\$?(\d+):\$?([A-Z]{1,3})\$?(\d+)", v.strip())
                    if m:
                        out.append((m.group(1) or sn, L.colnum(m.group(2)), int(m.group(3)), L.colnum(m.group(4)), int(m.group(5)),
                                    'chart' if t == 'dchart' else 'widget', nm)); break
    return out + chart_feeders(book, out)


def chart_feeders(book, shown):
    """2026-12-16: the cells a chart source's own formulas read on the same sheet (followed through formula cells, not
    through cube reads) - the stacked bridge's running total reads the waterfall points, whose cube reads were never
    probed, so the drawing found the bridge empty. One single-cell range per feeder cell; a book whose chart sources hold
    no such references gets nothing more."""
    cells = {}
    for s_ in (getattr(book, 'ib', None) or {}).get('sheets') or []:
        for c_ in s_.get('cells') or []:
            if c_.get('f'): cells[(s_['name'], c_['r'])] = c_['f']
    if not cells: return []
    inside = set(); todo = []
    for sn, c1, r1, c2, r2, kind, nm in shown:
        if kind != 'chart': continue
        for (sh_, ref_), f_ in cells.items():
            if sh_ != sn: continue
            m = re.fullmatch(r'([A-Z]+)(\d+)', ref_)
            if m and c1 <= L.colnum(m.group(1)) <= c2 and r1 <= int(m.group(2)) <= r2:
                inside.add((sh_, ref_)); todo.append((sh_, ref_, nm))
    out, seen = [], set(inside)
    while todo and len(seen) < 4000:
        sh_, ref_, nm = todo.pop()
        f_ = re.sub(r'"(?:[^"]|"")*"', '', cells.get((sh_, ref_)) or '')
        for m in re.finditer(r"(?<![A-Za-z_!.])\$?([A-Z]{1,3})\$?(\d+)(?![\w(:])", f_):
            k_ = (sh_, m.group(1) + m.group(2))
            if k_ in seen or k_ not in cells: continue
            seen.add(k_); todo.append((sh_, k_[1], nm))
            cc, rr = L.colnum(m.group(1)), int(m.group(2))
            out.append((sh_, cc, rr, cc, rr, 'feed', nm))   # probed, never label-checked or drawn
    return out


def kpis(book):
    out = []
    for sn, sh in book.lb['sheets'].items():
        for _, p in sh.elements:
            if p.get('type') != 'kpi': continue
            for key in ('prim_viewxml', 'com1_viewxml', 'com2_viewxml'):
                x = p.get(key)
                if not x: continue
                cube = re.search(r'<cube[^>]*>(.*?)</cube>', x)
                sd, ids = [], []
                for m in re.finditer(r'<subsetDef id="\d+">.*?<dimension id="(\d+)"([^>]*)>(.*?)</dimension>(.*?)</subsetDef>', x, re.S):
                    did, dattr, dim, rest = int(m.group(1)), m.group(2), html.unescape(m.group(3)), m.group(4)
                    ids.append((did, dim))
                    v = re.search(r'<var name="(.*?)"/>', rest); b = re.search(r'<basic>(.*?)</basic>', rest)
                    basic = html.unescape(b.group(1)) if b else ''
                    lit = re.match(r'^"((?:[^"]|"")*)";\d', basic)
                    sd.append((dim, ('var', html.unescape(v.group(1)).lstrip('@').lstrip('$').strip('"')) if v else
                               ('el', lit.group(1).replace('""', '"')) if lit else
                               ('default', '') if not basic and 'default="true"' in dattr else ('expr', basic)))
                out.append({'sheet': sn, 'name': L.el_name(p), 'part': key, 'cube': html.unescape(cube.group(1)) if cube else None, 'dims': sd,
                            'ids': ids})
    return out


def other_setters(book):
    """variables set by a cell HYPERLINK (5th argument "@var") or a Button / element action (dst / setval)."""
    out = set()
    blob = ''.join(c['f'] or '' for s in book.ib['sheets'] for c in s['cells'])
    out |= {m.lower() for m in re.findall(r'HYPERLINK\(.*?,\s*"@(\w+)"\s*\)', blob, re.I)}
    for sn, sh in book.lb['sheets'].items():
        raw = (sh.emb or '').replace('&quot;', '"')
        out |= {m.lower() for m in re.findall(r'"dst"\s*:\s*\[\s*"@(\w+)"', raw)}
        out |= {m.lower() for m in re.findall(r'"t"\s*:\s*"v"\s*,\s*"r"\s*:\s*"(\w+)"', raw)}
    return out


def checkbox_vars(book):
    """{variable: TRUE / FALSE} of every CheckBox element (data.tvar or its =@var target; selval "checked" = TRUE) - the
    variable a CheckBox writes is set (smart grid part B, 2026-12-06: the show CheckBox of a members / measures table)."""
    out = {}
    for sn, sh in book.lb['sheets'].items():
        for _, q in sh.elements:
            if q.get('formel_type') != 'CheckBox': continue
            try: d = json.loads(q.get('data') or '{}')
            except ValueError: d = {}
            tr = re.fullmatch(r'=@(\w+)', (q.get('trgt') or '').strip())
            tv = d.get('tvar') if re.fullmatch(r'\w+', str(d.get('tvar') or '')) else (tr.group(1) if tr else None)
            if tv: out[tv.lower()] = str(d.get('selval') or '').lower() == 'checked'
    return out


def selections(book, cmb, prof):
    """three variable assignments: defaults, version/year moved, the other filters moved."""
    base = dict(macro_vars(book))
    for v_ in other_setters(book): base.setdefault(v_, U('set by a link / button'))
    for v_, on_ in checkbox_vars(book).items(): base.setdefault(v_, on_)   # smart grid part B: a CheckBox sets its variable TRUE / FALSE
    for c in cmb:
        if c['var'] and c['default'] not in (None, ''): base[c['var'].lower()] = _s(c['default']) if not isinstance(c['default'], str) else c['default']
    roles = {}
    for cn, cc in (prof.get('cubes') or {}).items():
        for k, d in cc['roles'].items(): roles.setdefault(d, k)
    defaults = next(iter(prof.get('cubes', {}).values()), {}).get('defaults', {}) if prof.get('cubes') else {}
    # a variable set only at run time (macro define_variable(..., $InitialPlanningYear)) gets the profile default for its
    # meaning, so the reads behind it are still tested; the assumption is printed
    assumed = []
    for k_, v_ in list(base.items()):
        if not isinstance(v_, U): continue
        guess = defaults.get('year') if re.search(r'(?i)(^|var)(month|year|period|time|jahr|monat)$', k_) else \
            defaults.get('version') if re.search(r'(?i)version|scenario', k_) else None
        if guess: base[k_] = guess; assumed.append('@%s=%s' % (k_, guess))
    if assumed: print('NOTE run-time variables taken from the model profile defaults: ' + ', '.join(assumed))
    s2, s3 = dict(base), dict(base)
    tpats = prof.get('time') or {}
    for c in cmb:
        if not c['var'] or c['default'] in (None, ''): continue
        v, d = c['var'].lower(), c['dim']
        role = roles.get(d)
        els = (prof.get('elements') or {}).get(d) or []
        if role == 'version':
            offered = [e for e in (c.get('items') or []) if e in els]   # what the ComboBox offers comes first
            cv = next((e for e in offered if e != base[v]), None) or \
                next((e for e in (defaults.get('comparison'), defaults.get('version')) if e and e != base[v]), None) or \
                next((e for e in els if e != base[v]), None)
            if cv and cv != base[v]: s2[v] = cv; s2.setdefault('__version__', cv)   # the first Version filter = the shown version
        elif role == 'time':
            p = tpats.get(d)
            r = T.parse(p, base[v]) if p and not p.get('unknown') else None
            if r and r[0] in ('year', 'fiscal') and r[1]:
                # another year the report can show: its months exist (a months axis needs them), one back first
                yd = {}
                for cc_ in (prof.get('cubes') or {}).values(): yd.update(cc_.get('years_with_data') or {})
                for dy in (-1, 1, -2, 2):
                    alt = T.make(p, r[0], r[1] + dy)
                    if alt in els and (not p.get('month') or T.make(p, 'month', r[1] + dy, 1) in els):
                        s2.setdefault('__years__', []).append(alt)
                v_alt = s2.get('__years__') or []
                pick = None
                for alt in v_alt:   # prefer a year where the version selection 2 shows holds data
                    if not yd or any(alt in ys for ys in yd.values()): pick = pick or alt
                s2[v] = pick or (v_alt[0] if v_alt else s2[v])
                s2['__time_var__'] = v
            elif re.fullmatch(r'\d{4}', _s(base[v])):
                s2[v] = str(int(_s(base[v])) - 1)
        elif d and els:
            types = (prof.get('types') or {}).get(d) or {}
            ok_ = lambda e: e != base[v] and not e.startswith('~') and not re.search(r'(?i)unassigned|not assigned|n/a|nicht zugeordnet', e)
            alt = next((e for e in els if types.get(e) == 'numeric' and ok_(e)), None) or next((e for e in els if ok_(e)), None)
            if alt: s3[v] = alt
    # selection 3 also moves the COMPARISON to a forecast (2026-11-21): with the default (Actual) and selection 2 (another
    # version, read from the same year) the three selections then cover every branch of the comparison-year rule -
    # Actual and forecasts from the year before, every other version from the same year (wss_time.reads_prior_year)
    vcmb = [c for c in cmb if c['var'] and roles.get(c['dim']) == 'version' and c['default'] not in (None, '')]
    if len(vcmb) > 1:
        cc_, d_ = vcmb[1], vcmb[1]['dim']
        els_ = (prof.get('elements') or {}).get(d_) or []
        vwd = {}
        for cub in (prof.get('cubes') or {}).values():
            for _, vs_ in (cub.get('versions_with_data') or {}).items():
                for v_ in vs_: vwd[v_] = True
        ov_ = prior_override(book)
        fc = next((e for e in (cc_.get('items') or []) if e in els_ and e != base[cc_['var'].lower()] and not T.ACTUAL_VERSION_RX.match(e)
                   and T.reads_prior_year(e, prof, d_, ov_) and (not vwd or e in vwd)), None)
        if fc: s3[cc_['var'].lower()] = fc
    # the version of selection 2 and its year: a year where THAT version holds data, when the profile knows one
    tv, cv = s2.pop('__time_var__', None), s2.pop('__version__', None)
    yrs = s2.pop('__years__', [])
    if tv and cv:
        yd = {}
        for cc_ in (prof.get('cubes') or {}).values(): yd.update(cc_.get('years_with_data') or {})
        good = [y for y in yrs if y in (yd.get(cv) or [])]
        if good: s2[tv] = good[0]
        elif base.get(tv) in (yd.get(cv) or []): s2[tv] = base[tv]
    return [('default', base), ('version+year', s2), ('other filters', s3)]


# ------------------------------------------------------------------ the comparison year (user rule 2026-11-21)
YEAR_RX = re.compile(r'(?<!\d)(?:19|20)\d{2}(?!\d)')


def _year_of(v):
    m = YEAR_RX.search(str(v if v is not None else ''))
    return int(m.group(0)) if m else None


def prior_override(book):
    """the versions the REPORT says it reads from the year before: the compiler writes them into the Parameter cell
    rngCmpPriorList ("Actual|Forecast 9+3|..."), so a spec override ("prior_year", an Actual named "ACT") is judged by the
    same list; None for any other file (the default rule of wss_time.reads_prior_year applies)."""
    ref = book.names.get('rngcmppriorlist')
    m = re.match(r"=?'?([^'!]+)'?!\$?([A-Z]+)\$?(\d+)", ref or '')
    c = book.cells.get((m.group(1), m.group(2) + m.group(3))) if m else None
    if not c: return None
    v = (c.get('f') or c.get('v') or '').strip()
    v = v[1:-1].replace('""', '"') if v.startswith('"') and v.endswith('"') else v
    return [x for x in v.split('|') if x]   # an empty list is the spec's own word: no version reads the year before


def _version_arg(f, vix):
    """the text of the version argument (coordinate index vix) of the first PALO.DATA / DATAC call in formula f."""
    if vix is None: return None
    m = re.search(r'(?i)PALO\.DATAC?\(', f or '')
    if not m: return None
    args, cur, depth, q, i = [], '', 0, False, m.end()
    while i < len(f):
        ch = f[i]
        if q:
            cur += ch
            if ch == '"': q = False
        elif ch == '"': q = True; cur += ch
        elif ch == '(': depth += 1; cur += ch
        elif ch == ')':
            if depth == 0: args.append(cur); break
            depth -= 1; cur += ch
        elif ch == ',' and depth == 0: args.append(cur); cur = ''
        else: cur += ch
        i += 1
    return args[vix + 2].strip() if len(args) > vix + 2 else None


def year_checks(book, prof, cmb, per_sel, kcoord, err):
    """through the report's own formulas, in every selection (the third one moves the comparison to a forecast):
      ERROR comparison year:  a KPI card compares with Actual or a forecast of the SAME year, or with another version
                              (Budget, Target, Strategic ...) of ANOTHER year - Actual and forecasts are read from the
                              year before, every other version from the same year (wss_time.reads_prior_year)
      ERROR comparison label: a KPI comparison caption without its year, or with another year than it reads
      ERROR version label:    a chart series / table header that shows a version without its year ("Strategic" alone)
      ERROR comparison year:  (3.0.0, C18) a widget feed reads the selected comparison version of another year than the
                              rule says - the same rule as the KPI cards, judged on every cube read of the feed range
    A comparison with the same version (Budget vs Budget of the year before) is a prior-year comparison: not judged."""
    roles = {}
    for cc in (prof.get('cubes') or {}).values():
        for k_, d_ in (cc.get('roles') or {}).items(): roles.setdefault(k_, d_)
    vdim, tdim = roles.get('version'), roles.get('time')
    if not vdim or not tdim: return
    vnames = (prof.get('names') or {}).get(vdim) or {}
    vcmb = [c for c in cmb if c['var'] and c['dim'] == vdim]
    tcmb = [c for c in cmb if c['var'] and c['dim'] == tdim]
    ov = prior_override(book)
    rp = lambda v: T.reads_prior_year(v, prof, vdim, ov)
    # only what the Comparison ComboBox OFFERS is judged (a selection may set a version the list does not hold)
    offered = set(vcmb[1].get('items') or []) if len(vcmb) > 1 else set()
    found = {}
    def flag(key, msg, label): found.setdefault((key, msg), []).append(label)
    def caps(v): return [x for x in {str(v), str(vnames.get(v) or '')} if x]
    def rest_after(txt, v):
        for c in sorted(caps(v), key=len, reverse=True):
            if txt == c or txt.startswith(c + ' ') or txt.startswith(c + '\u00a0'): return txt[len(c):]
        return None
    kpi_lbl = [(sn, L.el_name(p), p.get('com1_lbl')) for sn, sh in book.lb['sheets'].items() for _, p in sh.elements
               if p.get('type') == 'kpi' and isinstance(p.get('com1_lbl'), str) and p.get('com1_lbl').startswith('=')]
    shown = shown_ranges(book)
    wranges = [x for x in shown if x[5] == 'widget']
    for si, (label, env) in enumerate(per_sel):
        # 3.0.0 (C18): widget feeds - the cube reads whose VERSION argument is the Comparison filter's variable read the year
        # the rule says (the year before for Actual and forecasts, the same year for every other version). Judged per widget
        # only when all those reads sit in ONE year (a multi-year trend, a rolling 12 months or an extra prior-year series of
        # the comparison is a deliberate design); fiscal-year models are not judged (a month's name is not its fiscal year)
        tpat_w = (prof.get('time') or {}).get(tdim) or {}
        if wranges and len(vcmb) > 1 and tcmb and not any(str(k).startswith('fiscal') and v for k, v in tpat_w.items()):
            ty_w = _year_of(env['vars'].get(tcmb[0]['var'].lower()))
            cvar_w = vcmb[1]['var'].lower()
            vp_w, vc_w = env['vars'].get(vcmb[0]['var'].lower()), env['vars'].get(cvar_w)
            if ty_w is not None and isinstance(vc_w, str) and not isinstance(vc_w, U) and vc_w != vp_w and (not offered or vc_w in offered):
                want_w = ty_w - 1 if rp(vc_w) else ty_w
                wy = {}
                for r_ in env['reads']:
                    mw = re.match(r"(.+)!([A-Z]+)(\d+)$", r_.get('where') or '')
                    if not mw or not r_.get('coord'): continue
                    cw, rw = L.colnum(mw.group(2)), int(mw.group(3))
                    wn = next((x[6] for x in wranges if x[0] == mw.group(1) and x[1] <= cw <= x[3] and x[2] <= rw <= x[4]), None)
                    if wn is None: continue
                    dims_w = book.cdims.get(str(r_.get('cube') or '').lower()) or []
                    vix = next((i_ for i_, d_ in enumerate(dims_w) if str(d_).lower() == vdim.lower()), None)
                    cell_w = book.cells.get((mw.group(1), mw.group(2) + mw.group(3))) or {}
                    va_ = _version_arg(cell_w.get('f') or '', vix)
                    if va_ is None or ('@' + cvar_w) not in va_.lower(): continue   # not driven by the Comparison filter
                    yr_ = _year_of({str(k).lower(): v for k, v in r_['coord'].items()}.get(tdim.lower()))
                    if yr_ is not None: wy.setdefault(wn, {}).setdefault(yr_, r_['where'])
                for wn, ys_ in sorted(wy.items()):
                    if len(ys_) != 1: continue
                    yr_, wh_ = next(iter(ys_.items()))
                    if yr_ != want_w:
                        flag('wy', 'comparison year: widget %s reads %s %d in its feed (e.g. %s) - the rule says %s %d: Actual and forecasts '
                             'are read from the year before, every other version from the same year (rngCmpPeriod)'
                             % (wn, vc_w, yr_, wh_, vc_w, want_w), label)
        want_of = {}
        for (nm, part), co in (kcoord.get(si) or {}).items():
            if part != 'com1_viewxml': continue
            pr = (kcoord.get(si) or {}).get((nm, 'prim_viewxml'))
            if not pr: continue
            vp, vc = pr.get(vdim.lower()), co.get(vdim.lower())
            yp, yc = _year_of(pr.get(tdim.lower())), _year_of(co.get(tdim.lower()))
            if not isinstance(vc, str) or isinstance(vc, U) or yp is None or yc is None or vc == vp: continue
            if offered and vc not in offered: continue
            want = yp - 1 if rp(vc) else yp
            want_of[nm] = (vc, want)
            if yc != want:
                flag('cy', 'comparison year: KPI %s compares with %s %d, the rule says %s %d - Actual and forecasts are read from the '
                     'year before, every other version from the same year (rngCmpPeriod)' % (nm, vc, yc, vc, want), label)
        for sn, nm, f in kpi_lbl:
            if nm not in want_of: continue
            vc, want = want_of[nm]
            try: txt = book.eval_formula(f, sn, env, frozenset(), where='%s/%s.com1_lbl' % (sn, nm))
            except Exception: continue
            if not isinstance(txt, str) or isinstance(txt, U): continue
            rest = rest_after(txt.strip(), vc)
            if rest is None and 'rngkpicmpname' in f.lower():   # Round A item 2: the version's short form (FC 3+9) read through rngKpiCmpName
                try: sh_ = book.eval_formula('=rngKpiCmpName', sn, env, frozenset(), where='%s/%s.com1_lbl' % (sn, nm))
                except Exception: sh_ = None
                if isinstance(sh_, str) and not isinstance(sh_, U) and sh_ and txt.strip().startswith(sh_):
                    # the short form must be THIS version's: every number group of the version kept (3+9, 2026), and no
                    # other offered version reads the same text (a map that gives Forecast 3+9 "FC 6+6" is caught)
                    others_ = {c_ for o_ in (offered or set()) if o_ != vc for c_ in caps(o_)}
                    tg_ = re.fullmatch(r"=?'?([^'!]+)'?!\$?([A-Z]+)\$?(\d+)", book.names.get('rngkpicmpname', '') or '')
                    fx_ = ((book.cells.get((tg_.group(1), tg_.group(2) + tg_.group(3))) or {}).get('f') or '') if tg_ else ''
                    others_ |= {y_.replace('""', '"') for x_, y_ in re.findall(r'@\w+="((?:[^"]|"")*)","((?:[^"]|"")*)"', fx_)
                                if x_.replace('""', '"') != vc}   # the short forms the map gives the other versions
                    nums_ok = all(g_ in sh_ for g_ in re.findall(r'\d+(?:[+./-]\d+)*', str(vc)))
                    if nums_ok and sh_ not in others_:
                        rest = txt.strip()[len(sh_):]
                    else:
                        flag('cl', 'comparison label: KPI %s says "%s" - "%s" is not a short form of %s (rngKpiCmpName)' % (nm, txt.strip(), sh_, vc), label)
                        continue
            if rest is None: continue
            y = _year_of(rest)
            sy_ = re.match('\\s*\u2019(\\d\\d)(?!\\d)', rest) if y is None else None
            if sy_: y = want // 100 * 100 + int(sy_.group(1))   # import 2026-12-07: the % card's short year " ’25" (rngKpiYearTagS)
            if y is None:
                flag('cl', 'comparison label: KPI %s shows "vs ... %s" without its year - the comparison caption always says its year '
                     '(%s %d)' % (nm, txt.strip(), vc, want), label)
            elif y != want:
                flag('cl', 'comparison label: KPI %s says "%s" - the comparison %s should be read and labelled %d' % (nm, txt.strip(), vc, want), label)
        # chart series names and table headers that show a version: always with a year
        ty = _year_of(env['vars'].get(tcmb[0]['var'].lower())) if tcmb else None
        vals = [(i, env['vars'].get(c['var'].lower())) for i, c in enumerate(vcmb)]
        for (sh_, c1, r1, c2, r2, kind, enm) in shown:
            if kind not in ('chart', 'table'): continue
            for (csn, ref), cell in book.cells.items():
                if csn != sh_ or not cell.get('f'): continue
                mm = re.match(r'([A-Z]+)(\d+)$', ref)
                if not mm: continue
                cc_, rr_ = L.colnum(mm.group(1)), int(mm.group(2))
                if not (c1 <= cc_ <= c2 and r1 <= rr_ <= r2): continue
                try: txt = book.value(csn, ref, env, frozenset())
                except Exception: continue
                if not isinstance(txt, str) or isinstance(txt, U) or not txt.strip(): continue
                txt = txt.strip()
                hits = [(i, v) for i, v in vals if isinstance(v, str) and rest_after(txt, v) is not None]
                if len(hits) != 1 or len({v for _, v in vals if isinstance(v, str)}) < len([v for _, v in vals if isinstance(v, str)]): continue
                i, v = hits[0]
                rest = rest_after(txt, v)
                # "Budget Hotel ..." is no version label; "Actual 2026 (Jan–Jun)" is one - the part-year range the compiler adds
                # after the YEAR (B6) is optional text, the year before it is still checked
                if not re.fullmatch(r'\s*(?:(\d{4})(?:\s*\([^()]{1,24}\))?)?\s*(·.*)?', rest or ''): continue
                y = _year_of(rest)
                if y is None:
                    flag('vl', 'version label: %s!%s (%s %s) shows "%s" without its year - every version a chart or table shows '
                         'says its year ("%s %s")' % (csn, ref, kind, enm, txt, v, ty if ty else '2026'), label)
                elif i == 1 and ty is not None and (not offered or v in offered):
                    want = ty - 1 if rp(v) else ty
                    if y != want:
                        flag('vl', 'version label: %s!%s (%s %s) says "%s" - the comparison %s should be read and labelled %d' % (csn, ref, kind, enm, txt, v, want), label)
    # a read-only table whose values follow the Version filter must SAY the version (review 2026-11-21: a months table
    # "Revenue · K | Jan ... Dec" never named it): some text in the frame shows the selected version (and so its year)
    if per_sel and vcmb:
        env0 = per_sel[0][1]; vvar = vcmb[0]['var'].lower(); vval = env0['vars'].get(vvar)
        if isinstance(vval, str):
            for (sh_, c1, r1, c2, r2, kind, enm) in shown:
                if kind != 'table': continue
                inside = [(ref, cell) for (csn, ref), cell in book.cells.items() if csn == sh_ and cell.get('f')
                          and re.match(r'([A-Z]+)(\d+)$', ref) and c1 <= L.colnum(re.match(r'([A-Z]+)', ref).group(1)) <= c2
                          and r1 <= int(re.match(r'[A-Z]+(\d+)', ref).group(1)) <= r2]
                reads = [(ref, cell) for ref, cell in inside if re.search(r'PALO\.DATAC?\(\s*[^,()]+,\s*"(?!#_)', cell['f'])]
                # a planning grid (an input cell among its reads): the filter names it
                if not reads or any(WRITE_RX.fullmatch(c_['f'].strip()) and book.input_cell(sh_, r_, c_) for r_, c_ in reads): continue
                sheet_f = ' '.join((c_.get('f') or '') for (csn, _), c_ in book.cells.items() if csn == sh_).lower()
                if ('@' + vvar) not in sheet_f: continue
                texts = []
                for ref, cell in inside:
                    try: v_ = book.value(sh_, ref, env0, frozenset())
                    except Exception: v_ = None
                    if isinstance(v_, str) and not isinstance(v_, U): texts.append(v_)
                if not any(c_ and c_ in t_ for t_ in texts for c_ in caps(vval)):
                    flag('vt', 'version label: table %s (%s) shows the values of the selected version but never says which - name it with '
                         'its year in the header ("Revenue · %s 2026")' % (enm, sh_, vval), per_sel[0][0])
    for (key, msg), labels in found.items():
        err.append('%s (selection: %s)' % (msg, ', '.join(sorted(set(labels)))))


# ------------------------------------------------------------------ probes
# Round C (2026-12-01, speed): a probe asks the CROSS PRODUCT of its row and column elements, but a report reads only some
# of those cells (every account at the year total, a few rows by month): over the test corpus 55,112 cells were asked for
# 12,044 read - and Claude reads every asked cell and saves it. A group is now split into smaller rectangles when that is
# cheaper: the same POV, the same row and column dimensions, only shorter element lists - so every cell the report reads
# is still asked (each by exactly one probe) and answers exactly as before; a group the split does not make cheaper is
# asked exactly as before (the same probe, the same id).
# the weights, measured on live outputs (tests/p1/finance/ft_res): a value 4-10 bytes, a row / column element 28-40
# bytes, a call's own output 200-500 bytes + its args about 300 + the save
PROBE_CALL_CELLS = 100  # one more reporter call costs about as much as this many value cells
PROBE_HEAD_CELLS = 5    # one row / column element name in an output costs about this many value cells
SPLIT_MAX_START = 100   # (real reports: at most 6) more starting rectangles than this = scattered cells, no report shape: the group is asked as before


def _rect_cost(rsets, cset):
    nr = 1
    for s_ in rsets: nr *= len(s_)
    return nr * len(cset) + PROBE_HEAD_CELLS * (nr * len(rsets) + len(cset)) + PROBE_CALL_CELLS


def split_rects(rows, col, cs):
    """the coordinates cs (read with the row dimensions rows - 1 or 2 - by the column dimension col) as rectangles
    [(row element sets, column element set, coords)], every coordinate in exactly one; None = one rectangle is cheapest."""
    need = {}
    for c in cs: need.setdefault(tuple(c[d] for d in rows), set()).add(c[col])
    need = dict(sorted(need.items()))   # review: the same cells in any read order give the same rectangles
    rsets_, cset_ = [{t[i] for t in need} for i in range(len(rows))], {c[col] for c in cs}
    nall = len(cset_)
    for s_ in rsets_: nall *= len(s_)
    if nall == len(cs): return None   # the cross product holds no cell the report does not read: asked as before
    whole = _rect_cost([{t[i] for t in need} for i in range(len(rows))], {c[col] for c in cs})
    by_cols = {}
    for t, s_ in need.items(): by_cols.setdefault(frozenset(s_), []).append(t)
    by_cols = dict(sorted(by_cols.items(), key=lambda kv: (sorted(kv[0]), kv[1])))
    rects = []   # [row sets, column set, member row tuples]: first the row tuples that read the same columns
    for s_, ts in by_cols.items():
        best = None
        for k in ((None,) if len(rows) == 1 else (None, 0, 1)):   # one product, or one per element of row dimension k
            if k is None: parts = [ts]
            else:
                g = {}
                for t in ts: g.setdefault(t[k], []).append(t)
                parts = list(g.values())
            rs = [([{t[i] for t in p_} for i in range(len(rows))], set(s_), set(p_)) for p_ in parts]
            cost = sum(_rect_cost(r[0], r[1]) for r in rs)
            if best is None or cost < best[0]: best = (cost, rs)
        rects += best[1]
    if len(rects) > SPLIT_MAX_START: return None   # scattered cells (no report shape): asked as before, never slow
    cost = [_rect_cost(r[0], r[1]) for r in rects]
    ids = list(range(len(rects)))   # rectangle ids in list order; a merged pair keeps the first one's place and id
    def unite(a, b):
        m_ = ([x | y for x, y in zip(rects[a][0], rects[b][0])], rects[a][1] | rects[b][1], rects[a][2] | rects[b][2])
        c_ = _rect_cost(m_[0], m_[1])
        return cost[a] + cost[b] - c_, m_, c_
    pair = {frozenset((ids[x], ids[y])): unite(ids[x], ids[y]) for x in range(len(ids)) for y in range(x + 1, len(ids))}
    while len(ids) > 1:   # then unite two rectangles while that is cheaper (the most saving pair first, in list order)
        best = None
        for x in range(len(ids)):
            for y in range(x + 1, len(ids)):
                sv = pair[frozenset((ids[x], ids[y]))][0]
                if sv > 0 and (best is None or sv > best[0]): best = (sv, x, y)
        if not best: break
        _, x, y = best
        a, b = ids[x], ids[y]
        _, m_, c_ = pair[frozenset((a, b))]
        rects[a], cost[a] = m_, c_
        del ids[y]
        for k_ in [k_ for k_ in pair if b in k_ or a in k_]: del pair[k_]
        for o_ in ids:
            if o_ != a: pair[frozenset((a, o_))] = unite(a, o_)
    rects = [rects[i] for i in ids]; cost = [cost[i] for i in ids]
    if len(rects) < 2 or sum(cost) >= whole: return None
    home = {t: k for k, r in enumerate(rects) for t in r[2]}   # each row tuple belongs to exactly one rectangle
    mine = [[] for _ in rects]
    for c in cs: mine[home[tuple(c[d] for d in rows)]].append(c)
    out = [(r[0], r[1], mine[k]) for k, r in enumerate(rects)]
    return sorted(out, key=lambda r: (sorted(r[1]), [sorted(x) for x in r[0]]))


def group_probes(db, reads, prof, time_dims):
    """[(id, args, [coords])]: as few GetCubeDataResponse calls and cells as the distinct coordinates allow (Round C)."""
    out = []
    by_cube = {}
    for cube, coord in reads: by_cube.setdefault(cube, []).append(coord)
    for cube, coords in by_cube.items():
        uniq = {tuple(sorted(c.items())): c for c in coords}.values()
        dims = list(next(iter(uniq)).keys())
        distinct = {d: sorted({c[d] for c in uniq}) for d in dims}
        varying = sorted([d for d in dims if len(distinct[d]) > 1], key=lambda d: -len(distinct[d]))
        col = next((d for d in varying if d in time_dims), varying[0] if varying else None)
        rows = [d for d in varying if d != col][:2]
        sig_dims = [d for d in dims if d not in rows and d != col]
        groups = {}
        for c in uniq: groups.setdefault(tuple(c[d] for d in sig_dims), []).append(c)
        for n_, (sig, cs) in enumerate(sorted(groups.items()), 1):
            pov = [{'dimension': d, 'elements': [e]} for d, e in zip(sig_dims, sig)]
            parts = split_rects(rows, col, cs) if rows and col else None
            if parts:   # Round C: smaller rectangles, the same POV and axes; ids <cube>_<group>p<part> (an unsplit group keeps
                # <cube>_<group>, its id before Round C - no output saved for another read can be taken for it)
                for k_, (rs, cset, cs_) in enumerate(parts, 1):
                    out.append(('%s_%dp%d' % (re.sub(r'\W+', '_', cube), n_, k_),
                                {'database': db, 'cube': cube, 'pov': pov,
                                 'rows': [{'dimension': d, 'elements': sorted(x)} for d, x in zip(rows, rs)],
                                 'columns': [{'dimension': col, 'elements': sorted(cset)}]}, cs_))
                continue
            rr = [{'dimension': d, 'elements': sorted({c[d] for c in cs})} for d in rows] or None
            cc = [{'dimension': col, 'elements': sorted({c[col] for c in cs})}] if col else None
            if not rr and not cc:   # a single cell: put one dimension on each axis
                rr = [{'dimension': dims[0], 'elements': [cs[0][dims[0]]]}]; pov = [p for p in pov if p['dimension'] != dims[0]]
                cc = [{'dimension': dims[1], 'elements': [cs[0][dims[1]]]}]; pov = [p for p in pov if p['dimension'] != dims[1]]
            elif not rr:
                d0 = sig_dims[0]; rr = [{'dimension': d0, 'elements': [sig[0]]}]; pov = [p for p in pov if p['dimension'] != d0]
            elif not cc:
                d0 = sig_dims[0]; cc = [{'dimension': d0, 'elements': [sig[0]]}]; pov = [p for p in pov if p['dimension'] != d0]
            out.append(('%s_%d' % (re.sub(r'\W+', '_', cube), n_),
                        {'database': db, 'cube': cube, 'pov': pov, 'rows': rr, 'columns': cc}, cs))
    return _row_limit(out)


MAX_PROBE_ROWS = 1000   # reporter_GetCubeDataResponse answers at most 1000 rows (its "limit", default 1000) - more are cut


def _row_limit(probes):
    """review 2026-12-02: a probe of more than MAX_PROBE_ROWS rows is split along its first row dimension (ids <id>r<k>) -
    the server would cut the rest and those cells would read as empty."""
    out = []
    for pid, a, cs in probes:
        rr = a.get('rows') or []
        n = 1
        for d in rr: n *= len(d['elements'])
        if n <= MAX_PROBE_ROWS: out.append((pid, a, cs)); continue
        per = max(1, MAX_PROBE_ROWS // max(1, n // len(rr[0]['elements'])))
        els = rr[0]['elements']
        for k_, i_ in enumerate(range(0, len(els), per), 1):
            part = set(els[i_:i_ + per])
            a_ = dict(a, rows=[dict(rr[0], elements=els[i_:i_ + per])] + rr[1:])
            out.append(('%sr%d' % (pid, k_), a_, [c for c in cs if c[rr[0]['dimension']] in part]))
    return out


def _ckey(cube, c):
    return (str(cube).lower(), frozenset((str(k).lower(), str(x).lower()) for k, x in c.items()))


# ------------------------------------------------------------------ A1: coordinates the model profile already read
PROFILE_SESSION_H = 6   # a profile at most this many hours older than the report counts as the same build session


def serve_on():
    """A1 serving is EXPERIMENTAL and OFF by default (review 2026-11-23: a wrong KPI value passed): only with
    JX_SERVE_PROFILE=1 in the environment - never set by the skill's workflow - are probe cells served from the profile."""
    return os.environ.get('JX_SERVE_PROFILE') == '1'


def _mtime(path):
    try: return os.stat(path).st_mtime_ns
    except (OSError, TypeError): return None


def profile_cell(prof, cube, coord):
    """the value the model profile READ at exactly this coordinate (wss_model_profile.py build: its "my" probe = every
    measure x version x YEAR, its "mv" probe = every measure x version at the time dimension's top, every other dimension
    at the cube's pov), or None. Exact only: the same cube, the dimensions of the cube, every other dimension at exactly
    the pov element the profile asked for, a year the probe asked for (or the top it read when it had an "mv" read), a
    value the profile kept (it keeps non-zero values only - an absent one may be 0 or never read, so it is asked live),
    and no element the server replaced in that cube."""
    c = (prof.get('cubes') or {}).get(cube)
    if not isinstance(c, dict) or not c.get('dims') or not isinstance(coord, dict): return None
    if any((s or {}).get('cube') == cube for s in prof.get('substituted') or []): return None
    roles = c.get('roles') or {}
    md, vd, td = roles.get('measure'), roles.get('version'), roles.get('time')
    if not (md and vd and td) or set(coord) != set(c['dims']): return None
    pov = c.get('pov') or {}
    for d in c['dims']:
        if d in (md, vd, td): continue
        if d not in pov or str(coord[d]) != str(pov[d]): return None
    m, v, t = str(coord[md]), str(coord[vd]), str(coord[td])
    if t in [str(y) for y in c.get('years') or []]:
        val = (((c.get('by_year') or {}).get(m) or {}).get(v) or {}).get(t)
    else:
        # the top of time: read by the "mv" probe only when the top is a consolidation that is no year / month (without
        # it the profile's "data" is a SUM of its year reads - never served)
        pat, ttop = (prof.get('time') or {}).get(td), (prof.get('top') or {}).get(td)
        if not pat or pat.get('unknown') or not ttop or t != str(ttop): return None
        if ((prof.get('types') or {}).get(td) or {}).get(ttop) != 'consolidated' or T.parse(pat, ttop): return None
        val = ((c.get('data') or {}).get(m) or {}).get(v)
    if isinstance(val, bool) or not isinstance(val, (int, float)) or val == 0: return None
    return float(val)


def serve_from_profile(probes, prof):
    """(live probes, served [[cube, coord, value]], check [[cube, coord, value]], probes dropped): every probe without the
    coordinates the profile already read, narrowed to the rows / columns its other coordinates need; a probe left without
    any is dropped. Per cube, version and year (or time top) of the served cells ONE stays live - the check that the
    profile still matches the model there (a planning entry changes a version's year, 2026-11-23: Budget 2026 moved
    between the profile and a later build): preferably a cell inside a probe that is read anyway, else one that widens a
    probe that is read anyway, else the probe that holds it is kept for it."""
    split = []
    for p in probes:
        cube = p['args']['cube']
        live, srv = [], []
        for c in p['coords']:
            v = profile_cell(prof, cube, c)
            if v is None: live.append(c)
            else: srv.append((c, v))
        split.append((p, live, srv))
    if not any(srv for _, _, srv in split): return probes, [], [], 0
    def need(cs, args):   # the rows / columns the coordinates cs need, in the asked order
        ask = json.loads(json.dumps(args))
        for blk in (ask.get('rows') or []) + (ask.get('columns') or []):
            d = blk.get('dimension')
            used = {str(c.get(d)) for c in cs}
            blk['elements'] = [e for e in blk.get('elements') or [] if str(e) in used]
        return ask
    def within(c, ask):
        for blk in (ask.get('rows') or []) + (ask.get('columns') or []):
            if str(c.get(blk.get('dimension'))) not in {str(e) for e in blk.get('elements') or []}: return False
        return True
    groups = {}
    for i, (p, _, srv) in enumerate(split):
        cube = p['args']['cube']
        roles = ((prof.get('cubes') or {}).get(cube) or {}).get('roles') or {}
        for c, v in srv: groups.setdefault((cube, str(c.get(roles.get('version'))), str(c.get(roles.get('time')))), []).append((i, c))
    keep = {i: list(live) for i, (_, live, _) in enumerate(split)}   # what each probe reads live (its checks added below)
    chk_ids = set()
    for g in groups.values():
        pick = next(((i, c) for i, c in g if keep[i] and within(c, need(keep[i], split[i][0]['args']))), None) \
            or next(((i, c) for i, c in g if keep[i]), None) or g[0]
        keep[pick[0]].append(pick[1]); chk_ids.add(id(pick[1]))
    out, served, check, dropped = [], [], [], 0
    for i, (p, live, srv) in enumerate(split):
        cube = p['args']['cube']
        for c, v in srv: (check if id(c) in chk_ids else served).append([cube, c, v])
        if not keep[i]: dropped += 1; continue
        if not srv: out.append(p); continue
        kid = {id(c) for c in keep[i]}
        cs = [c for c in p['coords'] if id(c) in kid]   # in the probe's own order
        out.append(dict(p, args=need(cs, p['args']), coords=cs))
    return out, served, check, dropped


def _inside(ask, c):
    """True when coordinate c lies in the rows / columns a (narrowed) probe asks for."""
    lc = {str(k).lower(): str(v).lower() for k, v in c.items()}
    for blk in (ask.get('rows') or []) + (ask.get('columns') or []):
        d = str(blk.get('dimension')).lower()
        if d in lc and lc[d] not in {str(e).lower() for e in blk.get('elements') or []}: return False
    return True


def load_probe_values(work, probes, damaged=None):
    """{(cube, frozenset coord): value} and the substitutions, from WORK/res/<id>.json - plus WORK/prev/<id>.json, the
    values an earlier run of the same report already read (wss_check_all.py keeps them when the report changes):
    {"values": [[coord, value], ...], "ask": narrowed args | absent}. With "ask" only the coordinates inside it come
    from res/<id>.json (the server was asked only for the new rows); without it the probe needs no new read at all."""
    res = M.load_results(os.path.join(work, 'res')) if os.path.isdir(os.path.join(work, 'res')) else {}
    vals, subs, missing = {}, [], []
    for p in probes:
        pf = os.path.join(work, 'prev', '%s.json' % p['id'])
        pv = json.load(open(pf, encoding='utf8')) if os.path.isfile(pf) else None
        cube = p['args']['cube']
        if pv:
            for c, v in pv.get('values') or []: vals[_ckey(cube, c)] = v
        raw = res.get(p['id'])
        if raw is None:
            if not (pv and not pv.get('ask')): missing.append(p['id'])
            continue
        ask = (pv or {}).get('ask') or p['args']
        try: data = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError: data = raw
        why = M.shape_problem(data, ask)
        if why:   # review 2026-12-02: never a value from a damaged output (it would sit on another row) - none of its cells is used
            if damaged is not None: damaged.append((p['id'], why))
            continue
        cells, s, _ = M.cube_response(data, ask)
        subs += [(p['id'], d, e) for d, e in s]
        for c in p['coords']:
            if pv and pv.get('ask') and not _inside(pv['ask'], c): continue
            v = M.lookup(cells, c)
            if isinstance(v, int) and not isinstance(v, bool): v = float(v)   # the server returns whole numbers as integers
            vals[_ckey(cube, c)] = v
    return vals, subs, missing


def _compact_to_full(d, args):
    rd = [r['dimension'] for r in args.get('rows') or []]
    cd = [c['dimension'] for c in args.get('columns') or []]
    pov = d.get('pov') or {x['dimension']: x['elements'][0] for x in args.get('pov') or []}
    if isinstance(pov, list): pov = {x['dimension']: (x.get('element') or {}).get('name') for x in pov}
    return {'rows': {'dimensions': rd, 'elements': [[{'name': n} for n in (r if isinstance(r, list) else [r])] for r in d['rows']]},
            'columns': {'dimensions': cd, 'elements': [[{'name': n} for n in (c if isinstance(c, list) else [c])] for c in d.get('columns') or []]},
            'pov': [{'dimension': k, 'element': {'name': v}} for k, v in pov.items()], 'values': d.get('values') or []}


# ------------------------------------------------------------------ run
def run(mode, report, prof_path, work):
    prof = json.load(open(prof_path, encoding='utf8')) if prof_path and os.path.isfile(prof_path) else {}
    os.makedirs(work, exist_ok=True)
    book = Book(report, prof)
    err, warn, info = [], [], []
    cmb = combos(book)
    for c in cmb:   # a ComboBox target must be one @variable (or a cell / defined name)
        t = c['trgt']
        if t and not re.fullmatch(r'=@\w+|=\$?[A-Z]{1,3}\$?\d+|=[A-Za-z_][\w.]*|=\'?[^\'!]+\'?!\$?[A-Z]{1,3}\$?\d+', t):
            err.append('parse: ComboBox %s writes to "%s" - not a variable; Jedox shows "\'%s\' parsing failed". Target =@<var>'
                       % (c['name'], t, t))
        elif t and re.fullmatch(r'=[A-Za-z_][\w.]*', t) and not t.startswith('=@'):
            err.append('parse: ComboBox %s writes to the named range %s, not an @variable - the filter changes nothing that '
                       'reads a variable (skeleton defect; Jedox may show "\'=@=%s\' parsing failed"); target =@<var>' % (c['name'], t[1:], t[1:]))
    for s in book.ib['sheets']:
        for c in s['cells']:
            if c['f'] and isinstance(c['v'], str) and c['v'].strip() in ERRV:
                err.append('cached %s in %s!%s (the file was saved with an error value)' % (c['v'].strip(), s['name'], c['r']))
    shown = shown_ranges(book)
    # 2026-12-07: a row that holds =HIDEROW(TRUE()) is hidden by Jedox (a planning grid's helper row inside a DynaRange) - its
    # cells are never shown (a book without such a row: nothing changes)
    hide_rows = {(s_['name'], int(re.match(r'[A-Z]+(\d+)', c_['r']).group(1))) for s_ in book.ib['sheets'] for c_ in s_['cells']
                 if c_.get('f') and re.fullmatch(r'\s*HIDEROW\(\s*TRUE\(\s*\)\s*\)\s*', c_['f'])}
    book.helper_rows = hide_rows
    def is_shown(sheet, ref):
        m = re.match(r'([A-Z]+)(\d+)', ref); cc, rr = L.colnum(m.group(1)), int(m.group(2))
        if hide_rows and (sheet, rr) in hide_rows: return None
        for sn, c1, r1, c2, r2, kind, nm in shown:
            if sn == sheet and c1 <= cc <= c2 and r1 <= rr <= r2: return kind, nm
        return None
    shown_sheets = {x[0] for x in shown}   # their non-cube formulas (captions, keys, headers) are evaluated for the renderer
    probes_path = os.path.join(work, 'probes.json')
    pv, subs, missing = ({}, [], [])
    if mode == 'check':
        probes = json.load(open(probes_path, encoding='utf8')) if os.path.isfile(probes_path) else []
        damaged = []
        pv, subs, missing = load_probe_values(work, probes, damaged)
        for m in missing: err.append('check: no saved output for probe %s (WORK/res/%s.json)' % (m, m))
        for pid, why in damaged:
            err.append('check: the saved output of probe %s is damaged (%s) - it was cut or mistyped when it was saved and its values '
                       'would sit on other rows; none is used: run that probe again and save its output unchanged (WORK/res/%s.json)' % (pid, why, pid))
        by_el = {}   # Round C review: one line per replaced element, whatever number of probes asked for it
        for pid, d, e in subs: by_el.setdefault((str(d), str(e)), []).append(pid)
        for (d, e), pids in by_el.items():
            err.append('check: the server REPLACED %s "%s" in probe %s - no such element; the report reads something else there'
                       % (d, e, ', '.join(pids[:3]) + (' (+%d more)' % (len(pids) - 3) if len(pids) > 3 else '')))
        # the CUBE answers with an error (#VALUE!, #N/A ...) for a data cell: the model is broken there, not the report
        # (2026-11-23: a new P&L account made EBIT and its parents show #VALUE! - it looked like a report defect)
        cube_err = {}
        strs_ = {(str(d_).lower(), str(e_).lower()) for d_, v_ in (prof.get('types') or {}).items() for e_, t_ in (v_ or {}).items() if t_ == 'string'}
        for (cube_, ck), v in pv.items():
            if str(cube_).startswith('#_'): continue                       # attribute cubes hold text by design
            if strs_ and any((str(d_).lower(), str(e_).lower()) in strs_ for d_, e_ in ck): continue   # D26d: a typed note ("price error fixed") is text by design
            if isinstance(v, dict) or (isinstance(v, str) and re.match(r'\s*#(VALUE|N/?A|REF|DIV/0|NAME|NUM|NULL|ERR)', v, re.I)) \
                    or (isinstance(v, str) and re.search(r'(?i)\berror\b', v)):
                cube_err.setdefault((cube_, str(v)[:40]), []).append(', '.join('%s=%s' % kv for kv in sorted(ck)))
        for (cube_, v), where in cube_err.items():
            err.append('model: the cube %s itself returns %s for %d data cell(s), e.g. %s - the report formulas are right; the '
                       'database answers with an error there (a rule that fails, a new or wrongly typed element, a missing '
                       'attribute). Fix the model (a model change (not part of Jedox Experience)), then check again'
                       % (cube_, v, len(where), where[0][:160]))
    # A1: what extract served from the model profile (WORK/served.json) - the values always from the CURRENT profile, and
    # only while its check cells (read live) still answer what the profile read
    srv = {}
    served_path = os.path.join(work, 'served.json')
    if mode == 'check' and serve_on() and os.path.isfile(served_path):   # OFF by default: every probe cell read live
        try: sj = json.load(open(served_path, encoding='utf8'))
        except ValueError: sj = {}
        sj = sj if isinstance(sj, dict) else {}
        gone = 0
        for cube_, c_, _ in sj.get('served') or []:
            v_ = profile_cell(prof, cube_, c_)
            if v_ is None: gone += 1
            else: srv[_ckey(cube_, c_)] = v_
        diff = []
        for cube_, c_, _ in sj.get('check') or []:
            k_ = _ckey(cube_, c_)
            if k_ not in pv: continue   # its probe has no saved output: reported above
            lv_, want_ = pv.get(k_), profile_cell(prof, cube_, c_)
            if want_ is None or isinstance(lv_, bool) or not isinstance(lv_, (int, float)) or \
                    not math.isclose(float(lv_), want_, rel_tol=1e-9, abs_tol=1e-9):
                diff.append((cube_, c_, lv_, want_))
        if gone or diff:
            # never a value the live model might not return: nothing is served, and the next extract in this WORK reads every
            # cell live (until the profile is read again) - wss_check_all.py asks for them at once (exit 4)
            if diff:
                cube_, c_, lv_, want_ = diff[0]
                why_ = ('%s %s: the server returns %s, the model profile read %s - the data changed since the profile was read'
                        % (cube_, ', '.join('%s=%s' % kv for kv in c_.items()), 'nothing' if lv_ is None else repr(lv_), _s(want_)))
            else:
                why_ = '%d coordinate(s) to serve are no longer in the model profile (read again since extract)' % gone
            info.append('probes: profile values OFF - %s; the %d cell(s) it served are not used: run extract again (it reads them live)'
                        % (why_, len(srv) + gone))
            sj['off'] = {'why': why_, 'profile_mtime': _mtime(prof_path)}
            json.dump(sj, open(served_path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
            srv = {}
        elif srv:
            info.append('probes: %d cell(s) served from the model profile (its own live reads of the same coordinates), %d checked '
                        'against the live model' % (len(srv), len(sj.get('check') or [])))
    sels = selections(book, cmb, prof)
    dyn_t = dyn_templates(book, prof)   # B5: planning DynaRanges - tested on their root AND on a base element
    base_writes, base_sel = {}, {}
    # the default YEAR element may be named "FY2026" / "Jan 2026": take its 4-digit year (review 2026-11-21: int("FY2026") crashed)
    _yd = str(next(iter((prof.get('cubes') or {}).values()), {}).get('defaults', {}).get('year') or '') if prof.get('cubes') else ''
    _ym = re.search(r'(?<!\d)((?:19|20)\d{2})(?!\d)', _yd)
    year = int(_ym.group(1)) if _ym else 2026
    all_reads, per_sel, kpi_vals, cell_vals, text_vals = [], [], {}, {}, {}
    kcoord = {}
    writes = {}
    unset_warn = {}
    seen_bad = {}
    def _probe(cube, coord):   # a live probe value first; else what the model profile read at exactly that coordinate (A1)
        k_ = _ckey(cube, coord)
        return pv[k_] if k_ in pv else srv.get(k_)
    def mkenv(vars_):
        return {'vars': {k.lower(): v for k, v in vars_.items()}, 'memo': {}, 'unset': {}, 'noname': {}, 'parse_err': [],
                'eval_err': [], 'bad': [], 'reads': [], 'unresolved': [], 'year': year, 'probe': _probe if (pv or srv) else None}
    for si, (label, vars_) in enumerate(sels):
        env = mkenv(vars_)
        shown_reads = []
        for s in book.ib['sheets']:
            for c in s['cells']:
                if c['f'] and 'PALO.DATA' not in c['f'].upper() and si == 0 and s['name'] in shown_sheets:
                    # 2.0.0 (fix 13): what a shown non-cube formula shows (captions, headers, chart labels) for the renderer
                    try: tv = book.value(s['name'], c['r'], env, frozenset())
                    except Exception: tv = None
                    if tv is not None and not isinstance(tv, U): text_vals['%s!%s' % (s['name'], c['r'])] = tv
                if not c['f'] or 'PALO.DATA' not in c['f'].upper(): continue
                v = book.value(s['name'], c['r'], env, frozenset())
                sh = is_shown(s['name'], c['r'])
                if sh:
                    cell_vals.setdefault('%s!%s' % (s['name'], c['r']), [None, None, None])[si] = v if not isinstance(v, U) else None
        if si == 0:   # 2.0.0: the cells behind single-cell names (labels such as rngCmpYearTag) for the renderer
            for nm_, tgt in book.names.items():
                mm_ = re.fullmatch(r"=?'?([^'!]+)'?!\$?([A-Z]+)\$?(\d+)", tgt or '')
                if not mm_: continue
                c_ = book.cells.get((mm_.group(1), mm_.group(2) + mm_.group(3)))
                if not c_ or not c_.get('f') or 'PALO.DATA' in c_['f'].upper(): continue
                try: tv = book.value(mm_.group(1), mm_.group(2) + mm_.group(3), env, frozenset())
                except Exception: tv = None
                if tv is not None and not isinstance(tv, U): text_vals['%s!%s%s' % (mm_.group(1), mm_.group(2), mm_.group(3))] = tv
        for r in env['reads'] + (env.get('attr_reads') or []):   # field note: + the attribute reads the profile did not answer
            m = re.match(r"(.+)!([A-Z]+\d+)$", r['where'] or '')
            if m and is_shown(m.group(1), m.group(2)): shown_reads.append((r['cube'], r['coord']))
            elif r.get('helper'): shown_reads.append((r['cube'], r['coord']))   # 2026-12-07: a planning lock attribute (probed live)
        # 2.0.0 (planning): what the template WRITES - bare PALO.DATAC cells that are open for input in this selection
        for r in env['reads']:
            m = re.match(r"(.+)!([A-Z]+\d+)$", r['where'] or '')
            if not m or not r.get('coord'): continue
            c_ = book.cells.get((m.group(1), m.group(2)))
            if not c_ or not WRITE_RX.fullmatch((c_['f'] or '').strip()): continue
            if not book.open_for_input(m.group(1), m.group(2), c_, env): continue
            writes.setdefault((m.group(1), m.group(2)), []).append((label, r['cube'], r['coord']))
        # B5 (2026-11-23): the same template with a BASE element of the DynaRange's tree in its element cell (a fresh
        # evaluation of this selection - the root row's values above are untouched)
        for t in dyn_t:
            if not t['base']: continue
            try:
                for b_ in t.get('bases') or [t['base']]:
                    base_row_writes(book, t, mkenv(vars_), label, base_writes, b_)
                    for xb in (t.get('cross') or {}).get('bases') or []:   # 2026-12-07: x a base column of the crossing time axis
                        xe_ = mkenv(vars_)
                        base_row_writes(book, t, xe_, label, base_writes, b_, {(t['sheet'], t['cross']['ref']): xb})
                        all_reads += [(r_['cube'], r_['coord']) for r_ in xe_.get('attr_reads') or [] if r_.get('helper')]   # its lock reads, probed live
                base_sel.setdefault(t['name'], set()).add(label)
            except Exception as e_:   # never a silent pass: the line below says the base row was not tested
                t['why'] = t['why'] or 'the base row could not be evaluated in selection %s (%s)' % (label, str(e_)[:80])
        # element formula properties (Label texts, KPI titles and labels, chart titles)
        for sn, sh in book.lb['sheets'].items():
            for _, p in sh.elements:
                for key in ('text', 'title', 'com1_lbl', 'com2_lbl', 'lbl', 'label'):
                    f = p.get(key)
                    if isinstance(f, str) and f.startswith('=') and ('PALO.' in f.upper() or f.strip() == '=rngReportTitle'):   # A20: the breadcrumb
                        book.eval_formula(f, sn, env, frozenset(), where='%s/%s.%s' % (sn, L.el_name(p), key))
        # KPI cards
        for k in kpis(book):
            if not k['cube']: continue
            kkey = '%s.%s' % (k['name'], k['part']); nbad = len(env['bad'])
            kpi_vals.setdefault(kkey, [None, None, None])
            vals = []
            for dim, (kind, val) in k['dims']:
                if kind == 'var' and not re.fullmatch(r'\w+', val):   # an expression in the KPI variable (IF(...@varMonth-1...))
                    v = book.eval_formula('=' + val, k['sheet'], env, frozenset(), where='%s/%s' % (k['name'], k['part']))
                    vals.append(v); continue
                if kind == 'var':
                    v = env['vars'].get(val.lower())
                    if v is None:
                        nmv = book.names.get(val.lower())
                        v = book.eval_formula('=' + val, k['sheet'], env, frozenset(), where='%s/%s' % (k['name'], k['part'])) if nmv else None
                    if v is None or v == '':
                        env['bad'].append(('%s/%s' % (k['name'], k['part']), 'KPI dimension %s reads @%s, which is never set' % (dim, val), ('empty', dim)))
                        vals = None; break
                    vals.append(v)
                elif kind == 'el': vals.append(val)
                elif kind == 'default': vals.append(U('dimension default'))   # Jedox takes the dimension's default element
                else: vals.append(U('expr'))
            if vals is None:
                kpi_vals[kkey][si] = '#VALUE!'; continue
            dbd = prof.get('db_dimensions')
            vid = {str(d).lower(): i for d, i in (prof.get('dimension_ids') or {}).items()}
            if vid and si == 0:   # 3.0.0 (A7): the live ids read from a saved view decide
                wrong = ['%s id %d (is %s)' % (dn, di, vid.get(dn.lower(), 'unknown')) for di, dn in k['ids'] if vid.get(dn.lower()) != di]
            elif dbd and si == 0:   # else the index in schema_DatabaseListDimensions (verified live; wrong on old databases)
                wrong = ['%s id %d (is %s)' % (dn, di, dbd[di] if di < len(dbd) else 'out of range') for di, dn in k['ids']
                         if di >= len(dbd) or dbd[di].lower() != dn.lower()]
            else: wrong = []
            if si == 0:
                if wrong:
                    env['bad'].append(('%s/%s' % (k['name'], k['part']), 'KPI ViewXML dimension ids do not match the database: %s'
                                       % ', '.join(wrong[:4]), ('ids', k['name'])))
                    kpi_vals[kkey] = ['#VALUE!'] * 3
            dims_k = [d for d, _ in k['dims']]
            cd = book.cdims.get(k['cube'].lower())
            if cd and sorted(x.lower() for x in cd) != sorted(x.lower() for x in dims_k):
                env['bad'].append(('%s/%s' % (k['name'], k['part']), 'KPI ViewXML names dimensions %s, the cube %s has %s'
                                   % (', '.join(dims_k), k['cube'], ', '.join(cd)), ('count', k['cube'])))
                kpi_vals[kkey][si] = '#VALUE!'; continue
            order = cd or dims_k
            m_ = dict(zip([d.lower() for d in dims_k], vals))
            kcoord.setdefault(si, {})[(k['name'], k['part'])] = m_   # the comparison-year check reads them
            v = book.read([book.db or '', k['cube']] + [m_.get(d.lower(), '') for d in order], env, '%s/%s' % (k['name'], k['part']))
            if env['reads'] and env['reads'][-1]['where'] == '%s/%s' % (k['name'], k['part']):
                shown_reads.append((k['cube'], env['reads'][-1]['coord']))
            if kpi_vals[kkey][si] != '#VALUE!':
                kpi_vals[kkey][si] = v if not isinstance(v, U) and v != '#VALUE!' else ('#VALUE!' if v == '#VALUE!' else None)
        per_sel.append((label, env))
        all_reads += shown_reads
        for where, msg, key in env['bad']:
            seen_bad.setdefault((msg, key), []).append((label, where))
        for nm, ws in env['unset'].items():
            shown_w = [w for w in ws if w and ('/' in w or (re.match(r"(.+)!([A-Z]+\d+)$", w) and is_shown(*re.match(r"(.+)!([A-Z]+\d+)$", w).groups())))]
            if shown_w:
                seen_bad.setdefault(('@%s is read but never set (no ComboBox default, define_variable, link or button) - its reads get an '
                                     'empty coordinate' % nm, ('unset', nm)), []).extend((label, w) for w in shown_w)
            else:
                unset_warn.setdefault(nm, set()).update(w for w in ws if w)
        for nm, ws in env['noname'].items():
            seen_bad.setdefault(('"%s" is not a defined name in this workbook - #NAME?' % nm, ('name', nm)), []).extend((label, w) for w in ws)
        for where, e, f in env['parse_err']:
            seen_bad.setdefault(('parse error: %s' % e, ('parse', where)), []).append((label, where))
    for (msg, key), ws in seen_bad.items():
        places = sorted({w for _, w in ws if w})
        sels_ = sorted({l for l, _ in ws})
        err.append('%s - %d place(s)%s, e.g. %s' % (msg, len(places), '' if len(sels_) == 3 else ' (selection: %s)' % ', '.join(sels_),
                                                    ', '.join(places[:3])))
    year_checks(book, prof, cmb, per_sel, kcoord, err)   # 2026-11-21: the comparison year and every version label's year
    root_keys = set()
    wrote = write_checks(book, prof, writes, err, warn, keys=root_keys)
    # B5: the base rows - reported like any other input cell, without repeating what the root row already showed
    if base_writes: write_checks(book, prof, base_writes, err, warn, skip=root_keys)
    for t in dyn_t:
        where_ = 'DynaRange %s on %s (%s)' % (t['name'], t['sheet'], t['dim'] or '?')
        nsel = len(base_sel.get(t['name']) or ())
        if t['base'] and not t['why'] and nsel == len(sels):
            bs = t.get('bases') or [t['base']]
            mine = [v for k, v in base_writes.items() if k[0] == t['sheet'] and any(k[1].endswith(' [row %s]' % b_) for b_ in bs)]
            cx_ = t.get('cross')
            if cx_:   # 2026-12-07: the base rows x base columns of the crossing time axis
                mine += [v for k, v in base_writes.items() if k[0] == t['sheet'] and any(k[1].endswith(' [row %s x %s]' % (b_, xb)) for b_ in bs for xb in cx_['bases'])]
            info.append('write rows: %s: the root row "%s" (consolidated) and %s tested in %d of %d selection(s) - '
                        '%d input cell(s) open on the base row(s), %d write coordinate(s) checked%s'
                        % (where_, t['root'], ('the base row "%s"' % bs[0]) if len(bs) == 1 else ('all %d base rows' % len(bs)),
                           nsel, len(sels), len(mine), sum(len(v) for v in mine),
                           (' (each also at the %s columns %s of the crossing %s)' % (t['cross']['dim'], ' and '.join('"%s"' % x for x in t['cross']['bases']), t['cross']['name'])) if t.get('cross') else ''))
        else:
            info.append('write rows: %s: base row NOT tested - %s; only the root row "%s" was tested'
                        % (where_, t['why'] or 'tested in %d of %d selection(s)' % (nsel, len(sels)), t['root']))
    # a list dropdown whose list holds splash commands (#0, ##5%, copy ...) belongs on input cells only
    for sn, sh in book.lb['sheets'].items():
        for _, q in sh.elements:
            if q.get('type') != 'dval' or not q.get('lctn'): continue
            src = (q.get('dsrc') or '').lstrip('=')
            tgt = book.names.get(src.lower(), '')
            mm = re.match(r"=?'?([^'!]+)'?!\$?([A-Z]+)\$?(\d+)", tgt or '')
            first = book.cells.get((mm.group(1), mm.group(2) + mm.group(3))) if mm else None
            fv = (first or {}).get('f') or (first or {}).get('v') or ''
            if not re.search(r'#0|##\d|copy', str(fv), re.I): continue
            # an input cell = a bare read OPEN for input in some selection (2026-11-23: every read is bare, a read-only
            # cell is locked - the bare formula alone no longer marks an input)
            # 3.0.0 (D26e): a DynaRange template cell open on its BASE rows only ("base_only", a C:-rule measure) is an input cell too
            base_open = {(k_[0], k_[1].split(' [row ')[0]) for k_ in base_writes}
            bad = [c for c in re.findall(r'\$?([A-Z]+)\$?(\d+)', q['lctn'])
                   if not WRITE_RX.fullmatch(((book.cells.get((sn, c[0] + c[1])) or {}).get('f') or '').strip())
                   or ((sn, c[0] + c[1]) not in writes and (sn, c[0] + c[1]) not in base_open)]
            if bad:
                warn.append('splash: dropdown %s on %s sits on %d cell(s) that are not input cells (%s) - a splash command needs an '
                            'input cell' % (q.get('name'), sn, len(bad), ', '.join(a + b_ for a, b_ in bad[:4])))
    attr_in = []   # Round D (D2): typed attribute cells (an attribute screen) write the attribute cube - not the write test's cube cells
    env0 = per_sel[0][1] if per_sel else None
    for s in book.ib['sheets']:
        for c in s['cells']:
            f_ = (c['f'] or '').strip()
            if env0 is not None and WRITE_RX.fullmatch(f_) and re.match(r'(?i)(?:_xll\.)?PALO\.DATAC?\(\s*rngDB\s*,\s*"#_', f_) \
                    and book.open_for_input(s['name'], c['r'], c, env0):
                attr_in.append('%s!%s' % (s['name'], c['r']))
    if attr_in:
        info.append('attribute cells: %d input cell(s) write element attributes (%s) - an attribute has no rules, locks or splash; '
                    'its cube, element and attribute are checked like every attribute read' % (len(attr_in), ', '.join(attr_in[:4])))
    if writes: info.append('writes: %d input cell(s) open in at least one selection, %d write coordinate(s) checked against the rules, '
                           'element types and the Input layer' % (len(writes), wrote))
    if writes or base_writes:   # H1: the cube rules whose areas no selection reached (wss_check_all.py: the agent decides them)
        try:
            info.extend(write_reach(book, prof, cmb, dyn_t, sels, [(cu, co) for w_ in (writes, base_writes) for v_ in w_.values()
                                                                    for _, cu, co in v_], mkenv))
        except Exception as e_:   # never a silent pass: check-all then needs the agent for the input cells
            info.append('write reach: the rule areas could not be judged (%s: %s) - the agent decides them' % (type(e_).__name__, str(e_)[:80]))
    for nm, ws in unset_warn.items():
        warn.append('@%s is read but never set - only by cells nothing on screen shows (%s); remove them or set the variable'
                    % (nm, ', '.join(sorted(ws)[:3])))
    unres = sorted({w for _, e in per_sel for w in e['unresolved'] if w})
    if unres:
        warn.append('%d read(s) not resolvable offline (PALO.ENAME / SUBSET / DynaRange rows ...): tested by element lists only, e.g. %s'
                    % (len(unres), ', '.join(unres[:4])))
    nreads = sum(len(e['reads']) for _, e in per_sel)
    # probes (extract) / checks (check)
    time_dims = set((prof.get('time') or {}).keys())
    probes = [{'id': i, 'tool': 'reporter_GetCubeDataResponse', 'args': a, 'coords': cs}
              for i, a, cs in group_probes(book.db, all_reads, prof, time_dims)] if all_reads else []
    if mode == 'extract':
        served = []
        if serve_on():   # A1 - experimental, OFF unless JX_SERVE_PROFILE=1 (review 2026-11-23): without it every cell is read live
            # A1: what the model profile already read is served from it, never asked again (WORK/served.json) - unless a check
            # in this WORK found the live model answering otherwise ("off"), until the profile is read again
            off = None
            if os.path.isfile(served_path):
                try: off = (json.load(open(served_path, encoding='utf8')) or {}).get('off')
                except (ValueError, AttributeError): off = None
                if not isinstance(off, dict) or off.get('profile_mtime') != _mtime(prof_path): off = None
            # ... and only from a profile of the SAME build session (read at most PROFILE_SESSION_H hours before the report was
            # compiled - the normal order is profile -> design -> compile): the data may change after it was read (a planning
            # entry, a load - 2026-11-23: Budget 2026 moved between a morning profile and an afternoon build, 5 of 15 values
            # differed). The live check cells (one per cube / version / year) still guard the session: a difference turns
            # serving OFF and every cell is read live.
            pm_, rm_ = _mtime(prof_path), _mtime(report)
            older = pm_ is None or rm_ is None or (rm_ - pm_) > PROFILE_SESSION_H * 3600 * 10 ** 9
            n_full = len(probes)
            probes, served, check_, dropped = serve_from_profile(probes, prof) if probes and not off and not older else (probes, [], [], 0)
            n_could = 0
            if probes and not off and older:
                n_could = sum(1 for p_ in probes for c_ in p_['coords'] if profile_cell(prof, p_['args']['cube'], c_) is not None)
                if n_could:
                    import datetime as _dt
                    ts = lambda ns: _dt.datetime.fromtimestamp(ns / 1e9).strftime('%Y-%m-%d %H:%M') if ns else '?'
                    info.append('probes: %d cell(s) the model profile read are asked live - the profile (%s) is more than %d h older than the '
                                'report build (%s), the data may have changed since; a fresh profile serves them' % (n_could, ts(pm_), PROFILE_SESSION_H, ts(rm_)))
            json.dump(dict({'served': served, 'check': check_, 'probes_without_profile': n_full, 'probes': len(probes), 'probes_saved': n_full - len(probes)},
                           **({'off': off} if off else {}), **({'asked_live_older': n_could} if n_could else {})), open(served_path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
            if off: info.append('probes: profile values OFF (%s) - every cell is read live until the model profile is read again' % off.get('why'))
        json.dump(probes, open(probes_path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
        info.append('probes: %d call(s) for %d shown read(s) -> %s; run them in ONE batch, save each output as WORK/res/<id>.json, '
                    'then run check' % (len(probes), len({(c, tuple(sorted(d.items()))) for c, d in all_reads}), probes_path))
        if served:
            info.append('probes: %d cell(s) served from the model profile (its own live reads of the same coordinates) - %d probe(s) '
                        'instead of %d; %d of its cells (one per cube, version and year) stay in the probes as the check that the '
                        'profile still matches the model' % (len(served), len(probes), n_full, len(check_)))
    else:
        for k, vs in kpi_vals.items():
            if not k.endswith('.prim_viewxml'): continue
            if vs[0] in (0, 0.0):
                err.append('KPI %s shows 0 in the default selection - an empty KPI card; pick a measure / version with data (model profile)'
                           % k.split('.')[0])
            elif vs[0] is None:
                warn.append('KPI %s: its value could not be read offline (a dimension default or an expression in its ViewXML) - '
                            'check the card in the preview / Jedox' % k.split('.')[0])
        probed = {k: vs for k, vs in cell_vals.items() if any(isinstance(v, float) or isinstance(v, int) for v in vs)}
        empty_cells = [k for k, vs in probed.items() if all(v in (None, 0, 0.0, '') for v in vs)]
        prof_data = any((c or {}).get('offer') for c in (prof.get('cubes') or {}).values())   # the profile found data
        # the raw answers of the server: a re-created model with string base elements answers every read with text ("")
        raw_ = list((pv or {}).values()) if isinstance(pv, dict) else []
        no_number = bool(raw_) and bool(cell_vals) and not any(isinstance(v, (int, float)) and not isinstance(v, bool) for v in raw_)
        if no_number and prof_data:
            err.append('stale: every probed cube read (%d value(s)) came back empty or as text, although the model profile found data - '
                       'the model changed since it was profiled (re-created, reloaded, or base elements now of type string); read it again '
                       '(Build step 2: the schema and wss_model_profile.py), recompile, and run the check again' % len(raw_))
        elif empty_cells and len(empty_cells) == len(probed):
            err.append('every probed shown cube cell (%d) is 0 in all three selections - the report shows no data%s'
                       % (len(empty_cells), ' (the model profile found data: if the model was re-created or reloaded, read it again - '
                          'Build step 2)' if prof_data else ''))
        elif empty_cells:
            warn.append('%d shown cube cell(s) are 0 / empty in all three selections, e.g. %s' % (len(empty_cells), ', '.join(sorted(empty_cells)[:5])))
        json.dump({'selections': [{'label': l, 'vars': v} for l, v in sels], 'kpis': kpi_vals, 'cells': cell_vals, 'texts': text_vals},
                  open(os.path.join(work, 'values.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1, default=str)
        info.append('values -> %s (for wss_preview.py --values)' % os.path.join(work, 'values.json'))
    for x in err: print('ERROR', x)
    for x in warn: print('WARN ', x)
    for x in info: print('INFO ', x)
    fvars = {c['var'].lower() for c in cmb if c['var']}
    print('selections: ' + ' | '.join('%s: %s' % (l, ', '.join('@%s=%s' % (k, v) for k, v in sorted(vv.items()) if k.lower() in fvars))
                                      for l, vv in sels))
    print('FORMULA TEST: %s - %d cube read(s) over 3 selections, %d error(s), %d warning(s)%s'
          % ('FAIL' if err else 'PASS', nreads, len(err), len(warn), '' if mode == 'check' else ' (static + probes written; run check after the probes)'))
    return 1 if err else 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 4 or a[0] not in ('extract', 'check'): print(__doc__); sys.exit(0 if not a or a[0] in ('-h', '--help') else 2)
    sys.exit(run(a[0], a[1], a[2], a[3]))
