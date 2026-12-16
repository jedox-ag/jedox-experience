"""The planning lock as the reference reports write it (2026-12-07, loaded only for a report with planning
cells): an input cell carries the stylesheet's Input class STATICALLY - fill, thin #F9FAFB border, unlocked - and the
conditional format only LOCKS a closed cell (protection locked, white fill). An input cell no longer depends on a
conditional format to be linked to its class: the corner marks Jedox drew on the CF-opened cells are gone.

plan(sheets) decides, before the styles are written, how every cell keeps EXACTLY its lock state:
  - each unlock rule (sqref, formula) becomes the lock rule (sqref, NOT(formula), 'dxf_lock'): same range, same priority
  - an input cell (in:, in_tot:, in_text) inside an unlock range is unlocked by its style (closed by the lock rule)
  - an input cell OUTSIDE every unlock range stays locked: style 'lk|<key>' (the old locked input xf)
  - any other cell inside an unlock range keeps its locked style when the rule can never be TRUE for it (a constant
    row flag: a calculated row of the planning table), else takes 'ul|<key>' (its style, unlocked) so it opens exactly
    where it opened before
A cell under two unlock rules, an empty cell inside a range or a formula that cannot be read returns None: the report
keeps the CF-unlock form (nothing is guessed)."""
import itertools, re

INPUT_KEYS = ('in:', 'in_tot:')


def is_input(k): return isinstance(k, str) and (k.startswith(INPUT_KEYS) or k == 'in_text')


def _colnum(s):
    n = 0
    for ch in s: n = n * 26 + ord(ch) - 64
    return n


def _colname(n):
    s = ''
    while n: n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s


def ranges(sq):
    out = []
    for part in sq.split():
        a = re.fullmatch(r'\$?([A-Z]+)\$?(\d+)(?::\$?([A-Z]+)\$?(\d+))?', part)
        if not a: return None
        out.append((_colnum(a.group(1)), int(a.group(2)), _colnum(a.group(3) or a.group(1)), int(a.group(4) or a.group(2))))
    return out


_TOK = re.compile(r'\s*(?:(?P<str>"(?:[^"]|"")*")|(?P<ref>(?:\'[^\']+\'!|[A-Za-z_][\w.]*!)?\$?[A-Z]{1,3}\$?\d+(?![\w(]))'
                  r'|(?P<num>\d+(?:\.\d+)?)|(?P<fn>@?[A-Za-z_][\w.]*\s*\()|(?P<name>@?[A-Za-z_][\w.]*)|(?P<op><>|>=|<=|[=<>&+\-*/^])|(?P<p>[(),]))')


def _tokens(f, dc, dr):
    out, i, f = [], 0, f.strip().lstrip('=')
    while i < len(f):
        m = _TOK.match(f, i)
        if not m or m.end() == i:
            if not f[i:].strip(): break
            raise ValueError(f)
        i = m.end(); k = m.lastgroup; v = m.group(k).strip()
        if k == 'ref':
            sh, d1, c, d2, r = re.fullmatch(r"((?:'[^']+'!|[A-Za-z_][\w.]*!)?)(\$?)([A-Z]{1,3})(\$?)(\d+)", v).groups()
            v = ('%s$%s$%s' % (sh, c if d1 else _colname(_colnum(c) + dc), r if d2 else int(r) + dr))
        elif k == 'fn': v = v[:-1].strip().upper() + '('
        out.append((k, v))
    return out


class _P:
    def __init__(self, t): self.t, self.i = t, 0
    def peek(self): return self.t[self.i] if self.i < len(self.t) else (None, None)
    def take(self): x = self.peek(); self.i += 1; return x

    def expr(self):
        a = self.term(); k, v = self.peek()
        if k == 'op':
            self.take(); b = self.term()
            if v == '=' and b[0] == 'const': return a if b[1] else ('not', a)
            return ('cmp', v, a, b)
        return a

    def term(self):
        k, v = self.take()
        if k == 'fn':
            args = []
            if self.peek() == ('p', ')'): self.take()
            else:
                while True:
                    args.append(self.expr()); _, v2 = self.take()
                    if v2 == ')': break
                    if v2 != ',': raise ValueError('args')
            n = v[:-1].lstrip('@')
            if n in ('TRUE', 'FALSE') and not args: return ('const', n == 'TRUE')
            if n in ('AND', 'OR'): return (n.lower(), args)
            if n == 'NOT' and len(args) == 1: return ('not', args[0])
            return ('atom', '%s(%r)' % (n, args))
        if k == 'p' and v == '(':
            e = self.expr(); self.take(); return e
        if k == 'name' and v.upper() in ('TRUE', 'FALSE'): return ('const', v.upper() == 'TRUE')
        if k == 'ref': return ('ref', v)
        if k == 'num': return ('lit', float(v))
        if k == 'str': return ('lit', v[1:-1].replace('""', '"'))
        if k == 'name': return ('atom', v)
        raise ValueError(v)


