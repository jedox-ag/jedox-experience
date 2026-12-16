#!/usr/bin/env python3
"""Validate a Jedox .wss against this skill's rules. Read-only.

  python3 -I wss_validate.py FILE.wss            # DB-fed build (default)
  python3 -I wss_validate.py FILE.wss --no-db    # the user said there is no database: hardcoded widget data allowed
  python3 -I wss_validate.py FILE.wss --native     # canvas request: native KPI / ComboBox / DynaRange; widgets only DB-fed
  python3 -I wss_validate.py FILE.wss --native --no-widget   # build style 'native only'
  python3 -I wss_validate.py FILE.wss --resources ResourcesSK   # only when that resources workbook exists on the tenant (default: none, self-contained)
  python3 -I wss_validate.py A.wss B.wss C.wss   # several reports of one solution: also checks that every @variable means
                                                 # the same in all of them (Jedox @variables are shared by the whole session)
  python3 -I wss_validate.py FILE.wss --schema plan.json --profile profile.json   # 2.0.0: data-aware (wss_model_profile.py)
  python3 -I wss_validate.py FILE.wss --schema schema.json   # {"Version": ["Actual", ...], ...} from the live schema read
                                                 # (or plan.json with a "schema" key): every dropdown / ComboBox element must exist

ERROR (exit code 1) = the report will misbehave in Jedox:
  dead filter (ComboBox target variable read by nothing) · @variable read but never set ·
  defined name with #REF! that is still used · reference to a workbook/sheet that is not in the file ·
  macro forcing a literal year (define_variable('varMonth',2014)) · widget with no feed range (DB-fed mode) ·
  workbook open action with no values (Jedox hangs on Loading..., import test 2026-11-30; wss_checks_kb.open_action) ·
  widget with external or third-party code (Non-negotiable 37: a pasted public library, or anything loaded from
  outside - scripts, styles, fonts, images, iframes, fetch / imports; the same check as html_check.py) ·
  cell formula with PALO.SETDATA (writes to the cube on every recalculation; use the guarded PALO.SETDATAIF pattern) ·
  package: broken zip member, malformed XML part, invalid JSON blob (grid / hbdata / props / data /
  _gendata / style / chartProps), malformed ViewXML (dfnt / prim_viewxml / comN_viewxml),
  canvas frame or widget cell naming a sheet that does not exist.
  layout (wss_layout.py): band wider than the canvas maxWidth, canvas cell size != element size, chart bigger or much
  smaller than its frame, table wider than its frame, panels of one row with different heights, title row wider than
  its panel, more than 6 KPI cards in a row, two widgets on one sheet, a widget on the canvas sheet ·
  dropdowns (wss_checks.py): list source empty or #REF!, skeleton elements left on another database, elements not in
  the live schema · variables: varMonth holding years (or varYear months), the same @variable with another meaning
  in another report validated with it, a variable read on screen but set by no ComboBox ON the canvas ·
  styles: a second input blue in cell fills or conditional formats, cells emptied but still formatted (stray band).
  1.1 (Jedox import test 2026-11-12): sheet parts not numbered 1..n (Jedox refuses the file) · hidden-sheet list naming a
  sheet that does not exist · a formula in a plain text/title/label key (shown literally) · a KPI comparison label
  starting with "vs" · a frame ending on its DynaRange template row (table never grows) · a Month ComboBox listing
  every month flat.
  Grid and safety (, wss_layout.grid_checks + wss_checks_pro.py): a band straight on the canvas root (no wrapper row) ·
  bands of different widths · cards not on one of the five grid layouts · a shown cube read wrapped in N() / &"" (no
  data insights, drill-through, drill by or write-back - reads stay bare, the cell lock protects them) · two elements of one sheet with the same zindex · a Button label wider than the
  button. WARN: wrapper padding off the grid, unbalanced KPI row, spacer Label rows, Label / KPI caption / table text
  wider than its space (estimates).
  Speed (2026-11-17, cookbook web-report-performance; WARN lines start with "speed <colour>"; wss_check_all.py row 7):
  more sheets than the components need (4 + one per widget sheet) or a hidden sheet with no role · a conditional
  format inside a DynaRange that covers only part of its direction (cloned on every expand) · HIDEROW / HIDECOLUMN
  inside a DynaRange · DynaRange autosize · more than two nested DynaRanges in one direction, or overlapping edges ·
  merged cells inside a DynaRange · a named range / helper cell below a vertical (right of a horizontal) DynaRange that
  its own formulas read · more than 50 PALO.EL cells · a packed file >= 100 KB · an image >= 400 KB.
  INFO: IFERROR around a cube read (catches nothing: an empty cell is 0, an empty coordinate "").
  Structure (2026-11-21, ERROR, wss_checks_pro.structure_checks): "sheet:" an element or a chart source across the rows a
  DynaRange grows into (it stretches - every table alone on its own sheet) · "tree order:" a drillable, indented
  DynaRange in "parents below" order (Jedox mis-draws it) · "filter label:" a ComboBox labelled with a plain text that
  is not the name of the dimension it selects ("Period" over Month) · "comparison label:" an empty comparison year tag.
  Write safety (WARN): splash guard - an input cell or a PALO.SETDATA(IF) write on a top root ("All …", "Total …") of a
  non-Month dimension. With --schema: "Adjusted" - a measure dimension holding Input / Adjustment / Adjusted (any name)
  read with "Input" on a read-only cell or KPI, or left to its Default Read (positional with plan.json target_dims);
  "paging" - a DynaRange over a dimension with more than 1,000 elements (schema list or plan.json "dim_sizes") and no
  PALO.SORT limit.
  Month shape (WARN "month tree:", only when --schema / plan.json shows quarters - yyyy-Qn elements or the model plan's
  "time" levels): PALO.ECHILD / ECHILDCOUNT of a year (its children are quarters now) · a PALO.SUBSET / DynaRange listing
  Month from a year with no base-month TFILTER (3.0.0: INFO regex: a TFILTER class written as a word list, [^2023,2024],
  judged against --schema - information, never a FAIL; ERROR dynarange: two DynaRanges of one direction side by side in the same rows) · (and no levels, not a drill-3 tree) · a Month tree ComboBox whose regex
  hides the quarters (orphaned months) · @var&"_YTD" on a variable the Month tree sets (a quarter has no _YTD).
  Time keys (2.0.0, ERROR "time key:", with --schema): the time naming is read from the schema's element list
  (wss_time.py); an ISO key ("2026-01", year&"-01", &"_YTD") on a model that names its months otherwise (Jan 2026),
  &"_YTD" on a model without YTD elements, an attribute cube "#_<dim>" of a dimension the model does not have
  (#_Month on a model whose time dimension is Time), or an UNKNOWN naming (ask the user).
  Data (2.0.0, ERROR "data:", with --profile PROFILE.json from wss_model_profile.py): a measure on screen that has no
  value anywhere · a Version ComboBox opening on a version with no data (or none of the shown measures has data
  there) · a Time ComboBox opening on a year where the default version has no data · a ComboBox / DynaRange subset
  with an alias (e.g. "Name") the profile read as missing on that dimension (2026-11-20). WARN: some shown measures are
  empty in the default version.
  Translations (2.0.0, ERROR "translation:", with --schema): a #_Translations key that the live Translations
  dimension does not have (an inherited skeleton caption). WARN when the schema cannot confirm the keys.
WARN = layout identical to a skeleton, orphan components; deviates from the design tokens or needs re-pointing on a new tenant:
  colours outside the token set · fonts other than Segoe UI · non-white KPI card · unused #REF! names ·
  hyperlinks to tenant-specific //Models paths · widget sample-data fallback ·
  canvas component cell with no matching worksheet element · worksheet without _rels.
  3.0.0 (2026-12-01): "visibility formula:" a visibility formula without IFERROR that can return an error (an @variable
  the open event does not set, a cell, a name, another function) - Jedox hides the element on an error (field note #6).
Customer theme (3.0.0, opt-in): a report's OUT.theme.json next to it (or --theme FILE) adds the theme's colours and font
  to the tokens; several reports in one call must share one theme (ERROR "theme: one theme per solution").
(Package checks folded from the retired jedox-wss-reporting validate_wss.py, 2026-11-07.)
"""
import html as _html, json, re, sys, os, zipfile
import xml.dom.minidom as _minidom
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wss_inspect import load, j  # noqa: E402
import wss_layout as LAY  # noqa: E402
import wss_checks as CHK  # noqa: E402
import wss_checks11 as CHK11  # noqa: E402
import wss_checks_pro as CHKP  # noqa: E402
import wss_checks_kb as CHKKB  # noqa: E402   (3.0.0 review: Jedox Knowledge Base rules)
import html_check as HCHK  # noqa: E402   (external_code: the no-external-code rule, one implementation)

