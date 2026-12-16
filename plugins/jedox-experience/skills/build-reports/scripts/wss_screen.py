#!/usr/bin/env python3
"""3.0.0 Round J (2026-12-03) - opt-in screen abilities of wss_compile.py, loaded only when a report.json uses one (a
report without them never parses this file). The compiler sets C (itself) before the first call. Keys and refusals:
references/canvas-grid.md, *Round J opt-ins*.

  layouts      a row "layout": "hero" (one big card on top, at most 1.25 x the other rows, F14) | "split-narrow" (the
               wide card + the narrow column split into two stacked cards) | "split-wide" (the wide column split into two
               stacked cards + the narrow card) | "4-up" (four equal cards: 273 / 309 / 387 px at 1144 / 1288 / 1600);
               "width": 1600 (opt-in, large screens; the reference reports' grid) - the geometry is wss_layout.py's
  guide        a panel "guide": TEXT | FORMULA - a muted 12 px line right of the card title ("bars = actual · ◆ = comparison",
               "INPUT · one comment per office per month"), the reference reports' P2 header Label; the title keeps its room
  steps        a row "steps": true - the cards' titles numbered "1 · ...", "2 · ..." across every step row of the report,
               an arrow at the right end of each step card's header (→ the next card of the row, ↓ the next step row),
               at most one button (one action) per step card (What-if+Studio: "1 · Start the Scenario" ... "3 · Promote
               the Winner")
  macro        a panel button {"text", "macro": "Module1.<function>"} - the Button's "macros" property
               {"click":"Module1.<function>"} (What-if+Studio / Workforce+Plan), the function in the workbook's macro
               module Module1 (a macromdl element: name, funclist, src) from the spec's "macro_code" (PHP source) or a
               certified macro of this file (CERTIFIED). A name the workbook will not contain is refused.
               Running a macro is UNPROVEN until the user's import (Jedox runs it, no script can)."""
import json, re
C = None
NAVY, MUTED = '#20355F', '#637381'
STEP_DOT = ' · '                    # What-if+Studio: "1 · Start the Scenario"
STEP_LAYOUTS = ('1-up', 'hero', '2-up', '3-up', '4-up', 'wide+narrow', 'narrow+wide')
GUIDE_MAX, GUIDE_F_MAX = 80, 400
MODULE = 'Module1'
# certified macros: (the PHP source, where it was copied from) - harmless: no cube write, no job, no file
CERTIFIED = {
    'recalc_report': ('function recalc_report() { return __recalc(); }',
                      'Workforce+Plan.wss Module1.refresh_list ("function refresh_list() { return __recalc(); }")'),
}
WRITES_RX = re.compile(r'palo_setdata\w*|palo_e(?:add|delete|rename|move)\w*|palo_cube_clear\w*|palo_database\w*|'
                       r'integrator_start_job|->\s*value\s*=|file_put_contents|unlink\s*\(|palo_set\w*', re.I)
FN_RX = re.compile(r'\bfunction\s+([A-Za-z_]\w*)\s*\(([^)]*)\)')


def _txt(v): return isinstance(v, str) and v.strip() != ''


def uses(spec):
    """True when the report.json uses a Round J key (the compiler imports this file only then)."""
    if not isinstance(spec, dict): return False
    if 'macro_code' in spec: return True
    for r in spec.get('rows') or []:
        if not isinstance(r, dict): continue
        if r.get('layout') in ('hero', 'split-narrow', 'split-wide', '4-up') or 'steps' in r: return True
        for p in r.get('panels') or []:
            if isinstance(p, dict) and ('guide' in p or any(isinstance(b, dict) and 'macro' in b for b in p.get('buttons') or [])):
                return True
    return False


def macro_source(spec):
    """the spec's "macro_code" as one text ('' without it); a list of lines is joined."""
    mc = spec.get('macro_code')
    if isinstance(mc, list) and all(isinstance(x, str) for x in mc): return '\n'.join(mc)
    return mc if isinstance(mc, str) else ''


