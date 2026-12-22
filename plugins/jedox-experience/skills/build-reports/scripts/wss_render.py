#!/usr/bin/env python3
"""Render a .wss canvas to a PNG and check what a user would SEE (2.0.0, fix 13). Read-only. Needs Pillow only.

  python3 -I wss_render.py REPORT.wss OUT.png [--values WORK/values.json] [--profile PROFILE.json]
                          [--mockup LAYOUT.json] [--sheet CANVAS]

Why: the report-checker could not take screenshots ("Look: NOT RUN" in both rounds) and the user found the cut-off
numbers, borders and frames by importing. This script lays the canvas out the way Jedox does (the canvas grid as
flex rows / columns: padding, gaps, wrap, justify, align; top-level rows stretched to the page; no root gap), draws it,
and checks the drawing:

  ERROR  look: text cut        a Label / ComboBox / KPI title / KPI value / caption wider than its box; a table text cut by the
                               next column; a block header wider than its own cell (a header over a row of bold column
                               headers does not run on in Jedox - merge it across its block, 2026-12-01)
  ERROR  look: number cut      a number in a table cell wider than its column (Jedox cuts it: "72,074,74")
  ERROR  look: frame cut       a frame's content (or the opened DynaRange, with --profile) taller / wider than its card
  ERROR  look: chart empty     a native chart whose source has no value in the default selection (with --values)
  ERROR  look: on screen       a formula text or an error value (#VALUE! ...) drawn in a shown cell
  ERROR  look: mockup          a component's size or position differs from the approved mockup (--mockup) by > 2 px
  WARN   look: axis labels     category labels wider than their slot (Jedox rotates or shortens them: "2…")
  WARN   look: white space     a table frame's card more than 60 px taller than its rows
  ERROR  look: bridge          a waterfall whose steps do not add up to its end bar (a sign or a missing step)
  WARN   look: bridge          a waterfall whose "Other" residual is more than 5 % of its end
  WARN   look: not drawn       a widget (HTML) - drawn as a box; check it in Jedox

Prints LOOK: PASS | FAIL and exits 1 on any ERROR. Open OUT.png (Read the file) and compare it with the approved
mockup and the closest assets/screenshots reference: the drawing uses the real sizes, fills, fonts, borders, number
formats and probed values; it approximates Jedox (Segoe UI is replaced by a metric-compatible font when missing;
conditional input fills are drawn as open; DynaRange rows below the first block show "…" - their values are not probed).
"""
import glob, html as H, json, math, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wss_layout as L  # noqa: E402
L_BLANK_PNG = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAAC0lEQVR4nGNgAAIAAAUAAXpeqz8AAAAASUVORK5CYII='   # = wss_ops.BLANK_ICON_PNG

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:   # pragma: no cover
    Image = None

ERRV = ('#VALUE!', '#NAME?', '#REF!', '#N/A', '#DIV/0!', '#NULL!', '#NUM!')
INK, MUTED, LINE = (33, 43, 54), (110, 120, 129), (229, 231, 235)
G1_WIDGETS = ('bullet', 'gauge', 'combo', 'kpi_tiles', 'pareto', 'funnel', 'ibcs_variance', 'progress',   # chart round 1 (opt-in)
              'scatter', 'quadrant', 'treemap', 'orgchart', 'distribution', 'butterfly', 'slope', 'small_multiples', 'control_chart', 'calendar_heatmap', 'scurve', 'range_band', 'capacity', 'radar', 'sunburst', 'dumbbell', 'ranked', 'donut', 'insight')   # rounds 2 and 3
TOL = 2   # px tolerance for every fit check


# ------------------------------------------------------------------ fonts
FONT_FILES = [  # (regular, bold, width factor vs Segoe UI)
    ('segoeui.ttf', 'segoeuib.ttf', 1.0),
    ('LiberationSans-Regular.ttf', 'LiberationSans-Bold.ttf', 1.0),   # Arial metrics: Segoe UI advances match within ~2 %
    ('Arial.ttf', 'Arial Bold.ttf', 1.0), ('arial.ttf', 'arialbd.ttf', 1.0),
    ('DejaVuSans.ttf', 'DejaVuSans-Bold.ttf', 0.9),
]
FONT_DIRS = ['/usr/share/fonts', '/usr/local/share/fonts', os.path.expanduser('~/.fonts'), 'C:/Windows/Fonts', '/Library/Fonts',
             '/System/Library/Fonts']
_FONT = {}
_FILES = None


def _font_files():
    global _FILES
    if _FILES is not None: return _FILES
    found = {}
    for d in FONT_DIRS:
        if not os.path.isdir(d): continue
        for p in glob.glob(os.path.join(d, '**', '*.tt[fc]'), recursive=True):
            found.setdefault(os.path.basename(p).lower(), p)
    for reg, bold, fac in FONT_FILES:
        if reg.lower() in found:
            _FILES = (found[reg.lower()], found.get(bold.lower(), found[reg.lower()]), fac); return _FILES
    _FILES = (None, None, 1.0)
    return _FILES


def font(px, bold=False):
    px = max(6, int(round(px)))
    k = (px, bool(bold))
    if k not in _FONT:
        reg, bd, _ = _font_files()
        path = bd if bold else reg
        try: _FONT[k] = ImageFont.truetype(path, px) if path else ImageFont.load_default(px)
        except (OSError, TypeError): _FONT[k] = ImageFont.load_default()
    return _FONT[k]


def text_w(t, px, bold=False):
    """the width Segoe UI needs for t at px (pixels)."""
    t = str(t)
    if not t: return 0
    reg, _, fac = _font_files()
    if reg is None: return int(len(t) * px * (0.6 if bold else 0.55))   # no font file: the layout's own estimate
    return int(math.ceil(font(px, bold).getlength(t) * fac))


# ------------------------------------------------------------------ colours / number formats / styles
def rgb(c, default=None):
    if c is None: return default
    s = str(c).strip()
    if s in ('', 'transparent', 'none', 'unset'): return default
    m = re.fullmatch(r'#?([0-9A-Fa-f]{8})', s)
    if m: return tuple(int(m.group(1)[i:i + 2], 16) for i in (2, 4, 6))
    m = re.fullmatch(r'#?([0-9A-Fa-f]{6})', s)
    if m: return tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r'#([0-9A-Fa-f]{3})', s)
    if m: return tuple(int(ch * 2, 16) for ch in m.group(1))
    m = re.fullmatch(r'rgba?\((\d+),\s*(\d+),\s*(\d+).*\)', s)
    if m: return tuple(int(m.group(i)) for i in (1, 2, 3))
    m = re.fullmatch(r'0x([0-9A-Fa-f]{6})', s)
    if m: return tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
    return default


BUILTIN_FMT = {0: 'General', 1: '0', 2: '0.00', 3: '#,##0', 4: '#,##0.00', 9: '0%', 10: '0.00%', 49: '@'}


def fmt_num(v, code):
    """an Excel number format (the subset reports use: #,##0 / 0.0 / scaling commas / "M" literals / %)."""
    if isinstance(v, bool): return 'TRUE' if v else 'FALSE'
    if not isinstance(v, (int, float)): return str(v)
    code = (code or 'General').strip()
    secs = re.split(r';(?=(?:[^"]*"[^"]*")*[^"]*$)', code)
    sec = secs[1] if v < 0 and len(secs) > 1 else secs[0]
    neg = v < 0 and not (len(secs) > 1)
    x = abs(v) if (len(secs) > 1 or v < 0) else v
    sec = re.sub(r'\[[^\]]*\]', '', sec)
    if sec.lower() in ('general', ''):
        s = ('%d' % round(x)) if abs(x - round(x)) < 1e-9 else ('%.10g' % x)
        return ('-' if neg else '') + s
    lits = []
    def keep(m): lits.append(m.group(1)); return '\x00%d\x00' % (len(lits) - 1)
    sec = re.sub(r'\\(.)', r'"\1"', sec)          # \x = the literal x
    sec = re.sub(r'"([^"]*)"', keep, sec)
    m = re.search(r'[#0?][#0?,.]*', sec)
    if not m: return re.sub(r'\x00(\d+)\x00', lambda q: lits[int(q.group(1))], sec)
    pat = m.group(0)
    scale = len(re.search(r',*$', pat).group(0)); core = pat.rstrip(',')
    if '%' in sec: x *= 100
    x /= 1000 ** scale
    dec = len(core.split('.')[1]) if '.' in core else 0
    sep = ',' in core
    s = ('{:,.%df}' if sep else '{:.%df}') % dec
    s = s.format(x)
    out = sec[:m.start()] + s + sec[m.end():]
    out = re.sub(r'\x00(\d+)\x00', lambda q: lits[int(q.group(1))], out)
    return ('-' if neg else '') + out.replace('_)', ' ').replace('_(', ' ')


def fmt_short(v):
    """the KPI / axis short form (72.07M)."""
    if v is None or v == '': return ''
    if isinstance(v, str): return v
    a = abs(v)
    for d, u in ((1e9, 'B'), (1e6, 'M'), (1e3, 'K')):
        if a >= d: return '%.2f%s' % (v / d, u)
    return ('%.0f' % v) if a >= 100 or v == int(v) else ('%.2f' % v)


DOUGHNUT_MIN_D = 80   # import 12-04: a doughnut / pie ring under 80 px across is unreadable (ERROR look: chart)

class Styles:
    """cellXfs of styles.xml: font (px, bold, colour), fill, borders, number format, alignment."""

    def __init__(self, st):
        def part(tag, item):
            m = re.search(r'<%s[^>]*>(.*?)</%s>' % (tag, tag), st, re.S)
            return re.findall(r'<%s\b[^>]*/>|<%s\b[^>]*>.*?</%s>' % (item, item, item), m.group(1), re.S) if m else []
        self.fonts = []
        for f in part('fonts', 'font'):
            sz = re.search(r'<sz val="([\d.]+)"', f); b = re.search(r'<b(?: val="(\w+)")?/>', f)
            col = re.search(r'<color [^>]*rgb="([0-9A-Fa-f]{8})"', f)
            self.fonts.append((float(sz.group(1)) if sz else 11.0, bool(b) and (b.group(1) or 'true') in ('true', '1'),
                               rgb(col.group(1), INK) if col else INK))
        self.fills = []
        for f in part('fills', 'fill'):
            pt = re.search(r'patternType="(\w+)"', f); fg = re.search(r'<fgColor[^>]*rgb="([0-9A-Fa-f]{8})"', f)
            self.fills.append(rgb(fg.group(1)) if fg and pt and pt.group(1) == 'solid' else None)
        self.borders = []
        for b in part('borders', 'border'):
            sides = {}
            for side in ('left', 'right', 'top', 'bottom'):
                m = re.search(r'<%s style="(\w+)"[^>]*>(.*?)</%s>|<%s style="(\w+)"[^>]*/>' % (side, side, side), b, re.S)
                if m:
                    style = m.group(1) or m.group(3); col = re.search(r'rgb="([0-9A-Fa-f]{8})"', m.group(2) or '')
                    sides[side] = ({'thin': 1, 'hair': 1, 'dotted': 1, 'dashed': 1, 'medium': 2, 'thick': 3, 'double': 3}.get(style, 1),
                                   rgb(col.group(1), (0, 0, 0)) if col else (0, 0, 0))
            self.borders.append(sides)
        nf = {int(b): H.unescape(a) for a, b in re.findall(r'<numFmt formatCode="([^"]*)" numFmtId="(\d+)"', st)}
        for a, b in re.findall(r'<numFmt numFmtId="(\d+)" formatCode="([^"]*)"', st): nf[int(a)] = H.unescape(b)
        self.xfs = []
        cx = re.search(r'<cellXfs[^>]*>(.*?)</cellXfs>', st, re.S)
        for x in re.findall(r'<xf\b[^>]*/>|<xf\b[^>]*>.*?</xf>', cx.group(1) if cx else '', re.S):
            g = lambda k: int((re.search(r'\b%s="(\d+)"' % k, x) or [0, 0])[1])
            al = re.search(r'<alignment[^>]*>', x); al = al.group(0) if al else ''
            fid = g('numFmtId')
            self.xfs.append({'font': self.fonts[g('fontId')] if g('fontId') < len(self.fonts) else (11.0, False, INK),
                             'fill': self.fills[g('fillId')] if g('fillId') < len(self.fills) else None,
                             'border': self.borders[g('borderId')] if g('borderId') < len(self.borders) else {},
                             'fmt': nf.get(fid, BUILTIN_FMT.get(fid, 'General')),
                             'h': (re.search(r'horizontal="(\w+)"', al) or [0, None])[1],
                             'v': (re.search(r'vertical="(\w+)"', al) or [0, None])[1],
                             'indent': int((re.search(r'indent="(\d+)"', al) or [0, 0])[1])})
        dx = re.search(r'<dxfs[^>]*>(.*?)</dxfs>', st, re.S)
        self.dxf, self.dxf_font, self.dxf_border, self.dxf_prot = [], [], [], []
        self.dxf_lock = []   # 12-07: a dxf that LOCKS a closed cell (protection locked="true", the static input look's lock rule)
        for d in re.findall(r'<dxf>.*?</dxf>|<dxf/>', dx.group(1) if dx else '', re.S):
            c = re.search(r'<bgColor[^>]*rgb="([0-9A-Fa-f]{8})"', d) or re.search(r'<fgColor[^>]*rgb="([0-9A-Fa-f]{8})"', d)
            self.dxf.append(rgb(c.group(1)) if c else None)
            fnt = re.search(r'<font>(.*?)</font>', d, re.S)      # a font colour and / or bold (the statement tables)
            fc = re.search(r'<color[^>]*rgb="([0-9A-Fa-f]{8})"', fnt.group(1)) if fnt else None
            fb = bool(fnt and re.search(r'<b val="true"/>|<b/>', fnt.group(1)))
            self.dxf_font.append((rgb(fc.group(1)) if fc else None, fb) if (fc or fb) else None)
            sides = {}
            for side in ('top', 'bottom'):
                m_ = re.search(r'<%s style="(\w+)"[^>]*>(.*?)</%s>' % (side, side), d, re.S)
                if m_:
                    cc = re.search(r'rgb="([0-9A-Fa-f]{8})"', m_.group(2))
                    sides[side] = ({'thin': 1, 'hair': 1, 'medium': 2, 'thick': 3, 'double': 3}.get(m_.group(1), 1),
                                   rgb(cc.group(1), (0, 0, 0)) if cc else (0, 0, 0))
            self.dxf_border.append(sides or None)
            self.dxf_prot.append('<protection' in d)
            self.dxf_lock.append(bool(re.search(r'<protection[^>]*locked="(?:true|1)"', d)))

    def xf(self, s):
        return self.xfs[s] if s is not None and 0 <= s < len(self.xfs) else {'font': (11.0, False, INK), 'fill': None, 'border': {},
                                                                              'fmt': 'General', 'h': None, 'v': None, 'indent': 0}


# ------------------------------------------------------------------ the canvas layout (flex subset Jedox uses)
def _pad(n): return L.pad4(n.get('padding'))
def _gap(n, k): return L.num(n.get(k), 0)


def max_content(n):
    if n.get('type') == 'cell': return L.num(n.get('width'))
    t, r, b, l = _pad(n); kids = n.get('cells') or []
    if not kids: return l + r
    if n['type'] == 'column': return l + r + max(max_content(c) for c in kids)
    return l + r + sum(max_content(c) for c in kids) + _gap(n, 'hgap') * (len(kids) - 1)


def width_in(n, parent, inner):
    if n.get('type') == 'cell': return L.num(n.get('width'))
    if parent == 'root': return inner                                              # the page stretches every top-level band
    if n['type'] == 'row' and parent == 'column': return inner                     # width: 100 %
    return min(max_content(n), inner) if inner else max_content(n)


