#!/usr/bin/env python3
"""3.0.0 (D31b): the layout spec of a built canvas read back from the file - the inverse of wss_layout.build(), proven
by rebuilding it. Used by wss_layout.py --from-file (loaded only then: a build never parses this file)."""
import json
import wss_layout as L

# ------------------------------------------------------------------ 3.0.0 (D31b): the layout spec read back from a file
class NotOnGrid(ValueError):
    pass


class NoCanvas(ValueError):
    pass


def _is_cell(n, kind=None): return isinstance(n, dict) and n.get('type') == 'cell' and (kind is None or n.get('kind') == kind)
def _kids(n): return [c for c in (n.get('cells') or []) if isinstance(c, dict)]


def _named(n, texts):
    """a component as the spec names it: {"name", "text"} when the file shows a plain text, else the bare name."""
    nm = n.get('name')
    tx = (texts or {}).get(nm)
    return {'name': nm, 'text': tx} if isinstance(tx, str) and tx else nm


def _named_btn(n, texts):
    """a panel button as the compiler's layout spec names it: {"name", "text", "style"} (Round E, E7: --from-file kept the
    text but lost the look - the mockup drew every button pink); _named() when its look is none of the three."""
    st = (texts or {}).get('%s#style' % n.get('name'))
    b = _named(n, texts)
    if not st: return b
    return dict(b, style=st) if isinstance(b, dict) else {'name': b, 'style': st}


