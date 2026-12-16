#!/usr/bin/env python3
"""Restyle proof: every cell of the ORIGINAL report (value or formula) is still there unchanged in the restyled one,
every element (ComboBox, KPI, chart, frame, widget, Button, DynaRange ...) and every defined name still exists, and every
sheet is kept. Read-only. Run it on every restyle before delivery: it must report 0 changed.

  python3 -I wss_preserve.py ORIGINAL.wss RESTYLED.wss [--allow "Sheet!A1,Sheet!B2:B9"] [--skip "Sheet|Other sheet"]

--allow   cells the user agreed to change (listed, not counted) - their value, formula and cell lock.
--allow-element "Sheet!Name,..."  elements whose bindings the user agreed to change (e.g. one button's action).
--allow-name "rngA,rngB"  defined names whose target the user agreed to change.
Elements are compared by what they DO (data source, target variable, ViewXML, actions, texts, visibility rules, a
chart's source range, the range a frame shows, the element lock); keys that only set the look or position (size, style,
zindex, anchor, chart look) may change.
3.0.0 review: also compared - every defined name's TARGET (not only that it exists), every cell's LOCK (its cell style's
protection: an input cell that became locked, or a locked cell that became an input, is CHANGED) and the conditional
formats that unlock cells (the planning lock: same ranges, same formulas).
--skip    sheets the restyle may rebuild completely (e.g. the canvas sheet when only its grid is redrawn) - say so.
A cube read the restyle wrapped in N() / &"" counts as CHANGED (2026-11-23: a wrapped read hides the cell from Jedox -
no data insights, drill-through, drill by or write-back; reads stay the bare formula, the cell lock protects them).
Exit code 1 when anything changed or went missing.
"""
import html, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wss_layout as L  # noqa: E402


def cells(sh, ss):
    out = {}
    for m in re.finditer(r'<c ([^>]*?)(?:/>|>(.*?)</c>)', sh.xml, re.S):
        a, body = m.group(1), m.group(2) or ''
        ref = re.search(r'\br="([A-Z]+\d+)"', a)
        if not ref: continue
        f = re.search(r'<f[^>]*>(.*?)</f>', body, re.S)
        v = re.search(r'<v>(.*?)</v>', body, re.S)
        if f and f.group(1).strip():
            out[ref.group(1)] = ('f', html.unescape(f.group(1)).strip())
        elif v and v.group(1) != '':
            val = v.group(1)
            if re.search(r'\bt="s"', a):
                try: val = ss[int(val)]
                except (ValueError, IndexError): pass
            out[ref.group(1)] = ('v', html.unescape(val))
    return out


