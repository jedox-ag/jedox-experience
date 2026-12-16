#!/usr/bin/env python3
"""Mockup of a canvas BEFORE it is built: the layout spec drawn on the grid with placeholder boxes, the exact size of
every block, a BUILD SHEET and CHECKS. It uses the same geometry code as wss_edit.py --layout (wss_layout.build), so what
the user approves is what gets built. Read-only, standard library only.

  python3 -I wss_mockup.py layout.json OUT.html [--mock MOCK.json]

--mock (written by wss_compile.py --mockup): the scenario look of each compiled table and chart, by its card title's
name - table headers with the version / comparison / Var. % blocks and the scenario bar under each version (Actual navy,
Budget grey, Forecast purple, as the build's st_bar_* formats), chart series in their scenario colours with a legend.

The spec is the layout spec of wss_layout.py (python3 -I wss_layout.py --example) with display texts, because at the
design step the container's element names do not exist yet. Any item may be a dict:
  header:  {"title": {"text": "Sales Performance"}, "crumb": {"text": "Sales · Monthly review"},
            "buttons": [{"text": "Sales Forecast"}]}
  filters: [{"text": "Month", "value": "2026"}, {"text": "Version", "value": "Budget"}, ...]
  kpis:    [{"text": "NET REVENUE", "value": "48.60M", "caption": "▲ 4.3%  vs Budget YTD"}, ...]
  panels:  {"title_text": "Revenue by Month", "tag_text": "Budget | 2026", "kind": "dchart", "chart": "column",
            "columns": ["Product", "Jan", ..., "FY"], "rows": 12, "table": "tree" | "entry" | "list", "note": "..."}
Later, at the build step, the same file gets the element names ("name", "title", "tag") and goes to --layout.

Prints BUILD SHEET (rows, card widths, the native component behind each block, sizes) and CHECKS: every line marked
"!" must be fixed before the mockup is shown; "CHECKS: OK" means nothing is expected to be cut off or off the grid.
Present OUT.html and take screenshot_file_preview.
"""
import html as H, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wss_layout as L  # noqa: E402

NAVY, PINK, BAND, INK, MUTED, LINE = '#20355F', '#ED1979', '#F5F5F8', '#212B36', '#6E7881', '#E5E7EB'
CHART_LABEL = {'column': 'Column chart', 'column-stacked': 'Stacked column chart', 'bar': 'Bar chart', 'line': 'Line chart',
               'area': 'Area chart', 'waterfall': 'Waterfall (bridge)', 'donut': 'Doughnut chart', 'pie': 'Pie chart',
               'heatmap': 'Heatmap', 'combo': 'Column + line chart', 'column_line': 'Column + line chart (second axis)',
               'bubble': 'Bubble chart', 'bridge': 'Bridge (stacked columns)'}
NATIVE = {'dchart': 'native chart (dchart) straight on the canvas, anchored on its sheet', 'frame': 'frame over a sheet range (DynaRange table or grid)',
          'widget': 'DB-fed HTML widget, alone on its own sheet', 'kpi-stack': 'native KPI cards stacked'}


def esc(s): return H.escape(str(s if s is not None else ''))


def disp(x, key='text', default=''):
    if isinstance(x, dict): return x.get(key) if x.get(key) is not None else default
    if isinstance(x, (list, tuple)) and len(x) == 2 and isinstance(x[1], str): return x[1] if key == 'text' else default
    return x if (key == 'text' and isinstance(x, str)) else default


