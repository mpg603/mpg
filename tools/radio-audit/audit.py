#!/usr/bin/env python3
"""Audits every Radio Somewhere edition using the real widget in a real browser. Development tool only.

    pip install playwright numpy pillow scikit-image
    npm pack flag-icons && tar xzf flag-icons-*.tgz
    python3 tools/radio-audit/audit.py radio.json package/flags/4x3 OUTPUT_DIR
radio.json is the file on the radio-data branch. No audio is played and no station or outside site is contacted.
"""
import sys, os, json, threading, functools, http.server, collections, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage import color as skc
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_PATH, FLAGDIR, OUT = sys.argv[1:4]
DATA = open(DATA_PATH, 'rb').read()
PORT = 8791

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()

fixture = {'body': DATA}
def route(r):
    u = r.request.url
    if u.startswith('http://127.0.0.1:%d' % PORT): return r.continue_()
    if 'radio-data/radio.json' in u:
        return r.fulfill(body=fixture['body'], content_type='application/json', headers={'access-control-allow-origin': '*'})
    if 'flagcdn.com' in u:
        p = os.path.join(FLAGDIR, u.rsplit('/', 1)[1][:-4] + '.svg')
        if os.path.exists(p): return r.fulfill(path=p, content_type='image/svg+xml')
    r.abort()

def open_page(browser, w, h, mobile=False):
    ctx = browser.new_context(viewport={'width': w, 'height': h}, reduced_motion='reduce', is_mobile=mobile, has_touch=mobile)
    pg = ctx.new_page(); pg.route('**/*', route)
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html?radioaudit' % PORT)
    pg.wait_for_function('window.radioAudit&&radioAudit.info().places', timeout=30000)
    if mobile: pg.locator('[data-go="where"]').first.click(); pg.wait_for_timeout(1500)
    pg.wait_for_timeout(6000)
    return pg, errs

