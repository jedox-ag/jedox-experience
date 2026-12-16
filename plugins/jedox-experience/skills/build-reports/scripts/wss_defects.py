#!/usr/bin/env python3
"""Fix the documented skeleton defects automatically (2.0.0, fix 4). Called by wss_retarget.py ("fix_defects", default
true); can also run alone:

  python3 -I wss_defects.py IN.wss OUT.wss [plan.json]

Why: the Head of Sales note (section 11) documents that its Month ComboBox writes to a named range; a retarget
(2026-11-18) did not fix it and the report showed "'=@=Month' parsing failed". Every mechanical defect class the
skeleton notes document is fixed here, for every skeleton, and printed as FIXED / NOT FIXED:

  D1 ComboBox target   writes a named range or an invalid target (tnamedrange "Month", tvar "=Month") while the
                       formulas read @var<Name> -> writes @var<Name> (data.tvar, trgt =@var, tnamedrange "")
  D2 never-set flag    an element visibility / flag property "=@varX" where nothing sets @varX (@varShowFilter)
                       -> "=TRUE" (the element is shown, as the reference screenshot shows it)
  D3 uninitialised     a variable read by formulas that nothing sets (varMonthly, the year of a dead macro ...) ->
                       initialised by the workbook OPEN event (setval from a new Parameter cell rngInit_<var>), with
                       the value from plan "var_defaults", the ComboBox default for it, or the known default
  D4 duplicate names   identical defined names (same name, scope and target, merge artefacts) -> one kept
  D5 typo sheet        "Sales Dahboard" -> "Sales Dashboard" (import-safe --rename-sheet; opt-in with plan "fix_typos":
                       true, because the build's later operations name the sheet as it is - otherwise a NOTE)
  D6 frame caption     a frame's label / tooltip from the skeleton ("Bottom Up", "P&L Snapshot") -> empty
  D7 frame last row    a frame whose last row / column holds content (Jedox does not draw it) -> one empty spare row /
                       column added to its range when that one is empty, else NOT FIXED (DynaRange frames: --fit-frame)
  D8 filter label     a ComboBox labelled with a plain text that is not the name of the dimension it selects - a
                       skeleton's "Legal Entity" left on a filter retargeted to Location, a role word such as "Period"
                       over Month (user rule 2026-11-21) -> the live dimension name; a second selector on the same
                       dimension (Comparison) keeps its own word; a label from a formula (translation) is left alone
(Already in wss_retarget.py: stale define_variable(...,2014), unused #REF! names, external workbook references,
hard-wired connections. Semantic defects - YoY base, Top-N order, cost signs - stay listed in the notes: a compiled
report (wss_compile.py) does not inherit skeleton formulas at all.)
"""
import html, json, os, re, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wss_ops as O  # noqa: E402
import wss_layout as L  # noqa: E402

KNOWN_DEFAULTS = {'varshowfilter': '1', 'varmonthly': '0', 'varpovsmt': '1', 'varpovsbo': '1'}
TYPO_SHEETS = {'Sales Dahboard': 'Sales Dashboard'}
UQ = {'&quot;': '"', '&apos;': "'"}
CASE = {}   # lower-case variable -> its spelling in the file


def _els(b, part):
    return re.findall(r'<worksheet_element>.*?</worksheet_element>', b.f.get(part, ''), re.S)


def _props(el):
    return {k.split('?')[0]: html.unescape(v) for k, v in
            re.findall(r'<wse_property key="([^"]*)"><vt_value><vt_\w+>(.*?)</vt_\w+>', el, re.S)}


