#!/usr/bin/env python3
"""Check an HTML deliverable (standalone page or widget HTML) against the Jedox native look. Read-only.

  python3 -I html_check.py page.html            # a page (standalone or no-database): ERROR = must fix before delivery
  python3 -I html_check.py widget.html --widget # widget HTML inside a .wss: a chart-only widget may have no html-kit classes
  python3 -I html_check.py page.html --logo     # the user supplied a customer logo: one <img> logo allowed
  python3 -I html_check.py page.html --theme THEME.json   # 3.0.0: a page in a checked customer theme (wss_theme.py apply-html)
  Options may come before or after the file (html_check.py --widget widget.html). A page without a database needs no
  option; any other option is refused.

ERROR: footnotes / footers / captions / watermarks ("mock data", "demo", "standalone", "Jedox UI/UX standard",
       "generated", "powered by" ...) · a logo, monogram or initial badge (class logo/brand/avatar/monogram,
       <img> or a 1-2 letter badge in header or sidebar) unless --logo ·
       EXTERNAL OR THIRD-PARTY CODE (Non-negotiable 37, also with --widget): a pasted public library (Chart.js, d3,
       Highcharts, ECharts, Plotly, jQuery, ExcelJS, JSZip ... - by licence banner, bundle wrapper, name or a call of its
       global object) and every way of loading from outside: src / href / srcset ... to http(s):// or //, iframe /
       object / embed / base, CSS @import / url(http...) / @font-face, fetch / XMLHttpRequest / import() / WebSocket /
       sendBeacon / a script added by code, navigation to the internet (data: addresses pass; Jedox's __exec, __set,
       __hyperlink, __macro pass) ·
       KPI cards that are not the native size / fonts (html-kit .jx-kpi: 312 x 124, title 13, value 28, comparison 13) ·
       grid captions / colour legends · icons in the navigation · pink focus border on cells ·
       fonts other than Segoe UI (CSS, inline styles, canvas ctx.font) · colours outside the Design tokens
       (#rrggbb, #rgb, rgb()/rgba(); a pasted library is already an ERROR, so its own colours are not listed again) ·
       a page with no html-kit classes at all
WARN:  a widget (--widget) with no html-kit classes
"""
import re, sys

TOKENS = {'#20355F', '#9CA3AF', '#543889', '#16A34A', '#DC2626', '#F59E0B', '#ED1979', '#B2135B', '#770D3D',
          '#F5F5F8', '#FFFFFF', '#212B36', '#6E7881', '#E5E7EB', '#ECECEC', '#EDF5FA', '#E6E8EC', '#E8F1F5',
          '#DBEEF3', '#F0F0F0', '#F0EFE7', '#F2F2F2', '#637381', '#445862', '#D41C86', '#5D3E98', '#D9E7D7',
          '#F2D2D1', '#F6E6CC', '#B45309', '#F0F1F3', '#000000', '#E9F3F7', '#EDEDED', '#D6D9DE'}
NOTE = re.compile(r'(mock[\s-]*data|sample[\s-]*data|dummy[\s-]*data|synthetic[\s-]*(data|figures|values|numbers)|'
                  r'(test|example|placeholder|fake)[\s-]*(data|figures|values|numbers)|fictitious|fictional|'
                  r'standalone|demo\b|for demonstration|jedox ui/ux standard|'
                  r'generated (by|with)|powered by|built (by|with)|prototype|illustrative|not real data|static values)', re.I)


def visible_text(html):
    h = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', html)
    h = re.sub(r'(?s)<!--.*?-->', ' ', h)
    return re.sub(r'<[^>]+>', '\n', h)


LIB = re.compile(r'(?i)@license|/\*!|\bcopyright\b')
OPTIONS = ('--logo', '--widget', '--theme')