def _read_grid(g, texts, vis=None, fvis=None):
    """inverse of L.build(): a canvas grid -> a layout spec. NotOnGrid when a part is not one L.build() makes. vis = {stack
    uid: formula} of the canvas conf's visibility_<uid> properties (E3): a content row's "visible"."""
    cells = _kids(g); i = 0; spec = {}; vis = vis or {}; fvis = fvis or {}
    W = L.num(g.get('maxWidth')) - 105
    if W not in L.GRID_WIDTHS:
        raise NotOnGrid('the canvas maxWidth is %s - a grid canvas is %s' % (g.get('maxWidth'), ' or '.join(str(w + 105) for w in L.GRID_WIDTHS)))
    spec['width'] = W
    if i < len(cells) and cells[i].get('type') == 'row' and (str(cells[i].get('bgcolor')).upper() == L.NAVY or (   # banner (or a
            cells[i].get('radius') == '8px 8px 0px 0px' and cells[i].get('justify') == 'space-between' and cells[i].get('wrap') is False)):   # themed one)
        grp = _kids(cells[i]); hd = {}
        if not grp or len(grp) > 2: raise NotOnGrid('the banner holds %d groups (title / buttons)' % len(grp))
        for j_, c in enumerate(_kids(grp[0])):
            if j_ == 0 and _is_cell(c, 'img'):   # 3.0.0 (customer theme): the logo left of the title
                hd['logo'] = {'name': c.get('name'), 'sheet': c.get('sheet'), 'width': L.num(c.get('width')), 'height': L.num(c.get('height'))}
                continue
            k2_ = _kids(c)
            if c.get('type') == 'column' and len(k2_) == 2 and all(_is_cell(x, 'Label') for x in k2_) and 'title' not in hd:   # finalise: title + subtitle
                hd['title'] = _named(k2_[0], texts); hd['subtitle'] = _named(k2_[1], texts); hd['title_width'] = hd['_title_w'] = L.num(k2_[0].get('width')); continue
            if not _is_cell(c, 'Label'): raise NotOnGrid('the banner title group holds a %s' % (c.get('kind') or c.get('type')))
            key = 'title' if L.num(c.get('height')) == 36 and 'title' not in hd and 'crumb' not in hd else 'crumb'
            if key in hd: raise NotOnGrid('the banner holds more than a title and a crumb')
            hd[key] = _named(c, texts); hd['_%s_w' % key] = L.num(c.get('width'))
        if len(grp) == 2:
            bs = _kids(grp[1])
            if bs and _is_cell(bs[0], 'Label'):   # finalise: "Last refresh" before the buttons
                hd['refresh'] = _named(bs[0], texts); hd['refresh_width'] = L.num(bs[0].get('width')); bs = bs[1:]
            if not all(_is_cell(c, 'Button') for c in bs): raise NotOnGrid('the banner button group holds more than buttons')
            hd['buttons'] = [_named(c, texts) for c in bs]; hd['_btn'] = [(L.num(c.get('width')), L.num(c.get('height'))) for c in bs]
        spec['header'] = hd; i += 1
    if i < len(cells) and cells[i].get('type') == 'column' and (L.PINK.lower() in str(cells[i].get('borderBottom')).lower() or (
            str(cells[i].get('borderBottom')).startswith('3px solid ') and cells[i].get('stickyTop'))):   # filter bar (or a themed one)
        fl = []
        for r_ in _kids(cells[i]):
            for c in _kids(r_):
                if _is_cell(c, 'ComboBox'): fl.append(c.get('name')); continue
                k_ = _kids(c)   # Round A (Prakash): one ComboBox alone in its column stack with a visibility rule
                if c.get('type') == 'column' and len(k_) == 1 and _is_cell(k_[0], 'ComboBox') and c.get('uid') in fvis:
                    fl.append({'name': k_[0].get('name'), 'visible': fvis[c['uid']]}); continue
                raise NotOnGrid('the filter bar holds more than ComboBoxes')
        spec['filters'] = fl; i += 1
    kpis, heads, rows = [], [], []
    chain_ = []   # finalise: the arrows of a KPI chain
    for w_ in cells[i:]:
        bands = _kids(w_)
        if w_.get('type') != 'row' or len(bands) != 1 or bands[0].get('type') != 'row':
            raise NotOnGrid('canvas part %s is not a white wrapper row around one band' % w_.get('id'))
        band = bands[0]; inner = _kids(band)
        if inner and _is_cell(inner[0], 'kpi') and len(inner) > 1 and all(_is_cell(c, 'kpi' if j % 2 == 0 else 'Label') for j, c in enumerate(inner)) \
                and len(inner) % 2 == 1:   # finalise: a KPI chain - an arrow Label between the cards
            if rows: raise NotOnGrid('a KPI row below a content row')
            kpis.append([c.get('name') for c in inner[::2]]); heads.append(None)
            chain_.extend(c.get('name') for c in inner[1::2]); continue
        if inner and all(_is_cell(c, 'kpi') for c in inner):   # a KPI row
            if rows: raise NotOnGrid('a KPI row below a content row')
            if w_.get('uid') in vis: raise NotOnGrid('a KPI row with a visibility formula (only content rows carry "visible")')
            kpis.append([c.get('name') for c in inner]); heads.append(None); continue
        if len(inner) == 1 and inner[0].get('type') == 'column' and len(_kids(inner[0])) == 2 and _is_cell(_kids(inner[0])[0], 'Label') \
                and _kids(_kids(inner[0])[1]) and all(_is_cell(c, 'kpi' if j % 2 == 0 or not any(_is_cell(x, 'Label') for x in _kids(_kids(inner[0])[1])) else 'Label')
                                                      for j, c in enumerate(_kids(_kids(inner[0])[1]))):   # a KPI row with its heading (finalise: or a chain)
            if rows: raise NotOnGrid('a KPI row below a content row')
            if w_.get('uid') in vis: raise NotOnGrid('a KPI row with a visibility formula (only content rows carry "visible")')
            hl, kr = _kids(inner[0]); ks_ = _kids(kr)
            if any(_is_cell(x, 'Label') for x in ks_): chain_.extend(c.get('name') for c in ks_[1::2]); ks_ = ks_[::2]
            kpis.append([c.get('name') for c in ks_]); heads.append(hl.get('name')); continue
        head_ = None
        if len(inner) == 1 and inner[0].get('type') == 'column' and len(_kids(inner[0])) == 2 and _kids(_kids(inner[0])[0]) \
                and all(_is_cell(x, 'Label') for x in _kids(_kids(inner[0])[0])) and _kids(_kids(inner[0])[1]):   # finalise: a section heading
            hr_, cr_ = _kids(inner[0]); head_ = [_named(x, texts) for x in _kids(hr_)]; inner = _kids(cr_)
        widths = [L.measure(c)[0] for c in inner]
        lay = None
        if len(inner) == 2 and any(L.split_col(c) for c in inner) and widths == L.layouts(W)['wide+narrow']:   # Round J: a split row
            lay = 'split-narrow' if L.split_col(inner[1]) else 'split-wide'
            inner = ([inner[0]] + _kids(inner[1])) if lay == 'split-narrow' else (_kids(inner[0]) + [inner[1]])
        lay = lay or next((k for k, v in L.std_layouts(W).items() if v == widths), None) or \
            ('4-up' if widths == L.layouts(W)['4-up'] else None)   # Round J: four equal cards
        if not lay or not all(c.get('type') == 'column' for c in inner):
            raise NotOnGrid('band %s: cards %s px are none of the grid layouts at %d' % (band.get('id'), widths, W))
        panels, h = [], None
        for card in inner:
            parts = _kids(card); pn = {}
            if parts and parts[0].get('type') == 'row':   # the card header: title [checkbox] [tag]
                hdr = _kids(parts[0]); parts = parts[1:]
                if not hdr or not _is_cell(hdr[0], 'Label'): raise NotOnGrid('card %s: the header has no title Label' % card.get('id'))
                pn['title'] = _named(hdr[0], texts)
                if len(hdr) > 1 and _is_cell(hdr[1], 'Label') and L.num(hdr[1].get('height')) == L.GUIDE_H:   # Round J: the guide
                    pn['guide'] = _named(hdr[1], texts); hdr = hdr[:1] + hdr[2:]
                if len(hdr) > 1 and _is_cell(hdr[-1], 'Label') and L.num(hdr[-1].get('width')) == L.ARROW_W:   # Round J: a step arrow
                    pn['arrow'] = _named(hdr[-1], texts); hdr = hdr[:-1]
                for c in hdr[1:]:
                    if 'buttons' in pn: raise NotOnGrid('card %s: the header holds more after its buttons' % card.get('id'))
                    if c.get('type') == 'row' and _kids(c) and all(_is_cell(k, 'Button') for k in _kids(c)):   # Round D (D1): panel buttons
                        pn['buttons'] = [_named_btn(k, texts) for k in _kids(c)]; pn['_pb'] = [(L.num(k.get('width')), L.num(k.get('height'))) for k in _kids(c)]
                    elif _is_cell(c, 'CheckBox') and 'checkbox' not in pn and 'tag' not in pn:
                        pn['checkbox'] = _named(c, texts); pn['_cb_w'] = L.num(c.get('width'))
                    elif _is_cell(c, 'Label') and 'tag' not in pn: pn['tag'] = _named(c, texts)
                    else: raise NotOnGrid('card %s: the header holds a %s' % (card.get('id'), c.get('kind') or c.get('type')))
            if len(parts) >= 2 and _is_cell(parts[0], 'Label') and L.num(parts[0].get('height')) == L.HINT_H:   # finalise: a hint line (build order: hint, chips, content, pager)
                pn['hint'] = _named(parts[0], texts); parts = parts[1:]
            if len(parts) >= 2 and parts[0].get('type') == 'row' and _kids(parts[0]) and all(
                    _is_cell(k, 'Label') and L.num(k.get('height')) == L.CHIP_H for k in _kids(parts[0])):   # Round G+J: a heat legend chip row
                pn['chips'] = [dict({'name': k.get('name'), 'width': L.num(k.get('width'))},
                                    **({'text': texts[k.get('name')]} if isinstance((texts or {}).get(k.get('name')), str) else {}))
                               for k in _kids(parts[0])]
                parts = parts[1:]
            if len(parts) == 2 and parts[-1].get('type') == 'row' and _kids(parts[-1]) and all(_is_cell(k, 'Button') or _is_cell(k, 'Label') for k in _kids(parts[-1])) \
                    and _is_cell(parts[0]) and parts[0].get('kind') == 'frame':   # Round G+J: the pager under a paged table
                pn['pager'] = [dict((lambda x: x if isinstance(x, dict) else {'name': x})(_named(k, texts)), kind=k.get('kind')) for k in _kids(parts[-1])]
                parts = parts[:1]
            if len(parts) != 1: raise NotOnGrid('card %s holds %d content parts (one is built)' % (card.get('id'), len(parts)))
            c = parts[0]
            if c.get('type') == 'column' and _kids(c) and all(_is_cell(k, 'kpi') for k in _kids(c)):
                pn.update({'kind': 'kpi-stack', 'kpis': [k.get('name') for k in _kids(c)]}); ch = L.measure(c)[1]
            elif _is_cell(c) and c.get('kind') in ('frame', 'dchart', 'widget'):
                pn.update({'kind': c.get('kind'), 'sheet': c.get('sheet'), 'name': c.get('name')}); ch = L.num(c.get('height'))
                if c.get('kind') == 'frame' and c.get('isFrozen'):
                    pn['freeze'] = {'rows': L.num(c.get('frozenRows')), 'max_h': L.num(c.get('maxHeight'))}
            else: raise NotOnGrid('card %s: its content is a %s' % (card.get('id'), c.get('kind') or c.get('type')))
            pn['height'] = ch; h = ch if h is None else h
            panels.append(pn)
        row_ = dict({'layout': lay, 'panels': panels}, **({'visible': vis[w_['uid']]} if w_.get('uid') in vis else {}))
        row_['_h'] = L.measure(band)[1]   # Round J: the hero read-back compares the rows' heights
        if head_:
            row_['heading'] = head_[0]
            if len(head_) > 1: row_['subtitle'] = head_[1]
        rows.append(row_)
    # Round J: the first content row is a hero when it is one full-width card, taller than every other row and at most 1.25 x
    # the lowest (wss_layout.hero_target) - the rebuild is the same either way (every card keeps its read height)
    hs_ = [r_['_h'] for r_ in rows[1:]]
    if rows and rows[0]['layout'] == '1-up' and hs_ and all(rows[0]['_h'] > x for x in hs_) and rows[0]['_h'] <= L.HERO_MAX * min(hs_) + 0.5:
        rows[0]['layout'] = 'hero'
    for r_ in rows: r_.pop('_h', None)
    if chain_: spec['kpi_chain'] = {'arrows': chain_}
    if kpis:
        spec['kpis'] = kpis if len(kpis) > 1 else kpis[0]
        if any(heads): spec['kpi_headings'] = heads
    spec['rows'] = rows
    return spec


