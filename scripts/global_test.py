"""One-off test: scan NOAA's whole-planet GFS model for the current extremes. Prints only; changes nothing."""
import sys, time, urllib.request
from datetime import datetime, timedelta, timezone
import numpy as np
import pygrib

BASE = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
WANT = {  # name: (variable, level)
    "temp": ("TMP", "2 m above ground"), "feels": ("APTMP", "2 m above ground"),
    "hum": ("RH", "2 m above ground"), "u": ("UGRD", "10 m above ground"),
    "v": ("VGRD", "10 m above ground"), "precip": ("PRATE", "surface"), "snow": ("CSNOW", "surface"),
}

def get(url, byte_range=None):
    req = urllib.request.Request(url, headers={"Range": "bytes=" + byte_range} if byte_range else {})
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.read()

def ranges(idx, hour):
    """Byte range of each wanted field, from the .idx listing. Only the instant value, not averages."""
    rows = [l.split(":") for l in idx.splitlines() if l.strip()]
    found = {}
    for i, r in enumerate(rows):
        for name, (var, level) in WANT.items():
            if r[3] == var and r[4] == level and r[5] == f"{hour} hour fcst":
                end = str(int(rows[i + 1][1]) - 1) if i + 1 < len(rows) else ""
                found[name] = f"{r[1]}-{end}"
    return found

def latest(now):
    """Newest model run that has the file for the current hour."""
    run = now.replace(hour=now.hour // 6 * 6, minute=0, second=0, microsecond=0)
    for _ in range(5):
        hour = round((now - run).total_seconds() / 3600)
        url = f"{BASE}/gfs.{run:%Y%m%d}/{run:%H}/atmos/gfs.t{run:%H}z.pgrb2.0p25.f{hour:03d}"
        try:
            return run, hour, url, get(url + ".idx").decode()
        except urllib.error.HTTPError as e:
            print("not ready:", f"{run:%Y-%m-%d %H}z", e.code)
            run -= timedelta(hours=6)
    sys.exit("No model run found")

def extremes(f, lats, lons):
    """f holds one grid per field; temperatures in K, wind in m/s, precipitation in kg/m2/s."""
    c = f["temp"] - 273.15
    snowing = f["snow"] > 0.5
    scores = [
        ("HOTTEST", c, np.argmax, "C", c),
        ("COLDEST", c, np.argmin, "C", c),
        ("WINDIEST", np.hypot(f["u"], f["v"]) * 3.6, np.argmax, "km/h", None),
        ("MOST DECEIVING (gap)", np.abs(f["feels"] - f["temp"]), np.argmax, "C", None),
        ("RAINIEST", np.where(snowing, 0, f["precip"] * 3600), np.argmax, "mm/h", None),
        ("SNOWIEST (as water)", np.where(snowing, f["precip"] * 3600, 0), np.argmax, "mm/h", None),
        ("MOST HUMID", f["hum"], np.argmax, "%", None),
        ("DRIEST", f["hum"], np.argmin, "%", None),
    ]
    out = []
    for title, grid, pick, unit, _ in scores:
        i = np.unravel_index(pick(grid), grid.shape)
        lon = (float(lons[i]) + 180) % 360 - 180
        out.append((title, float(grid[i]), unit, round(float(lats[i]), 2), round(lon, 2), int((grid == grid[i]).sum())))
    return out

def main():
    start = time.time()
    run, hour, url, idx = latest(datetime.now(timezone.utc))
    found = ranges(idx, hour)
    missing = set(WANT) - set(found)
    if missing:
        sys.exit(f"Fields not found: {sorted(missing)}")
    fields, size, latlon = {}, 0, None
    for name, byte_range in found.items():
        raw = get(url, byte_range)
        size += len(raw)
        msg = pygrib.fromstring(raw)
        fields[name] = np.asarray(msg.values)
        latlon = latlon or msg.latlons()
    print(f"Model run {run:%Y-%m-%d %H}z, +{hour}h | {fields['temp'].size:,} points | {size/1e6:.1f} MB")
    for title, value, unit, lat, lon, ties in extremes(fields, *latlon):
        more = f" (tied: {ties} points)" if ties > 1 else ""
        print(f"{title:22} {value:8.1f} {unit:5} https://www.google.com/maps?q={lat},{lon}{more}")
    print(f"Finished in {time.time() - start:.0f} seconds")

if __name__ == "__main__":
    main()
