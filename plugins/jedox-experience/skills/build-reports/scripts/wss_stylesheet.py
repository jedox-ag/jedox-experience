#!/usr/bin/env python3
"""Cell styles LINKED to a Jedox stylesheet workbook (2.0.0, import 2026-11-19).

  python3 -I wss_stylesheet.py [STYLESHEET.wss]       # lists the style classes (default: assets/stylesheet/StylesheetOnePlatform.wss)

Why: the planning template's input cells showed a small corner mark in Jedox. The user's own reports (Sales Mid-Term
Planning Revenue and the planning templates) do not: every cell format there is linked to a named style class of the resource
stylesheet workbook StylesheetOnePlatform -
  <xf ...><extLst><ext uri="{07072016-0001-C001-B10C-DE11CAC1E515}">
     <jdx:resource_style_class xmlns:jdx="http://www.jedox.com/jedox" class_uuid="<uuid>" workbook_name="StylesheetOnePlatform"/>
  </ext></extLst></xf>
- and its look (font, fill, border, number format, lock) is copied into the report. A class is a cellStyle of the
stylesheet workbook ("09|Input", "11|Regular Total" ...) whose jdx:uuid is the class_uuid.

StyleWriter adds such linked formats to a report's styles.xml: xf(class, overrides) -> the cellXfs index.
"""
import html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, '..', 'assets', 'stylesheet', 'StylesheetOnePlatform.wss')
EXT_URI = '{07072016-0001-C001-B10C-DE11CAC1E515}'


def _parts(st, tag, item):
    m = re.search(r'<%s[^>]*>(.*?)</%s>' % (tag, tag), st, re.S)
    # a self-closing item (<border outline="true"/>) is matched FIRST: the old order let it swallow the next item, so
    # the counts were short and every new font / fill / border index pointed at an existing one (import 2026-11-19:
    # "no border" labels showed the header's black lines)
    return re.findall(r'<%s\b[^>]*/>|<%s\b[^>]*>.*?</%s>' % (item, item, item), m.group(1), re.S) if m else []


def load(path=DEFAULT):
    """{class name: {"uuid", "font", "fill", "border", "numfmt", "align", "locked"}} from a stylesheet .wss."""
    import zipfile
    z = zipfile.ZipFile(path)
    st = z.read('xl/styles.xml').decode('utf8')
    csx = re.findall(r'<xf [^>]*/>|<xf [^>]*>.*?</xf>', re.search(r'<cellStyleXfs[^>]*>(.*?)</cellStyleXfs>', st, re.S).group(1), re.S)
    fonts, fills, borders = _parts(st, 'fonts', 'font'), _parts(st, 'fills', 'fill'), _parts(st, 'borders', 'border')
    nf = {int(b): html.unescape(a) for a, b in re.findall(r'<numFmt formatCode="([^"]*)" numFmtId="(\d+)"', st)}
    builtin = {0: 'General', 1: '0', 2: '0.00', 3: '#,##0', 4: '#,##0.00', 9: '0%', 10: '0.00%'}
    out = {}
    for m in re.finditer(r'<cellStyle name="([^"]*)" xfId="(\d+)"[^>]*?(?:/>|>(.*?)</cellStyle>)', st, re.S):
        name, xi, body = m.group(1), int(m.group(2)), m.group(3) or ''
        u = re.search(r'<jdx:uuid[^>]*>([^<]+)</jdx:uuid>', body)
        if not u or xi >= len(csx): continue
        x = csx[xi]
        g = lambda k: int((re.search(k + r'="(\d+)"', x) or [0, 0])[1])
        al = re.search(r'<alignment[^>]*/>', x)
        fid = g('numFmtId')
        out[name] = {'uuid': u.group(1), 'font': fonts[g('fontId')] if g('fontId') < len(fonts) else '<font/>',
                     'fill': fills[g('fillId')] if g('fillId') < len(fills) else '<fill/>',
                     'border': borders[g('borderId')] if g('borderId') < len(borders) else '<border/>',
                     'numfmt': nf.get(fid, builtin.get(fid, 'General')), 'align': al.group(0) if al else '',
                     'locked': 'locked="false"' not in x}
    return out


def _font(xml, size=None, bold=None, color=None, italic=None):
    if size is not None:
        xml = re.sub(r'<sz val="[^"]*"/>', '<sz val="%s"/>' % size, xml) if '<sz ' in xml else xml.replace('</font>', '<sz val="%s"/></font>' % size)
    if bold is not None:
        xml = re.sub(r'<b val="[^"]*"/>', '', xml).replace('<font>', '<font><b val="%s"/>' % ('true' if bold else 'false'), 1)
    if color is not None:
        xml = re.sub(r'<color [^>]*/>', '', xml).replace('</font>', '<color rgb="FF%s" tint="0"/></font>' % color.lstrip('#').upper())
    if italic is not None:
        xml = re.sub(r'<i val="[^"]*"/>', '', xml).replace('<font>', '<font><i val="%s"/>' % ('true' if italic else 'false'), 1)
    return xml


