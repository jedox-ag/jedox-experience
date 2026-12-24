#!/usr/bin/env python3
"""Customise the OPEX Planning 2025-2026 workbook for a company.

  template <source.xlsx> <mapping.json>
  apply <source.xlsx> <mapping.json> <out_dir> [--company NAME]
      Exit 0 = PASS, 1 = a check failed (no workbook written), 2 = usage.

Renames: 13 cost centre names, 4 cost centre groups, 25 cost element names,
7 cost element subgroups and the 48 Actual booking-text phrases (month kept).
Budget booking texts are rebuilt from the new cost element name.
Codes (1100, 40100), the 2 totals, references, users, months, versions and
every value stay identical.
"""
import json, os, re, sys
from collections import OrderedDict, Counter, defaultdict

try:
    import openpyxl
except ImportError:
    sys.exit("ERROR openpyxl missing: install openpyxl in the Python environment running this script")

HEADERS = ['Booking Reference[DRILL]', 'Month[DATE,yyyy-MM]', 'Version[B]', 'User[DRILL]', 'Costelement[3]',
           'Name_en[ATTR,3,Costelement]', 'Costelement[2]', 'Costelement[1]', 'Costcentergroup[1]', 'Costcenter[1]',
           'Name_en[1,CostcenterName]', 'Booking text[DRILL]', 'Value[MES]']
REF, MONTH, VER, USER, CE, CE_NAME, CE_SUB, CE_TOT, CC_GRP, CC, CC_NAME, TEXT, VAL = range(13)
KEEP = (REF, MONTH, VER, USER, CE, CE_TOT, CC, VAL)
MON = r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}'
TEXT_RE = re.compile(r'^(?P<pre>(?:Budget )?(?:%s )?)(?P<base>.*?)(?P<suf>(?: %s)?)$' % (MON, MON))
BAD_CHARS = set(';"\'[]|\t\r\n\\') | {chr(i) for i in range(32)}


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
        fail(['header row does not match the OPEX Planning template', 'found: %s' % hdr])
    rows = [list(r) for r in worksheet_rows if any(v is not None for v in r)]
    bad = [i + 2 for i, r in enumerate(rows) if any(v is None or (isinstance(v, str) and not v.strip()) for v in r)]
    if bad:
        fail(['empty cells in rows %s' % bad[:5]])
    if read_only:
        wb.close()
    return wb, ws, rows


def split_text(r):
    m = TEXT_RE.match(str(r[TEXT]))
    return m.group('pre'), m.group('base'), m.group('suf')


def profile(rows):
    p = {}
    p['cc'] = OrderedDict()
    for r in sorted(rows, key=lambda r: r[CC]):
        p['cc'].setdefault(r[CC], (r[CC_NAME], r[CC_GRP]))
    p['grp'] = OrderedDict()
    for code, (n, g) in p['cc'].items():
        p['grp'].setdefault(g, []).append(n)
    p['ce'] = OrderedDict()
    for r in sorted(rows, key=lambda r: r[CE]):
        p['ce'].setdefault(r[CE], (r[CE_NAME], r[CE_SUB]))
    p['sub'] = OrderedDict()
    for r in sorted(rows, key=lambda r: r[CE]):
        p['sub'].setdefault(r[CE_SUB], r[CE_TOT])
    p['tot'] = sorted({r[CE_TOT] for r in rows})
    p['cc_rows'] = Counter(r[CC] for r in rows)
    phr = defaultdict(Counter)
    errs = []
    for r in rows:
        pre, base, suf = split_text(r)
        if r[VER] == 'Budget':
            if base != r[CE_NAME] or not pre.startswith('Budget '):
                errs.append('Budget text does not follow "Budget <Mon YYYY> <cost element>": %r' % r[TEXT])
        else:
            phr[r[CE]][base] += 1
    p['phr'] = phr
    for key, ch, pa in (('cost element', CE, CE_SUB), ('subgroup', CE_SUB, CE_TOT), ('cost centre', CC, CC_GRP),
                        ('cost centre name', CC, CC_NAME)):
        d = defaultdict(set)
        for r in rows:
            d[r[ch]].add(r[pa])
        if any(len(v) > 1 for v in d.values()):
            errs.append('source %s with more than one parent/name' % key)
    if errs:
        fail(errs[:10])
    return p


