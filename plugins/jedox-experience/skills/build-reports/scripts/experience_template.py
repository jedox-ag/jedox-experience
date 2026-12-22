#!/usr/bin/env python3
"""Fill a prebuilt Experience report template for the user's live model (1.0.0, 2026-12-14).

  python3 -I experience_template.py list
  python3 -I experience_template.py fill TEMPLATE.json RAW.json OUT_REPORT.json [--profile PROFILE.json] [--ranking RES.json]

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
Sales Planning (1.0.0, 2026-12-14; a cube with Product, Customer and the measure dimension "Sales Planning_measure"):
  @REVENUE @VOLUME @PRICE   the three measures in their load order (revenue, volume, price)
  @PROD_GROUPS   the children of the Product top     @PROD_LINES  their children (the product lines)
  @COUNTRIES     the Customer level under the market area (the countries)
  @LE_ROOT / @LE_BASE / @LE_SHORT / @DB as above
  "{@TOKEN}" inside a text (a title) is replaced by the role's Name: "{@REVENUE} by Month" -> "Net Sales by Month".
  @CUST_AREA     the market area under the Customer top (its only child; the top itself when it has several) - a
     customer tree opened from it does not repeat the same total twice
  @TOP_CUSTOMERS the 15 base customers with the most revenue in the profile's default version and year, largest
     first - a LIVE ranking read (1.0.0, 2026-12-16): without --ranking the fill prints NEXT with the read's args and
     exits 4; save the tool output (raw, or compact {"rows": [[name]], ...}) and run the fill again with --ranking
  "labels": {"@PROD_LINE_SHORT": true} = a short label for every product line on a narrow axis: the words its
     product group's Name already says are dropped ("Ordinary Portland Cement" under "Cement" -> "Ordinary Portland"),
     still over 12 characters -> its last word ("Portland"); two lines that would read the same keep their Names
OPEX Planning (2026-12-16; a cube with the measure dimension "Cost Center_measure"):
  @CC_ROOT / @CC_GROUPS   the Cost Center top and its groups      @CT_ROOT   the Cost Type top
  @CT_PERS / @CT_ADMIN    its two totals in load order (personnel, admin)   @CT_SUBGROUPS  their children
  "_feed": "gapgrid" | "budgetuse" on a custom panel = its feed built from these roles (OPEX Variance, 2026-12-16);
     the panel's "html" next to the template is copied next to the filled report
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
    if any('Sales Planning_measure' in (dims or []) for dims in (raw.get('cubes') or {}).values()):
        return roles_sales(raw)
    if any('Cost Center_measure' in (dims or []) for dims in (raw.get('cubes') or {}).values()):
        return roles_opex(raw)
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


def roles_sales(raw):
    """the roles of an Experience Sales Planning model (build-model section 0, kind sales)."""
    el = raw.get('elements') or {}
    hier = raw.get('hierarchy') or {}
    r = {'@DB': raw.get('database')}
    ms = [n for n, _ in el.get('Sales Planning_measure', [])]
    if len(ms) != 3: stop('the Sales measure dimension holds %d elements, not revenue, volume and price' % len(ms))
    r['@REVENUE'], r['@VOLUME'], r['@PRICE'] = ms
    def top(dim):
        h = hier.get(dim) or {}
        ts = [n for n in h if not any(n in [c for c, _ in kids(h, p)] for p in h)]
        if len(ts) != 1: stop('the %s hierarchy has %d tops (raw.json "hierarchy" needs it)' % (dim, len(ts)))
        return h, ts[0]
    hp, tp = top('Product')
    r['@PROD_TOP'] = tp
    r['@PROD_GROUPS'] = [c for c, _ in kids(hp, tp)]
    r['@PROD_LINES'] = [g for p in r['@PROD_GROUPS'] for g, _ in kids(hp, p)]
    hc, tc = top('Customer')
    areas = [c for c, _ in kids(hc, tc)]
    r['@COUNTRIES'] = [g for a in areas for g, _ in kids(hc, a)]
    if not r['@PROD_GROUPS'] or not r['@PROD_LINES'] or not r['@COUNTRIES']:
        stop('the Product or Customer hierarchy is not Group > Line > Product / Area > Country > Region > Customer')
    les = el.get('Legal Entity', [])
    roots = [n for n, t in les if t == 'c']
    if not roots: stop('no Legal Entity top')
    r['@LE_ROOT'] = roots[0]
    r['@LE_BASE'] = [n for n, t in les if t == 'n']
    r['@REVENUE_LINES'] = []
    ka = kids(hc, tc)
    r['@CUST_AREA'] = ka[0][0] if len(ka) == 1 and ka[0][0] in hc else tc
    r['_cust_top'] = tc
    r['_line_group'] = {g: p for p in r['@PROD_GROUPS'] for g, _ in kids(hp, p)}
    cons = set(hc)
    r['_cust_base'] = [n for n, _ in el.get('Customer', []) if n not in cons]
    r['_cube'] = next(c for c, d in (raw.get('cubes') or {}).items() if 'Sales Planning_measure' in (d or []))
    return r


def roles_opex(raw):
    """the roles of an Experience OPEX Planning model (build-model section 0, kind opex; 2026-12-16): cube Cost Center
    over Version, Month, Cost Center (top > groups > cost centres), Cost Type (top > Personnel / Admin totals >
    subgroups > cost elements) and Cost Center_measure."""
    hier = raw.get('hierarchy') or {}
    r = {'@DB': raw.get('database')}
    def top(dim):
        h = hier.get(dim) or {}
        ts = [n for n in h if not any(n in [c for c, _ in kids(h, p)] for p in h)]
        if len(ts) != 1: stop('the %s hierarchy has %d tops (raw.json "hierarchy" needs it)' % (dim, len(ts)))
        return h, ts[0]
    hc, tc = top('Cost Center')
    r['@CC_ROOT'] = tc
    r['@CC_GROUPS'] = [c for c, _ in kids(hc, tc)]
    ht, tt = top('Cost Type')
    r['@CT_ROOT'] = tt
    tot = [c for c, _ in kids(ht, tt)]
    if len(r['@CC_GROUPS']) < 2 or len(tot) != 2:
        stop('the Cost Center or Cost Type hierarchy is not Top > Groups > Cost Centres / Top > Personnel, Admin > ...')
    r['@CT_PERS'], r['@CT_ADMIN'] = tot
    r['@CT_SUBGROUPS'] = [g for t in tot for g, _ in kids(ht, t)]
    seen = []
    def walk(e):
        if e not in seen: seen.append(e)
        for c, _ in kids(ht, e): walk(c)
    walk(tt)
    r['@CT_ALL'] = seen   # every cost type: the Cost Center Statement's brief reads them all as sums ("Employee Share Save" is no rate)
    r['@CC_FIRST'] = next((c for g in r['@CC_GROUPS'] for c, _ in kids(hc, g) if c not in hc), r['@CC_GROUPS'][0])   # the first cost centre: the Statement's opening selection
    r['_cc_tree'] = [(g, [c for c, _ in kids(hc, g)]) for g in r['@CC_GROUPS']]   # the OPEX Variance grid: groups > cost centres
    r['@LE_BASE'] = []
    r['_opex'] = True
    return r


STOP_WORDS = {'and', '&', 'of', 'the', '-'}


def line_short(r):
    """@PROD_LINE_SHORT: drop the words of the product group's Name, then the last word when still over 12 characters."""
    out = {}
    for ln in r.get('@PROD_LINES', []):
        if len(ln) <= 12: out[ln] = ln; continue
        gw = {w.lower() for w in r['_line_group'].get(ln, '').split()} | STOP_WORDS
        ws = [w for w in ln.split() if w.lower() not in gw] or ln.split()
        t = ' '.join(ws)
        out[ln] = t if len(t) <= 12 else ws[-1]
    if len(set(out.values())) < len(out): out = {e: e for e in out}
    return out


