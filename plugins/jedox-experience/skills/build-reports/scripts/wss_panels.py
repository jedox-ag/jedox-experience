#!/usr/bin/env python3
"""3.0.0 opt-in panel abilities of wss_compile.py, loaded only when a report.json uses one (a simple report never parses
this file): D29 the certified What-If / Auto Commentary widgets, D28 a custom widget panel, E3 views (rows shown by a
View ComboBox), D30 short chart labels. The compiler sets C (itself) before the first call: every read, caption,
number format and layout comes from it - one source of truth. Keys and refusals: references/panel-options.md."""
import json, os, re, subprocess, sys

C = None   # wss_compile, set by wss_compile.PN()
HERE = os.path.dirname(os.path.abspath(__file__))


# ------------------------------------------------------------------ 3.0.0 (D29): certified What-If / Auto Commentary widgets
D29_KEYS = {'whatif': {'sales', 'discount', 'cost', 'volume', 'levers', 'net_label', 'profit_label'},
            'commentary': {'measure', 'by', 'volume', 'margin', 'cost'}}
D29_COMMON = {'type', 'title', 'q', 'height', 'cube'}
D29_MIN_W = {'whatif': 540, 'commentary': 340}
D29_HTML = {'whatif': os.path.join(HERE, '..', 'assets', 'widgets', 'jx-whatif-widget.html'),
            'commentary': os.path.join(HERE, '..', 'assets', 'widgets', 'jx-commentary-widget.html')}
LEVERS = (('volume', 'vol', 20), ('price', 'price', 10), ('discount', 'disc', 5), ('cost', 'cost', 10))


def d29_measures(p):
    """the measures a What-If / Commentary panel reads (in the order the brief checks them)."""
    if p.get('type') == 'whatif':
        return [p[k] for k in ('sales', 'discount', 'cost', 'volume') if isinstance(p.get(k), str)]
    mg = p.get('margin') if isinstance(p.get('margin'), dict) else {}
    return [x for x in [p.get('measure'), p.get('volume'), mg.get('sales'), mg.get('profit')] if isinstance(x, str)]


def d29_check(m, p, what, f_by_role, f_by_dim, card_w):
    """3.0.0 (D29, opt-in - only when the user asks): the keys of a "whatif" / "commentary" panel, checked before anything
    is built. Both are DISPLAY ONLY certified widgets (assets/widgets/jx-whatif-widget.html, jx-commentary-widget.html):
    the feed reads the selection's numbers with the filters, the widget computes - nothing is written to the cube.
      whatif:     "sales" (required), "discount" / "cost" / "volume" (optional measures; discount and cost reduce sales
                  whatever their sign), "levers": {"volume" | "price" | "discount" | "cost": +/- range, 0 = no slider}
                  (whole numbers 0-50; defaults 20 / 10 / 5 / 10), "net_label" / "profit_label" (the tile names, default
                  Net Sales / Gross Profit); a card of at least 540 px; the comparison bar only with a comparison filter;
      commentary: "measure" (required), "by": {"dim", "elements"} (2-12 members: the largest increase / decrease, the
                  largest share), "volume" (a price and volume split), "margin": {"sales", "profit"} (the margin % and its
                  change in pp), "cost": true (higher is worse); needs a comparison filter; a card of at least 340 px."""
    t = p['type']
    bad = sorted(k for k in p if k not in D29_KEYS[t] | D29_COMMON and not k.startswith('_'))
    if bad:
        m.err.append('%s: a "%s" panel takes %s - not %s' % (what, t, ', '.join('"%s"' % k for k in sorted(D29_KEYS[t])), ', '.join('"%s"' % k for k in bad))); return
    if card_w < D29_MIN_W[t]:
        m.err.append('%s: the %s widget needs a card of at least %d px, this one gives %d - put it in a wider layout (1-up, 2-up or the '
                     'wide card of wide+narrow)' % (what, 'What-If' if t == 'whatif' else 'Auto Commentary', D29_MIN_W[t], card_w)); return
    main_ = 'sales' if t == 'whatif' else 'measure'
    if not isinstance(p.get(main_), str) or not p[main_].strip():
        m.err.append('%s: a "%s" panel needs "%s" (%s)' % (what, t, main_, 'the sales measure the levers move' if t == 'whatif' else 'the measure it comments on')); return
    ms = d29_measures(p)
    for k in (('discount', 'cost', 'volume') if t == 'whatif' else ('volume',)):
        if k in p and not isinstance(p[k], str): m.err.append('%s: "%s" is a measure of %s' % (what, k, m.mdim)); return
    for mm in ms: m.measure_ok(mm, what)
    mg0 = p.get('margin') if isinstance(p.get('margin'), dict) else {}
    dup_ = ms if t == 'whatif' else [x for x in (p.get('measure'), p.get('volume')) if isinstance(x, str)]
    if len(set(dup_)) != len(dup_) or (t == 'commentary' and mg0 and mg0.get('sales') == mg0.get('profit')):
        m.err.append('%s: a measure is named twice (%s)' % (what, ', '.join(ms))); return
    if t == 'whatif':
        lv = p.get('levers', {})
        if not isinstance(lv, dict) or any(k not in [x[0] for x in LEVERS] for k in lv) or \
                any(isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 50 for v in lv.values()):
            m.err.append('%s: "levers" is {"volume" | "price" | "discount" | "cost": a whole number 0-50 (the +/- range in %% or pp; '
                         '0 = no slider)}' % what); return
        if lv.get('discount') and 'discount' not in p:
            m.err.append('%s: a discount slider needs the "discount" measure' % what); return
        if lv.get('cost') and 'cost' not in p:
            m.err.append('%s: a cost slider needs the "cost" measure' % what); return
        if all(LEVERS_ON(p, k) == 0 for k, _w, _d in LEVERS):
            m.err.append('%s: every lever is 0 - a What-If panel moves at least one' % what); return
        for k in ('net_label', 'profit_label'):
            if k in p and (not isinstance(p[k], str) or not p[k].strip() or len(p[k]) > 24 or p[k].strip().startswith(('=', '+', '@'))
                           or re.search(r'[\t\r\n]', p[k])):
                m.err.append('%s: "%s" is a short plain text on one line (at most 24 characters)' % (what, k)); return
    else:
        if 'comparison' not in f_by_role:
            m.err.append('%s: the commentary compares the version with the comparison version - it needs a comparison filter' % what); return
        if 'cost' in p and not isinstance(p['cost'], bool): m.err.append('%s: "cost" is true or false' % what); return
        mg = p.get('margin')
        if mg is not None and (not isinstance(mg, dict) or set(mg) != {'sales', 'profit'} or not all(isinstance(v, str) for v in mg.values())):
            m.err.append('%s: "margin" is {"sales": <measure>, "profit": <measure>} (margin %% = profit / sales)' % what); return
        by = p.get('by')
        if by is not None:
            if not isinstance(by, dict) or set(by) - {'dim', 'elements'} or not isinstance(by.get('elements'), list) or not 2 <= len(by['elements']) <= 12:
                m.err.append('%s: "by" is {"dim", "elements": [2 to 12 members]} (the members the commentary compares)' % what); return
            if by.get('dim') in (m.tdim, m.vdim, m.mdim):
                m.err.append('%s: "by" lists members of another dimension than time, version or measure' % what); return
            if by.get('dim') in f_by_dim:
                m.err.append('%s: "by" lists %s, which the filter %s also selects - drop that filter or list another dimension'
                             % (what, by['dim'], f_by_dim[by['dim']]['var'])); return
            for e in by['elements']: m.need(by.get('dim'), e, what)
            if len(set(by['elements'])) != len(by['elements']): m.err.append('%s: a "by" member is listed twice' % what)


def LEVERS_ON(p, k):
    """the +/- range of one What-If lever: the spec's, else the default when its measure is there (volume and price
    always), 0 = no slider."""
    lv = p.get('levers') if isinstance(p.get('levers'), dict) else {}
    if k in lv: return lv[k]
    if k in ('discount', 'cost') and k not in p: return 0
    return dict((a, d) for a, _w, d in LEVERS)[k]


def d29_feed(m, p, VER_TAG, CMP_T, CMP_TAG):
    """the feed (tag, formula) of a What-If / Commentary widget: labels, then the version's and the comparison's reads at
    the selected period (the comparison per the year rule: Actual and forecasts from the year before)."""
    t = p['type']
    vv = '@' + m.f_by_role['version']['var']
    cv_ = '@' + m.f_by_role['comparison']['var'] if 'comparison' in m.f_by_role else None
    q_ = lambda x: '"%s"' % x.replace('"', '""')
    def rv(mm, extra=None): return '=' + C.read(m, dict({m.mdim: q_(mm)}, **(extra or {})))
    def rc(mm, extra=None): return '=' + C.read(m, dict({m.mdim: q_(mm), m.vdim: cv_}, **dict(({m.tdim: CMP_T} if CMP_T else {}), **(extra or {}))))
    fmt = C.number_format(m, [d29_measures(p)[0]], 'period')
    unit = 'M' if 'M"' in fmt else 'K' if 'K"' in fmt else ''
    feed = [('SER_V', C.caption(m, m.vdim, vv) + VER_TAG)]
    if cv_: feed.append(('SER_C', C.caption(m, m.vdim, cv_) + CMP_TAG))
    feed.append(('UNIT', '="%s"' % unit))
    if t == 'whatif':
        feed.append(('LEVERS', '="%s"' % ','.join('%s:%d' % (w, LEVERS_ON(p, k)) for k, w, _d in LEVERS)))
        feed.append(('L_S', C.caption(m, m.mdim, q_(p['sales']))))
        if p.get('discount'): feed.append(('L_N', '="%s"' % (p.get('net_label') or 'Net Sales').replace('"', '""')))
        if p.get('cost'): feed.append(('L_P', '="%s"' % (p.get('profit_label') or 'Gross Profit').replace('"', '""')))
        if p.get('volume'): feed.append(('L_Q', C.caption(m, m.mdim, q_(p['volume']))))
        pairs = [('S', p['sales'])] + [(tg, p[k]) for tg, k in (('D', 'discount'), ('C', 'cost'), ('Q', 'volume')) if p.get(k)]
        feed += [(tg, rv(mm)) for tg, mm in pairs]
        if cv_: feed += [(tg + '_C', rc(mm)) for tg, mm in pairs]
        return feed
    feed.append(('COST', '=%d' % (1 if p.get('cost') else 0)))
    feed += [('L', C.caption(m, m.mdim, q_(p['measure']))), ('V', rv(p['measure'])), ('C', rc(p['measure']))]
    if p.get('volume'):
        feed += [('L_Q', C.caption(m, m.mdim, q_(p['volume']))), ('Q', rv(p['volume'])), ('Q_C', rc(p['volume']))]
    mg = p.get('margin')
    if mg:
        feed += [('L_M', '="Margin"'), ('MS', rv(mg['sales'])), ('MS_C', rc(mg['sales'])), ('MP', rv(mg['profit'])), ('MP_C', rc(mg['profit']))]
    by = p.get('by')
    if by:
        for e in by['elements']:
            ek = q_(e)
            feed += [('EL', C.caption(m, by['dim'], ek)), ('e_v', rv(p['measure'], {by['dim']: ek})), ('e_c', rc(p['measure'], {by['dim']: ek}))]
    return feed


# ------------------------------------------------------------------ 3.0.0 (D28): a custom widget panel
CUSTOM_KEYS = {'type', 'title', 'q', 'height', 'cube', 'html', 'feed'}
FEED_KINDS = ('measure', 'label', 'text', 'caption')
TAG_RX = re.compile(r'^[A-Za-z_][A-Za-z0-9_]{0,40}$')


def custom_html_path(p):
    h = p.get('html')
    return h if os.path.isabs(h) else os.path.join(C.SPEC_DIR[0] or os.getcwd(), h)


def custom_check(m, p, what, f_by_role):
    """3.0.0 (D28, opt-in - only when the user asks for their own widget): "type": "custom" = the user's widget HTML
    ("html": a file next to the report json) placed like every widget (alone on its own hidden sheet, a card on the grid);
    the compiler writes its feed from "feed" - one row per item, tag in column A, value in column B from row 25:
      {"tag", "measure", "series": "version" (default) | "comparison", "at": {dim: element}}  a bare PALO.DATAC read that
            follows every filter (the comparison per the year rule; "at" pins other dimensions, never the measure);
      {"tag", "label": "version" | "comparison"}   the selected version's / comparison's Name with its year;
      {"tag", "text": "..."}                         a plain text (no formula); {"tag", "caption": {"dim", "element"}} a Name.
    Refused: a missing file, HTML that fails html_check.py --widget (fonts, colours, external code ...), no __exec, a
    certified widget's HTML (use its panel type), no measure read (a widget shows cube data), unknown keys, a bad tag,
    a feed of more than 600 rows (150 until 2026-12-16; the OPEX Variance grid reads 533), and - for a widget on the template parser (parseParams) - a feed of which it reads no tag."""
    bad = sorted(k for k in p if k not in CUSTOM_KEYS and not k.startswith('_'))
    if bad: m.err.append('%s: a "custom" panel takes "html", "feed", "title", "q", "height" - not %s' % (what, ', '.join('"%s"' % k for k in bad))); return
    if not isinstance(p.get('html'), str) or not p['html'].strip():
        m.err.append('%s: a "custom" panel needs "html" - the widget\'s HTML file (next to the report json)' % what); return
    hp = custom_html_path(p)
    if not os.path.isfile(hp): m.err.append('%s: "html" %s - no such file (looked in %s)' % (what, p['html'], os.path.dirname(hp))); return
    try: h = open(hp, encoding='utf8').read()
    except (OSError, UnicodeDecodeError) as e: m.err.append('%s: "html" %s cannot be read as UTF-8 text (%s)' % (what, p['html'], e)); return
    if re.search(r'id="jx-(?:chart|whatif|commentary|planner)"', h):
        m.err.append('%s: "html" is a certified widget of this plugin - use its own panel type ("trend" / "tabs", "whatif", "commentary", "planner")' % what); return
    if 'function __exec' not in h:
        m.err.append('%s: "html" has no function __exec(params) - Jedox has nothing to call, the widget never draws (assets/widget-template.html)' % what); return
    r = subprocess.run([sys.executable, '-I', '-B', os.path.join(C.HERE, 'html_check.py'), hp, '--widget'], capture_output=True, text=True)
    errs = [l[6:].strip() for l in r.stdout.splitlines() if l.startswith('ERROR')]
    if errs or 'RESULT' not in r.stdout:
        m.err.append('%s: "html" fails the widget check (html_check.py --widget): %s' % (what, '; '.join(errs[:3]) or (r.stderr.strip()[-200:] or 'no result'))); return
    fd = p.get('feed')
    if not isinstance(fd, list) or not 1 <= len(fd) <= 600 or not all(isinstance(f_, dict) for f_ in fd):
        m.err.append('%s: "feed" lists 1 to 600 items {"tag", and one of %s}' % (what, ' / '.join('"%s"' % k for k in FEED_KINDS))); return
    reads = 0
    for i, f_ in enumerate(fd):
        w_ = '%s feed item %d' % (what, i + 1)
        kinds = [k for k in FEED_KINDS if k in f_]
        extra = sorted(k for k in f_ if k not in ('tag',) + FEED_KINDS + (('series', 'at') if 'measure' in f_ else ()))
        if not isinstance(f_.get('tag'), str) or not TAG_RX.match(f_['tag']):
            m.err.append('%s: "tag" is a word of letters, digits and _ (at most 41 characters): %s' % (w_, json.dumps(f_)[:120])); return
        if len(kinds) != 1 or extra:
            m.err.append('%s (%s): give exactly one of %s%s' % (w_, f_['tag'], ' / '.join('"%s"' % k for k in FEED_KINDS),
                                                              ('; not %s' % ', '.join('"%s"' % k for k in extra)) if extra else '')); return
        k = kinds[0]; v = f_[k]
        if k == 'measure':
            if not isinstance(v, str): m.err.append('%s (%s): "measure" is a measure of %s' % (w_, f_['tag'], m.mdim)); return
            m.measure_ok(v, w_); reads += 1
            se = f_.get('series', 'version')
            if se not in ('version', 'comparison'): m.err.append('%s (%s): "series" is "version" or "comparison"' % (w_, f_['tag'])); return
            if se == 'comparison' and 'comparison' not in f_by_role:
                m.err.append('%s (%s): "series": "comparison" needs a comparison filter' % (w_, f_['tag'])); return
            at = f_.get('at', {})
            if not isinstance(at, dict) or not all(isinstance(e, str) for e in at.values()):
                m.err.append('%s (%s): "at" is {dimension: element}' % (w_, f_['tag'])); return
            for d_, e in at.items():
                if d_ == m.mdim: m.err.append('%s (%s): "at" pins %s - give the measure as "measure"' % (w_, f_['tag'], d_)); return
                m.need(d_, e, w_)
        elif k == 'label':
            if v not in ('version', 'comparison'): m.err.append('%s (%s): "label" is "version" or "comparison"' % (w_, f_['tag'])); return
            if v == 'comparison' and 'comparison' not in f_by_role:
                m.err.append('%s (%s): "label": "comparison" needs a comparison filter' % (w_, f_['tag'])); return
        elif k == 'text':
            if not isinstance(v, str) or len(v) > 200 or v.strip().startswith(('=', '+', '@')) or re.search(r'[\t\r\n]', v):
                m.err.append('%s (%s): "text" is a plain text on one line of at most 200 characters (no formula)' % (w_, f_['tag'])); return
        else:
            if not isinstance(v, dict) or set(v) != {'dim', 'element'}:
                m.err.append('%s (%s): "caption" is {"dim", "element"}' % (w_, f_['tag'])); return
            m.need(v['dim'], v['element'], w_)
    if not reads:
        m.err.append('%s: the feed reads no measure - a widget on a report shows cube data (give at least one {"tag", "measure"})' % what); return
    sys.path.insert(0, C.HERE)
    import wss_widget_check as WC
    cases, labels = WC.parser_tags(h)
    tags = {f_['tag'] for f_ in fd}
    if cases and not (tags & (cases | labels)):
        m.err.append('%s: the widget\'s parser reads %s - the feed carries none of them (%s); it would draw its "no data" state'
                     % (what, ', '.join(sorted(cases | labels)[:8]), ', '.join(sorted(tags)[:8])))


def custom_feed(m, p, VER_TAG, CMP_T, CMP_TAG):
    """the feed (tag, formula) of a custom panel, in the order given."""
    q_ = lambda x: '"%s"' % x.replace('"', '""')
    vv = '@' + m.f_by_role['version']['var']
    cv_ = '@' + m.f_by_role['comparison']['var'] if 'comparison' in m.f_by_role else None
    out = []
    for f_ in p['feed']:
        if 'measure' in f_:
            ov = dict({d_: q_(e) for d_, e in (f_.get('at') or {}).items()}, **{m.mdim: q_(f_['measure'])})
            if f_.get('series') == 'comparison':
                ov.setdefault(m.vdim, cv_)
                if CMP_T and m.tdim not in (f_.get('at') or {}): ov[m.tdim] = CMP_T
            out.append((f_['tag'], '=' + C.read(m, ov)))
        elif 'label' in f_:
            out.append((f_['tag'], C.caption(m, m.vdim, vv) + VER_TAG if f_['label'] == 'version' else C.caption(m, m.vdim, cv_) + CMP_TAG))
        elif 'text' in f_:
            out.append((f_['tag'], '="%s"' % f_['text'].replace('"', '""')))
        else:
            out.append((f_['tag'], C.caption(m, f_['caption']['dim'], q_(f_['caption']['element']))))
    return out


# ------------------------------------------------------------------ 3.0.0 (E3): rows shown by a View ComboBox
VIEW_KEYS = {'var', 'list', 'default', 'label'}


def view_formula(views, v):
    """the canvas visibility formula of a row shown for view v (or a list of views)."""
    vs = v if isinstance(v, list) else [v]
    t = ['@%s="%s"' % (views['var'], x.replace('"', '""')) for x in vs]
    return '=' + (t[0] if len(t) == 1 else 'OR(%s)' % ','.join(t))


