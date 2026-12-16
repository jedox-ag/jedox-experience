#!/usr/bin/env python3
"""Customer theme (3.0.0, 2026-12-01) - colours, font and logo of a customer, OPT-IN. Loaded only when a report.json
names a theme ("theme": "<path to theme.json>") or a command below is run: a report without a theme never imports this
file and compiles byte for byte as before (the Jedox standard). Skill: skills/jedox-customer-theme/SKILL.md.

  python3 -I wss_theme.py check THEME.json                     # the strict check: ERROR lines, the roles filled from the standard
  python3 -I wss_theme.py save THEME.json --store DIR [--approve]   # DIR/<name>/theme.json (+ logo); the earlier one kept as theme.vN.json
  python3 -I wss_theme.py versions DIR/<name>                   # every kept version (restore one = save it again)
  python3 -I wss_theme.py apply-wss IN.wss THEME.json OUT.wss   # a compiled report in the theme (wss_compile.py does it itself)
  python3 -I wss_theme.py apply-html IN.html THEME.json OUT.html   # an html-kit page in the theme
  python3 -I wss_theme.py propose --site URL --html PAGE.html [--css FILE.css ...] --out PROPOSAL.json   # step 2: from the site
  python3 -I wss_theme.py from-image SCREENSHOT.png --name NAME --out PROPOSAL.json   # step 2 fallback: from a screenshot

theme.json - the roles (any missing one is the Jedox standard, listed by the check):
  {"name": "Northwind", "header": "#0B3D91", "accent": "#E86A10", "background": "#F4F6FA", "font": "Helvetica Neue",
   "actual": "#0B3D91", "budget": "#9CA3AF", "forecast": "#6D28D9", "better": "#0072B2", "worse": "#D55E00",
   "logo": "northwind_logo.png", "status": "approved" | "proposal", "sources": {"header": "meta theme-color ...", ...}}
  Colours as #RGB, #RRGGBB, RRGGBB or rgb(r, g, b) - stored as #RRGGBB. "version" is written by save.

What the check refuses (ERROR - the theme is not used until it is fixed):
  - an unknown key, a colour it cannot read, a name that is not plain text;
  - text contrast below 4.5:1 (white header text on "header", body text on "background"); bold titles and button labels
    (accent text on the white card, white on the accent button) below 3:1 (large / bold text, as the Jedox standard);
  - a chart colour (actual, budget, forecast, better, worse) below 3:1 against the white card (the standard's own value
    for a role is kept as it is - the Budget grey is the IBCS plan grey);
  - better / worse that colour-blind readers cannot tell apart: CIE76 dE < 20 under protanopia, deuteranopia or
    tritanopia (Machado 2009) - the Jedox green / red reaches 20.6;
  - a brand colour (header or accent) within dE 20 of "worse": a brand-red title would read as a bad number;
  - two scenarios within dE 15 of each other; a theme colour within dE 2 of the input blue #E9F3F7 or the lock grey
    #F0F0F0 (both stay the Jedox standard: planning cells must look like planning cells); a background darker than L* 85;
  - a logo that is not a PNG (an SVG can carry script, Non-negotiable 37), over 100 KB, or within 3:1 of the header;
  - a "proposal" theme in a real build (the mockup shows it as [proposal] first; save --approve after the user's yes).
The font is mapped to the nearest Jedox-safe font whose text is not wider than Segoe UI's (Segoe UI, Arial, Calibri) -
the layout measures text in Segoe UI, so a wider font would cut it.
"""
import base64, hashlib, html, json, math, os, re, shutil, struct, sys, zipfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN_ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))

STANDARD = {'header': '#20355F', 'accent': '#ED1979', 'background': '#F5F5F8', 'font': 'Segoe UI', 'actual': '#20355F',
            'budget': '#9CA3AF', 'forecast': '#543889', 'better': '#16A34A', 'worse': '#DC2626'}
COLOUR_ROLES = ('header', 'accent', 'background', 'actual', 'budget', 'forecast', 'better', 'worse')
KEYS = set(STANDARD) | {'name', 'logo', 'status', 'sources', 'version'}
INPUT, LOCK, WHITE, INK = '#E9F3F7', '#F0F0F0', '#FFFFFF', '#212B36'
LOGO_MAX = 100 * 1024
LOGO_H, LOGO_MAX_W = 32, 180   # in the banner: the title is 36 px high
SAFE_FONTS = ('Segoe UI', 'Arial', 'Calibri')   # not wider than Segoe UI (the layout's text measure)
FONT_MAP = {   # brand font (lower case, first word match) -> the nearest Jedox-safe font
    'segoe': 'Segoe UI', 'arial': 'Arial', 'calibri': 'Calibri', 'candara': 'Calibri', 'myriad': 'Calibri', 'corbel': 'Calibri',
    'helvetica': 'Arial', 'inter': 'Arial', 'roboto': 'Arial', 'open sans': 'Arial', 'lato': 'Arial', 'montserrat': 'Arial',
    'source sans': 'Arial', 'nunito': 'Arial', 'poppins': 'Arial', 'frutiger': 'Arial', 'univers': 'Arial', 'futura': 'Arial',
    'avenir': 'Arial', 'proxima': 'Arial', 'ibm plex sans': 'Arial', 'noto sans': 'Arial', 'work sans': 'Arial', 'raleway': 'Arial',
    'ubuntu': 'Arial', 'fira sans': 'Arial', 'pt sans': 'Arial', 'dm sans': 'Arial', 'manrope': 'Arial', 'barlow': 'Arial',
    'mulish': 'Arial', 'karla': 'Arial', 'rubik': 'Arial', 'gotham': 'Arial', 'din': 'Arial', 'sf pro': 'Arial', 'system-ui': 'Segoe UI',
    '-apple-system': 'Segoe UI', 'verdana': 'Arial', 'tahoma': 'Arial', 'trebuchet': 'Arial', 'gill sans': 'Arial', 'sans-serif': 'Segoe UI'}
SERIF = ('georgia', 'times', 'garamond', 'merriweather', 'playfair', 'didot', 'baskerville', 'cambria', 'serif', 'lora', 'bodoni')


# ------------------------------------------------------------------ colour maths
def parse_colour(v):
    """'#abc', '#aabbcc', 'aabbcc', 'rgb(1, 2, 3)' -> '#AABBCC'; None when it is no colour."""
    s = str(v or '').strip()
    m = re.fullmatch(r'(?i)rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)', s)
    if m:
        t = [int(x) for x in m.groups()]
        return '#%02X%02X%02X' % tuple(t) if all(0 <= x <= 255 for x in t) else None
    m = re.fullmatch(r'#?([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})', s)
    if not m: return None
    h = m.group(1)
    if len(h) == 3: h = ''.join(c * 2 for c in h)
    return '#' + h.upper()


