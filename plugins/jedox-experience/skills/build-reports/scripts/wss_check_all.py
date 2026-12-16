#!/usr/bin/env python3
"""Every script check of a finished report in ONE call, with one PASS / FAIL table (2.0.0, fix 9). Read-only.

  python3 -I wss_check_all.py REPORT.wss PROFILE.json WORK/ --mockup layout.json [--plan plan.json]
                              [--native] [--no-widget] [--no-db] [--resources NAME] [--others A.wss B.wss ...]
                              [--accept accepted.txt] [--profile-waived "<the user's reason>"] [--brief OUT.questions.json]
                              [--mockup-waived "<the user's words>"] [--reuse-decisions] [--changed-only] [--fresh]

FRESH (3.0.0 review): kept probe outputs (below) are live reads of one moment. --fresh drops them all and every probe is
read live again - use it after ANY write to Jedox (an import test that typed or saved values, SetdataBulk, a rule
change) and after switching tenant or user. Without it they are dropped anyway 6 hours after this script first used
them (WORK/ft/kept_since.json).

DECISIONS (3.0.0, B13): the user's decisions of a check - the --mockup-waived and --profile-waived words and the
--accept lines - are stored next to the report as REPORT.decisions.json. After a fix, --reuse-decisions applies them
again (an option given on the command line wins), so a re-check never asks the user the same thing twice; a stored
decision is printed ("INFO decisions: ...") and nothing is ever decided without the user's words.

CHANGED ONLY (3.0.0, opt-in): --changed-only keeps WORK/check_state.json and, on the next --changed-only run, reuses
the earlier formula test (rows 4 and 5: no probes, no three selections) when the model profile, the options, the plugin's
scripts and every part of the report are the same - except the LOOK of embedded parts (the canvas grid, styles, sizes:
a --layout or look fix). Anything else changed = the full run, said in "INFO changed-only: full run - <why>". Every
other check always runs again. Without the option nothing is kept and every check runs (the default).

Why: the report-checker agent took 7-10 minutes per round and repeated what scripts can decide. This runs the seven
checks of agents/report-checker.md as scripts, the same way every time:

  1 Rules         wss_validate.py (FLAG, --schema PLAN, --profile PROFILE, with OTHERS): every ERROR; every WARN on
                  text, grid, colours or fonts
  2 Grid / sizes  the validator's geometry + the drawn canvas against the approved mockup (--mockup, 2 px)
  3 Look          wss_render.py -> WORK/look.png: text, numbers or tables cut, empty charts, values on screen;
                  wss_widget_check.py for every HTML widget: its HTML (html_check), feed, tags, data and size
  4 Data          wss_formula_test.py check: the report's own formulas against the live model, three selections;
                  every question of the brief shows data (OUT.questions.json from wss_compile.py, or --brief)
  5 Input cells   the write test (rules, element types, Input layer) + the validator's splash guard / Adjusted lines
  6 Filters       the validator's filter, ComboBox and variable rules (order, live defaults, names, set variables)
  7 Speed         the validator's speed / paging lines

Every ERROR fails its row; every WARN (and the IFERROR INFO line) fails too, unless it is information (no DynaRange in
the file, reads not resolvable offline, input on a small consolidation by design, not drawn) or the design brief
justifies it in --accept (one line each: at least 20 characters of the WARN text | the reason). A script that does
not finish fails its row. --mockup is the APPROVED layout.json of Build step 3 (never the compiler's OUT.layout.json);
without it row 2 fails - unless the user said to skip the mockup: --mockup-waived "<the user's words>" (only on the
user's word, never empty) compares the drawn canvas with the compiler's own OUT.layout.json next to the report (or,
without one, checks the grid only) and row 2 says "mockup waived by the user: <words>". Without --plan the profile's
live elements are the schema. --profile-waived (only on the user's word) runs without a profile: rows 4 and 5 are
WAIVED and the agent is needed.

Probes: the formula test needs the live values. The first run writes WORK/ft/probes_next.json and stops with exit 4
("NEXT: ..."): run every probe of it in ONE batch (reporter_GetCubeDataResponse, args exactly), save each output as
WORK/ft/res/<id>.json, and run this again. A changed report gets new probes (exit 4 again), but what was already read
is kept - a probe with the same args keeps its output, any other keeps the cells it shares with the earlier run
(WORK/ft/prev/<id>.json) - so probes_next.json asks only for the new rows / columns. Every probe cell is read live:
serving cells from the model profile is off (review 2026-11-23; wss_formula_test.py documents the experimental opt-in
JX_SERVE_PROFILE=1, which the skill's workflow never sets).

Prints the table, then
  CHECK-ALL: PASS | PASS - data WAIVED (...) | FAIL (n)     (WAIVED: the profile was waived, rows 4-5 not checked)
  AGENT: not needed (fast path) | needed - <why>
  LOG: WORK/check_all.log  (the table, every failing line in full and each sub-script's whole output)
The agent (report-checker) is needed only for what no script judges: a widget that does not use the template feed
parser, macros or buttons that act, several reports of one solution, a profile waived - and input cells only when the
write test could not decide them: it did not finish, it failed, a planning DynaRange's base row could not be tested
(the reason is printed), or a cube rule of the planned cube has an area on open input cells that the three selections
never reached - another entity, version or year beyond the lock's closed months (the formula test's "write reach:"
line; review 2026-11-23: a B: rule for Legal Entity 13 and a C: rule on Total Group passed) - or the profile holds no
cube rules of that cube. A planning template whose write test covered the root (consolidated) and a base row of every
DynaRange in all three selections, reached every such rule area and passed needs no agent. Then open WORK/look.png
either way and compare it with the approved mockup.
Exit 0 PASS, 1 FAIL, 3 STOP (no model profile, an --accept file that does not exist, --mockup-waived with an empty
reason), 4 probes to run.
"""
import html as H, json, os, re, shutil, subprocess, sys, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP_H = 6   # 3.0.0 review (34): kept probe outputs are read again after this many hours (WORK/ft/kept_since.json)


