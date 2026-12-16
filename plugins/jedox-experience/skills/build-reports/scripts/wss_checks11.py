"""1.1 checks: the failure classes found when the first demo builds were imported into Jedox (2026-11-12).
Each one passed the 1.0 validator with 0 errors and then failed or looked wrong in Jedox."""
import html, json, re, zipfile

FKEYS = ('text', 'label', 'title', 'com1_lbl', 'com2_lbl')


def _els(x):
    for el in re.findall(r'<worksheet_element>.*?</worksheet_element>', x, re.S):
        yield el, {m.group(1): html.unescape(m.group(2)) for m in re.finditer(r'<wse_property key="([^"]+)"><vt_value><vt_(?:string|number|bool)>(.*?)</vt_', el, re.S)}


def _name(p):
    for k in ('formel_name', 'kpi_name', 'dchart_name', 'widget_name', 'frame_name', 'img_name', 'name', 'id'):
        if p.get(k): return p[k]
    return '?'


def _fits(path, frames, c):
    """True for a PLANNING table (a conditional format that unlocks cells on its sheet - the input lock) whose frame range
    (its visible columns) is no wider than the frame on the canvas: the compiler sized it to its card (Round G+J, the
    entry table beside the chart of its effect). A read-only tree table is judged as before."""
    try:
        import wss_ops as O_
        fl = next((l for fs, fn, l, _ in frames if fn == c.get('name') and fs == c.get('sheet')), None)
        if not fl: return False
        bk = O_.Book(path)
        dx = re.findall(r'<dxf>.*?</dxf>|<dxf/>', (re.search(r'<dxfs[^>]*>(.*?)</dxfs>', bk.f.get('xl/styles.xml', ''), re.S) or [None, ''])[1], re.S)
        sx = bk.f[bk.sheets[c.get('sheet')][0]]
        unlock = any(int(i) < len(dx) and re.search(r'<protection locked="(?:false|0|true|1)"', dx[int(i)]) for i in re.findall(r'<cfRule [^>]*dxfId="(\d+)"', sx))   # 12-07: the lock rule (locked="true") is the same planning lock
        return bool(unlock) and bk.range_px(c.get('sheet'), fl)[0] <= int(c.get('width') or 0)
    except Exception:
        return False


