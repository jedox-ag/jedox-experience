#!/usr/bin/env python3
"""Fill a prebuilt Experience report template for the user's live model (1.0.0, 2026-12-14).

  python3 -I experience_template.py list
  python3 -I experience_template.py fill TEMPLATE.json RAW.json OUT_REPORT.json

Why: the Experience models (P&L, OPEX, Sales Planning) always have the same structure, but every prospect's file
renames the legal entities and the posting accounts. A template keeps the approved design (brief, filters, KPI row,
rows, layouts, labels) and names every company-specific element by its ROLE; this script reads the roles from the
model's own hierarchy (RAW.json "hierarchy", the consolidation weights) and writes a normal report.json for
wss_compile.py - no design round, no mockup redraw beyond the check.

Tokens (strings in the template; a token alone in a list expands to the list):
  @DB            the database                      @LE_ROOT     the Legal Entity top
  @LE_BASE       the legal entities (list)         @REVENUE_LINES / @COGS_LINES / @OPEX_LINES  the lines (list)
  @PBT @EBIT @EBITDA @GP @REVENUE @COGS @OPEX @DA @FIN   the P&L steps, found by their weights:
     top > PBT (+1 consolidated) ; PBT > EBIT (+1) and FIN (-1) ; EBIT > EBITDA (+1) and DA (-1) ;
     EBITDA > GP (+1) and OPEX (-1) ; GP > REVENUE (+1) and COGS (-1)
  "labels": {"@LE_SHORT": true} on a panel = a short label for every legal entity (its last word when the Name is
     longer than 20 characters, legal suffixes removed: "Cemex Construction Materials Florida, LLC" -> "Florida").
Exit 3 with a STOP line when a role cannot be found (the model is not an Experience P&L model): design the report
as usual then.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TPL_DIR = os.path.join(HERE, '..', 'references', 'experience-templates')
SUFFIX = re.compile(r'(?i)[,\s]+(llc|inc\.?|ltd\.?|limited|gmbh|ag|sa|s\.a\.|plc|bv|b\.v\.|co\.?|corp\.?|corporation|s\.r\.l\.|srl|spa|s\.p\.a\.|oy|ab|as|nv|kg|se)$')


def stop(msg):
    print('STOP: %s - design this report as usual (Build, steps 1-10)' % msg)
    sys.exit(3)


def kids(h, parent):
    return [(c[0], c[1] if len(c) > 1 else 1) for c in (h.get(parent) or {}).get('children') or []]


def pick(h, parent, w, cons, els_c):
    """the child of parent with weight w, consolidated (cons True) or not."""
    hit = [c for c, wt in kids(h, parent) if float(wt) == w and ((c in els_c) == cons)]
    return hit[0] if len(hit) == 1 else None


def roles(raw):
    el = raw.get('elements') or {}
    hier = raw.get('hierarchy') or {}
    acc = next((d for d in hier if re.search(r'(?i)account', d)), None)
    le = next((d for d in el if re.search(r'(?i)legal entity|entity|company', d)), None)
    if not acc or not le: stop('no account hierarchy or legal entity dimension in raw.json')
    h = hier[acc]
    cons = {n for n, t in el.get(acc, []) if t == 'c'}
    tops = [n for n in h if not any(n in [c for c, _ in kids(h, p)] for p in h)]
    if len(tops) != 1: stop('the %s hierarchy has %d tops' % (acc, len(tops)))
    r = {}
    top = tops[0]
    k0 = kids(h, top)
    r['@PBT'] = k0[0][0] if len(k0) == 1 else top
    r['@EBIT'] = pick(h, r['@PBT'], 1, True, cons); r['@FIN'] = pick(h, r['@PBT'], -1, False, cons)
    if r['@EBIT']: r['@EBITDA'] = pick(h, r['@EBIT'], 1, True, cons); r['@DA'] = pick(h, r['@EBIT'], -1, False, cons)
    if r.get('@EBITDA'): r['@GP'] = pick(h, r['@EBITDA'], 1, True, cons); r['@OPEX'] = pick(h, r['@EBITDA'], -1, True, cons)
    if r.get('@GP'): r['@REVENUE'] = pick(h, r['@GP'], 1, True, cons); r['@COGS'] = pick(h, r['@GP'], -1, True, cons)
    for k in ('@PBT', '@EBIT', '@FIN', '@EBITDA', '@DA', '@GP', '@OPEX', '@REVENUE', '@COGS'):
        if not r.get(k): stop('the P&L step %s was not found by its weight in %s' % (k[1:], acc))
    r['@REVENUE_LINES'] = [c for c, _ in kids(h, r['@REVENUE'])]
    r['@COGS_LINES'] = [c for c, _ in kids(h, r['@COGS'])]
    r['@OPEX_LINES'] = [c for c, _ in kids(h, r['@OPEX'])]
    les = el.get(le, [])
    roots = [n for n, t in les if t == 'c']
    if not roots: stop('no Legal Entity top')
    r['@LE_ROOT'] = roots[0]
    r['@LE_BASE'] = [n for n, t in les if t == 'n']
    r['@DB'] = raw.get('database')
    return r


def short(name):
    if len(name) <= 20: return name
    s = name
    while SUFFIX.search(s): s = SUFFIX.sub('', s).rstrip(' ,')
    return s.split()[-1] if s.split() else name


def fill(o, r):
    if isinstance(o, str): return r.get(o, o)
    if isinstance(o, list):
        out = []
        for x in o:
            v = fill(x, r)
            if isinstance(x, str) and isinstance(v, list): out.extend(v)
            else: out.append(v)
        return out
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            if k == 'labels' and isinstance(v, dict):
                lab = {}
                for lk, lv in v.items():
                    if lk == '@LE_SHORT':
                        sh = {e: short(e) for e in r['@LE_BASE']}
                        if len(set(sh.values())) < len(sh): sh = {e: e for e in r['@LE_BASE']}   # two entities would read the same: keep the Names
                        lab.update(sh)
                    else:
                        lab[r.get(lk, lk)] = lv
                out[k] = {a: b for a, b in lab.items() if a != b or a in r['@LE_BASE']}
            elif k != '_template':
                out[r.get(k, k)] = fill(v, r)
        return out
    return o


def main(a):
    if a[:1] == ['list']:
        for root, _, fs in os.walk(TPL_DIR):
            for f in sorted(fs):
                if f.endswith('.report.json'):
                    t = json.load(open(os.path.join(root, f), encoding='utf-8'))
                    print('%-40s %s' % (os.path.relpath(os.path.join(root, f), TPL_DIR), (t.get('_template') or {}).get('shows', '')))
        return 0
    if len(a) != 4 or a[0] != 'fill':
        print(__doc__); return 2
    tpl = json.load(open(a[1], encoding='utf-8'))
    raw = json.load(open(a[2], encoding='utf-8'))
    r = roles(raw)
    out = fill(tpl, r)
    json.dump(out, open(a[3], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('TEMPLATE: %s -> %s (database %s; entities %d, revenue lines %d)' % (
        os.path.basename(a[1]), a[3], r['@DB'], len(r['@LE_BASE']), len(r['@REVENUE_LINES'])))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
