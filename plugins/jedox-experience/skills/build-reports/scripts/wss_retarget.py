#!/usr/bin/env python3
"""One-shot retarget of a skeleton .wss to a live cube: replaces the many separate edit calls.

  python3 -I wss_retarget.py SKELETON.wss OUT.wss plan.json

plan.json (every key optional except "database" and "profile"):
{
  "database": "Retail",                       # target DB; every DB name in the file is replaced
  "profile": "PROFILE.json",                  # 2.0.0: the model profile (wss_model_profile.py build) - REQUIRED: without it
                                              # the retarget stops (exit 3) before writing; the validator gets --profile.
                                              # "profile_waived": "<the user's reason>" only when the USER says so
  "cube_map": {"Sales": "Revenue"},           # skeleton cube -> target cube (literal "Sales" and rngCube value)
  "source_dims": ["Version","Month","Legal Entity","Product","Customer","Sales Measure","Value Type"],
  "target_dims": ["Version","Month","Region","Product","Sales Measure"],
                                              # with both lists, every PALO.DATA/DATAC on a mapped cube is re-sequenced
                                              # to target order by dimension NAME; target dims missing in the
                                              # source get "dim_defaults"; source dims missing in the target are dropped
  "dim_rename": {"Legal Entity": "Region"},   # source dim name -> target dim name (applied before matching)
  "dim_defaults": {"Region": "All Regions"},  # element for target dims the skeleton does not have
  "element_map": {"All products": "All Products", "Revenue": "Net Revenue"},   # literal element swaps - only inside formulas,
                                              # element settings and dropdown values (never styles / row or cell attributes)
  "replace": [["old text", "new text"]],      # extra literal replacements
  "tokens": true,                             # default true: Segoe UI + legacy colours -> Design tokens
  "fix_defects": true,                        # default true: 2014 macro lines, unused #REF! names, and (2.0.0) wss_defects.py:
                                              # ComboBox targets, never-set flags, uninitialised variables, duplicate
                                              # names, typo sheets ("var_defaults": {"varKPI": "Revenue"} for D3)
  "self_contained": true,                     # default true: no resources workbook needed on the tenant (see below)
  "resource_values": {"rngDimcustomer": "All Customers"},  # optional overrides for resource-provided values
  "schema": {"Version": ["Actual", "Budget"], "Month": ["2024", "2025", "2026"]},
                                              # live elements per dimension from the schema read (step 2). With it, every
                                              # PALO.PICKLIST on a dimension (ComboBoxes, dropdowns, cells) keeps only live
                                              # elements; when none is left it lists "picklists" or the schema's elements, and
                                              # the validator runs with --schema so a stale dropdown is an ERROR
  "picklists": {"Version": ["Actual", "Budget"]},   # optional: exactly what each dimension's picklists list
  "combo_defaults": {"Month": "2026"},        # optional: the element a ComboBox on that dimension opens on (else the
                                              # dim_defaults element, else the first element of its "schema" list = put the
                                              # top element first)
  "month_levels": "year-quarter-month",       # optional: the Month levels (else read from the schema's Month list: yyyy-Qn
                                              # elements = Year > Quarter > Month, the house shape; none = Year > Month). A
                                              # Month tree ComboBox opening on a quarter / month gets its path through them
  "rename_vars": {"varMonth": "varPeriod"},   # optional: a container @variable whose MEANING changes in this build
  "translations": "auto",                    # 2.0.0: auto (default) = a #_Translations lookup stays only when the schema's
                                              # Translations dimension has its key, else it becomes the key as plain text;
                                              # "plain" = always plain text; "keep" = never touch them
  "time_pattern": {"month": "{Mon} {yyyy}", "quarter": "Q{q} {yyyy}", "year": "{yyyy}"}
                                              # optional, ONLY from the user's answer: the time naming when the live
                                              # elements do not show it (wss_time.py prints UNKNOWN)
}
Time naming (2.0.0): the time dimension's naming is read from the schema's element list (wss_time.py) - yyyy-MM,
"Jan 2026", "01.2026", "Q1 2026" ... - never assumed. UNKNOWN naming, or a "month_levels" that contradicts the
elements, stops the retarget (exit 3) BEFORE anything is written: ask the user, then set "time_pattern". On a model
that is not yyyy-MM / yyyy-Qn the retarget rewrites the skeleton's keys into the model's naming: literal elements
("2026-01" -> "Jan 2026", only when the result exists), year&"-01" -> "Jan "&year, year&"-Q1" -> "Q1 "&year, and the
attribute cube of every renamed dimension ("#_Month" -> "#_Time"). What it cannot rewrite (LEFT(x,4)&"-01", &"_YTD"
on a model without YTD elements) it lists; the validator ERRORs it ("time key:").
self_contained: every reference to another workbook (ResourcesSK!, ResourcesOnePlatform!, 'Top Down Revenue Plan'! ...)
is resolved inside the report: rngDB -> "localhost/<database>", rngLanguage -> the user's login language from
USERLOCALE() (falls back to "~"), dimension defaults -> top elements (override them with resource_values, read from
the schema), icons -> removed, canvas resource links (res) -> removed. The report then imports into any tenant
that has the database, with or without a report model.
Prints what changed, then runs wss_validate.py on OUT (pass --native through as 4th arg).
The input is never modified.
"""
import json, os, re, shutil, subprocess, sys, tempfile, zipfile
from xml.sax.saxutils import escape, unescape

