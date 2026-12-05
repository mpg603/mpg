"""One-off check of worldwide airport weather reports. Prints results; changes nothing."""
import csv, gzip, io, math, sys, urllib.request
from datetime import datetime, timezone

URL = "https://aviationweather.gov/data/cache/metars.cache.csv.gz"

def num(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None

def parse(text, now):
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("raw_text,"))
    out = []
    for r in csv.DictReader(io.StringIO("\n".join(lines[start:]))):
        try:
            seen = datetime.fromisoformat(r["observation_time"].replace("Z", "+00:00"))
        except ValueError:
            continue
        if not -600 <= (now - seen).total_seconds() <= 5400:   # last 90 minutes only
            continue
        t, d, w = num(r.get("temp_c")), num(r.get("dewpoint_c")), num(r.get("wind_speed_kt"))
        if t is not None and not -90 <= t <= 57:
            t = None
        if w is not None and not 0 <= w <= 200:
            w = None
        h = None
        if t is not None and d is not None and d <= t + 0.5:
            f = lambda x: math.exp(17.625 * x / (243.04 + x))
            h = min(100, 100 * f(d) / f(t))
        out.append(dict(id=r["station_id"], lat=r.get("latitude"), lon=r.get("longitude"),
                        t=t, w=None if w is None else w * 1.852, h=h, raw=r["raw_text"]))
    return out

def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "miguelpg.org weather test"})
    with urllib.request.urlopen(req, timeout=60) as res:
        text = gzip.decompress(res.read()).decode("utf-8", "replace")
    rows = parse(text, datetime.now(timezone.utc))
    print(len(rows), "stations reported in the last 90 minutes")
    if not rows:
        sys.exit("No usable reports")
    for title, key, high, unit in [("HOTTEST", "t", True, "C"), ("COLDEST", "t", False, "C"),
                                   ("WINDIEST", "w", True, "km/h"), ("MOST HUMID", "h", True, "%"),
                                   ("DRIEST", "h", False, "%")]:
        print("\n" + title)
        for r in sorted((r for r in rows if r[key] is not None), key=lambda r: r[key], reverse=high)[:5]:
            print(f'  {r[key]:.0f} {unit}  {r["id"]}  ({r["lat"]}, {r["lon"]})  {r["raw"]}')

if __name__ == "__main__":
    main()