def uses(o, tok):
    return tok in json.dumps(o, ensure_ascii=False)


def ranking_probe(r, prof):
    d = ((prof or {}).get('cubes') or {}).get(r['_cube'], {}).get('defaults') or {}
    ver, yr = d.get('version') or 'Budget', d.get('year')
    pov = [{"dimension": "Version", "elements": [ver]}, {"dimension": "Legal Entity", "elements": [r['@LE_ROOT']]},
           {"dimension": "Product", "elements": [(prof or {}).get('top', {}).get('Product') or r.get('_prod_top') or 'All Products']},
           {"dimension": "Sales Planning_measure", "elements": [r['@REVENUE']]}]
    return {"tool": "reporter_GetCubeDataResponse", "args": {"database": r['@DB'], "cube": r['_cube'], "pov": pov,
            "rows": [{"dimension": "Customer", "elements": r['_cust_base'], "cell_filter": [{"operator": ">", "value": 0}]}],
            "columns": [{"dimension": "Month", "elements": [yr]}],
            "sort": {"by_column": [{"dimension": "Month", "element": yr}], "direction": "desc"}, "limit": 15}}


def read_ranking(path, base):
    o = json.load(open(path, encoding='utf-8'))
    rows = o.get('rows')
    if isinstance(rows, dict): names = [e[0]['name'] for e in rows.get('elements') or []]   # raw tool output
    else: names = [x[0] if isinstance(x, list) else x for x in rows or []]
    vals = o.get('values') or []
    pairs = [(n, (v[0] if isinstance(v, list) else v) or 0) for n, v in zip(names, vals)]
    pairs = [(n, float(v)) for n, v in pairs if n in base and float(v or 0) > 0]
    pairs.sort(key=lambda x: -x[1])
    return [n for n, _ in pairs[:15]]