def _clean(spec):
    """the spec without the measured widths kept for the overrides."""
    s = json.loads(json.dumps(spec))
    for k in [k for k in (s.get('header') or {}) if k.startswith('_')]: s['header'].pop(k)
    for r_ in s.get('rows') or []:
        for p in r_.get('panels') or []: p.pop('_cb_w', None); p.pop('_pb', None)
    return s


def _norm(n):
    """a grid for comparing: no random uids."""
    if isinstance(n, dict): return {k: _norm(v) for k, v in n.items() if k != 'uid'}
    if isinstance(n, list): return [_norm(v) for v in n]
    return n


def _geom(n):
    """what the eye sees of a grid: shape, components, sizes, padding, gaps and colours (keys Jedox adds on save aside)."""
    if not isinstance(n, dict): return n
    keep = ('type', 'kind', 'name', 'sheet', 'padding', 'hgap', 'vgap', 'bgcolor', 'justify', 'align', 'borderBottom', 'radius',
            'stickyTop', 'isFrozen', 'frozenRows', 'maxHeight')
    d = {k: n.get(k) for k in keep if n.get(k) not in (None, '')}
    d['size'] = L.measure(n)
    if n.get('cells'): d['cells'] = [_geom(c) for c in n['cells']]
    return d


import re  # noqa: E402  (3.0.0 customer theme)


