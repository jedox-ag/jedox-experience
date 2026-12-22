#!/usr/bin/env python3
"""Jedox Experience files: recognise a Sales Planning, P&L Planning or OPEX Planning workbook by its structure and write its Integrator build plan.

  python3 -I experience_files.py detect  "<file.xlsx>" [--company NAME]         # one JSON object on stdout
  python3 -I experience_files.py payload "<file.xlsx>" --out plan.json [--company NAME] [--database NAME] [--jedox-name NAME]

detect: "match": true only when every structural check passes (sheet, the 19 headers, row count, one parent per
element, unique names, Revenue = Volume x Price, the control totals). Otherwise "match": false with "reasons" - the
normal build path is used then. Names are never stored here: they are read from the file every time.
payload: the full Integrator project (components, configuration, load order) for that file, proven live 2026-12-11.
"""
import json, os, re, sys, unicodedata
from collections import Counter, OrderedDict, defaultdict

HEADERS = ['Month[DATE,yyyy-MM]', 'Version[B]', 'Legal Entity[B]', 'ID[ATTR,3,Product]', 'Product[3]', 'NameEN[ATTR,3,Product]',
           'Parent Product 2[2,Product]', 'ID[ATTR,2,Product]', 'NameEN[ATTR,2,Product]', 'Parent Product 1[1,Product]',
           'ID[ATTR,1,Product]', 'NameEN[ATTR,1,Product]', 'ID[ATTR,4,Customer]', 'Customer[4]', 'Parent Customer 3[3,Customer]',
           'Parent Customer 2[2,Customer]', 'Parent Customer 1[1,Customer]', 'SalesPlanningMeasure[B]', 'Value[MES]']
SHEET, ROWS = 'Sales', 16146
# control totals by role (the customisation changes names only, never a number)
CONTROL = {'revenue': {'Actual': 101448110.46, 'Budget': 114357440.47}, 'volume': {'Actual': 308850.0, 'Budget': 347333.0},
           'price': {'Actual': 854393.22, 'Budget': 934122.36}}
BAD = re.compile(r'[;"\'\[\]|\\]')


def clean_name(path):
    """The file name as the user has it: a chat upload can add '-<8 hex>' before the extension (2026-12-14)."""
    return re.sub(r'-[0-9a-f]{8}(?=\.xlsx$)', '', os.path.basename(path), flags=re.I)


def company_from_name(path):
    m = re.search(r'Sales Planning 2024-2026\s*-\s*(.+?)\.xlsx$', clean_name(path), re.I)
    return m.group(1).strip() if m else None


def db_token(company):
    t = unicodedata.normalize('NFKD', company).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9]', '', t)


def read(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    return wb, wb.sheetnames


def detect(path, company=None):
    R = OrderedDict(match=False, kind='sales', file=clean_name(path), reasons=[])
    try:
        wb, sheets = read(path)
    except Exception as e:
        R['reasons'].append('not readable: %s' % e); return R
    if SHEET not in sheets or len(sheets) != 1:
        R['reasons'].append('sheets %s, expected only "%s"' % (sheets, SHEET)); return R
    rows = list(wb[SHEET].iter_rows(values_only=True))
    if not rows or [str(c) if c is not None else '' for c in rows[0][:19]] != HEADERS or len(rows[0]) < 19:
        R['reasons'].append('headers differ from the Sales Planning layout'); return R
    data = [r[:19] for r in rows[1:] if any(c is not None for c in r[:19])]
    if len(data) != ROWS:
        R['reasons'].append('%d data rows, expected %d' % (len(data), ROWS))
    if any(c is None or str(c).strip() == '' for r in data for c in r):
        R['reasons'].append('empty cells in the data')
    S = lambda v: str(v).strip()
    par = defaultdict(set); idof = {}; name_ok = True
    le = Counter(); meas = []; ver = set(); months = defaultdict(set)
    cells = {}; dup = 0
    for r in data:
        m, v, e, pid, pc, pn, sc, sid, sn, gc, gid, gn, cid, cu, rg, co, ar, ms, val = [S(x) if i < 18 else x for i, x in enumerate(r)]
        le[e] += 1; ver.add(v); months[v].add(m)
        if ms not in meas: meas.append(ms)
        for child, parent, dim in ((pn, sn, 'P'), (sn, gn, 'P'), (gn, 'All Products', 'P'), (cu, rg, 'C'), (rg, co, 'C'), (co, ar, 'C'), (ar, 'All Customers', 'C')):
            par[(dim, child)].add(parent)
        for nm, code in ((pn, pid), (sn, sid), (gn, gid)):
            idof.setdefault(nm, set()).add(code)
        for nm in (e, pn, sn, gn, cu, rg, co, ar, ms):
            if BAD.search(nm) or nm[:1] in '=+-@' or nm.isdigit() or len(nm) > 80: name_ok = False
        if not re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])', m): R['reasons'].append('month %r is not yyyy-MM' % m); break
        k = (v, m, e, pn, cu, ms)
        if k in cells: dup += 1
        cells[k] = float(val)
    if not name_ok: R['reasons'].append('a name breaks the naming rules (; " \' [ ] | \\, leading = + - @, digits only)')
    multi = [k[1] for k, p in par.items() if len(p) > 1]
    if multi: R['reasons'].append('elements with two parents: %s' % multi[:5])
    if any(len(c) > 1 for c in idof.values()): R['reasons'].append('a product name carries two IDs')
    pnames = [k[1] for k in par if k[0] == 'P']; cnames = [k[1] for k in par if k[0] == 'C']
    if len(set(pnames) & set(cnames)) or 'All Products' in pnames or 'All Customers' in cnames:
        R['reasons'].append('a name is used in two places')
    if dup: R['reasons'].append('%d duplicate cube cells' % dup)
    if ver != {'Actual', 'Budget'}: R['reasons'].append('versions %s, expected Actual and Budget' % sorted(ver))
    if len(meas) != 3: R['reasons'].append('%d measures, expected 3' % len(meas))
    if R['reasons']: return R
    # roles: revenue = volume x price on every key
    keys = {k[:5] for k in cells}
    role = None
    for a in meas:
        for b in meas:
            c = [x for x in meas if x not in (a, b)]
            if a == b or len(c) != 1: continue
            c = c[0]
            ok = sum(1 for k in keys if abs(cells.get(k + (a,), 0) - cells.get(k + (b,), 0) * cells.get(k + (c,), 0)) <= 0.011 * max(1, abs(cells.get(k + (a,), 0))) + 0.05)
            if ok >= 0.99 * len(keys) and cells.get(next(iter(keys)) + (b,), 0) == int(cells.get(next(iter(keys)) + (b,), 0)):
                role = {'revenue': a, 'volume': b, 'price': c}
    if not role:
        R['reasons'].append('no measure equals the product of the other two'); return R
    tot = {r: {v: round(sum(x for k, x in cells.items() if k[0] == v and k[5] == role[r]), 2) for v in ('Actual', 'Budget')} for r in role}
    if any(abs(tot[r][v] - CONTROL[r][v]) > 0.02 for r in tot for v in tot[r]):
        R['reasons'].append('control totals differ from the Sales Planning file: %s' % tot); return R
    company = company or company_from_name(path)
    ents = sorted(le, key=lambda x: -le[x])
    rev_le = {e: {} for e in ents}
    for k, x in cells.items():
        if k[0] == 'Actual' and k[5] == role['revenue']:
            y = k[1][:4]; rev_le[k[2]][y] = round(rev_le[k[2]].get(y, 0) + x, 2)
    ar_ = {k[1] for k, p in par.items() if k[0] == 'C' and p == {'All Customers'}}
    co_ = {k[1] for k, p in par.items() if k[0] == 'C' and p <= ar_}
    rg_ = {k[1] for k, p in par.items() if k[0] == 'C' and p <= co_}
    cu_ = {k[1] for k, p in par.items() if k[0] == 'C' and p <= rg_}
    gr_ = {k[1] for k, p in par.items() if k[0] == 'P' and p == {'All Products'}}
    sg_ = {k[1] for k, p in par.items() if k[0] == 'P' and p <= gr_}
    pr_ = {k[1] for k, p in par.items() if k[0] == 'P' and p <= sg_}
    cust_per_country = Counter()
    for c in cu_:
        cust_per_country[list(par[('C', list(par[('C', c)])[0])])[0]] += 1
    R.update(match=True, company=company,
             database=('Sales_' + db_token(company)) if company else None,
             project=('Sales_' + db_token(company) + '_ETL') if company else None,
             jedox_file=clean_name(path), measures=role, rows=len(data),
             legal_entities=[{'name': e, 'rows': le[e]} for e in ents],
             customer_area=sorted(ar_), countries=[{'name': c, 'customers': n} for c, n in cust_per_country.most_common()],
             counts={'legal_entities': len(ents), 'areas': len(ar_), 'countries': len(co_), 'regions': len(rg_), 'customers': len(cu_),
                     'product_groups': len(gr_), 'product_subgroups': len(sg_), 'products': len(pr_)},
             product_groups=sorted(gr_), example_products=sorted(pr_)[:5], example_customers=sorted(cu_)[:5],
             months={v: [min(months[v]), max(months[v])] for v in sorted(months)},
             # 2026-12-14: the price at a total is revenue / volume (the cube rule cSales_Price_30_LR), never the sum of prices
             expected={'by_measure': dict({role[r]: tot[r] for r in ('revenue', 'volume')},
                                          **{role['price']: {v: round(tot['revenue'][v] / tot['volume'][v], 2) if tot['volume'].get(v) else 0
                                                             for v in tot['revenue']}}),
                       'revenue_actual_by_entity_year': rev_le})
    return R


