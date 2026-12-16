#!/usr/bin/env python3
"""Check every HTML widget of a .wss the way a reviewer would, without a browser (2.0.0, chunk C). Read-only.

  python3 -I wss_widget_check.py REPORT.wss [--values WORK/ft/values.json] [--no-db]

Why: a widget brought the slow report-checker agent back on every report, because the drawing script cannot run its
HTML. Most of what the agent looked at is decidable from the file:

  ERROR  html       the widget's own HTML fails html_check.py --widget (fonts, colours outside the tokens, a logo, a
                    footnote or demo label, a script from the internet, a pink focus border ...)
  ERROR  feed       the widget has no feed range, or its feed holds typed numbers instead of cube reads (DB-fed rule;
                    --no-db only when the user said there is no database), or no feed value follows a filter (@variable)
  ERROR  tags       the feed carries none of the tags the widget's parser reads (case 'KPI': ... / m.s.TITLE) - it
                    draws its "no data" state
  ERROR  empty      every feed value is 0 / empty in the default selection (with --values)
  ERROR  size       the HTML fixes a width wider than the widget's card on the canvas (it is cut)
  WARN   tags       a feed tag the widget never reads, or a label tag it reads (m.s.X) that the feed lacks
  WARN   iferror    IFERROR around a feed read (catches nothing: an empty cell is 0)
  ERROR  tags       (3.0.0, C21) a widget with its own parser (no parseParams): the tags its code compares the feed's
                    first column with (switch (r[0]) { case 'KPI': ... }, row[0] === 'TITLE', tag == 'MON') - none of them is
                    in the feed. Its other tags stay unjudged ("tags - not checked", the agent looks at it)
Prints WIDGETS: PASS | FAIL and exits 1 on any ERROR. wss_check_all.py runs it for every report with a widget.
"""
import html as H, json, os, re, subprocess, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wss_layout as L  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CONSTANT_TAGS = {'COST', 'k_cost', 'UNIT', 'COL_V', 'COL_C', 'LEVERS'}   # flags and colours the widget is built with, not data
_HIST = []


def cert_history():
    """{asset file name: [sha256 of each earlier certified version]} (assets/widgets/cert_history.json)."""
    if not _HIST:
        try: _HIST.append(json.load(open(os.path.join(HERE, '..', 'assets', 'widgets', 'cert_history.json'), encoding='utf8')).get('widgets') or {})
        except (OSError, ValueError): _HIST.append({})
    return _HIST[0]


OPTIONAL_FLAGS = {'LABELS'}   # 3.0.0 Round F: an opt-in flag a widget reads with a default (the bars view's "values": true)
CERT = os.path.join(HERE, '..', 'assets', 'widgets', 'jx-chart-widget.html')
# 3.0.0 (D29): every certified widget - its marker, its asset (the HTML must be the asset exactly) and the feed tags it needs
CERTS = {'jx-chart': (CERT, None),
         'jx-whatif': (os.path.join(HERE, '..', 'assets', 'widgets', 'jx-whatif-widget.html'), ('SER_V', 'UNIT', 'LEVERS', 'S')),
         'jx-commentary': (os.path.join(HERE, '..', 'assets', 'widgets', 'jx-commentary-widget.html'), ('SER_V', 'SER_C', 'L', 'V', 'C')),
         'jx-planner': (os.path.join(HERE, '..', 'assets', 'widgets', 'jx-planner-widget.html'), ('SER_V', 'EL', 'STAMP', 'WR', 'M', 'm_v'))}   # 3.0.0 (opt-in)