def place(n, parent, x, y, w, out, depth=0):
    """lay n out at (x, y) with width w; append (node, x, y, w, h, depth) to out; return the height."""
    if n.get('type') == 'cell':
        h = L.num(n.get('height')); out.append((n, x, y, L.num(n.get('width')), h, depth)); return h
    t, r, b, l = _pad(n); kids = n.get('cells') or []
    inner = max(0, w - l - r)
    idx = len(out); out.append(None)
    hg, vg = _gap(n, 'hgap'), _gap(n, 'vgap')
    justify = n.get('justify') or 'flex-start'; align = n.get('align') or 'flex-start'
    if n['type'] == 'column':
        cy = y + t
        for i, c in enumerate(kids):
            cw = width_in(c, 'column', inner)
            off = (inner - cw) / 2 if align == 'center' else (inner - cw) if align == 'flex-end' else 0
            sub = []; ch = place(c, 'column', x + l + off, cy, cw, sub, depth + 1)
            out.extend(sub); cy += ch + (vg if i < len(kids) - 1 else 0)
        h = cy - y + b
    else:
        ws = [width_in(c, 'row', inner) for c in kids]
        lines, cur, cw_ = [], [], 0
        for i, c in enumerate(kids):
            add = ws[i] + (hg if cur else 0)
            if cur and cw_ + add > inner + 0.5 and n.get('wrap') is not False:
                lines.append(cur); cur, cw_ = [], 0; add = ws[i]
            cur.append(i); cw_ += add
        if cur: lines.append(cur)
        cy = y + t
        for li, line in enumerate(lines):
            subs, hs = [], []
            for i in line:
                sub = []; hs.append(place(kids[i], 'row', 0, 0, ws[i], sub, depth + 1)); subs.append(sub)
            lh = max(hs) if hs else 0
            used = sum(ws[i] for i in line) + hg * (len(line) - 1)
            free = max(0, inner - used); gap = hg; start = 0
            if justify == 'center': start = free / 2
            elif justify == 'flex-end': start = free
            elif justify == 'space-between' and len(line) > 1: gap = hg + free / (len(line) - 1)
            elif justify == 'space-around' and line: gap = hg + free / len(line); start = (free / len(line)) / 2
            elif justify == 'space-evenly' and line: gap = hg + free / (len(line) + 1); start = free / (len(line) + 1)
            cx = x + l + start
            for k, i in enumerate(line):
                off = (lh - hs[k]) / 2 if align == 'center' else (lh - hs[k]) if align == 'flex-end' else 0
                for (nd, sx, sy, sw, sh, dp) in subs[k]:
                    out.append((nd, sx + cx, sy + cy + off, sw, sh, dp))
                cx += ws[i] + gap
            cy += lh + (vg if li < len(lines) - 1 else 0)
        h = cy - y + b
    out[idx] = (n, x, y, w, h, depth)
    return h


def layout(grid):
    """(page width, page height, [(node, x, y, w, h, depth)]) the way Jedox draws the canvas grid."""
    mw = L.num(grid.get('maxWidth'), 0) or 1400
    t, r, b, l = _pad(grid)
    out = []; y = t
    for c in grid.get('cells') or []:
        cw = width_in(c, 'root', mw - l - r)
        y += place(c, 'root', l, y, cw, out)          # Jedox draws no root gap
    return mw, y + b, out


