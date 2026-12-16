#!/usr/bin/env python3
"""Jedox Knowledge Base rules the validator did not check yet (3.0.0 review, 2026-11-29). Called by wss_validate.py:
check(path, book, err, warn) with the wss_layout book. Each rule names its KB page; each was run over the 14 shipped
skeletons and the import-tested files before it was added (none of them breaks a rule marked ERROR).

ERROR (Jedox ignores or breaks it silently):
  size     a canvas component outside the size Jedox accepts - "entering values outside these limits will not resize"
           (canvas-native-combobox / -label / -button / -kpi / -image, canvas-wb-components): ComboBox 90-700 px wide;
           Label and Button 8-1600 x 8-1200; KPI 60-1600 wide; Image 8-1600 x 8-1050; a frame up to 6000 x 6000, a
           frame with freeze panes up to 1600 wide and 1200 high (the page says both 1600 and 1200 - the lower is kept)
  naming   a sheet name shorter than 3 characters or with a quote; a defined name that starts like a cell address of a
           Jedox sheet (columns A-IV, rows 1-65536: "A1Name") (jedox-web-naming-rules)
  combo    a ComboBox whose target is a CELL that reads the cube (PALO.DATA / DATAC): when its value is not in its list
           Jedox "will initialize to the first value in the list" and writes it to the target cell "and thus in OLAP"
           (reporting/form-elements)
  open     (import test 2026-11-30) a workbook open action (wbaction) whose only content is a setval with no values:
           Jedox shows "Loading..." forever. Report_Base.wss ships one for the compiler to fill; wss_edit.py drops an
           empty one when it finishes a file (a CLI run, or any run with --layout). The shipped base itself is exempt
           (a part, never imported); open_action(), called by wss_validate.py
WARN (check-all fails it unless the brief accepts it):
  dynarange ref   a sheet-qualified reference ('Table1'!$C$9) from another sheet to a cell AT or AFTER a DynaRange's
           first row (vertical) / column (horizontal): "References to cells on worksheets that contain DynaRanges are
           not dynamic if the reference contains the sheet name" - the DynaRange moves the cell, the reference stays
           (reporting/dynaranges, jedox-spreadsheets-best-practices). A cell above / left of it does not move.
  dynarange chart a chart whose source range lies on a DynaRange's rows when no canvas frame shows that sheet: "the
           chart updates only if the DynaRange is also added to the Canvas" (canvas-wb-components)
  freeze   a frame with freeze panes whose range holds a floating ComboBox: "these objects are not frozen when
           scrolling" (canvas-wb-components)
  splash   planning grids on two or more sheets with a splash dropdown each: in Jedox the later grids showed the FIRST
           grid's list (import 2026-11-27, C4b); several lists on ONE sheet work (the bundled skeletons)
           - check-all shows this one as INFO, never a FAIL (the user chose a NOTE for it in chunk 4)
Not checked (could not be pinned to a file format or was contradicted by working files): the backing cell of a
DynaRange, pinned Stacks (no pinned Stack in any file), the label locale, Actions.
"""
import json, re, zipfile

SIZE = {   # kind in the canvas grid -> (min w, max w, min h, max h); None = not limited by the KB
    'ComboBox': (90, 700, None, None),
    'Label': (8, 1600, 8, 1200),
    'Button': (8, 1600, 8, 1200),
    'kpi': (60, 1600, None, None),
    'img': (8, 1600, 8, 1050),
    'frame': (None, 6000, None, 6000),
}
FROZEN = (1600, 1200)   # a frame with freeze panes: max width, max height


def _cells(node, out):
    if isinstance(node, dict):
        if node.get('type') == 'cell': out.append(node)
        for c in node.get('cells') or []: _cells(c, out)
    elif isinstance(node, list):
        for c in node: _cells(c, out)
    return out


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _colnum(s):
    n = 0
    for ch in s.upper(): n = n * 26 + ord(ch) - 64
    return n


def _rng(t):
    """'$C$22:$W$27' / 'C22' (with or without = and $) -> (c1, r1, c2, r2) or None."""
    m = re.match(r'^=?\$?([A-Z]{1,3})\$?(\d+)(?::\$?([A-Z]{1,3})\$?(\d+))?$', (t or '').strip().replace(' ', ''))
    if not m: return None
    c1, r1 = _colnum(m.group(1)), int(m.group(2))
    c2, r2 = (_colnum(m.group(3)), int(m.group(4))) if m.group(3) else (c1, r1)
    return min(c1, c2), min(r1, r2), max(c1, c2), max(r1, r2)


