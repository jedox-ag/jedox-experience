#!/usr/bin/env python3
"""Render the canvas of a Jedox .wss as a static HTML preview, to SEE the layout before import. Read-only.

  python3 -I wss_preview.py FILE.wss OUT.html [--sheet CANVAS_SHEET] [--values WORK/values.json]

What it draws, at the exact pixel sizes stored in the file:
  - every canvas band, panel and component (header and Labels with their text, ComboBoxes with their label and default,
    KPI cards, frames, widgets), with the canvas maxWidth and wrap, so a band that is too wide visibly wraps;
  - inside each frame: the source sheet's cells (column widths, row heights, fills, values or formula heads) clipped
    to the frame size, and each dchart as a grey box at its anchor and size - a chart or table that is cut off, or white
    space in a panel, shows as it will in Jedox;
  - a red outline on every component the geometry check flags, and the check's messages under the canvas.
Then present OUT.html and take screenshot_file_preview: compare it with the closest assets/screenshots reference.
It is a layout preview, not a render of Jedox: charts are placeholders.
2.0.0 (fix 8): with --values (from wss_formula_test.py check) every KPI card and every shown cube cell draws the
value the live model returns for the default selection. Formula cells without a probed value draw a grey "ƒ", never
their formula text. ERROR (red outline, listed, exit 1): text that Jedox will show as a formula (a cell holding a
string that starts with "=", a formula in a plain text key), an error value on screen (#VALUE!, #NAME?, #REF! cached
or probed), and an empty KPI card (0 / no value in the default selection, with --values).
drawn the way Jedox draws a canvas - no root gap (Jedox ignores it: white space comes only from wrapper-row
padding) and every top-level row stretched to the page width - so a band that relies on the root gap shows touching.
"""
import html as H, json, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wss_layout as L  # noqa: E402


def esc(s): return H.escape(str(s if s is not None else ''))