def shared(z):
    if 'xl/sharedStrings.xml' not in z.namelist(): return []
    x = z.read('xl/sharedStrings.xml').decode('utf8')
    return [html.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>', si, re.S))) for si in re.findall(r'<si>(.*?)</si>|<si/>', x, re.S)]


def names(book):
    return set(re.findall(r'<definedName [^>]*name="([^"]+)"', book['wb']))


def name_targets(book):
    """{name (+ @localSheetId for a sheet-local name): target} - quotes around sheet names do not count as a change."""
    out = {}
    for m in re.finditer(r'<definedName ([^>]*?)(?:/>|>(.*?)</definedName>)', book['wb'], re.S):
        n = re.search(r'\bname="([^"]+)"', m.group(1))
        if not n: continue
        ls = re.search(r'\blocalSheetId="(\d+)"', m.group(1))
        out[html.unescape(n.group(1)) + ('@' + ls.group(1) if ls else '')] = html.unescape(m.group(2) or '').strip().replace("'", '')
    return out


def xf_locks(styles):
    """[locked?] per cellXfs index: a cell style is locked unless its <protection> says locked="false" / "0"."""
    cx = re.search(r'<cellXfs[^>]*>(.*?)</cellXfs>', styles or '', re.S)
    return [not re.search(r'<protection[^>]*\blocked="(?:false|0)"', m.group(0))
            for m in re.finditer(r'<xf\b[^>]*?(?:/>|>.*?</xf>)', cx.group(1) if cx else '', re.S)]


def cell_locks(sh, locks):
    """{ref: locked?} for every <c> of the sheet (a cell without s= has style 0)."""
    out = {}
    for m in re.finditer(r'<c ([^>]*?)(?:/>|>)', sh.xml):
        ref = re.search(r'\br="([A-Z]+\d+)"', m.group(1))
        if not ref: continue
        s = int((re.search(r'\bs="(\d+)"', m.group(1)) or [0, 0])[1])
        out[ref.group(1)] = locks[s] if s < len(locks) else True
    return out


def unlock_rules(sh, styles):
    """the conditional formats that UNLOCK cells (a dxf with <protection locked="false"/> - the planning lock) or, in
    the static input look (12-07), LOCK them (locked="true", marked "lock:" before the first formula):
    {(sqref, (formula, ...))}."""
    dx = re.search(r'<dxfs[^>]*>(.*?)</dxfs>', styles or '', re.S)
    dl = re.findall(r'<dxf>.*?</dxf>|<dxf/>', dx.group(1) if dx else '', re.S)
    opens = [bool(re.search(r'<protection[^>]*\blocked="(?:false|0)"', d)) for d in dl]
    locks = [bool(re.search(r'<protection[^>]*\blocked="(?:true|1)"', d)) for d in dl]
    out = set()
    for cf in re.finditer(r'<conditionalFormatting\b[^>]*\bsqref="([^"]*)"[^>]*>(.*?)</conditionalFormatting>', sh.xml, re.S):
        for r in re.finditer(r'<cfRule\b([^>]*)>(.*?)</cfRule>', cf.group(2), re.S):
            di = re.search(r'\bdxfId="(\d+)"', r.group(1))
            if di and int(di.group(1)) < len(opens) and opens[int(di.group(1))]:
                out.add((cf.group(1), tuple(html.unescape(f).strip() for f in re.findall(r'<formula>(.*?)</formula>', r.group(2), re.S))))
            elif di and int(di.group(1)) < len(locks) and locks[int(di.group(1))]:
                out.add((cf.group(1), tuple('lock: ' * (k == 0) + html.unescape(f).strip() for k, f in enumerate(re.findall(r'<formula>(.*?)</formula>', r.group(2), re.S)))))
    return out


def chart_source(v):
    """a dchart's data source inside its `props` (SourceData.General: Source and SourceType) - what the chart reads."""
    import json as _j
    try: g = ((_j.loads(v) or {}).get('SourceData') or {}).get('General') or {}
    except (ValueError, AttributeError): return None
    return (g.get('Source'), g.get('SourceType'))


def allowed(spec):
    out = set()
    for part in [x.strip() for x in (spec or '').split(',') if x.strip()]:
        sh, _, rng = part.rpartition('!')
        r = L.parse_range(rng)
        if not r: continue
        for c in range(r[1], r[3] + 1):
            for rr in range(r[2], r[4] + 1): out.add((sh.strip("'"), '%s%d' % (L.colname(c), rr)))
    return out


LOOK = {'size', 'zindex', 'style', 'lctn', 'pos_offsets', 'grid', 'ui', 'props', 'diff_hc_conf', 'display', 'clpb'}
# keys that only say how an element looks or where it sits - a restyle may change them; everything else (dsrc, trgt,
# ViewXML, events, macros, texts, visibility rules, the element lock ...) is what the element does and must stay.
# Two LOOK keys carry a binding, compared on their own in main(): a chart's `props` hold its source range, and a
# frame's `lctn` is the sheet range it shows (for every other element `lctn` is only its anchor).


def _same_data(a, b):
    """a ComboBox / Label `data` blob may change only in look keys (label position, colours); compare the rest."""
    import json as _j
    try: da, db = _j.loads(a), _j.loads(b)
    except ValueError: return a == b
    drop = ('label_pos', 'label_visible', 'color', 'font')
    return {k: v for k, v in da.items() if k not in drop} == {k: v for k, v in db.items() if k not in drop}


def main(a):
    if len(a) < 2 or a[0] in ('-h', '--help'): print(__doc__); return 0
    za, zb = zipfile.ZipFile(a[0]), zipfile.ZipFile(a[1])
    A, B = L.load_book(za), L.load_book(zb)
    sa, sb = shared(za), shared(zb)
    ok = allowed(a[a.index('--allow') + 1]) if '--allow' in a else set()
    ok_el = {tuple(x.split('!', 1)) for x in ((a[a.index('--allow-element') + 1]).split(',') if '--allow-element' in a else []) if '!' in x}
    skip = set(a[a.index('--skip') + 1].split('|')) if '--skip' in a else set()
    changed, missing, agreed, total = [], [], [], 0
    for sn, sh in A['sheets'].items():
        if sn in skip: continue
        if sn not in B['sheets']:
            missing.append('sheet %s' % sn); continue
        ca, cb = cells(sh, sa), cells(B['sheets'][sn], sb)
        for ref, (k, v) in ca.items():
            total += 1
            k2, v2 = cb.get(ref, ('', ''))
            if (k, v) == (k2, v2): continue
            if (sn, ref) in ok: agreed.append('%s!%s' % (sn, ref)); continue
            changed.append('%s!%s: %s -> %s' % (sn, ref, (v[:60] or "''"), (v2[:60] or 'empty')))
        ea = {L.el_name(p): p for _, p in sh.elements if L.el_name(p)}
        eb = {L.el_name(p): p for _, p in B['sheets'][sn].elements if L.el_name(p)}
        for e in sorted(set(ea) - set(eb)): missing.append('element %s on %s' % (e, sn))
        for e in sorted(set(ea) & set(eb)):          # what an element DOES: its bindings, actions, texts, rules
            pa, pb = ea[e], eb[e]
            for k in sorted(set(pa) | set(pb)):
                if k in LOOK or k.startswith('visibility_') and k in pa and k in pb and pa[k] == pb[k]: continue
                if pa.get(k) != pb.get(k):
                    if (sn, e) in ok_el: agreed.append('%s!%s.%s' % (sn, e, k)); continue
                    va, vb = str(pa.get(k) or "''"), str(pb.get(k) or 'gone')
                    if k == 'data' and _same_data(va, vb): continue
                    changed.append('%s!%s binding %s: %s -> %s' % (sn, e, k, va[:50], vb[:50]))
            # the two LOOK keys that carry a binding (3.0.0 review): a chart's source range, the range a frame shows
            what = []
            if pa.get('type') == 'dchart' or pa.get('dchart_name'):
                sa_, sb_ = chart_source(pa.get('props') or ''), chart_source(pb.get('props') or '')
                if sa_ != sb_: what.append(('chart source', sa_ and sa_[0], sb_ and sb_[0]))
            if pa.get('type') == 'frame' and pa.get('lctn') != pb.get('lctn'):
                what.append(('frame range', pa.get('lctn'), pb.get('lctn')))
            for w_, va, vb in what:
                if (sn, e) in ok_el: agreed.append('%s!%s.%s' % (sn, e, w_)); continue
                changed.append('%s!%s %s: %s -> %s' % (sn, e, w_, str(va or "''")[:50], str(vb or 'gone')[:50]))
        # cell locks (3.0.0 review): an input cell must stay an input, a locked cell locked - by its cell style and by the
        # conditional formats that unlock cells (the planning lock)
        la, lb = cell_locks(sh, xf_locks(A.get('styles'))), cell_locks(B['sheets'][sn], xf_locks(B.get('styles')))
        d0a, d0b = (xf_locks(A.get('styles')) or [True])[0], (xf_locks(B.get('styles')) or [True])[0]
        for ref in sorted(set(la) | set(lb), key=lambda r: (len(r), r)):
            x, y = la.get(ref, d0a), lb.get(ref, d0b)
            if x == y: continue
            if (sn, ref) in ok: agreed.append('%s!%s lock' % (sn, ref)); continue
            changed.append('%s!%s cell lock: %s -> %s' % (sn, ref, 'locked' if x else 'input', 'locked' if y else 'input'))
        ua, ub = unlock_rules(sh, A.get('styles')), unlock_rules(B['sheets'][sn], B.get('styles'))
        for q in sorted(ua - ub): changed.append('%s unlock rule %s gone or changed: %s' % (sn, q[0], ' | '.join(q[1])[:80]))
        for q in sorted(ub - ua): changed.append('%s unlock rule %s added: %s' % (sn, q[0], ' | '.join(q[1])[:80]))
    for n in sorted(names(A) - names(B)): missing.append('defined name %s' % n)
    ok_nm = set(x.strip() for x in a[a.index('--allow-name') + 1].split(',')) if '--allow-name' in a else set()
    ta, tb = name_targets(A), name_targets(B)
    for n in sorted(set(ta) & set(tb)):
        if ta[n] == tb[n]: continue
        if n.split('@')[0] in ok_nm: agreed.append('name %s' % n); continue
        changed.append('defined name %s target: %s -> %s' % (n, ta[n][:60] or "''", tb[n][:60] or 'empty'))
    print('original cells checked: %d · changed: %d · missing: %d%s' % (total, len(changed), len(missing),
          (' · skipped sheets: %s' % ', '.join(sorted(skip))) if skip else ''))
    for x in changed[:25]: print('  CHANGED ' + x)
    if len(changed) > 25: print('  … %d more' % (len(changed) - 25))
    for x in missing: print('  MISSING ' + x)
    if agreed: print('  changed as agreed with the user: %d (%s)' % (len(agreed), ', '.join(agreed[:6])))
    print('RESULT %s' % ('OK - nothing of the original changed or went missing' if not changed and not missing else 'NOT PRESERVED'))
    return 1 if changed or missing else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