def short(name):
    if len(name) <= 20: return name
    s = name
    while SUFFIX.search(s): s = SUFFIX.sub('', s).rstrip(' ,')
    return s.split()[-1] if s.split() else name


def fill(o, r):
    if isinstance(o, str):
        if o in r: return r[o]
        return re.sub(r'\{(@[A-Z_]+)\}', lambda m_: r[m_.group(1)] if isinstance(r.get(m_.group(1)), str) else m_.group(0), o)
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
                    if lk == '@PROD_LINE_SHORT':
                        lab.update(line_short(r)); continue
                    if lk == '@LE_SHORT':
                        sh = {e: short(e) for e in r['@LE_BASE']}
                        if len(set(sh.values())) < len(sh): sh = {e: e for e in r['@LE_BASE']}   # two entities would read the same: keep the Names
                        lab.update(sh)
                    else:
                        lab[r.get(lk, lk)] = lv
                out[k] = {a: b for a, b in lab.items() if a != b or a in r['@LE_BASE']}
                if not out[k]: del out[k]
            elif k == 'semantics' and isinstance(v, dict):   # a list token as a key ("@CT_ALL": "sum") = one entry per element
                sem = {}
                for sk, sv in v.items():
                    rv = r.get(sk, sk)
                    for e in (rv if isinstance(rv, list) else [rv]): sem[e] = sv
                out[k] = sem
            elif k == '_feed':   # a custom chart's feed built from the live hierarchy (OPEX Variance, 2026-12-16)
                out['feed'] = build_feed(v, r)
            elif k != '_template':
                out[r.get(k, k)] = fill(v, r)
        return out
    return o


MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def build_feed(kind, r):
    """the feed of a template's own chart (assets next to the template, copied next to the filled report):
      "gapgrid"   cost centres (grouped) x cost subgroups, the version and the comparison per cell, and per cost centre
                  the 12 months of the template's year (the trend; months are pinned, labelled "in <year>")
      "budgetuse" every cost subgroup in the version and the comparison (follows every filter)"""
    if not r.get('_opex'): stop('"_feed" %s is an OPEX Planning chart' % kind)
    cols, M = r['@CT_SUBGROUPS'], r['@CT_ROOT']
    f = [{'tag': 'SER_V', 'label': 'version'}, {'tag': 'SER_C', 'label': 'comparison'}]
    if kind == 'budgetuse':
        for c in cols:
            f += [{'tag': 'GRP', 'caption': {'dim': 'Cost Type', 'element': c}}, {'tag': 'g_v', 'measure': c},
                  {'tag': 'g_c', 'measure': c, 'series': 'comparison'}]
        return f
    if kind != 'gapgrid': stop('unknown "_feed" %s' % kind)
    y = r.get('_year')
    mons = ['%s-%02d' % (y, i) for i in range(1, 13)]
    if not y or any(x not in r.get('_months', set()) for x in mons):
        stop('the Month dimension has no months %s-01 .. %s-12 (the grid trend needs the yyyy-MM naming)' % (y, y))
    f.append({'tag': 'TR_Y', 'text': 'in %s' % y})   # text, not a bare year: a digits-only text reads as a typed number
    f += [{'tag': 'MON', 'text': x} for x in MONTHS]
    f += [{'tag': 'COL', 'caption': {'dim': 'Cost Type', 'element': c}} for c in cols]
    for g, ccs in r['_cc_tree']:
        f.append({'tag': 'GRP', 'caption': {'dim': 'Cost Center', 'element': g}})   # the chart sums its cost centres
        for cc in ccs:
            f.append({'tag': 'CC', 'caption': {'dim': 'Cost Center', 'element': cc}})
            for c in cols:
                f += [{'tag': 'x_v', 'measure': c, 'at': {'Cost Center': cc}},
                      {'tag': 'x_c', 'measure': c, 'series': 'comparison', 'at': {'Cost Center': cc}}]
            for mo in mons:
                f += [{'tag': 't_v', 'measure': M, 'at': {'Cost Center': cc, 'Month': mo}},
                      {'tag': 't_c', 'measure': M, 'series': 'comparison', 'at': {'Cost Center': cc, 'Month': mo}}]
    if len(f) > 600: stop('the grid feed has %d items (more than 600: too many cost centres for one chart)' % len(f))
    return f