def views_check(m, spec, f_by_role, f_by_dim):
    """3.0.0 (E3, opt-in - only when the user asks to switch parts of a report): "views": {"var", "list": [2-6 short
    names], "default" (else the first), "label" (default "View")} = a ComboBox in the filter bar (custom list from the
    Parameter sheet, rngViewList) writing @var; a row's "view": "X" | ["X", "Y"] shows it only while one of them is
    selected (canvas row visibility, Overview Dashboard: visibility_<uid> = =@varKPI="Finance"). Refused: "view" without
    "views", a view not in the list, a view no row shows, a var a filter uses, bad names (several cubes: on the whole spec)."""
    vw = spec.get('views')
    rows_v = [(ri, row.get('view')) for ri, row in enumerate(spec.get('rows') or []) if 'view' in row]
    if spec.get('_part'): return   # several cubes: compile_report checks the WHOLE spec once (a part drops rows)
    if vw is None:
        if rows_v: m.err.append('row %d: "view" needs "views" on the report ({"var", "list", "default"}: the View ComboBox)' % (rows_v[0][0] + 1))
        return
    if not isinstance(vw, dict) or set(vw) - VIEW_KEYS or not isinstance(vw.get('list'), list):
        m.err.append('views: "views" is {"var": "varView", "list": ["Overview", "Detail"], "default", "label"}'); return
    var, lst = vw.get('var'), vw['list']
    if not isinstance(var, str) or not re.fullmatch(r'[A-Za-z_]\w*', var):
        m.err.append('views: "var" is a plain variable name (varView)'); return
    used = {f.get('var') for f in list(f_by_role.values()) + list(f_by_dim.values())}
    if var in used: m.err.append('views: @%s is a filter\'s variable already - give the View its own (varView)' % var); return
    if not 2 <= len(lst) <= 6 or not all(isinstance(x, str) and x.strip() and len(x) <= 24 and not x.strip().startswith(('=', '+', '@'))
                                         and not re.search(r'[\t\r\n]', x) for x in lst) \
            or len(set(lst)) != len(lst):
        m.err.append('views: "list" holds 2 to 6 different short names (plain text, at most 24 characters)'); return
    vw.setdefault('default', lst[0]); vw.setdefault('label', 'View')
    if vw['default'] not in lst: m.err.append('views: "default" "%s" is not in the list %s' % (vw['default'], lst)); return
    if not isinstance(vw['label'], str) or not vw['label'].strip() or len(vw['label']) > 20:
        m.err.append('views: "label" is a short text (at most 20 characters)'); return
    shown = set()
    for ri, v in rows_v:
        vs = v if isinstance(v, list) else [v]
        if not vs or not all(isinstance(x, str) for x in vs):
            m.err.append('row %d: "view" is one view or a list of views' % (ri + 1)); return
        bad = [x for x in vs if x not in lst]
        if bad: m.err.append('row %d: view "%s" is not in "views" "list" %s' % (ri + 1, bad[0], lst)); return
        shown.update(vs)
    always = len(rows_v) < len(spec.get('rows') or [])
    if not always:
        lonely = [x for x in lst if x not in shown]
        if lonely: m.err.append('views: view "%s" shows no row - every row names other views' % lonely[0])


# ------------------------------------------------------------------ 3.0.0 (D30): short chart labels
SHORT_KINDS = ('column', 'bar', 'stacked', 'stacked100', 'line', 'area', 'waterfall', 'heatmap')
STOP_WORDS = {'and', 'of', 'the', 'for', '&', '-', '–', '—', '/', '|', 'und', 'der', 'die', 'das', 'de', 'la', 'le', 'et'}


def label_budget(kind, w, n, px):
    """characters a category label may take: the slot the drawing gives it (the same geometry as wss_render.py: a
    vertical axis = (w - 54) / n at 10 px; a bar chart = 35 % of the width; a bridge = (w - 20) / n at 9 px; heatmap rows
    35 %, its columns the rest / n) at ~0.6 px per px of font - a little under what Segoe UI needs, so a label that
    passes here passes the drawing."""
    if kind == 'bar': room = w * 0.35 - 8
    elif kind == 'waterfall': room = (w - 20) / max(1, n)
    elif kind == 'heatmap_rows': room = w * 0.35 - 10
    elif kind == 'heatmap_cols': room = (w * 0.65 - 8) / max(1, n)
    else: room = (w - 54) / max(1, n)
    return max(4, int((room - 6) / (px * 0.6)))


def shorten(name, n, common=(), first=1):
    """a label of at most n characters from a Name: stop words go first, then the longest words - a word shared by
    many labels of the axis first - become their first 4 letters + "." (Dishwasher -> Dish.), then 1 letter + "." (D.;
    the first word keeps `first` letters - a second try when two labels collide); then the room left is given back to
    the shortened words (D. -> Dis.); last, a hard cut with "…"."""
    if len(name) <= n: return name
    words = name.split()
    if len(words) > 1:
        kept = [x for x in words if x.lower() not in STOP_WORDS]
        if kept: words = kept
        if len(' '.join(words)) <= n: return ' '.join(words)
    full = list(words); orig = [x.lower() for x in words]
    for cut in (4, 1):
        while len(' '.join(words)) > n:
            k_ = lambda i: max(cut, first) if i == 0 else cut
            cand = [(orig[i] in common, len(x), -i) for i, x in enumerate(words) if len(x) > k_(i) + 1 and (cut == 1 or not x.endswith('.'))]
            if not cand: break
            i = -max(cand)[2]
            was_ = words[i]; w_ = was_.rstrip('.')
            parts_ = [x_ for x_ in w_.split('-') if x_]
            if len(parts_) > 1:   # Hood-Type -> Hood-T. -> H-T.
                words[i] = (parts_[0][:cut] + '-' + parts_[1][:1] + '.') if cut == 4 else '-'.join(x_[:1] for x_ in parts_) + '.'
                if len(words[i]) >= len(was_): words[i] = w_[:k_(i)] + '.'
            else: words[i] = w_[:k_(i)] + '.'
        if len(' '.join(words)) <= n: break
    if len(' '.join(words)) <= n:   # room left: the shortened words get letters back (the first word first, a shared word last)
        grew = True
        while grew:
            grew = False
            for i in sorted(range(len(words)), key=lambda i: (orig[i] in common, i)):
                if not words[i].endswith('.') or '-' in words[i]: continue
                stem = words[i][:-1]
                if len(stem) >= len(full[i]) - 1: continue
                cand_ = stem + full[i][len(stem)] + '.'
                if len(' '.join(words[:i] + [cand_] + words[i + 1:])) <= n: words[i] = cand_; grew = True
        return ' '.join(words)
    t = ' '.join(words) or name
    if n <= 1: return t[:1]
    return t[:n - 1].rstrip() + '…'


def short_labels_setup(m, spec):
    """3.0.0 (D30, opt-in - only when the user asks): "short_labels": true (the slot decides) or a whole number 4-40 (at
    most that many characters) on an axis chart (column, bar, stacked, stacked100, line, area), a bridge or a heatmap.
    Every member caption whose Name does not fit is replaced by a short form (shorten()), stored in p["_short"] and
    written by cap() as plain text - a member that fits keeps its live Name formula (the user's language). The spec's own
    "labels" win. Months are never shortened (their short names fit). Refused: another panel type, a bad value, a
    dimension whose Names the profile does not hold for every member (a guess would show a wrong label), two members
    that would show the same short label. Every shortened label is listed (INFO labels)."""
    names_all = m.prof.get('names') or {}
    for ri, row in enumerate(spec.get('rows') or []):
        for pi, p in enumerate(row.get('panels') or []):
            if 'short_labels' not in p: continue
            what = 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))
            v = p['short_labels']; t = p.get('type')
            if t not in SHORT_KINDS:
                m.err.append('%s: "short_labels" shortens the member captions of an axis chart, a bridge or a heatmap - not a %s' % (what, t)); continue
            if not (v is True or (isinstance(v, int) and not isinstance(v, bool) and 4 <= v <= 40)):
                m.err.append('%s: "short_labels" is true (the slot decides) or a whole number 4-40 (at most that many characters)' % what); continue
            W_ = spec.get('width') or C.L.ROW_W
            if row.get('layout') not in C.LAYOUT_N or W_ not in C.L.GRID_WIDTHS: continue   # the layout / width ERROR is said elsewhere
            w = (p.get('_card_w') or C.L.layouts(W_)[row['layout']][min(pi, C.LAYOUT_N[row['layout']] - 1)]) - 16
            groups = []   # (dim, [elements], budget kind, px)
            if t == 'waterfall':
                pts = [x for x in p.get('_wf') or [] if x[1] is not None]
                d_ = p.get('_dim') or ((p.get('walk') or {}).get('dim') or m.mdim if p.get('walk') else ((p.get('variance') or {}).get('by') or {}).get('dim'))
                groups.append((d_, [x[1] for x in pts], 'waterfall', 9, len(p.get('_wf') or [])))
            elif t == 'heatmap':
                r_ = p.get('rows') or {}
                groups.append((r_.get('dim'), list(r_.get('elements') or []), 'heatmap_rows', 9, len(r_.get('elements') or [])))
                if isinstance(p.get('x'), dict): groups.append((p['x'].get('dim'), list(p['x'].get('elements') or []), 'heatmap_cols', 9, len(p['x'].get('elements') or [])))
            elif isinstance(p.get('x'), dict):
                groups.append((p['x'].get('dim'), list(p['x'].get('elements') or []), 'bar' if t == 'bar' else 'axis', 10, len(p['x'].get('elements') or [])))
            short, own = {}, (p.get('labels') or {}) if isinstance(p.get('labels'), dict) else {}
            ok = True
            if not any(els for _d, els, _k, _p, _n in groups):
                m.short_info = getattr(m, 'short_info', []) + ['%s: no member axis (months keep their short names) - nothing to shorten' % what]
            for d_, els, kind, px, n in groups:
                if not d_ or not els: continue
                nmap = (names_all.get(d_) or {}) if C.has_attr(m, d_, note=False) else {e: e for e in els}
                if C.has_attr(m, d_, note=False) and not nmap:   # the attribute exists but its values were not read (a paged dimension)
                    m.err.append('%s: "short_labels" needs the Names of %s - the profile holds none (save the %s_names probe and build the '
                                 'profile again), or give "labels" by hand' % (what, d_, d_.replace(' ', '_'))); ok = False; break
                # a member the Names probe answered without a Name shows its element (the caption's IF(Name="", element, Name))
                slot_ = label_budget(kind, w, n, px)
                budget = v if v is not True else slot_
                if v is not True and v > slot_:
                    m.short_info = getattr(m, 'short_info', []) + ['%s: %d characters asked, the %s slots hold about %d - the labels may overlap '
                                                                   '(true lets the slot decide)' % (what, v, 'bar' if kind == 'bar' else 'axis', slot_)]
                texts = {e: str(nmap.get(e) or e) for e in els if e not in own}
                cw = {}
                for tx in texts.values():
                    for x in set(tx.lower().split()): cw[x] = cw.get(x, 0) + 1
                common = {x for x, c in cw.items() if c >= 2 and c * 2 >= len(texts)}
                sh = {e: shorten(tx, budget, common) for e, tx in texts.items()}
                for first_ in (3, 5):   # two labels alike: the first word keeps more letters (Mari. / Mobi.), then a cut
                    dup = {x for x in sh.values() if list(sh.values()).count(x) > 1}
                    if not dup: break
                    for e, x in list(sh.items()):
                        if x in dup: sh[e] = shorten(texts[e], budget, common, first_)
                seen = {}
                for e, x in list(sh.items()) + [(e, x) for e, x in own.items() if e in els]:
                    if x in seen and seen[x] != e:
                        m.err.append('%s: "short_labels" would show "%s" for both %s and %s - give "labels" for them by hand'
                                     % (what, x, seen[x], e)); ok = False; break
                    seen[x] = e
                if not ok: break
                for e, x in sh.items():
                    if x != texts[e]: short[str(e)] = x
                if short:
                    m.short_info = getattr(m, 'short_info', []) + ['%s: %s (at most %d characters)' % (
                        what, '; '.join('%s -> %s' % (texts[e], short[str(e)]) for e in els if str(e) in short), budget)]
            if ok: p['_short'] = short


# ------------------------------------------------------------------ 3.0.0 (E4): the splash "like" command, the guarded copy
E4_KEYS = ('like', 'copy_if_data')


def e4_wanted(sp):
    """True when a grid's "splash" asks for an E4 option ("like" / "copy_if_data") - else the splash is built as before."""
    return isinstance(sp, dict) and any(k in sp for k in E4_KEYS)


def e4_check(m, p, rdim, what):
    """3.0.0 (E4, opt-in - only when the user asks): two options inside an input panel's "splash":
      "like": true | [{"version": "Actual", "year": -1}, ...]  (1-3 entries; "year" = years from the grid's year, -5..5, or a
              year element) - one more dropdown entry per source, "Spread amount like <version> <year>": Jedox's like
              command ("60000 like Actual;2026", KB "Splashing Commands: Like") needs a NUMBER, so the grid gets ONE
              "Amount to spread" cell above its header; the entry spreads that amount over the cell's base cells in the
              shares of the source. An empty / zero / negative amount gives "##0%" (increase by 0 % - nothing changes).
              true = the Actual of the year before.
      "copy_if_data": true - the default list's "Copy Actual <year before>" copies only while that Actual holds data on
              the grid's rows and pins (a live read on the Parameter sheet), else it reads "No Actual <year> to copy" and
              sends ##0% - without it the copy would empty the cells.
    Refused: line-item grids, listed (flat) rows for copy_if_data, own "commands" with copy_if_data, no Actual version,
    a source equal to the grid's own version and year, a time naming the year cannot be built in, bad shapes."""
    sp = p['splash']
    if rdim == m.mdim:
        m.err.append('%s: "splash" "like" / "copy_if_data" are not available on line-item grids (rows = %s) yet' % (what, m.mdim)); return
    acts = [v for v in m.els[m.vdim] if C.ACTUAL_RX.match(v)]
    pat = m.pat or {}
    if not pat.get('year') or '{yyyy}' not in pat['year'] or not C.T.build_expr(pat, 'year', '(VALUE(x)-1)', None):
        m.err.append('%s: "splash" "like" / "copy_if_data" need a year naming with the full year ({yyyy}); %s is %s' % (what, m.tdim, C.T.describe(m.pat))); return
    if 'like' in sp:
        lk = sp['like']
        if lk is True:   # = the Actual of the year before, checked as that source
            if not acts: m.err.append('%s: "splash" "like": true reads the Actual of the year before - %s has no Actual version; name the '
                                      'source ({"version", "year"})' % (what, m.vdim)); return
            lk = [{'version': acts[0], 'year': -1}]
        if not isinstance(lk, list) or not 1 <= len(lk) <= 3 or not all(isinstance(x, dict) for x in lk):
            m.err.append('%s: "splash" "like" is true or 1 to 3 sources [{"version": "Actual", "year": -1}]' % what); return
        else:
            seen = set()
            for x in lk:
                bad = sorted(k for k in x if k not in ('version', 'year', 'fixed'))
                if bad or not isinstance(x.get('version'), str):
                    m.err.append('%s: "splash" "like" source %s - give "version", "year" and "fixed" only' % (what, json.dumps(x)[:80])); return
                if not m.need(m.vdim, x['version'], '%s "splash" "like"' % what): return
                fx_ = x.get('fixed')
                if fx_ is not None:   # the source on another element of a pinned dimension (the Actual on "All Order Status")
                    rows_d = (p.get('rows') or {}).get('dim')
                    if not isinstance(fx_, dict) or not fx_ or not all(isinstance(a, str) and isinstance(b, str) for a, b in fx_.items()):
                        m.err.append('%s: "splash" "like" "fixed" is {dimension: element}' % what); return
                    for d_, e_ in fx_.items():
                        if d_ in (m.mdim, m.vdim, m.tdim, rows_d) or d_ not in m.dims:
                            m.err.append('%s: "splash" "like" "fixed" %s - name another dimension of %s than the measure, version, time and '
                                         'the rows' % (what, d_, m.cube)); return
                        if not m.need(d_, e_, '%s "splash" "like" "fixed"' % what): return
                        twice = [o for o in m.dims if o != d_ and e_ in (m.els.get(o) or [])]
                        if twice:   # the command names the element alone (KB): it must not exist in another dimension
                            m.err.append('%s: "splash" "like" "fixed" "%s" is an element of %s too - the like command could not tell them apart'
                                         % (what, e_, ', '.join(twice))); return
                y = x.get('year', 0)
                if isinstance(y, bool) or not (isinstance(y, int) and -5 <= y <= 5) and not isinstance(y, str):
                    m.err.append('%s: "splash" "like" "year" is a whole number -5..5 (years from the grid\'s year) or a year element' % what); return
                if isinstance(y, str):
                    py_ = C.T.parse(m.pat, y, 'year')
                    if not py_ or py_[0] != 'year' or not m.need(m.tdim, y, '%s "splash" "like" "year"' % what):
                        m.err.append('%s: "splash" "like" "year" "%s" is no year element of %s' % (what, y, m.tdim)); return
                gy_ = C.plan_year(m, p)
                if isinstance(y, int) and y:
                    tgt_ = [C.T.make(m.pat, 'year', gy_ + y)] if gy_ is not None else None
                    if tgt_ and tgt_[0] not in m.els[m.tdim]:
                        m.err.append('%s: "splash" "like" %s %+d of the grid\'s year %s is %s, which is no element of %s - the splash would fail'
                                     % (what, x['version'], y, p.get('year') or (p.get('_year_picker') or {}).get('default'), tgt_[0], m.tdim)); return
                    if gy_ is None or p.get('_year_picker'):   # the filter / the grid's picker picks the year: the years whose source is missing
                        miss_ = [r_ for r_ in C.year_roots(m) if (C.T.parse(m.pat, r_, 'year') or (None, None))[1] is not None
                                 and C.T.make(m.pat, 'year', C.T.parse(m.pat, r_, 'year')[1] + y) not in m.els[m.tdim]]
                        if miss_: m.e4_info = getattr(m, 'e4_info', []) + ['%s: splash "like" %s %+d - in %s that year is no element of %s, the entry '
                                                                           'fails there' % (what, x['version'], y, ', '.join(miss_), m.tdim)]
                key = (x['version'], y, json.dumps(x.get('fixed') or {}, sort_keys=True))
                if key in seen: m.err.append('%s: "splash" "like" names %s %s twice' % (what, x['version'], y)); return
                seen.add(key)
                gv = p.get('version') if isinstance(p.get('version'), str) else None
                if gv == x['version'] and (y == 0 or (isinstance(y, str) and y == str(p.get('year')))):
                    m.err.append('%s: "splash" "like" %s of the grid\'s own year is the grid itself - name another version or year' % (what, gv)); return
    if 'copy_if_data' in sp:
        if sp['copy_if_data'] is not True:
            m.err.append('%s: "splash" "copy_if_data" is true (or left out)' % what); return
        if sp.get('commands'):
            m.err.append('%s: "splash" "copy_if_data" guards the DEFAULT list\'s "Copy Actual" entry - with your own "commands" there is '
                         'none to guard; drop one of them' % what); return
        if not acts:
            m.err.append('%s: "splash" "copy_if_data" - %s has no Actual version, the list has no copy entry to guard' % (what, m.vdim)); return
        if not (p.get('rows') or {}).get('root'):
            m.err.append('%s: "splash" "copy_if_data" reads the Actual on the rows\' root - give the rows a "root"' % what); return
    m.e4_info = getattr(m, 'e4_info', []) + ['%s: splash%s%s' % (
        what, (' "like" - an "Amount to spread" cell above the grid, the dropdown spreads it like %s' % ', '.join(
            _src_text(*x) for x in like_sources(m, p))) if 'like' in sp else '',
        '%s"copy_if_data" - "Copy Actual" copies only while that Actual holds data on the grid\'s rows and pins (else it reads "No Actual <year> to copy" and changes nothing)' % ('; ' if 'like' in sp else ' ')
        if sp.get('copy_if_data') else '')]


def like_sources(m, p):
    """[(version, year offset int | year element str)] of a grid's "like" option."""
    lk = p['splash'].get('like')
    if lk is True:
        return [(next(v for v in m.els[m.vdim] if C.ACTUAL_RX.match(v)), -1)]
    return [(x['version'], x.get('year', 0)) + ((x['fixed'],) if x.get('fixed') else ()) for x in lk or []]


def _year_of(m, tref, y, key=False):
    """the Excel expression of the source year: a year element, or the grid's year moved by y - in a splash command the
    form of the default copy entry ((VALUE(...)-1), proven), as a read coordinate a text key (TEXT(...,"0"), as D26c)."""
    if isinstance(y, str): return '"%s"' % y.replace('"', '""')
    ye = C.year_expr(m.pat, tref)
    return C.T.build_expr(m.pat, 'year', ('TEXT(VALUE(%s)%+d,"0")' if key else '(VALUE(%s)%+d)') % (ye, y), None)