HERE = os.path.dirname(os.path.abspath(__file__))
LEGACY = {'3E8635': '16A34A', 'BE0611': 'DC2626', 'BC7100': 'F59E0B', '4FB83C': '16A34A', 'DE3618': 'DC2626',
          '22375E': '20355F', 'E5007E': 'ED1979',
          'DBEEF3': 'E9F3F7', 'E8F1F5': 'E9F3F7'}   # the skeletons' second / third input blue -> the one input token
QE = {'"': '&quot;'}


def split_args(s):
    """Split a function's argument string at top-level commas (respects quotes, parens, braces)."""
    out, depth, cur, q = [], 0, '', False
    for ch in s:
        if ch == '"': q = not q
        if not q:
            if ch in '({': depth += 1
            elif ch in ')}': depth -= 1
            elif ch == ',' and depth == 0:
                out.append(cur); cur = ''; continue
        cur += ch
    out.append(cur)
    return out


def find_calls(f, name):
    """Yield (start, args_start, end) of each NAME( ... ) call at any depth, innermost included."""
    for m in re.finditer(r'PALO\.%s\(' % name, f):
        i, depth, q = m.end(), 1, False
        while i < len(f) and depth:
            ch = f[i]
            if ch == '"': q = not q
            elif not q:
                if ch == '(': depth += 1
                elif ch == ')': depth -= 1
            i += 1
        yield m.start(), m.end(), i - 1


def reorder_formula(f, cubes, src, tgt, defaults, stats):
    for name in ('DATAC', 'DATA'):
        while True:
            done = True
            for s, a, e in find_calls(f, name):
                args = split_args(f[a:e])
                if len(args) != len(src) + 2: continue
                cube = args[1].strip()
                if cube.strip('"') not in cubes and cube not in ('rngCube',): continue
                by = dict(zip(src, args[2:]))
                new = args[:2] + [by.get(d, '"%s"' % defaults.get(d, 'All')) for d in tgt]
                if new == args: continue
                missing = [d for d in tgt if d not in by]
                if missing: stats['defaulted'].update(missing)
                f = f[:a] + ','.join(new) + f[e:]
                stats['resequenced'] += 1; done = False
                break
            if done: break
    return f


RESOLVE = {
    'rngdb': None,   # set at run time
    'rnglanguage': 'IF(ISERROR(PALO.EINDEX(rngDB,"#_Language",USERLOCALE(),"")),"~",USERLOCALE())',
    'language': 'IF(ISERROR(PALO.EINDEX(rngDB,"#_Language",USERLOCALE(),"")),"~",USERLOCALE())',
    'rngdimcustomer': '"All Customers"', 'rnglegalentity': '"All Legal Entities"',
    'rngdimproducts': '"All Products"', 'rngcostcentre': '"All Cost Centers"',
    'rnginitialplanningyear': 'YEAR(TODAY())+1', 'rngforecastyear': 'YEAR(TODAY())',
    'rnginitialforecastyear': 'YEAR(TODAY())', '_reportfolder': '""', 'rngseparator': '" • "',
    '_olapdatabase': None, '_solutiondatabase': None,   # set at run time
}
EXT = r"(?:'([^']+)'|(Resources\w*))!(\$?[A-Za-z_][\w.]*)"


def make_local(f, sheets, local_names, resolve, stats):
    """Resolve every reference to a workbook that is not this file."""
    def ext_ok(book):
        return book and book not in sheets
    # icons from a resource workbook: drop them
    f2, k = re.subn(r"SHOWPICT\(\s*(?:'[^']+'|Resources\w*)!\w+\s*\)", '""', f); stats['icons'] += k
    def rep(m):
        book = m.group(1) or m.group(2); name = m.group(3).lstrip('$')
        if not ext_ok(book): return m.group(0)
        stats['ext'] += 1
        if name.lower() in resolve: return '(%s)' % resolve[name.lower()]
        if name in local_names: return name
        stats['unresolved'].add('%s!%s' % (book, name)); return '""'
    f2 = re.sub(EXT, rep, f2)
    # a cell that is now just "(expr)" -> expr
    m = re.fullmatch(r'\((.*)\)', f2.strip())
    if m and f2 != f and f.strip().count('!') == 1: f2 = m.group(1)
    return f2


