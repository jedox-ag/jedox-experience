#!/usr/bin/env python3
"""Structure and component operations that wss_edit.py 1.1 calls (proven on the first demo builds, 2026-11-12).

Every function here exists because a 1.0 build broke in Jedox:
  - drop_sheets/renumber : a gap in sheetN.xml / embeddedObjectsheetN.xml numbering after removing a MIDDLE sheet made
                           Jedox refuse the file ("Backend is unable to load selected workbook").
  - sync_hidesheet        : renaming a sheet left the workbook's hidesheet list pointing at a sheet that no longer existed.
  - set_prop              : a formula written into a PLAIN text/title/label key is shown literally (=rngTitle, ="EBIT");
                            formulas need the `KEY?=f:l` key. Jedox writes literal quotes inside vt_string, never &quot;.
  - month/year/version/tree filters, kpi : one call per component instead of hand-edited dsrc + _gendata + data.
  - fit_frame             : a DynaRange INSERTS rows; a frame that ends on the template row does not grow (only one row
                            showed), a frame with spare rows below shows them as white space. Frame = header + template
                            row + ONE spare row, offsets 0, size = header px + rows x row px + the spare row
                            (wss_layout.frame_card_h, the rule the compiler and the mockup share).
"""
import html, json, re, zipfile

FKEYS = ('text', 'label', 'title', 'com1_lbl', 'com2_lbl', 'lbl')
# 2026-11-17 (fe2): the Month ComboBox regex hides the parallel elements - YTD / YTG (and QTD / QTG) current-year
# hierarchies, `~` data elements, `-00` opening periods and the fiscal tree (FY2026, FY2026-Q1) - and NEVER the quarters
# (yyyy-Qn): under a year root of a Year > Quarter > Month dimension a hidden quarter would orphan its months.
MONTH_REGEX = '^(?!.*YTD$|.*YTG$|.*QTD$|.*QTG$|.*~|.*(-00)|FY\\d)'
MONTH_REGEX_FISCAL = '^(?!.*YTD$|.*YTG$|.*QTD$|.*QTG$|.*~|.*(-00))'   # a tree on fiscal year roots keeps the FY elements
BASE_MONTH_REGEX = '^\\d{4}-(0[1-9]|1[0-2])$'   # the 12 base months of a year, never its quarters (yyyy-Qn) or special periods
QUARTER_RX = re.compile(r'^(?:FY)?\d{4}-Q[1-4]$')
MONTH_RX = re.compile(r'^\d{4}-(0[1-9]|1[0-2])$')
ENTITY_REGEX = '^((?!~|Unassigned).)*$'
FMT_MK = '"[>=1000000000]#,##0.00,,,""B"";[<=-1000000000]#,##0.00,,,""B"";[>=1000000]#,##0.00,,""M"";[<=-1000000]#,##0.00,,""M"";[>=1000]#,##0.00,""K"";[<=-1000]#,##0.00,""K"";#,##0.00"'
FMT_MK_COUNT = FMT_MK[:-len('#,##0.00"')] + '#,##0"'   # 3.0.0 (A14): a count (Units, Quantity, FTE) - 338, not 338.00
# 3.0.0 (import + console test 2026-11-30, the "report does not close" field note): a Button with NO icon object in its style makes
# Jedox crash on open (clsRef.create: reading 'align' of undefined) and the tab can never close (reading 'destroy').
# Every Designer-saved canvas Button carries one. A navigation button keeps it as an invisible 1x1 image (no icon shown).
BLANK_ICON_PNG = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAAC0lEQVR4nGNgAAIAAAUAAXpeqz8AAAAASUVORK5CYII='
BLANK_ICON = {'width': 1, 'height': 1, 'payload': BLANK_ICON_PNG, 'img_type': 'image/png', 'align': 'left', 'gap': 0,
              'originalWidth': 1, 'originalHeight': 1}
POS, NEG, NEU = '#16A34A', '#DC2626', '#F59E0B'


def colnum(c):
    n = 0
    for ch in c: n = n * 26 + ord(ch) - 64
    return n


