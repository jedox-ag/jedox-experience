#!/usr/bin/env python3
"""Checks added 2026-11-10 after the Retail review (8 defects that wss_validate.py passed). Used by wss_validate.py.

  dropdowns   : a dropdown (data validation) whose list source is empty or gone, or still lists the skeleton's
                elements on another database; with --schema every listed element must exist in the live dimension.
  variables   : one name = one meaning (varMonth never holds years); the same @variable must mean the same thing in
                every report validated together (Jedox @variables are session-wide); a variable read on screen must
                be set by a ComboBox that is ON the canvas (or by setval / define_variable).
  styles      : one input blue (#E9F3F7) in cell fills AND conditional formats; cells that were emptied but keep the
                skeleton's formatting (stray bands).
"""
import colorsys, glob, html as _html, json, os, re
import wss_layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
SKEL_DIR = os.path.join(HERE, '..', 'assets', 'skeletons')
INPUT_BLUE = 'E9F3F7'
_SKEL_CACHE = {}


def unq(s): return _html.unescape(s or '')


# ------------------------------------------------------------------ container (skeleton) detection
def _fingerprint(book):
    names = set(re.findall(r'<definedName [^>]*name="([^"]+)"', book['wb']))
    return set(book['sheets']) | names


def skeletons():
    if not _SKEL_CACHE:
        for f in sorted(glob.glob(os.path.join(SKEL_DIR, '*.wss'))):
            try:
                b = L.load_book(f); _SKEL_CACHE[os.path.basename(f)] = b
            except Exception: pass
    return _SKEL_CACHE


def container_of(book):
    fp = _fingerprint(book); best, score = None, 0.0
    for nm, sb in skeletons().items():
        sfp = _fingerprint(sb)
        j = len(fp & sfp) / max(1, len(fp | sfp))
        if j > score: best, score = nm, j
    return (best, skeletons()[best]) if best and score >= 0.5 else (None, None)


def db_of(book):
    for sh in book['sheets'].values():
        m = re.search(r'localhost/([\w.-]+)', sh.xml + unq(sh.emb))
        if m: return m.group(1)
    return None


# ------------------------------------------------------------------ subsets and picklists
def subset_lists(text):
    """[(dimension, [picklist elements], [hfilter elements])] for every PALO.SUBSET in text."""
    out = []
    for m in re.finditer(r'PALO\.SUBSET\(\s*[^,]+,\s*"([^"]+)"', text):
        rest = text[m.end():m.end() + 1500]
        pk = re.search(r'PALO\.PICKLIST\(\s*\{([^}]*)\}', rest)
        nxt = re.search(r'PALO\.SUBSET\(', rest)
        if pk and nxt and nxt.start() < pk.start(): pk = None
        items = re.findall(r'"((?:[^"]|"")*)"', pk.group(1)) if pk else []
        hf = re.search(r'PALO\.HFILTER\(\s*"([^"]+)"', rest)
        if hf and nxt and nxt.start() < hf.start(): hf = None
        out.append((m.group(1), items, [hf.group(1)] if hf else []))
    return out