ISO_LIT = re.compile(r'((?:&quot;|"|<v>|<t>|<t xml:space="preserve">))((?:19|20)\d\d-(?:0[1-9]|1[0-2]|Q[1-4])(?:_YTD|_YTG)?)(?=(?:&quot;|"|</v>|</t>))')
BUILT = re.compile(r'((?:(?<![\w.$])\$?[A-Z]{1,3}\$?\d+|@\w+|(?<![\w.@])[A-Za-z_][\w.]*(?![\w.(]))(?:\s*[-+]\s*\d+)?)(&amp;|&)(&quot;|")-(0[1-9]|1[0-2]|Q[1-4])(&quot;|")')
LEFTOVER = re.compile(r'(&amp;|&)(&quot;|")(-(?:0[1-9]|1[0-2]|Q[1-4])|_YTD|_YTG)(&quot;|")')


def time_convert(x, pat, live, st, part):
    """rewrite ISO time keys in one XML part into the model's naming (pat from wss_time.detect)."""
    import wss_time
    def lit(m):
        new = wss_time.convert_iso(pat, m.group(2))
        if new and (not live or new in live):
            st['literal'] += 1; return m.group(1) + new
        st['left'].append('%s: "%s" (no such element in this naming)' % (part.split('/')[-1], m.group(2)))
        return m.group(0)
    x = ISO_LIT.sub(lit, x)
    def built(m):
        ref, amp, q, nn = m.group(1), m.group(2), m.group(3), m.group(4)
        lv, n = ('quarter', int(nn[1])) if nn.startswith('Q') else ('month', int(nn))
        e = wss_time.build_expr(pat, lv, '(%s)' % ref if re.search(r'[-+]', ref) else ref, n)
        if not e: return m.group(0)
        st['built'] += 1
        return e.replace('&', amp).replace('"', q)
    x = BUILT.sub(built, x)
    for m in LEFTOVER.finditer(x):
        if m.group(3).startswith('_') and pat.get('ytd') and pat['ytd'].endswith(m.group(3)): continue
        ctx = x[max(0, m.start() - 40):m.end()].replace('&quot;', '"').replace('&amp;', '&')
        st['left'].append('%s: ...%s' % (part.split('/')[-1], ctx[-60:]))
    return x


TR_CALL = re.compile(r'(?:_xll\.)?PALO\.DATAC?\(\s*[^,()]+?,\s*(?P<q>"|&quot;)#_Translations?(?P=q)\s*,\s*(?P=q)[^",&]*(?P=q)\s*,\s*'
                     r'(?P=q)(?P<key>(?:(?!(?P=q)).)*)(?P=q)\s*,\s*[^,()]+?\)', re.I)


class _AllKeys(set):
    def __contains__(self, k): return True


def plain_translations(x, live_keys, st):
    """2.0.0 (fix 7): a #_Translations lookup becomes its key as plain text unless the live model has that key -
    renamed dimensions and other models never inherit the skeleton's lookup keys."""
    def rep(m):
        k = m.group('key')
        if live_keys is not None and k in live_keys: st['tr_kept'] += 1; return m.group(0)
        st['tr_plain'] += 1
        return '%s%s%s' % (m.group('q'), k, m.group('q'))
    return TR_CALL.sub(rep, x)


DATA_RX = re.compile(r'(<f\b[^>]*>)(.*?)(</f>)|(<vt_string>)(.*?)(</vt_string>)|(\svalue=")([^"]*)(")', re.S)


def in_data(x, fn):
    """apply fn only to the text of formulas (<f>), element settings (<vt_string>) and cell-attribute values (value="...")
    - never to XML attributes such as r="11", s="11", fontId="11"."""
    def rep(m):
        for i in (1, 4, 7):
            if m.group(i) is not None: return m.group(i) + fn(m.group(i + 1)) + m.group(i + 2)
        return m.group(0)
    return DATA_RX.sub(rep, x)


def map_elements(t, emap, stats):
    for o, n in emap.items():
        for oo, nn in (('"%s"' % o, '"%s"' % n), ('&quot;%s&quot;' % o, '&quot;%s&quot;' % n), ('\\"%s\\"' % o, '\\"%s\\"' % n)):
            if oo in t: stats['elements'] += t.count(oo); t = t.replace(oo, nn)
    return t


def wss_inspect_unescape(x):
    return x.replace('&quot;', '"').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')