TOKENS = {  # SKILL.md "Design tokens"; anything else is reported
    '#20355F', '#9CA3AF', '#543889', '#16A34A', '#DC2626', '#F59E0B', '#ED1979', '#F5F5F8', '#FFFFFF',
    '#212B36', '#6E7881', '#E5E7EB', '#EDF5FA', '#E6E8EC', '#ECECEC', '#E9F3F7', '#F0F0F0',
    '#F0EFE7', '#F2F2F2', '#637381', '#B2135B', '#770D3D', '#BFBFBF', '#919EAB', '#000000', '#445862',
    '#D41C86', '#5D3E98', '#F9FAFB'}
LEGACY = {'#22375E': '#20355F', '#E5007E': '#ED1979', '#3E8635': '#16A34A', '#BE0611': '#DC2626',
          '#BC7100': '#F59E0B', '#4FB83C': '#16A34A', '#DE3618': '#DC2626', '#A5A5A5': '#9CA3AF (Budget) or grey series',
          '#DBEEF3': '#E9F3F7 (the one input blue)', '#E8F1F5': '#E9F3F7 (the one input blue)'}


def macro_button_checks(b, err):
    """Round J: every Button whose "macros" click names "Module.function" finds that module (a macromdl workbook element
    of that name) with the function defined in its source - else the click does nothing in Jedox."""
    mods = {}
    for e in b['workbook_elements']:
        if e.get('type') == 'macromdl':
            if e.get('name') in mods:   # merge 12-03 (review): Jedox keeps one module per name - the other's functions vanish
                err.append('the workbook holds two macro modules named %s - Jedox keeps one, the other\'s buttons do nothing; '
                           'write one module' % e.get('name'))
            mods[e.get('name')] = set(re.findall(r'\bfunction\s+(\w+)\s*\(', e.get('src') or ''))
    for s_ in b['sheets']:
        for e in s_['elements']:
            if e.get('formel_type') != 'Button': continue
            mc = j(e.get('macros')) or {}
            for ev, target in (mc.items() if isinstance(mc, dict) else []):
                if not isinstance(target, str) or not target: continue
                mod, _, fn = target.partition('.')
                if mod not in mods:
                    err.append('Button "%s" (%s) calls macro %s, but the workbook has no macro module %s - the click does nothing'
                               % (e.get('formel_name'), s_['name'], target, mod))
                elif fn not in mods[mod]:
                    err.append('Button "%s" (%s) calls macro %s, but module %s defines no function %s - the click does nothing'
                               % (e.get('formel_name'), s_['name'], target, mod, fn))