class Book:
    """An unzipped .wss: parts as text, sheet name -> (sheet part, embedding part)."""
    def __init__(self, path):
        z = zipfile.ZipFile(path); self.infos = z.infolist()
        self.f = {i.filename: (z.read(i.filename).decode('utf8') if i.filename.endswith(('.xml', '.rels')) else z.read(i.filename)) for i in self.infos}
        self._map()

    def _map(self):
        self.sheets, self.order = {}, []
        wb, rels = self.f['xl/workbook.xml'], self.f['xl/_rels/workbook.xml.rels']
        for s in re.findall(r'<sheet [^>]*/>', wb):
            nm = html.unescape(re.search(r'name="([^"]*)"', s).group(1)); rid = re.search(r'r:id="([^"]*)"', s).group(1)
            tgt = re.search(r'Target="([^"]*)"', re.search(r'<Relationship [^>]*Id="%s"[^>]*/>' % rid, rels).group(0)).group(1)
            n = re.search(r'sheet(\d+)\.xml', tgt).group(1)
            self.sheets[nm] = ('xl/worksheets/sheet%s.xml' % n, 'xl/embeddings/embeddedObjectsheet%s.xml' % n); self.order.append(nm)

    def save(self, path):
        zo = zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED)
        names = [i.filename for i in self.infos]
        for fn in names + [f for f in self.f if f not in names]:
            if fn not in self.f: continue
            d = self.f[fn]; zo.writestr(fn, d.encode('utf8') if isinstance(d, str) else d, compress_type=zipfile.ZIP_DEFLATED)
        zo.close()

    # ---- elements
    def find_el(self, sheet, name):
        e = self.sheets[sheet][1]
        for el in re.findall(r'<worksheet_element>.*?</worksheet_element>', self.f.get(e, ''), re.S):
            for k in ('formel_name', 'kpi_name', 'dchart_name', 'widget_name', 'frame_name', 'img_name', 'name', 'id'):
                m = re.search(r'key="%s"><vt_value><vt_string>([^<]*)</vt_string>' % k, el)
                if m and html.unescape(m.group(1)) == name: return e, el
        raise KeyError('%s on sheet %s' % (name, sheet))

    def get_prop(self, sheet, name, key):
        _, el = self.find_el(sheet, name)
        m = re.search(r'<wse_property key="%s(?:\?[^"]*)?"><vt_value><vt_(?:string|number|bool)>(.*?)</vt_' % re.escape(key), el, re.S)
        return html.unescape(m.group(1)) if m else None

    def del_prop(self, sheet, name, key):
        """Remove one property (key matched up to '?'); no-op when it is absent."""
        e, el = self.find_el(sheet, name)
        new = re.sub(r'<wse_property key="%s(?:\?[^"]*)?"><vt_value>.*?</vt_value></wse_property>' % re.escape(key), '', el, flags=re.S)
        if new != el: self.f[e] = self.f[e].replace(el, new, 1)

    def set_prop(self, sheet, name, key, value=None, merge=None):
        """Set one property (key matched up to '?'). merge: dict merged into a JSON value. Formula-aware for FKEYS."""
        e, el = self.find_el(sheet, name)
        m = re.search(r'(<wse_property key=")(%s)((?:\?[^"]*)?)("><vt_value><vt_(string|number|bool)>)(.*?)(</vt_\5>)' % re.escape(key), el, re.S)
        if merge is not None:
            d = json.loads(html.unescape(m.group(6))) if m else {}
            d.update(merge); value = json.dumps(d, separators=(',', ':'), ensure_ascii=False)
        value = str(value)
        suffix = m.group(3) if m else ''
        if key in FKEYS:
            if value.startswith('='): suffix = suffix or '?=f:l'
            elif suffix: value = '="%s"' % value.replace('"', '""')
        v = html.escape(value, quote=False)
        if m:
            new = el[:m.start()] + m.group(1) + key + suffix + m.group(4) + v + m.group(7) + el[m.end():]
        else:
            new = el.replace('<wse_properties>', '<wse_properties><wse_property key="%s%s"><vt_value><vt_string>%s</vt_string></vt_value></wse_property>' % (key, suffix, v), 1)
        self.f[e] = self.f[e].replace(el, new, 1)

    # ---- sheet cells (geometry only)
    def range_px(self, sheet, rng):
        x = self.f[self.sheets[sheet][0]]
        a, c = rng.replace('$', '').lstrip('=').split(':')
        c1, r1 = re.match(r'([A-Z]+)(\d+)', a).groups(); c2, r2 = re.match(r'([A-Z]+)(\d+)', c).groups()
        cols = re.findall(r'<col [^>]*/>', x); fp = re.search(r'<sheetFormatPr[^>]*>', x)
        fp = fp.group(0) if fp else ''
        dw = float(re.search(r'defaultColWidth="([\d.]+)"', fp).group(1)) if 'defaultColWidth' in fp else 9.140625
        dh = float(re.search(r'defaultRowHeight="([\d.]+)"', fp).group(1)) if 'defaultRowHeight' in fp else 15
        w = 0
        for cc in range(colnum(c1), colnum(c2) + 1):
            ww, hid = dw, False
            for cl in cols:
                if int(re.search(r'min="(\d+)"', cl).group(1)) <= cc <= int(re.search(r'max="(\d+)"', cl).group(1)):
                    ww = float(re.search(r'width="([\d.]+)"', cl).group(1)); hid = 'hidden="true"' in cl
            if not hid: w += ww * 7
        h = 0
        for r in range(int(r1), int(r2) + 1):
            m = re.search(r'<row [^>]*?r="%d"[^>]*>' % r, x)
            if m and 'hidden="true"' in m.group(0): continue
            hh = re.search(r' ht="([\d.]+)"', m.group(0)) if m else None
            h += (float(hh.group(1)) if hh else dh) * 4 / 3
        return int(round(w)), int(round(h))


# ------------------------------------------------------------------ filters
def _gendata(db, dim, structural=(), text=(), basic=(), alias=None, sorting="1;0;;0;;0;0;;"):
    return json.dumps([["localhost", db, dim, "", 0, [True, "$rngDB", "localhost/" + db]],
                       {"subset": {"sorting": [sorting], "basic": list(basic), "structural": list(structural), "text": list(text),
                                   "field": [], "data": [], "dimension": dim, "indent": "1", "alias1": alias, "alias2": None}}, 0],
                      separators=(',', ':'), ensure_ascii=False)


