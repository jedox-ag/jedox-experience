#!/usr/bin/env python3
"""Make a mockup page ready for a Jedox Experience prospect (2026-12-19).

    python3 -I experience_mockup_clean.py <Report>_Mockup.html

The mockup drawn by wss_compile.py --mockup / wss_mockup.py carries builder notes: the page type and pattern line,
the size label on every card and the build sheet under the canvas. A prospect new to Jedox must not see them. This
keeps the canvas exactly as drawn, removes those notes, and puts one plain line on top ("a draft of the layout, the
bars are placeholders"). The full page is kept next to it as <Report>_Mockup.full.html; the approved geometry
(<Report>_Mockup.layout.json) is not touched, so the checks of step 7 are unchanged.
"""
import re
import shutil
import sys

BANNER = ('<div style="font-size:14px;color:#212B36;margin:0 0 12px 2px"><b>Draft of your report</b> - this shows the '
          'layout only: the bars and rows are placeholders, the finished report shows your own numbers.</div>')


def clean(html):
    # the page-type / pattern line above the canvas (first div inside #fit, font-size:13px)
    html, n1 = re.subn(r'(<div id="fit">)<div style="font-size:13px;[^"]*">.*?</div>', r'\1' + BANNER, html, count=1,
                       flags=re.S)
    if not n1 and 'Draft of your report' not in html:
        html = html.replace('<div id="fit">', '<div id="fit">' + BANNER, 1)
    html, n2 = re.subn(r'<span class="chip">.*?</span>', '', html, flags=re.S)     # "614 x 420" size labels
    html, n3 = re.subn(r'<ul>.*?</ul>', '', html, flags=re.S)                        # the build sheet
    return html, (n1, n2, n3)


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    path = argv[1]
    src = open(path, encoding='utf-8').read()
    full = path[:-5] + '.full.html' if path.endswith('.html') else path + '.full.html'
    if 'Draft of your report' not in src:
        shutil.copyfile(path, full)
    out, (n1, n2, n3) = clean(src)
    open(path, 'w', encoding='utf-8').write(out)
    text = re.sub(r'<style>.*?</style>|<script>.*?</script>|<[^>]+>', ' ', out, flags=re.S)
    left = [w for w in ('dchart', 'DynaRange', 'ComboBox', 'pattern', 'Row width', 'canvas', 'widget') if w in text]
    print('MOCKUP CLEAN: %s (top line %s, %d size label(s), build sheet %s)%s' % (
        path, 'replaced' if n1 else 'kept', n2, 'removed' if n3 else 'not found',
        ('; WARN still on the page: ' + ', '.join(left)) if left else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