def macro_functions(spec):
    """{function: its parameter text} of the spec's "macro_code"."""
    return {m_.group(1): m_.group(2).strip() for m_ in FN_RX.finditer(macro_source(spec))}


def pager_used(spec):
    """merge 12-03 (review): a paged list (Round G+J "paging") puts its pager functions into the same Module1."""
    return any(isinstance(p, dict) and p.get('paging') for r in spec.get('rows') or [] if isinstance(r, dict) for p in r.get('panels') or [])


def pager_module():
    """(source, function names) of the pager macro (wss_entry, Salary Review's form)."""
    import wss_entry as E_
    return E_.MACRO_SRC, list(E_.MACRO_FUNCS)


def used_macros(spec):
    out = []
    for r in spec.get('rows') or []:
        for p in (r.get('panels') or []) if isinstance(r, dict) else []:
            for b in (p.get('buttons') or []) if isinstance(p, dict) else []:
                if isinstance(b, dict) and isinstance(b.get('macro'), str): out.append(b['macro'])
    return out


def expand(spec):
    """checks the Round J keys of the whole report (errors into spec["_scr_err"]: resolve() reports them once) and numbers
    the titles of the step cards ("1 · Title"), marking each step card's arrow. Idempotent."""
    if spec.get('_scr_done'): return
    spec['_scr_done'] = True
    err = spec.setdefault('_scr_err', [])
    rows = [r for r in spec.get('rows') or [] if isinstance(r, dict)]
    W_ = spec.get('width') or C.L.ROW_W
    heroes = [ri for ri, r in enumerate(rows) if r.get('layout') == 'hero']
    if heroes and heroes[0] != 0: err.append('row %d: a "hero" row is the first content row - one big card on top (F14)' % (heroes[0] + 1))
    if len(heroes) > 1: err.append('rows %s: a report has at most one "hero" row' % ', '.join(str(x + 1) for x in heroes))
    steps = []   # (ri, pi)
    for ri, r in enumerate(rows):
        lay = r.get('layout')
        for pi, p in enumerate(r.get('panels') or []):
            if not isinstance(p, dict): continue
            what = 'row %d panel %d (%s)' % (ri + 1, pi + 1, p.get('title'))
            if 'guide' in p:
                g = p['guide']
                if not _txt(g) or len(g) > (GUIDE_F_MAX if g.strip().startswith('=') else GUIDE_MAX):
                    err.append('%s: "guide" is one short text (at most %d characters) or a formula - the grey line right of the title '
                               '("bars = actual · ◆ = comparison")' % (what, GUIDE_MAX))
                elif not _txt(p.get('title')):
                    err.append('%s: a "guide" stands right of the card title - give the card a "title"' % what)
        if 'steps' in r:
            if r['steps'] is not True: err.append('row %d: "steps": true numbers the cards of the row as the steps of one flow' % (ri + 1)); continue
            if lay not in STEP_LAYOUTS:
                err.append('row %d: "steps" numbers the cards left to right - a %s row stacks cards; use %s' % (ri + 1, lay, ', '.join(STEP_LAYOUTS))); continue
            for pi, p in enumerate(r.get('panels') or []):
                if not isinstance(p, dict): continue
                what = 'row %d panel %d' % (ri + 1, pi + 1)
                if not _txt(p.get('title')): err.append('%s: a step card needs a "title" (it becomes "N · title")' % what); continue
                bs = p.get('buttons') or []
                if isinstance(bs, list) and len(bs) > 1:
                    err.append('%s (%s): a step card holds one action - %d buttons; one button per step (the next step is the next card)'
                               % (what, p['title'], len(bs)))
                steps.append((ri, pi))
    if steps and len(steps) < 2:
        err.append('"steps": a numbered flow has at least 2 steps - %d step card in the report' % len(steps))
    if not err and steps:
        for n, (ri, pi) in enumerate(steps):
            p = rows[ri]['panels'][pi]; t = p['title'].strip()
            p['title'] = ('="%d%s"&(%s)' % (n + 1, STEP_DOT, t[1:])) if t.startswith('=') else '%d%s%s' % (n + 1, STEP_DOT, t)
            if n + 1 < len(steps): p['_arrow'] = '→' if steps[n + 1][0] == ri else '↓'
            p['_step'] = n + 1
    src = macro_source(spec)
    if 'macro_code' in spec:
        if not src.strip(): err.append('"macro_code" is the PHP source of the report\'s macro module (a text or a list of lines)')
        elif '<?' in src: err.append('"macro_code": a Jedox macro module holds the functions only - no "<?php" tag')
        elif src.count('{') != src.count('}') or src.count('(') != src.count(')'):
            err.append('"macro_code": the braces / brackets do not balance - Jedox would not load the module')
        else:
            fns = macro_functions(spec)
            if not fns: err.append('"macro_code" defines no function ("function name() { ... }")')
            dup = sorted(f for f in fns if f in CERTIFIED)
            if dup: err.append('"macro_code" defines %s, the name of a certified macro - name it otherwise' % ', '.join(dup))
            pdup = sorted(f for f in fns if pager_used(spec) and f in pager_module()[1])
            if pdup: err.append('"macro_code" defines %s, a function of the paged list\'s pager (the same Module1) - name it otherwise' % ', '.join(pdup))
            if len(fns) != len(FN_RX.findall(src)): err.append('"macro_code" defines a function twice')


