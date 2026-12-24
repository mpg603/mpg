#!/usr/bin/env python3
"""Decides the homepage card layout for everybody, ahead of time.

The order changes at 4am, noon and 8pm New York time. For each of those periods this writes which column every card goes in,
so visitors' browsers only place the cards and never work out (or rework) an arrangement of their own.
Writing and subway never move. The file covers 10 days ahead, so a late scheduled run changes nothing.

Usage: python3 scripts/card_layout.py layout.json
"""
import datetime, json, random, sys
from zoneinfo import ZoneInfo

CARDS = ["cell", "yt", "fs", "wx", "hu", "ipa", "sm", "an", "iss", "eq", "sr", "clockcell", "wk", "emp", "wv", "rd"]
# typical card heights in pixels, used only to keep the columns about even
HEIGHT = {"wv": 470, "rd": 405, "emp": 560, "wk": 780, "wr": 490, "sw": 390, "cell": 640, "yt": 430, "fs": 118, "wx": 395,
          "clockcell": 420, "hu": 282, "ipa": 290, "an": 250, "sm": 520, "iss": 420, "eq": 600, "sr": 450}
GAP = 18
AHEAD = 30   # periods (10 days)


def period(now):
    """The same count the page makes: 8-hour periods of New York wall-clock time, starting at 4am."""
    t = now.astimezone(ZoneInfo("America/New_York"))
    hours = (datetime.datetime(t.year, t.month, t.day, t.hour) - datetime.datetime(1970, 1, 1)).total_seconds() / 3600
    return int((hours - 4) // 8)


def split(order, base, rnd):
    """Share the cards between the columns as evenly as possible; pick among the near-best."""
    n = len(base)
    ht = [HEIGHT[c] + GAP for c in order]

    def score(cols):
        h = list(base)
        for i, q in enumerate(cols):
            h[q] += ht[i]
        return max(h) + (max(h) - min(h))

    found = []
    for _ in range(120):
        cols = [rnd.randrange(n) for _ in order]
        cur, moved = score(cols), True
        while moved:
            moved = False
            for i in range(len(order)):
                keep = cols[i]
                for q in range(n):
                    if q != keep:
                        cols[i] = q
                        s = score(cols)
                        if s < cur:
                            cur, moved, keep = s, True, q
                        else:
                            cols[i] = keep
                for j in range(i + 1, len(order)):
                    if cols[i] != cols[j]:
                        cols[i], cols[j] = cols[j], cols[i]
                        s = score(cols)
                        if s < cur:
                            cur, moved = s, True
                        else:
                            cols[i], cols[j] = cols[j], cols[i]
        found.append((cur, cols))
    low = min(s for s, _ in found)
    return rnd.choice([c for s, c in found if s <= low + 40])


def plan(slot):
    rnd = random.Random(slot)
    order = CARDS[:]
    rnd.shuffle(order)
    h = lambda c: HEIGHT[c] + GAP
    return {"order": order,
            "2": split(order, [h("sw"), 0], rnd),                 # writing spans both columns on top
            "3": split(order, [h("wr"), h("sw"), 0], rnd)}


if __name__ == "__main__":
    first = period(datetime.datetime.now(datetime.timezone.utc))
    out = {"periods": {str(s): plan(s) for s in range(first - 1, first + AHEAD)}}
    json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else "layout.json", "w"), separators=(",", ":"))