def shared_strings(z):
    if 'xl/sharedStrings.xml' not in z.namelist(): return []
    x = z.read('xl/sharedStrings.xml').decode('utf8')
    return [H.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>', si, re.S))) for si in re.findall(r'<si>(.*?)</si>', x, re.S)]


def fmt_val(v):
    if v is None: return ''
    if isinstance(v, str): return v
    a = abs(v)
    for d, u in ((1e9, 'B'), (1e6, 'M'), (1e3, 'K')):
        if a >= d: return '%.1f%s' % (v / d, u)
    return ('%.0f' % v) if a >= 100 or v == int(v) else ('%.2f' % v)


ERRV = ('#VALUE!', '#NAME?', '#REF!', '#N/A', '#DIV/0!', '#NULL!', '#NUM!')


SHOWN = []   # (sheet, c1, r1, c2, r2, kind, name): frames, chart sources, widget feeds (wss_formula_test.shown_ranges)


def _shown(sheet, c, r):
    return any(sn == sheet and c1 <= c <= c2 and r1 <= r <= r2 for sn, c1, r1, c2, r2, _, _ in SHOWN)


def cell_texts(sh, ss, values=None, problems=None):
    """(col, row) -> (text, css class). 2.0.0: probed values for cube cells, literal '=' text and errors flagged."""
    out = {}
    values = values or {}
    for m in re.finditer(r'<c ([^>]*?)(/>|>(.*?)</c>)', sh.xml, re.S):
        a = m.group(1); ref = re.search(r'\br="([A-Z]+)(\d+)"', a)
        if not ref: continue
        body = m.group(3) or ''
        v = re.search(r'<v>(.*?)</v>', body, re.S); f = re.search(r'<f[^>]*>(.*?)</f>', body, re.S)
        t = re.search(r'\bt="(\w+)"', a)
        txt, cls = '', ''
        key = '%s!%s%s' % (sh.name, ref.group(1), ref.group(2))
        fm = H.unescape(f.group(1)).strip() if f and f.group(1).strip() not in ('', '""') else None
        if fm is not None and key in values:
            pv = values[key][0] if isinstance(values[key], list) else values[key]
            txt, cls = (fmt_val(pv), 'pv') if pv is not None else ('ƒ', 'fx')
        elif fm is not None:
            lit = re.fullmatch(r'"((?:[^"]|"")*)"', fm)
            txt, cls = (lit.group(1).replace('""', '"'), '') if lit else ('ƒ', 'fx')
            if v and not lit:
                cv = v.group(1)
                if t and t.group(1) == 's':
                    try: cv = ss[int(cv)]
                    except (ValueError, IndexError): pass
                if cv.strip() in ERRV: txt, cls = cv.strip(), 'bad'
        elif v:
            txt = v.group(1)
            if t and t.group(1) in ('s',):
                try: txt = ss[int(txt)]
                except (ValueError, IndexError): pass
            txt = H.unescape(txt)
        else:
            iv = re.search(r'<is>.*?<t[^>]*>(.*?)</t>', body, re.S)
            if iv: txt = H.unescape(iv.group(1))
        if isinstance(txt, str) and txt.strip() in ERRV: cls = 'bad'
        if cls != 'fx' and isinstance(txt, str) and txt.startswith('=') and fm is None: cls = 'bad'
        if cls == 'bad' and problems is not None and _shown(sh.name, L.colnum(ref.group(1)), int(ref.group(2))):
            problems.append((key, txt))
        if txt: out[(L.colnum(ref.group(1)), int(ref.group(2)))] = (txt, cls)
    return out


def stack_css(n, parent_kind):
    t, r, b, l = L.pad4(n.get('padding'))
    css = ['display:flex', 'flex-direction:%s' % ('column' if n['type'] == 'column' else 'row'),
           'flex-wrap:%s' % ('wrap' if n['type'] == 'row' else 'nowrap'), 'box-sizing:border-box',
           'padding:%dpx %dpx %dpx %dpx' % (t, r, b, l), 'gap:%dpx %dpx' % (L.num(n.get('vgap')), L.num(n.get('hgap'))),
           'justify-content:%s' % (n.get('justify') or 'flex-start'), 'align-items:%s' % (n.get('align') or 'flex-start')]
    bg = n.get('bgcolor')
    if bg and bg != 'transparent': css.append('background:%s' % bg)
    rad = L.pad4(n.get('radius'))
    if any(rad): css.append('border-radius:%dpx %dpx %dpx %dpx' % rad)
    for side in ('Top', 'Right', 'Bottom', 'Left'):
        v = n.get('border' + side)
        if v: css.append('border-%s:%s' % (side.lower(), v))
    if parent_kind in ('root', 'column') and n['type'] == 'row': css.append('width:100%')
    return ';'.join(css)


def render_frame(book, cell, ss_cache, ss, values=None, problems=None):
    sh = book['sheets'].get(cell.get('sheet'))
    w, h = L.num(cell.get('width')), L.num(cell.get('height'))
    if not sh: return '<div class="miss" style="width:%dpx;height:%dpx">frame %s: sheet missing</div>' % (w, h, esc(cell.get('name')))
    fp = next((p for _, p in sh.elements if p.get('type') == 'frame' and L.el_name(p) == cell.get('name')), None)
    r = L.parse_range(fp.get('lctn')) if fp else None
    if not r: return '<div class="miss" style="width:%dpx;height:%dpx">frame %s not found</div>' % (w, h, esc(cell.get('name')))
    _, c1, r1, c2, r2 = r
    if sh.name not in ss_cache: ss_cache[sh.name] = cell_texts(sh, ss, values, problems)
    texts = ss_cache[sh.name]
    parts = ['<div class="frame" style="width:%dpx;height:%dpx">' % (w, h)]
    y = 0
    for rr in range(r1, r2 + 1):
        rh = sh.row_px(rr); x = 0
        if rh:
            for cc in range(c1, c2 + 1):
                cw = sh.col_px(cc)
                if not cw: continue
                s = sh.styled.get((cc, rr)); fill = book['fill_of_style'](s) if s is not None else None
                t, tcls = texts.get((cc, rr), ('', ''))
                if fill or t:
                    parts.append('<div class="xc %s" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;%s">%s</div>'
                                 % (tcls, x, y, cw, rh, ('background:#%s;' % fill) if fill else '', esc(t)))
                x += cw
        y += rh
    for _, q in sh.elements:
        if q.get('type') not in ('dchart',): continue
        rq = L.parse_range(q.get('lctn'))
        if not rq or not (c1 <= rq[1] <= c2 and r1 <= rq[2] <= r2): continue
        ox = sum(sh.col_px(c) for c in range(c1, rq[1])); oy = sum(sh.row_px(x) for x in range(r1, rq[2]))
        sz = L._size(q) or (300, 200)
        parts.append('<div class="chart" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx">chart %s<br><small>%dx%d</small></div>'
                     % (ox, oy, sz[0], sz[1], esc(L.el_name(q)), sz[0], sz[1]))
    tw, th = sh.content_px(c1, r1, c2, r2)
    if tw > w * L.TABLE_TOL + 8: parts.append('<div class="cut" style="left:%dpx">table continues: %d px &gt; %d</div>' % (max(0, w - 150), tw, w))
    parts.append('</div>')
    return ''.join(parts)


def plain_formula_keys(el):
    """text keys that hold a formula WITHOUT the formula suffix (?=f...): Jedox shows them literally."""
    out = []
    for m in re.finditer(r'<wse_property key="(text|title|label|lbl|com1_lbl|com2_lbl)"><vt_value><vt_string>(=[^<]*)</vt_string>', el):
        out.append((m.group(1), H.unescape(m.group(2))))
    return out


def render_cell(book, canvas_sheet, c, bad, ss_cache, ss, values=None, problems=None):
    kind, name = c.get('kind'), c.get('name')
    w, h = L.num(c.get('width')), L.num(c.get('height'))
    flag = ' bad' if name in bad else ''
    pe = next(((el, pp) for el, pp in book['sheets'][canvas_sheet].elements if L.el_name(pp) == name), ('', {}))
    p = pe[1]
    if problems is not None:
        for k_, f_ in plain_formula_keys(pe[0]):
            problems.append(('%s %s.%s' % (kind, name, k_), f_)); flag = ' bad'
    if kind == 'frame':
        return '<div class="cell%s" title="frame %s">%s</div>' % (flag, esc(name), render_frame(book, c, ss_cache, ss, values, problems))
    if kind == 'widget':
        return ('<div class="cell widget%s" style="width:%dpx;height:%dpx">widget %s<br><small>%s · %dx%d</small></div>'
                % (flag, w, h, esc(name), esc(c.get('sheet')), w, h))
    try: st = json.loads(p.get('style') or '{}')
    except ValueError: st = {}
    try: d = json.loads(p.get('data') or '{}')
    except ValueError: d = {}
    if kind == 'Label':
        f = st.get('font') or {}
        txt = d.get('text') or L.text_show(p.get('text')) or (p.get('formula') or p.get('dsrc') or '')
        if str(txt).startswith('='): txt = 'ƒ'   # 2.0.0: a formula text is never drawn as if it were the label (it is calculated in Jedox)
        css = 'width:%dpx;height:%dpx;color:%s;font-size:%spx;font-weight:%s;background:%s' % (
            w, h, f.get('color', '#212B36'), f.get('size', 12), f.get('weight', 400), st.get('bgColor') or 'transparent')
        return '<div class="cell label%s" style="%s">%s</div>' % (flag, css, esc(txt))
    if kind == 'ComboBox':
        return ('<div class="cell combo%s" style="width:%dpx;height:%dpx"><div class="cl">%s</div><div class="cb">%s ▾</div></div>'
                % (flag, w, h, esc(L.text_show(p.get('label')) or d.get('label') or name), esc(d.get('selval', ''))))
    if kind == 'kpi':
        title = L.text_show(p.get('title')) or name
        pd = st.get('padding') or {}
        pcss = 'padding:%spx %spx %spx %spx' % (pd.get('top', 12), pd.get('right', 16), pd.get('bottom', 12), pd.get('left', 16))
        cap = L.text_show(p.get('com1_lbl')) or 'comparison'
        kv = '—'
        kv_all = ((values or {}).get('_kpis') or {}).get('%s.prim_viewxml' % name)
        if kv_all is not None:
            v0 = kv_all[0] if isinstance(kv_all, list) else kv_all
            pct_ = isinstance(v0, (int, float)) and re.search(r'SELF\("prim_viewxml"\)\)\s*,\s*"([^"]*%)"\s*,', p.get('dsrc') or '')
            kv = ('%.1f%%' % (v0 * 100)) if pct_ else fmt_val(v0) if v0 not in (None, '') else '?'   # ? = not resolvable offline; 3.0.0 A8: % cards
            if (v0 in (0, 0.0) or (isinstance(v0, str) and v0 in ERRV)) and problems is not None:
                problems.append(('KPI %s' % name, ('empty (0) in the default selection' if v0 in (0, 0.0) else '%s in the default selection' % v0)))
                flag = ' bad'
        return ('<div class="cell kpi%s" style="width:%dpx;height:%dpx;%s"><div class="kt">%s</div><div class="kv">%s</div>'
                '<div class="kc">%s</div></div>' % (flag, w, h, pcss, esc(title.upper()), esc(kv), esc(cap)))
    return '<div class="cell other%s" style="width:%dpx;height:%dpx">%s %s</div>' % (flag, w, h, esc(kind), esc(name))


def render(path, out, sheet=None, values_path=None):
    z = zipfile.ZipFile(path); book = L.load_book(z); ss = shared_strings(z)
    errs, warns = L.geometry_checks(book)
    values = None
    if values_path:
        vj = json.load(open(values_path, encoding='utf8'))
        values = dict(vj.get('cells') or {}); values['_kpis'] = vj.get('kpis') or {}
    problems = []
    import wss_formula_test as F
    class _B: pass
    bb = _B(); bb.lb = book
    SHOWN[:] = F.shown_ranges(bb)
    for sn_ in book['sheets']:   # every shown range is checked, also behind a chart or outside the drawn frame part
        cell_texts(book['sheets'][sn_], ss, values, problems)
    bad = {m for e in errs for m in re.findall(r'(?:frame|widget|kpi|ComboBox|Label|chart) (\S+)', e)}
    canv = [sn for sn, s in book['sheets'].items() if s.canvas() is not None and (sheet is None or sn == sheet)]
    if not canv: sys.exit('no canvas sheet in %s' % path)
    ss_cache = {}
    body = []
    for sn in canv:
        g = book['sheets'][sn].canvas()
        mw = L.num(g.get('maxWidth'), 0)
        def node(n, parent):
            if n.get('type') == 'cell': return render_cell(book, sn, n, bad, ss_cache, ss, values, problems)
            return '<div style="%s">%s</div>' % (stack_css(n, parent), ''.join(node(c, n['type']) for c in n.get('cells') or []))
        t, r, b, l = L.pad4(g.get('padding'))
        body.append('<h2>%s</h2><div class="root" style="width:%s;background:%s;padding:%dpx %dpx %dpx %dpx;gap:0px">%s</div>'
                    % (esc(sn), ('%dpx' % mw) if mw else '1400px', g.get('bgcolor') or '#FFFFFF', t, r, b, l,
                       ''.join(node(c, 'root') for c in g.get('cells') or [])))   # Jedox draws no root gap
    seen = set(); scr = []
    for where, what in problems:
        if (where, what) in seen: continue
        seen.add((where, what)); scr.append('on screen: %s shows %s' % (where, what if str(where).startswith('KPI ') else '"%s"' % str(what)[:60]))
    errs = errs + scr
    msgs = ''.join('<li class="e">%s</li>' % esc(e) for e in errs) + ''.join('<li>%s</li>' % esc(w) for w in warns if 'twin keys' not in w)
    page = ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>%s preview</title><style>'
            'body{margin:0;padding:16px;background:#DFE3E8;overflow-x:hidden;font-family:"Segoe UI",Arial,sans-serif;font-size:12px;color:#212B36}'
            'h2{font-size:13px;font-weight:600;margin:0 0 8px;color:#445862}'
            '.root{display:flex;flex-direction:column;flex-wrap:nowrap;margin:0 0 24px;box-sizing:content-box;outline:1px dashed #9CA3AF}'
            '.cell{box-sizing:border-box;flex:none;overflow:hidden;position:relative}'
            '.label{display:flex;align-items:flex-end;padding:0 4px;white-space:nowrap}'
            '.combo{display:flex;flex-direction:column;gap:4px}.cl{font-weight:600}.cb{border:1px solid #E5E7EB;border-radius:4px;padding:6px 8px;background:#fff}'
            '.kpi{background:#fff;border:1px solid #ECECEC;border-radius:12px;box-sizing:border-box}.kt{font-size:13px;font-weight:500;color:#6E7881;white-space:nowrap;overflow:hidden}'
            '.kv{font-size:28px;font-weight:600;line-height:36px}.kc{font-size:13px;color:#6E7881;white-space:nowrap;overflow:hidden}'
            '.frame{position:relative;overflow:hidden;background:#fff}.xc{position:absolute;box-sizing:border-box;border-right:1px solid #F0F0F0;'
            'border-bottom:1px solid #F0F0F0;font-size:10px;overflow:hidden;white-space:nowrap;padding:1px 3px}'
            '.chart{position:absolute;box-sizing:border-box;background:#E6E8EC;border:1px solid #9CA3AF;color:#445862;display:flex;'
            'flex-direction:column;align-items:center;justify-content:center;font-weight:600}'
            '.widget{background:#EDF5FA;border:1px dashed #20355F;display:flex;flex-direction:column;align-items:center;justify-content:center;font-weight:600}'
            '.cut{position:absolute;bottom:0;background:#DC2626;color:#fff;font-size:10px;padding:2px 4px}'
            '.bad{outline:3px solid #DC2626;outline-offset:-3px}.miss{background:#F2D2D1}'
            '.xc.bad{background:#F2D2D1!important;color:#DC2626;font-weight:600}.xc.fx{color:#BFBFBF;font-style:italic}.xc.pv{color:#212B36}'
            'ul{max-width:1400px;margin:0 auto;padding-left:18px}li{margin:2px 0}li.e{color:#DC2626;font-weight:600}'
            '#fit{transform-origin:0 0;width:max-content}'
            '</style></head><body><div id="fit">%s<ul>%s</ul></div>'
            '<script>(function(){var f=document.getElementById("fit");function z(){var s=Math.min(1,(innerWidth-32)/f.scrollWidth);'
            'f.style.transform="scale("+s+")";document.body.style.height=(f.scrollHeight*s+32)+"px";}z();addEventListener("resize",z);})();'
            '</script></body></html>') % (esc(path), ''.join(body), msgs)
    open(out, 'w', encoding='utf8').write(page)
    for e in scr: print('ERROR ' + e)
    print('preview %s: %d canvas(es), %d geometry error(s), %d on-screen error(s), %d warning(s)%s -> %s'
          % (path, len(canv), len(errs) - len(scr), len(scr), len(warns), '' if values is not None else ' - no --values: KPI and cube cells not checked', out))
    return 1 if scr else 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ('-h', '--help'): print(__doc__); sys.exit(0)
    sys.exit(render(a[0], a[1], a[a.index('--sheet') + 1] if '--sheet' in a else None,
                    a[a.index('--values') + 1] if '--values' in a else None))