def variable_map(b):
    """(reads {var: count}, setters set) over the whole workbook - setters include ComboBoxes, setval actions (open
    event, buttons), HYPERLINK target variables, button "dst" and live (uncommented) define_variable lines."""
    reads, setters = {}, set()
    texts = []
    for fn, x in b.f.items():
        if not isinstance(x, str): continue
        if '/worksheets/' in fn:
            texts += [html.unescape(f) for f in re.findall(r'<f[^>]*>(.*?)</f>', x, re.S)]
        if 'embeddedObject' in fn:
            for el in re.findall(r'<worksheet_element>.*?</worksheet_element>', x, re.S):
                p = _props(el)
                if p.get('type') == 'macromdl':
                    src = re.sub(r'/\*.*?\*/', '', p.get('src') or '', flags=re.S)
                    src = re.sub(r'//[^\n]*', '', src)
                    setters |= {v.lower() for v in re.findall(r"define_variable\(\s*'(\w+)'", src)}
                    continue
                for k, v in p.items():
                    if k in ('trgt',): continue
                    if k == 'data' and p.get('type') == 'widget': continue
                    if isinstance(v, str): texts.append(v)
                d = {}
                try: d = json.loads(p.get('data') or '{}')
                except ValueError: pass
                if p.get('formel_type') == 'ComboBox' and re.fullmatch(r'\w+', str(d.get('tvar') or '')) and not d.get('tnamedrange'):
                    setters.add(str(d['tvar']).lower())
                raw = json.dumps(p)
                setters |= {m.lower() for m in re.findall(r'\\"t\\"\s*:\s*\\"v\\"\s*,\s*\\"r\\"\s*:\s*\\"(\w+)\\"', raw)}
                setters |= {m.lower() for m in re.findall(r'\\"dst\\"\s*:\s*\[\s*\\"@(\w+)\\"', raw)}
    for t in texts:
        setters |= {m.lower() for m in re.findall(r'HYPERLINK\(.*?,\s*"@(\w+)"\s*\)', t, re.I)}
        # in a formula a "@var" inside a string literal is no read (HYPERLINK targets); XML / JSON values keep their quotes
        body = re.sub(r'"(?:[^"]|"")*"', '""', t) if t.lstrip().startswith('=') or not t.lstrip().startswith(('<', '{', '[')) else t
        for v in re.findall(r'@(\w+)', body):
            reads[v.lower()] = reads.get(v.lower(), 0) + 1
            CASE.setdefault(v.lower(), v)
    return reads, setters