def _src_text(v, y, fx=None):
    """a "like" source for the INFO line: Actual of the year before, Budget 2026, ..."""
    at = (' at %s' % ', '.join('%s "%s"' % kv for kv in fx.items())) if fx else ''
    if isinstance(y, str): return '%s %s%s' % (v, y, at)
    return '%s %s%s' % (v, 'of the grid\'s year' if y == 0 else 'of the year before' if y == -1 else '%+d years' % y, at)


def _cmd_el(e):
    """an element as a splash command names it: quoted when it holds a blank, ; : or " (KB)."""
    return '""%s""' % e.replace('"', '""""') if re.search(r'[\s;:"]', e) else e.replace('"', '""')


def e4_commands(m, p, tag, cmds, tref, amt, sheet, rdim, root, meas):
    """the splash list with the E4 entries: (cmds, None). "like" entries go before the copy entry (it stays last);
    "copy_if_data" adds the reads of the source Actual on the Parameter sheet (one per typed measure, at the rows' root and
    the grid's pins) and makes the copy entry SAFE: its value and label are IF(rngCopyOk, the copy, "##0%" / "No Actual
    <year> to copy"). The dropdown keeps the plain list source (=rngTargetList_<panel>, proven in Jedox): a formula as the
    list source (IF(...)) shows no dropdown at all (C4 import 2026-11-27)."""
    sp = p['splash']
    out = list(cmds)
    copy_ = out[-1] if out and str(out[-1][0]).startswith('="copy ') else None
    if copy_: out = out[:-1]
    if sp.get('like'):
        for src_ in like_sources(m, p):
            v, y = src_[0], src_[1]
            ext = ''.join(';' + _cmd_el(e_) for e_ in (src_[2] if len(src_) > 2 else {}).values())   # the source's other elements (KB: only what differs)
            ye = _year_of(m, tref, y)
            ye_c = ('""""&%s&""""' % ye) if re.search(r'[\s;:"]', C.T.make(m.pat, 'year', 2026) or '') else ye   # KB: names with a blank in quotes
            out.append(('=IF(N(%s)>0,TEXT(ROUND(%s,0),"0")&" like %s;"&%s%s,"##0%%")' % (amt, amt, _cmd_el(v), ye_c, ('&"%s"' % ext) if ext else ''),
                        '=LOCALIZE("Spread amount like %s")&" "&%s' % (v.replace('"', '""'), ye)))   # no "|" key: Jedox shows it (C4 import)
    src = None
    if copy_:
        if not sp.get('copy_if_data'): out.append(copy_)
        else:
            acts = [v for v in m.els[m.vdim] if C.ACTUAL_RX.match(v)]
            prev = _year_of(m, tref, -1, key=True)
            reads = []
            for i, mm in enumerate(meas[:4]):
                n_ = 'rngCopyData_%s_%d' % (tag, i + 1)
                m.cmp.append((n_, '=' + C.read(m, {rdim: root, m.mdim: '"%s"' % mm.replace('"', '""'), m.tdim: prev,
                                                     m.vdim: '"%s"' % acts[0].replace('"', '""')})))
                reads.append('N(%s)<>0' % n_)
            m.cmp.append(('rngCopyOk_%s' % tag, '=IFERROR(OR(%s),FALSE())' % ','.join(reads)))   # a missing year: no copy (never an error)
            ok_, py_ = 'rngCopyOk_%s' % tag, _year_of(m, tref, -1)
            out.append(('=IF(%s,%s,"##0%%")' % (ok_, copy_[0][1:]),   # no data: increase by 0 % - nothing changes
                        '=IF(%s,LOCALIZE("Copy %s")&" "&%s,"No %s "&%s&" to copy")' % (ok_, acts[0].replace('"', '""'), py_, acts[0].replace('"', '""'), py_)))
    return out, src


# ------------------------------------------------------------------ 3.0.0 (D27): the planning grid's own Year ComboBox
D27_KEYS = ('var', 'default', 'label')


def d27_check(m, p, rdim, what, f_by_role, f_by_dim, spec):
    """3.0.0 (D27, opt-in - only when the user asks): "year_picker": true | {"var": "varGridYear", "default": "2027",
    "label": "Planning year"} on an input panel = the grid's OWN Year ComboBox at the end of the filter bar: the grid shows
    and writes the year it selects (its months, its lock, its reference columns' years, its splash list) while the KPI
    cards, charts and tables keep following the report's Time filter (D26b's fixed "year", made selectable). It lists the
    years of the report's year picker (rngYearList); "default" = one of them (else the planning year, the last).
    Refused: together with "year", line-item grids, a variable a filter or the View ComboBox uses, a default that is not
    in the list, two grids on one variable with another default or label, bad shapes."""
    yp = p.get('year_picker')
    if yp is None or yp is False: return
    if yp is True: yp = {}
    if not isinstance(yp, dict) or sorted(k for k in yp if k not in D27_KEYS):
        m.err.append('%s: "year_picker" is true or {"var": "varGridYear", "default": "<year>", "label": "Planning year"}' % what); return
    if rdim == m.mdim:
        m.err.append('%s: "year_picker" on a line-item grid (rows = %s) is not available yet - the Time filter sets its year' % (what, m.mdim)); return
    if p.get('year') is not None:
        m.err.append('%s: "year" (always that year) and "year_picker" (the grid\'s own Year ComboBox) contradict each other - ASK THE USER '
                     'which one' % what); return
    var = yp.get('var', 'varGridYear')
    if not isinstance(var, str) or not re.fullmatch(r'[A-Za-z_]\w*', var):
        m.err.append('%s: "year_picker" "var" is a plain variable name (varGridYear)' % what); return
    used = {str(f.get('var')).lower() for f in list(f_by_role.values()) + list(f_by_dim.values())}
    if var.lower() in used or (isinstance(spec.get('views'), dict) and str(spec['views'].get('var')).lower() == var.lower()):
        m.err.append('%s: "year_picker" @%s is a filter\'s variable already - give the grid its own (varGridYear)' % (what, var)); return
    label = yp.get('label', 'Planning year')
    if not isinstance(label, str) or not label.strip() or len(label) > 20 or label.strip().startswith(('=', '+', '@')) or re.search(r'[\t\r\n]', label):
        m.err.append('%s: "year_picker" "label" is a short plain text (at most 20 characters)' % what); return
    roots = C.year_roots(m)
    dflt = yp.get('default', roots[-1] if roots else None)
    if isinstance(dflt, int) and not isinstance(dflt, bool):
        m.err.append('%s: "year_picker" "default" is a year element as text ("%d")' % (what, dflt)); return
    if not isinstance(dflt, str) or dflt not in roots:
        m.err.append('%s: "year_picker" "default" %s is not one of the years it lists (%s - the report\'s year list)' % (what, json.dumps(dflt), ', '.join(roots)))
        return
    for o in getattr(m, 'year_pickers', []):
        if o['var'] == var and (o['default'] != dflt or o['label'] != label):
            m.err.append('%s: two grids share "year_picker" @%s with another default or label - one variable is one ComboBox' % (what, var)); return
    p['_year_picker'] = {'var': var, 'default': dflt, 'label': label}
    m.year_pickers = getattr(m, 'year_pickers', []) + [p['_year_picker']]
    m.e4_info = getattr(m, 'e4_info', []) + ['%s: "year_picker" - the grid follows its own ComboBox "%s" (@%s: %s, opens on %s); KPI cards, '
                                              'charts and tables follow the %s filter' % (what, label, var, ', '.join(roots), dflt, m.tdim)]


# ------------------------------------------------------------------ 3.0.0 (opt-in): the write-back Planner (pricing, no splash)
PLANNER_KEYS = {'type', 'title', 'q', 'height', 'cube', 'dim', 'measures', 'version', 'reference', 'fixed', 'labels'}
PLANNER_HTML = os.path.join(HERE, '..', 'assets', 'widgets', 'jx-planner-widget.html')
PLANNER_MIN_W = 400
PLANNER_ROW = 50   # the guarded write cells start in D50 (the hackathon Planner / Driver Tree): the feed (row 25 on) stays above


def planner_check(m, p, what, f_by_role, f_by_dim, card_w):
    """3.0.0 (opt-in - only when the user asks for a write-back planner): "type": "planner" = the certified widget
    assets/widgets/jx-planner-widget.html that plans the values of ONE element - the selection of the report's filter on
    "dim" (a product) - in a cube WITHOUT a time dimension (a pricing cube: List Price, Discount %, Standard Cost), and
    writes them with NO splash, through the guarded pattern (references/widget-data-flow.md): __set -> the target cell D50
    -> parser cells -> a guard (the payload's stamp equals the live version^element AND the version is not Actual AND the
    element is a base element) -> one PALO.SETDATAIF per measure, splash FALSE() -> disarmed after 1.5 s.
      {"type": "planner", "cube": "Pricing", "dim": "Products", "measures": ["List Price", "Planned Discount %",
       "Standard Cost"], "version": "Budget" (else the Version filter), "reference": "Actual" (a read-only column),
       "fixed": {dimension: base element} (any other dimension of the cube), "labels": {measure: "short text"}}
    Refused: a cube that is not in the profile, that has a time dimension, or another dimension without "fixed"; "dim"
    without a report filter on it, or not in the cube; 1-4 measures that are numbers of the cube and that no cube rule
    calculates; an Actual "version"; a consolidated "fixed" element; a card under 400 px; unknown keys. Building it is
    no database write; testing it is - ask the user first."""
    bad = sorted(k for k in p if k not in PLANNER_KEYS and not k.startswith('_'))
    if bad: m.err.append('%s: a "planner" panel takes %s - not %s' % (what, ', '.join('"%s"' % k for k in sorted(PLANNER_KEYS - {'type'})), ', '.join('"%s"' % k for k in bad))); return
    if 'height' in p and (isinstance(p['height'], bool) or not isinstance(p['height'], int) or not 120 <= p['height'] <= 900):
        m.err.append('%s: "height" is a whole number of px (120-900)' % what); return
    if card_w < PLANNER_MIN_W:
        m.err.append('%s: the Planner needs a card of at least %d px, this one gives %d - put it in a wider layout' % (what, PLANNER_MIN_W, card_w)); return
    cubes = m.prof.get('cubes') or {}
    cu = p.get('cube')
    if not isinstance(cu, str) or cu not in cubes:
        m.err.append('%s: a "planner" needs "cube" - the cube it writes (a cube of the model profile: %s)' % (what, ', '.join(cubes))); return
    cc = cubes[cu]; dims = list(cc.get('dims') or []); roles = cc.get('roles') or {}
    if roles.get('time'):
        m.err.append('%s: the Planner writes a cube without a time dimension (pricing: version x element x measure) - %s has %s; plan '
                     'it in a planning grid ("type": "input")' % (what, cu, roles['time'])); return
    vdim, mdim = roles.get('version'), roles.get('measure')
    if not vdim or not mdim:
        m.err.append('%s: cube %s needs a version and a measure dimension (model profile roles) for the Planner' % (what, cu)); return
    d = p.get('dim')
    if not isinstance(d, str) or d not in dims or d in (vdim, mdim):
        m.err.append('%s: "dim" is the dimension of %s whose element the Planner plans (one of %s)' % (what, cu, ', '.join(x for x in dims if x not in (vdim, mdim)))); return
    f_ = f_by_dim.get(d)
    if not f_:
        m.err.append('%s: the Planner plans the element a filter selects - the report needs a filter on %s ({"dim": "%s", "var": ...})' % (what, d, d)); return
    fx = p.get('fixed') or {}
    if not isinstance(fx, dict) or not all(isinstance(a, str) and isinstance(b, str) for a, b in fx.items()):
        m.err.append('%s: "fixed" is {dimension: base element}' % what); return
    types = m.prof.get('types') or {}
    for x in dims:
        if x in (vdim, mdim, d): continue
        if x not in fx:
            m.err.append('%s: cube %s has %s too - pin it with "fixed": {"%s": <base element>} (the Planner writes base cells only)' % (what, cu, x, x)); return
    for a, b in fx.items():
        if a not in dims or a in (vdim, mdim, d):
            m.err.append('%s: "fixed" %s is no other dimension of %s' % (what, a, cu)); return
        if b not in ((m.prof.get('elements') or {}).get(a) or []):
            m.err.append('%s: "fixed" %s "%s" is no element of %s' % (what, a, b, a)); return
        if (types.get(a) or {}).get(b) == 'consolidated':
            m.err.append('%s: "fixed" %s "%s" is a consolidation - the Planner writes base cells only (no splash)' % (what, a, b)); return
    ms = p.get('measures')
    if not isinstance(ms, list) or not 1 <= len(ms) <= 4 or not all(isinstance(x, str) for x in ms) or len(set(ms)) != len(ms):
        m.err.append('%s: "measures" lists 1 to 4 different measures of %s (List Price, Discount %%, Standard Cost)' % (what, mdim)); return
    els = (m.prof.get('elements') or {}).get(mdim) or []
    for x in ms:
        if x not in els: m.err.append('%s: "%s" is no measure of %s' % (what, x, mdim)); return
        if (types.get(mdim) or {}).get(x) == 'string': m.err.append('%s: "%s" is a text measure - the Planner writes numbers' % (what, x)); return
        if (types.get(mdim) or {}).get(x) == 'consolidated': m.err.append('%s: "%s" is a consolidated measure - the Planner writes base cells only' % (what, x)); return
    rules = ((m.prof.get('rules') or {}).get(cu))
    if rules is None:
        m.err.append('%s: the model profile has no cube rules of %s - add modeller_CubeRules of %s to raw.json "rules" and rebuild the profile, '
                     'so no value is written onto a rule-calculated cell' % (what, cu, cu)); return
    import wss_model_profile as P
    vs = [p['version']] if isinstance(p.get('version'), str) else [v for v in ((m.prof.get('elements') or {}).get(vdim) or []) if not C.ACTUAL_RX.match(v)]
    for x in ms:
        hit = [v for v in vs if (lambda r_: r_ and not r_.get('stet'))(P.rule_for(rules, dict(fx, **{mdim: x, vdim: v}), True))]   # 2026-12-08: with the pins the Planner writes
        if hit: m.err.append('%s: "%s" is calculated by a cube rule of %s in %s - the Planner writes inputs only' % (what, x, cu, ', '.join(hit[:3]))); return
    v = p.get('version')
    if v is not None:
        if not isinstance(v, str) or v not in ((m.prof.get('elements') or {}).get(vdim) or []):
            m.err.append('%s: "version" "%s" is no element of %s' % (what, v, vdim)); return
        if C.ACTUAL_RX.match(v): m.err.append('%s: "version" "%s" is the Actual version - it is never written; plan a Budget or forecast version' % (what, v)); return
    elif vdim != m.vdim or 'version' not in f_by_role:
        m.err.append('%s: the Planner writes the version the Version filter selects - cube %s has %s, the filter %s; give "version"' % (what, cu, vdim, m.vdim)); return
    rf = p.get('reference')
    if rf is not None and (not isinstance(rf, str) or rf not in ((m.prof.get('elements') or {}).get(vdim) or []) or rf == v):
        m.err.append('%s: "reference" is another version of %s (a read-only column, e.g. "Actual")' % (what, vdim)); return
    lb = p.get('labels')
    if lb is not None and (not isinstance(lb, dict) or any(k not in ms or not isinstance(t, str) or not t.strip() or len(t) > 24 or re.search(r'[\t\r\n]', t)
                                                           for k, t in lb.items())):
        m.err.append('%s: "labels" is {measure: "short text"} (at most 24 characters, one line)' % what); return
    p['_planner'] = {'cube': cu, 'dims': dims, 'vdim': vdim, 'mdim': mdim, 'var': f_['var']}
    m.e4_info = getattr(m, 'e4_info', []) + ['%s: Planner - writes %s of the %s selected (@%s) into %s %s, base elements only (no splash), through '
                                              'the guarded pattern (stamp, writable flag, PALO.SETDATAIF, disarm); a test write needs the user\'s OK'
                                              % (what, ', '.join(ms), d, f_['var'], cu, v or 'of the Version filter')]


def planner_cells(m, p, tag):
    """(feed, cells): the Planner's feed (tag, formula) from row 25 and its guarded write cells {"D50": formula, ...} on the
    widget's own sheet. The target D50 stays EMPTY (__set writes the payload into it)."""
    pl = p['_planner']; cu, d, var = pl['cube'], p['dim'], pl['var']
    q_ = lambda x: '"%s"' % x.replace('"', '""')
    vv = q_(p['version']) if isinstance(p.get('version'), str) else '@' + m.f_by_role['version']['var']
    def coords(ver, mm):
        out = []
        for x in pl['dims']:
            if x == pl['vdim']: out.append(ver)
            elif x == pl['mdim']: out.append(q_(mm))
            elif x == d: out.append('@' + var)
            else: out.append(q_(p['fixed'][x]))
        return ','.join(out)
    R = PLANNER_ROW
    ms = p['measures']; n = len(ms)
    acts = [v for v in (m.prof.get('elements') or {}).get(pl['vdim']) or [] if C.ACTUAL_RX.match(v)]
    open_ = 'NOT(OR(%s))' % ','.join('%s="%s"' % (vv, a) for a in acts) if acts else 'TRUE()'
    cells = {'D%d' % (R + 1): '=%s&"^"&@%s' % (vv, var),                                                   # the live stamp
             'D%d' % (R + 2): '=IF(AND(%s,PALO.ETYPE(rngDB,"%s",@%s)="numeric"),1,0)' % (open_, d, var),   # writable: not Actual, base
             'D%d' % (R + 3): '=D%d&"~"' % R,
             'D%d' % (R + 4): '=IFERROR(FIND("~",D%d),0)' % (R + 3)}
    for i in range(n):   # the end of field i (FIND chain, as the Driver Tree parses its payload)
        cells['D%d' % (R + 5 + i)] = '=IFERROR(FIND("~",D%d,D%d+1),0)' % (R + 3, R + 4 + i)
    tk = R + 5 + n
    cells['D%d' % tk] = '=IFERROR(LEFT(D%d,D%d-1),"")' % (R + 3, R + 4)                                  # the payload's stamp
    for i in range(n):   # a whole number / 10000 (no decimal separator in the payload); an empty field is not written
        cells['D%d' % (tk + 1 + i)] = '=IFERROR(IF(D%d-D%d-1<1,"",VALUE(MID(D%d,D%d+1,D%d-D%d-1))/10000),"")' % (
            R + 5 + i, R + 4 + i, R + 3, R + 4 + i, R + 5 + i, R + 4 + i)   # an empty field is never VALUE("") (0 in some engines)
    g = tk + 1 + n
    cells['D%d' % g] = '=IF(AND(EXACT(D%d,D%d),D%d=1),1,0)' % (tk, R + 1, R + 2)                           # the guard
    for i, mm in enumerate(ms):
        cells['D%d' % (g + 1 + i)] = '=PALO.SETDATAIF(AND($D$%d=1,D%d<>""),D%d,FALSE(),rngDB,"%s",%s)' % (g, tk + 1 + i, tk + 1 + i, cu, coords(vv, mm))
    lab = {R: 'target (__set)', R + 1: 'live stamp', R + 2: 'writable', R + 3: 'payload', R + 4: 'end of stamp', tk: 'payload stamp', g: 'guard'}
    for i in range(n):
        lab[R + 5 + i] = 'end of field %d' % (i + 1); lab[tk + 1 + i] = ms[i]; lab[g + 1 + i] = 'write ' + ms[i]
    for r_, t_ in lab.items(): cells['C%d' % r_] = '="%s"' % t_.replace('"', '""')
    mcap = lambda mm: ('="%s"' % (p.get('labels') or {})[mm].replace('"', '""')) if mm in (p.get('labels') or {}) else C.caption(m, pl['mdim'], q_(mm))
    feed = [('SER_V', C.caption(m, pl['vdim'], vv)), ('EL', C.caption(m, d, '@' + var)), ('STAMP', '=$D$%d' % (R + 1)),
            ('WR', '=$D$%d' % (R + 2)), ('BASE', '=IF(PALO.ETYPE(rngDB,"%s",@%s)="numeric",1,0)' % (d, var))]
    if p.get('reference'): feed.insert(1, ('SER_R', C.caption(m, pl['vdim'], q_(p['reference']))))
    for mm in ms:
        pct = '%' in mm   # a rate by its name (Planned Discount %): shown and typed in % (stored as 0.0515)
        feed += [('M', mcap(mm)), ('m_k', '="%s"' % ('pct' if pct else 'num')), ('m_v', '=PALO.DATAC(rngDB,"%s",%s)' % (cu, coords(vv, mm)))]
        if p.get('reference'): feed.append(('m_r', '=PALO.DATAC(rngDB,"%s",%s)' % (cu, coords(q_(p['reference']), mm))))
    if 24 + len(feed) >= R: raise C.SpecError('the Planner feed reaches row %d - the write cells start at D%d' % (24 + len(feed), R))
    return feed, cells