def payload(path, out, company=None, jedox_name=None, database=None):
    d = detect(path, company)
    if database:
        d['database'], d['project'] = database, database + '_ETL'
    if not d['match']:
        print(json.dumps(d, indent=1)); sys.exit(2)
    if not d['database']:
        print('ERROR: no company name - pass --company'); sys.exit(2)
    P, DB, FILE = d['project'], d['database'], jedox_name or d['jedox_file']
    REV, VOL, PRICE = d['measures']['revenue'], d['measures']['volume'], d['measures']['price']
    SC = {"-self-closing": "true"}
    ref = lambda n: {"-nameref": n, **SC}
    const = lambda v: {"-constant": v, **SC}
    C = OrderedDict()
    def put(scope, name, typ, body, kind):
        C[f"{P}.{scope}.{name}"] = {kind: {"-name": name, "-type": typ, **body}}
    put("connections", "DB_00_OLAP", "JedoxOlap", {"host": "jedox-olap", "port": "80", "database": DB, "useLoginCred": "true", "ssl": "off"}, "connection")
    put("connections", "cSales_00_ExcelC", "ExcelFile", {"location": {"-type": "JedoxFiles", **SC}, "database": "//Default/Public Files/" + FILE, "directory": "false"}, "connection")
    alias = ["Month", "Version", "Legal Entity", "ProdID", "ProdCode", "ProdName", "SubCode", "SubID", "SubName", "GrpCode", "GrpID", "GrpName",
             "CustID", "Customer", "Region", "Country", "Area", "Measure", "Value"]
    put("extracts", "cSales_10_ExcE", "Excel", {"connection": ref("cSales_00_ExcelC"), "query": "%s!A1:S%d" % (SHEET, ROWS + 1), "header": "true", "firstRowType": "false",
        "alias_map": {"alias": [dict({"-name": a}, **({"-default": "0"} if a == "Value" else {}), **SC) for a in alias]}}, "extract")
    put("extracts", "dMonth_10_ECal", "Calendar", {"levels": {"level": [
        {"-type": "root", "pattern": "'All Months'", "attributes": {"attribute": [{"-name": "Name", "pattern": "'All Months'", "language": "en"}, {"-name": "Description", "pattern": "'All Months'", "language": "en"}]}},
        {"-type": "years", "pattern": "yyyy", "start": "2023", "end": "2029", "attributes": {"attribute": [{"-name": "Name", "pattern": "yyyy", "language": "en"}, {"-name": "Description", "pattern": "yyyy", "language": "en"}, {"-name": "PreviousYear", "pattern": "Oyyyy(-12)"}, {"-name": "NextYear", "pattern": "Oyyyy(12)"}, {"-name": "YearValue", "pattern": "y"}]}},
        {"-type": "quarters", "pattern": "yyyy-'Q'Q", "attributes": {"attribute": [{"-name": "Name", "pattern": "'Qtr 'Q", "language": "en"}, {"-name": "Description", "pattern": "'Quarter' Q yyyy", "language": "en"}, {"-name": "PreviousYear", "pattern": "Oyyyy(-12)-'Q'Q"}, {"-name": "NextYear", "pattern": "Oyyyy(12)-'Q'Q"}, {"-name": "QuarterValue", "pattern": "cQ"}]}},
        {"-type": "months", "pattern": "yyyy-MM", "attributes": {"attribute": [{"-name": "Name", "pattern": "MMM", "language": "en"}, {"-name": "Description", "pattern": "MMMM yyyy", "language": "en"}, {"-name": "PreviousMonth", "pattern": "Oyyyy(-1)-OMM(-1)"}, {"-name": "NextMonth", "pattern": "Oyyyy(1)-OMM(1)"}, {"-name": "PreviousYear", "pattern": "Oyyyy(-12)-OMM(-12)"}, {"-name": "NextYear", "pattern": "Oyyyy(12)-OMM(12)"}, {"-name": "MonthValue", "pattern": "cM"}]}}]}}, "extract")
    put("extracts", "dMonth_10_Dummy_CTree", "ConstantTree", {"data": {"header": {"value": [":level", ":element", ":nodetype", ":weight", "Name", "TimeAggregation"]}, "row": [{"value": ["1", "All Months", "C", "1", "All Months"]}, {"value": ["2", "~", "N", "1", "Not applicable", "Data Total Element"]}]}}, "extract")
    TEC = '{"LEVELTYPE":"YEAR-QUARTER-MONTH","STARTYEAR":2023,"ENDYEAR":2029,"FISCALYEARSTART":"January","ADDITIONALELEMENTYEAR":false,"ADDITIONALELEMENTMONTH":false,"OPENINGPERIOD":false,"DUMMYELEMENT":true,"SEPARATEHIERARCHIES":false,"CURRENTYEARHIERARCHIES":"000000","ROLLINGMONTHS":0}'
    put("extracts", "cDimension_TimeEditorConf_10_CT", "ConstantTable", {"data": {"header": {"value": ["#_#_DIMENSION__", "#_DIMENSION_", "#_LANGUAGE", "Value"]}, "row": [{"value": ["TimeEditorConf", "Month", "~", TEC]}, {"value": ["Type", "Month", "~", "Time"]}]}}, "extract")
    put("transforms", "dMonth_20_TJ", "TreeJoin", {"sources": {"source": [ref("dMonth_10_Dummy_CTree"), ref("dMonth_10_ECal")]}}, "transform")
    put("transforms", "dMonth_25_TRV", "TreeView", {"sources": {"source": ref("dMonth_20_TJ")}, "sorter": {"-sortPositions": "true", "-sortChildren": "false", "input": {"-nameref": ":level", "-order": "ascending", **SC}}}, "transform")
    put("extracts", "dVersion_10_CTree", "ConstantTree", {"data": {"header": {"value": [":level", ":element", ":nodetype", ":weight", "Name"]}, "row": [{"value": ["1", "Variance", "C", "1", "Variance"]}, {"value": ["2", "Actual", "N", "1", "Actual"]}, {"value": ["2", "Budget", "N", "-1", "Budget"]}]}}, "extract")
    def fh(name, levels, extra=None):
        lv = []
        for el, nm, idc in levels:
            at = [{"-name": "Name", "input": const(el) if nm is None else ref(nm)}]
            if extra: at.append({"-name": "ID", "input": const("") if idc is None else ref(idc)})
            lv.append({"input": const(el) if nm is None else ref(el), "attributes": {"attribute": at if len(at) > 1 else at[0]}})
        decl = [{"-name": "Name", "-type": "string", **SC}] + ([{"-name": "ID", "-type": "string", **SC}] if extra else [])
        put("transforms", name, "TreeFH", {"sources": {"source": ref("cSales_10_ExcE")}, "target": {"-type": "numeric", "levels": {"level": lv if len(lv) > 1 else lv[0]},
            "attributes": {"attribute": decl if len(decl) > 1 else decl[0]}}}, "transform")
    fh("dVersion_20_FH", [("Version", "Version", None)])
    put("transforms", "dVersion_25_TJ", "TreeJoin", {"sources": {"source": [ref("dVersion_10_CTree"), ref("dVersion_20_FH")]}}, "transform")
    fh("dLegalEntity_20_FH", [("All Legal Entities", None, None), ("Legal Entity", "Legal Entity", None)])
    fh("dProduct_20_FH", [("All Products", None, None), ("GrpName", "GrpName", "GrpID"), ("SubName", "SubName", "SubID"), ("ProdName", "ProdName", "ProdID")], extra=True)
    fh("dCustomer_20_FH", [("All Customers", None, None), ("Area", "Area", None), ("Country", "Country", None), ("Region", "Region", None), ("Customer", "Customer", None)])
    put("extracts", "dMeasure_10_CTree", "ConstantTree", {"data": {"header": {"value": [":level", ":element", ":nodetype", ":weight", "Name", "*Format", "*StyleClass", "*Style", "$Format", "$Style"]},
        "row": [{"value": ["1", REV, "N", "1", REV]}, {"value": ["1", VOL, "N", "1", VOL]}, {"value": ["1", PRICE, "N", "1", PRICE, "#,##0.00"]}]}}, "extract")
    M = "#_Sales Planning_measure_"
    put("extracts", "dMeasure_Format_10_ER", "Rule", {"mode": "manualDefinition", "rules": {"rule": [
        {"-comment": "element number format: *Format, else its style class", "-active": "true", "definition": f"['{M}':'$Format'] = IF(EXIST(['{M}':'*Format']), ['{M}':'*Format'], IF(EXIST(['{M}':'*StyleClass']), '#_#_STYLES'['#_STYLES':['{M}':'*StyleClass'], '#_#_STYLES_':'Format'], \"\"))"},
        {"-comment": "element style: its style class, then *Style", "-active": "true", "definition": f"['{M}':'$Style'] = CONCATENATE(IF(EXIST(['{M}':'*StyleClass']), '#_#_STYLES'['#_STYLES':['{M}':'*StyleClass'], '#_#_STYLES_':'Style'], \"\"), ['{M}':'*Style'])"}]}}, "extract")
    put("extracts", "cDimension_Type_10_CT", "ConstantTable", {"data": {"header": {"value": ["#_#_DIMENSION__", "#_DIMENSION_", "#_LANGUAGE", "Value"]}, "row": [{"value": ["Type", dd, "~", t]} for dd, t in [("Version", "Version"), ("Legal Entity", "Business"), ("Product", "Business"), ("Customer", "Business"), ("Sales Planning_measure", "Measure")]]}}, "extract")
    put("transforms", "cSales_25_FT", "FieldTransform", {"sources": {"source": ref("cSales_10_ExcE")}, "target": {"coordinates": {"coordinate": [{"-name": n, "input": ref(i)} for n, i in [("Version", "Version"), ("Month", "Month"), ("Legal Entity", "Legal Entity"), ("Product", "ProdName"), ("Customer", "Customer"), ("Sales Planning_measure", "Measure"), ("Value", "Value")]]}}}, "transform")
    def dl(name, src, dim, typ):
        put("loads", name, "Dimension", {"source": ref(src), "connection": ref("DB_00_OLAP"), "dimension": {"-name": dim, "-dimensionType": typ, "elements": {"-mode": "update", **SC}, "consolidations": {"-mode": "update", **SC}, "attributes": {"-mode": "update", **SC}}}, "load")
    def cl(name, src, cube):
        put("loads", name, "Cube", {"source": ref(src), "connection": ref("DB_00_OLAP"), "mode": "insert", "cube": {"-name": cube, "-cubeLayoutChangeMode": "none", **SC}}, "load")
    dl("dMonth_30_LD", "dMonth_25_TRV", "Month", "Time")
    cl("cDimension_TimeEditorConf_30_LD", "cDimension_TimeEditorConf_10_CT", "#_#_DIMENSION_")
    dl("dVersion_30_LD", "dVersion_25_TJ", "Version", "Version")
    dl("dLegalEntity_30_LD", "dLegalEntity_20_FH", "Legal Entity", "Business")
    dl("dProduct_30_LD", "dProduct_20_FH", "Product", "Business")
    dl("dCustomer_30_LD", "dCustomer_20_FH", "Customer", "Business")
    dl("dMeasure_30_LD", "dMeasure_10_CTree", "Sales Planning_measure", "Measure")
    put("loads", "dMeasure_Format_30_LR", "Rule", {"source": ref("dMeasure_Format_10_ER"), "connection": ref("DB_00_OLAP"), "cube": {"-name": "#_Sales Planning_measure", **SC}, "mode": "update"}, "load")
    cl("cDimension_Type_30_LD", "cDimension_Type_10_CT", "#_#_DIMENSION_")
    put("loads", "cSales_30_LD", "Cube", {"source": ref("cSales_25_FT"), "connection": ref("DB_00_OLAP"), "mode": "update", "cube": {"-name": "Sales Planning", "-splash": "disabled", "-cubeLayoutChangeMode": "none",
        "dimensions": {"dimension": [{"-name": x, "-input": x, **SC} for x in ["Version", "Month", "Legal Entity", "Product", "Customer", "Sales Planning_measure"]]}}, "bulksize": "100000"}, "load")
    # 2026-12-14 (Sales Overview build): without a rule Jedox ADDS the prices at every total (Actual all months read 854,393
    # instead of 328.47). Two cube rules, loaded after the data: the price variance is price minus price, and every
    # consolidated price is revenue / volume (base cells keep the loaded price).
    V_ = "Sales Planning_measure"
    put("extracts", "cSales_Price_10_ER", "Rule", {"mode": "manualDefinition", "rules": {"rule": [
        {"-comment": f"{PRICE} variance = the version's price minus the comparison's price (never the variance of the amounts divided)", "-active": "true",
         "definition": f"['Version':'Variance','{V_}':'{PRICE}'] = ['Version':'Actual'] - ['Version':'Budget']"},
        {"-comment": f"{PRICE} on totals = {REV} / {VOL} (a weighted average price; base cells keep the loaded price)", "-active": "true",
         "definition": f"['{V_}':'{PRICE}'] = C: ['{V_}':'{REV}'] / ['{V_}':'{VOL}']"}]}}, "extract")
    put("loads", "cSales_Price_30_LR", "Rule", {"source": ref("cSales_Price_10_ER"), "connection": ref("DB_00_OLAP"), "cube": {"-name": "Sales Planning", **SC}, "mode": "update"}, "load")
    order = ["dMonth_30_LD", "cDimension_TimeEditorConf_30_LD", "dVersion_30_LD", "dLegalEntity_30_LD", "dProduct_30_LD", "dCustomer_30_LD", "dMeasure_30_LD", "dMeasure_Format_30_LR", "cDimension_Type_30_LD", "cSales_30_LD", "cSales_Price_30_LR"]
    put("jobs", "cSales_sJob", "Standard", {"executions": {"execution": [{"-type": "load", "-nameref": n, **SC} for n in order]}}, "job")
    json.dump(C, open(out, "w"), ensure_ascii=False)
    print("PROJECT", P); print("DATABASE", DB); print("FILE //Default/Public Files/" + FILE)
    print("CREATE " + json.dumps([[k, list(v.values())[0]["-type"]] for k, v in C.items()]))
    print("PREVIEW %s.extracts.cSales_10_ExcE" % P)
    print("LOADS " + json.dumps(["%s.loads.%s" % (P, n) for n in order]))
    print("UPDATE %s (%d components, one etl_UpdateComponent with the file content)" % (out, len(C)))