def macro_button_check(m, spec, b, what):
    """a panel button's "macro": "Module1.<function>" - the function must be in the workbook (the spec's "macro_code" or a
    certified macro) and take no argument (a click passes none)."""
    v = b.get('macro')
    mm = re.fullmatch(r'%s\.([A-Za-z_]\w*)' % MODULE, v) if isinstance(v, str) else None
    if not mm:
        m.err.append('%s: "macro" is "%s.<function>" - the compiler writes one macro module, %s' % (what, MODULE, MODULE)); return
    fn = mm.group(1); fns = macro_functions(spec)
    if fn in fns:
        if fns[fn]: m.err.append('%s: macro %s(%s) takes arguments - a button click passes none; give it none' % (what, fn, fns[fn]))
        return
    if fn in CERTIFIED: return
    if pager_used(spec) and fn in pager_module()[1]: return   # the pager's functions are in the same Module1
    m.err.append('%s: macro %s.%s is not in the workbook - define it in "macro_code" or use a certified macro (%s); a button '
                 'never calls a function the report does not hold' % (what, MODULE, fn, ', '.join('%s.%s' % (MODULE, k) for k in sorted(CERTIFIED))))


def macro_info(spec):
    """the INFO lines of the compile: what the module holds, what writes, and that running it is unproven."""
    out = []
    used = used_macros(spec)
    fns = macro_functions(spec)
    cert = sorted({u.split('.', 1)[1] for u in used if u.split('.', 1)[-1] in CERTIFIED and u.split('.', 1)[-1] not in fns})
    if fns or cert:
        out.append('macro module %s: %s%s - running a macro is UNPROVEN until the import (click each macro button once and see it act)'
                   % (MODULE, ', '.join(list(fns) + cert), (' (certified: %s)' % ', '.join(cert)) if cert else ''))
    w = sorted({x.group(0).strip() for x in WRITES_RX.finditer(macro_source(spec))})
    if w: out.append('"macro_code" writes or runs (%s) - a button that changes data: say so in the delivery and test it on a copy' % ', '.join(w))
    unused = [f for f in fns if '%s.%s' % (MODULE, f) not in used]
    if unused and fns: out.append('"macro_code": %s called by no button (helpers are fine)' % ', '.join(unused))
    return out


