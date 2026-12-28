#!/usr/bin/env python3
"""Builds elections.json for "The World Votes" card on miguelpg.org.

What it does, with no AI and no manual step:
  1. Reads Wikipedia's electoral calendars for this year and next ("YYYY national electoral calendar", "YYYY local electoral
     calendar", "List of elections in YYYY") through the MediaWiki API and turns every dated bullet into an election.
  2. Keeps only entries with a real polling day (day precision). Month-only and year-only entries are counted, never dated.
     Cancelled, postponed and struck-through entries are dropped. A date is "tentative" when the entry says so, when the
     article's opening says the vote was postponed, or when Wikipedia and Wikidata disagree.
  3. For elections happening within ENRICH_DAYS, asks Wikidata for the election's jurisdiction, dates and candidates (with
     their party, portrait and logo) and Wikipedia for the opening sentences. Anything missing stays missing.
  4. Gives every election the time zones of its country (the eastmost and westmost) so a browser can tell, in each place's
     own calendar, whether polling is today. Subnational time zones are not resolved: a country counts as a whole.
  5. Publishes only if the result looks sane; otherwise exits 3 and the previous file stays live.

Usage: python3 scripts/world_votes.py out.json [--prev previous.json]
Needs only Python 3.9+ and the system time zone database. Polite to Wikimedia: identified User-Agent, retries, small batches.
"""
import json, sys, os, re, time, unicodedata, datetime as dt, urllib.request, urllib.parse
from html.parser import HTMLParser

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None

UA = "miguelpg.org world-votes (https://miguelpg.org)"
CALENDARS = ["{y} national electoral calendar", "{y} local electoral calendar", "List of elections in {y}"]
ENRICH_DAYS = 45          # participants are only looked up for elections this close
ENRICH_MAX = 150          # hard cap per run
KEEP_PAST_DAYS = 2        # an election stays in the file this long after its last day
MAX_PARTICIPANTS = 14
MIN_ELECTIONS = 8         # fewer dated elections than this means the parse broke
SHRINK_LIMIT = 0.5        # fewer than this share of the previous file's elections means something broke
SCHEMA = 1

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MON = "(" + "|".join(MONTHS + ["Sept"]) + ")"
MI = {m: i + 1 for i, m in enumerate(MONTHS)}
MI["Sept"] = 9
DASH = r"[\u2013\u2014\u2012-]"
RX_CROSS = re.compile(rf"^\s*(\d{{1,2}})\s+{MON}\s*{DASH}\s*(\d{{1,2}})\s+{MON}\s*")
RX_RANGE = re.compile(rf"^\s*(\d{{1,2}})\s*{DASH}\s*(\d{{1,2}})\s+{MON}\s*")
RX_SINGLE = re.compile(rf"^\s*(\d{{1,2}})\s+{MON}\b\s*")
RX_US_RANGE = re.compile(rf"^\s*{MON}\s+(\d{{1,2}})\s*{DASH}\s*(\d{{1,2}})\b\s*")
RX_US = re.compile(rf"^\s*{MON}\s+(\d{{1,2}})\b\s*")
RX_MONTH = re.compile(rf"^\s*{MON}\s*(?=[:\u2013\u2014-])")
RX_TENT = re.compile(r"\b(tentative|provisional|expected|planned|to be confirmed|tbc|tbd|possibl[ey]|likely|proposed|anticipated|if )", re.I)
RX_CANCEL = re.compile(r"\b(cancel+ed|annul+ed|called off|abolished|scrapped|abandoned)\b", re.I)
RX_POSTPONE = re.compile(r"\b(postpon\w*|delayed|rescheduled|suspended|deferred)\b", re.I)
RX_POST_FROM = re.compile(r"\b(postponed|rescheduled|moved|delayed|brought forward)\s+from\b", re.I)

# ----------------------------------------------------------------------------- types

TYPE_RULES = [
    ("byelection", r"by-?election|special election|supplementary election|casual vacancy"),
    ("referendum", r"referend|plebiscit|ballot measure|popular vote|recall|initiative|proposition"),
    ("indirect", r"indirect|electoral college|election of the president by|elected by parliament"),
    ("presidential", r"president"),
    ("gubernatorial", r"governor|gubernatorial|chief minister|premier"),
    ("mayoral", r"mayor"),
    ("parliamentary", r"parliament|legislat|general election|national assembly|senate|house of|chamber|congress|assembly|diet\b|knesset|storting|lok sabha|cortes|bundestag|duma|riksdag|folketing|dail|d\u00e1il|majlis|council of representatives|national council|people's"),
    ("local", r"local|municipal|council|county|town|city|village|communal|district|borough|parish|commune|ward"),
    ("regional", r"regional|provincial|province|state election|state legislat|autonomous|community|canton|l\u00e4nder|landtag|territorial"),
]
TYPE_RX = [(k, re.compile(p, re.I)) for k, p in TYPE_RULES]
TYPES = [k for k, _ in TYPE_RULES] + ["other"]


def classify(*texts):
    """Type key from an article title first, then from the calendar's own words."""
    # a "general election" that the calendar says picks a president is shown as presidential
    if texts and re.search(r"general election", texts[0] or "", re.I) and any(re.search(r"\bpresident\b", t or "", re.I) for t in texts[1:]):
        return "presidential"
    for t in texts:
        if not t:
            continue
        for k, rx in TYPE_RX:
            if rx.search(t):
                return k
    return "other"


