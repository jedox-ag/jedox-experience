#!/usr/bin/env python3
"""Inspect a Jedox Web Spreadsheet (.wss) without Jedox.

  python3 -I wss_inspect.py FILE.wss               # compact summary on stdout
  python3 -I wss_inspect.py FILE.wss --dump DIR    # summary + full JSON dump (+ large props, macros) in DIR

The summary lists sheets, connection, defined names (#REF! and external-workbook ones flagged),
macros, and per sheet: cubes used by PALO.DATA/DATAC, @variables, ComboBoxes (source -> target),
buttons, cell hyperlinks, KPI cards, dcharts (type, source, colours), HTML widgets (feed range, target, size,
external scripts), frames, DynaRanges and the canvas layout (component kinds, fonts, colours).
Read-only: the input file is never modified.
"""
import json, os, re, sys, zipfile, collections
from xml.etree import ElementTree as ET

M = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
HEX = re.compile(r'#[0-9A-Fa-f]{6}\b')


def elements(xml):
    out = []
    for we in ET.fromstring(xml).iter(M + 'worksheet_element'):
        d = {}
        for p in we.iter(M + 'wse_property'):
            v = None
            for c in p.iter():
                if c.tag in (M + 'vt_string', M + 'vt_number', M + 'vt_bool'):
                    v = c.text
                    break
            d[p.get('key').split('?')[0]] = v      # normalise 'dsrc?=f' -> 'dsrc'
        out.append(d)
    return out


def on(el):
    return el is not None and (el.get('val') or '1').lower() not in ('0', 'false')


def load(path):
    z = zipfile.ZipFile(path)
    names = set(z.namelist())
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
    ss = []
    if 'xl/sharedStrings.xml' in names:
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(M + 'si'):
            ss.append(''.join(t.text or '' for t in si.iter(M + 't')))
    st = ET.fromstring(z.read('xl/styles.xml'))
    fonts = []
    for f in (st.find(M + 'fonts') if st.find(M + 'fonts') is not None else []):
        g = lambda tag: f.find(M + tag).get('val') if f.find(M + tag) is not None else None
        col = f.find(M + 'color')
        fonts.append({'name': g('name'), 'sz': g('sz'), 'bold': on(f.find(M + 'b')), 'italic': on(f.find(M + 'i')),
                      'color': (col.get('rgb') if col is not None else None)})
    fills = []
    for f in (st.find(M + 'fills') if st.find(M + 'fills') is not None else []):
        fg = f.find('.//' + M + 'fgColor')
        fills.append(fg.get('rgb') if fg is not None else None)
    xfs = [{'font': int(x.get('fontId', 0)), 'fill': int(x.get('fillId', 0))}
           for x in (st.find(M + 'cellXfs') if st.find(M + 'cellXfs') is not None else [])]
    book = {'file': os.path.basename(path), 'sheets': [], 'definedNames': [], 'fonts': fonts, 'fills': fills,
            'workbook_elements': []}
    for d in wb.iter(M + 'definedName'):
        book['definedNames'].append({'name': d.get('name'), 'ref': d.text or '', 'localSheetId': d.get('localSheetId')})
    if 'xl/embeddings/embeddedObjectWorkbook.xml' in names:
        book['workbook_elements'] = elements(z.read('xl/embeddings/embeddedObjectWorkbook.xml'))
    for s in wb.iter(M + 'sheet'):
        target = rels.get(s.get(R + 'id'), '')
        part = target.lstrip('/') if target.startswith('/') else 'xl/' + target
        num = re.search(r'sheet(\d+)\.xml', part).group(1)
        x = ET.fromstring(z.read(part))
        cells = []
        for c in x.iter(M + 'c'):
            f = c.find(M + 'f'); v = c.find(M + 'v'); val = v.text if v is not None else None
            if c.get('t') == 's' and val is not None:
                try: val = ss[int(val)]
                except (ValueError, IndexError): pass
            sidx = int(c.get('s', 0))
            font = fonts[xfs[sidx]['font']] if sidx < len(xfs) and xfs[sidx]['font'] < len(fonts) else {}
            if (f is not None and f.text) or val not in (None, ''):
                cells.append({'r': c.get('r'), 'f': f.text if f is not None else None, 'v': val, 's': sidx, 't': c.get('t'),
                              'font': font.get('name'), 'sz': font.get('sz'), 'bold': font.get('bold')})
        emb = 'xl/embeddings/embeddedObjectsheet%s.xml' % num
        links = []
        if emb in names:   # cell-level hyperlinks / mousedown actions (navigation panels use these)
            for ca in ET.fromstring(z.read(emb)).iter(M + 'cell_attribute'):
                for at in ca.iter(M + 'attribute'):
                    v = at.get('value') or ''
                    for path in re.findall(r'"path"\s*:\s*"([^"]+)"', v):
                        txt = re.findall(r'"text":\{"type":"string","value":"([^"]*)"', v)
                        links.append({'r': int(ca.get('row')), 'c': int(ca.get('col')), 'attr': at.get('name'),
                                      'text': txt[0] if txt else '', 'path': path})
        book['sheets'].append({'name': s.get('name'), 'state': s.get('state') or 'visible', 'part': part,
                               'cells': cells, 'cell_links': links,
                               'elements': elements(z.read(emb)) if emb in names else []})
    return book