# ------------------------------------------------------------------ the workbook
def shared_strings(z):
    if 'xl/sharedStrings.xml' not in z.namelist(): return []
    x = z.read('xl/sharedStrings.xml').decode('utf8')
    return [H.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>', si, re.S))) for si in re.findall(r'<si>(.*?)</si>', x, re.S)]


def sheet_cells(sh, ss):
    """(col, row) -> {'f', 'v', 's', 't'} of a sheet."""
    out = {}
    for m in re.finditer(r'<c ([^>]*?)(/>|>(.*?)</c>)', sh.xml, re.S):
        a = m.group(1); ref = re.search(r'\br="([A-Z]+)(\d+)"', a)
        if not ref: continue
        body = m.group(3) or ''
        f = re.search(r'<f[^>]*>(.*?)</f>', body, re.S); v = re.search(r'<v>(.*?)</v>', body, re.S)
        t = (re.search(r'\bt="(\w+)"', a) or [0, None])[1]; s = re.search(r'\bs="(\d+)"', a)
        val = None
        if v:
            val = H.unescape(v.group(1))
            if t == 's':
                try: val = ss[int(val)]
                except (ValueError, IndexError): pass
            elif t not in ('str', 'inlineStr', 'e'):
                try: val = float(val)
                except ValueError: pass
        else:
            iv = re.search(r'<is>.*?<t[^>]*>(.*?)</t>', body, re.S)
            if iv: val = H.unescape(iv.group(1))
        out[(L.colnum(ref.group(1)), int(ref.group(2)))] = {'f': H.unescape(f.group(1)).strip() if f and f.group(1).strip() else None,
                                                             'v': val, 's': int(s.group(1)) if s else None, 't': t}
    return out


def cf_ranges(sh):
    """[(c1, r1, c2, r2, dxfId, formula)] of the conditional formats; the formula is relative to the FIRST range of the
    sqref (Excel's rule), so every part keeps the anchor of the first one."""
    out = []
    for m in re.finditer(r'<conditionalFormatting sqref="([^"]+)">(.*?)</conditionalFormatting>', sh.xml, re.S):
        d = re.search(r'dxfId="(\d+)"', m.group(2)); fm = re.search(r'<formula>(.*?)</formula>', m.group(2), re.S)
        if not d: continue
        parts = []
        for part in m.group(1).split():
            a = re.fullmatch(r'\$?([A-Z]+)\$?(\d+)(?::\$?([A-Z]+)\$?(\d+))?', part)
            if a: parts.append((L.colnum(a.group(1)), int(a.group(2)), L.colnum(a.group(3) or a.group(1)), int(a.group(4) or a.group(2))))
        if not parts: continue
        ac, ar = parts[0][0], parts[0][1]
        for (c1, r1, c2, r2) in parts:
            out.append((c1, r1, c2, r2, int(d.group(1)), (H.unescape(fm.group(1)) if fm else 'TRUE', c1 - ac, r1 - ar)))
    return out


class Report:
    def __init__(self, path, values=None, profile=None):
        self.z = zipfile.ZipFile(path); self.book = L.load_book(self.z); self.ss = shared_strings(self.z)
        self.st = Styles(self.book['styles'])
        self.values = values or {}
        self.prof = profile or {}
        self.cells = {sn: sheet_cells(sh, self.ss) for sn, sh in self.book['sheets'].items()}
        self.theme = None   # 3.0.0 customer theme: OUT.theme.json next to the report - widgets drawn in their feed's colours
        tp_ = os.path.splitext(path)[0] + '.theme.json' if isinstance(path, str) else ''
        if tp_ and os.path.isfile(tp_):
            try:
                self.theme = json.load(open(tp_, encoding='utf8'))
                if not isinstance(self.theme, dict): self.theme = None
            except (OSError, ValueError): self.theme = None
        sel = (self.values.get('selections') or [{}])[0]
        self.vars = {k.lower(): v for k, v in (sel.get('vars') or {}).items()}
        self.names = {}
        self.default_sheet = next(iter(self.cells), None)
        self.fallback = set()   # texts drawn as the element key because its Name is not known offline
        self.unknown = set()    # shown formula cells (not cube reads) whose value is not known offline
        for m in re.finditer(r'<definedName [^>]*name="([^"]+)"[^>]*>([^<]*)</definedName>', self.book['wb']):
            self.names[m.group(1).lower()] = H.unescape(m.group(2))

    def name_of(self, dim, el):
        """the Name attribute the profile read, else the element itself."""
        n = ((self.prof.get('names') or {}).get(dim) or {})
        return n.get(el) or n.get(str(el)) or el

    def attr_missing(self, dim, attr='Name'):
        """True when the profile READ that the attribute does not exist on dim: Jedox then shows #VALUE! for the read
        (the IF(...="") fallback does not catch an error), so the drawing shows it too - never the quiet fallback."""
        av = {k.lower(): v for k, v in ((self.prof.get('attr_exists') or {}).get(dim) or {}).items()}
        return av.get(str(attr).lower()) is False

    def shown(self, sn, c, r):
        """what a cell shows: (text, kind) kind 'num' | 'text' | 'fx' (unresolved formula) | 'bad' (error / formula text)."""
        cell = self.cells.get(sn, {}).get((c, r))
        if not cell: return '', 'text', None
        key = '%s!%s%d' % (sn, L.colname(c), r)
        val = None; known = False
        cv = (self.values.get('cells') or {}).get(key)
        if cv is not None:
            val = cv[0] if isinstance(cv, list) else cv; known = val is not None
        if not known and key in (self.values.get('texts') or {}):
            val = self.values['texts'][key]; known = True
        if not known and cell['f']:
            r_ = self.resolve(sn, cell['f'], 0)
            if r_ is not None: val, known = r_, True
            elif cell['v'] is not None and not isinstance(cell['v'], float): val, known = cell['v'], True
        if not known and not cell['f']:
            val, known = cell['v'], cell['v'] is not None
        if not known:
            # not known offline: a cube read draws a grey f (its value needs the probes); any other formula draws
            # nothing (helper cells, flags) and is counted
            if 'PALO.DATA' in (cell['f'] or '').upper(): return 'ƒ', 'fx', cell
            self.unknown.add(key)
            return '', 'fx', cell
        if isinstance(val, str) and val.strip() in ERRV: return val.strip(), 'bad', cell
        if isinstance(val, str) and val.startswith('=') and not cell['f']: return val, 'bad', cell
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return fmt_num(val, self.st.xf(cell['s'])['fmt']), 'num', cell
        if val is None: return '', 'text', cell
        return str(val), 'text', cell

    def _unused(self): pass

    CAPTION = re.compile(r'PALO\.DATA\(\s*rngDB\s*,\s*"#_([^"]+)"\s*,\s*"Name"\s*,\s*((?:\'?[^\'!,]+\'?!)?\$?[A-Z]{1,3}\$?\d+|@\w+|"[^"]*")', re.I)

    def resolve(self, sn, f, depth):
        """what a formula the formula test could not evaluate offline shows, where that is certain enough to draw: a
        literal, an @variable, a reference / defined name (followed), a Name-attribute caption (the profile's Name, else
        the element itself - Jedox falls back the same way). None = unknown (drawn as a grey f)."""
        if depth > 6 or not f: return None
        f = f.strip().lstrip('=')
        parts = top_split(f, '&')
        if len(parts) > 1:   # a join at the top level: every piece on its own - or nothing certain
            vals_ = [self.resolve(sn, x, depth + 1) for x in parts]
            # 2026-12-16 (zoomed bridge labels "Portland +0.3M"): with no probed values a number piece is drawn as its widest
            # likely text - ROUND(...) as "00.0", an IF that only picks a sign as "+" - so the label is measured, not unknown
            for i_, x_ in enumerate(parts):
                if vals_[i_] is not None: continue
                x_ = x_.strip()
                if re.match(r'ROUND\(', x_, re.I): vals_[i_] = '00.0'
                elif re.match(r'IF\(', x_, re.I):
                    lits_ = re.findall(r'"((?:[^"]|"")*)"', x_)
                    if lits_ and all(len(l_) <= 1 for l_ in lits_): vals_[i_] = lits_[-1] or '+'
            return ''.join(str(v) for v in vals_) if all(v is not None for v in vals_) else None
        lit = re.fullmatch(r'"((?:[^"]|"")*)"', f)
        if lit: return lit.group(1).replace('""', '"')
        vm = re.fullmatch(r'@(\w+)', f)
        if vm: return self.vars.get(vm.group(1).lower())
        ref = re.fullmatch(r"(?:'?([^'!]+)'?!)?\$?([A-Z]{1,3})\$?(\d+)", f)
        if ref: return self.cell_value(ref.group(1) or sn, L.colnum(ref.group(2)), int(ref.group(3)), depth + 1)
        nm = self.names.get(f.lower())
        if nm and re.fullmatch(r"=?(?:'?[^'!]+'?!)?\$?[A-Z]{1,3}\$?\d+", nm): return self.resolve(sn, nm, depth + 1)
        m = self.CAPTION.search(f)
        if m and re.match(r'\s*IF\(|\s*PALO\.DATA\(', f, re.I):
            dim = m.group(1)
            key = self.resolve(sn, m.group(2), depth + 1)
            if key is None: return None
            key = str(key)
            if dim.startswith('#_'): return key   # #_#_DIMENSION_: the dimension's own name
            if '&' in dim: return None
            if self.attr_missing(dim): return '#VALUE!'   # no Name attribute in this model: what Jedox shows
            nm_ = self.name_of(dim, key)
            if nm_ == key: self.fallback.add(key)
            return nm_
        dyn = re.search(r'PALO\.DATA\(\s*rngDB\s*,\s*"#_"\s*&\s*(\$?[A-Z]{1,3}\$?\d+)\s*,\s*"Name"\s*,\s*(\$?[A-Z]{1,3}\$?\d+)', f, re.I)
        if dyn:   # the Parameter dimension table's Attribute Name
            dm = self.resolve(sn, dyn.group(1), depth + 1); el = self.resolve(sn, dyn.group(2), depth + 1)
            if dm is not None and self.attr_missing(str(dm)): return '#VALUE!'
            return self.name_of(str(dm), str(el)) if dm is not None and el is not None else None
        return None

    def cell_value(self, sn, c, r, depth=0):
        key = '%s!%s%d' % (sn, L.colname(c), r)
        cv = (self.values.get('cells') or {}).get(key)
        if cv is not None:
            v = cv[0] if isinstance(cv, list) else cv
            if v is not None: return v
        if key in (self.values.get('texts') or {}): return self.values['texts'][key]
        cell = self.cells.get(sn, {}).get((c, r))
        if not cell: return ''
        if not cell['f']: return cell['v'] if cell['v'] is not None else ''
        return self.resolve(sn, cell['f'], depth)

    def cf_true(self, sn, fx, dc, dr, unknown=True, ctx=None):
        """is a conditional format's rule TRUE for the cell (dc, dr) from the rule's anchor? Relative references move,
        $-fixed ones stay; AND / OR / NOT / IF / ABS, comparisons, TRUE() / FALSE(), + - * /. Unknown parts -> `unknown` (TRUE
        for the planning lock: drawn open; FALSE for a font colour: drawn plain)."""
        f, odc, odr = fx
        dc += odc; dr += odr
        if ctx is not None:   # the statement rules: the row's element and its helper cells (sign, row type) are evaluated
            try: return bool(self.expr_value(sn, f, dc, dr, ctx, 0))
            except Exception: return unknown
        def ref(m):
            sh_, dcol, col_, drow, row_ = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
            c = L.colnum(col_) + (0 if dcol else dc); r = int(row_) + (0 if drow else dr)
            v = self.cell_value((sh_ or sn).strip("'!").rstrip('!'), c, r)
            if v is None: raise ValueError('unknown')
            if isinstance(v, bool): return 'True' if v else 'False'
            if isinstance(v, (int, float)): return repr(float(v))
            if str(v).upper() in ('TRUE', 'FALSE'): return 'True' if str(v).upper() == 'TRUE' else 'False'
            return repr(str(v))
        try:
            e = re.sub(r'"((?:[^"]|"")*)"', lambda q: repr(q.group(1).replace('""', '"')), f)
            e = re.sub(r"('?[^'!(),=<>\s]+'?!)?(\$?)([A-Z]{1,3})(\$?)(\d+)(?![\w(])", ref, e)
            e = re.sub(r'\bTRUE\(\)|\bTRUE\b', 'True', e); e = re.sub(r'\bFALSE\(\)|\bFALSE\b', 'False', e)
            e = e.replace('<>', '!=').replace('>=', '\x01').replace('<=', '\x02')
            e = re.sub(r'(?<![!=<>])=(?!=)', '==', e).replace('\x01', '>=').replace('\x02', '<=')
            e = re.sub(r'\bAND\(', '_and(', e, flags=re.I); e = re.sub(r'\bOR\(', '_or(', e, flags=re.I)
            e = re.sub(r'\bNOT\(', '_not(', e, flags=re.I); e = re.sub(r'\bIF\(', '_if(', e, flags=re.I)
            e = re.sub(r'\bABS\(', '_abs(', e, flags=re.I)
            if re.search(r'[A-Za-z_]\w*\(', re.sub(r'_(and|or|not|if|abs)\(', '', e)): return unknown
            env = {'_and': lambda *a: all(bool(x) for x in a), '_or': lambda *a: any(bool(x) for x in a),
                   '_not': lambda a: not a, '_if': lambda c, a=True, b=False: a if c else b, '_abs': abs, '__builtins__': {}}
            return bool(eval(e, env))   # noqa: S307 - built only from numbers, strings, comparisons and the four functions above
        except Exception:
            return unknown

    def expr_value(self, sn, f, dc, dr, ctx, depth):
        """the value of a formula (a conditional format rule or a helper cell) - IF / AND / OR / NOT / ABS / SEARCH /
        ISNUMBER, comparisons, + - * /, strings, references (relative ones moved by dc / dr). ctx {(col, row): value}
        stands in for cells the DynaRange fills (the row's element); a referenced formula cell with no probed value is
        evaluated the same way. Raises when anything is unknown (a cube read, an unknown function)."""
        if depth > 4: raise ValueError('too deep')
        lits = []
        def keep(q): lits.append(q.group(1).replace('""', '"')); return '\x00%d\x00' % (len(lits) - 1)
        e = re.sub(r'"((?:[^"]|"")*)"', keep, f.lstrip('='))       # strings out first: "Q1 2026" is no reference
        def ref(m):
            sh_, dcol, col_, drow, row_ = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
            c = L.colnum(col_) + (0 if dcol else dc); r = int(row_) + (0 if drow else dr)
            sh2 = (sh_ or sn).strip("'!").rstrip('!')
            cell = self.cells.get(sh2, {}).get((c, r))
            if sh2 == sn and (c, r) in ctx: v = ctx[(c, r)]
            elif ctx.get('_copy') and cell and cell.get('f'):
                # a DynaRange COPY row: the template's probed values belong to the root row, never to this one - what
                # follows from the row's own element (the sign, the row type) is evaluated, a cube read counts as empty
                # (0: its numbers are drawn as "..."), so the row draws its shade and no variance colour
                v = 0 if 'PALO.' in cell['f'].upper() else self.expr_value(sh2, cell['f'], 0, 0, ctx, depth + 1)
            else:
                v = self.cell_value(sh2, c, r)
                if (v is None or v == '') and cell and cell.get('f'):
                    v = self.expr_value(sh2, cell['f'], 0, 0, ctx, depth + 1)
            if v is None: raise ValueError('unknown')
            lits.append(v); return '\x00%d\x00' % (len(lits) - 1)
        e = re.sub(r"('?[^'!(),=<>\s\x00]+'?!)?(\$?)([A-Z]{1,3})(\$?)(\d+)(?![\w(\x00])", ref, e)
        e = re.sub(r'\bTRUE\(\)|\bTRUE\b', 'True', e); e = re.sub(r'\bFALSE\(\)|\bFALSE\b', 'False', e)
        e = e.replace('<>', '!=').replace('>=', '\x01').replace('<=', '\x02')
        e = re.sub(r'(?<![!=<>])=(?!=)', '==', e).replace('\x01', '>=').replace('\x02', '<=')
        for fn in ('AND', 'OR', 'NOT', 'IF', 'ABS', 'SEARCH', 'ISNUMBER'):
            e = re.sub(r'\b%s\(' % fn, '_%s(' % fn.lower(), e, flags=re.I)
        if re.search(r'[A-Za-z_]\w*\(', re.sub(r'_(and|or|not|if|abs|search|isnumber)\(', '', e)): raise ValueError('function')
        e = re.sub(r'\x00(\d+)\x00', lambda q: '_v[%s]' % q.group(1), e)
        def num(x):
            if isinstance(x, bool): return x
            if isinstance(x, (int, float)): return x
            try: return float(x)
            except (TypeError, ValueError): return x
        vals = [num(x) if not isinstance(x, str) or re.fullmatch(r'-?\d+(\.\d+)?', x or '') else x for x in lits]
        env = {'_v': vals, '_and': lambda *a: all(bool(x) for x in a), '_or': lambda *a: any(bool(x) for x in a),
               '_not': lambda a: not a, '_if': lambda c, a=True, b=False: a if c else b, '_abs': abs,
               '_search': lambda a, b: (str(b).lower().find(str(a).lower()) + 1) or None,
               '_isnumber': lambda x: isinstance(x, (int, float)) and not isinstance(x, bool), '__builtins__': {}}
        return eval(e, env)   # noqa: S307 - built only from literals, comparisons and the functions above

    def element(self, sn, name):
        for el, p in self.book['sheets'][sn].elements:
            if L.el_name(p) == name or p.get('dchart_name') == name: return el, p
        return '', {}

    def kpi_pp(self, name):
        """Round G+J: the pp difference of a % KPI card (rngKpiPP<i> = (rngKpiPctV<i> - rngKpiPctC<i>) x 100) from the probed
        card values; unknown -> -99.9 (the widest the card has to hold)."""
        i_ = name[len('rngKpiPP'):]
        kv = (self.values.get('kpis') or {})
        v = (kv.get('kpi%s.prim_viewxml' % i_) or [None])[0]; c = (kv.get('kpi%s.com1_viewxml' % i_) or [None])[0]
        return (v - c) * 100 if isinstance(v, (int, float)) and isinstance(c, (int, float)) else -99.9

    def text_of(self, v):
        """a Label / KPI text property as shown: a literal, @var from the default selection, or the readable stand-in."""
        if v is None: return ''
        s = str(v).strip()
        if not s.startswith('='): return s
        m = re.fullmatch(r'=\s*@(\w+)\s*', s)
        if m and m.group(1).lower() in self.vars: return str(self.vars[m.group(1).lower()])
        lit = re.fullmatch(r'=\s*"((?:[^"]|"")*)"\s*', s)
        if lit: return lit.group(1).replace('""', '"')
        if s.strip() == '=rngReportTitle' and 'rngreporttitle' in self.names:   # 3.0.0 (A20): the breadcrumb - the filter selections
            v = self.resolve(self.default_sheet, 'rngReportTitle', 0)
            if v is not None: return str(v)
        if '&' in s:   # ="vs "&@varX, =@varComparison&rngCmpYearTag
            def piece(p):
                p = p.strip(); q = re.fullmatch(r'"((?:[^"]|"")*)"', p); w = re.fullmatch(r'@(\w+)', p)
                if q: return q.group(1).replace('""', '"')
                if w and w.group(1).lower() in self.vars: return str(self.vars[w.group(1).lower()])
                if re.fullmatch(r'[A-Za-z_][\w.]*', p) and p.lower() in self.names:   # a workbook name (rngCmpYearTag)
                    v = self.resolve(self.default_sheet, p, 0)
                    return None if v is None else str(v)
                pp_ = re.fullmatch(r'TEXT\((rngKpiPP\d+),"\+0\.0;-0\.0;0\.0"\)', p)   # Round G+J: a % KPI card's pp difference
                if pp_: return '%+.1f' % self.kpi_pp(pp_.group(1))
                pps_ = re.fullmatch(r'IF\(ROUND\((rngKpiPP\d+),1\)>0,"\+",IF\(ROUND\(\1,1\)<0,"−",""\)\)', p)   # import 12-04: its sign
                if pps_:
                    v_ = round(self.kpi_pp(pps_.group(1)), 1); return '+' if v_ > 0 else '−' if v_ < 0 else ''
                ppa_ = re.fullmatch(r'TEXT\(ABS\((rngKpiPP\d+)\),"0\.0"\)', p)   # ... and its size
                if ppa_: return '%.1f' % abs(self.kpi_pp(ppa_.group(1)))
                return None
            parts = [piece(p) for p in re.split(r'&(?=(?:[^"]*"[^"]*")*[^"]*$)', s[1:])]
            if all(p is not None for p in parts): return ''.join(parts)
        return L.text_show(s)


# ------------------------------------------------------------------ drawing
class Canvas:
    def __init__(self, w, h, scale=1):
        self.im = Image.new('RGB', (int(w), int(h)), (223, 227, 232)); self.d = ImageDraw.Draw(self.im)

    def box(self, x, y, w, h, fill=None, radius=0, outline=None, width=1):
        if w <= 0 or h <= 0: return
        xy = [int(round(x)), int(round(y)), int(round(x + w)) - 1, int(round(y + h)) - 1]
        xy[2], xy[3] = max(xy[0], xy[2]), max(xy[1], xy[3])   # a bar thinner than a pixel is still one pixel
        if radius: self.d.rounded_rectangle(xy, radius=int(radius), fill=fill, outline=outline, width=width)
        else: self.d.rectangle(xy, fill=fill, outline=outline, width=width)

    def text(self, x, y, t, px, bold=False, color=INK, clip=None, anchor='la'):
        if not t: return
        im = self.im
        if clip:
            cx, cy, cw, ch = [int(round(v)) for v in clip]
            if cw <= 0 or ch <= 0: return
            layer = Image.new('RGBA', (cw, ch), (0, 0, 0, 0)); dd = ImageDraw.Draw(layer)
            dd.text((x - cx, y - cy), str(t), font=font(px, bold), fill=color + (255,), anchor=anchor)
            im.paste(layer, (cx, cy), layer)
        else:
            self.d.text((x, y), str(t), font=font(px, bold), fill=color, anchor=anchor)


def top_split(f, sep):
    """split a formula at sep where it stands outside strings and outside parentheses."""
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


def _near(a, b):
    return a is not None and b is not None and sum(abs(i - j) for i, j in zip(a, b)) < 24


def _head_cell(rep, sn, c, r):
    """3.0.0 (2026-12-01): True when cell (c, r) is a column header - a bold text or formula, no number."""
    t2, k2, cl2 = rep.shown(sn, c, r)
    return bool(cl2) and (bool(t2) or bool(cl2.get('f'))) and k2 != 'num' and bool(rep.st.xf(cl2['s'])['font'][1])


def certain(t):
    """a text known for sure (not a stand-in for a formula the script cannot evaluate offline)."""
    t = str(t)
    return not ('‹' in t or 'ƒ' in t or t.endswith(' …') or t.startswith('='))


def _style_json(p):
    try: return json.loads(p.get('style') or '{}')
    except ValueError: return {}


def _data_json(p):
    try: return json.loads(p.get('data') or '{}')
    except ValueError: return {}


def _px(v, d):
    try: return float(str(v).replace('px', ''))
    except (TypeError, ValueError): return d


def last_data(ms, k):
    """index of the last month whose value k is not 0 / empty (-1 = none) - the widget's lastData()."""
    for i in range(len(ms) - 1, -1, -1):
        if ms[i].get(k): return i
    return -1


class Renderer:
    def __init__(self, rep, canvas_sheet):
        self.rep, self.sn = rep, canvas_sheet
        self.err, self.warn, self.marks = [], [], []

    def flag(self, kind, msg, box=None, warn=False):
        (self.warn if warn else self.err).append('look: %s - %s' % (kind, msg))
        if box is not None and not warn: self.marks.append(box)

    def label_errors(self, name, labels, box):
        """a chart category, series or heatmap label that is an error value (#VALUE! from a missing Name attribute,
        Finance 2026-11-20): Jedox then draws 0 / 1, 2, 3 on the axis and a bridge reads its label column as a value."""
        bad = [str(t).strip() for t in labels if isinstance(t, str) and str(t).strip() in ERRV]
        if bad:
            self.flag('on screen', 'chart %s: %d label(s) show %s - fix the label cells (a Name lookup on a dimension without a '
                      'Name attribute shows the element itself)' % (name, len(bad), bad[0]), box)

    # ---- components
    def label(self, cv, n, x, y, w, h):
        _, p = self.rep.element(self.sn, n.get('name'))
        st, d = _style_json(p), _data_json(p)
        f = st.get('font') or {}
        px = _px(f.get('size'), 12) * (4 / 3 if str(f.get('unit', 'px')) == 'pt' else 1)
        bold = int(_px(f.get('weight'), 400)) >= 600
        col = rgb(f.get('color'), INK)
        bg = rgb(st.get('bgColor'))
        if bg: cv.box(x, y, w, h, fill=bg)
        t = d.get('text') if d.get('text') not in (None, '') else self.rep.text_of(p.get('text') or p.get('formula'))
        pt, pr, pb, pl = [_px(st.get('padding', {}).get(k), 0) for k in ('top', 'right', 'bottom', 'left')] if isinstance(st.get('padding'), dict) else (0, 4, 0, 4)
        need = text_w(t, px, bold)
        if t and certain(t) and need > w - pl - pr + TOL:
            self.flag('text cut', 'Label %s "%s" needs %d px, its box has %d' % (n.get('name'), str(t)[:40], need + pl + pr, w), (x, y, w, h))
        va = st.get('textVerAlign') or 'bottom'
        ha = st.get('textAlign') or st.get('textHorAlign') or 'left'
        ty = y + pt + (h - pt - pb) / 2 if va in ('middle', 'center') else (y + pt if va == 'top' else y + h - pb - 2)
        anc = {'left': 'l', 'center': 'm', 'right': 'r'}.get(ha, 'l') + ('m' if va in ('middle', 'center') else 'a' if va == 'top' else 'd')
        tx = x + pl if anc[0] == 'l' else (x + w / 2 if anc[0] == 'm' else x + w - pr)
        cv.text(tx, ty, t, px, bold, col, clip=(x, y, w, h), anchor=anc)

    def combo(self, cv, n, x, y, w, h):
        _, p = self.rep.element(self.sn, n.get('name'))
        d = _data_json(p)
        lab = self.rep.text_of(p.get('label')) or d.get('label') or n.get('name')
        var = str(d.get('tvar') or '').lower()
        val = self.rep.vars.get(var, d.get('selval', ''))
        dim = None
        try: dim = (json.loads(p.get('_gendata') or 'null') or [[None, None, None]])[0][2]
        except (ValueError, TypeError, IndexError, KeyError): dim = None
        if dim: val = self.rep.name_of(dim, val)
        cv.text(x, y + 2, lab, 12, True, INK, clip=(x, y, w, 20))
        bh = min(34, max(24, h - 24))
        cv.box(x, y + h - bh, w, bh, fill=(255, 255, 255), radius=4, outline=LINE)
        cv.text(x + 10, y + h - bh / 2, val, 12, False, INK, clip=(x + 1, y + h - bh, w - 28, bh), anchor='lm')
        cv.text(x + w - 16, y + h - bh / 2, 'v', 10, True, MUTED, anchor='mm')
        if certain(lab) and text_w(lab, 12, True) > w + TOL:
            self.flag('text cut', 'ComboBox %s label "%s" wider than %d px' % (n.get('name'), lab, w), (x, y, w, h))
        if val and certain(val) and text_w(val, 12) > w - 38 + TOL:
            self.flag('text cut', 'ComboBox %s shows "%s" (%d px) in a %d px box' % (n.get('name'), val, text_w(val, 12), w - 38), (x, y, w, h))

    def kpi(self, cv, n, x, y, w, h):
        _, p = self.rep.element(self.sn, n.get('name'))
        st = _style_json(p); pd = st.get('padding') or {}
        pt, pr, pb, pl = (_px(pd.get('top'), 12), _px(pd.get('right'), 16), _px(pd.get('bottom'), 12), _px(pd.get('left'), 16))
        cv.box(x, y, w, h, fill=(255, 255, 255), radius=12, outline=(236, 236, 236))
        title = (self.rep.text_of(p.get('title')) or n.get('name')).upper()
        kv = (self.rep.values.get('kpis') or {})
        v = (kv.get('%s.prim_viewxml' % n.get('name')) or [None])[0]
        c = (kv.get('%s.com1_viewxml' % n.get('name')) or [None])[0]
        # the card's own number format (KPIDATA's third argument): a percentage KPI shows 12.3% (3.0.0, A8), else 72.07M
        pfmt = re.search(r'SELF\("prim_viewxml"\)\)\s*,\s*"([^"]*%)"\s*,', p.get('dsrc') or '')
        short = (lambda x: '%.1f%%' % (x * 100)) if pfmt else fmt_short
        val = short(v) if isinstance(v, (int, float)) else (str(v) if v not in (None, '') else '—')
        cap = self.rep.text_of(p.get('com1_lbl'))
        cm_ = st.get('comparisons')
        cm_ = list(cm_.values()) if isinstance(cm_, dict) else (cm_ or [])
        no_var = bool(cm_) and all(((c_.get('indicator') or {}).get('visibility') or {}).get('showVariance') is False for c_ in cm_)
        if no_var and isinstance(v, (int, float)) and isinstance(c, (int, float)):   # Round G+J: a % KPI card - symbol, no relative %
            capt = '%s   vs %s %s' % ('▲' if v >= c else '▼', short(c), cap)
        elif isinstance(v, (int, float)) and isinstance(c, (int, float)) and c:
            pct = (v - c) / abs(c) * 100
            capt = '%s %.1f%%   vs %s %s' % ('▲' if pct >= 0 else '▼', abs(pct), short(c), cap)
        else:
            capt = ('vs %s' % cap) if cap else ''
        iw = w - pl - pr
        cv.text(x + pl, y + pt, title, 13, False, MUTED, clip=(x + pl, y, iw, h))
        cv.text(x + pl, y + pt + 20, val, 28, True, INK, clip=(x + pl, y, iw, h))
        cv.text(x + pl, y + pt + 58, capt, 12, False, MUTED, clip=(x + pl, y, iw, h))
        for what, t, px, b in (('title', title, 13, False), ('value', val, 28, True), ('caption', capt, 12, False)):
            if t and certain(t) and text_w(t, px, b) > iw + TOL:
                self.flag('text cut', 'KPI %s %s "%s" needs %d px, the card has %d' % (n.get('name'), what, t[:40], text_w(t, px, b), iw), (x, y, w, h))
        if v in (0, 0.0) or (isinstance(v, str) and v in ERRV):
            self.flag('on screen', 'KPI %s shows %s in the default selection' % (n.get('name'), v), (x, y, w, h))

    def frame(self, cv, n, x, y, w, h):
        sn = n.get('sheet'); sh = self.rep.book['sheets'].get(sn)
        if not sh: self.flag('frame cut', 'frame %s: sheet %s missing' % (n.get('name'), sn), (x, y, w, h)); return
        _, fp = self.rep.element(sn, n.get('name'))
        rr = L.parse_range(fp.get('lctn')) if fp else None
        if not rr: self.flag('frame cut', 'frame %s has no range' % n.get('name'), (x, y, w, h)); return
        _, c1, r1, c2, r2 = rr
        cv.box(x, y, w, h, fill=(255, 255, 255))
        self._open_unsure = False   # R20: set when a DynaRange of this frame opens without its profile hierarchy
        rows = self.expanded_rows(sh, sn, c1, r1, c2, r2)
        sure_ = not self._open_unsure   # the opened table is known: its height can be judged against the mockup
        cfs = cf_ranges(sh)
        cols = Renderer.expanded_cols(self, sh, c1, r1, c2, r2)   # [(column, px, None | (header text, is-a-copy, element, header row))]
        clip = (x, y, w, h)
        vis_r, vis_b = x, y     # the right / bottom edge of what is visible (text, a fill, a border): empty spare
                                # columns and rows inside the range are white in Jedox too, so they are never "cut"
        yy = y
        cut_cells, cut_text, cut_head = [], [], []
        mg = {}   # 3.0.0 (2026-12-01): one-row merged ranges, top-left (column, row) -> last column (a block header spans its block)
        for ref_ in re.findall(r'<mergeCell ref="([^"]+)"', sh.xml or ''):
            pr_ = L.parse_range(ref_)
            if pr_ and pr_[2] == pr_[4] and pr_[3] > pr_[1]: mg[(pr_[1], pr_[2])] = pr_[3]
        for (r, rh, label, depth) in rows:
            if not rh: continue
            xx = x
            for c, cw, hl in cols:
                text, kind, cell = self.rep.shown(sn, c, r)
                if label is not None:   # a DynaRange row: the element in its column, values only for the probed first block
                    if label[0] == c:
                        text, kind = label[1], 'text'; self.rep.unknown.discard('%s!%s%d' % (sn, L.colname(c), r))
                    elif label[2] and (kind in ('num', 'fx') or (cell and cell.get('f'))): text, kind = '…', 'fx'   # a copy row: nothing probed (an arrow too)
                if hl is not None:   # a horizontal DynaRange column (D25): the period in its header cell, values only for the first
                    if r == hl[3]:
                        text, kind = hl[0], 'text'; self.rep.unknown.discard('%s!%s%d' % (sn, L.colname(c), r))
                    elif hl[1] and (kind in ('num', 'fx') or (cell and cell.get('f'))): text, kind = '…', 'fx'
                xf = self.rep.st.xf(cell['s'] if cell else None)
                fill = xf['fill']
                rt = label[3] if label is not None else r
                fcol = None; bord = xf['border']
                st_ = self.rep.st
                ctx = {(label[0], label[3]): label[4], '_copy': bool(label[2])} if (label is not None and len(label) > 4) else {}
                cf_fill = False   # a conditional format already painted the cell (Excel: the earlier rule wins)
                for a1, b1, a2, b2, dx, fx in cfs:
                    if not (a1 <= c <= a2 and b1 <= rt <= b2) or dx >= len(st_.dxf): continue
                    if st_.dxf_lock[dx]:     # 12-07 the lock rule: a closed input cell white, an open one keeps its static blue (unknown = drawn open)
                        if st_.dxf[dx] and not cf_fill and self.rep.cf_true(sn, fx, c - a1, rt - b1, unknown=False): fill = st_.dxf[dx]; cf_fill = True
                        continue
                    if st_.dxf_prot[dx]:     # the planning lock: as before (unknown = drawn open)
                        if st_.dxf[dx] and self.rep.cf_true(sn, fx, c - a1, rt - b1): fill = st_.dxf[dx]
                        continue
                    if not self.rep.cf_true(sn, fx, c - a1, rt - b1, unknown=False, ctx=ctx): continue
                    if st_.dxf[dx]: fill = st_.dxf[dx]; cf_fill = True
                    if st_.dxf_font[dx]: fcol = st_.dxf_font[dx]
                    if st_.dxf_border[dx]: bord = dict(bord or {}, **st_.dxf_border[dx])
                if fill and fill != (255, 255, 255): self._clipped_box(cv, xx, yy, cw, rh, fill, clip)
                self._borders(cv, xx, yy, cw, rh, bord, clip)
                pt_, bold, col = xf['font']; px = pt_ * 4 / 3
                if fcol: col, bold = (fcol[0] or col), (bold or fcol[1])
                if text and kind != 'bad' and _near(col, fill or (255, 255, 255)): text = ''   # white on white: a helper value nobody sees
                if (fill and fill != (255, 255, 255)) or xf['border'] or (text and kind != 'fx'):
                    vis_r, vis_b = max(vis_r, xx + cw), max(vis_b, yy + rh)
                if text:
                    if kind == 'fx': col = (191, 191, 191)
                    if kind == 'bad': col = (220, 38, 38)
                    ind = xf['indent'] * 9 + (depth * 12 if label is not None and label[0] == c else 0)
                    right = (xf['h'] == 'right') or (xf['h'] is None and kind == 'num')
                    center = xf['h'] == 'center'
                    need = text_w(text, px, bold) + 6 + ind      # Jedox pads a cell ~3 px each side (calibrated: 72,074,745 bold 9 pt is cut in 63 px)
                    if right: cv.text(xx + cw - 3, yy + rh / 2, text, px, bold, col, clip=(xx, yy, cw, rh), anchor='rm')
                    elif center: cv.text(xx + cw / 2, yy + rh / 2, text, px, bold, col, clip=(xx, yy, cw, rh), anchor='mm')
                    spill, blocker = cw, None
                    span = mg.get((c, r)) if label is None and hl is None else None
                    if not right and not center and span:   # a merged range: the text has the range, no more (Jedox)
                        spill = cw + sum(w2 for c_, w2, _ in cols if c < c_ <= span)
                        cv.text(xx + 3 + ind, yy + rh / 2, text, px, bold, col, clip=(xx, yy, spill, rh), anchor='lm')
                    elif not right and not center:
                        # text runs on over the empty cells to its right (as in Jedox), up to the frame edge
                        seen_ = False; over = []
                        for c_, w2, _ in cols:
                            if not seen_:   # the columns after THIS one (a horizontal DynaRange repeats its column)
                                seen_ = c_ == c and _ is hl
                                continue
                            t2, k2, cl2 = self.rep.shown(sn, c_, r)
                            if t2 or (cl2 and cl2.get('f')) or (label is not None and label[0] == c_): blocker = k2 if t2 else 'fx'; break
                            spill += w2; over.append(c_)
                        # 3.0.0 (2026-12-01): a header over a block of columns (the row below holds their column headers)
                        # does NOT run on in Jedox - "Budget 202" was cut at its own cell edge (import 2026-11-30)
                        # a block header = a header over a row of bold column headers that also carries the block's own
                        # conditional format across those columns (the scenario bar under a version header)
                        head = label is None and hl is None and kind == 'text' and need > cw + TOL and over and \
                            any(a1 == c and b1 <= r <= b2 and a2 > c for a1, b1, a2, b2, _dx, _fx in cfs) and \
                            any(_head_cell(self.rep, sn, c_, r + 1) for c_ in over)
                        if head:
                            spill, blocker = cw, None
                            if yy - y < h and certain(text):
                                cut_head.append('%s%d "%s" needs %d px, its cell has %d' % (L.colname(c), r, text[:30], need, cw))
                        cv.text(xx + 3 + ind, yy + rh / 2, text, px, bold, col, clip=(xx, yy, spill, rh), anchor='lm')
                        if blocker in ('fx',): spill = 10 ** 6   # the next cell is a formula not known offline: not judged
                    if kind == 'num' and need > cw + TOL and yy - y < h:
                        cut_cells.append('%s%d "%s" needs %d px, column %s is %d' % (L.colname(c), r, text, need, L.colname(c), cw))
                    elif kind == 'text' and need > spill + TOL and yy - y < h and text != '…' and certain(text) \
                            and not (cut_head and cut_head[-1].startswith('%s%d "' % (L.colname(c), r))) \
                            and not (xf.get('fmt') == '@' and cell and cell.get('f')):   # D26d: a typed note longer than its column - Jedox shows it on click
                        cut_text.append('%s%d "%s" needs %d px, has %d' % (L.colname(c), r, text[:30], need, spill))
                    if kind == 'bad' and yy - y < h:
                        self.flag('on screen', '%s!%s%d shows %s' % (sn, L.colname(c), r, text[:40]), (xx, yy, cw, rh))
                xx += cw
            yy += rh
        if cut_cells:
            self.flag('number cut', 'frame %s: %d number(s) wider than their column, e.g. %s - widen the column'
                      % (n.get('name'), len(cut_cells), '; '.join(cut_cells[:3])), (x, y, w, h))
        if cut_text:
            self.flag('text cut', 'frame %s: %d text(s) cut by the next column, e.g. %s - widen the column'
                      % (n.get('name'), len(cut_text), '; '.join(cut_text[:3])), (x, y, w, h))
        if cut_head:
            self.flag('text cut', 'frame %s: %d block header(s) cut by their own column, e.g. %s - Jedox does not run a header '
                      'on over the columns of its block (import 2026-11-30); merge it across them (wss_compile.py does)'
                      % (n.get('name'), len(cut_head), '; '.join(cut_head[:3])), (x, y, w, h))
        for _, q in sh.elements:   # a chart anchored inside the frame
            if q.get('type') != 'dchart': continue
            rq = L.parse_range(q.get('lctn'))
            if not rq or not (c1 <= rq[1] <= c2 and r1 <= rq[2] <= r2): continue
            ox = sum(sh.col_px(c) for c in range(c1, rq[1])); oy = sum(sh.row_px(r_) for r_ in range(r1, rq[2]))
            sz = L._size(q) or (300, 200)
            self.chart(cv, q, x + ox, y + oy, sz[0], sz[1], L.el_name(q))
        th, tw = vis_b - y, vis_r - x
        if not hasattr(self, 'frame_th'): self.frame_th = {}
        # Round B (R20): the opened table's height for --mockup - its rows down to the last DynaRange row or the last row that
        # holds a cell (a value, a formula or a style); the empty spare rows below it are not part of the table
        used_ = {r_ for (c_, r_) in list(sh.used) + list(sh.styled) if c1 <= c_ <= c2}
        acc_, rows_h = 0, 0
        for (r_, rh_, lb_, _d) in rows:
            acc_ += rh_ or 0
            if lb_ is not None or r_ in used_: rows_h = acc_
        self.frame_th[n.get('name')] = (rows_h, h, sure_)
        mh_ = L.num(n.get('maxHeight'), 0) or 0
        # a large tree in a frame with frozen header rows SCROLLS - nothing is cut, as long as the frame is as tall as its Max
        # height (or its whole content): a smaller frame over a frozen tree is still cut (a card raised too little)
        frozen = bool(n.get('isFrozen')) and int(L.num(n.get('frozenRows'), 0) or 0) > 0 and mh_ and h >= min(th, mh_) - TOL
        if frozen and th > h + TOL:
            self.notes = getattr(self, 'notes', []) + ['frame %s scrolls: %d px of rows in a %d px frame, %d header row(s) frozen'
                                                       % (n.get('name'), th, h, int(L.num(n.get('frozenRows'), 0)))]
        elif th > h + TOL:
            dyn = any(lb is not None for _, _, lb, _ in rows)
            self.flag('frame cut', 'frame %s shows %d px of rows%s in a %d px card - the last %d px are cut; raise the card or '
                      'shorten the table' % (n.get('name'), th, ' (the DynaRange opened)' if dyn else '', h, th - h), (x, y, w, h))
        dyn_ = any(lb is not None for _, _, lb, _ in rows)
        if not dyn_ and th and h - th > 60 and not any(q.get('type') == 'dchart' for _, q in sh.elements):
            self.flag('white space', 'frame %s: %d px of rows in a %d px card - %d px empty below the table; lower the card'
                      % (n.get('name'), th, h, h - th), warn=True)
        side_ = bool(n.get('isFrozen')) and n.get('scroll') is True and int(L.num(n.get('frozenColumns'), 0) or 0) > 0   # worker D (opt-in)
        if tw > w + TOL + 8 and side_:   # a monthly view: the frame scrolls sideways, its left columns frozen - nothing is cut
            self.notes = getattr(self, 'notes', []) + ['frame %s scrolls sideways: %d px of columns in a %d px frame, %d column(s) frozen'
                                                       % (n.get('name'), tw, w, int(L.num(n.get('frozenColumns'), 0)))]
        elif tw > w + TOL + 8:
            self.flag('frame cut', 'frame %s: its columns are %d px wide, the card %d px - Jedox widens the card past the grid (it no '
                      'longer lines up with the bands above) or cuts the right columns; narrow the columns' % (n.get('name'), tw, w), (x, y, w, h))

    def expanded_rows(self, sh, sn, c1, r1, c2, r2):
        """[(row, px, label, depth)]: the frame's rows; a DynaRange's block is repeated for the elements it opens with
        (--profile hierarchy), label = (column, element name, is-a-copy, template row). Several DynaRanges stacked in the
        frame (opt-in "blocks", one template row each, 2026-11-24) are opened one after the other, top down."""
        hbs = []
        nest = Renderer._nested(self, sh, c1, r1, c2, r2)
        more = Renderer._nested_all(self, sh, c1, r1, c2, r2) if nest else []
        if len(more) > 1:   # Round G+J: a 3-level table - one nested pair per level-1 section, its title row above each, top down
            out, nxt = [], r1
            for o_, i_ in more:
                out += [(r, sh.row_px(r), None, 0) for r in range(nxt, o_['src'][1])] + Renderer._open_nest(self, sh, o_, i_)
                nxt = o_['src'][3] + 1
            return out + [(r, sh.row_px(r), None, 0) for r in range(nxt, r2 + 1)]
        if nest:   # D24: two nested vertical DynaRanges - each outer element = its title rows + the inner tree + the spacer
            return [(r, sh.row_px(r), None, 0) for r in range(r1, nest[0]['src'][1])] + Renderer._open_nest(self, sh, *nest) + \
                   [(r, sh.row_px(r), None, 0) for r in range(nest[0]['src'][3] + 1, r2 + 1)]
        for _, q in sh.elements:
            if q.get('type') != 'hb': continue
            try: d = json.loads(q.get('hbdata') or '{}')
            except ValueError: continue
            if int(d.get('dir') or 0) != 0: continue   # a horizontal DynaRange opens columns (expanded_cols), never rows
            src = d.get('src')   # its element column inside the frame (D25: the rows' area starts left of the frame, at the helper)
            if src and c1 <= src[0] + (d.get('dcell') or [0, 0])[0] <= c2 and r1 <= src[1] <= r2: hbs.append(d)
            if hbs and len(hbs) == 1 and not Renderer._stacked(self, sh, c1, r1, c2, r2): break   # one DynaRange: the first, as before
        if not hbs: return [(r, sh.row_px(r), None, 0) for r in range(r1, r2 + 1)]
        hbs.sort(key=lambda d: d['src'][1])
        out, nxt = [], r1
        for hb in hbs:
            sc, sr, ec, er = hb['src']
            if sr < nxt: continue   # overlapping templates: not a stack - the first one wins
            out += [(r, sh.row_px(r), None, 0) for r in range(nxt, sr)]
            out += Renderer._open_hb(self, sh, hb)   # (a plain call: tests pass a stand-in object)
            nxt = er + 1
        out += [(r, sh.row_px(r), None, 0) for r in range(nxt, r2 + 1)]
        return out

    def _stacked(self, sh, c1, r1, c2, r2):
        """True when more than one DynaRange template starts inside the frame range (stacked blocks)."""
        n = 0
        for _, q in sh.elements:
            if q.get('type') != 'hb': continue
            try: d_ = json.loads(q.get('hbdata') or '{}')
            except ValueError: continue
            src = d_.get('src')
            if int(d_.get('dir') or 0) != 0: continue
            if src and c1 <= src[0] + (d_.get('dcell') or [0, 0])[0] <= c2 and r1 <= src[1] <= r2: n += 1
        return n > 1

    def _vert(self, sh):
        out = []
        for _, q in sh.elements:
            if q.get('type') != 'hb': continue
            try: d_ = json.loads(q.get('hbdata') or '{}')
            except ValueError: continue
            if int(d_.get('dir') or 0) == 0 and isinstance(d_.get('src'), list) and len(d_['src']) == 4: out.append(d_)
        return out

    def _nested(self, sh, c1, r1, c2, r2):
        """(outer, inner) when two vertical DynaRanges nest (D24: the inner area strictly inside the outer one) and the
        outer one's rows start inside the frame range; else None."""
        v = Renderer._vert(self, sh)
        for o in v:
            so = o['src']
            if not (r1 <= so[1] <= r2 and so[0] <= c2 and so[2] >= c1): continue
            for i in v:
                si = i['src']
                if i is not o and so[0] < si[0] and si[2] < so[2] and so[1] < si[1] and si[3] < so[3]: return (o, i)
        return None

    def _nested_all(self, sh, c1, r1, c2, r2):
        """Round G+J: every (outer, inner) nested pair whose outer rows start inside the frame range, top down (a 3-level
        table stacks one pair per level-1 section); overlapping pairs: the first wins."""
        v = Renderer._vert(self, sh)
        out = []
        for o in sorted(v, key=lambda d_: d_['src'][1]):
            so = o['src']
            if not (r1 <= so[1] <= r2 and so[0] <= c2 and so[2] >= c1): continue
            if out and so[1] <= out[-1][0]['src'][3]: continue
            i = next((i for i in v if i is not o and so[0] < i['src'][0] and i['src'][2] < so[2] and so[1] < i['src'][1] and i['src'][3] < so[3]), None)
            if i is not None: out.append((o, i))
        return out

    def _tree_of(self, hb):
        """[(element, depth)] a DynaRange opens with: its root and the descendants down to its level (profile hierarchy)."""
        dim = re.search(r'PALO\.SUBSET\([^,]+,"([^"]+)"', hb.get('ss_func') or '')
        dim = dim.group(1) if dim else None
        root = hb.get('_preview_val')
        level = int(hb.get('level') or 1)
        h = (self.rep.prof.get('hierarchy') or {}).get(dim) if dim else None
        if not (h and root in h):
            self._open_unsure = True   # R20: drawn with its root only - the opened height is not known
            return dim, [(root, 0)]
        pg_ = Renderer._page_of(self, hb, h, root)   # Round G+J (opt-in): a paged list opens with one page of base members
        if pg_ is not None: return dim, pg_
        els = []
        tf_ = re.search(r'PALO\.TFILTER\("((?:[^"]|"")*)"', hb.get('ss_func') or '') if int(hb.get('dir') or 0) == 1 else None
        try: keep = re.compile(tf_.group(1).replace('""', '"')) if tf_ else None   # D25: the Month regex (no YTD / QTD / R12 ...)
        except re.error: keep = None
        zoom = Renderer._grid_zoom(self, hb, h) if int(hb.get('dir') or 0) == 1 and not tf_ else None   # smart grid (opt-in)
        if zoom is not None: keep = zoom
        def walk(e, dp):
            if str(e).startswith('~'): return
            if keep is not None and not keep.search(str(e)):
                if zoom is None: return
                for ch in (h.get(e) or {}).get('children', []): walk(ch, dp)   # a zoom skips a level, never its children (worker D: the
                # skipped level is no level of the subset - Jedox counts "begin at level" on what it shows)
                return
            els.append((e, dp))
            if dp + 1 < level:
                for ch in (h.get(e) or {}).get('children', []): walk(ch, dp + 1)
        walk(root, 0)
        return dim, els

    def _grid_zoom(self, hb, h):
        """smart grid (opt-in): the regex a time-axis zoom (TFILTER(rngGridRx_<tag>)) gives at the opening selection - its
        Parameter formula evaluated with the profile hierarchy (wss_grid.zoom_regex); None for every other DynaRange."""
        mz = re.search(r'PALO\.TFILTER\((rngGridRx_\w+)\s*,', hb.get('ss_func') or '')
        if not mz: return None
        try:
            import wss_grid as G_
            ref = self.rep.names.get(mz.group(1).lower()) or ''
            mr = re.fullmatch(r"=?'?([^'!]+)'?!\$?([A-Z]{1,3})\$?(\d+)", ref)
            cell = self.rep.cells.get(mr.group(1), {}).get((L.colnum(mr.group(2)), int(mr.group(3)))) if mr else None
            def var(v):
                x = self.rep.vars.get(v.lower())
                if x is None:
                    x = self.rep.resolve(self.rep.default_sheet, 'rngInit_' + v, 0)
                    if x is None and self.rep.names.get(('rngInit_' + v).lower()):
                        x = self.rep.resolve(self.rep.default_sheet, self.rep.names[('rngInit_' + v).lower()], 0)
                if x is None: raise ValueError('no value for @%s' % v)
                return x
            def ref(nm_):   # worker D: another zoom Parameter cell (rngGridFocus_<tag>)
                r_ = self.rep.names.get(nm_.lower()) or ''
                m_ = re.fullmatch(r"=?'?([^'!]+)'?!\$?([A-Z]{1,3})\$?(\d+)", r_)
                c_ = self.rep.cells.get(m_.group(1), {}).get((L.colnum(m_.group(2)), int(m_.group(3)))) if m_ else None
                if not c_ or not c_.get('f'): raise ValueError('no formula for %s' % nm_)
                return c_['f']
            return G_.zoom_regex(cell['f'], var, h, ref) if cell and cell.get('f') else None
        except Exception:
            return None

    def _page_of(self, hb, h, root):
        """a paged DynaRange (HFILTER Hide 2 + PALO.SORT Limit_count, wss_entry.py): [(base element, 0)] of its first page -
        the base members under the root, depth first ("~" skipped), as many as the page size; None for any other DynaRange."""
        ss = hb.get('ss_func') or ''
        mh = re.search(r'PALO\.HFILTER\(([^()]*)\)', ss); ms = re.search(r'PALO\.SORT\(([^()]*)\)', ss)
        if not mh or not ms: return None
        ha, sa = [x.strip() for x in mh.group(1).split(',')], [x.strip() for x in ms.group(1).split(',')]
        if len(ha) < 4 or ha[3] != '2' or len(sa) < 8 or not sa[7]: return None
        n = sa[7]
        if not n.isdigit():
            try: n = self.rep.resolve(self.rep.default_sheet, n, 0)
            except Exception: n = None
        try: n = int(float(n))
        except (TypeError, ValueError): return None
        out, seen = [], set()
        def walk(e):
            if e in seen or str(e).startswith('~'): return
            seen.add(e)
            kids = (h.get(e) or {}).get('children') or []
            if not kids and e != root: out.append((e, 0))
            for k in kids: walk(k)
        walk(root)
        return out[:max(1, n)] or [(root, 0)]

    def _open_nest(self, sh, outer, inner):
        """the rows of a nested pair: for every outer element its template block - the title row(s) above the inner
        template (the outer element in its cell), the inner tree (_open_hb), the rows below it (the spacer). Values are probed
        for the first section only; later sections show "…"."""
        so, si = outer['src'], inner['src']
        dcol = so[0] + (outer.get('dcell') or [0, 0])[0]
        dim, els = Renderer._tree_of(self, outer)
        if len(els) == 1 and int(outer.get('level') or 1) > 1 and not ((self.rep.prof.get('hierarchy') or {}).get(dim)):
            self.warn.append('look: not drawn - DynaRange over %s drawn with its first element only (no --profile hierarchy): '
                             'the opened table is longer' % dim)
        inner_rows = Renderer._open_hb(self, sh, inner)
        out = []
        for k, (e, dp) in enumerate(els):
            for r in range(so[1], so[3] + 1):
                if si[1] <= r <= si[3]:
                    if r == si[1]:
                        for (rr, px, lb, d2) in inner_rows:
                            out.append((rr, px, (lb[0], lb[1], lb[2] or k > 0, lb[3], lb[4]) if lb else lb, d2))
                    continue
                out.append((r, sh.row_px(r), (dcol, self.rep.name_of(dim, e) if r == so[1] else '', k > 0, r, e), dp if r == so[1] else 0))
        return out

    def expanded_cols(self, sh, c1, r1, c2, r2):
        """[(column, px, hl)]: the frame's columns; a horizontal DynaRange's template column (D25) once per period it opens
        (its root - the selected period - and the descendants down to its level: the profile hierarchy, else the time naming
        of the profile), hl = (header text, is-a-copy, element, the header row it writes into)."""
        hz = {}
        for _, q in sh.elements:
            if q.get('type') != 'hb': continue
            try: d_ = json.loads(q.get('hbdata') or '{}')
            except ValueError: continue
            src = d_.get('src')
            if int(d_.get('dir') or 0) == 1 and isinstance(src, list) and len(src) == 4 and c1 <= src[0] <= c2 and src[1] <= r2 and src[3] >= r1:
                hz[src[0]] = d_
        out = []
        for c in range(c1, c2 + 1):
            px = sh.col_px(c)
            if not px: continue
            if c not in hz: out.append((c, px, None)); continue
            d_ = hz[c]
            dim, els = Renderer._tree_of(self, d_)
            if len(els) == 1: els = Renderer._time_tree(self, dim, d_.get('_preview_val'), int(d_.get('level') or 1))
            root = d_.get('_preview_val'); hr = d_['src'][1] + (d_.get('dcell') or [0, 0])[1]
            for e, _ in els: out.append((c, px, (self.rep.name_of(dim, e), e != root, e, hr)))
        return out

    def _time_tree(self, dim, root, level):
        """a time DynaRange without a profile hierarchy: its year, quarters and months from the element list read in the
        profile's time naming (wss_time) - top down, each quarter before its months."""
        try:
            import wss_time as T_
        except ImportError: return [(root, 0)]
        pat = (self.rep.prof.get('time') or {}).get(dim) or {}
        els = (self.rep.prof.get('elements') or {}).get(dim) or []
        p0 = T_.parse(pat, str(root)) if pat else None
        if not p0 or p0[0] != 'year' or level < 2: return [(root, 0)]
        qs, ms = {}, {}
        for e in els:
            p_ = T_.parse(pat, str(e))
            if not p_ or p_[1] != p0[1] or re.search(r'(?i)(YTD|YTG|QTD|QTG|[Rr]12)$', str(e)): continue
            if p_[0] == 'quarter': qs[p_[2]] = e
            elif p_[0] == 'month': ms[p_[2]] = e
        out = [(root, 0)]
        if qs:
            for q in sorted(qs):
                out.append((qs[q], 1))
                if level > 2: out += [(ms[k], 2) for k in sorted(ms) if (k - 1) // 3 + 1 == q]
        else: out += [(ms[k], 1) for k in sorted(ms)]
        return out

    def _open_hb(self, sh, hb):
        """the rows one DynaRange opens with: its template block once per element (the root and its descendants down to
        the expand level, from the --profile hierarchy)."""
        sc, sr, ec, er = hb['src']
        dcol = sc + (hb.get('dcell') or [0, 0])[0]
        dim = re.search(r'PALO\.SUBSET\([^,]+,"([^"]+)"', hb.get('ss_func') or '')
        dim = dim.group(1) if dim else None
        root = hb.get('_preview_val')
        level = int(hb.get('level') or 1)
        h = (self.rep.prof.get('hierarchy') or {}).get(dim) if dim else None
        below = bool(re.search(r'PALO\.SORT\(\s*[^,]*,[^,]*,[^,]*,[^,]*,[^,]*,\s*1\s*,', hb.get('ss_func') or ''))   # parents below children
        els = [(root, 0)]
        if not (h and root in h): self._open_unsure = True   # R20: whatever its level, the opened height is not known
        pg_ = Renderer._page_of(self, hb, h, root) if h and root in h else None   # Round G+J (opt-in): one page of base members
        if pg_ is not None: els = pg_
        elif h and root in h:
            els = []
            def walk(e, dp):
                if str(e).startswith('~'): return
                if not below: els.append((e, dp))
                if dp + 1 < level:
                    for ch in (h.get(e) or {}).get('children', []): walk(ch, dp + 1)
                if below: els.append((e, dp))
            walk(root, 0)
        elif level > 1:
            self.warn.append('look: not drawn - DynaRange over %s drawn with its first element only (no --profile hierarchy): '
                             'the opened table is longer' % dim)
        out = []
        shown = (lambda d_, e_: e_) if hb.get('alias') is False else self.rep.name_of   # Round D: alias off = Jedox shows the element itself
        for k, (e, dp) in enumerate(els):
            for r in range(sr, er + 1):   # the probed values belong to the template element (the root), wherever it is drawn
                out.append((r, sh.row_px(r), (dcol, shown(dim, e) if r == sr else '', e != root, r, e), dp))
        return out

    def _clipped_box(self, cv, x, y, w, h, fill, clip):
        cx, cy, cw, ch = clip
        x1, y1, x2, y2 = max(x, cx), max(y, cy), min(x + w, cx + cw), min(y + h, cy + ch)
        if x2 > x1 and y2 > y1: cv.box(x1, y1, x2 - x1, y2 - y1, fill=fill)

    def _borders(self, cv, x, y, w, h, b, clip):
        if not b: return
        cx, cy, cw, ch = clip
        if y >= cy + ch or x >= cx + cw: return
        for side, (wd, col) in b.items():
            if side == 'top': xy = [x, y, min(x + w, cx + cw) - 1, y + wd - 1]
            elif side == 'bottom': xy = [x, y + h - wd, min(x + w, cx + cw) - 1, y + h - 1]
            elif side == 'left': xy = [x, y, x + wd - 1, min(y + h, cy + ch) - 1]
            else: xy = [x + w - wd, y, x + w - 1, min(y + h, cy + ch) - 1]
            if xy[1] < cy + ch: cv.d.rectangle([int(round(v)) for v in xy], fill=col)

    def chart(self, cv, q, x, y, w, h, name):
        try: props = json.loads(q.get('props') or '{}')
        except ValueError: props = {}
        try: hc = json.loads(q.get('diff_hc_conf') or '{}')
        except ValueError: hc = {}
        typ = ((props.get('ChartType') or {}).get('General') or {}).get('Type') or q.get('subtype') or 'dcColumnClustered'
        src = q.get('dsrc') or ((props.get('SourceData') or {}).get('General') or {}).get('Source') or ''
        m = re.fullmatch(r"=?(?:'?([^'!]+)'?!)?\$?([A-Z]+)\$?(\d+):\$?([A-Z]+)\$?(\d+)", src.strip())
        cv.box(x, y, w, h, fill=(255, 255, 255))
        if not m:
            self.flag('chart empty', 'chart %s has no data range' % name, (x, y, w, h)); return
        sn = m.group(1) or self.sn
        a, b_, c, d = L.colnum(m.group(2)), int(m.group(3)), L.colnum(m.group(4)), int(m.group(5))
        nrows, ncols = d - b_ + 1, c - a + 1
        if 'waterfall' in typ.lower():
            return self.waterfall(cv, q, props, m.group(1) or self.sn, a, b_, c, d, x, y, w, h, name)
        if 'heatmap' in typ.lower():
            return self.heatmap(cv, props, m.group(1) or self.sn, a, b_, c, d, x, y, w, h, name)
        if 'bubble' in typ.lower():   # Round G+J (opt-in): the native bubble (header row = X, Y, size; one row per bubble)
            return self.bubble(cv, hc, m.group(1) or self.sn, a, b_, c, d, x, y, w, h, name)
        by_rows = nrows <= ncols   # Jedox GroupBy auto: the shorter side holds the series (wss_ops.chart)
        sh = self.rep.book['sheets'].get(sn)
        def val(cc, rr):
            t, k, cell = self.rep.shown(sn, cc, rr)
            key = '%s!%s%d' % (sn, L.colname(cc), rr)
            v = (self.rep.values.get('cells') or {}).get(key)
            v = v[0] if isinstance(v, list) else v
            if v is None and cell and isinstance(cell.get('v'), float) and not cell.get('f'): v = cell['v']
            if v is None and cell and cell.get('f'):   # Round G+J: a computed cell (the stacked bridge's base / step rows)
                tv_ = (self.rep.values.get('texts') or {}).get(key)
                if isinstance(tv_, (int, float)) and not isinstance(tv_, bool): v = float(tv_)
            return v, t
        if by_rows:
            cats = [val(cc, b_)[1] for cc in range(a + 1, c + 1)]
            series = [(val(a, rr)[1], [val(cc, rr)[0] for cc in range(a + 1, c + 1)]) for rr in range(b_ + 1, d + 1)]
        else:
            cats = [val(a, rr)[1] for rr in range(b_ + 1, d + 1)]
            series = [(val(cc, b_)[1], [val(cc, rr)[0] for rr in range(b_ + 1, d + 1)]) for cc in range(a + 1, c + 1)]
        if sh is not None:   # hidden rows / columns are not plotted
            if by_rows: series = [s for s, rr in zip(series, range(b_ + 1, d + 1)) if sh.row_px(rr)]
            else: series = [s for s, cc in zip(series, range(a + 1, c + 1)) if sh.col_px(cc)]
        self.label_errors(name, cats + [s for s, _ in series], (x, y, w, h))
        cols = [rgb(s.get('color')) for s in (hc.get('series') or []) if isinstance(s, dict)]
        pts = next((s.get('colors') for s in (hc.get('series') or []) if isinstance(s, dict) and s.get('colorByPoint')), None)
        pal = [(32, 53, 95), (237, 25, 121), (156, 163, 175), (22, 163, 74), (245, 158, 11), (14, 165, 233), (124, 58, 237)]
        cols = [cl or pal[i % len(pal)] for i, cl in enumerate(cols)] or pal
        legend = (hc.get('legend') or {}).get('enabled')
        if legend is None: legend = ((props.get('Legend') or {}).get('General') or {}).get('HasLegend', True)
        nums = [v for _, vs in series for v in vs if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if self.rep.values and (not nums or all(v == 0 for v in nums)):
            self.flag('chart empty', 'chart %s draws no value in the default selection' % name, (x, y, w, h))
        # item 15: series more than x1000 apart on one axis (Revenue ~186 next to Cost ~286M) - the small one is a flat line
        sec = any(((se.get('General') or {}).get('Axis') or 0) == 1 for se in (props.get('Series') or []) if isinstance(se, dict))
        sprops = [se.get('General') or {} for se in (props.get('Series') or []) if isinstance(se, dict)]
        # Round G+J (opt-in): a line series in a column chart (the native combo, the ◆ comparison markers) is drawn as a
        # line / diamonds on its own axis; a stacked bridge's invisible base makes no scale question
        line_s = {i for i, g in enumerate(sprops) if 'line' in str(g.get('Property') or '').lower()} if 'column' in typ.lower() or 'bar' in typ.lower() else set()
        hser_ = [s_ for s_ in (hc.get('series') or []) if isinstance(s_, dict)]
        bridge_ = bool(hser_) and hser_[0].get('enableMouseTracking') is False
        tops_ = [(max(abs(v) for v in vs if isinstance(v, (int, float)) and not isinstance(v, bool)), str(sn_))
                 for sn_, vs in series if any(isinstance(v, (int, float)) and not isinstance(v, bool) and v for v in vs)]
        if len(tops_) >= 2 and not sec and not bridge_ and 'doughnut' not in typ.lower() and 'pie' not in typ.lower() and '100' not in typ:
            lo_, hi_ = min(tops_), max(tops_)
            if lo_[0] > 0 and hi_[0] / lo_[0] > 1000:
                self.flag('scale', 'chart %s: "%s" (~%s) and "%s" (~%s) share one axis, more than x1000 apart - "%s" draws as a flat line; '
                          'two charts, or a second axis' % (name, lo_[1], fmt_short(lo_[0]), hi_[1], fmt_short(hi_[0]), lo_[1]), (x, y, w, h))
        kind = typ.lower()
        pie = 'doughnut' in kind or 'pie' in kind
        if pie:
            n_ = len(series[0][1]) if series else 0
            legend_items = [(cats[i] if i < len(cats) else '', rgb(pts[i]) if pts and i < len(pts) else pal[i % len(pal)]) for i in range(n_)]
        else:
            legend_items = [(s[0], cols[i % len(cols)]) for i, s in enumerate(series)]
        # the legend wraps onto more lines as Highcharts does
        lines, cur = [], 0
        for t, _ in legend_items:
            iw = 14 + text_w(str(t), 11) + 14
            if cur and cur + iw > w - 20: lines.append(cur); cur = 0
            cur += iw
        if cur: lines.append(cur)
        lg_h = (18 * len(lines) + 4) if legend and legend_items else 0
        lg_right = legend and legend_items and ((props.get('Legend') or {}).get('General') or {}).get('Position') == -4152   # import 12-04
        lg_w = (max(text_w(str(t), 11) for t, _ in legend_items) + 32) if lg_right else 0
        if lg_right: lg_h = 0
        horiz = 'bar' in kind and not pie
        lab_w = min(max([text_w(str(ct), 10) for ct in cats] + [20]) + 8, int(w * 0.35)) if horiz else 44
        px0, py0, pw, ph = x + lab_w, y + 10, w - lab_w - 10 - lg_w, h - 34 - lg_h
        if pie:
            vals = [max(0, v) if isinstance(v, (int, float)) else 0 for v in (series[0][1] if series else [])]
            # Highcharts keeps the data labels' distance (30 px) free on every side of a pie with slice labels: the import
            # 12-04 ring of a 504 x 139 card (legend below, labels on) was ~25 px - min(plot) 84 - 2 x 30
            lab_on_ = any(((se.get('Labels') or {}).get('HasLabels')) for se in (props.get('Series') or []) if isinstance(se, dict))
            tot = sum(vals) or 1; r_ = max(4, min(pw, ph) - (60 if lab_on_ else 0)) / 2; cx_, cy_ = x + (w - lg_w) / 2, py0 + ph / 2 + 8; a0 = -90
            if r_ * 2 < DOUGHNUT_MIN_D:   # import 12-04: a doughnut in a short card with its legend below drew a 25 px ring
                self.flag('chart', 'chart %s: the %s is drawn %d px across in a %dx%d card - too small to read; give it a taller card, or '
                          'the compiler puts its legend on the right below %d px (re-compile)' % (name, 'doughnut' if 'doughnut' in kind else 'pie',
                          int(r_ * 2), w, h, 200), (x, y, w, h))
            for i, v in enumerate(vals):
                a1 = a0 + 360 * v / tot
                col = rgb((pts or [None] * len(vals))[i]) if pts and i < len(pts) else pal[i % len(pal)]
                cv.d.pieslice([cx_ - r_, cy_ - r_, cx_ + r_, cy_ + r_], a0, a1, fill=col)
                a0 = a1
            if 'doughnut' in kind: cv.d.ellipse([cx_ - r_ * .55, cy_ - r_ * .55, cx_ + r_ * .55, cy_ + r_ * .55], fill=(255, 255, 255))
        else:
            stacked = 'stacked' in kind; pct = '100' in kind
            n = max(len(cats), 1)
            if stacked:
                tops = [sum(max(0, s[1][i]) for s in series if i < len(s[1]) and isinstance(s[1][i], (int, float))) for i in range(n)]
                lo, hi = 0, (100 if pct else (max(tops) if tops else 1))
            else:
                nums0 = [v for i_, (_, vs) in enumerate(series) if not (i_ in line_s and (sprops[i_].get('Axis') or 0) == 1)
                         for v in vs if isinstance(v, (int, float)) and not isinstance(v, bool)] if line_s else nums
                lo = min([0] + nums0); hi = max([0] + nums0)
            if hi == lo: hi = lo + 1
            cv.d.line([px0, py0 + ph, px0 + pw, py0 + ph], fill=LINE)
            for gi in range(5):   # axis labels
                gv = lo + (hi - lo) * gi / 4
                if horiz: cv.text(px0 + pw * gi / 4, py0 + ph + 4, fmt_short(gv) + ('%' if pct else ''), 10, False, MUTED, anchor='ma')
                else: cv.text(px0 - 4, py0 + ph - ph * gi / 4, fmt_short(gv) + ('%' if pct else ''), 10, False, MUTED, anchor='rm')
            slot = (ph if horiz else pw) / n
            def pos(v): return (v - lo) / (hi - lo)
            for i in range(n):
                base = 0
                if 'line' in kind or 'area' in kind: break
                k_ = (len(series) - len(line_s)) if not stacked else 1
                bw = slot * 0.7 / max(k_, 1)
                tot = sum(max(0, s[1][i]) for s in series if i < len(s[1]) and isinstance(s[1][i], (int, float))) if pct else 1
                for si, (_, vs) in enumerate(series):
                    if si in line_s: continue
                    v = vs[i] if i < len(vs) and isinstance(vs[i], (int, float)) else 0
                    if pct: v = v / tot * 100 if tot else 0
                    col = rgb(pts[i]) if pts and i < len(pts) else cols[si % len(cols)]
                    if horiz:
                        yb = py0 + slot * i + slot * 0.15 + (0 if stacked else bw * si)
                        x0 = px0 + pw * pos(base if stacked else 0); x1 = px0 + pw * pos((base + v) if stacked else v)
                        cv.box(min(x0, x1), yb, abs(x1 - x0), bw * 0.95, fill=col)
                    else:
                        xb = px0 + slot * i + slot * 0.15 + (0 if stacked else bw * si)
                        y0 = py0 + ph - ph * pos(base if stacked else 0); y1 = py0 + ph - ph * pos((base + v) if stacked else v)
                        cv.box(xb, min(y0, y1), bw * 0.95, abs(y1 - y0), fill=col)
                    if stacked: base += v
            for si in sorted(line_s):   # Round G+J: the combo's lines (axis 1 on its own scale) and the ◆ markers
                if si >= len(series): continue
                vs = series[si][1]
                vals_ = [v for v in vs if isinstance(v, (int, float)) and not isinstance(v, bool)]
                if (sprops[si].get('Axis') or 0) == 1 and vals_:
                    l1, h1 = min([0] + vals_), max(vals_) or 1
                    pos1 = lambda v: (v - l1) / ((h1 - l1) or 1)
                else: pos1 = pos
                ptsxy = [((px0 + pw * pos1(vs[i]), py0 + slot * (i + 0.5)) if horiz else (px0 + slot * (i + 0.5), py0 + ph - ph * pos1(vs[i])))
                         for i in range(min(n, len(vs))) if isinstance(vs[i], (int, float))]
                col_ = cols[si % len(cols)]
                diamond = (hser_[si].get('lineWidth') == 0) if si < len(hser_) else False
                if len(ptsxy) > 1 and not diamond: cv.d.line(ptsxy, fill=col_, width=2)
                for (px_, py_) in ptsxy:
                    r_ = 6 if diamond else 3
                    cv.d.polygon([(px_, py_ - r_), (px_ + r_, py_), (px_, py_ + r_), (px_ - r_, py_)], fill=col_) if diamond else \
                        cv.d.ellipse([px_ - r_, py_ - r_, px_ + r_, py_ + r_], fill=col_)
            if 'line' in kind or 'area' in kind:
                for si, (_, vs) in enumerate(series):
                    ptsxy = [(px0 + slot * (i + 0.5), py0 + ph - ph * pos(vs[i])) for i in range(min(n, len(vs))) if isinstance(vs[i], (int, float))]
                    if 'area' in kind and len(ptsxy) > 1:
                        cv.d.polygon(ptsxy + [(ptsxy[-1][0], py0 + ph), (ptsxy[0][0], py0 + ph)], fill=tuple(int(c_ * .35 + 255 * .65) for c_ in cols[si % len(cols)]))
                    if len(ptsxy) > 1: cv.d.line(ptsxy, fill=cols[si % len(cols)], width=2)
            for i, ct in enumerate(cats):   # category labels
                if horiz: cv.text(px0 - 4, py0 + slot * (i + 0.5), ct, 10, False, MUTED, clip=(x, py0 + slot * i, lab_w, slot), anchor='rm')
                else: cv.text(px0 + slot * (i + 0.5), py0 + ph + 4, ct, 10, False, MUTED, clip=(px0 + slot * i, py0 + ph, slot, 16), anchor='ma')
            longest = max((text_w(ct, 10) for ct in cats), default=0)
            room = slot if not horiz else int(w * 0.35)
            keys = [ct for ct in cats if ct in self.rep.fallback]   # a Name not known offline: the key is drawn, Jedox shows the Name
            if cats and not keys and longest > room + TOL:
                self.flag('axis labels', 'chart %s: category labels up to %d px in %d px slots - Jedox rotates or shortens them'
                          % (name, longest, room), warn=True)
            if any(ct in ('ƒ', '') for ct in cats) and cats:
                self.flag('axis labels', 'chart %s: %d category label(s) not resolvable offline (formulas) - check them in Jedox'
                          % (name, sum(1 for ct in cats if ct in ('ƒ', ''))), warn=True)
        if legend and legend_items and lg_right:   # import 12-04: a legend on the right - one entry per line, centred on the plot
            lx = x + w - lg_w + 6; ly = y + 10 + max(0, (h - 34 - 18 * len(legend_items)) / 2)
            for t, col in legend_items:
                cv.box(lx, ly + 3, 10, 10, fill=col, radius=2); cv.text(lx + 14, ly + 8, str(t), 11, False, INK, anchor='lm'); ly += 18
        elif legend and legend_items:
            lx = x + 10; ly = y + h - lg_h + 2
            for t, col in legend_items:
                t = str(t); iw = 14 + text_w(t, 11) + 14
                if lx > x + 10 and lx + iw > x + w - 10: lx = x + 10; ly += 18
                cv.box(lx, ly + 3, 10, 10, fill=col, radius=2); cv.text(lx + 14, ly + 8, t, 11, False, INK, anchor='lm')
                lx += iw

    def bubble(self, cv, hc, sn, a, b_, c, d, x, y, w, h, name):
        """Round G+J (opt-in): the native dcBubble (Executive_Dashboard chOfficeMatrix): the header row names X, Y and the
        size, each row below is one bubble; the bubble names come from diff_hc_conf (series data names), the last one
        highlighted when it carries its own colour (the average)."""
        def num_at(cc, rr):
            key = '%s!%s%d' % (sn, L.colname(cc), rr)
            v = (self.rep.values.get('cells') or {}).get(key)
            v = v[0] if isinstance(v, list) else v
            return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        ser = next((s_ for s_ in (hc.get('series') or []) if isinstance(s_, dict)), {})
        data = [d_ if isinstance(d_, dict) else {} for d_ in (ser.get('data') or [])]
        pts = [(num_at(a, rr), num_at(a + 1, rr), num_at(a + 2, rr)) for rr in range(b_ + 1, d + 1)]
        names = [str(data[i].get('name') or '') if i < len(data) else '' for i in range(len(pts))]
        self.label_errors(name, [n_ for n_ in names if n_], (x, y, w, h))
        flat = [v for p_ in pts for v in p_ if v is not None]
        if self.rep.values and (not flat or all(v == 0 for v in flat)):
            self.flag('chart empty', 'chart %s (bubble) draws no value in the default selection' % name, (x, y, w, h))
        px0, py0, pw, ph = x + 50, y + 12, w - 66, h - 50
        cv.d.line([px0, py0 + ph, px0 + pw, py0 + ph], fill=LINE); cv.d.line([px0, py0, px0, py0 + ph], fill=LINE)
        xs = [p_[0] for p_ in pts if p_[0] is not None] or [0, 1]; ys = [p_[1] for p_ in pts if p_[1] is not None] or [0, 1]
        zs = [abs(p_[2]) for p_ in pts if p_[2] is not None] or [1]
        lx, hx, ly, hy = min(xs), max(xs), min(ys), max(ys)
        if hx == lx: hx = lx + 1
        if hy == ly: hy = ly + 1
        for i, (vx, vy, vz) in enumerate(pts):
            if vx is None or vy is None: continue
            r_ = 5 + 15 * ((abs(vz or 0) / (max(zs) or 1)) ** 0.5)
            cx_ = px0 + 20 + (pw - 40) * (vx - lx) / (hx - lx); cy_ = py0 + ph - 20 - (ph - 40) * (vy - ly) / (hy - ly)
            col_ = rgb((data[i] if i < len(data) else {}).get('color')) or (32, 53, 95)
            cv.d.ellipse([cx_ - r_, cy_ - r_, cx_ + r_, cy_ + r_], fill=tuple(int(c_ * .55 + 255 * .45) for c_ in col_), outline=col_)
            if names[i]: cv.text(cx_, cy_ - r_ - 2, names[i], 9, False, INK, anchor='md')

    def heatmap(self, cv, props, sn, a, b_, c, d, x, y, w, h, name):
        """the native dcHeatmap: the first row holds the column labels, the first column the row labels, the rest the
        values (GroupBy rows); each cell coloured on the ColorAxis stops between the smallest and the largest value."""
        sh = self.rep.book['sheets'].get(sn)
        def num_at(cc, rr):
            key = '%s!%s%d' % (sn, L.colname(cc), rr)
            v = (self.rep.values.get('cells') or {}).get(key)
            v = v[0] if isinstance(v, list) else v
            return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        rows = [rr for rr in range(b_ + 1, d + 1) if not sh or sh.row_px(rr)]
        cols = [cc for cc in range(a + 1, c + 1) if not sh or sh.col_px(cc)]
        rlab = [self.rep.shown(sn, a, rr)[0] for rr in rows]
        clab = [self.rep.shown(sn, cc, b_)[0] for cc in cols]
        self.label_errors(name, rlab + clab, (x, y, w, h))
        vals = [[num_at(cc, rr) for cc in cols] for rr in rows]
        flat = [v for rw in vals for v in rw if v is not None]
        if self.rep.values and (not flat or all(v == 0 for v in flat)):
            self.flag('chart empty', 'chart %s (heatmap) draws no value in the default selection' % name, (x, y, w, h))
        stops = (((props.get('ColorAxis') or {}).get('General') or {}).get('Stops') or
                 [{'position': 0, 'color': '#F0EFE7'}, {'position': 0.6, 'color': '#D41C86'}, {'position': 1, 'color': '#5D3E98'}])
        stops = sorted([(float(st.get('position', 0)), rgb(st.get('color'), (240, 239, 231))) for st in stops])
        lo_, hi_ = (min(flat), max(flat)) if flat else (0, 1)
        def colour(v):
            t = 0 if hi_ == lo_ else (v - lo_) / (hi_ - lo_)
            if t <= stops[0][0]: return stops[0][1]
            for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
                if t <= p1:
                    f = 0 if p1 == p0 else (t - p0) / (p1 - p0)
                    return tuple(int(c0[i] + (c1[i] - c0[i]) * f) for i in range(3))
            return stops[-1][1]
        cv.box(x, y, w, h, fill=(255, 255, 255))
        lab_w = min(max([text_w(t, 9) for t in rlab] + [20]) + 10, int(w * 0.35))
        gx, gy, gw, gh = x + lab_w, y + 8, w - lab_w - 8, h - 8 - 28 - 24   # the colour axis under the column labels
        cw_ = gw / max(len(cols), 1); rh_ = gh / max(len(rows), 1)
        for i, rw in enumerate(vals):
            cv.text(gx - 6, gy + rh_ * (i + 0.5), rlab[i], 9, False, MUTED, clip=(x, gy + rh_ * i, lab_w - 4, rh_), anchor='rm')
            for j, v in enumerate(rw):
                fill = colour(v) if v is not None else (245, 245, 248)
                cv.box(gx + cw_ * j + 1, gy + rh_ * i + 1, cw_ - 2, rh_ - 2, fill=fill)
                if v is not None:
                    dark = sum(fill) / 3 < 150
                    cv.text(gx + cw_ * (j + 0.5), gy + rh_ * (i + 0.5), fmt_short(v), 9, False, (255, 255, 255) if dark else INK,
                            clip=(gx + cw_ * j, gy + rh_ * i, cw_, rh_), anchor='mm')
        for j, t in enumerate(clab):
            cv.text(gx + cw_ * (j + 0.5), gy + gh + 4, t, 9, False, MUTED, clip=(gx + cw_ * j, gy + gh, cw_, 18), anchor='ma')
        for k in range(60):   # the colour axis
            cv.box(gx + gw * 0.25 + gw * 0.5 * k / 60, y + h - 18, gw * 0.5 / 60 + 1, 8, fill=colour(lo_ + (hi_ - lo_) * k / 59))
        if rlab and not any(t in self.rep.fallback for t in rlab) and max(text_w(t, 9) for t in rlab) > lab_w - 6 + TOL:
            self.flag('axis labels', 'chart %s: heatmap row labels up to %d px, the chart gives them %d' % (name, max(text_w(t, 9) for t in rlab), lab_w - 6), warn=True)
        if clab and not any(t in self.rep.fallback for t in clab) and max(text_w(t, 9) for t in clab) > cw_ + TOL:
            self.flag('axis labels', 'chart %s: heatmap column labels up to %d px in %d px columns - Jedox rotates or shortens them'
                      % (name, max(text_w(t, 9) for t in clab), cw_), warn=True)
        big = [fmt_short(v) for rw in vals for v in rw if v is not None and text_w(fmt_short(v), 9) > cw_ - 4]
        if big:
            self.flag('number cut', 'chart %s: heatmap values like "%s" are wider than their %d px cells' % (name, big[0], cw_ - 4), (x, y, w, h))

    def waterfall(self, cv, q, props, sn, a, b_, c, d, x, y, w, h, name):
        """the native dcWaterfall: labels in the first column, values in the second, one point per row (no header row);
        the first point is the start bar, the last the end bar, the Subtotal indices are drawn as running totals - as
        Jedox draws them. Checks that the bridge ties: the end equals start + steps (+ the residual)."""
        cells = []
        for rr in range(b_, d + 1):
            t, k, cell = self.rep.shown(sn, a, rr)
            key = '%s!%s%d' % (sn, L.colname(a + 1), rr)
            v = (self.rep.values.get('cells') or {}).get(key)
            v = v[0] if isinstance(v, list) else v
            if v is None:
                cv_ = self.rep.cell_value(sn, a + 1, rr)
                v = cv_ if isinstance(cv_, (int, float)) and not isinstance(cv_, bool) else None
            fcell = self.rep.cells.get(sn, {}).get((a + 1, rr)) or {}
            cells.append((t, v, fcell.get('f') or ''))
        self.label_errors(name, [t for t, _, _ in cells], (x, y, w, h))
        # arithmetic rows (subtotal, residual) from the probed points
        def num(i):
            return cells[i][1] if isinstance(cells[i][1], (int, float)) else None
        vals = []
        for i, (t, v, f) in enumerate(cells):
            if v is None and f and 'PALO.' not in f.upper():
                refs = re.findall(r'D(\d+)', f)
                try:
                    env = {('D%d' % (b_ + j)): (vals[j] if j < len(vals) and vals[j] is not None else num(j)) for j in range(len(cells))}
                    expr = re.sub(r'D(\d+)', lambda mm: repr(env.get('D' + mm.group(1))), f)
                    v = eval(expr, {'__builtins__': {}}) if 'None' not in expr else None   # noqa: S307 - only cell values and + - ( )
                except Exception: v = None
            vals.append(v)
        n = len(cells)
        bar = ((props.get('Bar') or {}).get('General') or {})
        subs = set(((props.get('Subtotal') or {}).get('General') or {}).get('Indices') or [])
        c_se, c_up, c_dn = rgb(bar.get('StartBarColor'), (32, 53, 95)), rgb(bar.get('PositiveColor'), (22, 163, 74)), rgb(bar.get('NegativeColor'), (220, 38, 38))
        c_sub = rgb(((props.get('Subtotal') or {}).get('General') or {}).get('SubtotalColor'), (32, 53, 95))
        known = [v for v in vals if isinstance(v, (int, float))]
        if self.rep.values and (not known or all(v == 0 for v in known)):
            self.flag('chart empty', 'chart %s (bridge) draws no value in the default selection' % name, (x, y, w, h))
        # running totals: start, steps float, subtotals and the end from 0
        tops, run = [], 0.0
        for i, v in enumerate(vals):
            v = v or 0.0
            if i == 0: lo_, hi_ = 0.0, v; run = v
            elif i == n - 1 or i in subs: lo_, hi_ = 0.0, run
            else: lo_, hi_ = run, run + v; run += v
            tops.append((min(lo_, hi_), max(lo_, hi_)))
        if len(vals) >= 2 and all(isinstance(v, (int, float)) for v in vals):
            steps_sum = vals[0] + sum(v for i, v in enumerate(vals[1:-1], 1) if i not in subs)
            end_v = vals[-1]
            if abs(steps_sum - end_v) > max(1e-6, abs(end_v) * 0.005):
                self.flag('bridge', 'chart %s: the steps add up to %s, the end bar reads %s - the bridge does not tie (a sign or a '
                          'missing step)' % (name, fmt_short(steps_sum), fmt_short(end_v)), (x, y, w, h))
            res = [vals[i] for i, (t, v, f) in enumerate(cells) if re.match(r'^\$?[A-Z]+\$?\d+-\(', f or '')]
            if res and end_v and abs(res[0]) > abs(end_v) * 0.05:
                self.flag('bridge', 'chart %s: the residual "%s" is %s, %d%% of the end - a step is missing or has the wrong sign'
                          % (name, next(t for t, v, f in cells if re.match(r'^\$?[A-Z]+\$?\d+-\(', f or '')), fmt_short(res[0]),
                             round(abs(res[0]) / abs(end_v) * 100)), warn=True)
        lo = min([0.0] + [t[0] for t in tops]); hi = max([0.0] + [t[1] for t in tops])
        if hi == lo: hi = lo + 1
        px0, py0, pw, ph = x + 10, y + 22, w - 20, h - 60
        slot = pw / max(n, 1)
        Y = lambda v: py0 + ph - (v - lo) / (hi - lo) * ph
        cv.d.line([px0, Y(0), px0 + pw, Y(0)], fill=LINE)
        for i, ((b0, b1), v) in enumerate(zip(tops, vals)):
            col = c_se if i in (0, n - 1) else c_sub if i in subs else (c_up if (v or 0) >= 0 else c_dn)
            xb = px0 + slot * i + slot * 0.15
            cv.box(xb, Y(b1), slot * 0.7, max(1, Y(b0) - Y(b1)), fill=col)
            lab = fmt_short(v if not (i in subs or i == n - 1) else tops[i][1]) if isinstance(v, (int, float)) or i in subs else ''
            cv.text(xb + slot * 0.35, Y(b1) - 3, lab, 9, False, INK, anchor='md')
        longest = 0
        for i, (t, v, f) in enumerate(cells):
            cv.text(px0 + slot * (i + 0.5), py0 + ph + 6, t, 9, False, MUTED, clip=(px0 + slot * i, py0 + ph, slot, 30), anchor='ma')
            longest = max(longest, text_w(t, 9))
        if cells and not any(t in self.rep.fallback for t, _, _ in cells) and longest > slot + TOL:
            self.flag('axis labels', 'chart %s: category labels up to %d px in %d px slots - Jedox rotates or shortens them'
                      % (name, longest, slot), warn=True)

    def button(self, cv, n, x, y, w, h):
        _, p = self.rep.element(self.sn, n.get('name'))
        st = _style_json(p)
        bg = st.get('bgColor'); bg = bg.get('normal') if isinstance(bg, dict) else bg
        f = st.get('font') or {}
        # Round D: a saved border is drawn - the canvas side keys ("1px solid #20355F"), else borderWidth / borderColor (StylesheetSK)
        sd_ = re.match(r'\s*(\d+(?:\.\d+)?)px\s+solid\s+(#[0-9A-Fa-f]{6})', str(st.get('borderTop') or ''))
        bw_, bc_ = (float(sd_.group(1)), sd_.group(2)) if sd_ else ((_px(st.get('borderWidth'), 0), st.get('borderColor')) if st.get('borderColor') else (0, None))
        cv.box(x, y, w, h, fill=rgb(bg, (237, 25, 121)), radius=8, outline=rgb(bc_, None) if bw_ else None, width=int(bw_) or 1)
        try: dl = (json.loads(p.get('data') or '{}') or {}).get('label')   # 3.0.0 (field note): what Jedox shows - data.label first,
        except (ValueError, AttributeError): dl = None                     # else the label formula
        t = (dl if isinstance(dl, str) and dl else None) or self.rep.text_of(p.get('label')) or ''
        px = _px(f.get('size'), 12)
        cv.text(x + w / 2, y + h / 2, t, px, int(_px(f.get('weight'), 500)) >= 600, rgb(f.get('color'), (255, 255, 255)), clip=(x, y, w, h), anchor='mm')
        if t and certain(t) and text_w(t, px, True) > w - 8 + TOL:
            self.flag('text cut', 'Button %s "%s" needs %d px, the button is %d' % (n.get('name'), t, text_w(t, px, True) + 8, w), (x, y, w, h))
        if st.get('icon') and (st['icon'] or {}).get('payload') != L_BLANK_PNG:   # the invisible 1x1 placeholder is no icon
            self.flag('icon', 'Button %s carries an icon - navigation has no icons (Non-negotiable 10)' % n.get('name'), (x, y, w, h))

    def jx_feed(self, sn, p):
        """the certified chart widget's feed (tag | value) read like its parseParams: {"s", "tabs", "months", "els", "views"}."""
        rng = L.parse_range(p.get('dsrc') or '')
        m = {'s': {}, 'tabs': [], 'months': [], 'els': [], 'views': []}
        if not rng: return m
        fs = rng[0] or sn; _, c1, r1, c2, r2 = rng
        cur = None
        for rr in range(r1, r2 + 1):
            t = str(self.rep.cell_value(fs, c1, rr) or '').strip()
            if not t: continue
            key = '%s!%s%d' % (fs, L.colname(c1 + 1), rr)
            v = (self.rep.values.get('cells') or {}).get(key)
            v = v[0] if isinstance(v, list) else v
            if v is None: v = self.rep.cell_value(fs, c1 + 1, rr)
            num_ = v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
            if t == 'VIEWS': m['views'] = [x.strip() for x in str(v or '').split(',') if x.strip()]
            elif t == 'TAB': m['tabs'].append(str(v or ''))
            elif t == 'MON': cur = {'name': str(v if v is not None else ''), 'v': None, 'c': None}; m['months'].append(cur)
            elif t == 'EL': cur = {'name': str(v if v is not None else ''), 'v': None, 'c': None}; m['els'].append(cur)
            elif t in ('m_v', 'e_v') and cur is not None: cur['v'] = num_
            elif t in ('m_c', 'e_c') and cur is not None: cur['c'] = num_
            else: m['s'][t] = v
        return m

    def jx_widget(self, cv, n, p, x, y, w, h):
        """draw the certified chart widget's first view from its feed, the way its JavaScript does."""
        m = self.jx_feed(n.get('sheet'), p)
        cv.box(x, y, w, h, fill=(255, 255, 255))
        views = m['views'] or ['trend']
        nums = [v for e in m['months'] + m['els'] for v in (e['v'], e['c']) if isinstance(v, (int, float))]
        if self.rep.values and (not nums or all(v == 0 for v in nums)):
            self.flag('chart empty', 'widget %s draws no value in the default selection' % n.get('name'), (x, y, w, h))
        yy = y + 4
        if len(views) > 1:   # the tab pills
            tx = x + 8
            for i, vw in enumerate(views):
                lab = m['tabs'][i] if i < len(m['tabs']) and m['tabs'][i] else vw.title()
                bw = text_w(lab, 12, True) + 24
                cv.box(tx, yy, bw, 22, fill=(255, 255, 255) if i == 0 else (245, 245, 248), radius=10, outline=(230, 232, 236))
                cv.text(tx + bw / 2, yy + 11, lab, 12, True, (32, 53, 95) if i == 0 else MUTED, anchor='mm')
                tx += bw + 4
            if tx > x + w:
                self.flag('text cut', 'widget %s: its tabs need %d px, the card has %d' % (n.get('name'), tx - x, w), (x, y, w, h))
            yy += 30
        unit = str(m['s'].get('UNIT') or '')
        def hexc(k, d):   # the scenario colours the feed gives (COL_V / COL_C), as the widget's colOf()
            c = str(m['s'].get(k) or '').strip()
            return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if re.fullmatch(r'#[0-9A-Fa-f]{6}', c) else d
        th_ = self.rep.theme or {}   # a themed report: the theme's scenario colours when the feed is not read offline
        CV_ = hexc('COL_V', rgb(th_.get('actual'), (32, 53, 95)) if th_ else (32, 53, 95))
        CC_ = hexc('COL_C', rgb(th_.get('budget'), (156, 163, 175)) if th_ else (156, 163, 175))
        if CC_ == CV_: CC_ = (32, 53, 95) if CV_ == (156, 163, 175) else (156, 163, 175)   # never the version's colour (widget cc())
        def f(v):
            if v is None: return ''
            if unit == 'M': return '%.1fM' % (v / 1e6)
            if unit == 'K': return '%.1fK' % (v / 1e3)
            return fmt_short(v)
        ch = h - (yy - y) - 40
        px0, pw, ph = x + 56, w - 66, max(60, ch - 18)
        vw = views[0]
        if vw in ('trend', 'variance') and m['months']:
            ms = m['months']; g = pw / len(ms)
            if vw == 'trend':
                nums_ = [v for e in ms for v in (e['v'], e['c']) if isinstance(v, (int, float))]
                top, lo_ = max([1] + nums_), min([0] + nums_)   # the scale runs through 0, negatives included (widget range())
                Y = lambda v: yy + ph - ((v or 0) - lo_) / ((top - lo_) or 1) * ph
                lv, lc = last_data(ms, 'v'), last_data(ms, 'c')   # a line ends at its last month with data (as the widget)
                ptsv = [(px0 + g * (i + 0.5), Y(e['v'])) for i, e in enumerate(ms[:lv + 1])]
                ptsc = [(px0 + g * (i + 0.5), Y(e['c'])) for i, e in enumerate(ms[:lc + 1])]
                if len(ptsv) > 1:
                    cv.d.polygon(ptsv + [(ptsv[-1][0], yy + ph), (ptsv[0][0], yy + ph)],
                                 fill=tuple(int(255 - (255 - c_) * 0.10) for c_ in CV_))   # the version colour at 10 %, as the widget
                    cv.d.line(ptsv, fill=CV_, width=3)
                if len(ptsc) > 1: cv.d.line(ptsc, fill=CC_, width=2)
                for pts_, col_ in ((ptsv, CV_), (ptsc, CC_)):   # one month of data: a dot, as the widget draws it
                    if len(pts_) == 1: cv.d.ellipse([pts_[0][0] - 4, pts_[0][1] - 4, pts_[0][0] + 4, pts_[0][1] + 4], fill=col_)
                for k in range(5): cv.text(px0 - 6, yy + ph - ph * k / 4, f(lo_ + (top - lo_) * k / 4), 10, False, MUTED, anchor='rm')
            else:
                nb = min(last_data(ms, 'v'), last_data(ms, 'c'))   # no bar after the last month both series have
                both = [i <= nb and bool(e['v']) and bool(e['c']) for i, e in enumerate(ms)]   # a bar only where both hold a value
                ds = [((e['v'] or 0) - (e['c'] or 0)) if both[i] else 0 for i, e in enumerate(ms)]
                top = max([1] + [abs(d) for d in ds]); y0 = yy + ph / 2
                cost = str(m['s'].get('COST') or '0') not in ('0', '0.0', '', 'None')
                cv.d.line([px0, y0, px0 + pw, y0], fill=LINE)
                for i, d in enumerate(ds[:nb + 1]):
                    if not both[i]: continue
                    good = d < 0 if cost else d > 0; bh = abs(d) / top * ph / 2
                    cv.box(px0 + g * (i + 0.5) - g * 0.27, y0 - bh if d >= 0 else y0, g * 0.55, max(1, bh), fill=(22, 163, 74) if good else (220, 38, 38))
            for i, e in enumerate(ms):
                cv.text(px0 + g * (i + 0.5), yy + ph + 4, e['name'], 10, False, MUTED, clip=(px0 + g * i, yy + ph, g, 14), anchor='ma')
        elif vw == 'bars' and m['els']:
            es = m['els']; lab = min(180, max(60, w * 0.28)); gg = ph / len(es)
            top = max([1] + [v for e in es for v in (e['v'], e['c']) if isinstance(v, (int, float))])
            for i, e in enumerate(es):
                by = yy + gg * i + gg * 0.18; bh = max(3, gg * 0.32)
                cv.text(x + lab - 6, by + bh, e['name'], 11, False, INK, anchor='rm', clip=(x, by - 4, lab - 4, gg))
                cv.box(x + lab, by, (w - lab - 12) * (e['v'] or 0) / top, bh, fill=CV_)
                cv.box(x + lab, by + bh + 2, (w - lab - 12) * (e['c'] or 0) / top, bh, fill=CC_)
        ly = y + h - 34
        for i, (colr, lab) in enumerate(((CV_, m['s'].get('SER_V')), (CC_, m['s'].get('SER_C')))):
            cv.box(x + 10 + i * 140, ly + 2, 10, 10, fill=colr, radius=2); cv.text(x + 24 + i * 140, ly + 7, str(lab or ''), 11, False, (68, 88, 98), anchor='lm')

    def d29_widget(self, cv, n, p, x, y, w, h, kind):
        """3.0.0 (D29): the What-If widget's base tiles / the commentary's first sentence, from the feed as its parseParams
        reads it - the sliders and the other sentences live in the browser only (no lever is moved in a drawing)."""
        m = self.jx_feed(n.get('sheet'), p)
        s_ = m['s']; unit = str(s_.get('UNIT') or '')
        def nv(k):
            v = s_.get(k)
            return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        def fmt(v):   # Round A (12-01): the scale follows the value (88.4K, 80M), two decimals in M (1.05M) like the KPI cards
            a = abs(v)
            sc = 'T' if a >= 1e12 else 'B' if a >= 1e9 else 'M' if a >= 1e6 else 'K' if (a >= 1e4 or (a >= 1e3 and unit in ('K', 'M'))) else ''
            if sc:
                dv = {'T': 1e12, 'B': 1e9, 'M': 1e6, 'K': 1e3}
                d_ = 1 if sc == 'K' else 2
                if abs(round(v / dv[sc], d_)) >= 1000 and sc != 'T': sc = {'K': 'M', 'M': 'B', 'B': 'T'}[sc]; d_ = 2   # 1M, never 1000K
                x = '%.*f' % (d_, v / dv[sc])
                return x.rstrip('0').rstrip('.') + sc
            return ('%.2f' % v) if (a < 100 and v != round(v)) else '{:,.0f}'.format(v)
        main_ = nv('S') if kind == 'whatif' else nv('V')
        if main_ is None:
            cv.box(x, y, w, h, fill=(255, 255, 255))
            cv.text(x + w / 2, y + h / 2, 'values not read - drawn in Jedox', 12, False, (110, 120, 129), anchor='mm')
            self.flag('not drawn', 'widget %s: its values are not read in this drawing (no --values) - check it in Jedox' % n.get('name'), warn=True)
            return
        if not main_ and not (nv('S_C') if kind == 'whatif' else nv('C')):
            self.flag('chart empty', 'widget %s draws no value in the default selection' % n.get('name'), (x, y, w, h)); return
        if kind == 'whatif':
            s, d, c = main_, abs(nv('D') or 0), abs(nv('C') or 0)
            tiles = [(str(s_.get('L_S') or 'Sales'), fmt(s))]
            if 'D' in s_: tiles.append((str(s_.get('L_N') or 'Net Sales'), fmt(s - d)))
            if 'C' in s_:
                tiles.append((str(s_.get('L_P') or 'Gross Profit'), fmt(s - d - c)))
                tiles.append(('Margin %', '%.1f %%' % ((s - d - c) / (s - d) * 100) if s - d else '0.0 %'))
            tx = x + 8 + 276; aw = w - 276 - 16; nc = len(tiles)   # Round W: tiles of at least 96 px - a narrow card wraps them (2 x 2)
            while nc > 1 and (aw - 8 * (nc - 1)) / nc < 96: nc -= 1
            tw = (aw - 8 * (nc - 1)) / max(1, nc)
            for i, (k, v) in enumerate(tiles):
                bx, by = tx + (i % nc) * (tw + 8), y + 8 + (i // nc) * 66
                cv.box(bx, by, tw, 58, fill=(255, 255, 255), outline=(236, 236, 236), radius=8)
                cv.text(bx + 8, by + 12, k.upper(), 12, False, (110, 120, 129), anchor='lm')
                cv.text(bx + 8, by + 34, v, 18, True, (33, 43, 54), anchor='lm')
            cv.text(x + 8, y + 20, 'What-If levers (display only)', 12, True, (32, 53, 95), anchor='lm')
        else:
            v, c = main_, nv('C') or 0
            d = '' if not c else ' %+.1f %%' % ((v - c) / abs(c) * 100)
            cv.text(x + 10, y + 14, '%s %s %s%s against %s (%s).' % (s_.get('L') or '', s_.get('SER_V') or '', fmt(v), d, s_.get('SER_C') or '', fmt(c)),
                    13, True, (33, 43, 54), anchor='lm')

    def planner_widget(self, cv, n, p, x, y, w, h):
        """3.0.0: the Planner's element, its measures and their current values (the feed as its parseParams reads it); the
        inputs and the Save button live in the browser only."""
        rng = L.parse_range(p.get('dsrc') or '')
        if not rng: return
        fs = rng[0] or n.get('sheet'); _, c1, r1, c2, r2 = rng
        s_, ms = {}, []
        for rr in range(r1, r2 + 1):
            t = str(self.rep.cell_value(fs, c1, rr) or '').strip()
            if not t: continue
            v = (self.rep.values.get('cells') or {}).get('%s!%s%d' % (fs, L.colname(c1 + 1), rr))
            v = v[0] if isinstance(v, list) else v
            if v is None: v = self.rep.cell_value(fs, c1 + 1, rr)
            if t == 'M': ms.append({'l': str(v if v is not None else ''), 'k': 'num', 'v': None})
            elif t == 'm_k' and ms: ms[-1]['k'] = str(v or '')
            elif t == 'm_v' and ms: ms[-1]['v'] = v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
            else: s_[t] = v
        cv.box(x, y, w, h, fill=(255, 255, 255))
        cv.text(x + 8, y + 14, '%s  -  %s' % (s_.get('EL') or '', s_.get('SER_V') or ''), 13, True, (32, 53, 95), anchor='lm')
        if not any(q['v'] is not None for q in ms):
            cv.text(x + w / 2, y + h / 2, 'values not read - drawn in Jedox', 12, False, (110, 120, 129), anchor='mm')
            self.flag('not drawn', 'widget %s: its values are not read in this drawing (no --values) - check it in Jedox' % n.get('name'), warn=True)
            return
        for i, q in enumerate(ms):
            yy = y + 40 + i * 26
            cv.text(x + 8, yy, q['l'], 12, False, (33, 43, 54), anchor='lm')
            vv = q['v'] or 0
            cv.text(x + w * 0.62, yy, ('%.2f %%' % (vv * 100)) if q['k'] == 'pct' else '{:,.2f}'.format(vv), 12, True, (33, 43, 54), anchor='rm')
            cv.box(x + w * 0.66, yy - 10, w * 0.30, 20, fill=(233, 243, 247), outline=(230, 232, 236), radius=4)

    def g1_widget(self, cv, n, p, x, y, w, h, kind):
        """3.0.0 chart round 1: a certified chart widget, drawn by wss_panels.g1_draw (parsed only for these widgets)."""
        import wss_panels as P_
        return P_.g1_draw(self, sys.modules[type(self).__module__], cv, n, p, x, y, w, h, kind)

    def widget(self, cv, n, x, y, w, h):
        _, p = self.rep.element(n.get('sheet') or self.sn, n.get('name'))
        try: cnt = json.loads(p.get('data') or '{}').get('cnt') or ''
        except ValueError: cnt = ''
        if 'id="jx-chart"' in cnt:
            return self.jx_widget(cv, n, p, x, y, w, h)
        if 'id="jx-whatif"' in cnt or 'id="jx-commentary"' in cnt:   # 3.0.0 (D29): the certified display-only widgets
            return self.d29_widget(cv, n, p, x, y, w, h, 'whatif' if 'id="jx-whatif"' in cnt else 'commentary')
        if 'id="jx-planner"' in cnt:   # 3.0.0 (opt-in): the certified write-back Planner - its current values from the feed
            return self.planner_widget(cv, n, p, x, y, w, h)
        g1_ = next((t for t in G1_WIDGETS if '<script type="application/json" id="jx-%s">' % t in cnt), None)
        if g1_:   # 3.0.0 chart round 1 (opt-in): the certified chart widgets
            return self.g1_widget(cv, n, p, x, y, w, h, g1_)
        cv.box(x, y, w, h, fill=(237, 245, 250), outline=(32, 53, 95))
        cv.text(x + w / 2, y + h / 2, 'widget %s (HTML - not drawn)' % n.get('name'), 12, True, (32, 53, 95), anchor='mm')
        self.flag('not drawn', 'widget %s is HTML - check it in Jedox' % n.get('name'), warn=True)

    # ---- the page
    def draw(self, grid):
        W, Hh, boxes = layout(grid)
        cv = Canvas(W + 32, Hh + 32)
        ox, oy = 16, 16
        cv.box(ox, oy, W, Hh, fill=rgb(grid.get('bgcolor'), (255, 255, 255)))
        for (nd, x, y, w, h, dp) in boxes:
            x += ox; y += oy
            if nd.get('type') != 'cell':
                rad = max(L.pad4(nd.get('radius')) or (0,))
                bg = rgb(nd.get('bgcolor'))
                if bg: cv.box(x, y, w, h, fill=bg, radius=rad)
                for side in ('Top', 'Right', 'Bottom', 'Left'):
                    v = nd.get('border' + side)
                    if not v: continue
                    mm = re.match(r'(\d+)px\s+\w+\s+(#[0-9A-Fa-f]{3,8})', str(v))
                    if not mm: continue
                    bw, col = int(mm.group(1)), rgb(mm.group(2), INK)
                    xy = {'Top': (x, y, w, bw), 'Bottom': (x, y + h - bw, w, bw), 'Left': (x, y, bw, h), 'Right': (x + w - bw, y, bw, h)}[side]
                    cv.box(*xy, fill=col)
                continue
            k = nd.get('kind')
            if k == 'Label': self.label(cv, nd, x, y, w, h)
            elif k == 'ComboBox': self.combo(cv, nd, x, y, w, h)
            elif k == 'kpi': self.kpi(cv, nd, x, y, w, h)
            elif k == 'frame': self.frame(cv, nd, x, y, w, h)
            elif k == 'dchart':
                sn = nd.get('sheet') or self.sn
                _, q = self.rep.element(sn, nd.get('name'))
                if q: self.chart(cv, q, x, y, w, h, nd.get('name'))
                else: self.flag('chart empty', 'chart %s not found on %s' % (nd.get('name'), sn), (x, y, w, h))
            elif k == 'widget': self.widget(cv, nd, x, y, w, h)
            elif k == 'Button': self.button(cv, nd, x, y, w, h)
            elif k == 'img': self.image(cv, nd, x, y, w, h)
            else: cv.box(x, y, w, h, outline=LINE)
        for (x, y, w, h) in self.marks:   # already page coordinates
            cv.box(x, y, w, h, outline=(220, 38, 38), width=3)
        return cv, boxes


def _draw_image(self, cv, nd, x, y, w, h):
    """3.0.0 (customer theme): a canvas picture (the logo) - its PNG (payload = base64 of the zlib-packed file) in its box."""
    import base64 as _b64, io as _io, zlib as _zl
    _, q = self.rep.element(nd.get('sheet') or self.sn, nd.get('name'))
    try:
        raw = _b64.b64decode(q.get('payload') or '')
        try: raw = _zl.decompress(raw)
        except _zl.error: pass
        im = Image.open(_io.BytesIO(raw)).convert('RGBA').resize((max(1, int(w)), max(1, int(h))))
        cv.im.paste(im, (int(round(x)), int(round(y))), im)
    except Exception:
        cv.box(x, y, w, h, outline=LINE)


Renderer.image = _draw_image


def compare_mockup(boxes, spec, frame_th=None):
    """the file's components vs the approved mockup: same kinds in the same order, sizes / positions within 2 px; and
    (Round B, R20) every table the mockup drew at the compiler's "_content_h" against the build's opened table."""
    grid, _, _ = L.build(spec)
    _, _, mb = layout(grid)
    cells = lambda bs: [(nd.get('kind'), round(x), round(y), round(w), round(h), nd.get('name')) for nd, x, y, w, h, _ in bs if nd.get('type') == 'cell']
    a, b = cells(boxes), cells(mb)
    out = []
    if [k for k, *_ in a] != [k for k, *_ in b]:
        out.append('the canvas has %d components (%s), the mockup %d (%s)' % (len(a), ', '.join(k for k, *_ in a[:12]), len(b), ', '.join(k for k, *_ in b[:12])))
        return out
    for (k, x, y, w, h, nm), (_, x2, y2, w2, h2, _) in zip(a, b):
        if max(abs(x - x2), abs(y - y2), abs(w - w2), abs(h - h2)) > TOL:
            out.append('%s %s at %d,%d %dx%d - the mockup has %d,%d %dx%d' % (k, nm, x, y, w, h, x2, y2, w2, h2))
    # R20 (Rohan: "the mockup drew 664 px, the build made 616 px"): the mockup draws each table at the height the compiler
    # gave its rows; the build's table, opened with the profile's hierarchy, must be that tall (within 2 px)
    for row in spec.get('rows') or []:
        for p in row.get('panels') or []:
            ch_ = p.get('_content_h') if isinstance(p, dict) else None
            nm = p.get('name') if isinstance(p, dict) else None
            if not isinstance(ch_, (int, float)) or not nm or nm not in (frame_th or {}): continue
            th, fh, sure = frame_th[nm]
            if not sure: continue   # a DynaRange opened without its --profile hierarchy (any level): not judged
            drawn, want = min(th, fh), min(int(ch_), fh)
            if abs(drawn - want) > TOL:
                out.append('frame %s: the mockup draws its table %d px tall, the build\'s opened table is %d px (card %d) - '
                           'the approved picture and the build differ; draw the mockup again from the same report.json and '
                           'profile' % (nm, want, drawn, fh))
    return out


def render(path, out, values=None, profile=None, mockup=None, sheet=None):
    if Image is None:
        print('LOOK: NOT RUN - Pillow is missing (pip install pillow)'); return 2
    rep = Report(path, values, profile)
    canv = [sn for sn, s in rep.book['sheets'].items() if s.canvas() is not None and (sheet is None or sn == sheet)]
    if not canv: print('LOOK: FAIL - no canvas sheet'); return 1
    images, err, warn = [], [], []
    for sn in canv:
        r = Renderer(rep, sn)
        cv, boxes = r.draw(rep.book['sheets'][sn].canvas())
        if mockup:
            for msg in compare_mockup(boxes, mockup, getattr(r, 'frame_th', None)): r.err.append('look: mockup - ' + msg)
        images.append(cv.im); err += ['%s: %s' % (sn, e) for e in r.err]; warn += ['%s: %s' % (sn, w) for w in r.warn]
    wmax = max(i.width for i in images); htot = sum(i.height for i in images)
    page = Image.new('RGB', (wmax, htot), (223, 227, 232)); yy = 0
    for i in images: page.paste(i, (0, yy)); yy += i.height
    page.save(out)
    if rep.unknown:
        warn.append('look: not drawn - %d shown formula cell(s) not resolvable offline (drawn empty), e.g. %s'
                    % (len(rep.unknown), ', '.join(sorted(rep.unknown)[:4])))
    seen = set()
    for e in err:
        if e not in seen: print('ERROR ' + e); seen.add(e)
    for w in warn:
        if w not in seen: print('WARN  ' + w); seen.add(w)
    print('LOOK: %s - %d canvas(es) drawn -> %s (%d error(s), %d warning(s))%s'
          % ('FAIL' if err else 'PASS', len(canv), out, len(set(err)), len(set(warn)),
             '' if values else ' - no --values: KPI and cube values not drawn, empty charts not checked'))
    return 1 if err else 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ('-h', '--help'): print(__doc__); sys.exit(0)
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    ld = lambda p: json.load(open(p, encoding='utf8')) if p else None
    sys.exit(render(a[0], a[1], ld(opt('--values')), ld(opt('--profile')), ld(opt('--mockup')), opt('--sheet')))
