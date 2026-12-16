#!/usr/bin/env python3
"""Model profile: what the live model holds, BEFORE anything is designed (2.0.0, fixes 2 and 6). Read-only.

  python3 -I wss_model_profile.py probes  RAW.json PROBES.json
  python3 -I wss_model_profile.py build   RAW.json PROBES.json RESULTS PROFILE.json

Why: a Strategic_WFP build (2026-11-18) offered KPIs on data that did not exist - "Cost per HC K" has no value
anywhere, "Revenue M" is empty in Budget - and opened the Version filter on Budget. The time dimension was assumed
to be yyyy-MM. The profile reads the facts first; the design may offer and default only what has data.

RAW.json - written by Claude from ONE parallel batch of read-only schema calls. Save each output in the SHORT form
(retyping the raw tool text costs minutes and invites typos; the raw text is accepted too):
  {"database": "Sales_Demo",
   "cubes":    {"Sales": ["Version", "Month", "Legal Entity", "Product", "Customer", "Sales Measure", "Value Type"]},
   "elements": {"Month": [["All Months", "c"], ["2026", "c"], ["2026-01", "n"], ...],   # [name, n | c | s], in the
                "Version": [["Actual", "n"], ["Budget", "n"]], ...},                     # returned order, every dimension
   "roles":    {"Sales": {"measure": "Sales Measure", "version": "Version"}},          # optional (else detected)
   "top":      {"Legal Entity": "Total Group"},                                        # optional (else detected)
   "pin":      {"Value Type": "Adjusted"},                                             # optional fixed elements
   "db_dimensions": ["Version", "Month", ...],     # schema_DatabaseListDimensions, in its order (KPI ViewXML ids)
   "dimension_ids": <a saved view's ViewXML>,       # optional, BEST (3.0.0, A7): the live dimension ids - reporter_
               # GetCubeDataResponse on cube "#_VIEW_GLOBAL" (rows #_VIEW_ = the view GUIDs of schema_DimensionListElements
               # "#_VIEW_", columns #_CUBE_ = the cube); the output as returned, or {"Version": 49, ...}. Without it a KPI
               # id is the position in db_dimensions - right on young databases, WRONG where dimensions were deleted
   "rules":    {"Sales": "<modeller_CubeRules output>"},                               # optional: planning write test
   "hierarchy": {"PnL Account": {"EBIT": {"children": [["Gross Profit", 1], ["Admin and General", -1]]}, ...}}}
               # optional, schema_DimensionListElements2: every consolidation with each child and its WEIGHT (bridge
               # signs, DynaRange rows); a child saved without a weight leaves the bridge refused, never guessed
probes -> PROBES.json: a list of {"id", "tool": "reporter_GetCubeDataResponse", "args"} ("optional": true for the Name
  attribute reads and the Actual months - a dimension without a Name keeps its codes; save its error text or skip it):
  per cube every measure x every version x every year, the other dimensions at their top. Run every probe in ONE
  batch and save each output as RESULTS/<id>.json in the short form {"rows": [["Revenue"], ["Units"]], "columns":
  [["Actual"], ["Budget"]], "pov": {"Month": "All Months", ...}, "values": [[171296903.5, 157000000], ...]} - element
  names and their ORDER exactly as returned (the server reorders and drops empty rows), then run build.
build -> PROFILE.json and a summary: per cube the time naming (wss_time), the measures with data and in which
  versions, the EMPTY measures and versions, the recommended defaults (version and year with data), the magnitude of
  each measure (for number formats and scale checks), and every element the server REPLACED (it does that silently
  for a name that does not exist). Exit 3 when a role, a top element or the time naming must be asked.
  It also records which attributes EXIST ("attr_exists": {dim: {"Name": true | false}}, from the same attribute
  probes): a model without a Name attribute (Finance, 2026-11-20: #_Account_ holds "GL Accounts", #_Version_ nothing)
  prints a NO ATTR line, and the compiler then shows the element itself instead of a Name lookup that Jedox answers
  with #VALUE!. An attribute probe with no saved output stays unknown - the compiler then shows the element, too.

Balances (smart grid part B, 2026-12-06, wss_bs.detect): when RAW "rules" hold elements a rule calculates on base
  periods only (CONTINUE() on a consolidated time element) the cube gets "balance" / "base_only" and a BALANCE /
  BASE-ONLY line - only then; a profile without such rules is unchanged.
PROFILE.json feeds: the design brief (offer only "offer" measures), wss_validate.py --profile (data-aware defaults),
wss_formula_test.py (coordinates and element lists) and wss_preview.py --values.
"""
import json, os, re, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wss_mcp as M  # noqa: E402
import wss_time as T  # noqa: E402

VERSION_RX = re.compile(r'(?i)^(versions?|scenarios?|szenarios?|plan_?versions?|version_?type|datatype|data_?type)$')
MEASURE_RX = re.compile(r'(?i)measure|account|kpi|kennzahl|konto|line_?item|indicator|metric|p&?l|^accounts?$|^value$|kpis?')
VTYPE_RX = re.compile(r'(?i)value_?type|_measure$|^measure_?type$')
TOP_RX = re.compile(r'(?i)^(all|total|alle|gesamt|tous|todos|tutti|totaal|summe)\b|\b(total|gesamt|alle)$|^(group|konzern|firm)$')
LIMIT_ROWS = 1000
NO_VERSION = '-'   # the data key of a cube without a version dimension (3.0.0, A6)


def _int(y):
    try: return int(str(y)[:4])
    except (TypeError, ValueError): return None


def _read_raw(path):
    raw = json.load(open(path, encoding='utf8'))
    cubes = {c: M.names(v) for c, v in (raw.get('cubes') or {}).items()}
    els = {d: M.elements(v) for d, v in (raw.get('elements') or {}).items()}
    return raw, cubes, els


def _top(dim, items, raw):
    """(top element, guessed?) of a dimension from its names and types."""
    if dim in (raw.get('top') or {}): return raw['top'][dim], False
    cons = [n for n, t in items if t == 'consolidated' and not re.search(r'(?i)\d[_ ]R12$', n)]   # 3.0.0 (A16): never a rolling-12 element
    named = [n for n in cons if TOP_RX.search(n)] or [n for n, _ in items if TOP_RX.search(n)]
    if len(named) == 1: return named[0], False
    if named: return sorted(named, key=len)[0], True
    if cons: return cons[-1], True
    return (items[0][0] if items else None), bool(items)