def _parse(f, dc, dr):
    p = _P(_tokens(f, dc, dr)); e = p.expr()
    if p.i != len(p.t): raise ValueError(f)
    return e


def _val(n, const):
    """a constant's value or None (unknown)"""
    if n[0] == 'lit': return n[1]
    if n[0] == 'ref' and '!' not in n[1]:
        c, r = re.fullmatch(r'\$([A-Z]+)\$(\d+)', n[1]).groups()
        return const(_colnum(c), int(r))
    return None


def _ev(n, a, const):
    """three-valued: True / False / None (depends on atom assignment a: atoms by key)"""
    k = n[0]
    if k == 'const': return n[1]
    if k == 'not':
        x = _ev(n[1], a, const); return None if x is None else not x
    if k in ('and', 'or'):
        xs = [_ev(x, a, const) for x in n[1]]
        return all(xs) if k == 'and' else any(xs)
    if k == 'cmp':
        x, y = _val(n[2], const), _val(n[3], const)
        if x is not None and y is not None:
            if isinstance(x, float) != isinstance(y, float): return n[1] == '<>'
            return {'=': x == y, '<>': x != y, '>': x > y, '<': x < y, '>=': x >= y, '<=': x <= y}.get(n[1], None) if n[1] in ('=', '<>', '>', '<', '>=', '<=') else a[repr(n)]
        return a[repr(n)]
    if k == 'ref':
        x = _val(n, const)
        if x is not None: return bool(x)
        return a[repr(n)]
    return a[repr(n)]


def _atoms(n, acc):
    k = n[0]
    if k in ('and', 'or'):
        for x in n[1]: _atoms(x, acc)
    elif k == 'not': _atoms(n[1], acc)
    elif k in ('cmp', 'ref', 'atom', 'lit'): acc.add(repr(n))
    return acc


def can_be_true(f, dc, dr, const, max_atoms=14):
    """can rule f (moved by dc / dr) be TRUE for some value of every part that is not a constant cell?"""
    e = _parse(f, dc, dr)
    at = sorted(_atoms(e, set()))
    if len(at) > max_atoms: return True
    for vals in itertools.product((True, False), repeat=len(at)):
        if _ev(e, dict(zip(at, vals)), const): return True
    return False


def _const_of(d_):
    def const(c, r):
        x = d_.cells.get((c, r))
        if x is None: return None
        v = x[0]
        if isinstance(v, bool): return None
        if isinstance(v, (int, float)): return float(v)
        if isinstance(v, str) and v and not v.startswith('='): return v
        return None
    return const


def plan(sheets):
    """-> None (keep the unlock form) or [(sheet, {cell: new style key}, [new cf list])] for every sheet"""
    out = []
    for d_ in sheets:
        cover = {}
        for c_ in d_.cf:
            if not (len(c_) <= 2 or c_[2] == 'dxf_unlock'): continue
            rg = ranges(c_[0])
            if not rg: return None
            ac, ar = rg[0][0], rg[0][1]
            for c1, r1, c2, r2 in rg:
                for c in range(c1, c2 + 1):
                    for r in range(r1, r2 + 1):
                        if (c, r) in cover: return None   # two unlock rules on one cell: NOT(a) OR NOT(b) is not NOT(a OR b)
                        cover[(c, r)] = (c_[1], c - ac, r - ar)
        const = _const_of(d_)
        restyle = {}
        for k, (f, dc, dr) in cover.items():
            if k not in d_.cells: return None
            st = d_.cells[k][1]
            if is_input(st): continue
            try: open_ = can_be_true(f, dc, dr, const)
            except (ValueError, KeyError, AttributeError): return None
            if open_: restyle[k] = 'ul|' + st
        for k, (content, st) in d_.cells.items():
            if is_input(st) and k not in cover: restyle[k] = 'lk|' + st
        cf = [(c_[0], 'NOT(%s)' % c_[1], 'dxf_lock') if (len(c_) <= 2 or c_[2] == 'dxf_unlock') else c_ for c_ in d_.cf]
        out.append((d_, restyle, cf))
    return out