def _theme_map(g):
    """{Jedox colour: the file's colour} of a themed canvas (banner = header, bands = background, filter rule = accent);
    {} for the Jedox standard."""
    cells, out = _kids(g), {}
    if cells and cells[0].get('type') == 'row' and cells[0].get('radius') == '8px 8px 0px 0px' and cells[0].get('justify') == 'space-between':
        b = str(cells[0].get('bgcolor') or '').upper()
        if b and b != L.NAVY: out[L.NAVY] = b
    for c in cells[1:3]:
        m = re.match(r'3px solid (#[0-9A-Fa-f]{6})$', str(c.get('borderBottom') or ''))
        if m and c.get('stickyTop') and m.group(1).upper() != L.PINK: out[L.PINK] = m.group(1).upper()
    bg = str(g.get('backdropColor') or '').upper()
    if re.fullmatch(r'#[0-9A-F]{6}', bg) and bg not in (L.BAND_BG, '#FFFFFF'): out[L.BAND_BG] = bg
    return out


def _retheme(n, tm):
    if isinstance(n, list): return [_retheme(x, tm) for x in n]
    if not isinstance(n, dict): return n
    o = {}
    for k, v in n.items():
        if k in ('bgcolor', '_bgcolor', 'backdropColor') and isinstance(v, str): v = tm.get(v.upper(), v)
        elif k.startswith('border') and isinstance(v, str) and L.PINK in v.upper() and L.PINK in tm: v = re.sub(re.escape(L.PINK), tm[L.PINK], v, flags=re.I)
        o[k] = _retheme(v, tm) if isinstance(v, (dict, list)) else v
    return o


