#!/usr/bin/env python3
"""Maintainers: build the certified empty report base (2.0.0, fix 3) - assets/base/Report_Base.wss.

  python3 -I wss_base.py [OUT.wss]        # default: ../assets/base/Report_Base.wss

The base is what every compiled report starts from instead of a whole skeleton: it keeps ONLY the package machinery
of Dashboard_Head_of_Sales.wss (styles in the Design tokens, the canvas conf element, the connection element, the
hidden-sheet list) and replaces everything else:
  sheets      Dashboard (the canvas, empty grid), Data (hidden: chart and table blocks, written by wss_compile.py),
              Parameter (hidden: machinery cells only)
  Parameter   C4 rngDB, C5 rngCube, C8 rngInitialPlanningYear =YEAR(TODAY()), C10 rngLanguage (login language,
              falls back to "~"), I21:I23 rngPrevYear / rngActualYear / rngPlanningYear (the Month ComboBox roots)
  names       exactly those seven; no #REF!, no external workbook, no skeleton leftovers
  variables   no saved session variables (the skeleton's varLegalEntity = 11 ... are gone)
  macros      none; the workbook open event is an empty setval list (wss_compile.py adds the filter defaults)
No component, no formula, no translation key and no dimension name of the skeleton survives. tests/test_compile.py
certifies it: wss_validate.py and wss_formula_test.py on the base and on a compiled report with every component.
"""
import html, json, os, re, shutil, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wss_ops as O  # noqa: E402

# skeleton style / chart colours outside the Design tokens -> the nearest token (base styles.xml and copied components)
TOKEN_MAP = {'094E8A': '20355F', '057ACE': '20355F', '3E9342': '16A34A', 'A5A5A5': '9CA3AF', 'B4C6E7': 'E9F3F7', 'C5E0B3': 'F0F0F0',
             'DFE3E8': 'E6E8EC', 'F22670': 'ED1979', 'F3F3F3': 'F2F2F2', 'DE3618': 'DC2626', '4FB83C': '16A34A', '3E8635': '16A34A',
             'BE0611': 'DC2626', 'BC7100': 'F59E0B', '22375E': '20355F', 'E5007E': 'ED1979', 'DBEEF3': 'E9F3F7', 'E8F1F5': 'E9F3F7'}
SRC = os.path.join(HERE, '..', 'assets', 'skeletons', 'Dashboard_Head_of_Sales.wss')
OUT = os.path.join(HERE, '..', 'assets', 'base', 'Report_Base.wss')
NAMES = [('rngDB', 'Parameter!$C$4'), ('rngCube', 'Parameter!$C$5'), ('rngInitialPlanningYear', 'Parameter!$C$8'),
         ('rngLanguage', 'Parameter!$C$10'), ('rngPrevYear', 'Parameter!$I$21'), ('rngActualYear', 'Parameter!$I$22'),
         ('rngPlanningYear', 'Parameter!$I$23')]
PARAM_CELLS = [('B4', 'Database'), ('C4', '="localhost/DATABASE"'), ('B5', 'Cube'), ('C5', '="CUBE"'),
               ('B8', 'Initial planning year'), ('C8', '=YEAR(TODAY())'),
               ('B10', 'Language'), ('C10', '=IF(ISERROR(PALO.EINDEX(rngDB,"#_Language",USERLOCALE(),"")),"~",USERLOCALE())'),
               ('H21', 'Previous year'), ('I21', '=""&(rngInitialPlanningYear-2)'),
               ('H22', 'Actual year'), ('I22', '=""&(rngInitialPlanningYear-1)'),
               ('H23', 'Planning year'), ('I23', '=""&rngInitialPlanningYear')]


def _cell(ref, v):
    if v.startswith('='):
        return '<c r="%s"><f>%s</f></c>' % (ref, html.escape(v[1:], quote=False))
    return '<c r="%s"><f>%s</f></c>' % (ref, html.escape('"%s"' % v.replace('"', '""'), quote=False))   # text as a formula, as wss_edit writes it


def sheet_xml(cells):
    rows = {}
    for ref, v in cells:
        r = int(re.match(r'[A-Z]+(\d+)', ref).group(1)); rows.setdefault(r, []).append(_cell(ref, v))
    body = ''.join('<row r="%d">%s</row>' % (r, ''.join(c)) for r, c in sorted(rows.items()))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="no" ?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheetPr filterMode="false"><pageSetUpPr fitToPage="false"/>'
            '</sheetPr><dimension ref="A1"/><sheetViews><sheetView tabSelected="false" workbookViewId="0"/></sheetViews>'
            '<sheetFormatPr defaultColWidth="9.140625" defaultRowHeight="15"/><sheetData>%s</sheetData></worksheet>' % body)


