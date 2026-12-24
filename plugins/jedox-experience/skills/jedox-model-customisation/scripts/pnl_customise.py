#!/usr/bin/env python3
"""Customise the PnL Planning 2024-2026 workbook for a company.

  template <source.xlsx> <mapping.json>
      Checks the source matches the template and writes a mapping skeleton.
  apply <source.xlsx> <mapping.json> <out_dir> [--company NAME] [--sales-mapping <sales mapping.json>]
      Renames legal entity Name + Country and the 16 posting-account names.
      With --sales-mapping the entity names must equal the Sales file's new
      entity names by size rank (biggest = LE with the highest Actual value).
      Exit 0 = PASS, 1 = a check failed (no workbook written), 2 = usage.

Codes (LE01, 1100), the tree (Parent, Weight, Account Type), the 7 subtotal
names, the PnL Data sheet and every number stay identical.
"""
import json, os, re, sys
from collections import OrderedDict, Counter, defaultdict

try:
    import openpyxl
except ImportError:
    sys.exit("ERROR openpyxl missing: install openpyxl in the Python environment running this script")

SHEETS = ['PnL Data', 'Account Structure', 'Legal Entity']
HEAD = {'PnL Data': ['Version', 'Month', 'Legal Entity', 'Account', 'Value'],
        'Account Structure': ['Account', 'Name', 'Parent', 'Weight', 'Account Type'],
        'Legal Entity': ['Legal Entity', 'Name', 'Country']}
BAD_CHARS = set(';"\'[]|\t\r\n\\') | {chr(i) for i in range(32)}
MAX_LEN = 80


def fail(msgs):
    for m in msgs:
        print('ERROR', m)
    print('RESULT FAIL (%d errors) - no workbook written' % len(msgs))
    sys.exit(1)


def s(v):
    return None if v is None else str(v)


def load(path, *, read_only=False):
    wb = openpyxl.load_workbook(path, read_only=read_only)
    if wb.sheetnames != SHEETS:
        fail(['sheets must be %s, found %s' % (SHEETS, wb.sheetnames)])
    data = {}
    for sh in SHEETS:
        ws = wb[sh]
        worksheet_rows = ws.iter_rows(values_only=True)
        hdr = list(next(worksheet_rows, ()))
        if hdr != HEAD[sh]:
            fail(['%s: header %s, expected %s' % (sh, hdr, HEAD[sh])])
        rows = [list(r) for r in worksheet_rows if any(v is not None for v in r)]
        data[sh] = rows
    errs = []
    for r in data['PnL Data']:
        if any(v is None for v in r):
            errs.append('PnL Data: empty cell in %s' % r); break
    acc = {s(r[0]): r for r in data['Account Structure']}
    les = {s(r[0]) for r in data['Legal Entity']}
    used = {s(r[3]) for r in data['PnL Data']}
    if used - set(acc):
        errs.append('accounts in data missing in Account Structure: %s' % sorted(used - set(acc)))
    if {s(r[2]) for r in data['PnL Data']} - les:
        errs.append('legal entities in data missing in Legal Entity sheet')
    leaves = [a for a, r in acc.items() if r[4] not in ('Subtotal', 'Total')]
    if sorted(leaves) != sorted(used):
        errs.append('posting accounts %s differ from accounts with data %s' % (sorted(leaves), sorted(used)))
    if errs:
        fail(errs)
    if read_only:
        wb.close()
    return wb, data


def profile(data):
    acc = OrderedDict((s(r[0]), r) for r in data['Account Structure'])
    name = {a: r[1] for a, r in acc.items()}
    tot = defaultdict(float)
    rev = 0.0
    for r in data['PnL Data']:
        if r[0] == 'Actual':
            tot[s(r[3])] += float(r[4])
            if acc[s(r[3])][4] == 'Revenue':
                rev += float(r[4])
    le_tot = Counter()
    for r in data['PnL Data']:
        if r[0] == 'Actual':
            le_tot[s(r[2])] += float(r[4])
    return acc, name, tot, rev, le_tot