# ----------------------------------------------------------------------------- a tiny HTML tree

VOID = {"br", "img", "hr", "meta", "link", "input", "wbr", "col", "area", "base", "source", "track"}


class Node:
    __slots__ = ("tag", "attrs", "kids", "parent")

    def __init__(self, tag, attrs=None, parent=None):
        self.tag, self.attrs, self.kids, self.parent = tag, attrs or {}, [], parent


class Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, {k: (v or "") for k, v in attrs}, self.cur)
        self.cur.kids.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.kids.append(Node(tag, {k: (v or "") for k, v in attrs}, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.kids.append(data)


def tree(html):
    b = Builder()
    b.feed(html or "")
    b.close()
    return b.root


def walk(n):
    yield n
    for k in n.kids:
        if isinstance(k, Node):
            yield from walk(k)


def text_of(n):
    if isinstance(n, str):
        return n
    if n.tag in ("style", "script") or (n.tag == "sup" and "reference" in n.attrs.get("class", "")) or n.tag == "sup":
        return ""
    return "".join(text_of(k) for k in n.kids)


def wiki_title(href):
    if not href or not href.startswith("/wiki/"):
        return None
    t = urllib.parse.unquote(href[6:].split("#")[0]).replace("_", " ")
    if re.match(r"^(Wikipedia|Help|File|Category|Template|Special|Portal|Talk|Draft):", t):
        return None
    return t


def own_tokens(li):
    """The words and links of a list item that sit outside any nested list: [('t', text, struck) | ('a', title, text, struck, red)]."""
    out = []

    def go(n, struck):
        for k in n.kids:
            if isinstance(k, str):
                out.append(("t", k, struck))
                continue
            if k.tag in ("ul", "ol", "dl", "style", "script", "sup"):
                continue
            s = struck or k.tag in ("s", "del", "strike") or "line-through" in k.attrs.get("style", "")
            if k.tag == "a":
                title = wiki_title(k.attrs.get("href", ""))
                red = "new" in k.attrs.get("class", "").split() or "redlink=1" in k.attrs.get("href", "")
                if red:   # a page nobody has written yet: keep its name (to read the type from) but never link to it
                    title = re.sub(r"\s*\(page does not exist\)$", "", k.attrs.get("title", "")) or None
                out.append(("a", title, text_of(k).strip(), s, red))
            else:
                go(k, s)

    go(li, False)
    return out


def joined(tokens):
    return re.sub(r"\s+", " ", "".join(t[1] if t[0] == "t" else t[2] for t in tokens)).strip()


# ----------------------------------------------------------------------------- calendar parsing

def parse_date_prefix(text, year):
    """-> (start, end, precision, rest) or None. precision: 'day' or 'month'."""
    def mk(d, m):
        try:
            return dt.date(year, m, d)
        except ValueError:
            return None
    m = RX_CROSS.match(text)
    if m:
        a, b = mk(int(m[1]), MI[m[2]]), mk(int(m[3]), MI[m[4]])
        if a and b and a <= b:
            return a, b, "day", text[m.end():]
    m = RX_RANGE.match(text)
    if m:
        a, b = mk(int(m[1]), MI[m[3]]), mk(int(m[2]), MI[m[3]])
        if a and b and a <= b:
            return a, b, "day", text[m.end():]
    m = RX_SINGLE.match(text)
    if m:
        a = mk(int(m[1]), MI[m[2]])
        if a:
            return a, a, "day", text[m.end():]
    m = RX_US_RANGE.match(text)
    if m:
        a, b = mk(int(m[2]), MI[m[1]]), mk(int(m[3]), MI[m[1]])
        if a and b and a <= b:
            return a, b, "day", text[m.end():]
    m = RX_US.match(text)
    if m:
        a = mk(int(m[2]), MI[m[1]])
        if a:
            return a, a, "day", text[m.end():]
    m = RX_MONTH.match(text)
    if m:
        return mk(1, MI[m[1]]), mk(1, MI[m[1]]), "month", text[m.end():]
    return None


def is_election_title(t):
    return bool(t) and bool(re.search(r"election|referendum|plebiscite|vote\b|poll\b|primary|recall|initiative|ballot|proposition", t, re.I)) \
        and not re.match(r"^(Elections? in|List of|Electoral|\d{4} (national|local) electoral calendar)", t)


def split_types(text):
    parts = re.split(r"\s*(?:,|;|/|&|\band\b|\u2013|\u2014)\s*", text)
    return [p.strip(" .:()") for p in parts if p.strip(" .:()")]


def entries_from_line(tokens, rest_start_idx, base, parent=None):
    """Turn one list item (after its date prefix) into zero or more raw election dicts."""
    toks = tokens
    links = [t for t in toks if t[0] == "a" and t[1]]
    elec = [t for t in links if is_election_title(t[1])]
    other = [t for t in links if not is_election_title(t[1])]
    out = []
    country_t = country_x = place = None
    if parent and (parent.get("country_title") is not None or parent.get("country_text")):
        country_t, country_x = parent.get("country_title"), parent.get("country_text")
        if other:
            place = other[0][2]
    else:
        if other:
            country_t, country_x = (None if other[0][4] else other[0][1]), other[0][2]
            if len(other) > 1 and not elec:
                place = None
        else:
            # plain text: "France: President" or "France, President"
            rest = joined(toks)
            m = re.match(r"^\s*([^,:;\u2013\u2014]{2,40})\s*[,:;\u2013\u2014]", rest)
            if m:
                country_x = m.group(1).strip()
    if elec:
        for e in elec:
            out.append(dict(base, article=None if e[4] else e[1], title=e[1], text=e[2], country_title=country_t, country_text=country_x, place=place,
                            struck=bool(e[3]), red=bool(e[4])))
    else:
        rest = joined(toks)
        if country_x:
            rest = rest.replace(country_x, "", 1)
        rest = re.sub(r"^[\s,:;\u2013\u2014-]+", "", rest)
        rest = re.sub(r"\[\d+\]|\[[a-z]\]", "", rest)
        for p in split_types(rest) or [""]:
            if not p and not country_x:
                continue
            out.append(dict(base, article=None, text=p, country_title=country_t, country_text=country_x, place=place,
                            struck=all(t[-1] if t[0] == "t" else t[3] for t in toks if (t[1] or "").strip()) if toks else False,
                            red=False))
    return out


def parse_calendar(html, year, source):
    """All dated bullets (and table rows) of one calendar article -> raw election dicts."""
    root = tree(html)
    raw, seen_li = [], set()

    def handle_li(li, parent=None, inherit=None):
        toks = own_tokens(li)
        text = joined(toks)
        text = re.sub(r"\[\d+\]|\[[a-z]\]", "", text)
        d = parse_date_prefix(text, year)
        if d is None and inherit is not None:
            start, end, prec, rest = inherit
        elif d is None:
            return
        else:
            start, end, prec, rest = d
        # drop the date words from the token stream so the remaining words are the content
        if d is not None:
            n = len(text) - len(rest)
            consumed, new = 0, []
            for t in toks:
                s = t[1] if t[0] == "t" else t[2]
                s = s or ""
                if consumed >= n:
                    new.append(t)
                elif consumed + len(s) <= n:
                    consumed += len(s)
                else:
                    cut = n - consumed
                    consumed = n
                    if t[0] == "t":
                        new.append(("t", s[cut:], t[2]))
            toks2 = new
        else:
            toks2 = toks
        base = {"start": start, "end": end, "precision": prec, "source": source, "raw": joined(toks2) or text}
        whole = text
        base["tentative"] = bool(RX_TENT.search(rest if d is not None else whole)) or "?" in (text[:24])
        base["cancelled"] = bool(RX_CANCEL.search(whole))
        base["postponed"] = bool(RX_POSTPONE.search(whole)) and not RX_POST_FROM.search(whole)
        kids = [k for k in li.kids if isinstance(k, Node) and k.tag in ("ul", "ol")]
        nested = [c for k in kids for c in k.kids if isinstance(c, Node) and c.tag == "li"]
        # a date bullet whose only content is the country, with the elections nested beneath it
        head = entries_from_line(toks2, 0, base, parent)
        if nested:
            par = None
            if head:
                par = {"country_title": head[0]["country_title"], "country_text": head[0]["country_text"]}
                if not any(h["article"] for h in head) and not any(h["text"] for h in head):
                    head = []
            for c in nested:
                seen_li.add(id(c))
                handle_li(c, par, (start, end, prec, rest))
        raw.extend(head)
        seen_li.add(id(li))

    for n in walk(root):
        if n.tag == "li" and id(n) not in seen_li:
            # a bullet whose parent bullet has the date is handled with its parent
            p = n.parent
            under_li = False
            while p is not None:
                if p.tag == "li":
                    under_li = True
                    break
                p = p.parent
            if not under_li:
                handle_li(n)
    if not raw:  # some years use tables: first cell is the date, the rest describe the election
        for tr in (n for n in walk(root) if n.tag == "tr"):
            cells = [c for c in tr.kids if isinstance(c, Node) and c.tag in ("td", "th")]
            if len(cells) < 2:
                continue
            d = parse_date_prefix(re.sub(r"\s+", " ", text_of(cells[0])).strip(), year)
            if not d:
                continue
            fake = Node("li")
            for c in cells[1:]:
                fake.kids.extend(c.kids)
                fake.kids.append(", ")
            toks = own_tokens(fake)
            base = {"start": d[0], "end": d[1], "precision": d[2], "source": source, "raw": joined(toks), "tentative": bool(RX_TENT.search(joined(toks))),
                    "cancelled": bool(RX_CANCEL.search(joined(toks))), "postponed": bool(RX_POSTPONE.search(joined(toks))) and not RX_POST_FROM.search(joined(toks))}
            raw.extend(entries_from_line(toks, 0, base))
    for r in raw:
        r["type"] = classify(r.get("title") or r.get("article"), r.get("text"), r.get("raw"))
    return raw


# ----------------------------------------------------------------------------- time zones

class Zones:
    def __init__(self, root="/usr/share/zoneinfo"):
        self.by_iso, self.names = {}, {}
        try:
            with open(os.path.join(root, "zone.tab"), encoding="utf-8") as fh:
                zlines = fh.read().splitlines()
            with open(os.path.join(root, "iso3166.tab"), encoding="utf-8") as fh:
                ilines = fh.read().splitlines()
            for line in zlines:
                if line.startswith("#") or not line.strip():
                    continue
                p = line.rstrip("\n").split("\t")
                if len(p) >= 3:
                    self.by_iso.setdefault(p[0], []).append(p[2])
            for line in ilines:
                if line.startswith("#") or not line.strip():
                    continue
                p = line.rstrip("\n").split("\t")
                if len(p) >= 2:
                    base = re.sub(r"\s*\(.*?\)", "", p[1]).strip()
                    for k in {norm(p[1]), norm(base)}:
                        if k and k not in self.names:
                            self.names[k] = p[0]
        except OSError:
            pass
        for k, v in EXTRA_ZONES.items():
            self.by_iso.setdefault(k, v)

    def span(self, iso, day):
        """[eastmost, westmost] IANA zone of a country on a given day, or None."""
        zs = self.by_iso.get(iso)
        if not zs or ZoneInfo is None:
            return None
        at = dt.datetime(day.year, day.month, day.day, 12, tzinfo=dt.timezone.utc)
        offs = []
        for z in zs:
            try:
                offs.append((at.astimezone(ZoneInfo(z)).utcoffset() or dt.timedelta(0), z))
            except Exception:
                pass
        if not offs:
            return None
        # ties go to the zone listed first in zone.tab (the country's main one), so the answer never depends on spelling order
        east = max(o[0] for o in offs)
        west = min(o[0] for o in offs)
        return [next(z for o, z in offs if o == east), next(z for o, z in offs if o == west)]

    def iso_by_name(self, name):
        n = norm(name)
        return DIRECT.get(n) or self.names.get(n)


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if not unicodedata.combining(c)).lower()).strip()