def apply(pl):
    """write the plan into the sheets -> the set of derived style keys ('lk|..', 'ul|..') add_styles must make"""
    keys = set()
    for d_, restyle, cf in pl:
        for k, st in restyle.items():
            d_.cells[k] = (d_.cells[k][0], st); keys.add(st)
        d_.cf[:] = cf
    return keys


# ---------------------------------------------------------------- 12-08: an editable cell always LOOKS editable
# (user 2026-12-08, after the top-down splash opened the consolidated rows and periods: they were grey). A look rule
# of the sheet (the statement row shade st_k*, its variance colours, a heat colour, the read-only grey dxf_calc, a
# scenario bar - every rule that is not the lock / unlock rule) never paints an OPEN input cell: on an input cell it is
# kept only where it can paint a CLOSED cell (AND(<its formula>, <the closed condition>)), on an always open input cell
# it is dropped; every other cell keeps it unchanged. A row shade that marks a consolidated row (st_k1..4, bold) gives
# the open cell the Input Total look instead: the dxf_in_tot rule (bold only, over the static Input class = the
# stylesheet's 12|Input Total: bold, the input blue, thin #F9FAFB lines) with AND(<its formula>, <the open condition>).
# Only plain cell / flag references are combined (the rules' own formulas - never a PALO function). The lock rules and
# every cell's style stay as they are: no cell changes its lock state.

LOOK_SKIP = ('dxf_lock', 'dxf_unlock', 'dxf_in_tot')
IN_TOT_DXF = '<dxf><font><b val="true"/></font></dxf>'   # over the static 09|Input class: the 12|Input Total look


def shift(f, dc, dr):
    """formula f moved by dc columns / dr rows: its relative references move, $-fixed parts and text stay"""
    if not dc and not dr: return f
    out, i = [], 0
    while i < len(f):
        m = _TOK.match(f, i)
        if not m or m.end() == i:
            out.append(f[i]); i += 1; continue
        k = m.lastgroup; tx = m.group(0)
        if k == 'ref':
            v = m.group(k).strip(); lead = tx[:len(tx) - len(tx.lstrip())]
            sh, d1, c, d2, r = re.fullmatch(r"((?:'[^']+'!|[A-Za-z_][\w.]*!)?)(\$?)([A-Z]{1,3})(\$?)(\d+)", v).groups()
            c = c if d1 else _colname(_colnum(c) + dc); r = r if d2 else str(int(r) + dr)
            if (not d1 and _colnum(c) < 1) or int(r) < 1: raise ValueError('shift out of the sheet: ' + f)
            tx = '%s%s%s%s%s%s' % (lead, sh, d1, c, d2, r)
        out.append(tx); i = m.end()
    return ''.join(out)


def _rects(cells):
    """a set of (col, row) -> rectangles (c1, r1, c2, r2), greedy row-major, covering it exactly"""
    left, out = set(cells), []
    for c, r in sorted(cells, key=lambda q: (q[1], q[0])):
        if (c, r) not in left: continue
        c2 = c
        while (c2 + 1, r) in left: c2 += 1
        r2 = r
        while all((x, r2 + 1) in left for x in range(c, c2 + 1)): r2 += 1
        for x in range(c, c2 + 1):
            for y in range(r, r2 + 1): left.discard((x, y))
        out.append((c, r, c2, r2))
    return out


def _sq(c1, r1, c2, r2): return '%s%d' % (_colname(c1), r1) if (c1, r1) == (c2, r2) else '%s%d:%s%d' % (_colname(c1), r1, _colname(c2), r2)


def _sat(f, const, max_atoms=14):
    """can AND-formula f be TRUE? (two '=' tests of one cell against different constants are never both TRUE)"""
    e = _parse(f, 0, 0)
    at = sorted(_atoms(e, set()))
    if len(at) > max_atoms: return True
    eqs = {}
    for a in at:
        n = eval(a) if a.startswith("('cmp', '='") else None
        if n and n[2][0] == 'ref' and n[3][0] == 'lit': eqs.setdefault(n[2][1], []).append((a, n[3][1]))
    for vals in itertools.product((True, False), repeat=len(at)):
        asg = dict(zip(at, vals))
        if any(len({v for a, v in xs if asg[a]}) > 1 for xs in eqs.values()): continue
        if _ev(e, asg, const): return True
    return False


def bold_key(k): return isinstance(k, str) and bool(re.fullmatch(r'st_k[1-4](_\w+)?', k))