def copy_assets(o, tpl_dir, out_dir):
    """a custom panel's "html" that sits next to the template is copied next to the filled report."""
    import shutil
    if isinstance(o, dict):
        h = o.get('html')
        if o.get('type') == 'custom' and isinstance(h, str) and not os.path.isabs(h) and os.path.exists(os.path.join(tpl_dir, h)):
            shutil.copyfile(os.path.join(tpl_dir, h), os.path.join(out_dir, h))
        for v in o.values(): copy_assets(v, tpl_dir, out_dir)
    elif isinstance(o, list):
        for v in o: copy_assets(v, tpl_dir, out_dir)


def main(a):
    if a[:1] == ['list']:
        for root, _, fs in os.walk(TPL_DIR):
            for f in sorted(fs):
                if f.endswith('.report.json'):
                    t = json.load(open(os.path.join(root, f), encoding='utf-8'))
                    print('%-40s %s' % (os.path.relpath(os.path.join(root, f), TPL_DIR), (t.get('_template') or {}).get('shows', '')))
        return 0
    opt = {}
    while len(a) > 4 and a[-2] in ('--profile', '--ranking'):
        opt[a[-2]] = a[-1]; a = a[:-2]
    if len(a) != 4 or a[0] != 'fill':
        print(__doc__); return 2
    tpl = json.load(open(a[1], encoding='utf-8'))
    raw = json.load(open(a[2], encoding='utf-8'))
    r = roles(raw)
    if uses(tpl, '@TOP_CUSTOMERS'):
        if '--ranking' not in opt or not os.path.exists(opt['--ranking']):
            prof = json.load(open(opt['--profile'], encoding='utf-8')) if opt.get('--profile') else None
            if not prof: stop('@TOP_CUSTOMERS needs --profile PROFILE.json (the default version and year of the ranking)')
            print('NEXT: run this ONE read live and save its output as the --ranking file, then run the fill again:')
            print(json.dumps(ranking_probe(r, prof), ensure_ascii=False))
            return 4
        r['@TOP_CUSTOMERS'] = read_ranking(opt['--ranking'], set(r['_cust_base']))
        if len(r['@TOP_CUSTOMERS']) < 2: stop('the ranking read holds fewer than 2 customers with revenue')
    tf = next((f_ for f_ in tpl.get('filters') or [] if f_.get('role') == 'time'), {})
    r['_year'] = str(tf.get('default') or '')[:4]
    r['_months'] = {e[0] if isinstance(e, list) else e for e in (raw.get('elements') or {}).get('Month') or []}
    out = fill(tpl, r)
    json.dump(out, open(a[3], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    copy_assets(out, os.path.dirname(os.path.abspath(a[1])), os.path.dirname(os.path.abspath(a[3])))
    print('TEMPLATE: %s -> %s (database %s; entities %d, %s)' % (
        os.path.basename(a[1]), a[3], r['@DB'], len(r['@LE_BASE']),
        ('product lines %d, countries %d' % (len(r['@PROD_LINES']), len(r['@COUNTRIES']))) if '@PROD_LINES' in r else
        ('cost-centre groups %d, cost subgroups %d' % (len(r['@CC_GROUPS']), len(r['@CT_SUBGROUPS']))) if r.get('_opex') else 'revenue lines %d' % len(r['@REVENUE_LINES'])))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
