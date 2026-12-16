#!/usr/bin/env python3
"""Time-dimension naming, read from the live element list - never assumed (2.0.0, fix 2).

  python3 -I wss_time.py ELEMENTS            # ELEMENTS = a JSON list, a schema / plan.json, or a saved
                                             # schema_DimensionListElements output; prints the pattern or UNKNOWN

Why: the 1.0 scripts knew one naming only (yyyy-MM months, yyyy-Qn quarters, attribute cube #_Month). A model
with "Jan 2026", "Q1 2026" and #_Time was retargeted as if it had 2026-01 keys: every month read was #VALUE! and
nothing warned. Now the pattern is detected from the elements, keys are built from it, and an unknown pattern
stops the build with a question for the user.

A pattern is a dict:
  {"month": "{Mon} {yyyy}", "quarter": "Q{q} {yyyy}", "year": "{yyyy}", "fiscal_year": null,
   "month_names": ["Jan", ..., "Dec"], "levels": ["year", "quarter", "month"], "ytd": null | "{key}_YTD",
   "top": ["Total Time"], "unmatched": [...], "counts": {...}}
Tokens: {yyyy} 4-digit year, {yy} 2-digit year, {MM} 01-12, {M} 1-12, {Mon} the model's month names, {q} 1-4.
"""
import json, re, sys

MONTH_NAMES = {
    'en': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
    'en_full': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
                'November', 'December'],
    'en_sept': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sept', 'Oct', 'Nov', 'Dec'],
    'de': ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez'],
    'de_full': ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober',
                'November', 'Dezember'],
    'fr': ['janv', 'févr', 'mars', 'avr', 'mai', 'juin', 'juil', 'août', 'sept', 'oct', 'nov', 'déc'],
    'es': ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'],
    'it': ['gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic'],
    'nl': ['jan', 'feb', 'mrt', 'apr', 'mei', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec'],
}
MONTH_T = ['{yyyy}-{MM}', '{yyyy}.{MM}', '{yyyy}/{MM}', '{yyyy}{MM}', '{yyyy} {MM}', '{MM}.{yyyy}', '{MM}/{yyyy}',
           '{MM}-{yyyy}', '{yyyy}-M{MM}', '{yyyy}-P{MM}', '{yyyy}P{MM}', '{yyyy} P{MM}', 'P{MM} {yyyy}', 'M{MM} {yyyy}',
           'P{MM}-{yyyy}', '{yyyy}-{M}', '{M}/{yyyy}',
           '{Mon} {yyyy}', '{Mon}-{yyyy}', '{Mon}.{yyyy}', '{Mon}. {yyyy}', '{Mon}/{yyyy}', '{Mon}{yyyy}', '{Mon} {yy}',
           '{Mon}-{yy}', '{Mon}{yy}', '{Mon} \'{yy}', '{yyyy} {Mon}', '{yyyy}-{Mon}', '{yyyy}.{Mon}',
           '{Mon}', '{MM}', 'M{MM}', 'P{MM}']
QUARTER_T = ['{yyyy}-Q{q}', 'Q{q} {yyyy}', 'Q{q}-{yyyy}', 'Q{q}/{yyyy}', 'Q{q}.{yyyy}', '{yyyy} Q{q}', '{yyyy}Q{q}',
             '{yyyy}.Q{q}', '{yyyy}/Q{q}', 'Q{q} {yy}', 'Q{q}-{yy}', 'Q{q}{yy}', '{q}Q{yyyy}', '{q}Q {yyyy}',
             '{q}. Quartal {yyyy}', 'Quarter {q} {yyyy}', 'Q{q}']
YEAR_T = ['{yyyy}', 'FY{yyyy}', 'FY {yyyy}', 'FY{yy}', 'GJ {yyyy}', 'GJ{yyyy}', 'Year {yyyy}', 'Jahr {yyyy}']
SUFFIX_RX = re.compile(r'^(?P<key>.+?)(?P<suf>[_ ](?:YTD|YTG|QTD|QTG|R12)|~.*|-00)$', re.I)   # 3.0.0 (A16): _R12 = rolling 12 months
TOP_RX = re.compile(r'(?i)^(all|total|alle|gesamt|tous|todos|tutti|totaal|sum|summe)\b|\b(total|gesamt)$')
ISO = {'month': '{yyyy}-{MM}', 'quarter': '{yyyy}-Q{q}', 'year': '{yyyy}'}