class StyleWriter:
    """append linked cell formats to a report's styles.xml (dedupes fonts, fills, borders, number formats, xfs)."""

    def __init__(self, styles_xml, classes=None, workbook_name='StylesheetOnePlatform'):
        self.st = styles_xml
        self.cls = classes if classes is not None else load()
        self.wb = workbook_name
        self.new = {'font': [], 'fill': [], 'border': [], 'xf': [], 'numFmt': []}
        self.base = {'font': len(_parts(self.st, 'fonts', 'font')), 'fill': len(_parts(self.st, 'fills', 'fill')),
                     'border': len(_parts(self.st, 'borders', 'border')),
                     'xf': len(re.findall(r'<xf ', re.search(r'<cellXfs[^>]*>(.*?)</cellXfs>', self.st, re.S).group(1)))}
        ids = [int(x) for x in re.findall(r'numFmtId="(\d+)"', (re.search(r'<numFmts[^>]*>(.*?)</numFmts>', self.st, re.S) or [None, ''])[1])]
        self.nf_next = max(ids + [163]) + 1
        self.nf = {}
        self.cache = {}

    def _add(self, kind, xml):
        lst = self.new[kind]
        if xml in lst: return self.base[kind] + lst.index(xml)
        lst.append(xml); return self.base[kind] + len(lst) - 1

    def _fmt(self, code):
        b = {'general': 0, '0': 1, '0.00': 2, '#,##0': 3, '#,##0.00': 4, '0%': 9, '0.00%': 10}
        if code.lower() in b: return b[code.lower()]
        if code not in self.nf:
            self.nf[code] = self.nf_next; self.nf_next += 1
            self.new['numFmt'].append('<numFmt formatCode="%s" numFmtId="%d"/>' % (html.escape(code, quote=True), self.nf[code]))
        return self.nf[code]

    def raw(self, font, fill, border, numfmt='General', align='', locked=True):
        """a plain (unlinked) cell format - the Parameter sheet's machinery cells. -> index."""
        xml = ('<xf borderId="%d" fillId="%d" fontId="%d" numFmtId="%d" xfId="0">%s%s</xf>'
               % (self._add('border', border), self._add('fill', fill), self._add('font', font), self._fmt(numfmt), align,
                  '' if locked else '<protection locked="false"/>'))
        return self._add('xf', xml)

    def xf(self, cls, numfmt=None, locked=None, fill=None, size=None, bold=None, color=None, halign=None, border=None, italic=None):
        """a cellXfs format linked to style class cls (e.g. "09|Input"), optionally overridden. -> index."""
        key = json.dumps([cls, numfmt, locked, fill, size, bold, color, halign, border] + ([italic] if italic is not None else []))
        if key in self.cache: return self.cache[key]
        c = self.cls[cls]
        font = self._add('font', _font(c['font'], size, bold, color, italic))
        if fill == 'none': fx = '<fill><patternFill patternType="none"/></fill>'
        elif fill: fx = '<fill><patternFill patternType="solid"><fgColor rgb="FF%s" tint="0"/><bgColor auto="true" tint="0"/></patternFill></fill>' % fill.lstrip('#').upper()
        else: fx = c['fill']
        fi = self._add('fill', fx)
        bi = self._add('border', '<border/>' if border == 'none' else (border if border and str(border).startswith('<border') else c['border']))
        ni = self._fmt(numfmt or c['numfmt'])
        al = c['align'] or '<alignment/>'
        if halign: al = re.sub(r'horizontal="[^"]*"', 'horizontal="%s"' % halign, al) if 'horizontal=' in al else al.replace('<alignment', '<alignment horizontal="%s"' % halign, 1)
        lk = c['locked'] if locked is None else locked
        prot = '' if lk else '<protection locked="false"/>'
        xml = ('<xf borderId="%d" fillId="%d" fontId="%d" numFmtId="%d" xfId="0">%s%s<extLst><ext uri="%s"><jdx:resource_style_class '
               'xmlns:jdx="http://www.jedox.com/jedox" class_uuid="%s" workbook_name="%s"/></ext></extLst></xf>'
               % (bi, fi, font, ni, al, prot, EXT_URI, c['uuid'], self.wb))
        i = self._add('xf', xml)
        self.cache[key] = i
        return i

    def styles_xml(self):
        st = self.st
        def put(tag, item, kind):
            nonlocal st
            if not self.new[kind]: return
            m = re.search(r'(<%s[^>]*>)(.*?)(</%s>)' % (tag, tag), st, re.S)
            st = st[:m.start(3)] + ''.join(self.new[kind]) + st[m.start(3):]
            st = re.sub(r'<%s count="\d+"' % tag, '<%s count="%d"' % (tag, self.base[kind] + len(self.new[kind])), st, count=1)
        put('fonts', 'font', 'font'); put('fills', 'fill', 'fill'); put('borders', 'border', 'border'); put('cellXfs', 'xf', 'xf')
        if self.new['numFmt']:
            m = re.search(r'(<numFmts[^>]*>)(.*?)(</numFmts>)', st, re.S)
            if m: st = st[:m.start(3)] + ''.join(self.new['numFmt']) + st[m.start(3):]
            else: st = st.replace('<fonts', '<numFmts count="0">%s</numFmts><fonts' % ''.join(self.new['numFmt']), 1)
            st = re.sub(r'<numFmts count="\d+"', lambda q: '<numFmts count="%d"' % len(re.findall(r'<numFmt ', re.search(r'<numFmts[^>]*>.*?</numFmts>', st, re.S).group(0))), st, count=1)
        return st


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] in ('-h', '--help'): print(__doc__); sys.exit(0)
    for n, c in load(a[0] if a else DEFAULT).items():
        print('%-22s %s  fmt %-8s %s' % (n, c['uuid'], c['numfmt'], 'unlocked' if not c['locked'] else ''))
