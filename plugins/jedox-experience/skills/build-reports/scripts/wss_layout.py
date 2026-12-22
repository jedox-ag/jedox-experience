#!/usr/bin/env python3
"""Canvas layout builder and geometry checks for Jedox .wss files. Shared by wss_edit.py
(--layout), wss_validate.py (geometry ERRORs) and wss_preview.py (HTML preview).

  python3 -I wss_layout.py FILE.wss            # print the geometry report of every canvas (read-only)
  python3 -I wss_layout.py --example           # print an example layout spec
  python3 -I wss_layout.py --from-file FILE.wss [--sheet SHEET] [--out SPEC.json]
                                               # 3.0.0: the layout spec of a built canvas, proven by rebuilding it -
                                               # edit it and apply it with wss_edit.py --layout SHEET SPEC.json

WHY: one visual's size lives in up to four places - the canvas cell (width/height), the element's
`size` (frame, widget, KPI, ComboBox, Label), the frame's cell range (`lctn`) and the dchart inside
the frame. When they disagree, Jedox shows gaps, clipped tables, charts cut off or rows that wrap.
The builder computes every size ONCE from a short spec and writes it to all places; the checks
measure a finished file the same way, so a hand-written grid is caught too.

THE GRID: every size is DERIVED from one row width W (default 1144: what a 1920 x 1080 laptop at 150 %
Windows scaling shows without scrolling sideways), never chosen freely and never from weights:
  - every band is exactly W wide; bands have 8 px side padding and 12 px between cards, so the content is W - 16;
  - cards come from a 3-column grid, so their edges line up from row to row. Five layouts, nothing else:
      1-up W-16 | 2-up 2 x (W-28)/2 | wide+narrow 2u+12 + u | narrow+wide u + 2u+12 | 3-up 3 x u   (u = (W-40)/3)
    at 1144: 1128 | 558 + 558 | 748 + 368 | 368 + 748 | 368 x 3.  W must be 4 more than a multiple of 6 (1144, 1288);
    Round J (opt-in): "hero" (one 1-up card on top, at most 1.25 x the other rows), "split-narrow" / "split-wide" (the
    wide+narrow columns with the narrow / the wide column split into two stacked cards), "4-up" (4 x (W-52)/4) and W 1600;
  - white space: each band sits in a WHITE WRAPPER ROW whose padding draws the space (24 top on the first, 12/12
    between, 16 under the last = 24 px between bands). Jedox does not draw the canvas root gap and stretches a
    top-level row to the page, so a band straight on the root touches its neighbours and loses its width;
  - KPI rows fill W with BALANCED gaps: the same space between the cards and at both ends.
      cards 1-4: 240 x 106, 5: 200 x 106, 6: 178 x 106 (at 1144); gap = (W - n.w) // (n + 1), remainder to the sides;
    card padding 12 / 16, contentHeight 82; 7-12 KPIs -> balanced rows (8 -> 4 + 4); a KPI stack in a narrow card;
  - a card = white column, padding 8, a 30 px header row (title left; POV tag or buttons right), vgap 4, content:
    card height = content + 50. Cards of one row share one height; a table or stack that needs more raises the row;
  - banner (navy, 52 high) and filter bar (white, pink rule, sticky) touch; ComboBox width = min(240, what fits),
    a second filter row below 150 px; buttons are sized from their text (7.3 px per character + 24).
Measured rules kept from the skeletons: every canvas cell's width/height = the element's `size`; a dchart inside a
frame = the frame size; a table inside a frame ends inside the frame (5 % tolerance).
Column width -> px: width x 7 (Excel stores 9.140625 for the 64 px default); row height pt x 4/3.
"""
import html as _html, json, math, random, re, string, sys, zipfile

ROW_W = 1144                   # default row width W (grid)
GRID_SIDE, GRID_GAP = 8, 12    # band side padding, gap between cards
BAND_VPAD = 12                 # content band top / bottom padding
WRAP_FIRST, WRAP_MID, WRAP_LAST = (24, 12), (12, 12), (12, 16)   # wrapper padding (top, bottom): 24 px between bands
CARD_PAD, CARD_VGAP, HEAD_H = 8, 4, 30                           # card = content + 50
KPI_H, KPI_BAND_VPAD, KPI_MAX_ROW = 106, 16, 6
KPI_WIDTHS_1144 = {1: 240, 2: 240, 3: 240, 4: 240, 5: 200, 6: 178}
KPI_PAD, STACK_PAD = (12, 16, 12, 16), (8, 12, 8, 12)            # native KPI style padding (top, right, bottom, left)
STACK_MIN_H, STACK_GAP = 82, 8
# 2026-12-14 (Sales Overview import): Jedox draws a stacked native KPI card about 5 px taller than its size (border and
# inner padding), so a 3-card stack ended ~15 px below the chart beside it. Each stacked card is drawn this much smaller.
STACK_JEDOX_EXTRA = 5
COMBO_H, COMBO_MAX_W, COMBO_MIN_W, COMBO_GAP = 59, 240, 150, 16
FILTER_PAD = (12, 16, 12, 32)
BANNER_H, BTN_H = 52, 26
DEFAULT_H = {'1-up': 240, '2-up': 260, 'wide+narrow': 280, 'narrow+wide': 280, '3-up': 200,
             'hero': 360, 'split-narrow': 280, 'split-wide': 280, '4-up': 200}   # Round J (opt-in): hero, split-*, 4-up
LAYOUT_NAMES = tuple(DEFAULT_H)
STD_LAYOUTS = LAYOUT_NAMES[:5]            # the five layouts every report used before Round J
SPLIT_STACKED = {'split-narrow': (1, 2), 'split-wide': (0, 1)}   # Round J: the panels stacked in the split column
SPLIT_MIN_H = 100                         # Round J: a stacked card's content without a height of its own (it takes the rest)
HERO_MAX = 1.25                           # Round J (F14): a hero row at most 1.25 x the other rows
GUIDE_MIN = 40                            # Round J (P2): the narrowest guide
GUIDE_H = 28                              # Round J (P2): the guide Label in a card header (the tag is 30: told apart on read-back)
TABLE_ROW_PX, TABLE_HEAD_PX = 20, 24
FRAME_EDGE_PX, FRAME_MIN_H = 4, 100   # a compiled table card: its rows + the spare rows of its range + 4 px; at least 100 px


def frame_card_h(content_px, spare_px, edge=FRAME_EDGE_PX, min_h=FRAME_MIN_H):
    """Round B (R20, Rohan: "the mockup drew 664 px, the build made 616 px"): the ONE rule for a table frame's height,
    used by the compiler and --fit-frame. content_px = what the table shows when it opens (header rows +
    the rows its DynaRange opens with); spare_px = the empty spare rows of its range (Jedox does not draw a frame's last
    row). The card is content + spare + edge (never below min_h; --fit-frame: edge 0, min 0). The compiler writes content_px
    into the layout ("_content_h"): wss_mockup.py draws the table at that height and leaves the rest of the card white, as
    the build does - wss_render.py --mockup fails when the two differ (look: mockup)."""
    return max(int(content_px) + int(spare_px) + int(edge), int(min_h))
# kept for older callers: a 1288 grid is still possible with "width": 1288 in the spec
ROW_BUDGET = 1360
MAX_WIDTH = 1400
KPI_W = 240
TOL_PX, TOL_PCT = 8, 0.02      # a size mismatch counts when it is over 8 px AND over 2 %
TABLE_TOL = 1.08               # table wider than its frame by more than 8 % = cut (skeletons: up to 7.6 %)


def off(a, b):
    return abs(a - b) > TOL_PX and abs(a - b) > TOL_PCT * max(a, b, 1)

PANEL_BG, BAND_BG, NAVY, PINK = '#FFFFFF', '#F5F5F8', '#20355F', '#ED1979'


# ------------------------------------------------------------------ the grid
GRID_WIDTHS = (1144, 1288, 1600)   # Round J (user 12-02): 1600 opt-in only (large screens / 100 % scaling), never auto-picked
STD_WIDTHS = GRID_WIDTHS[:2]
KPI_WIDTHS_1600 = {1: 336, 2: 336, 3: 336, 4: 336, 5: 280, 6: 249}   # the 1144 cards x 1.4: KPI cards widen at 1600


def check_width(w):
    w = int(w)
    if w not in GRID_WIDTHS:
        raise ValueError('row width %d is not on the grid: use 1144 (default) or 1288 (or 1600, opt-in for large screens)' % w)
    return w


def layouts(w=ROW_W):
    """card widths of the five layouts for row width w (3-column grid: edges line up from row to row)."""
    inner = w - 2 * GRID_SIDE
    u = (inner - 2 * GRID_GAP) // 3
    half = (inner - GRID_GAP) // 2
    q = (inner - 3 * GRID_GAP) // 4   # Round J: 4-up (273 / 309 / 387) - its edges do not line up with the 3-column rows
    return {'1-up': [inner], '2-up': [half, half], 'wide+narrow': [2 * u + GRID_GAP, u],
            'narrow+wide': [u, 2 * u + GRID_GAP], '3-up': [u, u, u],
            # Round J (opt-in), PER PANEL: hero = one 1-up card; split-narrow = the wide card + the narrow column split into
            # two stacked cards; split-wide = the wide column split into two stacked cards + the narrow card (both on the
            # wide+narrow columns, so the edges line up); 4-up = four equal cards
            'hero': [inner], 'split-narrow': [2 * u + GRID_GAP, u, u], 'split-wide': [2 * u + GRID_GAP, 2 * u + GRID_GAP, u],
            '4-up': [q, q, q, q]}


def std_layouts(w=ROW_W):
    """the five layouts of every report before Round J (the suggestions and the mockup's card list keep to them)."""
    a = layouts(w)
    return {k: a[k] for k in STD_LAYOUTS}