def _rx(template, names=None):
    """template -> compiled full-match regex with named groups y4, y2, mm, m, mon, q."""
    out, i = '', 0
    toks = {'{yyyy}': r'(?P<y4>(?:19|20)\d\d)', '{yy}': r'(?P<y2>\d\d)', '{MM}': r'(?P<mm>0[1-9]|1[0-2])',
            '{M}': r'(?P<m>[1-9]|1[0-2])', '{q}': r'(?P<q>[1-4])',
            # smart grid (2026-12-06, week models only - no month / quarter / year template holds these tokens)
            '{ww}': r'(?P<ww>0[1-9]|[1-4]\d|5[0-3])', '{w}': r'(?P<w>[1-9]|[1-4]\d|5[0-3])',
            '{pp}': r'(?P<pp>0[1-9]|1[0-3])', '{p}': r'(?P<p>[1-9]|1[0-3])', '{h}': r'(?P<h>[12])'}
    while i < len(template):
        hit = next((t for t in list(toks) + ['{Mon}'] if template.startswith(t, i)), None)
        if hit == '{Mon}':
            alts = sorted({n for v in (names or MONTH_NAMES.values()) for n in (v if isinstance(v, list) else [v])},
                          key=len, reverse=True)
            out += '(?P<mon>%s)' % '|'.join(re.escape(n) for n in alts); i += 5
        elif hit:
            out += toks[hit]; i += len(hit)
        else:
            out += re.escape(template[i]); i += 1
    return re.compile('^%s$' % out, re.I)


def _month_index(tok):
    t = tok.lower()
    for lst in MONTH_NAMES.values():
        for i, n in enumerate(lst):
            if n.lower() == t: return i + 1
    return None


def _year(gd):
    if gd.get('y4'): return int(gd['y4'])
    if gd.get('y2'): return 2000 + int(gd['y2'])
    return None


ETYPE = {'n': 'numeric', 'c': 'consolidated', 's': 'string', 'numeric': 'numeric', 'consolidated': 'consolidated', 'string': 'string'}


def _etype(t):
    """an element type as saved: "numeric" / "consolidated" / "string", or the short "n" / "c" / "s"."""
    return ETYPE.get(str(t).strip().lower(), t) if t is not None else None


def parse_list(text):
    """Element names from a JSON list, a {"Dim": [...]} dict, or raw schema_DimensionListElements text
    (field:{a:{field:{s:"Jan 2026"} field:{s:"numeric"} ...}}). Returns [(name, type or None)]."""
    if isinstance(text, list): return [(str(e), None) if not isinstance(e, (list, tuple)) else (str(e[0]), _etype(e[1]) if len(e) > 1 else None) for e in text]
    s = str(text).strip()
    if s[:1] in '[{':
        try:
            v = json.loads(s)
            if isinstance(v, list): return parse_list(v)
        except ValueError: pass
    rows = re.findall(r'field:\{a:\{field:\{s:"((?:[^"\\]|\\.)*)"\}\s*field:\{s:"(\w+)"\}', s)
    if rows: return [(bytes(n, 'utf8').decode('unicode_escape').encode('latin1').decode('utf8') if '\\' in n else n, t) for n, t in rows]
    return [(n, None) for n in re.findall(r'field:\{s:"((?:[^"\\]|\\.)*)"\}', s)]


TIME_NAME_RX = re.compile(r'(?i)month|monat|mois|mes[ei]?$|maand|time|zeit|period|periode|year|jahr|date|datum|calendar|kalender|fiscal|quarter|quartal')
COMPACT_T = {'{yyyy}{MM}', '{yyyy}Q{q}', '{q}Q{yyyy}', 'Q{q}{yy}', '{Mon}{yy}', '{Mon}{yyyy}', '{MM}', 'M{MM}', 'P{MM}', '{M}/{yyyy}', '{yyyy}-{M}'}


