#!/usr/bin/env python3
"""3.0.0 (D31a): insert rows into one sheet of a Jedox .wss the way Excel / Jedox Designer does - everything below moves
down and every reference to it follows. Used by wss_edit.py --insert-rows SHEET ROW N (it runs before every other
operation of the call, so the others see the new row numbers).

What moves (rows >= ROW of SHEET move down by N; a range that starts above ROW and ends at or below it grows by N):
  * the sheet's cells and row records (<row r>, <c r>), merged cells, conditional formats (sqref and their formulas),
    data validations, hyperlinks, the used-range record;
  * every formula that points at SHEET: its own cells (A12, $B$5:$X$5), other sheets' (Parameter!$C$5,
    'Sheet name'!A1:B2), whole-row ranges ($5:$7), the workbook's defined names;
  * the sheet's components (embedded objects): anchors (lctn), sources (dsrc), targets (trgt, data.trange), formula
    keys (text?=f:l ...), the DynaRange area (hbdata src), a dropdown's cell list, and the per-cell attributes
    (cell_attribute row, 0-based); formulas inside component JSON on any sheet that name SHEET.
Never touched: text inside quotes, function names (LOG10), workbook names that look like cells (Dim1), @variables.
REFUSED (nothing written): ROW strictly inside a DynaRange area (r1 < ROW <= r2 - its template would change; insert
above or below it), shared formulas (not written by Jedox Web), N outside 1-1000, a sheet that does not exist.
Also moved: an array formula's range, a hyperlink's location, a sheet-qualified reference stored as text in component
JSON (a setval source "Parameter!$C$5"). A reference pushed past the last row becomes #REF!, a range is clamped there.
NOTES: a frame that grows (its size in px stays; --fit-frame / --layout), PHP macros (they may name cells as text - not
rewritten), a frozen pane above ROW (unchanged). Not moved: an UNqualified cell written as plain text in JSON ("C5")."""
import html, json, re
from xml.sax.saxutils import escape as _xesc


def seps(js):
    """the JSON separators the original text used ({"a": 1, "b": 2} or {"a":1,"b":2}) - a rewritten value keeps its style."""
    return (', ', ': ') if re.search(r'"\s*:\s|,\s"', js) else (',', ':')


def esc_like(new, raw):
    """XML-escape new the way the original raw text was escaped (quotes as &quot; only where the original did)."""
    return _xesc(new, {'"': '&quot;'}) if '&quot;' in raw else _xesc(new)

MAX_ROWS = 1048576
CELL = r"\$?[A-Za-z]{1,3}\$?\d+"
SHEETQ = r"(?:'(?:[^']|'')+'|[^\W\d][\w.]*)!"   # quoted, or a name starting with any letter (Übersicht!)
# one reference: [sheet!] A1 [:B2]  |  [sheet!] $5:$7 (whole rows) - boundaries keep names, functions and @vars out
REF = re.compile(r"(?<![\w.@$#\]])(%s)?(%s)(?::(%s))?(?![\w(])|(?<![\w.@$#\]:])(%s)?(\$?\d+):(\$?\d+)(?![\w(:])" % (SHEETQ, CELL, CELL, SHEETQ))
STR = re.compile(r'"(?:[^"]|"")*"')
QREF_ONLY = re.compile(r"^(%s)(%s)(?::(%s))?$" % (SHEETQ, CELL, CELL))   # Parameter!$C$5 as a whole string


def _sheet_of(q):
    """'Sheet name'! / Sheet1! -> the sheet name."""
    if not q: return None
    q = q[:-1]
    return q[1:-1].replace("''", "'") if q.startswith("'") else q


