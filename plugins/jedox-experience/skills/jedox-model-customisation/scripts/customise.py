#!/usr/bin/env python3
"""Customise the Sales Planning 2024-2026 workbook for a company.

Two commands:
  template <source.xlsx> <mapping.json>
      Checks the source matches the template and writes a mapping skeleton
      with every name to replace and its context (parent, row counts).
  apply <source.xlsx> <mapping.json> <out_dir> [--company NAME]
      Validates the filled mapping, rewrites the names, checks the result and
      writes '<source stem> - <Company>.xlsx' plus '<...> - Mapping.md'.
      Exit code 0 = PASS, 1 = a check failed (no workbook written), 2 = usage.

Only names change. Values, rows, columns, headers, versions, months and the
hierarchy shape stay identical. Product elements (Product 01, Product
subgroup 1, Product group 1) are renamed to the new names; NameEN carries the
same name; SKU IDs change; group/subgroup IDs stay.
"""
import json, re, sys, os
from collections import OrderedDict, Counter, defaultdict

try:
    import openpyxl
except ImportError:
    sys.exit("ERROR openpyxl missing: install openpyxl in the Python environment running this script")

HEADERS = ['Month[DATE,yyyy-MM]', 'Version[B]', 'Legal Entity[B]', 'ID[ATTR,3,Product]', 'Product[3]',
           'NameEN[ATTR,3,Product]', 'Parent Product 2[2,Product]', 'ID[ATTR,2,Product]', 'NameEN[ATTR,2,Product]',
           'Parent Product 1[1,Product]', 'ID[ATTR,1,Product]', 'NameEN[ATTR,1,Product]', 'ID[ATTR,4,Customer]',
           'Customer[4]', 'Parent Customer 3[3,Customer]', 'Parent Customer 2[2,Customer]',
           'Parent Customer 1[1,Customer]', 'SalesPlanningMeasure[B]', 'Value[MES]']
C = {h: i for i, h in enumerate(HEADERS)}
MONTH, VERSION, LE = 0, 1, 2
P_ID, P_CODE, P_NAME, SG_CODE, SG_ID, SG_NAME, G_CODE, G_ID, G_NAME = 3, 4, 5, 6, 7, 8, 9, 10, 11
CU_ID, CU, REG, CTRY, ROOT, MEAS, VAL = 12, 13, 14, 15, 16, 17, 18
MEASURE_ROLES = OrderedDict([('Gross Revenue', 'revenue'), ('Units', 'volume'), ('Unit Price', 'price')])

BAD_CHARS = set(';"\'[]|\t\r\n\\') | {chr(i) for i in range(32)}
MAX_LEN = 80


def fail(msgs):
    for m in msgs:
        print('ERROR', m)
    print('RESULT FAIL (%d errors) - no workbook written' % len(msgs))
    sys.exit(1)


def load(path, *, read_only=False):
    wb = openpyxl.load_workbook(path, read_only=read_only)
    if len(wb.sheetnames) != 1:
        fail(['source must have exactly 1 sheet, found %s' % wb.sheetnames])
    ws = wb[wb.sheetnames[0]]
    worksheet_rows = ws.iter_rows(values_only=True)
    hdr = list(next(worksheet_rows, ()))
    if hdr != HEADERS:
        fail(['header row does not match the Sales Planning template', 'found: %s' % hdr])
    rows = [list(r) for r in worksheet_rows]
    rows = [r for r in rows if any(v is not None for v in r)]
    errs = []
    for n, r in enumerate(rows, start=2):
        if any(v is None or (isinstance(v, str) and not v.strip()) for v in r):
            errs.append('row %d has an empty cell' % n)
            if len(errs) > 5:
                break
    if errs:
        fail(errs)
    if read_only:
        wb.close()
    return wb, ws, rows


