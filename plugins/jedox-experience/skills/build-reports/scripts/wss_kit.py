#!/usr/bin/env python3
"""3.0.0 visual kit (2026-12-06) - the report intelligence's light visual features, chosen by the screen pattern.

The brief records "visual_kit": "auto" (every new brief, report intelligence step 2b) or "off" (the user asked for a plain
screen). Only then is this module loaded: a report.json without the key - every report built before - compiles byte for
byte as before. The kit adds keys the earlier rounds built and the user's Jedox imports confirmed; it never writes a
number, never overrides a key the spec already sets, and adds at most KIT_CAP features. Each pattern gets only the
features that serve its job (references/screen-patterns.md, *The visual kit*):

  headings  a section heading over a row of 2 cards or more that show one measure - its Name, never a question -, the
            first one with the live subtitle (version vs comparison with their years)                                    - finalise row "heading" / "subtitle"
            no row takes a heading: the same live line under the banner title instead       - finalise "subtitle": true
  clean     the clean native column / bar look (data labels, no grid)                   - Round G+J "chart_look": "clean"
  markers   ◆ comparison markers on a native column of members (version vs comparison), and the card guide
            "bars = version · ◆ = comparison" where the card is wide enough             - Round G+J "compare", Round J "guide"
The kit never adds "Last refresh" (user 2026-12-07: "no need to add data refresh in the label. Remove it") - the opt-in
finalise key "refresh": true stays for a user who asks for it in words.
Heavy features (the 1600 width, macros, paging, 3-level drill tables, widgets) are never added: only the user asks. Nor
is an instruction line such as an input hint (user 2026-12-06: "I don't like this type of messages") - the opt-in panel
"hint" stays for a user who asks for one."""
C = None
KIT_CAP = 4
KITS = {   # pattern -> features in priority order (screen-patterns.md, *The visual kit*)
    'exec-glance': ('headings', 'clean'),
    'monitor-status': ('headings', 'clean'),
    'variance-investigate': ('headings', 'markers', 'clean'),
    'statement': ('headings', 'clean'),
    'forecast-outlook': ('headings', 'clean', 'markers'),
    'ranking-performance': ('markers', 'clean', 'headings'),
    'structure-mix': ('headings', 'clean'),
    'flow-pipeline': ('headings', 'clean'),
    'capacity-fit': ('headings', 'clean'),
    'simulate-decide': ('headings',),
    'plan-entry': ('headings',),
    'plan-topdown': ('headings',),
    'plan-review': ('headings', 'clean'),
    'user': (),   # the user's own layout is built exactly
}
WORDS = {'headings': 'section headings with a live subtitle', 'subtitle': 'the live comparison line under the title',
         'clean': 'the clean native bar look',
         'markers': '◆ comparison markers'}
CLASSIC = ('1-up', '2-up', 'wide+narrow', 'narrow+wide', '3-up')
BAR_TYPES = ('column', 'bar', 'column_line')
GUIDE_MARKERS = 'bars = version · ◆ = comparison'
GUIDE_MIN_CARD = 542   # a guide beside the title only in a card of 2-up width or more (a narrow card keeps its title room)
HEAD_MAX = 60


def _rows(spec): return [r for r in spec.get('rows') or [] if isinstance(r, dict)]


def _panels(r): return [p for p in r.get('panels') or [] if isinstance(p, dict)]


def _has_role(spec, role): return any(isinstance(f, dict) and f.get('role') == role for f in spec.get('filters') or [])


def _measure_name(spec, prof, mm):
    cube = (prof.get('cubes') or {}).get(spec.get('cube')) or {}
    md = (cube.get('roles') or {}).get('measure')
    return str(((prof.get('names') or {}).get(md) or {}).get(mm) or mm)


def _headings(spec, b, prof):
    """the rows that get a heading - a plain section label, never a question (user 2026-12-06: "I don't like this type
    of messages" on "Which product groups land above or below?"): the Name of the one measure every card of the row shows
    ("Revenue", "Gross Profit"), only in a row of 2 cards or more (one card's own title already says it), at most
    HEAD_MAX characters, never the heading of the row before, only the five classic layouts, no steps row, at least 2
    such content rows. -> {row index: text}"""
    out, last = {}, None
    rows = _rows(spec)
    ok = lambda r: r.get('layout') in CLASSIC and 'steps' not in r and bool(_panels(r))   # a classic content row
    if sum(1 for r in rows if ok(r)) < 2: return {}
    for ri, r in enumerate(rows):
        ps = _panels(r)
        if not ok(r) or 'heading' in r or 'subtitle' in r: last = None; continue
        ms = {p.get('measure') if isinstance(p.get('measure'), str) else None for p in ps}
        t = _measure_name(spec, prof, next(iter(ms))) if len(ps) >= 2 and len(ms) == 1 and None not in ms else ''
        if not t or len(t) > HEAD_MAX or t == last: last = t or None; continue
        out[ri] = t; last = t
    return out