def fix(src, dst, plan=None):
    plan = plan or {}
    b = O.Book(src)
    out = []
    reads, setters = variable_map(b)
    # D1: ComboBox writing a named range / an invalid target while the formulas read @var<Name>
    for sn, (part, emb) in list(b.sheets.items()):
        for el in _els(b, emb):
            p = _props(el)
            if p.get('formel_type') != 'ComboBox': continue
            try: d = json.loads(p.get('data') or '{}')
            except ValueError: continue
            tv, nr = str(d.get('tvar') or ''), str(d.get('tnamedrange') or '')
            if re.fullmatch(r'\w+', tv) and not nr: continue
            nm = p.get('formel_name') or ''
            cands = [c for c in ('var' + re.sub(r'\W', '', nm), 'var' + re.sub(r'\W', '', nr), re.sub(r'\W', '', tv))
                     if c and c.lower() in reads]
            if not cands:
                if nr and reads.get(nr.lower()) is None:
                    out.append('NOT FIXED D1 ComboBox %s writes "%s" (named range) - no @variable of that name is read; re-bind it by hand' % (nm, nr))
                continue
            v = cands[0]
            v = next((k for k in reads if k == v.lower()), v)
            vv = re.search(r'@(%s)\b' % re.escape(v), ' '.join(x for x in b.f.values() if isinstance(x, str)), re.I)
            v = vv.group(1) if vv else v
            b.set_prop(sn, nm, 'data', merge={'tvar': v, 'tnamedrange': ''})
            b.set_prop(sn, nm, 'trgt', '=@' + v)
            setters.add(v.lower())
            out.append('FIXED D1 ComboBox %s wrote "%s" (named range / invalid target) -> =@%s, which %d formula(s) read'
                       % (nm, nr or tv, v, reads.get(v.lower(), 0)))
    # D2: visibility / flag "=@varX" that nothing sets -> TRUE
    for sn, (part, emb) in list(b.sheets.items()):
        x = b.f.get(emb, '')
        def vis(m):
            var = m.group(2)
            if var.lower() in setters or var.lower() in {k.lower() for k in (plan.get('var_defaults') or {})}: return m.group(0)
            out.append('FIXED D2 %s: %s "=@%s" - nothing sets @%s -> =TRUE (shown)' % (sn, m.group(1).split('?')[0], var, var))
            return m.group(0).replace('=@' + var, '=TRUE')
        b.f[emb] = re.sub(r'<wse_property key="(visibility_[^"]*|visible[^"]*)"><vt_value><vt_string>=@(\w+)</vt_string>', vis, x)
    reads, setters = variable_map(b)
    # D3: variables read but never set -> the workbook open event initialises them
    combos_def = {}
    for sn, (part, emb) in b.sheets.items():
        for el in _els(b, emb):
            p = _props(el)
            try: d = json.loads(p.get('data') or '{}')
            except ValueError: d = {}
            if p.get('formel_type') == 'ComboBox' and d.get('tvar') and d.get('selval') not in (None, ''):
                combos_def[str(d['tvar']).lower()] = str(d['selval'])
    vd = {k.lower(): str(v) for k, v in (plan.get('var_defaults') or {}).items()}
    missing = sorted(v for v in reads if v not in setters)
    inits = []
    for v in missing:
        val = vd.get(v) or combos_def.get(v) or KNOWN_DEFAULTS.get(v)
        if val is None:
            out.append('NOT FIXED D3 @%s is read but nothing sets it and no default is known - set plan "var_defaults" {"%s": ...} '
                       'or remove the reads' % (CASE.get(v, v), CASE.get(v, v))); continue
        inits.append((CASE.get(v, v), val))
    if inits:
        par = next((s for s in b.sheets if s.lower() == 'parameter'), None)
        if not par:
            out.append('NOT FIXED D3 %s: no Parameter sheet to hold the defaults' % ', '.join('@' + v for v, _ in inits))
        else:
            _init_vars(b, par, inits, out)
    # D6: frame captions left from the skeleton ("Bottom Up", "P&L Snapshot" ...) - the compiler clears them too
    for sn, (part, emb) in list(b.sheets.items()):
        for el in _els(b, emb):
            p = _props(el)
            if p.get('type') != 'frame': continue
            try: d = json.loads(p.get('data') or '{}')
            except ValueError: continue
            if d.get('label') or d.get('qtip'):
                nm = L.el_name(p)
                b.set_prop(sn, nm, 'data', merge={'label': '', 'qtip': ''})
                out.append('FIXED D6 frame %s on %s: the skeleton caption "%s" removed' % (nm, sn, d.get('label') or d.get('qtip')))
    # D7: a frame whose last row / column holds content - Jedox does not draw a frame's last row / column (import
    # 2026-11-19): the range grows by one empty spare row / column; when the next one is not empty it is reported
    for sn, (part, emb) in list(b.sheets.items()):
        sh = L.Sheet(sn, part, b.f.get(part, ''), emb, b.f.get(emb, ''))
        if any(q.get('type') == 'hb' for _, q in sh.elements): continue   # a DynaRange frame is sized by the build (--fit-frame)
        for _, p in sh.elements:
            if p.get('type') != 'frame' or not p.get('lctn'): continue
            r = L.parse_range(p['lctn'])
            if not r: continue
            _, c1, r1, c2, r2 = r
            last_row = any((c, r2) in sh.used for c in range(c1, c2 + 1))
            last_col = any((c2, rr) in sh.used for rr in range(r1, r2 + 1))
            if not (last_row or last_col): continue
            nc2, nr2 = c2 + (1 if last_col else 0), r2 + (1 if last_row else 0)
            busy = [k for k in sh.used if (last_row and k[1] == nr2 and c1 <= k[0] <= nc2) or (last_col and k[0] == nc2 and r1 <= k[1] <= nr2)]
            nm = L.el_name(p)
            if busy:
                out.append('NOT FIXED D7 frame %s on %s: its last %s holds content and the next one is not empty (%s) - move the '
                           'table or set the range by hand' % (nm, sn, 'row' if last_row else 'column', L.colname(busy[0][0]) + str(busy[0][1])))
                continue
            b.set_prop(sn, nm, 'lctn', '=$%s$%d:$%s$%d' % (L.colname(c1), r1, L.colname(nc2), nr2))
            out.append('FIXED D7 frame %s on %s: %s -> one spare %s (Jedox does not draw the last one)'
                       % (nm, sn, p['lctn'], 'row and column' if last_row and last_col else 'row' if last_row else 'column'))
    # D8: filter labels carry the live dimension name (wss_checks_pro.structure_checks fails any other plain text) - on the
    # canvas only (a hidden helper ComboBox is no filter); a skeleton keeps the caption in data.label, a compiled file in
    # "label"; of two selectors on one dimension the Comparison (its variable or its word says so) keeps its own word
    import wss_checks as CHK
    CMP_RX = re.compile(r'(?i)compar|vergleich|\bcmp|cpversion|^varcp')
    for sn, (part, emb) in list(b.sheets.items()):
        sh = L.Sheet(sn, part, b.f.get(part, ''), emb, b.f.get(emb, ''))
        if not sh.canvas(): continue
        cbs = []
        for el in _els(b, emb):
            p = _props(el)
            if p.get('formel_type') != 'ComboBox': continue
            sl = CHK.subset_lists(p.get('dsrc') or '')
            if not sl: continue
            try: d = json.loads(p.get('data') or '{}') or {}
            except ValueError: d = {}
            key, lab = ('label', (p.get('label') or '').strip()) if (p.get('label') or '').strip() else ('data', str(d.get('label') or '').strip())
            m_ = re.fullmatch(r'="((?:[^"]|"")*)"', lab)
            text = m_.group(1).replace('""', '"') if m_ else (None if lab.startswith('=') else (lab or None))
            var = str(d.get('tvar') or '') or (re.sub(r'^=@', '', p.get('trgt') or ''))
            cbs.append((L.el_name(p), sl[0][0], text, key, bool(CMP_RX.search(var) or CMP_RX.search(text or ''))))
        by_dim = {}
        for c in cbs: by_dim.setdefault(c[1], []).append(c)
        for dim, lst in by_dim.items():
            ok_ = {dim, dim.replace('_', ' ')}
            if any(c[2] in ok_ for c in lst): continue                  # one already names the dimension
            main = [c for c in lst if not c[4]] or ([lst[0]] if len(lst) == 1 else [])
            if not main: continue
            nm, _, text, key, _ = main[0]
            if text is None: continue                                    # a formula label (translations): left alone
            want = dim.replace('_', ' ')
            if key == 'label': b.set_prop(sn, nm, 'label', '="%s"' % want.replace('"', '""'))
            else: b.set_prop(sn, nm, 'data', merge={'label': want})
            out.append('FIXED D8 ComboBox %s on %s: label "%s" -> "%s" (the live name of the dimension it selects)' % (nm, sn, text, want))
    # D4: identical defined names
    wb = b.f['xl/workbook.xml']; seen = set(); dup = [0]
    def dd(m):
        key = (m.group(1), re.search(r'localSheetId="(\d+)"', m.group(0)).group(1) if 'localSheetId' in m.group(0) else None, m.group(2))
        if key in seen: dup[0] += 1; return ''
        seen.add(key); return m.group(0)
    b.f['xl/workbook.xml'] = re.sub(r'<definedName[^>]*\bname="([^"]+)"[^>]*>([^<]*)</definedName>', dd, wb)
    if dup[0]: out.append('FIXED D4 %d identical duplicate defined name(s) removed' % dup[0])
    tmp = os.path.join(tempfile.mkdtemp(), 'd.wss'); b.save(tmp)
    # D5: typo sheet names (import-safe rename through wss_edit)
    ren = [(o, n) for o, n in TYPO_SHEETS.items() if o in b.sheets and n not in b.sheets and plan.get('fix_typos', False)]
    for o, n in TYPO_SHEETS.items():   # opt-in: later steps (--layout SHEET) name the sheet as it is
        if o in b.sheets and not ren: out.append('NOTE D5 sheet "%s" is a typo - rename it with --rename-sheet "%s" "%s" in the build call '
                                                 '(or plan "fix_typos": true)' % (o, o, n))
    if ren:
        import wss_edit, contextlib, io
        args = [tmp, dst]
        for o, n in ren: args += ['--rename-sheet', o, n]
        with contextlib.redirect_stdout(io.StringIO()): wss_edit.main(args)
        for o, n in ren: out.append('FIXED D5 sheet "%s" -> "%s"' % (o, n))
    else:
        shutil.move(tmp, dst)
    return out