def dropdowns(book):
    """Every dropdown: dict(sheet, name, cells, source, kind, dim, elems, formula1)."""
    res = []
    for sn, sh in book['sheets'].items():
        els = {L.el_name(p): p for _, p in sh.elements if p.get('type') == 'dval'}
        cells = {}
        for m in re.finditer(r'<cell_attribute col="(\d+)" row="(\d+)">(.*?)</cell_attribute>', sh.emb or '', re.S):
            a = re.search(r'<attribute name="&quot;dval&quot;" value="(.*?)"/>', m.group(3), re.S)
            if not a: continue
            try: d = json.loads(unq(a.group(1)))
            except ValueError: continue
            cfg = d[1] if isinstance(d, list) and len(d) > 1 and isinstance(d[1], dict) else {}
            ref = '%s%d' % (L.colname(int(m.group(1)) + 1), int(m.group(2)) + 1)
            cells.setdefault(cfg.get('wselName') or '?', []).append((ref, cfg))
        for nm in set(els) | set(cells):
            p = els.get(nm) or {}
            cl = cells.get(nm, [])
            src = p.get('dsrc') or next((c.get('formula1') for _, c in cl if c.get('formula1')), '') or ''
            dim, elems, kind = None, [], 'range'
            g = next((c.get('_gendata') for _, c in cl if isinstance(c.get('_gendata'), list) and c['_gendata'] and c['_gendata'][0] and c['_gendata'][0][0] != -1), None)
            if 'PALO.SUBSET' in src or g:
                kind = 'subset'
                sl = subset_lists(src)
                if sl: dim, elems = sl[0][0], sl[0][1]
                if g and not elems:
                    try:
                        dim = dim or g[0][2]
                        pk = g[1]['subset'].get('pick') or {}
                        elems = (pk.get('elems') or {}).get('value') or []
                    except (KeyError, IndexError, TypeError, AttributeError): pass
            res.append({'sheet': sn, 'name': nm, 'cells': [r for r, _ in cl], 'element': bool(p), 'source': src,
                        'kind': kind, 'dim': dim, 'elems': elems, 'formula1': [c.get('formula1') for _, c in cl if c.get('formula1')]})
    return res


def resolve_source(book, src, sheet):
    """'=rngTargetList' / '=Parameter!$B$24:$D$29' / '=$B$2:$B$9' -> (sheet, c1, r1, c2, r2) or None."""
    s = (src or '').strip().lstrip('=')
    if not s or '(' in s: return None
    m = re.search(r'<definedName [^>]*name="%s"[^>]*>([^<]*)</definedName>' % re.escape(s), book['wb'])
    if m: s = unq(m.group(1)).lstrip('=')
    r = L.parse_range(s)
    if not r: return ('#REF', 0, 0, 0, 0) if '#REF' in s else None
    return (r[0] or sheet,) + r[1:]


def check_dropdowns(book, schema, err, warn):
    cname, cbook = container_of(book)
    my_db, sk_db = db_of(book), (db_of(cbook) if cbook else None)
    sk_lists = {}
    if cbook:
        for d in dropdowns(cbook): sk_lists[(d['sheet'], d['name'])] = d['elems']
    _, shown = shown_ranges(book)
    for d in dropdowns(book):
        where = '%s %s (%s)' % (d['sheet'], d['name'], ', '.join(d['cells'][:4]) or 'no cells')
        seen = any(visible_cell(book, d['sheet'], c, shown) for c in d['cells'])
        out = err if seen else warn   # a dropdown nobody can open (no cells, or a hidden sheet no frame shows) is a WARN
        if d['kind'] == 'range':
            for f1 in [d['source']] + d['formula1']:
                r = resolve_source(book, f1, d['sheet'])
                if not r: continue
                if r[0] == '#REF':
                    out.append('dropdown %s lists from %s, which is #REF! - the list is empty; restore the named range' % (where, f1)); break
                sh = book['sheets'].get(r[0])
                if not sh:
                    out.append('dropdown %s lists from %s on sheet "%s", which is not in this file' % (where, f1, r[0])); break
                filled = [k for k in sh.used if r[1] <= k[0] <= r[3] and r[2] <= k[1] <= r[4]]
                if not filled:
                    out.append('dropdown %s lists from %s (%s!%s%d:%s%d), which is EMPTY - the dropdown opens with no choices. '
                               'Restore the source cells from the skeleton (they are machinery: never blank them) or point it at a '
                               'live list with --dval-source / --dval-list' % (where, f1, r[0], L.colname(r[1]), r[2], L.colname(r[3]), r[4]))
                    break
        else:
            if schema and d['dim'] and not d['dim'].startswith(('#', '_')):
                live = schema.get(d['dim'])
                if live is None:
                    out.append('dropdown %s lists dimension "%s", which the live schema does not have' % (where, d['dim']))
                else:
                    miss = [e for e in d['elems'] if e not in live]
                    if miss:
                        out.append('dropdown %s lists %s, not in the live dimension %s - those choices are empty; re-bind with '
                                   '--dval-list %s "%s" "<live elements>"' % (where, ', '.join(miss[:6]), d['dim'], d['name'], d['dim']))
            elif d['elems'] and my_db and sk_db and my_db != sk_db and sk_lists.get((d['sheet'], d['name'])) == d['elems']:
                out.append('dropdown %s still lists the skeleton\'s %s elements (%s) from %s on database %s - re-bind it to live '
                           'elements with --dval-list (or confirm them with --schema)' % (where, d['dim'], ', '.join(d['elems'][:5]), cname, my_db))
        if d['cells'] and not d['element']:
            warn.append('dropdown cells %s refer to %s, whose dropdown element is gone - restore it with --copy-element or '
                        'clear the cells with --clear-range' % (', '.join(d['cells'][:4]), d['name']))


