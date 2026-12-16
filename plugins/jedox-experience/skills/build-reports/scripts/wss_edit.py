#!/usr/bin/env python3
"""Edit a cloned Jedox .wss safely and write a NEW file (the input is never modified).
Entries are re-zipped in their original order; new sheets are appended at the end.

  python3 -I wss_edit.py IN.wss OUT.wss [operations ...] [--force]

Layout (use this, not a hand-written grid):
  --layout SHEET SPEC.json     build the canvas of SHEET on the grid from a short spec (header, filters, KPI rows,
                               rows with a "layout": 1-up | 2-up | wide+narrow | narrow+wide | 3-up - never weights or
                               widths; row width 1144, or "width": 1288) and write every size ONCE to all places: canvas cell,
                               element `size` (Label / ComboBox / KPI / frame / widget), the dchart inside each
                               frame, and for a "kind":"dchart" panel the chart's ANCHOR on its sheet (normal-width
                               columns, the last column / row sized so the anchor IS the chart, pos_offsets 0 - Jedox
                               draws the chart from the anchor).
                               Bands sit in white wrapper rows (24 px between them), KPI rows are balanced, buttons
                               and titles are sized from their text; every text that will not fit is printed as a NOTE.
                               Example spec: python3 -I wss_layout.py --example. Runs after all other operations.
  --canvas-grid SHEET FILE.json  replace the canvas tree as given (expert use; wss_validate.py still checks its geometry).
  --col-width SHEET COLS PX    set column widths in px, e.g. --col-width Tabelle1 L:W 64 (fits a table into its frame).
Components:
  --copy-element SRC.wss NAME NEW SHEET  copy one component (ComboBox, KPI, Label, Button, dchart, frame, img, dval)
                               from a skeleton, renamed NEW, into SHEET; then re-bind it (--replace / --set-cells).
  --drop-element SHEET NAME    remove a component the design does not use. REFUSED for a ComboBox whose @variable is
                               still read anywhere in the file (the report would silently inherit the session value);
                               keep it on the canvas, or remove the reads first. --force overrides.
  --add-widget SHEET NAME HTML RANGE   add a NEW HTML widget with original HTML, ALONE on its own sheet: SHEET must not
                               be the canvas sheet and must not hold another widget; a SHEET that does not exist is
                               created (hidden). Put its feed on the same sheet, e.g. '=$A$25:$B$90' (skeleton pattern:
                               widget at B2, feed from row 25). Place it on the canvas with --layout (kind "widget").
  --add-sheet NAME             append a new empty hidden sheet (feed tabs, widget sheets).
Sheets (1.1 - import-safe):
  --drop-sheet NAME            remove a whole sheet (repeatable). The remaining sheet parts are RENUMBERED 1..n in tab order and
                               the hidden-sheet list is synced: a gap in the numbering made Jedox refuse the file
                               ("Backend is unable to load selected workbook"). Never delete sheet parts by hand.
  --rename-sheet OLD NEW       rename a sheet everywhere (formulas, names, canvas cells, hidden-sheet list). No "&" in names.
Filters, KPI cards, texts (1.1 - one call per component):
  --month-filter SHEET NAME VAR DEFAULT     display reports: year roots rngPrevYear/rngActualYear/rngPlanningYear (Parameter)
                               with their tree below - Year > Quarter > Month (models from build-model) or Year > Month (older models) -
                               no All Months; the regex drops YTD/YTG/QTD/QTG, fiscal FY…, ~ and -00, never the quarters.
                               DEFAULT = the current year (owner rule); a quarter / month only when the user asks.
  --month-levels LEVELS        a setting for --month-filter / --month-filter-years / --combo-default: year-quarter-month,
                               year-month, or a JSON file (live schema {"Month": [...]}, report plan.json, model plan.json)
                               the levels are read from. The ComboBox's selpath runs year > quarter > month by it.
  --year-filter SHEET NAME VAR LIST DEFAULT planning templates: years of a Parameter list (e.g. rngYearList) only.
  --version-filter SHEET NAME VAR "Budget,Actual,..." DEFAULT   picklist in this order (Budget first).
  --tree-filter SHEET NAME VAR DIM ROOT     hierarchy picker from its top element, Name alias shown, ~/Unassigned removed.
  --kpi SHEET NAME SPEC.json   bind a KPI card: title, cube, dims, primary/comparison coordinates, label, cost, format
                               (wss_ops.kpi). The label must not start with "vs" - the card prints "vs <value> <label>".
  --set-text SHEET NAME KEY VALUE  text/title/label: a value starting with "=" is stored as a formula (KEY?=f:l), else as text.
                               For a Label it also replaces data.text, which Jedox shows instead of the text key (copied titles).
  --chart SHEET NAME SPEC.json bind a dchart in one call: data range (dsrc + props Source), series colours or one colour per bar
                               ("color_by_point"), legend, axis unit, labels (wss_ops.chart). Never edit props/diff_hc_conf by hand.
  --month-filter-years SHEET NAME VAR DEFAULT ROOTS   --month-filter with the year roots the user asked for, e.g.
                               "rngActualYear,rngPlanningYear" for two years (Parameter names, never literals).
  --fit-frame SHEET FRAME HEADER TEMPLATE_ROW ROWS   frame around a DynaRange table: covers HEADER + template row + one spare
                               row (the DynaRange inserts inside it), offsets 0, size = header + ROWS rows. A template of
                               several rows (a two-row template, stacked DynaRanges): TEMPLATE_ROW "43:45", ROWS = the sheet
                               rows shown when expanded. Then use "height":"frame" for that panel in the layout spec.
  --clean-orphans              remove dropdown attributes and "Managed by form element" names whose element is gone.
  (--wrap-reads was REMOVED 2026-11-23: every cube read stays the bare Jedox formula PALO.DATAC(...) - N() / &"" hides
                               the cell from Jedox: no data insights, drill-through, drill by or write-back. A read-only
                               cell is protected by its LOCKED cell style - Jedox takes typing only in unlocked cells.)
  --define-name NAME REF       workbook name, e.g. rngPrevYear 'Parameter!$I$21' (Year Calculation block for --month-filter).
Cleaning (never removes machinery):
  --clear-range SHEET RANGE    delete the cells in RANGE (values, formulas AND their styles) and their cell attributes
                               (dropdowns, palo_pe). Cells that are machinery are KEPT and listed: a used defined name
                               (rngTargetList, rngDB ...), a dropdown source, a widget feed. Use it for stray bands and
                               leftover skeleton content - never blank a whole Parameter sheet.
Dropdowns (data validation) - fix them, never remove them:
  --dval-list NAME DIM "E1,E2,..."   re-bind dropdown NAME (as listed by wss_inspect.py) to live elements of DIM: rewrites
                               the PALO.SUBSET dimension and PALO.PICKLIST in its source AND in every cell that uses it.
  --dval-source NAME FORMULA   point a list dropdown at another source, e.g. =rngTargetList (also in every cell).
  --picklist DIM "E1,E2,..."   every PALO.PICKLIST on dimension DIM (ComboBoxes, dropdowns, cell formulas, their saved
                               subsets) lists these live elements instead of the skeleton's (e.g. Version "Actual,Budget").
  --combo-default NAME VALUE   the element ComboBox NAME opens on (a live element, e.g. "All Locations").
Variables:
  --rename-var OLD NEW         rename an @variable everywhere (formulas, ComboBox targets, setval actions, macros).
                               One name = one meaning across all reports: a ComboBox that writes years is varYear,
                               never varMonth (Jedox @variables are shared by every report open in the session).
Text operations (every XML part, in the order given):
  --replace OLD NEW            literal text; the XML-escaped form (&amp; &quot; ...) is replaced too.
  --recolor OLDHEX NEWHEX      colour in every .wss notation: #RRGGBB, 0xRRGGBB, FFRRGGBB (styles.xml incl. dxf).
  --font OLD NEW               font family (canvas JSON, chart props, styles.xml).
  --drop-name NAME             delete a <definedName>.
  --drop-macro-line REGEX      delete matching lines from PHP macro modules.
Widget content:
  --widget-html NAME FILE      replace the widget's HTML with FILE.
  --widget-feed NAME RANGE     set the widget's source range.
  --widget-target NAME CELL    (3.0.0) the cell the widget's __set(value) writes into: a cell on the widget's OWN sheet
                               (D50 / $D$50), outside its feed, holding no formula ("" clears it). Only a cell (data.trange,
                               the proven Price & Volume Planner pattern) - a named range or variable target is refused. A
                               write to the cube from that cell follows the guarded pattern (POV stamp, writable flag,
                               PALO.SETDATAIF, disarm: references/widget-data-flow.md) and needs the user's approval.
Rows (3.0.0):
  --insert-rows SHEET ROW N    insert N empty rows before ROW of SHEET, as Jedox Designer does: everything below moves
                               down and every reference follows - formulas on every sheet, defined names, merged cells,
                               conditional formats, validations, component anchors / sources / targets (lctn, dsrc,
                               trgt, a widget's target cell), DynaRange areas, dropdown cell lists, per-cell attributes.
                               Runs BEFORE every other operation of the call (they see the new row numbers). REFUSED inside
                               a DynaRange area (insert above or below it) and for shared formulas. A frame that grows keeps
                               its px size: --fit-frame, then --layout. PHP macros are not rewritten (NOTE).
Cells:
  --set-cell SHEET REF CONTENT '=' starts a formula; anything else becomes a text formula (="...").
  --set-cells SHEET FILE.tsv   bulk: one "REF<TAB>CONTENT" line per cell.

Every operation prints its hit count. Zero means the anchor was not found: re-check it with wss_inspect.py.
Exit code 2 when an operation hit nothing, 3 when an operation was refused (nothing is written then).
A command-line run, or any run with --layout, finishes the file: a workbook open action that is only an empty setval
(Report_Base.wss ships one for the compiler to fill) is dropped - Jedox hangs on "Loading..." with it (2026-11-30).
Run wss_validate.py on OUT.wss afterwards.
"""
import json, os, re, shutil, sys, tempfile, zipfile
from xml.sax.saxutils import escape, unescape
from xml.etree import ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wss_layout as L  # noqa: E402

M = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
ARITY = {'--replace': 2, '--recolor': 2, '--font': 2, '--drop-name': 1, '--drop-macro-line': 1,
         '--widget-html': 2, '--widget-feed': 2, '--widget-target': 2, '--insert-rows': 3, '--set-cell': 3, '--set-cells': 2,
         '--canvas-grid': 2, '--copy-element': 4, '--drop-element': 2, '--add-widget': 4,
         '--layout': 2, '--col-width': 3, '--clear-range': 2, '--add-sheet': 1, '--rename-var': 2,
         '--dval-list': 3, '--dval-source': 2, '--picklist': 2, '--combo-default': 2,
         '--drop-sheet': 1, '--rename-sheet': 2, '--month-filter': 4, '--year-filter': 5, '--version-filter': 5, '--tree-filter': 5,
         '--kpi': 3, '--set-text': 4, '--chart': 3, '--month-filter-years': 5, '--fit-frame': 5, '--clean-orphans': 0, '--define-name': 2,
         '--month-levels': 1}
MONTH_LEVELS = [None]   # --month-levels: the Month dimension's levels (wss_ops.month_levels), a setting, not an operation
NAME_KEYS = ('formel_name', 'kpi_name', 'dchart_name', 'widget_name', 'frame_name', 'img_name', 'name', 'id')   # 1.1: 'id' = DynaRange
QE = {'"': '&quot;'}
UQ = {'&quot;': '"', '&apos;': "'"}
EL_RE = re.compile(r'<worksheet_element>.*?</worksheet_element>', re.S)


def el_name(el):
    for k in NAME_KEYS:
        m = re.search(r'key="%s"><vt_value><vt_string>([^<]*)</vt_string>' % k, el)
        if m: return k, unescape(m.group(1), UQ)
    return None, None


def grab_element(src_wss, name):
    z = zipfile.ZipFile(src_wss)
    for n in z.namelist():
        if 'embeddedObjectsheet' not in n: continue
        for m in EL_RE.finditer(z.read(n).decode('utf8')):
            if el_name(m.group(0))[1] == name: return m.group(0)
    sys.exit('element %s not found in %s' % (name, src_wss))


def strip_copied_button(el):
    """3.0.0 (field notes, 2026-11-30): a Button copied from another report keeps that report's click actions,
    macros and label formula - in the new report they point at the old target or read names it does not have. A copied
    Button starts clean: events {}, macros {}, no label formula, data.label empty. The caller sets the new label
    (wss_ops.set_text) and the new action (events). Other components are returned unchanged."""
    if not re.search(r'key="formel_type[^"]*"><vt_value><vt_string>Button</vt_string>', el): return el
    for k in ('events', 'macros'):
        el = re.sub(r'(<wse_property key="%s(?:\?[^"]*)?"><vt_value><vt_string>).*?(</vt_string>)' % k,
                    lambda m: m.group(1) + '{}' + m.group(2), el, count=1, flags=re.S)
    el = re.sub(r'<wse_property key="label(?:\?[^"]*)?"><vt_value>.*?</vt_value></wse_property>', '', el, flags=re.S)
    dm = re.search(r'(<wse_property key="data"><vt_value><vt_string>)(.*?)(</vt_string>)', el, re.S)
    if dm:
        try:
            d = json.loads(unescape(dm.group(2), UQ))
            if isinstance(d, dict):
                d['label'] = ''
                el = el[:dm.start(2)] + escape(json.dumps(d, separators=(',', ':'), ensure_ascii=False)) + el[dm.end(2):]
        except ValueError:
            pass
    return el


def parse(argv):
    ops, i, force = [], 0, False
    while i < len(argv):
        k = argv[i]
        if k == '--force': force = True; i += 1; continue
        if k == '--wrap-reads':   # removed (user + Rohan Kapil, 2026-11-23)
            sys.exit('--wrap-reads was removed (2026-11-23): every cube read stays the bare Jedox formula PALO.DATAC(...) - N() / &"" '
                     'hides the cell from Jedox (no data insights, drill-through, drill by or write-back). A read-only cell is '
                     'protected by its LOCKED cell style: Jedox takes typing only in unlocked cells (User Mode)')
        if k not in ARITY: sys.exit('unknown operation %s' % k)
        args = argv[i + 1:i + 1 + ARITY[k]]
        if len(args) < ARITY[k]: sys.exit('%s needs %d argument(s)' % (k, ARITY[k]))
        ops.append((k, args)); i += 1 + ARITY[k]
    return ops, force


def opkey(k, a): return ('%s %s' % (k, ' '.join(a)))[:70]


# ------------------------------------------------------------------ text operations
def text_op(op, a, x):
    n = 0
    if op == '--replace':
        for o, nw in {(a[0], a[1]), (escape(a[0], QE), escape(a[1], QE))}:
            n += x.count(o); x = x.replace(o, nw)
    elif op == '--recolor':
        o, nw = a[0].lstrip('#').upper(), a[1].lstrip('#').upper()
        for pat, rep in ((r'#%s\b' % o, '#' + nw), (r'0x%s\b' % o, '0x' + nw), (r'\bFF%s\b' % o, 'FF' + nw)):
            x, k = re.subn(pat, rep, x, flags=re.I); n += k
    elif op == '--font':
        f = re.escape(a[0])
        for pat, rep in ((r'("family"\s*:\s*")%s' % f, r'\g<1>' + a[1]), (r'(&quot;family&quot;\s*:\s*&quot;)%s' % f, r'\g<1>' + a[1]),
                         (r'("Type"\s*:\s*")%s(")' % f, r'\g<1>' + a[1] + r'\2'), (r'(&quot;Type&quot;\s*:\s*&quot;)%s(&quot;)' % f, r'\g<1>' + a[1] + r'\2'),
                         (r'(<name val=")%s(")' % f, r'\g<1>' + a[1] + r'\2'), (r'(font-family:\s*)%s' % f, r'\g<1>' + a[1])):
            x, k = re.subn(pat, rep, x); n += k
    elif op == '--drop-name':
        x, n = re.subn(r'<definedName[^>]*\bname="%s"[^>]*>[^<]*</definedName>' % re.escape(a[0]), '', x)
    elif op == '--drop-macro-line':
        hit = [0]
        def strip(m):
            lines = m.group(2).split('\n'); kept = [l for l in lines if not re.search(a[0], unescape(l))]
            hit[0] += len(lines) - len(kept); return m.group(1) + '\n'.join(kept) + m.group(3)
        x = re.sub(r'(<wse_property key="src"><vt_value><vt_string>)(.*?)(</vt_string>)', strip, x, flags=re.S); n = hit[0]
    elif op == '--rename-var':
        o, nw = re.escape(a[0]), a[1]
        for pat, rep in ((r'@%s\b' % o, '@' + nw),
                         (r'("tvar"\s*:\s*")%s(")' % o, r'\g<1>%s\2' % nw), (r'(&quot;tvar&quot;\s*:\s*&quot;)%s(&quot;)' % o, r'\g<1>%s\2' % nw),
                         (r'("r"\s*:\s*")%s(")' % o, r'\g<1>%s\2' % nw), (r'(&quot;r&quot;\s*:\s*&quot;)%s(&quot;)' % o, r'\g<1>%s\2' % nw),
                         (r"(define_variable\(\s*(?:'|&apos;|\"|&quot;))%s((?:'|&apos;|\"|&quot;))" % o, r'\g<1>%s\2' % nw)):
            x, k = re.subn(pat, rep, x); n += k
    return x, n


TARGET_RX = re.compile(r'^\$?([A-Z]{1,3})\$?(\d+)$')


def target_ref(v):
    """a widget target cell as Jedox stores it ($D$50); "" = no target."""
    m = TARGET_RX.match(v.strip().upper()) if v.strip() else None
    return '$%s$%s' % (m.group(1), m.group(2)) if m else ''


def widget_target_refusal(book, a, force):
    """why --widget-target NAME CELL is refused (None = fine): a cell on the widget's own sheet, outside its feed, with no
    formula in it (__set would overwrite the formula; --force overrides that one)."""
    name, cell = a[0], a[1].strip()
    hit = [(sn, p) for sn, sh in book['sheets'].items() for _, p in sh.elements if p.get('type') == 'widget' and L.el_name(p) == name]
    if not hit: return None   # hit nothing: counted 0 (exit 2)
    if not cell: return None   # clears the target
    if '!' in cell or not TARGET_RX.match(cell.upper()):
        return ('"%s" is not a cell of the widget\'s own sheet - give a cell such as D50 (a named range or a variable as the target '
                'is not proven in Jedox; the Price & Volume Planner writes into a cell)' % cell)
    sn, p = hit[0]
    m_ = TARGET_RX.match(cell.upper()); c_, r_ = L.colnum(m_.group(1)), int(m_.group(2))
    fr = L.parse_range(p.get('dsrc') or '')
    if fr and (fr[0] in (None, sn)) and fr[1] <= c_ <= fr[3] and fr[2] <= r_ <= fr[4]:
        return 'cell %s lies inside the widget\'s feed %s - __set would overwrite a value the widget reads; take a cell outside it' % (cell, p.get('dsrc'))
    if book['sheets'][sn].used.get((c_, r_)) == 'f' and not force:
        return ('cell %s on %s holds a formula - __set writes the widget\'s value INTO the cell and the formula is gone; take an empty cell '
                '(parse the payload in the cells below it) or --force' % (cell, sn))
    return None


