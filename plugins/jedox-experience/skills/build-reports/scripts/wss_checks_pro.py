"""Grid and safety checks - classes taken over from the Company Format template (v12, 2026-11-12) that the validator did not see.

  1 A cube read wrapped in N() or &"" (user + Rohan Kapil, 2026-11-23 - it REPLACES the 2.0.0 rule that wrapped every
    read-only read): =N(PALO.DATAC(...)) or =PALO.DATA(...)&"" is no cube cell for Jedox - data insights, drill-through,
    drill by and write-back stop working on it. Every shown cube read is the bare PALO.DATAC / PALO.DATA formula, as in
    every Jedox skeleton report; a read-only cell is protected by its LOCKED cell style (Jedox takes typing only in
    unlocked cells, User Mode - Jedox has no sheet protection of its own). ERROR per sheet (with the cells); fix: write
    the bare formula (wss_edit.py --set-cell; in a restyle only with the user's yes, --allow those cells).
  2 Two elements of one sheet with the same zindex: frames render as grey lines. ERROR; wss_edit.py renumbers them on
    every run.
  3 Text that does not fit (Segoe UI estimates, see wss_layout.text_len): a Button label wider than the button (ERROR -
    the label is cut), a canvas Label wider than its cell, a KPI caption longer than the card holds (it wraps), a table
    text wider than its column in a frame on the canvas (WARN - estimates; long texts are shortened or the column widened).
"""
import html, json, re
import wss_layout as L
import wss_checks as CHK

BARE = re.compile(r'^\s*=?\s*(?:_xll\.)?PALO\.DATAC?\(', re.I)


def _xf_info(styles):
    """per cellXfs index: (locked, fill rgb or None)."""
    fills = []
    fl = re.search(r'<fills[^>]*>(.*?)</fills>', styles, re.S)
    for f in re.findall(r'<fill>.*?</fill>|<fill/>', fl.group(1) if fl else '', re.S):
        pt = re.search(r'patternType="(\w+)"', f); fg = re.search(r'<fgColor[^>]*rgb="([0-9A-Fa-f]{8})"', f)
        fills.append(fg.group(1)[2:].upper() if fg and pt and pt.group(1) == 'solid' else None)
    out = []
    cx = re.search(r'<cellXfs[^>]*>(.*?)</cellXfs>', styles, re.S)
    for x in re.findall(r'<xf [^>]*/>|<xf [^>]*>.*?</xf>', cx.group(1) if cx else '', re.S):
        fi = re.search(r'fillId="(\d+)"', x)
        fill = fills[int(fi.group(1))] if fi and int(fi.group(1)) < len(fills) else None
        unlocked = re.search(r'<protection[^>]*locked="(0|false)"', x) is not None
        out.append((not unlocked, fill))
    return out


def _dxf_input(styles):
    """per dxf index: True when the conditional format makes a cell an input (input blue fill or unlocked)."""
    dx = re.search(r'<dxfs[^>]*>(.*?)</dxfs>', styles, re.S)
    res = []
    for d in re.findall(r'<dxf>.*?</dxf>|<dxf/>', dx.group(1) if dx else '', re.S):
        cols = [c[2:].upper() for c in re.findall(r'rgb="([0-9A-Fa-f]{8})"', d)]
        res.append(any(CHK.is_input_blue(c) for c in cols) or re.search(r'<protection[^>]*locked="(0|false)"', d) is not None)
    return res


def _ranges(sqref):
    out = []
    for part in (sqref or '').split():
        r = L.parse_range(part)
        if r: out.append(r[1:])
    return out


def _single_call(f):
    """True when the formula is ONE PALO.DATA(C) call and nothing else (a cube cell for Jedox)."""
    s = f.strip().lstrip('=')
    i = s.find('(')
    if i < 0: return False
    depth, q = 0, False
    for j in range(i, len(s)):
        ch = s[j]
        if ch == '"': q = not q
        elif not q and ch == '(': depth += 1
        elif not q and ch == ')':
            depth -= 1
            if depth == 0: return s[j + 1:].strip() == ''
    return False


WRAPPED_N = re.compile(r'^\s*=?\s*N\(\s*((?:_xll\.)?PALO\.DATAC?\(.*)\)\s*$', re.I | re.S)
WRAPPED_T = re.compile(r'^\s*=?\s*((?:_xll\.)?PALO\.DATAC?\(.*?)\s*&\s*""\s*$', re.I | re.S)


def unwrapped(f):
    """the bare read inside N(<one PALO.DATA(C) call>) or <one PALO.DATA(C) call>&"" - None when f is no such wrap."""
    for rx in (WRAPPED_N, WRAPPED_T):
        m = rx.match(f or '')
        if m and _single_call(m.group(1)): return m.group(1).strip()
    return None


def wrapped_reads(book, sheet):
    """[(ref, formula)] of cells on SHEET whose formula is ONE cube read wrapped in N() or &"" (user 2026-11-23: it hides
    the cell from Jedox - no data insights, drill-through, drill by or write-back)."""
    sh = book['sheets'][sheet]
    out = []
    for m in re.finditer(r'<c ([^>]*?)(?:/>|>(.*?)</c>)', sh.xml, re.S):
        a, body = m.group(1), m.group(2) or ''
        fm = re.search(r'<f[^>]*>(.*?)</f>', body, re.S)
        ref = re.search(r'\br="([A-Z]+)(\d+)"', a)
        if not fm or not ref: continue
        f = html.unescape(fm.group(1))
        if unwrapped(f): out.append(('%s%s' % (ref.group(1), ref.group(2)), f))
    return out


def bare_reads(book, sheet):
    """[(ref, formula)] of cells on SHEET that are a bare cube read and not an input (locked, not input blue, not opened
    by a conditional format) - the read-only cube cells; bare is right (2026-11-23), their lock protects them."""
    sh = book['sheets'][sheet]
    xfs = _xf_info(book['styles']); dxi = _dxf_input(book['styles'])
    cf_inputs = []
    for m in re.finditer(r'<conditionalFormatting [^>]*sqref="([^"]+)"[^>]*>(.*?)</conditionalFormatting>', sh.xml, re.S):
        ids = [int(x) for x in re.findall(r'dxfId="(\d+)"', m.group(2))]
        if any(i < len(dxi) and dxi[i] for i in ids): cf_inputs += _ranges(m.group(1))
    out = []
    for m in re.finditer(r'<c ([^>]*?)(?:/>|>(.*?)</c>)', sh.xml, re.S):
        a, body = m.group(1), m.group(2) or ''
        fm = re.search(r'<f[^>]*>(.*?)</f>', body, re.S)
        if not fm: continue
        f = html.unescape(fm.group(1))
        if not BARE.match(f) or not _single_call(f): continue
        ref = re.search(r'\br="([A-Z]+)(\d+)"', a)
        if not ref: continue
        c, r = L.colnum(ref.group(1)), int(ref.group(2))
        s = re.search(r'\bs="(\d+)"', a); s = int(s.group(1)) if s else 0
        locked, fill = xfs[s] if s < len(xfs) else (True, None)
        if not locked or (fill and CHK.is_input_blue(fill)): continue
        if any(c1 <= c <= c2 and r1 <= r <= r2 for c1, r1, c2, r2 in cf_inputs): continue
        out.append(('%s%d' % (ref.group(1), r), f))
    return out


def _label_px(p, text):
    """the same estimate --layout uses (wss_layout.label_px) with the Label's own font."""
    try: st = json.loads(p.get('style') or '{}')
    except ValueError: st = {}
    f = st.get('font') or {}
    try: size = float(f.get('size') or 12)
    except (TypeError, ValueError): size = 12
    try: bold = int(f.get('weight') or 400) >= 600
    except (TypeError, ValueError): bold = False
    return L.label_px(text, size, bold)


