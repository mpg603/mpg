#!/usr/bin/env python3
"""Decides where the homepage cards go, for everybody, ahead of time.

This is the only thing that chooses columns. At 4am, noon and 8pm New York time it opens the page in a headless browser,
measures how tall every card really is, and for each 8-hour period picks a shuffled order whose columns end as level as
possible. The page just places the cards where the file says. Writing and subway never move.
The file covers 10 days ahead, so a late scheduled run changes nothing.

Usage: python3 scripts/card_layout.py layout.json      (needs playwright; without it, typical heights are used)
"""
import datetime, json, os, random, sys
from urllib.parse import unquote, urlsplit
from zoneinfo import ZoneInfo

CARDS = ["cell", "yt", "fs", "wx", "hu", "ipa", "sm", "an", "iss", "eq", "sr", "clockcell", "wk", "emp", "wv", "rd"]
AHEAD = 30    # periods (10 days)
TRIES = 400   # shuffles compared for each period
GAP = 18
SITE = "https://miguelpg.org"
WIDTHS = {3: 1440, 2: 900}   # a screen width for each column count, to measure at
# used only for a card that could not be measured
TYPICAL = {"wv": 470, "rd": 405, "emp": 560, "wk": 780, "wr": 490, "sw": 390, "cell": 640, "yt": 430, "fs": 118, "wx": 395,
           "clockcell": 420, "hu": 282, "ipa": 290, "an": 250, "sm": 520, "iss": 420, "eq": 600, "sr": 450}


def period(now):
    """The same count the page makes: 8-hour periods of New York wall-clock time, starting at 4am."""
    t = now.astimezone(ZoneInfo("America/New_York"))
    hours = (datetime.datetime(t.year, t.month, t.day, t.hour) - datetime.datetime(1970, 1, 1)).total_seconds() / 3600
    return int((hours - 4) // 8)


def measure(root):
    """{column count: {card: height}} from the real page, with whatever data it shows right now.

    The files come from this copy of the repo, but the browser is told they are at miguelpg.org. The services that fill
    some cards only answer that address, and a card that fails to load measures far too short."""
    from playwright.sync_api import sync_playwright

    def serve(route):
        name = unquote(urlsplit(route.request.url).path).lstrip("/") or "index.html"
        path = os.path.realpath(os.path.join(root, name))
        if path.startswith(os.path.realpath(root) + os.sep) and os.path.isfile(path):
            route.fulfill(path=path)
        else:
            route.fulfill(status=404, body="")

    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for n, width in WIDTHS.items():
            page = browser.new_page(viewport={"width": width, "height": 900})
            page.route(SITE + "/**", serve)
            page.goto(SITE + "/", wait_until="domcontentloaded")
            for y in range(0, 6000, 600):      # cards further down load only when scrolled to
                page.evaluate("y => scrollTo(0, y)", y)
                page.wait_for_timeout(500)
            page.wait_for_timeout(8000)
            out[n] = page.evaluate("ids => Object.fromEntries(ids.map(i => [i, document.getElementById(i)?.offsetHeight || 0]))",
                                   CARDS + ["wr", "sw"])
            # the writing card without its article is less than half its real height: use the usual height instead
            if not page.evaluate("() => { const i = document.getElementById('wr-img'); return !!i && !i.hidden }"):
                print("::warning::the writing card did not load its article at width %d; using its usual height" % width)
                out[n]["wr"] = 0
            page.close()
        browser.close()
    return out


def stack(order, heights, n):
    """Deal the cards in this order, each to the shortest column. Returns the column of each, and the column bottoms."""
    h = lambda c: heights.get(c) or TYPICAL[c]
    bottoms = [h("wr") + GAP, h("sw") + GAP, 0] if n == 3 else [h("sw") + GAP, 0]   # as layout.js starts them
    cols = []
    for c in order:
        k = min(range(n), key=lambda i: bottoms[i])
        bottoms[k] += h(c) + GAP
        cols.append(k)
    return cols, bottoms


def plan(slot, measured):
    rng, best = random.Random(slot), None
    for _ in range(TRIES):
        order = CARDS[:]
        rng.shuffle(order)
        result = {n: stack(order, measured.get(n, {}), n) for n in WIDTHS}
        unevenness = sum(max(b) - min(b) for _, b in result.values())
        if best is None or unevenness < best[0]:
            best = (unevenness, order, result)
    _, order, result = best
    return {"order": order, **{str(n): cols for n, (cols, _) in result.items()}}


if __name__ == "__main__":
    try:
        measured = measure(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        print("::notice::measured heights: %s" % json.dumps(measured))
    except Exception as e:
        print("::warning::could not measure the page, using typical heights: %r" % e)
        measured = {}
    first = period(datetime.datetime.now(datetime.timezone.utc))
    out = {"periods": {str(s): plan(s, measured) for s in range(first - 1, first + AHEAD)}}
    json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else "layout.json", "w"), separators=(",", ":"))