def widget_op(op, a, x):
    n = 0
    def edit(m):
        nonlocal n
        el = m.group(0)
        if not re.search(r'key="widget_name"><vt_value><vt_string>%s</vt_string>' % re.escape(escape(a[0], QE)), el): return el
        if op == '--widget-target':   # 3.0.0: data.trange only (the cell __set writes into)
            def put_t(dm):
                d = json.loads(unescape(dm.group(2), UQ)); d.update({'trange': target_ref(a[1]), 'tnamedrange': '', 'tvar': ''})
                return dm.group(1) + escape(json.dumps(d, ensure_ascii=False), QE) + dm.group(3)
            el, k = re.subn(r'(<wse_property key="data"><vt_value><vt_string>)(.*?)(</vt_string>)', put_t, el, count=1, flags=re.S)
        elif op == '--widget-html':
            html = open(a[1], encoding='utf8').read()
            def put(dm):
                d = json.loads(unescape(dm.group(2), UQ)); d['cnt'] = html
                return dm.group(1) + escape(json.dumps(d, ensure_ascii=False), QE) + dm.group(3)
            el, k = re.subn(r'(<wse_property key="data"><vt_value><vt_string>)(.*?)(</vt_string>)', put, el, count=1, flags=re.S)
        else:
            el, k = re.subn(r'(<wse_property key="dsrc[^"]*"><vt_value><vt_string>)[^<]*(</vt_string>)',
                            lambda dm: dm.group(1) + escape(a[1], QE) + dm.group(2), el, count=1)
        n += k; return el
    x = EL_RE.sub(edit, x)
    return x, n


# ------------------------------------------------------------------ dropdowns
DVAL_ATTR = re.compile(r'(<attribute name="&quot;dval&quot;" value=")(.*?)("/>)', re.S)


def _dsrc_sub(el, fn):
    return re.subn(r'(<wse_property key="dsrc[^"]*"><vt_value><vt_string>)(.*?)(</vt_string>)',
                   lambda dm: dm.group(1) + escape(fn(unescape(dm.group(2), UQ)), QE) + dm.group(3), el, count=1, flags=re.S)


def dval_list_op(a, x):
    """Re-bind dropdown a[0] to dimension a[1] and elements a[2] (worksheet element + every cell attribute)."""
    name, dim = a[0], a[1]
    elems = [e.strip() for e in a[2].split(',') if e.strip()]
    arr = '{' + ','.join('"%s"' % e.replace('"', '""') for e in elems) + '}'
    n = 0
    def fix_formula(f):
        f = re.sub(r'(PALO\.SUBSET\(\s*[^,]+,\s*)"[^"]*"', lambda m: m.group(1) + '"%s"' % dim, f, count=1)
        return re.sub(r'PALO\.PICKLIST\(\s*\{[^}]*\}', lambda m: 'PALO.PICKLIST(' + arr, f)
    def el_edit(m):
        nonlocal n
        el = m.group(0)
        if el_name(el)[1] != name or '<vt_string>dval</vt_string>' not in el: return el
        el, k = _dsrc_sub(el, fix_formula); n += k; return el
    x = EL_RE.sub(el_edit, x)
    def ca_edit(m):
        nonlocal n
        raw = unescape(m.group(2), UQ)
        if '"wselName":"%s"' % name not in raw: return m.group(0)
        try: d = json.loads(raw)
        except ValueError: return m.group(0)
        cfg = d[1] if isinstance(d, list) and len(d) > 1 else None
        if not isinstance(cfg, dict): return m.group(0)
        g = cfg.get('_gendata')
        if isinstance(g, list) and g and isinstance(g[0], list) and len(g[0]) > 2 and g[0][0] != -1:
            g[0][2] = dim
            if len(g) > 1 and isinstance(g[1], dict):
                pick = (g[1].get('subset') or {}).get('pick')
                if isinstance(pick, dict) and isinstance(pick.get('elems'), dict): pick['elems']['value'] = elems
        if isinstance(cfg.get('formula1'), str) and 'PALO.' in cfg['formula1']: cfg['formula1'] = fix_formula(cfg['formula1'])
        n += 1
        return m.group(1) + escape(json.dumps(d, ensure_ascii=False, separators=(',', ':')), QE) + m.group(3)
    x = DVAL_ATTR.sub(ca_edit, x)
    return x, n


def dval_source_op(a, x):
    name, src = a[0], a[1] if a[1].startswith('=') else '=' + a[1]
    n = 0
    def el_edit(m):
        nonlocal n
        el = m.group(0)
        if el_name(el)[1] != name or '<vt_string>dval</vt_string>' not in el: return el
        el, k = _dsrc_sub(el, lambda _: src); n += k; return el
    x = EL_RE.sub(el_edit, x)
    def ca_edit(m):
        nonlocal n
        raw = unescape(m.group(2), UQ)
        if '"wselName":"%s"' % name not in raw: return m.group(0)
        d = json.loads(raw); cfg = d[1]
        cfg['_gendata'] = [[-1, '', 'FN']]; cfg['formula1'] = src; cfg['formulaEnabled'] = True
        n += 1
        return m.group(1) + escape(json.dumps(d, ensure_ascii=False, separators=(',', ':')), QE) + m.group(3)
    x = DVAL_ATTR.sub(ca_edit, x)
    return x, n


def _pick_gendata(g, dim, elems):
    """Rewrite the saved subset of a ComboBox / dropdown (_gendata) on DIM. Returns True when changed."""
    try:
        if not (isinstance(g, list) and g and isinstance(g[0], list) and len(g[0]) > 2 and g[0][2] == dim): return False
        sub = g[1].get('subset') if len(g) > 1 and isinstance(g[1], dict) else None
    except (AttributeError, IndexError, TypeError): return False
    if not isinstance(sub, dict): return False
    hit = False
    if isinstance(sub.get('basic'), list) and sub['basic']:
        sub['basic'] = [re.sub(r'^.*(;\d+)$', lambda m: ','.join('"%s"' % e for e in elems) + m.group(1), b) for b in sub['basic']]; hit = True
    pk = sub.get('pick')
    if isinstance(pk, dict) and isinstance(pk.get('elems'), dict): pk['elems']['value'] = list(elems); hit = True
    return hit


def month_tree_selpath(dsrc, value):
    """selpath of a period default in a Month TREE ComboBox (PALO.HFILTER, no PICKLIST): the path through the year (and its
    quarter, by --month-levels) - /root/2026/2026-Q2/2026-06; a non-exclusive literal root (HFILTER("All Months",0,FALSE…))
    comes first, as Jedox stores it (/root/All Months/2026). None when the ComboBox is no Month tree or the path is unknown."""
    import wss_ops as O
    f = unescape(dsrc or '', UQ)
    if 'HFILTER' not in f or 'PICKLIST' in f: return None
    path = O.month_path(value, MONTH_LEVELS[0])
    if not path: return None
    m = re.search(r'PALO\.HFILTER\(\s*"([^"]+)"\s*,\s*[^,]*,\s*(FALSE|0)?\s*[,)]', f, re.I)
    if m and not re.fullmatch(r'(FY)?\d{4}', m.group(1)): path = [m.group(1)] + path
    return '/root/' + '/'.join(path)


def combo_default_op(a, x):
    n = 0
    def el_edit(m):
        nonlocal n
        el = m.group(0)
        if el_name(el)[1] != a[0] or 'ComboBox' not in el: return el
        ds = re.search(r'<wse_property key="dsrc[^"]*"><vt_value><vt_string>(.*?)</vt_string>', el, re.S)
        tree = month_tree_selpath(ds.group(1) if ds else '', a[1])
        def sel(q):
            nonlocal n
            d = json.loads(unescape(q.group(2), UQ)); d['selval'] = a[1]
            if 'selpath' in d: d['selpath'] = tree or '/root/%s' % a[1]
            n += 1
            return q.group(1) + escape(json.dumps(d, ensure_ascii=False, separators=(',', ':')), QE) + q.group(3)
        return re.sub(r'(<wse_property key="data"><vt_value><vt_string>)(.*?)(</vt_string>)', sel, el, count=1, flags=re.S)
    return EL_RE.sub(el_edit, x), n


def picklist_op(a, x):
    dim = a[0]; elems = [e.strip() for e in a[1].split(',') if e.strip()]
    arr = '{' + ','.join('"%s"' % e.replace('"', '""') for e in elems) + '}'
    n = 0
    def fix(f):
        nonlocal n
        out, i = '', 0
        for m in re.finditer(r'PALO\.SUBSET\(\s*[^,]+,\s*"%s"' % re.escape(dim), f):
            rest = f[m.end():]
            nx = re.search(r'PALO\.SUBSET\(', rest); end = m.end() + (nx.start() if nx else len(rest))
            seg, k = re.subn(r'PALO\.PICKLIST\(\s*\{[^}]*\}', lambda q: 'PALO.PICKLIST(' + arr, f[m.end():end])
            n += k; out += f[i:m.end()] + seg; i = end
        return out + f[i:]
    if 'embeddedObject' in x[:0] or '<worksheet_element>' in x or 'cell_attribute' in x:
        def el_edit(m):
            nonlocal n
            el = m.group(0)
            if 'PALO.SUBSET' not in unescape(el, UQ) or ('"%s"' % dim) not in unescape(el, UQ): return el
            el, _ = _dsrc_sub(el, fix)
            def sel(q):
                try: d = json.loads(unescape(q.group(2), UQ))
                except ValueError: return q.group(0)
                if 'selval' in d and str(d.get('selval')) not in elems and elems:
                    d['selval'] = elems[0]
                    if 'selpath' in d: d['selpath'] = '/root/%s' % elems[0]
                    return q.group(1) + escape(json.dumps(d, ensure_ascii=False, separators=(',', ':')), QE) + q.group(3)
                return q.group(0)
            if 'formel_type' in el and 'ComboBox' in el:
                el = re.sub(r'(<wse_property key="data"><vt_value><vt_string>)(.*?)(</vt_string>)', sel, el, count=1, flags=re.S)
            def gd(q):
                nonlocal n
                try: g = json.loads(unescape(q.group(2), UQ))
                except ValueError: return q.group(0)
                if _pick_gendata(g, dim, elems):
                    n += 1; return q.group(1) + escape(json.dumps(g, ensure_ascii=False, separators=(',', ':')), QE) + q.group(3)
                return q.group(0)
            return re.sub(r'(<wse_property key="_gendata"><vt_value><vt_string>)(.*?)(</vt_string>)', gd, el, flags=re.S)
        x = EL_RE.sub(el_edit, x)
        def ca_edit(m):
            nonlocal n
            try: d = json.loads(unescape(m.group(2), UQ))
            except ValueError: return m.group(0)
            cfg = d[1] if isinstance(d, list) and len(d) > 1 and isinstance(d[1], dict) else None
            if not cfg: return m.group(0)
            hit = _pick_gendata(cfg.get('_gendata'), dim, elems)
            if isinstance(cfg.get('formula1'), str) and 'PALO.SUBSET' in cfg['formula1']:
                f2 = fix(cfg['formula1']); hit = hit or f2 != cfg['formula1']; cfg['formula1'] = f2
            if not hit: return m.group(0)
            n += 1
            return m.group(1) + escape(json.dumps(d, ensure_ascii=False, separators=(',', ':')), QE) + m.group(3)
        x = DVAL_ATTR.sub(ca_edit, x)
    else:
        x = re.sub(r'(<f[^>]*>)(.*?)(</f>)', lambda m: m.group(1) + escape(fix(unescape(m.group(2), UQ))) + m.group(3)
                   if 'PALO.SUBSET' in m.group(2) else m.group(0), x, flags=re.S)
    return x, n


