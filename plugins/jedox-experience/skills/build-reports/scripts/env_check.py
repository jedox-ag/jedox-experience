#!/usr/bin/env python3
"""Environment check before a build (3.0.0 review): can this machine run the skill's scripts? Read-only.

  python3 -I scripts/env_check.py

Prints one line per item and ENV: OK | ENV: STOP (what is missing). Exit 0 when the scripts can run, 1 when not.
  python    3.8 or newer - "python3" must be a real interpreter (on Windows the Microsoft Store alias is not one)
  utf-8     the default text encoding: the scripts write their files without naming the encoding, as on Linux and
            macOS (UTF-8). A Windows Python that defaults to cp1252 breaks them on the first "·" or "–" - turn on
            Windows "Beta: Use Unicode UTF-8 for worldwide language support", or run the build on Linux / macOS
  pillow    wss_render.py draws look.png with it - without it check-all row 3 says "LOOK: NOT RUN"
  openpyxl  optional, not needed to build reports
  font      the font the drawing measures text with: Segoe UI where installed, else Liberation Sans (metric twin of
            Arial), else DejaVu - text widths differ a few per cent between them, so a table that just fits on one
            machine can be a few px short on another; the import into Jedox is the final word
"""
import locale, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    stop = []
    v = sys.version_info
    print('python    %d.%d.%d  %s' % (v[0], v[1], v[2], sys.executable))
    if v < (3, 8): stop.append('Python 3.8 or newer')
    enc = (locale.getpreferredencoding(False) or '').lower().replace('-', '')
    if enc in ('utf8', 'cp65001'):
        print('utf-8     OK (default encoding %s)' % enc)
    else:
        print('utf-8     NO - the default text encoding is %s: the scripts need UTF-8 (on Windows: Settings > Time & language > '
              'Language & region > Administrative language settings > Change system locale > "Beta: Use Unicode UTF-8 for '
              'worldwide language support", then restart; or build on Linux / macOS)' % enc)
        stop.append('a UTF-8 default encoding')
    try:
        import PIL
        print('pillow    OK %s' % getattr(PIL, '__version__', ''))
    except ImportError:
        print('pillow    missing - pip install pillow (else check-all row 3: LOOK NOT RUN)')
        stop.append('Pillow')
    try:
        import openpyxl
        print('openpyxl  OK %s (optional)' % getattr(openpyxl, '__version__', ''))
    except ImportError:
        print('openpyxl  missing - optional, not needed to build reports')
    try:
        sys.path.insert(0, HERE)
        import wss_render as R
        reg, _, fac = R._font_files()
        print('font      %s' % (os.path.basename(reg) if reg else 'none found - Pillow\'s built-in font (text widths are rough)'))
    except Exception as e:   # the drawing needs Pillow; reported above
        print('font      not checked (%s)' % str(e)[:80])
    print('ENV: %s' % ('OK' if not stop else 'STOP - needs ' + ', '.join(stop)))
    return 1 if stop else 0


if __name__ == '__main__':
    sys.exit(main())