# Names Wikipedia uses that the system's country list spells differently. Direct to the ISO code, so tzdata's wording never matters.
DIRECT = {norm(k): v for k, v in {
    "United Kingdom": "GB", "England": "GB", "Scotland": "GB", "Wales": "GB", "Northern Ireland": "GB", "Czechia": "CZ",
    "South Korea": "KR", "North Korea": "KP", "Ivory Coast": "CI", "Cote d'Ivoire": "CI", "Democratic Republic of the Congo": "CD",
    "DR Congo": "CD", "Republic of the Congo": "CG", "Eswatini": "SZ", "Swaziland": "SZ", "Timor-Leste": "TL", "East Timor": "TL",
    "Myanmar": "MM", "Burma": "MM", "The Gambia": "GM", "The Bahamas": "BS", "North Macedonia": "MK", "Bosnia and Herzegovina": "BA",
    "Trinidad and Tobago": "TT", "Saint Lucia": "LC", "Saint Kitts and Nevis": "KN", "Saint Vincent and the Grenadines": "VC",
    "Antigua and Barbuda": "AG", "Sao Tome and Principe": "ST", "Federated States of Micronesia": "FM", "United States of America": "US",
    "United States": "US", "Russia": "RU", "Vatican City": "VA", "Palestine": "PS", "State of Palestine": "PS", "Taiwan": "TW",
    "Turkiye": "TR", "Turkey": "TR", "Hong Kong": "HK", "Macau": "MO", "Kosovo": "XK", "Cape Verde": "CV", "Cabo Verde": "CV",
    "Iran": "IR", "Syria": "SY", "Laos": "LA", "Moldova": "MD", "Bolivia": "BO", "Venezuela": "VE", "Tanzania": "TZ", "Vietnam": "VN",
    "Brunei": "BN", "Micronesia": "FM", "Netherlands": "NL", "The Netherlands": "NL", "Germany": "DE", "France": "FR",
}.items()}
EXTRA_ZONES = {"XK": ["Europe/Belgrade"]}     # in no zone.tab row