def _roles(cube, dims, els, raw):
    r = dict((raw.get('roles') or {}).get(cube) or {})
    for d in dims:
        p = T.detect(els.get(d) or [], d)
        if 'time' not in r and p and (p.get('month') or p.get('year') or p.get('quarter')): r['time'] = d
    if 'version' not in r:
        r['version'] = next((d for d in dims if VERSION_RX.match(d)), None) or \
            next((d for d in dims if {'actual', 'ist'} & {n.lower() for n, _ in els.get(d) or []}), None)
    if 'measure' not in r:
        cand = [d for d in dims if d not in r.values() and MEASURE_RX.search(d) and not VTYPE_RX.search(d)
                and not {'input', 'adjusted'} <= {n.lower() for n, _ in els.get(d) or []}]
        r['measure'] = cand[0] if len(cand) == 1 else None
    return r


VERSION_EL = {'actual', 'actuals', 'ist', 'budget', 'plan', 'forecast', 'fc', 'prognose', 'target', 'scenario'}


def absent_roles(dims, els, r):
    """the roles a cube does not have AT ALL (3.0.0, A6 - Pricing = Version x Products x Pricing Measures has no time,
    Service no version): no time when no dimension reads as time (not even an unknown naming), no version when no
    dimension is named like one or holds Actual / Budget / Plan / Forecast ... An undetected role that may exist is
    still asked (STOP)."""
    out = []
    if not r.get('time') and not any(T.detect(els.get(d) or [], d) for d in dims if d != r.get('measure')): out.append('time')
    if not r.get('version') and not any(VERSION_RX.match(d) or VERSION_EL & {str(n).lower() for n, _ in els.get(d) or []}
                                        for d in dims if d != r.get('measure')):
        out.append('version')
    return out