def text_of(e):
    # formula-bearing properties only: skip widget HTML/JS, image payloads and macro source,
    # whose '@' tokens (CSS @keyframes, JS @license ...) are not Jedox variables
    skip = {'payload', 'src'} | ({'data'} if e.get('type') == 'widget' else set())
    return ' '.join(v for k, v in e.items() if isinstance(v, str) and k not in skip)


def package_checks(path, err, warn):
    """Structural checks on the OOXML package itself (from the retired validate_wss.py)."""
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile as e:
        err.append('not a valid zip: %s' % e); return
    bad = z.testzip()
    if bad: err.append('ZIP integrity: bad member %s' % bad)
    names = z.namelist()
    for n in names:
        if n.endswith(('.xml', '.rels')):
            try: _minidom.parseString(z.read(n))
            except Exception as e: err.append('XML not well-formed: %s: %s' % (n, str(e)[:100]))
    wb = z.read('xl/workbook.xml').decode('utf-8', 'replace') if 'xl/workbook.xml' in names else ''
    sheet_names = {_html.unescape(s) for s in re.findall(r'<sheet name="([^"]*)"', wb)}
    for n in [x for x in names if re.search(r'embeddings/embeddedObjectsheet\d+\.xml$', x)]:
        d = z.read(n).decode('utf-8', 'replace')
        for key in ('grid', 'hbdata', 'props', 'data', '_gendata', 'style', 'chartProps'):
            for m in re.finditer(r'key="' + re.escape(key) + r'[^"]*"><vt_value><vt_string>(.*?)</vt_string>', d, re.S):
                raw = _html.unescape(m.group(1))
                if raw.strip() in ('', '{}', '[]') or raw.lstrip()[:1] not in '{[': continue
                try: json.loads(raw)
                except ValueError as e: err.append('%s: invalid JSON in %s: %s' % (n, key, str(e)[:80]))
        for m in re.finditer(r'key="(dfnt|prim_viewxml|com\d+_viewxml)"><vt_value><vt_string>(.*?)</vt_string>', d, re.S):
            try: _minidom.parseString(_html.unescape(m.group(2)))   # one unescape: the XML part stores it escaped once
            except Exception as e: err.append('%s: ViewXML in %s not well-formed: %s' % (n, m.group(1), str(e)[:80]))
        gm = re.search(r'key="grid"><vt_value><vt_string>(.*?)</vt_string>', d, re.S)
        if not gm: continue
        try: grid = json.loads(_html.unescape(gm.group(1)))
        except ValueError: continue
        elems = set(re.findall(r'key="(?:formel_name|kpi_name|dchart_name|widget_name)"><vt_value><vt_string>([^<]*)</vt_string>', d))
        def cells(node):
            if isinstance(node, dict):
                if node.get('type') == 'cell': yield node
                for c in node.get('cells') or []: yield from cells(c)
        for c in cells(grid):
            k, nm = c.get('kind'), c.get('name')
            if k in ('frame', 'widget') and c.get('sheet') and c['sheet'] not in sheet_names:
                err.append('%s: canvas %s cell "%s" names missing sheet "%s"' % (n, k, nm, c['sheet']))
            elif k in ('ComboBox', 'Label', 'kpi') and nm and nm not in elems:
                warn.append('%s: canvas %s cell "%s" has no matching worksheet element' % (n, k, nm))
    for n in [x for x in names if re.search(r'worksheets/sheet\d+\.xml$', x)]:
        if n.replace('worksheets/', 'worksheets/_rels/') + '.rels' not in names:
            warn.append('%s has no _rels (fine only if the sheet has no Jedox objects)' % n)