# ------------------------------------------------------------------ 3.0.0 chart round 1 (opt-in): eight certified chart widgets
G1_HTML = {t: os.path.join(HERE, '..', 'assets', 'widgets', 'jx-%s-widget.html' % t) for t in
           ('bullet', 'gauge', 'combo', 'kpi_tiles', 'pareto', 'funnel', 'ibcs_variance', 'progress', 'dumbbell', 'ranked', 'donut', 'insight')}
G1_COMMON = {'type', 'title', 'q', 'height', 'cube'}
G1_KEYS = {'bullet': {'measure', 'target', 'by', 'bands', 'cost', 'labels'},
           'progress': {'measure', 'target', 'by', 'cost', 'labels'},
           'gauge': {'measure', 'target', 'thresholds', 'cost'},
           'combo': {'columns', 'line', 'x', 'labels'},
           'kpi_tiles': {'measures', 'cost', 'spark'},
           'pareto': {'measure', 'by', 'labels'},
           'funnel': {'measure', 'stages', 'labels'},
           'ibcs_variance': {'measure', 'by', 'cost', 'labels', 'unit'},
           # 3.0.0 Round I (opt-in): the dumbbell, the ranked list with base values, the donut + legend table, the insight panel
           'dumbbell': {'measure', 'by', 'cost', 'labels'}, 'ranked': {'measure', 'by', 'cost', 'labels'},
           'donut': {'measure', 'by', 'cost', 'labels'}, 'insight': {'measure', 'by', 'cost', 'labels'}}
G1_ROWS = {'bullet': ('by', 1, 8), 'progress': ('by', 1, 12), 'pareto': ('by', 2, 20), 'ibcs_variance': ('by', 1, 15), 'funnel': ('stages', 2, 8),
           'dumbbell': ('by', 2, 15), 'ranked': ('by', 2, 15), 'donut': ('by', 2, 6), 'insight': ('by', 2, 12)}
G1_MIN_W = {'bullet': 340, 'progress': 340, 'gauge': 300, 'kpi_tiles': 340, 'funnel': 340, 'ibcs_variance': 520,   # combo / pareto: per bar
            'dumbbell': 400, 'ranked': 400, 'donut': 300, 'insight': 300}
R4_TYPES = ('dumbbell', 'ranked', 'donut', 'insight')   # Round I: one feed (the version and the comparison per member + the headline)
G1_READS = 300   # the read budget of one widget feed (brief 5.2)
G1_NAME = {'bullet': 'Bullet', 'gauge': 'Gauge', 'combo': 'Combo', 'kpi_tiles': 'KPI Tiles', 'pareto': 'Pareto', 'funnel': 'Funnel',
           'ibcs_variance': 'IBCS Variance', 'progress': 'Progress', 'dumbbell': 'Dumbbell', 'ranked': 'Ranked list', 'donut': 'Donut',
           'insight': 'Insight panel'}


def g1_rows(m, p):
    """(dim, [elements]) of the rows / bars / stages a round-1 panel lists - (None, [None]) = one row, the selection."""
    k = G1_ROWS.get(p.get('type'), (None,))[0]
    r_ = p.get(k) if k else None
    if p.get('type') == 'combo' and isinstance(p.get('x'), dict): r_ = p['x']
    if isinstance(r_, dict) and isinstance(r_.get('elements'), list): return r_.get('dim'), list(r_['elements'])
    return None, [None]


def g1_measures(m, p):
    """[(measure, how it is read)] of a round-1 panel for the brief (wss_compile.panel_measures): what the value, target,
    stages and tiles show. A Pareto adds its members up (its cumulative %), so it is read as parts of a whole ("share")."""
    t = p.get('type'); out = []
    if t in G2_KEYS: return g2_measures(m, p)   # chart rounds 2 and 3
    d, els = g1_rows(m, p)
    tg = p.get('target') if isinstance(p.get('target'), dict) else {}
    if t in ('bullet', 'progress', 'gauge', 'pareto', 'funnel', 'ibcs_variance') + R4_TYPES:
        how = 'share' if t in ('pareto', 'donut') else 'period'
        if d == m.mdim: out += [(e, how) for e in els if isinstance(e, str)]
        elif isinstance(p.get('measure'), str): out.append((p['measure'], how))
        if isinstance(tg.get('measure'), str): out.append((tg['measure'], 'period'))
    elif t == 'combo':
        how = 'months' if p.get('x', 'months') == 'months' else 'period'
        out += [(p[k], how) for k in ('columns', 'line') if isinstance(p.get(k), str)]
    elif t == 'kpi_tiles':
        for mm in [x for x in p.get('measures') or [] if isinstance(x, str)]:
            out.append((mm, 'period'))
            if p.get('spark', True) is not False: out.append((mm, 'months'))
    return out


def g1_part_measures(x):
    """the measures and member axes of a round-1 panel, to find the cube that holds them (wss_compile.part_measures)."""
    t = x.get('type'); ms = []
    if t in G2_KEYS: return g2_part_measures(x)   # chart rounds 2 and 3
    for k in ('measure', 'columns', 'line'):
        if isinstance(x.get(k), str): ms.append(x[k])
    ms += [v for v in (x.get('measures') if isinstance(x.get('measures'), list) else []) if isinstance(v, str)] if t == 'kpi_tiles' else []
    tg = x.get('target') if isinstance(x.get('target'), dict) else {}
    if isinstance(tg.get('measure'), str): ms.append(tg['measure'])
    k = G1_ROWS.get(t, (None,))[0]
    r_ = x.get(k) if k else (x.get('x') if t == 'combo' else None)
    ok_ = isinstance(r_, dict) and isinstance(r_.get('dim'), str) and isinstance(r_.get('elements'), list) and all(isinstance(e, str) for e in r_['elements'])
    axes = [(r_['dim'], list(r_['elements']))] if ok_ else []   # anything else: g1_check says what is wrong
    return [v for v in ms if isinstance(v, str)], axes


def g1_min_w(p):
    t = p.get('type')
    if t == 'pareto': return max(340, 80 + 30 * len(g1_rows(None, p)[1]))
    if t == 'combo': return max(340, 80 + 30 * (len(p['x']['elements']) if isinstance(p.get('x'), dict) else 12))
    return G1_MIN_W[t]