def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def _lin(c): c /= 255.0; return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def _unlin(c): c = max(0.0, min(1.0, c)); return 255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)


def luminance(h):
    r, g, b = [_lin(x) for x in rgb(h)]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted([luminance(a), luminance(b)])
    return (lb + 0.05) / (la + 0.05)


def _lab(c):
    r, g, b = [_lin(x) for x in c]
    X = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047; Y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    Z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3.0) if t > 0.008856 else 7.787 * t + 16 / 116.0
    return (116 * f(Y) - 16, 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z)))


def lightness(h): return _lab(rgb(h))[0]
def delta_e(a, b): return math.dist(_lab(rgb(a)), _lab(rgb(b)))


CVD = {'protanopia': ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
       'deuteranopia': ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
       'tritanopia': ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900))}


def simulate(h, kind):
    """the colour a reader with this colour-vision deficiency sees (Machado, Oliveira, Fernandes 2009, severity 1)."""
    l = [_lin(x) for x in rgb(h)]; m = CVD[kind]
    return '#%02X%02X%02X' % tuple(int(round(_unlin(sum(m[i][j] * l[j] for j in range(3))))) for i in range(3))


def shade(h, factor):
    """the colour with its HSL lightness times factor (the hover / press shades of a button)."""
    r, g, b = [x / 255.0 for x in rgb(h)]
    mx, mn = max(r, g, b), min(r, g, b); l = (mx + mn) / 2; d = mx - mn
    if d == 0: hh = s = 0.0
    else:
        s = d / (1 - abs(2 * l - 1))
        hh = ((g - b) / d % 6) if mx == r else ((b - r) / d + 2) if mx == g else ((r - g) / d + 4)
        hh /= 6.0
    l *= factor
    c = (1 - abs(2 * l - 1)) * s; x = c * (1 - abs((hh * 6) % 2 - 1)); m_ = l - c / 2
    k = int(hh * 6) % 6
    r1, g1, b1 = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][k]
    return '#%02X%02X%02X' % tuple(int(round((v + m_) * 255)) for v in (r1, g1, b1))


def tint(h, w):
    """the colour mixed with white (w = share of white) - a light pill background."""
    return '#%02X%02X%02X' % tuple(int(round(v + (255 - v) * w)) for v in rgb(h))


# ------------------------------------------------------------------ the font
def safe_font(f):
    """(Jedox-safe font, note or None) for a brand font or a CSS font stack."""
    if not f: return 'Segoe UI', None
    fams = [x.strip().strip('"\'') for x in str(f).split(',') if x.strip().strip('"\'')]
    for fam in fams:
        lo = fam.lower()
        for sf in SAFE_FONTS:
            if lo == sf.lower(): return sf, None
        for k, v in sorted(FONT_MAP.items(), key=lambda kv: -len(kv[0])):
            if lo.startswith(k): return v, '%s -> %s (the nearest Jedox-safe font, not wider than Segoe UI)' % (fam, v)
        if any(lo.startswith(s) for s in SERIF):
            return 'Segoe UI', '%s is a serif font - no serif font is width-safe in Jedox; Segoe UI kept' % fam
    return 'Segoe UI', '%s is no known font - Segoe UI kept (Jedox-safe: %s)' % (fams[0] if fams else f, ', '.join(SAFE_FONTS))


# ------------------------------------------------------------------ PNG
def png_info(b):
    """(width, height) of PNG bytes, else None."""
    if not isinstance(b, bytes) or b[:8] != b'\x89PNG\r\n\x1a\n' or b[12:16] != b'IHDR': return None
    w, h = struct.unpack('>II', b[16:24])
    return (w, h) if w > 0 and h > 0 else None


def png_mean(b):
    """the mean colour of the logo's opaque pixels (Pillow), else None."""
    try:
        import io
        from PIL import Image
        im = Image.open(io.BytesIO(b)).convert('RGBA'); im.thumbnail((64, 64))
        raw = im.tobytes(); px = [raw[i:i + 4] for i in range(0, len(raw), 4) if raw[i + 3] > 128]
        if not px: return None
        return '#%02X%02X%02X' % tuple(int(round(sum(p[i] for p in px) / len(px))) for i in range(3))
    except Exception:
        return None


def logo_size(wh):
    """the logo's box in the banner: 32 px high, at most 180 px wide, aspect kept."""
    w, h = wh
    lw = int(round(w * LOGO_H / float(h)))
    if lw <= LOGO_MAX_W: return max(8, lw), LOGO_H
    return LOGO_MAX_W, max(8, int(round(h * LOGO_MAX_W / float(w))))