class Shift:
    def __init__(self, sheet, row, n, names=()):
        self.sheet, self.row, self.n = sheet, int(row), int(n)
        self.names = {x.lower() for x in names}   # workbook names that look like cells (Dim1) are never references

    def r(self, r):
        return r + self.n if r >= self.row else r

    def same(self, sh):
        return sh is not None and sh.lower() == self.sheet.lower()   # sheet names are not case-sensitive in a reference

    def span(self, r1, r2):
        """a range r1..r2 (r1 <= r2): below -> moves, crossing ROW -> grows, above -> stays."""
        if r1 >= self.row: return r1 + self.n, r2 + self.n
        if r2 >= self.row: return r1, r2 + self.n
        return r1, r2

    def _cell(self, tok, r_new):
        m = re.match(r'(\$?[A-Za-z]{1,3}\$?)(\d+)$', tok)
        return m.group(1) + str(r_new)

    def formula(self, f, own=None):
        """f with every reference to the sheet moved; own = the sheet the formula sits on (an unqualified ref is on it)."""
        if not f or not re.search(r'\d', f): return f
        out, pos = [], 0
        for sm in STR.finditer(f):
            out.append(self._refs(f[pos:sm.start()], own)); out.append(sm.group(0)); pos = sm.end()
        out.append(self._refs(f[pos:], own))
        return ''.join(out)

    def _refs(self, t, own):
        def rep(m):
            if m.group(2):   # A1 or A1:B2
                q, a, b = m.group(1), m.group(2), m.group(3)
                sh = _sheet_of(q) if q else own
                if not self.same(sh): return m.group(0)
                if a.replace('$', '').lower() in self.names or (b and b.replace('$', '').lower() in self.names): return m.group(0)
                if int(re.sub(r'^\$?[A-Za-z]+\$?', '', a)) > MAX_ROWS: return m.group(0)
                ra = int(re.sub(r'^\$?[A-Za-z]+\$?', '', a))
                if not b: return (q or '') + self._cell(a, self.r(ra)) if self.r(ra) <= MAX_ROWS else '#REF!'   # pushed off the sheet
                rb = int(re.sub(r'^\$?[A-Za-z]+\$?', '', b))
                lo, hi = (ra, rb) if ra <= rb else (rb, ra)
                nlo, nhi = self.span(lo, hi)
                if nlo > MAX_ROWS: return '#REF!'
                nhi = min(nhi, MAX_ROWS)   # a range that reaches the last row is clamped there (Excel)
                na, nb = (nlo, nhi) if ra <= rb else (nhi, nlo)
                return (q or '') + self._cell(a, na) + ':' + self._cell(b, nb)
            q, a, b = m.group(4), m.group(5), m.group(6)   # $5:$7
            sh = _sheet_of(q) if q else own
            if not self.same(sh): return m.group(0)
            ra, rb = int(a.lstrip('$')), int(b.lstrip('$'))
            lo, hi = self.span(min(ra, rb), max(ra, rb))
            if lo > MAX_ROWS: return '#REF!'
            hi = min(hi, MAX_ROWS)
            na, nb = (lo, hi) if ra <= rb else (hi, lo)
            return (q or '') + ('$' if a.startswith('$') else '') + str(na) + ':' + ('$' if b.startswith('$') else '') + str(nb)
        return REF.sub(rep, t)

    def sqref(self, s):
        """a space-separated list of cells / ranges on the sheet itself."""
        return ' '.join(self.formula(x, self.sheet) for x in s.split())


def sheet_xml(x, sh):
    """the sheet part itself: rows, cells, their formulas, merges, conditional formats, validations, hyperlinks. Text
    that does not change keeps its bytes."""
    if re.search(r'<f [^>]*t="shared"', x): raise ValueError('the sheet holds shared formulas - not written by Jedox Web; not supported')
    x = re.sub(r'(<row [^>]*?\br=")(\d+)(")', lambda m: m.group(1) + str(sh.r(int(m.group(2)))) + m.group(3), x)
    x = re.sub(r'(<c [^>]*?\br=")([A-Z]{1,3})(\d+)(")', lambda m: m.group(1) + m.group(2) + str(sh.r(int(m.group(3)))) + m.group(4), x)
    def f_(m):
        old = html.unescape(m.group(2)); new = sh.formula(old, sh.sheet)
        return m.group(0) if new == old else m.group(1) + esc_like(new, m.group(2)) + m.group(3)
    x = re.sub(r'(<f(?: [^>]*)?>)(.*?)(</f>)', f_, x, flags=re.S)
    x = re.sub(r'(<formula[12]?>)(.*?)(</formula[12]?>)', f_, x, flags=re.S)
    sq = lambda m: m.group(1) + sh.sqref(m.group(2)) + m.group(3)
    x = re.sub(r'(<f [^>]*?\bref=")([^"]+)(")', sq, x)   # an array formula's range
    x = re.sub(r'(<hyperlink [^>]*?\blocation=")([^"]+)(")', lambda m: m.group(1) + esc_like(sh.formula(html.unescape(m.group(2)), sh.sheet), m.group(2)) + m.group(3), x)
    for tag in ('mergeCell', 'hyperlink', 'dimension'):
        x = re.sub(r'(<%s [^>]*?\bref=")([^"]+)(")' % tag, sq, x)
    for tag in ('conditionalFormatting', 'dataValidation'):
        x = re.sub(r'(<%s [^>]*?\bsqref=")([^"]+)(")' % tag, sq, x)
    return x