def build(out=OUT):
    import wss_edit, contextlib, io
    tmp = tempfile.mkdtemp()
    a, b_ = os.path.join(tmp, 'a.wss'), os.path.join(tmp, 'b.wss')
    z = zipfile.ZipFile(SRC)
    # 1) drop the content sheets and every component (machinery-safe operations, import-safe renumbering)
    import wss_layout as L
    bk = L.load_book(SRC)
    ops = ['--drop-sheet', 'Tabelle1', '--drop-sheet', 'Graphs', '--add-sheet', 'Data', '--rename-sheet', 'Sales Dahboard', 'Dashboard']
    for sn in ('Sales Dahboard', 'Parameter'):
        for _, p in bk['sheets'][sn].elements:
            if p.get('type') in ('conf',): continue
            nm = L.el_name(p)
            if nm: ops += ['--drop-element', sn, nm]
    ops += ['--font', 'Arial', 'Segoe UI', '--font', 'Inter', 'Segoe UI']
    for o_, n_ in TOKEN_MAP.items(): ops += ['--recolor', o_, n_]
    ops += ['--force']
    with contextlib.redirect_stdout(io.StringIO()): rc = wss_edit.main([SRC, a] + ops)
    # 2) machinery by hand: Parameter cells, names, macros, open event, empty canvas, connection placeholder
    bo = O.Book(a)
    par_part, par_emb = bo.sheets['Parameter']
    bo.f[par_part] = sheet_xml(PARAM_CELLS)
    bo.f[par_emb] = re.sub(r'<cell_attributes>.*?</cell_attributes>', '<cell_attributes/>', bo.f.get(par_emb, ''), flags=re.S)
    dash_part, dash_emb = bo.sheets['Dashboard']
    bo.f[dash_part] = sheet_xml([])
    data_part, _ = bo.sheets['Data']
    bo.f[data_part] = sheet_xml([])
    wb = bo.f['xl/workbook.xml']
    names = ''.join('<definedName name="%s">%s</definedName>' % (n, r) for n, r in NAMES)
    wb = re.sub(r'<definedNames>.*?</definedNames>|<definedNames/>', '<definedNames>%s</definedNames>' % names, wb, flags=re.S)
    bo.f['xl/workbook.xml'] = wb
    wp = 'xl/embeddings/embeddedObjectWorkbook.xml'; w = bo.f[wp]
    def keep(m):
        e = m.group(0)
        if 'macromdl' in e: return ''
        if 'wbaction' in e:
            ev = {"open": {"actions": [{"type": "setval", "ver": 4, "recalc": True, "values": [], "err_msg": False, "err_continue": True}]}, "ver": 1}
            return re.sub(r'(<wse_property key="events"><vt_value><vt_string>).*?(</vt_string>)',
                          lambda mm: mm.group(1) + html.escape(json.dumps(ev, separators=(',', ':')), quote=False) + mm.group(2), e, flags=re.S)
        if 'palo_pres' in e:
            return re.sub(r'(key="data"><vt_value><vt_string>).*?(</vt_string>)', lambda mm: mm.group(1) + '["localhost","DATABASE"]' + mm.group(2), e, flags=re.S)
        return e
    bo.f[wp] = re.sub(r'<worksheet_element>.*?</worksheet_element>', keep, w, flags=re.S)
    # the skeleton's saved session variables (varLegalEntity=11, varCustomer=All Customers ...) are leftovers too
    bo.f[wp] = re.sub(r'<variables>.*?</variables>', '<variables/>', bo.f[wp], flags=re.S)
    # canvas: an empty root (wss_edit --layout writes the tree), no skeleton visibility rules
    e = bo.f[dash_emb]
    e = re.sub(r'<wse_property key="visibility_[^"]*"><vt_value>.*?</vt_value></wse_property>', '', e, flags=re.S)
    grid = {"type": "root", "hgap": 0, "vgap": 0, "padding": "0px 0px 0px 0px", "align": "center", "backdropColor": "#F5F5F8",
            "bgcolor": "#F5F5F8", "wrap": True, "id": "", "maxWidth": 1400, "cells": []}
    e = re.sub(r'(<wse_property key="grid"><vt_value><vt_string>).*?(</vt_string>)',
               lambda mm: mm.group(1) + html.escape(json.dumps(grid, separators=(',', ':')), quote=False) + mm.group(2), e, flags=re.S)
    bo.f[dash_emb] = e
    # shared strings: drop the skeleton's (no cell refers to them any more)
    if 'xl/sharedStrings.xml' in bo.f:
        bo.f['xl/sharedStrings.xml'] = ('<?xml version="1.0" encoding="UTF-8" standalone="no" ?><sst xmlns="http://schemas.openxmlformats.org/'
                                        'spreadsheetml/2006/main" count="0" uniqueCount="0"/>')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    bo.save(out)
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] in ('-h', '--help'): print(__doc__); sys.exit(0)
    print('base -> %s' % build(a[0] if a else OUT))