def _combo(b, sheet, name, var, dsrc, gd, default):
    b.set_prop(sheet, name, 'dsrc', dsrc); b.set_prop(sheet, name, '_gendata', gd)
    b.set_prop(sheet, name, 'data', merge={"srctype": "subset", "tvar": var, "tnamedrange": "", "selval": default, "selpath": "/root/%s" % default})
    b.set_prop(sheet, name, 'trgt', '=@' + var)


LEVEL_NAMES = {'year-quarter-month': ['year', 'quarter', 'month'], 'year-month': ['year', 'month'],
               'year-quarter': ['year', 'quarter'], 'year': ['year']}


def _time_list(d):
    """the element list of the time dimension in a schema dict ({"Month": [...], ...}), or None."""
    for k, v in d.items():
        if isinstance(v, list) and k.lower() in ('month', 'months', 'period', 'time', 'monat', 'zeit', 'periode', 'mois', 'mes', 'mese', 'maand'):
            return v
    for v in d.values():
        if isinstance(v, list) and any(isinstance(e, str) and (MONTH_RX.match(e) or QUARTER_RX.match(e)) for e in v):
            return v
    import wss_time   # 2.0.0: any naming (Jan 2026, Q1 2026, 01.2026 ...) - the dimension may be called Time, Periode ...
    for v in d.values():
        if isinstance(v, list) and len(v) >= 4:
            p = wss_time.detect(v)
            if p and (p.get('month') or p.get('quarter')): return v
    return None


TIME_DIM, VERSION_DIM = ['Month'], ['Version']   # 2.0.0: set from the schema by month_levels()
TIME_PATTERN = [None]   # 2.0.0: the naming detected by the last month_levels() on an element list (wss_time.detect)


def month_levels(src):
    """The levels of the Month dimension, decided from the live schema or a plan, never guessed:
    src = 'year-quarter-month' | 'year-month' | ... | an element list | a schema dict {"Month": [...]} | a report plan.json
    (its "schema") | a model plan.json from build-model (its "time": "levels" / TimeEditorConf LEVELTYPE).
    Returns ['year', 'quarter', 'month'], ['year', 'month'], ... or None when src does not say."""
    if src is None: return None
    if isinstance(src, str):
        k = src.strip().lower().replace(' ', '').replace('›', '-').replace('>', '-').replace('–', '-')
        return list(LEVEL_NAMES[k]) if k in LEVEL_NAMES else None
    if isinstance(src, (list, tuple)):
        els = [str(e) for e in src]
        import wss_time   # 2.0.0: the levels come from the detected naming, never from the ISO shape alone
        p = wss_time.detect(els)
        TIME_PATTERN[0] = p if p and not p.get('unknown') else None
        if p and not p.get('unknown'): return list(p['levels'])
        if p and p.get('unknown'): return None
        if not any(MONTH_RX.match(e) or QUARTER_RX.match(e) or re.fullmatch(r'\d{4}', e) for e in els): return None
        q = any(QUARTER_RX.match(e) and not e.startswith('FY') for e in els); m = any(MONTH_RX.match(e) for e in els)
        return ['year'] + (['quarter'] if q else []) + (['month'] if m else [])
    if isinstance(src, dict):
        t = src.get('time') if isinstance(src.get('time'), dict) else None
        if t:
            if isinstance(t.get('levels'), list) and t['levels']: return [str(x).lower() for x in t['levels']]
            conf = t.get('conf')
            try: conf = json.loads(conf) if isinstance(conf, str) else conf
            except ValueError: conf = None
            if isinstance(conf, dict) and conf.get('LEVELTYPE'): return month_levels(str(conf['LEVELTYPE']).lower())
        if isinstance(src.get('month_levels'), (str, list)): return month_levels(src['month_levels'])
        sch = src.get('schema') if isinstance(src.get('schema'), dict) else src
        tl = _time_list(sch)
        for k_, v_ in sch.items():   # 2.0.0: the real dimension names (Time, Periode, Scenario ...), never assumed
            if v_ is tl and tl is not None: TIME_DIM[0] = k_
            if isinstance(v_, list) and re.fullmatch(r'(?i)versions?|scenarios?|szenario|version_?type|plan_?version', k_): VERSION_DIM[0] = k_
        if isinstance(src.get('time_dim'), str): TIME_DIM[0] = src['time_dim']
        if isinstance(src.get('version_dim'), str): VERSION_DIM[0] = src['version_dim']
        return month_levels(tl) if tl is not None else None
    return None


def wss_time_is_iso():
    import wss_time
    return wss_time.is_iso(TIME_PATTERN[0])