def _cell_text(sh):
    """{(col, row): formula or value} of a sheet (formulas without the leading =)."""
    out = {}
    for m in re.finditer(r'<c ([^>]*?)(?:/>|>(.*?)</c>)', sh.xml, re.S):
        ref = re.search(r'\br="([A-Z]+)(\d+)"', m.group(1))
        if not ref: continue
        body = m.group(2) or ''
        f = re.search(r'<f[^>]*>(.*?)</f>', body, re.S)
        v = re.search(r'<v>(.*?)</v>', body, re.S)
        t = (f.group(1) if f and f.group(1).strip() not in ('', '""') else v.group(1) if v and v.group(1).strip() != '' else '')
        if t: out[(_colnum(ref.group(1)), int(ref.group(2)))] = t
    return out


SHEET_REF = re.compile(r"(?:'((?:[^']|'')+)'|\b([A-Za-z_][\w.]*))!\$?([A-Z]{1,3})\$?(\d+)")


def check(path, book, err, warn):
    sheets = book['sheets']
    names = list(book.get('order') or sheets)
    # ---------------------------------------------------------------- sizes (canvas grid cells)
    frame_sheets = set()
    for sn in names:
        g = sheets[sn].canvas()
        if not g: continue
        for c in _cells(g, []):
            k, w, h, nm = c.get('kind'), _num(c.get('width')), _num(c.get('height')), c.get('name') or c.get('id') or '?'
            if k == 'frame' and c.get('sheet'): frame_sheets.add(c['sheet'])   # the sheets a canvas frame shows
            lim = SIZE.get(k)
            if lim:
                bad = []
                if w is not None and ((lim[0] is not None and w < lim[0]) or (lim[1] is not None and w > lim[1])): bad.append('width %g' % w)
                if h is not None and ((lim[2] is not None and h < lim[2]) or (lim[3] is not None and h > lim[3])): bad.append('height %g' % h)
                if bad:
                    rng_ = 'width %s-%s px' % (lim[0] or 0, lim[1]) + (', height %s-%s px' % (lim[2] or 0, lim[3]) if lim[3] else '')
                    err.append('size: canvas %s: %s %s - %s is outside what Jedox accepts (%s) - Jedox ignores it and keeps '
                               'the old size (KB canvas components)' % (sn, k, nm, ' and '.join(bad), rng_))
            if k == 'frame' and c.get('isFrozen'):
                mw, mh = _num(c.get('maxWidth')), _num(c.get('maxHeight'))
                over = [x for x in (('width', w, FROZEN[0]), ('Max width', mw, FROZEN[0]), ('height', h, FROZEN[1]),
                                    ('Max height', mh, FROZEN[1])) if x[1] is not None and x[1] > x[2]]
                if over:
                    err.append('size: canvas %s: frame %s has freeze panes and %s - a frozen frame is limited to %d x %d px '
                               '(KB canvas workbook components)' % (sn, nm, ', '.join('%s %g > %d' % o for o in over), FROZEN[0], FROZEN[1]))
                fs = c.get('sheet')
                if fs in sheets:   # floating ComboBoxes INSIDE the frozen frame's range do not freeze
                    fr = next((_rng(p.get('lctn')) for _, p in sheets[fs].elements
                               if p.get('type') == 'frame' and p.get('frame_name') == c.get('name')), None)
                    def inside(p):
                        a_ = _rng(p.get('lctn'))
                        return bool(fr and a_ and fr[0] <= a_[0] <= fr[2] and fr[1] <= a_[1] <= fr[3])
                    fl = [p.get('formel_name') for _, p in sheets[fs].elements
                          if p.get('type') == 'formel' and p.get('formel_type') == 'ComboBox' and inside(p)]
                    if fl:
                        warn.append('freeze: canvas %s: frame %s has freeze panes, and its sheet %s holds the floating ComboBox(es) '
                                    '%s - floating objects are not frozen when the frame scrolls (KB canvas workbook components); '
                                    'put the filter on the canvas' % (sn, nm, fs, ', '.join(x for x in fl if x)))
    # ---------------------------------------------------------------- naming
    for sn in names:
        if len(sn) < 3:
            err.append('naming: sheet name "%s" has fewer than 3 characters - Jedox needs at least 3 (KB naming rules)' % sn)
        if "'" in sn or '"' in sn:
            err.append('naming: sheet name "%s" holds a quote - Jedox does not support quotes in sheet names (KB naming rules)' % sn)
    for m in re.finditer(r'<definedName [^>]*?\bname="([^"]+)"', book.get('wb') or ''):
        n = m.group(1)
        a = re.match(r'^([A-Za-z]{1,2})(\d+)', n)
        if a and _colnum(a.group(1)) <= 256 and 1 <= int(a.group(2)) <= 65536 and not n.startswith('_'):
            err.append('naming: defined name "%s" starts like the cell address %s%s - Jedox does not allow it (KB naming rules)'
                       % (n, a.group(1).upper(), a.group(2)))
    # ---------------------------------------------------------------- ComboBox writing a cube-bound cell
    texts = {sn: _cell_text(sheets[sn]) for sn in names}
    for sn in names:
        for _, p in sheets[sn].elements:
            if p.get('type') != 'formel' or p.get('formel_type') != 'ComboBox': continue
            try: d = json.loads(p.get('data') or '{}')
            except ValueError: d = {}
            tr = str((d or {}).get('trange') or '').strip()
            if not tr: continue
            ts, _, tc = tr.lstrip('=').rpartition('!')
            ts = ts.strip("'").replace("''", "'") or sn
            r = _rng(tc)
            if not r or ts not in texts: continue
            f = texts[ts].get((r[0], r[1])) or ''
            if re.search(r'PALO\.DATAC?\s*\(', f, re.I):
                err.append('combo: ComboBox %s writes the cell %s!%s, which reads the cube (%s) - when its value is not in the list '
                           'Jedox writes the FIRST list value into the cell and so into OLAP (KB form elements); target an '
                           '@variable and read it in the cell' % (p.get('formel_name'), ts, tc, f[:60]))
    # ---------------------------------------------------------------- DynaRanges: references, charts, first cell
    dyn = {}   # sheet -> [(c1, r1, c2, r2, dir, id)]
    for sn in names:
        for _, p in sheets[sn].elements:
            if p.get('type') != 'hb': continue
            r = _rng(p.get('lctn'))
            if not r: continue
            try: hd = json.loads(p.get('hbdata') or '{}')
            except ValueError: hd = {}
            dyn.setdefault(sn, []).append(r + (int((hd or {}).get('dir') or 0), p.get('id') or p.get('name') or 'DynaRange'))
            # (KB "the cell behind a DynaRange should always be filled with a value" is NOT checked: which cell it means
            # could not be pinned down - the first cell of the range is empty in 32 files that import and work)
    if dyn:
        def moved(ts, c, r):
            for c1, r1, c2, r2, dr, i in dyn.get(ts) or []:
                if (dr == 1 and c >= c1) or (dr != 1 and r >= r1): return i
            return None
        seen = set()
        def refs(src, where):
            for m in SHEET_REF.finditer(src or ''):
                ts = (m.group(1) or m.group(2) or '').replace("''", "'")
                if ts == where or ts not in dyn: continue
                c, r = _colnum(m.group(3)), int(m.group(4))
                i = moved(ts, c, r)
                k = (where, ts, c, r)
                if i and k not in seen:
                    seen.add(k)
                    warn.append('dynarange ref: %s refers to %s!%s%d with the sheet name, at or after %s - the DynaRange moves that cell '
                                'and a sheet-qualified reference does not follow it (KB DynaRanges); refer to it by a named range, '
                                'or put the cell above the DynaRange' % (where, ts, m.group(3), r, i))
        for sn in names:
            for _, t in texts[sn].items(): refs(t, sn)
            for _, p in sheets[sn].elements:
                for k in ('dsrc', 'props'): refs(p.get(k), sn)
        # (defined names are not scanned: a named range is how a reference SHOULD point at a DynaRange sheet)
        for sn in names:   # charts whose source lies on a DynaRange's rows of a sheet no canvas frame shows
            for _, p in sheets[sn].elements:
                if p.get('type') != 'dchart': continue
                try: g = ((json.loads(p.get('props') or '{}') or {}).get('SourceData') or {}).get('General') or {}
                except ValueError: g = {}
                src = str(g.get('Source') or '').lstrip('=')
                ts, _, rr = src.rpartition('!')
                ts = ts.strip("'").replace("''", "'") or sn
                r = _rng(rr)
                if not r or ts not in dyn or ts in frame_sheets: continue
                for c1, r1, c2, r2, dr, i in dyn[ts]:
                    if r[0] <= c2 and r[2] >= c1 and r[3] >= r1:
                        warn.append('dynarange chart: chart %s reads %s on the rows of %s, and no canvas frame shows sheet %s - '
                                    '"the chart updates only if the DynaRange is also added to the Canvas" (it may be hidden) '
                                    '(KB canvas workbook components)' % (p.get('dchart_name') or '?', src, i, ts))
                        break
    # ---------------------------------------------------------------- splash dropdowns in several grids
    lists = []
    for sn in names:
        for _, p in sheets[sn].elements:
            if p.get('type') == 'dval':
                m = re.match(r'^=?(rngTargetList_\w+)$', str(p.get('dsrc') or '').strip())
                if m and m.group(1) not in [x for x, _ in lists]: lists.append((m.group(1), sn))
    if len({s for _, s in lists}) > 1:   # the failing case: splash grids on DIFFERENT sheets (several lists on one sheet
        # work - the bundled skeletons have two or three on Tabelle1)
        warn.append('splash: %d planning grids on %d sheets each have a splash dropdown (%s) - in Jedox the later grids showed the '
                    'FIRST grid\'s list (import 2026-11-27); give one grid the dropdown, or put each splashing grid in its own report'
                    % (len(lists), len({s for _, s in lists}), ', '.join('%s on %s' % (n, s) for n, s in lists)))
    field_notes(path, sheets, names, err, warn)


