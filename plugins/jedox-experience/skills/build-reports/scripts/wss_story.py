#!/usr/bin/env python3
"""3.0.0 finalise (2026-12-03) - opt-in screen abilities of wss_compile.py, loaded only when a report.json uses one (a
simple report never parses this file). The compiler sets C (itself) before the first call. Keys and refusals:
references/panel-options.md, *Finalise opt-ins*.

  kpi_stack panel    {"type": "kpi_stack", "title": ..., "kpis": [{"title", "measure", "q", "cost"} x 2-3]} - native KPI
                     cards stacked in the narrow card of a wide+narrow / narrow+wide row or a 3-up card (beside a bridge,
                     a chart or a table); the cards are KPIs like spec["kpis"] (same binding, comparison, year label;
                     a measure of another cube binds that cube, as a KPI row card does)
  storytelling       "subtitle": TEXT (a line under the banner title) · "refresh": true ("Last refresh dd.mm.yyyy hh:mm")
                     · "kpi_chain": true (an arrow between the KPI cards of a process chain: 2-5 at 1144, 2-4 at 1288) · a row
                     "heading": TEXT with "subtitle": TEXT | true (true = live: the version against the comparison)
  planning           a panel "hint": TEXT (one muted line under its header). A 12-month planning grid does not fit
                     beside a chart (the wide card is 732 / 828 px; the compiler says the px it needs)"""
C = None
NAVY, MUTED, INK = '#20355F', '#637381', '#445862'
STACK_LAYOUT = {'wide+narrow': (1,), 'narrow+wide': (0,), '3-up': (0, 1, 2)}
STACK_KEYS = {'type', 'title', 'kpis', 'q', 'cube'}
KPI_KEYS = {'title', 'measure', 'q', 'cost'}


def _txt(v):
    return isinstance(v, str) and v.strip() != ''