# ============================================================ P&L Planning
PNL_SHEETS = ['PnL Data', 'Account Structure', 'Legal Entity']
PNL_HEAD = {'PnL Data': ['Version', 'Month', 'Legal Entity', 'Account', 'Value'],
            'Account Structure': ['Account', 'Name', 'Parent', 'Weight', 'Account Type'],
            'Legal Entity': ['Legal Entity', 'Name', 'Country']}
PNL_ROWS = {'PnL Data': 3312, 'Account Structure': 23, 'Legal Entity': 3}
PNL_CONTROL = {'Actual': 8332184968.50, 'Budget': 9312918493.00}
PNL_SUBTOTALS = ['Revenue', 'Cost of Sales', 'Gross Profit', 'Operating Expenses', 'EBITDA', 'EBIT', 'Profit before Tax']


def company_from_pnl(path):
    m = re.search(r'PnL Planning 2024-2026\s*-\s*(.+?)\.xlsx$', clean_name(path), re.I)
    return m.group(1).strip() if m else None


def detect_pnl(path, company=None):
    R = OrderedDict(match=False, kind='pnl', file=clean_name(path), reasons=[])
    try:
        wb, sheets = read(path)
    except Exception as e:
        R['reasons'].append('not readable: %s' % e); return R
    if sheets != PNL_SHEETS:
        R['reasons'].append('sheets %s, expected %s' % (sheets, PNL_SHEETS)); return R
    T = {}
    for sh in PNL_SHEETS:
        rows = [r for r in wb[sh].iter_rows(values_only=True) if any(c is not None for c in r)]
        if [str(c) if c is not None else '' for c in rows[0][:len(PNL_HEAD[sh])]] != PNL_HEAD[sh]:
            R['reasons'].append('headers of %s differ' % sh); return R
        T[sh] = [r[:len(PNL_HEAD[sh])] for r in rows[1:]]
        if len(T[sh]) != PNL_ROWS[sh]: R['reasons'].append('%s has %d rows, expected %d' % (sh, len(T[sh]), PNL_ROWS[sh]))
    if R['reasons']: return R
    S = lambda v: '' if v is None else str(v).strip()
    acc = OrderedDict((S(a), {'name': S(n), 'parent': S(p), 'weight': w, 'type': S(t)}) for a, n, p, w, t in T['Account Structure'])
    les = OrderedDict((S(c), {'name': S(n), 'country': S(k)}) for c, n, k in T['Legal Entity'])
    names = [v['name'] for v in acc.values()] + [v['name'] for v in les.values()]
    if len(set(v['name'] for v in acc.values())) != len(acc) or len(set(v['name'] for v in les.values())) != len(les):
        R['reasons'].append('names are not unique')
    if any(BAD.search(n) or n[:1] in '=+-@' or n.isdigit() or not n or len(n) > 80 for n in names) or 'All PnL Accounts' in names or 'All Legal Entities' in names:
        R['reasons'].append('a name breaks the naming rules')
    roots = [a for a, v in acc.items() if not v['parent']]
    if len(roots) != 1 or any(v['parent'] and v['parent'] not in acc for v in acc.values()):
        R['reasons'].append('the account tree is not one tree')
    if [v['name'] for a, v in acc.items() if v['type'] in ('Subtotal', 'Total')] != [n for n in ['Revenue', 'Cost of Sales', 'Gross Profit', 'Operating Expenses', 'EBITDA', 'EBIT', 'Profit before Tax']]:
        R['reasons'].append('the subtotals differ from the P&L Planning file')
    ver = set(); months = defaultdict(set); cells = {}; dup = 0
    for v, m, e, a, x in T['PnL Data']:
        v, m, e, a = S(v), S(m), S(e), S(a)
        ver.add(v); months[v].add(m)
        if e not in les or a not in acc: R['reasons'].append('data uses an unknown code %s / %s' % (e, a)); break
        if not re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])', m): R['reasons'].append('month %r is not yyyy-MM' % m); break
        k = (v, m, e, a)
        if k in cells: dup += 1
        cells[k] = float(x)
    if dup: R['reasons'].append('%d duplicate cube cells' % dup)
    if ver != {'Actual', 'Budget'}: R['reasons'].append('versions %s' % sorted(ver))
    if R['reasons']: return R
    tot = {v: round(sum(x for k, x in cells.items() if k[0] == v), 2) for v in ('Actual', 'Budget')}
    if any(abs(tot[v] - PNL_CONTROL[v]) > 0.02 for v in tot):
        R['reasons'].append('control totals differ from the P&L Planning file: %s' % tot); return R
    # roll-ups by weight
    kids = defaultdict(list)
    for a, v in acc.items():
        if v['parent']: kids[v['parent']].append(a)
    def val(a, f):
        if not kids[a]: return sum(x for k, x in cells.items() if k[3] == a and f(k))
        return sum(float(acc[c]['weight'] or 1) * val(c, f) for c in kids[a])
    company = company or company_from_pnl(path)
    sub = OrderedDict((acc[a]['name'], {vv: round(val(a, lambda k, vv=vv: k[0] == vv), 2) for vv in ('Actual', 'Budget')})
                      for a in acc if acc[a]['type'] in ('Subtotal', 'Total'))
    rev = [a for a in acc if acc[a]['name'] == 'Revenue'][0]; pbt = roots[0]
    by_le = OrderedDict((les[e]['name'], {y: {'Revenue': round(val(rev, lambda k, e=e, y=y: k[0] == 'Actual' and k[2] == e and k[1][:4] == y), 2),
                                             'Profit before Tax': round(val(pbt, lambda k, e=e, y=y: k[0] == 'Actual' and k[2] == e and k[1][:4] == y), 2)}
                                          for y in ('2024', '2025', '2026')}) for e in les)
    size = sorted(les, key=lambda e: -sum(x for k, x in cells.items() if k[0] == 'Actual' and k[2] == e and kids and k[3] in kids[rev]))
    tok = db_token(company) if company else None
    R.update(match=True, company=company, database=('PnL_' + tok) if tok else None, project=('PnL_' + tok + '_ETL') if tok else None,
             jedox_file=clean_name(path), rows=len(cells),
             legal_entities=[{'name': les[e]['name'], 'country': les[e]['country'], 'code': e} for e in size],
             revenue_lines=[acc[a]['name'] for a in kids[rev]],
             cost_of_sales_lines=[acc[a]['name'] for a in kids[[x for x in acc if acc[x]['name'] == 'Cost of Sales'][0]]],
             opex_lines=[acc[a]['name'] for a in kids[[x for x in acc if acc[x]['name'] == 'Operating Expenses'][0]]],
             counts={'accounts': len(acc), 'posting_accounts': sum(1 for a in acc if not kids[a]), 'subtotals': sum(1 for a in acc if kids[a]), 'legal_entities': len(les)},
             months={v: [min(months[v]), max(months[v])] for v in sorted(months)},
             expected={'by_subtotal': sub, 'actual_by_entity_year': by_le})
    return R


