#!/usr/bin/env python3
"""Builds scripts/flag_colours.json: the main colours of every national and territorial flag, with their share of the flag's area.

Run once by hand (the output is checked in). index.html embeds the table between the markers /*flags:start*/ and /*flags:end*/ in the Radio Somewhere script;
after a re-run, paste the new JSON between them.

    npm pack flag-icons && tar xzf flag-icons-*.tgz        # MIT-licensed SVG flags
    python3 scripts/flag_colours.py package/flags/4x3 scripts/flag_colours.json

Each flag is drawn at 64x48 in a headless Chrome and its pixels are grouped by colour. No network access, no AI: the same input always gives the same table.
Entry format: "rrggbbSS" tokens, largest area first, SS being the percentage of the flag (01-99).
"""
import base64, json, os, sys

def cluster(pixels, step=16, merge=56, floor=3.0, keep=4):
    counts = {}
    for r, g, b, a in pixels:
        if a < 200:
            continue
        key = (r // step, g // step, b // step)
        counts.setdefault(key, [0, 0, 0, 0])
        c = counts[key]
        c[0] += 1; c[1] += r; c[2] += g; c[3] += b
    items = sorted(((c[0], (c[1] // c[0], c[2] // c[0], c[3] // c[0])) for c in counts.values()), reverse=True)
    groups = []
    for n, col in items:
        for grp in groups:
            gc = grp[1]
            if sum((x - y) ** 2 for x, y in zip(col, gc)) ** .5 < merge:
                grp[0] += n
                break
        else:
            groups.append([n, col])
    total = sum(g[0] for g in groups) or 1
    out = [(g[0] * 100.0 / total, g[1]) for g in groups if g[0] * 100.0 / total >= floor]
    out.sort(key=lambda x: -x[0])
    return out[:keep]

def main(src, dst):
    from playwright.sync_api import sync_playwright
    files = sorted(f for f in os.listdir(src) if f.endswith('.svg') and '-' not in f[:-4])   # gb-eng, es-ct and the like are regions, not destinations
    table = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox'])
        pg = b.new_page()
        pg.set_content('<canvas id=c width=64 height=48></canvas>')
        for f in files:
            svg = open(os.path.join(src, f), 'rb').read()
            uri = 'data:image/svg+xml;base64,' + base64.b64encode(svg).decode()
            px = pg.evaluate('''async u => { const i = new Image(); i.src = u; await i.decode(); const c = document.getElementById('c'), x = c.getContext('2d', {willReadFrequently: true});
                x.clearRect(0, 0, 64, 48); x.drawImage(i, 0, 0, 64, 48); const d = x.getImageData(0, 0, 64, 48).data, o = [];
                for (let k = 0; k < d.length; k += 4) o.push([d[k], d[k + 1], d[k + 2], d[k + 3]]); return o }''', uri)
            cl = cluster(px)
            table[f[:-4].upper()] = ' '.join('%02x%02x%02x%02d' % (c[0], c[1], c[2], min(99, max(1, round(s)))) for s, c in cl)
        b.close()
    with open(dst, 'w', encoding='utf-8') as fh:
        json.dump(table, fh, separators=(',', ':'), sort_keys=True)
    print(len(table), 'flags written to', dst)

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(__doc__); sys.exit(2)
    main(sys.argv[1], sys.argv[2])