def j(s):
    try: return json.loads(s) if s else None
    except (ValueError, TypeError): return None


def walk(node, acc):
    if isinstance(node, dict):
        if node.get('type') == 'cell':
            acc['kinds'][node.get('kind') or 'empty'] += 1
        for v in node.values(): walk(v, acc)
    elif isinstance(node, list):
        for v in node: walk(v, acc)


def summary(book):
    out = []
    p = out.append
    p('FILE %s' % book['file'])
    p('SHEETS ' + ', '.join('%s[%s]' % (s['name'], s['state']) for s in book['sheets']))
    for e in book['workbook_elements']:
        t = e.get('type')
        if t == 'palo_pres': p('CONNECTION %s' % e.get('data'))
        elif t == 'macromdl':
            fns = re.findall(r'^\s*function\s+(\w+)', e.get('src') or '', re.M)
            live = [f for f in fns if not re.search(r'/\*[^*]*function\s+%s' % f, e.get('src') or '')]
            p('MACRO %s functions=%s' % (e.get('name'), live))
            for m in re.findall(r"define_variable\(\s*'(\w+)'\s*,\s*([^)]+)\)", e.get('src') or ''):
                p('  define_variable %s = %s' % m)
        elif t == 'wbaction': p('WB_ACTION %s' % (e.get('data') or '')[:300])
    raw = json.dumps(book, ensure_ascii=False).replace('\\"', '"').replace('&quot;', '"')
    conns = collections.Counter(re.findall(r'localhost/([\w.-]+)', raw)) + collections.Counter(re.findall(r'\["localhost",\s*"([\w.-]+)"', raw))
    p('DB_REFERENCES ' + ', '.join('%s x%d' % kv for kv in conns.most_common()) + '   (retarget every one)')
    bad = [d for d in book['definedNames'] if '#REF!' in d['ref']]
    ext = [d for d in book['definedNames'] if re.search(r"(^|[=,(])'?[\w .+&()-]+'?!\$?", d['ref'])
           and d['ref'].split('!')[0].strip("='") not in {s['name'] for s in book['sheets']}]
    p('DEFINED_NAMES %d  (#REF!: %d, other-workbook/missing-sheet: %d)' % (len(book['definedNames']), len(bad), len(ext)))
    for d in bad[:15]: p('  #REF! %s' % d['name'])
    for d in ext[:15]: p('  EXT %s -> %s' % (d['name'], d['ref'][:120]))
    for s in book['sheets']:
        cubes = collections.Counter(); vars_ = collections.Counter(); funcs = collections.Counter()
        for c in s['cells']:
            f = c['f'] or ''
            for fn in re.findall(r'(PALO\.[A-Z_]+)\(', f): funcs[fn] += 1
            for m in re.finditer(r'PALO\.DATAC?\(\s*[^,]+,\s*("[^"]+"|[A-Za-z_][\w.]*|\$?[A-Z]+\$?\d+)', f): cubes[m.group(1)] += 1
            for m in re.findall(r'@(\w+)', f): vars_[m] += 1
        p('\n== SHEET %s [%s] cells=%d' % (s['name'], s['state'], len(s['cells'])))
        if funcs: p('  PALO ' + ', '.join('%s:%d' % kv for kv in funcs.most_common(8)))
        if cubes: p('  CUBES ' + ', '.join('%s:%d' % kv for kv in cubes.most_common(8)))
        if vars_: p('  @VARS ' + ', '.join(sorted(vars_)))
        seen = set()
        for l in s.get('cell_links', []):
            if l['path'] in seen: continue
            seen.add(l['path']); p('  CELL_LINK r%dc%d "%s" -> %s' % (l['r'], l['c'], l['text'][:30], l['path'][:110]))
        for e in s['elements']:
            t = e.get('type')
            if t == 'formel':
                ft = e.get('formel_type'); data = j(e.get('data')) or {}
                if ft == 'ComboBox':
                    p('  COMBO %s src=%s -> %s default=%s' % (e.get('formel_name'), (e.get('dsrc') or '')[:110],
                      e.get('trgt') or data.get('tvar') or data.get('trange'), data.get('selval')))
                elif ft in ('Button', 'CheckBox', 'Label'):
                    txt = (e.get('label') or e.get('text') or '')[:50]
                    ev = ' '.join(x for x in ((e.get('events') or '') if (e.get('events') or '') not in ('{}',) else '', ('macros=' + e['macros']) if e.get('macros') not in (None, '', '{}') else '') if x)[:160]   # Round J: a macro button
                    if ft != 'Label' or ev not in ('', '{}'):
                        p('  %s %s "%s" %s' % (ft.upper(), e.get('formel_name'), txt, ev))
                else:
                    p('  FORMEL %s %s' % (ft, e.get('formel_name')))
            elif t == 'kpi':
                vx = e.get('prim_viewxml') or ''
                cube = re.search(r'cube="([^"]+)"|<cube[^>]*>([^<]+)<', vx)
                p('  KPI %s cube=%s' % (e.get('kpi_name'), (cube.group(1) or cube.group(2)) if cube else '?'))
            elif t == 'dchart':
                pr = j(e.get('props')) or {}
                typ = (pr.get('ChartType') or {}).get('General', {}).get('Type')
                src = (pr.get('SourceData') or {}).get('General', {}).get('Source')
                cols = sorted(set(HEX.findall(e.get('diff_hc_conf') or '')))[:8]
                p('  CHART %s %s src=%s hc_colours=%s' % (e.get('dchart_name'), typ, src, cols))
            elif t == 'widget':
                data = j(e.get('data')) or {}
                html = data.get('cnt') or ''
                ext_js = re.findall(r'<script[^>]+src="([^"]+)"', html)
                p('  WIDGET %s feed=%s target=%s size=%s html=%dKB external=%s' % (e.get('widget_name'), e.get('dsrc'),
                  data.get('trange') or data.get('tvar') or '-', e.get('size'), len(html) // 1024, ext_js[:3]))
            elif t == 'frame':
                p('  FRAME %s %s' % (e.get('frame_name'), e.get('lctn')))
            elif t == 'hb':
                p('  DYNARANGE %s %s' % (e.get('id'), e.get('lctn')))
            elif t == 'conf' and e.get('kind') == 'canvas':
                g = j(e.get('grid')) or {}
                acc = {'kinds': collections.Counter()}; walk(g, acc)
                raw = e.get('grid') or ''
                fontsu = collections.Counter(re.findall(r'"family":"([^"]+)"', raw))
                p('  CANVAS components=%s' % dict(acc['kinds']))
                p('  CANVAS colours=%s fonts=%s' % (', '.join(h for h, _ in collections.Counter(x.upper() for x in HEX.findall(raw)).most_common(10)), dict(fontsu)))
    return '\n'.join(out)


def main(a):
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); return 0
    book = load(a[0])
    print(summary(book))
    if '--dump' in a:
        d = a[a.index('--dump') + 1]; os.makedirs(d, exist_ok=True)
        for s in book['sheets']:
            for i, e in enumerate(s['elements']):
                for k, v in list(e.items()):
                    if v and len(v) > 4000:
                        fn = re.sub(r'\W', '_', '%s_%d_%s' % (s['name'], i, k))[:80] + '.txt'
                        open(os.path.join(d, fn), 'w', encoding='utf8').write(v)
                        e[k] = '<saved %s>' % fn
        for e in book['workbook_elements']:
            if e.get('type') == 'macromdl' and e.get('src'):
                open(os.path.join(d, 'macro_%s.php' % e.get('name')), 'w', encoding='utf8').write(e['src'])
        json.dump(book, open(os.path.join(d, 'dump.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
        print('\nDUMP written to %s' % d)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