def field_notes(path, sheets, names, err, warn):
    """3.0.0 (field notes, 2026-11-30 - files built outside Designer):
    ERROR button icon: a canvas Button whose style has no icon object - Jedox crashes creating it (reading 'align') and
          the report can never be closed (reading 'destroy'); import + F12 console test 2026-11-30.
    ERROR button label: a Button with a plain data.label AND a label formula - Jedox shows data.label, the formula is
          ignored (Designer saves one or the other: every skeleton Button has exactly one).
    WARN  unset variable test: IF(@var="", ...) on a variable the workbook open event does not set - a never-set
          @variable is #VALUE!, which ="" does not catch. Give it a default in the open event and read it as IFERROR(VALUE(@var),0) (a number) or IFERROR(@var,"").
    WARN  visibility formula: (field note #6) an element's or a canvas row's visibility formula with no top-level IFERROR
          that can return an error - it reads an @variable the open event does not set (#VALUE!), or a cell, a name or
          a function other than AND / OR / NOT / IF. Jedox hides the element on an error (a button disappears); the
          compiler writes =IFERROR(...,TRUE). A constant (=TRUE, =0) or @variables with open-event defaults pass."""
    canvas_btn = set()
    for sn in names:
        g = sheets[sn].canvas()
        if g: canvas_btn |= {c.get('name') for c in _cells(g, []) if c.get('kind') == 'Button'}
    for sn in names:
        for _, p in sheets[sn].elements:
            if p.get('formel_type') != 'Button': continue
            if p.get('formel_name') in canvas_btn:   # import + console test 2026-11-30: no icon object = report never closes
                try: st = json.loads(p.get('style') or '{}')
                except ValueError: st = {}
                if not isinstance(st, dict) or not isinstance(st.get('icon'), dict):
                    err.append('button icon: %s!%s has no icon object in its style - Jedox fails to create it on open (reading '
                               '\'align\') and the report can never be closed (reading \'destroy\'); keep an icon - '
                               'wss_ops.BLANK_ICON is an invisible one' % (sn, p.get('formel_name') or '?'))
            try: d = json.loads(p.get('data') or '{}')
            except ValueError: d = {}
            lab = d.get('label') if isinstance(d, dict) else None
            if lab and str(p.get('label') or '').strip():
                err.append('button label: %s!%s has the text "%s" in data.label AND the label formula %s - Jedox shows data.label; '
                           'keep one (wss_edit.py --set-text %s %s label TEXT writes it in the right place)'
                           % (sn, p.get('formel_name') or '?', str(lab)[:30], str(p.get('label'))[:50], sn, p.get('formel_name') or '?'))
    try:
        z = zipfile.ZipFile(path)
        hits, opened = set(), set()
        for n in z.namelist():
            if not n.endswith('.xml'): continue
            t = z.read(n).decode('utf8', 'ignore').replace('&quot;', '"')
            for m in re.finditer(r'IF\(\s*@(\w+)\s*=\s*""', t): hits.add(m.group(1))
            for m in re.finditer(r'\{"open":\{"actions":(\[.*?\])\},"ver"', t, re.S):   # the workbook open event's setval targets
                opened |= set(re.findall(r'"trg":\{"t":"v","r":"(\w+)"', m.group(1)))
        for v in sorted(hits - opened):   # a variable the open event gives a default is never #VALUE! - the test is safe
            warn.append('unset variable test: a formula tests IF(@%s="",...) - an @variable that was never set is #VALUE!, which '
                        '="" does not catch; set a default in the open event and read it with IFERROR(VALUE(@%s),0) for a number '
                        'or IFERROR(@%s,"") for a text' % (v, v, v))
    except (zipfile.BadZipFile, OSError):
        return
    visibility_notes(sheets, names, opened, warn)