def profile(rows):
    """Everything the mapping has to cover, with its context."""
    p = {}
    p['legal_entities'] = Counter(r[LE] for r in rows)
    p['measures'] = Counter(r[MEAS] for r in rows)
    prod = OrderedDict()
    for r in rows:
        prod.setdefault(r[P_CODE], (r[P_NAME], r[P_ID], r[SG_CODE]))
    sg = OrderedDict()
    for r in rows:
        sg.setdefault(r[SG_CODE], (r[SG_NAME], r[G_CODE]))
    grp = OrderedDict()
    for r in rows:
        grp.setdefault(r[G_CODE], r[G_NAME])
    cust = OrderedDict()
    for r in rows:
        cust.setdefault(r[CU], (r[REG], r[CU_ID]))
    reg = OrderedDict()
    for r in rows:
        reg.setdefault(r[REG], r[CTRY])
    ctry = OrderedDict()
    for r in rows:
        ctry.setdefault(r[CTRY], r[ROOT])
    roots = sorted({r[ROOT] for r in rows})
    p.update(products=prod, subgroups=sg, groups=grp, customers=cust, regions=reg, countries=ctry, roots=roots)
    # parent consistency in the source
    errs = []
    for key, child, par in (('product', P_CODE, SG_CODE), ('subgroup', SG_CODE, G_CODE), ('customer', CU, REG),
                            ('region', REG, CTRY), ('country', CTRY, ROOT)):
        d = defaultdict(set)
        for r in rows:
            d[r[child]].add(r[par])
        bad = [k for k, v in d.items() if len(v) > 1]
        if bad:
            errs.append('source %s with more than one parent: %s' % (key, bad[:5]))
    if set(p['measures']) != set(MEASURE_ROLES):
        errs.append('source measures %s, expected %s' % (sorted(p['measures']), list(MEASURE_ROLES)))
    if errs:
        fail(errs)
    return p


def cmd_template(src, out):
    _, _, rows = load(src, read_only=True)
    p = profile(rows)
    cust_count = Counter(p['customers'][c][0] for c in p['customers'])
    reg_by_ctry = defaultdict(list)
    for rg, ct in p['regions'].items():
        reg_by_ctry[ct].append(rg)
    cust_by_ctry = Counter(p['regions'][p['customers'][c][0]] for c in p['customers'])
    m = OrderedDict()
    m['company'] = ''
    m['_notes'] = ('Fill every "new*" field. Keep order and count. Countries are sorted by customer count: '
                   'the company\'s biggest market goes first. Customers must plausibly sit in their new region.')
    m['measures'] = [OrderedDict(old=k, role=v, new='') for k, v in MEASURE_ROLES.items()]
    m['legal_entities'] = [OrderedDict(old=k, rows=v, new='') for k, v in p['legal_entities'].most_common()]
    m['root'] = OrderedDict(old=p['roots'][0], new='')
    m['countries'] = [OrderedDict(old=c, customers=cust_by_ctry[c], regions=len(reg_by_ctry[c]), new='')
                      for c, _ in cust_by_ctry.most_common()]
    m['regions'] = [OrderedDict(old=rg, country=ct, customers=cust_count[rg], new='')
                    for c, _ in cust_by_ctry.most_common() for rg, ct in p['regions'].items() if ct == c]
    order = {rg['old']: i for i, rg in enumerate(m['regions'])}
    m['customers'] = [OrderedDict(old=c, region=v[0], new='')
                      for c, v in sorted(p['customers'].items(), key=lambda kv: order[kv[1][0]])]
    m['product_groups'] = [OrderedDict(code=k, old_name=v, new_name='') for k, v in p['groups'].items()]
    m['product_subgroups'] = [OrderedDict(code=k, group=v[1], old_name=v[0], new_name='')
                              for k, v in p['subgroups'].items()]
    m['products'] = [OrderedDict(code=k, subgroup=v[2], old_name=v[0], old_id=v[1], new_name='', new_id='')
                     for k, v in sorted(p['products'].items())]
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(m, f, indent=1, ensure_ascii=False)
    print('OK template written: %s' % out)
    print('slots: %d measures, %d legal entities, 1 root, %d countries, %d regions, %d customers, '
          '%d groups, %d subgroups, %d products' % (len(m['measures']), len(m['legal_entities']), len(m['countries']),
                                                   len(m['regions']), len(m['customers']), len(m['product_groups']),
                                                   len(m['product_subgroups']), len(m['products'])))