def detect(elements, name=None):
    """The naming pattern of a time dimension from its element names (and types when known). None = not a time
    dimension at all; a dict with "unknown": True = time-like but not recognised (ask the user).
    name = the dimension name: a dimension that is not called like time (PnL Account, Product) counts as time only
    when most of its elements read as time - an account 200010 is not October 2000."""
    p = _detect(elements)
    if p is None or name is None or TIME_NAME_RX.search(str(name)): return p
    if is_week(p):   # smart grid: a week model counts its cumulative elements (_STD / _STG) as time elements too
        n_ = len(parse_list(elements))
        return p if sum(p['counts'].values()) + p['special']['count'] + len(p['top']) >= 0.8 * n_ else None
    items = parse_list(elements)
    core = [n for n, _ in items if not SUFFIX_RX.match(n) or _r12_word(n)]
    hits = sum((p.get('counts') or {}).values())
    weak = all(t in COMPACT_T for t in (p.get('month'), p.get('quarter')) if t)
    if not core or hits < 0.5 * len(core) or (weak and hits < 0.8 * len(core)): return None
    return p


PARALLEL_RX = re.compile(r'(?i)(^|[^a-z])(YTD|YTG|QTD|QTG|MTD|R12|LTM|TTM|MAT|rolling|kum(uliert)?)([^a-z]|$)')


def _r12_word(n):
    """A16: "Revenue R12" is no rolling-12 time element (no digit before the suffix) - it stays an ordinary element."""
    m = SUFFIX_RX.match(n)
    return bool(m and re.match(r'(?i)[_ ]R12$', m.group('suf')) and not re.search(r'\d', m.group('key')))


def _detect(elements):
    items = parse_list(elements)
    names = [n for n, _ in items]
    types = dict(items)
    if not names: return None
    wk = _detect_weeks(names, types)   # smart grid (2026-12-06): only when WEEK elements are the base level - else as before
    if wk is not None: return wk
    ytd = None; r12 = None; core = []
    for n in names:
        m = SUFFIX_RX.match(n)
        if m and re.search(r'\d', m.group('key')):
            if re.match(r'[_ ](YTD)$', m.group('suf'), re.I): ytd = '{key}' + m.group('suf')
            if re.match(r'[_ ](R12)$', m.group('suf'), re.I): r12 = '{key}' + m.group('suf')   # A16: rolling 12 months, beside the months
            continue
        core.append(n)
    best = {}
    counts = {}
    for level, temps in (('month', MONTH_T), ('quarter', QUARTER_T), ('year', YEAR_T)):
        scored = []
        for t in temps:
            r = _rx(t)
            hits = [n for n in core if r.match(n)]
            if t in ('{Mon}', '{MM}', 'M{MM}', 'P{MM}', 'Q{q}') and len(hits) < 4: continue
            if level == 'month' and t == '{MM}' and len(hits) < 12: continue
            if hits: scored.append((len(hits), t, hits))
        scored.sort(key=lambda x: -x[0])
        counts[level] = [(t, c) for c, t, _ in scored[:3]]
        if scored:
            # two templates for the same level that each cover many elements = mixed naming: ask
            top = scored[0]
            rivals = [s for s in scored[1:] if s[0] >= max(2, 0.25 * top[0]) and not set(s[2]) <= set(top[2])]
            best[level] = (top[1], set(top[2]), [s[1] for s in rivals])
    # FY years run beside calendar years in fiscal models: keep the calendar year as "year"
    fiscal = None
    if 'year' in best:
        ys = [(c, t) for t, c in counts['year']]
        cal = next((t for c, t in ys if t in ('{yyyy}',)), None)
        fy = next((t for c, t in ys if t.upper().startswith(('FY', 'GJ'))), None)
        if cal and fy and cal != best['year'][0]:
            r = _rx(cal); best['year'] = (cal, {n for n in core if r.match(n)}, [])
        if fy and fy != best['year'][0]: fiscal = fy
        if fiscal: best['year'] = (best['year'][0], best['year'][1], [x for x in best['year'][2] if x != fiscal])
    # a month template must not just be eating years (e.g. {yyyy}{MM} on 202601) or years months: keep them apart
    used = set()
    for lv in ('month', 'quarter', 'year'):
        if lv in best: used |= best[lv][1]
    month_like = 'month' in best or 'quarter' in best
    if not month_like and 'year' not in best:
        timeish = sum(1 for n in names if re.search(r'(19|20)\d\d', n))
        return {'unknown': True, 'reason': 'no month, quarter or year naming recognised', 'examples': names[:8]} if timeish >= 3 else None
    rest = [n for n in core if n not in used]
    top = [n for n in rest if TOP_RX.search(n) or (types.get(n) == 'consolidated' and not re.search(r'\d', n))]
    # 3.0.0 (field notes, 2026-11-30): a time dimension with extra parallel elements - rolling, YTG, LTM ... in a
    # prefix or free form ("YTG Jan 2026", "Rolling 12 2026-03") - made the profile stop as UNKNOWN (>30 % unmatched).
    # A report reads only year, quarter and month elements: those parallel elements are set aside, never a stop.
    parallel = [n for n in rest if n not in top and PARALLEL_RX.search(n)]
    unmatched = [n for n in rest if n not in top and n not in parallel]
    pat = {'month': best['month'][0] if 'month' in best else None,
           'quarter': best['quarter'][0] if 'quarter' in best else None,
           'year': best['year'][0] if 'year' in best else None,
           'fiscal_year': fiscal, 'ytd': ytd, 'top': top, 'unmatched': unmatched[:20],
           'counts': {k: len(v[1]) for k, v in best.items()}}
    if parallel: pat['parallel'] = parallel[:20]   # only when the model has them - every other profile stays as it was
    if r12: pat['r12'] = r12   # A16: only when the model has them - every other profile stays as it was
    pat['levels'] = [lv for lv in ('year', 'quarter', 'month') if pat[lv]]
    rivals = {lv: best[lv][2] for lv in best if best[lv][2]}
    if rivals:
        pat.update(unknown=True, reason='mixed naming: %s' % '; '.join('%s as %s and %s' % (lv, best[lv][0], ', '.join(r)) for lv, r in rivals.items()))
    elif unmatched and len(unmatched) > 0.3 * len(core):
        pat.update(unknown=True, reason='%d of %d elements match no time naming (%s ...)' % (len(unmatched), len(core), ', '.join(unmatched[:5])))
    if pat['month'] and '{Mon}' in pat['month']:
        pat['month_names'] = _names_from(pat['month'], best['month'][1])
        if not pat['month_names']:
            pat.update(unknown=True, reason='month names not all recognised (%s)' % ', '.join(sorted(best['month'][1])[:6]))
    return pat