def index(spec):
    """element name used by build() -> the spec item it came from (texts for the drawing)."""
    ix = {}
    hd = spec.get('header') or {}
    for k in ('title', 'crumb'):
        if hd.get(k): ix[L._nm(hd[k], 0, 'mockTitle' if k == 'title' else 'mockCrumb')] = ('banner-' + k, hd[k])
    for i, b in enumerate(hd.get('buttons') or []):
        ix[L._nm(b, i, 'mockBtn') if not (isinstance(b, (list, tuple)) and len(b) == 3) else b[0]] = ('button', b)
    for i, f in enumerate(spec.get('filters') or []): ix[L._nm(f, i, 'mockFilter')] = ('filter', f)
    for bi, row in enumerate(L.split_kpis(spec.get('kpis') or [])):
        for i, k in enumerate(row): ix[L._nm(k, i, 'mockKpi%d_' % bi)] = ('kpi', k)
    for bi, h in enumerate(spec.get('kpi_headings') or []): ix[L._nm(h, bi, 'mockKpiHead')] = ('kpi-head', h)
    for ri, row in enumerate(spec.get('rows') or []):
        for pi, p in enumerate(row.get('panels') or []):
            if p.get('title'): ix[L._nm(p['title'], pi, 'mockTitle%d_' % ri)] = ('card-title', p.get('title_text') or disp(p['title']) or 'Card title')
            if p.get('tag'): ix[L._nm(p['tag'], pi, 'mockTag%d_' % ri)] = ('card-tag', p.get('tag_text') or disp(p['tag']) or 'Version | Month')
            if p.get('checkbox'): ix[L._nm(p['checkbox'], pi, 'mockCheck%d_' % ri)] = ('checkbox', p.get('checkbox_text') or disp(p['checkbox']) or 'Show detail')
            if p.get('guide'): ix[L._nm(p['guide'], pi, 'mockGuide%d_' % ri)] = ('card-guide', L.text_show(disp(p['guide']) or 'unit · encoding'))   # Round J
            if p.get('arrow'): ix[L._nm(p['arrow'], pi, 'mockArrow%d_' % ri)] = ('card-arrow', disp(p['arrow']) or '→')   # Round J
            for k_, b_ in enumerate(p.get('buttons') or []):   # Round D (D1): panel buttons (pink nav, navy action, white secondary)
                if not (isinstance(b_, (list, tuple)) and len(b_) == 3): ix[L._nm(b_, k_, 'mockPBtn%d_%d_' % (ri, pi))] = ('card-button', b_)
            for k_, c_ in enumerate(p.get('chips') or []):   # Round G+J (opt-in): the heat table's legend chips
                ix[L._nm(c_, k_, 'mockChip%d_%d_' % (ri, pi))] = ('chip', c_)
            if p.get('kind') == 'kpi-stack':
                for i, k in enumerate(p.get('kpis') or []): ix[L._nm(k, i, 'mockStack%d_' % ri)] = ('kpi', k)
            else:
                ix[p['name'] if isinstance(p.get('name'), str) else 'mockPanel%d_%d' % (ri, pi)] = ('panel', p)
    return ix


def norm_spec(spec):
    """give untitled items a title stand-in so the drawing has text; keep the geometry identical."""
    s = json.loads(json.dumps(spec))
    for row in s.get('rows') or []:
        for p in row.get('panels') or []:
            if p.get('title_text') and not p.get('title'): p['title'] = {'text': p['title_text']}
            if p.get('tag_text') and not p.get('tag'): p['tag'] = {'text': p['tag_text']}
    return s