# ----------------------------------------------------------------------------- the network

class Api:
    """The four things asked of Wikimedia, in one place so a test can replace them."""

    def __init__(self):
        self.pause = 0.2

    def get(self, host, params, tries=4):
        url = "https://%s/w/api.php?%s" % (host, urllib.parse.urlencode(params))
        last = None
        for i in range(tries):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=40) as r:
                    d = json.load(r)
                time.sleep(self.pause)
                return d
            except Exception as e:
                last = e
                time.sleep(1.5 * (i + 1))
        print("giving up:", url[:140], last, file=sys.stderr)
        return None

    def parse(self, title, host="en.wikipedia.org"):
        d = self.get(host, {"action": "parse", "page": title, "prop": "text", "redirects": "1", "format": "json", "formatversion": "2", "disableeditsection": "1"})
        if not d or "parse" not in d:
            return None
        return d["parse"].get("text")

    def qids(self, titles, host="en.wikipedia.org"):
        """{requested title: Wikidata id} for every title that has one."""
        out = {}
        titles = list(dict.fromkeys(t for t in titles if t))
        for i in range(0, len(titles), 50):
            chunk = titles[i:i + 50]
            d = self.get(host, {"action": "query", "titles": "|".join(chunk), "prop": "pageprops", "ppprop": "wikibase_item", "redirects": "1",
                                "format": "json", "formatversion": "2"})
            if not d or "query" not in d:
                continue
            q = d["query"]
            step = {}
            for k in ("normalized", "redirects"):
                for r in q.get(k, []):
                    step[r["from"]] = r["to"]
            final = {}
            for p in q.get("pages", []):
                if p.get("pageprops", {}).get("wikibase_item"):
                    final[p["title"]] = p["pageprops"]["wikibase_item"]
            for t in chunk:
                x, n = t, 0
                while x in step and n < 5:
                    x, n = step[x], n + 1
                if x in final:
                    out[t] = final[x]
        return out

    def entities(self, ids):
        out = {}
        ids = list(dict.fromkeys(i for i in ids if i))
        for i in range(0, len(ids), 40):
            d = self.get("www.wikidata.org", {"action": "wbgetentities", "ids": "|".join(ids[i:i + 40]), "props": "labels|claims|sitelinks",
                                              "languages": "en|es", "sitefilter": "enwiki|eswiki", "format": "json"})
            if d and "entities" in d:
                out.update({k: v for k, v in d["entities"].items() if "missing" not in v})
        return out

    def wikitext(self, title, host="en.wikipedia.org"):
        """Source of the article's top section, where the election infobox is."""
        d = self.get(host, {"action": "parse", "page": title, "prop": "wikitext", "section": "0", "redirects": "1", "format": "json", "formatversion": "2"})
        if not d or "parse" not in d:
            return None
        return d["parse"].get("wikitext")

    def extracts(self, titles, host="en.wikipedia.org"):
        out = {}
        titles = list(dict.fromkeys(t for t in titles if t))
        for i in range(0, len(titles), 20):
            chunk = titles[i:i + 20]
            d = self.get(host, {"action": "query", "titles": "|".join(chunk), "prop": "extracts", "exintro": "1", "explaintext": "1", "exsentences": "3",
                                "redirects": "1", "format": "json", "formatversion": "2"})
            if not d or "query" not in d:
                continue
            q = d["query"]
            step = {}
            for k in ("normalized", "redirects"):
                for r in q.get(k, []):
                    step[r["from"]] = r["to"]
            final = {p["title"]: p.get("extract", "") for p in q.get("pages", []) if p.get("extract")}
            for t in chunk:
                x, n = t, 0
                while x in step and n < 5:
                    x, n = step[x], n + 1
                if x in final:
                    out[t] = final[x]
        return out