def run(script, *args):
    r = subprocess.run([sys.executable, '-I', '-B', os.path.join(HERE, script)] + [str(a) for a in args], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def lines(out, tag):
    return [l[len(tag):].strip() for l in out.splitlines() if l.startswith(tag)]


# WARN lines that are information, never a FAIL: printed as INFO so the agent and the builder still see them
INFO_ONLY = [('validate', re.compile(r'^no DynaRange in the file')),
             ('formula', re.compile(r'not resolvable offline')),
             ('formula', re.compile(r'^write: \d+ input cell\(s\) on the consolidated')),   # planning at any level: by design
             ('render', re.compile(r'(^|: )look: not drawn')),   # the renderer prefixes its lines with the canvas sheet
             ('render', re.compile(r'^widget .*: tags - not checked')),
             # 3.0.0 review: splash dropdowns on several sheets (wss_checks_kb) - shown, never a FAIL: the user chose a NOTE
             # for it in chunk 4 (2026-11-27); promote it to a FAIL by removing this line
             ('validate', re.compile(r'^splash: \d+ planning grids on'))]
ROW_RX = [  # first match wins; anything that matches none goes to row 1 - no line is ever dropped
    (5, re.compile(r'^splash:')),   # 3.0.0 review: splash dropdowns on several sheets (wss_checks_kb) - an input-cell matter
    (4, re.compile(r'^(comparison year|comparison label|version label|model):', re.I)),   # the year rule, its labels; a cube error (2026-11-23)
    (2, re.compile(r'^(sheet \S.*DynaRange|tree order:|dynarange:)', re.I)),       # a table alone on its sheet, trees top down, no two side by side (C22)
    (7, re.compile(r'^speed |paging|IFERROR', re.I)),
    (5, re.compile(r'splash guard|Adjusted|^write:|input cell', re.I)),
    (2, re.compile(r'layout|band|grid|canvas|card|KPI row|balanced|panel|frame|wider than the canvas|wrapper|spacer|look: mockup', re.I)),
    (6, re.compile(r'ComboBox|filter|variable|@\w+|picklist|dropdown|month tree|default|first filter', re.I)),
    (4, re.compile(r'^data:|empty in all three|0 in all three|KPI .*(0|offline)|cube read|coordinate|element', re.I)),
]


def question_checks(rep, qmap, values):
    """a question of the brief whose components all show nothing (0 / empty) in the default selection: the screen does not
    answer it. Components: KPI cards (their value), charts / widgets (their source range), frames (their range)."""
    sys.path.insert(0, HERE)
    import wss_layout as L
    book = L.load_book(rep)
    el = {}
    for sn, sh in book['sheets'].items():
        for _, p in sh.elements: el[L.el_name(p)] = (sn, p)
    cells = values.get('cells') or {}; kpis = values.get('kpis') or {}
    # Round G+J: a chart whose source is computed from reads elsewhere (the stacked bridge) shows the computed numbers
    tnum_ = {k: v for k, v in (values.get('texts') or {}).items() if isinstance(v, (int, float)) and not isinstance(v, bool) and k not in cells}
    if tnum_: cells = dict(cells, **tnum_)
    def nz(v):
        v = v[0] if isinstance(v, list) else v
        return isinstance(v, (int, float)) and not isinstance(v, bool) and v != 0
    ERRV_ = ('#VALUE!', '#NAME?', '#REF!', '#N/A', '#DIV/0!', '#NULL!', '#NUM!')
    def nz_text(v):   # Round D (D2): an attribute screen's cells hold text - a non-empty value that is no error shows data
        v = v[0] if isinstance(v, list) else v
        return nz(v) or (isinstance(v, str) and bool(v.strip()) and v.strip() not in ERRV_)
    text_c = set()
    def shows(name):
        if '%s.prim_viewxml' % name in kpis: return nz(kpis['%s.prim_viewxml' % name])
        if name not in el: return None
        sn, p = el[name]
        rng = L.parse_range(p.get('dsrc') or p.get('lctn') or '')
        if not rng: return None
        rs, c1, r1, c2, r2 = rng; rs = rs or sn
        for k, v in cells.items():
            if '!' not in k: continue
            s_, ref = k.split('!', 1)
            mm = re.match(r'([A-Z]+)(\d+)$', ref)
            if s_ == rs and mm and c1 <= L.colnum(mm.group(1)) <= c2 and r1 <= int(mm.group(2)) <= r2 and (nz_text(v) if name in text_c else nz(v)): return True
        return False
    out = []
    qs = qmap.get('questions') if isinstance(qmap, dict) else None
    if not isinstance(qs, dict): return ['the questions file is not the one wss_compile.py writes ({"questions": {id: ...}})']
    for qid, q in qs.items():
        comps = [c for c in (q.get('components') or []) if isinstance(c, str)]
        text_c.clear()   # Round D review: text counts as data only when every component of the question shows text
        tc_ = {c for c in (q.get('text_components') or []) if isinstance(c, str)}
        if comps and set(comps) <= tc_: text_c.update(tc_)
        res = [shows(c) for c in comps]
        missing = [c for c, r in zip(comps, res) if r is None]
        if not comps:
            out.append('question %s ("%s") has no component on the screen' % (qid, str(q.get('text') or '')[:50]))
        elif missing:
            out.append('question %s: %s not found in the report or without a read value - the check cannot confirm it shows data'
                       % (qid, ', '.join(missing[:4])))
        elif all(r is False for r in res):
            out.append('question %s ("%s") shows no data in the default selection - its %s read 0 / empty'
                       % (qid, str(q.get('text') or '')[:50], ', '.join(q['components'][:4])))
    return out


def main(a):
    if len(a) < 3 or a[0] in ('-h', '--help'): print(__doc__); return 0
    rep, prof, work = a[0], a[1], a[2]
    opt = lambda k: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else None
    waived = opt('--profile-waived')
    if '--profile-waived' in a and (not waived or not waived.strip() or waived.startswith('--')):
        print('STOP: --profile-waived needs the user\'s own words ("<what the user said>") - an empty reason is refused'); return 3
    dpath = os.path.splitext(rep)[0] + '.decisions.json'   # B13: the user's decisions, next to the report
    stored = {}
    if '--reuse-decisions' in a and os.path.isfile(dpath):
        try: stored = json.load(open(dpath, encoding='utf8'))
        except ValueError: stored = {}
        if not isinstance(stored, dict): stored = {}
    reused = []
    if not waived and stored.get('profile_waived'): waived = stored['profile_waived']; reused.append('profile waived')
    mock_waived = None
    if '--mockup-waived' in a:   # A4 (only on the user's word, like --profile-waived): row 2 without the approved mockup
        mock_waived = (opt('--mockup-waived') or '').strip()
        if not mock_waived or mock_waived.startswith('--'):
            print('STOP: --mockup-waived needs the user\'s own words ("<what the user said>") - an empty reason is refused'); return 3
    if mock_waived is None and '--mockup' not in a and stored.get('mockup_waived'):
        mock_waived = stored['mockup_waived']; reused.append('mockup waived')
    pj = None
    if prof and os.path.isfile(prof):
        try: pj = json.load(open(prof, encoding='utf8'))
        except ValueError: pj = None
        if not isinstance(pj, dict) or not pj.get('cubes') or not pj.get('elements'):
            print('STOP: %s is no model profile (no "cubes" / "elements") - build it with wss_model_profile.py build' % prof); return 3
    elif not waived:
        print('STOP: no model profile (%s) - build it first (wss_model_profile.py probes / build); without it the defaults and '
              'measures are not checked against the data. Only the user can waive it: --profile-waived "<their reason>"' % prof)
        return 3
    os.makedirs(work, exist_ok=True)
    flags = [f for f in ('--native', '--no-widget', '--no-db') if f in a] + (['--resources', opt('--resources')] if opt('--resources') else [])
    others = []
    if '--others' in a:
        for x in a[a.index('--others') + 1:]:
            if x.startswith('--'): break
            others.append(x)
    accepted, bad_acc = [], []
    if opt('--accept'):
        if not os.path.isfile(opt('--accept')): print('STOP: --accept file %s does not exist' % opt('--accept')); return 3
        for l in open(opt('--accept'), encoding='utf8'):
            if not l.strip(): continue
            t_, _, r_ = l.partition('|')
            t_, r_ = t_.strip(), r_.strip()
            if len(t_) < 20 or not r_: bad_acc.append(l.strip())   # a fragment would accept a whole class of lines
            else: accepted.append([t_, r_, 0])
    elif stored.get('accept'):
        accepted = [[t_, r_, 0] for t_, r_ in stored['accept'] if len(str(t_)) >= 20 and r_]; reused.append('%d accepted line(s)' % len(accepted))
    if reused: print('INFO decisions: reused from %s - %s' % (os.path.basename(dpath), ', '.join(reused)))
    new_d = {k: v for k, v in (('mockup_waived', mock_waived), ('profile_waived', waived),
                               ('accept', [[t_, r_] for t_, r_, _ in accepted] or None)) if v}
    on_disk = {}
    if os.path.isfile(dpath):
        try: on_disk = json.load(open(dpath, encoding='utf8'))
        except ValueError: on_disk = {}
        if not isinstance(on_disk, dict): on_disk = {}
    current = {k: v for k, v in on_disk.items() if k != 'report'}
    keep = {k: v for k, v in current.items() if not (k == 'mockup_waived' and '--mockup' in a)}   # an approved mockup ends a waiver
    keep.update(new_d)
    plugin_root = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
    if keep != current and not os.path.abspath(dpath).startswith(plugin_root + os.sep):
        try:
            if keep: json.dump(dict(keep, report=os.path.basename(rep)), open(dpath, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
            else: os.remove(dpath)
        except OSError: pass
    z = zipfile.ZipFile(rep); blob = ''.join(z.read(n).decode('utf8', 'ignore') for n in z.namelist() if n.endswith('.xml'))
    has_reads = 'PALO.DATA' in blob.upper()
    ft, ftn = os.path.join(work, 'ft'), os.path.join(work, 'ft_new')
    rows_fail = {i: [] for i in range(1, 8)}
    # A1 serving from the model profile is OFF unless JX_SERVE_PROFILE=1 (experimental, never used by the skill's workflow;
    # review 2026-11-23): without it every probe cell is read live and WORK/ft/served.json is never read
    serve = os.environ.get('JX_SERVE_PROFILE') == '1'

    def served_info():   # WORK/ft/served.json of the formula test (A1): what the model profile served, or "off"
        if not serve: return {}
        try: v_ = json.load(open(os.path.join(ft, 'served.json'), encoding='utf8'))
        except (OSError, ValueError): v_ = {}
        return v_ if isinstance(v_, dict) else {}

    def probe_stage(again=None):
        """the formula test's probes (extract); what an earlier run read is kept. Returns 4 (NEXT printed: probes to run),
        1 (extract failed) or None (every probe answered). again = why the probes are asked again after a check."""
        # ---- formula test probes first: without the live values nothing about the data can be said
        shutil.rmtree(ftn, ignore_errors=True)
        off = served_info().get('off')
        if off:   # a check found the live model answering otherwise than the profile: extract reads every cell live (A1)
            os.makedirs(ftn, exist_ok=True)
            json.dump({'off': off}, open(os.path.join(ftn, 'served.json'), 'w', encoding='utf8'), ensure_ascii=False)
        rc, xout = run('wss_formula_test.py', 'extract', rep, prof, ftn)
        newp = json.load(open(os.path.join(ftn, 'probes.json'), encoding='utf8')) if os.path.isfile(os.path.join(ftn, 'probes.json')) else None
        if newp is None:
            print('STOP: the formula test could not run (extract):\n' + xout[-800:]); return 1
        oldp = json.load(open(os.path.join(ft, 'probes.json'), encoding='utf8')) if os.path.isfile(os.path.join(ft, 'probes.json')) else None
        # 3.0.0 review (34): kept outputs are live reads of ONE moment - never kept after a write to Jedox or a switch of
        # tenant / user (--fresh, the skill's workflow says when), and never longer than KEEP_H hours after this script
        # first used them (WORK/ft/kept_since.json; the first use stamps them, so copied outputs start fresh)
        stamp_f = os.path.join(ft, 'kept_since.json')
        has_out = os.path.isdir(os.path.join(ft, 'res')) and any(os.scandir(os.path.join(ft, 'res')))
        try: since = float(json.load(open(stamp_f, encoding='utf8')).get('since')) if has_out else None
        except (OSError, ValueError, TypeError, AttributeError): since = None
        drop = 'the run asked for --fresh (after a write, or another tenant / user)' if '--fresh' in a else \
               ('they are %.1f h old (more than %d h)' % ((time.time() - since) / 3600, KEEP_H)) if since and time.time() - since > KEEP_H * 3600 else None
        if drop and (has_out or os.path.isdir(os.path.join(ft, 'prev'))):
            print('INFO probes: the earlier outputs are not kept - %s; every probe is read live again' % drop)
            for d_ in ('res', 'prev'): shutil.rmtree(os.path.join(ft, d_), ignore_errors=True)
            oldp, since = None, None
        def has_res(p_): return any(os.path.isfile(os.path.join(ft, 'res', '%s.%s' % (p_['id'], x))) for x in ('json', 'txt'))
        def prev_of(p_):
            f_ = os.path.join(ft, 'prev', '%s.json' % p_['id'])
            return json.load(open(f_, encoding='utf8')) if os.path.isfile(f_) else None
        kept_n, cells_known = 0, 0
        if oldp != newp:
            # a changed report: what the earlier run already read is kept - by identical probe, else cell by cell - and the
            # server is asked only for the new rows / columns (a recompile that adds two accounts asks for two accounts)
            sys.path.insert(0, HERE)
            import wss_formula_test as FT   # noqa: E402
            old_vals, old_subs = {}, set()
            if oldp and os.path.isdir(ft):
                try:
                    old_vals, subs0, _ = FT.load_probe_values(ft, oldp)
                    old_subs = {(str(d).lower(), str(e).lower()) for _, d, e in subs0}
                except Exception: old_vals = {}   # unreadable old outputs: ask for everything again
            # never keep an empty cell (None: the server did not return it) - it is asked again, so a REPLACED element
            # is reported again instead of vanishing (review 2026-11-19)
            old_vals = {k: v for k, v in old_vals.items() if v is not None}
            kept = {}
            for op in oldp or []:
                for x in ('json', 'txt'):
                    f0 = os.path.join(ft, 'res', '%s.%s' % (op.get('id'), x))
                    if os.path.isfile(f0): kept.setdefault(json.dumps(op.get('args'), sort_keys=True), (f0, x, op.get('id')))
            for d_ in ('res', 'prev'): os.makedirs(os.path.join(ftn, d_), exist_ok=True)
            for np_ in newp:
                cube = np_['args']['cube']
                asked_ = {(str(b_.get('dimension')).lower(), str(e).lower()) for part in ('pov', 'rows', 'columns')
                          for b_ in np_['args'].get(part) or [] for e in b_.get('elements') or []}
                if asked_ & old_subs: continue   # it asks for an element the server replaced: read it again, report it again
                k_ = kept.get(json.dumps(np_.get('args'), sort_keys=True))   # (an identical read too - never kept silently)
                if k_:   # the same read: its output (and the earlier values it was merged with) carry over
                    shutil.copy(k_[0], os.path.join(ftn, 'res', '%s.%s' % (np_['id'], k_[1])))
                    pv0 = os.path.join(ft, 'prev', '%s.json' % k_[2])
                    if os.path.isfile(pv0): shutil.copy(pv0, os.path.join(ftn, 'prev', '%s.json' % np_['id']))
                    kept_n += 1; continue
                known = [[c, old_vals[FT._ckey(cube, c)]] for c in np_.get('coords') or [] if FT._ckey(cube, c) in old_vals]
                if not known: continue
                miss = [c for c in np_['coords'] if FT._ckey(cube, c) not in old_vals]
                rec = {'values': known}
                if miss:   # narrow the read to the elements of the missing cells (rows and columns, in the asked order)
                    ask = json.loads(json.dumps(np_['args']))
                    for blk in (ask.get('rows') or []) + (ask.get('columns') or []):
                        d_ = str(blk.get('dimension')).lower()
                        need = {str(v).lower() for c in miss for k, v in c.items() if str(k).lower() == d_}
                        if need: blk['elements'] = [e for e in blk.get('elements') or [] if str(e).lower() in need]
                    rec['ask'] = ask
                json.dump(rec, open(os.path.join(ftn, 'prev', '%s.json' % np_['id']), 'w', encoding='utf8'), ensure_ascii=False)
                cells_known += len(known)
            shutil.rmtree(ft, ignore_errors=True); shutil.move(ftn, ft)
        else:
            if os.path.isfile(os.path.join(ftn, 'served.json')):   # what this extract served (the same probes: the same cells)
                shutil.copy(os.path.join(ftn, 'served.json'), os.path.join(ft, 'served.json'))
            shutil.rmtree(ftn, ignore_errors=True)
        if os.path.isdir(ft):   # the moment these outputs were first used (kept for KEEP_H hours from it) - written again
            try: json.dump({'since': since or time.time()}, open(stamp_f, 'w', encoding='utf8'))   # after ft_new replaced ft
            except OSError: pass
        todo = [p_ for p_ in newp if not has_res(p_) and not ((prev_of(p_) or {}).get('values') is not None and not (prev_of(p_) or {}).get('ask'))]
        if todo:
            nxt = [{'id': p_['id'], 'tool': 'reporter_GetCubeDataResponse', 'args': (prev_of(p_) or {}).get('ask') or p_['args']} for p_ in todo]
            nf_ = os.path.join(ft, 'probes_next.json')
            json.dump(nxt, open(nf_, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
            kept_txt = []
            if kept_n: kept_txt.append('%d unchanged probe output(s) kept' % kept_n)
            if cells_known: kept_txt.append('%d cell(s) already read kept' % cells_known)
            si_ = served_info()   # A1: what the model profile already read is not asked again
            if si_.get('served'):
                kept_txt.append('%d cell(s) served from the model profile, %d probe(s) instead of %d'
                                % (len(si_['served']), si_.get('probes', len(newp)), si_.get('probes_without_profile', len(newp))))
            if again: kept_txt.insert(0, again)
            print('NEXT: run the %d probe(s) of %s (%s) in ONE batch (reporter_GetCubeDataResponse, args exactly), save each output as '
                  '%s/res/<id>.json, then run this again%s' % (len(nxt), nf_, ', '.join(x['id'] for x in nxt[:8]), ft,
                                                              (' (%s)' % '; '.join(kept_txt)) if kept_txt else ''))
            for e in lines(xout, 'ERROR'): print('ERROR (static) ' + e)
            return 4
        return None

    co_reuse, co_state, co_now = False, None, None   # 3.0.0 (opt-in): --changed-only (wss_layout_read: the state of the report)
    if '--changed-only' in a:
        sys.path.insert(0, HERE)
        import hashlib, wss_layout_read as LR
        co_path = os.path.join(work, 'check_state.json')
        try: co_state = json.load(open(co_path, encoding='utf8'))
        except (OSError, ValueError): co_state = None
        co_now = {'report': LR.report_state(rep), 'profile': hashlib.sha1(open(prof, 'rb').read()).hexdigest() if pj is not None else None,
                  'args': [x for x in a[1:] if x != '--changed-only'], 'scripts': LR.folder_sha(HERE)}
        co_reuse, co_why = LR.changed_only(co_state, co_now['report'], co_now['profile'], co_now['args'], co_now['scripts'],
                                           os.path.isfile(os.path.join(ft, 'values.json')) and pj is not None, LR.file_sha(os.path.join(ft, 'values.json')))
        print('INFO changed-only: ' + co_why)
    if pj is not None and not co_reuse:
        rc_ = probe_stage()
        if rc_ is not None: return rc_
    # ---- the checks; a script that does not finish fails its row (never a silent PASS)
    plan = opt('--plan')
    if not plan and pj is not None:   # a compiled report has no plan.json: the profile's live elements are the schema
        plan = os.path.join(work, 'schema_from_profile.json')
        json.dump({'database': pj.get('database'), 'schema': pj.get('elements')}, open(plan, 'w', encoding='utf8'), ensure_ascii=False)
    vargs = [rep] + others + flags + (['--schema', plan] if plan else []) + (['--profile', prof] if pj is not None else [])
    vrc, vout = run('wss_validate.py', *vargs)
    vres = next((l for l in vout.splitlines() if l.startswith('RESULT ')), None)
    if not vres or 'Traceback' in vout:
        rows_fail[1].append('the validator did not finish (%s): %s' % ('exit %d' % vrc, vout.strip().splitlines()[-1][:120] if vout.strip() else 'no output'))
    if pj is not None and co_reuse:   # --changed-only: the earlier formula test of this same report (only its look changed)
        fout = co_state['formula']
        fl = next((l for l in fout.splitlines() if l.startswith('FORMULA TEST:')), None)
    elif pj is not None:
        off0 = served_info().get('off')
        frc, fout = run('wss_formula_test.py', 'check', rep, prof, ft)
        off1 = served_info().get('off')
        if off1 and off1 != off0:
            # A1: the live model no longer answers what the profile read - the cells it served are read live (exit 4), never
            # judged on values the server might not return
            rc_ = probe_stage(again='the model profile no longer matches the live model - the cells it served are read live: %s'
                              % str(off1.get('why'))[:300])
            if rc_ is not None: return rc_
            frc, fout = run('wss_formula_test.py', 'check', rep, prof, ft)
        fl = next((l for l in fout.splitlines() if l.startswith('FORMULA TEST:')), None)
        if not fl or 'Traceback' in fout:
            rows_fail[4].append('the formula test did not finish: %s' % (fout.strip().splitlines()[-1][:120] if fout.strip() else 'no output'))
        else:
            nreads = int((re.search(r'- (\d+) cube read', fl) or [0, 0])[1])
            if has_reads and nreads == 0:
                rows_fail[4].append('the formula test evaluated 0 cube reads on a report that has them - the profile does not describe this report\'s cube')
    else:
        fout, fl = '', 'FORMULA TEST: NOT RUN - profile waived (%s)' % waived
    values = os.path.join(ft, 'values.json')
    png = os.path.join(work, 'look.png')
    if os.path.exists(png): os.remove(png)   # never judge a picture left over from an earlier run
    mock = opt('--mockup')
    if mock and not os.path.isfile(mock): rows_fail[2].append('--mockup %s does not exist' % mock); mock = None
    own_layout = None   # A4: the user waived the mockup - the drawing is compared with the compiler's own layout, if any
    if mock_waived and not mock and '--mockup' not in a:
        lj_ = os.path.splitext(rep)[0] + '.layout.json'
        own_layout = lj_ if os.path.isfile(lj_) else None
    elif not mock:
        rows_fail[2].append('no approved mockup given (--mockup layout.json from Build step 3) - the build is not compared with what the user approved')
    rargs = [rep, png] + (['--profile', prof] if pj is not None else []) + (['--values', values] if pj is not None and os.path.isfile(values) else []) + (['--mockup', mock or own_layout] if (mock or own_layout) else [])
    rrc, rout = run('wss_render.py', *rargs)
    wout = ''
    if '<vt_string>widget</vt_string>' in blob:   # every HTML widget: its HTML, feed, tags, data and size (wss_widget_check.py)
        wrc, wout = run('wss_widget_check.py', rep, *(['--values', values] if pj is not None and os.path.isfile(values) else []),
                        *(['--no-db'] if '--no-db' in a else []))
        if not any(l.startswith('WIDGETS: ') for l in wout.splitlines()):
            rows_fail[3].append('the widget check did not finish: %s' % ((wout.strip().splitlines() or ['no output'])[-1][:140]))
    ll = next((l for l in rout.splitlines() if l.startswith('LOOK: ')), None)
    if not ll or 'Traceback' in rout or not ll.startswith(('LOOK: PASS', 'LOOK: FAIL')) or not os.path.isfile(png):
        rows_fail[3].append('the drawing did not finish: %s' % ((ll or (rout.strip().splitlines() or ['no output'])[-1])[:140]))
    elif ll.startswith('LOOK: FAIL') and not lines(rout, 'ERROR'):
        rows_fail[3].append(ll[:140])
    # ---- every ERROR fails; every WARN fails unless it is information (INFO_ONLY) or accepted with the brief's reason
    def acc(w):
        for x in accepted:
            if x[0] in w: x[2] += 1; return x[1]
        return None
    acc_rows, info = [], []
    qpath0 = opt('--brief') or os.path.splitext(rep)[0] + '.questions.json'
    try: scale_ok = set(json.load(open(qpath0, encoding='utf8')).get('scale_accept') or []) if os.path.isfile(qpath0) else set()
    except (ValueError, AttributeError): scale_ok = set()
    def render_row(e):   # the drawing's lines by what they are about
        if 'look: mockup' in e: return 2
        if 'look: bridge' in e or 'look: chart empty' in e: return 4
        if re.search(r': (feed|empty|tags) - ', e): return 4
        if ': iferror - ' in e: return 7
        return 3
    for src, out_ in (('validate', vout), ('formula', fout), ('render', rout), ('render', wout)):
        for e in lines(out_, 'ERROR'):
            sc = re.search(r'look: scale - chart (\S+):', e)
            if sc and sc.group(1) in scale_ok:   # the user decided ("scale": "accept" in report.json)
                acc_rows.append((e, 'the user kept the scale ("scale": "accept")')); continue
            n = render_row(e) if src == 'render' else next((n_ for n_, rx in ROW_RX if rx.search(e)), 4 if src == 'formula' else 1)
            rows_fail[n].append(e)
        for w in lines(out_, 'WARN') + [x for x in lines(out_, 'INFO') if 'IFERROR' in x]:
            if any(s_ == src and rx.search(w) for s_, rx in INFO_ONLY): info.append(w); continue
            r_ = acc(w)
            if r_: acc_rows.append((w, r_)); continue
            n = render_row(w) if src == 'render' else next((n_ for n_, rx in ROW_RX if rx.search(w)), 4 if src == 'formula' else 1)
            rows_fail[n].append('WARN ' + w)
    info += [x for x in lines(vout, 'INFO') if x.startswith('regex:')]   # C23: shown, never a FAIL - the user decides
    for b_ in bad_acc: rows_fail[1].append('--accept line too vague (20 characters of the WARN text and a reason): "%s"' % b_[:80])
    # item 14: every question of the brief shows data (OUT.questions.json, written by wss_compile.py next to the report)
    qpath = opt('--brief') or os.path.splitext(rep)[0] + '.questions.json'
    if pj is not None and os.path.isfile(qpath) and os.path.isfile(values):
        rows_fail[4] += question_checks(rep, json.load(open(qpath, encoding='utf8')), json.load(open(values, encoding='utf8')))
    writes = re.search(r'writes: (\d+) input cell', fout)
    attr_w = re.search(r'attribute cells: (\d+) input cell', fout)   # Round D (D2)
    # B5 / A3: per planning DynaRange, whether the write test covered its root (consolidated) AND a base row in every selection
    wrows = [l for l in lines(fout, 'INFO') if l.startswith('write rows:')]
    wr_open = sum(int(m_.group(1)) for l in wrows for m_ in [re.search(r'- (\d+) input cell\(s\) open on the base row', l)] if m_)
    wr_not = [l for l in wrows if 'base row NOT tested' in l]
    wl = next((l for l in wout.splitlines() if l.startswith('WIDGETS: ')), None)
    ok_ev = {1: vres or '', 2: ('drawn canvas = approved mockup %s within 2 px; validator: no grid / size line' % os.path.basename(mock))
                                if mock else ('mockup waived by the user: %s - drawn canvas = the compiler\'s layout %s within 2 px; validator: no grid / '
                                              'size line' % (mock_waived, os.path.basename(own_layout)) if own_layout else
                                              'mockup waived by the user: %s - grid only (no layout file next to the report); validator: no grid / '
                                              'size line' % mock_waived) if mock_waived else '', 3: (ll or '') + ('; ' + wl if wl else ''), 4: fl or '',
             5: (('write test: %s input cell(s) checked' % writes.group(1)) if writes else
                 ('no cube input cells' if attr_w else 'write test: no input cell on the root rows' if wrows else 'no input cells in the report'))
                + (('; base rows: %s' % ', '.join(re.sub(r'^write rows: DynaRange (\S+) .*the base row "(.*?)" tested in (\d+) of (\d+).*$',
                                                        r'\1 "\2" (\3/\4 selections)', l) for l in wrows if l not in wr_not))
                   if [l for l in wrows if l not in wr_not] and not (attr_w and not writes) else '')
                + (('; attribute cells: %s typed (element attributes)' % attr_w.group(1)) if attr_w else ''),
             6: 'validator: no filter / ComboBox / variable line', 7: 'validator and drawing: no speed / paging / IFERROR line'}
    names = {1: 'Rules', 2: 'Grid and sizes', 3: 'Look', 4: 'Data (report formulas, 3 selections)', 5: 'Rules and input cells', 6: 'Filters', 7: 'Speed'}
    fixes = {1: 'fix each line at its source (the spec, or the wss_edit.py operation)', 2: 'the compiler / wss_edit.py --layout with the approved layout.json',
             3: 'the fix named in the line (column width, card height, shorter text)', 4: 're-bind the read (--kpi / --set-cells) or fix the spec',
             5: 'input the drivers, never a rule-calculated / large empty consolidation / Adjusted cell', 6: 'the filter operation of the build',
             7: 'the fix of cookbook web-report-performance, or --accept with the brief\'s reason'}
    if pj is None:
        ok_ev[4] = fl; ok_ev[5] = 'NOT CHECKED - profile waived'
    shown = []
    def say(t=''): shown.append(t); print(t)
    say('| # | Check | Result | Evidence | Fix |')
    say('|---|---|---|---|---|')
    nf = 0
    for n in range(1, 8):
        f_ = rows_fail[n]
        res = 'FAIL' if f_ else ('WAIVED' if pj is None and n in (4, 5) else 'PASS')
        nf += 1 if f_ else 0
        ev = ('%d line(s), the first: %s' % (len(f_), f_[0][:110]) if len(f_) > 1 else f_[0][:150]) if f_ else ok_ev[n]
        say('| %d | %s | %s | %s | %s |' % (n, names[n], res, ev.replace('|', '/'), fixes[n] if f_ else ''))
    for n in range(1, 8):   # every failing line in full (the table cell is cut)
        for x in rows_fail[n]: say('  row %d: %s' % (n, x))
    for w, r_ in acc_rows: say('ACCEPTED  %s  - %s' % (w, r_))
    for x in accepted:
        if not x[2]: say('UNUSED ACCEPT  "%s" matches no line' % x[0])
    for w in info: say('INFO  %s' % w)
    # ---- fast path: what no script judges
    why = []
    # input cells need the agent only when the scripts could not decide (A3, 2026-11-23): the write test did not run, failed,
    # or could not cover a base row of a planning DynaRange - it tests the root (consolidated) and a base row in all
    # three selections itself (B5)
    has_input = bool(writes and int(writes.group(1)) > 0) or wr_open > 0
    # H1 (review 2026-11-23): a cube rule whose area holds open input cells that none of the three selections reached
    # (another entity, version, year beyond the lock's closed months ...) - the formula test's "write reach:" lines
    reach = [l for l in lines(fout, 'INFO') if l.startswith('write reach:')]
    multi = len(reach) > 1
    unreached = []
    for l in reach:
        m_ = re.match(r'^write reach: (.+?): \d+ rule area\(s\) .*?do not reach \([^)]*\): (.*)$', l)
        n_ = re.match(r'^write reach: (.+?): the model profile holds no cube rules', l)
        if m_: unreached.append(('%s ' % m_.group(1) if multi else '') + m_.group(2))
        elif n_: unreached.append('unknown - the model profile holds no cube rules of %s' % n_.group(1))
        elif 'no rule area beyond the three selections' not in l: unreached.append('unknown - ' + l[len('write reach: '):][:160])
    if has_input and not reach and pj is not None and fl and 'Traceback' not in fout:
        unreached.append('the write test did not report which rule areas it reached')
    if pj is not None and (not fl or 'Traceback' in fout):
        why.append('the formula and write test did not finish - data and input cells not judged by a script')
    elif has_input and rows_fail[5]:
        why.append('input cells (planning: lock and write behaviour)')
    else:
        if wr_not:   # a planning template whose base rows no script saw (its root row may even be all locked)
            why.append('input cells: the write test could not cover a base row (%s)'
                       % '; '.join(re.sub(r'^write rows: (DynaRange \S+) on .*?: base row NOT tested - (.*?); only the root row .*$', r'\1: \2', l)
                                   for l in wr_not)[:300])
        if has_input and unreached:
            why.append('input cells (rule areas the 3 selections do not reach: %s)' % '; '.join(unreached)[:400])
    if '<vt_string>widget</vt_string>' in blob and ('tags - not checked' in wout or not wout):
        why.append('HTML widgets outside the template feed parser (the script cannot judge their feed)')
    acting = []   # a navigation button (a hyperlink, or no action yet) is checked by the drawing; one that writes or runs is not
    for el in re.findall(r'<worksheet_element>.*?</worksheet_element>', blob, re.S):
        if '<vt_string>Button</vt_string>' not in el: continue
        ev = re.search(r'key="events"><vt_value><vt_string>(.*?)</vt_string>', el, re.S)
        try: evj = json.loads(H.unescape(ev.group(1))) if ev else {}
        except ValueError: evj = {'?': 1}
        types = {x.get('type') for e_ in evj.values() if isinstance(e_, dict) for x in e_.get('actions') or [] if isinstance(x, dict)}
        mac = re.search(r'key="macros"><vt_value><vt_string>(.*?)</vt_string>', el, re.S)
        try: macj = json.loads(H.unescape(mac.group(1))) if mac else {}
        except ValueError: macj = {'?': 1}
        if types - {'hl'} or (isinstance(macj, dict) and any(v for v in macj.values())):
            acting.append(1)
    if 'macromdl' in blob or acting: why.append('macros or buttons that act (write, run, set values)')
    if attr_w: why.append('attribute cells (an attribute screen: its writes to the attribute cube are not script-tested)')   # Round D review
    if others: why.append('several reports of one solution')
    if pj is None: why.append('profile waived: the data is not checked by a script')
    # 3.0.0 review: a PASS with rows 4 and 5 waived (no profile) says so - the data was not checked by a script
    say('CHECK-ALL: %s' % ('FAIL (%d)' % nf if nf else 'PASS - data WAIVED (rows 4-5 not checked: profile waived)' if pj is None else 'PASS'))
    say('AGENT: %s' % (('needed - ' + '; '.join(why)) if why else 'not needed (fast path)'))
    say('LOOK: open %s and compare it with the approved mockup' % png)
    logp = os.path.join(work, 'check_all.log')   # the table plus every sub-script's full output: the evidence behind each row
    with open(logp, 'w', encoding='utf8') as lf:
        lf.write('\n'.join(shown) + '\n')
        for t_, o_ in (('wss_validate.py', vout), ('wss_formula_test.py check', fout), ('wss_render.py', rout), ('wss_widget_check.py', wout)):
            if o_: lf.write('\n===== %s =====\n%s\n' % (t_, o_.rstrip()))
    print('LOG: %s (every sub-script line in full)' % logp)
    if co_now is not None and pj is not None and fl and 'Traceback' not in fout:   # --changed-only: the state for the next run
        json.dump(dict(co_now, formula=fout, values=LR.file_sha(os.path.join(ft, 'values.json'))),
                  open(os.path.join(work, 'check_state.json'), 'w', encoding='utf8'), ensure_ascii=False)
    return 1 if nf else 0


def _log_run(a, rc, t0):
    """3.0.0 review (49): one JSON line per run in WORK/build_log.jsonl - seconds, exit, probes asked, the result - the
    evidence for any speed claim. Never changes the result: any problem writing it is ignored."""
    try:
        if len(a) < 3 or a[0] in ('-h', '--help') or not os.path.isdir(a[2]): return
        work = a[2]
        rec = {'time': time.strftime('%Y-%m-%dT%H:%M:%S'), 'step': 'check-all', 'seconds': round(time.time() - t0, 1), 'exit': rc}
        nx = os.path.join(work, 'ft', 'probes_next.json')
        if rc == 4 and os.path.isfile(nx): rec['probes_asked'] = len(json.load(open(nx, encoding='utf8')))
        lg = os.path.join(work, 'check_all.log')
        if rc in (0, 1) and os.path.isfile(lg) and os.path.getmtime(lg) >= t0 - 1:   # this run's table, never an older one
            m = re.search(r'^CHECK-ALL: (.*)$', open(lg, encoding='utf8').read(), re.M)
            if m: rec['result'] = m.group(1)
        with open(os.path.join(work, 'build_log.jsonl'), 'a', encoding='utf8') as f: f.write(json.dumps(rec) + '\n')
    except Exception:
        pass


if __name__ == '__main__':
    _t0 = time.time()
    _rc = main(sys.argv[1:])
    _log_run(sys.argv[1:], _rc, _t0)
    sys.exit(_rc)