def _init_vars(b, par, inits, out, as_text=False):
    """one Parameter cell per default (column Z from row 2), a name rngInit_<var>, and a setval entry in the workbook
    open event (the skeletons' own pattern: {"src":{"t":"n","r":NAME},"trg":{"t":"v","r":VAR}})."""
    part = b.sheets[par][0]; x = b.f[part]
    used = {int(r) for r in re.findall(r'<c r="Z(\d+)"', x)}
    row = 2
    names = []
    for v, val in inits:
        while row in used: row += 1
        ref = 'Z%d' % row; used.add(row)
        cell = ('<c r="%s"><v>%s</v></c>' % (ref, val)) if re.fullmatch(r'-?\d+(\.\d+)?', val) and not as_text else \
               ('<c r="%s"><f>%s</f></c>' % (ref, html.escape('"%s"' % val.replace('"', '""'), quote=False)))   # text as wss_edit writes it
        m = re.search(r'<row [^>]*\br="%d"[^>]*>(.*?)</row>|<row [^>]*\br="%d"[^>]*/>' % (row, row), x, re.S)
        if m and m.group(0).endswith('/>'):
            x = x.replace(m.group(0), m.group(0)[:-2] + '>' + cell + '</row>', 1)
        elif m:
            x = x[:m.end() - 6] + cell + x[m.end() - 6:]
        else:
            rows = [(int(r.group(1)), r) for r in re.finditer(r'<row [^>]*\br="(\d+)"', x)]
            after = [r for n, r in rows if n > row]
            new = '<row r="%d">%s</row>' % (row, cell)
            if after: x = x[:after[0].start()] + new + x[after[0].start():]
            else: x = x.replace('</sheetData>', new + '</sheetData>', 1) if '</sheetData>' in x else x.replace('<sheetData/>', '<sheetData>%s</sheetData>' % new, 1)
        nm = 'rngInit_%s' % v
        names.append((nm, v, "%s!$Z$%d" % (("'%s'" % par) if re.search(r'\W', par) else par, row)))
    b.f[part] = x
    wb = b.f['xl/workbook.xml']
    add = ''.join('<definedName name="%s">%s</definedName>' % (n, html.escape(r)) for n, _, r in names)
    wb = wb.replace('</definedNames>', add + '</definedNames>', 1) if '</definedNames>' in wb else wb.replace('</sheets>', '</sheets><definedNames>%s</definedNames>' % add, 1)
    b.f['xl/workbook.xml'] = wb
    open_event_setval(b, [(n, v) for n, v, _ in names], out)
    for n, v, r in names:
        out.append('FIXED D3 @%s is initialised on open from %s (%s)' % (v, n, r))