def payload_pnl(path, out, company=None, database=None):
    d = detect_pnl(path, company)
    if not d['match']:
        print(json.dumps(d, indent=1)); sys.exit(2)
    if database: d['database'], d['project'] = database, database + '_ETL'
    if not d['database']:
        print('ERROR: no company name - pass --company'); sys.exit(2)
    P, DB, FILE = d['project'], d['database'], d['jedox_file']
    SC = {"-self-closing": "true"}
    ref = lambda n: {"-nameref": n, **SC}
    const = lambda v: {"-constant": v, **SC}
    C = OrderedDict()
    def put(scope, name, typ, body, kind):
        C[f"{P}.{scope}.{name}"] = {kind: {"-name": name, "-type": typ, **body}}
    def alias(names, defaults={}):
        return {"alias": [dict({"-name": a}, **({"-default": defaults[a]} if a in defaults else {}), **SC) for a in names]}
    put("connections", "DB_00_OLAP", "JedoxOlap", {"host": "jedox-olap", "port": "80", "database": DB, "useLoginCred": "true", "ssl": "off"}, "connection")
    put("connections", "cPnL_00_ExcelC", "ExcelFile", {"location": {"-type": "JedoxFiles", **SC}, "database": "//Default/Public Files/" + FILE, "directory": "false"}, "connection")
    put("extracts", "cPnL_10_ExcE", "Excel", {"connection": ref("cPnL_00_ExcelC"), "query": "PnL Data!A1:E%d" % (PNL_ROWS['PnL Data'] + 1), "header": "true", "firstRowType": "false",
        "alias_map": alias(["Version", "Month", "LECode", "AccCode", "Value"], {"Value": "0"})}, "extract")
    put("extracts", "dAccount_10_ExcE", "Excel", {"connection": ref("cPnL_00_ExcelC"), "query": "Account Structure!A1:E%d" % (PNL_ROWS['Account Structure'] + 1), "header": "true", "firstRowType": "false",
        "alias_map": alias(["AccCode", "AccName", "ParentCode", "Weight", "Account Type"], {"Weight": "1"})}, "extract")
    put("extracts", "dLegalEntity_10_ExcE", "Excel", {"connection": ref("cPnL_00_ExcelC"), "query": "Legal Entity!A1:C%d" % (PNL_ROWS['Legal Entity'] + 1), "header": "true", "firstRowType": "false",
        "alias_map": alias(["LECode", "LEName", "Country"])}, "extract")
    # Month, Version, types - as the Sales build (proven 2026-12-11)
    put("extracts", "dMonth_10_ECal", "Calendar", {"levels": {"level": [
        {"-type": "root", "pattern": "'All Months'", "attributes": {"attribute": [{"-name": "Name", "pattern": "'All Months'", "language": "en"}, {"-name": "Description", "pattern": "'All Months'", "language": "en"}]}},
        {"-type": "years", "pattern": "yyyy", "start": "2023", "end": "2029", "attributes": {"attribute": [{"-name": "Name", "pattern": "yyyy", "language": "en"}, {"-name": "Description", "pattern": "yyyy", "language": "en"}, {"-name": "PreviousYear", "pattern": "Oyyyy(-12)"}, {"-name": "NextYear", "pattern": "Oyyyy(12)"}, {"-name": "YearValue", "pattern": "y"}]}},
        {"-type": "quarters", "pattern": "yyyy-'Q'Q", "attributes": {"attribute": [{"-name": "Name", "pattern": "'Qtr 'Q", "language": "en"}, {"-name": "Description", "pattern": "'Quarter' Q yyyy", "language": "en"}, {"-name": "PreviousYear", "pattern": "Oyyyy(-12)-'Q'Q"}, {"-name": "NextYear", "pattern": "Oyyyy(12)-'Q'Q"}, {"-name": "QuarterValue", "pattern": "cQ"}]}},
        {"-type": "months", "pattern": "yyyy-MM", "attributes": {"attribute": [{"-name": "Name", "pattern": "MMM", "language": "en"}, {"-name": "Description", "pattern": "MMMM yyyy", "language": "en"}, {"-name": "PreviousMonth", "pattern": "Oyyyy(-1)-OMM(-1)"}, {"-name": "NextMonth", "pattern": "Oyyyy(1)-OMM(1)"}, {"-name": "PreviousYear", "pattern": "Oyyyy(-12)-OMM(-12)"}, {"-name": "NextYear", "pattern": "Oyyyy(12)-OMM(12)"}, {"-name": "MonthValue", "pattern": "cM"}]}}]}}, "extract")
    put("extracts", "dMonth_10_Dummy_CTree", "ConstantTree", {"data": {"header": {"value": [":level", ":element", ":nodetype", ":weight", "Name", "TimeAggregation"]}, "row": [{"value": ["1", "All Months", "C", "1", "All Months"]}, {"value": ["2", "~", "N", "1", "Not applicable", "Data Total Element"]}]}}, "extract")
    TEC = '{"LEVELTYPE":"YEAR-QUARTER-MONTH","STARTYEAR":2023,"ENDYEAR":2029,"FISCALYEARSTART":"January","ADDITIONALELEMENTYEAR":false,"ADDITIONALELEMENTMONTH":false,"OPENINGPERIOD":false,"DUMMYELEMENT":true,"SEPARATEHIERARCHIES":false,"CURRENTYEARHIERARCHIES":"000000","ROLLINGMONTHS":0}'
    put("extracts", "cDimension_TimeEditorConf_10_CT", "ConstantTable", {"data": {"header": {"value": ["#_#_DIMENSION__", "#_DIMENSION_", "#_LANGUAGE", "Value"]}, "row": [{"value": ["TimeEditorConf", "Month", "~", TEC]}, {"value": ["Type", "Month", "~", "Time"]}]}}, "extract")
    put("transforms", "dMonth_20_TJ", "TreeJoin", {"sources": {"source": [ref("dMonth_10_Dummy_CTree"), ref("dMonth_10_ECal")]}}, "transform")
    put("transforms", "dMonth_25_TRV", "TreeView", {"sources": {"source": ref("dMonth_20_TJ")}, "sorter": {"-sortPositions": "true", "-sortChildren": "false", "input": {"-nameref": ":level", "-order": "ascending", **SC}}}, "transform")
    put("extracts", "dVersion_10_CTree", "ConstantTree", {"data": {"header": {"value": [":level", ":element", ":nodetype", ":weight", "Name"]}, "row": [{"value": ["1", "Variance", "C", "1", "Variance"]}, {"value": ["2", "Actual", "N", "1", "Actual"]}, {"value": ["2", "Budget", "N", "-1", "Budget"]}]}}, "extract")
    put("transforms", "dVersion_20_FH", "TreeFH", {"sources": {"source": ref("cPnL_10_ExcE")}, "target": {"-type": "numeric", "levels": {"level": {"input": ref("Version"), "attributes": {"attribute": {"-name": "Name", "input": ref("Version")}}}},
        "attributes": {"attribute": {"-name": "Name", "-type": "string", **SC}}}}, "transform")
    put("transforms", "dVersion_25_TJ", "TreeJoin", {"sources": {"source": [ref("dVersion_10_CTree"), ref("dVersion_20_FH")]}}, "transform")
    # Legal Entity: element = name, code in ID, Country
    put("transforms", "dLegalEntity_20_FH", "TreeFH", {"sources": {"source": ref("dLegalEntity_10_ExcE")}, "target": {"-type": "numeric", "levels": {"level": [
        {"input": const("All Legal Entities"), "attributes": {"attribute": [{"-name": "Name", "input": const("All Legal Entities")}, {"-name": "ID", "input": const("")}, {"-name": "Country", "input": const("")}]}},
        {"input": ref("LEName"), "attributes": {"attribute": [{"-name": "Name", "input": ref("LEName")}, {"-name": "ID", "input": ref("LECode")}, {"-name": "Country", "input": ref("Country")}]}}]},
        "attributes": {"attribute": [{"-name": n, "-type": "string", **SC} for n in ("Name", "ID", "Country")]}}}, "transform")
    # PnL Account: parent-child with names, the code in ID; the top line hangs under All PnL Accounts
    put("transforms", "dAccount_20_FT", "FieldTransform", {"sources": {"source": ref("dAccount_10_ExcE")}, "functions": {"function": [
        {"-name": "fnParent", "-type": "Lookup", "inputs": {"input": ref("ParentCode")}, "parameters": {"source": "dAccount_10_ExcE", "from": "AccCode", "to": "AccName", "default": "All PnL Accounts"}}]},
        "target": {"coordinates": {"coordinate": [{"-name": "Parent", "input": ref("fnParent")}, {"-name": "Account", "input": ref("AccName")}, {"-name": "Weight", "input": ref("Weight")},
                                                  {"-name": "ID", "input": ref("AccCode")}, {"-name": "Account Type", "input": ref("Account Type")}]}}}, "transform")
    put("transforms", "dAccount_25_TPC", "TreePC", {"sources": {"source": ref("dAccount_20_FT")}, "target": {"parent": {"input": ref("Parent")}, "child": {"input": ref("Account")}, "weight": {"input": ref("Weight")},
        "attributes": {"attribute": [{"-name": "Name", "-type": "string", "input": ref("Account")}, {"-name": "ID", "-type": "string", "input": ref("ID")}, {"-name": "Account Type", "-type": "string", "input": ref("Account Type")}]}}}, "transform")
    # the top element with its Name (a tree from parent-child rows creates it without attributes) - proven 2026-12-11
    put("extracts", "dAccount_10_Root_CTree", "ConstantTree", {"data": {"header": {"value": [":level", ":element", ":nodetype", ":weight", "Name"]}, "row": {"value": ["1", "All PnL Accounts", "C", "1", "All PnL Accounts"]}}}, "extract")
    put("transforms", "dAccount_28_TJ", "TreeJoin", {"sources": {"source": [ref("dAccount_10_Root_CTree"), ref("dAccount_25_TPC")]}}, "transform")
    put("extracts", "dMeasure_10_CTree", "ConstantTree", {"data": {"header": {"value": [":level", ":element", ":nodetype", ":weight", "Name"]}, "row": {"value": ["1", "Input", "N", "1", "Input"]}}}, "extract")
    put("extracts", "cDimension_Type_10_CT", "ConstantTable", {"data": {"header": {"value": ["#_#_DIMENSION__", "#_DIMENSION_", "#_LANGUAGE", "Value"]}, "row": [{"value": ["Type", dd, "~", t]} for dd, t in [("Version", "Version"), ("Legal Entity", "Business"), ("PnL Account", "Account"), ("Profit and Loss_measure", "Measure")]]}}, "extract")
    put("transforms", "cPnL_25_FT", "FieldTransform", {"sources": {"source": ref("cPnL_10_ExcE")}, "functions": {"function": [
        {"-name": "fnLE", "-type": "Lookup", "inputs": {"input": ref("LECode")}, "parameters": {"source": "dLegalEntity_10_ExcE", "from": "LECode", "to": "LEName", "default": "#UNMAPPED"}},
        {"-name": "fnAccount", "-type": "Lookup", "inputs": {"input": ref("AccCode")}, "parameters": {"source": "dAccount_10_ExcE", "from": "AccCode", "to": "AccName", "default": "#UNMAPPED"}}]},
        "target": {"coordinates": {"coordinate": [{"-name": "Version", "input": ref("Version")}, {"-name": "Month", "input": ref("Month")}, {"-name": "Legal Entity", "input": ref("fnLE")},
                                                  {"-name": "PnL Account", "input": ref("fnAccount")}, {"-name": "Profit and Loss_measure", "input": const("Input")}, {"-name": "Value", "input": ref("Value")}]}}}, "transform")
    def dl(name, src, dim, typ):
        put("loads", name, "Dimension", {"source": ref(src), "connection": ref("DB_00_OLAP"), "dimension": {"-name": dim, "-dimensionType": typ, "elements": {"-mode": "update", **SC}, "consolidations": {"-mode": "update", **SC}, "attributes": {"-mode": "update", **SC}}}, "load")
    def cl(name, src, cube):
        put("loads", name, "Cube", {"source": ref(src), "connection": ref("DB_00_OLAP"), "mode": "insert", "cube": {"-name": cube, "-cubeLayoutChangeMode": "none", **SC}}, "load")
    dl("dMonth_30_LD", "dMonth_25_TRV", "Month", "Time")
    cl("cDimension_TimeEditorConf_30_LD", "cDimension_TimeEditorConf_10_CT", "#_#_DIMENSION_")
    dl("dVersion_30_LD", "dVersion_25_TJ", "Version", "Version")
    dl("dLegalEntity_30_LD", "dLegalEntity_20_FH", "Legal Entity", "Business")
    dl("dAccount_30_LD", "dAccount_28_TJ", "PnL Account", "Account")
    dl("dMeasure_30_LD", "dMeasure_10_CTree", "Profit and Loss_measure", "Measure")
    cl("cDimension_Type_30_LD", "cDimension_Type_10_CT", "#_#_DIMENSION_")
    put("loads", "cPnL_30_LD", "Cube", {"source": ref("cPnL_25_FT"), "connection": ref("DB_00_OLAP"), "mode": "update", "cube": {"-name": "Profit and Loss", "-splash": "disabled", "-cubeLayoutChangeMode": "none",
        "dimensions": {"dimension": [{"-name": x, "-input": x, **SC} for x in ["Version", "Month", "Legal Entity", "PnL Account", "Profit and Loss_measure"]]}}, "bulksize": "100000"}, "load")
    order = ["dMonth_30_LD", "cDimension_TimeEditorConf_30_LD", "dVersion_30_LD", "dLegalEntity_30_LD", "dAccount_30_LD", "dMeasure_30_LD", "cDimension_Type_30_LD", "cPnL_30_LD"]
    put("jobs", "cPnL_sJob", "Standard", {"executions": {"execution": [{"-type": "load", "-nameref": n, **SC} for n in order]}}, "job")
    json.dump(C, open(out, "w"), ensure_ascii=False)
    print("PROJECT", P); print("DATABASE", DB); print("FILE //Default/Public Files/" + FILE)
    print("CREATE " + json.dumps([[k, list(v.values())[0]["-type"]] for k, v in C.items()]))
    print("PREVIEW %s.transforms.cPnL_25_FT" % P)
    print("LOADS " + json.dumps(["%s.loads.%s" % (P, n) for n in order]))
    print("UPDATE %s (%d components, one etl_UpdateComponent with the file content)" % (out, len(C)))