# ------------------------------------------------------------------ week models (smart grid, 2026-12-06, gated)
# Retail_MFP "Week": Year > yyyy-H1/H2 > yyyy-Q1..Q4 > yyyy-P1..P12 (4-4-5) > yyyy-W1..W53, beside cumulative trees
# (yyyy-Wn_STD / _STG, yyyy_STD, "All Weeks STD" / "All Weeks STG") and the root "All Weeks". The month detection took
# P10-P12 for months and stopped UNKNOWN. A week pattern is detected ONLY when week elements are the base level: a model
# with yyyy-Pnn months (no week elements) never gets here and is detected exactly as before.
WEEK_T = ['{yyyy}-W{w}', '{yyyy}-W{ww}', '{yyyy}W{ww}', '{yyyy}-KW{w}', '{yyyy}-KW{ww}', 'W{w} {yyyy}', 'W{ww} {yyyy}',
          'KW{w} {yyyy}', 'KW{ww} {yyyy}', 'W{ww}-{yyyy}', 'W{w}-{yyyy}']
PERIOD_T = ['{yyyy}-P{p}', '{yyyy}-P{pp}', '{yyyy}P{pp}', 'P{p} {yyyy}', 'P{pp} {yyyy}', 'P{pp}-{yyyy}']
HALF_T = ['{yyyy}-H{h}', '{yyyy}H{h}', 'H{h} {yyyy}', 'H{h}-{yyyy}', '{yyyy}-HY{h}', 'HY{h} {yyyy}']
CUM_RX = re.compile(r'^(?P<key>.+?)(?P<suf>[_ ](?:STD|STG|YTD|YTG|QTD|QTG|PTD|PTG|WTD))$', re.I)
WEEK_LEVELS = ('year', 'half', 'quarter', 'period', 'week')
WEEK_MIN = 13   # a quarter of weeks at least: a few "W" codes in another naming never make a week model


