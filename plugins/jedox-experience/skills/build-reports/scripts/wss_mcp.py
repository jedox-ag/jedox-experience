#!/usr/bin/env python3
"""Readers for saved Jedox MCP tool outputs (2.0.0). Scripts cannot call the MCP: Claude makes the calls a script
asks for (a PROBES file), saves each raw output to a file, and the script reads them back here.

Formats seen live (2026-11-19):
  schema_CubeListDimensions   field:{s:"Time"} field:{s:"Practice_Group"} ...
  schema_DimensionListElements field:{a:{field:{s:"Jan 2026"} field:{s:"numeric"} field:{d:0}}} ...
  reporter_GetCubeDataResponse JSON {"columns":{"dimensions":[..],"elements":[[{name,..}],..]},
                               "rows":{..}, "pov":[{"dimension","element":{name}}], "values":[[row x col]]}
    - rows / columns come back in the SERVER's order: always map by element name, never by position;
    - an element that does not exist is silently REPLACED (asked "All Practice Groups", got "Total Firm"): every
      read is checked against what was asked;
    - an empty cell reads 0.
A file may also hold plain JSON (a list of names, or the parsed dict).
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # run as a script too (split)

import wss_time


def _load(x):
    if isinstance(x, (list, dict)): return x
    s = str(x)
    try:
        return json.loads(s)
    except ValueError:
        return s


def names(x):
    """dimension / element names from any of the formats above."""
    v = _load(x)
    if isinstance(v, list): return [n for n, _ in wss_time.parse_list(v)]
    if isinstance(v, dict): return list(v)
    return [n for n, _ in wss_time.parse_list(v)]


def elements(x):
    """[(name, type)] from a DimensionListElements output (type 'numeric' / 'consolidated' / 'string' or None)."""
    return wss_time.parse_list(_load(x))


def cube_response(x, asked=None):
    """{(dim -> element) tuple key: value} plus the list of substitutions.
    asked = the request args (rows / columns / pov), used to detect replaced elements.
    Returns (cells, subs, dims) where cells maps frozenset((dim, name), ...) -> value."""
    v = _load(x)
    if isinstance(v, str):
        m = re.search(r'\{.*\}', v, re.S)
        v = json.loads(m.group(0)) if m else {}
    if isinstance(v.get('rows'), list) and asked: v = compact_to_full(v, asked)
    rdims = (v.get('rows') or {}).get('dimensions') or []
    cdims = (v.get('columns') or {}).get('dimensions') or []
    rows = (v.get('rows') or {}).get('elements') or []
    cols = (v.get('columns') or {}).get('elements') or []
    povs = [(p.get('dimension'), (p.get('element') or {}).get('name')) for p in v.get('pov') or []]
    vals = v.get('values') or []
    cells = {}
    for i, r in enumerate(rows):
        for j, c in enumerate(cols):
            key = list(povs) + [(d, e.get('name')) for d, e in zip(rdims, r)] + [(d, e.get('name')) for d, e in zip(cdims, c)]
            try: val = vals[i][j]
            except (IndexError, TypeError): val = None
            cells[frozenset((d.lower(), str(n).lower()) for d, n in key)] = val
    subs = []
    if asked:
        got = {}
        for d, n in povs: got.setdefault(d.lower(), set()).add(str(n).lower())
        for d, lst in ((rdims, rows), (cdims, cols)):
            for r in lst:
                for dd, e in zip(d, r): got.setdefault(dd.lower(), set()).add(str(e.get('name')).lower())
        for part in ('pov', 'rows', 'columns'):
            for s in asked.get(part) or []:
                for e in s.get('elements') or []:
                    if str(e).lower() not in got.get(str(s.get('dimension')).lower(), set()):
                        subs.append((s.get('dimension'), e))
    return cells, subs, rdims + cdims + [d for d, _ in povs]


def lookup(cells, coord):
    """value of a coordinate {dim: element} in a cube_response() map, or None."""
    return cells.get(frozenset((str(d).lower(), str(e).lower()) for d, e in coord.items()))


def load_results(path_or_list, n=None):
    """the saved outputs of a PROBES run: a JSON list, a JSON {"id": output} dict, or a folder of <id>.json/.txt."""
    import os
    if isinstance(path_or_list, (list, dict)): return path_or_list
    if os.path.isdir(path_or_list):
        out = {}
        for f in sorted(os.listdir(path_or_list)):
            if f.endswith(('.json', '.txt')):
                out[os.path.splitext(f)[0]] = open(os.path.join(path_or_list, f), encoding='utf8').read()
        return out
    raw = open(path_or_list, encoding='utf8').read()
    try:
        return json.loads(raw)
    except ValueError:
        return [raw]


def shape_problem(x, asked=None):
    """why a saved cube output cannot be mapped (None = it can). Values sit by POSITION under the row and column names:
    an output with fewer (or more) value rows than row names, or a value row longer or shorter than the column names,
    puts numbers on the wrong rows (review 2026-12-02: two saved Finance outputs had 59 value rows for 60 row names and
    72 for 76 - cut when they were saved; every later row read its neighbour's value). A dropped attribute column (no
    column names, one value per row: the server's answer for a missing attribute) is no damage."""
    v = _load(x)
    if isinstance(v, str):
        m = re.search(r'\{.*\}', v, re.S)
        try: v = json.loads(m.group(0)) if m else {}
        except ValueError: return None
    if not isinstance(v, dict): return None
    if isinstance(v.get('rows'), list) and asked: v = compact_to_full(v, asked)
    rows = ((v.get('rows') or {}).get('elements') or []) if isinstance(v.get('rows'), dict) else []
    cols = ((v.get('columns') or {}).get('elements') or []) if isinstance(v.get('columns'), dict) else []
    vals = v.get('values') or []
    if not isinstance(vals, list): return 'its values are no list'
    if rows and len(vals) != len(rows): return '%d row names but %d value rows' % (len(rows), len(vals))
    if cols:
        bad = [i for i, r in enumerate(vals) if not isinstance(r, list) or len(r) != len(cols)]
        if bad: return 'value row %d holds %s values for %d column names' % (bad[0] + 1, len(vals[bad[0]]) if isinstance(vals[bad[0]], list) else 'no', len(cols))
    return None


def compact_to_full(d, args):
    """{"rows": [[names]], "columns": [[names]], "pov": {dim: name}, "values"} -> the server's JSON shape (dimension
    names from the request, element names and their ORDER from the saved output)."""
    rd = [r['dimension'] for r in args.get('rows') or []]
    cd = [c['dimension'] for c in args.get('columns') or []]
    pov = d.get('pov') if d.get('pov') is not None else {x['dimension']: x['elements'][0] for x in args.get('pov') or []}
    if isinstance(pov, list): pov = {x['dimension']: (x.get('element') or {}).get('name') for x in pov}
    one = lambda r: r if isinstance(r, list) else [r]
    return {'rows': {'dimensions': rd, 'elements': [[{'name': n} for n in one(r)] for r in d.get('rows') or []]},
            'columns': {'dimensions': cd, 'elements': [[{'name': n} for n in one(c)] for c in d.get('columns') or []]},
            'pov': [{'dimension': k, 'element': {'name': v}} for k, v in pov.items()], 'values': d.get('values') or []}


TOK = re.compile(r'field:\{a:\{|field:\{s:"((?:[^"\\]|\\.)*)"\}|field:\{d:(-?[\d.eE+]+)\}|field:\{\}|\}\}|\s+')


def _tree(text):
    """the field:{...} text of the schema tools -> nested lists (a:{...} = list, s: = str, d: = float, {} = None)."""
    root = []; stack = [root]; i = 0; n = len(text)
    while i < n:
        m = TOK.match(text, i)
        if not m: i += 1; continue
        t = m.group(0)
        if t.startswith('field:{a:{'):
            nl = []; stack[-1].append(nl); stack.append(nl)
        elif m.group(1) is not None: stack[-1].append(m.group(1))
        elif m.group(2) is not None: stack[-1].append(float(m.group(2)))
        elif t == 'field:{}': stack[-1].append(None)
        elif t == '}}' and len(stack) > 1: stack.pop()
        i = m.end()
    return root


def _hier_compact(v):
    """the short form {parent: {"children": [[child, weight], ...]}} (or "children": [names] with "weights": {child: w})
    -> the full form, parents and types filled in. A child without a weight is NOT assumed to add with +1: the
    consolidation keeps no "weights", and a bridge over it is refused (its signs would be guesses)."""
    out = {}
    for par, e in v.items():
        e = e if isinstance(e, dict) else {'children': e}
        kids, wts, known = [], dict(e.get('weights') or {}), 'weights' in e
        bad = set()
        for c in e.get('children') or []:
            nm = str(c[0]) if isinstance(c, (list, tuple)) and c else str(c)
            w = None
            if isinstance(c, (list, tuple)) and len(c) > 1:
                try: w = float(c[1]); known = True
                except (TypeError, ValueError): bad.add(nm)       # ["x", null] / ["x", "minus"]: no usable weight
            if nm in kids:                                       # listed twice: once, and two different weights = none
                if w is not None and nm in wts and abs(float(wts[nm]) - w) > 1e-12: bad.add(nm)
                continue
            kids.append(nm)
            if w is not None: wts[nm] = w
        for nm in bad: wts.pop(nm, None)
        full = dict(e, children=kids, parents=list(e.get('parents') or []), type=e.get('type') or ('consolidated' if kids else 'numeric'))
        full.pop('weights', None)
        if kids and known and all(k in wts for k in kids): full['weights'] = {k: float(wts[k]) for k in kids}
        out[str(par)] = full
    for par, e in list(out.items()):
        for k in e['children']:
            ch = out.setdefault(k, {'type': 'numeric', 'children': [], 'parents': [], 'weights': {}})
            if par not in ch['parents']: ch['parents'].append(par)
    for e in out.values():
        if not e['children']: e.setdefault('weights', {})
    return out


def hierarchy(x):
    """schema_DimensionListElements2 output -> {element: {"type", "children": [names], "parents": [names], "weights": {child: w}}}"""
    v = _load(x)
    if isinstance(v, dict): return _hier_compact(v)
    tree = _tree(str(v))
    res = {}
    for e in tree:
        if not isinstance(e, list) or len(e) < 3 or not isinstance(e[1], str): continue
        # [id, name, type, level, indent, depth, position, #children, #parents, children, parents]
        ch = e[9] if len(e) > 9 and isinstance(e[9], list) else []
        pa = e[10] if len(e) > 10 and isinstance(e[10], list) else []
        kids = [c[0] for c in ch if isinstance(c, list) and c and isinstance(c[0], str)]
        pars = [c[0] for c in pa if isinstance(c, list) and c and isinstance(c[0], str)]
        # a child entry is [name, type, id, weight] (live 2026-11-19, demo-model PnL Account: 200010 under Gross Profit = -1)
        wts = {c[0]: (c[3] if len(c) > 3 and isinstance(c[3], float) else 1.0) for c in ch if isinstance(c, list) and c and isinstance(c[0], str)}
        res[e[1]] = {'type': e[2], 'children': kids, 'parents': pars, 'weights': wts}
    return res


def split_batch(batch, out_dir):
    """3.0.0 (B14): ONE saved file for a whole probe batch - {"<probe id>": <its output, raw or compact>, ...} - written
    out as OUT_DIR/<id>.json, the files the scripts read (one Write for any number of probes). Returns the ids."""
    import os
    d = json.load(open(batch, encoding='utf8'))
    if not isinstance(d, dict): raise ValueError('a batch file is {"<probe id>": <output>, ...}')
    os.makedirs(out_dir, exist_ok=True)
    for k, v in d.items():
        if not re.fullmatch(r'[\w.-]+', str(k)): raise ValueError('"%s" is no probe id' % k)
        with open(os.path.join(out_dir, '%s.json' % k), 'w', encoding='utf8') as f:
            f.write(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
    return list(d)


if __name__ == '__main__':
    import sys
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == 'split':
        ids = split_batch(a[1], a[2])
        print('split: %d probe output(s) -> %s (%s)' % (len(ids), a[2], ', '.join(ids)))
        sys.exit(0)
    print('  python3 -I wss_mcp.py split BATCH.json OUT_DIR   # {"<probe id>": <output>, ...} -> OUT_DIR/<id>.json (one Write per batch)')
    sys.exit(0 if not a else 2)
