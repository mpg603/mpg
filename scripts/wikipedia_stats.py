#!/usr/bin/env python3
"""Builds wikipedia.json for the "Wikipedia" card.

For every language edition of Wikipedia: total edits, total pages and articles (from the site's own statistics), and, for the
editions with at least MIN_ARTICLES articles, how many edits and new pages were added over the last 12 whole months
(from the Wikimedia metrics API). The card turns those into the pie chart and the "grew the most" list.

Usage: python3 scripts/wikipedia_stats.py out.json
Needs nothing but Python. Polite to Wikimedia: identified User-Agent, four requests at a time, retries with a pause.
"""
import json, sys, time, datetime, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

UA = "miguelpg.org wikipedia-stats (https://miguelpg.org)"
MIN_ARTICLES = 10000      # smaller editions would top a "grew the most" list just by being tiny
GROWTH_LISTED = 8
MIN_WIKIS = 250           # fewer than this means something went wrong: publish nothing rather than a wrong total


def get(url, tries=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except Exception as e:           # 404 (no data for this wiki), 429, 5xx, timeouts
            last = e
            code = getattr(e, "code", 0)
            if code == 404:
                return None
            time.sleep(1.5 * (i + 1))
    print("giving up:", url, last, file=sys.stderr)
    return None


def sitematrix():
    out, cont = [], None
    while True:
        q = {"action": "sitematrix", "smtype": "language", "smlangprop": "code|site|localname", "smsiteprop": "url|code",
             "format": "json", "formatversion": "2", "smlimit": "max"}
        if cont:
            q["smcontinue"] = cont
        d = get("https://meta.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q))
        if not d:
            break
        for k, v in d.get("sitematrix", {}).items():
            if not isinstance(v, dict) or "site" not in v:
                continue
            for s in v["site"]:
                if s.get("code") == "wiki" and not (s.get("closed") or s.get("private") or s.get("fishbowl")):
                    out.append({"code": v.get("code", ""), "name": v.get("localname") or v.get("name") or v.get("code", ""),
                                "host": s["url"].replace("https://", "").rstrip("/")})
        cont = (d.get("query-continue", {}).get("sitematrix", {}) or {}).get("smcontinue") or d.get("continue", {}).get("smcontinue")
        if not cont:
            break
    seen, uniq = set(), []
    for w in out:
        if w["host"] not in seen:
            seen.add(w["host"]); uniq.append(w)
    return uniq


def stats(host):
    d = get(f"https://{host}/w/api.php?action=query&meta=siteinfo&siprop=statistics&format=json")
    s = (d or {}).get("query", {}).get("statistics")
    if not s or "edits" not in s or "pages" not in s:
        return None
    return {"edits": int(s["edits"]), "pages": int(s["pages"]), "articles": int(s.get("articles", 0))}


def last_year(project, kind, start, end):
    """Sum of the last 12 whole months. kind: 'edits' or 'new_pages'. Returns (sum, first_month, last_month) or None."""
    path = "edits/aggregate" if kind == "edits" else "edited-pages/new"
    d = get(f"https://wikimedia.org/api/rest_v1/metrics/{path}/{project}/all-editor-types/all-page-types/monthly/{start}/{end}")
    try:
        rows = d["items"][0]["results"]
    except Exception:
        return None
    this_month = datetime.datetime.utcnow().strftime("%Y-%m")
    rows = sorted((r for r in rows if r["timestamp"][:7] < this_month), key=lambda r: r["timestamp"])[-12:]
    if len(rows) < 12:
        return None
    return sum(int(r[kind]) for r in rows), rows[0]["timestamp"][:7], rows[-1]["timestamp"][:7]


def main(path):
    now = datetime.datetime.utcnow()
    first = (now.replace(day=1) - datetime.timedelta(days=400)).replace(day=1)
    start, end = first.strftime("%Y%m01"), now.strftime("%Y%m01")

    wikis = sitematrix()
    print(len(wikis), "language editions listed")

    def one(w):
        s = stats(w["host"])
        if not s:
            return None
        w = {**w, **s}
        if w["articles"] >= MIN_ARTICLES:
            e = last_year(w["host"], "edits", start, end)
            p = last_year(w["host"], "new_pages", start, end)
            if e:
                w["edits12"] = e[0]
            if p:
                w["pages12"] = p[0]
        return w

    with ThreadPoolExecutor(4) as ex:
        got = [w for w in ex.map(one, wikis) if w]
    print(len(got), "editions with numbers")
    if len(got) < MIN_WIKIS:
        sys.exit("too few editions came back; not publishing")

    # whole-Wikipedia rates over the same 12 months, used to keep the running total ticking between daily updates
    ge = last_year("all-wikipedia-projects", "edits", start, end)
    gp = last_year("all-wikipedia-projects", "new_pages", start, end)
    if not ge or not gp:
        sys.exit("global rates missing; not publishing")
    y, m = int(ge[1][:4]), int(ge[1][5:7])
    ey, em = int(ge[2][:4]), int(ge[2][5:7])
    days = (datetime.date(ey + (em == 12), em % 12 + 1, 1) - datetime.date(y, m, 1)).days
    secs = days * 86400

    def growth(key12, key):
        rows = []
        for w in got:
            a = w.get(key12)
            before = w[key] - a if a is not None else 0
            if a is None or before <= 0 or w["articles"] < MIN_ARTICLES:
                continue
            rows.append({"code": w["code"], "name": w["name"], "added": a, "before": before, "pct": round(100.0 * a / before, 1),
                         "articles": w["articles"]})
        rows.sort(key=lambda r: -r["pct"])
        return rows[:GROWTH_LISTED]

    got.sort(key=lambda w: -w["edits"])
    out = {
        "generated": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generatedEpoch": int(now.replace(tzinfo=datetime.timezone.utc).timestamp()),
        "period": {"from": ge[1], "to": ge[2]},
        "total": {"edits": sum(w["edits"] for w in got), "pages": sum(w["pages"] for w in got),
                  "articles": sum(w["articles"] for w in got), "editions": len(got)},
        "rate": {"edits": round(ge[0] / secs, 4), "pages": round(gp[0] / secs, 4)},
        "wikis": [{"code": w["code"], "name": w["name"], "edits": w["edits"], "pages": w["pages"], "articles": w["articles"]} for w in got],
        "growth": {"edits": growth("edits12", "edits"), "pages": growth("pages12", "pages")},
    }
    json.dump(out, open(path, "w"), ensure_ascii=False, separators=(",", ":"))
    print("total edits", out["total"]["edits"], "pages", out["total"]["pages"], "rate/s", out["rate"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "wikipedia.json")