def check_name(label, v, errs, max_len=MAX_LEN):
    if not isinstance(v, str) or not v:
        errs.append('%s: empty' % label); return
    if v != v.strip() or '  ' in v:
        errs.append('%s: leading/trailing/double spaces in %r' % (label, v))
    if len(v) > max_len:
        errs.append('%s: longer than %d chars: %r' % (label, max_len, v))
    bad = sorted({ch for ch in v if ch in BAD_CHARS})
    if bad:
        errs.append('%s: forbidden characters %s in %r (no ; " \' [ ] | \\)' % (label, bad, v))
    if v[0] in '=+-@#~':
        errs.append('%s: must not start with %r: %r' % (label, v[0], v))
    if re.fullmatch(r'[\d.,\s-]+', v):
        errs.append('%s: must not be only digits/date-like: %r' % (label, v))


def build_maps(m, p):
    errs = []

    def pairs(section, oldk, newk, expected):
        items = m.get(section)
        if not isinstance(items, list):
            errs.append('%s: missing list' % section); return {}
        got = [it.get(oldk) for it in items]
        if sorted(map(str, got)) != sorted(map(str, expected)):
            errs.append('%s: old keys do not match the source (missing %s, unknown %s)' % (
                section, sorted(set(map(str, expected)) - set(map(str, got))),
                sorted(set(map(str, got)) - set(map(str, expected)))))
        out = {}
        for it in items:
            v = it.get(newk)
            v = v.strip() if isinstance(v, str) else v
            check_name('%s %r' % (section, it.get(oldk)), v, errs)
            out[it.get(oldk)] = v
        return out

    mp = {}
    mp['measures'] = pairs('measures', 'old', 'new', list(MEASURE_ROLES))
    mp['le'] = pairs('legal_entities', 'old', 'new', list(p['legal_entities']))
    root = m.get('root') or {}
    if root.get('old') != p['roots'][0]:
        errs.append('root: old must be %r' % p['roots'][0])
    rv = (root.get('new') or '').strip()
    check_name('root', rv, errs)
    mp['root'] = {p['roots'][0]: rv}
    mp['ctry'] = pairs('countries', 'old', 'new', list(p['countries']))
    mp['reg'] = pairs('regions', 'old', 'new', list(p['regions']))
    mp['cust'] = pairs('customers', 'old', 'new', list(p['customers']))
    mp['grp'] = pairs('product_groups', 'code', 'new_name', list(p['groups']))
    mp['sg'] = pairs('product_subgroups', 'code', 'new_name', list(p['subgroups']))
    mp['prod'] = pairs('products', 'code', 'new_name', list(p['products']))
    pid = {}
    for it in m.get('products') or []:
        v = it.get('new_id')
        v = v.strip() if isinstance(v, str) else v
        check_name('product id %r' % it.get('code'), v, errs, 40)
        if isinstance(v, str) and ' ' in v:
            errs.append('product id %r: no spaces in an ID: %r' % (it.get('code'), v))
        pid[it.get('code')] = v
    mp['pid'] = pid

    def uniq(label, values):
        d = [k for k, n in Counter(x.casefold() for x in values if isinstance(x, str)).items() if n > 1]
        if d:
            errs.append('%s: duplicate names (case-insensitive): %s' % (label, d))
    uniq('measures', mp['measures'].values())
    uniq('legal entities', mp['le'].values())
    # Customer dimension: every element name unique across root, countries, regions, customers
    uniq('Customer dimension (root+countries+regions+customers)',
         list(mp['root'].values()) + list(mp['ctry'].values()) + list(mp['reg'].values()) + list(mp['cust'].values()))
    uniq('product NameEN (groups+subgroups+products)',
         list(mp['grp'].values()) + list(mp['sg'].values()) + list(mp['prod'].values()))
    uniq('product IDs', mp['pid'].values())
    # new names must not collide with an untouched code of the same dimension
    codes = {x.casefold() for x in list(mp['prod'].values()) + list(mp['sg'].values()) + list(mp['grp'].values())
             if isinstance(x, str)}
    hit = [v for v in mp['pid'].values() if isinstance(v, str) and v.casefold() in codes]
    if hit:
        errs.append('product IDs equal a product element name: %s' % hit)
    # names that did not change
    same = []
    for key in ('le', 'ctry', 'reg', 'cust', 'grp', 'sg', 'prod'):
        # countries and regions may stay when the company really sells there
        same += [k for k, v in mp[key].items() if key in ('le', 'cust') and k == v]
    same += [k for k, v in mp['measures'].items() if k == v]
    if rv == p['roots'][0]:
        same.append(rv)
    if same:
        errs.append('names left unchanged: %s' % same)
    if errs:
        fail(errs)
    return mp