def _best(core, temps):
    """(template, hits) of the template that names most of core - or (None, [])."""
    best = (None, [])
    for t in temps:
        r = _rx(t)
        hits = [n for n in core if r.match(n)]
        if len(hits) > len(best[1]): best = (t, hits)
    return best


# every month naming the month detection knows, but the period forms (P{MM} ...): in a week model the 4-4-5 periods are
# yyyy-Pn, never months. Review 2026-12-07: only 8 templates were tried - Year > 2026-M01 / 202601 / Jan 26 > weeks became a
# week model that dropped its months.
WEEK_MONTH_GUARD_T = [t for t in MONTH_T if 'P{' not in t]


def _months_beside(core, weeks):
    """True when elements beside the weeks read as months: a year-bearing month template with 3 hits or more, a bare one
    ({Mon}, {MM}, M{MM}) with as many hits as the month detection itself asks for."""
    rest = [n for n in core if n not in weeks]
    for t in WEEK_MONTH_GUARD_T:
        r = _rx(t)
        hits = sum(1 for n in rest if r.match(n))
        need = 12 if t == '{MM}' else 4 if t in ('{Mon}', 'M{MM}') else 3
        if hits >= need: return True
    return False


def _detect_weeks(names, types):
    """the week pattern, or None (then the month detection runs exactly as before). Week elements must be the BASE level:
    at least WEEK_MIN of them, none consolidated where the types are known, and no month naming beside them."""
    special = [n for n in names if CUM_RX.match(n) and re.search(r'\d', CUM_RX.match(n).group('key'))]
    sset = set(special)
    core = [n for n in names if n not in sset]
    wt, wh = _best(core, WEEK_T)
    if not wt or len(wh) < WEEK_MIN: return None
    if any(types.get(n) == 'consolidated' for n in wh): return None   # weeks with children: not the base level
    if _months_beside(core, set(wh)): return None   # months beside the weeks: not this pattern (the month detection decides)
    used = set(wh)
    pat = {'kind': 'week', 'week': wt, 'month': None, 'fiscal_year': None, 'ytd': None}
    for lv, temps in (('period', PERIOD_T), ('half', HALF_T), ('quarter', QUARTER_T), ('year', YEAR_T)):
        t, hits = _best([n for n in core if n not in used], temps)
        if t and (lv != 'quarter' or len(hits) >= 2):
            pat[lv] = t; used |= set(hits)
        else: pat[lv] = None
    if not pat['year']: return None   # a week naming without its years: not a week model this reader knows
    rest = [n for n in core if n not in used]
    top = [n for n in rest if TOP_RX.search(n) or (types.get(n) == 'consolidated' and not re.search(r'\d', n))]
    # the roots of the cumulative trees ("All Weeks STD" / "All Weeks STG"): special elements, never a period or the top
    croots = [n for n in top if re.search(r'(?i)[_ ](STD|STG|YTD|YTG|PTD|WTD)$', n)]
    top = [n for n in top if n not in croots]
    unmatched = [n for n in rest if n not in top and n not in croots]
    # a consolidated element with a digit that no week level names (a month 2026-M01 / 202601 / Jan 26 between the year and
    # its weeks, a 13th-period block ...): a level this reader does not know - keep the old answer (review 2026-12-07)
    if any(types.get(n) == 'consolidated' and re.search(r'\d', n) for n in unmatched): return None
    pat['levels'] = [lv for lv in WEEK_LEVELS if pat.get(lv)]
    pat['top'] = top
    pat['special'] = {'cumulative': sorted({'{key}' + CUM_RX.match(n).group('suf') for n in special}), 'roots': croots,
                      'count': len(special) + len(croots)}
    pat['regex'] = {lv: regex(pat, lv) for lv in pat['levels']}
    temps = [pat[lv] for lv in pat['levels']]
    pat['year_expr'] = 'LEFT({ref},4)' if all(t.startswith('{yyyy}') for t in temps) else \
        'RIGHT({ref},4)' if all(t.endswith('{yyyy}') for t in temps) else None
    pat['counts'] = {lv: len([n for n in core if _rx(pat[lv]).match(n)]) for lv in pat['levels']}
    pat['unmatched'] = unmatched[:20]
    if unmatched and len(unmatched) > 0.3 * len(core):
        return None   # most elements are no week level (days under untyped weeks ...): the month detection answers, as before
    if not pat['year_expr']:
        pat.update(unknown=True, reason='week model: the year is not at one end of every level\'s name (%s)' % ', '.join(temps))
    return pat