def _guide_fits(spec, r, pi, p):
    """the card guide only in a card of 2-up width or more whose header holds the title AND the guide beside it (the
    drawing's own measure: the title font, the guide's muted 12 px, 16 px between) - else the markers alone."""
    if not isinstance(p.get('title'), str) or not p['title'].strip() or any(k in p for k in ('guide', 'tag', 'buttons', 'checkbox')): return False
    W = spec.get('width') or C.L.ROW_W
    ws = C.L.layouts(W).get(r.get('layout')) if W in C.L.GRID_WIDTHS else None
    cw = ws[min(pi, len(ws) - 1)] if ws else 0
    if cw < GUIDE_MIN_CARD: return False
    return C.L.text_px(p['title'], 'title') + C._tw(GUIDE_MARKERS, False, 12) + 16 <= cw - 2 * C.L.CARD_PAD


def _marker_panels(spec):
    out = []
    for r in _rows(spec):
        for pi, p in enumerate(_panels(r)):
            if p.get('type') == 'column' and isinstance(p.get('x'), dict) and p.get('series') == ['version', 'comparison'] \
                    and 'compare' not in p and 'look' not in p:
                out.append((p, _guide_fits(spec, r, pi, p)))
    return out


def apply(spec, prof=None):
    """checks "visual_kit" and adds the pattern's features to spec (in place, once). Errors go to spec["_fin_err"] (resolve
    reports them); the list of what was added to spec["_kit"] (the INFO line and the mockup's design line)."""
    if spec.get('_kit_done'): return
    spec['_kit_done'] = True
    err = spec.setdefault('_fin_err', [])
    b = spec.get('brief') if isinstance(spec.get('brief'), dict) else {}
    vk = b.get('visual_kit')
    if vk not in ('auto', 'off'):
        err.append('brief: "visual_kit" is "auto" (the screen pattern\'s light visual features - report intelligence step 2b) or '
                   '"off" (a plain screen, the user asked for it)'); return
    if vk == 'off': spec['_kit'] = []; return
    pat = b.get('pattern')
    if not isinstance(pat, str) or pat not in KITS:
        err.append('brief: "visual_kit": "auto" follows the screen pattern - record "page_type" and "pattern" (step 2b), or set "off"'); return
    used = []   # the light features the spec already sets count against the cap
    if 'chart_look' in spec: used.append('clean')
    if 'refresh' in spec: used.append('refresh')
    if any('heading' in r for r in _rows(spec)): used.append('headings')
    if any('compare' in p for r in _rows(spec) for p in _panels(r)): used.append('markers')
    added = []
    for f in KITS[pat]:
        if len(set(used)) + len(added) >= KIT_CAP: break
        if f in used: continue
        if f == 'headings':
            hs = _headings(spec, b, prof or {})
            if not hs:   # no row takes a heading: the live comparison line goes under the banner title instead
                if _has_role(spec, 'version') and 'subtitle' not in spec:
                    spec['subtitle'] = True; added.append('subtitle')
                continue
            first = True
            for ri, t in hs.items():
                r = _rows(spec)[ri]; r['heading'] = t
                if first and _has_role(spec, 'version'): r['subtitle'] = True
                first = False
            added.append(f)
        elif f == 'clean':
            if any(p.get('type') in BAR_TYPES for r in _rows(spec) for p in _panels(r)):
                spec['chart_look'] = 'clean'; added.append(f)
        elif f == 'markers':
            mp = _marker_panels(spec) if _has_role(spec, 'comparison') else []
            if not mp: continue
            for p, guide in mp:
                p['compare'] = 'markers'
                if guide: p['guide'] = GUIDE_MARKERS
            added.append(f)
    spec['_kit'] = added


def info(spec):
    """the INFO line of the compile (the mockup shows the same in its design line)."""
    b = spec.get('brief') if isinstance(spec.get('brief'), dict) else {}
    if b.get('visual_kit') == 'off': return 'visual kit off (a plain screen, as asked)'
    k = spec.get('_kit')
    if k is None: return None
    if not k and b.get('pattern') == 'user': return 'visual kit: nothing added - the user\'s own layout is built exactly'
    if not k: return 'visual kit: nothing added for pattern %s (its features do not apply to these rows, or the spec sets them)' % b.get('pattern')
    return 'visual kit (pattern %s): %s - say "keep it simple" to build without it' % (b.get('pattern'), ', '.join(WORDS[f] for f in k))