FIRST = [None]   # the first report of the call: --theme belongs to it (the others bring their own OUT.theme.json)


def theme_of(path, a, first=True):
    """3.0.0 (customer theme): the theme a report was built in - its OUT.theme.json next to it (written by wss_compile.py),
    or --theme FILE for the first report (a sidecar or a theme.json). None = the Jedox standard (nothing is loaded)."""
    p = a[a.index('--theme') + 1] if ('--theme' in a and first) else os.path.splitext(path)[0] + '.theme.json'
    if not os.path.isfile(p): return None
    try: j = json.load(open(p, encoding='utf8'))
    except (OSError, ValueError): return {'_bad': p}
    if not isinstance(j, dict): return {'_bad': p}
    if 'derived' not in j:   # a theme.json, not a sidecar: checked and derived the same way the compiler does
        import wss_theme as TH
        th, e_, _ = TH.check(j, os.path.dirname(os.path.abspath(p)))
        if e_ or not th: return {'_bad': p, '_err': e_}
        j = TH.sidecar(th)
    return j


def validate_one(path, a, infos):
    a = [path] + a
    nodb = '--no-db' in a
    err = []; warn = []
    package_checks(a[0], err, warn)
    if any(x.startswith(('not a valid zip', 'XML not well-formed')) for x in err):
        return err, warn, True, []
    b = load(a[0])
    sheets = {s['name'] for s in b['sheets']}
    every = []  # all formula / property text in the workbook
    for s in b['sheets']:
        every += [c['f'] for c in s['cells'] if c['f']]
        every += [text_of(e) for e in s['elements']]
    every += [text_of(e) for e in b['workbook_elements']]
    blob = '\n'.join(every)
    macros = '\n'.join(e.get('src') or '' for e in b['workbook_elements'] if e.get('type') == 'macromdl')
    macro_button_checks(b, err)   # Round J: a macro button calls a function the workbook holds

    # unguarded write-back: PALO.SETDATA in a cell writes on every recalculation (Top_Down defect, SK README section 4)
    for s in b['sheets']:
        for c in s['cells']:
            if c['f'] and re.search(r'PALO\.SETDATA\s*\(', c['f'], re.I):
                err.append('%s!%s writes to the cube with PALO.SETDATA on every recalculation - clear it (--set-cell) '
                           'or use the guarded PALO.SETDATAIF pattern of Driver_Tree' % (s['name'], c['r']))

    # variables: set by combos / setval actions / macros, read by @var anywhere
    set_vars, combo_targets = set(), {}
    for s in b['sheets']:
        for e in s['elements']:
            if e.get('type') == 'formel':
                d = j(e.get('data')) or {}
                tvr = str(d.get('tvar') or '')
                if e.get('formel_type') == 'ComboBox' and tvr and not re.fullmatch(r'\w+', tvr):
                    # 2.0.0 (fix 4): Head of Sales' Month ComboBox: tvar "=Month" -> Jedox shows "'=@=Month' parsing failed"
                    err.append('ComboBox "%s" target is not a variable (tvar "%s") - Jedox shows "\'=@%s\' parsing failed"; '
                               'wss_defects.py (run by wss_retarget.py) re-points it to the @variable the formulas read'
                               % (e.get('formel_name'), tvr, tvr))
                if d.get('tnamedrange') or d.get('trange'):   # writes a named range / cell, not a variable
                    tgt = d.get('tnamedrange') or d.get('trange')
                    if e.get('formel_type') == 'ComboBox' and not re.search(
                            r'(?<![\w@])%s(?![\w])' % re.escape(tgt), blob.replace(e.get('trgt') or '\0', '')
                            .replace('"tnamedrange":"%s"' % tgt, '').replace('"tvar":"=%s"' % tgt, '')):
                        err.append('dead filter: ComboBox "%s" writes %s but nothing reads it' % (e.get('formel_name'), tgt))
                    continue
                tv = d.get('tvar') or (re.findall(r'@(\w+)', e.get('trgt') or '') or [None])[0]
                if tv:
                    set_vars.add(tv)
                    if e.get('formel_type') == 'ComboBox': combo_targets[e.get('formel_name')] = tv
    set_vars |= set(re.findall(r'"t"\s*:\s*"v"\s*,\s*"r"\s*:\s*"(\w+)"', blob))
    set_vars |= set(re.findall(r"define_variable\(\s*'(\w+)'", macros))
    # 2.0.0: a HYPERLINK's target variable (5th argument "@var") and a button's "dst" set a variable too
    set_vars |= set(re.findall(r'HYPERLINK\(.*?,\s*"@(\w+)"\s*\)', blob, re.I))
    set_vars |= set(re.findall(r'"dst"\s*:\s*\[\s*"@(\w+)"', blob))
    read_counts = {}
    for t in every:
        for v in re.findall(r'@(\w+)', t):
            read_counts[v] = read_counts.get(v, 0) + 1
    for name, tv in combo_targets.items():
        # the combo's own trgt '=@var' counts once; it must be read somewhere else too
        if read_counts.get(tv, 0) <= 1 and not re.search(r'"r"\s*:\s*"%s"' % tv, blob.replace('"t":"v","r":"%s"' % tv, '')):
            err.append('dead filter: ComboBox "%s" writes @%s but nothing reads it' % (name, tv))
    for v in sorted(read_counts):
        if v not in set_vars:
            err.append('@%s is read but never set (no ComboBox, setval or define_variable)' % v)

    for d in b['definedNames']:
        if '#REF!' in d['ref']:
            used = re.search(r'(?<![\w.])%s(?![\w])' % re.escape(d['name']), blob)
            (err if used else warn).append('defined name %s = #REF!%s' % (d['name'], ' and it is used' if used else ' (unused - delete)'))
        m = re.match(r"=?'?([^'!]+)'?!", d['ref'])
        if m and m.group(1) not in sheets and '#REF' not in m.group(1):
            err.append('defined name %s points to "%s", which is not a sheet in this file' % (d['name'], m.group(1)))
    refs = set()
    for m in re.finditer(r"(?:^|[=(,;+\-*/&<>\s])(?:'([^']+)'|([A-Za-z_][\w.]*))!\$?[A-Z]", blob):
        refs.add(m.group(1) or m.group(2))
    resources = set(a[a.index('--resources') + 1].split(',')) if '--resources' in a else set()   # default: self-contained
    for ref in sorted(refs - sheets):
        if ref in resources:
            warn.append('uses resource workbook "%s" - attach it under Properties > Resources on the tenant' % ref)
        else:
            err.append('formula references sheet/workbook "%s", which is not in this file - the report must be self-contained (wss_retarget.py resolves it), unless a resources workbook exists on the tenant (--resources NAME)' % ref)
    for m in re.findall(r"define_variable\(\s*'(\w+)'\s*,\s*(\d{4})\s*\)", macros):
        err.append("macro forces %s = %s (stale literal year) - delete it or derive it from Parameter" % m)

    for s in b['sheets']:
        links = set()
        for e in s['elements']:
            t = e.get('type')
            if t == 'widget':
                d = j(e.get('data')) or {}; html = d.get('cnt') or ''
                if not nodb and not (e.get('dsrc') or '').strip():
                    err.append('widget %s has no feed range (dsrc) - DB-fed widgets read a PALO feed' % e.get('widget_name'))
                for msg in HCHK.external_code(html):   # Non-negotiable 37 (2026-11-20): no external or third-party code
                    err.append('widget %s: %s' % (e.get('widget_name'), msg))
                if re.search(r'defaultData|sampleData|demoData', html) and not nodb:
                    warn.append('widget %s carries a sample-data fallback - show a "no data" state instead' % e.get('widget_name'))
            if t == 'kpi':
                st = j(e.get('style')) or {}
                bg = str(st.get('bgColor') or st.get('background') or '').upper()
                if bg and bg not in ('#FFFFFF', 'TRANSPARENT', ''):
                    warn.append('KPI %s background %s - tokens say white' % (e.get('kpi_name'), bg))
            links.update(re.findall(r'"path"\s*:\s*"(//Models/[^"]+)"', text_of(e)))

        links.update(l['path'] for l in s.get('cell_links', []) if l['path'].startswith('//Models/'))
        if links:
            warn.append('%d tenant-specific hyperlink target(s) in sheet %s - re-point after import (e.g. %s)'
                        % (len(links), s['name'], sorted(links)[0][:80]))

    raw = blob.upper()
    for h, fix in LEGACY.items():
        n = raw.count(h)
        if n: warn.append('legacy colour %s used %d x -> %s' % (h, n, fix))
    th_ = theme_of(path, a, first=(FIRST[0] in (None, path)))
    if th_ and th_.get('_bad'):
        err.append('theme: %s cannot be used (%s)' % (th_['_bad'], '; '.join(th_.get('_err') or ['not readable']))); th_ = None
    tok_ = TOKENS | ({str(th_.get(r)).upper() for r in ('header', 'accent', 'background', 'actual', 'budget', 'forecast', 'better', 'worse')}
                     | {str(c).upper() for c in th_.get('derived') or []} if th_ else set())   # the active theme's colours are tokens too
    others = sorted({h for h in re.findall(r'#[0-9A-F]{6}\b', raw)} - tok_ - set(LEGACY))
    if others: warn.append('colours outside the token set%s: %s' % ((' and the theme %s' % th_.get('name')) if th_ else '', ', '.join(others[:20])))
    fams = set(re.findall(r'"family"\s*:\s*"([^",]+)', blob)) | set(re.findall(r'"Type"\s*:\s*"([A-Za-z ]+)"\s*,\s*"Size"', blob))
    fams |= {c['font'] for s in b['sheets'] for c in s['cells'] if c.get('font')}
    bad_f = sorted({f.strip().strip('"\'') for f in fams if f} - {'Segoe UI', 'sans-serif'} - ({th_.get('font')} if th_ else set()))
    if bad_f: warn.append('fonts other than Segoe UI: %s' % ', '.join(bad_f))

    for s in b['sheets']:
        for e in s['elements']:
            if e.get('type') == 'res' and not resources:
                err.append('canvas resource link on sheet %s points to another report (%s) - remove it for a self-contained report' % (s['name'], (e.get('res') or '')[:80]))
    if '--native' in a:
        kinds = {}
        for s in b['sheets']:
            for e in s['elements']:
                if e.get('type') == 'conf' and e.get('kind') == 'canvas':
                    for k in re.findall(r'"kind"\s*:\s*"(\w+)"', e.get('grid') or ''):
                        kinds[k] = kinds.get(k, 0) + 1
        alltypes = {e.get('type') for s in b['sheets'] for e in s['elements']}
        # widgets are allowed for charts, but only when they are fed live from the database
        cells_by_sheet = {s['name']: {c['r']: c for c in s['cells']} for s in b['sheets']}
        def colnum(c):
            n = 0
            for ch in c: n = n * 26 + ord(ch) - 64
            return n
        for s in b['sheets']:
            for e in s['elements']:
                if e.get('type') != 'widget': continue
                if '--no-widget' in a:
                    err.append('widget %s found but the build style is native only' % e.get('widget_name')); continue
                rng = (e.get('dsrc') or '').lstrip('=').replace('$', '')
                m = re.match(r"(?:'?([^'!]+)'?!)?([A-Z]+)(\d+):([A-Z]+)(\d+)$", rng)
                if not m:
                    err.append('widget %s has no feed range - a widget chart must be fed from PALO formulas' % e.get('widget_name')); continue
                sh = m.group(1) or s['name']; c1, r1, c2, r2 = colnum(m.group(2)), int(m.group(3)), colnum(m.group(4)), int(m.group(5))
                fs = [c['f'] for ref, c in cells_by_sheet.get(sh, {}).items() if c['f']
                      and c1 <= colnum(re.match(r'[A-Z]+', ref).group(0)) <= c2 and r1 <= int(re.search(r'\d+', ref).group(0)) <= r2]
                linked = set(re.findall(r"(?:'([^']+)'|([A-Za-z_][\w.]*))!", ' '.join(fs)))
                linked = {x or y for x, y in linked} & set(cells_by_sheet)
                deep = fs + [c['f'] for l in linked for c in cells_by_sheet[l].values() if c['f']]
                palo = any('PALO.' in f for f in deep); var = any('@' in f for f in deep)
                if not palo:
                    err.append('widget %s: feed %s has no PALO formula (directly or via %s) - the chart would be static' % (e.get('widget_name'), rng, ', '.join(sorted(linked)) or 'linked tabs'))
                elif not var:
                    warn.append('widget %s: feed reads the cube but no @variable - it will not react to the ComboBoxes' % e.get('widget_name'))
                html_ = (j(e.get('data')) or {}).get('cnt') or ''
                if re.search(r'<select\b', html_):
                    warn.append('widget %s contains a <select> - filters belong in native ComboBoxes' % e.get('widget_name'))
        if not kinds.get('kpi') and re.search(r'lblKpiVal|rngKpiVal', blob):
            err.append('KPI tiles are Labels, not native KPI elements - use native KPI cards from a skeleton')
        if not kinds.get('kpi'): warn.append('no native KPI element on the canvas')
        if not kinds.get('ComboBox'): warn.append('no native ComboBox on the canvas')
        # Round A R29a (Rohan: the line came on a file WITH a DynaRange): a DynaRange is found wherever the file keeps it -
        # any sheet's element list, the workbook's, or any embedded part of the zip (a part the sheet loader does not map);
        # and the line names the table frames that hold no DynaRange - a report without a table frame (KPIs and charts
        # only) has nothing that could be one and gets no line
        has_hb = 'hb' in alltypes or any(e.get('type') == 'hb' for e in b.get('workbook_elements') or [])
        if not has_hb:
            try:
                with zipfile.ZipFile(path) as z_:
                    has_hb = any(re.search(rb'key="type[^"]*"><vt_value><vt_string>hb</vt_string>', z_.read(n_))
                                 for n_ in z_.namelist() if n_.startswith('xl/embeddings/') and n_.endswith('.xml'))
            except Exception: pass
        if not has_hb:
            frames_ = sorted({'%s (%s)' % (e.get('frame_name') or '?', s['name']) for s in b['sheets'] for e in s['elements'] if e.get('type') == 'frame'})
            if frames_:
                warn.append('no DynaRange in the file - table frame(s) %s show fixed rows; tables should be DynaRanges unless their rows '
                            'never change (a flat dimension)' % ', '.join(frames_[:6]))
    # new-design checks: orphan components and skeleton clones
    def grid_sig(book):
        sig = []
        for s in book['sheets']:
            for e in s['elements']:
                if e.get('type') == 'conf' and e.get('kind') == 'canvas':
                    sig += re.findall(r'"kind"\s*:\s*"(\w+)"\s*,[^{}]*?"name"\s*:\s*"([^"]+)"', e.get('grid') or '')
        return sorted(sig)
    mine = grid_sig(b)
    if mine:
        on_grid = {n for _, n in mine}
        for s in b['sheets']:
            if not any(e.get('type') == 'conf' and e.get('kind') == 'canvas' for e in s['elements']): continue
            for e in s['elements']:
                nm = e.get('formel_name') or e.get('kpi_name') or e.get('dchart_name') or e.get('widget_name')
                if nm and nm not in on_grid:
                    warn.append('component %s on canvas sheet %s is not in the layout - drop it (--drop-element)' % (nm, s['name']))
        skel = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'skeletons')
        if os.path.isdir(skel) and os.path.abspath(a[0]).find(os.path.abspath(skel)) != 0:
            for f in sorted(os.listdir(skel)):
                if f.endswith('.wss'):
                    try:
                        if grid_sig(load(os.path.join(skel, f))) == mine:
                            err.append('canvas layout is identical to skeleton %s - a new report needs its own design (non-negotiable 3)' % f)
                    except Exception: pass
    # layout geometry, dropdowns, variables, styles (2026-11-10)
    book = LAY.load_book(a[0])
    ge, gw = LAY.geometry_checks(book); err += ge; warn += gw
    schema = CHK.load_schema(a[a.index('--schema') + 1]) if '--schema' in a else None
    CHK.check_dropdowns(book, schema, err, warn)
    CHK.check_subset_literals(book, schema, err, warn)
    reads = dict(read_counts)
    for tv in combo_targets.values(): reads[tv] = reads.get(tv, 0) - 1
    reads = {k: v for k, v in reads.items() if v > 0}
    other = set(re.findall(r'"t"\s*:\s*"v"\s*,\s*"r"\s*:\s*"(\w+)"', blob)) | set(re.findall(r"define_variable\(\s*'(\w+)'", macros))
    infos[a[0]] = CHK.check_variables(book, reads, other, err, warn)
    CHK.check_styles(book, err, warn, tok_)
    CHK.check_leftovers(book, err, warn)
    CHK11.check(a[0], err, warn)   # 1.1: import-safety and render classes found in the Jedox import test 2026-11-12
    CHKP.check(a[0], book, err, warn)   # cube reads wrapped in N() / &"", duplicate zindex, text that does not fit
    plan = None   # 2026-11-17: speed (cookbook web-report-performance), splash guard, Adjusted, paging - WARN / INFO only
    if '--schema' in a:
        try: plan = json.load(open(a[a.index('--schema') + 1], encoding='utf8'))
        except (OSError, ValueError, IndexError): plan = None
    info = []
    CHKP.speed_checks(a[0], book, warn, info)
    CHKP.plan_checks(book, plan, warn)
    CHKP.month_checks(book, plan, warn)
    CHKP.regex_checks(book, plan, info)   # 3.0.0 (C23, INFO only): a TFILTER character class written as a word list ([^2023,2024])
    CHKP.time_checks(book, plan, err, warn)
    CHKP.fit_checks(book, err, warn)   # 2.0.0: title text cut by its cell height, frames losing their last row / column
    CHKP.structure_checks(book, err, warn)   # 2026-11-21: a DynaRange alone on its sheet, trees top down, filter labels, the comparison year
    CHKP.translation_checks(book, plan, err, warn)   # 2.0.0 fix 7: no inherited #_Translations keys (ERROR)
    CHKKB.check(a[0], book, err, warn)   # 3.0.0 review: Jedox KB rules - sizes, naming, ComboBox on a cube cell, DynaRange references, splash
    CHKKB.open_action(a[0], b['workbook_elements'], err)   # 3.0.0 (2026-11-30): an empty workbook open action hangs Jedox on Loading...
    if '--profile' in a:   # 2.0.0 fix 6: data-aware defaults and measures (model profile from wss_model_profile.py)
        try:
            prof_ = json.load(open(a[a.index('--profile') + 1], encoding='utf8'))
            CHKP.data_checks(book, prof_, err, warn)
            CHKP.tree_checks(book, prof_, err, warn)   # 2026-11-23: trees in consolidation order, freeze panes on large trees
        except (OSError, ValueError, IndexError) as e: err.append('--profile: cannot read the model profile (%s)' % e)   # 2.0.0 fix 2: time keys in the model's own naming (ERROR)   # 2026-11-17: Year > Quarter > Month (WARN only, when the plan / schema shows quarters)
    return err, warn, False, info