def g1_tile_rows(n, w):
    cols = max(1, min(n, int((w + 8) // 158)))
    rows = -(-n // cols)
    return rows


def g1_min_h(p, w):
    t = p.get('type'); _d, els = g1_rows(None, p); n = len(els)
    if t == 'bullet': return 40 + 26 * n
    if t == 'progress': return 30 + 20 * n
    if t == 'ibcs_variance': return 30 + 16 * n
    if t in ('dumbbell', 'ranked'): return 24 + 22 * min(n, 4)   # more rows than fit = "+N more", never cut
    if t == 'donut': return 160
    if t == 'insight': return 120
    if t == 'funnel': return 40 + 28 * n
    if t == 'kpi_tiles': return 90 * g1_tile_rows(len(p.get('measures') or []), w)
    return 200


def g1_height(p):
    """the panel height: the spec's "height", else 330 for a chart with a legend row (combo, Pareto), else 300."""
    return int(p.get('height') or (330 if p.get('type') in ('combo', 'pareto') else 300))


def g1_reads(m, p):
    """the cube reads the feed will hold."""
    t = p.get('type'); _d, els = g1_rows(m, p); n = len(els)
    if t in ('bullet', 'progress'): return 2 * n
    if t == 'gauge': return 3
    if t == 'combo': return 2 * (12 if p.get('x', 'months') == 'months' else n)
    if t == 'kpi_tiles': return len(p.get('measures') or []) * (2 + (12 if p.get('spark', True) else 0))
    if t == 'ibcs_variance': return 2 * n
    if t in R4_TYPES: return 2 * n + 2
    return n


def _g1_text(v, n=40):
    return isinstance(v, str) and v.strip() and len(v) <= n and not v.strip().startswith(('=', '+', '@')) and not re.search(r'[\t\r\n]', v)


def _g1_ratios(v, lo, hi):
    """a list of lo..hi ascending numbers in (0, 2] (shares of the target), or None."""
    if not isinstance(v, list) or not lo <= len(v) <= hi: return None
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and 0 < x <= 2 for x in v): return None
    if any(b <= a for a, b in zip(v, v[1:])): return None
    return v


def g1_check(m, p, what, f_by_role, f_by_dim, card_w):
    """3.0.0 chart round 1 (opt-in - only when the user asks for the chart by its panel type): "bullet", "gauge", "combo",
    "kpi_tiles", "pareto", "funnel", "ibcs_variance", "progress" = the certified display-only widgets
    assets/widgets/jx-<type>-widget.html (references/panel-options.md). Every value is a bare read that follows the
    filters; the widget computes only display maths (sorting, cumulative %, conversion, % of target). A target, a
    threshold, a band and a stage order come from the spec - never assumed: missing = an ERROR that says to ask."""
    t = p['type']
    if t in G2_KEYS: return g2_check(m, p, what, f_by_role, f_by_dim, card_w)   # chart rounds 2 and 3
    nm = G1_NAME[t]
    bad = sorted(k for k in p if k not in G1_KEYS[t] | G1_COMMON and not k.startswith('_') and k != 'short_labels')
    if bad:
        m.err.append('%s: a "%s" panel takes %s - not %s' % (what, t, ', '.join('"%s"' % k for k in sorted(G1_KEYS[t])), ', '.join('"%s"' % k for k in bad))); return
    if 'version' not in f_by_role:
        m.err.append('%s: the %s widget reads the version the Version filter selects - the report needs a version filter' % (what, nm)); return
    # the rows / bars / stages
    rk = G1_ROWS.get(t)
    if t == 'funnel' and not isinstance(p.get('stages'), dict):
        m.err.append('%s: a "funnel" needs "stages": {"dim", "elements": [2 to 8 stages IN THEIR ORDER]} - the order is a business fact: '
                     'ASK THE USER for the stages and their order (it is never taken from the hierarchy or the values)' % what); return
    if t == 'funnel' and set(p['stages']) - {'dim', 'elements'}:
        m.err.append('%s: "stages" is {"dim", "elements": [...]} in the order the user gave - a "root" or a level has no stage order: ASK THE USER' % what); return
    if t in ('pareto', 'ibcs_variance') + R4_TYPES and not isinstance(p.get('by'), dict):
        m.err.append('%s: a "%s" panel needs "by": {"dim", "elements": [%d to %d members]}' % (what, t, rk[1], rk[2])); return
    d, els = None, [None]
    if rk and isinstance(p.get(rk[0]), dict):
        r_ = p[rk[0]]; k = rk[0]
        if set(r_) - {'dim', 'elements'} or not isinstance(r_.get('dim'), str) or not isinstance(r_.get('elements'), list) \
                or not all(isinstance(e, str) for e in r_['elements']):
            m.err.append('%s: "%s" is {"dim", "elements": [%d to %d members]}' % (what, k, rk[1], rk[2])); return
        d, els = r_['dim'], r_['elements']
        if len(els) > rk[2]:
            m.err.append('%s: %d %s - the %s widget shows at most %d: show a Top-N, or split the chart' % (what, len(els), 'stages' if t == 'funnel' else 'rows', nm, rk[2])); return
        if len(els) < rk[1]:
            m.err.append('%s: "%s" lists %d member(s) - the %s widget needs %d to %d' % (what, k, len(els), nm, rk[1], rk[2])); return
        if len(set(els)) != len(els): m.err.append('%s: a "%s" member is listed twice' % (what, k)); return
        if d in (m.tdim, m.vdim):
            m.err.append('%s: "%s" lists members of %s - the widget reads the selected period and version; list another dimension' % (what, k, d)); return
        if d == m.mdim and t == 'pareto':
            m.err.append('%s: a Pareto adds its bars up - list members of one dimension, not measures' % what); return
        if d in f_by_dim:
            m.err.append('%s: "%s" lists %s, which the filter %s also selects - drop that filter or list another dimension' % (what, k, d, f_by_dim[d]['var'])); return
        if d == m.mdim:
            if 'measure' in p: m.err.append('%s: "%s" lists measures - the rows are the measures, give no "measure"' % (what, k)); return
            for e in els: m.measure_ok(e, what)
            fm_ = {e: C.number_format(m, [e], 'period') for e in els}
            if len(set(fm_.values())) > 1:   # one unit and one scale per chart (a margin % next to sales in M draws as 0.0M)
                m.err.append('%s: the %s rows are measures of different kinds of number (%s) - one chart shows one unit and one scale: '
                             'split them, or show them as KPI tiles' % (what, nm, ', '.join('%s %s' % (e, fm_[e]) for e in els))); return
        else:
            for e in els: m.need(d, e, what)
    elif rk and rk[0] in p:
        m.err.append('%s: "%s" is {"dim", "elements": [%d to %d members]}' % (what, rk[0], rk[1], rk[2])); return
    # the measure(s)
    if t in ('bullet', 'progress', 'gauge', 'pareto', 'funnel', 'ibcs_variance') + R4_TYPES and d != m.mdim:
        if not isinstance(p.get('measure'), str) or not p['measure'].strip():
            m.err.append('%s: a "%s" panel needs "measure" (the measure it shows)' % (what, t)); return
        m.measure_ok(p['measure'], what)
        if t in ('pareto', 'donut') and C.number_format(m, [p['measure']], 'period') == '0.0%':
            m.err.append('%s: a %s adds its %s up - "%s" is a %% / rate, which never adds up; show the amounts it is made of'
                         % (what, nm, 'bars (its cumulative %)' if t == 'pareto' else 'parts (the whole)', p['measure'])); return
    if t == 'combo':
        for k in ('columns', 'line'):
            if not isinstance(p.get(k), str) or not p[k].strip():
                m.err.append('%s: a "combo" needs "columns" (the measure drawn as columns, left axis) and "line" (the measure drawn as a line, '
                             'right axis)' % what); return
            m.measure_ok(p[k], what)
        if p['columns'] == p['line']: m.err.append('%s: "columns" and "line" name the same measure' % what); return
        x = p.get('x', 'months')
        if x == 'months':
            if 'time' not in f_by_role or not (m.pat and m.pat.get('month')):
                m.err.append('%s: "x": "months" needs a time filter and a time dimension with months - give "x": {"dim", "elements"}' % what); return
        elif isinstance(x, dict):
            if set(x) - {'dim', 'elements'} or not isinstance(x.get('dim'), str) or not isinstance(x.get('elements'), list) \
                    or not 2 <= len(x['elements']) <= 15 or not all(isinstance(e, str) for e in x['elements']):
                m.err.append('%s: combo "x" is "months" or {"dim", "elements": [2 to 15 members]} (more: show a Top-N, or split the chart)' % what); return
            if x['dim'] in (m.tdim, m.vdim, m.mdim):
                m.err.append('%s: combo "x" lists members of another dimension than time, version or measure ("months" for the months)' % what); return
            if x['dim'] in f_by_dim:
                m.err.append('%s: combo "x" lists %s, which the filter %s also selects - drop that filter or list another dimension' % (what, x['dim'], f_by_dim[x['dim']]['var'])); return
            if len(set(x['elements'])) != len(x['elements']): m.err.append('%s: a combo "x" member is listed twice' % what); return
            for e in x['elements']: m.need(x['dim'], e, what)
            d, els = x['dim'], x['elements']
        else:
            m.err.append('%s: combo "x" is "months" or {"dim", "elements"}' % what); return
    if t == 'kpi_tiles':
        ms = p.get('measures')
        if not isinstance(ms, list) or not 2 <= len(ms) <= 6 or not all(isinstance(x, str) and x.strip() for x in ms):
            m.err.append('%s: a "kpi_tiles" panel needs "measures": [2 to 6 measures] (one tile each; more: a second panel)' % what); return
        if len(set(ms)) != len(ms): m.err.append('%s: a measure is named twice (%s)' % (what, ', '.join(ms))); return
        for x in ms: m.measure_ok(x, what)
        cs = p.get('cost', [])
        if not isinstance(cs, list) or any(x not in ms for x in cs):
            m.err.append('%s: "cost" lists the tiles\' measures where lower is better ([...] of "measures")' % what); return
        if 'spark' in p and not isinstance(p['spark'], bool): m.err.append('%s: "spark" is true or false' % what); return
        if p.get('spark', True) and ('time' not in f_by_role or not (m.pat and m.pat.get('month'))):
            m.err.append('%s: the sparkline shows the 12 months of the selected year - %s has no months (or the report no time filter): '
                         'give "spark": false' % (what, m.tdim)); return
    # the target (never assumed)
    if t in ('bullet', 'progress', 'gauge'):
        tg = p.get('target')
        if tg is None:
            m.err.append('%s: a "%s" panel needs "target": {"version": <a target version>} or {"measure": <a target measure>} - the target '
                         'is a business fact: ASK THE USER which target the value is measured against (it is never assumed)' % (what, t)); return
        if not isinstance(tg, dict) or len(tg) != 1 or not isinstance(next(iter(tg.values()), None), str) or next(iter(tg)) not in ('version', 'measure'):
            m.err.append('%s: "target" is {"version": "Budget"} (the same measure of a target version) or {"measure": "Sales Target"} '
                         '(a target measure of the same version)' % what); return
        if 'version' in tg:
            if not m.need(m.vdim, tg['version'], what + ' target'): return
            if C.ACTUAL_RX.match(tg['version']) or C.T.reads_prior_year(tg['version'], m.prof, m.vdim, None):
                m.err.append('%s: the target "%s" is Actual or a forecast - a target is a plan version (Budget, Target) read at the same period; '
                             'Actual and forecasts are comparisons (the comparison filter reads them from the year before). ASK THE USER '
                             'which target applies' % (what, tg['version'])); return
        else:
            if d == m.mdim: m.err.append('%s: the rows are measures - their target is a version ("target": {"version": ...})' % what); return
            if tg['measure'] == p.get('measure'): m.err.append('%s: the target measure is the measure itself' % what); return
            m.measure_ok(tg['measure'], what + ' target')
    if t == 'bullet' and 'bands' in p and _g1_ratios(p['bands'], 1, 3) is None:
        m.err.append('%s: "bands" lists 1 to 3 ascending shares of the target (0 < x <= 2: [0.8, 1.0] = 80 %% and 100 %% of the target) - '
                     'only the bands the user gave' % what); return
    if t == 'gauge':
        if 'thresholds' not in p:
            m.err.append('%s: a "gauge" needs "thresholds": [1 or 2 ascending shares of the target] (below the first red, above the last green, '
                         'e.g. [0.9, 1.0]) - thresholds are a business fact: ASK THE USER (they are never assumed)' % what); return
        if _g1_ratios(p['thresholds'], 1, 2) is None:
            m.err.append('%s: "thresholds" lists 1 or 2 ascending shares of the target (0 < x <= 2, e.g. [0.9, 1.0])' % what); return
    if t == 'gauge' and 'cost' in p and not isinstance(p['cost'], bool):
        m.err.append('%s: "cost" is true or false (true: lower is better)' % what); return
    if t in ('bullet', 'progress') and 'cost' in p and not isinstance(p['cost'], bool) and not (
            isinstance(p['cost'], list) and d is not None and all(x in els for x in p['cost'])):
        m.err.append('%s: "cost" is true / false (every row) or a list of the rows where lower is better' % what); return
    if t in R4_TYPES:   # Round I: a bool cost; the comparison - the donut shows its change only when there is one
        if t in ('dumbbell', 'insight') and 'comparison' not in f_by_role:   # the ranked list and the donut show the change only when there is one
            m.err.append('%s: the %s compares the version with the comparison version - it needs a comparison filter' % (what, nm)); return
        if 'cost' in p and not isinstance(p['cost'], bool): m.err.append('%s: "cost" is true or false (true: lower is better)' % what); return
        if d == m.mdim and t in ('donut', 'insight'):
            m.err.append('%s: a %s splits one measure over members - list members of one dimension, not measures' % (what, nm)); return
    if t == 'ibcs_variance':
        if 'comparison' not in f_by_role:
            m.err.append('%s: the IBCS variance chart compares the version with the comparison version - it needs a comparison filter' % what); return
        cs = p.get('cost', False)
        if not isinstance(cs, bool) and not (isinstance(cs, list) and all(x in els for x in cs)):
            m.err.append('%s: "cost" is true / false (every row) or a list of the rows where lower is better' % what); return
    # labels (the spec's own short texts for listed members)
    lb = p.get('labels')
    if lb is not None:
        if d is None or not isinstance(lb, dict) or not all(isinstance(k, str) and _g1_text(v) for k, v in lb.items()):
            m.err.append('%s: "labels" is {member: "short text"} for the members the panel lists (plain text, one line, at most 40 characters)' % what); return
        own = [k for k in lb if k not in els]
        if own: m.err.append('%s: "labels" names %s, which the panel does not list' % (what, ', '.join(own[:4]))); return
    # size and reads
    mw = g1_min_w(p)
    if card_w < mw:
        fits = ['%s (%d px row)' % (lay_, W_) for W_ in C.L.STD_WIDTHS for lay_, ws_ in C.L.std_layouts(W_).items()
                if any(c_ - 16 >= mw for c_ in ws_)]
        m.err.append('%s: the %s widget needs a card of at least %d px%s, this one gives %d - put it in a layout that gives it: %s'
                     % (what, nm, mw, ' for %d bars' % len(els) if t in ('combo', 'pareto') and len(els) > 1 else
                        ' for 12 months' if t == 'combo' else '', card_w, ', '.join(fits) or 'none - show fewer members')); return
    if 'height' in p:
        mh = g1_min_h(p, card_w)
        if isinstance(p['height'], bool) or not isinstance(p['height'], int) or not max(120, mh) <= p['height'] <= 900:
            m.err.append('%s: "height" is a whole number of px, %d-900 for this %s widget' % (what, max(120, mh), nm)); return
    n_ = g1_reads(m, p)
    if n_ > G1_READS:
        m.err.append('%s: the %s feed would hold %d reads - at most %d: show a Top-N, or split the chart' % (what, nm, n_, G1_READS))


def g1_feed(m, p, VER_TAG, CMP_T, CMP_TAG):
    """(feed, key cells) of a round-1 chart widget: [(tag, formula)] from row 25 and {row: formula} for column C (the
    month keys a months axis / sparkline reads - outside the feed range). Labels are captions (Name attribute, the
    user's language) with the year tag; every value a bare read that follows the filters; a target version read at the
    version's own period, the comparison per the year rule (Actual and forecasts from the year before)."""
    t = p['type']
    if t in G2_KEYS: return g2_feed(m, p, VER_TAG, CMP_T, CMP_TAG)   # chart rounds 2 and 3
    q_ = lambda x: '"%s"' % x.replace('"', '""')
    vv = '@' + m.f_by_role['version']['var']
    cv_ = '@' + m.f_by_role['comparison']['var'] if 'comparison' in m.f_by_role else None
    def rd(ov): return '=' + C.read(m, ov)
    def rc(ov): return '=' + C.read(m, dict(ov, **dict({m.vdim: cv_}, **({m.tdim: CMP_T} if CMP_T else {}))))
    def unit(ms, per='period'):
        if p.get('unit') in ('', 'K', 'M'): return p['unit']   # opt-in: the unit a filtered slice needs (one cost centre in K under M totals)
        f_ = C.number_format(m, ms, per)
        return '%' if f_ == '0.0%' else 'M' if 'M"' in f_ else 'K' if 'K"' in f_ else ''
    lb = p.get('labels') or {}
    d, els = g1_rows(m, p)
    def lab(e): return '="%s"' % lb[e].replace('"', '""') if e in lb else C.caption(m, d, q_(e))
    def ov(e, mm):   # the coordinates of one row: its member (or its measure) and the measure
        if e is None: return {m.mdim: q_(mm)}
        if d == m.mdim: return {m.mdim: q_(e)}
        return {d: q_(e), m.mdim: q_(mm)}
    feed = [('SER_V', C.caption(m, m.vdim, vv) + VER_TAG)]
    if cv_ and t in ('gauge', 'kpi_tiles', 'ibcs_variance') + R4_TYPES: feed.append(('SER_C', C.caption(m, m.vdim, cv_) + CMP_TAG))
    keys = {}
    mm = p.get('measure')
    rows_ms = [e for e in els if e] if d == m.mdim else [mm]
    if t in ('bullet', 'progress', 'gauge'):
        tg = p['target']
        feed.append(('L_T', C.caption(m, m.vdim, q_(tg['version'])) + VER_TAG if 'version' in tg else C.caption(m, m.mdim, q_(tg['measure']))))
        feed += [('UNIT', '="%s"' % unit(rows_ms)), ('COST', '=%d' % (1 if p.get('cost') is True else 0))]
        def tgt(e):
            o_ = ov(e, mm)
            if 'version' in tg: o_[m.vdim] = q_(tg['version'])
            else: o_[m.mdim] = q_(tg['measure'])
            return rd(o_)
        if t == 'gauge':
            feed += [('L', C.caption(m, m.mdim, q_(mm))), ('THRESH', '="%s;"' % ';'.join('%g' % x for x in p['thresholds'])),
                     ('V', rd(ov(None, mm))), ('T', tgt(None))]
            if cv_: feed.append(('C', rc(ov(None, mm))))
            return feed, keys
        if t == 'bullet':
            feed += [('COL_V', C.scen_color_f(m, vv, '#20355F')), ('BANDS', '="%s"' % ''.join('%g;' % x for x in p.get('bands') or []))]
        cs = p.get('cost')
        for e in els:
            feed += [('EL', lab(e) if e else C.caption(m, m.mdim, q_(mm))), ('e_v', rd(ov(e, mm))), ('e_t', tgt(e))]
            if isinstance(cs, list): feed.append(('k_cost', '=%d' % (1 if e in cs else 0)))
        return feed, keys
    if t == 'combo':
        x = p.get('x', 'months')
        per = 'months' if x == 'months' else 'period'
        feed += [('L_A', C.caption(m, m.mdim, q_(p['columns']))), ('L_B', C.caption(m, m.mdim, q_(p['line']))),
                 ('UNIT_A', '="%s"' % unit([p['columns']], per)), ('UNIT_B', '="%s"' % unit([p['line']], per)),
                 ('COL_V', C.scen_color_f(m, vv, '#20355F')), ('XKIND', '="%s"' % ('months' if x == 'months' else 'members'))]
        if x == 'months':
            for k_ in C.month_keys(m, 'version'):
                r_ = 25 + len(feed); kref = '$C%d' % r_; keys[r_] = '=' + k_
                feed += [('X', C.caption(m, m.tdim, kref)), ('x_a', rd({m.tdim: kref, m.mdim: q_(p['columns'])})),
                         ('x_b', rd({m.tdim: kref, m.mdim: q_(p['line'])}))]
        else:
            for e in els:
                feed += [('X', lab(e)), ('x_a', rd({d: q_(e), m.mdim: q_(p['columns'])})), ('x_b', rd({d: q_(e), m.mdim: q_(p['line'])}))]
        return feed, keys
    if t == 'kpi_tiles':
        spark = p.get('spark', True)
        if spark:
            for i, k_ in enumerate(C.month_keys(m, 'version')): keys[25 + i] = '=' + k_
        for x in p['measures']:
            feed += [('K', C.caption(m, m.mdim, q_(x))), ('k_u', '="%s"' % unit([x])), ('k_cost', '=%d' % (1 if x in (p.get('cost') or []) else 0)),
                     ('k_v', rd({m.mdim: q_(x)}))]
            if cv_: feed.append(('k_c', rc({m.mdim: q_(x)})))
            if spark: feed += [('s', rd({m.tdim: '$C$%d' % (25 + i), m.mdim: q_(x)})) for i in range(12)]
        return feed, keys
    if t in R4_TYPES:   # Round I: the scenario colours, the headline at the selection, the version and comparison per member
        feed += [('UNIT', '="%s"' % unit(rows_ms)), ('COST', '=%d' % (1 if p.get('cost') is True else 0)), ('COL_V', C.scen_color_f(m, vv, '#20355F'))]
        if cv_: feed.append(('COL_C', C.scen_color_f(m, cv_, '#9CA3AF')))
        if t in ('donut', 'insight'):   # the headline: the measure at the selection (the donut's centre label, the insight's value)
            feed += [('H', C.caption(m, m.mdim, q_(mm))), ('h_v', rd(ov(None, mm)))] + ([('h_c', rc(ov(None, mm)))] if cv_ and t == 'insight' else [])
        for e in els:
            feed += [('EL', lab(e)), ('e_v', rd(ov(e, mm)))]
            if cv_: feed.append(('e_c', rc(ov(e, mm))))
        return feed, keys
    # pareto, funnel, ibcs_variance: one value per member (+ the comparison's for IBCS)
    if t in ('pareto', 'funnel'): feed.append(('L', C.caption(m, m.mdim, q_(mm)) if d != m.mdim else '=""'))
    feed.append(('UNIT', '="%s"' % unit(rows_ms)))
    if t == 'ibcs_variance':
        cs = p.get('cost', False)
        feed.append(('COST', '=%d' % (1 if cs is True else 0)))
        for e in els:
            feed += [('EL', lab(e)), ('e_v', rd(ov(e, mm))), ('e_c', rc(ov(e, mm)))]
            if isinstance(cs, list): feed.append(('k_cost', '=%d' % (1 if e in cs else 0)))
        return feed, keys
    feed.append(('COL_V', C.scen_color_f(m, vv, '#20355F')))
    for e in els: feed += [('EL', lab(e)), ('e_v', rd(ov(e, mm)))]
    return feed, keys


def g1_draw(self, R, cv, n, p, x, y, w, h, kind):
    """3.0.0 chart round 1, for wss_render.py (self = its drawing object, R = its module): a simplified drawing of a
    certified chart widget from its feed (as its parseParams reads it): the rows / bars / tiles / half-ring with their
    labels and values - the exact geometry lives in the browser.
    Checks: values not read (no --values) = not drawn; every value 0 = chart empty; a label longer than the two lines
    its column gives = text cut (the widget would shorten it - give "labels")."""
    rng = R.L.parse_range(p.get('dsrc') or '')
    if not rng: return
    fs = rng[0] or n.get('sheet'); _, c1, r1, c2, r2 = rng
    s_, its, cur = {}, [], None
    for rr in range(r1, r2 + 1):
        t = str(self.rep.cell_value(fs, c1, rr) or '').strip()
        if not t: continue
        v = (self.rep.values.get('cells') or {}).get('%s!%s%d' % (fs, R.L.colname(c1 + 1), rr))
        v = v[0] if isinstance(v, list) else v
        if v is None: v = self.rep.cell_value(fs, c1 + 1, rr)
        nv = v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        if t in ('EL', 'X', 'K', 'N', 'MON', 'D', 'S'): cur = {'n': str(v if v is not None else ''), 'sp': []}; its.append(cur)
        elif t in ('s', 'm', 'c', 'r', 'v'):
            if cur is None: cur = {'n': '', 'sp': []}; its.append(cur)
            cur['sp'].append(nv)
        elif t[:1].islower() and t not in ('k_u', 'k_cost', 'n_k', 'a_u', 'sc') and cur is not None: cur[t] = nv
        elif t in ('e_v', 'e_t', 'e_c', 'x_a', 'x_b', 'k_v', 'k_c', 'k_u', 'k_cost') and cur is not None: cur[t] = nv if t != 'k_u' else str(v or '')
        else: s_[t] = v if t not in ('V', 'T', 'C') else nv
    cv.box(x, y, w, h, fill=(255, 255, 255))
    # 3.0.0 Round I: drawn as their nearest round-1 form (rows of members and their change / values) - the browser has the rest
    kind = {'dumbbell': 'ibcs_variance', 'ranked': 'ibcs_variance', 'insight': 'ibcs_variance', 'donut': 'funnel'}.get(kind, kind)
    nums = [it.get(k) for it in its for k in ('e_v', 'e_t', 'e_c', 'x_a', 'x_b', 'k_v', 'k_c')] + [s_.get(k) for k in ('V', 'T', 'C')]
    if kind in G2_KEYS: nums = [v_ for it in its for k, v_ in it.items() if k not in ('n', 'sp')] + [z for it in its for z in it['sp']]
    nums = [v for v in nums if isinstance(v, (int, float))]
    name = n.get('name')
    if not nums:
        cv.text(x + w / 2, y + h / 2, 'values not read - drawn in Jedox', 12, False, R.MUTED, anchor='mm')
        self.flag('not drawn', 'widget %s: its values are not read in this drawing (no --values) - check it in Jedox' % name, warn=True); return
    if all(v == 0 for v in nums):
        self.flag('chart empty', 'widget %s draws no value in the default selection' % name, (x, y, w, h)); return
    NAVY_, PINK_, GREY_, POS_, NEG_ = (32, 53, 95), (237, 25, 121), (156, 163, 175), (22, 163, 74), (220, 38, 38)
    if self.rep.theme:   # a themed report: the series colour the feed gives (COL_V, as the widget's colOf()); its own good /
        NAVY_ = _feed_rgb(self.rep, fs, c1, r1, r2, 'COL_V', R.rgb(self.rep.theme.get('actual'), NAVY_))   # bad colours stay
    self._g_series = NAVY_
    def f(v, u=None):
        u = str(s_.get('UNIT') or '') if u is None else u
        if v is None: return ''
        if u == '%': return '%.1f %%' % (v * 100)
        if u == 'M' or (not u and abs(v) >= 1e6): return '%.1fM' % (v / 1e6)
        if u == 'K' or (not u and abs(v) >= 1e4): return '%.1fK' % (v / 1e3)
        return R.fmt_short(v)
    X0, W0, Y0, H0 = x + 8, w - 16, y + 4, h - 8
    if kind in ('bullet', 'progress', 'funnel', 'ibcs_variance'):
        vk = 'e_v'; rows = its[:15]
        top = 24; rh = min(40, (H0 - top) / max(1, len(rows))); px = 12; nl = 2 if rh >= 30 else 1
        lo_, hi_ = (0.28, 0.38) if kind == 'ibcs_variance' else (0.32 if kind == 'progress' else 0.3, 0.42)
        lw = min(max([R.text_w(r_['n'], px) for r_ in rows] + [0]) + 12, int(W0 * lo_))
        for _k in range(80):   # as the widget's labw(): grown until every label fits its lines, up to hi_
            if lw >= W0 * hi_ or all(R.text_w(r_['n'], px) <= (lw - 10) * nl for r_ in rows): break
            lw += 6
        lw = min(lw, int(W0 * hi_))
        vals = [r_.get(vk) or 0 for r_ in rows]
        if kind == 'ibcs_variance': vals = [(r_.get('e_v') or 0) - (r_.get('e_c') or 0) for r_ in rows]
        mx = max([abs(v) for v in vals] + [abs(r_.get('e_t') or 0) for r_ in rows] + [1e-9])
        x0, x1 = X0 + lw, X0 + W0 - 90
        for i, r_ in enumerate(rows):
            cy = Y0 + top + i * rh + rh / 2
            if R.certain(r_['n']) and R.text_w(r_['n'], px) > (lw - 10) * nl + R.TOL:
                self.flag('text cut', 'widget %s: the label "%s" needs %d px, its column gives %d per line - give "labels"'
                          % (name, r_['n'], R.text_w(r_['n'], px), lw - 10), (x, y, w, h))
            cv.text(X0, cy, r_['n'], px, False, R.INK, anchor='lm', clip=(X0, cy - rh / 2, lw - 8, rh))
            v = vals[i]
            if kind == 'ibcs_variance':
                mid = (x0 + x1) / 2; bl = abs(v) / mx * (x1 - x0) / 2 * 0.8
                good = v < 0 if str(s_.get('COST')) in ('1', '1.0') else v > 0
                cv.box(mid if v >= 0 else mid - bl, cy - 6, bl, 12, fill=POS_ if good else NEG_ if v else GREY_)
                cv.text(X0 + W0, cy, ('+' if v > 0 else '') + f(v), px, False, R.INK, anchor='rm')
            elif kind == 'funnel':
                bw = max(2, max(0, v) / mx * (x1 - x0)); mid = (x0 + x1) / 2
                cv.box(mid - bw / 2, cy - rh * 0.33, bw, rh * 0.66, fill=NAVY_)
                cv.text(X0 + W0, cy, f(v), px, True, R.INK, anchor='rm')
            else:
                t_ = r_.get('e_t')
                cv.box(x0, cy - 6, x1 - x0, 12, fill=(245, 245, 248))
                q = (v / t_) if t_ else None
                fill_ = (x1 - x0) * (min(1, max(0, q)) if kind == 'progress' and q is not None else max(0, v) / mx)
                cv.box(x0, cy - 3 if kind == 'bullet' else cy - 6, fill_, 6 if kind == 'bullet' else 12, fill=POS_ if kind == 'progress' and q and q >= 1 else NAVY_)
                if kind == 'bullet' and t_: cv.box(x0 + (x1 - x0) * t_ / mx - 1, cy - 8, 3, 16, fill=R.INK)
                cv.text(X0 + W0, cy, '%.1f %%' % (q * 100) if q is not None else 'no target', px, True, R.INK if q is not None else R.MUTED, anchor='rm')
    elif kind in ('combo', 'pareto'):
        vk = 'x_a' if kind == 'combo' else 'e_v'
        es = its[:24] if kind == 'combo' else sorted(its[:20], key=lambda e: -(e.get('e_v') or 0))
        vals = [e.get(vk) or 0 for e in es]
        hi, lo = max([0] + vals), min([0] + vals)
        ch = H0 - 50; g = (W0 - 70) / max(1, len(es)); bx0 = X0 + 50
        Y = lambda v: Y0 + 24 + ch - (v - lo) / ((hi - lo) or 1) * ch
        for i, e in enumerate(es):
            v = vals[i]; cv.box(bx0 + g * (i + 0.2), min(Y(v), Y(0)), g * 0.6, abs(Y(v) - Y(0)), fill=NAVY_)
            cv.text(bx0 + g * (i + 0.5), Y0 + 26 + ch, e['n'], 12, False, R.MUTED, clip=(bx0 + g * i, Y0 + 24 + ch, g, 16), anchor='ma')
        if kind == 'combo':
            bs = [e.get('x_b') for e in es]; bv = [b for b in bs if isinstance(b, (int, float))]
            if bv:
                bh_, bl_ = max(bv + [0]), min(bv + [0])
                pts = [(bx0 + g * (i + 0.5), Y0 + 24 + ch - ((b - bl_) / ((bh_ - bl_) or 1)) * ch) for i, b in enumerate(bs) if isinstance(b, (int, float))]
                if len(pts) > 1: cv.d.line(pts, fill=PINK_, width=2)
        elif lo >= 0 and sum(vals) > 0:
            run, pts = 0, []
            for i, v in enumerate(vals): run += v; pts.append((bx0 + g * (i + 0.5), Y0 + 24 + ch - run / sum(vals) * ch))
            if len(pts) > 1: cv.d.line(pts, fill=PINK_, width=2)
        cv.text(X0, Y0 + 8, str(s_.get('L_A') or s_.get('L') or ''), 12, False, R.MUTED, anchor='lm')
    elif kind == 'gauge':
        v, t_ = s_.get('V') or 0, s_.get('T') or 0
        r = max(30, min(W0 / 2 - 16, H0 - 96)); cx, cy = X0 + W0 / 2, Y0 + 20 + r
        mx = max(t_ * 1.25, v * 1.08, 1e-9)
        cv.d.arc([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=(229, 231, 235), width=int(max(10, r * 0.2)))
        a = R.math.pi * (1 - max(0, min(1, v / mx)))
        cv.d.line([cx, cy, cx + (r - 8) * R.math.cos(a), cy - (r - 8) * R.math.sin(a)], fill=R.INK, width=3)
        cv.text(cx, cy + 38, f(v), 24 if R.text_w(f(v), 24, True) <= W0 - 8 else 18, True, R.INK, anchor='mm')
        cv.text(cx, cy + 58, ('%.1f %% of %s' % (v / t_ * 100, s_.get('L_T') or '')) if t_ else 'no target', 12, True, POS_ if t_ and v >= t_ else NEG_ if t_ else R.MUTED, anchor='mm')
    elif kind in G2_KEYS:   # chart rounds 2 and 3
        g2_draw_rows(self, R, cv, its, x, y, w, h, name)
    elif kind == 'kpi_tiles':
        ts = its[:6]; nn = max(1, len(ts)); cols = max(1, min(nn, int((W0 + 8) // 158))); rows_ = -(-nn // cols); cols = -(-nn // rows_)
        tw_, th = (W0 - 8 * (cols - 1)) / cols, (H0 - 8 * (rows_ - 1)) / rows_
        for i, t in enumerate(ts):
            tx, ty = X0 + (i % cols) * (tw_ + 8), Y0 + (i // cols) * (th + 8)
            cv.box(tx, ty, tw_, th, fill=(255, 255, 255), outline=(236, 236, 236), radius=8)
            cv.text(tx + 10, ty + 14, t['n'].upper(), 12, False, R.MUTED, anchor='lm', clip=(tx, ty, tw_ - 8, th))
            cv.text(tx + 10, ty + 38, f(t.get('k_v'), t.get('k_u', '')), 20, True, R.INK, anchor='lm')
            sp = [z for z in t['sp'] if isinstance(z, (int, float))]
            if len(sp) > 1 and th > 90:
                lo_, hi_ = min(sp), max(sp); sh = min(40, th - 80)
                cv.d.line([(tx + 10 + j * (tw_ - 20) / (len(sp) - 1), ty + th - 10 - ((z - lo_) / ((hi_ - lo_) or 1)) * sh) for j, z in enumerate(sp)], fill=NAVY_, width=2)


def g2_draw_rows(self, R, cv, its, x, y, w, h, name):
    """chart rounds 2 and 3 in look.png: each item's first value as a bar with its label (the real geometry lives in the
    browser) - enough to see the widget's data; "not drawn" and "chart empty" are judged by g1_draw before it."""
    vals = []
    for it in its[:18]:
        v = next((v_ for k, v_ in it.items() if k not in ('n', 'sp') and isinstance(v_, (int, float))), None)
        if v is None and it['sp']: v = sum(z for z in it['sp'] if isinstance(z, (int, float)))
        vals.append((it['n'], v or 0))
    if not vals: return
    mx = max([abs(v) for _n, v in vals] + [1e-9]); rh = min(24, (h - 30) / max(1, len(vals))); lw = min(w * 0.3, 160)
    for i, (n_, v) in enumerate(vals):
        cy = y + 22 + i * rh + rh / 2
        cv.text(x + 8, cy, n_, 12, False, R.INK, anchor='lm', clip=(x + 8, cy - rh / 2, lw - 8, rh))
        cv.box(x + lw, cy - rh * 0.3, max(1, (w - lw - 70) * abs(v) / mx), rh * 0.6,
               fill=(getattr(self, '_g_series', None) or (32, 53, 95)) if v >= 0 else (220, 38, 38))


def _feed_rgb(rep, fs, c1, r1, r2, tag, default):
    """the colour a widget feed row gives (tag | "#RRGGBB" - a formula read offline or a value), else default."""
    L_ = __import__('wss_layout')
    for rr in range(r1, r2 + 1):
        if str(rep.cell_value(fs, c1, rr) or '').strip() != tag: continue
        key = '%s!%s%d' % (fs, L_.colname(c1 + 1), rr)
        v = (rep.values.get('texts') or {}).get(key)
        if v is None: v = rep.cell_value(fs, c1 + 1, rr)
        v = str(v or '').strip()
        if re.fullmatch(r'#[0-9A-Fa-f]{6}', v): return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
    return default


# ------------------------------------------------------------------ 3.0.0 chart rounds 2 and 3 (opt-in): 15 more certified chart widgets
G2_KEYS = {'scatter': {'x', 'y', 'size', 'by', 'labels'},
           'quadrant': {'x', 'y', 'size', 'by', 'labels', 'thresholds', 'quadrants'},
           'treemap': {'measure', 'by'}, 'sunburst': {'measure', 'by'}, 'orgchart': {'measure', 'by', 'open'},
           'distribution': {'measure', 'by'}, 'butterfly': {'measure', 'left', 'right', 'by', 'labels'},
           'slope': {'measure', 'by', 'between', 'cost', 'labels'}, 'small_multiples': {'measure', 'by', 'comparison'},
           'control_chart': {'measure'}, 'calendar_heatmap': {'measure'}, 'scurve': {'measure', 'plan', 'cost'},
           'range_band': {'measure', 'low', 'high'}, 'capacity': {'demand', 'capacity', 'x', 'labels'},
           'radar': {'measure', 'measures', 'axes', 'series'}}
G2_MIN_W = {'scatter': 340, 'quadrant': 400, 'treemap': 340, 'sunburst': 300, 'orgchart': 400, 'distribution': 340, 'butterfly': 400,
            'slope': 340, 'small_multiples': 340, 'control_chart': 440, 'calendar_heatmap': 542, 'scurve': 440, 'range_band': 440,
            'capacity': 340, 'radar': 300}
G2_NAME = {'scatter': 'Scatter', 'quadrant': 'Quadrant', 'treemap': 'Treemap', 'sunburst': 'Sunburst', 'orgchart': 'Org Chart',
           'distribution': 'Distribution', 'butterfly': 'Butterfly', 'slope': 'Slope', 'small_multiples': 'Small Multiples',
           'control_chart': 'Control Chart', 'calendar_heatmap': 'Calendar Heatmap', 'scurve': 'S-Curve', 'range_band': 'Range Band',
           'capacity': 'Capacity', 'radar': 'Radar'}
G2_NODES = 60    # treemap / sunburst / org chart members
G2_BASE = 200    # distribution: base members (a strict read limit)
for _t in G2_KEYS: G1_HTML[_t] = os.path.join(HERE, '..', 'assets', 'widgets', 'jx-%s-widget.html' % _t)
G1_NAME.update(G2_NAME)
TREE_TYPES = ('treemap', 'sunburst', 'orgchart', 'distribution')
MONTH_TYPES = ('small_multiples', 'control_chart', 'calendar_heatmap', 'scurve', 'range_band')


def _kids(m, d, e):
    return list((((m.prof.get('hierarchy') or {}).get(d) or {}).get(e) or {}).get('children') or [])


def g2_tree(m, p):
    """[(element, parent row, depth)] of a tree panel (treemap / sunburst / org chart), or the base members (distribution)
    - from the model profile's hierarchy, bounded; None when "by" is not a {"dim", "root"}."""
    by = p.get('by') if isinstance(p.get('by'), dict) else {}
    d, r = by.get('dim'), by.get('root')
    if not isinstance(d, str) or not isinstance(r, str): return None
    t = p.get('type')
    if t == 'distribution':
        out, todo, seen = [], [r], set()
        while todo and len(seen) < 5000:
            e = todo.pop(0)
            if e in seen: continue
            seen.add(e); k = _kids(m, d, e)
            if k: todo += k
            elif e != r: out.append((e, -1, 1))
        return out
    depth = by.get('levels', 1 if t == 'treemap' else 2) if t in ('treemap', 'sunburst') else 5   # the org chart: 6 rows
    out = [(r, -1, 0)]
    i = 0
    while i < len(out) and len(out) <= 400:
        e, _p, dp = out[i]
        if dp < depth:
            for c in _kids(m, d, e): out.append((c, i, dp + 1))
        i += 1
    return out


def g2_members(p):
    """(dim, [members]) a round-2/3 panel lists (for labels, part_measures)."""
    t = p.get('type')
    r_ = p.get('axes') if t == 'radar' else p.get('x') if t == 'capacity' else p.get('by')
    if isinstance(r_, dict) and isinstance(r_.get('dim'), str) and isinstance(r_.get('elements'), list) and all(isinstance(e, str) for e in r_['elements']):
        return r_['dim'], list(r_['elements'])
    return None, []


def g2_measures(m, p):
    """[(measure, how it is read)] for the brief: the tree charts add their members up ("share"), an S-curve adds the
    months up ("total"), the month charts read each month ("months"), the rest the selected period."""
    t = p.get('type'); ms = []
    def add(x, how):
        if isinstance(x, str): ms.append((x, how))
        elif isinstance(x, dict) and isinstance(x.get('measure'), str): ms.append((x['measure'], how))
    if t in ('scatter', 'quadrant'):
        for k in ('x', 'y', 'size'): add(p.get(k), 'period')
    elif t in ('treemap', 'sunburst', 'orgchart'): add(p.get('measure'), 'share'); add(p.get('measure'), 'period')
    elif t in ('distribution', 'slope'): add(p.get('measure'), 'period')
    elif t == 'butterfly':
        for k in ('measure', 'left', 'right'): add(p.get(k), 'period')
    elif t in ('small_multiples', 'control_chart', 'calendar_heatmap'): add(p.get('measure'), 'months')
    elif t == 'scurve': add(p.get('measure'), 'total')
    elif t == 'range_band':
        add(p.get('measure'), 'months'); add(p.get('low'), 'months'); add(p.get('high'), 'months')
    elif t == 'capacity':
        how = 'months' if p.get('x', 'months') == 'months' else 'period'
        add(p.get('demand'), how); add(p.get('capacity'), how)
    elif t == 'radar':
        for x in (p.get('measures') if isinstance(p.get('measures'), list) else []): add(x, 'period')
        add(p.get('measure'), 'period')
    return ms


def g2_part_measures(x):
    ms = [mm for mm, _h in g2_measures(type('M', (), {'mdim': None})(), x)]
    d, els = g2_members(x)
    by = x.get('by') if isinstance(x.get('by'), dict) else {}
    if x.get('type') in TREE_TYPES and isinstance(by.get('dim'), str) and isinstance(by.get('root'), str): d, els = by['dim'], [by['root']]
    return ms, ([(d, els)] if d else [])


def _plan_version(m, v, what, role):
    """a named version read at the version's own period: a plan (Budget, Target), never Actual / a forecast."""
    if not isinstance(v, str) or not m.need(m.vdim, v, what): return False
    if C.ACTUAL_RX.match(v) or C.T.reads_prior_year(v, m.prof, m.vdim, None):
        m.err.append('%s: %s "%s" is Actual or a forecast - Actual and forecasts are comparisons (the comparison filter reads them from '
                     'the year before); name a plan version, or ASK THE USER' % (what, role, v)); return False
    return True


def g2_check(m, p, what, f_by_role, f_by_dim, card_w):
    """3.0.0 chart rounds 2 and 3 (opt-in - only when the user asks for the chart by its panel type). Keys, limits and
    refusals: references/panel-options.md, *Chart widgets, rounds 2 and 3*. A threshold, a plan, a band's two edges and a
    radar's series come from the spec - never assumed."""
    t = p['type']; nm = G2_NAME[t]
    bad = sorted(k for k in p if k not in G2_KEYS[t] | G1_COMMON and not k.startswith('_') and k != 'short_labels')
    if bad:
        m.err.append('%s: a "%s" panel takes %s - not %s' % (what, t, ', '.join('"%s"' % k for k in sorted(G2_KEYS[t])), ', '.join('"%s"' % k for k in bad))); return
    if 'version' not in f_by_role:
        m.err.append('%s: the %s widget reads the version the Version filter selects - the report needs a version filter' % (what, nm)); return
    if t == 'calendar_heatmap':   # certified widget, but the plugin's time model reads no day level: never built yet
        m.err.append('%s: a calendar heatmap needs a time dimension with DAYS - %s has %s and this plugin reads no day level yet; '
                     'show the months as a heatmap instead ("type": "heatmap", "x": "months")' % (what, m.tdim, C.T.describe(m.pat) if m.pat else 'no known naming')); return
    months_ok = 'time' in f_by_role and bool(m.pat and m.pat.get('month'))
    def meas(k, req=True):
        v = p.get(k)
        if v is None and not req: return True
        if not isinstance(v, str) or not v.strip():
            m.err.append('%s: a "%s" panel needs "%s" (a measure of %s)' % (what, t, k, m.mdim)); return False
        m.measure_ok(v, what); return True
    def members(k, lo, hi, allow_m=False):
        r_ = p.get(k)
        if not isinstance(r_, dict) or set(r_) - {'dim', 'elements'} or not isinstance(r_.get('dim'), str) or not isinstance(r_.get('elements'), list) \
                or not all(isinstance(e, str) for e in r_['elements']):
            m.err.append('%s: "%s" is {"dim", "elements": [%d to %d members]}' % (what, k, lo, hi)); return None
        d, els = r_['dim'], r_['elements']
        if len(els) > hi: m.err.append('%s: %d members - the %s widget shows at most %d: show a Top-N, or split the chart' % (what, len(els), nm, hi)); return None
        if len(els) < lo: m.err.append('%s: "%s" lists %d member(s) - the %s widget needs %d to %d' % (what, k, len(els), nm, lo, hi)); return None
        if len(set(els)) != len(els): m.err.append('%s: a "%s" member is listed twice' % (what, k)); return None
        if d in (m.tdim, m.vdim) or (d == m.mdim and not allow_m):
            m.err.append('%s: "%s" lists members of %s - list members of another dimension' % (what, k, d)); return None
        if d in f_by_dim:
            m.err.append('%s: "%s" lists %s, which the filter %s also selects - drop that filter or list another dimension' % (what, k, d, f_by_dim[d]['var'])); return None
        for e in els: (m.measure_ok(e, what) if d == m.mdim else m.need(d, e, what))
        return d, els
    n_ = 0   # members shown, for the width and read checks
    if t in ('scatter', 'quadrant'):
        if not (meas('x') and meas('y') and meas('size', False)): return
        if p['x'] == p['y']: m.err.append('%s: "x" and "y" name the same measure' % what); return
        r_ = members('by', 2, 40)
        if not r_: return
        n_ = len(r_[1])
        if t == 'quadrant':
            th = p.get('thresholds')
            if th is None:
                m.err.append('%s: a "quadrant" needs "thresholds": {"x": <a number> | "mean", "y": <a number> | "mean"} - where the lines '
                             'split the chart is a business fact: ASK THE USER (they are never assumed)' % what); return
            if not isinstance(th, dict) or set(th) != {'x', 'y'} or not all(v == 'mean' or (isinstance(v, (int, float)) and not isinstance(v, bool)) for v in th.values()):
                m.err.append('%s: "thresholds" is {"x": <a number in %s\'s own unit> | "mean", "y": ... | "mean"}' % (what, p['x'])); return
            q = p.get('quadrants')
            if q is not None and (not isinstance(q, list) or len(q) != 4 or not all(_g1_text(x, 30) for x in q)):
                m.err.append('%s: "quadrants" lists 4 short labels (top left, top right, bottom left, bottom right; at most 30 characters)' % what); return
    elif t in TREE_TYPES:
        if not meas('measure'): return
        by = p.get('by')
        lv_ok = {'treemap': (1, 2), 'sunburst': (2, 3)}.get(t)
        keys_ = {'dim', 'root'} | ({'levels'} if lv_ok else set())
        if not isinstance(by, dict) or set(by) - keys_ or not isinstance(by.get('dim'), str) or not isinstance(by.get('root'), str):
            m.err.append('%s: "by" is {"dim", "root"%s} - the consolidation whose %s the chart shows' % (
                what, ', "levels": %d or %d' % lv_ok if lv_ok else '', 'base members' if t == 'distribution' else 'hierarchy')); return
        d, r = by['dim'], by['root']
        if lv_ok and by.get('levels', 1 if t == 'treemap' else 2) not in lv_ok:
            m.err.append('%s: "levels" is %d or %d' % (what, lv_ok[0], lv_ok[1])); return
        if d in (m.tdim, m.vdim, m.mdim):
            m.err.append('%s: "by" is a dimension other than time, version or measure' % what); return
        if d in f_by_dim:
            m.err.append('%s: "by" is %s, which the filter %s also selects - drop that filter or show another dimension' % (what, d, f_by_dim[d]['var'])); return
        if not m.need(d, r, what): return
        h = (m.prof.get('hierarchy') or {}).get(d) or {}
        if not _kids(m, d, r):
            m.err.append('%s: "%s" has no children in the model profile\'s hierarchy of %s - name a consolidation (the profile reads the '
                         'hierarchy; rebuild it if the dimension changed)' % (what, r, d)); return
        nodes = g2_tree(m, p)
        if t == 'distribution':
            if len(nodes) > G2_BASE:
                m.err.append('%s: "%s" has %d base members - the distribution reads at most %d (a strict read limit): name a lower '
                             'consolidation' % (what, r, len(nodes), G2_BASE)); return
            if len(nodes) < 5: m.err.append('%s: "%s" has %d base members - a distribution needs at least 5' % (what, r, len(nodes))); return
            n_ = len(nodes)
        else:
            if len(nodes) > G2_NODES:
                m.err.append('%s: "%s" opens on %d members - the %s widget shows at most %d: name a lower root%s' % (
                    what, r, len(nodes), nm, G2_NODES, ' or fewer "levels"' if lv_ok else '')); return
            if t in ('treemap', 'sunburst'):
                lv_ = by.get('levels', 1 if t == 'treemap' else 2)
                if isinstance(lv_, bool): m.err.append('%s: "levels" is a number' % what); return
                neg = [e for e, _p, dp in nodes if dp < lv_ and any(w != 1 for w in ((h.get(e) or {}).get('weights') or {}).values())]
                if t == 'treemap' and lv_ == 2 and len(_kids(m, d, r)) > 20:
                    m.err.append('%s: "%s" has %d children - a 2-level treemap colours at most 20 groups: name a lower root or "levels": 1'
                                 % (what, r, len(_kids(m, d, r)))); return
                if neg:
                    m.err.append('%s: %s adds a child with a weight other than +1 - its parts are no plain whole, a %s cannot show them '
                                 '(a bridge or a table can)' % (what, neg[0], nm)); return
            n_ = len(nodes)
            if t == 'orgchart' and 'open' in p and (isinstance(p['open'], bool) or p['open'] not in (2, 3)):
                m.err.append('%s: "open" is 2 or 3 (the levels the chart opens on)' % what); return
            if t == 'orgchart':
                wide = max([len(_kids(m, d, e)) for e, _p, _d in nodes] + [1])
                if wide * 76 > card_w:
                    m.err.append('%s: a member of %s has %d children - one level of this %d px card holds %d boxes: name a lower root or a '
                                 'wider layout' % (what, d, wide, card_w, card_w // 76)); return
    elif t == 'butterfly':
        r_ = members('by', 1, 15)
        if not r_: return
        n_ = len(r_[1])
        if 'left' in p or 'right' in p:
            if 'measure' in p:
                m.err.append('%s: give "left" and "right" (two measures) or "measure" (the version against the comparison) - not both' % what); return
            if not (meas('left') and meas('right')): return
            if p['left'] == p['right']: m.err.append('%s: "left" and "right" name the same measure' % what); return
            if C.number_format(m, [p['left']], 'period') != C.number_format(m, [p['right']], 'period'):
                m.err.append('%s: "%s" and "%s" are different kinds of number - one scale for both sides needs one unit' % (what, p['left'], p['right'])); return
        else:
            if not meas('measure'): return
            if 'comparison' not in f_by_role:
                m.err.append('%s: with one "measure" the butterfly sets the version against the comparison - it needs a comparison filter, '
                             'or give "left" and "right"' % what); return
    elif t == 'slope':
        if not meas('measure'): return
        r_ = members('by', 1, 15)
        if not r_: return
        n_ = len(r_[1])
        bt = p.get('between', 'comparison')
        if bt == 'comparison':
            if 'comparison' not in f_by_role:
                m.err.append('%s: "between": "comparison" needs a comparison filter - or give "between": {"periods": [two periods]}' % what); return
        elif isinstance(bt, dict) and set(bt) == {'periods'} and isinstance(bt['periods'], list) and len(bt['periods']) == 2 \
                and all(isinstance(x, str) for x in bt['periods']) and bt['periods'][0] != bt['periods'][1]:
            for x in bt['periods']:
                if not m.need(m.tdim, x, what): return
        else:
            m.err.append('%s: "between" is "comparison" (the version against the comparison) or {"periods": [two periods of %s]}' % (what, m.tdim)); return
        if 'cost' in p and not isinstance(p['cost'], bool): m.err.append('%s: "cost" is true or false' % what); return
    elif t == 'small_multiples':
        if not meas('measure'): return
        r_ = members('by', 2, 12)
        if not r_: return
        n_ = len(r_[1])
        if 'comparison' in p and not isinstance(p['comparison'], bool): m.err.append('%s: "comparison" is true or false' % what); return
        if p.get('comparison') and 'comparison' not in f_by_role: m.err.append('%s: "comparison": true needs a comparison filter' % what); return
    elif t in ('control_chart', 'scurve', 'range_band'):
        if not meas('measure'): return
        if t == 'scurve':
            pl = p.get('plan')
            if pl is None:
                m.err.append('%s: an S-curve needs "plan": {"version": <the plan version>} - which plan the year runs against is a business '
                             'fact: ASK THE USER' % what); return
            if not isinstance(pl, dict) or set(pl) != {'version'}: m.err.append('%s: "plan" is {"version": "Budget"}' % what); return
            if not _plan_version(m, pl['version'], what, 'the plan'): return
            if 'cost' in p and not isinstance(p['cost'], bool): m.err.append('%s: "cost" is true or false' % what); return
        if t == 'range_band':
            if 'low' not in p or 'high' not in p:
                m.err.append('%s: a range band needs "low" and "high": {"version": V} or {"measure": M} each - the band\'s edges are named '
                             'versions or measures (never a made-up +/- %%): ASK THE USER which' % what); return
            ks = []
            for k in ('low', 'high'):
                v = p[k]
                if not isinstance(v, dict) or len(v) != 1 or next(iter(v)) not in ('version', 'measure') or not isinstance(next(iter(v.values())), str):
                    m.err.append('%s: "%s" is {"version": "Forecast low"} or {"measure": "Sales low"}' % (what, k)); return
                ks.append(next(iter(v)))
                if 'version' in v:
                    if not m.need(m.vdim, v['version'], what): return
                    if C.ACTUAL_RX.match(v['version']):
                        m.err.append('%s: "%s" is Actual - a band edge is a plan or forecast version read at the same period (Actual is the line, '
                                     'the version filter)' % (what, k)); return
                else: m.measure_ok(v['measure'], what)
            if ks[0] != ks[1]: m.err.append('%s: "low" and "high" are both versions or both measures' % what); return
            if p['low'] == p['high']: m.err.append('%s: "low" and "high" name the same %s' % (what, ks[0])); return
    elif t == 'capacity':
        if not (meas('demand') and meas('capacity')): return
        if p['demand'] == p['capacity']: m.err.append('%s: "demand" and "capacity" name the same measure' % what); return
        if C.number_format(m, [p['demand']], 'period') != C.number_format(m, [p['capacity']], 'period'):
            m.err.append('%s: "%s" and "%s" are different kinds of number - demand and capacity need one unit' % (what, p['demand'], p['capacity'])); return
        x = p.get('x', 'months')
        if x == 'months': n_ = 12
        else:
            if not isinstance(x, dict): m.err.append('%s: capacity "x" is "months" or {"dim", "elements"}' % what); return
            r_ = members('x', 2, 15)
            if not r_: return
            n_ = len(r_[1])
    elif t == 'radar':
        ax = p.get('axes'); ms = p.get('measures')
        if isinstance(ms, list):
            if 'axes' in p or 'measure' in p: m.err.append('%s: give "measures" (the axes are measures) or "measure" + "axes" - not both' % what); return
            if not 3 <= len(ms) <= 8 or not all(isinstance(x, str) for x in ms) or len(set(ms)) != len(ms):
                m.err.append('%s: "measures" lists 3 to 8 different measures (one axis each)' % what); return
            for x in ms: m.measure_ok(x, what)
            n_ = len(ms)
        else:
            if not meas('measure'): return
            r_ = members('axes', 3, 8)
            if not r_: return
            n_ = len(r_[1])
        se = p.get('series')
        if se is None:
            m.err.append('%s: a radar needs "series": [2 or 3 of "version", "comparison" or a plan version] - which series it compares is '
                         'the user\'s choice: ASK THE USER' % what); return
        if not isinstance(se, list) or not 2 <= len(se) <= 3 or not all(isinstance(x, str) for x in se) or len(set(se)) != len(se):
            m.err.append('%s: "series" lists 2 or 3 different series: "version", "comparison" or a plan version' % what); return
        for x in se:
            if x == 'comparison' and 'comparison' not in f_by_role: m.err.append('%s: "series" "comparison" needs a comparison filter' % what); return
            if x not in ('version', 'comparison') and not _plan_version(m, x, what, 'the series'): return
    if t in MONTH_TYPES + ('capacity',) and (t != 'capacity' or p.get('x', 'months') == 'months') and not months_ok:
        m.err.append('%s: the %s widget shows the months of the selected year - it needs a time filter and a time dimension with months' % (what, nm)); return
    lb = p.get('labels')
    if lb is not None:
        d, els = g2_members(p)
        if not d or not isinstance(lb, dict) or not all(isinstance(k, str) and _g1_text(v) for k, v in lb.items()):
            m.err.append('%s: "labels" is {member: "short text"} for the members the panel lists (plain text, one line, at most 40 characters)' % what); return
        own = [k for k in lb if k not in els]
        if own: m.err.append('%s: "labels" names %s, which the panel does not list' % (what, ', '.join(own[:4]))); return
    mw = G2_MIN_W[t] if t != 'capacity' else max(340, 80 + 30 * n_)
    if card_w < mw:
        fits = ['%s (%d px row)' % (lay_, W_) for W_ in C.L.STD_WIDTHS for lay_, ws_ in C.L.std_layouts(W_).items() if any(c_ - 16 >= mw for c_ in ws_)]
        m.err.append('%s: the %s widget needs a card of at least %d px, this one gives %d - put it in a layout that gives it: %s'
                     % (what, nm, mw, card_w, ', '.join(fits) or 'none - show fewer members')); return
    if 'height' in p and (isinstance(p['height'], bool) or not isinstance(p['height'], int) or not 200 <= p['height'] <= 900):
        m.err.append('%s: "height" is a whole number of px, 200-900 for this %s widget' % (what, nm)); return
    h_ = p.get('height') or 300
    if t == 'small_multiples':
        cols_ = max(1, min(n_, int((card_w + 8) // 148))); rows_ = -(-n_ // cols_); need_ = 26 + rows_ * 68
        if h_ < need_:
            m.err.append('%s: %d mini charts in this %d px card are %d rows - they need a "height" of at least %d (give it), or fewer members'
                         % (what, n_, card_w, rows_, need_)); return
    if t == 'slope' and h_ < 48 + 13 * n_:
        m.err.append('%s: %d rows need a "height" of at least %d (13 px per label)' % (what, n_, 48 + 13 * n_)); return
    reads = {'scatter': 3 * n_, 'quadrant': 3 * n_, 'butterfly': 2 * n_, 'slope': 2 * n_, 'radar': n_ * len(p.get('series') or []),
             'small_multiples': n_ * (24 if p.get('comparison') else 12), 'control_chart': 12, 'scurve': 24,
             'range_band': 36, 'capacity': 2 * n_}.get(t, n_)
    if reads > G1_READS:
        m.err.append('%s: the %s feed would hold %d reads - at most %d: show fewer members, or split the chart' % (what, nm, reads, G1_READS))


def g2_feed(m, p, VER_TAG, CMP_T, CMP_TAG):
    """(feed, key cells) of a round-2/3 chart widget - as g1_feed: captions with the year tag, bare reads that follow the
    filters, the comparison by the year rule, a named plan version at the version's own period, month keys in column C."""
    t = p['type']
    q_ = lambda x: '"%s"' % x.replace('"', '""')
    vv = '@' + m.f_by_role['version']['var']
    cv_ = '@' + m.f_by_role['comparison']['var'] if 'comparison' in m.f_by_role else None
    def rd(ov): return '=' + C.read(m, ov)
    def rc(ov): return '=' + C.read(m, dict(ov, **dict({m.vdim: cv_}, **({m.tdim: CMP_T} if CMP_T and m.tdim not in ov else {}))))
    def unit(ms, per='period'):
        f_ = C.number_format(m, ms, per)
        return '%' if f_ == '0.0%' else 'M' if 'M"' in f_ else 'K' if 'K"' in f_ else ''
    def mc(x): return C.caption(m, m.mdim, q_(x))
    lb = p.get('labels') or {}
    d, els = g2_members(p)
    def lab(e, dim=None): return '="%s"' % lb[e].replace('"', '""') if e in lb else C.caption(m, dim or d, q_(e))
    SER_V = C.caption(m, m.vdim, vv) + VER_TAG
    SER_C = C.caption(m, m.vdim, cv_) + CMP_TAG if cv_ else None
    COL_V = C.scen_color_f(m, vv, '#20355F')
    feed, keys = [], {}
    def months(cols):   # MON rows: the caption, then one read per (tag, overrides) - the month key in column C
        for k_ in C.month_keys(m, 'version'):
            r_ = 25 + len(feed); kref = '$C%d' % r_; keys[r_] = '=' + k_
            feed.append(('MON', C.caption(m, m.tdim, kref)))
            for tg, ov, cmp_ in cols:
                feed.append((tg, rc(dict(ov, **{m.tdim: C.cmp_key(m, kref) if CMP_T else kref})) if cmp_ else rd(dict(ov, **{m.tdim: kref}))))
    if t in ('scatter', 'quadrant'):
        feed += [('SER_V', SER_V), ('L_X', mc(p['x'])), ('L_Y', mc(p['y']))] + ([('L_S', mc(p['size']))] if p.get('size') else [])
        feed += [('UNIT_X', '="%s"' % unit([p['x']])), ('UNIT_Y', '="%s"' % unit([p['y']]))] + ([('UNIT_S', '="%s"' % unit([p['size']]))] if p.get('size') else [])
        feed.append(('COL_V', COL_V))
        if t == 'quadrant':
            th = p['thresholds']
            feed += [('TX', '="%s;"' % ('mean' if th['x'] == 'mean' else '%r' % th['x'])), ('TY', '="%s;"' % ('mean' if th['y'] == 'mean' else '%r' % th['y']))]
            if p.get('quadrants'):
                feed += [(tg, '="%s"' % x.replace('"', '""')) for tg, x in zip(('Q_TL', 'Q_TR', 'Q_BL', 'Q_BR'), p['quadrants'])]
            else:   # "High <y>, low <x>" ... from the captions
                cx_, cy_ = mc(p['x'])[1:], mc(p['y'])[1:]
                feed += [(tg, '="%s "&%s&", %s "&%s' % (a, cy_, b, cx_)) for tg, a, b in (('Q_TL', 'High', 'low'), ('Q_TR', 'High', 'high'),
                                                                                       ('Q_BL', 'Low', 'low'), ('Q_BR', 'Low', 'high'))]
        for e in els:
            feed += [('EL', lab(e)), ('p_x', rd({d: q_(e), m.mdim: q_(p['x'])})), ('p_y', rd({d: q_(e), m.mdim: q_(p['y'])}))]
            if p.get('size'): feed.append(('p_s', rd({d: q_(e), m.mdim: q_(p['size'])})))
        return feed, keys
    if t in TREE_TYPES:
        dd = p['by']['dim']; mm = p['measure']; nodes = g2_tree(m, p)
        feed += [('SER_V', SER_V), ('L', mc(mm)), ('UNIT', '="%s"' % unit([mm]))]
        if t == 'distribution':
            feed.append(('COL_V', COL_V))
            feed += [('v', rd({dd: q_(e), m.mdim: q_(mm)})) for e, _p, _d in nodes]
            return feed, keys
        if t == 'treemap':
            lv = p['by'].get('levels', 1)
            kids = [e for e, pp, dp in nodes if dp == 1]
            for c in kids:
                gk = [e for e, pp, dp in nodes if dp == 2 and nodes[pp][0] == c] if lv == 2 else []
                if lv == 2: feed.append(('G', C.caption(m, dd, q_(c))))
                for e in (gk or [c]): feed += [('EL', C.caption(m, dd, q_(e))), ('e_v', rd({dd: q_(e), m.mdim: q_(mm)}))]
            return feed, keys
        if t == 'orgchart': feed.append(('OPEN', '="%d;"' % p.get('open', 2)))
        for e, pp, dp in nodes:
            feed += [('N', C.caption(m, dd, q_(e))), ('n_k', '="%d;%d;"' % (pp, dp)), ('n_v', rd({dd: q_(e), m.mdim: q_(mm)}))]
        return feed, keys
    if t == 'butterfly':
        if p.get('left'):
            feed += [('L_L', mc(p['left'])), ('L_R', mc(p['right'])), ('UNIT', '="%s"' % unit([p['left'], p['right']])),
                     ('COL_L', '="#20355F"'), ('COL_R', '="#9CA3AF"')]
            for e in els: feed += [('EL', lab(e)), ('b_l', rd({d: q_(e), m.mdim: q_(p['left'])})), ('b_r', rd({d: q_(e), m.mdim: q_(p['right'])}))]
        else:
            mm = p['measure']
            feed += [('L_L', SER_V), ('L_R', SER_C), ('UNIT', '="%s"' % unit([mm])), ('COL_L', COL_V), ('COL_R', C.scen_color_f(m, cv_, '#9CA3AF'))]
            for e in els: feed += [('EL', lab(e)), ('b_l', rd({d: q_(e), m.mdim: q_(mm)})), ('b_r', rc({d: q_(e), m.mdim: q_(mm)}))]
        return feed, keys
    if t == 'slope':
        mm = p['measure']; bt = p.get('between', 'comparison')
        if bt == 'comparison':
            feed += [('L_A', SER_C), ('L_B', SER_V)]
            pairs = [(lambda e: rc({d: q_(e), m.mdim: q_(mm)})), (lambda e: rd({d: q_(e), m.mdim: q_(mm)}))]
        else:
            a, b = bt['periods']
            feed += [('L_A', C.caption(m, m.tdim, q_(a))), ('L_B', C.caption(m, m.tdim, q_(b)))]
            pairs = [(lambda e: rd({d: q_(e), m.mdim: q_(mm), m.tdim: q_(a)})), (lambda e: rd({d: q_(e), m.mdim: q_(mm), m.tdim: q_(b)}))]
        feed += [('UNIT', '="%s"' % unit([mm])), ('COST', '=%d' % (1 if p.get('cost') else 0))]
        for e in els: feed += [('EL', lab(e)), ('s_a', pairs[0](e)), ('s_b', pairs[1](e))]
        return feed, keys
    if t == 'small_multiples':
        mm = p['measure']
        feed += [('SER_V', SER_V)] + ([('SER_C', SER_C)] if p.get('comparison') else []) + [('UNIT', '="%s"' % unit([mm], 'months')), ('COL_V', COL_V)]
        for i, k_ in enumerate(C.month_keys(m, 'version')): keys[25 + i] = '=' + k_
        for e in els:
            feed.append(('EL', lab(e)))
            feed += [('m', rd({d: q_(e), m.mdim: q_(mm), m.tdim: '$C$%d' % (25 + i)})) for i in range(12)]
            if p.get('comparison'):
                feed += [('c', rc({d: q_(e), m.mdim: q_(mm), m.tdim: C.cmp_key(m, '$C$%d' % (25 + i)) if CMP_T else '$C$%d' % (25 + i)})) for i in range(12)]
        return feed, keys
    mm = p.get('measure')
    if t == 'control_chart':
        feed += [('SER_V', SER_V), ('L', mc(mm)), ('UNIT', '="%s"' % unit([mm], 'months')), ('COL_V', COL_V)]
        months([('m_v', {m.mdim: q_(mm)}, False)])
        return feed, keys
    if t == 'scurve':
        pv = p['plan']['version']
        feed += [('SER_A', SER_V), ('SER_P', C.caption(m, m.vdim, q_(pv)) + VER_TAG), ('L', mc(mm)), ('UNIT', '="%s"' % unit([mm])),
                 ('COST', '=%d' % (1 if p.get('cost') else 0)), ('COL_V', COL_V)]
        months([('a_a', {m.mdim: q_(mm)}, False), ('a_p', {m.mdim: q_(mm), m.vdim: q_(pv)}, False)])
        return feed, keys
    if t == 'range_band':
        lo, hi = p['low'], p['high']
        def ed(x): return ({m.mdim: q_(mm), m.vdim: q_(x['version'])}, C.caption(m, m.vdim, q_(x['version'])) + VER_TAG) if 'version' in x else \
            ({m.mdim: q_(x['measure'])}, mc(x['measure']))
        (olo, llo), (ohi, lhi) = ed(lo), ed(hi)
        feed += [('SER_V', SER_V), ('L_LO', llo), ('L_HI', lhi), ('L', mc(mm)), ('UNIT', '="%s"' % unit([mm], 'months')), ('COL_V', COL_V)]
        months([('r_v', {m.mdim: q_(mm)}, False), ('r_lo', olo, False), ('r_hi', ohi, False)])
        return feed, keys
    if t == 'capacity':
        x = p.get('x', 'months')
        feed += [('L_D', mc(p['demand'])), ('L_C', mc(p['capacity'])), ('SER_V', SER_V),
                 ('UNIT', '="%s"' % unit([p['demand'], p['capacity']], 'months' if x == 'months' else 'period')), ('COL_V', COL_V),
                 ('XKIND', '="%s"' % ('months' if x == 'months' else 'members'))]
        if x == 'months':
            for k_ in C.month_keys(m, 'version'):
                r_ = 25 + len(feed); kref = '$C%d' % r_; keys[r_] = '=' + k_
                feed += [('X', C.caption(m, m.tdim, kref)), ('x_d', rd({m.tdim: kref, m.mdim: q_(p['demand'])})), ('x_c', rd({m.tdim: kref, m.mdim: q_(p['capacity'])}))]
        else:
            for e in els: feed += [('X', lab(e)), ('x_d', rd({d: q_(e), m.mdim: q_(p['demand'])})), ('x_c', rd({d: q_(e), m.mdim: q_(p['capacity'])}))]
        return feed, keys
    if t == 'radar':
        if isinstance(p.get('measures'), list): axes = [(mc(x), {m.mdim: q_(x)}, unit([x])) for x in p['measures']]
        else: axes = [(lab(e), {d: q_(e), m.mdim: q_(mm)}, unit([mm])) for e in els]
        feed.append(('UNIT', '=""'))
        for cap_, _ov, u_ in axes: feed += [('A', cap_), ('a_u', '="%s"' % u_)]
        for s in p['series']:
            if s == 'version': feed += [('S', SER_V), ('sc', COL_V)] + [('r', rd(ov)) for _c, ov, _u in axes]
            elif s == 'comparison': feed += [('S', SER_C), ('sc', C.scen_color_f(m, cv_, '#9CA3AF'))] + [('r', rc(ov)) for _c, ov, _u in axes]
            else: feed += [('S', C.caption(m, m.vdim, q_(s)) + VER_TAG), ('sc', '=""')] + [('r', rd(dict(ov, **{m.vdim: q_(s)}))) for _c, ov, _u in axes]
        return feed, keys
    raise C.SpecError('%s: no feed (the spec check refuses it)' % t)


# ------------------------------------------------------------------ 3.0.0 (2026-12-01): chart choice - moved to wss_chart_choice.py
from wss_chart_choice import CATALOGUE, NATIVE_CHARTS, CHART_ALIAS, BUILD_STYLES  # noqa: E402,F401  (kept for older callers)


def chart_panel_types():
    import wss_chart_choice as CC
    return CC.chart_panel_types(C.G1_TYPES)


def chart_choice_check(m, spec, b, qs):
    import wss_chart_choice as CC
    return CC.check(m, spec, b, qs, C.G1_TYPES)


# ------------------------------------------------------------------ Round D (D1, opt-in): action buttons in a panel header
# Field note (2026-12): buttons sat only in the header banner. A panel may carry up to three buttons in its own header, right
# of its title (ui-spec: action buttons in the header of the panel they act on). Only the click actions Jedox-saved files
# hold: "path" = open a report (hyperlink _self, as the banner's navigation buttons; Dashboard_Head_of_Sales), "set" =
# set a variable the report reads (setval with the value as its source - the form of StylesheetSK's buttons, recalc on as
# OPEX_Forecast's "copy to FC3+9"), "close" = close the report (wbcls, OPEX_Planning "Close"). No macro is written.
BTN_KEYS = {'text', 'path', 'set', 'close', 'macro'}   # Round J: "macro" (wss_screen.py)
BTN_MAX, BTN_TEXT_MAX = 3, 28
BTN_STYLE = {   # bgColor normal / hover / press, font colour, border - from the skeletons' saved buttons and ui-spec §Buttons
    'nav': ({'normal': '#ED1979', 'hover': '#B2135B', 'press': '#770D3D'}, '#FFFFFF', None),   # pink = navigation (banner nav)
    'act': ({'normal': '#20355F', 'hover': '#20355F', 'press': '#20355F'}, '#FFFFFF', None),   # navy filled (OPEX_Planning)
    'sec': ({'normal': '#FFFFFF', 'hover': '#FFFFFF', 'press': '#FFFFFF'}, '#20355F', '#20355F')}   # white, 1 px navy border
SIDES = ('borderTop', 'borderRight', 'borderBottom', 'borderLeft')   # a canvas element draws its border from these (KPI cards: "1px solid #ECECEC")


def buttons_check(m, p, what, spec, f_by_role, f_by_dim, card_w=None):
    """Round D (D1, opt-in - only when the user asks for a button in a panel): "buttons": [{"text", one of "path" |
    "set" | "close"}] on any panel with a title, at most 3. "path": "//Models/..." opens that report; "set": {"var",
    "value"} sets a filter's or the views' @variable (the value an element of its dimension, or one of the views);
    "close": true closes the report. Refused: unknown keys, no or two actions, a text over 28 characters, a variable the
    report does not read, a value its filter does not hold."""
    bs = p.get('buttons')
    if not isinstance(bs, list) or not bs:
        m.err.append('%s: "buttons" is a list of 1 to %d buttons, each {"text", "path" | "set" | "close"}' % (what, BTN_MAX)); return
    if len(bs) > BTN_MAX: m.err.append('%s: %d buttons - at most %d fit a panel header' % (what, len(bs), BTN_MAX))
    if not str(p.get('title') or '').strip(): m.err.append('%s: buttons sit in the panel header beside its title - give the panel a "title"' % what)
    vars_ = {}   # var (lower) -> (its spelling, dimension, the values it may take or None, the filter)
    for role, f in (f_by_role or {}).items():
        if f and f.get('var'): vars_[f['var'].lower()] = (f['var'], m.tdim if role == 'time' else m.vdim, None, f)
    for d, f in (f_by_dim or {}).items():
        if f and f.get('var'): vars_[f['var'].lower()] = (f['var'], d, None, f)
    vw = spec.get('views') if isinstance(spec.get('views'), dict) else None
    if vw and vw.get('var'): vars_[str(vw['var']).lower()] = (vw['var'], None, [str(x) for x in vw.get('list') or []], None)
    seen = set()
    for i, b in enumerate(bs):
        w_ = '%s button %d' % (what, i + 1)
        if not isinstance(b, dict): m.err.append('%s: a button is {"text", "path" | "set" | "close"}' % w_); continue
        bad = sorted(set(b) - BTN_KEYS)
        if bad: m.err.append('%s: unknown key(s) %s - a button takes %s' % (w_, ', '.join('"%s"' % k for k in bad), ', '.join('"%s"' % k for k in sorted(BTN_KEYS))))
        t = b.get('text')
        if not isinstance(t, str) or not t.strip(): m.err.append('%s: needs "text" - what it does, in a few words' % w_)
        elif len(t) > BTN_TEXT_MAX: m.err.append('%s: "%s" is too long for a panel button (at most %d characters)' % (w_, t, BTN_TEXT_MAX))
        elif t.strip().lower() in seen: m.err.append('%s: two buttons of the panel say "%s"' % (w_, t))
        else: seen.add(t.strip().lower())
        acts = [k for k in ('path', 'set', 'close', 'macro') if k in b]
        if len(acts) != 1:
            m.err.append('%s: exactly one action - "path" (open a report), "set" (set a filter or view) or "close"' % w_); continue
        if acts[0] == 'path' and not (isinstance(b['path'], str) and b['path'].startswith('//') and len(b['path']) > 2):
            m.err.append('%s: "path" is a report path in the Designer tree, "//Models/..."' % w_)
        if acts[0] == 'close' and b['close'] is not True: m.err.append('%s: "close": true' % w_)
        if acts[0] == 'macro': C.SJ().macro_button_check(m, spec, b, w_)   # Round J (opt-in): a function the workbook holds
        if acts[0] == 'set':
            s_ = b['set']
            if not isinstance(s_, dict) or set(s_) != {'var', 'value'} or not isinstance(s_.get('var'), str) or not isinstance(s_.get('value'), str) or not s_['value'].strip():
                m.err.append('%s: "set": {"var": "<a filter\'s or the views\' variable>", "value": "<element or view>"}' % w_); continue
            v_ = s_['var'].lstrip('@')
            hit = vars_.get(v_.lower())
            if not hit:
                m.err.append('%s: sets @%s, which no filter or view of this report reads - the button would change nothing (%s)'
                             % (w_, v_, ', '.join('@' + x[0] for x in vars_.values()) or 'no filter'))
                continue
            s_['_var'] = hit[0]   # the filter's own spelling of the variable
            if hit[2] is not None and s_['value'] not in hit[2]:
                m.err.append('%s: "%s" is none of the views %s' % (w_, s_['value'], ', '.join(hit[2])))
            elif hit[1]:
                m.need(hit[1], s_['value'], w_)
                f_ = hit[3] or {}
                offer = [str(x) for x in f_.get('list') or []] if isinstance(f_.get('list'), list) else None   # a version / comparison list
                if offer is None and f_.get('dim') and f_.get('root'):   # a hierarchy filter: the members of its root
                    tr_ = C.tree_els(m.prof, f_['dim'], f_['root'])
                    offer = [str(x) for x in tr_] if tr_ else None
                if offer is not None and s_['value'] in m.els.get(hit[1], []) and s_['value'] not in offer:
                    m.err.append('%s: "%s" is not in the %s filter\'s list (%s) - the ComboBox could never show it'
                                 % (w_, s_['value'], hit[1], ', '.join(offer[:6]) + (' ...' if len(offer) > 6 else '')))
    if card_w and str(p.get('title') or '').strip() and isinstance(bs, list) and bs and all(isinstance(b, dict) and isinstance(b.get('text'), str) for b in bs[:BTN_MAX]):
        L_ = C.L   # the header: the title, then the buttons (each sized from its text, 8 px apart) - never cut, never squeezed
        bw_ = sum(L_.text_px(b['text'], 'button') for b in bs[:BTN_MAX]) + 8 * (min(len(bs), BTN_MAX) - 1) + 8
        tw_ = L_.text_px(str(p['title']), 'title')
        if bw_ + tw_ > card_w - 16:
            m.err.append('%s: the title (~%d px) and %d button(s) (~%d px) do not fit the panel header (%d px) - fewer or shorter '
                         'buttons, a shorter title, or a wider layout' % (what, tw_, min(len(bs), BTN_MAX), bw_, card_w - 16))


def buttons_build(m, row, lrow, ri, copy, post, canvas):
    """Round D (D1): the buttons of the row's panels - Button elements on the canvas (the banner navigation button's
    component, restyled) and their place in the layout (the panel header, right of the title)."""
    ps = row.get('panels') or []
    if len(lrow['panels']) != len(ps):
        m.err.append('row %d: buttons need one card per panel' % (ri + 1)); return
    for pi, p in enumerate(ps):
        bs = p.get('buttons') if isinstance(p, dict) else None
        if not bs: continue
        lp, out, n_act = lrow['panels'][pi], [], 0
        for k, b in enumerate(bs):
            nm = 'btn_r%dp%d_%d' % (ri + 1, pi + 1, k + 1)
            st = 'nav' if 'path' in b else ('act' if n_act == 0 else 'sec')
            if 'path' not in b: n_act += 1
            src = None
            copy('button_nav', nm, canvas)
            post.append(('pbtn', b, nm, st, src))
            out.append({'name': nm, 'text': b['text'], 'style': st})
        lp['buttons'] = out


def button_post(bk, canvas, item):
    """the label, style (no icon - the invisible icon object Jedox needs to close the report) and click of one button."""
    _, b, nm, st, src = item
    O = C.O
    O.set_text(bk, canvas, nm, 'label', b['text'])
    s_ = json.loads(bk.get_prop(canvas, nm, 'style') or '{}')
    bg, fc, border = BTN_STYLE[st]
    s_['icon'] = dict(O.BLANK_ICON)
    s_.setdefault('font', {}).update({'family': 'Segoe UI,sans-serif', 'size': '12', 'weight': 600, 'color': fc})
    s_['bgColor'] = dict(bg)
    if border:   # the canvas side keys draw it (the KPI cards' form); borderWidth / borderColor as StylesheetSK's white button
        s_.update({k: '1px solid %s' % border for k in SIDES}); s_.update({'borderWidth': 1, 'borderColor': border})
    bk.set_prop(canvas, nm, 'style', json.dumps(s_, separators=(',', ':'), ensure_ascii=False))
    if 'macro' in b:   # Round J (opt-in): the "macros" property, no click action (the reference reports' macro buttons)
        C.SJ().button_macro_post(bk, canvas, nm, b); return
    if 'path' in b:
        act = {'type': 'hl', 'hl': {'dyn': False, 'link': {'type': 'obj', 'cnt': {'type': '_self', 'pref': ''},
               'value': {'type': 'local', 'target': {'path': b['path'], 'sheet': None, 'range': 'A1'}}},
               'text': {'type': 'string', 'value': ''}, 'tip': {'type': 'string', 'value': '', 'format': 'default'}, 'trans': []},
               'err_msg': True, 'err_continue': False}
    elif 'set' in b:   # StylesheetSK's button form (ver 3, the value itself as the source), recalc on (OPEX_Forecast's buttons)
        act = {'type': 'setval', 'ver': 3, 'recalc': True,
               'values': [{'src': b['set']['value'], 'trg': {'t': 'v', 'r': b['set'].get('_var') or b['set']['var'].lstrip('@')}, 'set_empty': False}]}
    else:
        act = {'type': 'wbcls', 'ver': 1}
    bk.set_prop(canvas, nm, 'events', json.dumps({'ver': 1, 'click': {'actions': [act]}}, separators=(',', ':'), ensure_ascii=False))


# ------------------------------------------------------------------ Round D (D2, opt-in): an attribute editing screen
# Field note: attribute values ARE entered in reports ("an Excel-based attribute load that keeps running
# overwrites attribute values entered in a report"). A panel "type": "attributes" lists the members of a dimension (a
# tree DynaRange, top down) with one typed column per attribute: PALO.DATAC(rngDB,"#_<dim>","<attribute>",<element>,
# "~") - the attribute cube in its own order (attribute, element, language), as every attribute read of the compiler.
ATTR_KEYS = {'type', 'title', 'q', 'rows', 'attributes', 'labels', 'language', 'row_header', 'buttons', 'height', 'cube'}   # "cube": set by the compiler (several cubes)
ATTR_MAX = 6


def attr_check(m, p, what, lay=None):
    """Round D (D2, opt-in - only when the user asks to edit attributes): "rows": {"dim", "root"[, "level"]},
    "attributes": [1 to 6 names the model profile read on that dimension: "Name" always, any other through raw.json
    "attributes": {dim: [...]}], "labels": {attribute: header}, "language": "~" (the base value, default) | "user" (the
    user's login language, rngLanguage). Refused: unknown keys, a root that is no element, an attribute the profile did
    not prove (it would show #VALUE!), a listed-elements table, a dimension of more than 300 elements (paged)."""
    bad = sorted(k for k in p if k not in ATTR_KEYS and not str(k).startswith('_'))
    if bad: m.err.append('%s: unknown key(s) %s - an attribute screen takes %s' % (what, ', '.join('"%s"' % k for k in bad), ', '.join('"%s"' % k for k in sorted(ATTR_KEYS)))); return
    if lay and lay != '1-up': m.err.append('%s: an attribute screen is a tree table - a 1-up row (it would be squeezed in %s)' % (what, lay))
    r_ = p.get('rows') if isinstance(p.get('rows'), dict) else {}
    d = r_.get('dim')
    if not d or d not in m.els or not r_.get('root') or r_.get('elements'):
        m.err.append('%s: "rows": {"dim", "root"} - the members to edit as a tree (a DynaRange); a list of elements is refused' % what); return
    m.need(d, r_['root'], what)
    if len([e for e in m.els[d] if not str(e).startswith('~')]) > 300:
        m.err.append('%s: %s holds more than 300 elements - an attribute screen over it needs paging (not built)' % (what, d))
    ats = p.get('attributes')
    if not isinstance(ats, list) or not ats or not all(isinstance(a, str) and a.strip() for a in ats) or len(set(ats)) != len(ats):
        m.err.append('%s: "attributes" lists 1 to %d attribute names, each once' % (what, ATTR_MAX)); return
    if len(ats) > ATTR_MAX: m.err.append('%s: %d attributes - at most %d columns stay readable' % (what, len(ats), ATTR_MAX))
    ex = ((m.prof.get('attr_exists') or {}).get(d) or {})
    for a in ats:
        if ex.get(a) is False: m.err.append('%s: %s has no attribute "%s" (the model profile read it) - it would show #VALUE!' % (what, d, a))
        elif ex.get(a) is not True:
            m.err.append('%s: the model profile has not read whether %s has the attribute "%s" - add "attributes": {"%s": ["%s"]} to '
                         'raw.json, run wss_model_profile.py probes / build again (one more read), then compile' % (what, d, a, d, a))
    if p.get('language', '~') not in ('~', 'user'): m.err.append('%s: "language" is "~" (the base value) or "user" (the login language)' % what)
    lab = p.get('labels')
    if lab is not None and (not isinstance(lab, dict) or not all(k in ats and isinstance(v, str) for k, v in lab.items())):
        m.err.append('%s: "labels" maps a listed attribute to its header text' % what)


def attr_kind(m, d, a):
    """'number' when every value the profile read of the attribute is a number (a typed text would be refused), else 'text'."""
    vals = [v for v in (((m.prof.get('attr_values') or {}).get(d) or {}).get(a) or {}).values() if v not in (None, '')]
    return 'number' if vals and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals) else 'text'


def attr_block(m, p, tag, lbl, ds, fmts, copy, post, bindings, card, sheet):
    """the attribute screen: the statement look of a read-only table (header with a navy rule, hairlines, row-type shade),
    the member's own element in the label column (the code - its Name may be one of the edited columns), one typed
    column per attribute (the Input class, always open: attributes belong to every member, consolidated ones too)."""
    S = C
    rows_ = p['rows']; d = rows_['dim']; root = rows_['root']
    ats = list(p['attributes']); lab = p.get('labels') or {}
    lang = 'rngLanguage' if p.get('language') == 'user' else '"~"'
    av = (m.prof.get('attr_values') or {}).get(d) or {}
    kinds_ = {a: attr_kind(m, d, a) for a in ats}
    for a in ats:   # Round E (E7): an attribute with no value yet gives no type - said, never guessed silently
        if not [v for v in (av.get(a) or {}).values() if v not in (None, '')]:
            m.attr_info = getattr(m, 'attr_info', []) + ['"%s" of %s holds no value yet, so its type is unknown - its column is typed '
                                                         'as text; if it is a number attribute, enter one value in Jedox and '
                                                         'rebuild the profile (its column then takes numbers)' % (a, d)]
    if any(k == 'text' for k in kinds_.values()): fmts.add(S.TEXT_FMT)
    if any(k == 'number' for k in kinds_.values()): fmts.add('General')
    h = (m.prof.get('hierarchy') or {}).get(d) or {}
    els_ = S.tree_els(m.prof, d, root) or [root]
    def depth(e):
        k_, cur = 0, e
        while cur != root and (h.get(cur) or {}).get('parents') and k_ < 12: cur = h[cur]['parents'][0]; k_ += 1
        return k_
    lab_need = max([S._tw(str(e)) + 6 + 12 * depth(e) + 8 for e in els_] + [S._tw(p.get('row_header') or S.filter_label(d)) + 10])
    wcol = {a: max(120, min(320, max([S._tw(str(v)) + 14 for v in (av.get(a) or {}).values()] + [S._tw(lab.get(a) or a) + 14]))) for a in ats}
    used = sum(wcol.values()) + S.ST_SPARE_PX + 4
    if card - used < lab_need:
        raise S.SpecError('attribute screen "%s" does not fit: %d attribute column(s) need %d px plus %d px for the longest member, its '
                          'card has %d. ASK THE USER: fewer attributes, short "labels", or a wider layout' % (p.get('title'), len(ats), used, lab_need, card))
    rest_ = card - used - lab_need   # the edited columns take the room the member column does not need (their content)
    for a in ats: wcol[a] += rest_ // len(ats)
    lab_px = card - sum(wcol.values()) - S.ST_SPARE_PX - 4
    c0 = S.st_band(ds, m, None)
    L_, V0 = c0 + 1, c0 + 2
    cols = [(V0 + i, a) for i, a in enumerate(ats)]
    spare = V0 + len(ats); KIND = spare + 1
    ds.widths[c0] = max(ds.widths.get(c0, 0), 2)
    ds.widths[L_] = max(ds.widths.get(L_, 0), round(lab_px / 7.0, 2))
    for cc, a in cols: ds.widths[cc] = max(ds.widths.get(cc, 0), round(wcol[a] / 7.0, 2))
    ds.widths[spare] = max(ds.widths.get(spare, 0), round(S.ST_SPARE_PX / 7.0, 2))
    ds.hidden_cols.add(KIND); ds.widths[KIND] = max(ds.widths.get(KIND, 0), 4)
    r0 = ds.block(6)
    hr = r0 + 2; first = hr + 1; gr = hr
    ds.row_ht[hr] = S.ST_HEAD_PT
    ds.put(L_, hr, p.get('row_header') or S.filter_label(d), 'st_head')
    for cc, a in cols: ds.put(cc, hr, lab.get(a) or a, 'st_head')
    ds.row_ht[first] = S.ST_ROW_PT
    ds.cells[(L_, first)] = ('', 'st_label'); el_ref = '$%s$%d' % (S.col(L_), first)
    for cc, a in cols:
        ds.put(cc, first, '=PALO.DATAC(rngDB,"#_%s","%s",%s,%s)' % (d.replace('"', '""'), a.replace('"', '""'), el_ref, lang),
               'in_text' if kinds_[a] == 'text' else 'in:General')
    rel = list(els_)
    kinds = S.row_kinds(m, d, rel, root, False)
    ks = [k for k in (2, 1) if any(kinds.get(x) == k for x in rel)]
    kf = '=IF(%s="%s",%d,%s)' % (el_ref, root.replace('"', '""'), kinds.get(root, 0), ''.join(
        'IF(OR(%s),%d,' % (','.join('%s="%s"' % (el_ref, x.replace('"', '""')) for x in rel if kinds.get(x) == k), k) for k in ks) + '0' + ')' * len(ks))
    ds.put(KIND, first, kf, 'label')
    cK = S.col(KIND)
    for k in S.ST_KINDS:   # the row-type shade + bold on the label only: the typed cells keep the Input look
        ds.cf.append(('%s%d:%s%d' % (S.col(L_), first, S.col(L_), first), '$%s%d=%d' % (cK, first, k), 'st_k%d' % k))
    ds.cf.append(('%s%d:%s%d' % (S.col(cols[0][0]), first, S.col(cols[-1][0]), first), 'TRUE()'))   # always open (attributes of every member)
    fr = 'frm_' + tag; hb = 'dr_' + tag
    copy('frame', fr, sheet); copy('dynarange', hb, sheet)
    level = int(rows_.get('level', 99))
    post.append(('dynarange', hb, {'dim': d, 'root': '"%s"' % root.replace('"', '""'), 'root_el': root, 'alias': False,
                                   'src': [L_, first, KIND, first], 'lctn': '=$%s$%d:$%s$%d' % (S.col(L_), first, cK, first),
                                   'level': level, 'reverse': 0, 'sheet': sheet}))
    rng = '=$%s$%d:$%s$%d' % (S.col(L_), gr, S.col(spare), first + 2)
    content, spare_px = 28 + 24 * S.shown_rows(m, d, root, level), 2 * 20   # one 28 px header row (21 pt) + 24 px rows
    bindings.append((tag, 'attribute screen (%d attribute(s) of %s, DynaRange)' % (len(ats), d), '%s!%s' % (sheet, rng[1:])))
    fz = S.freeze_for(m, d, root, 1, 28, 24, 1)
    post.append(('frame', fr, rng, sheet))
    ds.st_band_next = max(ds.st_band_next or 22, KIND + 2, 22)
    return S.framed(S.table_panel({'title': {'name': lbl, 'text': p.get('title')}, 'kind': 'frame', 'sheet': sheet, 'name': fr}, content, spare_px), fz)