# ============================================================ OPEX Planning
OPEX_SHEET, OPEX_ROWS = 'Source Export', 6846
OPEX_HEAD = ['Booking Reference[DRILL]', 'Month[DATE,yyyy-MM]', 'Version[B]', 'User[DRILL]', 'Costelement[3]', 'Name_en[ATTR,3,Costelement]',
             'Costelement[2]', 'Costelement[1]', 'Costcentergroup[1]', 'Costcenter[1]', 'Name_en[1,CostcenterName]', 'Booking text[DRILL]', 'Value[MES]']
OPEX_CONTROL = {'Actual': 17986365.0, 'Budget': 21198410.0}


def company_from_opex(path):
    m = re.search(r'OPEX Planning 2025-2026\s*-\s*(.+?)\.xlsx$', clean_name(path), re.I)
    return m.group(1).strip() if m else None


def detect_opex(path, company=None):
    R = OrderedDict(match=False, kind='opex', file=clean_name(path), reasons=[])
    try:
        wb, sheets = read(path)
    except Exception as e:
        R['reasons'].append('not readable: %s' % e); return R
    if sheets != [OPEX_SHEET]:
        R['reasons'].append('sheets %s, expected only "%s"' % (sheets, OPEX_SHEET)); return R
    rows = [r for r in wb[OPEX_SHEET].iter_rows(values_only=True) if any(c is not None for c in r)]
    if [str(c) if c is not None else '' for c in rows[0][:13]] != OPEX_HEAD:
        R['reasons'].append('headers differ from the OPEX Planning layout'); return R
    data = [r[:13] for r in rows[1:]]
    if len(data) != OPEX_ROWS: R['reasons'].append('%d data rows, expected %d' % (len(data), OPEX_ROWS))
    if any(c is None or str(c).strip() == '' for r in data for c in r): R['reasons'].append('empty cells in the data')
    if R['reasons']: return R
    S = lambda v: str(v).strip()
    par = defaultdict(set); code = defaultdict(set); ver = set(); months = defaultdict(set); name_ok = True
    tot = defaultdict(float); by_year = defaultdict(float); by_group = defaultdict(float); by_total = defaultdict(float)
    for ref, m, v, u, cec, cen, ces, cet, ccg, ccc, ccn, txt, val in data:
        m, v, cen, ces, cet, ccg, ccn = S(m), S(v), S(cen), S(ces), S(cet), S(ccg), S(ccn)
        ver.add(v); months[v].add(m)
        if not re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])', m): R['reasons'].append('month %r is not yyyy-MM' % m); break
        for child, parent, dim in ((cen, ces, 'T'), (ces, cet, 'T'), (cet, 'All Cost Types', 'T'), (ccn, ccg, 'C'), (ccg, 'All Cost Centers', 'C')):
            par[(dim, child)].add(parent)
        code[('T', cen)].add(S(cec)); code[('C', ccn)].add(S(ccc))
        for nm in (cen, ces, cet, ccg, ccn):
            if BAD.search(nm) or nm[:1] in '=+-@' or nm.isdigit() or len(nm) > 80: name_ok = False
        x = float(val); tot[v] += x; by_year[(v, m[:4])] += x; by_group[(v, ccg)] += x; by_total[(v, cet)] += x
    if not name_ok: R['reasons'].append('a name breaks the naming rules')
    if any(len(p) > 1 for p in par.values()): R['reasons'].append('an element has two parents')
    if any(len(c) > 1 for c in code.values()): R['reasons'].append('a name carries two codes')
    tn = [k[1] for k in par if k[0] == 'T']; cn = [k[1] for k in par if k[0] == 'C']
    if set(tn) & set(cn) or 'All Cost Types' in tn or 'All Cost Centers' in cn: R['reasons'].append('a name is used in two places')
    if ver != {'Actual', 'Budget'}: R['reasons'].append('versions %s' % sorted(ver))
    if R['reasons']: return R
    if any(abs(round(tot[v], 2) - OPEX_CONTROL[v]) > 0.02 for v in OPEX_CONTROL):
        R['reasons'].append('control totals differ from the OPEX Planning file: %s' % dict(tot)); return R
    company = company or company_from_opex(path)
    tok = db_token(company) if company else None
    groups = [k[1] for k, p in par.items() if k[0] == 'C' and p == {'All Cost Centers'}]
    ccs = OrderedDict((g, [k[1] for k, p in par.items() if k[0] == 'C' and p == {g}]) for g in groups)
    totals = [k[1] for k, p in par.items() if k[0] == 'T' and p == {'All Cost Types'}]
    subs = OrderedDict((t, [k[1] for k, p in par.items() if k[0] == 'T' and p == {t}]) for t in totals)
    n_el = sum(1 for k, p in par.items() if k[0] == 'T' and list(p)[0] not in totals and list(p)[0] != 'All Cost Types')
    R.update(match=True, company=company, database=('OPEX_' + tok) if tok else None, project=('OPEX_' + tok + '_ETL') if tok else None,
             jedox_file=clean_name(path), rows=len(data),
             cost_center_groups=[{'name': g, 'cost_centers': ccs[g]} for g in groups],
             cost_type_totals=[{'name': t, 'subgroups': subs[t]} for t in totals],
             counts={'cost_center_groups': len(groups), 'cost_centers': sum(len(v) for v in ccs.values()), 'cost_type_totals': len(totals),
                     'cost_subgroups': sum(len(v) for v in subs.values()), 'cost_elements': n_el},
             months={v: [min(months[v]), max(months[v])] for v in sorted(months)},
             expected={'by_version': {v: round(tot[v], 2) for v in ('Actual', 'Budget')},
                       'by_year': {y: {v: round(by_year[(v, y)], 2) for v in ('Actual', 'Budget')} for y in sorted({k[1] for k in by_year})},
                       'by_cost_center_group': {g: {v: round(by_group[(v, g)], 2) for v in ('Actual', 'Budget')} for g in groups},
                       'by_cost_type_total': {t: {v: round(by_total[(v, t)], 2) for v in ('Actual', 'Budget')} for t in totals}})
    return R