def table_html(p, w, h):
    cols = p.get('columns') or []
    n = int(p.get('rows') or max(3, (h - 26) // 26))
    if not cols:
        return '<div class="ph" style="width:%dpx;height:%dpx">Table<br><small>%s</small></div>' % (w, h, esc(p.get('note') or 'frame over a sheet range'))
    lab = max(120, int(w * 0.28)) if len(cols) > 1 else w
    rest = (w - lab) // max(1, len(cols) - 1) if len(cols) > 1 else 0
    widths = [lab] + [rest] * (len(cols) - 1)
    head = ''.join('<div class="th" style="width:%dpx">%s</div>' % (cw, esc(c)) for c, cw in zip(cols, widths))
    body = []
    for r in range(min(n, max(1, (h - 26) // 20))):
        cls = 'tot' if r == n - 1 and p.get('table') != 'list' else ('inp' if p.get('table') == 'entry' and r % 4 else '')
        body.append('<div class="tr %s">%s</div>' % (cls, ''.join('<div class="td" style="width:%dpx">%s</div>' % (cw, '&nbsp;') for cw in widths)))
    return '<div class="tbl" style="width:%dpx;height:%dpx"><div class="tr hd">%s</div>%s</div>' % (w, h, head, ''.join(body))


MOCK = {}   # --mock: card title name -> {"table": true, "head", "cols": [[text, bar colour, block]]} | {"chart", "series": [[text, colour]]}


def mock_of(p):
    t = p.get('title') if isinstance(p, dict) else None
    return MOCK.get(t.get('name')) if isinstance(t, dict) and t.get('name') else None


def mock_table_html(mk, w, h, nrows=None):
    """the build's statement look: a light header with a navy rule, the block texts above their columns, a 3 px bar in the
    scenario colour under every version column, the first row the total (shaded, bold), hairline rows."""
    cols = mk.get('cols') or []
    lab = max(120, int(w * 0.28)) if cols else w
    rest = (w - lab) // max(1, len(cols)) if cols else 0
    out = ['<div class="tbl mk" style="width:%dpx;height:%dpx">' % (w, h)]
    if any(c[2] for c in cols):   # the block row (measures tables): "Budget 2026" over its measures, with its bar
        grp, cur = [], None
        for c in cols:
            if grp and c[2] == cur: grp[-1][1] += 1
            else: grp.append([c[2], 1, c[1]]); cur = c[2]
        out.append('<div class="tr mg"><div class="th" style="width:%dpx"></div>%s</div>' % (lab, ''.join(
            '<div class="th grp" style="width:%dpx;%s">%s</div>' % (rest * n, ('border-bottom:3px solid %s' % b) if b else '', esc(t or ''))
            for t, n, b in grp)))
        bars_in_cols = False
    else: bars_in_cols = True
    out.append('<div class="tr mh"><div class="th" style="width:%dpx">%s</div>%s</div>' % (lab, esc(mk.get('head') or ''), ''.join(
        '<div class="th r" style="width:%dpx;%s">%s</div>' % (rest, ('border-bottom:3px solid %s' % c[1]) if (c[1] and bars_in_cols) else '', esc(c[0]))
        for c in cols)))
    n = max(1, (h - (52 if not bars_in_cols else 28)) // 24)
    for r in range(n if nrows is None else min(n, nrows)):
        out.append('<div class="tr mr%s"><div class="td" style="width:%dpx">%s</div>%s</div>' % (
            ' tot' if r == 0 else '', lab, '&nbsp;', ''.join('<div class="td" style="width:%dpx">&nbsp;</div>' % rest for _ in cols)))
    if mk.get('note'):   # smart grid part B (opt-in): what a show CheckBox hides - a note of the mockup, never on the report
        out.append('<div style="font:italic 11px Segoe UI,sans-serif;color:#6B7280;padding:4px 6px">Mockup note: %s</div>' % esc(mk['note']))
    return ''.join(out) + '</div>'


def mock_chart_html(mk, w, h):
    """chart stand-in in the build's series colours: 12 groups of bars (or lines) and the legend at the bottom."""
    ser = mk.get('series') or []
    k = mk.get('chart') or 'column'
    if k in ('bubble', 'bridge', 'column_line') or mk.get('markers'): return mock_native_html(mk, w, h)   # Round G+J (opt-in)
    ch = h - 34; n = 12; gw = (w - 40) / n
    svg = ['<svg width="%d" height="%d">' % (w, ch)]
    for si, (t, c) in enumerate(ser):
        pts = []
        for i in range(n):
            v = 0.45 + 0.35 * (((i * 7 + si * 3) % 11) / 10.0)
            if k in ('line', 'area'):
                pts.append('%.1f,%.1f' % (30 + gw * (i + 0.5), ch - 10 - v * (ch - 30)))
            else:
                bw = gw * 0.7 / max(1, len(ser))
                x = 30 + gw * i + gw * 0.15 + bw * si
                svg.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" rx="1"/>' % (x, ch - 10 - v * (ch - 30), bw, v * (ch - 30), c))
        if pts: svg.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2.5"/>' % (' '.join(pts), c))
    svg.append('<line x1="30" y1="%d" x2="%d" y2="%d" stroke="#E5E7EB"/></svg>' % (ch - 10, w - 10, ch - 10))
    leg = ''.join('<span class="lg"><i style="background:%s"></i>%s</span>' % (c, esc(t)) for t, c in ser)
    return '%s<div class="legend">%s</div>' % (''.join(svg), leg)


def mock_native_html(mk, w, h):
    """Round G+J (opt-in) stand-ins of the native techniques: columns + a dashed line on a second axis, bars with ◆
    comparison markers, a bubble chart (the average pink), a stacked-column bridge - in the build's colours."""
    ser = mk.get('series') or []; k = mk.get('chart') or 'column'
    leg_ = k not in ('bubble', 'bridge')
    ch = h - (34 if leg_ else 8); svg = ['<svg width="%d" height="%d">' % (w, ch)]
    if k == 'bubble':
        n = max(1, len(ser))
        for i, (t, c) in enumerate(ser):
            cx = 40 + (w - 80) * (((i * 5) % n) + 0.5) / n; cy = 20 + (ch - 50) * (1 - (((i * 3) % n) + 0.5) / n)
            r = 7 + 9 * (((i * 7) % 5) / 4.0)
            svg.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" fill-opacity="0.55" stroke="%s"/>' % (cx, cy, r, c, c))
            svg.append('<text x="%.1f" y="%.1f" font-size="9" text-anchor="middle" fill="#212B36">%s</text>' % (cx, cy - r - 2, esc(t)[:18]))
        svg.append('<line x1="30" y1="%d" x2="%d" y2="%d" stroke="#E5E7EB"/><line x1="30" y1="10" x2="30" y2="%d" stroke="#E5E7EB"/>' % (ch - 20, w - 10, ch - 20, ch - 20))
    elif k == 'bridge':
        up, dn, tot = [c for _, c in ser][:3] if len(ser) >= 3 else ('#16A34A', '#DC2626', '#20355F')
        steps = [0.55, 0.12, -0.08, 0.10, 0.69]; n = len(steps); gw = (w - 40) / n; run = 0
        for i, v in enumerate(steps):
            last = i == n - 1
            lo_, hi_ = (0, v) if i == 0 else (0, sum(steps[:-1])) if last else (min(run, run + v), max(run, run + v))
            col_ = tot if (i == 0 or last) else (up if v >= 0 else dn)
            y0 = ch - 20 - hi_ * (ch - 40); hh = (hi_ - lo_) * (ch - 40)
            svg.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (30 + gw * i + gw * 0.15, y0, gw * 0.7, max(1, hh), col_))
            run = v if i == 0 else run + v
        svg.append('<line x1="30" y1="%d" x2="%d" y2="%d" stroke="#E5E7EB"/>' % (ch - 20, w - 10, ch - 20))
    else:
        n = 12 if k == 'column_line' else 5; gw = (w - 40) / n
        bars = ser[:1]; rest = ser[1:]
        for i in range(n):
            v = 0.45 + 0.35 * (((i * 7) % 11) / 10.0)
            svg.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" rx="1"/>' % (30 + gw * i + gw * 0.2, ch - 10 - v * (ch - 30), gw * 0.6, v * (ch - 30), bars[0][1] if bars else '#20355F'))
        for si, (t, c) in enumerate(rest):
            pts = [(30 + gw * (i + 0.5), ch - 10 - (0.4 + 0.3 * (((i * 5 + si * 4) % 9) / 8.0)) * (ch - 30)) for i in range(n)]
            dash = k == 'column_line' and si == len(rest) - 1
            if mk.get('markers') and si == 0:
                for x_, y_ in pts: svg.append('<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>' % (x_, y_ - 6, x_ + 6, y_, x_, y_ + 6, x_ - 6, y_, c))
            else:
                svg.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2"%s/>' % (' '.join('%.1f,%.1f' % q_ for q_ in pts), c, ' stroke-dasharray="5 3"' if dash else ''))
        svg.append('<line x1="30" y1="%d" x2="%d" y2="%d" stroke="#E5E7EB"/>' % (ch - 10, w - 10, ch - 10))
    svg.append('</svg>')
    leg = ''.join('<span class="lg"><i style="background:%s"></i>%s</span>' % (c, esc(t)) for t, c in ser) if leg_ else ''
    return '%s%s' % (''.join(svg), ('<div class="legend">%s</div>' % leg) if leg else '')


def table_h(p, h):
    """Round B (R20): the height the table itself is drawn at - the compiler's "_content_h" (the rows the build's table
    opens with, wss_layout.frame_card_h), never more than its card; a hand-written spec without it fills the card as before."""
    v = p.get('_content_h') if isinstance(p, dict) else None
    return min(h, int(v)) if isinstance(v, (int, float)) and v > 0 else h


def cell_html(c, ix):
    kind, nm = c.get('kind'), c.get('name')
    w, h = L.num(c.get('width')), L.num(c.get('height'))
    role, item = ix.get(nm, ('', {}))
    chip = '<span class="chip">%d × %d</span>' % (w, h)
    if kind == 'Label' and role == 'chip':   # Round G+J: a legend chip (its colours) or the chip row's caption
        bg_ = item.get('bg') if isinstance(item, dict) else None
        return ('<div class="cell" style="width:%dpx;height:%dpx;box-sizing:border-box;border-radius:%dpx;background:%s;color:%s;font:%d 11px Segoe UI,sans-serif;'
                'display:flex;align-items:center;justify-content:%s;padding:0 6px;white-space:nowrap;overflow:hidden">%s</div>'
                % (w, h, 4 if bg_ else 0, bg_ or 'transparent', (item.get('fg') if isinstance(item, dict) else None) or MUTED, 600 if bg_ else 400,
                   'center' if bg_ else 'flex-start', esc(disp(item))))
    if kind == 'Label':
        t = disp(item) if role not in ('card-title', 'card-tag', 'card-guide', 'card-arrow') else item
        cls = {'banner-title': 'lb-title', 'banner-crumb': 'lb-crumb', 'card-title': 'lb-card', 'card-tag': 'lb-tag', 'kpi-head': 'lb-khead',
               'card-guide': 'lb-guide', 'card-arrow': 'lb-arrow'}.get(role, 'lb-card')
        return '<div class="cell %s" style="width:%dpx;height:%dpx">%s</div>' % (cls, w, h, esc(t))
    if kind == 'CheckBox':
        return ('<div class="cell chk" style="width:%dpx;height:%dpx"><span class="bx">✓</span>%s</div>' % (w, h, esc(item if isinstance(item, str) else disp(item) or 'Show detail')))
    if kind == 'Button':
        cls_ = {'act': 'btn btn-act', 'sec': 'btn btn-sec'}.get(item.get('style') if isinstance(item, dict) else None, 'btn') if role == 'card-button' else 'btn'
        return '<div class="cell %s" style="width:%dpx;height:%dpx">%s</div>' % (cls_, w, h, esc(disp(item) or 'Report'))
    if kind == 'ComboBox':
        return ('<div class="cell combo" style="width:%dpx;height:%dpx"><div class="cl">%s</div><div class="cb">%s<span>▾</span></div></div>'
                % (w, h, esc(disp(item) or nm), esc(disp(item, 'value', 'All'))))
    if kind == 'kpi':
        return ('<div class="cell kpi" style="width:%dpx;height:%dpx"><div class="kt">%s</div><div class="kv">%s</div><div class="kc">%s</div>%s</div>'
                % (w, h, esc((disp(item) or 'KPI').upper()), esc(disp(item, 'value', '0.00M')), esc(disp(item, 'caption', '▲ 0.0%  vs Budget')), chip))
    p = item if isinstance(item, dict) else {}
    mk = mock_of(p)
    th_ = table_h(p, h)   # Round B (R20): the table as tall as the build's opened table, the rest of the card white
    if kind == 'frame' and mk and mk.get('table'):
        return '<div class="cell" style="width:%dpx;height:%dpx">%s%s</div>' % (w, h, mock_table_html(mk, w, th_), chip)
    if kind == 'dchart' and mk and mk.get('series'):
        return '<div class="cell mkc" style="width:%dpx;height:%dpx">%s%s</div>' % (w, h, mock_chart_html(mk, w, h), chip)
    if kind == 'frame':
        return '<div class="cell" style="width:%dpx;height:%dpx">%s%s</div>' % (w, h, table_html(p, w, th_), chip)
    if kind == 'dchart':
        return ('<div class="cell ph chart" style="width:%dpx;height:%dpx">%s<br><small>%s</small>%s</div>'
                % (w, h, esc(CHART_LABEL.get(p.get('chart'), 'Chart')), esc(p.get('note') or 'legend at the bottom, no title inside'), chip))
    if kind == 'widget':
        return ('<div class="cell ph widget" style="width:%dpx;height:%dpx">Widget<br><small>%s</small>%s</div>'
                % (w, h, esc(p.get('note') or 'DB-fed HTML, original design'), chip))
    return '<div class="cell ph" style="width:%dpx;height:%dpx">%s %s%s</div>' % (w, h, esc(kind), esc(nm), chip)


def node_html(n, parent, ix):
    if n.get('type') == 'cell': return cell_html(n, ix)
    t, r, b, l = L.pad4(n.get('padding'))
    css = ['display:flex', 'flex-direction:%s' % ('column' if n['type'] == 'column' else 'row'), 'flex-wrap:nowrap',
           'box-sizing:border-box', 'padding:%dpx %dpx %dpx %dpx' % (t, r, b, l),
           'gap:%dpx %dpx' % (L.num(n.get('vgap')), L.num(n.get('hgap'))),
           'justify-content:%s' % (n.get('justify') or 'flex-start'), 'align-items:%s' % (n.get('align') or 'flex-start')]
    bg = n.get('bgcolor')
    if bg and bg != 'transparent': css.append('background:%s' % bg)
    rad = L.pad4(n.get('radius'))
    if any(rad): css.append('border-radius:%dpx %dpx %dpx %dpx' % rad)
    if n.get('borderBottom'): css.append('border-bottom:%s' % n['borderBottom'])
    if parent in ('root', 'column') and n['type'] == 'row': css.append('width:100%')
    if n['type'] == 'column' and str(bg or '').upper() == '#FFFFFF' and parent == 'row': css.append('position:relative')
    return '<div style="%s">%s</div>' % (';'.join(css), ''.join(node_html(c, n['type'], ix) for c in n.get('cells') or []))


def checks(spec, info, grid):
    out = ['! ' + n for n in info['notes'] if 'raised' not in n] + ['  ' + n for n in info['notes'] if 'raised' in n]
    rows = spec.get('rows') or []
    if len(rows) > 5: out.append('! %d content rows - more than 5 go on two linked screens' % len(rows))
    nk = len(sum(L.split_kpis(spec.get('kpis') or []), [])) if spec.get('kpis') else 0
    if 0 < nk < 3: out.append('  %d KPI card(s), as the spec says - never add cards the user did not ask for (the row spreads them evenly)' % nk)
    W = info['width']
    for ri, row in enumerate(rows):
        for pi, p in enumerate(row.get('panels') or []):
            tag = 'row %d card %d' % (ri + 1, pi + 1)
            if p.get('table') in ('tree', 'entry') and row.get('layout') not in ('1-up', 'hero'):   # Round J: a hero is a 1-up card
                out.append('! %s: a %s table goes alone in a 1-up row, never beside another card' % (tag, 'hierarchy (tree)' if p['table'] == 'tree' else 'entry'))
            if p.get('height') == 'frame' and not p.get('rows') and not p.get('_frame_h'):
                out.append('! %s: "height": "frame" - add "rows": N (the expanded row count) so the mockup draws the table at the '
                           'height the build will give it' % tag)
            cols = p.get('columns') or []
            if len(cols) > 9 and row.get('layout') not in ('1-up', 'hero'):
                out.append('! %s: %d columns - more than 8 data columns go 1-up' % (tag, len(cols)))
            if cols:
                w = L.layouts(W)[row['layout']][pi] - 16   # Round J: per panel (a split row's stacked cards included)
                lab = max(120, int(w * 0.28)) if len(cols) > 1 else w
                rest = (w - lab) // max(1, len(cols) - 1) if len(cols) > 1 else w
                for j, c in enumerate(cols):
                    cw = lab if j == 0 else rest
                    if int(len(str(c)) * L.PX_PER_CHAR['table']) + 10 > cw:
                        out.append('! %s: column "%s" ~%d px does not fit %d px - shorten it or give the table more width'
                                   % (tag, c, int(len(str(c)) * L.PX_PER_CHAR['table']) + 10, cw))
                for lbl in p.get('labels') or []:
                    if int(len(str(lbl)) * L.PX_PER_CHAR['table']) + 10 > lab:
                        out.append('! %s: row label "%s" does not fit the %d px label column' % (tag, lbl, lab))
    return out


def build_sheet(spec, grid, sizes, info):
    W = info['width']
    used_j = [k for k in L.J_ONLY if any(r_.get('layout') == k for r_ in spec.get('rows') or [])]   # Round J: listed only when used
    lines = ['Row width %d - cards: %s' % (W, ' | '.join('%s %s' % (k, '+'.join(map(str, v))) for k, v in
                                                          list(L.std_layouts(W).items()) + [(k, L.layouts(W)[k]) for k in used_j]))]
    if spec.get('header'): lines.append('Banner: navy, 52 high, title left, navigation buttons right (each sized from its text)')
    fl = [k for k in sizes if k[0] == 'ComboBox']
    if fl: lines.append('Filter bar: %d ComboBox(es) %d x %d, sticky, pink rule' % (len(fl), sizes[fl[0]][0], sizes[fl[0]][1]))
    for bi, row in enumerate(L.split_kpis(spec.get('kpis') or [])):
        cw, gap, lp, rp = L.kpi_spacing(len(row), W)
        lines.append('KPI row %d: %d native KPI cards %d x %d, gap %d, %d / %d at the ends (balanced), card padding 12 / 16'
                     % (bi + 1, len(row), cw, L.KPI_H, gap, lp, rp))
    for ri, row in enumerate(spec.get('rows') or []):
        ws = L.layouts(W)[row['layout']]
        parts = []
        for p, w in zip(row.get('panels') or [], ws):
            k = p.get('kind', 'frame')
            what = NATIVE.get(k, k) + ((' - ' + CHART_LABEL.get(p.get('chart'), '')) if k == 'dchart' and p.get('chart') else '')
            parts.append('"%s" card %d: %s' % (p.get('title_text') or disp(p.get('title')) or '-', w, what))
        h = info['rows'][ri][2]
        if row['layout'] in L.SPLIT_STACKED:   # Round J: the stacked cards share the row
            lines.append('Row %d %s: %s · the single card\'s content %d px high, the two stacked cards share it (12 px apart)'
                         % (ri + 1, row['layout'], ' | '.join(parts), h)); continue
        lines.append('Row %d %s: %s%s' % (ri + 1, row['layout'], ' | '.join(parts), (' · content %d px high, every card %d px (title row 30)' % (h, h + 50)) if any(p.get('title') or p.get('title_text') for p in row.get('panels') or []) else (' · content and cards %d px high' % (h + 16))))
    lines.append('White space: 24 px between every band from white wrapper rows (Jedox draws no root gap)')
    return lines


def design_line(spec):
    """3.0.0 (Round H): the screen design above the canvas - page type, pattern and why (report intelligence step 2b); ''
    for a layout without it (every mockup before, byte for byte)."""
    d = spec.get('design') if isinstance(spec.get('design'), dict) else None
    if not d: return ''
    pat = 'your layout: ' + str(d.get('user_layout') or '') if d.get('pattern') == 'user' else 'pattern ' + str(d.get('pattern'))
    kit = ('<br><span style="color:#637381">visual kit: %s</span>' % esc(', '.join(d['kit']))) if d.get('kit') else ''   # 3.0.0 visual kit
    return ('<div style="font-size:13px;color:%s;margin:0 0 10px 2px"><b>%s page</b> · %s%s%s</div>'
            % (INK, esc(str(d.get('page_type') or '').capitalize()), esc(pat), (' - ' + esc(d['reason'])) if d.get('reason') else '', kit))


def main(a):
    if '--mock' in a:   # taken out first: the two positional arguments are checked without it
        i_ = a.index('--mock')
        if i_ + 1 >= len(a): print('CHECKS:\n! --mock needs the path of a mock.json'); return 1
        MOCK.clear(); MOCK.update(json.load(open(a[i_ + 1], encoding='utf8')) or {})
        a = a[:i_] + a[i_ + 2:]
    if len(a) < 2 or a[0] in ('-h', '--help'): print(__doc__); return 0
    spec = norm_spec(json.load(open(a[0], encoding='utf8')))
    try: grid, sizes, info = L.build(spec)
    except ValueError as e:
        print('CHECKS:\n! %s' % e); return 1
    ix = index(spec)
    body = ''.join(node_html(c, 'root', ix) for c in grid['cells'])
    css = ('body{margin:0;padding:16px;background:#DFE3E8;font-family:"Segoe UI",Arial,sans-serif;color:%s;overflow-x:hidden}'
           '#fit{transform-origin:0 0;width:max-content}.root{width:%dpx;background:#fff;display:flex;flex-direction:column}'
           '.cell{box-sizing:border-box;flex:none;position:relative;overflow:hidden}'
           '.lb-title{color:#fff;font-size:22px;font-weight:600;display:flex;align-items:center;white-space:nowrap}'
           '.lb-crumb{color:#C9D2E3;font-size:11px;font-style:italic;display:flex;align-items:flex-end;white-space:nowrap}'
           '.lb-card{color:%s;font-size:20px;font-weight:700;display:flex;align-items:flex-end;white-space:nowrap}'
           '.lb-tag{color:%s;font-size:13px;font-weight:600;display:flex;align-items:flex-end;justify-content:flex-end;white-space:nowrap}'
           '.lb-khead{color:%s;font-size:14px;font-weight:700}'
           '.btn{background:%s;color:#fff;font-size:12px;font-weight:500;border-radius:8px;display:flex;align-items:center;justify-content:center;white-space:nowrap}'
           '.chk{display:flex;align-items:flex-end;gap:6px;font-size:12px;font-weight:600;white-space:nowrap}.bx{width:14px;height:14px;background:%s;color:#fff;font-size:10px;border-radius:3px;display:inline-flex;align-items:center;justify-content:center;margin-bottom:2px}'
           '.combo{display:flex;flex-direction:column;gap:4px;font-size:12px}.cl{font-weight:600}'
           '.cb{border:1px solid %s;border-radius:4px;padding:6px 8px;background:#fff;display:flex;justify-content:space-between}'
           '.kpi{background:#fff;border:1px solid #ECECEC;border-radius:12px;padding:12px 16px}.kt{font-size:13px;font-weight:500;color:%s;white-space:nowrap;overflow:hidden}'
           '.kv{font-size:28px;font-weight:600;line-height:36px}.kc{font-size:13px;color:%s;white-space:nowrap;overflow:hidden}'
           '.ph{background:#E6E8EC;border:1px dashed #9CA3AF;color:#445862;display:flex;flex-direction:column;align-items:center;justify-content:center;font-weight:600;font-size:14px;text-align:center}'
           '.ph small{font-weight:400;font-size:11px}.widget{background:#EDF5FA;border-color:%s}'
           '.tbl{font-size:12px;overflow:hidden}.tr{display:flex;height:20px}.tr.hd{background:%s;color:#fff;font-weight:600;height:26px}'
           '.th,.td{box-sizing:border-box;padding:3px 6px;white-space:nowrap;overflow:hidden;border-bottom:1px solid #F0F0F0}'
           '.tr.tot{background:#F0F0F0;font-weight:700}.tr.inp .td:not(:first-child){background:#E9F3F7}'
           '.chip{position:absolute;right:4px;bottom:4px;background:rgba(32,53,95,.85);color:#fff;font-size:10px;padding:1px 5px;border-radius:6px;font-weight:600}'
           'ul{font-size:12px;max-width:%dpx}li.e{color:#DC2626;font-weight:600}'
           % (INK, info['width'] + 105, PINK, MUTED, NAVY, PINK, NAVY, LINE, MUTED, MUTED, NAVY, NAVY, info['width'] + 105))
    if MOCK:   # --mock: the build's table header look and chart legend (only then - a page without it is unchanged)
        css += ('.tbl.mk{background:#fff}.tr.mh{height:28px;border-bottom:2px solid %s;color:%s;font-weight:700;background:#fff}'
                '.tr.mg{height:24px;color:%s;font-weight:700;background:#fff}.th.grp{border-bottom:0}.th.r{text-align:right}'
                '.tr.mr{height:24px}.tr.mr.tot{background:#F0EEE6;font-weight:700}.mkc{background:#fff}'
                '.legend{display:flex;justify-content:center;gap:16px;font-size:12px;color:%s;height:24px;align-items:center}'
                '.lg i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}' % (NAVY, INK, INK, MUTED))
    if any(isinstance(p_, dict) and (p_.get('guide') or p_.get('arrow')) for r_ in spec.get('rows') or [] for p_ in r_.get('panels') or []):
        # Round J (opt-in): the guide (muted 12 px, right) and the step arrow (navy) in the card header - only then
        css += ('.lb-guide{color:#637381;font-size:12px;font-weight:400;display:flex;align-items:center;justify-content:flex-end;white-space:nowrap}'
                '.lb-arrow{color:%s;font-size:14px;font-weight:700;display:flex;align-items:center;justify-content:center}' % NAVY)
    if any(isinstance(p_, dict) and p_.get('buttons') for r_ in spec.get('rows') or [] for p_ in r_.get('panels') or []):
        # Round D (D1, opt-in): panel buttons - navy action, white secondary (only then: a page without them is unchanged)
        css += '.btn-act{background:%s}.btn-sec{background:#fff;color:%s;box-shadow:inset 0 0 0 1px %s}' % (NAVY, NAVY, NAVY)
    sheet = build_sheet(spec, grid, sizes, info)
    chk = checks(spec, info, grid)
    page = ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>Mockup</title><style>%s</style></head><body><div id="fit">'
            '%s<div class="root">%s</div><ul>%s%s</ul></div><script>(function(){var f=document.getElementById("fit");function z(){'
            'var s=Math.min(1,(innerWidth-32)/f.scrollWidth);f.style.transform="scale("+s+")";document.body.style.height=(f.scrollHeight*s+32)+"px";}'
            'z();addEventListener("resize",z);})();</script></body></html>'
            % (css, design_line(spec), body, ''.join('<li>%s</li>' % esc(x) for x in sheet), ''.join('<li class="e">%s</li>' % esc(x) for x in chk if x.startswith('!'))))
    open(a[1], 'w', encoding='utf8').write(page)
    print('BUILD SHEET:'); [print(' - ' + x) for x in sheet]
    bad = [x for x in chk if x.startswith('!')]
    print('\nCHECKS:', 'OK - nothing expected to be cut off or off the grid' if not bad else '')
    for x in chk: print(x)
    print('\nmockup -> %s' % a[1])
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