def customer_ids(p, mp):
    """Keep source IDs; any ID shared by two customers gets a new unique one."""
    ids = OrderedDict((c, v[1]) for c, v in p['customers'].items())
    seen, nxt, fixed = set(), max(int(x) for x in ids.values()) + 1, []
    for c, i in ids.items():
        if i in seen:
            ids[c] = nxt; fixed.append((mp['cust'][c], i, nxt)); nxt += 1
        seen.add(ids[c])
    return ids, fixed


def totals(rows):
    t = defaultdict(float)
    for r in rows:
        t[(r[VERSION], r[MEAS])] += float(r[VAL])
    return t


def shape(rows, child, par):
    d = defaultdict(set)
    for r in rows:
        d[r[par]].add(r[child])
    return sorted(len(v) for v in d.values())


def cmd_apply(src, mpath, out_dir, company=None):
    wb, ws, rows = load(src)
    p = profile(rows)
    with open(mpath, encoding='utf-8') as f:
        m = json.load(f)
    company = (company or m.get('company') or '').strip()
    if not company:
        fail(['company name missing (mapping "company" or --company)'])
    mp = build_maps(m, p)
    cids, fixed = customer_ids(p, mp)
    before = [list(r) for r in rows]

    new_rows = []
    for r in rows:
        n = list(r)
        code = r[P_CODE]
        n[LE] = mp['le'][r[LE]]
        n[P_ID] = mp['pid'][code]
        n[P_CODE] = n[P_NAME] = mp['prod'][code]
        n[SG_CODE] = n[SG_NAME] = mp['sg'][r[SG_CODE]]
        n[G_CODE] = n[G_NAME] = mp['grp'][r[G_CODE]]
        n[CU_ID] = cids[r[CU]]
        n[CU] = mp['cust'][r[CU]]
        n[REG] = mp['reg'][r[REG]]
        n[CTRY] = mp['ctry'][r[CTRY]]
        n[ROOT] = mp['root'][r[ROOT]]
        n[MEAS] = mp['measures'][r[MEAS]]
        new_rows.append(n)

    # ---- checks on the result ----
    errs = []
    if len(new_rows) != len(before):
        errs.append('row count changed')
    for i in (MONTH, VERSION, SG_ID, G_ID, VAL):
        if any(a[i] != b[i] for a, b in zip(before, new_rows)):
            errs.append('column %s changed but must not' % HEADERS[i])
    tb, ta = totals(before), totals(new_rows)
    inv = {v: k for k, v in mp['measures'].items()}
    for (ver, me), v in ta.items():
        if abs(v - tb[(ver, inv[me])]) > 1e-6:
            errs.append('total changed %s/%s' % (ver, me))
    for lab, ch, pa in (('product', P_CODE, SG_CODE), ('subgroup', SG_CODE, G_CODE), ('customer', CU, REG),
                        ('region', REG, CTRY), ('country', CTRY, ROOT)):
        if shape(before, ch, pa) != shape(new_rows, ch, pa):
            errs.append('hierarchy shape changed at %s level' % lab)
    for lab, ch, pa in (('customer', CU, REG), ('region', REG, CTRY), ('product', P_CODE, SG_CODE)):
        d = defaultdict(set)
        for r in new_rows:
            d[r[ch]].add(r[pa])
        if any(len(v) > 1 for v in d.values()):
            errs.append('%s with two parents after mapping' % lab)
    cid = defaultdict(set)
    for r in new_rows:
        cid[r[CU_ID]].add(r[CU])
    if any(len(v) > 1 for v in cid.values()):
        errs.append('customer IDs still not unique')
    keys = Counter(tuple(r[i] for i in (MONTH, VERSION, LE, P_CODE, CU, MEAS)) for r in new_rows)
    if any(n > 1 for n in keys.values()):
        errs.append('duplicate cube coordinates after mapping')
    # Revenue = Units x Price on every cell, unchanged
    rev, vol, pri = (mp['measures'][k] for k in MEASURE_ROLES)
    cell = defaultdict(dict)
    for r in new_rows:
        cell[tuple(r[i] for i in (MONTH, VERSION, LE, P_CODE, CU))][r[MEAS]] = float(r[VAL])
    worst = max((abs(c[rev] - c[vol] * c[pri]) for c in cell.values() if len(c) == 3), default=0)
    if worst > 0.01:
        errs.append('Revenue <> Units x Price (max diff %.4f)' % worst)
    old_left = (set(p['legal_entities']) | set(p['customers']) | set(p['roots'])
                | set(p['products']) | set(p['subgroups']) | set(p['groups'])
                | {v[0] for v in p['products'].values()} | {v[0] for v in p['subgroups'].values()}
                | set(p['groups'].values())) - set(mp['ctry'].values()) - set(mp['reg'].values())
    left = sorted({str(v) for r in new_rows for v in r if isinstance(v, str) and v in old_left})
    if left:
        errs.append('old names still present: %s' % left[:10])
    if errs:
        fail(errs)

    # ---- write ----
    for ri, n in enumerate(new_rows, start=2):
        for ci, v in enumerate(n, start=1):
            c = ws.cell(row=ri, column=ci)
            if c.value != v:
                c.value = v
    safe = re.sub(r'[^\w\- .&()]', '', company).strip() or 'Company'
    stem = os.path.splitext(os.path.basename(src))[0]
    os.makedirs(out_dir, exist_ok=True)
    xlsx = os.path.join(out_dir, '%s - %s.xlsx' % (stem, safe))
    tmp = xlsx + '.tmp.xlsx'
    try:
        wb.save(tmp)
        _, _, back = load(tmp, read_only=True)
        if back != new_rows:
            fail(['written file does not read back identical'])
        os.replace(tmp, xlsx)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)

    md = os.path.join(out_dir, '%s - %s - Mapping.md' % (stem, safe))
    L = ['# Sales Planning customisation - %s' % company, '',
         'Rows %d, columns %d, values unchanged. Check: PASS.' % (len(back), len(HEADERS)), '']

    def table(title, h, rws):
        L.extend(['## ' + title, '', '| ' + ' | '.join(h) + ' |', '|' + '---|' * len(h)])
        L.extend('| ' + ' | '.join(str(x) for x in r) + ' |' for r in rws)
        L.append('')
    table('Measures', ['Old', 'New'], mp['measures'].items())
    table('Legal Entity', ['Old', 'New'], mp['le'].items())
    table('Customer geography', ['Level', 'Old', 'New'],
          [('Root', k, v) for k, v in mp['root'].items()] + [('Country', k, v) for k, v in mp['ctry'].items()]
          + [('Region', k, v) for k, v in mp['reg'].items()])
    table('Customers', ['Old', 'New', 'ID'], [(k, v, cids[k]) for k, v in mp['cust'].items()])
    table('Product groups and subgroups (element and NameEN)', ['Old element', 'Old NameEN', 'New'],
          [(k, p['groups'][k], v) for k, v in mp['grp'].items()] + [(k, p['subgroups'][k][0], v) for k, v in mp['sg'].items()])
    table('Products', ['Old element', 'Old NameEN', 'New element and NameEN', 'Old ID', 'New ID'],
          [(k, p['products'][k][0], mp['prod'][k], p['products'][k][1], mp['pid'][k]) for k in sorted(mp['prod'])])
    if fixed:
        table('Customer IDs made unique', ['Customer', 'Old ID', 'New ID'], fixed)
    with open(md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L))

    print('CHECK rows %d = %d, columns 19, headers unchanged' % (len(back), len(before)))
    for (ver, me), v in sorted(ta.items()):
        print('CHECK total %-7s %-30s %18.2f (unchanged)' % (ver, me, v))
    print('CHECK hierarchy shape, unique names, unique IDs, Revenue = Units x Price: OK')
    if fixed:
        print('FIXED duplicate customer IDs: %s' % fixed)
    print('OUT %s' % xlsx)
    print('OUT %s' % md)
    print('RESULT PASS')


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == 'template':
        cmd_template(a[1], a[2])
    elif len(a) in (4, 6) and a[0] == 'apply':
        comp = a[5] if len(a) == 6 and a[4] == '--company' else None
        cmd_apply(a[1], a[2], a[3], comp)
    else:
        print(__doc__); sys.exit(2)