def check_subset_literals(book, schema, err, warn):
    """ComboBox / cell PALO.SUBSET picklists and HFILTER roots: live elements only."""
    cname, cbook = container_of(book)
    my_db, sk_db = db_of(book), (db_of(cbook) if cbook else None)
    sk = {}
    if cbook:
        for sn, sh in cbook['sheets'].items():
            for _, p in sh.elements:
                if p.get('formel_type') == 'ComboBox': sk[(sn, L.el_name(p))] = subset_lists(p.get('dsrc') or '')
    for sn, sh in book['sheets'].items():
        for _, p in sh.elements:
            if p.get('formel_type') != 'ComboBox': continue
            nm = L.el_name(p)
            for dim, items, hf in subset_lists(p.get('dsrc') or ''):
                if schema and not dim.startswith(('#', '_')):
                    live = schema.get(dim)
                    if live is None: err.append('ComboBox %s lists dimension "%s", which the live schema does not have' % (nm, dim)); continue
                    try: sv = json.loads(p.get('data') or '{}').get('selval')
                    except ValueError: sv = None
                    if sv not in (None, '') and str(sv) not in live and not str(sv).startswith('#'):
                        err.append('ComboBox %s opens on "%s", which is not in the live dimension %s - set a live default' % (nm, sv, dim))
                    miss = [e for e in items + hf if e not in live]
                    if miss: err.append('ComboBox %s uses %s, not in the live dimension %s - re-bind with --picklist %s "<live elements>"'
                                        % (nm, ', '.join(miss[:6]), dim, dim))
                elif items and my_db and sk_db and my_db != sk_db and any(items == s[1] for s in sk.get((sn, nm), [])):
                    warn.append('ComboBox %s still lists the skeleton\'s %s picklist (%s) - check it against the live schema '
                                '(--schema) or re-bind with --picklist' % (nm, dim, ', '.join(items[:5])))


# ------------------------------------------------------------------ variables
MONTHS = r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|m\d{1,2}\b|\d{4}[-/.]\d{1,2}$|\d{1,2}[-/.]\d{4}$)'


def value_kind(v):
    v = str(v or '').strip()
    if not v: return None
    if re.fullmatch(r'\d{4}', v): return 'year'
    if re.fullmatch(r'\d{4}\s*-?\s*Q[1-4]|Q[1-4]\s*\d{4}', v, re.I): return 'quarter'
    if re.match(MONTHS, v, re.I) or re.fullmatch(r'\d{4}[-/.]\d{1,2}', v): return 'month'
    return 'element'


def shown_ranges(book):
    """(names on any canvas grid, [(sheet, c1, r1, c2, r2)] of every frame placed on a canvas)."""
    on_grid, shown = set(), []
    for sn, sh in book['sheets'].items():
        g = sh.canvas()
        if not g: continue
        for c, _ in L.iter_cells(g):
            on_grid.add(c.get('name'))
            if c.get('kind') == 'frame' and c.get('sheet') in book['sheets']:
                fp = next((p for _, p in book['sheets'][c['sheet']].elements if p.get('type') == 'frame' and L.el_name(p) == c.get('name')), None)
                r = L.parse_range(fp.get('lctn')) if fp else None
                if r: shown.append((c['sheet'],) + r[1:])
    return on_grid, shown