def is_week(pat):
    """True for a week pattern (smart grid) - every months-only feature refuses it."""
    return bool(pat) and pat.get('kind') == 'week'


def _names_from(template, hits):
    """the 12 month names exactly as the model writes them (case and language), filled from the closest list."""
    r = _rx(template); seen = {}
    for n in hits:
        m = r.match(n)
        if m and m.group('mon'):
            i = _month_index(m.group('mon'))
            if i: seen[i] = m.group('mon')
    if not seen: return None
    for lst in MONTH_NAMES.values():
        if all(lst[i - 1].lower() == v.lower() for i, v in seen.items()):
            sample = next(iter(seen.values()))
            case = (str.upper if sample.isupper() else str.lower if sample.islower() else (lambda s: s[:1].upper() + s[1:].lower()))
            return [seen.get(i + 1) or case(lst[i]) for i in range(12)]
    return None


def is_iso(pat):
    return bool(pat) and not pat.get('unknown') and not is_week(pat) and (pat.get('month') in (None, ISO['month'])) and \
        (pat.get('quarter') in (None, ISO['quarter'])) and pat.get('year') in (None, ISO['year'])


def make(pat, level, year=None, n=None):
    """element name for a level: make(p, 'month', 2026, 1) -> 'Jan 2026'; make(p, 'quarter', 2026, 2) -> 'Q2 2026'."""
    t = pat.get(level if level != 'fiscal' else 'fiscal_year')
    if not t: return None
    s = t
    if year is not None: s = s.replace('{yyyy}', '%04d' % year).replace('{yy}', '%02d' % (year % 100))
    if n is not None:
        s = s.replace('{MM}', '%02d' % n).replace('{M}', '%d' % n).replace('{q}', '%d' % n)
        if '{Mon}' in s: s = s.replace('{Mon}', (pat.get('month_names') or MONTH_NAMES['en'])[n - 1])
    return None if '{' in s else s


def parse(pat, name, level=None):
    """'Jan 2026' -> ('month', 2026, 1); '2026' -> ('year', 2026, None); None when it is no time element of pat."""
    for lv in ([level] if level else ['month', 'quarter', 'year', 'fiscal']):
        t = pat.get(lv if lv != 'fiscal' else 'fiscal_year')
        if not t: continue
        m = _rx(t, pat.get('month_names') if lv == 'month' else None).match(str(name).strip())
        if not m: continue
        gd = m.groupdict()
        if lv == 'month':
            k = int(gd['mm']) if gd.get('mm') else int(gd['m']) if gd.get('m') else _month_index(gd['mon']) if gd.get('mon') else None
        elif lv == 'quarter': k = int(gd['q'])
        elif lv in ('week', 'period', 'half'):   # smart grid (week models; asked by level only)
            k = next((int(gd[g]) for g in {'week': ('w', 'ww'), 'period': ('p', 'pp'), 'half': ('h',)}[lv] if gd.get(g)), None)
        else: k = None
        return lv, _year(gd), k
    return None