# ------------------------------------------------------------------ cells
def col_index(ref):
    return L.colnum(re.match(r'([A-Z]+)', ref).group(1))


def _root(xml):
    for pfx, uri in re.findall(r'xmlns(?::(\w+))?="([^"]+)"', xml[:2000]): ET.register_namespace(pfx or '', uri)
    return ET.fromstring(xml)


def _out(root):
    return '<?xml version="1.0" encoding="UTF-8" standalone="no" ?>' + ET.tostring(root, encoding='unicode')


def set_cells(xml, cells):
    root = _root(xml); sd = root.find('{%s}sheetData' % M)
    rows = {int(r.get('r')): r for r in sd.findall('{%s}row' % M)}
    for ref, content in cells:
        rn = int(re.search(r'(\d+)$', ref).group(1))
        if rn not in rows:
            row = ET.Element('{%s}row' % M, {'r': str(rn)})
            later = [r for r in sd if int(r.get('r')) > rn]
            sd.insert(list(sd).index(later[0]) if later else len(sd), row); rows[rn] = row
        row = rows[rn]
        c = next((c for c in row if c.get('r') == ref), None)
        if c is None:
            c = ET.Element('{%s}c' % M, {'r': ref})
            later = [k for k in row if col_index(k.get('r')) > col_index(ref)]
            row.insert(list(row).index(later[0]) if later else len(row), c)
        for ch in list(c): c.remove(ch)
        c.attrib.pop('t', None)
        f = ET.SubElement(c, '{%s}f' % M)
        f.text = content[1:] if content.startswith('=') else '"%s"' % content.replace('"', '""')
    return _out(root)


def clear_cells(xml, rng, protected):
    """Delete <c> cells (value, formula, style) in rng except protected (col,row) keys."""
    _, c1, r1, c2, r2 = L.parse_range(rng)
    root = _root(xml); sd = root.find('{%s}sheetData' % M)
    cleared, kept = 0, []
    for row in list(sd.findall('{%s}row' % M)):
        rn = int(row.get('r'))
        if not r1 <= rn <= r2: continue
        for c in list(row):
            ci = col_index(c.get('r'))
            if not c1 <= ci <= c2: continue
            if (ci, rn) in protected: kept.append(c.get('r')); continue
            row.remove(c); cleared += 1
        if row.get('s') not in (None, '0') and len(row) == 0:
            row.set('s', '0'); row.set('customFormat', 'false')
    return _out(root), cleared, kept


def clear_attrs(emb, rng, protected):
    """Delete cell attributes and dropdown elements that sit only inside rng (not protected)."""
    _, c1, r1, c2, r2 = L.parse_range(rng)
    n = [0]
    def ca(m):
        col, rw = int(m.group(1)) + 1, int(m.group(2)) + 1
        if (col, rw) != (1, 1) and c1 <= col <= c2 and r1 <= rw <= r2 and (col, rw) not in protected:
            n[0] += 1; return ''
        return m.group(0)
    emb = re.sub(r'<cell_attribute col="(\d+)" row="(\d+)">.*?</cell_attribute>', ca, emb, flags=re.S)
    def drop_dval(m):
        el = m.group(0)
        if '<vt_string>dval</vt_string>' not in el: return el
        lr = re.search(r'key="lctn[^"]*"><vt_value><vt_string>([^<]*)<', el)
        refs = [L.parse_range(x) for x in (lr.group(1).split(',') if lr else [])]
        if refs and all(q and c1 <= q[1] <= c2 and r1 <= q[2] <= r2 and (q[1], q[2]) not in protected for q in refs):
            n[0] += 1; return ''
        return el
    return EL_RE.sub(drop_dval, emb), n[0]


def set_col_width(xml, cols, px):
    a, _, b = cols.partition(':')
    lo, hi = L.colnum(a.strip('$')), L.colnum((b or a).strip('$'))
    width = round(float(px) / 7, 6)
    root = _root(xml)
    ce = root.find('{%s}cols' % M)
    if ce is None:
        ce = ET.Element('{%s}cols' % M)
        idx = [i for i, ch in enumerate(root) if ch.tag == '{%s}sheetData' % M][0]
        root.insert(idx, ce)
    per = {}
    for c in list(ce):
        for i in range(int(c.get('min')), int(c.get('max')) + 1): per[i] = dict(c.attrib)
        ce.remove(c)
    for i in range(lo, hi + 1):
        d = per.get(i, {'bestFit': 'false', 'collapsed': 'false', 'hidden': 'false', 'outlineLevel': '0', 'phonetic': 'false', 'style': '0'})
        d.update({'width': str(width), 'customWidth': 'true'}); per[i] = d
    for i in sorted(per):
        d = dict(per[i]); d['min'] = d['max'] = str(i); ET.SubElement(ce, '{%s}col' % M, d)
    return _out(root), hi - lo + 1


# ------------------------------------------------------------------ package helpers
def sheet_maps(z):
    wb = z.read('xl/workbook.xml').decode('utf8')
    relx = z.read('xl/_rels/workbook.xml.rels').decode('utf8')
    rels = {}
    for m in re.finditer(r'<Relationship [^>]*>', relx):
        s = m.group(0); rels[re.search(r'Id="([^"]+)"', s).group(1)] = re.search(r'Target="([^"]+)"', s).group(1)
    sheet_part = {}
    for m in re.finditer(r'<sheet [^>]*>', wb):
        s = m.group(0)
        sheet_part[unescape(re.search(r'name="([^"]*)"', s).group(1), UQ)] = 'xl/' + rels[re.search(r'r:id="([^"]+)"', s).group(1)].lstrip('/').replace('xl/', '')
    emb_of = {n: re.sub(r'worksheets/sheet(\d+)\.xml', r'embeddings/embeddedObjectsheet\1.xml', p) for n, p in sheet_part.items()}
    return sheet_part, emb_of


def add_sheets(src, dst, names):
    """Append hidden empty sheets (sheet xml, its rels, an empty embedded object, workbook + rels + content types)."""
    zin = zipfile.ZipFile(src)
    sheet_part, _ = sheet_maps(zin)
    files = {i.filename: zin.read(i.filename) for i in zin.infolist()}
    order = list(zin.infolist())
    nums = [int(re.search(r'sheet(\d+)\.xml', p).group(1)) for p in sheet_part.values()]
    wb = files['xl/workbook.xml'].decode('utf8'); rel = files['xl/_rels/workbook.xml.rels'].decode('utf8')
    ct = files.get('[Content_Types].xml', b'').decode('utf8')
    sids = [int(x) for x in re.findall(r'sheetId="(\d+)"', wb)]
    rids = [int(x) for x in re.findall(r'Id="rId(\d+)"', rel)]
    new = []
    for nm in names:
        if nm in sheet_part: continue
        n = max(nums) + 1; nums.append(n); sid = max(sids) + 1; sids.append(sid); rid = max(rids) + 1; rids.append(rid)
        ws = ('<?xml version="1.0" encoding="UTF-8" standalone="no" ?><worksheet xmlns="%s" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
              '<sheetFormatPr baseColWidth="8" customHeight="false" defaultRowHeight="15" outlineLevelCol="0" outlineLevelRow="0" thickBottom="false" thickTop="false" zeroHeight="false"/>'
              '<cols><col bestFit="false" collapsed="false" customWidth="true" hidden="false" max="1" min="1" outlineLevel="0" phonetic="false" style="0" width="12"/>'
              '<col bestFit="false" collapsed="false" customWidth="true" hidden="false" max="2" min="2" outlineLevel="0" phonetic="false" style="0" width="20"/></cols>'
              '<sheetData/></worksheet>') % M
        emb = ('<?xml version="1.0" encoding="UTF-8" standalone="no" ?><extended_data xmlns="%s"><worksheet_elements></worksheet_elements>'
               '<cell_attributes><cell_attribute col="0" row="0"><attributes/></cell_attribute></cell_attributes></extended_data>') % M
        srel = ('<?xml version="1.0" encoding="UTF-8" standalone="no" ?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Target="../embeddings/embeddedObjectsheet%d.xml" Type="http://../oleObject"/></Relationships>') % n
        for p_, d_ in (('xl/worksheets/sheet%d.xml' % n, ws), ('xl/worksheets/_rels/sheet%d.xml.rels' % n, srel), ('xl/embeddings/embeddedObjectsheet%d.xml' % n, emb)):
            files[p_] = d_.encode('utf8'); new.append(p_)
        wb = wb.replace('</sheets>', '<sheet name="%s" r:id="rId%d" sheetId="%d" state="hidden"/></sheets>' % (escape(nm, QE), rid, sid), 1)
        rel = rel.replace('</Relationships>', '<Relationship Id="rId%d" Target="worksheets/sheet%d.xml" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"/></Relationships>' % (rid, n), 1)
        if ct: ct = ct.replace('</Types>', '<Override ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml" PartName="/xl/worksheets/sheet%d.xml"/></Types>' % n, 1)
        sheet_part[nm] = 'xl/worksheets/sheet%d.xml' % n
    files['xl/workbook.xml'] = wb.encode('utf8'); files['xl/_rels/workbook.xml.rels'] = rel.encode('utf8')
    if ct: files['[Content_Types].xml'] = ct.encode('utf8')
    zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    for info in order: zout.writestr(info, files[info.filename], compress_type=zipfile.ZIP_DEFLATED)
    for p_ in new: zout.writestr(p_, files[p_], compress_type=zipfile.ZIP_DEFLATED)
    zout.close()