def cmd_template(src, out):
    _, _, rows = load(src, read_only=True)
    p = profile(rows)
    m = OrderedDict()
    m['company'] = ''
    m['_notes'] = ('Fill every "new*" field, keep order and count. Codes stay. Cost centres must fit their group; '
                   'cost elements their subgroup. Phrases are booking texts without the month (the month is kept).')
    m['totals_kept'] = p['tot']
    m['cost_center_groups'] = [OrderedDict(old=g, cost_centers=ns, new='') for g, ns in p['grp'].items()]
    m['cost_centers'] = [OrderedDict(code=c, group=g, old_name=n, rows=p['cc_rows'][c], new_name='')
                         for c, (n, g) in p['cc'].items()]
    m['cost_element_subgroups'] = [OrderedDict(old=s, total=t, new='') for s, t in p['sub'].items()]
    m['cost_elements'] = [OrderedDict(code=c, subgroup=s, old_name=n, new_name='',
                                      phrases=[OrderedDict(old=ph, bookings=k, new='')
                                               for ph, k in p['phr'][c].most_common()])
                          for c, (n, s) in p['ce'].items()]
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(m, f, indent=1, ensure_ascii=False)
    print('OK template written: %s' % out)
    print('slots: %d cost centre groups, %d cost centres, %d cost element subgroups, %d cost elements, %d phrases; '
          '%d totals kept' % (len(m['cost_center_groups']), len(m['cost_centers']), len(m['cost_element_subgroups']),
                              len(m['cost_elements']), sum(len(c['phrases']) for c in m['cost_elements']),
                              len(p['tot'])))


def check_name(label, v, errs, max_len=80):
    if not isinstance(v, str) or not v.strip():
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


def uniq(label, values, errs):
    d = [k for k, n in Counter(str(x).casefold() for x in values).items() if n > 1]
    if d:
        errs.append('%s: duplicate names (case-insensitive): %s' % (label, d))