def _first_diff(a, b, path='canvas'):
    if type(a) != type(b): return path
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b: return '%s.%s' % (path, k)
            d = _first_diff(a[k], b[k], '%s.%s' % (path, k))
            if d: return d
        return None
    if isinstance(a, list):
        if len(a) != len(b): return '%s: %d parts in the file, %d rebuilt' % (path, len(b), len(a))
        for j, (x, y) in enumerate(zip(a, b)):
            lb = ('%s %s' % (y.get('kind') or y.get('type'), y['name'])) if isinstance(y, dict) and y.get('name') else '%s[%d]' % (path, j)
            d = _first_diff(x, y, lb)
            if d: return d
        return None
    return None if a == b else '%s: %r in the file, %r rebuilt' % (path, b, a)


def from_file(book, sheet=None):
    """3.0.0 (D31b): the layout spec of a canvas read back from a built .wss - the input of wss_edit --layout, so an
    existing report's layout can be changed (a row added, a layout swapped) without its first spec. The spec is proven
    before it is returned: L.build() of it gives the canvas's own grid back - exactly ('identical'), or with the same
    geometry where Jedox added keys on save ('geometry'). Returns (spec, sheet, proof, notes); NotOnGrid when the canvas was
    not made by L.build() (a skeleton's hand-made canvas) or a part of it cannot be expressed as a spec."""
    cs = [sn for sn, sh in book['sheets'].items() if sh.canvas()]
    if sheet is None:
        if not cs: raise NoCanvas('the file has no canvas sheet')
        if len(cs) > 1: raise NoCanvas('the file has %d canvas sheets (%s) - name one with --sheet' % (len(cs), ', '.join(cs)))
        sheet = cs[0]
    if sheet not in cs: raise NoCanvas('sheet %s has no canvas (canvas sheets: %s)' % (sheet, ', '.join(cs) or 'none'))
    sh = book['sheets'][sheet]; g = sh.canvas(); texts = L.canvas_texts(sh)
    vis_all = L.canvas_visibility(sh)
    uids = {n.get('uid') for n, _ in L._iter_stacks(g)}
    # a property naming a stack the canvas no longer has hides nothing (an earlier --layout gave every stack a new uid):
    # ignored here and said once; every other one must sit on a content row's white wrapper (the only place build() puts one)
    dangling = sorted(u for u in vis_all if u not in uids)
    vis = {u: f_ for u, f_ in vis_all.items() if u in uids}
    vis_in = {u: L.vis_unguard(f_) for u, f_ in vis.items()}   # the compiler's own IFERROR(...,TRUE) wrapper is not spec text
    wrappers = {c.get('uid') for c in _kids(g) if c.get('type') == 'row' and len(_kids(c)) == 1 and _kids(c)[0].get('type') == 'row'}
    fbar = [c for c in _kids(g) if c.get('type') == 'column' and c.get('stickyTop')]   # Round A (Prakash): a single ComboBox's stack
    fwraps = {c.get('uid') for fb in fbar for r_ in _kids(fb) for c in _kids(r_)
              if c.get('type') == 'column' and len(_kids(c)) == 1 and _is_cell(_kids(c)[0], 'ComboBox')}
    other = sorted(u for u in vis if u not in wrappers and u not in fwraps)
    raw = _read_grid(g, texts, {u: f_ for u, f_ in vis_in.items() if u in wrappers},
                     {u: f_ for u, f_ in vis_in.items() if u in fwraps})   # the grid itself first: a hand-made canvas says so
    if other: raise NotOnGrid('a visibility formula sits on stack %s, which is no row\'s white wrapper (set in Designer) - --layout would drop it' % other[0])
    used = {r_.get('visible') for r_ in raw.get('rows') or [] if r_.get('visible')} | \
           {f_.get('visible') for f_ in raw.get('filters') or [] if isinstance(f_, dict) and f_.get('visible')}
    n_used = sum(1 for r_ in raw.get('rows') or [] if r_.get('visible')) + sum(1 for f_ in raw.get('filters') or [] if isinstance(f_, dict) and f_.get('visible'))
    if len(used) < len(set(vis_in.values())) or n_used != len(vis):
        raise NotOnGrid('a visibility formula sits on a wrapper that is no content row (the banner, the filter bar or a KPI row)')
    notes = (['%d visibility propert%s name%s stacks that are no longer on the canvas (they hide nothing) - ignored' %
              (len(dangling), 'y' if len(dangling) == 1 else 'ies', 's' if len(dangling) == 1 else '')] if dangling else [])
    spec = _clean(raw)
    for _ in range(2):   # widths L.build() derives from a text it cannot L.measure the same way: kept as given
        built, _s, _i = L.build(spec, root=g, texts=texts)
        hd, hd0 = spec.get('header') or {}, raw.get('header') or {}
        bl = {c.get('name'): c for c, _p in L.iter_cells(built)}
        for key, opt in (('title', 'title_width'), ('crumb', 'crumb_width')):
            if key in hd and L.num((bl.get(L._nm(hd[key], 0, '')) or {}).get('width')) != hd0['_%s_w' % key] and opt not in hd:
                hd[opt] = hd0['_%s_w' % key]
        for j, b in enumerate(hd.get('buttons') or []):
            w_, h_ = hd0['_btn'][j]; c = bl.get(L._nm(b, j, '')) or {}
            if (L.num(c.get('width')), L.num(c.get('height'))) != (w_, h_): hd['buttons'][j] = [L._nm(b, j, ''), w_, h_]
        for ri, r_ in enumerate(spec['rows']):
            for pi, p in enumerate(r_['panels']):
                cw0 = raw['rows'][ri]['panels'][pi].get('_cb_w')
                if p.get('checkbox') and L.num((bl.get(L._nm(p['checkbox'], 0, '')) or {}).get('width')) != cw0: p['checkbox_width'] = cw0
                for j, b in enumerate(p.get('buttons') or []):   # Round D (D1): a panel button of another size keeps its size
                    w_, h_ = raw['rows'][ri]['panels'][pi]['_pb'][j]; c = bl.get(L._nm(b, j, '')) or {}
                    if (L.num(c.get('width')), L.num(c.get('height'))) != (w_, h_): p['buttons'][j] = [L._nm(b, j, ''), w_, h_]
    built, _s, _i = L.build(spec, root=g, texts=texts)
    tm_ = _theme_map(g)   # 3.0.0 customer theme: the canvas in a theme's colours is compared in them
    if tm_:
        built = _retheme(built, tm_)
        notes.append('the canvas has customer-theme colours (%s) - wss_edit.py --layout writes the Jedox ones: run wss_theme.py '
                     'apply-wss on the result' % ', '.join(sorted(set(tm_.values()))))
    if _norm(built) == _norm(g) and sorted(_i['visible'].values()) == sorted(vis.values()):
        return spec, sheet, 'identical', notes
    d = _first_diff(_geom(built), _geom(g))
    if d is None: return spec, sheet, 'geometry', notes
    raise NotOnGrid('the spec read back does not rebuild this canvas - first difference at %s' % d)