def month_path(value, levels):
    """The tree path of a Month element under its year root: 2026 -> [2026]; 2026-Q2 -> [2026, 2026-Q2];
    2026-06 -> [2026, 2026-Q2, 2026-06] on Year > Quarter > Month, [2026, 2026-06] on Year > Month. None when it
    cannot be told (a month without known levels, a fiscal month)."""
    v = str(value or '').strip()
    if TIME_PATTERN[0] and not wss_time_is_iso():   # 2.0.0: a non-ISO model (Jan 2026 / Q1 2026) builds its own path
        import wss_time
        return wss_time.path(TIME_PATTERN[0], v)
    if re.fullmatch(r'(FY)?\d{4}', v): return [v]
    if QUARTER_RX.match(v): return [v[:-3], v]
    if MONTH_RX.match(v) and levels:
        return [v[:4]] + (['%s-Q%d' % (v[:4], (int(v[5:7]) - 1) // 3 + 1)] if 'quarter' in levels else []) + [v]
    return None


def _is_year(v):
    import wss_time
    p = TIME_PATTERN[0]
    r = wss_time.parse(p, v) if p else None
    return bool(r and r[0] in ('year', 'fiscal'))


def _is_period(v):
    import wss_time
    p = TIME_PATTERN[0]
    r = wss_time.parse(p, v) if p else None
    return bool(r and r[0] in ('month', 'quarter'))


def month_filter(b, db, sheet, name, var, default, roots=('rngPrevYear', 'rngActualYear', 'rngPlanningYear'), levels=None, hide_r12=None, regex=None, path=None):
    """Display reports: year roots (from Parameter names) with their tree below - Year > Quarter > Month or Year > Month,
    as the dimension is built - no All Months, the regex hides YTD / YTG / fiscal / ~ / -00 elements, never quarters.
    A default on fiscal years (FY2026) keeps the FY tree. Returns NOTE lines."""
    notes = []
    if QUARTER_RX.match(str(default)) and levels and 'quarter' not in levels:
        raise ValueError('default %s is a quarter, but the Month dimension has no quarter level (%s)' % (default, ' > '.join(levels)))
    rx = MONTH_REGEX_FISCAL if str(default).startswith('FY') else MONTH_REGEX
    if hide_r12 is None: hide_r12 = bool((TIME_PATTERN[0] or {}).get('r12'))   # wss_edit.py: the --month-levels plan says it
    if hide_r12: rx = rx.replace('^(?!', '^(?!.*[Rr]12$|', 1)   # 3.0.0 (A16): a model with rolling-12 elements (_R12)
    if regex: rx = regex   # smart grid (2026-12-06): a week model's filter lists its years, halves, quarters and periods only
    hf = ','.join('PALO.HFILTER(%s,0,FALSE,,,,,,,)' % r for r in roots)
    td = TIME_DIM[0]
    _combo(b, sheet, name, var, '=PALO.SUBSET(rngDB,"%s",1,,%s,PALO.TFILTER("%s",1,TRUE),,,,PALO.SORT(1,0,,0,,0,0,,))' % (td, hf, rx),
           _gendata(db, td, ['$"%s";0;FALSE;;;;;;;' % r for r in roots], ['"%s";1;TRUE' % rx]), default)
    path = path or month_path(default, levels)   # path: a week model's selpath from its hierarchy (smart grid, wss_grid.filter_kw)
    if path: b.set_prop(sheet, name, 'data', merge={"selpath": "/root/" + "/".join(path)})
    elif MONTH_RX.match(str(default)) or (TIME_PATTERN[0] and _is_period(default)):
        notes.append('--month-filter: default %s is a month but the Month levels are unknown - selpath /root/%s; give --month-levels '
                     '(year-quarter-month, year-month, or the schema / plan.json) so it runs through the year (and quarter)' % (default, default))
    if not re.fullmatch(r'(FY)?\d{4}', str(default)) and not _is_year(default):
        notes.append('--month-filter: opens on %s - the owner rule (2026-11-12) opens a display report on the current YEAR; a %s default '
                     'only when the user asked for it' % (default, 'quarter' if QUARTER_RX.match(str(default)) else 'month'))
    return notes


def year_filter(b, db, sheet, name, var, listname, default):
    """Planning templates: the years of a Parameter list only."""
    td = TIME_DIM[0]
    _combo(b, sheet, name, var, '=PALO.SUBSET(rngDB,"%s",1,,,,PALO.PICKLIST(%s,3),,,PALO.SORT(1,0,,0,,0,0,,))' % (td, listname),
           _gendata(db, td, basic=['$%s;3' % listname]), default)


def version_filter(b, db, sheet, name, var, versions, default):
    pk = ','.join('"%s"' % v for v in versions)
    vd = VERSION_DIM[0]
    _combo(b, sheet, name, var, '=PALO.SUBSET(rngDB,"%s",1,,,,PALO.PICKLIST({%s},3),,,PALO.SORT(1,0,,0,,0,0,,))' % (vd, pk),
           _gendata(db, vd, basic=['{%s};3' % pk]), default)


def tree_filter(b, db, sheet, name, var, dim, root, default=None, alias='Name', regex=ENTITY_REGEX, dfilter=None):
    """Hierarchy picker from its top element; shows the Name alias (entity names, not codes). dfilter (3.0.0 E2, opt-in):
    a PALO.DFILTER(...) as the 9th PALO.SUBSET argument - only the elements with data."""
    default = default or root
    a = '"%s"' % alias if alias else ''
    _combo(b, sheet, name, var, '=PALO.SUBSET(rngDB,"%s",1,%s,PALO.HFILTER("%s",0,FALSE,,,,,,,),PALO.TFILTER("%s",1,TRUE),,,%s,PALO.SORT(1,4,,0,,0,0,,))' % (dim, a, root, regex, dfilter or ''),
           _gendata(db, dim, ['"%s";0;FALSE;;;;;;;' % root], ['"%s";1;TRUE' % regex], alias=alias, sorting="1;4;;0;;0;0;;"), default)   # consolidation order
    if alias: b.set_prop(sheet, name, 'data', merge={"showalias": True})


# ------------------------------------------------------------------ KPI card
def viewxml(db, cube, dims):
    """dims: [(dim_id, dim_name, 'var'|'el', value)] in cube order. Expressions are XML-escaped (& in basic broke 1.0)."""
    hdr = ''.join('<subset id="%d"><aggr>SUM</aggr></subset>' % i for i in range(len(dims)))
    out = []
    for i, (did, dn, kind, val) in enumerate(dims):
        if kind == 'var':
            out.append('<subsetDef id="%d"><sorting>1;4;;0;;0;1;1;;2</sorting><dimension id="%d" default="false">%s</dimension><vars><var name="%s"/></vars><basic>$"%s";3</basic></subsetDef>'
                       % (i, did, dn, html.escape(val, quote=True), html.escape(val.replace('"', '""'), quote=False)))
        else:
            out.append('<subsetDef id="%d"><sorting>1;4;;0;;0;1;1;;2</sorting><dimension id="%d" default="false">%s</dimension><basic>"%s";3</basic></subsetDef>' % (i, did, dn, html.escape(val, quote=False)))
    return ('<?xml version="1.0" encoding="utf-8" standalone="no"?><view schemaVersion="1.11"><cube type="0">%s</cube><headers>%s</headers><columns/><rows/>%s'
            '<connection>localhost/%s</connection><pathMode>2</pathMode></view>') % (cube, hdr, ''.join(out), db)


def kpi(b, db, sheet, name, spec):
    """spec: {"title","cube","dims":[[id,name],...],"primary":[[kind,value],...],"comparison":[...],"label":"=formula","cost":bool,"format":str}.
    The card prints 'vs <value> <label>' itself, so the label never starts with 'vs'."""
    lbl = spec['label']
    if re.match(r'^="?\s*vs\b', lbl, re.I): raise ValueError('KPI %s: the comparison label must not start with "vs" - the card adds it' % name)
    ids = spec['dims']
    # 1.1.1: a bare name that is no workbook name is a VARIABLE and needs its "@" - without it Jedox reads it as text and the
    # card ignores the filter (import 2026-11-12). Workbook names (rngForecast) stay bare: that is the named-range binding.
    names = set(re.findall(r'<definedName [^>]*name="([^"]+)"', b.f['xl/workbook.xml']))
    for key in ('primary', 'comparison'):
        spec[key] = [[k, ('@' + v if k == 'var' and re.match(r'^\w+$', v) and v not in names else v)] for k, v in spec[key]]
    b.set_prop(sheet, name, 'prim_viewxml', viewxml(db, spec['cube'], [(i, n, k, v) for (i, n), (k, v) in zip(ids, spec['primary'])]))
    b.set_prop(sheet, name, 'com1_viewxml', viewxml(db, spec['cube'], [(i, n, k, v) for (i, n), (k, v) in zip(ids, spec['comparison'])]))
    b.set_prop(sheet, name, 'title', '="%s"' % spec['title'].upper())
    b.set_prop(sheet, name, 'com1_lbl', lbl)
    fmt = spec.get('format', FMT_MK)
    b.set_prop(sheet, name, 'dsrc', '=KPIDATA(1,PALO.VIEW.TABLEXML(rngDB,"%s",SELF("prim_viewxml")),%s,{PALO.VIEW.TABLEXML(rngDB,"%s",SELF("com1_viewxml")),13,"0.0%%"})' % (spec['cube'], fmt, spec['cube']))
    st = json.loads(b.get_prop(sheet, name, 'style') or '{}')
    up, dn = (NEG, POS) if spec.get('cost') else (POS, NEG)
    th = {"greaterThan": up, "lessThan": dn, "equals": NEU}
    st.setdefault('font', {}).setdefault('title', {})['color'] = '#6E7881'; st['font'].setdefault('comparison', {})['color'] = '#6E7881'
    st.setdefault('indicator', {})['themes'] = th
    for c in st.get('comparisons', {}).values(): c.setdefault('indicator', {})['themes'] = th
    b.set_prop(sheet, name, 'style', json.dumps(st, separators=(',', ':'), ensure_ascii=False))


def set_text(b, sheet, name, key, value):
    """--set-text: the formula-aware key, plus a Label's data.text, which Jedox shows INSTEAD of the text key when both exist
    (copied skeleton titles kept "Monthly Revenue Breakdown" on screen - import 2026-11-12).
    3.0.0 (field notes, 2026-11-30): a Button's label lives in ONE place, as Designer saves it - a plain text in
    data.label (no label key), a formula in label?=f:l (no data.label). Both at once conflict: Jedox shows data.label."""
    if key == 'label' and b.get_prop(sheet, name, 'formel_type') == 'Button':
        d = b.get_prop(sheet, name, 'data')
        try: dj = json.loads(d) if d else {}
        except ValueError: dj = {}
        if not isinstance(dj, dict): dj = {}
        if str(value).startswith('='):
            b.set_prop(sheet, name, 'label', value); dj.pop('label', None)
        else:
            b.del_prop(sheet, name, 'label'); dj['label'] = str(value)
        b.set_prop(sheet, name, 'data', json.dumps(dj, separators=(',', ':'), ensure_ascii=False))
        return
    b.set_prop(sheet, name, key, value)
    if key != 'text': return
    d = b.get_prop(sheet, name, 'data')
    try: dj = json.loads(d) if d else None
    except ValueError: dj = None
    if isinstance(dj, dict) and 'text' in dj:
        if str(value).startswith('='): dj.pop('text')
        else: dj['text'] = value
        b.set_prop(sheet, name, 'data', json.dumps(dj, separators=(',', ':'), ensure_ascii=False))


# ------------------------------------------------------------------ dcharts (1.1.1)
LEGEND_POS = {'bottom': -4107, 'right': -4152, 'top': -4160, 'left': -4131}


def _range_shape(src):
    m = re.findall(r'\$?([A-Z]+)\$?(\d+)', src.split('!')[-1])
    (c1, r1), (c2, r2) = (m[0], m[-1]) if m else (('A', '1'), ('A', '1'))
    return int(r2) - int(r1) + 1, colnum(c2) - colnum(c1) + 1


def chart(b, sheet, name, spec):
    """Bind a dchart in ONE call: data range (dsrc AND props Source), series colours, legend, axis unit, labels.
    spec: {"source":"=Chart!$B$3:$N$8", "colors":["#20355F",...], "color_by_point":false, "legend":"bottom|right|top|left|none",
           "unit":"M|K|", "decimals":1, "labels":false, "plot_by":1|2 (optional)}.
    Series count follows Jedox GroupBy "auto" (measured 2026-11-12): the SHORTER side of the block holds the series, the first
    row / column the labels. A block with one value column is ONE series - one colour per bar needs "color_by_point":true."""
    src = spec['source'] if spec['source'].startswith('=') else '=' + spec['source']
    p = json.loads(b.get_prop(sheet, name, 'props') or '{}')
    p.setdefault('SourceData', {}).setdefault('General', {})['Source'] = src
    rows, cols = _range_shape(src)
    by_rows = rows <= cols                   # auto: series along the shorter side
    n_series, n_points = (rows - 1, cols - 1) if by_rows else (cols - 1, rows - 1)
    n_series, n_points = max(n_series, 1), max(n_points, 1)
    lg = spec.get('legend', 'bottom')
    if lg == 'none' or spec.get('color_by_point'): p.setdefault('Legend', {})['General'] = {'HasLegend': False}
    else: p.setdefault('Legend', {}).setdefault('General', {}).update({'HasLegend': True, 'IncludeInLayout': True, 'Position': LEGEND_POS.get(lg, -4107)})
    for ax in (p.get('Axes', {}).get('Vertical') or []):
        ax.setdefault('Number', {}).update({'Unit': spec.get('unit', 'M'), 'DecimalPlaces': spec.get('decimals', 1), 'HasSeparator': True, 'Type': 'number'})
    if 'labels' in spec:
        for se in p.get('Series') or []: se.setdefault('Labels', {})['HasLabels'] = bool(spec['labels'])
    sa = p.setdefault('ChartArea', {}).setdefault('SizePosition', {})
    if '@' in str(sa.get('frm', '')): sa['frm'] = '=TRUE'
    b.set_prop(sheet, name, 'props', json.dumps(p, separators=(',', ':'), ensure_ascii=False))
    b.set_prop(sheet, name, 'dsrc', src)
    if spec.get('plot_by'): b.set_prop(sheet, name, 'plot_by', str(spec['plot_by']))
    cl = spec.get('colors') or []
    hc = json.loads(b.get_prop(sheet, name, 'diff_hc_conf') or '{}')
    for k in ('height', 'width'): (hc.get('chart') or {}).pop(k, None)   # a fixed Highcharts size overrides the layout
    if spec.get('color_by_point'):
        hc['series'] = [{'colorByPoint': True, 'colors': cl, 'data': [None] * n_points}]
        hc['legend'] = {'enabled': False}
    elif cl:
        hc['series'] = [{'color': cl[i % len(cl)], 'data': [None] * n_points} for i in range(n_series)]
    b.set_prop(sheet, name, 'diff_hc_conf', json.dumps(hc, separators=(',', ':'), ensure_ascii=False))


# ------------------------------------------------------------------ frames around DynaRange tables
def fit_frame(b, sheet, frame, header, template_row, rows):
    """header 'AM40:BC42' (column span = table columns), template_row 43 - or a template of several rows '43:45'
    (3.0.0, A9: a two-row template, stacked DynaRanges; one row was assumed and the frame ended inside the template) -,
    rows = sheet rows shown when expanded. The frame covers the header, the whole template and one spare row."""
    a, z = header.replace('$', '').split(':')
    c1 = re.match(r'([A-Z]+)', a).group(1); c2 = re.match(r'([A-Z]+)', z).group(1)
    t = str(template_row).replace('$', '').split(':')
    t1, t2 = int(t[0]), int(t[-1])
    if t2 < t1: t1, t2 = t2, t1
    b.set_prop(sheet, frame, 'lctn', '=$%s$%s:$%s$%d' % (c1, re.search(r'\d+', a).group(0), c2, t2 + 1))
    b.set_prop(sheet, frame, 'pos_offsets', '[0,0,0,0]')
    hw, hh = b.range_px(sheet, header)
    from wss_layout import frame_card_h   # Round B (R20): the one frame height rule (header + rows shown | one spare row)
    if t1 == t2:
        rw, rh = b.range_px(sheet, '%s%d:%s%d' % (c1, t1, c2, t1))
        w, h = hw, frame_card_h(hh + int(rows) * rh, rh, edge=0, min_h=0)
    else:   # the rows shown at the template's average row height, plus the spare row (as high as the template's last row)
        _, th = b.range_px(sheet, '%s%d:%s%d' % (c1, t1, c2, t2))
        _, lh = b.range_px(sheet, '%s%d:%s%d' % (c1, t2, c2, t2))
        w, h = hw, frame_card_h(hh + int(round(int(rows) * th / float(t2 - t1 + 1))), lh, edge=0, min_h=0)
    b.set_prop(sheet, frame, 'size', '[%d,%d]' % (w, h))
    return w, h


# ------------------------------------------------------------------ sheets
def sync_hidesheet(b):
    wb = b.f['xl/workbook.xml']
    hidden = [html.unescape(re.search(r'name="([^"]*)"', s).group(1)) for s in re.findall(r'<sheet [^>]*/>', wb) if 'state="hidden"' in s]
    e = 'xl/embeddings/embeddedObjectWorkbook.xml'
    if e in b.f:
        b.f[e] = re.sub(r'(<wse_property key="sheets"><vt_value><vt_string>)(.*?)(</vt_string>)',
                        lambda m: m.group(1) + html.escape(json.dumps(hidden, ensure_ascii=False, separators=(',', ':')), quote=False) + m.group(3), b.f[e])


def drop_sheets(b, names):
    wb, rels, ct = b.f['xl/workbook.xml'], b.f['xl/_rels/workbook.xml.rels'], b.f['[Content_Types].xml']
    idx = {nm: i for i, nm in enumerate(b.order)}; drop = sorted(idx[n] for n in names)
    for n in names:
        s = next(s for s in re.findall(r'<sheet [^>]*/>', wb) if html.unescape(re.search(r'name="([^"]*)"', s).group(1)) == n)
        rid = re.search(r'r:id="([^"]*)"', s).group(1)
        wb = wb.replace(s, ''); rels = re.sub(r'<Relationship [^>]*Id="%s"[^>]*/>' % rid, '', rels)
        sp, ep = b.sheets[n]; num = re.search(r'sheet(\d+)\.xml', sp).group(1)
        for p in (sp, 'xl/worksheets/_rels/sheet%s.xml.rels' % num, ep):
            b.f.pop(p, None); ct = re.sub(r'<Override [^>]*PartName="/%s"[^>]*/>' % re.escape(p), '', ct)
    keep = [i for i in range(len(b.order)) if i not in drop]; remap = {o: n for n, o in enumerate(keep)}
    def dn(m):
        s = m.group(0); li = re.search(r'localSheetId="(\d+)"', s)
        if li:
            o = int(li.group(1))
            if o in drop: return ''
            s = s.replace(li.group(0), 'localSheetId="%d"' % remap[o])
        body = html.unescape(re.sub(r'<[^>]+>', '', s))
        if any(re.search(r"(^|[=,(\s])'?%s'?!" % re.escape(n), body) for n in names): return ''
        return s
    b.f['xl/workbook.xml'] = re.sub(r'<definedName [^>]*>.*?</definedName>|<definedName [^>]*/>', dn, wb, flags=re.S)
    b.f['xl/_rels/workbook.xml.rels'] = rels; b.f['[Content_Types].xml'] = ct
    b._map(); renumber(b); sync_hidesheet(b)


def renumber(b):
    """sheetN.xml / embeddedObjectsheetN.xml / rIdN / sheetId N = tab position N, no gaps (a gap = Jedox load failure)."""
    wb, rels, ct = b.f['xl/workbook.xml'], b.f['xl/_rels/workbook.xml.rels'], b.f['[Content_Types].xml']
    sheets = re.findall(r'<sheet [^>]*/>', wb)
    other = [r for r in re.findall(r'<Relationship [^>]*/>', rels) if '/worksheet"' not in r]
    ren, new_sheets, new_rels = {}, [], []
    for i, s in enumerate(sheets, 1):
        nm = html.unescape(re.search(r'name="([^"]*)"', s).group(1)); sp, ep = b.sheets[nm]; n = re.search(r'sheet(\d+)\.xml', sp).group(1)
        ren['xl/worksheets/sheet%s.xml' % n] = 'xl/worksheets/sheet%d.xml' % i
        ren['xl/worksheets/_rels/sheet%s.xml.rels' % n] = 'xl/worksheets/_rels/sheet%d.xml.rels' % i
        ren['xl/embeddings/embeddedObjectsheet%s.xml' % n] = 'xl/embeddings/embeddedObjectsheet%d.xml' % i
        new_rels.append('<Relationship Id="rId%d" Target="worksheets/sheet%d.xml" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"/>' % (i, i))
        new_sheets.append(re.sub(r'sheetId="\d+"', 'sheetId="%d"' % i, re.sub(r'r:id="[^"]*"', 'r:id="rId%d"' % i, s)))
    for k, r in enumerate(other, len(sheets) + 1): new_rels.append(re.sub(r'Id="[^"]*"', 'Id="rId%d"' % k, r))
    b.f['xl/_rels/workbook.xml.rels'] = re.sub(r'<Relationship [^>]*/>', '', rels).replace('</Relationships>', ''.join(new_rels) + '</Relationships>')
    b.f['xl/workbook.xml'] = re.sub(r'<sheets>.*?</sheets>', lambda m: '<sheets>' + ''.join(new_sheets) + '</sheets>', wb, flags=re.S)
    ct = re.sub(r'<Override [^>]*PartName="/xl/worksheets/sheet\d+\.xml"[^>]*/>', '', ct)
    ct = re.sub(r'<Override [^>]*PartName="/xl/embeddings/embeddedObjectsheet\d+\.xml"[^>]*/>', '', ct)
    b.f['[Content_Types].xml'] = ct.replace('</Types>', ''.join('<Override ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml" PartName="/xl/worksheets/sheet%d.xml"/>' % i for i in range(1, len(sheets) + 1)) + '</Types>')
    old_names = [i.filename for i in b.infos]
    nf = {}
    for fn, d in b.f.items():
        t = ren.get(fn, fn)
        if t.startswith('xl/worksheets/_rels/sheet'):
            num = re.search(r'sheet(\d+)\.xml\.rels', t).group(1)
            d = re.sub(r'embeddedObjectsheet\d+\.xml', 'embeddedObjectsheet%s.xml' % num, d if isinstance(d, str) else d.decode('utf8'))
        nf[t] = d
    order = {}
    for i, fn in enumerate(old_names): order[ren.get(fn, fn)] = i
    b.f = nf
    infos = [zipfile.ZipInfo(fn) for fn in sorted(nf, key=lambda f: order.get(f, 10 ** 6))]
    b.infos = infos; b._map()


def rename_sheet(b, old, new):
    qo = "'%s'" % old if re.search(r'[^A-Za-z0-9_]', old) else old
    qn = "'%s'" % new if re.search(r'[^A-Za-z0-9_]', new) else new
    if '&' in new: raise ValueError('sheet names with & are not allowed: %s' % new)
    for k, v in list(b.f.items()):
        if not isinstance(v, str): continue
        y = v.replace('name="%s"' % html.escape(old), 'name="%s"' % html.escape(new)) if k == 'xl/workbook.xml' else v
        for a, c in ((qo + '!', qn + '!'), ('"sheet":"%s"' % old, '"sheet":"%s"' % new), ('&quot;sheet&quot;:&quot;%s&quot;' % old, '&quot;sheet&quot;:&quot;%s&quot;' % new),
                     ('"id":"%s-' % old.replace(' ', '_'), '"id":"%s-' % new.replace(' ', '_'))):
            y = y.replace(a, c)
        b.f[k] = y
    b._map(); sync_hidesheet(b)


def clean_orphans(b):
    """dropdown cell attributes whose dval element is gone; names 'Managed by form element X' whose element is gone."""
    n = 0
    present = set()
    for nm, (sp, ep) in b.sheets.items():
        v = b.f.get(ep)
        if not isinstance(v, str): continue
        dv = set()
        for el in re.findall(r'<worksheet_element>.*?</worksheet_element>', v, re.S):
            for k in ('formel_name', 'kpi_name', 'dchart_name', 'widget_name', 'frame_name', 'name', 'id'):
                m = re.search(r'key="%s"><vt_value><vt_string>([^<]*)<' % k, el)
                if m: present.add(html.unescape(m.group(1)))
            if '<vt_string>dval</vt_string>' in el:
                m = re.search(r'key="name"><vt_value><vt_string>([^<]*)<', el)
                if m: dv.add(m.group(1))
        def ca(m):
            nonlocal n
            w = re.findall(r'wselName&quot;:&quot;([^&]*)&quot;', m.group(0))
            if w and all(x not in dv for x in w): n += 1; return ''
            return m.group(0)
        b.f[ep] = re.sub(r'<cell_attribute [^>]*>(?:(?!</cell_attribute>).)*?wselName(?:(?!</cell_attribute>).)*?</cell_attribute>', ca, v, flags=re.S)
    def dn(m):
        nonlocal n
        c = re.search(r'comment="Managed by form element ([^"]+)"', m.group(0))
        if c and html.unescape(c.group(1)) not in present: n += 1; return ''
        return m.group(0)
    b.f['xl/workbook.xml'] = re.sub(r'<definedName [^>]*>.*?</definedName>', dn, b.f['xl/workbook.xml'], flags=re.S)
    return n
