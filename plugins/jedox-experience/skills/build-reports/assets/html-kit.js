/* Jedox-like hierarchy behaviour for HTML grids (planning grid .jx-plan and report table .jx-table).
   Inline this file next to assets/html-kit.css. No dependencies.

   What it gives, like a Jedox DynaRange:
   - drill down / up: a consolidated member shows a chevron; a click expands its children (collapses all descendants)
   - consolidation: parent values = sum of children (agg "sum"), average (agg "avg") or calculated (calc)
   - planning input: edit a base cell -> parents and calculated rows recalculate; edit a consolidated cell ->
     the value is SPLASHED to its base children in proportion to their current values (equal split when all are 0)
   - the year-total column = sum (or average) of the months

   Model (one object; build it from the cube for DB-fed pages, or literal data for no-DB pages):
   jxGrid(tableEl, {
     columns: ["Jan",...,"Dec"], year: "2027", version: "Budget", memberHeader: "Category", measureHeader: "Sales Measure",
     measures: [ {key:"units", label:"Units", input:true},                                   // consolidates by sum
                 {key:"price", label:"Price", input:true, parentCalc:"rev/units", yearCalc:"rev/units"},  // weighted
                 {key:"rev",   label:"Revenue", calc:"units*price"} ],   // calc: base rows compute, parents sum; read-only
     members:  [ {id:"ALL", label:"All Categories"}, {id:"APP", label:"Apparel", parent:"ALL"}, ... ],
     values:   { "APP|units": [12 numbers], "APP|price": [...] },          // BASE members only; parents are computed
     expanded: ["ALL"],                                                     // members open on load (default: roots)
     onChange: function(memberId, measureKey, monthIndex, value){}          // e.g. write-back via __set in a widget
   });
*/
(function (g) {
  function fmt(v) { return (Math.round(v) || 0).toLocaleString('en-US'); }
  function num(s) { var n = parseFloat(String(s).replace(/[^0-9.\-]/g, '')); return isNaN(n) ? 0 : n; }

  // tiny arithmetic evaluator (+ - * / and parentheses over measure keys): no eval / Function, so it runs
  // under the Content-Security-Policy of Jedox widgets and file previews
  function evalExpr(src, get) {
    var toks = src.match(/[A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?|[-+*\/()]/g) || [], i = 0;
    function prim() {
      var t = toks[i++];
      if (t === '(') { var v = sum(); i++; return v; }
      if (t === '-') return -prim();
      if (/^\d/.test(t)) return parseFloat(t);
      return get(t);
    }
    function prod() { var v = prim(); while (toks[i] === '*' || toks[i] === '/') { var o = toks[i++], r = prim(); v = o === '*' ? v * r : (r ? v / r : 0); } return v; }
    function sum() { var v = prod(); while (toks[i] === '+' || toks[i] === '-') { var o = toks[i++], r = prod(); v = o === '+' ? v + r : v - r; } return v; }
    var out = sum(); return isFinite(out) ? out : 0;
  }

  function Model(cfg) {
    var m = this; m.cfg = cfg; m.n = cfg.columns.length;
    m.byId = {}; m.kids = {};
    cfg.members.forEach(function (x) { m.byId[x.id] = x; m.kids[x.id] = []; });
    cfg.members.forEach(function (x) { if (x.parent) m.kids[x.parent].push(x.id); });
    m.base = {}; Object.keys(cfg.values || {}).forEach(function (k) { m.base[k] = cfg.values[k].slice(); });
  }
  Model.prototype.isBase = function (id) { return this.kids[id].length === 0; };
  Model.prototype.leaves = function (id) {
    var m = this; if (m.isBase(id)) return [id];
    return [].concat.apply([], m.kids[id].map(function (k) { return m.leaves(k); }));
  };
  Model.prototype.measure = function (key) { return this.cfg.measures.filter(function (x) { return x.key === key; })[0]; };
  Model.prototype.cell = function (id, key, i) {        // value of member id, measure key, month i
    var m = this, ms = m.measure(key), base = m.isBase(id);
    var ev = function (src) { return evalExpr(src, function (k) { return m.cell(id, k, i); }); };
    if (!base && ms.parentCalc) return ev(ms.parentCalc);   // e.g. price at a parent = rev/units (weighted)
    if (ms.calc && (base || ms.agg === 'none')) return ev(ms.calc);
    if (base) { var a = m.base[id + '|' + key]; return a ? (a[i] || 0) : 0; }
    var vals = m.kids[id].map(function (k) { return m.cell(k, key, i); });
    var s = vals.reduce(function (a, b) { return a + b; }, 0);
    return ms.agg === 'avg' ? (vals.length ? s / vals.length : 0) : s;   // default: consolidate by sum
  };
  Model.prototype.year = function (id, key) {
    var m = this, ms = m.measure(key), s = 0, i;
    if (ms.yearCalc) return evalExpr(ms.yearCalc, function (k) { return m.year(id, k); });   // e.g. price = rev / units
    for (i = 0; i < m.n; i++) s += m.cell(id, key, i);
    return ms.agg === 'avg' ? s / m.n : s;
  };
  Model.prototype.set = function (id, key, i, v) {      // input; splash when id is consolidated
    var m = this, ms = m.measure(key); if (ms.calc || !ms.input) return false;
    if (m.isBase(id)) { (m.base[id + '|' + key] = m.base[id + '|' + key] || new Array(m.n).fill(0))[i] = v; return true; }
    var lv = m.leaves(id);
    if (ms.agg === 'avg' || ms.parentCalc) { lv.forEach(function (l) { m.set(l, key, i, v); }); return true; }
    var cur = lv.map(function (l) { return m.cell(l, key, i); }), tot = cur.reduce(function (a, b) { return a + b; }, 0);
    lv.forEach(function (l, k) { m.set(l, key, i, tot ? v * cur[k] / tot : v / lv.length); });
    return true;
  };
  Model.prototype.setYear = function (id, key, v) {     // year cell: splash across months like Jedox
    var m = this, ms = m.measure(key); if (ms.calc || !ms.input) return false;
    var cur = [], i; for (i = 0; i < m.n; i++) cur.push(m.cell(id, key, i));
    if (ms.agg === 'avg' || ms.yearCalc) { for (i = 0; i < m.n; i++) m.set(id, key, i, v); return true; }
    var tot = cur.reduce(function (a, b) { return a + b; }, 0);
    for (i = 0; i < m.n; i++) m.set(id, key, i, tot ? v * cur[i] / tot : v / m.n);
    return true;
  };
  Model.prototype.depth = function (id) { var d = 0, x = this.byId[id]; while (x.parent) { d++; x = this.byId[x.parent]; } return d; };

  function jxGrid(table, cfg) {
    var m = new Model(cfg), open = {};
    (cfg.expanded || cfg.members.filter(function (x) { return !x.parent; }).map(function (x) { return x.id; }))
      .forEach(function (id) { open[id] = true; });
    function visible(id) { var x = m.byId[id]; while (x.parent) { if (!open[x.parent]) return false; x = m.byId[x.parent]; } return true; }
    function render() {
      var h = ['<thead><tr class="ver"><th></th><th></th><th>' + (cfg.version || '') + '</th><th class="gap"></th>' +
        cfg.columns.map(function () { return '<th></th>'; }).join('') + '</tr><tr class="hd"><th class="lab">' + (cfg.memberHeader || '') +
        '</th><th class="lab">' + (cfg.measureHeader || '') + '</th><th>' + (cfg.year || '') + '</th><th class="gap"></th>' +
        cfg.columns.map(function (c) { return '<th>' + c + '</th>'; }).join('') + '</tr></thead><tbody>'];
      cfg.members.forEach(function (x) {
        if (!visible(x.id)) return;
        var d = m.depth(x.id), cons = !m.isBase(x.id);
        cfg.measures.forEach(function (ms, j) {
          var ed = !ms.calc && ms.input, cls = ms.calc ? ' class="calc"' : '';
          var lab = j === 0 ? '<span class="jx-tog' + (cons ? (open[x.id] ? ' open' : '') : ' leaf') + '" data-id="' + x.id + '"></span>' + x.label : '';
          h.push('<tr' + cls + ' data-id="' + x.id + '" data-m="' + ms.key + '"><td class="lab b" style="padding-left:' + (4 + 12 * d) + 'px">' + lab +
            '</td><td class="lab">' + ms.label + '</td><td class="in yr"' + (ed ? ' contenteditable="true" data-c="y"' : '') + '>' +
            fmt(m.year(x.id, ms.key)) + '</td><td class="gap"></td>' +
            cfg.columns.map(function (c, i) {
              return '<td class="in"' + (ed ? ' contenteditable="true" data-c="' + i + '"' : '') + '>' + fmt(m.cell(x.id, ms.key, i)) + '</td>';
            }).join('') + '</tr>');
        });
      });
      table.innerHTML = h.join('') + '</tbody>';
    }
    table.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('.jx-tog') : null;
      if (!t || t.classList.contains('leaf')) return;
      var id = t.getAttribute('data-id');
      if (open[id]) { Object.keys(m.byId).forEach(function (k) { if (k === id || isUnder(k, id)) open[k] = false; }); }
      else open[id] = true;
      render();
    });
    function isUnder(k, id) { var x = m.byId[k]; while (x && x.parent) { if (x.parent === id) return true; x = m.byId[x.parent]; } return false; }
    table.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.isContentEditable) { e.preventDefault(); e.target.blur(); } });
    table.addEventListener('focusout', function (e) {
      var td = e.target; if (!td.isContentEditable) return;
      var tr = td.parentNode, id = tr.getAttribute('data-id'), key = tr.getAttribute('data-m'), c = td.getAttribute('data-c'), v = num(td.textContent);
      var ok = c === 'y' ? m.setYear(id, key, v) : m.set(id, key, +c, v);
      if (ok && cfg.onChange) cfg.onChange(id, key, c === 'y' ? 'year' : +c, v);
      render();
    });
    render();
    return { model: m, render: render, expand: function (id) { open[id] = true; render(); } };
  }
  g.jxGrid = jxGrid; g.JxModel = Model;
})(typeof window !== 'undefined' ? window : globalThis);