# ----------------------------------------------------------------------------- wikidata helpers

def claims(ent, pid):
    out = []
    for c in (ent or {}).get("claims", {}).get(pid, []):
        if c.get("rank") == "deprecated":
            continue
        dv = c.get("mainsnak", {}).get("datavalue")
        if dv:
            out.append((dv["value"], c.get("qualifiers", {})))
    return out


def eid(v):
    return v.get("id") if isinstance(v, dict) else None


def wd_date(v):
    """A day-precision Wikidata time -> date, else None."""
    if not isinstance(v, dict) or v.get("precision", 0) < 11:
        return None
    m = re.match(r"^[+-]?(\d{4,})-(\d\d)-(\d\d)", v.get("time", ""))
    if not m or m[3] == "00" or m[2] == "00":
        return None
    try:
        return dt.date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        return None


def label(ent, lang):
    return ((ent or {}).get("labels", {}).get(lang) or {}).get("value")


def labels(ent):
    en = label(ent, "en")
    es = label(ent, "es") or None
    return {"en": en, "es": es} if en or es else None


def first_file(ent, pid):
    for v, _ in claims(ent, pid):
        if isinstance(v, str) and v:
            return v
    return None


def sitelink(ent, site):
    return ((ent or {}).get("sitelinks", {}).get(site) or {}).get("title")


def clean_lead(t, limit=440):
    t = re.sub(r"\s+", " ", t or "").strip()
    t = re.sub(r"\s*\([^()]*\)", "", t) if len(t) > limit else t
    if len(t) <= limit:
        return t
    cut = t[:limit]
    k = max(cut.rfind(". "), cut.rfind("; "))
    return (cut[:k + 1] if k > 80 else cut.rsplit(" ", 1)[0] + "\u2026")


# ----------------------------------------------------------------------------- the build

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:90]


def eid_for(r, iso):
    if r.get("article"):
        return slug(r["article"])
    return slug("%s-%s-%s-%s" % (iso or r.get("country_text") or "xx", r["start"], r["type"], r.get("place") or r.get("text") or ""))