def cmd_template(src, out):
    _, data = load(src, read_only=True)
    acc, name, tot, rev, le_tot = profile(data)
    m = OrderedDict()
    m['company'] = ''
    m['_notes'] = ('Fill every "new_*" field. Entities are sorted by size (Actual total, biggest first). '
                   'Only posting accounts are renamed; subtotals stay. Keep each line inside its parent and type.')
    m['legal_entities'] = [OrderedDict(code=s(r[0]), old_name=r[1], old_country=r[2], rank=i + 1,
                                       new_name='', new_country='')
                           for i, r in enumerate(sorted(data['Legal Entity'], key=lambda r: -le_tot[s(r[0])]))]
    m['subtotals_kept'] = [name[a] for a, r in acc.items() if r[4] in ('Subtotal', 'Total')]
    m['accounts'] = [OrderedDict(code=a, type=r[4], parent=name.get(s(r[2])), old_name=r[1],
                                 share_of_revenue=round(tot[a] / rev, 3) if rev else None, new_name='')
                     for a, r in acc.items() if r[4] not in ('Subtotal', 'Total')]
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(m, f, indent=1, ensure_ascii=False)
    print('OK template written: %s' % out)
    print('slots: %d legal entities (name + country), %d posting accounts; %d subtotals kept'
          % (len(m['legal_entities']), len(m['accounts']), len(m['subtotals_kept'])))


def check_name(label, v, errs):
    if not isinstance(v, str) or not v.strip():
        errs.append('%s: empty' % label); return
    if v != v.strip() or '  ' in v:
        errs.append('%s: leading/trailing/double spaces in %r' % (label, v))
    if len(v) > MAX_LEN:
        errs.append('%s: longer than %d chars: %r' % (label, MAX_LEN, v))
    bad = sorted({ch for ch in v if ch in BAD_CHARS})
    if bad:
        errs.append('%s: forbidden characters %s in %r (no ; " \' [ ] | \\)' % (label, bad, v))
    if v[0] in '=+-@#~':
        errs.append('%s: must not start with %r: %r' % (label, v[0], v))
    if re.fullmatch(r'[\d.,\s-]+', v):
        errs.append('%s: must not be only digits/date-like: %r' % (label, v))


def sales_entity_names(path):
    with open(path, encoding='utf-8') as f:
        sm = json.load(f)
    les = sm.get('legal_entities') or []
    # the Sales template lists entities biggest first (by rows)
    return [(it.get('new') or '').strip() for it in les]