def probes(raw_path, out_path):
    raw, cubes, els = _read_raw(raw_path)
    out, stop = [], []
    for cube, dims in cubes.items():
        missing = [d for d in dims if d not in els]
        if missing: stop.append('%s: no element list for %s - add schema_DimensionListElements to RAW "elements"' % (cube, ', '.join(missing))); continue
        r = _roles(cube, dims, els, raw)
        absent = absent_roles(dims, els, r)   # 3.0.0 (A6): a cube that HAS no time / version dimension is profiled without it
        for k in ('time', 'version', 'measure'):
            if not r.get(k) and k not in absent: stop.append('%s: which dimension is the %s? (dims: %s) - set RAW "roles"' % (cube, k, ', '.join(dims)))
        if any(not r.get(k) and k not in absent for k in ('time', 'version', 'measure')): continue
        for k in absent:
            r[k] = None
            print('NOTE %s: no %s dimension (%s) - profiled without it (if one of them is the %s, set RAW "roles")' % (cube, k, ' x '.join(dims), k))
        td_, vd_, md_ = r['time'], r['version'], r['measure']
        pat = T.detect(els[td_], td_) if td_ else None
        if pat and pat.get('unknown'):
            stop.append('%s: time naming of %s UNKNOWN - %s; ask the user' % (cube, td_, pat.get('reason'))); continue
        years = ([n for n, _ in els[td_] if T.parse(pat, n, 'year')] if pat else []) if td_ else []
        if td_ and not years: years = [_top(td_, els[td_], raw)[0]]
        pov = []
        for d in dims:
            if d in (td_, vd_, md_): continue
            pin = (raw.get('pin') or {}).get(d)
            if not pin:
                names_l = [n for n, _ in els[d]]
                pin = 'Adjusted' if 'Adjusted' in names_l else None
            top, guess = (pin, False) if pin else _top(d, els[d], raw)
            if guess: print('NOTE %s: top of %s guessed as "%s" - check, or set RAW "top"' % (cube, d, top))
            pov.append({'dimension': d, 'elements': [top]})
        meas = [n for n, _ in els[md_]]
        vers = [n for n, _ in els[vd_]] if vd_ else []
        ttop = _top(td_, els[td_], raw)[0] if td_ else None
        has_ttop = ttop and dict(els[td_]).get(ttop) == 'consolidated' and not T.parse(pat, ttop) if pat else False
        flt = [{'operator': '<>', 'value': 0}]   # the server drops measures with no value: small outputs, empty = absent
        cid = re.sub(r'\W+', '_', cube)
        step = LIMIT_ROWS
        for i in range(0, len(meas), step):
            k = '' if len(meas) <= step else '_%d' % (i // step + 1)
            rows = [{'dimension': md_, 'elements': meas[i:i + step], 'cell_filter': flt}]
            if not td_ or not vd_:   # A6: one read - measure x version (no time), measure x year (no version) or measures only
                if vd_: kind_, cols_, pov_ = 'mv', [{'dimension': vd_, 'elements': vers}], pov
                elif td_: kind_, cols_, pov_ = 'my', [{'dimension': td_, 'elements': years}], pov
                elif pov: kind_, cols_, pov_ = 'm', [pov[0]], pov[1:]
                else:
                    stop.append('%s: only the measure dimension - nothing to read it by' % cube); break
                out.append({'id': '%s_%s%s' % (cid, kind_, k), 'cube': cube, 'kind': kind_, 'roles': r, 'tool': 'reporter_GetCubeDataResponse',
                            'args': {'database': raw['database'], 'cube': cube, 'pov': pov_, 'rows': rows, 'columns': cols_}})
                continue
            # A: measure x version over all time (one read answers "has this measure data in this version at all")
            if has_ttop:
                out.append({'id': '%s_mv%s' % (cid, k), 'cube': cube, 'kind': 'mv', 'roles': r, 'tool': 'reporter_GetCubeDataResponse',
                            'args': {'database': raw['database'], 'cube': cube, 'pov': pov + [{'dimension': td_, 'elements': [ttop]}],
                                     'rows': rows, 'columns': [{'dimension': vd_, 'elements': vers}]}})
            # B: measure x year for the default candidates (actual / budget / forecast by name, else the first two)
            cand = [v for v in vers if re.match(r'(?i)^(actuals?|ist|budget|plan|forecast|fc|prognose)$', v)][:3] or vers[:2]
            if not has_ttop: cand = vers
            out.append({'id': '%s_my%s' % (cid, k), 'cube': cube, 'kind': 'my', 'roles': r, 'tool': 'reporter_GetCubeDataResponse',
                        'args': {'database': raw['database'], 'cube': cube, 'pov': pov,
                                 'rows': rows, 'columns': [{'dimension': vd_, 'elements': cand},
                                                           {'dimension': td_, 'elements': years}]}})
        # C: which months of the latest years hold Actual (a half year of Actual against a full-year plan misleads)
        act = next((v for v in vers if re.match(r'(?i)^(actuals?|ist)$', v)), None)
        if act and pat and pat.get('month'):
            mons = [n for n, _ in els[r['time']] if (T.parse(pat, n, 'month') or (None,))[0] == 'month']
            # the latest 3 years up to TODAY (Actual is never in the future; a Month list often runs to 2030 - review 2026-11-19:
            # the last 3 years of the list were 2028-2030, all empty, so a part-year Actual 2026 was never seen)
            yrs_all = sorted({(T.parse(pat, n, 'month') or (None, None))[1] for n in mons} - {None})
            this_y = _int(os.environ.get('JX_TODAY_YEAR')) or __import__('datetime').date.today().year
            yrs_m = ([y for y in yrs_all if _int(y) is not None and _int(y) <= this_y] or yrs_all)[-3:]
            if yrs_m: mons = [n for n in mons if (T.parse(pat, n, 'month') or (None, None))[1] in yrs_m]   # months with no year: all
            mrow = next((n for n, t in els[r['measure']] if t == 'consolidated' and not n.startswith('~')), meas[0] if meas else None)
            if mons and mrow:
                out.append({'id': '%s_am' % cid, 'cube': cube, 'kind': 'am', 'roles': r, 'tool': 'reporter_GetCubeDataResponse', 'optional': True,
                            'args': {'database': raw['database'], 'cube': cube,
                                     'pov': pov + [{'dimension': r['version'], 'elements': [act]}],
                                     'rows': [{'dimension': r['measure'], 'elements': [mrow]}],
                                     'columns': [{'dimension': r['time'], 'elements': mons}]}})
        elif act and pat and T.is_week(pat) and len(pat.get('levels') or []) > 1:
            # worker D (2026-12-07, week models only): which periods hold Actual - the fallback for the current period when
            # the model has no "Actualised" attribute (the latest period with Actual data, up to today)
            band_ = pat['levels'][-2]
            this_y = _int(os.environ.get('JX_TODAY_YEAR')) or __import__('datetime').date.today().year
            pers = [n for n, _ in els[r['time']] if (T.week_level(pat, n) or (None,))[0] == band_
                    and (_int((T.week_level(pat, n) or (None, None))[1]) or 0) <= this_y]
            yrs_p = sorted({T.week_level(pat, n)[1] for n in pers})[-3:]
            pers = [n for n in pers if T.week_level(pat, n)[1] in yrs_p][:300]
            mrow = next((n for n, t in els[r['measure']] if t == 'consolidated' and not n.startswith('~')), meas[0] if meas else None)
            if pers and mrow:
                out.append({'id': '%s_ap' % cid, 'cube': cube, 'kind': 'ap', 'roles': r, 'tool': 'reporter_GetCubeDataResponse', 'optional': True,
                            'args': {'database': raw['database'], 'cube': cube,
                                     'pov': pov + [{'dimension': r['version'], 'elements': [act]}],
                                     'rows': [{'dimension': r['measure'], 'elements': [mrow]}],
                                     'columns': [{'dimension': r['time'], 'elements': pers}]}})
    # element Name attributes of the dimensions a report lists (captions show names, not codes - entity 11 = ACME Germany GmbH)
    seen = set()
    for cube, dims in cubes.items():
        if any(x.startswith('STOP') for x in []): continue
        r = _roles(cube, dims, els, raw) if all(d in els for d in dims) else {}
        for d in dims:
            if d in seen or d not in els: continue
            if d == r.get('time'):
                # months keep their keys offline (Jedox shows their Names), but whether the Name attribute EXISTS is read:
                # a model without it shows #VALUE! for every caption that asks for it (Finance, 2026-11-20)
                seen.add(d)
                few = [n for n, t in els[d] if t != 'string' and not n.startswith('~')][:3]
                pt_ = T.detect(els[d], d)
                if T.is_week(pt_):   # smart grid (2026-12-06, week models only): the Names of every period element (no
                    # cumulative _STD / _STG ones) - the time-axis grid sizes its header columns from them
                    core_ = [n for n, t in els[d] if t != 'string' and any(T.parse(pt_, n, lv) for lv in pt_['levels'])][:300]
                    out.append({'id': '%s_names' % re.sub(r'\W+', '_', d), 'cube': '#_' + d, 'kind': 'attr', 'dim': d, 'tool': 'reporter_GetCubeDataResponse',
                                'optional': True, 'args': {'database': raw['database'], 'cube': '#_' + d, 'pov': [{'dimension': '#_LANGUAGE', 'elements': ['~']}],
                                                           'rows': [{'dimension': d, 'elements': core_}], 'columns': [{'dimension': '#_%s_' % d, 'elements': ['Name']}]}})
                    # worker D (2026-12-07, week models only): the CURRENT period - the band elements (the level above the
                    # weeks: periods) read at the attribute "Actualised" (a consolidated period holds the count of its
                    # actualised weeks, Retail_MFP #_Week); the report's time filter opens on the last one (current_period)
                    band_ = (pt_.get('levels') or [None, None])[-2] if len(pt_.get('levels') or []) > 1 else None
                    per_ = [n for n, t in els[d] if t != 'string' and band_ and (T.week_level(pt_, n) or (None,))[0] == band_][:300]
                    if per_:
                        out.append({'id': '%s_actualised' % re.sub(r'\W+', '_', d), 'cube': '#_' + d, 'kind': 'attr', 'dim': d, 'attr': ACTUALISED,
                                    'tool': 'reporter_GetCubeDataResponse', 'optional': True,
                                    'args': {'database': raw['database'], 'cube': '#_' + d, 'pov': [{'dimension': '#_LANGUAGE', 'elements': ['~']}],
                                             'rows': [{'dimension': d, 'elements': per_}], 'columns': [{'dimension': '#_%s_' % d, 'elements': [ACTUALISED]}]}})
                    continue
                if few:
                    out.append({'id': '%s_names' % re.sub(r'\W+', '_', d), 'cube': '#_' + d, 'kind': 'attr', 'dim': d, 'exists_only': True,
                                'tool': 'reporter_GetCubeDataResponse', 'optional': True,
                                'args': {'database': raw['database'], 'cube': '#_' + d, 'pov': [{'dimension': '#_LANGUAGE', 'elements': ['~']}],
                                         'rows': [{'dimension': d, 'elements': few}], 'columns': [{'dimension': '#_%s_' % d, 'elements': ['Name']}]}})
                continue
            if {'input', 'adjusted'} <= {n.lower() for n, _ in els[d]}: continue
            seen.add(d)
            # every element's Name (measures and versions show Names too - the drawing labels them as Jedox does);
            # a dimension of more than 300 elements is paged in reports and keeps its codes offline
            names_l = [n for n, t in els[d] if t != 'string' and not n.startswith('~')]
            if not names_l: continue
            big = len(names_l) > 300   # paged in reports: its Names stay unread offline, only whether the attribute exists
            out.append(dict({'id': '%s_names' % re.sub(r'\W+', '_', d), 'cube': '#_' + d, 'kind': 'attr', 'dim': d, 'tool': 'reporter_GetCubeDataResponse',
                             'args': {'database': raw['database'], 'cube': '#_' + d, 'pov': [{'dimension': '#_LANGUAGE', 'elements': ['~']}],
                                      'rows': [{'dimension': d, 'elements': names_l[:3] if big else names_l}],
                                      'columns': [{'dimension': '#_%s_' % d, 'elements': ['Name']}]},
                             'optional': True}, **({'exists_only': True} if big else {})))
        vd = r.get('version') if r else None
        if vd and vd in els and ('ver', vd) not in seen:   # the closed months of each version (planning locks)
            seen.add(('ver', vd))
            out.append({'id': '%s_actual_months' % re.sub(r'\W+', '_', vd), 'cube': '#_' + vd, 'kind': 'attr', 'dim': vd, 'attr': 'Actual Months',
                        'tool': 'reporter_GetCubeDataResponse', 'optional': True,
                        'args': {'database': raw['database'], 'cube': '#_' + vd, 'pov': [{'dimension': '#_LANGUAGE', 'elements': ['~']}],
                                 'rows': [{'dimension': vd, 'elements': [n for n, _ in els[vd]][:40]}],
                                 'columns': [{'dimension': '#_%s_' % vd, 'elements': ['Actual Months']}]}})
    # Round D (D2, opt-in): raw.json "attributes": {dim: [attribute, ...]} - the attributes an attribute screen edits; each
    # one read like Name (whether it EXISTS and its values), so the compiler never binds an attribute the model lacks
    for d, ats in sorted(((raw.get('attributes') or {}) if isinstance(raw.get('attributes'), dict) else {}).items()):
        if d not in els or not isinstance(ats, list): stop.append('RAW "attributes": %s is no listed dimension (or its attributes no list)' % d); continue
        names_l = [n for n, t in els[d] if t != 'string' and not n.startswith('~')]
        for at in ats:
            if not isinstance(at, str) or not at.strip() or at == 'Name': continue   # Name is read anyway
            pid_ = '%s_attr_%s' % (re.sub(r'\W+', '_', d), re.sub(r'\W+', '_', at))
            if any(x.get('id') == pid_ for x in out):   # "Long Name" / "Long-Name": one id for two reads - never one answer for both
                stop.append('RAW "attributes": %s lists attributes whose read ids collide (%s) - list one of them' % (d, pid_)); continue
            out.append({'id': pid_, 'cube': '#_' + d, 'kind': 'attr', 'dim': d,
                        'attr': at, 'tool': 'reporter_GetCubeDataResponse', 'optional': True,
                        'args': {'database': raw['database'], 'cube': '#_' + d, 'pov': [{'dimension': '#_LANGUAGE', 'elements': ['~']}],
                                 'rows': [{'dimension': d, 'elements': names_l[:300]}], 'columns': [{'dimension': '#_%s_' % d, 'elements': [at]}]}})
    json.dump(out, open(out_path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    for s in stop: print('STOP ' + s)
    print('probes: %d read(s) for %d cube(s) -> %s%s' % (len(out), len(cubes), out_path,
          '' if not out else '  (run all in ONE batch with reporter_GetCubeDataResponse; save each output as <id>.json)'))
    return 3 if stop else 0


def _num(v):
    try: return float(v)
    except (TypeError, ValueError): return None


def attr_exists(out, attr):
    """(True | False | None, what the server answered instead) for an attribute read (#_<dim> cube, the attribute on
    the columns). True: the attribute comes back as a column. False: no column, or another attribute in its place (the
    server REPLACES an element it does not know). None: no readable answer - unknown, never guessed."""
    v = M._load(out)
    if isinstance(v, str):
        mm = re.search(r'\{.*\}', v, re.S)
        try: v = json.loads(mm.group(0)) if mm else None
        except ValueError: v = None
    if not isinstance(v, dict) or 'columns' not in v: return None, None
    cols = v['columns']
    if isinstance(cols, dict):      # the server's own JSON: {"dimensions": [..], "elements": [[{name}], ..]}
        got = [e[0].get('name') for e in cols.get('elements') or [] if isinstance(e, list) and e and isinstance(e[0], dict)]
    elif isinstance(cols, list):    # the short form: [["Name"]] (or [] when the server sent no column)
        got = [c[0] if isinstance(c, list) and c else c for c in cols]
    else:
        return None, None
    got = [str(g) for g in got if g is not None and str(g) != '']
    if any(g.lower() == str(attr).lower() for g in got): return True, None
    return False, (got[0] if got else None)


def build(raw_path, probes_path, results, out_path):
    raw, cubes, els = _read_raw(raw_path)
    pr = json.load(open(probes_path, encoding='utf8'))
    res = M.load_results(results)
    prof = {'database': raw.get('database'), 'db_dimensions': M.names(raw['db_dimensions']) if raw.get('db_dimensions') else None, 'cubes': {}, 'elements': {d: [n for n, _ in v] for d, v in els.items()},
            'types': {d: {n: t for n, t in v if t} for d, v in els.items()}, 'time': {}, 'top': {}, 'substituted': []}
    for d, v in els.items():
        p = T.detect(v, d)
        if p and (p.get('month') or p.get('quarter') or p.get('unknown')): prof['time'][d] = p
        prof['top'][d] = _top(d, v, raw)[0]
    stop = []
    prof['names'] = {}
    ids, clash = view_dim_ids(raw.get('dimension_ids'))
    if ids: prof['dimension_ids'] = ids
    for d in clash: stop.append('RAW "dimension_ids": the saved views name %s with different ids - read them again' % d)
    for dim, out in (raw.get('hierarchy') or {}).items():   # optional: schema_DimensionListElements2 (parents / children) per dimension
        prof.setdefault('hierarchy', {})[dim] = M.hierarchy(out)
    rules_raw = raw.get('rules') or {}
    if not isinstance(rules_raw, dict):   # one modeller_CubeRules output saved without its cube name
        if len(cubes) == 1: rules_raw = {next(iter(cubes)): rules_raw}
        else:
            stop.append('RAW "rules" is a list - save each cube\'s modeller_CubeRules output under its cube name: {"<cube>": <output>}')
            rules_raw = {}
    for cube, out in rules_raw.items():   # optional: modeller_CubeRules per cube (what a template must not write)
        ri_ = {}
        prof.setdefault('rules', {})[cube] = parse_rules(out, cubes.get(cube), prof['elements'], ri_)
        if ri_.get('status_unknown'):   # fail safe: no rule of the cube reads active - all are taken as active
            print('NOTE rules of %s: no rule reads "active" (0 / false or missing on every one) - all %d are taken as active for '
                  'the locks and the write checks (fail safe); prove one by reading a cell of its area, and say which rule is '
                  'really off' % (cube, ri_['status_unknown']))
        if out and rules_list(out) is None:   # saved, but not readable: say so (an empty result would look like "no rules")
            print('NOTE rules of %s: the saved modeller_CubeRules output could not be read - save it as returned' % cube)
    for i, p in enumerate(pr):
        out = res.get(p['id']) if isinstance(res, dict) else (res[i] if i < len(res) else None)
        if p.get('kind') == 'attr':   # optional: a dimension without a Name attribute (or no #_LANGUAGE) just keeps its codes
            if out is None: continue
            at = p.get('attr', 'Name')
            # does the attribute EXIST? The server drops an attribute it does not know (no column) or silently answers with
            # another one ("Name" -> "GL Accounts", Finance 2026-11-20); a formula asking for it shows #VALUE! in Jedox
            ex, got = attr_exists(out, at)
            if ex is not None:
                prof.setdefault('attr_exists', {}).setdefault(p['dim'], {})[at] = ex
                if not ex: prof.setdefault('attr_missing', []).append({'dim': p['dim'], 'attr': at, 'answered': got})
            if ex is False or p.get('exists_only'): continue
            why_ = M.shape_problem(out, p['args'])
            if why_:   # review 2026-12-02: a damaged saved output puts names on other elements - never used
                stop.append('the saved output of probe %s is damaged (%s) - cut or mistyped when it was saved; run it again and save '
                            'its output unchanged' % (p['id'], why_)); continue
            try:
                cells, _, _ = M.cube_response(out, p['args'])
            except Exception:
                continue
            nm = {}
            for e in p['args']['rows'][0]['elements']:
                v = M.lookup(cells, {p['dim']: e, '#_%s_' % p['dim']: at, '#_LANGUAGE': '~'})
                if isinstance(v, (str, int, float)) and str(v).strip(): nm[e] = v
            if nm:
                prof.setdefault('attr_values', {}).setdefault(p['dim'], {})[at] = nm
                if at == 'Name': prof['names'][p['dim']] = nm
            continue
        if out is None:
            if not p.get('optional'): stop.append('no result saved for probe %s' % p['id'])
            continue
        why_ = M.shape_problem(out, p['args'])
        if why_:   # review 2026-12-02: a damaged saved output puts values on other rows - never used
            stop.append('the saved output of probe %s is damaged (%s) - cut or mistyped when it was saved; run it again and save '
                        'its output unchanged' % (p['id'], why_)); continue
        cells, subs, _ = M.cube_response(out, p['args'])
        a = p['args']; cube = p['cube']
        md, vd, td = p['roles']['measure'], p['roles']['version'], p['roles']['time']
        povc = {x['dimension']: x['elements'][0] for x in a.get('pov') or []}
        c = prof['cubes'].setdefault(cube, {'dims': cubes.get(cube), 'roles': {'measure': md, 'version': vd, 'time': td},
                                            'pov': {k_: v_ for k_, v_ in povc.items() if k_ != td}, 'years': [], 'data': {}, 'by_year': {}})
        # rows dropped by the cell filter are empty, not replaced: check substitution on pov / columns only
        subs = [s_ for s_ in subs if s_[0] != md]
        for s_ in subs: prof['substituted'].append({'cube': cube, 'dimension': s_[0], 'element': s_[1]})
        if p['kind'] == 'ap':   # worker D (week models only): the periods that hold Actual
            for pe in a['columns'][0]['elements']:
                val = _num(M.lookup(cells, dict(povc, **{md: a['rows'][0]['elements'][0], td: pe})))
                if val: c.setdefault('actual_periods', []).append(pe)
            continue
        if p['kind'] == 'am':
            pat_ = prof['time'].get(td) or {}
            act = a['pov'][-1]['elements'][0]
            for mo in a['columns'][0]['elements']:
                val = _num(M.lookup(cells, dict(povc, **{md: a['rows'][0]['elements'][0], td: mo})))
                pm = T.parse(pat_, mo, 'month')
                if val and pm and pm[0] == 'month': c.setdefault('actual_months', {}).setdefault(str(pm[1]), []).append(pm[2])
            c.setdefault('actual_version', act)
            continue
        if p['kind'] == 'mv':
            for m in a['rows'][0]['elements']:
                for v in a['columns'][0]['elements']:
                    val = _num(M.lookup(cells, dict(povc, **{md: m, vd: v})))
                    if val: c['data'].setdefault(m, {})[v] = val
        elif p['kind'] == 'm' or not vd:   # A6: a cube without a version dimension - its data under NO_VERSION
            cd_ = a['columns'][0]['dimension']
            for m in a['rows'][0]['elements']:
                for y in a['columns'][0]['elements']:
                    val = _num(M.lookup(cells, dict(povc, **{md: m, cd_: y})))
                    if not val: continue
                    c['data'].setdefault(m, {})[NO_VERSION] = c['data'].get(m, {}).get(NO_VERSION, 0) + val
                    if p['kind'] == 'my':
                        c['years'] = a['columns'][0]['elements']
                        c['by_year'].setdefault(m, {}).setdefault(NO_VERSION, {})[y] = val
        else:
            c['years'] = a['columns'][-1]['elements']
            for m in a['rows'][0]['elements']:
                for v in a['columns'][0]['elements']:
                    for y in a['columns'][-1]['elements']:
                        val = _num(M.lookup(cells, dict(povc, **{md: m, vd: v, td: y})))
                        if val:
                            c['by_year'].setdefault(m, {}).setdefault(v, {})[y] = val
                            if not any(pp.get('kind') == 'mv' and pp['cube'] == cube for pp in pr):
                                c['data'].setdefault(m, {})[v] = c['data'].get(m, {}).get(v, 0) + val
    if rules_raw:   # smart grid part B (2026-12-06): balance elements from the rules - recorded only when a cube has them
        import wss_bs as BL
        for cube, out in rules_raw.items():
            c_ = prof['cubes'].get(cube)
            if not c_ or not out: continue
            bal_, bo_ = BL.detect(out, cube, cubes.get(cube) or [], prof['elements'], (c_.get('roles') or {}).get('time'))
            if bal_: c_['balance'] = bal_
            if bo_: c_['base_only'] = bo_
    cur_lines = current_period(prof)   # worker D (week models only): the current period - recorded only when found
    lines = []
    for cube, c in prof['cubes'].items():
        meas = prof['elements'].get(c['roles']['measure']) or []
        vers = (prof['elements'].get(c['roles']['version']) or []) if c['roles']['version'] else [NO_VERSION]
        # 3.0.0 (A5): a STRING element of the measure dimension holds text (comments), never a number - its own kind,
        # not "EMPTY" (the numeric probe cannot see text)
        mt = prof['types'].get(c['roles']['measure']) or {}
        txt = [m for m in meas if mt.get(m) == 'string']
        if txt: c['text_measures'] = txt   # only when there are any: a profile of a numeric-only cube stays as before
        c['offer'] = [m for m in meas if m in c['data'] and m not in txt]
        c['empty_measures'] = [m for m in meas if m not in c['data'] and m not in txt]
        c['versions_with_data'] = {m: sorted(c['data'][m], key=vers.index) for m in c['offer']}
        c['empty_versions'] = [v for v in vers if not any(v in c['data'][m] for m in c['offer'])]
        c['magnitude'] = {}
        for m in c['offer']:
            xs = [abs(x) for v in (c['by_year'].get(m) or {}).values() for x in v.values() if x] or \
                 [abs(x) for x in c['data'][m].values() if x]
            c['magnitude'][m] = statistics.median(xs) if xs else 0
        # defaults - the same house rule as the compiler and the validator: Budget first when it holds the data, compared
        # with Actual (which is read from the year before); the year is the latest one Actual has data for (the current
        # year), else the latest of the default version
        score = {v: sum(1 for m in c['offer'] if v in c['data'][m]) for v in vers}
        act = next((v for v in vers if v.lower() in ('actual', 'actuals', 'ist') and score.get(v)), None)
        bud = next((v for v in vers if v.lower() in ('budget', 'plan') and score.get(v)), None)
        dv = bud or act or (max(score, key=score.get) if score and max(score.values()) else None)
        yv = act or dv
        yrs = [y for y in c['years'] if any(y in (c['by_year'].get(m) or {}).get(yv, {}) for m in c['offer'])] if yv else []
        yrs = sorted(yrs, key=lambda y: (T.parse(prof['time'].get(c['roles']['time']) or {}, y) or (0, 0))[1] or 0)
        c['years_with_data'] = {v: sorted({y for m in c['offer'] for y in (c['by_year'].get(m) or {}).get(v, {})}) for v in vers
                                if any(v in (c['by_year'].get(m) or {}) for m in c['offer'])}
        # 3.0.0 (A3): a display report opens on a year the default version holds data for (wss_compile.resolve, year_for);
        # the profile's year stays Actual's latest - a planning template plans the empty year of its version there
        dy = year_for(c, prof['time'].get(c['roles']['time']), dv, yrs[-1] if yrs else None)
        moved = dy != (yrs[-1] if yrs else None)
        c['defaults'] = {'version': dv, 'year': yrs[-1] if yrs else None,
                         'comparison': act if (act and act != dv) else next((v for v in vers if v != dv and score.get(v)), None)}
        if not c['roles']['version']:   # A6: no version dimension - nothing to open on or compare with
            c['defaults'].update(version=None, comparison=None); c['empty_versions'] = []
        # scale groups: measures that differ by more than x1000 do not share one chart axis (fix 15, INFO only)
        mags = sorted((x, m) for m, x in c['magnitude'].items() if x)
        c['scale_note'] = None
        if mags and mags[-1][0] / max(mags[0][0], 1e-9) > 1000:
            c['scale_note'] = '%s ~%s vs %s ~%s' % (mags[0][1], _fmt(mags[0][0]), mags[-1][1], _fmt(mags[-1][0]))
        lines.append('CUBE %s  (%s; pov %s)' % (cube, ' x '.join(c['dims'] or []), ', '.join('%s=%s' % kv for kv in c['pov'].items()) or '-'))
        for m in c['offer']:
            lines.append('  OFFER %-28s versions %s · ~%s' % (m, ', '.join(c['versions_with_data'][m]), _fmt(c['magnitude'][m])))
        if c['empty_measures']: lines.append('  EMPTY measures (never offer, never default): ' + ', '.join(c['empty_measures']))
        if c['empty_versions']: lines.append('  EMPTY versions (no data in any measure): ' + ', '.join(c['empty_versions']))
        if txt: lines.append('  TEXT measures (string elements - comments, never a KPI, chart or number column): ' + ', '.join(c['text_measures']))
        lines.append('  DEFAULTS version %s · year %s · comparison %s%s%s' % (c['defaults']['version'] if c['roles']['version'] else '- (no version dimension)',
                     c['defaults']['year'] if c['roles']['time'] else '- (no time dimension)', c['defaults']['comparison'],
                     ' (Actual and forecast comparisons are read from the year before, every other version from the same year)' if c['defaults']['comparison'] == act and act else '',
                     ' - %s has no data in %s: a display report opens on %s' % (dv, yrs[-1], dy) if moved and yrs and dy else ''))
        for y, ms in sorted((c.get('actual_months') or {}).items()):
            ms = sorted(set(ms))
            if 0 < len(ms) < 12:
                lines.append('  PARTIAL %s %s holds %d of 12 months (%s-%s): never compare it as a full year with a full-year plan '
                             '- Budget vs Actual of the year before, or a month / YTD period' % (c.get('actual_version'), y, len(ms),
                             '%02d' % ms[0], '%02d' % ms[-1]))
        if c['scale_note']: lines.append('  SCALE more than x1000 apart, never on one chart axis without asking: ' + c['scale_note'])
        if c.get('balance') or c.get('base_only'):   # smart grid part B: only when the rules have them
            import wss_bs as BL
            lines += BL.profile_lines(cube, c, c['roles']['time'])
    for d, nm in prof['names'].items():
        lines.append('NAMES %s: %s' % (d, ', '.join('%s = %s' % kv for kv in list(nm.items())[:4])))
    for x in prof.get('attr_missing') or []:
        lines.append('NO ATTR %s has no "%s" attribute%s - %s' % (x['dim'], x['attr'],
                     ' (the server answered with "%s")' % x['answered'] if x.get('answered') else '',
                     'captions show the element names, never a Name lookup' if x['attr'] == 'Name'
                     else 'a report must not read it (it shows #VALUE! in Jedox)'))
    for d, av in (prof.get('attr_values') or {}).items():
        for at, vals in av.items():
            if at != 'Name': lines.append('ATTR %s "%s": %s' % (d, at, ', '.join('%s = %s' % kv for kv in list(vals.items())[:6])))
    lines += ids_lines(prof)
    lines += cur_lines
    for d, p in prof['time'].items():
        lines.append('TIME %s: %s' % (d, T.describe(p)))
        if p.get('unknown'): stop.append('time naming of %s unknown - ask the user' % d)
    for s in prof['substituted']:
        stop.append('the server REPLACED %s "%s" (no such element) in %s - fix RAW "top" / "pin"' % (s['dimension'], s['element'], s['cube']))
    json.dump(prof, open(out_path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('\n'.join(lines))
    for s in stop: print('STOP ' + s)
    print('profile -> %s' % out_path)
    return 3 if stop else 0


ACTUALISED = 'Actualised'   # the week attribute that marks actualised weeks (Retail_MFP #_Week; a period holds their count)


def current_period(prof):
    """worker D (2026-12-07, week models only): prof["current"] = {time dim: {"period", "source"}} - the period the
    report's time filter opens on: the LAST band element (period) whose "Actualised" attribute is above 0, else the
    latest period with Actual data (the "ap" probe), else nothing (the filter keeps its year). -> the profile lines."""
    out = []
    for d, pat in (prof.get('time') or {}).items():
        if not T.is_week(pat) or len(pat.get('levels') or []) < 2: continue
        band = pat['levels'][-2]
        def key(e):
            r = T.week_level(pat, str(e)) or (None, 0, 0)
            return (_int(r[1]) or 0, int(r[2] or 0))
        av = ((prof.get('attr_values') or {}).get(d) or {}).get(ACTUALISED) or {}
        cand = sorted([e for e, v in av.items() if (T.week_level(pat, str(e)) or (None,))[0] == band and (_num(v) or 0) > 0], key=key)
        src = 'the last %s whose attribute "%s" marks actualised weeks' % (band, ACTUALISED)
        if not cand:
            cand = sorted({e for c in (prof.get('cubes') or {}).values() if (c.get('roles') or {}).get('time') == d
                           for e in c.get('actual_periods') or []}, key=key)
            src = 'the latest %s with Actual data (no "%s" attribute values)' % (band, ACTUALISED)
        if not cand: continue
        prof.setdefault('current', {})[d] = {'period': cand[-1], 'source': src}
        out.append('CURRENT %s: %s (%s)' % (d, cand[-1], src))
    return out


def _rule_on(v):
    """a rule record's "active" value: True (on), False (off) or None (missing / unreadable)."""
    if v is None or v == '': return None
    if isinstance(v, bool): return v
    if isinstance(v, (int, float)): return v != 0
    s = str(v).strip().lower()
    return True if s in ('1', 'true', 'yes', 'on') else False if s in ('0', 'false', 'no', 'off') else None


def parse_rules(out, dims=None, elements=None, info=None):
    """modeller_CubeRules output -> [{"area": {dim|None: [elements]}, "kind": "B"|"C"|"N", "stet": bool, "pos": n}] for the
    active, resolved rules (template rules with ${...} placeholders are skipped - their instances are listed too).
    The output may be the tool's object ({"rules": [...]}) or the plain list of rules (3.0.0, A2: a list crashed).
    An element written without its dimension (['Budget','Gross Sales'] - Jedox finds each one's dimension) is put under
    the ONE dimension of the cube that holds it, when dims (the cube's dimensions) and elements ({dim: [names]}) are
    given (3.0.0, A1: they were pooled under None and ANY one of them matched - the area is Budget AND Gross Sales). One
    that no single dimension holds stays under None and in "groups" (one list per bracket part): every group must match.
    Rule status (3.0.0 review, fail safe): a rule is left out as inactive only when its "active" reads off AND another rule
    of the same output reads on - the field then demonstrably reports the status. When NO rule reads on (every "active"
    is 0 / false or missing - a connector that does not report the status, field note 2026-10-29), every rule is taken as
    active: a calculated cell is never offered as an input because a status field said nothing. info (a dict, optional)
    gets "status_unknown": the number of rules taken as active that way."""
    rl = rules_list(out)
    lc = {}
    for d in dims or []:
        lc[d] = {str(e).lower(): e for e in (elements or {}).get(d) or []}
    res = []
    recs = [r for r in rl or [] if isinstance(r, dict)]
    status_known = any(_rule_on(r.get('active')) is True for r in recs)
    for r in recs:
        d = r.get('definition') or ''
        if '${' in d or '=' not in d: continue
        if status_known and _rule_on(r.get('active')) is not True: continue   # off: the field reports real states here
        lhs, rhs = d.split('=', 1)
        m = re.match(r'\s*\[(.*)\]\s*$', lhs, re.S)
        if not m: continue
        area, groups = {}, []
        for part in re.finditer(r"(?:'((?:[^']|'')+)'\s*:\s*)?(\{[^}]*\}|'(?:[^']|'')+')", m.group(1)):
            dim = part.group(1).replace("''", "'") if part.group(1) else None
            els = [e.replace("''", "'") for e in re.findall(r"'((?:[^']|'')+)'", part.group(2))]
            if dim is None:
                hit = [x for x in lc if els and all(str(e).lower() in lc[x] for e in els)]
                if len(hit) == 1:   # the one dimension that holds it: an ordinary dimension restriction
                    area.setdefault(hit[0], []).extend(lc[hit[0]][str(e).lower()] for e in els); continue
                groups.append(els)
            area.setdefault(dim, []).extend(els)
        rk = rhs.strip()
        # B: and N: = base cells only (N: is Jedox's base-only prefix), C: = consolidated only, no prefix = every level ('N'
        # in this list - a historic name kept for the callers)
        kind = 'B' if rk.startswith(('B:', 'N:')) else 'C' if rk.startswith('C:') else 'N'
        rec = {'area': area, 'kind': kind, 'stet': bool(re.search(r'(?i)stet\s*\(', rk)), 'pos': r.get('position', 0)}
        if groups: rec['groups'] = groups
        res.append(rec)
    res.sort(key=lambda x: x['pos'])
    if info is not None and res and not status_known: info['status_unknown'] = len(res)
    return res


def view_dim_ids(x):
    """({dimension: live id}, [dimensions with two ids]) from RAW "dimension_ids": a {name: id} dict, or any saved
    #_VIEW_GLOBAL output - every <dimension id="N">Name</dimension> in its ViewXML (escaped or not)."""
    if not x: return {}, []
    if isinstance(x, dict) and all(isinstance(v, (int, float)) or str(v).isdigit() for v in x.values()):
        return {str(k): int(v) for k, v in x.items()}, []
    t = json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else x
    for _ in range(3): t = t.replace('\\"', '"').replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')
    out, clash = {}, []
    for i, n in re.findall(r'<dimension\s[^>]*?\bid\s*=\s*"(\d+)"[^>]*>([^<]+)</dimension>', t):   # id="49" default="false"
        n = n.strip()
        if n in out and out[n] != int(i) and n not in clash: clash.append(n)
        out.setdefault(n, int(i))
    return out, clash


def ids_lines(prof):
    """A7: the KPI dimension ids, said at the profile (before the design), not at the compile: no database dimension
    list at all, a cube dimension it lacks, or saved-view ids that differ from the list position (an old database)."""
    dbd, ids = prof.get('db_dimensions'), prof.get('dimension_ids') or {}
    used = list(dict.fromkeys(d for c in (prof.get('cubes') or {}).values() for d in c.get('dims') or []))
    if not dbd and not ids:
        return ['IDS no database dimension list (RAW "db_dimensions": schema_DatabaseListDimensions) - KPI cards cannot be bound; '
                'add it before a design with KPI cards']
    out = []
    lack = [d for d in used if (d not in ids) if ids] or [d for d in used if not ids and dbd and d not in dbd]
    if lack: out.append('IDS %s %s %s - a KPI card on it cannot be bound' % (', '.join(lack), 'is' if len(lack) == 1 else 'are',
                        'in no saved view of "dimension_ids" (with saved-view ids every dimension needs its own)' if ids else 'not in "db_dimensions"'))
    if ids and dbd:
        off = ['%s %d (position %d)' % (d, ids[d], dbd.index(d)) for d in used if d in ids and d in dbd and dbd.index(d) != ids[d]]
        if off: out.append('IDS the saved views\' dimension ids differ from the list position (an old database): %s - KPI cards use '
                           'the views\' ids' % ', '.join(off[:6]))
    return out


def year_for(c, pat, version, anchor):
    """the year a report opens on for this version (3.0.0, A3): the anchor (Actual's latest year with data) when the
    version holds data there, else the version's latest year before it, else its first year after it; the anchor when
    the profile read no years of the version (unknown - nothing to move to)."""
    ys = (c.get('years_with_data') or {}).get(version) or []
    if not ys or anchor in ys or anchor is None and not ys: return anchor
    key = lambda y: (T.parse(pat or {}, y) or (0, 0))[1] or 0
    ys = sorted(ys, key=key)
    if anchor is None: return ys[-1]
    before = [y for y in ys if key(y) <= key(anchor)]
    return before[-1] if before else ys[0]


def rules_list(out):
    """the list of rule records in a saved modeller_CubeRules output: the tool's object ({"rules": [...]}), the plain
    list, or either inside the tool text (A2). None when nothing could be decoded."""
    v = out
    if isinstance(out, str):
        try: v = json.loads(out)
        except ValueError:   # the tool text around the JSON (saved as returned): the outermost {..} / [..] that decodes
            v = None
            for a_, z_ in (('{', '}'), ('[', ']')):
                i, j = out.find(a_), out.rfind(z_)
                while v is None and i >= 0 and j > i:
                    try: v = json.loads(out[i:j + 1])
                    except ValueError: j = out.rfind(z_, i, j)
                if v is not None: break
    if isinstance(v, list): return v
    if isinstance(v, dict) and isinstance(v.get('rules'), list): return v['rules']
    return None


def unqualified_ok(r, coord):
    """the elements a rule names without their dimension (area key None / "null") all match the coordinate: every bracket
    part ("groups") holds one of the coordinate's elements - AND across the parts, OR inside one {..} set. A profile
    written before 3.0.0 has no "groups" and cannot tell the parts apart: it keeps the 2.0.0 reading (any pooled element
    matches - more cells count as rule-calculated, never fewer); rebuild the profile for the exact areas."""
    unq = r['area'].get(None) or r['area'].get('null') or []
    if not unq: return True
    groups = r.get('groups') or [unq]
    vals = set(coord.values())
    return all(any(e in vals for e in g) for g in groups)


def rule_for(rules, coord, base):
    """the first rule (by position) whose area holds the coordinate {dim: element}; base = the cell is a base cell.
    None when no rule calculates it. A STET rule returns {"stet": True} (the cell is writable)."""
    for r in rules or []:
        if r['kind'] == 'C' and base: continue
        if r['kind'] == 'B' and not base: continue
        ok = unqualified_ok(r, coord)
        for d, els in r['area'].items():
            if not ok: break
            if d in (None, 'null'): continue     # JSON turns the None key of an unqualified element into "null"
            if d in coord and coord[d] not in els: ok = False
        if ok: return r
    return None


def _fmt(x):
    for d, s in ((1e9, 'B'), (1e6, 'M'), (1e3, 'K')):
        if abs(x) >= d: return '%.1f%s' % (x / d, s)
    return '%.2f' % x if x < 10 else '%.0f' % x


def load(path):
    return json.load(open(path, encoding='utf8')) if path else None


def has_data(prof, measure=None, version=None, year=None, cube=None):
    """True / False from the profile; None when the profile does not cover the measure (or has no year detail)."""
    if not prof: return None
    seen = False
    for cn, c in (prof.get('cubes') or {}).items():
        if cube and cn != cube: continue
        meas = prof['elements'].get(c['roles']['measure']) or []
        if measure is not None and measure not in meas: continue
        if year is not None and version is not None and version not in {v for m in c['by_year'].values() for v in m}:
            continue   # this version was not read by year
        if year is not None and not (c.get('roles') or {}).get('time'): continue   # A6: a cube without time has no years
        seen = True
        for m in c['offer']:
            if measure is not None and m != measure: continue
            if year is None:
                if version is None or version in c['data'].get(m, {}): return True
            else:
                for v, ys in (c['by_year'].get(m) or {}).items():
                    if (version is None or v == version) and year in ys: return True
    return False if seen else None


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 3 or a[0] in ('-h', '--help'): print(__doc__); sys.exit(0)
    if a[0] == 'probes': sys.exit(probes(a[1], a[2]))
    if a[0] == 'build' and len(a) >= 5: sys.exit(build(a[1], a[2], a[3], a[4]))
    print(__doc__); sys.exit(2)