def kpi_width(n, w=ROW_W):
    n = max(1, int(n))
    if w == 1144: return KPI_WIDTHS_1144.get(n, KPI_WIDTHS_1144[KPI_MAX_ROW])
    if w == 1600: return KPI_WIDTHS_1600.get(n, KPI_WIDTHS_1600[KPI_MAX_ROW])   # Round J
    return min(240, (w - (n + 1) * 10) // n)


def kpi_spacing(n, w=ROW_W):
    """(card width, gap, left padding, right padding) for n KPI cards: the same space between the cards and at both
    ends of the row; the rounding remainder goes to the two ends."""
    cw = kpi_width(n, w)
    gap = (w - n * cw) // (n + 1)
    rem = w - n * cw - (n + 1) * gap
    return cw, gap, gap + rem // 2, gap + rem - rem // 2


def split_kpis(items):
    """one balanced row per up to 6 cards: 8 -> 4 + 4, 7 -> 4 + 3, 10 -> 5 + 5. A list of lists is taken as given."""
    if not items: return []
    if isinstance(items[0], list): return items
    rows = -(-len(items) // KPI_MAX_ROW)
    per = -(-len(items) // rows)
    return [items[i:i + per] for i in range(0, len(items), per)]


def combo_width(n, w=ROW_W):
    """ComboBox width for n filters in one filter row: min(240, what fits)."""
    return min(COMBO_MAX_W, (w - FILTER_PAD[1] - FILTER_PAD[3] - 16 - COMBO_GAP * (max(1, n) - 1)) // max(1, n))


# ------------------------------------------------------------------ text measuring (estimates, Segoe UI)
PX_PER_CHAR = {'button': 7.3, 'caption': 7.0, 'table': 6.0}
# Label fonts by role (the tokens), used when the element's own style is not known: (size px, bold)
ROLE_FONT = {'banner': (22, True), 'title': (20, True), 'tag': (14, True), 'crumb': (11, False), 'heading': (14, True),
             'subtitle': (12, False), 'hint': (12, False), 'arrow': (14, True), 'guide': (12, False)}   # finalise opt-ins: band subtitle, hint line, KPI chain arrow
SUB_H, HINT_H, ARROW_W = 20, 18, 20   # finalise: a band heading row, a card's hint line, the arrow of a KPI chain
CHIP_H, CHIP_GAP = 22, 6   # Round G+J (opt-in): the heat table's legend chip row (caption + 5 Labels, Executive_Dashboard lgHeat*)
CAPTION_EXTRA = 16    # a KPI card prints "▲ 4.3%  vs <value> <label>": about 16 characters besides the label


def text_len(v):
    """Characters a Label / Button / KPI text shows: a literal; for a translation lookup its key; for a joined formula
    the joined literals plus ~6 characters per variable, cell or function joined in (an estimate)."""
    if v is None: return 0
    s = str(v).strip()
    if not s.startswith('='): return len(s)
    lits = [x.replace('""', '"') for x in re.findall(r'"((?:[^"]|"")*)"', s)]
    if 'PALO.DATA' in s.upper() and '#_' in s:
        keys = [x for x in lits if x and not x.startswith('#_') and x not in ('Name', 'Description')]
        return len(max(keys, key=len)) if keys else 0
    joined = re.findall(r'(?:^=|&)\s*"((?:[^"]|"")*)"', s)
    pieces = re.sub(r'"(?:[^"]|"")*"', '""', s).count('&') + 1   # an & inside a text ("P&L Bridge") joins nothing
    return len(''.join(joined)) + 6 * max(0, pieces - len(joined))


def text_show(v):
    """A readable stand-in for the text (mockup, preview): the literal, the translation key or the joined literals."""
    if v is None: return ''
    s = str(v).strip()
    if not s.startswith('='): return s
    lits = [x.replace('""', '"') for x in re.findall(r'"((?:[^"]|"")*)"', s)]
    if 'PALO.DATA' in s.upper() and '#_' in s:
        keys = [x for x in lits if x and not x.startswith('#_') and x not in ('Name', 'Description')]
        return max(keys, key=len) if keys else s[:24]
    lit = re.fullmatch(r'=\s*"((?:[^"]|"")*)"\s*', s)
    if lit: return lit.group(1).replace('""', '"')   # 2.0.0: a plain-text formula ="Workforce Cost" is just its text
    var = re.fullmatch(r'=\s*@(\w+)\s*', s)
    if var: return '‹%s›' % var.group(1)            # a variable: its name as a stand-in, never the formula text
    joined = re.findall(r'(?:^=|&)\s*"((?:[^"]|"")*)"', s)
    return (''.join(joined) + ' …') if joined else 'ƒ …'


def label_px(v, size=12, bold=False):
    """the ONE text-width estimate for Labels (--layout, wss_mockup.py and the validator use it): Segoe UI averages
    0.6 x the font size per character in bold, 0.55 in regular, plus 8 px of slack."""
    return int(text_len(v) * float(size) * (0.6 if bold else 0.55)) + 8


def text_px(v, kind, font=None):
    """kind 'button' / 'table': fixed per-character widths; a Label role ('banner', 'title', 'tag', 'crumb', 'heading'):
    label_px with the element's own font when known, else the role's token font."""
    if kind == 'button': return int(round(text_len(v) * PX_PER_CHAR['button'])) + 24
    if kind == 'table': return int(round(text_len(v) * PX_PER_CHAR['table'])) + 10
    size, bold = font or ROLE_FONT[kind]
    return label_px(v, size, bold)


def caption_len(label):
    """characters a KPI card's comparison line shows: the label plus the arrow, the variance and the comparison value.
    Round G+J: a % KPI card's pp label (" · +2.0 pp") is measured by the compiler in the drawing's font (kpi_cmp_names
    with the pp sample) and by wss_render.py - the character estimate does not apply to it."""
    if label and 'rngKpiPP' in str(label): return 0
    return text_len(label) + CAPTION_EXTRA if label else 0


def caption_max_chars(card_w):
    """a KPI caption never wraps: about 7 px per character of the card's text width (card - 32)."""
    return int((card_w - 32) / PX_PER_CHAR['caption'])


# ------------------------------------------------------------------ package reading
def colnum(c):
    n = 0
    for ch in c: n = n * 26 + ord(ch) - 64
    return n


def colname(n):
    s = ''
    while n: n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s


def parse_range(rng):
    """'=$B$2:$N$24' / 'Sheet!B2:N24' / '=$B$2' -> (sheet or None, c1, r1, c2, r2)."""
    if not rng: return None
    rng = rng.split(',')[0].strip().lstrip('=').replace('$', '')
    m = re.match(r"(?:'?([^'!]+)'?!)?([A-Z]+)(\d+)(?::([A-Z]+)(\d+))?$", rng)
    if not m: return None
    c1, r1 = colnum(m.group(2)), int(m.group(3))
    c2, r2 = (colnum(m.group(4)), int(m.group(5))) if m.group(4) else (c1, r1)
    return m.group(1), c1, r1, c2, r2


def props(el):
    d = {}
    for m in re.finditer(r'<wse_property key="([^"?]+)[^"]*"><vt_value><vt_(?:string|number|bool)>(.*?)</vt_', el, re.S):
        d[m.group(1)] = _html.unescape(m.group(2))
    return d


def el_name(p):
    for k in ('formel_name', 'kpi_name', 'dchart_name', 'widget_name', 'frame_name', 'img_name', 'name'):
        if p.get(k): return p[k]
    return ''


def el_kind(p):
    t = p.get('type')
    if t == 'formel': return p.get('formel_type') or 'formel'
    return t


class Sheet:
    def __init__(self, name, part, xml, emb_part, emb):
        self.name, self.part, self.xml, self.emb_part, self.emb = name, part, xml, emb_part, emb
        f = re.search(r'<sheetFormatPr[^>]*>', xml); f = f.group(0) if f else ''
        dcw = re.search(r'defaultColWidth="([\d.]+)"', f)
        self.dcol = float(dcw.group(1)) if dcw else 9.140625
        self.drow = float((re.search(r'defaultRowHeight="([\d.]+)"', f) or [0, '15'])[1])
        self.cols, self.rows = {}, {}
        for c in re.finditer(r'<col [^>]*>', xml):
            s = c.group(0); w = float((re.search(r'width="([\d.]+)"', s) or [0, self.dcol])[1])
            hid = re.search(r'hidden="(true|1)"', s) is not None
            for i in range(int(re.search(r'min="(\d+)"', s).group(1)), int(re.search(r'max="(\d+)"', s).group(1)) + 1):
                self.cols[i] = 0.0 if hid else w
        for r in re.finditer(r'<row [^>]*>', xml):
            s = r.group(0); n = int(re.search(r' r="(\d+)"', s).group(1)); h = re.search(r' ht="([\d.]+)"', s)
            self.rows[n] = 0.0 if re.search(r'hidden="(true|1)"', s) else (float(h.group(1)) if h else self.drow)
        self.used = {}   # (col,row) -> 'f' | 'v'
        self.styled = {}  # (col,row) -> style index, for every <c> with s != 0
        for m in re.finditer(r'<c ([^>]*?)(/>|>(.*?)</c>)', xml, re.S):
            a = m.group(1); ref = re.search(r'\br="([A-Z]+)(\d+)"', a)
            if not ref: continue
            key = (colnum(ref.group(1)), int(ref.group(2))); body = m.group(3) or ''
            fm = re.search(r'<f[^>]*>(.*?)</f>', body, re.S); vm = re.search(r'<v>(.*?)</v>', body, re.S)
            if fm and fm.group(1).strip() not in ('', '""'): self.used[key] = 'f'
            if fm and re.fullmatch(r'\s*HIDEROW\(\s*TRUE\(\s*\)\s*\)\s*', fm.group(1)): self.rows[key[1]] = 0.0   # 2026-12-07: Jedox hides that row (a helper row inside a DynaRange)
            elif vm and vm.group(1).strip() != '': self.used[key] = 'v'
            s = re.search(r'\bs="(\d+)"', a)
            if s and s.group(1) != '0': self.styled[key] = int(s.group(1))
        self.elements = [(el, props(el)) for el in re.findall(r'<worksheet_element>.*?</worksheet_element>', emb or '', re.S)]

    def col_px(self, c): return round(self.cols.get(c, self.dcol) * 7)
    def row_px(self, r): return round(self.rows.get(r, self.drow) * 4 / 3)

    def range_px(self, c1, r1, c2, r2):
        return sum(self.col_px(c) for c in range(c1, c2 + 1)), sum(self.row_px(r) for r in range(r1, r2 + 1))

    def content_px(self, c1, r1, c2, r2):
        """px from the range's top-left corner to the end of the last used column / row inside it."""
        cs = [c for (c, r) in self.used if c1 <= c <= c2 and r1 <= r <= r2]
        rs = [r for (c, r) in self.used if c1 <= c <= c2 and r1 <= r <= r2]
        if not cs: return 0, 0
        return (sum(self.col_px(c) for c in range(c1, max(cs) + 1)), sum(self.row_px(r) for r in range(r1, max(rs) + 1)))

    def canvas(self):
        for el, p in self.elements:
            if p.get('type') == 'conf' and p.get('kind') == 'canvas' and p.get('grid'):
                try: return json.loads(p['grid'])
                except ValueError: return None
        return None


def load_book(path_or_zip):
    z = path_or_zip if isinstance(path_or_zip, zipfile.ZipFile) else zipfile.ZipFile(path_or_zip)
    names = set(z.namelist())
    wb = z.read('xl/workbook.xml').decode('utf8')
    rel = z.read('xl/_rels/workbook.xml.rels').decode('utf8')
    rels = {}
    for m in re.finditer(r'<Relationship [^>]*>', rel):
        s = m.group(0); rels[re.search(r'Id="([^"]+)"', s).group(1)] = re.search(r'Target="([^"]+)"', s).group(1)
    book = {'sheets': {}, 'order': [], 'state': {}, 'wb': wb, 'z': z}
    for m in re.finditer(r'<sheet [^>]*>', wb):
        s = m.group(0); nm = _html.unescape(re.search(r'name="([^"]*)"', s).group(1))
        part = 'xl/' + rels[re.search(r'r:id="([^"]+)"', s).group(1)].lstrip('/').replace('xl/', '')
        num = re.search(r'sheet(\d+)\.xml', part).group(1); ep = 'xl/embeddings/embeddedObjectsheet%s.xml' % num
        book['sheets'][nm] = Sheet(nm, part, z.read(part).decode('utf8'), ep, z.read(ep).decode('utf8') if ep in names else '')
        book['order'].append(nm); book['state'][nm] = (re.search(r'state="(\w+)"', s) or [0, 'visible'])[1]
    st = z.read('xl/styles.xml').decode('utf8') if 'xl/styles.xml' in names else ''
    book['styles'] = st
    fills = []
    fl = re.search(r'<fills[^>]*>(.*?)</fills>', st, re.S)
    for f in re.findall(r'<fill>.*?</fill>|<fill/>', fl.group(1) if fl else '', re.S):
        pt = re.search(r'patternType="(\w+)"', f); fg = re.search(r'<fgColor[^>]*rgb="([0-9A-Fa-f]{8})"', f)
        fills.append(fg.group(1)[2:].upper() if fg and pt and pt.group(1) == 'solid' else None)
    xfs = []
    cx = re.search(r'<cellXfs[^>]*>(.*?)</cellXfs>', st, re.S)
    for x in re.findall(r'<xf [^>]*>', cx.group(1) if cx else ''):
        fi = re.search(r'fillId="(\d+)"', x); xfs.append(int(fi.group(1)) if fi else 0)
    book['fill_of_style'] = lambda s: fills[xfs[s]] if s < len(xfs) and xfs[s] < len(fills) else None
    dx = re.search(r'<dxfs[^>]*>(.*?)</dxfs>', st, re.S)
    book['dxf_colours'] = [c[2:].upper() for c in re.findall(r'rgb="([0-9A-Fa-f]{8})"', dx.group(1) if dx else '')]
    book['fill_colours'] = [f for f in fills if f]
    return book


# ------------------------------------------------------------------ grid measuring
def pad4(p):
    if p is None or p == '': return (0, 0, 0, 0)
    if isinstance(p, (int, float)): return (p, p, p, p)
    v = [int(float(x)) for x in re.findall(r'-?[\d.]+', str(p))] or [0]
    if len(v) == 1: v = v * 4
    elif len(v) == 2: v = [v[0], v[1], v[0], v[1]]
    elif len(v) == 3: v = [v[0], v[1], v[2], v[1]]
    return tuple(v[:4])


def num(v, d=0):
    try: return int(float(v))
    except (TypeError, ValueError): return d


def measure(n):
    """Outer (width, height) of a grid node. Cell width/height are outer sizes."""
    if n.get('type') == 'cell': return num(n.get('width')), num(n.get('height'))
    t, r, b, l = pad4(n.get('padding'))
    kids = [measure(c) for c in n.get('cells') or []]
    hg, vg = num(n.get('hgap'), 0), num(n.get('vgap'), 0)
    if not kids: return l + r, t + b
    if n.get('type') == 'column':
        cs_ = n.get('cells') or []   # a KPI stack: Jedox draws each stacked card STACK_JEDOX_EXTRA px taller than its size
        ex_ = STACK_JEDOX_EXTRA * len(cs_) if len(cs_) > 1 and all(c.get('type') == 'cell' and c.get('kind') == 'kpi' for c in cs_) else 0
        return max(k[0] for k in kids) + l + r, sum(k[1] for k in kids) + vg * (len(kids) - 1) + t + b + ex_
    return sum(k[0] for k in kids) + hg * (len(kids) - 1) + l + r, max(k[1] for k in kids) + t + b


def iter_cells(n, path=()):
    if isinstance(n, dict):
        if n.get('type') == 'cell': yield n, path
        for c in n.get('cells') or []: yield from iter_cells(c, path + (n,))


def label(n):
    return n.get('id') or n.get('name') or n.get('type')


# ------------------------------------------------------------------ checks
def geometry_checks(book):
    """Return (errors, warnings) for every canvas in the book."""
    err, warn = [], []
    sheets = book['sheets']
    by_name = {}   # (sheet, element name) -> props
    for sn, sh in sheets.items():
        for el, p in sh.elements:
            nm = el_name(p)
            if nm: by_name[(sn, nm)] = p
    widgets_on = {}
    for sn, sh in sheets.items():
        ws = [p for _, p in sh.elements if p.get('type') == 'widget']
        if len(ws) > 1:
            err.append('sheet "%s" holds %d widgets (%s) - every widget needs its own sheet, alone (all proven skeletons do this); '
                       'use --add-widget with a new sheet name' % (sn, len(ws), ', '.join(el_name(p) for p in ws)))
        for p in ws: widgets_on[el_name(p)] = sn
    for sn, sh in sheets.items():
        g = sh.canvas()
        if not g: continue
        mw = num(g.get('maxWidth'), 0)
        for top in g.get('cells') or []:
            w, h = measure(top)
            if mw and w > mw:
                err.append('canvas %s: band %s is %d px wide, more than the canvas maxWidth %d - it wraps in Designer and leaves gaps; '
                           'build the layout with --layout or shrink it' % (sn, label(top), w, mw))
            elif mw and w > (1600 if mw == 1600 + 105 else min(ROW_BUDGET, mw)):   # Round J: the 1600 grid's canvas is 1705
                warn.append('canvas %s: band %s is %d px wide - keep bands at %d px or less so they never touch maxWidth %d'
                            % (sn, label(top), w, (1600 if mw == 1600 + 105 else min(ROW_BUDGET, mw)), mw))
        # stacks: twin keys, equal panel heights, title rows not wider than the panel content
        def walk(n):
            if n.get('type') in ('row', 'column'):
                if any(k not in n for k in ('_hgap', '_vgap', '_padding', '_bgcolor')):
                    warn.append('canvas %s: stack %s lacks the _hgap/_vgap/_padding/_bgcolor twin keys the skeletons carry' % (sn, label(n)))
                kids = n.get('cells') or []
                if n.get('type') == 'row':
                    cols = [k for k in kids if k.get('type') == 'column' and k.get('bgcolor') not in (None, '', 'transparent')]
                    if len(cols) > 1:
                        hs = [measure(k)[1] for k in cols]
                        if max(hs) - min(hs) > 4:
                            err.append('canvas %s: panels in row %s have different heights %s - panels in one row are equal height '
                                       '(set every component to the tallest)' % (sn, label(n), hs))
                if n.get('type') == 'column' and len(kids) > 1:
                    content = [measure(k)[0] for k in kids if k.get('type') == 'cell' and k.get('kind') not in ('Label',)]
                    for k in kids:
                        if k.get('type') == 'row' and content and measure(k)[0] > max(content) + 4:
                            err.append('canvas %s: title row %s is %d px wide but the panel content is %d px - the panel grows and '
                                       'the content no longer lines up' % (sn, label(k), measure(k)[0], max(content)))
                for k in kids: walk(k)
        for top in g.get('cells') or []: walk(top)
        # cells vs elements
        for c, path in iter_cells(g):
            kind, nm = c.get('kind'), c.get('name')
            cw, ch = num(c.get('width')), num(c.get('height'))
            if kind in ('frame', 'widget'):
                src = c.get('sheet')
                if kind == 'widget' and nm in widgets_on and src != widgets_on[nm]:
                    err.append('canvas %s: widget cell %s names sheet "%s" but the widget is on sheet "%s"' % (sn, nm, src, widgets_on[nm]))
                if kind == 'widget' and src == sn:
                    err.append('canvas %s: widget %s sits on the canvas sheet itself - put it alone on its own sheet' % (sn, nm))
                p = by_name.get((src, nm))
                if not p: continue
                sz = _size(p)
                if sz:
                    if off(sz[0], cw):
                        err.append('canvas %s: %s %s cell is %d px wide, the element size is %d - sync them (--layout does it)' % (sn, kind, nm, cw, sz[0]))
                    if kind == 'widget' and off(sz[1], ch):
                        err.append('canvas %s: widget %s cell is %d px tall, the widget is %d - %s' % (sn, nm, ch, sz[1], 'it is cut off' if ch < sz[1] else 'empty space under it'))
                    elif kind == 'frame' and ch < sz[1] and off(sz[1], ch):
                        err.append('canvas %s: frame %s cell is %d px tall, the frame is %d - it is cut off' % (sn, nm, ch, sz[1]))
                if kind == 'frame':
                    _frame_checks(sn, nm, c, p, sheets[src] if src in sheets else None, err, warn)
            elif kind == 'dchart':
                _dchart_checks(sn, nm, c, by_name.get((c.get('sheet'), nm)), sheets.get(c.get('sheet')), err)
            elif kind in ('kpi', 'ComboBox', 'Label', 'Button', 'CheckBox'):
                p = by_name.get((sn, nm))
                sz = _size(p) if p else None
                if sz and (off(sz[0], cw) or off(sz[1], ch)):
                    err.append('canvas %s: %s %s cell is %dx%d, the element size is %dx%d - sync them' % (sn, kind, nm, cw, ch, sz[0], sz[1]))
            if kind == 'kpi' and not (ch == KPI_H or (ch >= STACK_MIN_H and any(x.get('type') == 'column' and len(x.get('cells') or []) > 1
                                                                                 and all(y.get('kind') == 'kpi' for y in x.get('cells') or []) for x in path))):
                warn.append('canvas %s: KPI %s is %dx%d - a KPI row card is %d px high (a KPI stack card at least %d)' % (sn, nm, cw, ch, KPI_H, STACK_MIN_H))
        grid_checks(g, sn, err, warn)
    return err, warn


def _bands(n):
    if isinstance(n, dict):
        if n.get('type') == 'row' and str(n.get('bgcolor') or '').upper() == BAND_BG: yield n
        for c in n.get('cells') or []: yield from _bands(c)


def split_col(n):
    """Round J: a split column - a transparent column holding exactly two white cards of one width."""
    ks = n.get('cells') or [] if isinstance(n, dict) else []
    return (n.get('type') == 'column' and str(n.get('bgcolor') or '').upper() in ('', 'TRANSPARENT') and len(ks) == 2
            and all(k.get('type') == 'column' and str(k.get('bgcolor') or '').upper() == PANEL_BG for k in ks)
            and measure(ks[0])[0] == measure(ks[1])[0])


def _split_check(sn, b, kids, lays, err):
    """Round J: a split band is the wide+narrow columns (one of them split) and the split column is as tall as the card beside it."""
    cw = [measure(k)[0] for k in kids]
    if cw != lays['wide+narrow']:
        err.append('canvas %s: the split row %s is %s px - a split row sits on the wide+narrow columns %s, so its edges line up'
                   % (sn, label(b), cw, '+'.join(map(str, lays['wide+narrow']))))
    hs = [measure(k)[1] for k in kids]
    if abs(hs[0] - hs[1]) > 4:
        err.append('canvas %s: in the split row %s the stacked cards are %d px tall together, the card beside them %d - one row height '
                   '(the stacked cards share it, 12 px apart)' % (sn, label(b), hs[0] if split_col(kids[0]) else hs[1], hs[1] if split_col(kids[0]) else hs[0]))


def grid_checks(g, sn, err, warn):
    """grid: bands in white wrapper rows, every band the same row width, cards on the five layouts, balanced KPI
    rows, no spacer Labels. A canvas not built with --layout fails here - rebuild it with --layout."""
    tops = g.get('cells') or []
    bands = list(_bands(g))
    if not bands: return
    for t in tops:
        if t in bands:
            err.append('canvas %s: band %s sits straight on the canvas root - Jedox stretches a top-level row to the page and draws '
                       'no root gap, so it loses its width and touches its neighbours; put it in a white wrapper row (--layout does it)' % (sn, label(t)))
    wraps = [t for t in tops if t.get('type') == 'row' and len(t.get('cells') or []) == 1 and (t.get('cells') or [None])[0] in bands]
    for i, t in enumerate(wraps):
        top_, _, bot_, _ = pad4(t.get('padding'))
        want = ((WRAP_FIRST[0] if i == 0 else WRAP_MID[0]), (WRAP_LAST[1] if i == len(wraps) - 1 else WRAP_MID[1]))
        if abs(top_ - want[0]) > 2 or abs(bot_ - want[1]) > 2:
            warn.append('canvas %s: wrapper %s has padding %d top / %d bottom, the grid wants %d / %d (24 px between bands)'
                        % (sn, label(t), top_, bot_, want[0], want[1]))
        if (t.get('justify') or '') != 'center' or (t.get('cells') or [{}])[0].get('justify') != 'center':
            warn.append('canvas %s: wrapper %s and its band need justify center (Jedox stretches the wrapper to the page)' % (sn, label(t)))
    ws = [measure(b)[0] for b in bands]
    W = max(set(ws), key=ws.count)
    for b, w in zip(bands, ws):
        if w != W:
            err.append('canvas %s: band %s is %d px wide, the other bands %d - every band has the row width, so the edges line up '
                       '(--layout does it)' % (sn, label(b), w, W))
    if W not in GRID_WIDTHS:
        warn.append('canvas %s: the bands are %d px wide - not a grid width (%s); build the canvas with --layout' % (sn, W, ', '.join(map(str, GRID_WIDTHS))))
        return
    lays = layouts(W)
    for b in bands:
        kids = b.get('cells') or []
        cards = [k for k in kids if k.get('type') == 'column' and str(k.get('bgcolor') or '').upper() == PANEL_BG]
        if cards and len(cards) == len(kids):
            cw = [measure(k)[0] for k in cards]
            if cw not in lays.values():
                err.append('canvas %s: the cards of band %s are %s px - not a grid layout, so their edges do not line up with the other '
                           'rows (%s); use "layout" in the spec' % (sn, label(b), cw, ' | '.join('%s %s' % (k, '+'.join(map(str, v))) for k, v in std_layouts(W).items())))
        elif cards and len(kids) == 2 and any(split_col(k) for k in kids):   # Round J: a split row (a column of two stacked cards)
            _split_check(sn, b, kids, lays, err)
        kp = [k for k in kids if k.get('type') == 'cell' and k.get('kind') == 'kpi']
        if len(kids) == 1 and kids[0].get('type') == 'column':          # a KPI row with a heading: [heading, row of cards]
            inner = [r_ for r_ in kids[0].get('cells') or [] if r_.get('type') == 'row']
            if inner and all(x.get('kind') == 'kpi' for x in inner[0].get('cells') or []):
                kp = list(inner[0].get('cells') or [])
                n = len(kp); cw_, gap, lp, rp = kpi_spacing(n, W)
                _, r_, _, l_ = pad4(b.get('padding'))
                if num(inner[0].get('hgap')) != gap or abs(l_ - lp) > 1 or abs(r_ - rp) > 1 or any(num(k.get('width')) != cw_ for k in kp):
                    warn.append('canvas %s: KPI row %s is not balanced - %d cards want %d px each, gap %d and %d / %d at the ends '
                                '(--layout does it)' % (sn, label(b), n, cw_, gap, lp, rp))
                kp = []
        if kp and len(kp) == len(kids):
            n = len(kp); cw_, gap, lp, rp = kpi_spacing(n, W)
            _, r_, _, l_ = pad4(b.get('padding'))
            if num(b.get('hgap')) != gap or abs(l_ - lp) > 1 or abs(r_ - rp) > 1 or any(num(k.get('width')) != cw_ for k in kp):
                warn.append('canvas %s: KPI row %s is not balanced - %d cards want %d px each, gap %d and %d / %d at the ends '
                            '(--layout does it)' % (sn, label(b), n, cw_, gap, lp, rp))
    for t in tops:
        ks = t.get('cells') or []
        if t.get('type') == 'row' and len(ks) == 1 and ks[0].get('type') == 'cell' and ks[0].get('kind') == 'Label' and num(ks[0].get('height')) <= 12:
            warn.append('canvas %s: spacer Label row %s - white space comes from the wrapper padding; drop the spacer' % (sn, label(t)))


def _size(p):
    try:
        v = json.loads(p.get('size') or 'null')
        return (int(v[0]), int(v[1])) if v else None
    except (ValueError, TypeError, IndexError): return None


TABLE_FILL = 0.85         # chunk C: a table frame's content covers at least 85 % of its card's width
ANCHOR_TOL = 48          # skeleton dcharts: anchor minus offsets is within 38 px of the chart size (Bottom-Up, Top-Down, Overview)


def _dchart_checks(sn, nm, cell, p, src, err):
    """1.1.1 (Jedox import 2026-11-12): a dchart straight on the canvas is drawn from its ANCHOR range on its sheet. Too large an
    anchor -> the chart outgrows its cell and the row wraps (white space beside it); one oversized column -> a sliver."""
    if not p or src is None: return
    cw, ch = num(cell.get('width')), num(cell.get('height'))
    sz = _size(p)
    if sz and (off(sz[0], cw) or off(sz[1], ch)):
        err.append('canvas %s: dchart %s cell is %dx%d, the chart size is %dx%d - sync them (--layout does it)' % (sn, nm, cw, ch, sz[0], sz[1]))
    r = parse_range(p.get('lctn'))
    if not r: return
    _, c1, r1, c2, r2 = r
    try: o = [int(x) for x in json.loads(p.get('pos_offsets') or '[0,0,0,0]')] + [0, 0, 0, 0]
    except (ValueError, TypeError): o = [0, 0, 0, 0]
    aw, ah = src.range_px(c1, r1, c2, r2)
    aw -= o[0] + o[2]; ah -= o[1] + o[3]
    dpx = round(src.dcol * 7)
    wide = [colname(x) for x in range(c1, c2 + 1) if src.col_px(x) > 2 * dpx]
    if wide:
        err.append('canvas %s: dchart %s is anchored on oversized column(s) %s - Jedox did not draw a chart at such a column width '
                   '(a 50 px sliver, import 2026-11-12); anchor it over normal-width columns (--layout does it)' % (sn, nm, ', '.join(wide)))
    elif abs(aw - cw) > ANCHOR_TOL or abs(ah - ch) > ANCHOR_TOL:
        err.append('canvas %s: dchart %s anchor %s%d:%s%d minus offsets is %dx%d px but its cell is %dx%d - Jedox draws the chart from the '
                   'anchor, so it %s; re-run --layout (it sets the anchor)' % (sn, nm, colname(c1), r1, colname(c2), r2, aw, ah, cw, ch,
                   'outgrows the cell and the row wraps' if aw > cw or ah > ch else 'is drawn smaller than its panel'))


def _frame_checks(sn, nm, cell, p, src, err, warn):
    if src is None: return
    r = parse_range(p.get('lctn'))
    if not r: return
    _, c1, r1, c2, r2 = r
    fw, fh = num(cell.get('width')), num(cell.get('height'))
    charts = []
    for el, q in src.elements:
        if q.get('type') in ('dchart', 'widget') and q is not p:
            rr = parse_range(q.get('lctn'))
            if not (rr and c1 <= rr[1] <= c2 and r1 <= rr[2] <= r2): continue
            ox = sum(src.col_px(c) for c in range(c1, rr[1])); oy = sum(src.row_px(r) for r in range(r1, rr[2]))
            if ox > fw * 0.5 or oy > fh * 0.5: continue          # a neighbour's chart that only starts inside the range
            charts.append((q, ox, oy))
    has_hb = any(q.get('type') == 'hb' and parse_range(q.get('lctn')) and c1 <= parse_range(q.get('lctn'))[1] <= c2
                 and r1 <= parse_range(q.get('lctn'))[2] <= r2 for _, q in src.elements)
    for q, ox, oy in charts:
        sz = _size(q)
        if not sz: continue
        if ox + sz[0] > fw + 10 or oy + sz[1] > fh + 10:
            err.append('canvas %s: frame %s is %dx%d but its chart %s is %dx%d - the chart is cut off (chart size = frame size)'
                       % (sn, nm, fw, fh, el_name(q), sz[0], sz[1]))
        elif len(charts) == 1 and (sz[0] < fw * 0.85 or sz[1] < fh * 0.75):
            err.append('canvas %s: frame %s is %dx%d but its chart %s is only %dx%d - white space in the panel (chart size = frame size)'
                       % (sn, nm, fw, fh, el_name(q), sz[0], sz[1]))
    if not charts:
        w, h = src.content_px(c1, r1, c2, r2)
        side_ = bool(cell.get('isFrozen')) and cell.get('scroll') is True and int(num(cell.get('frozenColumns')) or 0) > 0   # worker D (opt-in)
        if w > fw * TABLE_TOL + 8 and not side_:   # a frame that scrolls sideways (Freeze columns) is wider on purpose
            err.append('canvas %s: frame %s shows %s!%s%d:%s%d - its table is %d px wide, the frame %d: the right-hand columns are cut '
                       '(narrow the columns with --col-width or give the frame the full row)' % (sn, nm, src.name, colname(c1), r1, colname(c2), r2, w, fw))
        if not has_hb and h and h > fh * 1.2 + 8:
            err.append('canvas %s: frame %s table is %d px tall, the frame %d: the bottom rows are cut' % (sn, nm, h, fh))
        if not has_hb and h and fh > h * 1.6 + 40:
            warn.append('canvas %s: frame %s is %d px tall for a %d px table - white space under it' % (sn, nm, fh, h))
        hz_ = any(q.get('type') == 'hb' and '"dir":1' in (q.get('hbdata') or '').replace(' ', '') and parse_range(q.get('lctn'))
                  and c1 <= parse_range(q.get('lctn'))[1] <= c2 for _, q in src.elements)   # 3.0.0 (D25): its columns open at run time
        if w and fw > 200 and w < fw * TABLE_FILL and not hz_:   # chunk C: a table must use its card's width
            warn.append('canvas %s: frame %s table is %d px wide in a %d px card (%d %%) - white space beside it; give it content that '
                        'answers a question of the brief (months, the year totals, the variance) or a narrower layout (wide+narrow, '
                        '2-up next to a chart) - never filler' % (sn, nm, w, fw, round(100.0 * w / fw)))


# ------------------------------------------------------------------ builder
def _uid():
    return ''.join(random.choice(string.ascii_lowercase + string.digits) for _ in range(13))


def stack(kind, cells, sid, pad=8, gap=8, bg='transparent', justify='flex-start', align=None, radius=0, **extra):
    p = '%dpx %dpx %dpx %dpx' % pad if isinstance(pad, tuple) else '%dpx %dpx %dpx %dpx' % (pad, pad, pad, pad)
    s = {'type': kind, 'cells': cells, 'padding': p, 'justify': justify, 'vgap': gap, 'hgap': gap, 'bgcolor': bg,
         'uid': _uid(), 'id': sid, '_wrap': True, '_hgap': gap, '_vgap': gap, '_padding': p, '_bgcolor': bg,
         'radius': '%dpx %dpx %dpx %dpx' % ((radius,) * 4), 'borderTop': None, 'borderRight': None, 'borderBottom': None,
         'borderLeft': None, 'backdropColor': 'transparent', 'stickyTop': False, 'stickyBottom': False, 'display': False}
    if align: s['align'] = align
    s.update(extra)
    return s


def comp_cell(kind, name, w, h, sheet=None, freeze=None):
    z = '0px 0px 0px 0px'
    if kind == 'frame':
        c = {'type': 'cell', 'kind': 'frame', 'name': name, 'sheet': sheet, 'id': '%s-frame-%s-0' % (sheet, name),
             'width': w, 'height': h, 'bgcolor': 'transparent', 'padding': z, 'radius': z, 'maxWidth': 'unset',
             'maxHeight': 'unset', '_padding': z}
        if freeze:   # a LARGE tree (user 2026-11-23): the frame scrolls inside itself, its header rows frozen - the keys of
            # the canvas Worksheet element as Jedox saves them (Bottom_Up Revenue Plan: isFrozen / frozenRows / maxHeight);
            # Max width = the card width, so the frame never outgrows the grid. A small tree keeps the frame as it was.
            c.update({'maxWidth': w, 'maxHeight': int(freeze.get('max_h') or h), 'scroll': False, 'isFrozen': True,
                      'frozenRows': int(freeze['rows'])})
            if freeze.get('cols'):   # worker D (opt-in, a monthly view): it also scrolls SIDEWAYS - Scroll on the frame and its
                # left columns frozen (Jedox KB "Freeze panes": Freeze columns; the key name frozenColumns - IMPORT MUST PROVE)
                c.update({'scroll': bool(freeze.get('scroll', True)), 'frozenColumns': int(freeze['cols'])})
        return c
    if kind == 'dchart':   # a chart placed straight on the canvas (Finance / Bottom-Up / Top-Down pattern) - no frame around it
        return {'type': 'cell', 'kind': 'dchart', 'name': name, 'sheet': sheet, 'id': '%s-dchart-%s-0' % (sheet.replace(' ', '_'), name.replace(' ', '_')),
                'width': w, 'height': h, 'bgcolor': 'transparent', 'padding': z, 'radius': z, '_padding': z}
    if kind == 'img':   # 3.0.0 (customer theme): a picture on a hidden sheet, placed on the canvas (the Overview_Dashboard cell)
        return {'type': 'cell', 'kind': 'img', 'name': name, 'sheet': sheet, 'id': '%s-img-%s-0' % (sheet, name), 'width': w, 'height': h,
                'bgcolor': 'transparent', 'padding': z, 'radius': z, '_padding': z, 'borderTop': None, 'borderRight': None,
                'borderBottom': None, 'borderLeft': None, 'justify': 'center', 'scroll': False, 'isFrozen': False, 'display': False}
    if kind == 'widget':
        return {'type': 'cell', 'kind': 'widget', 'name': name, 'sheet': sheet, 'id': '%s-widget-%s-0' % (sheet.replace(' ', '_'), name),
                'width': w, 'height': h, 'bgcolor': 'transparent', 'padding': z, 'radius': z, '_padding': z, 'borderTop': None,
                'borderRight': None, 'borderBottom': None, 'borderLeft': None, 'scroll': False, 'isFrozen': False, 'display': False}
    pd = z   # a KPI cell has no padding; the card's own style holds it (12 / 16)
    return {'type': 'cell', 'kind': kind, 'width': w, 'height': h, 'bgcolor': '', 'padding': pd, 'local': True,
            'id': '%s-%s' % (kind, name), 'name': name, '_padding': pd}


EXAMPLE = {
    "width": 1144,
    "header": {"title": "LabTitle", "crumb": "LabCrumb", "buttons": [["btnDashboard", "Sales Dashboard"]]},
    "filters": ["Month", "Version", "Comparison Version", "Location"],
    "kpis": ["KPI1", "KPI2", "KPI3", "KPI4"],
    "rows": [
        {"layout": "wide+narrow", "panels": [
            {"title": "LblTrend", "tag": "LblTrendYear", "kind": "dchart", "sheet": "Chart", "name": "chTrend"},
            {"title": "LblMix", "kind": "widget", "sheet": "Channel Mix", "name": "wgtMix"}]},
        {"layout": "1-up", "panels": [
            {"title": "LblTable", "kind": "frame", "sheet": "Tabelle1", "name": "FrmTable", "height": "frame"}]}
    ]
}
SPEC_HELP = """Layout spec (grid) - every size is derived, the spec never gives a width:
  "width": 1144 (default) | 1288           the row width W
  "header":  {"title": NAME, "crumb": NAME, "buttons": [[NAME, "Button text"] | [NAME, W, H] | NAME]}
  "filters": [NAME ...]                    ComboBoxes, in the standard order (Month, Version, Comparison, the rest);
                                           {"name": NAME, "visible": "=FORMULA"} shows one only while TRUE (opt-in)
  "kpis":    [NAME ...] or [[...], [...]]  one balanced row per up to 6 cards; "kpi_headings": [LABEL ...] per row
  "rows": [{"layout": "1-up" | "2-up" | "wide+narrow" | "narrow+wide" | "3-up", "height": PX (optional),
            "panels": [{"title": LABEL, "tag": LABEL, "kind": "dchart" | "frame" | "widget" | "kpi-stack",
                        "sheet": SHEET, "name": ELEMENT, "height": PX | "frame", "rows": N, "kpis": [NAME ...],
                        "checkbox": CHECKBOX (in the header, e.g. "Show comments"),
                        "buttons": [NAME | {"name", "text", "style": "nav" | "act" | "sec"} | [NAME, W, H]]
                        (Round D, opt-in: up to 3 Buttons right of the title, sized from their text)}]}]
  Finalise opt-ins (2026-12-03): "header": {"subtitle": LABEL, "refresh": LABEL}; "kpi_chain": {"arrows": [LABEL ...]}
  (an arrow between each two KPI cards, 2-5 per row); a row "heading": LABEL (+ "subtitle": LABEL) inside its band;
  a panel "hint": LABEL (one muted line under its header).
  Round J opt-ins (2026-12-03): "width": 1600; a row "layout": "hero" | "split-narrow" | "split-wide" (panels: 3 - the
  wide card and the two stacked cards in their order) | "4-up"; a panel "guide": LABEL (the grey guide right of the title)
  and "arrow": LABEL (a step arrow, last in the header) - references/canvas-grid.md, *Round J opt-ins*.
  A row may carry "visible": "=FORMULA" (3.0.0, E3, opt-in): Jedox shows the row (its white wrapper with the band) only
  while the formula is TRUE, e.g. "=@varView=\"Detail\"" (the canvas conf property visibility_<uid>, Overview Dashboard).
  The file gets it as =IFERROR(FORMULA,TRUE): a formula that errors shows the row (field note #6).
  A panel count must match its layout. Give every card of a row a title, or none.
  Any NAME may be a dict {"name": NAME, "text": "shown text"}; the mockup uses "text", the build uses "name"."""


def _nm(x, i, prefix):
    if isinstance(x, dict): return x.get('name') or '%s%d' % (prefix, i)
    if isinstance(x, (list, tuple)): return x[0]
    return x


def _tx(x, texts, key='text'):
    if isinstance(x, dict) and x.get(key) is not None: return x.get(key)
    if isinstance(x, (list, tuple)) and len(x) == 2 and isinstance(x[1], str): return x[1]
    n = _nm(x, 0, '')
    return (texts or {}).get(n)


J_ONLY = ('hero', 'split-narrow', 'split-wide', '4-up')


def panel_need(p, lay, default=None):
    """one card's content height: its own height, its frame's, its table rows', else the layout's default (a kpi-stack at
    least 82 per card; a hint line on top). default: Round J - a stacked card of a split row without a height of its own."""
    ph = p.get('height')
    if isinstance(ph, (int, float)) or (isinstance(ph, str) and ph.isdigit()): v = int(ph)
    elif ph == 'frame' and p.get('_frame_h'): v = int(p['_frame_h'])
    elif p.get('rows'): v = TABLE_HEAD_PX + int(p['rows']) * TABLE_ROW_PX
    else: v = DEFAULT_H[lay] if default is None else default
    if p.get('kind') == 'kpi-stack':
        k = max(1, len(p.get('kpis') or []))
        v = max(v, STACK_MIN_H * k + STACK_GAP * (k - 1))
    return (v + ((HINT_H + CARD_VGAP) if p.get('hint') else 0) + ((CHIP_H + CARD_VGAP) if p.get('chips') else 0)   # finalise: a hint line;
            + ((PAGER_H + CARD_VGAP) if p.get('pager') else 0))   # Round G+J: a heat legend chip row, a pager


def _explicit_h(p):
    ph = p.get('height')
    return isinstance(ph, (int, float)) or (isinstance(ph, str) and ph.isdigit()) or (ph == 'frame' and p.get('_frame_h')) or bool(p.get('rows'))


def row_heights(row, lay, hero_h=None):
    """(row height, the asked height when it was raised else None, the height of each card's content). A split row: the
    stacked cards share the row - (h1 + 50) + 12 + (h2 + 50) = h + 50 with titles, the spare px split evenly. A hero row
    without a height of its own takes hero_h (hero_target)."""
    ps = row.get('panels') or []
    if lay in SPLIT_STACKED:
        st = SPLIT_STACKED[lay]; one = [i for i in range(len(ps)) if i not in st][0]
        over = 2 * CARD_PAD + ((HEAD_H + CARD_VGAP) if ps and ps[0].get('title') else 0)
        ns = [panel_need(ps[i], lay, SPLIT_MIN_H) for i in st]
        need = max(panel_need(ps[one], lay), sum(ns) + over + GRID_GAP)
        h = int(row.get('height') or need); given = None
        if need > h: given, h = h, need
        extra = h - over - GRID_GAP - sum(ns)
        hp = [h] * len(ps); hp[st[0]] = ns[0] + extra // 2; hp[st[1]] = ns[1] + extra - extra // 2
        fx = [_explicit_h(ps[i]) for i in st]
        if fx[0] != fx[1]:   # the spare px go to the card without a height of its own (a table keeps its exact height)
            k = 1 if fx[0] else 0
            hp[st[k]] = ns[k] + extra; hp[st[1 - k]] = ns[1 - k]
        return h, given, hp
    if lay == 'hero' and hero_h and ps and not _explicit_h(ps[0]):
        need = [max(hero_h, panel_need(ps[0], lay)) if ps[0].get('kind') == 'kpi-stack' else hero_h]   # a hint line takes its part
    else:
        need = [panel_need(p, lay) for p in ps]   # per card: its exact content height, else the layout's default
    h = int(row.get('height') or max(need)); given = None
    if max(need) > h: given, h = h, max(need)
    return h, given, [h] * len(ps)


def hero_target(rows, L_):
    """Round J (F14): (the hero row's height when it has none of its own, the height it is compared with). The other rows
    with a chart (else all other rows) set it: as tall as the tallest of them, up to 1.25 x the lowest, at most the hero
    default (360); no other row: 360."""
    hs, charts = [], []
    for row in rows:
        lay = row.get('layout')
        if lay == 'hero' or lay not in L_ or len(row.get('panels') or []) != len(L_[lay]): continue
        h = row_heights(row, lay)[0]
        hs.append(h)
        if any(p.get('kind') in ('dchart', 'widget') for p in row.get('panels') or []): charts.append(h)
    base = charts or hs
    if not base: return DEFAULT_H['hero'], None
    return max(max(base), min(DEFAULT_H["hero"], int(HERO_MAX * min(base)))), max(base)   # merge review: compared with the tallest other row (its own auto height never trips the rule)


def _j_row_check(rows, ri, lay):
    if lay == 'hero':
        if ri != 0: raise ValueError('row %d: a "hero" row is the first content row (one big card on top)' % (ri + 1))
        if sum(1 for r_ in rows if r_.get('layout') == 'hero') > 1: raise ValueError('a report has at most one "hero" row')


def _guide_room(p, ri, pi, tw, ttx, tn, texts, fonts, notes):
    """Round J (P2): (guide width, title width). The guide is sized from its text; the title keeps its room - a guide that
    does not fit beside it gets what is left (at least 40 px) and a NOTE says so. A step arrow takes 20 px + 8 last."""
    if p.get('arrow'): tw -= ARROW_W + 8
    if not p.get('guide'): return 0, tw
    gn = _nm(p['guide'], pi, 'mockGuide%d_' % ri); gtx = _tx(p['guide'], texts)
    gneed = text_px(gtx, 'guide', fonts.get(gn)) + 4 if gtx else 160
    tneed = text_px(ttx, 'title', fonts.get(tn)) if ttx else 0
    room = tw - 8 - tneed
    if isinstance(gtx, str) and gtx.strip().startswith('=') and not re.fullmatch(r'=\s*"(?:[^"]|"")*"\s*', gtx.strip()):
        # merge review 12-03: a formula's text changes with the selections ("Forecast 3+9 against Budget Revised") - it takes
        # all the room the title leaves (right-aligned), the title measured in its role font so the mockup and the build agree
        room = tw - 8 - (text_px(ttx, 'title') if ttx else 0)
        gneed = max(gneed, room)
    gw = min(gneed, room)
    if gw < gneed:
        notes.append('row %d card %d: the title (~%d px) and the guide "%s" (~%d px) do not fit the header together (%d px) - the guide '
                     'gets %d px; shorten one of them' % (ri + 1, pi + 1, tneed, text_show(gtx)[:40], gneed, tw, max(GUIDE_MIN, gw)))
    gw = max(GUIDE_MIN, gw)   # the title keeps its room down to a 40 px guide (below it the title's own NOTE says it is cut)
    return gw, tw - gw - 8


def build(spec, root=None, texts=None):
    """spec -> (grid, sizes, info).
    sizes = {(kind, sheet_or_None, name): (w, h)} for every component; info = {'width', 'notes', 'kpi_pad'}:
    notes are the build checks (text that will not fit, a row raised to fit its content); kpi_pad gives the native KPI
    style padding (top, right, bottom, left) per card. texts = {element name: text} for the text checks."""
    W = check_width(spec.get('width') or ROW_W)
    L_ = layouts(W)
    fonts = {k[:-5]: v for k, v in (texts or {}).items() if k.endswith('#font') and v}
    spec = json.loads(json.dumps(spec))
    for row in spec.get('rows') or []:          # a display text alone still makes the header (the mockup draws it)
        for p in row.get('panels') or []:
            if p.get('title_text') and not p.get('title'): p['title'] = {'text': p['title_text']}
            if p.get('tag_text') and not p.get('tag'): p['tag'] = {'text': p['tag_text']}
    sizes, notes, kpi_pad, row_info = {}, [], {}, []
    cells = []
    # ---------------- banner: navy, title (+ crumb) left, navigation buttons right; touches the filter bar
    hd = spec.get('header')
    if hd:
        left = []
        lg = hd.get('logo')
        if isinstance(lg, dict) and lg.get('name'):   # 3.0.0 (customer theme, opt-in): the customer logo left of the title
            lw, lh = int(lg.get('width') or 120), int(lg.get('height') or 32)
            left.append(comp_cell('img', lg['name'], lw, lh, lg.get('sheet') or 'Parameter'))
            sizes[('img', lg.get('sheet') or 'Parameter', lg['name'])] = (lw, lh)
        if hd.get('title'):
            t = hd['title']; nm = _nm(t, 0, 'mockTitle'); tx = _tx(t, texts)
            tw = int(hd.get('title_width') or max(200, text_px(tx, 'banner', fonts.get(nm)) + 16 if tx else 325))
            if hd.get('subtitle'):   # finalise (opt-in): a one-line subtitle under the title - the banner grows by 10 px
                s_ = hd['subtitle']; sn_ = _nm(s_, 0, 'mockSubtitle'); stx_ = _tx(s_, texts)
                sw_ = max(tw, text_px(stx_, 'subtitle', fonts.get(sn_)) + 12 if stx_ else 240)
                left.append(stack('column', [comp_cell('Label', nm, sw_, 30), comp_cell('Label', sn_, sw_, 16)], 'bt', pad=0, gap=0))
                sizes[('Label', None, nm)] = (sw_, 30); sizes[('Label', None, sn_)] = (sw_, 16)
            else:
                left.append(comp_cell('Label', nm, tw, 36)); sizes[('Label', None, nm)] = (tw, 36)
        if hd.get('crumb'):
            c = hd['crumb']; nm = _nm(c, 0, 'mockCrumb'); tx = _tx(c, texts)
            cw = int(hd.get('crumb_width') or max(120, text_px(tx, 'crumb', fonts.get(nm)) + 12 if tx else 240))
            if isinstance(c, dict) and c.get('fill'):   # 3.0.0 (A20): the filter selections - the rest of the banner row, any Name fits
                bw_ = [int(b[1]) if isinstance(b, (list, tuple)) and len(b) == 3 else (text_px(_tx(b, texts), 'button') if _tx(b, texts) else 140)
                       for b in (hd.get('buttons') or [])]
                if hd.get('refresh'): bw_.append(int(hd.get('refresh_width') or text_px('Last refresh 00.00.0000 00:00', 'crumb') + 12))   # finalise
                rest_ = W - sum(measure(x)[0] for x in left) - 12 * len(left) - sum(bw_) - 10 * max(0, len(bw_) - 1) - 28 - (24 if bw_ else 0)
                cw = max(120, int(rest_))   # the row never overflows; a longer selection than fits is cut in Jedox, never pushed out
            left.append(comp_cell('Label', nm, cw, 30)); sizes[('Label', None, nm)] = (cw, 30)
        right = []
        if hd.get('refresh'):   # finalise (opt-in): "Last refresh dd.mm.yyyy hh:mm" right in the banner, before the buttons
            r_ = hd['refresh']; rn_ = _nm(r_, 0, 'mockRefresh')
            rw_ = int(hd.get('refresh_width') or text_px('Last refresh 00.00.0000 00:00', 'crumb') + 12)
            right.append(comp_cell('Label', rn_, rw_, 26)); sizes[('Label', None, rn_)] = (rw_, 26)
        for i, b in enumerate(hd.get('buttons') or []):
            if isinstance(b, (list, tuple)) and len(b) == 3:
                bn, bw, bh = b[0], int(b[1]), int(b[2])
            else:
                bn = _nm(b, i, 'mockBtn'); tx = _tx(b, texts)
                bw, bh = (text_px(tx, 'button') if tx else 140), BTN_H
            right.append(comp_cell('Button', bn, bw, bh)); sizes[('Button', None, bn)] = (bw, bh)
        need = sum(measure(x)[0] for x in left) + 12 * max(0, len(left) - 1) + sum(measure(x)[0] for x in right) + 10 * max(0, len(right) - 1) + 28
        if need > W:
            notes.append('banner: title, crumb and buttons need ~%d px but the row is %d - shorten the title or use fewer buttons' % (need, W))
        grp = [stack('row', left, 'b0', pad=0, gap=12, align='center')]
        if right: grp.append(stack('row', right, 'b1', pad=0, gap=10, justify='flex-end', align='center'))
        ban = stack('row', grp, 'banner', pad=(8, 16, 8, 12), gap=0, bg=NAVY, justify='space-between', align='center', wrap=False, scroll=False)
        ban['radius'] = '8px 8px 0px 0px'
        cells.append(ban)
    # ---------------- filter bar: ComboBoxes min(240, what fits); a second row below 150 px
    fl = spec.get('filters') or []
    fvis = {}   # Round A (Prakash): stack uid -> visibility formula of a single ComboBox
    if fl:
        names = [_nm(f, i, 'mockFilter') for i, f in enumerate(fl)]
        per = len(names)
        while per > 1 and combo_width(per, W) < COMBO_MIN_W: per = -(-per // 2) if per > 3 else per - 1
        if per < len(names):
            notes.append('filters: %d ComboBoxes do not fit one row at %d px - %d rows; 5+ filters can also go behind a '
                         '"Show filters" CheckBox' % (len(names), COMBO_MIN_W, -(-len(names) // per)))
        cw = combo_width(per, W)
        # B1 (2026-12-07): a ComboBox whose longest Name needs more ("min_w", wss_compile.combo_fit) is wider - in one filter row only
        cmin = {_nm(f, i, 'mockFilter'): int(f['min_w']) for i, f in enumerate(fl) if isinstance(f, dict) and f.get('min_w')} if per == len(names) else {}
        # Round A (Prakash, opt-in): a filter {"name", "visible": "=FORMULA"} is shown only while the formula is TRUE - the
        # ComboBox sits alone in a column stack of its own size (Jedox keeps a visibility rule on a stack, the proven form
        # of the rows / the skeletons' filter column), guarded =IFERROR(...,TRUE) like a row; every other filter as before
        fvis_f = {_nm(f, i, 'mockFilter'): f['visible'] for i, f in enumerate(fl)
                  if isinstance(f, dict) and isinstance(f.get('visible'), str) and f['visible'].strip()}
        def fcell(n):
            c_ = comp_cell('ComboBox', n, max(cw, cmin.get(n, 0)), COMBO_H)
            if n not in fvis_f: return c_
            w_ = stack('column', [c_], 'fv_%s' % n, pad=0, gap=0, align='flex-start')
            fvis[w_['uid']] = vis_guard(fvis_f[n]); return w_
        rows = []
        for i in range(0, len(names), per):
            chunk = names[i:i + per]
            fw_ = sum(max(cw, cmin.get(n, 0)) for n in chunk) + COMBO_GAP * (len(chunk) - 1)
            # 2026-12-16 (user import): the filter row is the report's own width W, centred like the bands, its ComboBoxes
            # starting at the band's inner edge - on a wide screen they no longer stick to the far left of the page
            rows.append(stack('row', [fcell(n) for n in chunk], 'f%d' % (i // per), pad=(8, max(8, W - GRID_SIDE - fw_), 8, GRID_SIDE), gap=COMBO_GAP))
            for n in chunk: sizes[('ComboBox', None, n)] = (max(cw, cmin.get(n, 0)), COMBO_H)
        # 2026-12-16 (user import x2): the filter bar is ONE full-width ROW with justify center - the white wrapper rows' own
        # pattern that centres every band in Jedox (a column stack shrinks to its content, so centring inside it did nothing);
        # inside it the filter rows, each the report width W, the ComboBoxes starting at the band's inner edge
        fin_ = stack('column', rows, 'fi', pad=0, gap=0, align='flex-start')
        cells.append(stack('row', [fin_], 'filters', pad=(FILTER_PAD[0], 0, FILTER_PAD[2], 0), gap=0, bg='#FFFFFF', justify='center', align='flex-start',
                           borderBottom='3px solid %s' % PINK, stickyTop=True))
    bands = []
    # ---------------- KPI rows: balanced gaps across the full row
    heads = spec.get('kpi_headings') or []
    for bi, row in enumerate(split_kpis(spec.get('kpis') or [])):
        n = len(row)
        if n > KPI_MAX_ROW: raise ValueError('KPI row %d has %d cards - at most %d per row' % (bi + 1, n, KPI_MAX_ROW))
        cw, gap, lp, rp = kpi_spacing(n, W)
        kc = []
        chain = spec.get('kpi_chain')   # finalise (opt-in): a process chain - an arrow Label in the gap between two cards
        if chain and (gap - ARROW_W) // 2 < 2:
            raise ValueError('KPI row %d: a KPI chain needs room for its arrows - 2 to 5 cards per row (this row has %d)' % (bi + 1, n))
        arrows = (chain.get('arrows') if isinstance(chain, dict) else None) or []
        for i, k in enumerate(row):
            nm = _nm(k, i, 'mockKpi%d_' % bi)
            if chain and i:
                an = arrows[sum(len(r_) - 1 for r_ in split_kpis(spec.get('kpis') or [])[:bi]) + i - 1] if arrows else 'mockArrow%d_%d' % (bi, i)
                kc.append(comp_cell('Label', an, ARROW_W, KPI_H)); sizes[('Label', None, an)] = (ARROW_W, KPI_H)
            kc.append(comp_cell('kpi', nm, cw, KPI_H)); sizes[('kpi', None, nm)] = (cw, KPI_H); kpi_pad[nm] = KPI_PAD
            shown = isinstance(k, dict) and k.get('caption') is not None      # the mockup's caption is the whole shown line
            cap = k.get('caption') if shown else (texts or {}).get(nm + '#caption')
            clen = text_len(cap) if shown else caption_len(cap)
            if cap and clen > caption_max_chars(cw):
                notes.append('KPI %s: the comparison line is ~%d characters (variance, value and label), a %d px card holds %d - it '
                             'wraps; shorten the label (put the period in the KPI row heading or the card POV)' % (nm, clen, cw, caption_max_chars(cw)))
        group_w = n * cw + gap * (n - 1)
        if chain:   # the same row width: each gap = space + arrow + space
            g2 = (gap - ARROW_W) // 2; lp += (gap - ARROW_W - 2 * g2) * (n - 1) // 2; rp += (gap - ARROW_W - 2 * g2) * (n - 1) - (gap - ARROW_W - 2 * g2) * (n - 1) // 2
            gap = g2
        if bi < len(heads) and heads[bi]:
            hn = _nm(heads[bi], bi, 'mockKpiHead')
            sizes[('Label', None, hn)] = (group_w, 20)
            inner = [stack('column', [comp_cell('Label', hn, group_w, 20), stack('row', kc, 'kr%d' % bi, pad=0, gap=gap)],
                           'kc%d' % bi, pad=0, gap=8)]
            band = stack('row', inner, 'k%d' % bi, pad=(KPI_BAND_VPAD, rp, KPI_BAND_VPAD, lp), gap=0, bg=BAND_BG, justify='center', radius=12)
        else:
            band = stack('row', kc, 'k%d' % bi, pad=(KPI_BAND_VPAD, rp, KPI_BAND_VPAD, lp), gap=gap, bg=BAND_BG, justify='center', radius=12)
        bands.append(band)
    # ---------------- content rows: five layouts, equal heights, card = content + 50
    rows_all = spec.get('rows') or []
    hero_h, hero_base = hero_target(rows_all, L_) if any(r_.get('layout') == 'hero' for r_ in rows_all) else (None, None)
    for ri, row in enumerate(spec.get('rows') or []):
        lay = row.get('layout')
        if lay not in L_:
            raise ValueError('row %d: "layout" must be one of %s (got %r) - widths come from the grid, never from weights'
                             % (ri + 1, ', '.join(LAYOUT_NAMES), lay))
        ps = row.get('panels') or []
        widths = L_[lay]
        if len(ps) != len(widths):
            raise ValueError('row %d: layout %s takes %d card(s), the row has %d' % (ri + 1, lay, len(widths), len(ps)))
        titled = [bool(p.get('title')) for p in ps]
        if any(titled) and not all(titled):
            raise ValueError('row %d: give every card of the row a title, or none - otherwise the cards differ in height' % (ri + 1))
        if lay in J_ONLY: _j_row_check(rows_all, ri, lay)   # Round J (opt-in): hero first and once
        h, given_, hp = row_heights(row, lay, hero_h)
        if given_ is not None:
            notes.append('row %d: height raised %d -> %d so every card\'s content fits' % (ri + 1, given_, h))
        if lay == 'hero' and hero_base and h > HERO_MAX * hero_base + 0.5:   # Round J (F14)
            notes.append('row %d: the hero row is %d px high, %.2fx the other rows (%d) - a hero is at most %.2fx (F14: even rhythm); '
                         'give it less content or a smaller "height"' % (ri + 1, h, h / float(hero_base), hero_base, HERO_MAX))
        row_info.append((lay, widths, h))
        cards = []
        for pi, (p, w) in enumerate(zip(ps, widths)):
            h = hp[pi]   # Round J: a split row's stacked cards share the row height; every other card has the row's
            cw = w - 2 * CARD_PAD
            inner = []
            if p.get('checkbox') and not p.get('title'):
                raise ValueError('row %d card %d: a CheckBox sits in the card header - give the card a title' % (ri + 1, pi + 1))
            if p.get('buttons') and not p.get('title'):   # Round D (D1, opt-in): panel buttons
                raise ValueError('row %d card %d: buttons sit in the card header - give the card a title' % (ri + 1, pi + 1))
            if p.get('title'):
                tg = p.get('tag')
                tag_w = 0
                if tg:
                    ttx = _tx(tg, texts) if not isinstance(p.get('tag_text'), str) else p['tag_text']
                    tag_w = min(cw // 2, max(80, text_px(ttx, 'tag', fonts.get(_nm(tg, pi, ''))) + 4 if ttx else 100))
                cb = p.get('checkbox'); cb_w = 0
                if cb:
                    ctx = _tx(cb, texts) or (p.get('checkbox_text') if isinstance(p.get('checkbox_text'), str) else None)
                    cb_w = int(p.get('checkbox_width') or (int(text_len(ctx) * 7) + 30 if ctx else 140))
                pb_ = []   # Round D (D1, opt-in): the panel's buttons, right of the title, sized like the banner's
                for k_, b_ in enumerate(p.get('buttons') or []):
                    if isinstance(b_, (list, tuple)) and len(b_) == 3: pb_.append((b_[0], int(b_[1]), int(b_[2]))); continue
                    btx_ = _tx(b_, texts)
                    pb_.append((_nm(b_, k_, 'mockPBtn%d_%d_' % (ri, pi)), text_px(btx_, 'button') if btx_ else 140, BTN_H))
                pbw_ = (sum(x[1] for x in pb_) + 8 * (len(pb_) - 1) + 8) if pb_ else 0
                tw = cw - ((tag_w + 8) if tg else 0) - ((cb_w + 8) if cb else 0) - pbw_
                tn = _nm(p['title'], pi, 'mockTitle%d_' % ri)
                ttx = p.get('title_text') if isinstance(p.get('title_text'), str) else _tx(p['title'], texts)
                gw_ = 0
                if p.get('guide') or p.get('arrow'):   # Round J (opt-in): the guide text right of the title; a step arrow last
                    gw_, tw = _guide_room(p, ri, pi, tw, ttx, tn, texts, fonts, notes)
                if ttx and text_px(ttx, 'title', fonts.get(tn)) > tw:
                    notes.append('row %d card %d: title "%s" needs ~%d px, the header gives %d - shorten it' % (ri + 1, pi + 1, text_show(ttx), text_px(ttx, 'title', fonts.get(tn)), tw))
                hdr = [comp_cell('Label', tn, tw, HEAD_H)]; sizes[('Label', None, tn)] = (tw, HEAD_H)
                if p.get('guide'):
                    gn_ = _nm(p['guide'], pi, 'mockGuide%d_' % ri)
                    hdr.append(comp_cell('Label', gn_, gw_, GUIDE_H)); sizes[('Label', None, gn_)] = (gw_, GUIDE_H)
                if cb:
                    bn_ = _nm(cb, pi, 'mockCheck%d_' % ri)
                    hdr.append(comp_cell('CheckBox', bn_, cb_w, HEAD_H)); sizes[('CheckBox', None, bn_)] = (cb_w, HEAD_H)
                if tg:
                    gn = _nm(tg, pi, 'mockTag%d_' % ri)
                    hdr.append(comp_cell('Label', gn, tag_w, HEAD_H)); sizes[('Label', None, gn)] = (tag_w, HEAD_H)
                if pb_:
                    bc_ = []
                    for bn_, bw_, bh_ in pb_:
                        bc_.append(comp_cell('Button', bn_, bw_, bh_)); sizes[('Button', None, bn_)] = (bw_, bh_)
                    hdr.append(stack('row', bc_, 'r%dc%db' % (ri, pi), pad=0, gap=8, justify='flex-end', align='center'))
                if p.get('arrow'):
                    an_ = _nm(p['arrow'], pi, 'mockArrow%d_' % ri)
                    hdr.append(comp_cell('Label', an_, ARROW_W, HEAD_H)); sizes[('Label', None, an_)] = (ARROW_W, HEAD_H)
                inner.append(stack('row', hdr, 'r%dc%dh' % (ri, pi), pad=0, gap=8, justify='space-between', align='flex-end'))
            kind = p.get('kind', 'frame')
            ch_ = h
            if p.get('hint'):   # finalise (opt-in): one muted line under the header ("Type in the light-blue cells ...")
                hn_ = _nm(p['hint'], pi, 'mockHint%d_' % ri)
                inner.append(comp_cell('Label', hn_, cw, HINT_H)); sizes[('Label', None, hn_)] = (cw, HINT_H)
                htx_ = _tx(p['hint'], texts)
                if htx_ and text_px(htx_, 'hint', fonts.get(hn_)) > cw:
                    notes.append('row %d card %d: the hint needs ~%d px, the card gives %d - shorten it' % (ri + 1, pi + 1, text_px(htx_, 'hint', fonts.get(hn_)), cw))
                h = h - HINT_H - CARD_VGAP
            if p.get('chips'):   # Round G+J (opt-in): the heat table's legend - a caption and 5 coloured chips, one row
                cc_ = []
                for k_, c_ in enumerate(p['chips']):
                    cn_ = _nm(c_, k_, 'mockChip%d_%d_' % (ri, pi))
                    cw_ = int(c_.get('width')) if isinstance(c_, dict) and c_.get('width') else 100
                    cc_.append(comp_cell('Label', cn_, cw_, CHIP_H)); sizes[('Label', None, cn_)] = (cw_, CHIP_H)
                inner.append(stack('row', cc_, 'r%dc%dl' % (ri, pi), pad=0, gap=CHIP_GAP, align='center'))
                h = h - CHIP_H - CARD_VGAP
            if kind == 'kpi-stack':
                ks = p.get('kpis') or []
                if not ks: raise ValueError('row %d card %d: a kpi-stack needs its "kpis"' % (ri + 1, pi + 1))
                n = max(1, len(ks))
                each = (h - STACK_GAP * (n - 1)) // n
                col = []
                for i, k in enumerate(ks):
                    kh = each + ((h - STACK_GAP * (n - 1)) - each * n if i == n - 1 else 0) - STACK_JEDOX_EXTRA
                    nm = _nm(k, i, 'mockStack%d_' % ri)
                    col.append(comp_cell('kpi', nm, cw, kh)); sizes[('kpi', None, nm)] = (cw, kh); kpi_pad[nm] = STACK_PAD
                inner.append(stack('column', col, 'r%dc%ds' % (ri, pi), pad=0, gap=STACK_GAP))
            else:
                nm = p['name'] if isinstance(p.get('name'), str) else 'mockPanel%d_%d' % (ri, pi)
                pg_ = p.get('pager') if kind == 'frame' else None   # Round G+J (opt-in): the pager row under a paged table
                fh_ = h - PAGER_H - CARD_VGAP if pg_ else h
                inner.append(comp_cell(kind, nm, cw, fh_, p.get('sheet') or 'Mock', freeze=p.get('freeze') if kind == 'frame' else None))
                sizes[(kind, p.get('sheet'), nm)] = (cw, fh_)
                if pg_: inner.append(pager_row(pg_, cw, ri, pi, sizes, texts, notes))
            cards.append(stack('column', inner, 'r%dc%d' % (ri, pi), pad=CARD_PAD, gap=CARD_VGAP, bg=PANEL_BG, radius=12))
            h = ch_
        if lay in SPLIT_STACKED:   # Round J: the two stacked cards in one transparent column, 12 px apart
            a_, b_ = SPLIT_STACKED[lay]
            col_ = stack('column', [cards[a_], cards[b_]], 'r%dsp' % ri, pad=0, gap=GRID_GAP)
            cards = [cards[0], col_] if a_ == 1 else [col_, cards[2]]
        if row.get('heading'):   # finalise (opt-in): a section heading (+ a live subtitle) above the cards, inside the band
            inw_ = sum(widths) + GRID_GAP * (len(widths) - 1) if lay not in SPLIT_STACKED else W - 2 * GRID_SIDE
            hn_ = _nm(row['heading'], ri, 'mockHeading%d_' % ri); htx_ = _tx(row['heading'], texts)
            hw_ = min(inw_, text_px(htx_, 'heading', fonts.get(hn_)) + 8 if htx_ else 240)
            hrow_ = [comp_cell('Label', hn_, hw_, SUB_H)]; sizes[('Label', None, hn_)] = (hw_, SUB_H)
            if row.get('subtitle'):
                sn_ = _nm(row['subtitle'], ri, 'mockSub%d_' % ri); sw_ = inw_ - hw_ - 12
                if sw_ < 120: notes.append('row %d: the heading leaves %d px for its subtitle - shorten the heading' % (ri + 1, max(0, sw_)))
                sw_ = max(sw_, 60)
                hrow_.append(comp_cell('Label', sn_, sw_, SUB_H)); sizes[('Label', None, sn_)] = (sw_, SUB_H)
            col_ = stack('column', [stack('row', hrow_, 'c%dh' % ri, pad=0, gap=12, align='flex-end'),
                                    stack('row', cards, 'c%dr' % ri, pad=0, gap=GRID_GAP)], 'c%dk' % ri, pad=0, gap=8)
            bands.append(stack('row', [col_], 'c%d' % ri, pad=(BAND_VPAD, GRID_SIDE, BAND_VPAD, GRID_SIDE), gap=0, bg=BAND_BG,
                               justify='center', radius=12))
        else:
            bands.append(stack('row', cards, 'c%d' % ri, pad=(BAND_VPAD, GRID_SIDE, BAND_VPAD, GRID_SIDE), gap=GRID_GAP, bg=BAND_BG,
                               justify='center', radius=12))
    # ---------------- white wrapper rows: they draw the 24 px between bands (Jedox draws no root gap)
    vis_rows = {len(bands) - len(spec.get('rows') or []) + ri: row['visible'] for ri, row in enumerate(spec.get('rows') or [])
                if isinstance(row.get('visible'), str) and row['visible'].strip()}   # 3.0.0 (E3): band index -> formula
    visible = dict(fvis)
    for i, b in enumerate(bands):
        top = WRAP_FIRST[0] if i == 0 else WRAP_MID[0]
        bot = WRAP_LAST[1] if i == len(bands) - 1 else WRAP_MID[1]
        cells.append(stack('row', [b], 'w%d' % i, pad=(top, 0, bot, 0), gap=0, bg='#FFFFFF', justify='center'))
        if i in vis_rows:   # 3.0.0 (field note #6): written as =IFERROR(...,TRUE) - an error shows the row, never hides it
            visible[cells[-1]['uid']] = vis_guard(vis_rows[i])
    for b in bands:
        bw = measure(b)[0]
        if bw != W: notes.append('band %s is %d px wide, the row is %d - report this as a builder defect' % (b['id'], bw, W))
    base = {'type': 'root', 'hgap': 0, 'vgap': 0, 'padding': '0px 0px 0px 0px', 'align': 'center', 'backdropColor': '#FFFFFF',
            'bgcolor': '#FFFFFF', 'wrap': True, 'id': '', 'maxWidth': W + 105}
    if root: base.update({k: v for k, v in root.items() if k not in ('cells', 'hgap', 'vgap', 'maxWidth', 'align', 'padding')})
    base['cells'] = cells
    _ids(base)
    return base, sizes, {'width': W, 'notes': notes, 'kpi_pad': kpi_pad, 'rows': row_info, 'visible': visible}


PAGER_H, PAGER_BTN, PAGER_GAP, PAGER_LABEL_W = 40, (84, 32), 10, 420   # Round G+J: Salary Review's pager row (r4ic0ir1ir2)


def pager_row(items, cw, ri, pi, sizes, texts, notes):
    """the pager under a paged table (Salary Review / Workforce Plan): its Buttons 84 x 32 and the page label (up to 420 px)
    in one centred row, 10 px apart, padding 6 / 2 - the row is PAGER_H high."""
    bw, bh = PAGER_BTN
    nb = sum(1 for it in items if it.get('kind') == 'Button'); nl = len(items) - nb
    lw = min(PAGER_LABEL_W, max(120, cw - nb * bw - PAGER_GAP * (len(items) - 1))) if nl else 0
    if nb * bw + nl * lw + PAGER_GAP * (len(items) - 1) > cw:
        notes.append('row %d card %d: the pager needs %d px, the card gives %d - use a wider card' % (ri + 1, pi + 1, nb * bw + nl * lw + PAGER_GAP * (len(items) - 1), cw))
    cells = []
    for it in items:
        nm = _nm(it, len(cells), 'mockPg%d_%d_' % (ri, pi))
        k = 'Label' if it.get('kind') == 'Label' else 'Button'
        w, hh = (lw, bh) if k == 'Label' else (bw, bh)
        cells.append(comp_cell(k, nm, w, hh)); sizes[(k, None, nm)] = (w, hh)
        if k == 'Label':
            tx = _tx(it, texts)
            if tx and text_px(tx, 'hint') > w: notes.append('row %d card %d: the page label needs ~%d px, it has %d' % (ri + 1, pi + 1, text_px(tx, 'hint'), w))
    return stack('row', cells, 'r%dc%dpg' % (ri, pi), pad=(6, 0, 2, 0), gap=PAGER_GAP, justify='center', align='center')


def _ids(root):
    """positional ids as Jedox writes them on save (r0, r0ic0, r0ic0ir1 ...); Jedox renumbers on save anyway."""
    def walk(n, nid):
        n['id'] = nid
        for j, c in enumerate(n.get('cells') or []):
            if c.get('type') != 'cell':
                walk(c, nid + ('ic' if n['type'] == 'row' else 'ir') + str(j))
    for i, n in enumerate(root.get('cells') or []):
        walk(n, 'r%d' % i)


def _top_call(body, fn):
    """the argument texts of body when body is exactly one call fn(...) at the top level, else None. String literals
    ("..." with "" inside) and nested brackets are skipped; a comma or semicolon splits the arguments."""
    m = re.match(r'\s*%s\s*\(' % fn, body, re.I)
    if not m: return None
    depth, args, cur, i, s = 1, [], '', m.end(), body
    while i < len(s):
        ch = s[i]
        if ch in '"\'':   # a string literal, or a quoted sheet name ('a,b'!A1) - "" / '' inside
            j = i + 1
            while j < len(s):
                if s[j] == ch and s[j + 1:j + 2] == ch: j += 2; continue
                if s[j] == ch: break
                j += 1
            cur += s[i:j + 1]; i = j + 1; continue
        if ch in '([{': depth += 1
        elif ch in ')]}':
            depth -= 1
            if depth == 0:
                return args + [cur] if not s[i + 1:].strip() else None
        elif ch in ',;' and depth == 1: args.append(cur); cur = ''; i += 1; continue
        cur += ch; i += 1
    return None


def vis_guarded(f):
    """True when a visibility formula is one top-level IFERROR(x, fallback) - it can never return an error."""
    a = _top_call(str(f or '').strip().lstrip('='), 'IFERROR')
    return a is not None and len(a) == 2 and all(x.strip() for x in a)


def vis_guard(f):
    """3.0.0 (field note #6): the formula the compiler writes for a canvas visibility rule - =IFERROR(<formula>,TRUE), so an
    error (a never-set @variable is #VALUE!) shows the row instead of hiding it. Idempotent: a formula that already is
    one top-level IFERROR(...) is kept as written."""
    f_ = str(f).strip()
    body = f_[1:] if f_.startswith('=') else f_
    return '=' + body if vis_guarded(body) else '=IFERROR(%s,TRUE)' % body


def vis_unguard(f):
    """inverse of vis_guard for the compiler's own wrapper: =IFERROR(x,TRUE) -> =x (--from-file reads the row's formula
    as it was given); any other formula comes back as written."""
    body = str(f or '').strip().lstrip('=')
    a = _top_call(body, 'IFERROR')
    if a is None or len(a) != 2 or a[1] != 'TRUE' or not a[0].strip() or not body.startswith('IFERROR('): return f   # only the
    return '=' + a[0]   # compiler's exact form =IFERROR(x,TRUE): anything else was written so and is kept


def canvas_visibility(sh):
    """3.0.0 (E3): {stack uid: formula} - the canvas conf's visibility_<uid> properties (show a row while TRUE)."""
    for _, p in sh.elements:
        if p.get('type') == 'conf' and p.get('kind') == 'canvas':
            return {k[len('visibility_'):]: v for k, v in p.items() if k.startswith('visibility_')}
    return {}


def _iter_stacks(n, path=()):
    if isinstance(n, dict):
        if n.get('type') in ('row', 'column'): yield n, path
        for c in n.get('cells') or []: yield from _iter_stacks(c, path + (n,))


def button_style(style):
    """'nav' / 'act' / 'sec' of a canvas panel button's saved style (wss_panels.BTN_STYLE), told by its shape so a customer
    theme's colours do not hide it (Round E review): white with a border = 'sec'; one colour for normal / hover / press =
    'act' (navy filled); a darker hover = 'nav' (pink navigation). None for any other look (a skeleton's own button)."""
    try: s_ = json.loads(style or '{}')
    except (ValueError, TypeError): return None
    bg = s_.get('bgColor') if isinstance(s_, dict) else None
    if not isinstance(bg, dict) or not bg.get('normal'): return None
    n_, h_, p_ = (str(bg.get(k) or '').upper() for k in ('normal', 'hover', 'press'))
    if n_ == '#FFFFFF': return 'sec' if s_.get('borderColor') else None
    if h_ and p_ and n_ == h_ == p_: return 'act'
    if h_ and p_ and len({n_, h_, p_}) == 3: return 'nav'
    return None


def canvas_texts(sh):
    """what each Label / Button / KPI on a canvas sheet shows (+ a Label's font, a KPI's comparison caption) - the texts
    build() sizes titles, crumbs, tags and buttons from (wss_edit --layout and --from-file read them the same way)."""
    texts = {}
    for _, q in sh.elements:
        nm_ = el_name(q)
        try: dq = json.loads(q.get('data') or '{}')
        except ValueError: dq = {}
        k_ = el_kind(q)
        if k_ == 'Label':
            texts[nm_] = dq.get('text') or q.get('text')
            try:
                f_ = (json.loads(q.get('style') or '{}').get('font') or {})
                texts[nm_ + '#font'] = (float(f_.get('size') or 12), int(f_.get('weight') or 400) >= 600)
            except (ValueError, TypeError, AttributeError): pass
        elif k_ == 'Button':
            texts[nm_] = dq.get('label') or q.get('label')
            st_ = button_style(q.get('style'))   # Round E (E7): the panel button's look, so --from-file keeps it
            if st_: texts[nm_ + '#style'] = st_
        elif k_ == 'kpi': texts[nm_] = q.get('title'); texts[nm_ + '#caption'] = q.get('com1_lbl') or dq.get('com1_lbl')
    return texts


def report(book):
    out = []
    for sn, sh in book['sheets'].items():
        g = sh.canvas()
        if not g: continue
        out.append('CANVAS %s maxWidth %s' % (sn, g.get('maxWidth')))
        def walk(n, d):
            w, h = measure(n)
            if n.get('type') == 'cell': out.append('%s%s %s %s %dx%d' % ('  ' * d, n.get('kind'), n.get('name'), n.get('sheet') or '', w, h))
            else:
                out.append('%s%s %s %dx%d' % ('  ' * d, n.get('type'), n.get('id'), w, h))
                for c in n.get('cells') or []: walk(c, d + 1)
        for c in g.get('cells') or []: walk(c, 1)
    e, w = geometry_checks(book)
    out += ['ERROR ' + x for x in e] + ['WARN  ' + x for x in w]
    return '\n'.join(out)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); sys.exit(0)
    if a[0] == '--example': print(SPEC_HELP); print(json.dumps(EXAMPLE, indent=1)); sys.exit(0)
    if a[0] == '--from-file':   # 3.0.0 (D31b): --from-file FILE.wss [--sheet SHEET] [--out SPEC.json]
        if len(a) < 2: sys.exit('usage: wss_layout.py --from-file FILE.wss [--sheet SHEET] [--out SPEC.json]')
        opt = {a[j]: a[j + 1] for j in range(2, len(a) - 1, 2) if a[j] in ('--sheet', '--out')}
        import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import wss_layout_read as LR
        bk = load_book(a[1])
        try: sp, sn, proof, notes_ = LR.from_file(bk, opt.get('--sheet'))
        except LR.NoCanvas as e: print('REFUSED --from-file: %s' % e); sys.exit(2)
        except LR.NotOnGrid as e:
            print('REFUSED --from-file: %s - this canvas was not built on the grid (or was changed by hand); edit it in '
                  'Designer or rebuild it from a spec' % e); sys.exit(2)
        finally: bk['z'].close()
        js = json.dumps(sp, indent=1, ensure_ascii=False)
        if opt.get('--out'): open(opt['--out'], 'w', encoding='utf8').write(js + '\n')
        else: print(js)
        print('from-file: canvas %s -> layout spec%s; rebuilt from it: %s (%s)' % (
            sn, (' ' + opt['--out']) if opt.get('--out') else '', proof,
            'the same grid' if proof == 'identical' else 'the same sizes, padding and colours; keys Jedox added on save differ'),
            file=sys.stderr if not opt.get('--out') else sys.stdout)
        for n_ in notes_: print('NOTE from-file: ' + n_, file=sys.stderr if not opt.get('--out') else sys.stdout)
        sys.exit(0)
    print(report(load_book(a[0])))