# ------------------------------------------------------------------ the strict check
def check(raw, base_dir='.', build=False):
    """-> (theme, errors, notes). theme = every role filled (the Jedox standard where the file gives none), colours
    #RRGGBB, font Jedox-safe, derived shades, the logo bytes; errors = what refuses it (module docstring)."""
    err, notes = [], []
    if not isinstance(raw, dict): return None, ['theme: a theme.json is one object {"name", "header", ...}'], notes
    unk = sorted(set(raw) - KEYS)
    if unk: err.append('theme: unknown key(s) %s - the roles are %s (and name, logo, status, sources)' % (', '.join(unk), ', '.join(sorted(STANDARD))))
    th = {'name': raw.get('name')}
    if not isinstance(th['name'], str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 ._&-]{0,39}', th['name'] or ''):
        err.append('theme: "name" is plain text (letters, digits, space . _ & -, up to 40 characters)')
    filled = []
    for r in COLOUR_ROLES:
        if r in raw:
            c = parse_colour(raw[r])
            if c is None: err.append('theme: %s "%s" is no colour (#RRGGBB, #RGB or rgb(r, g, b))' % (r, raw[r])); c = STANDARD[r]
            th[r] = c
        else:
            th[r] = STANDARD[r]; filled.append(r)
    fnt, fnote = safe_font(raw.get('font'))
    th['font'] = fnt
    if 'font' not in raw: filled.append('font')
    if fnote: notes.append('font: ' + fnote)
    if filled: notes.append('filled from the Jedox standard: ' + ', '.join('%s %s' % (r, STANDARD[r]) for r in filled))
    st = raw.get('status', 'approved')
    if st not in ('approved', 'proposal'): err.append('theme: "status" is "approved" or "proposal"')
    th['status'] = st
    if build and st == 'proposal':
        err.append('theme: %s is a proposal - show it on the mockup ([proposal]) and save it with --approve after the user\'s yes' % th['name'])
    if 'sources' in raw and not isinstance(raw['sources'], dict): err.append('theme: "sources" is {role: "where the colour comes from"}')
    th['sources'] = raw.get('sources') if isinstance(raw.get('sources'), dict) else {}
    th['version'] = raw.get('version') if isinstance(raw.get('version'), int) else None
    std = lambda r: th[r] == STANDARD[r]
    # ---- contrast
    c = contrast(WHITE, th['header'])
    if c < 4.5: err.append('contrast: white title and breadcrumb on header %s are %.1f:1 - text needs 4.5:1; take a darker header' % (th['header'], c))
    c = contrast(INK, th['background'])
    if c < 4.5: err.append('contrast: body text %s on background %s is %.1f:1 - text needs 4.5:1' % (INK, th['background'], c))
    if lightness(th['background']) < 85:
        err.append('background %s is too dark (L* %.0f, at least 85) - the bands stay a light page behind the white cards' % (th['background'], lightness(th['background'])))
    if not std('accent'):
        c = contrast(th['accent'], WHITE)
        if c < 3.0: err.append('contrast: accent %s as a panel title on the white card / white button label is %.1f:1 - bold text needs 3:1' % (th['accent'], c))
    for r in ('actual', 'budget', 'forecast', 'better', 'worse'):
        if std(r): continue
        c = contrast(th[r], WHITE)
        if c < 3.0: err.append('contrast: %s %s is %.1f:1 against the white card - a chart colour needs 3:1' % (r, th[r], c))
    # ---- colour-blind safe better / worse
    if th['better'] == th['worse']: err.append('better and worse are the same colour %s' % th['better'])
    else:
        for k in CVD:
            d = delta_e(simulate(th['better'], k), simulate(th['worse'], k))
            if d < 20:
                err.append('colour-blind: better %s and worse %s look alike under %s (dE %.1f, needs 20) - take a blue / orange '
                           'pair such as #0072B2 / #D55E00, or keep the Jedox green / red' % (th['better'], th['worse'], k, d))
                break
    # ---- brand vs negative
    for r in ('header', 'accent'):
        d = delta_e(th[r], th['worse'])
        if d < 20:
            sug = suggest_worse(th)
            err.append('brand: %s %s is close to "worse" %s (dE %.1f) - a brand-coloured title would read as a bad number; give "worse" '
                       'another colour%s or keep the brand colour out of the %s' % (r, th[r], th['worse'], d,
                                                                              (' (%s passes every check here)' % sug) if sug else '', r))
    for r in ('better', 'worse'):   # information only: an Actual series in the good / bad colour reads as a judgement
        if delta_e(th['actual'], th[r]) < 20: notes.append('actual %s is close to "%s" %s - an Actual series may read as %s' % (th['actual'], r, th[r], 'good' if r == 'better' else 'bad'))
    # ---- scenarios, input and lock
    sc = ('actual', 'budget', 'forecast')
    for i in range(3):
        for j in range(i + 1, 3):
            d = delta_e(th[sc[i]], th[sc[j]])
            if d < 15: err.append('scenarios: %s %s and %s %s look alike (dE %.1f, needs 15)' % (sc[i], th[sc[i]], sc[j], th[sc[j]], d))
    # a theme colour that IS a Jedox colour of another role: applying the theme again (after a --layout) would remap it
    src_ = {'#20355F': ('header', 'actual'), '#ED1979': ('accent',), '#B2135B': ('accent',), '#770D3D': ('accent',),
            '#F5F5F8': ('background',), '#9CA3AF': ('budget',), '#543889': ('forecast',), '#16A34A': ('better',), '#DC2626': ('worse',)}
    for r in COLOUR_ROLES:
        own = src_.get(th[r])
        if own and r not in own:
            err.append('%s %s is the Jedox %s colour - a re-applied theme could not tell the two apart; take a neighbouring colour '
                       '(e.g. %s)' % (r, th[r], own[0], shade(th[r], 0.97)))
    for r in COLOUR_ROLES:
        for nm, ref in (('the input blue', INPUT), ('the lock grey', LOCK)):
            if th[r] == STANDARD[r]: continue
            d = delta_e(th[r], ref)
            if d < 2: err.append('input / lock: %s %s is %s %s (dE %.1f) - planning cells must stay recognisable' % (r, th[r], nm, ref, d))
    # ---- logo
    th['logo'] = None
    if raw.get('logo'):
        lp = raw['logo'] if os.path.isabs(str(raw['logo'])) else os.path.join(base_dir, str(raw['logo']))
        if not str(lp).lower().endswith('.png'):
            err.append('logo: %s - PNG only (an SVG can carry script, Non-negotiable 37; JPG / GIF: save it as PNG)' % os.path.basename(str(lp)))
        elif not os.path.isfile(lp): err.append('logo: %s not found next to the theme' % lp)
        else:
            b = open(lp, 'rb').read()
            wh = png_info(b)
            if not wh: err.append('logo: %s is no PNG file (the file content)' % os.path.basename(lp))
            elif len(b) > LOGO_MAX: err.append('logo: %s is %d KB - at most 100 KB (a large image slows opening)' % (os.path.basename(lp), -(-len(b) // 1024)))
            else:
                mean = png_mean(b)
                if mean and contrast(mean, th['header']) < 3.0:
                    err.append('logo: its colours (mean %s) are %.1f:1 against the header %s - it would not show; use the light / '
                               'negative version of the logo or another header' % (mean, contrast(mean, th['header']), th['header']))
                th['logo'] = {'file': lp, 'bytes': b, 'px': wh, 'box': logo_size(wh), 'sha': hashlib.sha1(b).hexdigest()[:12]}
    th['accent_dark'], th['accent_darker'] = shade(th['accent'], 0.75), shade(th['accent'], 0.5)
    if th['accent'] == STANDARD['accent']: th['accent_dark'], th['accent_darker'] = '#B2135B', '#770D3D'   # the standard's own shades
    th['font_css'] = '"%s",Arial,sans-serif' % th['font'] if th['font'] != 'Arial' else 'Arial,sans-serif'
    return th, err, notes


WORSE_CANDIDATES = ('#DC2626', '#D55E00', '#B45309', '#B91C1C', '#7C2D12', '#9F1239')


def suggest_worse(th):
    """the first "worse" colour that clashes with no brand colour, reaches 3:1 on white and stays colour-blind safe."""
    for c in WORSE_CANDIDATES:
        if c == th['worse'] or any(delta_e(th[r], c) < 20 for r in ('header', 'accent')) or contrast(c, WHITE) < 3.0: continue
        if all(delta_e(simulate(th['better'], k), simulate(c, k)) >= 20 for k in CVD): return c
    return None


def load(path, build=False):
    """the checked theme of a theme.json file -> (theme, errors, notes)."""
    try: raw = json.load(open(path, encoding='utf8'))
    except (OSError, ValueError) as e: return None, ['theme: %s cannot be read (%s)' % (path, e)], []
    th, err, notes = check(raw, os.path.dirname(os.path.abspath(path)), build)
    if th: th['path'] = os.path.abspath(path)
    return th, err, notes


def colours(th):
    """every colour a themed report may show beyond the Jedox tokens (the validator's and html_check's token set)."""
    return {th[r] for r in COLOUR_ROLES} | {th['accent_dark'], th['accent_darker'], tint(th['better'], 0.8), tint(th['worse'], 0.8)}


def summary(th):
    v = (' v%d' % th['version']) if th.get('version') else ''
    return '%s%s (header %s, accent %s, background %s, font %s, actual %s, budget %s, forecast %s, better %s, worse %s%s)' % (
        th['name'], v, th['header'], th['accent'], th['background'], th['font'], th['actual'], th['budget'], th['forecast'],
        th['better'], th['worse'], ', logo %dx%d' % th['logo']['box'] if th.get('logo') else '')


def sidecar(th):
    """what OUT.theme.json keeps for the checks (wss_check_all.py passes it to the validator)."""
    out = {k: th[k] for k in ('name', 'version', 'status', 'font') + COLOUR_ROLES}
    out.update({'derived': sorted(colours(th) - {th[r] for r in COLOUR_ROLES}), 'path': th.get('path'),
                'logo': ({'sha': th['logo']['sha'], 'box': list(th['logo']['box'])} if th.get('logo') else None)})
    return out


# ------------------------------------------------------------------ store (outside the plugin), versions
def _inside(p, root):
    p, root = os.path.realpath(p), os.path.realpath(root)
    return p == root or p.startswith(root + os.sep)


def save(path, store, approve=False):
    """store DIR/<name>/theme.json (+ the logo); a different earlier one is kept as theme.vN.json. Refused inside the
    plugin folder (a reinstall replaces it)."""
    roots = [PLUGIN_ROOT] + ([os.environ['CLAUDE_PLUGIN_ROOT']] if os.environ.get('CLAUDE_PLUGIN_ROOT') else [])
    if any(_inside(store, r) for r in roots):
        return ['store: %s is inside the plugin folder - a reinstall replaces it; keep themes with the customer project' % store], None
    raw = json.load(open(path, encoding='utf8'))
    if approve: raw['status'] = 'approved'
    th, err, notes = check(raw, os.path.dirname(os.path.abspath(path)))
    if err: return err, None
    slug = re.sub(r'[^a-z0-9]+', '-', th['name'].lower()).strip('-')
    d = os.path.join(store, slug); os.makedirs(d, exist_ok=True)
    cur = os.path.join(d, 'theme.json')
    vers = sorted(int(m.group(1)) for f in os.listdir(d) for m in [re.match(r'theme\.v(\d+)\.json$', f)] if m)
    out = {k: v for k, v in raw.items() if k != 'version'}
    if th.get('logo'):
        out['logo'] = 'logo.png'
    old = json.load(open(cur, encoding='utf8')) if os.path.isfile(cur) else None
    old_logo = open(os.path.join(d, 'logo.png'), 'rb').read() if os.path.isfile(os.path.join(d, 'logo.png')) else None
    same = old is not None and {k: v for k, v in old.items() if k != 'version'} == out and \
        (old_logo == (th['logo']['bytes'] if th.get('logo') else old_logo))
    if same: return [], cur
    n = (old.get('version') or (vers[-1] if vers else 0)) if old else 0
    if old is not None:   # keep the earlier one
        keep = dict(old)
        if old_logo is not None and old.get('logo'):
            open(os.path.join(d, 'logo.v%d.png' % n), 'wb').write(old_logo); keep['logo'] = 'logo.v%d.png' % n
        json.dump(keep, open(os.path.join(d, 'theme.v%d.json' % n), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    if th.get('logo'): open(os.path.join(d, 'logo.png'), 'wb').write(th['logo']['bytes'])
    out['version'] = n + 1
    json.dump(out, open(cur, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    return [], cur


def versions(d):
    out = []
    for f in sorted(os.listdir(d)):
        if re.match(r'theme(\.v\d+)?\.json$', f):
            j = json.load(open(os.path.join(d, f), encoding='utf8'))
            out.append((j.get('version'), f, j.get('status', 'approved'), j.get('header'), j.get('accent')))
    return sorted(out, key=lambda x: x[0] or 0)


# ------------------------------------------------------------------ apply to a compiled .wss
def _maps(th):
    scen = {'#20355F': th['actual'], '#9CA3AF': th['budget'], '#543889': th['forecast'], '#ED1979': th['accent'],
            '#16A34A': th['better'], '#DC2626': th['worse']}
    return scen


def _walk(o, fn, path=()):
    """o with fn(path, value) applied to every string; -> (new object, changed?)."""
    if isinstance(o, dict):
        ch = False; n = {}
        for k, v in o.items():
            n[k], c = _walk(v, fn, path + (k,)); ch = ch or c
        return n, ch
    if isinstance(o, list):
        ch = False; n = []
        for i, v in enumerate(o):
            x, c = _walk(v, fn, path + ('[]',)); n.append(x); ch = ch or c
        return n, ch
    if isinstance(o, str):
        x = fn(path, o)
        return x, x != o
    return o, False


HEXRX = re.compile(r'#[0-9A-Fa-f]{6}\b')


def _sub_hex(s, m_):
    return HEXRX.sub(lambda q: m_.get(q.group(0).upper(), q.group(0)), s)


def _font(s, th):
    return s.replace('Segoe UI', th['font']) if th['font'] != 'Segoe UI' else s


def _el_rule(kind, th):
    """fn(path, value) for one element kind: which role each Jedox colour of that element plays."""
    scen = _maps(th)
    hdr = {'#20355F': th['header']}
    bg = {'#F5F5F8': th['background']}
    acc = {'#ED1979': th['accent'], '#B2135B': th['accent_dark'], '#770D3D': th['accent_darker']}
    gw = {'#16A34A': th['better'], '#DC2626': th['worse']}
    fontkeys = ('family', 'fontFamily', 'Type', 'font-family', 'fontfamily')

    def fn(path, v):
        last = path[-1] if path else ''
        if last in fontkeys: return _font(v, th)
        if not HEXRX.search(v): return v
        if kind == 'conf:canvas':   # the grid: banner = header, bands / backdrop = background, the filter rule = accent
            if last in ('bgcolor', '_bgcolor', 'backdropColor'): return _sub_hex(v, dict(hdr, **bg))
            if last.startswith('border'): return _sub_hex(v, acc)
            return v
        if kind == 'Label':
            if last in ('bgColor', 'bgcolor'): return _sub_hex(v, hdr)
            if last == 'color': return _sub_hex(v, acc)
            return v
        if kind == 'Button':
            if 'bgColor' in path or last in ('bgcolor',): return _sub_hex(v, dict(acc, **hdr))
            return v
        if kind == 'kpi':
            if 'themes' in path or (len(path) >= 2 and path[-2] == 'indicator' and last == 'color'): return _sub_hex(v, gw)
            return v
        if kind == 'dchart':
            if last in ('StartBarColor', 'EndBarColor', 'SubtotalColor'): return _sub_hex(v, hdr)
            if last in ('PositiveColor', 'NegativeColor'): return _sub_hex(v, gw)
            if 'ColorAxis' in path or 'Font' in path or 'style' in path or last in ('gridLineColor', 'backgroundColor', 'borderColor', 'BackColor'):
                return v
            if last in ('Color', 'color') or (path[-2:] == ('colors', '[]') if len(path) >= 2 else False):
                return _sub_hex(v, scen)
            return v
        return v
    return fn


def _kind(props):
    if props.get('type') == 'conf': return 'conf:' + (props.get('kind') or '')
    return props.get('formel_type') or props.get('type') or ''


EL_RE = re.compile(r'<worksheet_element>.*?</worksheet_element>', re.S)
PROP_RE = re.compile(r'(<wse_property key="([^"?]+)[^"]*"><vt_value><vt_string>)(.*?)(</vt_string>)', re.S)


def _theme_element(el, th):
    props = {m.group(2): html.unescape(m.group(3)) for m in PROP_RE.finditer(el)}
    kind = _kind(props)
    if kind == 'widget': return el   # a certified widget's HTML is never edited - its colours come from the feed
    fn = _el_rule(kind, th)

    def one(m):
        key, raw = m.group(2), m.group(3)
        val = html.unescape(raw)
        if not val[:1] in ('{', '['): return m.group(0)
        try: obj = json.loads(val)
        except ValueError: return m.group(0)
        new, ch = _walk(obj, fn, (key,))
        if not ch: return m.group(0)
        return m.group(1) + html.escape(json.dumps(new, separators=(',', ':'), ensure_ascii=False), quote=False) + m.group(4)
    return PROP_RE.sub(one, el)


def _theme_styles(x, th):
    """styles.xml: the font name; navy fills / borders = header, pink fills = accent; in the conditional formats the
    3 px scenario bar under a version header = its scenario, the good / bad fonts = better / worse, other navy = header."""
    if th['font'] != 'Segoe UI': x = x.replace('<name val="Segoe UI"/>', '<name val="%s"/>' % th['font'])
    H = lambda c: 'FF' + c.lstrip('#')
    def sec(name, f):
        nonlocal x
        m = re.search(r'(<%s[^>]*>)(.*?)(</%s>)' % (name, name), x, re.S)
        if m: x = x[:m.start(2)] + f(m.group(2)) + x[m.end(2):]
    def one_pass(mp, scen=None):   # ONE substitution per colour (a theme colour is never replaced a second time)
        def f(s):
            def r(q):
                tbl = scen if (scen and q.group(1)) else mp
                c = tbl.get(q.group(2).upper())
                return (q.group(1) or '') + 'rgb="%s"' % (H(c) if c else 'FF' + q.group(2))
            return re.sub(r'(<bottom style="thick"><color )?rgb="FF([0-9A-Fa-f]{6})"', r, s)
        return f
    sec('fills', one_pass({'20355F': th['header'], 'ED1979': th['accent']}))
    sec('borders', one_pass({'20355F': th['header']}))
    sec('dxfs', one_pass({'20355F': th['header'], '16A34A': th['better'], 'DC2626': th['worse']},
                         {'20355F': th['actual'], '9CA3AF': th['budget'], '543889': th['forecast']}))
    return x


def _theme_sheet(x, th):
    """sheet cells: a quoted colour in a formula (a widget feed's COL_V / COL_C / sc: the scenario colour) = its role."""
    scen = _maps(th)
    return re.sub(r'(&quot;|")(#[0-9A-Fa-f]{6})(&quot;|")', lambda q: q.group(1) + scen.get(q.group(2).upper(), q.group(2)) + q.group(3), x)


def apply_wss(src, dst, th):
    """a compiled report in the theme (role by role - module docstring). The input file is read whole first, so src may
    be dst."""
    with zipfile.ZipFile(src) as z:
        items = [(i, z.read(i.filename)) for i in z.infolist()]
    tmp = dst + '.theme.tmp'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info, b in items:
            n = info.filename
            if n.endswith('.xml') and (n.startswith('xl/embeddings/embeddedObject') or n.startswith('xl/worksheets/sheet') or n == 'xl/styles.xml'):
                t = b.decode('utf8')
                if n == 'xl/styles.xml': t2 = _theme_styles(t, th)
                elif n.startswith('xl/worksheets/'): t2 = _theme_sheet(t, th)
                else: t2 = EL_RE.sub(lambda m: _theme_element(m.group(0), th), t)
                b = t2.encode('utf8')
            zo.writestr(info, b, compress_type=zipfile.ZIP_DEFLATED)
    os.replace(tmp, dst)


# ------------------------------------------------------------------ the logo element (the compiler adds it before the layout)
LOGO_NAME, LOGO_SHEET = 'imgLogo', 'Parameter'


def logo_element(th):
    """the worksheet element of the logo (an img on the hidden Parameter sheet, as Overview_Dashboard keeps its pictures):
    payload = base64(zlib(PNG))."""
    w, h = th['logo']['box']
    pl = base64.b64encode(zlib.compress(th['logo']['bytes'], 9)).decode('ascii')
    P = lambda k, v, t='string': '<wse_property key="%s"><vt_value><vt_%s>%s</vt_%s></vt_value></wse_property>' % (k, t, v, t)
    return ('<worksheet_element><wse_properties>' + P('img_name', LOGO_NAME) + P('img_type', 'image/png') + P('type?ro', 'img') +
            P('locked', 'false', 'bool') + P('lctn?=f&amp;f:d&amp;f:f=7', '=$Z$2:$Z$2') + P('zindex', '90', 'number') +
            P('pos_offsets', '[0,0]') + P('display', 'true', 'bool') + P('ui', 'default') + P('style', '{}') + P('payload', pl) +
            P('size', '[%d,%d]' % (w, h)) + '</wse_properties></worksheet_element>')


def add_logo(path, th):
    """the logo element on the Parameter sheet of a compiled scratch file (in place)."""
    import wss_ops as O
    b = O.Book(path)
    _, emb = b.sheets[LOGO_SHEET]
    x = b.f.get(emb) or ''
    if '</worksheet_elements>' in x: x = x.replace('</worksheet_elements>', logo_element(th) + '</worksheet_elements>', 1)
    elif '<worksheet_elements/>' in x: x = x.replace('<worksheet_elements/>', '<worksheet_elements>' + logo_element(th) + '</worksheet_elements>', 1)
    else: raise ValueError('the Parameter sheet has no element part')
    b.f[emb] = x; b.save(path)
    w, h = th['logo']['box']
    return {'name': LOGO_NAME, 'sheet': LOGO_SHEET, 'width': w, 'height': h}


# ------------------------------------------------------------------ HTML (html-kit pages, the mockup)
def kit_vars(th):
    return {'--navy': th['header'], '--pink': th['accent'], '--pink-hover': th['accent_dark'], '--band': th['background'],
            '--actual': th['actual'], '--budget': th['budget'], '--forecast': th['forecast'], '--best': th['better'],
            '--worst': th['worse'], '--strategic': th['accent'], '--pos': th['better'], '--neg': th['worse'],
            '--pos-bg': tint(th['better'], 0.8), '--neg-bg': tint(th['worse'], 0.8), '--font': th['font_css']}


def apply_html(text, th):
    """an html-kit page: one marked :root block after the kit's own overrides the role variables (header, accent, band,
    the scenarios, good / bad, the font); a page themed before gets its block replaced. A page without the kit's :root
    is refused."""
    over = '/*jx-theme*/:root{' + ''.join('%s:%s;' % kv for kv in kit_vars(th).items()) + '}'
    old = re.search(r'/\*jx-theme\*/:root\{[^}]*\}', text)
    if old: return text[:old.start()] + over + text[old.end():]
    m = re.search(r':root\s*\{[^}]*--navy\s*:[^}]*\}', text)
    if not m: raise ValueError('no html-kit :root block in the page - inline assets/html-kit.css first')
    return text[:m.end()] + '\n' + over + text[m.end():]


def apply_mockup(text, th):
    """the mockup page (wss_mockup.py): its banner, titles, rule and bands in the theme; a proposal says so on top."""
    t = text
    for a, b in (('#20355F', th['header']), ('#ED1979', th['accent']), ('#F5F5F8', th['background'])):
        t = re.sub(re.escape(a), b, t, flags=re.I)
    if th['font'] != 'Segoe UI': t = t.replace('"Segoe UI"', '"%s"' % th['font'])
    tag = '<div style="font:600 12px Arial,sans-serif;color:#212B36;background:#FFF7D6;border:1px solid #F59E0B;padding:6px 10px;margin:0 0 8px 0">%s</div>'
    # every role of the theme as a swatch above the canvas: the charts are grey boxes in a mockup, so the approval sees the
    # scenario and good / bad colours here
    sw = lambda c: '<span style="display:inline-block;width:12px;height:12px;background:%s;border:1px solid #9CA3AF;vertical-align:-2px;margin:0 3px 0 8px"></span>' % c
    strip = ('<div style="font:12px Arial,sans-serif;color:#212B36;background:#FFFFFF;border:1px solid #E5E7EB;padding:6px 10px;margin:0 0 8px 0">'
             '<b>Theme %s%s</b>%s%s font %s%s</div>') % (
        html.escape(th['name']), (' v%d' % th['version']) if th.get('version') else '',
        ''.join('%s%s %s' % (sw(th[r]), r, th[r]) for r in COLOUR_ROLES),
        ''.join('%s%s %s' % (sw(th[k]), lab, th[k]) for k, lab in (('accent_dark', 'button hover'),)),
        html.escape(th['font']), (' &middot; logo %dx%d' % th['logo']['box']) if th.get('logo') else '')
    t = re.sub(r'(<body[^>]*>)', lambda q: q.group(1) + strip, t, count=1)
    if th.get('status') == 'proposal':
        src = th.get('sources') or {}
        items = ['%s %s%s' % (r, th[r], (' (%s)' % src[r]) if src.get(r) else ' (Jedox standard)') for r in COLOUR_ROLES]
        line = '[proposal] theme %s - %s; font %s%s. Confirm or change before the build.' % (
            html.escape(th['name']), html.escape('; '.join(items)), html.escape(th['font']), (' (%s)' % html.escape(src['font'])) if src.get('font') else '')
        t = re.sub(r'(<body[^>]*>)', lambda q: q.group(1) + tag % line, t, count=1)
    return t


# ------------------------------------------------------------------ step 2: a proposal from the customer's website
CSS_COLOUR = re.compile(r'(#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b|rgb\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*\))')


def _neutral(c):
    r, g, b = rgb(c); return max(r, g, b) - min(r, g, b) < 24   # greys, black, white


def _rules(css):
    """[(selector, {prop: value})] of a style sheet (comments out; no @import / url() is ever followed)."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    out = []
    for m in re.finditer(r'([^{}@]+)\{([^{}]*)\}', css):
        props = {}
        for d in m.group(2).split(';'):
            if ':' in d:
                k, v = d.split(':', 1); props[k.strip().lower()] = v.strip()
        out.append((m.group(1).strip(), props))
    return out


def _finish(th, src):
    """a proposal made to pass the check, every change said in its source: a header too light for white text and an
    accent too light for 3:1 on white darken; Actual = the header; "worse" moves off a brand red (and "better" to blue
    when the pair would not stay colour-blind safe); a colour that is another role's Jedox colour moves a shade."""
    if th.get('header') and contrast(WHITE, th['header']) < 4.5:
        c0, c = th['header'], th['header']; f = 1.0
        while contrast(WHITE, c) < 4.5 and f > 0.2: f -= 0.05; c = shade(c0, f)
        th['header'] = c; src['header'] += ' - darkened from %s for white text (4.5:1)' % c0
    if th.get('accent') and contrast(th['accent'], WHITE) < 3.0:
        c0, c = th['accent'], th['accent']; f = 1.0
        while contrast(c, WHITE) < 3.0 and f > 0.2: f -= 0.05; c = shade(c0, f)
        th['accent'] = c; src['accent'] += ' - darkened from %s for 3:1 on white' % c0
    if th.get('header'): th['actual'] = th['header']; src['actual'] = 'the header colour (Actual = the brand primary)'
    for cand in ('#DC2626', '#D55E00', '#B45309'):   # "worse": the first that clashes with no brand colour and stays colour-blind safe
        t_ = dict(th, worse=cand); t_.pop('font', None)
        _, e_, _ = check(dict(t_, name='x'))
        if not [x for x in e_ if x.startswith(('brand:', 'colour-blind:'))]:
            if cand != STANDARD['worse']: th['worse'] = cand; src['worse'] = '%s instead of the Jedox red - the brand colour is close to red' % cand
            if cand != STANDARD['worse'] and delta_e(simulate(STANDARD['better'], 'deuteranopia'), simulate(cand, 'deuteranopia')) < 20:
                th['better'] = '#0072B2'; src['better'] = '#0072B2 (blue) - colour-blind safe against "worse" %s' % cand
            break
    jedox_src = {'#20355F', '#ED1979', '#B2135B', '#770D3D', '#F5F5F8', '#9CA3AF', '#543889', '#16A34A', '#DC2626'}
    for r in ('header', 'accent', 'background', 'actual'):
        if th.get(r) in jedox_src and th[r] != STANDARD[r] and not (r == 'actual' and th[r] == th.get('header') == STANDARD['header']):
            c0 = th[r]; th[r] = shade(c0, 0.97); src[r] = src.get(r, '') + ' - moved a shade from %s (a Jedox colour of another role)' % c0
    return th


def propose(site, page, css_files):
    """-> (proposal theme dict with "sources", lines). Only the given page and its own style sheets (already saved by the
    agent from the given site) are read; nothing is fetched here."""
    lines, src, th = [], {}, {'name': re.sub(r'[^A-Za-z0-9 ._&-]', '', re.sub(r'^(https?://)?(www\.)?', '', site.strip(), flags=re.I).split('/')[0].split('.')[0].title())[:40] or 'Customer',
                                'status': 'proposal'}
    sheets = [(os.path.basename(page) + ' <style>', s) for s in re.findall(r'<style[^>]*>(.*?)</style>', open(page, encoding='utf8', errors='ignore').read(), re.S)]
    for f in css_files: sheets.append((os.path.basename(f), open(f, encoding='utf8', errors='ignore').read()))
    doc = open(page, encoding='utf8', errors='ignore').read()
    # 1) <meta name="theme-color">
    m = re.search(r'<meta[^>]+name=["\']theme-color["\'][^>]*content=["\']([^"\']+)', doc, re.I) or \
        re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*name=["\']theme-color', doc, re.I)
    if m and parse_colour(m.group(1)): th['header'] = parse_colour(m.group(1)); src['header'] = '<meta name="theme-color"> of %s' % site
    # 2) CSS: custom properties by name, then header / nav / button rules
    seen = {}
    for nm, css in sheets:
        for sel, props in _rules(css):
            for k, v in props.items():
                for c in CSS_COLOUR.findall(v):
                    cc = parse_colour(c)
                    if cc and not _neutral(cc): seen.setdefault(cc, []).append('%s %s { %s }' % (nm, sel[:40], k))
                if k.startswith('--') and parse_colour(v):
                    cc = parse_colour(v)
                    if re.search(r'accent|secondary|highlight|cta', k):   # first: "--brand-accent" is an accent, not the brand primary
                        if 'accent' not in th and not _neutral(cc): th['accent'] = cc; src['accent'] = '%s %s' % (nm, k)
                    elif re.search(r'primary|brand|main', k) and 'header' not in th and not _neutral(cc): th['header'] = cc; src['header'] = '%s %s' % (nm, k)
            bgc = parse_colour((CSS_COLOUR.findall(props.get('background-color') or props.get('background') or '') or [''])[0])
            if bgc and not _neutral(bgc):
                if re.search(r'(^|[\s,.#])(header|nav|navbar|site-header|masthead|top-bar|topbar)\b', sel, re.I) and 'header' not in th:
                    th['header'] = bgc; src['header'] = '%s %s { background }' % (nm, sel[:40])
                elif re.search(r'(button|\.btn|cta|\.button)', sel, re.I) and 'accent' not in th:
                    th['accent'] = bgc; src['accent'] = '%s %s { background }' % (nm, sel[:40])
            if re.search(r'(^|[\s,])(body|html)\b', sel, re.I) and props.get('font-family') and 'font' not in th:
                th['font'] = props['font-family']; src['font'] = '%s %s { font-family: %s }' % (nm, sel[:30], props['font-family'][:40])
    # 3) the most used brand colours when no rule named them: the darkest = header, the most saturated other = accent
    ranked = sorted(seen, key=lambda c: -len(seen[c]))
    if 'header' not in th and ranked:
        c = min(ranked[:6], key=lightness); th['header'] = c; src['header'] = 'most used dark colour (%d uses, e.g. %s)' % (len(seen[c]), seen[c][0])
    if 'accent' not in th:
        cand = [c for c in ranked[:8] if c != th.get('header') and delta_e(c, th.get('header', c)) > 25]
        if cand: c = cand[0]; th['accent'] = c; src['accent'] = 'most used other brand colour (%d uses, e.g. %s)' % (len(seen[c]), seen[c][0])
    # 4) logo candidates: an <img> in the header with "logo", then og:image (URLs only - the user supplies the PNG)
    logos = []
    hd = re.search(r'<header\b.*?</header>', doc, re.S | re.I)
    for im in re.findall(r'<img\b[^>]*>', hd.group(0) if hd else doc, re.I):
        if re.search(r'logo', im, re.I):
            s_ = re.search(r'src=["\']([^"\']+)', im)
            if s_: logos.append(('header <img> with "logo"', s_.group(1)))
    og = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]*content=["\']([^"\']+)', doc, re.I)
    if og: logos.append(('<meta property="og:image">', og.group(1)))
    _finish(th, src)
    th['sources'] = src
    for r in COLOUR_ROLES + ('font',):
        v_ = safe_font(th['font'])[0] if r == 'font' and th.get('font') else th.get(r, STANDARD[r])
        lines.append('%-10s %-9s %s' % (r, v_, src.get(r, 'Jedox standard (nothing on the site)')))
    for w_, u_ in logos: lines.append('logo       %s - %s (download it as PNG, max 100 KB, and confirm the customer allows its use)' % (u_, w_))
    if not logos: lines.append('logo       none found on the page - ask the user for a PNG (max 100 KB)')
    return th, lines


def _chroma(c):
    _, a, b = _lab(rgb(c)); return math.hypot(a, b)


def _palette(im, n=16):
    """[(colour, share)] of an RGB image, the most frequent first: the exact screen colours, near ones (dE < 4: anti-aliased
    edges, gradients) counted with the most frequent of them - a solid brand area keeps its own code."""
    cols = sorted(im.getcolors(im.width * im.height) or [], reverse=True)
    tot = float(sum(c for c, _ in cols)) or 1.0
    labs, clusters = {}, []
    lab = lambda h: labs.setdefault(h, _lab(rgb(h)))
    for c, px in cols[:2000]:
        h = '#%02X%02X%02X' % tuple(px[:3])
        for cl in clusters:
            if math.dist(lab(cl[0]), lab(h)) < 4: cl[1] += c; break
        else:
            if len(clusters) < 64: clusters.append([h, c])
    clusters.sort(key=lambda x: -x[1])
    return [(h, c / tot) for h, c in clusters[:n]]


def from_image(path, name=None):
    """-> (proposal theme with "sources", lines): the colours of a website SCREENSHOT (the fallback when the site cannot
    be read): the header = the dominant colour of the top band (or its darkest brand colour on a white header), the
    accent = the most saturated other colour, the background = a tinted page colour (white = the Jedox band kept).
    Screen colours can be a few units off the brand's own codes - the user confirms them on the mockup."""
    from PIL import Image
    im = Image.open(path).convert('RGB')
    if im.width > 480: im = im.resize((480, max(1, int(im.height * 480.0 / im.width))), Image.NEAREST)   # no blending of colours
    fn = os.path.basename(path)
    th, src = {'name': name or 'Customer', 'status': 'proposal'}, {}
    band = im.crop((0, 0, im.width, max(8, int(im.height * 0.12))))
    top = _palette(band)
    allp = _palette(im, 16)
    dark_top = [(c, s) for c, s in top if s >= 0.15 and lightness(c) < 60]
    if dark_top:
        c, s = dark_top[0]; th['header'] = c; src['header'] = 'screenshot %s: the header band, %d %% of its pixels' % (fn, round(s * 100))
    else:
        brand = [(c, s) for c, s in top + allp if s >= 0.002 and _chroma(c) > 20]
        if brand:
            c, s = min(brand, key=lambda x: lightness(x[0])); th['header'] = c
            src['header'] = 'screenshot %s: the darkest brand colour (the header band is light)' % fn
    acc = [(c, s) for c, s in allp if s >= 0.002 and _chroma(c) > 30 and (not th.get('header') or delta_e(c, th['header']) > 25)]
    if acc:
        c, s = max(acc, key=lambda x: _chroma(x[0])); th['accent'] = c
        src['accent'] = 'screenshot %s: the most saturated other colour, %.1f %% of the pixels' % (fn, s * 100)
    bg, s = allp[0] if allp else (None, 0)
    if bg and lightness(bg) >= 85 and _chroma(bg) > 2 and lightness(bg) < 99:
        th['background'] = bg; src['background'] = 'screenshot %s: the page colour, %d %% of the pixels' % (fn, round(s * 100))
    _finish(th, src)
    th['sources'] = src
    lines = ['%-10s %-9s %s' % (r, th.get(r, STANDARD[r]), src.get(r, 'Jedox standard (not on the screenshot)')) for r in COLOUR_ROLES]
    lines.append('font       Segoe UI  Jedox standard - a screenshot does not tell the font; give it if the brand has one')
    lines.append('logo       not taken from a screenshot - ask the user for the PNG (max 100 KB)')
    lines.append('note       screen colours can be a few units off the brand codes - confirm them on the mockup ([proposal])')
    return th, lines


# ------------------------------------------------------------------ command line
def main(a):
    if not a or a[0] in ('-h', '--help'): print(__doc__); return 0
    cmd = a[0]
    if cmd == 'check':
        th, err, notes = load(a[1])
        for n in notes: print('NOTE  ' + n)
        for e in err: print('ERROR ' + e)
        if th and not err: print('THEME: OK - ' + summary(th)); return 0
        print('THEME: FAIL (%d)' % len(err)); return 1
    if cmd == 'save':
        st = a[a.index('--store') + 1] if '--store' in a else None
        if not st: print('save THEME.json --store DIR'); return 2
        err, cur = save(a[1], st, '--approve' in a)
        for e in err: print('ERROR ' + e)
        if err: return 1
        print('SAVED: %s (version %s)' % (cur, json.load(open(cur, encoding='utf8')).get('version'))); return 0
    if cmd == 'versions':
        for v, f, s, h, ac in versions(a[1]): print('v%s  %-16s %-9s header %s accent %s' % (v, f, s, h, ac))
        return 0
    if cmd in ('apply-wss', 'apply-html'):
        th, err, notes = load(a[2], build=(cmd == 'apply-wss'))
        for e in err: print('ERROR ' + e)
        if err: return 1
        if cmd == 'apply-wss': apply_wss(a[1], a[3], th)
        else:
            page = open(a[1], encoding='utf8').read()   # read first: IN may be OUT
            open(a[3], 'w', encoding='utf8').write(apply_html(page, th))
        print('THEMED: %s - %s' % (a[3], summary(th))); return 0
    if cmd == 'from-image':   # step 2 fallback: the site cannot be read - the colours of a screenshot
        outp = a[a.index('--out') + 1]; nm = a[a.index('--name') + 1] if '--name' in a else None
        th, lines = from_image(a[1], nm)
        json.dump(th, open(outp, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
        print('PROPOSAL from the screenshot (every colour with its source) -> %s' % outp)
        for l in lines: print('  ' + l)
        _, err, notes = check(th)
        for n in notes: print('NOTE  ' + n)
        for e in err: print('ERROR ' + e)
        return 0 if not err else 1
    if cmd == 'propose':
        site = a[a.index('--site') + 1]; page = a[a.index('--html') + 1]; outp = a[a.index('--out') + 1]
        css = [a[i + 1] for i, x in enumerate(a) if x == '--css']
        th, lines = propose(site, page, css)
        json.dump(th, open(outp, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
        print('PROPOSAL (every colour with its source) -> %s' % outp)
        for l in lines: print('  ' + l)
        _, err, notes = check(th)
        for n in notes: print('NOTE  ' + n)
        for e in err: print('ERROR ' + e)
        return 0 if not err else 1
    print(__doc__); return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