def main(a):
    if len(a) < 3 or a[0] in ('-h', '--help'):
        print(__doc__); return 0
    src_file, out_file, plan = a[0], a[1], json.load(open(a[2], encoding='utf8'))
    if os.path.abspath(src_file) == os.path.abspath(out_file): sys.exit('OUT must differ from IN')
    # 2.0.0 (fix 16): no build without the model profile - what holds data decides the defaults, and the validator
    # checks the defaults against it (data: ERROR). A plan without "profile" stops here, before anything is written.
    prof_path = plan.get('profile')
    if prof_path and not os.path.isabs(prof_path) and not os.path.isfile(prof_path):
        prof_path = os.path.join(os.path.dirname(os.path.abspath(a[2])), prof_path)
    if not prof_path and not plan.get('profile_waived'):
        print('STOP: plan.json has no "profile" - build the model profile first (wss_model_profile.py probes / build: two small '
              'reads per cube), add "profile": "PROFILE.json" to the plan and run again. Only the user can waive it '
              '("profile_waived": "<their reason>"); the report is then not checked against the data.')
        return 3
    if prof_path and not os.path.isfile(prof_path):
        print('STOP: the model profile %s does not exist - build it first (wss_model_profile.py)' % prof_path); return 3
    if not prof_path: print('WARN data NOT checked: profile waived (%s)' % plan.get('profile_waived'))
    db = plan['database']; cube_map = plan.get('cube_map', {}); emap = plan.get('element_map', {})
    rename = plan.get('dim_rename', {})
    src = [rename.get(d, d) for d in plan.get('source_dims', [])]; tgt = plan.get('target_dims', [])
    stats = {'ext': 0, 'icons': 0, 'res': 0, 'unresolved': set(), 'resequenced': 0, 'defaulted': set(), 'db': 0, 'cube': 0, 'elements': 0, 'tokens': 0, 'defects': 0, 'dims': 0}
    z = zipfile.ZipFile(src_file)
    raw_all = ''.join(z.read(n).decode('utf8', 'ignore') for n in z.namelist() if n.endswith('.xml'))
    plain = raw_all.replace('&quot;', '"')
    dbs = set(re.findall(r'localhost/([\w.-]+)', plain)) | set(re.findall(r'\["localhost",\s*"([\w.-]+)"', plain))
    dbs.discard(db)
    used_names = raw_all
    sheets = set(re.findall(r'<sheet name="([^"]+)"', z.read('xl/workbook.xml').decode('utf8')))
    local_names = set(re.findall(r'<definedName[^>]*\bname="([^"]+)"', z.read('xl/workbook.xml').decode('utf8')))
    resolve = dict(RESOLVE); resolve['rngdb'] = '"localhost/%s"' % db
    resolve['_olapdatabase'] = resolve['_solutiondatabase'] = '"%s"' % db
    for k_, v_ in plan.get('resource_values', {}).items():
        resolve[k_.lower()] = v_[1:] if str(v_).startswith('=') else '"%s"' % v_
    selfc = plan.get('self_contained', True)
    # 2.0.0 (fix 2): the time naming from the live elements, checked BEFORE anything is written
    sys.path.insert(0, HERE)
    import wss_time
    tpat, tdim = None, None
    sch0 = plan.get('schema') or {}
    found = wss_time.time_dims(sch0)
    for d_, p_ in found.items():
        if p_.get('month') or p_.get('quarter') or p_.get('unknown'): tdim, tpat = d_, p_; break
    if isinstance(plan.get('time_pattern'), dict):
        tpat = dict(plan['time_pattern']); tpat.setdefault('levels', [lv for lv in ('year', 'quarter', 'month') if tpat.get(lv)])
        if tpat.get('month') and '{Mon}' in tpat['month'] and not tpat.get('month_names'):
            tpat['month_names'] = wss_time.MONTH_NAMES['en']
        print('retarget: time naming from plan "time_pattern" (the user\'s answer): %s' % wss_time.describe(tpat))
    elif tpat and tpat.get('unknown'):
        print('STOP time naming: %s' % wss_time.describe(tpat))
        print('ASK the user which elements of %s are years, quarters and months (show the examples), then set plan.json '
              '"time_pattern", e.g. {"month": "{Mon} {yyyy}", "quarter": "Q{q} {yyyy}", "year": "{yyyy}"}. Nothing was written.' % tdim)
        return 3
    elif tpat:
        print('retarget: time dimension %s - %s' % (tdim, wss_time.describe(tpat)))
    if tpat and plan.get('month_levels'):
        import wss_ops as _O
        claimed = _O.month_levels(plan['month_levels']) if isinstance(plan['month_levels'], str) else [str(x).lower() for x in plan['month_levels']]
        if claimed and claimed != tpat['levels']:
            print('STOP time levels: plan "month_levels" says %s, but the live elements of %s are %s. Remove "month_levels" '
                  '(the elements decide) or ask the user. Nothing was written.' % (' > '.join(claimed), tdim, ' > '.join(tpat['levels'])))
            return 3
    convert = bool(tpat) and not wss_time.is_iso(tpat)
    live_time = set(sch0.get(tdim) or []) if tdim else set()
    tstats = {'literal': 0, 'built': 0, 'left': [], 'attr': 0, 'tr_plain': 0, 'tr_kept': 0}
    trmode = plan.get('translations', 'auto')   # auto: keep a lookup only when the live Translations dimension has its key
    trdim = next((d for d in sch0 if d.lower() in ('translations', 'translation', '_translation')), None)
    live_keys = None if trmode == 'plain' or not trdim else set(sch0[trdim])
    if trmode == 'keep': live_keys = _AllKeys()
    zo = zipfile.ZipFile(out_file, 'w', zipfile.ZIP_DEFLATED)
    for info in z.infolist():
        data = z.read(info.filename)
        if info.filename.endswith(('.xml', '.rels')):
            x = data.decode('utf8')
            for old in sorted(dbs, key=len, reverse=True):
                # whole names only: a target that starts with an old name (Sales -> Sales_New) is never
                # matched again (the 1.0 string replace produced Sales_New_New)
                for pat, n in ((r'localhost/%s(?![\w.-])' % re.escape(old), 'localhost/%s' % db), (r'"%s"' % re.escape(old), '"%s"' % db),
                               (r'&quot;%s&quot;' % re.escape(old), '&quot;%s&quot;' % db)):
                    x, k = re.subn(pat, lambda m: n, x); stats['db'] += k
            for oc, nc in cube_map.items():
                if oc in set(plan.get('source_dims', [])) | set(rename):
                    # the cube shares its name with a dimension (Cost Center): replace it only where a CUBE is named
                    for q in ('"', '&quot;'):
                        x, k = re.subn(r'(PALO\.(?:DATAC?|SETDATA(?:IF)?|VIEW\.TABLEXML|DATAV|CUBEDIMENSION|EXPANDTYPE)\(\s*[^,()]+?,\s*)%s%s%s'
                                       % (q, re.escape(oc), q), lambda m: m.group(1) + q + nc + q, x); stats['cube'] += k
                    for pat in (r'(&lt;cube[^&]*&gt;)%s(&lt;/cube&gt;)', r'(<cube[^>]*>)%s(</cube>)'):
                        x, k = re.subn(pat % re.escape(oc), lambda m: m.group(1) + nc + m.group(2), x); stats['cube'] += k
                else:
                    for o, n in (('"%s"' % oc, '"%s"' % nc), ('&quot;%s&quot;' % oc, '&quot;%s&quot;' % nc)):
                        stats['cube'] += x.count(o); x = x.replace(o, n)
                    # 2.0.0: the KPI ViewXML names its cube as <cube ...>Sales</cube> (escaped once or twice), not in quotes
                    for pat in (r'(&amp;lt;cube[^&]*&amp;gt;)%s(&amp;lt;/cube&amp;gt;)', r'(&lt;cube[^&]*&gt;)%s(&lt;/cube&gt;)', r'(<cube[^>]*>)%s(</cube>)'):
                        x, k = re.subn(pat % re.escape(oc), lambda m: m.group(1) + nc + m.group(2), x); stats['cube'] += k
                x, k = re.subn(r'(<v>)%s(</v>)' % re.escape(oc), r'\g<1>%s\2' % nc, x); stats['cube'] += k
            if src and tgt and '/worksheets/' in info.filename:
                cubes = set(cube_map.values()) | set(cube_map)
                def fx(m):
                    f = unescape(m.group(2), {'&quot;': '"', '&apos;': "'"})
                    f2 = reorder_formula(f, cubes, src, tgt, plan.get('dim_defaults', {}), stats)
                    return m.group(1) + escape(f2) + m.group(3)
                x = re.sub(r'(<f\b[^>]*>)(.*?)(</f>)', fx, x, flags=re.S)
            if selfc and '/worksheets/' in info.filename:
                def lx(m):
                    f = unescape(m.group(2), {'&quot;': '"', '&apos;': "'"})
                    return m.group(1) + escape(make_local(f, sheets, local_names, resolve, stats)) + m.group(3)
                x = re.sub(r'(<f\b[^>]*>)(.*?)(</f>)', lx, x, flags=re.S)
            if selfc and 'embeddedObject' in info.filename:
                def dres(m):
                    if re.search(r'key="type\?ro"><vt_value><vt_string>res<', m.group(0)): stats['res'] += 1; return ''
                    return m.group(0)
                x = re.sub(r'<worksheet_element>.*?</worksheet_element>', dres, x, flags=re.S)
                def lp(m):
                    v = unescape(m.group(2), {'&quot;': '"', '&apos;': "'"})
                    if not re.search(EXT, v): return m.group(0)
                    return m.group(1) + escape(make_local(v, sheets, local_names, resolve, stats), {'"': '&quot;'}) + m.group(3)
                x = re.sub(r'(<vt_string>)(=[^<]*)(</vt_string>)', lp, x)
            if emap and ('/worksheets/' in info.filename or 'embeddedObject' in info.filename):
                # 2.0.0 (fix 11): element names are swapped only inside formulas and element settings - a plain replace of
                # "11" -> "21" also hit fontId="11" in styles.xml and r="11" / s="11" on rows and cells (the file broke)
                x = in_data(x, lambda t: map_elements(t, emap, stats))
            if trmode != 'keep' and ('/worksheets/' in info.filename or 'embeddedObject' in info.filename):
                x = plain_translations(x, live_keys, tstats)
            if convert:   # 2.0.0: skeleton keys (yyyy-MM / yyyy-Qn) -> the model's own naming
                x = time_convert(x, tpat, live_time, tstats, info.filename)
            for o, n in rename.items():   # 2.0.0: the attribute cube of a renamed dimension ("#_Month" -> "#_Time")
                for q in ('"', '&quot;'):
                    x, k = re.subn(r'%s#_%s%s' % (q, re.escape(o), q), lambda m: q + '#_' + n + q, x); tstats['attr'] += k
            for o, n in rename.items():   # renamed dimensions inside subsets, dropdowns, ENAME/ELIST... (not DATA/DATAC: cubes)
                for q in ('"', '&quot;'):
                    x, k = re.subn(r'(PALO\.(?!DATAC?\b|SETDATA)\w+\(\s*[^,()]+?,\s*)%s%s%s(?=\s*[,)])' % (q, re.escape(o), q),
                                   lambda m: m.group(1) + q + n + q, x); stats['dims'] += k
                    x, k = re.subn(r'(%sdimension%s\s*:\s*%s)%s(%s)' % (q, q, q, re.escape(o), q), lambda m: m.group(1) + n + m.group(2), x); stats['dims'] += k
                    x, k = re.subn(r'(\[%slocalhost%s\s*,\s*%s[^%s&]*%s\s*,\s*%s)%s(%s)' % (q, q, q, q[0], q, q, re.escape(o), q),
                                   lambda m: m.group(1) + n + m.group(2), x); stats['dims'] += k
                    x, k = re.subn(r'(%stype%s\s*:\s*%sdim%s\s*,\s*%sname%s\s*:\s*%s)%s(%s)' % (q, q, q, q, q, q, q, re.escape(o), q),
                                   lambda m: m.group(1) + n + m.group(2), x); stats['dims'] += k
                # 2026-11-17: a DynaRange subset sits JSON-escaped in hbdata (ss_func ...\"Product\"...): rename it there too
                x, k = re.subn(r'(PALO\.(?!DATAC?\b|SETDATA)\w+\(\s*[^,()]+?,\s*)\\"%s\\"(?=\s*[,)])' % re.escape(o),
                               lambda m: m.group(1) + '\\"' + n + '\\"', x); stats['dims'] += k
            for o, n in plan.get('replace', []):
                x = x.replace(o, n).replace(escape(o, QE), escape(n, QE))
            if plan.get('tokens', True):
                for pat, rep in ((r'("family"\s*:\s*")Inter', r'\1Segoe UI'), (r'(&quot;family&quot;\s*:\s*&quot;)Inter', r'\1Segoe UI'),
                                 (r'(<name val=")Inter(")', r'\1Segoe UI\2')):
                    x, k = re.subn(pat, rep, x); stats['tokens'] += k
                for o, n in LEGACY.items():
                    for p_, r_ in ((r'#%s\b' % o, '#' + n), (r'0x%s\b' % o, '0x' + n), (r'\bFF%s\b' % o, 'FF' + n)):
                        x, k = re.subn(p_, r_, x, flags=re.I); stats['tokens'] += k
            if plan.get('fix_defects', True):
                x, k = re.subn(r"\n[ \t]*define_variable\(\s*'\w+'\s*,\s*(19|20)\d\d\s*\);?", '', x); stats['defects'] += k
                if info.filename == 'xl/workbook.xml':
                    def drop(m):
                        nm = m.group(1)
                        if '#REF!' in m.group(0) and not re.search(r'(?<![\w.])%s(?![\w])' % re.escape(nm),
                                                                   used_names.replace(m.group(0), '')):
                            stats['defects'] += 1; return ''
                        return m.group(0)
                    x = re.sub(r'<definedName[^>]*\bname="([^"]+)"[^>]*>[^<]*</definedName>', drop, x)
                    if plan.get('self_contained', True):   # unused names pointing to sheets that are not in the file
                        def drop2(m):
                            ref = m.group(2); bk = re.match(r"=?'?([^'!]+)'?!", ref or '')
                            if bk and bk.group(1) not in sheets and not re.search(r'(?<![\w.])%s(?![\w])' % re.escape(m.group(1)),
                                                                                    used_names.replace(m.group(0), '')):
                                stats['defects'] += 1; return ''
                            return m.group(0)
                        x = re.sub(r'<definedName[^>]*\bname="([^"]+)"[^>]*>([^<]*)</definedName>', drop2, x)
            data = x.encode('utf8')
        zo.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    zo.close()
    print('retarget: dimension names renamed in subsets / dropdowns / element functions: %d' % stats['dims'])
    print('retarget: DB %s -> %s (%d), cube %s (%d), PALO calls re-sequenced %d%s, elements %d, token fixes %d, defects removed %d'
          % (sorted(dbs) or '-', db, stats['db'], cube_map or '-', stats['cube'], stats['resequenced'],
             (' (defaulted dims: %s)' % ', '.join(sorted(stats['defaulted']))) if stats['defaulted'] else '',
             stats['elements'], stats['tokens'], stats['defects']))
    if tstats['tr_plain'] or tstats['tr_kept']:
        print('retarget: translation lookups - %d turned into plain text (key not in the live %s), %d kept'
              % (tstats['tr_plain'], trdim or 'model (no Translations dimension in schema)', tstats['tr_kept']))
    if convert or tstats['attr']:
        print('retarget: time keys rewritten to the model naming - %d literal element(s), %d built key(s); attribute cubes renamed %d'
              % (tstats['literal'], tstats['built'], tstats['attr']))
        if tstats['left']:
            print('retarget: TIME KEYS NOT REWRITTEN (fix them; the validator ERRORs "time key:"): ' + '; '.join(sorted(set(tstats['left']))[:12]))
    if selfc:
        print('self-contained: %d external references resolved, %d resource icons removed, %d canvas resource links removed%s'
              % (stats['ext'], stats['icons'], stats['res'],
                 ('; UNRESOLVED (set to ""): %s' % ', '.join(sorted(stats['unresolved']))) if stats['unresolved'] else ''))
    if selfc:   # rngDB / rngLanguage must hold a value inside the report itself
        sys.path.insert(0, HERE)
        import wss_inspect, wss_edit
        b = wss_inspect.load(out_file); fills = []
        cells = {(s['name'], c['r']): c for s in b['sheets'] for c in s['cells']}
        for d in b['definedNames']:
            key = d['name'].lower()
            if key not in ('rngdb', 'rnglanguage'): continue
            m = re.match(r"=?'?([^'!]+)'?!\$?([A-Z]+)\$?(\d+)$", d['ref'] or '')
            if not m: continue
            c = cells.get((m.group(1), m.group(2) + m.group(3)))
            if not c or (not c['f'] and c['v'] in (None, '')):
                fills += ['--set-cell', m.group(1), m.group(2) + m.group(3), '=' + resolve[key]]
        if fills:
            tmp = os.path.join(tempfile.mkdtemp(), 'step.wss'); shutil.move(out_file, tmp)
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()): wss_edit.main([tmp, out_file] + fills)
            os.remove(tmp)
            print('self-contained: filled empty %s' % ', '.join(fills[i + 1] + '!' + fills[i + 2] for i in range(0, len(fills), 4)))
    # rngCube held as a shared string (OPEX_Forecast: "Cost Center") is not reached by the text pass: set it here
    if cube_map:
        sys.path.insert(0, HERE)
        import wss_inspect, wss_edit, contextlib, io
        b = wss_inspect.load(out_file); fixes = []
        cells = {(s_['name'], c['r']): c for s_ in b['sheets'] for c in s_['cells']}
        for d in b['definedNames']:
            if d['name'].lower() != 'rngcube': continue
            m = re.match(r"=?'?([^'!]+)'?!\$?([A-Z]+)\$?(\d+)$", d['ref'] or '')
            c = cells.get((m.group(1), m.group(2) + m.group(3))) if m else None
            if c and not c['f'] and c['v'] in cube_map:
                fixes += ['--set-cell', m.group(1), m.group(2) + m.group(3), '="%s"' % cube_map[c['v']]]
        if fixes:
            tmp = os.path.join(tempfile.mkdtemp(), 'step.wss'); shutil.move(out_file, tmp)
            with contextlib.redirect_stdout(io.StringIO()): wss_edit.main([tmp, out_file] + fixes[:4])
            os.remove(tmp)
            print('retarget: rngCube %s!%s -> %s' % (fixes[1], fixes[2], fixes[3]))
    # picklists and variables (2026-11-10): dropdowns and ComboBoxes list live elements only; one name = one meaning
    schema = plan.get('schema') or {}
    ops = []
    if schema or plan.get('picklists'):
        sys.path.insert(0, HERE)
        import wss_checks
        import wss_layout
        bk = wss_layout.load_book(out_file)
        texts = []
        for sh in bk['sheets'].values():
            texts += [sh.xml.replace('&quot;', '"')] + [v for _, p in sh.elements for v in p.values() if isinstance(v, str)]
            texts += [wss_inspect_unescape(x) for x in re.findall(r'<attribute name="&quot;dval&quot;" value="(.*?)"/>', sh.emb or '', re.S)]
        bk['z'].close()   # 3.0.0: no open handle when the file is moved later (Windows-backed folder)
        lists = {}
        for t in texts:
            for dim, items, _ in wss_checks.subset_lists(t):
                if items: lists.setdefault(dim, []).append(items)
        for dim, seen in lists.items():
            want = (plan.get('picklists') or {}).get(dim)
            if not want and dim in schema:
                live = set(schema[dim]); keep = []
                for items in seen:
                    for e in items:
                        e2 = emap.get(e, e)
                        if e2 in live and e2 not in keep: keep.append(e2)
                want = keep or list(schema[dim])[:12]
                if all(all(emap.get(e, e) in live for e in items) for items in seen): want = None   # nothing stale
            if want: ops += ['--picklist', dim, ','.join(want)]
    if schema:   # every ComboBox opens on a live element: combo_defaults > dim_defaults > the schema's first (top) element
        import wss_checks, wss_layout
        bk = wss_layout.load_book(out_file)
        for sh in bk['sheets'].values():
            for _, p_ in sh.elements:
                if p_.get('formel_type') != 'ComboBox': continue
                sl = wss_checks.subset_lists(p_.get('dsrc') or '')
                if not sl or sl[0][0] not in schema: continue
                dim = sl[0][0]
                try: sv = json.loads(p_.get('data') or '{}').get('selval')
                except ValueError: continue
                if sv is None or str(sv) in schema[dim]: continue
                want = (plan.get('combo_defaults') or {}).get(dim) or plan.get('dim_defaults', {}).get(dim)
                want = want if want in schema[dim] else next((e for e in (sl[0][1] or []) if e in schema[dim]), schema[dim][0])
                ops += ['--combo-default', wss_layout.el_name(p_), want]
        bk['z'].close()   # 3.0.0: an open handle makes the move below lose the file on a Windows-backed folder
    for o, n in (plan.get('rename_vars') or {}).items(): ops += ['--rename-var', o, n]
    if ops:
        sys.path.insert(0, HERE)
        import wss_edit, wss_ops, contextlib, io
        lv = tpat['levels'] if tpat else wss_ops.month_levels(plan)   # 2.0.0: levels AND naming from the live elements
        if lv:
            lvf = os.path.join(tempfile.mkdtemp(), 'month_levels.json')
            json.dump({'schema': sch0, 'time_dim': tdim} if tdim and not plan.get('time_pattern') else {'month_levels': '-'.join(lv)},
                      open(lvf, 'w', encoding='utf8'), ensure_ascii=False)
            ops = ['--month-levels', lvf] + ops
            print('retarget: Month levels %s (a period default opens through its year%s)' % (' > '.join(lv), ' and quarter' if 'quarter' in lv else ''))
        tmp = os.path.join(tempfile.mkdtemp(), 'step.wss'); shutil.move(out_file, tmp)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): wss_edit.main([tmp, out_file] + ops)
        os.remove(tmp)
        print('picklists / variables: ' + '; '.join(l.strip() for l in buf.getvalue().splitlines() if l.startswith('--')))
    if plan.get('fix_defects', True) and plan.get('auto_fix', True):   # 2.0.0 (fix 4): documented skeleton defects (auto_fix false: off)
        sys.path.insert(0, HERE)
        import wss_defects
        tmp = os.path.join(tempfile.mkdtemp(), 'pre_defects.wss'); shutil.move(out_file, tmp)
        for line in wss_defects.fix(tmp, out_file, plan): print('defects: ' + line)
    extra = a[3:]
    if schema:
        sp = os.path.join(tempfile.mkdtemp(), 'schema.json')
        json.dump(schema, open(sp, 'w', encoding='utf8'), ensure_ascii=False)
        extra = extra + ['--schema', sp]
    if prof_path and '--profile' not in extra: extra = extra + ['--profile', prof_path]
    r = subprocess.run([sys.executable, '-I', '-B', os.path.join(HERE, 'wss_validate.py'), out_file] + extra,
                       capture_output=True, text=True)
    print(r.stdout.strip())
    return r.returncode


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
