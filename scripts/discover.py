"""Finds papers for every inhabited part of the globe.

Once a month (and once more whenever REVISION goes up) it asks Wikidata for newspapers that have a website. Papers in grid
cells with fewer than three working sources come first; after that, cells that have some are topped up toward CELL_GOAL,
emptiest first. Everything goes to the normal probe, which only lets in papers whose feed actually works.
"""
import json
import math
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, urlparse

TYPES = ["Q11032", "Q1110794", "Q2305295", "Q1153191"]  # newspaper, daily, weekly, online
PLACED_BY = ["P159", "P291"]  # headquarters, place of publication
# The optimizer hint matters: without it Wikidata picks a plan that times out.
QUERY = """SELECT ?site ?coord ?cc ?lang ?pLabel WHERE {
 hint:Query hint:optimizer "None".
 ?p wdt:P31 wd:%s. ?p wdt:P856 ?site. ?p wdt:%s ?place.
 ?place wdt:P625 ?coord. ?place wdt:P17 ?country. ?country wdt:P297 ?cc.
 FILTER NOT EXISTS { ?p wdt:P576 ?closed }
 OPTIONAL { ?p wdt:P407 ?l. ?l wdt:P218 ?lang. }
 OPTIONAL { ?p rdfs:label ?pLabel. FILTER(LANG(?pLabel) = "en") }
}"""
WANT = 3         # working papers every cell should have first
PER_CELL = 10    # candidates tried per cell that is still short, since roughly half won't have a usable feed
CELL_GOAL = 12   # after that, cells that already have some are topped up to this many
BULK_LIMIT = 3000  # most extra candidates added in one search (about 1 in 3 turns out to have a working feed)
REVISION = 2     # raise this to make the next run search again straight away
GOVERNMENT = re.compile(r"(^|\.)(gov|gob|gouv|govt|go|mil)(\.|$)")
NOT_PAPERS = re.compile(r"(^|\.)(facebook|instagram|twitter|x|youtube|linkedin|wikipedia|wikimedia|archive|blogspot|wordpress|wixsite|google|issuu|t)\.(com|org|me|co)$")


def cell_of(lat, lon, nside=16):
    """HEALPix nested cell for a point (same numbering as cells.json)."""
    z = math.sin(math.radians(lat))
    za = abs(z)
    tt = (lon % 360) / 90.0
    if za <= 2 / 3:
        t1, t2 = nside * (0.5 + tt), nside * z * 0.75
        jp, jm = int(t1 - t2), int(t1 + t2)
        ifp, ifm = jp // nside, jm // nside
        face = (ifp | 4) if ifp == ifm else (ifp if ifp < ifm else ifm + 8)
        ix, iy = jm & (nside - 1), nside - (jp & (nside - 1)) - 1
    else:
        ntt = min(3, int(tt))
        tp = tt - ntt
        tmp = nside * math.sqrt(3 * (1 - za))
        jp, jm = min(int(tp * tmp), nside - 1), min(int((1 - tp) * tmp), nside - 1)
        if z >= 0:
            face, ix, iy = ntt, nside - jm - 1, nside - jp - 1
        else:
            face, ix, iy = ntt + 8, jp, jm
    n = 0
    for b in range(nside.bit_length() - 1):
        n |= ((ix >> b) & 1) << (2 * b) | ((iy >> b) & 1) << (2 * b + 1)
    return face * nside * nside + n


def country_name(code):
    try:
        import geonamescache
        return geonamescache.GeonamesCache().get_countries()[code]["name"]
    except (ImportError, KeyError):
        return code


def language_of(code):
    try:
        import geonamescache
        first = geonamescache.GeonamesCache().get_countries()[code]["languages"].split(",")[0]
        return first.split("-")[0] or "en"
    except (ImportError, KeyError):
        return "en"


def nearest_town():
    try:
        import geonamescache
    except ImportError:
        return lambda lat, lon, fallback: fallback
    towns = list(geonamescache.GeonamesCache().get_cities().values())

    def find(lat, lon, fallback):
        k = math.cos(math.radians(lat))
        t = min(towns, key=lambda c: (c["latitude"] - lat) ** 2 + (((c["longitude"] - lon + 180) % 360 - 180) * k) ** 2)
        return t["name"] if abs(t["latitude"] - lat) < 0.5 else fallback
    return find


