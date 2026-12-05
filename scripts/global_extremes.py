"""Scan NOAA's whole-planet GFS model and save the extremes for each coming hour to a small JSON file."""
import json, math, sys, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import numpy as np
import pygrib
import geonamescache

BASE = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
HOURS_AHEAD = 36
WANT = {"temp": ("TMP", "2 m above ground"), "feels": ("APTMP", "2 m above ground"),
        "hum": ("RH", "2 m above ground"), "u": ("UGRD", "10 m above ground"),
        "v": ("VGRD", "10 m above ground"), "snowflag": ("CSNOW", "surface")}

def get(url, byte_range=None):
    req = urllib.request.Request(url, headers={"Range": "bytes=" + byte_range} if byte_range else {})
    for attempt in (1, 2, 3):
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                return res.read()
        except urllib.error.HTTPError:
            raise
        except OSError:
            if attempt == 3:
                raise

def file_url(run, hour):
    return f"{BASE}/gfs.{run:%Y%m%d}/{run:%H}/atmos/gfs.t{run:%H}z.pgrb2.0p25.f{hour:03d}"

def ranges(idx, hour):
    """Byte ranges: instant values, plus precipitation accumulated since the start of the model run."""
    rows = [l.split(":") for l in idx.splitlines() if l.strip()]
    totals = {f"0-{hour} hour acc fcst"} | ({f"0-{hour // 24} day acc fcst"} if hour % 24 == 0 else set())
    found = {}
    for i, r in enumerate(rows):
        span = f"{r[1]}-{int(rows[i + 1][1]) - 1}" if i + 1 < len(rows) else f"{r[1]}-"
        for name, (var, level) in WANT.items():
            if r[3] == var and r[4] == level and r[5] == f"{hour} hour fcst":
                found[name] = span
        if r[3] == "APCP" and r[4] == "surface" and r[5] in totals:
            found["total"] = span
    return found

def read(run, hour, names):
    url = file_url(run, hour)
    found = ranges(get(url + ".idx").decode(), hour)
    missing = set(names) - set(found)
    if missing:
        raise ValueError(f"f{hour:03d} lacks {sorted(missing)}")
    fields, latlon = {}, None
    for name in names:
        msg = pygrib.fromstring(get(url, found[name]))
        fields[name] = np.asarray(msg.values)
        latlon = latlon or msg.latlons()
    return fields, latlon

def newest_run(now):
    run = now.replace(hour=now.hour // 6 * 6, minute=0, second=0, microsecond=0)
    for _ in range(5):
        last = int((now - run).total_seconds() // 3600) + HOURS_AHEAD
        try:
            get(file_url(run, last) + ".idx")
            return run
        except urllib.error.HTTPError:
            run -= timedelta(hours=6)
    sys.exit("No complete model run found")

class Namer:
    """Describe a point by the nearest town of 15,000 people or more."""
    def __init__(self):
        gc = geonamescache.GeonamesCache()
        self.towns = list(gc.get_cities().values())
        self.countries = gc.get_countries()
        self.lat = np.radians([t["latitude"] for t in self.towns])
        self.lon = np.radians([t["longitude"] for t in self.towns])

    def __call__(self, lat, lon, when):
        a, o = math.radians(lat), math.radians(lon)
        h = np.sin((self.lat - a) / 2) ** 2 + math.cos(a) * np.cos(self.lat) * np.sin((self.lon - o) / 2) ** 2
        i = int(np.argmin(h))
        km = 12742 * math.asin(math.sqrt(float(h[i])))
        town = self.towns[i]
        country = self.countries.get(town["countrycode"], {}).get("name", town["countrycode"])
        place = f'{town["name"]}, {country}'
        solar = round(lon / 15) * 3600
        local = int(ZoneInfo(town["timezone"]).utcoffset(when.replace(tzinfo=None)).total_seconds())
        if lat <= -60:
            return "Antarctica", solar
        if km <= 30:
            return place, local
        t1, t2, d = self.lat[i], a, o - self.lon[i]
        bearing = math.degrees(math.atan2(math.sin(d) * math.cos(t2),
                  math.cos(t1) * math.sin(t2) - math.sin(t1) * math.cos(t2) * math.cos(d))) % 360
        way = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"][round(bearing / 45) % 8]
        return f"{round(km, -1):,.0f} km {way} of {place}", local if km <= 500 else solar

def extremes(f, lats, lons, namer, when):
    temp, feels = f["temp"] - 273.15, f["feels"] - 273.15
    hum, wind = np.round(f["hum"]), np.hypot(f["u"], f["v"]) * 3.6
    snowing = f["snowflag"] > 0.5
    rain = np.where(snowing, 0, f["past"])                  # mm in the past hour
    snow = np.where(snowing, f["past"] * 0.7, 0)            # cm of snow, at 0.7 cm per mm of water

    def spot(flat, **values):
        i = np.unravel_index(flat, temp.shape)
        lat, lon = float(lats[i]), (float(lons[i]) + 180) % 360 - 180
        name, off = namer(lat, lon, when)
        return dict(lat=round(lat, 2), lon=round(lon, 2), name=name, off=off,
                    **{k: round(float(v[i]), 1) for k, v in values.items()})

    def warmest(level):                                     # ties on humidity go to the warmest point
        return np.argmax(np.where(hum == level, temp, -np.inf))

    return {
        "hot": spot(np.argmax(temp), t=temp),
        "cold": spot(np.argmin(temp), t=temp),
        "wind": spot(np.argmax(wind), wind=wind),
        "gap": spot(np.argmax(np.abs(feels - temp)), t=temp, feel=feels),
        "rain": spot(np.argmax(rain), rain=rain) if rain.max() >= 0.1 else None,
        "snow": spot(np.argmax(snow), snow=snow) if snow.max() >= 0.1 else None,
        "humid": spot(warmest(hum.max()), hum=hum),
        "dry": spot(warmest(hum.min()), hum=hum),
    }

def main(out):
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    run, namer, hours = newest_run(now), Namer(), {}
    first = int((now - run).total_seconds() // 3600)
    previous = read(run, first - 1, ["total"])[0]["total"] if first > 1 else 0
    for hour in range(max(first, 1), first + HOURS_AHEAD + 1):
        fields, (lats, lons) = read(run, hour, list(WANT) + ["total"])
        fields["past"] = np.clip(fields["total"] - previous, 0, None)
        previous = fields["total"]
        when = run + timedelta(hours=hour)
        hours[f"{when:%Y-%m-%dT%H}:00Z"] = extremes(fields, lats, lons, namer, when)
        print(f"{when:%d %H}z done", flush=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"made": f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M}Z", "hours": hours}, fh, ensure_ascii=False)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "weather.json")