# ---- No external or third-party code (Non-negotiable 37, 2026-11-20). A customer's security review rejected an HTML chart
# that used a public chart library: every HTML deliverable draws with its own code (the certified jx-chart widget, or
# original SVG / canvas), uses the system font Segoe UI, and loads nothing from outside Jedox. Jedox's own widget bridges
# (__exec, __set, __hyperlink, __macro) are allowed: they talk to Jedox, not to the internet.
KNOWN_LIBS = [   # (name, pattern) - a name in a banner, a bundle, or a call of the library's global object
    ('Chart.js', r'\bChart\.js\b|\bnew\s+Chart\s*\(|\bChart\.register\s*\('),
    ('d3', r'\bd3\.(?:v\d|select|selectAll|scale\w*|axis\w*|line|area|arc|pie|stack|json|csv|format|max|min|extent|range|geo\w*|hierarchy|tree|forceSimulation)\b|\bd3js\.org\b'),
    ('Highcharts', r'\bHighcharts\b'), ('ECharts', r'\becharts\b'), ('ApexCharts', r'\bApexCharts\b'),
    ('Plotly', r'\bPlotly\b'), ('Google Charts', r'\bgoogle\.(?:charts|visualization)\b'), ('amCharts', r'\bam[45]core\b|\bam5\.\w|\bamCharts\b'),
    ('Vega', r'\bvegaEmbed\b|\bvega-lite\b'), ('FusionCharts', r'\bFusionCharts\b'), ('AnyChart', r'\banychart\b'),
    ('C3 / NVD3', r'\bc3\.generate\b|\bnv\.models\b'), ('Raphael', r'\bRaphael\s*\('), ('three.js', r'\bTHREE\.\w+'),
    ('jQuery', r'\bjQuery\b|\$\.(?:ajax|get|getJSON|post|fn)\b'), ('lodash / underscore', r'\blodash\b|\b_\.(?:debounce|throttle|cloneDeep|groupBy)\b'),
    ('moment.js', r'\bmoment\.js\b|\bmoment\s*\(\s*\)'), ('ExcelJS', r'\bExcelJS\b'), ('JSZip', r'\bJSZip\b'),
    ('PptxGenJS', r'\bPptxGenJS\b|\bpptxgen\b'), ('SheetJS', r'\bXLSX\.(?:utils|read|write|writeFile)\b'),
    ('Font Awesome', r'\bFont\s?Awesome\b|\bfa-solid\b|\bfa-regular\b'), ('Bootstrap', r'\bBootstrap v\d|\bbootstrap\.min\b'),
]
BUNDLE = re.compile(r'\bdefine\.amd\b|typeof\s+exports\s*[=!]=|[\'"]object[\'"]\s*==\s*typeof\s+exports|__webpack_require__|\bSystem\.register\s*\(|'
                    r'\bmodule\.exports\s*=')
BANNER = re.compile(r'(?i)/\*!|@license\b|@preserve\b|\bcopyright\s*(?:\(c\)|©|\d{4})|\bMIT License\b|\bBSD-\d-Clause\b|\bApache License\b')
OUTSIDE = r'(?:https?:)?//[^\s"\'<>)]+'
URL_ATTR = re.compile(r'(?is)<(\w+)\b[^>]*?\s(src|href|srcset|poster|data|action|formaction|background|xlink:href)\s*=\s*["\']?\s*((?:https?:)?//[^"\'\s>]+)')
EMBED_TAG = re.compile(r'(?i)<(iframe|frame|object|embed|base|portal)\b')
CSS_ROUTES = [(re.compile(r'(?i)@import\b[^;]*'), 'CSS @import loads a stylesheet from outside the page'),
              (re.compile(r'(?i)\burl\(\s*["\']?\s*((?:https?:)?//[^)"\']+)'), 'CSS url() loads %s from outside'),
              (re.compile(r'(?i)@font-face\b'), 'a web font (@font-face) - the font is the system Segoe UI, nothing is downloaded')]