def protected_cells(book, sheet):
    """(col,row) keys on SHEET that are machinery: used defined names, dropdown sources, widget / ComboBox sources."""
    text = []
    for sh in book['sheets'].values():
        text += re.findall(r'<f[^>]*>(.*?)</f>', sh.xml, re.S)
        text += [v for _, p in sh.elements for k, v in p.items() if isinstance(v, str) and k not in ('payload', 'src')]
        text += re.findall(r'<attribute name="&quot;dval&quot;" value="(.*?)"/>', sh.emb or '', re.S)
    blob = unescape('\n'.join(text), UQ)
    keys = set()
    def add(rng, default_sheet):
        for part in rng.split(','):
            r = L.parse_range(part)
            if not r or (r[0] or default_sheet) != sheet: continue
            for c in range(r[1], r[3] + 1):
                for rr in range(r[2], r[4] + 1): keys.add((c, rr))
    for m in re.finditer(r'<definedName [^>]*name="([^"]+)"[^>]*>([^<]*)</definedName>', book['wb']):
        nm, ref = m.group(1), unescape(m.group(2), UQ)
        if re.search(r'(?<![\w.])%s(?![\w])' % re.escape(nm), blob): add(ref, None)
    for sn, sh in book['sheets'].items():
        for _, p in sh.elements:
            src = p.get('dsrc') or ''
            if p.get('type') in ('dval', 'widget') or p.get('formel_type') == 'ComboBox':
                if re.match(r"=?(?:'?[^'!]+'?!)?\$?[A-Z]+\$?\d+", src): add(src.lstrip('='), sn)
    return keys


def var_reads(z):
    book = L.load_book(z)
    reads = {}
    for sh in book['sheets'].values():
        for f in re.findall(r'<f[^>]*>(.*?)</f>', sh.xml, re.S):
            for v in re.findall(r'@(\w+)', unescape(f, UQ)): reads[v] = reads.get(v, 0) + 1
        for _, p in sh.elements:
            for k, v in p.items():
                if isinstance(v, str) and k not in ('data', 'payload', 'src', 'trgt'):
                    for x in re.findall(r'@(\w+)', v): reads[x] = reads.get(x, 0) + 1
    return reads


def combo_var(p):
    """('@', var) for a ComboBox writing a variable, ('name', range) for one writing a named range, else None."""
    try: d = json.loads(p.get('data') or '{}')
    except ValueError: d = {}
    if d.get('tnamedrange'): return ('name', d['tnamedrange'])
    tv = d.get('tvar') or (re.findall(r'@(\w+)', p.get('trgt') or '') or [None])[0]
    return ('@', re.sub(r'\W', '', tv)) if tv else None


# ------------------------------------------------------------------ passes
def edit_pass(src, dst, ops, force):
    zin = zipfile.ZipFile(src)
    sheet_part, emb_of = sheet_maps(zin)
    book = L.load_book(zin)
    canvas_sheets = {sn for sn, sh in book['sheets'].items() if sh.canvas() is not None}
    el_jobs, cell_jobs, counts, refused = {}, {}, {}, []
    sheet_jobs = {}   # sheet part -> [(op, args, key)]  (col widths, cell clearing)
    emb_clear = {}    # embedded part -> [(range, protected, key)]
    dropped_combo_vars = {}
    for k, a in ops:
        key = opkey(k, a); counts[key] = 0
        if k in ('--set-cell', '--set-cells'):
            part = sheet_part.get(a[0])
            if not part: print('sheet not found: %s (sheets: %s)' % (a[0], ', '.join(sheet_part))); continue
            jobs = [(a[1], a[2])] if k == '--set-cell' else [tuple(l.rstrip('\n').split('\t', 1)) for l in open(a[1], encoding='utf8') if '\t' in l]
            cell_jobs.setdefault(part, []).extend(jobs); counts[key] = len(jobs)
        elif k in ('--canvas-grid', '--copy-element', '--drop-element', '--add-widget'):
            sh = a[3] if k == '--copy-element' else a[0]
            if sh not in emb_of: print('sheet not found: %s (sheets: %s)' % (sh, ', '.join(sheet_part))); continue
            if k == '--add-widget':
                if sh in canvas_sheets:
                    refused.append('--add-widget %s: "%s" is the canvas sheet - a widget goes ALONE on its own sheet; give a new sheet name' % (a[1], sh)); continue
                if any(p.get('type') == 'widget' for _, p in book['sheets'][sh].elements):
                    refused.append('--add-widget %s: sheet "%s" already holds a widget - one widget per sheet; give a new sheet name' % (a[1], sh)); continue
            if k == '--drop-element':
                for _, p in book['sheets'][sh].elements:
                    if L.el_name(p) == a[1] and p.get('formel_type') == 'ComboBox' and combo_var(p):
                        dropped_combo_vars[a[1]] = combo_var(p)
            el_jobs.setdefault(emb_of[sh], []).append((k, a, key))
        elif k == '--widget-target':
            why = widget_target_refusal(book, a, force)
            if why: refused.append('--widget-target %s: %s' % (a[0], why))
        elif k in ('--col-width', '--clear-range'):
            if a[0] not in sheet_part: print('sheet not found: %s (sheets: %s)' % (a[0], ', '.join(sheet_part))); continue
            if k == '--clear-range':
                if not L.parse_range(a[1]): sys.exit('--clear-range: bad range %s' % a[1])
                prot = protected_cells(book, a[0])
                sheet_jobs.setdefault(sheet_part[a[0]], []).append((k, a, key, prot))
                emb_clear.setdefault(emb_of[a[0]], []).append((a[1], prot, key))
            else:
                sheet_jobs.setdefault(sheet_part[a[0]], []).append((k, a, key, None))
    zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename.endswith(('.xml', '.rels')):
            x = data.decode('utf8')
            for k, a, key, prot in sheet_jobs.get(info.filename, []):
                if k == '--col-width': x, n = set_col_width(x, a[1], a[2])
                else:
                    x, n, kept = clear_cells(x, a[1], prot)
                    if kept: print('  kept %d machinery cell(s) in %s %s: %s' % (len(kept), a[0], a[1], ', '.join(kept[:12])))
                counts[key] += n
            for rng, prot, key in emb_clear.get(info.filename, []):
                x, n = clear_attrs(x, rng, prot); counts[key] += n
            for k, a, key in el_jobs.get(info.filename, []):
                n = 0
                if k == '--canvas-grid':
                    g = json.dumps(json.load(open(a[1], encoding='utf8')), separators=(',', ':'))
                    x, n = re.subn(r'(<wse_property key="grid"><vt_value><vt_string>).*?(</vt_string>)',
                                   lambda m: m.group(1) + escape(g) + m.group(2), x, count=1, flags=re.S)
                elif k == '--drop-element':
                    hit = [0]
                    def dr(m):
                        if el_name(m.group(0))[1] == a[1]: hit[0] += 1; return ''
                        return m.group(0)
                    x = EL_RE.sub(dr, x); n = hit[0]
                elif k == '--add-widget':
                    el = open(os.path.join(HERE, '..', 'assets', 'widget-wrapper.xml'), encoding='utf8').read()
                    html = open(a[2], encoding='utf8').read()
                    dm = re.search(r'(key="data"><vt_value><vt_string>)(.*?)(</vt_string>)', el, re.S)
                    d = json.loads(unescape(dm.group(2), UQ)); d['cnt'] = html
                    el = el[:dm.start(2)] + escape(json.dumps(d, ensure_ascii=False), QE) + el[dm.end(2):]
                    el = el.replace('WIDGET_NAME', escape(a[1], QE)).replace('FEED_RANGE', escape(a[3], QE))
                    if '</worksheet_elements>' in x: x = x.replace('</worksheet_elements>', el + '</worksheet_elements>', 1); n = 1
                else:
                    el = grab_element(a[0], a[1]); kk, _ = el_name(el)
                    el = re.sub(r'(key="%s"><vt_value><vt_string>)[^<]*(</vt_string>)' % kk,
                                lambda m: m.group(1) + escape(a[2], QE) + m.group(2), el, count=1)
                    # 1.1.1: a copied component leaves the skeleton's show/hide rule behind (e.g. @varChartVersion, @varKPI) -
                    # in the new report nothing sets that variable; the chart's own frm switch likewise
                    el = re.sub(r'<wse_property key="visibility[^"]*"><vt_value>.*?</vt_value></wse_property>', '', el, flags=re.S)
                    el = re.sub(r'((?:"|&quot;)frm(?:"|&quot;):(?:"|&quot;))([^"&]*@[^"&]*)((?:"|&quot;))', r'\1=TRUE\3', el)
                    el = strip_copied_button(el)
                    if '</worksheet_elements>' in x: x = x.replace('</worksheet_elements>', el + '</worksheet_elements>', 1); n = 1
                counts[key] += n
            for k, a in ops:
                key = opkey(k, a)
                if k.startswith('--widget'):
                    if 'embeddedObject' in info.filename: x, n = widget_op(k, a, x); counts[key] += n
                elif k == '--dval-list':
                    if 'embeddedObject' in info.filename: x, n = dval_list_op(a, x); counts[key] += n
                elif k == '--dval-source':
                    if 'embeddedObject' in info.filename: x, n = dval_source_op(a, x); counts[key] += n
                elif k == '--combo-default':
                    if 'embeddedObject' in info.filename: x, n = combo_default_op(a, x); counts[key] += n
                elif k == '--picklist':
                    if 'embeddedObject' in info.filename or '/worksheets/sheet' in info.filename: x, n = picklist_op(a, x); counts[key] += n
                elif k in ('--replace', '--recolor', '--font', '--drop-name', '--drop-macro-line', '--rename-var'):
                    x, n = text_op(k, a, x); counts[key] += n
            if info.filename in cell_jobs: x = set_cells(x, cell_jobs[info.filename])
            data = x.encode('utf8')
        zout.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    zout.close()
    if dropped_combo_vars and not force:
        reads = var_reads(zipfile.ZipFile(dst))
        import wss_checks
        outbook = L.load_book(dst)
        for nm, (kind, tv) in dropped_combo_vars.items():
            n = reads.get(tv, 0) if kind == '@' else wss_checks.named_reads(outbook, tv)
            if n:
                what = '@' + tv if kind == '@' else 'the named range %s' % tv
                refused.append('--drop-element %s: this ComboBox sets %s, which %d formula(s)/component(s) still read - without it the '
                               'report silently uses whatever value is left (for a variable: what another open report set). Keep it on the '
                               'canvas (rename it with --rename-var if its meaning differs), or remove the reads first. --force overrides.' % (nm, what, n))
    return counts, refused