def payload_opex(path, out, company=None, database=None):
    d = detect_opex(path, company)
    if not d['match']:
        print(json.dumps(d, indent=1)); sys.exit(2)
    if database: d['database'], d['project'] = database, database + '_ETL'
    if not d['database']:
        print('ERROR: no company name - pass --company'); sys.exit(2)
    P, DB, FILE = d['project'], d['database'], d['jedox_file']
    SC = {"-self-closing": "true"}
    ref = lambda n: {"-nameref": n, **SC}
    const = lambda v: {"-constant": v, **SC}
    C = OrderedDict()
    def put(scope, name, typ, body, kind):
        C[f"{P}.{scope}.{name}"] = {kind: {"-name": name, "-type": typ, **body}}
    put("connections", "DB_00_OLAP", "JedoxOlap", {"host": "jedox-olap", "port": "80", "database": DB, "useLoginCred": "true", "ssl": "off"}, "connection")
    put("connections", "cOPEX_00_ExcelC", "ExcelFile", {"location": {"-type": "JedoxFiles", **SC}, "database": "//Default/Public Files/" + FILE, "directory": "false"}, "connection")
    alias = ["BookingRef", "Month", "Version", "User", "CECode", "CEName", "CESub", "CETotal", "CCGroup", "CCCode", "CCName", "BookingText", "Value"]
    put("extracts", "cOPEX_10_ExcE", "Excel", {"connection": ref("cOPEX_00_ExcelC"), "query": "%s!A1:M%d" % (OPEX_SHEET, OPEX_ROWS + 1), "header": "true", "firstRowType": "false",
        "alias_map": {"alias": [dict({"-name": a}, **({"-default": "0"} if a == "Value" else {}), **SC) for a in alias]}}, "extract")
    put("extracts", "dMonth_10_ECal", "Calendar", {"levels": {"level": [
        {"-type": "root", "pattern": "'All Months'", "attributes": {"attribute": [{"-name": "Name", "pattern": "'All Months'", "language": "en"}, {"-name": "Description", "pattern": "'All Months'", "language": "en"}]}},
        {"-type": "years", "pattern": "yyyy", "start": "2024", "end": "2029", "attributes": {"attribute": [{"-name": "Name", "pattern": "yyyy", "language": "en"}, {"-name": "Description", "pattern": "yyyy", "language": "en"}, {"-name": "PreviousYear", "pattern": "Oyyyy(-12)"}, {"-name": "NextYear", "pattern": "Oyyyy(12)"}, {"-name": "YearValue", "pattern": "y"}]}},
        {"-type": "quarters", "pattern": "yyyy-'Q'Q", "attributes": {"attribute": [{"-name": "Name", "pattern": "'Qtr 'Q", "language": "en"}, {"-name": "Description", "pattern": "'Quarter' Q yyyy", "language": "en"}, {"-name": "PreviousYear", "pattern": "Oyyyy(-12)-'Q'Q"}, {"-name": "NextYear", "pattern": "Oyyyy(12)-'Q'Q"}, {"-name": "QuarterValue", "pattern": "cQ"}]}},
        {"-type": "months", "pattern": "yyyy-MM", "attributes": {"attribute": [{"-name": "Name", "pattern": "MMM", "language": "en"}, {"-name": "Description", "pattern": "MMMM yyyy", "language": "en"}, {"-name": "PreviousMonth", "pattern": "Oyyyy(-1)-OMM(-1)"}, {"-name": "NextMonth", "pattern": "Oyyyy(1)-OMM(1)"}, {"-name": "PreviousYear", "pattern": "Oyyyy(-12)-OMM(-12)"}, {"-name": "NextYear", "pattern": "Oyyyy(12)-OMM(12)"}, {"-name": "MonthValue", "pattern": "cM"}]}}]}}, "extract")
    put("extracts", "dMonth_10_Dummy_CTree", "ConstantTree", {"data": {"header": {"value": [":level", ":element", ":nodetype", ":weight", "Name", "TimeAggregation"]}, "row": [{"value": ["1", "All Months", "C", "1", "All Months"]}, {"value": ["2", "~", "N", "1", "Not applicable", "Data Total Element"]}]}}, "extract")
    TEC = '{"LEVELTYPE":"YEAR-QUARTER-MONTH","STARTYEAR":2024,"ENDYEAR":2029,"FISCALYEARSTART":"January","ADDITIONALELEMENTYEAR":false,"ADDITIONALELEMENTMONTH":false,"OPENINGPERIOD":false,"DUMMYELEMENT":true,"SEPARATEHIERARCHIES":false,"CURRENTYEARHIERARCHIES":"000000","ROLLINGMONTHS":0}'
    put("extracts", "cDimension_TimeEditorConf_10_CT", "ConstantTable", {"data": {"header": {"value": ["#_#_DIMENSION__", "#_DIMENSION_", "#_LANGUAGE", "Value"]}, "row": [{"value": ["TimeEditorConf", "Month", "~", TEC]}, {"value": ["Type", "Month", "~", "Time"]}]}}, "extract")
    put("transforms", "dMonth_20_TJ", "TreeJoin", {"sources": {"source": [ref("dMonth_10_Dummy_CTree"), ref("dMonth_10_ECal")]}}, "transform")
    put("transforms", "dMonth_25_TRV", "TreeView", {"sources": {"source": ref("dMonth_20_TJ")}, "sorter": {"-sortPositions": "true", "-sortChildren": "false", "input": {"-nameref": ":level", "-order": "ascending", **SC}}}, "transform")
    put("extracts", "dVersion_10_CTree", "ConstantTree", {"data": {"header": {"value": [":level", ":element", ":nodetype", ":weight", "Name"]}, "row": [{"value": ["1", "Variance", "C", "1", "Variance"]}, {"value": ["2", "Actual", "N", "1", "Actual"]}, {"value": ["2", "Budget", "N", "-1", "Budget"]}]}}, "extract")
    put("transforms", "dVersion_20_FH", "TreeFH", {"sources": {"source": ref("cOPEX_10_ExcE")}, "target": {"-type": "numeric", "levels": {"level": {"input": ref("Version"), "attributes": {"attribute": {"-name": "Name", "input": ref("Version")}}}},
        "attributes": {"attribute": {"-name": "Name", "-type": "string", **SC}}}}, "transform")
    put("transforms", "dVersion_25_TJ", "TreeJoin", {"sources": {"source": [ref("dVersion_10_CTree"), ref("dVersion_20_FH")]}}, "transform")
    def fh(name, levels):
        lv = [{"input": const(e) if n is None else ref(e), "attributes": {"attribute": [{"-name": "Name", "input": const(e) if n is None else ref(n)}, {"-name": "ID", "input": const("") if i is None else ref(i)}]}} for e, n, i in levels]
        put("transforms", name, "TreeFH", {"sources": {"source": ref("cOPEX_10_ExcE")}, "target": {"-type": "numeric", "levels": {"level": lv},
            "attributes": {"attribute": [{"-name": "Name", "-type": "string", **SC}, {"-name": "ID", "-type": "string", **SC}]}}}, "transform")
    fh("dCostCenter_20_FH", [("All Cost Centers", None, None), ("CCGroup", "CCGroup", None), ("CCName", "CCName", "CCCode")])
    fh("dCostType_20_FH", [("All Cost Types", None, None), ("CETotal", "CETotal", None), ("CESub", "CESub", None), ("CEName", "CEName", "CECode")])
    put("extracts", "dMeasure_10_CTree", "ConstantTree", {"data": {"header": {"value": [":level", ":element", ":nodetype", ":weight", "Name"]}, "row": {"value": ["1", "Input", "N", "1", "Input"]}}}, "extract")
    put("extracts", "cDimension_Type_10_CT", "ConstantTable", {"data": {"header": {"value": ["#_#_DIMENSION__", "#_DIMENSION_", "#_LANGUAGE", "Value"]}, "row": [{"value": ["Type", dd, "~", t]} for dd, t in [("Version", "Version"), ("Cost Center", "Business"), ("Cost Type", "Account"), ("Cost Center_measure", "Measure")]]}}, "extract")
    put("transforms", "cOPEX_25_FT", "FieldTransform", {"sources": {"source": ref("cOPEX_10_ExcE")}, "target": {"coordinates": {"coordinate": [
        {"-name": "Version", "input": ref("Version")}, {"-name": "Month", "input": ref("Month")}, {"-name": "Cost Center", "input": ref("CCName")}, {"-name": "Cost Type", "input": ref("CEName")},
        {"-name": "Cost Center_measure", "input": const("Input")}, {"-name": "Booking Reference", "input": ref("BookingRef")}, {"-name": "User", "input": ref("User")},
        {"-name": "Booking Text", "input": ref("BookingText")}, {"-name": "Value", "input": ref("Value")}]}}}, "transform")
    def dl(name, src, dim, typ):
        put("loads", name, "Dimension", {"source": ref(src), "connection": ref("DB_00_OLAP"), "dimension": {"-name": dim, "-dimensionType": typ, "elements": {"-mode": "update", **SC}, "consolidations": {"-mode": "update", **SC}, "attributes": {"-mode": "update", **SC}}}, "load")
    def cl(name, src, cube):
        put("loads", name, "Cube", {"source": ref(src), "connection": ref("DB_00_OLAP"), "mode": "insert", "cube": {"-name": cube, "-cubeLayoutChangeMode": "none", **SC}}, "load")
    dl("dMonth_30_LD", "dMonth_25_TRV", "Month", "Time")
    cl("cDimension_TimeEditorConf_30_LD", "cDimension_TimeEditorConf_10_CT", "#_#_DIMENSION_")
    dl("dVersion_30_LD", "dVersion_25_TJ", "Version", "Version")
    dl("dCostCenter_30_LD", "dCostCenter_20_FH", "Cost Center", "Business")
    dl("dCostType_30_LD", "dCostType_20_FH", "Cost Type", "Account")
    dl("dMeasure_30_LD", "dMeasure_10_CTree", "Cost Center_measure", "Measure")
    cl("cDimension_Type_30_LD", "cDimension_Type_10_CT", "#_#_DIMENSION_")
    put("loads", "cOPEX_30_LD", "Cube", {"source": ref("cOPEX_25_FT"), "connection": ref("DB_00_OLAP"), "mode": "update", "cube": {"-name": "Cost Center", "-splash": "disabled", "-cubeLayoutChangeMode": "none",
        "dimensions": {"dimension": [{"-name": x, "-input": x, **SC} for x in ["Version", "Month", "Cost Center", "Cost Type", "Cost Center_measure"]]}, "drillthrough": {"-drilltype": "persisted", **SC}}, "bulksize": "100000"}, "load")
    order = ["dMonth_30_LD", "cDimension_TimeEditorConf_30_LD", "dVersion_30_LD", "dCostCenter_30_LD", "dCostType_30_LD", "dMeasure_30_LD", "cDimension_Type_30_LD", "cOPEX_30_LD"]
    put("jobs", "cOPEX_sJob", "Standard", {"executions": {"execution": [{"-type": "load", "-nameref": n, **SC} for n in order]}}, "job")
    json.dump(C, open(out, "w"), ensure_ascii=False)
    print("PROJECT", P); print("DATABASE", DB); print("FILE //Default/Public Files/" + FILE)
    print("CREATE " + json.dumps([[k, list(v.values())[0]["-type"]] for k, v in C.items()]))
    print("PREVIEW %s.transforms.cOPEX_25_FT" % P)
    print("LOADS " + json.dumps(["%s.loads.%s" % (P, n) for n in order]))
    print("UPDATE %s (%d components, one etl_UpdateComponent with the file content)" % (out, len(C)))