def _walk(v, fn):
    if isinstance(v, dict): return {k: _walk(x, fn) for k, x in v.items()}
    if isinstance(v, list): return [_walk(x, fn) for x in v]
    if isinstance(v, str): return fn(v)
    return v


def embedded_xml(x, sh, own):
    """a component part (embeddedObjectsheet<n>.xml of sheet `own`, or the workbook's with own None): every string
    property with a formula, the JSON ones walked (a string starting with "=" is a formula; data.trange a cell of the own
    sheet; hbdata src the DynaRange area), and the own sheet's per-cell attributes (row 0-based). Unchanged text keeps
    its bytes."""
    def fstr(s_):
        if s_.startswith('='): return sh.formula(s_, own)
        if QREF_ONLY.match(s_): return sh.formula(s_, None)   # a sheet-qualified reference stored as text (a setval source)
        return s_
    def prop(m):
        key, raw = html.unescape(m.group(1)), m.group(2)
        val = html.unescape(raw); base = key.split('?')[0]; new = val
        if val.startswith('='):
            new = sh.formula(val, own)
        elif val[:1] in '{[':
            try: d = json.loads(val)
            except ValueError: d = None
            if d is not None:
                d2 = _walk(d, fstr)
                if base == 'data' and isinstance(d2, dict) and isinstance(d2.get('trange'), str) and d2['trange'] and own == sh.sheet:
                    d2['trange'] = sh.formula(d2['trange'], own)
                if base == 'hbdata' and isinstance(d2, dict) and own == sh.sheet and isinstance(d2.get('src'), list) and len(d2['src']) == 4:
                    c1, r1, c2, r2 = d2['src']; nr1, nr2 = sh.span(r1, r2); d2['src'] = [c1, nr1, c2, nr2]
                if d2 != d: new = json.dumps(d2, separators=seps(val), ensure_ascii=False)
        if new == val: return m.group(0)
        return m.group(0)[:m.start(2) - m.start(0)] + esc_like(new, raw) + m.group(0)[m.end(2) - m.start(0):]
    x = re.sub(r'<wse_property key="([^"]+)"><vt_value><vt_string>(.*?)</vt_string>', prop, x, flags=re.S)
    if own == sh.sheet:
        x = re.sub(r'(<cell_attribute col="\d+" row=")(\d+)(")', lambda m: m.group(1) + str(sh.r(int(m.group(2)) + 1) - 1) + m.group(3), x)
        def attr(m):
            raw = html.unescape(m.group(2))
            try: d = json.loads(raw)
            except ValueError: return m.group(0)
            d2 = _walk(d, fstr)
            return m.group(0) if d2 == d else m.group(1) + _xesc(json.dumps(d2, separators=seps(raw), ensure_ascii=False), {'"': '&quot;'}) + m.group(3)
        x = re.sub(r'(<attribute name="[^"]*" value=")(.*?)("/>)', attr, x, flags=re.S)
    return x


def refusals(book, sheet, row, n):
    """why the insert is refused (None = fine): a DynaRange area it would cut, shared formulas, bad arguments."""
    if sheet not in book['sheets']: return 'sheet %s does not exist (sheets: %s)' % (sheet, ', '.join(book['sheets']))
    if not (1 <= n <= 1000): return 'N is a whole number from 1 to 1000'
    if not (1 <= row <= MAX_ROWS - n): return 'ROW is a row number from 1'
    for _, p in book['sheets'][sheet].elements:
        if p.get('type') != 'hb': continue
        try: src = json.loads(p.get('hbdata') or '{}').get('src')
        except ValueError: src = None
        if isinstance(src, list) and len(src) == 4 and src[1] < row <= src[3]:
            return ('row %d lies inside DynaRange %s (rows %d-%d): its template would change - insert at row %d (above it) or %d (below it)'
                    % (row, p.get('id') or p.get('name'), src[1], src[3], src[1], src[3] + 1))
    if re.search(r'<f [^>]*t="shared"', book['sheets'][sheet].xml): return 'the sheet holds shared formulas (not written by Jedox Web) - not supported'
    return None