def chart_anchor(sheet, name, w, h, cursor):
    """1.1.1 (Jedox import 2026-11-12): a dchart placed straight on a canvas is drawn from its ANCHOR range on its own sheet
    (lctn minus pos_offsets), not from the canvas cell or `size`. A copied chart kept its skeleton anchor (1280 px for an
    894 px cell -> the row wrapped); one column widened to 894 px with --col-width was NOT drawn at that width (a 50 px sliver).
    3.0.0 (finalise F-4, user imports 12-02 / 12-03): the anchor a little larger than the chart (+20..30 px, centred by
    pos_offsets) drew the native card ~20 px TALLER than an HTML widget card beside it. Now the anchor IS the chart:
    normal-width columns and default rows, the last column / row sized to the remainder, pos_offsets [0,0,0,0] - so the
    chart is w x h whether Jedox reads the anchor, the anchor minus offsets or `size`. Each chart gets its own block of
    columns right of everything used on the sheet AND its own band of rows below everything, so a sized column or row
    never touches a cell, a frame or another chart. Returns (lctn, pos_offsets, {col: px}, {row: px})."""
    if sheet.name not in cursor:
        els = [L.parse_range(p.get('lctn')) for _, p in sheet.elements if p.get('type') != 'dchart']
        els = [r for r in els if r]
        taken = list(sheet.used) + list(sheet.styled)   # a styled empty cell counts too (review: a band could start on it)
        grow = 60 if any(p.get('type') in ('hb', 'frame') for _, p in sheet.elements) else 0   # a DynaRange grows when it opens
        cursor[sheet.name] = {'c': max([c for (c, r) in taken] + [r[3] for r in els] + [1]) + 2,
                              'r': max([r for (c, r) in taken] + [r[4] for r in els] + [1]) + 2 + grow}
    cur = cursor[sheet.name]
    dpx, rpx = round(sheet.dcol * 7), round(sheet.drow * 4 / 3)
    c, r0 = cur['c'], cur['r']
    nf, rw = divmod(max(1, int(w)), dpx); mf, rh = divmod(max(1, int(h)), rpx)
    colw = {c + i: dpx for i in range(nf)}
    if rw: colw[c + nf] = rw
    rowh = {r0 + i: rpx for i in range(mf)}
    if rh: rowh[r0 + mf] = rh
    c2, r2 = max(colw), max(rowh)
    cur['c'], cur['r'] = c2 + 2, r2 + 2
    return '=$%s$%d:$%s$%d' % (L.colname(c), r0, L.colname(c2), r2), '[0,0,0,0]', colw, rowh


def set_row_heights(xml, heights):
    """3.0.0 (F-4): give rows an exact height in px ({row: px}); a missing <row> is added in row order."""
    root = _root(xml); sd = root.find('{%s}sheetData' % M)
    if sd is None: return xml
    rows = {int(r.get('r')): r for r in sd.findall('{%s}row' % M)}
    for n, px in sorted(heights.items()):
        el = rows.get(n)
        if el is None:
            el = ET.Element('{%s}row' % M, {'collapsed': 'false', 'customFormat': 'false', 'customHeight': 'true', 'hidden': 'false',
                                            'outlineLevel': '0', 'ph': 'false', 'r': str(n), 's': '0', 'thickBot': 'false', 'thickTop': 'false'})
            kids = list(sd); idx = next((i for i, k in enumerate(kids) if int(k.get('r') or 0) > n), len(kids))
            sd.insert(idx, el); rows[n] = el
        el.set('ht', str(round(px * 0.75, 4)).rstrip('0').rstrip('.')); el.set('customHeight', 'true'); el.set('hidden', 'false')
    return _out(root)


def size_anchor_cells(xml, colw, rowh):
    """3.0.0 (F-4): the column widths and row heights of the charts' anchor blocks (px), shown (never hidden). A sheet
    without <sheetData> is left as it is (the validator then says the anchor does not match)."""
    if '<sheetData' not in xml: return xml
    runs, cur = [], None   # contiguous columns of one width: one call each
    for cn in sorted(colw):
        if cur and cn == cur[1] + 1 and colw[cn] == cur[2]: cur[1] = cn
        else: cur = [cn, cn, colw[cn]]; runs.append(cur)
    for a, b, px in runs: xml, _ = set_col_width(xml, '%s:%s' % (L.colname(a), L.colname(b)), px)
    if colw: xml = re.sub(r'<col [^>]*>', lambda m: re.sub(r'hidden="(true|1)"', 'hidden="false"', m.group(0))
                          if any(int(re.search(r'min="(\d+)"', m.group(0)).group(1)) == c_ for c_ in colw) else m.group(0), xml)
    return set_row_heights(xml, rowh) if rowh else xml