def ask():
    from concurrent.futures import ThreadPoolExecutor
    jobs = [(t, prop) for t in TYPES for prop in PLACED_BY]

    def one(job):
        t, prop = job
        req = urllib.request.Request("https://query.wikidata.org/sparql?format=json&query=" + quote(QUERY % (t, prop)),
                                     headers={"User-Agent": "SomewhereToday/1.0 (+https://miguelpg.org)"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)["results"]["bindings"]
        except Exception as e:
            print(f"::warning::paper search {t}/{prop}: {type(e).__name__}")
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(one, jobs))
    rows = [r for res in results if res for r in res]
    if not rows:
        raise RuntimeError(f"all {len(jobs)} searches failed")
    return rows


def candidates(rows, sources, probes, town):
    host = lambda u: urlparse(u).netloc.lower().removeprefix("www.")
    working = {}
    for s in sources:
        if s["active"] and (not s.get("probe") or probes.get(s["source_id"], {}).get("ok")):
            working[s["healpix_cell_id"]] = working.get(s["healpix_cell_id"], 0) + 1
    have = {host(s["homepage_url"]) for s in sources}
    found = []
    for row in rows:
        try:
            v = {k: x["value"] for k, x in row.items()}
            lon, lat = map(float, re.match(r"Point\((\S+) (\S+)\)", v["coord"]).groups())
            h = host(v["site"])
            name, lang = v.get("pLabel") or h, v.get("lang") or language_of(v.get("cc", ""))
        except (KeyError, AttributeError, ValueError):
            continue
        if not h or "." not in h or h in have or NOT_PAPERS.search(h) or GOVERNMENT.search(h) or re.fullmatch(r"Q\d+", name):
            continue
        have.add(h)
        found.append((cell_of(lat, lon), h, name, lang, v, lat, lon))

    def entry(cell, h, name, lang, v, lat, lon):
        home = "https://" + urlparse(v["site"]).netloc
        return {
            "source_id": "wd-" + re.sub(r"[^a-z0-9]+", "-", h), "publication_name": name, "homepage_url": home,
            "feed_url": home + "/wp-json/wp/v2/posts?per_page=20&_fields=date_gmt,link,title,class_list", "feed_type": "wp",
            "primary_language": lang, "primary_locality": town(lat, lon, country_name(v.get("cc", ""))),
            "administrative_region": None, "country_or_territory": country_name(v.get("cc", "")),
            "latitude": round(lat, 3), "longitude": round(lon, 3), "healpix_cell_id": cell,
            "max_age_hours": 120, "active": True, "mandatory_representation_tags": [], "probe": True,
            "filters": {"exclude_url": "obituar|classified|public-notice|legal-notice|horoscope|weather-forecast|opinion|/sponsored"},
        }

    per, out, rest = {}, [], []
    for item in found:  # first, cells that don't have WANT working papers yet
        cell = item[0]
        if working.get(cell, 0) < WANT and per.get(cell, 0) < PER_CELL:
            per[cell] = per.get(cell, 0) + 1
            out.append(entry(*item))
        else:
            rest.append(item)
    out.sort(key=lambda s: working.get(s["healpix_cell_id"], 0))  # places with nothing are tested first
    # then top up cells that already have some, emptiest first, so the globe fills evenly
    rest.sort(key=lambda it: working.get(it[0], 0) + per.get(it[0], 0))
    for item in rest:
        if len(out) >= BULK_LIMIT:
            break
        cell = item[0]
        if working.get(cell, 0) + per.get(cell, 0) >= CELL_GOAL:
            continue
        per[cell] = per.get(cell, 0) + 1
        out.append(entry(*item))
    return out


def refresh(sources, state, now, get=ask):
    last = state.get("discover_at")
    if not last or last < (now - timedelta(days=30)).strftime("%Y-%m-%d") or state.get("discover_rev") != REVISION:
        try:
            rows = get()
        except Exception as e:
            print(f"::warning::paper search failed, will retry next run: {type(e).__name__}")
        else:
            old = state.get("discovered", [])
            new = candidates(rows, sources + old, state.get("probes", {}), nearest_town())
            state["discovered"] = old + new
            state["discover_at"] = now.strftime("%Y-%m-%d")
            state["discover_rev"] = REVISION
            print(f"paper search: {len(new)} new candidates in {len({s['healpix_cell_id'] for s in new})} cells")
    return sources + state.get("discovered", [])