# ------------------------------------------------------------------ 3.0.0 (opt-in): wss_check_all.py --changed-only
# The look of a component, never what it reads: a change in these properties of an embedded part (the canvas grid, a
# component's style / size / offsets) cannot change a formula, a read, a selection or an input cell.
LOOK_KEYS = ('grid', 'style', 'size', 'pos_offsets')
_PROP = None


def _look_free(x):
    """an embedded part's XML with the values of the LOOK_KEYS properties blanked."""
    import re
    global _PROP
    if _PROP is None:
        _PROP = re.compile(r'(<wse_property key="(%s)(?:\?[^"]*)?"><vt_value><vt_string>).*?(</vt_string>)' % '|'.join(LOOK_KEYS), re.S)
    return _PROP.sub(lambda m: m.group(1) + m.group(3), x)


def report_state(path):
    """{part: sha1} of a .wss (docProps left out: metadata) and, for the embedded parts, the sha1 without the look keys."""
    import hashlib, zipfile
    full, data = {}, {}
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.startswith('docProps/'): continue
            b = z.read(n)
            full[n] = hashlib.sha1(b).hexdigest()
            if n.startswith('xl/embeddings/') and n.endswith('.xml'):
                data[n] = hashlib.sha1(_look_free(b.decode('utf8', 'replace')).encode('utf8')).hexdigest()
    return {'parts': full, 'data': data}


