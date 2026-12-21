#!/usr/bin/env python3
"""Builds wikipedia.json for the "Wikipedia" card and the wikipedia.html statistics page.

For every language edition of Wikipedia: total edits, total pages and articles (from the site's own statistics), and, for the
editions with at least MIN_ARTICLES articles, how many edits and new pages were added over the last 12 whole months
(from the Wikimedia metrics API). The card turns those into the pie chart and the "grew the most" list.

Two speeds. Every run asks each edition for its own live statistics (one small request per edition: edits, pages, articles,
registered and active users, administrators) and stamps each with the second it was read ("at"), so the page can add only the
edits it watched arrive after that moment. The slower numbers (the last 12 months of edits and new pages, and all-time edits
by people rather than bots, from the Wikimedia metrics API) change slowly: they are re-read at most once a day and carried
over from the previous file in between (--prev previous.json).

Usage: python3 scripts/wikipedia_stats.py out.json [--prev previous.json]
Needs nothing but Python. Polite to Wikimedia: identified User-Agent, four requests at a time, retries with a pause.
"""
import json, sys, os, time, datetime, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

UA = "miguelpg.org wikipedia-stats (https://miguelpg.org)"
MIN_ARTICLES = 10000      # smaller editions would top a "grew the most" list just by being tiny
GROWTH_LISTED = 8
SLOW_MAX_AGE = 23 * 3600  # seconds: the 12-month and by-people numbers are re-read when older than this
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
    return {"edits": int(s["edits"]), "pages": int(s["pages"]), "articles": int(s.get("articles", 0)),
            "users": int(s.get("users", 0)), "active": int(s.get("activeusers", 0)), "admins": int(s.get("admins", 0)),
            "at": int(time.time())}


def edits_by(project, editor_types, start, end):
    """All-time edits by the given editor types (the metrics API's own names: user, anonymous, group-bot, name-bot),
    summed over every whole month. None if any of them has no data."""
    total = 0
    this_month = datetime.datetime.utcnow().strftime("%Y-%m")
    for t in editor_types:
        d = get(f"https://wikimedia.org/api/rest_v1/metrics/edits/aggregate/{project}/{t}/all-page-types/monthly/{start}/{end}")
        try:
            rows = d["items"][0]["results"]
        except Exception:
            return None
        total += sum(int(r["edits"]) for r in rows if r["timestamp"][:7] < this_month)
    return total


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


def latest_page():
    """The newest page created on the English Wikipedia (one small request per run); None if it cannot be read."""
    try:
        q = {"action": "query", "list": "recentchanges", "rctype": "new", "rcnamespace": "0", "rclimit": "1",
             "rcprop": "title|timestamp", "format": "json"}
        d = get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q), tries=2)
        r = d["query"]["recentchanges"][0]
        title = str(r["title"])[:120]
        return {"host": "en.wikipedia.org", "title": title, "at": str(r["timestamp"])[:20]} if title else None
    except Exception:
        return None


def main(path, prev_path=None):
    now = datetime.datetime.utcnow()
    now_epoch = int(now.replace(tzinfo=datetime.timezone.utc).timestamp())
    first = (now.replace(day=1) - datetime.timedelta(days=400)).replace(day=1)
    start, end = first.strftime("%Y%m01"), now.strftime("%Y%m01")

    # the slow numbers from the previous run, reused while they are fresh
    prev = {}
    if prev_path and os.path.exists(prev_path):
        try:
            for w in json.load(open(prev_path)).get("wikis", []):
                if w.get("slowAt") and now_epoch - w["slowAt"] < SLOW_MAX_AGE and "edits12" in w and "human" in w:
                    prev[w["code"]] = {k: w[k] for k in ("edits12", "pages12", "human", "humanThrough", "slowAt") if k in w}
        except Exception as e:
            print("previous file unusable:", e, file=sys.stderr)
    print(len(prev), "editions carried over from the previous file")

    wikis = sitematrix()
    print(len(wikis), "language editions listed")
    last_whole = (now.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")

    def one(w):
        s = stats(w["host"])
        if not s:
            return None
        w = {**w, **s}
        if w["code"] in prev:
            w.update(prev[w["code"]])
            return w
        e = last_year(w["host"], "edits", start, end)
        p = last_year(w["host"], "new_pages", start, end)
        h = edits_by(w["host"], ("user", "anonymous"), "20010101", end)
        if e:
            w["edits12"] = e[0]
        if p:
            w["pages12"] = p[0]
        if h is not None:
            w["human"], w["humanThrough"] = h, last_whole
        w["slowAt"] = int(time.time())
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
        "schema": 2,
        "wikis": [{k: w[k] for k in ("code", "name", "host", "edits", "pages", "articles", "users", "active", "admins", "at",
                                     "edits12", "pages12", "human", "humanThrough", "slowAt") if k in w} for w in got],
        "growth": {"edits": growth("edits12", "edits"), "pages": growth("pages12", "pages")},
    }
    page = latest_page()
    if page:
        out["latestPage"] = page      # so the card has a newest page to show before the live feed delivers one
    json.dump(out, open(path, "w"), ensure_ascii=False, separators=(",", ":"))
    print("total edits", out["total"]["edits"], "pages", out["total"]["pages"], "rate/s", out["rate"])


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    prev = sys.argv[sys.argv.index("--prev") + 1] if "--prev" in sys.argv else None
    if prev in args:
        args.remove(prev)
    main(args[0] if args else "wikipedia.json", prev)