# ---------------- colour maths ----------------
def rgb(h): return [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
def lum(c):
    q = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * q[0] + .7152 * q[1] + .0722 * q[2]
def contrast(a, b):
    x, y = lum(a), lum(b); return (max(x, y) + .05) / (min(x, y) + .05)
def lab(h): return skc.rgb2lab(np.array([[rgb(h)]]))[0, 0]
def de(a, b): return float(skc.deltaE_ciede2000(lab(a), lab(b)))
# Machado, Oliveira and Fernandes (2009), severity 1.0, applied in linear light
CVD = {'protanopia': [[.152286, 1.052583, -.204868], [.114503, .786281, .099216], [-.003882, -.048116, 1.051998]],
       'deuteranopia': [[.367322, .860646, -.227968], [.280085, .672501, .047413], [-.01182, .04294, .968881]],
       'tritanopia': [[1.255528, -.076749, -.178779], [-.078411, .930809, .147602], [.004733, .691367, .3039]],
       'grayscale': [[.2126, .7152, .0722]] * 3}
def simulate(img, m):
    a = np.asarray(img.convert('RGB'), dtype=np.float32) / 255
    lin = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    lin = np.clip(lin @ np.array(m, dtype=np.float32).T, 0, 1)
    out = np.where(lin <= .0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - .055)
    return Image.fromarray((out * 255 + .5).astype(np.uint8))

# ---------------- what is measured in the page ----------------
PROBE = r"""() => {
  const root = document.getElementById('rd'), px = s => { const m = s.match(/[\d.]+/g); return m ? m.slice(0,3).map(v=>v/255).concat(m[3]===undefined?1:+m[3]) : null };
  const behind = e => { for (; e && e !== document.body; e = e.parentElement) { const c = px(getComputedStyle(e).backgroundColor); if (c && c[3] > .5) return c.slice(0,3) } return null };
  const pairs = [], add = (label, e, fgProp, need, kind) => { if (!e || !e.offsetParent || (!e.textContent.trim() && kind === 'text')) return;
    const fg = px(getComputedStyle(e)[fgProp || 'color']), bg = behind(fgProp === 'backgroundColor' ? e.parentElement : e); if (fg && bg) pairs.push({label, fg: fg.slice(0,3), bg, need, kind}) };
  const q = s => root.querySelector(s);
  add('title', q('#rd-h'), 0, 4.5, 'text'); add('locality', q('#rd-country'), 0, 3, 'text'); add('country name', q('#rd-nation'), 0, 4.5, 'text');
  add('station', q('#rd-station'), 0, 4.5, 'text'); add('language', q('#rd-ctx'), 0, 4.5, 'text'); add('status', q('#rd-status'), 0, 4.5, 'text'); add('time', q('#rd-time'), 0, 4.5, 'text');
  add('selected preset number', q('.rd-key[aria-pressed=true]'), 0, 4.5, 'text'); add('preset number', q('.rd-key[aria-pressed=false]:not(:disabled)'), 0, 4.5, 'text');
  root.querySelectorAll('.rd-lab').forEach(e => add('control label ' + e.textContent, e, 0, 4.5, 'text'));
  add('footer link', q('#rd-src'), 0, 4.5, 'text'); add('power symbol', q('#rd-power'), 'color', 3, 'boundary'); add('shuffle symbol', q('#rd-shuf'), 'color', 3, 'boundary');
  add('selected preset against faceplate', q('.rd-key[aria-pressed=true]'), 'backgroundColor', 3, 'boundary');
  add('power button against faceplate', q('#rd-power'), 'backgroundColor', 1.5, 'boundary');
  const clipped = [];
  for (const id of ['rd-h','rd-country','rd-nation','rd-time','rd-status']) { const e = document.getElementById(id); if (e && e.offsetParent && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') clipped.push(id) }
  const rr = root.getBoundingClientRect();
  root.querySelectorAll('.rd-disp *, .rd-key, .rd-btn, .rd-dial, .rd-lab').forEach(e => { const r = e.getBoundingClientRect(); if (r.width && (r.right > rr.right + 1 || r.left < rr.left - 1)) clipped.push((e.id || e.className) + ' outside') });
  const vars = {}; for (const v of Object.keys(RadioThemes.VARS)) vars[v] = getComputedStyle(root).getPropertyValue(v).trim();
  return {pairs, clipped, vars, width: Math.round(rr.width), height: Math.round(rr.height), stars: root.querySelectorAll('.rd-dial svg polygon').length, art: !!root.querySelector('.rd-dial svg')};
}"""
THEME = """([c,pi,prop]) => { const i = radioAudit.info(), sp = i.places.find(x => x.code === c).places[pi]; const t = prop ? RadioThemes.complete(RadioThemes.PROPOSALS[prop]) : RadioThemes.resolve(c, sp, i.flags[c]);
  radioAudit.render(c, pi, t); return t }"""
REQUIRED = ['shell','shellHighlight','shellShadow','faceplate','faceplateHighlight','faceplateShadow','speakerSurround','speakerGrille','speakerHole','hardware','hardwareHighlight','hardwareShadow',
            'presetKey','presetKeyText','presetKeyPressed','powerButton','screen','screenText','screenMutedText','dialOuter','dialFace','dialMarking','antenna','antennaHighlight','accent']
HEX = lambda v: isinstance(v, str) and len(v) == 7 and v[0] == '#' and all(x in '0123456789abcdefABCDEF' for x in v[1:])
COMPONENTS = {'shell': (['shell'], .30), 'faceplate': (['faceplate'], .25), 'speaker': (['speakerSurround'], .15), 'dial': (['dialOuter', 'dialFace'], .15), 'controls': (['presetKey'], .10), 'accent': (['powerButton'], .05)}

def distance(a, b):
    d = sum(w * np.mean([de(a['theme'][k], b['theme'][k]) for k in keys]) for keys, w in COMPONENTS.values())
    if (a['theme'].get('dialArtwork') or '') != (b['theme'].get('dialArtwork') or ''): d += 4
    return float(d)

def cliques(rows, limit=7.0):
    """groups in which every pair is closer than the limit, so lookalikes cannot chain into one huge group"""
    left, groups = list(range(len(rows))), []
    D = [[distance(a, b) if i < j else 0 for j, b in enumerate(rows)] for i, a in enumerate(rows)]
    d = lambda i, j: D[min(i, j)][max(i, j)]
    while left:
        seed = max(left, key=lambda i: sum(d(i, j) < limit for j in left if j != i))
        g = [seed]
        for j in sorted((j for j in left if j != seed), key=lambda j: d(seed, j)):
            if all(d(j, k) < limit for k in g): g.append(j)
        left = [i for i in left if i not in g]
        if len(g) > 1: groups.append([rows[i]['countryCode'] for i in g])
    return sorted(groups, key=len, reverse=True)

def hierarchy(t):
    """advisory measures in OKLab-style terms (Lab lightness and chroma)"""
    w = []
    sh, fa = lab(t['shell']), lab(t['faceplate'])
    chroma = lambda c: math.hypot(c[1], c[2])
    if de(t['shell'], t['faceplate']) < 12: w.append('casing and faceplate barely differ')
    if chroma(sh) > 60 and sh[0] > 70: w.append('very bright large casing')
    loud = [k for k in ('shell', 'faceplate', 'speakerSurround', 'presetKey', 'powerButton') if chroma(lab(t[k])) > 38]
    hues = []
    for k in loud:
        c = lab(t[k]); h = math.degrees(math.atan2(c[2], c[1]))
        if all(abs((h - x + 180) % 360 - 180) > 35 for x in hues): hues.append(h)
    if len(hues) >= 3: w.append('three or more competing saturated hues')
    if len(hues) == 2 and chroma(sh) > 38 and chroma(fa) > 38 and abs(sh[0] - fa[0]) < 18: w.append('two saturated surfaces of similar lightness fight each other')
    if chroma(sh) < 6 and chroma(fa) < 6 and chroma(lab(t['powerButton'])) < 15: w.append('no national colour left')
    return w

# ---------------- contact sheets ----------------
def font(n):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',):
        if os.path.exists(p): return ImageFont.truetype(p, n)
    return ImageFont.load_default()
def sheet(items, path, cols=5, title=None):
    """items: [(label lines, image path or Image)]"""
    if not items: return
    ims = [(l, i if isinstance(i, Image.Image) else Image.open(i).convert('RGB')) for l, i in items]
    w, h = max(i.width for _, i in ims) + 24, max(i.height for _, i in ims) + 62
    top = 40 if title else 0
    o = Image.new('RGB', (w * cols, top + h * ((len(ims) + cols - 1) // cols)), '#D7D6D2'); d = ImageDraw.Draw(o)
    if title: d.text((12, 9), title, fill='#111', font=font(20))
    for k, (lines, im) in enumerate(ims):
        x, y = (k % cols) * w, top + (k // cols) * h
        o.paste(im, (x + 12, y + 50))
        for n, line in enumerate(lines[:2]): d.text((x + 12, y + 8 + 19 * n), line, fill='#111', font=font(15 if n == 0 else 13))
    o.save(path)

def main():
    dirs = ['screens/desktop', 'screens/mobile', 'national-contact-sheets', 'similarity-contact-sheets', 'locality-overrides', 'colorblind-simulations', 'priority-review', 'proposed-designs', 'states']
    for x in dirs: os.makedirs(os.path.join(OUT, x), exist_ok=True)
    rows, extra = [], {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg, errs = open_page(br, 1280, 900)
        mob, merrs = open_page(br, 390, 844, True)
        info = pg.evaluate('radioAudit.info().places')
        flags = pg.evaluate('radioAudit.info().flags')
        catalog = {c['code']: c for c in info}
        def pick(c):   # a realistic fixture: the city with the most stations, never a place with a locality edition
            special = {'GB': 'Bristol', 'NZ': 'Wellington', 'ID': 'Jakarta'}
            pl = catalog[c]['places']
            for i, x in enumerate(pl):
                if x['name'] == special.get(c): return i
            order = sorted(range(len(pl)), key=lambda i: (pl[i]['level'] != 'city', not pl[i]['name'], -pl[i]['n']))
            return order[0]
        for c in sorted(catalog):
            row = {'countryCode': c, 'countryName': catalog[c]['name'], 'missingTokens': [], 'invalidColors': [], 'artworkErrors': [], 'fallbackUsed': False, 'warnings': [], 'hardFailures': []}
            for label, page in (('desktop', pg), ('mobile', mob)):
                t = page.evaluate(THEME, [c, pick(c), None])
                page.evaluate("()=>Promise.all([...document.querySelectorAll('#rd img')].map(i=>i.decode().catch(()=>{})))")
                m = page.evaluate(PROBE)
                page.locator('#rd').screenshot(path=f'{OUT}/screens/{label}/{c}.png', animations='disabled')
                if label == 'desktop':
                    row.update(themeStatus=t['status'], themeSource=t['source'], treatment=t.get('treatment'), place=catalog[c]['places'][pick(c)]['name'], theme=t, size=[m['width'], m['height']])
                    row['missingTokens'] = [k for k in REQUIRED if k not in t]
                    row['invalidColors'] = [k for k in REQUIRED if k in t and not HEX(t[k])] + [k for k, v in m['vars'].items() if not HEX(v)]
                    row['fallbackUsed'] = c not in flags
                    if t.get('dialArtwork') and not m['art']: row['artworkErrors'].append('dial artwork missing')
                    if t.get('dialArtwork') == 'southern-cross' and (c != 'NZ' or m['stars'] != 4): row['artworkErrors'].append('Southern Cross must be four stars, New Zealand only')
                else: row['mobileSize'] = [m['width'], m['height']]
                for pr in m['pairs']:
                    ratio = contrast(pr['fg'], pr['bg'])
                    if ratio + .005 < pr['need']:
                        msg = f"{label}: {pr['label']} {ratio:.2f}:1 (needs {pr['need']}:1)"
                        (row['hardFailures'] if pr['kind'] == 'text' else row['warnings']).append(msg)
                row['hardFailures'] += [f'{label}: clipped {x}' for x in m['clipped']]
            row['warnings'] += hierarchy(row['theme'])
            rows.append(row)
        by = {r['countryCode']: r for r in rows}

        # locality editions and proposals
        extras = [('london', 'GB', 'London', None), ('tamaki-makaurau', 'NZ', 'Auckland', None), ('palembang', 'ID', 'Palembang', None),
                  ('scotland', 'GB', 'Glasgow', None), ('USA-automotive', 'US', None, 'US-automotive'), ('UK-national', 'GB', 'Bristol', None)]
        for name, c, place, prop in extras:
            pi = next((i for i, x in enumerate(catalog[c]['places']) if x['name'] == place), pick(c))
            t = pg.evaluate(THEME, [c, pi, prop]); pg.wait_for_timeout(150)
            m = pg.evaluate(PROBE)
            folder = 'proposed-designs' if prop or name == 'UK-national' else 'locality-overrides'
            path = f'{OUT}/{folder}/{name}.png'; pg.locator('#rd').screenshot(path=path)
            extra[name] = {'status': t['status'], 'source': t.get('source', 'proposal'), 'theme': t, 'png': path,
                           'contrastFailures': [f"{x['label']} {contrast(x['fg'], x['bg']):.2f}" for x in m['pairs'] if x['kind'] == 'text' and contrast(x['fg'], x['bg']) + .005 < x['need']]}
        # London must not leak to the rest of the country
        leaks = []
        for c in ('GB', 'NZ', 'ID'):
            for i, x in enumerate(catalog[c]['places']):
                t = pg.evaluate(THEME, [c, i, None])
                if t['source'].startswith('locality') and t['source'] != 'locality:scotland' and x['name'] not in ('London', 'Auckland', 'Palembang'): leaks.append(f"{c} {x['name']} got {t['source']}")
                if t['source'] == 'locality:scotland': extra.setdefault('_scots', []).append(x['name'])

        # ---- states and difficult names, on a few editions, with made-up data ----
        live = json.loads(DATA)
        def station(i): return {'id': f'fx{i}', 'name': f'Fixture Station {i} — a deliberately long station name to wrap over two lines', 'stream': 'https://example.invalid/a', 'homepage': '', 'language': 'english', 'tz': 'UTC', 'country': 'X'}
        names = ['Llanfairpwllgwyngyllgogerychwyrndrobwll', 'Thành phố Hồ Chí Minh', 'Улаанбаатар', 'محافظة الإسكندرية', 'Santa Cruz de la Sierra', 'ཐིམ་ཕུ།']
        fx = dict(live); fx['places'] = {'ZA': [{'name': n, 'level': 'city', 'coords': [0, 0], 'stations': [station(i) for i in range(k)]} for n, k in zip(names, (1, 3, 8, 8, 3, 1))]}
        fx['groups'] = {'ZA': [station(i) for i in range(8)]}; fx['featured'] = {'code': 'ZA', 'station': station(0), 'place': names[0]}
        fixture['body'] = json.dumps(fx).encode()
        state_problems, shots = [], []
        for label, w, h, mb in (('desktop', 1280, 900, False), ('mobile', 390, 844, True), ('narrow', 340, 700, True)):
            s, serr = open_page(br, w, h, mb)
            for i, n in enumerate(names):
                s.evaluate("([i])=>radioAudit.render('ZA',i)", [i]); m = s.evaluate(PROBE)
                if m['clipped']: state_problems.append(f'{label} {n}: clipped {m["clipped"]}')
                keys = s.locator('.rd-key:not(:disabled)').count()
                if keys != (1, 3, 8, 8, 3, 1)[i]: state_problems.append(f'{label} {n}: {keys} preset keys')
                if label != 'narrow' or i == 0:
                    f = f'{OUT}/states/{label}-name{i}.png'; s.locator('#rd').screenshot(path=f); shots.append(([f'{label}: {keys} station(s)', 'long / non-Latin name'], f))
            s.evaluate("()=>radioAudit.render('ZA',2)")
            for st in ('off', 'tuning', 'live', 'buf', 'fail', 'drop'):
                s.evaluate('([x])=>radioAudit.state(x)', [st]); s.wait_for_timeout(120)
                if s.evaluate(PROBE)['clipped']: state_problems.append(f'{label} state {st}: clipped')
                if label == 'desktop': f = f'{OUT}/states/state-{st}.png'; s.locator('#rd').screenshot(path=f); shots.append(([f'state: {st}', 'power on' if st != 'off' else 'power off'], f))
            s.evaluate("()=>radioAudit.state('off')")
            s.locator('.rd-key').nth(4).click(); s.wait_for_timeout(150)
            if s.locator('.rd-key').nth(4).get_attribute('aria-pressed') != 'true': state_problems.append(f'{label}: preset 5 did not select')
            s.locator('#rd-dial').focus(); s.keyboard.press('ArrowRight')
            if s.locator('.rd-key').nth(5).get_attribute('aria-pressed') != 'true': state_problems.append(f'{label}: tuning did not step')
            before = s.locator('#rd-country').text_content(); s.locator('#rd-shuf').click(); s.wait_for_timeout(200)
            if s.locator('#rd-country').text_content() == before: state_problems.append(f'{label}: New Place kept the same place')
            if s.evaluate("()=>document.querySelector('#rd-status').textContent") != 'Off': state_problems.append(f'{label}: a radio that was off did not stay off')
            state_problems += [f'{label} script error {e}' for e in serr]
        sheet(shots, f'{OUT}/states/states-sheet.png')
        fixture['body'] = DATA
        br.close()

    # ---------------- similarity, scoring ----------------
    scots = extra.pop('_scots', [])
    groups = cliques(rows)
    def bucket(h):
        L, x, y = lab(h); ch = math.hypot(x, y)
        tone = 'dark' if L < 35 else 'mid' if L < 70 else 'light'
        if ch < 14: return f'{tone} neutral'
        hu = math.degrees(math.atan2(y, x)) % 360
        return f"{tone} {'red' if hu < 45 or hu >= 345 else 'orange' if hu < 70 else 'yellow' if hu < 105 else 'green' if hu < 200 else 'blue' if hu < 300 else 'purple'}"
    cm = collections.defaultdict(list)
    for r in rows: cm[bucket(r['theme']['shell']) + ' casing / ' + bucket(r['theme']['faceplate']) + ' panel'].append(r['countryCode'])
    combos = dict(sorted(cm.items(), key=lambda kv: -len(kv[1])))
    biggest = {c: len(g) for g in groups for c in g}
    nearest = {r['countryCode']: min((distance(r, o), o['countryCode']) for o in rows if o is not r) for r in rows}
    for r in rows:
        nd, nc = nearest[r['countryCode']]
        r['nearest'] = {'code': nc, 'distance': round(nd, 1)}
        access = 25 if not [f for f in r['hardFailures'] if 'clipped' not in f] else 0
        render = 20 if not (r['missingTokens'] or r['invalidColors'] or [f for f in r['hardFailures'] if 'clipped' in f]) else 0
        hier = 15 - min(15, 7 * sum(('competing' in w) or ('fight' in w) or ('bright' in w) for w in r['warnings']))
        mat = 15 - min(15, 8 * sum(('barely' in w) or ('no national' in w) for w in r['warnings']) + 3 * sum('against faceplate' in w or 'symbol' in w for w in r['warnings']))
        if r['theme'].get('dialArtwork') == 'flag-rings': r['warnings'].append('dial artwork is generic (flag colours only)')
        dist = round(15 * min(1, nd / 9) * (1 if biggest.get(r['countryCode'], 1) < 4 else .6), 1)
        art = 0 if r['artworkErrors'] else 5 if r['theme'].get('dialArtwork') == 'flag-rings' else 10
        r['score'] = round(access + render + hier + mat + dist + art, 1)
        r['result'] = 'hard-failure' if r['hardFailures'] or r['missingTokens'] or r['artworkErrors'] else 'high-priority-review' if r['score'] < 80 else 'minor-warning' if r['warnings'] else 'passes-automated-checks'
    priority = sorted([r for r in rows if r['themeStatus'] not in ('approved',)], key=lambda r: (r['result'] != 'hard-failure', r['score'], r['nearest']['distance']))[:20]

    # ---------------- sheets ----------------
    label = lambda r: [f"{r['countryName'][:30]} ({r['countryCode']})", f"{r['themeStatus']} · {len(r['warnings']) + len(r['hardFailures'])} warning(s)"]
    shot = lambda r: f"{OUT}/screens/desktop/{r['countryCode']}.png"
    al = sorted(rows, key=lambda r: r['countryName'])
    for i in range(0, len(al), 30): sheet([(label(r), shot(r)) for r in al[i:i+30]], f'{OUT}/national-contact-sheets/alphabetical-{i//30+1}.png')
    def fam(r):
        f = [t for t in flags.get(r['countryCode'], '').split()]
        hues = set()
        import colorsys
        for t in f:
            h, l, s = colorsys.rgb_to_hls(*rgb('#' + t[:6])); h *= 360
            if l > .86 and s < .3 or l > .82: hues.add('w')
            elif l < .16: hues.add('k')
            else: hues.add('r' if h < 20 or h > 330 else 'y' if h < 65 else 'g' if h < 175 else 'b')
        return hues
    nordic = ['DK', 'NO', 'SE', 'FI', 'IS', 'FO', 'AX']
    pan = ['GH', 'SN', 'ML', 'CM', 'ET', 'GN', 'BF', 'BJ', 'TG', 'CG', 'ZW', 'MZ', 'KE', 'MW', 'ST', 'GW', 'RW', 'ZM', 'UG', 'TZ']
    families = {'red-white-blue': [r for r in rows if {'r', 'w', 'b'} <= fam(r)], 'pan-african': [by[c] for c in pan if c in by], 'nordic-cross': [by[c] for c in nordic if c in by]}
    for n, fr in families.items():
        fr = sorted(fr, key=lambda r: (r['theme']['shell'], r['theme']['faceplate']))
        for i in range(0, len(fr), 30): sheet([(label(r), shot(r)) for r in fr[i:i+30]], f'{OUT}/similarity-contact-sheets/{n}-{i//30+1}.png')
    sheet([([f"group {k+1}: {by[c]['countryName'][:24]} ({c})", f"nearest {by[c]['nearest']['code']} at {by[c]['nearest']['distance']}"], shot(by[c])) for k, g in enumerate(groups[:10]) for c in g[:5]], f'{OUT}/similarity-contact-sheets/near-duplicates-1.png')
    sheet([([n, extra[n]['status']], extra[n]['png']) for n in ('london', 'tamaki-makaurau', 'palembang')], f'{OUT}/locality-overrides/sheet.png', 3)
    sheet([(['Indonesia (approved)', 'national'], shot(by['ID'])), (['London (approved concept)', 'rebuilt from the spec'], extra['london']['png']), (['New Zealand (approved concept)', 'national'], shot(by['NZ']))], f'{OUT}/approved-reference-sheet.png', 3)
    sheet([(['USA: your pick, new dial', by['US']['themeStatus']], shot(by['US'])), (['Scotland', 'proposed'], extra['scotland']['png']), (['Japan', 'proposed'], shot(by['JP'])),
           (['Brazil', 'proposed'], shot(by['BR'])), (['Jamaica', 'proposed'], shot(by['JM'])),
           (['UK national', 'proposed'], extra['UK-national']['png']), (['London, for comparison', 'approved concept'], extra['london']['png']), (['USA automotive, not used', 'proposed'], extra['USA-automotive']['png'])], f'{OUT}/proposed-designs/choose.png', 4)
    for i in range(0, len(priority), 20): sheet([([f"{i+k+1}. {r['countryName'][:24]} ({r['countryCode']})", f"score {r['score']} · like {r['nearest']['code']} ({r['nearest']['distance']})"], shot(r)) for k, r in enumerate(priority[i:i+20])], f'{OUT}/priority-review/priority.png', 4)
    sample = [by[c] for c in ('ID', 'NZ', 'BR', 'JM', 'BD', 'PT', 'ZM', 'MV') if c in by] + priority[:4]
    for n, m in CVD.items():
        sheet([(label(r), simulate(Image.open(shot(r)), m)) for r in sample] + [(['London', n], simulate(Image.open(extra['london']['png']), m))], f'{OUT}/colorblind-simulations/{n}.png', 4, n)

    count = collections.Counter(r['themeStatus'] for r in rows)
    summary = {'entities': len(rows), 'places': sum(len(c['places']) for c in info), 'statusCounts': dict(count), 'localityOverrides': 4, 'treatments': dict(collections.Counter(r['treatment'] for r in rows)),
               'contrastFailures': sum(any('clipped' not in f for f in r['hardFailures']) for r in rows), 'renderingFailures': sum(any('clipped' in f for f in r['hardFailures']) or bool(r['missingTokens'] or r['invalidColors'] or r['artworkErrors']) for r in rows),
               'results': dict(collections.Counter(r['result'] for r in rows)), 'nearDuplicateGroups': groups, 'pageErrors': errs + merrs, 'stateProblems': state_problems, 'localityLeaks': leaks,
               'sizes': {k: sorted(set(tuple(r[k]) for r in rows))[:6] for k in ('size', 'mobileSize')}, 'priority': [r['countryCode'] for r in priority],
               'scottishPlaces': scots, 'sameCasingAndFaceplate': combos, 'genericDials': sum(r['theme'].get('dialArtwork') == 'flag-rings' for r in rows),
               'extras': {k: {'status': v['status'], 'contrastFailures': v['contrastFailures']} for k, v in extra.items()}}
    json.dump({'summary': summary, 'editions': [{k: v for k, v in r.items() if k != 'theme'} for r in rows]}, open(f'{OUT}/audit-results.json', 'w'), ensure_ascii=False, indent=1)
    json.dump({'national': {r['countryCode']: r['theme'] for r in rows}, 'localityAndProposals': {k: v['theme'] for k, v in extra.items()}}, open(f'{OUT}/theme-inventory.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False))
    for r in priority: print(r['countryCode'], r['countryName'], r['score'], r['nearest'], (r['hardFailures'] + r['warnings'])[:2])

main()