def growing_frames(book, sheet, row):
    out = []
    for _, p in book['sheets'][sheet].elements:
        if p.get('type') != 'frame': continue
        m = re.match(r'=?\$?[A-Z]+\$?(\d+):\$?[A-Z]+\$?(\d+)$', p.get('lctn') or '')
        if m and int(m.group(1)) < row <= int(m.group(2)): out.append(p.get('frame_name') or p.get('name'))
    return out


def other_sheet_xml(x, sh, own):
    """another sheet: only its formulas that name the sheet (qualified) move; its own rows stay."""
    def f_(m):
        old = html.unescape(m.group(2)); new = sh.formula(old, own)
        return m.group(0) if new == old else m.group(1) + esc_like(new, m.group(2)) + m.group(3)
    x = re.sub(r'(<f(?: [^>]*)?>)(.*?)(</f>)', f_, x, flags=re.S)
    x = re.sub(r'(<hyperlink [^>]*?\blocation=")([^"]+)(")', lambda m: m.group(1) + esc_like(sh.formula(html.unescape(m.group(2)), own), m.group(2)) + m.group(3), x)
    return re.sub(r'(<formula[12]?>)(.*?)(</formula[12]?>)', f_, x, flags=re.S)


def workbook_xml(x, sh):
    """the defined names (always qualified)."""
    def dn(m):
        old = html.unescape(m.group(2)); new = sh.formula(old, None)
        return m.group(0) if new == old else m.group(1) + esc_like(new, m.group(2)) + m.group(3)
    return re.sub(r'(<definedName [^>]*>)(.*?)(</definedName>)', dn, x, flags=re.S)


def insert(src, dst, sheet, row, n):
    """write dst = src with n rows inserted before `row` of `sheet`. Returns (refused or None, notes)."""
    import zipfile, sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import wss_layout as L
    zin = zipfile.ZipFile(src)
    try:
        book = L.load_book(zin)
        why = refusals(book, sheet, row, n)
        if why: return why, []
        names = re.findall(r'<definedName [^>]*\bname="([^"]+)"', book['wb'])
        sh = Shift(sheet, row, n, names)
        part_sheet = {s_.part: nm for nm, s_ in book['sheets'].items()}
        emb_sheet = {s_.emb_part: nm for nm, s_ in book['sheets'].items()}
        for nm, s_ in book['sheets'].items():
            if nm != sheet and re.search(r'<f [^>]*t="shared"', s_.xml):
                return 'sheet %s holds shared formulas (not written by Jedox Web) - not supported' % nm, []
        notes = ['frame %s on %s now spans %d more row(s): its size stays - run --fit-frame, then --layout' % (f_, sheet, n)
                 for f_ in growing_frames(book, sheet, row)]
        if any('macromdl' in i.filename.lower() or i.filename.lower().endswith('.php') for i in zin.infolist()):
            notes.append('the file has PHP macros - a cell they name as text (e.g. "A12") is not moved; check them')
        if re.search(r'<pane [^>]*ySplit="(\d+)"', book['sheets'][sheet].xml or ''):
            ys = int(re.search(r'<pane [^>]*ySplit="(\d+)"', book['sheets'][sheet].xml).group(1))
            if row <= ys: notes.append('the frozen rows of %s (%d) are above the inserted ones - unchanged; check the freeze' % (sheet, ys))
        zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
        for info in zin.infolist():
            data = zin.read(info.filename); fn = info.filename
            if fn in part_sheet:
                x = data.decode('utf8')
                x = sheet_xml(x, sh) if part_sheet[fn] == sheet else other_sheet_xml(x, sh, part_sheet[fn])
                data = x.encode('utf8')
            elif fn in emb_sheet or fn == 'xl/embeddings/embeddedObjectWorkbook.xml':
                data = embedded_xml(data.decode('utf8'), sh, emb_sheet.get(fn)).encode('utf8')
            elif fn == 'xl/workbook.xml':
                data = workbook_xml(data.decode('utf8'), sh).encode('utf8')
            zout.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
        zout.close()
        return None, notes
    finally:
        zin.close()