def folder_sha(folder, exts=('.py',)):
    """one sha1 over the scripts of the plugin: another plugin version never reuses an earlier check."""
    import hashlib, os
    h = hashlib.sha1()
    for f in sorted(os.listdir(folder)):
        if f.endswith(exts):
            h.update(f.encode()); h.update(open(os.path.join(folder, f), 'rb').read())
    return h.hexdigest()


def file_sha(path):
    import hashlib, os
    return hashlib.sha1(open(path, 'rb').read()).hexdigest() if os.path.isfile(path) else None


def changed_only(state, now, prof_sha, args_key, scripts_sha, values_ok, values_sha=None):
    """(reuse the formula test?, the reason in one line). Reused only when the profile, the options, the plugin's scripts
    and every part of the report are the same as at the last --changed-only check - except the LOOK of embedded parts
    (canvas grid, styles, sizes, offsets: a layout or look fix) - and the earlier values file is still there."""
    if not isinstance(state, dict) or not state.get('report'): return False, 'full run - no earlier --changed-only check in this WORK folder'
    if state.get('profile') != prof_sha: return False, 'full run - the model profile changed'
    if state.get('args') != args_key: return False, 'full run - the options changed'
    if state.get('scripts') != scripts_sha: return False, 'full run - the plugin\'s scripts changed'
    if not values_ok or not isinstance(state.get('formula'), str): return False, 'full run - the earlier formula test result is gone'
    if state.get('values') != values_sha: return False, 'full run - the values in WORK/ft are not the ones of the last --changed-only check (another report or run)'
    old, new = state['report'], now
    changed = sorted(n for n in set(old['parts']) | set(new['parts']) if old['parts'].get(n) != new['parts'].get(n))
    if not changed: return True, ('the report is unchanged since the last check - the formula test result is reused (the live data is not read '
                                  'again), every other check runs again')
    data = [n for n in changed if not (n in old.get('data', {}) and n in new.get('data', {}) and old['data'][n] == new['data'][n])]
    if data:
        return False, 'full run - %d part(s) changed beyond the look (%s)' % (len(data), ', '.join(data[:4]))
    return True, ('%d part(s) changed in their look only (canvas grid, styles, sizes) - the formula test result is reused (the live data '
                  'is not read again), every other check runs again' % len(changed))