def layout_pass(src, dst, ops):
    zin = zipfile.ZipFile(src)
    book = L.load_book(zin)
    sheet_part, emb_of = sheet_maps(zin)
    counts, notes, size_jobs, grid_jobs = {}, [], {}, {}
    anchor_jobs, anchor_cursor, kpi_pad = {}, {}, {}
    cell_jobs = {}   # 3.0.0 (F-4): sheet part -> ({col: px}, {row: px}) of the chart anchors
    vis_jobs = {}   # 3.0.0 (E3): canvas part -> ({new stack uid: formula}, the uids of the new grid)
    for k, a in ops:
        key = opkey(k, a); counts[key] = 0
        sh = book['sheets'].get(a[0])
        if not sh or sh.canvas() is None: print('no canvas on sheet %s' % a[0]); continue
        spec = json.load(open(a[1], encoding='utf8'))
        for row in spec.get('rows') or []:
            for pn in row.get('panels', []):
                if pn.get('height') == 'frame':
                    fsh = book['sheets'].get(pn.get('sheet'))
                    fp = next((q for _, q in (fsh.elements if fsh else []) if q.get('type') == 'frame' and L.el_name(q) == pn['name']), None)
                    try: pn['_frame_h'] = json.loads(fp.get('size'))[1]
                    except Exception: notes.append('frame %s: no size yet - run --fit-frame first' % pn['name'])
        texts = L.canvas_texts(sh)   # what each Label / Button / KPI shows, for the text-fit checks of the build
        try: grid, sizes, info = L.build(spec, root=sh.canvas(), texts=texts)
        except ValueError as e: sys.exit('--layout: %s' % e)
        notes.extend(info['notes'])
        kpi_pad.update(info['kpi_pad'])
        grid_jobs[emb_of[a[0]]] = json.dumps(grid, separators=(',', ':'), ensure_ascii=False)
        vis_jobs[emb_of[a[0]]] = (info.get('visible') or {}, {n_.get('uid') for n_, _ in L._iter_stacks(grid)})   # 3.0.0 (E3)
        names_on = {(sn, L.el_name(p)) for sn, s in book['sheets'].items() for _, p in s.elements}
        for (kind, sheet, name), (w, h) in sizes.items():
            tsheet = sheet or a[0]
            if (tsheet, name) not in names_on: notes.append('%s %s is not an element on sheet %s - copy or add it first' % (kind, name, tsheet)); continue
            size_jobs.setdefault(emb_of[tsheet], {})[name] = (w, h)
            if kind == 'dchart':
                lc_, po_, cw_, rh_ = chart_anchor(book['sheets'][tsheet], name, w, h, anchor_cursor)
                anchor_jobs.setdefault(emb_of[tsheet], {})[name] = (lc_, po_)
                sj_ = cell_jobs.setdefault(sheet_part[tsheet], ({}, {})); sj_[0].update(cw_); sj_[1].update(rh_)
            if kind != 'frame': continue
            fs = book['sheets'][tsheet]
            fp = next((p for _, p in fs.elements if p.get('type') == 'frame' and L.el_name(p) == name), None)
            r = L.parse_range(fp.get('lctn')) if fp else None
            if not r: continue
            _, c1, r1, c2, r2 = r
            inside = False
            for _, q in fs.elements:
                rr = L.parse_range(q.get('lctn')) if q.get('type') == 'dchart' else None
                if not rr or not (c1 <= rr[1] <= c2 and r1 <= rr[2] <= r2): continue
                ox = sum(fs.col_px(c) for c in range(c1, rr[1])); oy = sum(fs.row_px(x) for x in range(r1, rr[2]))
                if ox <= w * 0.5 and oy <= h * 0.5:
                    size_jobs[emb_of[tsheet]][L.el_name(q)] = (w - ox, h - oy); inside = True
            side_ = any(pn.get('name') == name and (pn.get('freeze') or {}).get('cols') for row in spec.get('rows') or [] for pn in row.get('panels', []))
            if not inside and not side_:   # worker D (opt-in): a frame that scrolls sideways (Freeze columns) is wider on purpose
                tw, th = fs.content_px(c1, r1, c2, r2)
                if tw > w * L.TABLE_TOL + 8:
                    notes.append('frame %s: its table is %d px wide but the card gives %d px - take ~%d px off its columns '
                                 '(--col-width %s COLS PX, e.g. the month columns; numbers in M / K stay readable) or give it a '
                                 '1-up row' % (name, tw, w, tw - w, tsheet))
        counts[key] = 1
    zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    for info in zin.infolist():
        data = zin.read(info.filename); fn = info.filename
        if fn in cell_jobs:   # 3.0.0 (F-4): the anchor block of every chart = exactly its size
            data = size_anchor_cells(data.decode('utf8'), *cell_jobs[fn]).encode('utf8')
        if fn in grid_jobs or fn in size_jobs or fn in anchor_jobs:
            x = data.decode('utf8')
            if fn in grid_jobs:
                x = re.sub(r'(<wse_property key="grid"><vt_value><vt_string>).*?(</vt_string>)',
                           lambda m: m.group(1) + escape(grid_jobs[fn]) + m.group(2), x, count=1, flags=re.S)
                x = visibility_props(x, *vis_jobs.get(fn, ({}, set())))
            want = size_jobs.get(fn, {}); anchors_here = anchor_jobs.get(fn, {})
            def sz(m):
                el = m.group(0); nm = el_name(el)[1]
                if nm not in want: return el
                w, h = want[nm]
                el2, k = re.subn(r'(<wse_property key="size"><vt_value><vt_string>)[^<]*(</vt_string>)',
                                 lambda q: q.group(1) + '[%d,%d]' % (w, h) + q.group(2), el, count=1)
                if not k: el2 = el.replace('</wse_properties>', '<wse_property key="size"><vt_value><vt_string>[%d,%d]</vt_string></vt_value></wse_property></wse_properties>' % (w, h), 1)
                if nm in anchors_here:   # 1.1.1: Jedox draws a canvas dchart from its anchor range on the sheet, not from `size`
                    lc, po = anchors_here[nm]
                    el2 = re.sub(r'(<wse_property key="lctn[^"]*"><vt_value><vt_string>)[^<]*(</vt_string>)', lambda q: q.group(1) + lc + q.group(2), el2, count=1)
                    el2, k2 = re.subn(r'(<wse_property key="pos_offsets"><vt_value><vt_string>)[^<]*(</vt_string>)', lambda q: q.group(1) + po + q.group(2), el2, count=1)
                    if not k2: el2 = el2.replace('</wse_properties>', '<wse_property key="pos_offsets"><vt_value><vt_string>%s</vt_string></vt_value></wse_property></wse_properties>' % po, 1)
                if nm in kpi_pad and '<vt_string>kpi</vt_string>' in el2:   # the card's padding and content height follow its size
                    t_, r_, b_, l_ = kpi_pad[nm]
                    def kz(q):
                        try:
                            st = json.loads(unescape(q.group(2), UQ))
                            st['padding'] = {'top': t_, 'bottom': b_, 'left': l_, 'right': r_}; st['contentHeight'] = h - t_ - b_
                            return q.group(1) + escape(json.dumps(st, separators=(',', ':'), ensure_ascii=False)) + q.group(3)
                        except Exception: return q.group(0)
                    el2 = re.sub(r'(<wse_property key="style"><vt_value><vt_string>)(.*?)(</vt_string>)', kz, el2, count=1, flags=re.S)
                if '<vt_string>Label</vt_string>' in el2:   # 2.0.0 (import 2026-11-19): a Label's text fits its height - a 20 px title
                    def lz(q):                               # with 12 px padding in a 30 px card header was cut at the bottom
                        try:
                            st = json.loads(unescape(q.group(2), UQ)); f_ = st.get('font') or {}
                            size = float(str(f_.get('size') or 12).replace('px', '')); pd = st.get('padding') or {}
                            if size * 1.3 + float(pd.get('top') or 0) + float(pd.get('bottom') or 0) <= h + 1: return q.group(0)
                            if size * 1.3 + 4 > h: f_['size'] = str(max(9, int((h - 4) / 1.3))); st['font'] = f_; size = float(f_['size'])
                            v = max(0, int((h - size * 1.3) / 2))
                            st['padding'] = dict(pd, top=v, bottom=v); st['textVerAlign'] = 'middle'
                            return q.group(1) + escape(json.dumps(st, separators=(',', ':'), ensure_ascii=False)) + q.group(3)
                        except Exception: return q.group(0)
                    el2 = re.sub(r'(<wse_property key="style"><vt_value><vt_string>)(.*?)(</vt_string>)', lz, el2, count=1, flags=re.S)
                if '<vt_string>dchart</vt_string>' in el2:      # a chart on the canvas: its own drawing area = the cell
                    def pz(q):
                        try:
                            pr = json.loads(unescape(q.group(2), UQ)); sp_ = pr.setdefault('ChartArea', {}).setdefault('SizePosition', {}); sp_['w'] = w; sp_['h'] = h
                            return q.group(1) + escape(json.dumps(pr, separators=(',', ':'), ensure_ascii=False)) + q.group(3)
                        except Exception: return q.group(0)
                    el2 = re.sub(r'(<wse_property key="props"><vt_value><vt_string>)(.*?)(</vt_string>)', pz, el2, count=1, flags=re.S)
                    def hz(q):   # 1.1.1: a fixed Highcharts chart.height/width (Overview Accountchart: 467) overrides the layout size
                        try:
                            hc = json.loads(unescape(q.group(2), UQ)); ch_ = hc.get('chart') or {}
                            if not any(k in ch_ for k in ('height', 'width')): return q.group(0)
                            for k in ('height', 'width'): ch_.pop(k, None)
                            return q.group(1) + escape(json.dumps(hc, separators=(',', ':'), ensure_ascii=False)) + q.group(3)
                        except Exception: return q.group(0)
                    el2 = re.sub(r'(<wse_property key="diff_hc_conf"><vt_value><vt_string>)(.*?)(</vt_string>)', hz, el2, count=1, flags=re.S)
                return el2
            if want: x = EL_RE.sub(sz, x)
            data = x.encode('utf8')
        zout.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    zout.close()
    for n_ in notes: print('  NOTE ' + n_)
    return counts


def visibility_props(x, visible, uids):
    """3.0.0 (E3): the canvas conf element's visibility_<uid>?=f:l properties after a new grid: the rows the layout spec
    shows by a formula get theirs (the new uids); then a property naming a stack the new grid no longer has is removed
    (it would hide nothing); one naming a stack that is still there is kept (written in Designer). A layout without
    "visible" rows leaves the properties as they are (every report built before E3 stays byte for byte the same)."""
    if not visible: return x
    def conf(m):
        el = m.group(0)
        if '<vt_string>canvas</vt_string>' not in el or 'key="grid"' not in el: return el
        el = re.sub(r'<wse_property key="visibility_([a-z0-9]+)\?[^"]*"><vt_value>.*?</vt_value></wse_property>',
                    lambda q: q.group(0) if q.group(1) in uids and q.group(1) not in visible else '', el, flags=re.S)
        add = ''.join('<wse_property key="visibility_%s?=f:l"><vt_value><vt_string>%s</vt_string></vt_value></wse_property>'
                      % (u, escape(f_)) for u, f_ in visible.items())
        return el.replace('</wse_properties>', add + '</wse_properties>', 1) if add else el
    return EL_RE.sub(conf, x)


COMP_OPS = ('--define-name', '--month-filter', '--month-filter-years', '--chart', '--year-filter', '--version-filter', '--tree-filter', '--kpi', '--set-text', '--fit-frame', '--clean-orphans')


def _db_of(b):
    """target database: the palo_pres connection, else the most used localhost/<db>."""
    x = unescape(b.f.get('xl/embeddings/embeddedObjectWorkbook.xml', ''), UQ)
    m = re.search(r'\["localhost",\s*"([^"]+)"\]', x)
    if m: return m.group(1)
    c = {}
    for v in b.f.values():
        if isinstance(v, str):
            for d in re.findall(r'localhost/([\w.-]+)', v): c[d] = c.get(d, 0) + 1
    return max(c, key=c.get) if c else ''