for _t, _need in (('bullet', ('SER_V', 'L_T', 'EL', 'e_v', 'e_t')), ('progress', ('SER_V', 'L_T', 'EL', 'e_v', 'e_t')),   # chart round 1 (opt-in)
                  ('gauge', ('SER_V', 'L_T', 'THRESH', 'V', 'T')), ('combo', ('SER_V', 'L_A', 'L_B', 'X', 'x_a', 'x_b')),
                  ('kpi_tiles', ('SER_V', 'K', 'k_v')), ('pareto', ('SER_V', 'EL', 'e_v')), ('funnel', ('SER_V', 'EL', 'e_v')),
                  ('ibcs_variance', ('SER_V', 'SER_C', 'EL', 'e_v', 'e_c')),
                  ('scatter', ('SER_V', 'L_X', 'L_Y', 'EL', 'p_x', 'p_y')), ('quadrant', ('SER_V', 'L_X', 'L_Y', 'TX', 'TY', 'EL', 'p_x', 'p_y')),   # rounds 2 and 3
                  ('treemap', ('SER_V', 'L', 'EL', 'e_v')), ('orgchart', ('SER_V', 'OPEN', 'N', 'n_k', 'n_v')), ('sunburst', ('SER_V', 'N', 'n_k', 'n_v')),
                  ('distribution', ('SER_V', 'L', 'v')), ('butterfly', ('L_L', 'L_R', 'EL', 'b_l', 'b_r')), ('slope', ('L_A', 'L_B', 'EL', 's_a', 's_b')),
                  ('small_multiples', ('SER_V', 'EL', 'm')), ('control_chart', ('SER_V', 'MON', 'm_v')), ('calendar_heatmap', ('SER_V', 'D', 'd_v')),
                  ('scurve', ('SER_A', 'SER_P', 'MON', 'a_a', 'a_p')), ('range_band', ('SER_V', 'L_LO', 'L_HI', 'MON', 'r_v', 'r_lo', 'r_hi')),
                  ('capacity', ('L_D', 'L_C', 'X', 'x_d', 'x_c')), ('radar', ('A', 'S', 'r')),
                  ('dumbbell', ('SER_V', 'SER_C', 'EL', 'e_v', 'e_c')), ('ranked', ('SER_V', 'EL', 'e_v')),   # Round I
                  ('donut', ('SER_V', 'EL', 'e_v')), ('insight', ('SER_V', 'SER_C', 'H', 'h_v', 'h_c', 'EL', 'e_v', 'e_c'))):
    CERTS['jx-' + _t] = (os.path.join(HERE, '..', 'assets', 'widgets', 'jx-%s-widget.html' % _t), _need)
G1_CERTS = {'jx-bullet', 'jx-progress', 'jx-gauge', 'jx-combo', 'jx-kpi_tiles', 'jx-pareto', 'jx-funnel', 'jx-ibcs_variance'} | \
           {'jx-' + _t for _t in ('scatter', 'quadrant', 'treemap', 'orgchart', 'distribution', 'butterfly', 'slope', 'small_multiples', 'control_chart', 'calendar_heatmap', 'scurve', 'range_band', 'capacity', 'radar', 'sunburst',
                                 'dumbbell', 'ranked', 'donut', 'insight')}   # known by their JSON marker
import shutil as _sh  # noqa: E402
NODE = _sh.which('node')


def sheet_cells(sh, ss):
    """(col, row) -> {'f', 'v', 't'} with shared strings and inline strings resolved (Jedox saves text cells as shared
    strings - read raw, the tags were their index numbers: review 2026-11-19)."""
    out = {}
    for m in re.finditer(r'<c ([^>]*?)(/>|>(.*?)</c>)', sh.xml, re.S):
        ref = re.search(r'\br="([A-Z]+)(\d+)"', m.group(1))
        if not ref: continue
        body = m.group(3) or ''
        f = re.search(r'<f[^>]*>(.*?)</f>', body, re.S); v = re.search(r'<v>(.*?)</v>', body, re.S)
        t = (re.search(r'\bt="(\w+)"', m.group(1)) or [0, None])[1]
        val = H.unescape(v.group(1)) if v else None
        if t == 's' and val is not None:
            try: val = ss[int(val)]
            except (ValueError, IndexError): pass
        if val is None:
            iv = re.search(r'<is>.*?<t[^>]*>(.*?)</t>', body, re.S)
            if iv: val = H.unescape(iv.group(1))
        out[(L.colnum(ref.group(1)), int(ref.group(2)))] = {'f': H.unescape(f.group(1)).strip() if f and f.group(1).strip() else None,
                                                             'v': val, 't': 'str' if t in ('s', 'str', 'inlineStr') else t}
    return out