def detect_any(path, company=None):
    """the first kind whose structure matches; else the Sales answer with its reasons (and the P&L reasons)."""
    a = detect(path, company)
    if a['match']: return a
    b = detect_pnl(path, company)
    if b['match']: return b
    c = detect_opex(path, company)
    if c['match']: return c
    a['reasons'] = a['reasons'] + ['P&L: ' + r for r in b['reasons']] + ['OPEX: ' + r for r in c['reasons']]; a['kind'] = None
    return a


if __name__ == '__main__':
    a = sys.argv[1:]
    def opt(n):
        return a[a.index(n) + 1] if n in a else None
    if len(a) >= 2 and a[0] == 'detect':
        print(json.dumps(detect_any(a[1], opt('--company')), ensure_ascii=False, indent=1))
    elif len(a) >= 2 and a[0] == 'payload' and opt('--out'):
        kind = detect_any(a[1], opt('--company'))['kind']
        if kind == 'pnl': payload_pnl(a[1], opt('--out'), opt('--company'), opt('--database'))
        elif kind == 'opex': payload_opex(a[1], opt('--out'), opt('--company'), opt('--database'))
        else: payload(a[1], opt('--out'), opt('--company'), opt('--jedox-name'), opt('--database'))
    else:
        print(__doc__); sys.exit(1)