def visible_cell(book, sheet, ref, shown):
    r = L.parse_range(ref)
    if not r: return False
    if book['state'].get(sheet) == 'visible' and book['sheets'][sheet].canvas() is None: return True
    return any(s == sheet and a <= r[1] <= c and b <= r[2] <= d for s, a, b, c, d in shown)


def combo_info(book):
    """{var: [dict(name, sheet, dim, kind, on_canvas)]} for every ComboBox."""
    on_grid, shown = shown_ranges(book)
    def in_frame(sn, p):
        r = L.parse_range(p.get('lctn'))
        return bool(r) and any(s == sn and a <= r[1] <= c and b <= r[2] <= d for s, a, b, c, d in shown)
    info = {}
    for sn, sh in book['sheets'].items():
        for _, p in sh.elements:
            if p.get('formel_type') != 'ComboBox': continue
            try: d = json.loads(p.get('data') or '{}')
            except ValueError: d = {}
            named = d.get('tnamedrange') or ''
            tv = d.get('tvar') or named or (re.findall(r'@(\w+)', p.get('trgt') or '') or [None])[0]
            tv = re.sub(r'\W', '', tv or '')
            if not tv: continue
            sl = subset_lists(p.get('dsrc') or '')
            kinds = {value_kind(x) for x in (sl[0][1] if sl else [])} | {value_kind(d.get('selval'))}
            kinds.discard(None)
            kind = kinds.pop() if len(kinds) == 1 else ('mixed' if kinds else None)
            nm = L.el_name(p)
            info.setdefault(tv, []).append({'name': nm, 'sheet': sn, 'dim': sl[0][0] if sl else None, 'kind': kind, 'named': bool(named),
                                            'label': d.get('label'),
                                            'on_canvas': nm in on_grid or in_frame(sn, p) or (book['state'].get(sn) == 'visible' and sh.canvas() is None)})
    return info


_FAMILY = {}


def family_meanings():
    """{var: kind} as the skeleton family uses it (e.g. varMonth = 'year' in all skeletons). Other reports on a tenant
    with this family share these meanings, so a build must too."""
    if not _FAMILY:
        acc = {}
        for b in skeletons().values():
            for v, combos in combo_info(b).items():
                for c in combos:
                    if c['kind'] in ('year', 'month', 'quarter'): acc.setdefault(v, set()).add(c['kind'])
        _FAMILY.update({v: k.pop() for v, k in acc.items() if len(k) == 1})
    return _FAMILY


def check_variables(book, reads, setters_other, err, warn):
    """reads: {var: count}; setters_other: vars set by setval / define_variable / open actions."""
    info = combo_info(book)
    fam = family_meanings()
    for v, combos in info.items():
        kinds = {c['kind'] for c in combos if c['kind'] in ('year', 'month', 'quarter')}
        if len(kinds) > 1:
            err.append('@%s is set with %s by different ComboBoxes in this report - one name, one meaning' % (v, ' and '.join(sorted(kinds))))
        for k in kinds:
            if v in fam and fam[v] != k:
                alt = {'month': 'varPeriod', 'year': 'varYear', 'quarter': 'varQuarter'}[k]
                err.append('@%s holds %sS here, but in the skeleton family (and every report built from it on the tenant) @%s holds %sS - '
                           'Jedox @variables are shared by all open reports, so one of them shows #VALUE!. Give this selector its own '
                           'name: --rename-var %s %s' % (v, k.upper(), v, fam[v].upper(), v, alt))
    reads = dict(reads)
    for v, combos in info.items():   # a ComboBox that writes a named range: its readers use the bare name
        if any(c.get('named') for c in combos): reads[v] = named_reads(book, v)
    for v, n in reads.items():
        if v in setters_other or v not in info or not n: continue
        if not any(c['on_canvas'] for c in info[v]):
            names = ', '.join('%s on %s' % (c['name'], c['sheet']) for c in info[v])
            err.append('@%s is read by %d formula(s) but no ComboBox ON THE CANVAS sets it (%s) - the report silently inherits '
                       'whatever another open report set; put the ComboBox on the canvas (--layout filters)' % (v, n, names))
    return info