def cmd_apply(src, mpath, out_dir, company=None):
    wb, ws, rows = load(src)
    p = profile(rows)
    with open(mpath, encoding='utf-8') as f:
        m = json.load(f)
    company = (company or m.get('company') or '').strip()
    errs = []
    if not company:
        errs.append('company name missing (mapping "company" or --company)')

    def get(it, k):
        v = it.get(k)
        return v.strip() if isinstance(v, str) else v

    grp = {it.get('old'): get(it, 'new') for it in m.get('cost_center_groups') or []}
    if sorted(grp) != sorted(p['grp']):
        errs.append('cost_center_groups: old must be exactly %s' % list(p['grp']))
    cc = {it.get('code'): get(it, 'new_name') for it in m.get('cost_centers') or []}
    if sorted(cc) != sorted(p['cc']):
        errs.append('cost_centers: codes must be exactly %s' % list(p['cc']))
    sub = {it.get('old'): get(it, 'new') for it in m.get('cost_element_subgroups') or []}
    if sorted(sub) != sorted(p['sub']):
        errs.append('cost_element_subgroups: old must be exactly %s' % list(p['sub']))
    ce, phr = {}, {}
    for it in m.get('cost_elements') or []:
        c = it.get('code')
        ce[c] = get(it, 'new_name')
        got = {ph.get('old'): get(ph, 'new') for ph in it.get('phrases') or []}
        if sorted(got) != sorted(p['phr'].get(c, {})):
            errs.append('cost element %s: phrases must be exactly %s' % (c, list(p['phr'].get(c, {}))))
        for o, n in got.items():
            check_name('phrase %s %r' % (c, o), n, errs, 100)
            if isinstance(n, str) and re.search(MON, n):
                errs.append('phrase %s %r: must not contain a month (%r)' % (c, o, n))
        phr[c] = got
    if sorted(ce) != sorted(p['ce']):
        errs.append('cost_elements: codes must be exactly %s' % list(p['ce']))
    for lab, d in (('cost centre group', grp), ('cost centre', cc), ('cost element subgroup', sub), ('cost element', ce)):
        for k, v in d.items():
            check_name('%s %r' % (lab, k), v, errs)
    uniq('cost centre groups', grp.values(), errs)
    uniq('cost centre names', cc.values(), errs)
    uniq('Costcenter dimension (groups + codes)', list(grp.values()) + [str(c) for c in p['cc']], errs)
    uniq('Costelement dimension (codes + subgroups + totals)', [str(c) for c in p['ce']] + list(sub.values()) + p['tot'], errs)
    uniq('cost element names', ce.values(), errs)
    if errs:
        fail(errs)

    before = [list(r) for r in rows]
    new_rows = []
    for r in rows:
        n = list(r)
        n[CC_GRP] = grp[r[CC_GRP]]
        n[CC_NAME] = cc[r[CC]]
        n[CE_SUB] = sub[r[CE_SUB]]
        n[CE_NAME] = ce[r[CE]]
        pre, base, suf = split_text(r)
        n[TEXT] = pre + (ce[r[CE]] if r[VER] == 'Budget' else phr[r[CE]][base]) + suf
        new_rows.append(n)

    e = []
    for i in KEEP:
        if any(a[i] != b[i] for a, b in zip(before, new_rows)):
            e.append('column %s changed but must not' % HEADERS[i])
    for lab, ch, pa in (('cost element', CE, CE_SUB), ('subgroup', CE_SUB, CE_TOT), ('cost centre', CC, CC_GRP)):
        sb = sorted(len(v) for v in _tree(before, ch, pa).values())
        sa = sorted(len(v) for v in _tree(new_rows, ch, pa).values())
        if sb != sa:
            e.append('hierarchy shape changed at %s level' % lab)
    for r, n in zip(before, new_rows):
        if split_text(n)[0] != split_text(r)[0] or split_text(n)[2] != split_text(r)[2]:
            e.append('booking text month changed: %r -> %r' % (r[TEXT], n[TEXT])); break
    tb, ta = Counter(), Counter()
    for r in before:
        tb[r[VER]] += r[VAL]
    for r in new_rows:
        ta[r[VER]] += r[VAL]
    if tb != ta:
        e.append('totals changed')
    if e:
        fail(e)

    for ri, n in enumerate(new_rows, start=2):
        for ci in (CE_NAME, CE_SUB, CC_GRP, CC_NAME, TEXT):
            ws.cell(row=ri, column=ci + 1).value = n[ci]
    safe = re.sub(r'[^\w\- .&()]', '', company).strip() or 'Company'
    stem = os.path.splitext(os.path.basename(src))[0]
    os.makedirs(out_dir, exist_ok=True)
    xlsx = os.path.join(out_dir, '%s - %s.xlsx' % (stem, safe))
    tmp = xlsx + '.tmp.xlsx'
    wb.save(tmp)
    _, _, back = load(tmp, read_only=True)
    if back != new_rows:
        os.remove(tmp); fail(['written file does not read back identical'])
    os.replace(tmp, xlsx)

    same = [k for k, v in grp.items() if k == v] + [p['cc'][c][0] for c, v in cc.items() if p['cc'][c][0] == v] \
        + [k for k, v in sub.items() if k == v] + [p['ce'][c][0] for c, v in ce.items() if p['ce'][c][0] == v]
    md = os.path.join(out_dir, '%s - %s - Mapping.md' % (stem, safe))
    L = ['# OPEX Planning customisation - %s' % company, '',
         'Rows %d, columns 13, codes, totals, users, references, months and values unchanged. Check: PASS.'
         % len(back), '']

    def table(t, h, rws):
        L.extend(['## ' + t, '', '| ' + ' | '.join(h) + ' |', '|' + '---|' * len(h)])
        L.extend('| ' + ' | '.join(str(x) for x in r) + ' |' for r in rws)
        L.append('')
    table('Cost centre groups', ['Old', 'New'], grp.items())
    table('Cost centres', ['Code', 'Old name', 'New name'], [(c, p['cc'][c][0], v) for c, v in cc.items()])
    table('Cost element subgroups', ['Old', 'New'], sub.items())
    table('Cost elements', ['Code', 'Old name', 'New name'], [(c, p['ce'][c][0], v) for c, v in ce.items()])
    table('Booking-text phrases (Actual)', ['Code', 'Old', 'New'],
          [(c, o, n) for c, d in phr.items() for o, n in d.items()])
    with open(md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L))

    print('CHECK rows %d = %d, 13 columns, headers unchanged' % (len(back), len(before)))
    for v, t in sorted(ta.items()):
        print('CHECK total %-7s %15d (unchanged)' % (v, t))
    print('CHECK codes, totals, hierarchy shape, unique names, months in booking texts: OK')
    if same:
        print('NOTE names kept as they were: %s' % ', '.join(same))
    print('OUT %s' % xlsx)
    print('OUT %s' % md)
    print('RESULT PASS')


def _tree(rows, ch, pa):
    d = defaultdict(set)
    for r in rows:
        d[r[pa]].add(r[ch])
    return d


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == 'template':
        cmd_template(a[1], a[2])
    elif len(a) in (4, 6) and a[0] == 'apply' and (len(a) == 4 or a[4] == '--company'):
        cmd_apply(a[1], a[2], a[3], a[5] if len(a) == 6 else None)
    else:
        print(__doc__); sys.exit(2)