def cmd_apply(src, mpath, out_dir, company=None, sales_map=None):
    wb, data = load(src)
    acc, name, tot, rev, le_tot = profile(data)
    with open(mpath, encoding='utf-8') as f:
        m = json.load(f)
    company = (company or m.get('company') or '').strip()
    errs = []
    if not company:
        errs.append('company name missing (mapping "company" or --company)')

    le_items = m.get('legal_entities') or []
    le_codes = [s(r[0]) for r in data['Legal Entity']]
    if sorted(s(it.get('code')) for it in le_items) != sorted(le_codes):
        errs.append('legal_entities: codes must be exactly %s' % le_codes)
    le_new = {}
    for it in le_items:
        n, c = (it.get('new_name') or '').strip(), (it.get('new_country') or '').strip()
        check_name('legal entity %s name' % it.get('code'), n, errs)
        check_name('legal entity %s country' % it.get('code'), c, errs)
        if n == it.get('old_name'):
            errs.append('legal entity %s: name left unchanged' % it.get('code'))
        le_new[s(it.get('code'))] = (n, c)
    d = [k for k, v in Counter(n.casefold() for n, _ in le_new.values()).items() if v > 1]
    if d:
        errs.append('legal entity names not unique: %s' % d)
    if sales_map:
        sn = sales_entity_names(sales_map)
        ranked = [s(r[0]) for r in sorted(data['Legal Entity'], key=lambda r: -le_tot[s(r[0])])]
        mine = [le_new.get(c, ('', ''))[0] for c in ranked]
        if sn != mine:
            errs.append('legal entity names must equal the Sales file by size rank: Sales %s, P&L %s' % (sn, mine))

    leaves = [a for a, r in acc.items() if r[4] not in ('Subtotal', 'Total')]
    a_items = m.get('accounts') or []
    if sorted(s(it.get('code')) for it in a_items) != sorted(leaves):
        errs.append('accounts: codes must be exactly the %d posting accounts %s' % (len(leaves), leaves))
    a_new = {}
    for it in a_items:
        n = (it.get('new_name') or '').strip()
        check_name('account %s' % it.get('code'), n, errs)
        a_new[s(it.get('code'))] = n
    all_names = [a_new.get(a, name[a]) if a in leaves else name[a] for a in acc]
    d = [k for k, v in Counter(x.casefold() for x in all_names if isinstance(x, str)).items() if v > 1]
    if d:
        errs.append('account names not unique across the whole tree (incl. subtotals): %s' % d)
    if errs:
        fail(errs)
    same = [a for a in leaves if a_new[a] == name[a]]

    before = {sh: [list(r) for r in data[sh]] for sh in SHEETS}
    # ---- write in place (keeps text format of codes) ----
    ws = wb['Account Structure']
    for row in ws.iter_rows(min_row=2):
        code = s(row[0].value)
        if code in a_new:
            row[1].value = a_new[code]
    ws = wb['Legal Entity']
    for row in ws.iter_rows(min_row=2):
        code = s(row[0].value)
        if code in le_new:
            row[1].value, row[2].value = le_new[code]

    safe = re.sub(r'[^\w\- .&()]', '', company).strip() or 'Company'
    stem = os.path.splitext(os.path.basename(src))[0]
    os.makedirs(out_dir, exist_ok=True)
    xlsx = os.path.join(out_dir, '%s - %s.xlsx' % (stem, safe))
    tmp = xlsx + '.tmp.xlsx'
    wb.save(tmp)

    # ---- read back and check ----
    _, back = load(tmp, read_only=True)
    e = []
    if back['PnL Data'] != before['PnL Data']:
        e.append('PnL Data sheet changed but must not')
    for i, (a, b) in enumerate(zip(before['Account Structure'], back['Account Structure'])):
        if [a[0], a[2], a[3], a[4]] != [b[0], b[2], b[3], b[4]]:
            e.append('Account Structure row %d: code/parent/weight/type changed' % (i + 2))
        if a[4] in ('Subtotal', 'Total') and a[1] != b[1]:
            e.append('subtotal %s renamed but must not' % a[1])
    if len(back['Account Structure']) != len(before['Account Structure']):
        e.append('Account Structure row count changed')
    if [r[0] for r in back['Legal Entity']] != [r[0] for r in before['Legal Entity']]:
        e.append('Legal Entity codes changed')
    if e:
        os.remove(tmp); fail(e)
    os.replace(tmp, xlsx)

    t = defaultdict(float)
    for r in back['PnL Data']:
        t[r[0]] += float(r[4])
    md = os.path.join(out_dir, '%s - %s - Mapping.md' % (stem, safe))
    L = ['# P&L Planning customisation - %s' % company, '',
         'PnL Data unchanged (%d rows). Codes, tree, weights, types and subtotals unchanged. Check: PASS.'
         % len(back['PnL Data']), '', '## Legal Entity', '', '| Code | Old name | Old country | New name | New country |',
         '|---|---|---|---|---|']
    for r in before['Legal Entity']:
        L.append('| %s | %s | %s | %s | %s |' % (r[0], r[1], r[2], *le_new[s(r[0])]))
    L += ['', '## Posting accounts', '', '| Code | Parent | Old name | New name |', '|---|---|---|---|']
    for a in leaves:
        L.append('| %s | %s | %s | %s |' % (a, name.get(s(acc[a][2])), name[a], a_new[a]))
    L += ['', 'Subtotals kept: ' + ', '.join(name[a] for a, r in acc.items() if r[4] in ('Subtotal', 'Total')), '']
    with open(md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L))

    print('CHECK PnL Data identical: %d rows, totals %s' % (len(back['PnL Data']),
                                                           ', '.join('%s %.2f' % kv for kv in sorted(t.items()))))
    print('CHECK codes, parents, weights, account types, 7 subtotal names unchanged; names unique: OK')
    if sales_map:
        print('CHECK legal entity names equal the Sales file by size rank: OK')
    if same:
        print('NOTE posting accounts kept their standard name: %s' % ', '.join(name[a] for a in same))
    print('OUT %s' % xlsx)
    print('OUT %s' % md)
    print('RESULT PASS')


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == 'template':
        cmd_template(a[1], a[2])
    elif len(a) >= 4 and a[0] == 'apply':
        opts = dict(zip(a[4::2], a[5::2]))
        if set(opts) - {'--company', '--sales-mapping'} or len(a[4:]) % 2:
            print(__doc__); sys.exit(2)
        cmd_apply(a[1], a[2], a[3], opts.get('--company'), opts.get('--sales-mapping'))
    else:
        print(__doc__); sys.exit(2)