VIS_SAFE_WORDS = {'AND', 'OR', 'NOT', 'IF', 'TRUE', 'FALSE'}


def visibility_risk(f, opened):
    """None when the visibility formula f cannot return an error, else the reason (text). Safe: one top-level
    IFERROR(...), a constant, or only @variables the open event sets with AND / OR / NOT / IF, literals and operators."""
    import wss_layout as L
    body = str(f or '').strip().lstrip('=')
    if not body or L.vis_guarded(body): return None
    plain = re.sub(r'"(?:[^"]|"")*"', '""', body)            # string literals out (they may hold any word)
    low = {o.lower() for o in opened}                          # Jedox variable names are not case-sensitive
    unset = sorted({v for v in re.findall(r'@(\w+)', plain) if v.lower() not in low}, key=str.lower)
    if unset: return 'reads @%s, which the open event does not set (a never-set @variable is #VALUE!)' % ', @'.join(unset)
    rest = re.sub(r'@\w+', ' ', plain)
    words = [w for w in re.findall(r"(?<![\w.$])(?:'(?:[^']|'')*'!)?[A-Za-z_$][\w.$!:]*", rest) if w.upper().rstrip('(') not in VIS_SAFE_WORDS]   # 1E3 is a number
    if words: return 'reads %s, which can return an error' % words[0]
    return None


