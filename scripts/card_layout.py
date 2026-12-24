#!/usr/bin/env python3
"""Decides the homepage card order for everybody, ahead of time.

The order changes at 4am, noon and 8pm New York time. For each of those periods this writes the order the cards are dealt in;
the page puts each one, in that order, at the bottom of the shortest column. Writing and subway never move.
The file covers 10 days ahead, so a late scheduled run changes nothing.

Usage: python3 scripts/card_layout.py layout.json
"""
import datetime, json, random, sys
from zoneinfo import ZoneInfo

CARDS = ["cell", "yt", "fs", "wx", "hu", "ipa", "sm", "an", "iss", "eq", "sr", "clockcell", "wk", "emp", "wv", "rd"]
AHEAD = 30   # periods (10 days)


def period(now):
    """The same count the page makes: 8-hour periods of New York wall-clock time, starting at 4am."""
    t = now.astimezone(ZoneInfo("America/New_York"))
    hours = (datetime.datetime(t.year, t.month, t.day, t.hour) - datetime.datetime(1970, 1, 1)).total_seconds() / 3600
    return int((hours - 4) // 8)


def plan(slot):
    order = CARDS[:]
    random.Random(slot).shuffle(order)
    return {"order": order}


if __name__ == "__main__":
    first = period(datetime.datetime.now(datetime.timezone.utc))
    out = {"periods": {str(s): plan(s) for s in range(first - 1, first + AHEAD)}}
    json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else "layout.json", "w"), separators=(",", ":"))