JS_ROUTES = [(re.compile(r'\bfetch\s*\('), 'fetch() - a widget gets its data from the Jedox feed (__exec), never from a web request'),
             (re.compile(r'\bXMLHttpRequest\b'), 'XMLHttpRequest - a widget gets its data from the Jedox feed (__exec)'),
             (re.compile(r'\bimport\s*\(|^\s*import\s[^;]*\bfrom\s*["\']', re.M), 'a JavaScript import of a module from outside the page'),
             (re.compile(r'\bimportScripts\s*\('), 'importScripts() loads code from outside'),
             (re.compile(r'\bnew\s+(?:WebSocket|EventSource|Worker|SharedWorker)\s*\('), 'a WebSocket / EventSource / Worker connection'),
             (re.compile(r'\bsendBeacon\s*\('), 'navigator.sendBeacon() sends data out of the page'),
             (re.compile(r'(?i)\bcreateElement\s*\(\s*["\'](?:script|link|iframe|object|embed)["\']'), 'a script / link / iframe added by code (a hidden way to load from outside)'),
             (re.compile(r'(?i)\.(?:src|href)\s*=\s*["\'`]\s*(?:https?:)?//'), 'an address on the internet assigned by code'),
             (re.compile(r'(?i)\b(?:window\.open|location(?:\.href)?\s*=|location\.(?:assign|replace))\s*\(?\s*["\'`]\s*(?:https?:)?//'),
              'navigation to the internet - reports open Jedox reports through __hyperlink')]


def _blocks(html, tag):
    """the bodies of <script> (not JSON data) or <style> blocks."""
    if tag == 'script':
        return re.findall(r'(?is)<script(?![^>]*type\s*=\s*["\']application/(?:ld\+)?json)[^>]*>(.*?)</script>', html)
    return re.findall(r'(?is)<style[^>]*>(.*?)</style>', html)


def external_code(html):
    """Every external or third-party dependency in an HTML page or widget - a list of ERROR texts (Non-negotiable 37):
    a pasted public library (licence banner, a bundle wrapper, a known library's name or its global object called) and
    every way of loading from outside (a src / href / srcset ... to http(s):// or //, an iframe / object / embed / base,
    CSS @import / url() / @font-face, fetch / XMLHttpRequest / import / WebSocket / sendBeacon / script added by code,
    navigation to the internet). data: addresses and the SVG namespace are no downloads and pass."""
    out = []
    scripts, styles = _blocks(html, 'script'), _blocks(html, 'style')
    code = '\n'.join(scripts)
    # 1 third-party libraries, pasted in or expected from outside
    libs = set()
    for blk in scripts + styles:
        for nm, rx in KNOWN_LIBS:
            if re.search(rx, blk): libs.add(nm)
        if BANNER.search(blk) or BUNDLE.search(blk):
            if not any(re.search(rx, blk) for _, rx in KNOWN_LIBS): libs.add('an unnamed library (licence banner or bundle wrapper)')
    for nm in sorted(libs):
        out.append('third-party code: %s - no public library in a report (security review): charts are drawn with own code '
                   '(the certified jx-chart widget or original SVG / canvas), exports use Jedox\'s own export' % nm)
    # 2 anything loaded from outside: tags and attributes
    seen = set()
    for tag, attr, url in URL_ATTR.findall(html):
        if attr.lower() == 'href' and tag.lower() == 'a':
            msg = 'a link to %s on the internet - reports open Jedox reports through __hyperlink' % url
        else:
            msg = 'loads %s from outside (<%s %s>) - nothing is loaded from the internet, and pasting the file in is no fix: write own code' % (url, tag.lower(), attr.lower())
        if msg not in seen: seen.add(msg); out.append(msg)
    for tag in sorted({t.lower() for t in EMBED_TAG.findall(html)}):
        out.append('<%s> embeds or redirects to another page - not allowed in a report' % tag)
    # 3 CSS routes (style blocks and style="" attributes)
    css = '\n'.join(styles + re.findall(r'(?is)\sstyle\s*=\s*"([^"]*)"', html) + re.findall(r"(?is)\sstyle\s*=\s*'([^']*)'", html))
    for rx, msg in CSS_ROUTES:
        for mm in rx.finditer(css):
            t = msg % mm.group(1) if '%s' in msg else msg
            if t not in seen: seen.add(t); out.append(t)
    # 4 JavaScript routes
    for rx, msg in JS_ROUTES:
        if rx.search(code) and msg not in seen: seen.add(msg); out.append(msg)
    return out


def own_code(html):
    """The page without inlined third-party libraries: <script> blocks whose header carries a licence banner."""
    skipped = []
    def drop(m):
        if LIB.search(m.group(1)[:3000]):
            skipped.append(1); return '<script></script>'
        return m.group(0)
    return re.sub(r'(?is)<script\b[^>]*>(.*?)</script>', drop, html), len(skipped)