def check(path, book, err, warn):
    on_grid, shown = CHK.shown_ranges(book)
    # 1 cube reads wrapped in N() / &"" (2026-11-23: every shown cube read is the bare Jedox formula)
    for sn, sh in book['sheets'].items():
        hits = [(ref, f) for ref, f in wrapped_reads(book, sn) if CHK.visible_cell(book, sn, ref, shown)]
        if hits:
            err.append('%d cube read(s) on %s are wrapped in N() / &"" (%s) - Jedox no longer sees them as cube cells: no data '
                       'insights, drill-through, drill by or write-back; write the bare PALO.DATAC(...) - a read-only cell is '
                       'protected by its locked cell style' % (len(hits), sn, ', '.join(r for r, _ in hits[:6]) + (' …' if len(hits) > 6 else '')))
    # 2 duplicate zindex
    for sn, sh in book['sheets'].items():
        zs = re.findall(r'key="zindex[^"]*"><vt_value><vt_number>([-\d.]+)<', sh.emb or '')
        d = sorted({z for z in zs if zs.count(z) > 1})
        if d:
            err.append('sheet %s: elements share zindex %s - frames render as grey lines; run any wss_edit.py operation (it renumbers)'
                       % (sn, ', '.join(d)))
    # 3 text that does not fit
    for sn, sh in book['sheets'].items():
        g = sh.canvas()
        if not g: continue
        by = {L.el_name(p): p for _, p in sh.elements}
        for c, _ in L.iter_cells(g):
            p = by.get(c.get('name')); kind = c.get('kind'); w = L.num(c.get('width'))
            if not p or not w: continue
            try: d = json.loads(p.get('data') or '{}')
            except ValueError: d = {}
            if kind == 'Button':
                t = d.get('label') or p.get('label')
                need = L.text_px(t, 'button') if t else 0
                if t and need > w + 4:
                    err.append('canvas %s: Button %s says "%s" (~%d px) but is %d px wide - the label is cut; --layout sizes buttons '
                               'from their text (7.3 px per character + 24)' % (sn, c.get('name'), L.text_show(t), need, w))
            elif kind == 'Label':
                t = d.get('text') or p.get('text')
                need = _label_px(p, t) if t else 0
                if t and need > w + 8:
                    warn.append('canvas %s: Label %s "%s" needs ~%d px, its cell is %d - it is cut off or wraps; shorten it'
                                % (sn, c.get('name'), L.text_show(t)[:40], need, w))
            elif kind == 'kpi':
                t = p.get('com1_lbl') or d.get('com1_lbl')
                if t and L.caption_len(t) > L.caption_max_chars(w):
                    warn.append('canvas %s: KPI %s caption is ~%d characters with the variance and value, a %d px card holds %d - it '
                                'wraps; shorten the label, put the period in the KPI row heading or the card POV' % (sn, c.get('name'), L.caption_len(t), w, L.caption_max_chars(w)))
    ss = []
    if 'xl/sharedStrings.xml' in book['z'].namelist():
        x = book['z'].read('xl/sharedStrings.xml').decode('utf8')
        ss = [html.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>', si, re.S))) for si in re.findall(r'<si>(.*?)</si>', x, re.S)]
    for sheet, c1, r1, c2, r2 in shown:
        sh = book['sheets'][sheet]
        merged = [L.parse_range(m)[1:] for m in re.findall(r'<mergeCell ref="([^"]+)"', sh.xml) if L.parse_range(m)]
        long_ = []
        for m in re.finditer(r'<c ([^>]*?)(?:/>|>(.*?)</c>)', sh.xml, re.S):
            a, body = m.group(1), m.group(2) or ''
            ref = re.search(r'\br="([A-Z]+)(\d+)"', a)
            if not ref: continue
            c, r = L.colnum(ref.group(1)), int(ref.group(2))
            if not (c1 <= c <= c2 and r1 <= r <= r2): continue
            t = None
            if re.search(r'\bt="s"', a):
                v = re.search(r'<v>(\d+)</v>', body)
                if v and int(v.group(1)) < len(ss): t = ss[int(v.group(1))]
            else:
                fm = re.search(r'<f[^>]*>"((?:[^"]|"")*)"</f>', html.unescape(body))
                if fm: t = fm.group(1)
            if not t: continue
            span = next((mm for mm in merged if mm[0] <= c <= mm[2] and mm[1] <= r <= mm[3]), None)
            cw = sum(sh.col_px(x) for x in range(span[0], span[2] + 1)) if span else sh.col_px(c)
            need = int(len(t) * L.PX_PER_CHAR['table']) + 10
            if cw and need > cw + 4: long_.append('%s%d' % (ref.group(1), r))
        if long_:
            warn.append('frame range %s!%s%d:%s%d: %d text(s) wider than their column (%s) - widen the column or shorten the text, '
                        'a table never wraps' % (sheet, L.colname(c1), r1, L.colname(c2), r2, len(long_), ', '.join(long_[:6])))


# ================================================================== speed and write safety (fix pass 2026-11-17)
# Sources: the Jedox Cook Book web-report-performance (traffic lights RED / ORANGE / YELLOW / BLUE /
# GREEN as the 2021 cook book rates them; [Untraced] = a field value, not a Jedox rule) and cookbook-paging-large-dimensions.
# Every finding here is a WARN (or an INFO line): wss_check_all.py row 7 "Speed" fails each one, and each one is fixed or
# justified in the brief. None of them may become an ERROR - the bundled skeletons carry several on purpose.
EL_MAX = 50            # PALO.EL cells: the skeletons use 0, 40 and 41; OPEX_Forecast's 351 is the case the cook book means
FILE_KB = 100          # cook book: >= 100 KB is a suspect, ~40 KB is normal [Untraced]
IMAGE_KB = 400         # cook book: a logo of ~400 KB or more delays opening
SHEETS_BASE = 4        # canvas + table + chart + Parameter: 5 of the 11 skeletons; one more per widget sheet (Non-negotiable 17)
DIM_ROWS = 1000        # a DynaRange that can list more rows than this without a PALO.SORT limit -> paging
TRIO = {'input', 'adjustment', 'adjusted'}   # decision 2: <Cube>_measure holds Input (N), Adjustment (N), Adjusted (C)
ROOT_RX = re.compile(r'^\s*(all|total|totals|alle|gesamt|tous|toutes|tout|todos|todas|todo|tutti|tutte|totale|totaal|totalt|summe)\b', re.I)
TIMEWORD_RX = re.compile(r'month|year|period|quarter|monat|jahr|quartal|mois|ann[ée]e|trimestre|\bmes|año|anno|mese|maand|jaar|kwartaal|'
                         r'time|zeit|date|datum|fecha|calendar|kalender', re.I)
CALL_RX = re.compile(r'(?<![\w.])(?:_xll\.)?(PALO\.(?:DATAC|DATAV|DATA|SETDATAIF|SETDATA_BULK|SETDATA))\s*\(', re.I)


def _split_args(s, i):
    """s[i] is the opening '(' of a call -> (top-level arguments as raw strings, index after the closing ')')."""
    args, cur, depth, q, j = [], [], 0, False, i
    while j < len(s):
        ch = s[j]
        if q:
            cur.append(ch)
            if ch == '"':
                if j + 1 < len(s) and s[j + 1] == '"': cur.append('"'); j += 1
                else: q = False
        elif ch == '"': q = True; cur.append(ch)
        elif ch in '({':
            depth += 1
            if depth > 1: cur.append(ch)
        elif ch in ')}':
            depth -= 1
            if depth == 0:
                args.append(''.join(cur).strip()); return args, j + 1
            cur.append(ch)
        elif ch == ',' and depth == 1:
            args.append(''.join(cur).strip()); cur = []
        else: cur.append(ch)
        j += 1
    args.append(''.join(cur).strip())
    return args, j


def palo_calls(f):
    """[(FUNCTION, [args])] for every PALO.DATA / DATAC / DATAV / SETDATA / SETDATAIF / SETDATA_BULK call in formula f."""
    out = []
    for m in CALL_RX.finditer(f or ''):
        if f[:m.start()].count('"') % 2: continue   # inside a string literal
        args, _ = _split_args(f, m.end() - 1)
        out.append((m.group(1).upper(), args))
    return out


def _lit(a):
    """the literal value of an argument ("Budget" -> Budget, 311710 -> 311710), or None for a reference / expression."""
    a = (a or '').strip()
    m = re.fullmatch(r'"((?:[^"]|"")*)"', a)
    if m: return m.group(1).replace('""', '"')
    if re.fullmatch(r'-?\d+(\.\d+)?', a): return a
    return None


def _strip_strings(f): return re.sub(r'"(?:[^"]|"")*"', '""', f or '')


def _cells(book, sheet):
    """[(ref, col, row, formula or None, attrs, body)] for every <c> of SHEET (cached)."""
    cache = book.setdefault('_cells', {})
    if sheet not in cache:
        out = []
        for m in re.finditer(r'<c ([^>]*?)(?:/>|>(.*?)</c>)', book['sheets'][sheet].xml, re.S):
            a, body = m.group(1), m.group(2) or ''
            ref = re.search(r'\br="([A-Z]+)(\d+)"', a)
            if not ref: continue
            fm = re.search(r'<f[^>]*>(.*?)</f>', body, re.S)
            out.append(('%s%s' % (ref.group(1), ref.group(2)), L.colnum(ref.group(1)), int(ref.group(2)),
                        html.unescape(fm.group(1)) if fm else None, a, body))
        cache[sheet] = out
    return cache[sheet]


def _shared(book):
    if '_ss' not in book:
        ss = []
        if 'xl/sharedStrings.xml' in book['z'].namelist():
            x = book['z'].read('xl/sharedStrings.xml').decode('utf8')
            ss = [html.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>', si, re.S))) for si in re.findall(r'<si>(.*?)</si>', x, re.S)]
        book['_ss'] = ss
    return book['_ss']


def _names(book):
    """[(name, sheet scope or None, refers-to text)] of the workbook's defined names."""
    if '_names' not in book:
        out = []
        for m in re.finditer(r'<definedName ([^>]*)>([^<]*)</definedName>', book['wb']):
            nm = re.search(r'\bname="([^"]+)"', m.group(1)); ls = re.search(r'localSheetId="(\d+)"', m.group(1))
            if not nm: continue
            scope = book['order'][int(ls.group(1))] if ls and int(ls.group(1)) < len(book['order']) else None
            out.append((html.unescape(nm.group(1)), scope, html.unescape(m.group(2))))
        book['_names'] = out
    return book['_names']


def _name_range(book, name, sheet):
    """a defined name -> (sheet, c1, r1, c2, r2), ('lit', text) for a literal name, or None."""
    for nm, scope, ref in _names(book):
        if nm != name or (scope and scope != sheet): continue
        lit = _lit(ref.lstrip('='))
        if lit is not None: return ('lit', lit)
        r = L.parse_range(ref)
        if r and (r[0] or sheet) in book['sheets']: return ((r[0] or sheet),) + r[1:]
    return None


def _cell_text(book, sheet, c, r):
    """the literal text a cell holds today (shared / inline string, or a formula that is one string literal), or None."""
    if sheet not in book['sheets']: return None
    for ref, cc, rr, f, a, body in _cells(book, sheet):
        if cc != c or rr != r: continue
        if f is not None:
            return _lit(f.lstrip('='))
        v = re.search(r'<v>(.*?)</v>', body, re.S)
        if re.search(r'\bt="s"', a) and v and v.group(1).strip().isdigit():
            ss = _shared(book); i = int(v.group(1))
            return ss[i] if i < len(ss) else None
        t = re.search(r'<t[^>]*>(.*?)</t>', body, re.S)
        if t: return html.unescape(t.group(1))
        return html.unescape(v.group(1)) if v else None
    return None


def dynaranges(book):
    """[dict(sheet, name, dir 0 = vertical / 1 = horizontal, area (c1, r1, c2, r2), ss subset formula, hb)] of every DynaRange."""
    if '_dyn' not in book:
        out = []
        for sn, sh in book['sheets'].items():
            for _, p in sh.elements:
                if p.get('type') != 'hb': continue
                try: hb = json.loads(p.get('hbdata') or '{}')
                except ValueError: hb = {}
                src = hb.get('src')
                if isinstance(src, list) and len(src) == 4 and all(isinstance(x, (int, float)) for x in src):
                    area = tuple(int(x) for x in src)
                else:
                    rr = L.parse_range(p.get('lctn'))
                    if not rr: continue
                    area = rr[1:]
                try: d = int(hb.get('dir') or 0)
                except (TypeError, ValueError): d = 0
                out.append({'sheet': sn, 'name': p.get('id') or L.el_name(p) or 'DynaRange', 'dir': d, 'area': area,
                            'ss': hb.get('ss_func') or '', 'hb': hb})
        book['_dyn'] = out
    return book['_dyn']


def _inside(c, r, area): return area[0] <= c <= area[2] and area[1] <= r <= area[3]
def _meets(a, b): return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]
def _contains(a, b): return a[0] <= b[0] and a[1] <= b[1] and a[2] >= b[2] and a[3] >= b[3]
def _strictly_in(a, b): return b[0] < a[0] and b[1] < a[1] and a[2] < b[2] and a[3] < b[3]   # a inside b, no shared edge (KB nesting)
def _crosses(a, b):   # one area a column band, the other a row band, each reaching past the other on both sides (KB basic pattern)
    return (b[0] < a[0] and a[2] < b[2] and a[1] < b[1] and b[3] < a[3]) or (a[0] < b[0] and b[2] < a[2] and b[1] < a[1] and a[3] < b[3])
def _span(d):
    c1, r1, c2, r2 = d['area']
    return ('rows %d-%d' % (r1, r2)) if d['dir'] == 0 else ('columns %s-%s' % (L.colname(c1), L.colname(c2)))


def _input_flags(book, sheet):
    """(locked/fill per style, conditional-format input ranges) - the same input test as bare_reads."""
    if '_xfs' not in book: book['_xfs'] = _xf_info(book['styles']); book['_dxi'] = _dxf_input(book['styles'])
    cf = []
    for m in re.finditer(r'<conditionalFormatting [^>]*sqref="([^"]+)"[^>]*>(.*?)</conditionalFormatting>', book['sheets'][sheet].xml, re.S):
        ids = [int(x) for x in re.findall(r'dxfId="(\d+)"', m.group(2))]
        if any(i < len(book['_dxi']) and book['_dxi'][i] for i in ids): cf += _ranges(m.group(1))
    return book['_xfs'], cf


def input_cells(book, sheet):
    """{ref: formula} of the cells on SHEET that write into the cube when typed into: one bare PALO.DATA(C) call in a cell
    that is unlocked, filled input blue or covered by an input conditional format."""
    xfs, cf = _input_flags(book, sheet)
    out = {}
    for ref, c, r, f, a, body in _cells(book, sheet):
        if not f or not BARE.match(f) or not _single_call(f): continue
        s = re.search(r'\bs="(\d+)"', a); s = int(s.group(1)) if s else 0
        locked, fill = xfs[s] if s < len(xfs) else (True, None)
        if (not locked) or (fill and CHK.is_input_blue(fill)) or any(c1 <= c <= c2 and r1 <= r <= r2 for c1, r1, c2, r2 in cf):
            out[ref] = f
    return out


def _roles(book):
    """{sheet: set(roles)}: canvas, a component (DynaRange, chart, widget, frame, image), shown on a canvas, target of a
    defined name, or read by a formula / element on another sheet. A hidden sheet with none of them has no role."""
    roles = {sn: set() for sn in book['sheets']}
    for sn, sh in book['sheets'].items():
        g = sh.canvas()
        if g:
            roles[sn].add('canvas')
            for c, _ in L.iter_cells(g):
                if c.get('sheet') in roles: roles[c['sheet']].add('shown')
        for _, p in sh.elements:
            if p.get('type') in ('hb', 'dchart', 'chart', 'widget', 'frame', 'img'): roles[sn].add(p.get('type'))
    for nm, scope, ref in _names(book):
        m = re.match(r"=?'?([^'!]+)'?!", ref)
        if m and m.group(1) in roles: roles[m.group(1)].add('names')
    texts = {}
    for sn, sh in book['sheets'].items():
        texts[sn] = ' '.join(f for _, _, _, f, _, _ in _cells(book, sn) if f) + ' ' + ' '.join(
            v for _, p in sh.elements for v in p.values() if isinstance(v, str) and '!' in v and len(v) < 20000)
    for o in roles:
        pat = re.compile(r"(?:'%s'|(?<![\w'.])%s)!" % (re.escape(o.replace("'", "''")), re.escape(o)))
        if any(sn != o and pat.search(t) for sn, t in texts.items()): roles[o].add('read')
    return roles


def speed_checks(path, book, warn, info):
    """cookbook-web-report-performance, as WARNs with the cook-book colour; INFO for IFERROR around cube reads."""
    import os, zlib, base64
    order, state = book['order'], book['state']
    # sheets (YELLOW): one main + one Parameter sheet is the target; every sheet is loaded, hidden ones too
    roles = _roles(book)
    wsheets = [sn for sn in order if 'widget' in roles[sn]]
    idle = [sn for sn in order if state.get(sn) != 'visible' and not roles[sn]]
    # every table sits alone on its own sheet (2026-11-21: a DynaRange inserts whole rows) - one sheet per further table
    tsheets = [sn for sn in order if 'canvas' not in roles[sn] and (roles[sn] & {'hb', 'frame'})]
    limit = SHEETS_BASE + len(wsheets) + max(0, len(tsheets) - 1)
    hidden = sum(1 for sn in order if state.get(sn) != 'visible')
    if len(order) > limit or idle:
        warn.append('speed YELLOW sheets: %d sheets (%d hidden), more than the components need (%d = canvas, table, chart, Parameter%s)%s - '
                    'Jedox loads every sheet on open, hidden ones too; the target is one main sheet plus one Parameter sheet: '
                    'drop unused sheets with --drop-sheet' % (len(order), hidden, limit, (' + %d widget sheet(s)' % len(wsheets) if wsheets else '') + (' + %d further table sheet(s)' % (len(tsheets) - 1) if len(tsheets) > 1 else ''),
                                                              '; no role: %s' % ', '.join(idle[:6]) if idle else ''))
    dyn = dynaranges(book)
    for d in dyn:
        sh = book['sheets'][d['sheet']]; a = d['area']; c1, r1, c2, r2 = a
        where = '%s %s (%s!%s%d:%s%d, %s)' % ('vertical' if d['dir'] == 0 else 'horizontal', d['name'], d['sheet'], L.colname(c1), r1, L.colname(c2), r2, _span(d))
        # conditional formats inside the DynaRange that do not span its full direction (RED): cloned on every expand
        cloned = []
        for m in re.finditer(r'<conditionalFormatting [^>]*sqref="([^"]+)"', sh.xml):
            parts = [p for p in _ranges(m.group(1)) if _meets(p, a)]
            if not parts: continue
            want = set(range(r1, r2 + 1)) if d['dir'] == 0 else set(range(c1, c2 + 1))
            got = set()
            for p in parts:
                got |= set(range(max(p[1], r1), min(p[3], r2) + 1)) if d['dir'] == 0 else set(range(max(p[0], c1), min(p[2], c2) + 1))
            if got != want: cloned.append(m.group(1))
        if cloned:
            warn.append('speed RED conditional formats: %d rule range(s) inside %s cover only part of its %s (%s) - the DynaRange clones '
                        'such a rule for every generated %s; make each rule apply to the full %s of the template (one rule per range)'
                        % (len(cloned), where, 'rows' if d['dir'] == 0 else 'columns', ', '.join(cloned[:4]) + (' …' if len(cloned) > 4 else ''),
                           'row' if d['dir'] == 0 else 'column', 'rows %d-%d' % (r1, r2) if d['dir'] == 0 else 'columns %s-%s' % (L.colname(c1), L.colname(c2))))
        # HIDEROW / HIDECOLUMN inside the DynaRange (YELLOW): calculated twice
        hide = [ref for ref, c, r, f, _, _ in _cells(book, d['sheet']) if f and _inside(c, r, a) and re.search(r'\bHIDE(ROW|COLUMN)\s*\(', f, re.I)]
        if hide:
            warn.append('speed YELLOW HIDEROW/HIDECOLUMN inside %s (%s) - the DynaRange is calculated twice, with and without the hidden '
                        'rows; filter in its subset instead (a DFilter / AFilter, or a TFILTER)' % (where, ', '.join(hide[:4])))
        # autosize (BLUE) - no bundled .wss stores it; any hbdata key named auto... set to true is reported
        auto = [k for k, v in d['hb'].items() if re.search(r'auto', k, re.I) and v not in (False, 0, None, '', 'false', '0')]
        if auto:
            warn.append('speed BLUE autosize: %s sets %s - autosize slows opening and closing; set exact column widths and row heights'
                        % (where, ', '.join(auto)))
        # merged cells inside the DynaRange [Untraced]
        merged = [mm for mm in re.findall(r'<mergeCell ref="([^"]+)"', sh.xml) if L.parse_range(mm) and _meets(L.parse_range(mm)[1:], a)]
        if merged:
            warn.append('speed merged cells inside %s (%s) - avoid merges in a DynaRange [Untraced field value]; use column widths'
                        % (where, ', '.join(merged[:4])))
        # named ranges / helper cells below a vertical (right of a horizontal) DynaRange that its own formulas read (YELLOW)
        own = [d['ss']] + [f for ref, c, r, f, _, _ in _cells(book, d['sheet']) if f and _inside(c, r, a)]
        moved = []
        for f in own:
            g = _strip_strings(f)
            for nm in set(re.findall(r'(?<![\w.@$!])([A-Za-z_][\w.]*)(?![\w(!])', g)):
                rr = _name_range(book, nm, d['sheet'])
                if not rr or rr[0] != d['sheet']: continue
                if (d['dir'] == 0 and rr[2] > r2) or (d['dir'] == 1 and rr[1] > c2): moved.append('%s (%s%d)' % (nm, L.colname(rr[1]), rr[2]))
            for cm in re.finditer(r"(?<![\w!'.$])(\$?)([A-Z]{1,3})(\$?)(\d+)(?![\w(!])", g):
                c, r = L.colnum(cm.group(2)), int(cm.group(4))
                if any(_inside(c, r, o['area']) for o in dyn if o['sheet'] == d['sheet']): continue
                if (d['dir'] == 0 and r > r2) or (d['dir'] == 1 and c > c2): moved.append('%s%d' % (cm.group(2), r))
        moved = sorted(set(moved))
        if moved:
            warn.append('speed YELLOW placement: %s reads %s, which sit%s %s it on the same sheet - the expansion pushes %s, so the '
                        'DynaRange then reads the wrong cell; put named ranges %s it, best on the Parameter sheet'
                        % (where, ', '.join(moved[:4]) + (' …' if len(moved) > 4 else ''), 's' if len(moved) == 1 else '',
                           'below' if d['dir'] == 0 else 'right of', 'them down' if d['dir'] == 0 else 'them right', 'above' if d['dir'] == 0 else 'left of'))
    # nesting (KB): more than two DynaRanges in one direction, or same-direction DynaRanges whose edges cross
    for i, d in enumerate(dyn):
        same = [o for o in dyn if o is not d and o['sheet'] == d['sheet'] and o['dir'] == d['dir']]
        outer = [o for o in same if _contains(o['area'], d['area']) and o['area'] != d['area']]
        if len(outer) >= 2:
            warn.append('speed nesting: %s sits inside %s - more than two DynaRanges nested in one direction is not supported (KB)'
                        % (d['name'], ' and '.join(o['name'] for o in outer)))
        for o in same:
            if dyn.index(o) > i and _meets(o['area'], d['area']) and not _contains(o['area'], d['area']) and not _contains(d['area'], o['area']):
                warn.append('speed nesting: %s and %s on %s run in the same direction and their edges overlap - not supported (KB); nest '
                            'one fully inside the other, the one with fewer elements outside' % (d['name'], o['name'], d['sheet']))
    # PALO.EL (GREEN): its cost scales with the data functions around it
    n_el = sum(1 for sn in order for _, _, _, f, _, _ in _cells(book, sn) if f and re.search(r'PALO\.EL\(', f, re.I))
    if n_el > EL_MAX:
        warn.append('speed GREEN PALO.EL: %d cells call PALO.EL (more than %d) - remove the ones you can and re-measure; read the '
                    'element from its row / column header cell instead' % (n_el, EL_MAX))
    # file size and images (RED)
    kb = os.path.getsize(path) / 1024.0
    z = book['z']
    if kb >= FILE_KB:
        big = sorted(z.infolist(), key=lambda i: -i.compress_size)[:3]
        def what(n):
            sn = next((s for s, sh in book['sheets'].items() if sh.emb_part == n), None)
            if sn and any(p.get('type') == 'widget' for _, p in book['sheets'][sn].elements): return 'widget HTML on %s' % sn
            return sn or n.split('/')[-1]
        warn.append('speed RED file size: %.0f KB packed (the cook book treats >= %d KB as a suspect [Untraced]; ~40 KB is normal) - '
                    'largest parts: %s; strip unused libraries, images and formatted-but-empty areas, or justify it in the brief'
                    % (kb, FILE_KB, ', '.join('%s %d KB' % (what(i.filename), i.compress_size // 1024) for i in big)))
    for i in z.infolist():
        if i.filename.startswith('xl/media/') and i.file_size >= IMAGE_KB * 1024:
            warn.append('speed RED image: %s is %d KB - an image of ~%d KB or more delays opening; replace it with a small one'
                        % (i.filename, i.file_size // 1024, IMAGE_KB))
    for sn, sh in book['sheets'].items():
        for _, p in sh.elements:
            blobs = []
            if p.get('type') == 'img' and p.get('payload'):
                try: blobs.append((L.el_name(p), len(zlib.decompress(base64.b64decode(p['payload'])))))
                except Exception: blobs.append((L.el_name(p), len(p['payload']) * 3 // 4))
            if p.get('type') == 'widget':
                for b64 in re.findall(r'data:image/[\w+.-]+;base64,([A-Za-z0-9+/=]{1000,})', p.get('data') or ''):
                    blobs.append((L.el_name(p) + ' (inline image)', len(b64) * 3 // 4))
            for nm, size in blobs:
                if size >= IMAGE_KB * 1024:
                    warn.append('speed RED image: %s on %s is %d KB - an image of ~%d KB or more delays opening; replace it with a small one'
                                % (nm, sn, size // 1024, IMAGE_KB))
    # IFERROR around a cube read: an empty cell returns 0, an empty coordinate "", so the wrapper catches nothing
    ife = [(sn, ref) for sn in order for ref, _, _, f, _, _ in _cells(book, sn)
           if f and re.search(r'IFERROR\(\s*(?:N\(\s*)?(?:_xll\.)?PALO\.DATA[CV]?\s*\(', f, re.I)]
    if ife:
        info.append('IFERROR around a cube read in %d cell(s) (%s) - PALO.DATA* returns 0 for an empty cell and "" for an empty '
                    'coordinate, never an error, so the wrapper costs time on every cell and catches nothing; keep it only where a '
                    'coordinate comes from free text or a variable that can name a missing element'
                    % (len(ife), ', '.join('%s!%s' % x for x in ife[:4]) + (' …' if len(ife) > 4 else '')))


def _plan_schema(plan):
    if not isinstance(plan, dict): return {}, {}
    sch = plan.get('schema') if isinstance(plan.get('schema'), dict) else plan
    return {k: v for k, v in sch.items() if isinstance(v, list)}, plan


def plan_checks(book, plan, warn):
    """write safety from the brief and the live schema (plan.json or a schema file, or None):
       splash guard - an input cell or a guarded write that targets a top root of a non-Month dimension;
       Adjusted - read-only reads that take Input, or leave the measure dimension to its Default Read (Input);
       paging - a DynaRange over a dimension that can return more than ~1,000 rows without a PALO.SORT limit."""
    schema, plan = _plan_schema(plan)
    timedims = {d for d in schema if TIMEWORD_RX.search(d)}
    where_el = {}
    for d, els in schema.items():
        for e in els: where_el.setdefault(str(e), d)
    dyn = dynaranges(book)

    def is_root(v):
        # a top root is named All … / Total … (EN, DE, FR, ES, IT, NL); never one of a Month / time dimension
        if v is None or not ROOT_RX.match(v) or TIMEWORD_RX.search(v): return False
        return where_el.get(v) not in timedims

    def value_of(arg, sheet):
        lit = _lit(arg)
        if lit is not None: return lit
        a = arg.strip()
        m = re.fullmatch(r"(?:'?([^'!]+)'?!)?\$?([A-Z]{1,3})\$?(\d+)", a)
        if m:
            sn = m.group(1) or sheet; c, r = L.colnum(m.group(2)), int(m.group(3))
            if any(o['sheet'] == sn and _inside(c, r, o['area']) for o in dyn): return None   # a DynaRange fills it at runtime
            return _cell_text(book, sn, c, r)
        if re.fullmatch(r'[A-Za-z_][\w.]*', a):
            rr = _name_range(book, a, sheet)
            if rr and rr[0] == 'lit': return rr[1]
            if rr and rr[1:3] == rr[3:5]: return _cell_text(book, rr[0], rr[1], rr[2])
        return None

    # splash guard
    hits = []
    for sn in book['order']:
        ins = input_cells(book, sn)
        for ref, c, r, f, _, _ in _cells(book, sn):
            if not f: continue
            for fn, args in palo_calls(f):
                # KB: SETDATA(Value, Splash, [Check Splash Thr,] Server/Database, Cube, coordinates...); SETDATAIF adds Condition first
                if fn in ('PALO.DATA', 'PALO.DATAC') and ref in ins: coords = args[2:]
                elif fn in ('PALO.SETDATA', 'PALO.SETDATAIF'):
                    k = 2 if fn == 'PALO.SETDATA' else 3
                    if len(args) > k and re.fullmatch(r'(TRUE|FALSE)(\(\))?|[01]', args[k].strip(), re.I): k += 1
                    coords = args[k + 2:]
                else: continue
                roots = sorted({v for v in (value_of(x, sn) for x in coords) if is_root(v)})
                if roots: hits.append('%s!%s (%s)' % (sn, ref, ', '.join(roots[:2])))
    if hits:
        warn.append('splash guard: %d input or write cell(s) target a top root of a non-Month dimension: %s - one entry on an EMPTY '
                    'consolidation creates a base cell under every child (potentially millions); make only base cells input, or a '
                    'consolidation whose base count is small and already holds data (SKILL.md, planning input)'
                    % (len(hits), ', '.join(hits[:4]) + (' …' if len(hits) > 4 else '')))
    if not schema: return
    # Adjusted: the full figure of a cube with the adjustment layer
    mdims = [d for d, els in schema.items() if TRIO <= {str(e).strip().lower() for e in els}]
    tdims = plan.get('target_dims') if isinstance(plan.get('target_dims'), list) else []
    cubes = {str(v) for v in (plan.get('cube_map') or {}).values()} if isinstance(plan.get('cube_map'), dict) else set()
    for md in mdims:
        pos = tdims.index(md) if md in tdims else None
        took, left = [], []
        for sn in book['order']:
            ins = input_cells(book, sn)
            for ref, c, r, f, _, _ in _cells(book, sn):
                if not f or ref in ins: continue
                for fn, args in palo_calls(f):
                    if fn not in ('PALO.DATA', 'PALO.DATAC', 'PALO.DATAV') or len(args) < 3: continue
                    cube = _lit(args[1])
                    if cube is not None and cubes and cube not in cubes: continue
                    coords = args[2:]
                    if pos is not None and len(coords) == len(tdims):
                        v = _lit(coords[pos])
                        if coords[pos].strip() in ('', '""'): left.append('%s!%s' % (sn, ref))
                        elif v is not None and v.lower() == 'input': took.append('%s!%s' % (sn, ref))
                    elif pos is None and any((_lit(x) or '').lower() == 'input' for x in coords):
                        took.append('%s!%s' % (sn, ref))
        for sn, sh in book['sheets'].items():
            for _, p in sh.elements:
                if p.get('type') != 'kpi': continue
                for k, v in p.items():
                    if not k.endswith('_viewxml'): continue
                    for sd in re.findall(r'<subsetDef\b[^>]*>(.*?)</subsetDef>', v, re.S):
                        dm = re.search(r'<dimension\b([^>]*)>([^<]*)</dimension>', sd)
                        if not dm or html.unescape(dm.group(2)) != md: continue
                        dflt = re.search(r'default="(\w+)"', dm.group(1))
                        bm = re.search(r'<basic>(.*?)</basic>', sd, re.S)
                        el = html.unescape(bm.group(1)).split(';')[0].strip().strip('"').split('\\')[-1] if bm else ''
                        if dflt and dflt.group(1).lower() == 'true': left.append('KPI %s %s' % (L.el_name(p), k.split('_')[0]))
                        elif el.lower() == 'input': took.append('KPI %s %s' % (L.el_name(p), k.split('_')[0]))
        if took:
            warn.append('Adjusted: %d read-only cube read(s) take "Input" of %s (%s) - Input is the entry layer and the Default Read; '
                        'a report shows the full figure: pin "Adjusted" (Input + Adjustment). Only light-blue input cells write into Input'
                        % (len(took), md, ', '.join(took[:4]) + (' …' if len(took) > 4 else '')))
        if left:
            warn.append('Adjusted: %d cube read(s) leave %s to its Default Read, which is Input (%s) - pin "Adjusted" explicitly'
                        % (len(left), md, ', '.join(left[:4]) + (' …' if len(left) > 4 else '')))
    # paging: a DynaRange over a large dimension without a limit
    sizes = {}
    for d, els in schema.items(): sizes[d] = len(els)
    for d, n in ((plan.get('dim_sizes') or {}).items() if isinstance(plan.get('dim_sizes'), dict) else []):
        try: sizes[d] = max(sizes.get(d, 0), int(n))
        except (TypeError, ValueError): pass
    for d in dyn:
        for dim, _, _ in CHK.subset_lists(d['ss']):
            if sizes.get(dim, 0) <= DIM_ROWS: continue
            sm = re.search(r'PALO\.SORT\s*\(', d['ss'], re.I)
            limited = False
            if sm:
                sargs, _ = _split_args(d['ss'], sm.end() - 1)
                limited = len(sargs) > 7 and sargs[7].strip() not in ('', '""')
            if not limited:
                warn.append('paging: %s on %s lists %s, which has %d elements, with no PALO.SORT limit - a DynaRange over thousands of '
                            'elements is slow (cook book RED); page it (references/paging-large-dimensions.md) or let the user search'
                            % (d['name'], d['sheet'], dim, sizes[dim]))


# ------------------------------------------------------------------ Month shape (2026-11-17, fe2)
# Models since 2026-11-17 build Month as Year > Quarter > Month (build-model v5.2, module model-time-dimension);
# older models are Year > Month. On the new shape the children of a year are its QUARTERS: anything that wants "the 12
# months of a year" must take the base months, and the Month tree ComboBox must keep the quarters (a hidden quarter
# orphans its months). Every finding is a WARN, and only when the plan / schema shows quarters.
_FN_RX = {k: re.compile(r'(?<![\w.])(?:_xll\.)?(PALO\.%s)\s*\(' % k, re.I) for k in ('ECHILD', 'ECHILDCOUNT', 'SUBSET', 'HFILTER', 'TFILTER')}
_YEARISH = re.compile(r'(?i)year|jahr|ann[ée]e|año|anno|jaar|LEFT\([^()]*,\s*4\s*\)|@varMonth\b')
_SAMPLE = {'year': '2026', 'quarter': '2026-Q1', 'month': '2026-01', 'ytd': '2026-01_YTD', 'fiscal': 'FY2026'}


def _fcalls(f, key):
    out = []
    for m in _FN_RX[key].finditer(f or ''):
        if f[:m.start()].count('"') % 2: continue
        args, _ = _split_args(f, m.end() - 1)
        out.append(args)
    return out


def _keeps(regex, el):
    """does a TFILTER regex keep the element? (Perl read as Python; None when Python cannot read the pattern)"""
    try: return re.search(regex, el) is not None
    except re.error: return None


def month_shape(plan):
    """(levels, time dimension names) from a plan.json / schema file (wss_ops.month_levels), or (None, set())."""
    import wss_ops as O
    lv = O.month_levels(plan) if isinstance(plan, dict) else None
    names = {'month'}
    if isinstance(plan, dict):
        sch = plan.get('schema') if isinstance(plan.get('schema'), dict) else plan
        for d, els in sch.items():
            if isinstance(els, list) and any(isinstance(e, str) and (O.MONTH_RX.match(e) or O.QUARTER_RX.match(e)) for e in els): names.add(d.lower())
        for c in plan.get('cubes') or []:   # a model plan: the cubes' Month dimension
            for d in (c.get('dimensions') or []) if isinstance(c, dict) else []:
                if isinstance(d, str) and d.lower() in ('month', 'period', 'time'): names.add(d.lower())
    return lv, names


def month_checks(book, plan, warn):
    """WARN 'month tree:' on a Year > Quarter > Month model: PALO.ECHILD of a year, a subset that lists Month from a
    year with no base-month filter (cells, DynaRanges), a Month ComboBox whose regex hides the quarters, and a
    @variable of a Month tree ComboBox (it can now hold a quarter) suffixed with _YTD / _YTG."""
    import wss_ops as O
    lv, tnames = month_shape(plan)
    if not lv or 'quarter' not in lv or 'month' not in lv: return
    def is_time(arg, sheet):
        v = _lit(arg)
        if v is None:
            m = re.fullmatch(r"(?:'?([^'!]+)'?!)?\$?([A-Z]{1,3})\$?(\d+)", (arg or '').strip())
            if m: v = _cell_text(book, m.group(1) or sheet, L.colnum(m.group(2)), int(m.group(3)))
        return v is not None and v.strip().lower() in tnames
    def yearish(arg, sheet):
        a = (arg or '').strip()
        v = _lit(a)
        if v is None:
            m = re.fullmatch(r"(?:'?([^'!]+)'?!)?\$?([A-Z]{1,3})\$?(\d+)", a)
            if m: v = _cell_text(book, m.group(1) or sheet, L.colnum(m.group(2)), int(m.group(3)))
        if v is not None: return bool(re.fullmatch(r'(FY)?\d{4}', v.strip()))
        if re.search(r'(?i)-Q|"Q[1-4]', a): return False
        return bool(_YEARISH.search(a))
    def base_filtered(sub_args):
        """a TFILTER that keeps only months, or only quarters, is a deliberate choice; one that keeps both (the Month
        tree regex) or none is not"""
        for a in sub_args:
            for t in _fcalls(a, 'TFILTER'):
                rx = _lit(t[0]) if t else None
                if rx is None: return True   # a computed regex: cannot tell, assume it is meant
                k_m, k_q = _keeps(rx, _SAMPLE['month']), _keeps(rx, _SAMPLE['quarter'])
                if k_m is None or not (k_m and k_q): return True   # it chooses months or quarters on purpose
        return False
    def months_from_year(f, sheet):
        """a PALO.SUBSET on Month whose HFILTER starts at a year, without levels / hide and without a base-month TFILTER"""
        for sa in _fcalls(f, 'SUBSET'):
            if len(sa) < 2 or not is_time(sa[1], sheet): continue
            for a in sa[2:]:
                for h in _fcalls(a, 'HFILTER'):
                    if not h or not yearish(h[0], sheet): continue
                    if any(len(h) > i and h[i].strip() not in ('', '0') for i in (3, 7, 8)): continue   # hide / levels chosen
                    if not base_filtered(sa): return h[0]
        return None
    echild, subsets, combos, ytd = [], [], [], []
    tree_vars = set()
    for sn, sh in book['sheets'].items():
        for _, p in sh.elements:
            if p.get('formel_type') != 'ComboBox': continue
            ds = p.get('dsrc') or ''
            sa = (_fcalls(ds, 'SUBSET') or [[]])[0]
            if len(sa) < 2 or not is_time(sa[1], sn) or 'HFILTER' not in ds.upper() or 'PICKLIST' in ds.upper(): continue
            try: tv = (json.loads(p.get('data') or '{}').get('tvar') or '')
            except ValueError: tv = ''
            tv = tv or (re.findall(r'@(\w+)', p.get('trgt') or '') or [''])[0]
            if tv: tree_vars.add(tv.lstrip('@'))
            for t in _fcalls(ds, 'TFILTER'):
                rx = _lit(t[0]) if t else None
                if rx and _keeps(rx, _SAMPLE['month']) and _keeps(rx, _SAMPLE['quarter']) is False:
                    combos.append('%s (%s)' % (L.el_name(p), rx))
    for sn, sh in book['sheets'].items():
        forms = [(ref, f) for ref, _, _, f, _, _ in _cells(book, sn) if f]
        forms += [('%s %s' % (L.el_name(p) or p.get('type'), k), v) for _, p in sh.elements if p.get('formel_type') != 'ComboBox'
                  for k, v in p.items() if isinstance(v, str) and v.startswith('=') and len(v) < 20000]
        for d in dynaranges(book):
            if d['sheet'] != sn or not d['ss']: continue
            hb = d['hb']
            try: lvl = int(hb.get('level') or 0)
            except (TypeError, ValueError): lvl = 0
            if hb.get('drill') and lvl >= 3: continue   # a deliberate Year > Quarter > Month tree
            y = months_from_year(d['ss'], sn)
            if y: subsets.append('%s on %s (HFILTER %s)' % (d['name'], sn, y))
        for ref, f in forms:
            for e in _fcalls(f, 'ECHILD') + _fcalls(f, 'ECHILDCOUNT'):
                if len(e) >= 3 and is_time(e[1], sn) and yearish(e[2], sn): echild.append('%s!%s' % (sn, ref))
            if 'SUBSET' in f.upper():
                y = months_from_year(f, sn)
                if y: subsets.append('%s!%s (HFILTER %s)' % (sn, ref, y))
            for v in tree_vars:   # a formula that tells quarters apart ("Q") handles them itself
                if re.search(r'@%s\s*&\s*"_?(YTD|YTG)"' % re.escape(v), f) and '"Q"' not in f: ytd.append('%s!%s' % (sn, ref))
    rx_base = O.BASE_MONTH_REGEX
    if echild:
        warn.append('month tree: %d formula(s) take PALO.ECHILD / ECHILDCOUNT of a year on Month (%s) - on this Year > Quarter > Month '
                    'dimension the children of a year are its quarters, not its months: build the 12 months as LEFT(<year>,4)&"-01" … '
                    '"-12", or list them with PALO.TFILTER("%s",1,TRUE) (SKILL.md, Every number follows the selection)'
                    % (len(set(echild)), ', '.join(sorted(set(echild))[:4]) + (' …' if len(set(echild)) > 4 else ''), rx_base))
    if subsets:
        warn.append('month tree: %d subset(s) list Month from a year with no base-month filter (%s) - on Year > Quarter > Month that '
                    'gives the quarters (and every month under them), not the 12 months: add PALO.TFILTER("%s",1,TRUE) for the months, '
                    'or make it a drillable Year > Quarter > Month tree (DynaRange drill true, level 3)'
                    % (len(subsets), ', '.join(subsets[:3]) + (' …' if len(subsets) > 3 else ''), rx_base))
    if combos:
        warn.append('month tree: Month ComboBox %s hides the quarters - their months lose their parent in the Year > Quarter > Month '
                    'tree; keep yyyy-Qn and hide only YTD / YTG / fiscal / ~ / -00 (wss_edit.py --month-filter)' % ', '.join(combos[:3]))
    if ytd:
        warn.append('month tree: %d formula(s) append _YTD / _YTG to a variable the Month tree sets (%s) - the tree can select a '
                    'quarter now, and yyyy-Qn_YTD does not exist: take the quarter\'s last month (LEFT(v,4)&"-"&TEXT(RIGHT(v,1)*3,"00")) '
                    'or the year for a quarter' % (len(set(ytd)), ', '.join(sorted(set(ytd))[:4])))


# ------------------------------------------------------------------ time keys (2.0.0, fix 2)
# A Strategic_WFP retarget (2026-11-18) kept the skeleton's yyyy-MM keys (W2&"-01") and "#_Month" on a model whose
# time dimension is "Time" with Jan 2026 / Q1 2026 elements: about 120 #VALUE! cells and no warning. These are ERRORs
# now, whenever --schema shows the time naming (wss_time.detect).
_ISO_KEY = re.compile(r'"((?:19|20)\d\d-(?:0[1-9]|1[0-2]|Q[1-4])(?:_YTD|_YTG)?)"')
_BUILT_KEY = re.compile(r'&\s*"(-(?:0[1-9]|1[0-2]|Q[1-4])|_YTD|_YTG|_QTD)"')
_ATTR_CUBE = re.compile(r'"#_([^"#]+)"')
_ATTR_OK = {'language', 'translations', 'translation', 'languages'}


def _formula_texts(book):
    """(where, formula text) for every cell formula and every formula-bearing element property."""
    for sn, sh in book['sheets'].items():
        for m in re.finditer(r'<c [^>]*?\br="([A-Z]+\d+)"[^>]*>(?:(?!</c>).)*?<f[^>]*>(.*?)</f>', sh.xml, re.S):
            yield '%s!%s' % (sn, m.group(1)), html.unescape(m.group(2))
        for _, p in sh.elements:
            nm = p.get('formel_name') or p.get('kpi_name') or p.get('dchart_name') or p.get('widget_name') or p.get('name') or '?'
            for k, v in p.items():
                if isinstance(v, str) and k == 'hbdata':   # a DynaRange: its subset sits JSON-escaped in hbdata (2026-11-23)
                    try: hb = json.loads(v.replace('&quot;', '"'))
                    except ValueError: hb = None
                    if isinstance(hb, dict):
                        for k2, v2 in hb.items():
                            if isinstance(v2, str) and 'PALO' in v2: yield '%s/%s.%s.%s' % (sn, nm, k, k2), v2
                        continue
                if isinstance(v, str) and k not in ('payload', 'src', 'grid') and ('PALO' in v or v.startswith('=') or '&' in v):
                    yield '%s/%s.%s' % (sn, nm, k), v.replace('&quot;', '"')


def _classes(rx):
    """the character classes [...] of a regex (escapes respected): [(class text, negated, body)]."""
    out, i = [], 0
    while i < len(rx):
        ch = rx[i]
        if ch == '\\': i += 2; continue
        if ch == '[':
            j = i + 1; neg = j < len(rx) and rx[j] == '^'
            if neg: j += 1
            k = j
            if k < len(rx) and rx[k] == ']': k += 1
            while k < len(rx) and rx[k] != ']':
                if rx[k] == '\\': k += 1
                k += 1
            out.append((rx[i:k + 1], neg, rx[j:k])); i = k + 1; continue
        i += 1
    return out


def _word_class(body):
    """the words a class was meant to list ("2023,2024", "~,Unassigned", "Marketing Expenses") - None for a real
    character class (a-z, 0-9, ~, \d, single characters)."""
    if '[:' in body: return None   # a POSIX class [:digit:] - Python reads it otherwise
    b = re.sub(r'\\.', '', body)
    if re.search(r'[A-Za-z0-9]-[A-Za-z0-9]', b): return None   # a range: a deliberate class
    toks = [t for t in re.split(r'[,|]', b) if t != '']
    if not any(re.search(r'[A-Za-z0-9]{2}', t) for t in toks): return None   # words: two letters / digits in a row
    if len(toks) < 2 and len(set(b)) == len(b): return None      # one run of distinct characters ("abc") may be meant
    return toks


def regex_checks(book, plan, info):
    """3.0.0 (C23) INFO regex: (information, never a FAIL - templates are built and edited by hand, the filter may be the
    builder's choice; the user decides, by a prompt or by hand) a PALO.TFILTER character class written as a word list - [^2023,2024] keeps every element
    with ANY character other than 2, 0, 3, 4 and the comma: it drops 2023 and 2024, but also every element made of those
    characters only (2030, 2024 ... "2002"), and keeps "2023 " - it is not "everything but 2023 and 2024". Judged against
    the live elements of the subset's dimension (--schema): reported only when it drops an element it does not list, or
    keeps one it lists; the fix is a look-ahead ^(?!(2023|2024)$). Without the dimension's elements nothing is said."""
    sch = _plan_schema(plan)[0] if isinstance(plan, dict) else {}
    if not sch: return
    lc = {str(k).lower(): v for k, v in sch.items() if isinstance(v, list)}
    seen = {}
    for where, f in _formula_texts(book):
        for sa in _fcalls(f.replace('\\"', '"'), 'SUBSET'):
            dim = _lit(sa[1]) if len(sa) > 1 else None
            els = [e for e in (lc.get(str(dim).lower()) or []) if isinstance(e, str)] if dim else []
            if not els: continue
            for a in sa[2:]:
                for t in _fcalls(a, 'TFILTER'):
                    rx = _lit(t[0]) if t else None
                    if not rx or '[:' in rx: continue   # POSIX classes: PCRE and Python read them differently
                    alias_ = bool(len(sa) > 3 and sa[3].strip())   # with an alias the shown text may decide: said in the line
                    for cls, neg, body in _classes(rx):
                        toks = _word_class(body)
                        if not toks: continue
                        try: cre = re.compile(rx)
                        except re.error: continue
                        kept = {e for e in els if cre.search(e)}
                        if neg:
                            wrong = sorted(e for e in els if e not in kept and e not in toks)
                            miss = sorted(e for e in els if e in kept and e in toks)
                        else:
                            wrong, miss = [], []
                        if wrong or miss:
                            k_ = (dim, rx)
                            if k_ in seen: continue
                            seen[k_] = where
                            fix = '^(?!(%s)$)' % '|'.join(re.escape(x) for x in toks)
                            info.append('regex: %s filters %s with "%s" - %s is a set of single characters, not of the words %s: it %s%s; '
                                        'to drop exactly those elements write "%s"'
                                        % (where, dim, rx, cls, ', '.join(toks),
                                           '; '.join(x for x in (('also drops %s' % ', '.join(wrong[:5])) if wrong else '',
                                                                 ('keeps %s' % ', '.join(miss[:5])) if miss else '') if x),
                                           ' (read on the element names; the subset shows an alias, whose texts may differ)' if alias_ else '', fix))


def time_checks(book, plan, err, warn):
    if not isinstance(plan, dict): return
    import wss_time as T
    sch = plan.get('schema') if isinstance(plan.get('schema'), dict) else plan
    sch = {k: v for k, v in sch.items() if isinstance(v, list)}
    tdim, pat = None, None
    for d, p in T.time_dims(sch).items():
        if p.get('month') or p.get('quarter') or p.get('unknown'): tdim, pat = d, p; break
    if isinstance(plan.get('time_pattern'), dict): pat = dict(plan['time_pattern']); pat.setdefault('levels', [])
    dims = set(sch) | set(plan.get('target_dims') or []) | set(plan.get('db_dims') or [])
    if pat and pat.get('unknown'):
        err.append('time key: the naming of %s is UNKNOWN (%s) - ask the user and set plan.json "time_pattern"' % (tdim, pat.get('reason')))
        return
    live = set(sch.get(tdim) or []) if tdim else set()
    iso = T.is_iso(pat) if pat else True
    bad_lit, bad_built, bad_attr = {}, {}, {}
    for where, f in _formula_texts(book):
        if pat and not iso:
            for m in _ISO_KEY.finditer(f):
                if m.group(1) not in live: bad_lit.setdefault(m.group(1), []).append(where)
            for m in _BUILT_KEY.finditer(f):
                suf = m.group(1)
                if suf.startswith('_') and pat.get('ytd') and pat['ytd'].endswith(suf): continue
                bad_built.setdefault(suf, []).append(where)
        elif pat and iso and not pat.get('ytd'):
            for m in _BUILT_KEY.finditer(f):
                if m.group(1).startswith('_'): bad_built.setdefault(m.group(1), []).append(where)
        if dims:
            for m in _ATTR_CUBE.finditer(f):
                d = m.group(1)
                if d.lower() in _ATTR_OK or d.upper() == d: continue   # #_Language, #_Translations, system cubes
                if d not in dims and d.lower() not in {x.lower() for x in dims}:
                    known = set(plan.get('db_dims') or [])
                    if known or d in (plan.get('source_dims') or []) or d in (plan.get('dim_rename') or {}):
                        bad_attr.setdefault(d, []).append(where)
    name = pat.get('month') if pat else None
    for k, w in bad_lit.items():
        err.append('time key: "%s" is not an element of %s (it names months %s) - %d place(s), e.g. %s'
                   % (k, tdim, name, len(w), ', '.join(w[:3])))
    groups = {}
    for k, w in bad_built.items():
        g = 'YTD/YTG' if k.startswith('_') else 'quarter' if 'Q' in k else 'month'
        groups.setdefault(g, ([], []))[0].append(k); groups[g][1].extend(w)
    for g, (ks, w) in groups.items():
        err.append('time key: %s keys are built ISO-style (&"%s") but %s names them %s%s - %d place(s), e.g. %s; '
                   'wss_retarget.py rewrites year&"-01" itself, anything else: build the key in the model naming or read the element list'
                   % (g, '", &"'.join(sorted(ks)[:4]) + ('" …' if len(ks) > 4 else ''), tdim,
                      (pat.get('month') if g == 'month' else pat.get('quarter') if g == 'quarter' else pat.get('ytd')) or 'without such elements',
                      '' if g != 'YTD/YTG' or pat.get('ytd') else ' (the model has no YTD elements)', len(w), ', '.join(sorted(w)[:3])))
    for d, w in bad_attr.items():
        err.append('time key: attribute cube "#_%s" - %s is no dimension of this model (renamed? the attribute cube is "#_<new name>") '
                   '- %d place(s), e.g. %s' % (d, d, len(w), ', '.join(w[:3])))


# ------------------------------------------------------------------ data-aware defaults (2.0.0, fix 6)
# Strategic_WFP 2026-11-18: KPIs on "Cost per HC K" (no value anywhere) and a Version filter opening on Budget, where
# "Revenue M" has no data. With --profile PROFILE.json (wss_model_profile.py) these are ERRORs.
def _combo_defaults(book):
    """[(sheet, name, dimension, selval)] for every ComboBox."""
    out = []
    for sn, sh in book['sheets'].items():
        for _, p in sh.elements:
            if p.get('formel_type') != 'ComboBox': continue
            sl = CHK.subset_lists(p.get('dsrc') or '')
            try: sv = json.loads(p.get('data') or '{}').get('selval')
            except ValueError: sv = None
            if sl and sv not in (None, ''): out.append((sn, L.el_name(p), sl[0][0], str(sv)))
    return out


def data_checks(book, prof, err, warn):
    if not isinstance(prof, dict) or not prof.get('cubes'): return
    import wss_time as T
    roles = {}
    for cn, c in prof['cubes'].items():
        for k, d in c['roles'].items(): roles.setdefault(d, set()).add(k)
    meas_of = {}
    for cn, c in prof['cubes'].items():
        for m in prof['elements'].get(c['roles']['measure']) or []: meas_of.setdefault(m, []).append(cn)
    # measures the report reads: quoted literals in formulas and KPI ViewXML that are measure elements
    read = {}
    for where, f in _formula_texts(book):
        for cm in re.finditer(r'PALO\.DATAC?\(', f):   # literal arguments of reads of a real cube (never #_ attribute cubes)
            args, _ = _split_args(f, cm.end() - 1)
            if len(args) < 3 or args[1].strip().strip('"').startswith('#_'): continue
            for a_ in args[2:]:
                lit = re.fullmatch(r'\s*"((?:[^"]|"")+)"\s*', a_)
                if lit and lit.group(1) in meas_of and lit.group(1) not in ('~',): read.setdefault(lit.group(1), []).append(where)
        for m in re.findall(r'<basic>&quot;(.*?)&quot;;3</basic>|<basic>"(.*?)";3</basic>', f):
            m = (m[0] or m[1]).split('\\')[-1]
            if m in meas_of and m != '~': read.setdefault(m, []).append(where)
    for m, w in read.items():
        if all(m in prof['cubes'][cn]['empty_measures'] for cn in meas_of[m]):
            err.append('data: "%s" has no value anywhere in the cube (model profile) but the report shows it - %d place(s), e.g. %s; '
                       'offer only measures the profile lists as OFFER' % (m, len(w), ', '.join(sorted(w)[:3])))
    combos = _combo_defaults(book)
    ver = None
    for sn, nm, dim, sv in combos:
        if 'version' not in roles.get(dim, ()): continue
        ver = ver or sv
        cubes = [c for c in prof['cubes'].values() if c['roles']['version'] == dim]
        shown = [m for m in read if any(m in c['offer'] for c in cubes)]
        if all(sv in c['empty_versions'] for c in cubes):
            err.append('data: ComboBox %s opens on %s "%s", which has no data in any measure - open on %s'
                       % (nm, dim, sv, ' / '.join(sorted({c['defaults']['version'] for c in cubes if c['defaults']['version']}))))
        elif shown:
            empty = [m for m in shown if not any(sv in c['versions_with_data'].get(m, []) for c in cubes)]
            if empty and len(empty) == len(shown):
                err.append('data: ComboBox %s opens on %s "%s", but none of the measures on screen has data there (%s)'
                           % (nm, dim, sv, ', '.join(empty[:4])))
            elif empty:
                warn.append('data: ComboBox %s opens on %s "%s" - %s %s no data there: those cards / rows open empty'
                            % (nm, dim, sv, ', '.join(empty[:4]), 'has' if len(empty) == 1 else 'have'))
    for sn, nm, dim, sv in combos:
        if 'time' not in roles.get(dim, ()): continue
        pat = prof.get('time', {}).get(dim)
        p = T.parse(pat, sv) if pat and not pat.get('unknown') else None
        if not p or p[0] not in ('year', 'fiscal'): continue
        for c in prof['cubes'].values():
            if c['roles']['time'] != dim: continue
            v = ver or c['defaults']['version']
            yrs = (c.get('years_with_data') or {}).get(v)
            if yrs is not None and sv not in yrs:
                err.append('data: ComboBox %s opens on %s "%s", but %s has no data in %s (years with data: %s) - open on %s'
                           % (nm, dim, sv, v, sv, ', '.join(yrs) or 'none', yrs[-1] if yrs else c['defaults']['year']))
                break
    # an alias the model does not have (Finance 2026-11-20: no Name attribute anywhere): a ComboBox or DynaRange subset
    # PALO.SUBSET(db, "<dim>", level, "<alias>", ...) - the cell reads of such an attribute are wss_formula_test.py's
    ex_ = {d.lower(): {a.lower(): v for a, v in (av or {}).items()} for d, av in (prof.get('attr_exists') or {}).items()}
    if ex_:
        hits = {}
        for where, f in _formula_texts(book):
            for cm in re.finditer(r'PALO\.SUBSET\(', f, re.I):
                args, _ = _split_args(f, cm.end() - 1)
                if len(args) < 4: continue
                dm = re.fullmatch(r'\s*"([^"]+)"\s*', args[1]); al = re.fullmatch(r'\s*"([^"]+)"\s*', args[3])
                if dm and al and ex_.get(dm.group(1).lower(), {}).get(al.group(1).lower()) is False:
                    hits.setdefault((dm.group(1), al.group(1)), []).append(where)
        for (dm, al), ws in sorted(hits.items()):
            err.append('data: the subset of %s shows the alias "%s", which does not exist on %s (model profile) - %d place(s), e.g. %s; '
                       'drop the alias (the elements show their own names) or use an attribute the model has'
                       % (dm, al, dm, len(ws), ', '.join(sorted(set(ws))[:3])))


# ------------------------------------------------------------------ translation lookups (2.0.0, fix 7)
# Strategic_WFP 2026-11-18: the dimensions were renamed, the captions still read #_Translations keys of the old names.
_TR = re.compile(r'PALO\.DATAC?\(\s*[^,()]+?,\s*"#_Translations?"\s*,\s*"[^"]*"\s*,\s*([^,()]+?)\s*,', re.I)


def translation_checks(book, plan, err, warn):
    if not isinstance(plan, dict): return
    sch = plan.get('schema') if isinstance(plan.get('schema'), dict) else plan
    trd = next((d for d in sch if isinstance(sch.get(d), list) and d.lower() in ('translations', 'translation')), None)
    live = set(sch[trd]) if trd else None
    db_dims = {d.lower() for d in (plan.get('db_dims') or [])}
    bad, unknown = {}, []
    for where, f in _formula_texts(book):
        for m in _TR.finditer(f):
            k = m.group(1).strip()
            lit = re.fullmatch(r'"((?:[^"]|"")*)"', k)
            if not lit: unknown.append(where); continue
            key = lit.group(1)
            if live is not None and key not in live: bad.setdefault(key, []).append(where)
            elif live is None and db_dims and 'translations' not in db_dims: bad.setdefault(key, []).append(where)
            elif live is None: unknown.append(where)
    if bad:
        places = sorted({x for w in bad.values() for x in w})
        err.append('translation: %d caption key(s) are not in the live Translations dimension (inherited from the skeleton): %s - %d place(s), '
                   'e.g. %s; use plain text or the element Name attribute (wss_retarget.py "translations": "auto" does it)'
                   % (len(bad), ', '.join('"%s"' % k for k in list(bad)[:8]) + (' …' if len(bad) > 8 else ''), len(places), ', '.join(places[:3])))
    if unknown:
        warn.append('translation: %d #_Translations lookup(s) the schema cannot confirm (no Translations list in --schema, or a key from a cell), '
                    'e.g. %s - add the Translations elements to plan.json "schema" or make them plain text' % (len(unknown), ', '.join(sorted(set(unknown))[:3])))


# ------------------------------------------------------------------ text height and frame edges (2.0.0, import 2026-11-19)
# The first compiled reports cut every panel title at the bottom (a 20 px title with 12 px padding in a 30 px card
# header) and every table frame lost its last row and column. Both are visible only in Jedox, so they are checked here.
def fit_checks(book, err, warn):
    for sn, sh in book['sheets'].items():
        g = sh.canvas()
        if not g: continue
        els = {L.el_name(p): p for _, p in sh.elements}
        for cell, _ in L.iter_cells(g):
            if cell.get('kind') != 'Label': continue
            p = els.get(cell.get('name')) or {}
            try: st = json.loads(p.get('style') or '{}')
            except ValueError: continue
            f = st.get('font') or {}
            try: size = float(str(f.get('size') or 12).replace('px', ''))
            except ValueError: size = 12
            pd = st.get('padding') or {}
            need = size * 1.3 + float(pd.get('top') or 0) + float(pd.get('bottom') or 0)
            h = L.num(cell.get('height'))
            if h and need > h + 6:   # a few px of descender room are harmless (skeleton titles: 50 in 46); 50 in 30 is cut
                err.append('canvas %s: Label %s needs ~%d px (font %d + padding %s/%s) but its cell is %d px high - Jedox cuts the text at the '
                           'bottom; smaller padding or font (wss_compile.py sets 18 px / 2 px in a 30 px header)'
                           % (sn, cell.get('name'), need, size, pd.get('top', 0), pd.get('bottom', 0), h))
    for sn, sh in book['sheets'].items():
        for _, p in sh.elements:
            if p.get('type') != 'frame' or not p.get('lctn'): continue
            r = L.parse_range(p['lctn'])
            if not r: continue
            _, c1, r1, c2, r2 = r
            last_row = any((c, r2) in sh.used for c in range(c1, c2 + 1))
            last_col = any((c2, rr) in sh.used for rr in range(r1, r2 + 1))
            hb = any(q.get('type') == 'hb' for _, q in sh.elements)
            if (last_row or last_col) and not hb:
                err.append('frame %s on %s: its last %s holds content - Jedox does not draw a frame\'s last row / column (import '
                            '2026-11-19); add one empty spare row and column to its range' % (L.el_name(p), sn,
                            'row and column' if last_row and last_col else 'row' if last_row else 'column'))


# ------------------------------------------------------------------ structure (2026-11-21, Jedox imports of the Sales Dashboard)
SORT_RX = re.compile(r'PALO\.SORT\(([^()]*)\)', re.I)


def _sort_reverse(hb):
    """the Reverse argument (6th) of the DynaRange subset's PALO.SORT: 1 / 3 = parents below their children."""
    m = SORT_RX.search(hb.get('ss_func') or '')
    if m:
        a = [x.strip() for x in m.group(1).split(',')]
        if len(a) >= 6 and a[5] in ('1', '3'): return int(a[5])
    return 0


def structure_checks(book, err, warn):
    """ERROR sheet:        an element (chart, widget, image, another DynaRange, a frame that does not show it) whose range
                           spans the line a DynaRange grows from (a vertical one: starts at or above its template row and
                           ends below it; a horizontal one: the same for its first column) - every row the tree opens is
                           inserted INSIDE it, so it stretches (import 2026-11-21: both charts anchored over rows 2-17 grew
                           with each expanded product of a DynaRange at row 16). A chart / widget source across that line
                           takes in the inserted rows. An element wholly below only moves down intact (the skeletons stack
                           frames and DynaRanges that way - proven). wss_compile.py puts every table alone on its own sheet.
       ERROR tree order:   a drillable, indented DynaRange in "parents below" order (PALO.SORT reverse 1 / 3) - Jedox
                           mis-draws it: the first group's lines lose their indent, the last group's lines are hidden
                           (import 2026-11-21). Trees open top down.
       ERROR filter label: a ComboBox labelled with a plain text that is not the name of the dimension it selects
                           ("Period" over Month, "Entity" over Legal Entity) - filters carry the live dimension name;
                           only a second selector on the same dimension (Comparison) has its own word, and two filters
                           never share one label. Labels from a formula (translations) are not judged here.
       ERROR comparison label: the comparison year tag (rngCmpYearTag) is empty for some versions - the comparison
                           caption always says its year (wss_formula_test.py checks it through every selection)."""
    for d in dynaranges(book):
        sh = book['sheets'].get(d['sheet'])
        if not sh: continue
        c1, r1, c2, r2 = d['area']
        hb = d['hb'] or {}
        vert = d['dir'] == 0
        def spans(a): return (a[1] <= r2 < a[3]) if vert else (a[0] <= c2 < a[2])   # it grows below its LAST template row (column)
        def shows_it(a): return (a[0] <= c2 and c1 <= a[2]) if vert else (a[1] <= r2 and r1 <= a[3])
        for _, q in sh.elements:
            t = q.get('type')
            if t == 'dval': continue
            if t == 'hb' and (q.get('id') or L.el_name(q)) == d['name']: continue
            if t not in ('dchart', 'chart', 'widget', 'frame', 'img', 'hb') and not q.get('formel_type'): continue
            rq = L.parse_range(q.get('lctn'))
            if not rq: continue
            a = rq[1:]
            if not spans(a): continue
            if t == 'frame' and shows_it(a): continue   # the frame that shows this DynaRange grows with it - by design
            if t == 'hb':   # 3.0.0 (D24 / D25): the two Jedox KB patterns - a DynaRange of the OTHER direction crossing it
                try: dq = int((json.loads(q.get('hbdata') or '{}') or {}).get('dir') or 0)   # at one cell (each reaches past
                except (TypeError, ValueError): dq = 0                                      # the other on both sides), or one
                if dq != d['dir'] and _crosses(a, d['area']): continue                       # of the same direction STRICTLY
                if dq == d['dir'] and (_strictly_in(a, d['area']) or _strictly_in(d['area'], a)): continue   # inside the other
            err.append('sheet %s: %s %s spans %s%d:%s%d across the line DynaRange %s (%s) grows from - every %s the tree opens is '
                       'inserted inside it, so it stretches (import 2026-11-21: both charts grew with each expanded product); put '
                       'the DynaRange table alone on its own sheet (wss_compile.py does)'
                       % (d['sheet'], t or q.get('formel_type'), L.el_name(q) or '', L.colname(a[0]), a[1], L.colname(a[2]), a[3],
                          d['name'], _span(d), 'row' if vert else 'column'))
        for sn2, sh2 in book['sheets'].items():
            for _, q in sh2.elements:
                if q.get('type') not in ('dchart', 'chart', 'widget'): continue
                for key in ('dsrc', 'src_range', 'params'):
                    rq = L.parse_range(q.get(key) or '')
                    if not rq: continue
                    if (rq[0] or sn2) == d['sheet'] and spans(rq[1:]) and not shows_it(rq[1:]):
                        a = rq[1:]
                        err.append('sheet %s: %s %s reads %s%d:%s%d across the line DynaRange %s (%s) grows from - the inserted '
                                   'rows land in its source; keep chart sources off a DynaRange sheet'
                                   % (d['sheet'], q.get('type'), L.el_name(q), L.colname(a[0]), a[1], L.colname(a[2]), a[3], d['name'], _span(d)))
                    break
        if hb.get('drill') and hb.get('indent') and _sort_reverse(hb):
            err.append('tree order: DynaRange %s on %s opens "parents below their children" (PALO.SORT reverse %d) with drill and indent - '
                       'Jedox mis-draws it (the first group\'s lines lose their indent, the last group\'s lines are hidden); open it top '
                       'down (reverse 0)' % (d['name'], d['sheet'], _sort_reverse(hb)))
    # 3.0.0 (C22, Jedox KB "DynaRanges"): two DynaRanges of one direction may share rows (vertical) / columns (horizontal)
    # only when one lies inside the other (nested); SIDE BY SIDE (areas apart, rows shared), each inserts its rows through
    # the other one. Overlapping areas are the speed_checks nesting WARN.
    dl = dynaranges(book)
    for i_, a_ in enumerate(dl):
        for b_ in dl[i_ + 1:]:
            if a_['sheet'] != b_['sheet'] or a_['dir'] != b_['dir']: continue
            A, B = a_['area'], b_['area']
            share = (A[1] <= B[3] and B[1] <= A[3]) if a_['dir'] == 0 else (A[0] <= B[2] and B[0] <= A[2])
            if not share or _meets(A, B): continue   # overlapping areas: the speed nesting line (crossing edges / nested)
            err.append('dynarange: DynaRanges %s (%s%d:%s%d) and %s (%s%d:%s%d) on %s share %s side by side - Jedox allows two %s '
                       'DynaRanges in the same %s only when one lies inside the other (Jedox KB); stack them (blocks) or put each on its '
                       'own sheet' % (a_['name'], L.colname(A[0]), A[1], L.colname(A[2]), A[3], b_['name'], L.colname(B[0]), B[1],
                                      L.colname(B[2]), B[3], a_['sheet'], 'rows' if a_['dir'] == 0 else 'columns',
                                      'vertical' if a_['dir'] == 0 else 'horizontal', 'rows' if a_['dir'] == 0 else 'columns'))
    for sn, sh in book['sheets'].items():
        if not sh.canvas(): continue
        cbs = []
        for _, p in sh.elements:
            if p.get('formel_type') != 'ComboBox': continue
            sl = CHK.subset_lists(p.get('dsrc') or '')
            if not sl: continue
            lab = (p.get('label') or '').strip()
            if not lab:   # a skeleton ComboBox keeps its caption in data.label (Sales_Dashboard: "Year" over Month)
                try: lab = str((json.loads(p.get('data') or '{}') or {}).get('label') or '').strip()
                except (ValueError, AttributeError): lab = ''
            m = re.fullmatch(r'="((?:[^"]|"")*)"', lab)
            text = m.group(1).replace('""', '"') if m else (None if lab.startswith('=') else (lab or None))
            cbs.append((L.el_name(p), sl[0][0], text))
        dims = {}
        for nm, dim, text in cbs: dims.setdefault(dim, []).append((nm, text))
        for dim, lst in dims.items():
            ok_ = {dim, dim.replace('_', ' ')}
            texts = [t for _, t in lst if t]
            dup = sorted({t for t in texts if texts.count(t) > 1})
            for t in dup:
                err.append('filter label: ComboBoxes %s on %s are all labelled "%s" - two filters never share one label (the second '
                           'selector of a dimension is e.g. "Comparison")' % (', '.join(n for n, x in lst if x == t), sn, t))
            for nm, text in lst:
                if not text or text in ok_ or text in dup: continue
                if len(lst) > 1 and (any(t in ok_ for _, t in lst if t) or re.search(r'(?i)compar|vergleich', text)): continue   # the second selector (Comparison)
                err.append('filter label: ComboBox %s on %s is labelled "%s" but selects %s - a filter carries the live dimension name '
                           '("%s": Month, not "Period"; Legal Entity, not "Entity"); set the label to it' % (nm, sn, text, dim, dim.replace('_', ' ')))
    for nm, scope, ref in _names(book):
        if nm.lower() != 'rngcmpyeartag': continue
        m = re.match(r"=?'?([^'!]+)'?!\$?([A-Z]+)\$?(\d+)", ref)
        if not m or m.group(1) not in book['sheets']: break
        f = next((f_ for ref_, cc_, rr_, f_, a_, b_ in _cells(book, m.group(1)) if cc_ == L.colnum(m.group(2)) and rr_ == int(m.group(3))), None) or ''
        if re.search(r',\s*""\s*\)', html.unescape(f)):
            err.append('comparison label: rngCmpYearTag (%s) is empty for some comparison versions (%s) - the comparison caption always '
                       'says its year: Actual and forecasts the year before, every other version the same year' % (ref, html.unescape(f)[:120]))
        break

FREEZE_MAX_H = 600   # wss_compile.FREEZE_MAX_H: Max height of a frame over a large tree


def _sort_args(ss):
    m = SORT_RX.search(ss or '')
    return [x.strip() for x in m.group(1).split(',')] if m else []


def _sections_head(book, d, peers, fq):
    """Round G+J: the header rows of a 3-level table's frame (None for every other frame): when two or more DynaRanges of
    the sheet each hold one of the frame's DynaRanges strictly inside (stacked nested pairs - one per level-1 section),
    the rows of the frame range above the first section's title row (the row above the topmost outer DynaRange)."""
    if len(peers) < 2: return None
    ins = lambda a, b: a[0] < b[0] and a[1] < b[1] and a[2] > b[2] and a[3] > b[3]
    outers = [x for x in dynaranges(book) if x['sheet'] == d['sheet'] and any(ins(x['area'], y['area']) for y in peers)]
    if len(outers) < 2: return None
    return max(0, min(x['area'][1] for x in outers) - 1 - fq[2])


def _tree(prof, dim, root):
    h = (prof.get('hierarchy') or {}).get(dim) or {}
    out = []
    def walk(e):
        if str(e).startswith('~') or e in out: return
        out.append(e)
        for c in (h.get(e) or {}).get('children', []): walk(c)
    walk(root)
    return out


def tree_checks(book, prof, err, warn):
    """With the model profile (2026-11-23, user on an Opex report: "why did you use a different tree"):
       WARN tree order:   a DynaRange tree sorted by Definition (PALO.SORT criteria 0 = CREATION order) whose siblings are in
                          another order in the consolidation - Jedox shows them in creation order (an element added later comes
                          last); sort it by Consolidation (criteria 4, the Modeler's hierarchical view). Silent when the two
                          orders are the same (most skeletons).
       WARN freeze panes: a frame over a LARGE tree (fully expanded more than ~FREEZE_MAX_H px) with no frozen header and Max
                          height - the header scrolls away; or Freeze panes on a frame over a SMALL tree (nothing scrolls).
                          Freeze rows count from the frame range's first row; they must cover the header above the DynaRange."""
    if not isinstance(prof, dict) or not prof.get('hierarchy'): return
    hier, els = prof.get('hierarchy') or {}, prof.get('elements') or {}
    cells = {}
    for sn, sh in book['sheets'].items():
        g = sh.canvas()
        if g:
            for n, _ in L.iter_cells(g):
                if n.get('kind') == 'frame' and n.get('name'): cells[(n.get('sheet'), n.get('name'))] = n
    for d in dynaranges(book):
        hb = d['hb'] or {}
        mm = re.search(r'PALO\.SUBSET\(\s*[^,]*,\s*"((?:[^"]|"")+)"', d['ss'] or '')
        dim = mm.group(1).replace('""', '"') if mm else None
        dim = next((x for x in hier if dim and x.lower() == dim.lower()), None)
        root = hb.get('_preview_val')
        if not dim or root not in hier.get(dim, {}): continue
        a = _sort_args(d['ss'])
        if len(a) >= 2 and a[1] in ('', '0') and a[0] not in ('', '0'):
            pos = {e: i for i, e in enumerate(els.get(dim) or [])}
            hd = hier[dim]
            off = [p for p in _tree(prof, dim, root) if len((hd.get(p) or {}).get('children') or []) > 1
                   and [c for c in hd[p]['children'] if c in pos] != sorted([c for c in hd[p]['children'] if c in pos], key=pos.get)]
            if off:
                warn.append('tree order: DynaRange %s on %s lists %s in CREATION order (PALO.SORT criteria 0) - under %s the lines come in '
                            'another order than in the consolidation (an element added later shows last); sort by Consolidation: '
                            'PALO.SORT(1,4,...) (wss_compile.py does)' % (d['name'], d['sheet'], dim, ', '.join(off[:3])))
        if len(a) >= 8 and a[7].strip(): continue   # Round G+J: a paged DynaRange (PALO.SORT Limit_count) shows one page, never the whole tree
        if d['dir'] == 1: continue   # smart grid (2026-12-06): a horizontal DynaRange opens COLUMNS, never rows - no freeze rows to judge (dir read as a number: 1 or "1", review 2026-12-07)
        c1, r1, c2, r2 = d['area']
        sh = book['sheets'].get(d['sheet'])
        frame = None
        for _, q in (sh.elements if sh else []):
            if q.get('type') != 'frame': continue
            rq = L.parse_range(q.get('lctn'))
            if rq and rq[1] <= c1 <= rq[3] and rq[2] <= r1 <= rq[4]: frame = (q, rq); break   # it shows the tree's first column (keys may sit right of it)
        if not frame: continue
        cell = cells.get((d['sheet'], L.el_name(frame[0])))
        if not cell: continue
        n_full = len(_tree(prof, dim, root)) * max(1, r2 - r1 + 1)
        # stacked DynaRanges in ONE frame (opt-in "blocks", 2026-11-24): the frame is judged once, by the topmost one, for
        # every tree it holds - a frame with one DynaRange is judged as before
        fq = frame[1]
        peers = [x for x in dynaranges(book) if x['sheet'] == d['sheet'] and fq[1] <= x['area'][0] <= fq[3] and fq[2] <= x['area'][1] <= fq[4]]
        if len(peers) > 1:
            if min(x['area'][1] for x in peers) != r1: continue
            n_full = 0
            for x in peers:
                mx = re.search(r'PALO\.SUBSET\(\s*[^,]*,\s*"((?:[^"]|"")+)"', x['ss'] or '')
                dx = mx.group(1).replace('""', '"') if mx else None
                dx = next((y for y in hier if dx and y.lower() == dx.lower()), None)
                rx = (x['hb'] or {}).get('_preview_val')
                n_full += (len(_tree(prof, dx, rx)) if dx and rx in hier.get(dx, {}) else 1) * max(1, x['area'][3] - x['area'][1] + 1)
            root = ' + '.join(str((x['hb'] or {}).get('_preview_val')) for x in sorted(peers, key=lambda x: x['area'][1]))
        head = r1 - frame[1][2]   # sheet rows of the frame range above the DynaRange: the header to freeze
        frozen = bool(cell.get('isFrozen')) and int(L.num(cell.get('frozenRows'), 0) or 0) > 0
        # a band between the two tests (the compiler's own pixel rule) is never judged: no false finding near the line
        if n_full * 20 + 20 * max(1, head) > FREEZE_MAX_H + 60 and not (frozen and L.num(cell.get('maxHeight'), 0)):
            warn.append('freeze panes: frame %s shows DynaRange %s (%s from %s, %d rows fully expanded) without frozen header rows and '
                        'Max height - the header scrolls away; Freeze panes on, Freeze rows %d, Max height %d (wss_compile.py does)'
                        % (L.el_name(frame[0]), d['name'], dim, root, n_full, max(1, head), FREEZE_MAX_H))
        elif frozen and n_full * 24 + 28 * max(1, head) <= FREEZE_MAX_H - 60:
            warn.append('freeze panes: frame %s freezes rows over a small tree (%s from %s, %d rows fully expanded) - nothing scrolls; '
                        'Freeze panes only for large trees' % (L.el_name(frame[0]), dim, root, n_full))
        elif frozen and _sections_head(book, d, peers, frame[1]) is not None:   # Round G+J: a 3-level table (stacked nested
            # pairs, a level-1 title row above each): the frozen rows are the header above the FIRST section's title
            sh_ = _sections_head(book, d, peers, frame[1])
            if int(L.num(cell.get('frozenRows'), 0)) != sh_:
                warn.append('freeze panes: frame %s freezes %d row(s), the header above its first section is %d row(s) (Freeze rows '
                            'count from the frame range\'s first row)' % (L.el_name(frame[0]), int(L.num(cell.get('frozenRows'), 0)), sh_))
        elif frozen and int(L.num(cell.get('frozenRows'), 0)) != head and head > 0:
            warn.append('freeze panes: frame %s freezes %d row(s), the header above DynaRange %s is %d row(s) (Freeze rows count from '
                        'the frame range\'s first row)' % (L.el_name(frame[0]), int(L.num(cell.get('frozenRows'), 0)), d['name'], head))