def build(api, now, prev=None, zones=None, log=print):
    zones = zones or Zones()
    today = now.date()
    stats = {"calendars": [], "failed": [], "month_only": 0, "unknown_date": 0, "cancelled": 0, "postponed": 0, "struck": 0, "disputed": 0, "tentative": 0}
    raw = []
    for y in (today.year, today.year + 1):
        for tpl in CALENDARS:
            title = tpl.format(y=y)
            html = api.parse(title)
            if not html:
                stats["failed"].append(title)
                continue
            try:
                items = parse_calendar(html, y, title)
            except Exception:
                import traceback
                log("PARSE CRASH on %s (skipping this page):\n%s" % (title, traceback.format_exc()))
                stats["failed"].append(title)
                continue
            stats["calendars"].append({"title": title, "entries": len(items)})
            raw.extend(items)
    log("parsed %d raw entries from %d pages (%d failed)" % (len(raw), len(stats["calendars"]), len(stats["failed"])))

    keep = []
    for r in raw:
        if r["precision"] != "day":
            stats["month_only"] += 1
            continue
        if r.get("struck"):
            stats["struck"] += 1
            continue
        if r["cancelled"]:
            stats["cancelled"] += 1
            continue
        if r["postponed"]:
            stats["postponed"] += 1
            continue
        if r["end"] < today - dt.timedelta(days=KEEP_PAST_DAYS):
            continue
        keep.append(r)

    # countries -> ISO code, flag, names
    ctitles = [r["country_title"] for r in keep if r.get("country_title")]
    cq = api.qids(ctitles)
    cents = api.entities(list(cq.values()))
    hop = {}
    for q, e in cents.items():
        if not claims(e, "P297"):
            for pid in ("P1001", "P17"):
                v = claims(e, pid)
                if v and eid(v[0][0]):
                    hop[q] = eid(v[0][0])
                    break
    cents.update(api.entities([h for h in hop.values() if h not in cents]))
    countries = {}
    for t, q in cq.items():
        e = cents.get(q)
        if q in hop:
            e = cents.get(hop[q]) or e
        iso = (claims(e, "P297") or [(None,)])[0][0] if e else None
        if iso:
            countries[t] = {"iso": iso, "name": labels(e), "flag": first_file(e, "P41")}

    # article -> Wikidata (needed to enrich and to cross-check the date)
    near_cut = today + dt.timedelta(days=ENRICH_DAYS)
    arts = [r["article"] for r in keep if r.get("article") and r["start"] <= near_cut]
    aq = api.qids(arts[:ENRICH_MAX * 2])

    elections, byid = [], {}
    for r in keep:
        c = countries.get(r.get("country_title") or "") if r.get("country_title") else None
        iso = c["iso"] if c else zones.iso_by_name(r.get("country_text") or r.get("country_title") or "")
        if not iso:
            log("no country for: %s" % (r.get("raw") or "")[:80])
            continue
        e = {"id": eid_for(r, iso), "article": r.get("article"), "type": r["type"], "date_start": r["start"].isoformat(), "date_end": r["end"].isoformat(),
             "status": "tentative" if r["tentative"] else "scheduled", "country": {"iso": iso, "name": (c or {}).get("name"), "flag": (c or {}).get("flag")},
             "place": {"en": r["place"], "es": None} if r.get("place") else None, "tz": zones.span(iso, r["start"]), "wd": aq.get(r.get("article") or ""),
             "text": r.get("text") or None, "_src": r["source"]}
        if not e["tz"]:
            log("no time zone for %s" % iso)
            continue
        old = byid.get(e["id"])
        if old:   # the same election found twice: keep the better-described one, and the earlier word of caution
            if e["status"] == "tentative":
                old["status"] = "tentative"
            if not old.get("place") and e["place"]:
                old["place"] = e["place"]
            if old["date_start"] != e["date_start"] and old["article"]:
                old["status"] = "tentative"
                stats["disputed"] += 1
            continue
        byid[e["id"]] = e
        elections.append(e)

    # the same election with no article in one list and an article in another: same country, day and type
    def same(e):
        return (e["country"]["iso"], e["date_start"], e["type"])

    named = {same(e) for e in elections if e["article"]}
    elections = [e for e in elections if e["article"] or same(e) not in named]

    # enrich the nearest
    prev_by = {x["id"]: x for x in (prev or {}).get("elections", [])}
    near = sorted([e for e in elections if dt.date.fromisoformat(e["date_start"]) <= near_cut], key=lambda e: e["date_start"])[:ENRICH_MAX]
    try:
        enrich(api, near, countries, zones, prev_by, stats, today, log)
    except Exception:
        import traceback
        log("ENRICH CRASH (publishing without the extra details):\n%s" % traceback.format_exc())

    for e in elections:
        e.pop("_src", None)
        e.pop("text", None)
    elections.sort(key=lambda e: (e["date_start"], e["country"]["iso"], e["id"]))
    stats["tentative"] = sum(1 for e in elections if e["status"] == "tentative")
    return {"schema": SCHEMA, "generated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "elections": elections, "stats": stats}


def infobox_fields(wikitext):
    """{field: raw value} of the election infobox, or {} when the article has none."""
    s = re.sub(r"<!--.*?-->|<ref[^>/]*/>|<ref[^>]*>.*?</ref>", "", wikitext or "", flags=re.S)
    m = re.search(r"\{\{\s*Infobox[ _](?:election|legislative election)\b", s, re.I)
    if not m:
        return {}
    depth, i, parts, cur = 0, m.start(), [], []
    while i < len(s):
        two = s[i:i + 2]
        if two in ("{{", "[["):
            depth += 1
        elif two in ("}}", "]]"):
            depth -= 1
            if depth == 0:
                break
        elif s[i] == "|" and depth == 1:
            parts.append("".join(cur))
            cur = []
            i += 1
            continue
        else:
            two = s[i]
        cur.append(two)
        i += len(two)
    parts.append("".join(cur))
    out = {}
    for p in parts[1:]:
        k, eq, v = p.partition("=")
        if eq:
            out[k.strip().lower()] = v.strip()
    return out


def untag(name):
    """Drop Wikipedia's "which one" tag, "(Fiji)" or "(politician)", but not part of a name such as "(Marxist)"."""
    m = re.search(r"\s*\(([^()]*)\)$", name)
    if m and (m.group(1) in ("US", "UK") or re.search(r"\b(politician|party|born)\b", m.group(1)) or Zones().iso_by_name(m.group(1))):
        return name[:m.start()]
    return name


def plain_name(v, full=False):
    """The readable name in an infobox value. full: spell out a linked abbreviation."""
    v = v or ""
    v = re.sub(r"\{\{\s*(?:nowrap|nobr|small)\s*\|((?:[^{}]|\{\{[^{}]*\}\})*)\}\}", r"\1", v, flags=re.I)
    v = re.split(r"<br\s*/?>", v)[0]
    v = re.sub(r"\{\{[^{}]*\}\}|\[\[(?:File|Image):[^\]]*\]\]|<[^>]+>|''+", "", v)

    def link(m):
        target, shown = m.group(1), m.group(2) or m.group(1)
        if full and len(shown) <= 7 and shown.isupper():
            shown = target
        return shown.split("#")[0]

    v = re.sub(r"\[\[([^\]|]*)(?:\|([^\]]*))?\]\]", link, v)
    v = re.sub(r"\s+", " ", v).strip(" ,;")
    return "" if v.lower() in ("", "tbd", "tba", "to be determined", "vacant", "none", "tbc", "coalition") else untag(v)


def infobox_participants(wikitext):
    """Candidates (or, failing that, parties) named in the article's infobox."""
    f = infobox_fields(wikitext)
    people, parties = [], []
    for n in range(1, 40):
        party = plain_name(f.get("party%d" % n), full=True)
        name = plain_name(f.get("candidate%d" % n) or f.get("nominee%d" % n))
        if name:
            img = re.sub(r"^\s*(?:\[\[)?(?:File|Image):", "", f.get("image%d" % n, "")).split("|")[0].strip(" ]")
            row = {"name": {"en": name, "es": None}, "kind": "person",
                   "image": img if re.search(r"\.(?:jpe?g|png|webp|svg|gif|tiff?)$", img, re.I) else None}
            alliance = plain_name(f.get("alliance%d" % n))
            if alliance and party in ("", "Independent"):   # an independent backed by a list: the list says more
                party = alliance
            if party:
                row["party"] = {"name": {"en": party, "es": None}, "logo": None}
            people.append(row)
        elif party and party not in [p["name"]["en"] for p in parties]:
            parties.append({"name": {"en": party, "es": None}, "kind": "party", "logo": None})
    # a "general election" box holds the presidential nominees in a box of its own, under |module=
    if not people and f.get("module"):
        inner = infobox_participants(f["module"])
        if inner and inner["kind"] == "candidates":
            return inner
    use = people or parties
    if not use:
        return None
    return {"kind": "candidates" if people else "parties", "complete": False, "total_known": len(use), "items": use[:MAX_PARTICIPANTS],
            "source": "wikipedia"}


def enrich(api, near, countries, zones, prev_by, stats, today, log):
    have = [e for e in near if e.get("wd")]
    ents = api.entities([e["wd"] for e in have])
    # people and parties named on those elections
    ids = []
    for e in have:
        for v, q in claims(ents.get(e["wd"]), "P726")[:MAX_PARTICIPANTS * 2]:
            ids.append(eid(v))
            ids.extend(eid(x["datavalue"]["value"]) for x in q.get("P102", []) if x.get("datavalue"))
    pents = api.entities(ids)
    titles_en = [e["article"] for e in near if e.get("article")]
    lead_en = api.extracts(titles_en)
    es_titles = {}
    for e in have:
        t = sitelink(ents.get(e["wd"]), "eswiki")
        if t:
            es_titles[e["id"]] = t
    lead_es = api.extracts(list(es_titles.values()), host="es.wikipedia.org") if es_titles else {}
    for e in near:
        ent = ents.get(e.get("wd"))
        pv = prev_by.get(e["id"])
        if ent:
            names = labels(ent)
            if names:
                e["names"] = names
            e["es_article"] = es_titles.get(e["id"])
            # a day on which Wikidata disagrees with the calendar is not a confirmed day
            dates = [wd_date(v) for v, _ in claims(ent, "P585")] + [wd_date(v) for v, _ in claims(ent, "P580")]
            dates = [d for d in dates if d]
            if dates and e["date_start"] not in {d.isoformat() for d in dates}:
                e["status"] = "tentative"
                e["note"] = "dates_differ"
                stats["disputed"] += 1
            ends = [wd_date(v) for v, _ in claims(ent, "P582")]
            ends = [d for d in ends if d]
            if ends and e["date_start"] == e["date_end"] and max(ends).isoformat() > e["date_end"] and (max(ends) - dt.date.fromisoformat(e["date_start"])).days < 8:
                e["date_end"] = max(ends).isoformat()
            # a place smaller than the country
            for pid in ("P1001", "P131"):
                v = claims(ent, pid)
                if v and eid(v[0][0]) and not e.get("place"):
                    pe = api.entities([eid(v[0][0])]).get(eid(v[0][0]))
                    nm = labels(pe)
                    if nm and nm.get("en") != (e["country"].get("name") or {}).get("en"):
                        e["place"] = nm
                    break
            e["participants"] = participants(ent, pents)
        # Wikidata often names nobody, even when the article's infobox does
        if not e.get("participants") and e.get("article") and e["type"] != "referendum":
            try:
                e["participants"] = infobox_participants(api.wikitext(e["article"]))
            except Exception as err:
                log("infobox unreadable for %s: %r" % (e["article"], err))
        if not e.get("participants") and pv and pv.get("participants"):
            e["participants"] = pv["participants"]
        lead = clean_lead(lead_en.get(e.get("article") or "", ""))
        if lead and re.search(r"\b(cancel+ed|annul+ed)\b", lead[:420], re.I):
            e["status"] = "cancelled"
            stats["cancelled"] += 1
        elif lead and re.search(r"\bpostpone\w*|\bdelayed\b|\bsuspended\b", lead[:420], re.I) and not RX_POST_FROM.search(lead[:420]):
            e["status"] = "tentative"
            e["note"] = "lead_mentions_postponement"
        if lead:
            e["summary"] = {"en": lead, "es": clean_lead(lead_es.get(es_titles.get(e["id"], ""), "")) or None}
    for e in [x for x in near if x["status"] == "cancelled"]:
        near.remove(e)
    # the rest of the file is rebuilt from `elections` by the caller; remove cancelled ones there
    # (done in finish())


def participants(ent, pents):
    rows = []
    for v, q in claims(ent, "P726"):
        pid = eid(v)
        if not pid or pid not in pents:
            continue
        # a candidate whose claim has an end date or end cause is not still running
        if q.get("P582") or q.get("P1534"):
            continue
        pe = pents[pid]
        nm = labels(pe)
        if not nm or not nm.get("en"):
            continue
        is_person = any(eid(x[0]) == "Q5" for x in claims(pe, "P31"))
        is_party = any(eid(x[0]) == "Q7278" for x in claims(pe, "P31")) or (not is_person and bool(first_file(pe, "P154")))
        party = None
        for x in q.get("P102", []):
            dv = x.get("datavalue")
            if dv and eid(dv["value"]) in pents:
                party = {"name": labels(pents[eid(dv["value"])]), "logo": first_file(pents[eid(dv["value"])], "P154")}
                break
        row = {"name": nm, "kind": "party" if is_party else "person"}
        if is_party:
            row["logo"] = first_file(pe, "P154")
        else:
            row["image"] = first_file(pe, "P18")
            if party and party.get("name"):
                row["party"] = party
        rows.append(row)
    if not rows:
        return None
    persons = [r for r in rows if r["kind"] == "person"]
    use = persons if persons else rows
    kind = "candidates" if persons else "parties"
    return {"kind": kind, "complete": False, "total_known": len(use), "items": use[:MAX_PARTICIPANTS]}


def finish(doc):
    doc["elections"] = [e for e in doc["elections"] if e["status"] in ("scheduled", "tentative")]
    doc["stats"]["count"] = len(doc["elections"])
    doc["sources"] = [
        {"name": "Wikipedia electoral calendars", "url": "https://en.wikipedia.org/wiki/List_of_elections_in_" + str(dt.date.today().year)},
        {"name": "Wikidata", "url": "https://www.wikidata.org/"}, {"name": "Wikimedia Commons", "url": "https://commons.wikimedia.org/"}]
    return doc


def sane(doc, prev):
    n = len(doc["elections"])
    if n < MIN_ELECTIONS:
        return "only %d elections parsed" % n
    if prev and len(prev.get("elections", [])) >= 20 and n < SHRINK_LIMIT * len(prev["elections"]):
        return "%d elections now against %d before" % (n, len(prev["elections"]))
    return None


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    out = argv[1]
    prev = None
    if "--prev" in argv:
        try:
            prev = json.load(open(argv[argv.index("--prev") + 1], encoding="utf-8"))
        except Exception as e:
            print("no usable previous file:", e, file=sys.stderr)
    now = dt.datetime.now(dt.timezone.utc)
    lines = []

    def log(msg):
        lines.append(str(msg))
        print(msg)

    def annotate(title, body):
        """A GitHub Actions error annotation: readable on the run page without admin rights, unlike the step log."""
        text = (body or "")[-1800:].replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print("::error title=%s::%s" % (title, text))

    try:
        doc = finish(build(Api(), now, prev, log=log))
    except Exception:
        import traceback
        tb = traceback.format_exc()
        print("BUILD CRASH, nothing published:\n" + tb, file=sys.stderr)
        annotate("World Votes build crashed", tb + "\n--- last log lines ---\n" + "\n".join(lines[-12:]))
        return 3
    bad = sane(doc, prev)
    if bad:
        print("NOT PUBLISHING:", bad, file=sys.stderr)
        annotate("World Votes not published: " + bad, "\n".join(lines[-20:]))
        return 3
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote %s: %d elections (%d tentative)" % (out, doc["stats"]["count"], doc["stats"]["tentative"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