def colours(text):
    """Every colour literal as #RRGGBB: #rrggbb, #rgb and rgb()/rgba() (alpha ignored); HTML entities excluded."""
    found = {h.upper() for h in re.findall(r'(?<![&\w])#[0-9A-Fa-f]{6}\b', text)}
    for h in re.findall(r'(?<=[:\s\'"(,])#([0-9A-Fa-f]{3})\b(?![0-9A-Fa-f-])', text):
        found.add('#' + ''.join(c * 2 for c in h).upper())
    for r, g, b in re.findall(r'rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})', text):
        found.add('#%02X%02X%02X' % (min(int(r), 255), min(int(g), 255), min(int(b), 255)))
    return found


def css_all(html):
    return '\n'.join(re.findall(r'(?is)<style[^>]*>(.*?)</style>', html))


def main(a):
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); return 0
    # 3.0.0 (A10): the options in any order - "--widget FILE" opened a file named "--widget"
    th_ = None
    if '--theme' in a:   # 3.0.0 customer theme: a page in a checked theme - its colours and font are tokens too
        i_ = a.index('--theme'); tp_ = a[i_ + 1] if i_ + 1 < len(a) else ''; a = a[:i_] + a[i_ + 2:]
        import os
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import wss_theme as TH
        th_, e_, _ = TH.load(tp_)
        if e_ or not th_:
            for x in e_ or ['theme: %s cannot be read' % tp_]: print('ERROR', x)
            return 2
    files = [x for x in a if not x.startswith('--')]
    bad = [x for x in a if x.startswith('--') and x not in OPTIONS]
    if bad or len(files) != 1:
        hint = ''
        if '--no-db' in bad:   # the hint said to use wss_validate.py - wrong for an HTML page
            hint = '; a page without a database needs no option (html_check.py PAGE.html) - --no-db is wss_validate.py\'s, for a .wss whose widgets hold typed data'
        print('ERROR %s - html_check.py takes ONE HTML file and only %s%s'
              % ('unknown option(s) %s' % ' '.join(bad) if bad else '%d files given' % len(files), ' and '.join(OPTIONS), hint))
        return 2
    widget = '--widget' in a
    html = open(files[0], encoding='utf8', errors='ignore').read()
    own, nlib = own_code(html)
    err, warn = [], []
    # 1 footnotes / captions / watermarks
    for line in visible_text(html).split('\n'):
        s = line.strip()
        if s and NOTE.search(s) and len(s) < 200:
            err.append('page text "%s" is a footnote / caption - remove it; delivery notes go in the chat only' % s[:80])
    if re.search(r'(?i)<footer\b|class="[^"]*\b(footer|footnote|caption|watermark|disclaimer)\b', html):
        err.append('footer / footnote / caption element - remove it')
    # 2 logos and monograms
    if '--logo' not in a:
        for m in re.finditer(r'(?i)class="[^"]*\b(logo|brand|avatar|monogram|badge-logo|app-icon)\b[^"]*"', html):
            err.append('logo / brand element (class "%s") - no logo unless the user supplies one' % m.group(1))
        for m in re.finditer(r'(?is)<(header|nav|aside)\b[^>]*>(.*?)</\1>', html):
            blk = m.group(2)
            if re.search(r'(?i)<img\b|<svg\b[^>]*class="[^"]*logo', blk):
                err.append('image in <%s> - no logo unless the user supplies one' % m.group(1))
            for b in re.findall(r'>\s*([A-Z]{1,2})\s*<', blk):
                err.append('1-2 letter badge "%s" in <%s> looks like a monogram logo - remove it' % (b, m.group(1)))
    # 2b captions that explain the grid / colours (native templates have none)
    for line in visible_text(html).split('\n'):
        s = line.strip()
        if re.search(r'(?i)(blue cells|input cells?|plan input|are calculated|read-only|editable cells|legend:)', s) and len(s) < 160:
            err.append('explanatory caption / legend "%s" - native templates have none, remove it' % s[:70])
    # 2c icons in navigation and coloured focus rings
    for m in re.finditer(r'(?is)<(nav|aside)\b[^>]*>(.*?)</\1>', html):
        if re.search(r'(?i)<svg\b|<i\s+class="[^"]*(icon|fa-|material)|class="[^"]*\bicon', m.group(2)):
            err.append('icons in the navigation - native Jedox navigation has none')
    for m in re.finditer(r'(?is):focus[^{]*\{([^}]*)\}', css_all(html)):
        if re.search(r'(?i)(ED1979|E5007E|pink|var\(--pink\))', m.group(1)):
            err.append('pink focus border on cells - the native cell cursor is a thin dark outline')
    for h in re.findall(r'(?is)<(?:h[1-4]|div|span)[^>]*class="[^"]*(?:title|pt|pagetitle)[^"]*"[^>]*>([^<]{3,120})<', html):
        if re.search(r'\s[—–]\s|\(FY\d', h): err.append('title "%s" carries a subtitle / period in it - native titles are short Title Case; the period belongs in the year tag or breadcrumb' % h.strip()[:60])
    # 2d hierarchy without drill-down: indented / parent rows but no jxGrid toggle
    hier = re.search(r'(?i)class="[^"]*\b(i1|i2|l1|l2|indent|child|level-?\d)\b', html) or re.search(r'data-parent=', html)
    if hier and 'jx-tog' not in html and 'jxGrid' not in html:
        err.append('rows have a hierarchy but no drill-down - use jxGrid (assets/html-kit.js) so members with children expand and collapse')
    # 3 no external or third-party code (Non-negotiable 37): a pasted library and every way of loading from outside
    err.extend(external_code(html))
    # 4 KPI cards
    css = '\n'.join(re.findall(r'(?is)<style[^>]*>(.*?)</style>', html))
    if re.search(r'(?i)class="[^"]*\bkpi', html):
        if 'jx-kpi' not in html and not re.search(r'\.kpi\s*\{[^}]*312px', css):
            err.append('KPI cards do not use the native KPI look (assets/html-kit.css .jx-kpi: 312 x 124, radius 16, padding 24)')
        for sel, want in (('.t', '13px'), ('.v', '28px'), ('.c', '13px')):
            m = re.search(r'\.jx-kpi\s+\%s\s*\{[^}]*font-size:\s*(\d+px)' % sel, css)
            if m and m.group(1) != want: err.append('KPI %s font-size %s, native is %s' % (sel, m.group(1), want))
    # 5 fonts / colours / kit
    decls = re.findall(r'font-family\s*:\s*([^;}{]+)', css) + re.findall(r'(?i)style="[^"]*?font-family\s*:\s*([^;"]+)', own)
    fams = {f.strip().strip('"\'') for d in decls for f in d.split(',')}
    for spec in re.findall(r'\.font\s*=\s*[\'"`]([^\'"`]+)[\'"`]', own):          # canvas ctx.font = "11px Helvetica"
        m = re.search(r'\d+(?:\.\d+)?px\s+(.+)$', spec.strip())
        if m: fams |= {f.strip().strip('"\'') for f in m.group(1).split(',')}
    fams -= {'Segoe UI', 'Arial', 'sans-serif', 'var(--font)', 'inherit', ''} | ({th_['font']} if th_ else set())
    if fams: err.append('fonts other than Segoe UI: %s' % ', '.join(sorted(fams)))
    off = sorted(colours(own) - TOKENS - ({c.upper() for c in TH.colours(th_)} if th_ else set()))
    if off:
        err.append('%d colour(s) outside the Design tokens: %s%s' % (len(off), ', '.join(off[:15]), ' ...' if len(off) > 15 else ''))
    if 'jx-' not in html:
        if widget: warn.append('no html-kit classes - fine for a chart-only widget; KPI cards, tables and filters inside it still come from assets/html-kit.css')
        else: err.append('no html-kit classes - a page inlines assets/html-kit.css and builds its header, filters, KPI cards, panels and tables from the jx- classes')
    for x in err: print('ERROR', x)
    for x in warn: print('WARN ', x)
    print('RESULT %s: %d error(s), %d warning(s)' % (files[0].replace('\\', '/').split('/')[-1], len(err), len(warn)))
    return 1 if err else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