def check(path, err, warn, display_report=True):
    z = zipfile.ZipFile(path)
    rd = lambda n: z.read(n).decode('utf8', 'ignore')
    wb = rd('xl/workbook.xml'); rels = rd('xl/_rels/workbook.xml.rels')
    sheets = []
    for s in re.findall(r'<sheet [^>]*/>', wb):
        nm = html.unescape(re.search(r'name="([^"]*)"', s).group(1)); rid = re.search(r'r:id="([^"]*)"', s).group(1)
        t = re.search(r'Target="([^"]*)"', re.search(r'<Relationship [^>]*Id="%s"[^>]*/>' % rid, rels).group(0)).group(1)
        sheets.append((nm, int(re.search(r'sheet(\d+)\.xml', t).group(1)), 'state="hidden"' in s))
    # 1 part numbering gap -> "Backend is unable to load selected workbook"
    nums = [n for _, n, _ in sheets]
    if nums != list(range(1, len(nums) + 1)):
        err.append('sheet parts are numbered %s, not 1..%d in tab order - Jedox refuses such a file ("Backend is unable to load '
                   'selected workbook"); remove sheets only with wss_edit.py --drop-sheet (it renumbers)' % (nums, len(nums)))
    # 2 hidden-sheet list must name real sheets (and all hidden ones)
    wbe = 'xl/embeddings/embeddedObjectWorkbook.xml'
    if wbe in z.namelist():
        m = re.search(r'key="sheets"><vt_value><vt_string>(.*?)</vt_string>', rd(wbe), re.S)
        if m:
            try: listed = json.loads(html.unescape(m.group(1)))
            except ValueError: listed = []
            names = {n for n, _, _ in sheets}
            gone = [x for x in listed if x not in names]
            if gone: err.append('the hidden-sheet list names sheet(s) that do not exist: %s - rename sheets only with --rename-sheet' % ', '.join(gone))
            miss = [n for n, _, h in sheets if h and n not in listed]
            if miss: warn.append('hidden sheet(s) missing from the hidden-sheet list: %s (wss_edit.py syncs it)' % ', '.join(miss))
    # per element checks
    frames, dyna, combos, filter_order = [], [], [], []
    wbnames = set(re.findall(r'<definedName [^>]*name="([^"]+)"', wb))
    for nm, num, _ in sheets:
        e = 'xl/embeddings/embeddedObjectsheet%d.xml' % num
        if e not in z.namelist(): continue
        x = rd(e)
        for el, p in _els(x):
            t = p.get('type?ro')
            # 3 formula stored in a plain text key -> shown literally (=rngTitle, ="EBIT")
            for k in FKEYS:
                if k in p and p[k].startswith('=') and len(p[k]) > 1:
                    err.append('%s "%s" on %s: %s holds a formula in a plain-text key - Jedox shows "%s" literally; use the '
                               'formula key %s?=f:l (wss_edit.py --set-text does it)' % (t, _name(p), nm, k, p[k][:40], k))
            # 4 KPI comparison label starting with "vs" -> "vs 154.93M vs Actual 2025"
            for k, v in p.items():
                if k.startswith('com') and '_lbl' in k and re.match(r'^="\s*vs\b', v, re.I):
                    err.append('KPI %s: comparison label %s starts with "vs" - the card already prints "vs <value>"' % (_name(p), v[:40]))
            # 1.1.1 (import 2026-11-12) a KPI variable without "@" is read as TEXT - the card ignores the filter, both values
            # come out equal (0.0 %) and wrong
            if t == 'kpi':
                for k, v in p.items():
                    if not k.endswith('_viewxml'): continue
                    for var in re.findall(r'<var name="([^"]*)"', v):
                        if re.match(r'^\w+$', var) and var not in wbnames:
                            err.append('KPI %s: %s reads "%s", which is no workbook name and has no "@" - Jedox treats it as text, so the card ignores the '
                                       'filter (both values equal, 0.0 %%); write "@%s" (wss_edit.py --kpi adds it)' % (_name(p), k, var, var))
            # 1.1.1 a dchart plots props Source; dsrc alone does not move it
            if t == 'dchart':
                try: srcp = json.loads(p.get('props', '{}')).get('SourceData', {}).get('General', {}).get('Source', '')
                except ValueError: srcp = ''
                ds = next((v for k, v in p.items() if k.startswith('dsrc')), '')
                if srcp and ds and srcp.replace('$', '').split('!')[-1] != ds.replace('$', '').split('!')[-1]:
                    err.append('dchart %s on %s: props Source %s differs from dsrc %s - the chart plots a stale range; bind it with '
                               'wss_edit.py --chart' % (_name(p), nm, srcp, ds))
            # 1.1.1 a Label's data.text is shown INSTEAD of its text key: a copied title kept the skeleton's words
            if t == 'formel' and p.get('formel_type?ro') == 'Label':
                try: dt = json.loads(p.get('data', '{}')).get('text')
                except (ValueError, AttributeError): dt = None
                tk = next((v for k, v in p.items() if k == 'text' or k.startswith('text?')), None)
                if dt and tk is not None and dt.strip() != tk.strip().strip('="'):
                    err.append('Label %s on %s shows "%s" (data.text), not its text "%s" - set texts with wss_edit.py --set-text, which replaces both'
                               % (_name(p), nm, dt.strip()[:40], tk[:40]))
            if t == 'frame': frames.append((nm, _name(p), p.get('lctn?=f&f:d&f:f=7') or p.get('lctn?=f&amp;f:d&amp;f:f=7') or '', p.get('pos_offsets', '')))
            if t == 'hb':
                l = next((v for k, v in p.items() if k.startswith('lctn')), '')
                try: hb = json.loads(p.get('hbdata', '{}'))
                except ValueError: hb = {}
                tree = bool(hb.get('indent')) and bool(hb.get('drill')) and int(hb.get('level') or 1) >= 2 and int(hb.get('dir', 0)) == 0
                dyna.append((nm, _name(p), l, tree))
            if t == 'formel' and p.get('formel_type?ro') == 'ComboBox' and '<vt_string>canvas</vt_string>' in x:
                combos.append((nm, _name(p), p.get('dsrc?=f', ''), p.get('data', '')))
        for k, v in re.findall(r'<wse_property key="(lctn[^"]*)"><vt_value><vt_string>([^<]*)', x):
            pass
    # 5 frame ending on a DynaRange template row -> the table never grows (one row shows)
    def rows(r):
        m = re.findall(r'\$?[A-Z]+\$?(\d+)', r)
        return (int(m[0]), int(m[-1])) if m else (None, None)
    for fs, fn, fl, off in frames:
        f1, f2 = rows(fl)
        for ds, dn, dl, _t in dyna:
            d1, d2 = rows(dl)
            if fs == ds and f1 and d1 and f1 <= d1 <= f2 and f2 == d2:
                err.append('frame %s ends on the template row of %s (row %d): the DynaRange inserts its rows BELOW the frame, so only '
                           'one row shows - end the frame one row lower (wss_edit.py --fit-frame)' % (fn, dn, d2))
        # (skeleton frames use pos_offsets on purpose to crop their gutters; --fit-frame resets them when it moves the range)
    # 6 Month filter: flat leaf list / All Months root in a display report
    for cs, cn, dsrc, data in combos:
        if not re.search(r'PALO\.SUBSET\([^,]*,\s*"Month"', dsrc): continue
        try: tv = json.loads(data).get('tvar', '')
        except ValueError: tv = ''
        if 'HFILTER' not in dsrc and 'PICKLIST' not in dsrc:
            err.append('ComboBox %s lists every Month element flat (no year parents) - use --month-filter (reports) or --year-filter (planning)' % cn)
        elif re.search(r'HFILTER\("All Months"', dsrc) and display_report and 'PICKLIST' not in dsrc:
            warn.append('ComboBox %s starts at "All Months" - reports show the three year parents (previous, current, budget year) only' % cn)
    # 7 canvas: filter order, Budget-first, readable names, tables not squeezed beside other panels
    cname = {}
    for cs, cn, dsrc, data in combos: cname[(cs, cn)] = (dsrc, data)
    dyn_frames = set()
    for fs, fn, fl, off in frames:
        f1, f2 = rows(fl)
        if any(ds == fs and tr and f1 and rows(dl)[0] and f1 <= rows(dl)[0] <= (f2 or 0) for ds, dn, dl, tr in dyna): dyn_frames.add(fn)
    for nm, num, _ in sheets:
        e = 'xl/embeddings/embeddedObjectsheet%d.xml' % num
        if e not in z.namelist(): continue
        gm = re.search(r'key="grid"><vt_value><vt_string>(.*?)</vt_string>', rd(e), re.S)
        if not gm: continue
        try: grid = json.loads(html.unescape(gm.group(1)))
        except ValueError: continue
        def leaves(n):
            out = []
            for c in n.get('cells', []):
                out += [c] if c.get('type') == 'cell' else leaves(c)
            return out
        allc = leaves(grid)
        cb = [c for c in allc if c.get('kind') == 'ComboBox']
        month_like = lambda c: re.search(r'"Month"', cname.get((nm, c.get('name')), ('', ''))[0] or '')
        version_like = lambda c: re.search(r'"Version"', cname.get((nm, c.get('name')), ('', ''))[0] or '')
        # B1 (user 2026-12-07): "Version before Month must be possible" - the Version ComboBox right before the Month one is fine
        if cb and not month_like(cb[0]) and any(month_like(c) for c in cb) and not (len(cb) > 1 and version_like(cb[0]) and month_like(cb[1])):
            warn.append('canvas %s: the first filter is %s - the Month ComboBox comes first (every skeleton), then Version, Comparison' % (nm, cb[0].get('name')))
        for c in cb:
            dsrc, data = cname.get((nm, c.get('name')), ('', ''))
            try: d = json.loads(data or '{}')
            except ValueError: d = {}
            if re.search(r'"Version"', dsrc) and d.get('tvar') in ('varVersion',) and d.get('selval') not in (None, '', 'Budget'):
                warn.append('ComboBox %s opens on %s - Version opens on Budget unless the user said otherwise' % (c.get('name'), d.get('selval')))
            if re.search(r'"Legal Entity"', dsrc) and not re.search(r'"Legal Entity",\s*1,\s*\{?"Name"', dsrc):
                warn.append('ComboBox %s shows Legal Entity codes - show the Name alias (--tree-filter)' % c.get('name'))
        for band in grid.get('cells', []):
            comps = [c for c in leaves(band) if c.get('kind') in ('frame', 'widget', 'dchart')]
            for c in comps:
                if c.get('kind') == 'frame' and c.get('name') in dyn_frames and len(comps) > 1 and int(c.get('width') or 0) < 1000:
                    if _fits(path, frames, c): continue   # Round G+J: its columns were sized to the card (an entry table beside a chart)
                    warn.append('canvas %s: hierarchy table %s (drillable DynaRange) is squeezed to %s px beside %d other panel(s) - a tree table gets a '
                                'full-width row with the skeleton column widths' % (nm, c.get('name'), c.get('width'), len(comps) - 1))
    return [n for n, _, _ in sheets]