def main(a):
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); return 0
    files, flags, i = [], [], 0
    while i < len(a):
        if a[i] in ('--resources', '--schema', '--profile', '--theme'): flags += a[i:i + 2]; i += 2; continue
        (files if a[i].lower().endswith('.wss') else flags).append(a[i]); i += 1
    infos, bad = {}, 0
    FIRST[0] = files[0] if files else None
    for f in files:
        err, warn, broken, info = validate_one(f, flags, infos)
        if len(files) > 1: print('== %s' % os.path.basename(f))
        for x in err: print('ERROR', x)
        for x in warn: print('WARN ', x)
        for x in info: print('INFO ', x)
        if broken: print('RESULT %s: %d error(s) - package is broken, semantic checks skipped' % (os.path.basename(f), len(err)))
        else: print('RESULT %s: %d error(s), %d warning(s)' % (os.path.basename(f), len(err), len(warn)))
        bad += bool(err)
    if len(files) > 1:
        cross = CHK.cross_file_variables(infos)
        ths = [(os.path.basename(f), theme_of(f, flags, first=(k == 0))) for k, f in enumerate(files)]   # 3.0.0: one theme per solution
        tid = lambda t: ('%s%s' % (t['name'], (' v%s' % t['version']) if t.get('version') else '')) if (t or {}).get('name') else 'the Jedox standard'
        if len({tid(t) for _, t in ths}) > 1:
            cross.append('theme: one theme per solution - %s' % ', '.join('%s: %s' % (f, tid(t)) for f, t in ths))
        for x in cross: print('ERROR', x)
        print('RESULT solution (%d reports): %d cross-report error(s)' % (len(files), len(cross)))
        bad += bool(cross)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