def finalise_expand(spec):
    """checks the finalise keys and moves the cards of every kpi_stack panel into spec["kpis"] (marked "_stack") - every
    KPI path of the compiler (binding, comparison names, questions, multi-cube parts) then serves them. Idempotent."""
    err = spec.setdefault('_fin_err', [])
    if spec.get('_fin_done'): return
    spec['_fin_done'] = True
    for k in ('subtitle',):
        if k in spec and not (spec[k] is True or _txt(spec[k])):
            err.append('"subtitle" is the one line under the report title (a text, a formula, or true = live: the version against the comparison)')
    if 'refresh' in spec and spec['refresh'] is not True: err.append('"refresh": true shows "Last refresh dd.mm.yyyy hh:mm" in the banner')
    if 'kpi_chain' in spec:
        if spec['kpi_chain'] is not True: err.append('"kpi_chain": true draws an arrow between the KPI cards (a process chain)')
        else:
            W_ = spec.get('width') or C.L.ROW_W
            rows_ = C.L.split_kpis([k for k in spec.get('kpis') or [] if not (isinstance(k, dict) and k.get('_stack'))])
            fit_ = [n for n in range(2, 7) if W_ in C.L.GRID_WIDTHS and (C.L.kpi_spacing(n, W_)[1] - C.L.ARROW_W) // 2 >= 2]
            if not rows_ or any(len(r_) not in fit_ for r_ in rows_):
                err.append('"kpi_chain" needs a KPI row of %s cards at width %s (a chain of steps: Revenue -> Gross Profit -> EBIT) - '
                           'the arrows sit in the gaps between the cards' % ('%d-%d' % (min(fit_), max(fit_)) if fit_ else 'no', W_))
    kp = spec.setdefault('kpis', []) if any(isinstance(p, dict) and p.get('type') == 'kpi_stack'
                                            for r in spec.get('rows') or [] if isinstance(r, dict) for p in r.get('panels') or []) else spec.get('kpis')
    for ri, row in enumerate(spec.get('rows') or []):
        if not isinstance(row, dict): continue
        if 'heading' in row and not _txt(row['heading']): err.append('row %d: "heading" is the section heading text' % (ri + 1))
        if 'subtitle' in row:
            if 'heading' not in row: err.append('row %d: "subtitle" stands beside a "heading" - give the row its heading' % (ri + 1))
            elif not (row['subtitle'] is True or _txt(row['subtitle'])):
                err.append('row %d: "subtitle" is a text, or true (live: the version against the comparison)' % (ri + 1))
        for pi, p in enumerate(row.get('panels') or []):
            if not isinstance(p, dict): continue
            what = 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))
            if 'hint' in p and not (_txt(p['hint']) and len(p['hint']) <= 140):
                err.append('%s: "hint" is one short line (at most 140 characters) under the card header' % what)
            if 'hint' in p and not _txt(p.get('title')):
                err.append('%s: a "hint" sits under the card header - give the card a title' % what)
            if p.get('type') != 'kpi_stack' or p.get('_kpi_idx') is not None: continue
            bad = sorted(set(p) - STACK_KEYS)
            if bad: err.append('%s: a kpi_stack takes %s - not %s' % (what, ', '.join(sorted(STACK_KEYS)), ', '.join(bad)))
            if pi not in STACK_LAYOUT.get(row.get('layout'), ()):
                err.append('%s: a kpi_stack sits in the narrow card of a wide+narrow / narrow+wide row or in a 3-up card (row layout %s, card %d)'
                           % (what, row.get('layout'), pi + 1))
            ks = p.get('kpis')
            if not isinstance(ks, list) or not 2 <= len(ks) <= 3 or not all(isinstance(k, dict) and _txt(k.get('measure')) for k in ks):
                err.append('%s: "kpis" lists 2-3 cards, each {"title", "measure", "q"} (one card is a KPI row card; 4+ is a KPI row)' % what)
                p['_kpi_idx'] = []; continue
            if p.get('cube'): err.append('%s: a kpi_stack reads the report\'s cube - "cube" is not taken' % what)
            idx, qs = [], []
            for k in ks:
                bad = sorted(set(k) - KPI_KEYS)
                if bad: err.append('%s: a stack card takes %s - not %s' % (what, ', '.join(sorted(KPI_KEYS)), ', '.join(bad)))
                kk = dict(k, _stack='r%dp%d' % (ri + 1, pi + 1)); kk.pop('cube', None)
                idx.append(len(kp)); kp.append(kk)
                for q in (k.get('q') if isinstance(k.get('q'), list) else [k.get('q')]):
                    if q and q not in qs: qs.append(q)
            p['_kpi_idx'] = idx
            if 'q' not in p and qs: p['q'] = qs if len(qs) > 1 else qs[0]


def _label(copy, post, canvas, nm, text, size, weight, color, align='left', valign='middle', kind='panel_title'):
    copy(kind, nm, canvas)
    post.append(('text', canvas, nm, text))
    post.append(('label_style', canvas, nm, {'size': size, 'weight': weight, 'color': color, 'align': align, 'valign': valign}))


def label_style_post(b, item):
    """the font, colour and alignment of a finalise Label (no background, no padding beyond 2 px)."""
    _, sh, nm, st = item
    s_ = C.json.loads(b.get_prop(sh, nm, 'style') or '{}')
    s_['padding'] = {'top': 0, 'bottom': 0, 'left': 2, 'right': 2}
    s_['textVerAlign'] = st.get('valign') or 'middle'
    s_['textHorAlign'] = st.get('align') or 'left'   # the key Jedox reads (the reference reports' Labels; review 12-03)
    s_.setdefault('font', {}).update({'size': str(st['size']), 'unit': 'px', 'weight': st['weight'], 'color': st['color'],
                                      'family': 'Segoe UI,sans-serif'})
    b.set_prop(sh, nm, 'style', C.json.dumps(s_, separators=(',', ':'), ensure_ascii=False))


def _vref(m, role):
    """the live text of the version / comparison filter for a subtitle: the element, or its Name where the model's Names
    differ from the elements (Retail_MFP 2026-12-06: "Forecast" is shown as "Outlook" in the filter) - a model whose Names
    equal the elements keeps the bare reference (reports built before stay byte for byte the same)."""
    if role not in m.f_by_role: return None
    ref = '@' + m.f_by_role[role]['var']
    dim = m.vdim
    nm_ = ((m.prof.get('names') or {}).get(dim) or {}) if C.has_attr(m, dim, note=False) else {}
    if not any(str(v) != str(k) for k, v in nm_.items() if v not in (None, '')): return ref
    a = 'PALO.DATA(rngDB,"#_%s","Name",%s,rngLanguage)' % (dim, ref)
    return 'IF(%s="",%s,%s)' % (a, ref, a)