def visibility_notes(sheets, names, opened, warn):
    """WARN visibility formula: (see field_notes) - every element visibility and canvas row visibility_<uid> formula."""
    for sn in names:
        for _, p in sheets[sn].elements:
            for k, v in p.items():
                if not (k == 'visibility' or k.startswith('visibility_')) or not isinstance(v, str) or not v.strip().startswith('='):
                    continue
                why = visibility_risk(v, opened)
                if not why: continue
                who = ('canvas row %s' % k[len('visibility_'):]) if k != 'visibility' else \
                      (p.get('formel_name') or p.get('kpi_name') or p.get('dchart_name') or p.get('widget_name') or p.get('frame_name') or p.get('name') or '?')
                warn.append('visibility formula: %s!%s shows by %s with no IFERROR - it %s; on an error Jedox hides the '
                            'element (a button disappears) - write =IFERROR(%s,TRUE) so an error shows it, and give every '
                            '@variable it reads a default in the open event (hidden until a click sets it = a FALSE default)'
                            % (sn, who, v.strip()[:80], why, v.strip().lstrip('=')[:60]))


def _a1(c):
    s = ''
    while c: c, r = divmod(c - 1, 26); s = chr(65 + r) + s
    return s


# ---------------------------------------------------------------- open action (import test 2026-11-30)
def empty_open_action(events):
    """True when a wbaction's events JSON (text, XML-unescaped) holds nothing but an open setval with no values - the
    shape Report_Base.wss ships and Jedox hangs on ("Loading..." forever). Any other event, action or value: False."""
    try: ev = json.loads(events or '')
    except ValueError: return False
    if not isinstance(ev, dict) or set(ev) - {'open', 'ver'}: return False
    op = ev.get('open')
    if not isinstance(op, dict) or set(op) - {'actions'}: return False
    acts = op.get('actions')
    return (isinstance(acts, list) and len(acts) > 0 and
            all(isinstance(x, dict) and x.get('type') == 'setval' and not x.get('values') for x in acts))


def open_action(path, wb_elements, err):
    """ERROR for an empty workbook open action (wss_inspect workbook elements); the shipped base file itself is exempt."""
    if not any(e.get('type') == 'wbaction' and empty_open_action(e.get('events')) for e in wb_elements): return
    import os
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'base', 'Report_Base.wss')
    try:
        if os.path.samefile(path, base): return   # the shipped part itself - a copy of it is checked like any report
    except OSError: pass
    err.append('workbook open action with no values: Jedox hangs on Loading... - drop it or fill it (any wss_edit.py run '
               'from the command line drops it; the compiler fills it with the filter defaults)')