def component_pass(src, dst, ops):
    """1.1 component operations (wss_ops): filters, KPI cards, formula-aware texts, frames that fit their DynaRange."""
    import wss_ops as O
    b = O.Book(src); db = _db_of(b); counts = {}
    for k, a in ops:
        key = opkey(k, a)
        try:
            if k == '--define-name':   # workbook-level name, e.g. --define-name rngPrevYear 'Parameter!$I$21'
                wb = b.f['xl/workbook.xml']; ref = a[1].lstrip('=')
                d = '<definedName comment="" function="false" hidden="false" name="%s" publishToServer="false" vbProcedure="false" workbookParameter="false" xlm="false">%s</definedName>' % (a[0], escape(ref))
                pat = r'<definedName (?![^>]*localSheetId)[^>]*name="%s"[^>]*>.*?</definedName>' % re.escape(a[0])
                b.f['xl/workbook.xml'] = re.sub(pat, lambda m: d, wb, count=1, flags=re.S) if re.search(pat, wb, re.S) else (wb.replace('</definedNames>', d + '</definedNames>') if '</definedNames>' in wb else wb.replace('</sheets>', '</sheets><definedNames>' + d + '</definedNames>'))
            elif k == '--month-filter':
                for n_ in O.month_filter(b, db, a[0], a[1], a[2], a[3], levels=MONTH_LEVELS[0]): print('  NOTE ' + n_)
                miss = [n for n in ('rngPrevYear', 'rngActualYear', 'rngPlanningYear') if not re.search(r'<definedName [^>]*name="%s"' % n, b.f['xl/workbook.xml'])]
                if miss: print('  NOTE --month-filter: define %s on the Parameter sheet (Year Calculation block, from rngInitialPlanningYear)' % ', '.join(miss))
            elif k == '--year-filter': O.year_filter(b, db, a[0], a[1], a[2], a[3], a[4])
            elif k == '--version-filter': O.version_filter(b, db, a[0], a[1], a[2], [v.strip() for v in a[3].split(',')], a[4])
            elif k == '--tree-filter': O.tree_filter(b, db, a[0], a[1], a[2], a[3], a[4])
            elif k == '--kpi': O.kpi(b, db, a[0], a[1], json.load(open(a[2], encoding='utf8')))
            elif k == '--set-text': O.set_text(b, a[0], a[1], a[2], a[3])
            elif k == '--chart': O.chart(b, a[0], a[1], json.load(open(a[2], encoding='utf8')))
            elif k == '--month-filter-years':
                roots = tuple(r.strip() for r in a[4].split(',') if r.strip())
                for n_ in O.month_filter(b, db, a[0], a[1], a[2], a[3], roots=roots, levels=MONTH_LEVELS[0]): print('  NOTE ' + n_)
                miss = [n for n in roots if not re.search(r'<definedName [^>]*name="%s"' % n, b.f['xl/workbook.xml'])]
                if miss: print('  NOTE --month-filter-years: define %s on the Parameter sheet (Year Calculation block)' % ', '.join(miss))
            elif k == '--fit-frame': print('  fit-frame %s -> %dx%d px' % ((a[1],) + O.fit_frame(b, a[0], a[1], a[2], a[3], int(a[4]))))
            elif k == '--clean-orphans': print('  clean-orphans: %d leftover(s) removed' % O.clean_orphans(b))
            counts[key] = 1
        except (KeyError, ValueError, StopIteration) as e:
            print('  %s: %s' % (k, e)); counts[key] = 0
    b.save(dst)
    return counts


def dedupe_zindex(b):
    """two elements of one sheet with the same zindex render frames as grey lines (found on imports of generated files);
    a copied element keeps its source's zindex. Duplicates get the next free numbers. Returns how many were renumbered."""
    done = [0]
    for fn in [f for f in b.f if re.match(r'xl/embeddings/embeddedObjectsheet\d+\.xml$', f)]:
        x = b.f[fn]
        vals = [int(float(v)) for v in re.findall(r'key="zindex[^"]*"><vt_value><vt_number>([-\d.]+)<', x)]
        if len(vals) == len(set(vals)): continue
        seen, nxt = set(), [max(vals) + 1]
        def fix(m):
            v = int(float(m.group(2)))
            if v in seen:
                v = nxt[0]; nxt[0] += 1; done[0] += 1
            seen.add(v)
            return m.group(1) + str(v) + m.group(3)
        b.f[fn] = re.sub(r'(key="zindex[^"]*"><vt_value><vt_number>)([-\d.]+)(<)', fix, x)
    return done[0]


def drop_empty_open_action(b):
    """3.0.0 (import test 2026-11-30): remove a workbook open action whose only content is a setval with no values -
    Jedox shows "Loading..." forever on it (Report_Base.wss ships one for the compiler to fill). Returns the count."""
    wp = 'xl/embeddings/embeddedObjectWorkbook.xml'
    w = b.f.get(wp)
    if not isinstance(w, str) or '<vt_string>wbaction</vt_string>' not in w: return 0   # the rule decides (wss_checks_kb)
    import html, wss_checks_kb as KB
    hit = []
    for e in EL_RE.findall(w):
        if '<vt_string>wbaction</vt_string>' not in e: continue
        m = re.search(r'<wse_property key="events"><vt_value><vt_string>(.*?)</vt_string>', e, re.S)
        if m and KB.empty_open_action(html.unescape(m.group(1))): hit.append(e)
    for e in hit: w = w.replace(e, '', 1)
    if hit: b.f[wp] = w
    return len(hit)


def sheet_pass(src, dst, ops, finish=False):
    import wss_ops as O
    b = O.Book(src); counts = {}
    if finish and drop_empty_open_action(b):
        print('  open action: the empty workbook open action was dropped (Jedox hangs on "Loading..." with it)')
    nz = dedupe_zindex(b)
    if nz: print('  zindex: %d duplicate(s) renumbered (a duplicate draws frames as grey lines)' % nz)
    drops = [a[0] for k, a in ops if k == '--drop-sheet']
    for k, a in ops:
        if k == '--rename-sheet':
            try: O.rename_sheet(b, a[0], a[1]); counts[opkey(k, a)] = 1
            except (KeyError, ValueError) as e: print('  %s' % e); counts[opkey(k, a)] = 0
    if drops:
        miss = [d for d in drops if d not in b.sheets]
        for d in drops: counts[opkey('--drop-sheet', [d])] = 0 if d in miss else 1
        O.drop_sheets(b, [d for d in drops if d not in miss])
    else:
        nums = [int(re.search(r'sheet(\d+)\.xml', b.sheets[n][0]).group(1)) for n in b.order]
        if nums != list(range(1, len(nums) + 1)): O.renumber(b); print('  sheet parts renumbered (gap found)')
        O.sync_hidesheet(b)
    b.save(dst)
    return counts


def main(argv, cli=False):
    if len(argv) < 3 or argv[0] in ('-h', '--help'):
        print(__doc__); return 0
    src, dst = argv[0], argv[1]
    ops, force = parse(argv[2:])
    MONTH_LEVELS[0] = None   # wss_retarget.py calls main() in-process: never carry a setting over from a previous call
    for k, a in [o for o in ops if o[0] == '--month-levels']:   # a setting: read it, never count it as an operation
        import wss_ops as O
        v = a[0]
        if os.path.isfile(v):
            try: v = json.load(open(v, encoding='utf8'))
            except ValueError: sys.exit('--month-levels %s: not a JSON file' % a[0])
        MONTH_LEVELS[0] = O.month_levels(v)
        if MONTH_LEVELS[0] is None: sys.exit('--month-levels %s: give year-quarter-month, year-month or a schema / plan.json that '
                                             'lists the Month elements (or its "time" levels)' % a[0])
        print('  month levels: %s' % ' > '.join(MONTH_LEVELS[0]))
    ops = [o for o in ops if o[0] != '--month-levels']
    if os.path.abspath(src) == os.path.abspath(dst): sys.exit('OUT must differ from IN - this script never edits in place')
    tmp = tempfile.mkdtemp(); cur = src; counts = {}; refused = []
    for i_, (k, a) in enumerate([o for o in ops if o[0] == '--insert-rows']):   # 3.0.0 (D31a): first, in the order given
        import wss_rows
        try: row_, n_ = int(a[1]), int(a[2])
        except ValueError: refused.append('--insert-rows %s %s %s: ROW and N are whole numbers' % tuple(a)); continue
        nxt = os.path.join(tmp, 'r%d.wss' % i_)
        why, notes_ = wss_rows.insert(cur, nxt, a[0], row_, n_)
        if why: refused.append('--insert-rows %s %s %s: %s' % (a[0], a[1], a[2], why)); continue
        for n__ in notes_: print('  NOTE ' + n__)
        counts[opkey(k, a)] = 1; cur = nxt
    ops = [o for o in ops if o[0] != '--insert-rows']
    if refused:
        for r_ in refused: print('REFUSED ' + r_)
        print('nothing written - fix the refused operation(s) and run again'); return 3
    sheet_part, _ = sheet_maps(zipfile.ZipFile(cur))
    new_sheets = [a[0] for k, a in ops if k == '--add-sheet'] + [a[0] for k, a in ops if k == '--add-widget' and a[0] not in sheet_part]
    if new_sheets:
        nxt = os.path.join(tmp, 's1.wss'); add_sheets(cur, nxt, list(dict.fromkeys(new_sheets))); cur = nxt
        for k, a in ops:
            if k == '--add-sheet': counts[opkey(k, a)] = 1
    main_ops = [(k, a) for k, a in ops if k not in ('--add-sheet', '--layout', '--drop-sheet', '--rename-sheet') and k not in COMP_OPS]
    if main_ops:
        nxt = os.path.join(tmp, 's2.wss'); c, refused = edit_pass(cur, nxt, main_ops, force); counts.update(c); cur = nxt
    comp = [(k, a) for k, a in ops if k in COMP_OPS]
    if comp and not refused:
        nxt = os.path.join(tmp, 's2b.wss'); counts.update(component_pass(cur, nxt, comp)); cur = nxt
    lay = [(k, a) for k, a in ops if k == '--layout']
    if lay and not refused:
        nxt = os.path.join(tmp, 's3.wss'); counts.update(layout_pass(cur, nxt, lay)); cur = nxt
    if not refused:   # sheet structure last (layout uses sheet names); always leave hidesheet + part numbering consistent
        nxt = os.path.join(tmp, 's4.wss'); counts.update(sheet_pass(cur, nxt, [(k, a) for k, a in ops if k in ('--drop-sheet', '--rename-sheet')],
                                                                 finish=cli or bool(lay))); cur = nxt   # finish: no empty open action
    for k, n in counts.items(): print('%-70s %d' % (k, n))
    if refused:
        for r in refused: print('REFUSED ' + r)
        print('nothing written - fix the refused operation(s) and run again'); return 3
    shutil.copyfile(cur, dst)
    print('written %s' % dst)
    return 0 if all(counts.values()) else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:], cli=True))