def story_header(spec, m, copy, post, layout, canvas, VER_TAG='', CMP_TAG=''):
    """the banner subtitle (white, 12 px, under the title; true = live: the version against the comparison with their years,
    as a row subtitle) and "Last refresh" (white, 11 px, right)."""
    sub, shown = spec.get('subtitle'), spec.get('subtitle')
    if sub is True:   # 3.0.0 visual kit 12-06: the live comparison line when no row heading carries it
        vv, cv = _vref(m, 'version'), _vref(m, 'comparison')
        if not vv:
            m.design_info = getattr(m, 'design_info', []) + ['"subtitle": true needs a version filter - the banner shows the title alone']
            sub = shown = None
        else:
            sub = '=' + vv + VER_TAG + ('&" vs "&' + cv + CMP_TAG if cv else '')
            shown = 'Budget 2026 vs Actual 2025' if cv else 'Budget 2026'
    if sub:
        _label(copy, post, canvas, 'lblSubtitle', sub, 12, 400, '#FFFFFF', kind='crumb')
        layout['header']['subtitle'] = {'name': 'lblSubtitle', 'text': shown}
    if spec.get('refresh') is True:
        _label(copy, post, canvas, 'lblRefresh', '="Last refresh "&TEXT(NOW(),"dd.mm.yyyy hh:mm")', 11, 400, '#FFFFFF', align='right', kind='crumb')
        layout['header']['refresh'] = {'name': 'lblRefresh', 'text': 'Last refresh 03.12.2026 14:05'}


def kpi_chain_build(spec, layout, copy, post, canvas):
    """an arrow Label ("→", navy, 16 px bold, centred) between each two cards of the KPI row."""
    n = len(layout['kpis'])
    arrows = []
    for i in range(max(0, n - 1)):
        nm = 'lblChain%d' % (i + 1)
        _label(copy, post, canvas, nm, '→', 14, 700, NAVY, align='center')
        arrows.append(nm)
    layout['kpi_chain'] = {'arrows': arrows}


def story_row(m, row, ri, lrow, copy, post, canvas, VER_TAG, CMP_TAG):
    """a section heading (navy 14 px bold) and its subtitle (muted 12 px; true = live: version vs comparison with years)."""
    hn = 'lblHead_r%d' % (ri + 1)
    _label(copy, post, canvas, hn, row['heading'], 14, 700, NAVY, valign='bottom')
    lrow['heading'] = {'name': hn, 'text': row['heading']}
    sub = row.get('subtitle')
    if not sub: return
    if sub is True:
        vv, cv = _vref(m, 'version'), _vref(m, 'comparison')
        if not vv:   # no version filter: nothing live to say - the heading stands alone
            m.design_info = getattr(m, 'design_info', []) + ['row %d: "subtitle": true needs a version filter - the heading stands alone' % (ri + 1)]
            return
        sub = '=' + vv + VER_TAG + ('&" vs "&' + cv + CMP_TAG if cv else '')
        shown = 'Budget 2026 vs Actual 2025' if cv else 'Budget 2026'
    else: shown = sub
    sn = 'lblSub_r%d' % (ri + 1)
    _label(copy, post, canvas, sn, sub, 12, 400, MUTED, valign='bottom')
    lrow['subtitle'] = {'name': sn, 'text': shown}


def hint_build(row, lrow, ri, copy, post, canvas):
    """one muted line (12 px) under a card's header."""
    for pi, p in enumerate(row.get('panels') or []):
        if not isinstance(p, dict) or not p.get('hint') or pi >= len(lrow['panels']): continue
        nm = 'lblHint_r%dp%d' % (ri + 1, pi + 1)
        _label(copy, post, canvas, nm, p['hint'], 12, 400, MUTED)
        lrow['panels'][pi]['hint'] = {'name': nm, 'text': p['hint']}