def look(sheets, lock=True):
    """rewrite every sheet's look rules so they never paint an open input cell (see above). lock: the lock form (the
    rules (sq, NOT(F), dxf_lock): an input cell is open while F holds, always without a rule); False: the unlock form
    (sq, F[, dxf_unlock]: open while F holds, never without a rule). -> number of rules changed"""
    nch = 0
    for d_ in sheets:
        cover = {}
        for c_ in d_.cf:
            if lock and not (len(c_) > 2 and c_[2] == 'dxf_lock'): continue
            if not lock and not (len(c_) <= 2 or c_[2] == 'dxf_unlock'): continue
            rg = ranges(c_[0])
            if not rg: return nch
            f = c_[1]
            if lock:
                if not (f.startswith('NOT(') and f.endswith(')')): continue
                f = f[4:-1]
            for c1, r1, c2, r2 in rg:
                for c in range(c1, c2 + 1):
                    for r in range(r1, r2 + 1): cover.setdefault((c, r), []).append((f, rg[0][0], rg[0][1]))
        def state(k):   # None: no input look (not an input cell / never open); 'open'; ('cond', F, ac, ar)
            x = d_.cells.get(k)
            if x is None or not is_input(x[1]): return None
            cv = cover.get(k) or []
            if len(cv) > 1: return 'multi'
            if cv: return ('cond',) + cv[0]
            return 'open' if lock else None
        const = _const_of(d_)
        out = []
        for c_ in d_.cf:
            if len(c_) < 3 or c_[2] in LOOK_SKIP or str(c_[2]).startswith('dxf_nf_'):   # 2026-12-08: a number format only, no look
                out.append(c_); continue
            rg = ranges(c_[0])
            if not rg: out.append(c_); continue
            ac, ar = rg[0][0], rg[0][1]
            G, key = c_[1], c_[2]
            keep, cond, drop = set(), {}, set()
            # by COLUMN over each range's full rows: a rule inside a DynaRange template must span its full rows (Jedox clones
            # a partial rule for every generated row - wss_validate); a hidden helper cell under an input cell goes with it
            for c1, r1, c2, r2 in rg:
                for c in range(c1, c2 + 1):
                    seg = [(c, r) for r in range(r1, r2 + 1)]
                    cls = {}
                    for k in seg:
                        s_ = state(k)
                        if s_ is None or s_ == 'multi': continue
                        if s_ == 'open': cls.setdefault('open', []).append(k); continue
                        f, fc, fr = s_[1:]
                        try: both = _sat('AND(%s,%s)' % (shift(G, k[0] - ac, k[1] - ar), shift(f, k[0] - fc, k[1] - fr)), const)
                        except (ValueError, KeyError, AttributeError, SyntaxError): both = True
                        if both: cls.setdefault(('cond', f, fc, fr), []).append(k)   # else: never paints this cell while it is open
                    conds = [x for x in cls if x != 'open']
                    if not cls: keep.update(seg)
                    elif conds == [] : drop.update(seg)
                    elif len(conds) == 1 and 'open' not in cls: cond.setdefault(conds[0][1:], set()).update(seg)
                    else:   # mixed in one column (rare): cell by cell
                        for k in seg:
                            hit = next((x for x, ks in cls.items() if k in ks), None)
                            if hit is None: keep.add(k)
                            elif hit == 'open': drop.add(k)
                            else: cond.setdefault(hit[1:], set()).add(k)
            if not cond and not drop:
                out.append(c_); continue
            nch += 1
            bold = bold_key(key)
            for c1, r1, c2, r2 in _rects(keep):
                out.append((_sq(c1, r1, c2, r2), shift(G, c1 - ac, r1 - ar), key))
            for (f, fc, fr), cs in cond.items():
                for c1, r1, c2, r2 in _rects(cs):
                    g_, f_ = shift(G, c1 - ac, r1 - ar), shift(f, c1 - fc, r1 - fr)
                    out.append((_sq(c1, r1, c2, r2), 'AND(%s,NOT(%s))' % (g_, f_), key))
                    if bold and not all((d_.cells.get((x, y)) or ('', 'in_tot:'))[1].startswith('in_tot:') or not is_input(d_.cells[(x, y)][1])
                                        for x in range(c1, c2 + 1) for y in range(r1, r2 + 1)):
                        out.append((_sq(c1, r1, c2, r2), 'AND(%s,%s)' % (g_, f_), 'dxf_in_tot'))
            if bold:
                for c1, r1, c2, r2 in _rects({k for k in drop if not (d_.cells.get(k) or ('', ''))[1].startswith('in_tot:')}):
                    out.append((_sq(c1, r1, c2, r2), shift(G, c1 - ac, r1 - ar), 'dxf_in_tot'))
        d_.cf[:] = out
    return nch