def shared_strings(z):
    if 'xl/sharedStrings.xml' not in z.namelist(): return []
    x = z.read('xl/sharedStrings.xml').decode('utf8')
    return [H.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>', si, re.S))) for si in re.findall(r'<si>(.*?)</si>', x, re.S)]


def widget_cells(book):
    """{widget name: (width, height)} of the canvas cells that show a widget."""
    out = {}
    for sn, sh in book['sheets'].items():
        g = sh.canvas()
        if not g: continue
        for c, _ in L.iter_cells(g):
            if c.get('kind') == 'widget': out[c.get('name')] = (L.num(c.get('width')), L.num(c.get('height')))
    return out


def parser_tags(js):
    """(structural tags the parser switches on, label tags it reads from the default bucket) - only for a widget built on
    the template's feed parser (function parseParams); any other widget is not judged here (None, None)."""
    m = re.search(r'function\s+parseParams\s*\((.*?)\n\}', js, re.S)
    if not m: return None, None
    cases = set(re.findall(r"case\s*['\"]([A-Za-z_][\w]*)['\"]\s*:", m.group(1)))
    labels = set(re.findall(r"\bm\.s\.([A-Za-z_]\w*)", js)) | set(re.findall(r"\bm\.s\[['\"]([A-Za-z_]\w*)['\"]\]", js))
    return cases, labels


TAGWORD = re.compile(r'\[\s*0\s*\]|\b(?:tag|Tag|TAG)\b')   # the feed's first column (r[0], p[i][0]) or a variable named tag


def own_parser_tags(js):
    """3.0.0 (C21): the tags a widget WITHOUT parseParams reads, taken only from code that clearly compares the feed's first
    column (r[0], p[i][0]) or a variable named tag with a string: case labels of a switch on such an expression, and
    == / === comparisons with it. Empty set = not decidable (the widget reads positions or a map) - never an ERROR then.
    Library code (a licence banner) is not read."""
    out = set()
    if re.search(r'(?i)@license|/\*!', js): return out
    def tagish(expr):   # the first column of a feed row, or a variable named tag - never a typeof guard
        return bool(TAGWORD.search(expr)) and 'typeof' not in expr
    for sm in re.finditer(r'switch\s*\(([^)]{1,80})\)\s*\{', js):
        if not tagish(sm.group(1)): continue
        depth, i = 1, sm.end()
        while i < len(js) and depth:
            depth += {'{': 1, '}': -1}.get(js[i], 0); i += 1
        out |= set(re.findall(r"case\s*['\"]([A-Za-z_][\w]{0,40})['\"]\s*:", js[sm.end():i]))
    for cm in re.finditer(r"([\w.\[\]\s()]{1,60}?)\s*[!=]==?\s*['\"]([A-Za-z_][\w]{0,40})['\"]", js):
        if tagish(cm.group(1)): out.add(cm.group(2))
    for cm in re.finditer(r"['\"]([A-Za-z_][\w]{0,40})['\"]\s*[!=]==?\s*([\w.\[\]\s()]{1,60})", js):
        if tagish(cm.group(2)): out.add(cm.group(1))
    # one compared word is a guard ("rows[0][0] === 'Total'"), not a parser: judged from two tags on
    return out if len(out) >= 2 else set()
    return out


def planner_write_check(cells, trange):
    """3.0.0: the certified Planner writes only through the guarded pattern - the __set target is an empty cell, every write
    is a PALO.SETDATAIF whose condition is the guard (AND($D$g=1, value<>"")) with splash FALSE(), and the guard compares the
    payload's stamp with the live stamp (EXACT) and needs the writable flag (not Actual, a base element: PALO.ETYPE).
    Returns the lines that fail (an edited sheet: re-compile it)."""
    out = []
    m_ = re.match(r'^\$?([A-Z]{1,3})\$?(\d+)$', trange or '')
    if not m_: return ['the widget has no __set target cell (data.trange) - the Planner cannot save; re-compile it']
    tc = cells.get((L.colnum(m_.group(1)), int(m_.group(2))))
    if tc and (tc.get('f') or tc.get('v') not in (None, '')): out.append('its target %s is not empty - __set would overwrite it' % trange)
    writes = [(k, c['f']) for k, c in cells.items() if c.get('f') and re.search(r'PALO\.SETDATA', c['f'], re.I)]
    if not writes: out.append('no write cell (PALO.SETDATAIF) on its sheet - the Planner cannot save; re-compile it')
    for (cc, rr), f in writes:
        g = re.match(r'^PALO\.SETDATAIF\(AND\(\$D\$(\d+)=1,D\d+<>""\),D\d+,FALSE\(\),rngDB,', f)
        if not g:
            out.append('%s%d is not the guarded write (PALO.SETDATAIF(AND($D$<guard>=1,<value><>""),<value>,FALSE(),...)): %s' % (L.colname(cc), rr, f[:90])); continue
        gf = (cells.get((4, int(g.group(1)))) or {}).get('f') or ''
        gm = re.match(r'^IF\(AND\(EXACT\(D\d+,D(\d+)\),D(\d+)=1\),1,0\)$', gf)
        if not gm: out.append('D%s (the guard of %s%d) is not IF(AND(EXACT(<payload stamp>,<live stamp>),<writable>=1),1,0)' % (g.group(1), L.colname(cc), rr)); continue
        wf = (cells.get((4, int(gm.group(2)))) or {}).get('f') or ''
        if 'PALO.ETYPE' not in wf or '"numeric"' not in wf: out.append('D%s (the writable flag) does not test for a base element (PALO.ETYPE ... "numeric")' % gm.group(2))
        sf = (cells.get((4, int(gm.group(1)))) or {}).get('f') or ''
        if '&"^"&' not in sf: out.append('D%s (the live stamp) is not <version>&"^"&<element>' % gm.group(1))
    return sorted(set(out))


def check(path, values=None, nodb=False):
    z = zipfile.ZipFile(path); book = L.load_book(z); ss = shared_strings(z)
    cards = widget_cells(book)
    err, warn, info, n = [], [], [], 0
    vals = (values or {}).get('cells') or {}
    for sn, sh in book['sheets'].items():
        cells = None
        for _, p in sh.elements:
            if p.get('type') != 'widget': continue
            n += 1
            nm = L.el_name(p); where = 'widget %s (%s)' % (nm, sn)
            try: d = json.loads(p.get('data') or '{}')
            except ValueError: d = {}
            html = d.get('cnt') or ''
            # 1) the HTML itself; the certified chart widget must be the asset exactly (an edited copy is no longer certified)
            certified = 'id="jx-chart"' in html
            cert_ = next((k for k in CERTS if ('<script type="application/json" id="%s">' % k if k in G1_CERTS else 'id="%s"' % k) in html), None)
            old_ = cert_ and os.path.isfile(CERTS[cert_][0]) and html != open(CERTS[cert_][0], encoding='utf8').read() and \
                __import__('hashlib').sha256(html.encode('utf8')).hexdigest() in cert_history().get(os.path.basename(CERTS[cert_][0]), ())
            if old_:   # 3.0.0 Round F (CERT_HISTORY): an earlier certified version - the report still passes
                info.append('%s: html - an earlier certified version of the %s widget (an older look) - re-compile the report for the '
                            'current look' % (where, 'chart' if cert_ == 'jx-chart' else cert_[3:]))
            elif cert_ and os.path.isfile(CERTS[cert_][0]) and html != open(CERTS[cert_][0], encoding='utf8').read():
                err.append('%s: html - the certified %s widget was edited (it differs from assets/widgets/%s) - '
                           're-compile it, or treat it as a bespoke widget' % (where, 'chart' if cert_ == 'jx-chart' else cert_[3:],
                                                                                os.path.basename(CERTS[cert_][0])))
            if html and 'function __exec' not in html:
                err.append('%s: html - no function __exec(params): Jedox has nothing to call, the widget never draws' % where)
            if html and NODE:   # the widget's own scripts must at least parse (a dropped bracket = a blank card in Jedox)
                for i_, js in enumerate(re.findall(r'(?is)<script(?![^>]*application/json)[^>]*>(.*?)</script>', html)):
                    if not js.strip() or re.search(r'(?i)@license|/\*!', js[:400]): continue
                    tf = os.path.join(tempfile.mkdtemp(), 's%d.js' % i_); open(tf, 'w', encoding='utf8').write(js)
                    r_ = subprocess.run([NODE, '--check', tf], capture_output=True, text=True)
                    if r_.returncode != 0:
                        msg = next((l for l in r_.stderr.splitlines() if 'Error' in l), (r_.stderr.strip().splitlines() or ['?'])[0])
                        err.append('%s: html - its script does not parse: %s' % (where, msg.strip()[:120]))
            if html:
                tmp = os.path.join(tempfile.mkdtemp(), 'w.html'); open(tmp, 'w', encoding='utf8').write(html)
                r = subprocess.run([sys.executable, '-I', '-B', os.path.join(HERE, 'html_check.py'), tmp, '--widget'], capture_output=True, text=True)
                for l in r.stdout.splitlines():
                    if l.startswith('ERROR'): err.append('%s: html - %s' % (where, l[6:].strip()))
                if r.returncode not in (0, 1) or 'RESULT' not in r.stdout:
                    err.append('%s: html - html_check.py did not finish (%s)' % (where, (r.stderr.strip().splitlines() or ['no output'])[-1][:120]))
            else:
                err.append('%s: html - the widget has no HTML' % where)
            # 2) the feed
            rng = L.parse_range(p.get('dsrc') or '')
            if not rng:
                if not nodb: err.append('%s: feed - no feed range (dsrc): the widget reads nothing from the cube' % where)
                continue
            fs = rng[0] or sn
            fsh = book['sheets'].get(fs)
            if not fsh: err.append('%s: feed - its feed sheet "%s" does not exist' % (where, fs)); continue
            cells = sheet_cells(fsh, ss)
            _, c1, r1, c2, r2 = rng
            tags, reads, typed, varreads, iferr = [], 0, 0, 0, 0
            ftag_formula = False   # C21: a tag written as a formula (=B3, ="KPI"&1) is unknown offline - no tag ERROR then
            for rr in range(r1, r2 + 1):
                t = cells.get((c1, rr)); v = cells.get((c1 + 1, rr)) if c2 > c1 else None
                if not t: continue
                tag = (t['v'] if not t['f'] else (re.fullmatch(r'"((?:[^"]|"")*)"', t['f']) or [None, None])[1]) or ''
                if t['f'] and not re.fullmatch(r'"((?:[^"]|"")*)"', t['f']): ftag_formula = True
                tag = str(tag).strip()
                if tag: tags.append((tag, rr))
                if tag in CONSTANT_TAGS: continue     # a flag the widget is built with (COST 1/0, k_cost), not data
                if v and v['f'] and re.fullmatch(r"\$?[A-Z]{1,3}\$?\d+", v['f']):   # =Z27: follow the reference once
                    ref_ = re.match(r"\$?([A-Z]{1,3})\$?(\d+)", v['f'])
                    v = cells.get((L.colnum(ref_.group(1)), int(ref_.group(2)))) or v
                if v:
                    f = v['f'] or ''
                    if 'PALO.DATA' in f.upper():
                        reads += 1
                        # a filter: an @variable or a workbook name other than the connection names (rngDB / rngCube / rngLanguage)
                        if '@' in f or [x for x in re.findall(r'\b(rng\w+)', f) if x.lower() not in ('rngdb', 'rngcube', 'rnglanguage')]:
                            varreads += 1
                        if re.search(r'(?i)\bIFERROR\s*\(', f): iferr += 1
                    elif (not f and v['t'] != 'str' and v['v'] not in (None, '') and re.fullmatch(r'-?[\d.]+(E-?\d+)?', str(v['v']))) or \
                            (f and re.fullmatch(r'"?-?[\d.]+(E-?\d+)?"?', f)):
                        typed += 1                    # a number typed in (also as ="123")
            if typed and not reads and not nodb:
                err.append('%s: feed - %d typed number(s) and no cube read: a DB-fed widget reads PALO.DATAC with the filters\' @variables' % (where, typed))
            elif typed and not nodb:
                warn.append('%s: feed - %d typed number(s) next to the cube reads (allowed only for constants such as k_cost)' % (where, typed))
            if reads and not varreads:
                err.append('%s: feed - none of its %d cube reads follows a filter (@variable): the widget never changes' % (where, reads))
            if iferr:
                warn.append('%s: iferror - IFERROR around %d feed read(s): it catches nothing (an empty cell is 0)' % (where, iferr))
            cases, labels = parser_tags(html)
            ftags = {t for t, _ in tags}
            if cases is None or not cases:
                warn.append('%s: tags - not checked: the widget does not use the template feed parser (parseParams with case tags)' % where)
                cases, labels = set(), set()
                own = set() if re.search(r'function\s+parseParams\s*\(', html) else \
                    own_parser_tags('\n'.join(re.findall(r'(?is)<script(?![^>]*application/json)[^>]*>(.*?)</script>', html)))
                if own and ftags and not ftag_formula and not ({t_.lower() for t_ in own} & {t_.lower() for t_ in ftags}):
                    err.append('%s: tags - its own parser compares the feed\'s tags with %s, the feed carries %s - none of them matches: '
                               'it draws no data' % (where, ', '.join(sorted(own)[:8]), ', '.join(sorted(ftags)[:8])))
            if cert_ and CERTS[cert_][1]:   # D29: the What-If / Commentary widget's own tags
                need = [t_ for t_ in CERTS[cert_][1] if t_ not in ftags]
                if need: err.append('%s: tags - the certified %s widget needs %s in its feed' % (where, cert_[3:], ', '.join(need)))
            if cert_ == 'jx-planner':   # 3.0.0 (opt-in): the Planner's guarded write cells as the compiler writes them
                for e_ in planner_write_check(cells, d.get('trange') or ''): err.append('%s: write - %s' % (where, e_))
            if certified:
                need = [t_ for t_ in ('VIEWS', 'SER_V', 'SER_C') if t_ not in ftags]
                if not ({'MON', 'EL'} & ftags): need.append('MON or EL')
                if need: err.append('%s: tags - the certified widget needs %s in its feed' % (where, ', '.join(need)))
            if cases and not (ftags & cases):
                err.append('%s: tags - the feed carries none of the tags the widget parses (%s); it draws its "no data" state'
                           % (where, ', '.join(sorted(cases)[:8])))
            unknown = sorted(t for t in ftags if cases and t not in cases and t not in labels)
            if unknown and cases:
                warn.append('%s: tags - feed tag(s) the widget never reads: %s' % (where, ', '.join(unknown[:8])))
            miss = sorted(t for t in labels if t not in ftags and t not in ('s',) and t not in OPTIONAL_FLAGS)
            if miss and cases and not (cert_ and CERTS[cert_][1]):   # D29: a certified widget's optional tags (checked above)
                warn.append('%s: tags - label tag(s) the widget reads but the feed lacks (it falls back): %s' % (where, ', '.join(miss[:8])))
            if values is not None:
                nums = []
                for _, rr in tags:
                    v = vals.get('%s!%s%d' % (fs, L.colname(c1 + 1), rr))
                    v = v[0] if isinstance(v, list) else v
                    if isinstance(v, (int, float)) and not isinstance(v, bool): nums.append(v)
                if reads and (not nums or all(x == 0 for x in nums)):
                    err.append('%s: empty - every feed value is 0 / empty in the default selection' % where)
            # 3) size: a width fixed in the HTML against the card
            card = cards.get(nm)
            fixed = [int(x) for x in re.findall(r'(?:body|html|#root|\.root|\.wrap\w*)\s*\{[^}]*?\bwidth\s*:\s*(\d{3,4})px', H.unescape(html))]
            if card and fixed and max(fixed) > card[0] + 2:
                err.append('%s: size - the HTML fixes a width of %d px, its card is %d px: it is cut' % (where, max(fixed), card[0]))
    for x in err: print('ERROR ' + x)
    for x in warn: print('WARN  ' + x)
    for x in info: print('INFO  ' + x)
    print('WIDGETS: %s - %d widget(s), %d error(s), %d warning(s)' % ('FAIL' if err else 'PASS', n, len(err), len(warn)))
    return 1 if err else 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); sys.exit(0)
    vp = a[a.index('--values') + 1] if '--values' in a else None
    sys.exit(check(a[0], json.load(open(vp, encoding='utf8')) if vp else None, '--no-db' in a))