def open_event_setval(b, pairs, out):
    """add {"src": named range, "trg": variable} entries to the workbook open event's setval (creating the event)."""
    vals = [{"src": {"t": "n", "r": n}, "trg": {"t": "v", "r": v}, "set_empty": False} for n, v in pairs]
    wp = 'xl/embeddings/embeddedObjectWorkbook.xml'
    w = b.f.get(wp, '')
    wa = next((el for el in re.findall(r'<worksheet_element>.*?</worksheet_element>', w, re.S) if _props(el).get('type') == 'wbaction'), None)
    m = re.search(r'(<wse_property key="events"><vt_value><vt_string>)(.*?)(</vt_string>)', wa, re.S) if wa else None
    if m:
        try: ev = json.loads(html.unescape(m.group(2)))
        except ValueError: ev = {}
        acts = ev.setdefault('open', {}).setdefault('actions', [])
        sv = next((a for a in acts if a.get('type') == 'setval'), None)
        if sv is None:
            sv = {"type": "setval", "ver": 4, "recalc": True, "values": [], "err_msg": False, "err_continue": True}; acts.insert(0, sv)
        sv['values'] = vals + sv.get('values', [])
        ev.setdefault('ver', 1)
        wa2 = wa[:m.start(2)] + html.escape(json.dumps(ev, separators=(',', ':')), quote=False) + wa[m.end(2):]
        w = w.replace(wa, wa2, 1)
    else:
        ev = {"open": {"actions": [{"type": "setval", "ver": 4, "recalc": True, "values": vals, "err_msg": False, "err_continue": True}]}, "ver": 1}
        el = ('<worksheet_element><wse_properties><wse_property key="events"><vt_value><vt_string>%s</vt_string></vt_value></wse_property>'
              '<wse_property key="type?ro"><vt_value><vt_string>wbaction</vt_string></vt_value></wse_property></wse_properties></worksheet_element>'
              % html.escape(json.dumps(ev, separators=(',', ':')), quote=False))
        if '</worksheet_elements>' in w: w = w.replace('</worksheet_elements>', el + '</worksheet_elements>', 1)
        else:
            out.append('NOT FIXED D3: the workbook has no element part for an open event'); return
    b.f[wp] = w


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ('-h', '--help'): print(__doc__); sys.exit(0)
    plan = json.load(open(a[2], encoding='utf8')) if len(a) > 2 else {}
    for line in fix(a[0], a[1], plan): print(line)