def named_reads(book, name):
    n = 0
    for sh in book['sheets'].values():
        for f in re.findall(r'<f[^>]*>(.*?)</f>', sh.xml, re.S):
            f = re.sub(r'"[^"]*"', '', unq(f))
            n += len(re.findall(r'(?<![\w.@!$])%s(?![\w(!])' % re.escape(name), f))
        for _, p in sh.elements:
            for k, v in p.items():
                if isinstance(v, str) and v.startswith('=') and k not in ('trgt',):
                    n += len(re.findall(r'(?<![\w.@!$])%s(?![\w(!])' % re.escape(name), re.sub(r'"[^"]*"', '', v)))
    return n


def cross_file_variables(infos):
    """infos: {file: {var: [combo dict]}} -> errors for variables whose meaning differs between files."""
    err = []
    allv = {}
    for f, info in infos.items():
        for v, combos in info.items():
            sig = {(c['dim'], c['kind']) for c in combos if c['kind']}
            if sig: allv.setdefault(v, {})[f] = sig
    for v, per in allv.items():
        sigs = {s for ss in per.values() for s in ss}
        if len({k for _, k in sigs}) > 1 or len({d for d, _ in sigs if d}) > 1:
            err.append('@%s means different things in the reports validated together: %s - Jedox @variables are shared by every '
                       'report open in the session, so the second report shows #VALUE!. Rename one (--rename-var), e.g. varYear for years'
                       % (v, '; '.join('%s: %s' % (os.path.basename(f), ', '.join('%s %s' % (k, d) for d, k in sorted(s, key=str)))
                                       for f, s in per.items())))
    return err


# ------------------------------------------------------------------ styles
def _hls(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return colorsys.rgb_to_hls(r, g, b)


def is_input_blue(h):
    hh, ll, ss = _hls(h)
    return 0.47 <= hh <= 0.62 and ll >= 0.85 and ss >= 0.2


def check_styles(book, err, warn, tokens):
    blues = sorted({c for c in book['fill_colours'] + book['dxf_colours'] if is_input_blue(c) and c != INPUT_BLUE})
    if blues:
        where = []
        for c in blues:
            w = []
            if c in book['fill_colours']: w.append('cell fill')
            if c in book['dxf_colours']: w.append('conditional format')
            where.append('#%s (%s)' % (c, ', '.join(w)))
        err.append('input cells use another blue than the input token #%s: %s - every input / planning cell is #%s; '
                   'fix with --recolor %s %s' % (INPUT_BLUE, ', '.join(where), INPUT_BLUE, blues[0], INPUT_BLUE))
    off = sorted({'#' + c for c in book['fill_colours'] + book['dxf_colours']} - tokens - {'#' + INPUT_BLUE} - {'#' + b for b in blues})
    if off: warn.append('cell fills / conditional formats outside the token set: %s' % ', '.join(off[:12]))


def check_leftovers(book, err, warn):
    """Cells the skeleton filled with content that are now empty but still carry its formatting."""
    cname, cbook = container_of(book)
    if not cbook: return
    for sn, sh in book['sheets'].items():
        ssh = cbook['sheets'].get(sn)
        if not ssh: continue
        left = []
        for key, s in sh.styled.items():
            if key in sh.used or key not in ssh.used: continue
            fill = book['fill_of_style'](s)
            if fill and fill != 'FFFFFF': left.append((key, fill))
        if len(left) >= 3:
            cs = [k[0] for k, _ in left]; rs = [k[1] for k, _ in left]
            fills = sorted({'#' + f for _, f in left})
            err.append('sheet %s: %d cells were emptied but keep the skeleton\'s formatting (%s%d:%s%d, fills %s) - a stray band '
                       'that is not part of this report; clear it with --clear-range "%s" %s%d:%s%d'
                       % (sn, len(left), L.colname(min(cs)), min(rs), L.colname(max(cs)), max(rs), ', '.join(fills[:5]),
                          sn, L.colname(min(cs)), min(rs), L.colname(max(cs)), max(rs)))


def load_schema(path):
    if not path: return None
    d = json.load(open(path, encoding='utf8'))
    d = d.get('schema', d)
    return {k: set(v) for k, v in d.items() if isinstance(v, list)}