def path(pat, name, hier=None):
    """tree path of a time element under its year root: 'Jan 2026' -> ['2026', 'Q1 2026', 'Jan 2026'] (quarters only
    when the model has them). None when it cannot be told."""
    if is_week(pat): return week_path(pat, name, hier)
    p = parse(pat, name)
    if not p: return None
    lv, y, k = p
    yr = make(pat, 'year', y) if y is not None else None
    if lv in ('year', 'fiscal'): return [str(name)]
    if lv == 'quarter': return [yr, str(name)] if yr else None
    q = make(pat, 'quarter', y, (k - 1) // 3 + 1) if pat.get('quarter') else None
    return [x for x in (yr, q, str(name)) if x] if yr else None


def week_level(pat, name):
    """(level, year, n) of an element of a week pattern - 'year', 'half', 'quarter', 'period' or 'week' - or None."""
    for lv in WEEK_LEVELS:
        if pat.get(lv):
            r = parse(pat, name, lv)
            if r: return r
    return None


def week_path(pat, name, hier=None):
    """the selpath of a year / half / quarter / period of a week model, read from the HIERARCHY PARENTS (hier = the
    profile's {element: {"parents": [...]}}): 2022-P5 -> [2022, 2022-H1, 2022-Q2, 2022-P5]. Review 2026-12-07: never
    computed - a 13-period or 4-5-4 calendar has no fixed 3 periods a quarter (P13 is no "Q5" / "H3"). A year is its own
    path; without the hierarchy (or when no parent chain reaches a year) None - the filter then opens without a path."""
    p = week_level(pat, name)
    if not p or p[1] is None: return None
    if p[0] == 'year': return [str(name)]
    if not isinstance(hier, dict): return None
    out, cur = [str(name)], str(name)
    for _ in range(len(WEEK_LEVELS)):
        lv = (week_level(pat, cur) or (None,))[0]
        above = WEEK_LEVELS[:WEEK_LEVELS.index(lv)] if lv in WEEK_LEVELS else ()
        up = [x for x in (hier.get(cur) or {}).get('parents') or [] if (week_level(pat, str(x)) or (None,))[0] in above]
        if not up: return None
        cur = str(up[0]); out.insert(0, cur)
        if week_level(pat, cur)[0] == 'year': return out
    return None


def _wmake(pat, level, year, n):
    t = pat.get(level)
    if not t: return None
    s = t.replace('{yyyy}', '%04d' % year)
    for tok, f in (('{ww}', '%02d'), ('{w}', '%d'), ('{pp}', '%02d'), ('{p}', '%d'), ('{h}', '%d')): s = s.replace(tok, f % n)
    return None if '{' in s else s


def regex(pat, level):
    """a Perl/PCRE full-match regex for PALO.TFILTER that keeps exactly the elements of one level (e.g. base months)."""
    t = pat.get(level)
    if not t: return None
    r = _rx(t, pat.get('month_names') if level == 'month' else None).pattern
    r = re.sub(r'\(\?P<\w+>', '(', r)
    return r


def convert_iso(pat, name):
    """an ISO element name ('2026-01', '2026-Q1', '2026', '2026-01_YTD') in the model's own naming, or None."""
    iso = dict(ISO, month_names=None)
    m = re.fullmatch(r'(.+?)(_YTD|_YTG)?', str(name))
    base, suf = m.group(1), m.group(2)
    p = parse(iso, base)
    if not p: return None
    out = make(pat, p[0], p[1], p[2])
    if out and suf:
        if not pat.get('ytd') or not pat['ytd'].endswith(suf): return None
        out = pat['ytd'].replace('{key}', out)
    return out


def build_expr(pat, level, year_expr, n):
    """an Excel expression that builds the key of month / quarter n from a year expression, in the model's naming:
    build_expr(p, 'month', 'W2', 1) -> '"Jan "&W2' (ISO: 'W2&"-01"'). None when the template cannot be built."""
    t = pat.get(level)
    if not t or ('{yyyy}' not in t and '{yy}' not in t): return None
    lit = make(dict(pat, **{level: t.replace('{yyyy}', '\x00').replace('{yy}', '\x01')}), level, None, n)
    if lit is None: return None
    parts = re.split(r'(\x00|\x01)', lit); out = []
    for p_ in parts:
        if p_ == '\x00': out.append(year_expr)
        elif p_ == '\x01': out.append('RIGHT(%s,2)' % year_expr)
        elif p_: out.append('"%s"' % p_.replace('"', '""'))
    return '&'.join(out)


def describe(pat):
    if pat is None: return 'not a time dimension'
    if is_week(pat) and not pat.get('unknown'):   # smart grid: a week model
        ex = [_wmake(pat, lv, 2026, 1) if lv in ('half', 'period', 'week') else make(pat, lv, 2026, 1) for lv in pat['levels']]
        return 'WEEK model: levels %s (e.g. %s); year %s of every element; top %s; %d cumulative / special elements (%s) are no ' \
               'periods; months-only features (12 month columns, year totals, month charts) are refused - a table with ' \
               '"columns": "time"' % (' > '.join(pat['levels']), ' / '.join(x for x in ex if x), pat.get('year_expr'),
                                     ', '.join(pat.get('top') or []) or '-', pat['special']['count'],
                                     ', '.join(pat['special']['cumulative'] + pat['special']['roots'])[:80])
    if pat.get('unknown'): return 'UNKNOWN time naming - %s (examples: %s)' % (pat.get('reason'), ', '.join(pat.get('examples') or pat.get('unmatched') or [])[:120])
    ex = [make(pat, 'year', 2026), make(pat, 'quarter', 2026, 1), make(pat, 'month', 2026, 1)]
    return 'levels %s; year %s, quarter %s, month %s (e.g. %s)%s%s%s' % (
        ' > '.join(pat['levels']), pat.get('year'), pat.get('quarter'), pat.get('month'),
        ' / '.join(x for x in ex if x), '; fiscal ' + pat['fiscal_year'] if pat.get('fiscal_year') else '',
        '; YTD ' + pat['ytd'] if pat.get('ytd') else '; no YTD elements', ('; top ' + ', '.join(pat['top'])) if pat.get('top') else '') + \
        ('; rolling 12 months %s (hidden in Month filters)' % pat['r12'] if pat.get('r12') else '')


# ------------------------------------------------------------------ the comparison year (user rule 2026-11-21)
# Actual AND every forecast version are compared from the YEAR BEFORE the selected period (Budget 2027 vs Actual 2026 /
# Forecast 9+3 2026); every other version - Budget, Budget Revised, Target, Strategic, Best, Worst ... - from the SAME
# year (a side-by-side comparison). The year is always shown next to the version name. One function, used by the
# compiler (rngCmpPeriod / rngCmpYearTag) and by the formula test (the comparison year check), so both apply one rule.
ACTUAL_VERSION_RX = re.compile(r'(?i)^(actuals?|ist)$')
FORECAST_VERSION_RX = re.compile(r'(?i)(^|[^a-z])(forecasts?|fcst|fc|outlook|prognosen?|predictions?|latest estimate|le)([^a-z]|$)')


def reads_prior_year(version, prof=None, version_dim=None, override=None):
    """True when a comparison with this version reads the year BEFORE the selected period: Actual, or a forecast (its
    name says Forecast / FC / Fcst / Outlook / Prognose / Prediction / Latest Estimate, or the version carries an
    "Actual Months" value above 0 in the model profile). override: an explicit list from the spec ("prior_year": [...] on
    the comparison filter) - then only the listed versions read the year before."""
    v = str(version or '')
    if override is not None: return v in set(map(str, override))
    if ACTUAL_VERSION_RX.match(v.strip()) or FORECAST_VERSION_RX.search(v): return True
    am = (((prof or {}).get('attr_values') or {}).get(version_dim) or {}).get('Actual Months') or {}
    try: return float(str(am.get(v) or '0').strip() or 0) > 0 if version_dim else False   # "0" = no closed month: no forecast
    except ValueError: return False


def time_dims(schema):
    """{dim: pattern} for every dimension of a schema dict whose elements are time-like."""
    out = {}
    for d, els in (schema or {}).items():
        if not isinstance(els, list) or len(els) < 2: continue
        p = detect(els, d)
        if p: out[d] = p
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); sys.exit(0)
    raw = open(a[0], encoding='utf8').read()
    try:
        v = json.loads(raw)
    except ValueError:
        v = raw
    if isinstance(v, dict):
        sch = v.get('schema') if isinstance(v.get('schema'), dict) else v
        res = time_dims(sch)
        if not res: print('no time dimension in %s' % a[0]); sys.exit(0)
        bad = 0
        for d, p in res.items():
            print('%s: %s' % (d, describe(p))); bad += bool(p.get('unknown'))
        sys.exit(3 if bad else 0)
    p = detect(v)
    print(describe(p))
    sys.exit(3 if p and p.get('unknown') else 0)