def module_element(spec):
    """the macromdl workbook element (What-if+Studio's form: funclist, name, type, src) or '' when no macro is used."""
    fns = list(macro_functions(spec))
    src = macro_source(spec).strip()
    cert = []
    for u in used_macros(spec):
        f = u.split('.', 1)[-1]
        if f in CERTIFIED and f not in fns and f not in cert: cert.append(f)
    pg_src, pg_fns = pager_module() if pager_used(spec) else ('', [])   # merge 12-03: ONE Module1 for the pager and the buttons
    if not fns and not cert and not pg_fns: return ''
    parts = ['// %s - the report\'s macros (jedox-experience, Round J)' % MODULE]
    if pg_src: parts.append(pg_src.strip())
    if src: parts.append(src)
    for f in cert: parts.append('// certified: copied from %s\n%s' % (CERTIFIED[f][1], CERTIFIED[f][0]))
    body = '\n\n'.join(parts) + '\n'
    esc = lambda x: x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return ('<worksheet_element><wse_properties><wse_property key="funclist"><vt_value><vt_string>%s</vt_string></vt_value>'
            '</wse_property><wse_property key="name"><vt_value><vt_string>%s</vt_string></vt_value></wse_property><wse_property '
            'key="type?ro"><vt_value><vt_string>macromdl</vt_string></vt_value></wse_property><wse_property key="src"><vt_value>'
            '<vt_string>%s</vt_string></vt_value></wse_property></wse_properties></worksheet_element>'
            % (esc(json.dumps(pg_fns + fns + cert)), MODULE, esc(body)))


def add_module(b, spec):
    """writes the module into embeddedObjectWorkbook.xml after the connection (palo_pres) element, as the reference reports' files hold it."""
    el = module_element(spec)
    if not el: return
    wp = 'xl/embeddings/embeddedObjectWorkbook.xml'
    x = b.f[wp]
    i = x.find('</worksheet_element>')
    b.f[wp] = x[:i + len('</worksheet_element>')] + el + x[i + len('</worksheet_element>'):] if i >= 0 else \
        x.replace('</worksheet_elements>', el + '</worksheet_elements>', 1)


def button_macro_post(bk, canvas, nm, b):
    """the click of a macro button: "macros" {"click": "Module1.<function>"} and no click action (events {}) - the property
    form of the reference reports' buttons (What-if+Studio btn1..btnCalcAll, Workforce+Plan's pager)."""
    bk.set_prop(canvas, nm, 'macros', json.dumps({'click': b['macro']}, separators=(',', ':')))
    bk.set_prop(canvas, nm, 'events', '{}')


def halign_post(b, item):
    """a Round J Label's horizontal alignment in the key Jedox reads (textHorAlign, as the reference reports' header Labels hold it)."""
    _, sh, nm, al = item
    s_ = json.loads(b.get_prop(sh, nm, 'style') or '{}')
    s_['textHorAlign'] = al
    b.set_prop(sh, nm, 'style', json.dumps(s_, separators=(',', ':'), ensure_ascii=False))


def row_build(row, lrow, ri, copy, post, canvas):
    """the guide Labels (muted 12 px, right-aligned - the reference reports' G-labels) and the step arrows (navy 14 px bold, as the
    KPI chain's) of one row; a hero / stacked split card without a height of its own lets the grid size it."""
    S = C.FZ()
    ps = row.get('panels') or []
    for pi, p in enumerate(ps):
        if not isinstance(p, dict) or pi >= len(lrow['panels']): continue
        lp = lrow['panels'][pi]
        if p.get('guide'):
            nm = 'lblGuide_r%dp%d' % (ri + 1, pi + 1)
            S._label(copy, post, canvas, nm, p['guide'], 12, 400, MUTED, align='right')
            post.append(('scr_halign', canvas, nm, 'right'))   # the reference reports' G-labels: textHorAlign right
            lp['guide'] = {'name': nm, 'text': p['guide']}
        if p.get('_arrow'):
            nm = 'lblStep_r%dp%d' % (ri + 1, pi + 1)
            S._label(copy, post, canvas, nm, p['_arrow'], 14, 700, NAVY, align='center')
            post.append(('scr_halign', canvas, nm, 'center'))
            lp['arrow'] = {'name': nm, 'text': p['_arrow']}
        lay = row.get('layout')
        stacked = pi in C.L.SPLIT_STACKED.get(lay, ())
        if (lay == 'hero' or stacked) and lp.get('kind') == 'dchart' and 'height' not in p:
            lp.pop('height', None)   # the compiler's 300 px default: the hero rule / the split row sizes it
