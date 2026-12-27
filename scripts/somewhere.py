#!/usr/bin/env python3
"""Prepare upcoming headlines for the Somewhere, Today widget. Standard library only, no generative AI.

usage: somewhere.py <config dir> <state.json> <headlines.json>
Rotation: shuffled cells without replacement, then a shuffled publication queue inside each cell.
Translation is optional: set AZURE_TRANSLATOR_KEY (and AZURE_TRANSLATOR_REGION if your resource has one).
"""
import hashlib, html, json, os, random, re, sys, time, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time as dtime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse, unquote
from zoneinfo import ZoneInfo

UTC = timezone.utc
RNG = random.SystemRandom()
ATOM = "{http://www.w3.org/2005/Atom}"
LANGUAGES = {"en": "English", "es": "Spanish", "fr": "French", "pt": "Portuguese", "de": "German", "it": "Italian",
             "ar": "Arabic", "he": "Hebrew", "ru": "Russian", "ja": "Japanese", "ka": "Georgian", "zh": "Chinese", "ca": "Catalan", "mk": "Macedonian",
             "az": "Azerbaijani", "cs": "Czech", "da": "Danish", "el": "Greek", "eu": "Basque", "fi": "Finnish", "fo": "Faroese",
             "gl": "Galician", "hr": "Croatian", "hu": "Hungarian", "id": "Indonesian", "is": "Icelandic", "ko": "Korean",
             "lt": "Lithuanian", "mn": "Mongolian", "nl": "Dutch", "no": "Norwegian", "pl": "Polish", "ro": "Romanian",
             "sq": "Albanian", "et": "Estonian", "lv": "Latvian", "sk": "Slovak", "sl": "Slovenian", "bg": "Bulgarian", "sr": "Serbian", "sv": "Swedish", "tr": "Turkish", "uz": "Uzbek"}


def slot_times(cfg, start, end):
    """Scheduled slot starts (UTC), start <= t < end. Skips wall times that don't exist; repeated ones count once."""
    tz = ZoneInfo(cfg["timezone"])
    mins = lambda s: int(s[:2]) * 60 + int(s[3:])
    d0, d1 = mins(cfg["day_start"]), mins(cfg["night_start"])
    walls = list(range(d0, d1, cfg["day_interval_minutes"]))
    night_len = (d0 - d1) % 1440
    walls += [(d1 + k) % 1440 for k in range(0, night_len, cfg["night_interval_minutes"])]
    out = set()
    day = start.astimezone(tz).date() - timedelta(days=1)
    while day <= end.astimezone(tz).date() + timedelta(days=1):
        for m in walls:
            local = datetime.combine(day, dtime(m // 60, m % 60), tzinfo=tz)
            t = local.astimezone(UTC)
            if t.astimezone(tz).replace(tzinfo=None) != local.replace(tzinfo=None):
                continue  # this wall time doesn't exist today (clocks went forward)
            if start <= t < end:
                out.add(t)
        day += timedelta(days=1)
    return sorted(out)


def iso(t):
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def clean(text):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text or "")).split())


def parse_date(text):
    if not text:
        return None
    try:
        t = parsedate_to_datetime(text.strip())
    except (TypeError, ValueError):
        try:
            t = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    return t.astimezone(UTC) if t.tzinfo else None


def with_categories(url):
    """WordPress leaves categories out unless asked, and they are the best way to spot opinion pieces."""
    return url.replace("_fields=date_gmt,link,title", "_fields=date_gmt,link,title,class_list") if "class_list" not in url else url


def fetch(url):
    url = with_categories(url)
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SomewhereToday/1.0 (+https://miguelpg.org)"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.read(8_000_000)
        except Exception as e:
            last = e
            if attempt < 2:
                time.sleep(2 ** (attempt + 1))
    raise last


SUBSCRIBE_PITCH = r"ser suscriptor es|ser lector es informarte|hazte suscriptor|suscr[íi]bete (hoy|ahora|ya)\b|being a subscriber is|subscribe (now|today)\b|become a (subscriber|member) (today|now)"
PUZZLE_SECTIONS = {"juegos", "crucigrama", "crucigramas", "crossword", "crosswords", "sudoku", "puzzles",
                   "horoscopo", "horoscopos", "horoscope", "horoscopes"}


def is_puzzle(title, link):
    """True for a crossword, sudoku or horoscope page listed in a paper's feed as if it were a story."""
    if PUZZLE_SECTIONS & set(urlparse(link or "").path.lower().split("/")):
        return True
    return bool(re.match(r"\s*(jugar|juega|play)\b.{0,20}\b(crucigrama|sudoku|crossword)", title or "", re.I))


def junk_text(text):
    """True for an SEO keyword list or site blurb instead of a description of the story, such as
    'Find the latest news on Government Elections Policies Law Democracy ...'."""
    t = clean(text or "")
    if not t:
        return False
    if re.search(SUBSCRIBE_PITCH, t, re.I):
        return True
    if re.match(r"^(find|get|read|stay|catch up|check out|browse|follow)\b.{0,50}\b(latest|breaking|top|live)\b.{0,25}\b(news|updates|headlines)\b", t, re.I):
        return True
    words = re.findall(r"[^\W\d_][\w'’-]*", t)
    if len(words) >= 12:
        caps = sum(1 for w in words if w[0].isupper())
        stops = sum(1 for w in words if w.lower() in {"the", "a", "an", "is", "was", "are", "were", "of", "to", "in", "for", "on", "and", "by", "that", "with", "has", "have", "as", "at"})
        if caps / len(words) > .5 and stops / len(words) < .2:
            return True
    return False


def opening(text):
    """At most two sentences, about 280 characters."""
    text = re.sub(r"\s*(\[(…|\.\.\.)\]|The post .* appeared first on .*)$", "", clean(text))
    text = re.sub(r"^By\s+.{0,80}?[\w.+-]+@[\w-]+(\.[a-z]{2,3})+\s*", "", text)  # byline and email
    text = re.sub(r"\s*(\.\.\.\s*)?Read the latest breaking news on .*$", "…", text)
    if len(text) < 50 or re.search(r"newspaper of record", text, re.I) or junk_text(text):
        return None  # a tag or the site's slogan, not the story
    text = re.sub(r'(?<=[a-z0-9)"”])([.!?])(?=[A-Z][a-z])', r"\1 ", text)  # "facility.The revelation"
    parts = re.split(r"(?<!\bMr\.)(?<!\bMs\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bMrs\.)(?<!\b[A-Z]\.)(?<=[.!?。])\s+", text)
    out = parts[0]
    if len(parts) > 1 and len(out) < 80 and len(out) + len(parts[1]) <= 250:
        out += " " + parts[1]
    if len(out) > 700:
        out = out[:700].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return tidy_end(dateline_free(out)) or None


def dateline_free(text):
    """Drops a leading byline and dateline such as 'By: A. Name KOROR, Palau (Dec. 17, 2026) —'."""
    return re.sub(r"^By:?\s+[^—–]{0,120}?\([^)]{3,30}\d{4}\)\s*[—–-]\s*", "", text or "")


def tidy_end(text):
    """An excerpt never stops mid-sentence: cut back to the last full sentence, or mark the cut with an ellipsis."""
    if not text or re.search(r"[.!?。…][\"”’)]?$", text):
        return text
    cut = max(text.rfind(". "), text.rfind("! "), text.rfind("? "))
    if cut >= 60:
        return text[:cut + 1]
    return text.rstrip(" ,;:—-") + "…"


def fuller(desc, paragraphs):
    """Papers often cut their own preview text short. If so, take the sentence from the article itself."""
    d = clean(desc)
    if d and re.search(r"[.!?。][\"”’)]?$", d) and not d.endswith("..."):
        return d
    head = re.sub(r"^By\s+.{0,80}?[\w.+-]+@[\w-]+(\.[a-z]{2,3})+\s*", "", d)[:40]
    if len(head) >= 25:
        for para in paragraphs:
            para = clean(para)
            i = para.find(head)
            if i >= 0:
                return para[i:]
    return d


LATIN = set("en es fr pt it de nl ca gl eu da no sv fo is fi et lv lt pl cs sk sl hr ro hu sq id tr az uz sw".split())


def language_of_text(text, declared):
    """Wikidata and feeds often name the wrong language (an English edition of a Spanish paper, say), so check the words themselves.
    Only for Latin-script text: the detector has no Georgian, Mongolian and so on."""
    letters = re.sub(r"[\W\d_]+", "", text or "")
    if declared not in LATIN or len(letters) < 40 or len(re.findall(r"[A-Za-zÀ-ɏ]", letters)) < 0.9 * len(letters):
        return declared
    try:
        from langdetect import DetectorFactory, detect_langs
        DetectorFactory.seed = 0
        top = detect_langs(text)[0]
    except Exception:
        return declared
    code = top.lang.split("-")[0]
    return code if top.prob >= 0.95 and code in LANGUAGES and code in LATIN else declared


def preview_of(url):
    """(photo, opening lines) from the link preview a publisher sets on the article. Either can be None."""
    class Meta(HTMLParser):
        found = {}
        paragraphs = []
        inp = False
        body = []
        art = 0
        def handle_endtag(self, tag):
            if tag == "article" and self.art:
                self.art -= 1
            if tag == "p":
                if self.inp and self.art:
                    self.body.append(self.paragraphs[-1])
                self.inp = False
        def handle_data(self, data):
            if self.inp:
                self.paragraphs[-1] += data
        def handle_starttag(self, tag, attrs):
            if tag == "article":
                self.art += 1
            if tag == "p":
                self.inp = True
                self.paragraphs.append("")
            a = dict(attrs)
            k = (a.get("property") or a.get("name") or "").lower()
            if tag == "meta" and k in ("og:image", "og:image:secure_url", "twitter:image", "og:description", "description") and a.get("content"):
                self.found.setdefault(k, a["content"].strip())
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SomewhereToday/1.0 (+https://miguelpg.org)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            page = r.read(1_500_000).decode("utf-8", "replace")
        m = Meta()
        m.found = {}
        m.paragraphs = []
        m.body = []
        m.feed(page)
    except Exception:
        return None, None
    text = opening(fuller(m.found.get("og:description") or m.found.get("description") or "", m.paragraphs))
    if not text:  # no description from the paper: use the first sentence of the article
        text = next((o for o in (opening(p) for p in m.body if re.search(r"[.!?。][\"”’“)]?\s*$", clean(p))) if o), None)
    for k in ("og:image:secure_url", "og:image", "twitter:image"):
        src = urljoin(url, m.found.get(k, ""))
        if m.found.get(k) and src.startswith("https://") and not re.search(r"logo|favicon|placeholder|default", urlparse(src).path, re.I):
            return src, text
    return None, text


# How papers label opinion writing, in every language the sources publish in.
OPINION_WORDS = "|".join([
    r"opinion|opinions|op[- ]?eds?|commentary|editorials?|columns?|columnists?|guest (?:column|essay|view|post)|letters? to the editor|letters|my view|viewpoints?",
    r"opinión|opiniones|columna|columnas|columnistas|tribuna|carta al director|cartas(?: al director)?|editorial(?:es)?",   # es
    r"opinião|opiniões|coluna|colunas|colunistas|artigo de opinião",                                                        # pt
    r"opinió|opinions?|cartes|iritzia|iritziak|editoriala|zutabea",                                                         # ca eu
    r"tribune(?: libre)?|[ée]ditorial|[ée]ditos?|chroniques?|courrier des lecteurs|point de vue|lettre ouverte|d[ée]bats?|id[ée]es", # fr
    r"meinung(?:en)?|kommentare?|leitartikel|kolumne|glosse|leserbriefe?|gastbeitrag|standpunkt",                            # de
    r"opinione|opinioni|commento|commenti|editoriale|rubrica|lettere?(?: al direttore)?",                                    # it
    r"opinie|opiniestuk|commentaar|ingezonden|mening",                                                                      # nl
    r"debatt?|meninger|meining|leder|ledare|klumme|kronikk?|krönika|læserbrev|leserbrev|insändare|åsikt(?:er)?|lesarabræv|viðmerking|kjak", # da no sv fo
    r"skoðun|skoðanir|leiðari|pistill|pistlar",                                                                             # is
    r"mielipide|mielipiteet|pääkirjoitus|kolumnit?|kommentti",                                                              # fi
    r"opinia|felieton|komentarz|publicystyka|listy",                                                                        # pl
    r"názor|názory|komentáře?|glosa|sloupek",                                                                               # cs
    r"vélemény|publicisztika|jegyzet|kommentár",                                                                            # hu
    r"opinii|comentariu|comentarii",                                                                                        # ro
    r"mišljenje|kolumna|kolumne|komentari?|stav|komente",                                                                   # hr sr sq
    r"мишљење|колумна|колумне|колумни|коментар|став|мислење",                                                               # sr mk
    r"мнение|мнения|колонка|колонки|комментарий|комментарии|точка зрения|редакционная",                                     # ru
    r"үзэл бодол|байр суурь|fikr|mulohaza|фикр",                                                                            # mn uz
    r"άποψη|απόψεις|γνώμη|σχόλιο|σχόλια|αρθρογραφία|στήλη",                                                                 # el
    r"görüş|görüşler|yorum|yorumlar|köşe yazıs?ı|köşe yazıları|yazarlar|rəy|köşə(?: yazısı)?",                              # tr az
    r"აზრი|მოსაზრება|ბლოგი|სვეტი",                                                                                          # ka
    r"nuomonė|nuomonės|komentaras|komentarai",                                                                              # lt
    r"opini|tajuk(?: rencana)?|kolom|surat pembaca",                                                                        # id
    r"رأي|الرأي|آراء|مقال رأي|مقالات(?: الرأي)?|افتتاحية|דעה|דעות|טור",                                                     # ar he
    r"社説|コラム|論説|意見|主張|オピニオン|사설|칼럼|오피니언|기고|논평",                                                  # ja ko
    r"arvamus|juhtkiri|viedoklis|viedokļi|komentár|mnenje|позиция",                                                          # et lv sk sl bg
    r"社論|社论|社評|社评|評論|评论|專欄|专栏|觀點|观点",                                                                   # zh
])
OPINION_TITLE = re.compile(rf"^\W*(?:{OPINION_WORDS})\s*(?:[:：|｜–—\]】〕-]|$)|[|｜–—-]\s*(?:{OPINION_WORDS})\W*$", re.I)
OPINION_URL = re.compile(r"/(?:opinions?|opinion-[^/]*|opini[oó]n(?:es)?|opiniao|opinioni?|opinie|opinii|opinia|opini|op-?eds?|commentary|editorials?|editoriale|edito|columns?|columnists?|columnas?|columnistas|colunas?|colunistas|letters(?:-to-the-editor)?|tribune?a?|chroniques?|courrier-des-lecteurs|meinung(?:en)?|kommentare?|kolumn[ae]|leserbriefe?|commenti|lettere|debatt?|meninger|leder|ledare|kronikk?|kronika|insandare|asikter|skodun|skodanir|mielipide|mielipiteet|paakirjoitus|kolumni|felieton|nazory?|komentare?|velemeny|misljenje|komentari?|mnenie|mneniya|kolonk[ai]|apopseis|gorus|yorum|kose-yazilari|yazarlar|nuomones|iritzia|мнение|мнения|колумни|колумне|رأي|الرأي|آراء|社説|コラム|사설|칼럼|오피니언)/", re.I)


def _word_filter():
    """The private blocked-word list: secrets SOMEWHERE_BLOCKED_WORDS (JSON) and the optional SOMEWHERE_BLOCKED_WORDS_2 (more languages),
    or somewhere/blocked-words.json when testing locally. The lists are merged."""
    import unicodedata
    lists = []
    try:
        raw = os.environ.get("SOMEWHERE_BLOCKED_WORDS", "").strip()
        if raw:
            lists.append(json.loads(raw))
        else:
            path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "somewhere", "blocked-words.json")
            with open(path, encoding="utf8") as f:
                lists.append(json.load(f))
    except (OSError, ValueError):
        return None
    raw2 = os.environ.get("SOMEWHERE_BLOCKED_WORDS_2", "").strip()
    if raw2:
        try:
            lists.append(json.loads(raw2))
        except ValueError:
            print("::warning::SOMEWHERE_BLOCKED_WORDS_2 is not valid JSON and was ignored")
    lists = [d for d in lists if isinstance(d, dict)]
    words = [w for d in lists for w in d.get("words", [])]
    subs = [x for d in lists for x in d.get("substrings", [])]
    if not words and not subs:
        return None
    parts = []
    for w in words:
        parts.append(r"\s+".join(re.escape(x).replace(r"\*", r"\w*") for x in unicodedata.normalize("NFC", w.lower()).split()))
    rx = re.compile(r"(?<!\w)(?:" + "|".join(parts) + r")(?!\w)", re.I) if parts else None
    return rx, [unicodedata.normalize("NFC", x.lower()) for x in subs]


_BLOCKED = _word_filter()


def is_blocked(*texts):
    """True when a headline or excerpt contains a word from the private blocked-word list (original language or English)."""
    if not _BLOCKED:
        return False
    import unicodedata
    rx, subs = _BLOCKED
    for t in texts:
        t = unicodedata.normalize("NFC", (t or "")).lower()
        if t and ((rx and rx.search(t)) or any(x in t for x in subs)):
            return True
    return False


# Product recalls and legal or public notices read as labels, not stories, and usually come without a photo or text.
ROUTINE_NOTICE = re.compile(r"\brecall(?:s|ed)?\b|\bpublic notices?\b|\blegal notices?\b|\bnotice of\b|\bobituar(?:y|ies)\b|\bavis de\b|\brappel de produit\b|\be-?editions?\b|\be-?papers?\b|\bdigital edition\b|\bprint edition\b|\btoday'?s (?:paper|front page)\b|\bfront page\b|\bedici[oó]n (?:digital|impresa)\b|\bpremi[eè]re page\b|\bpapier du jour\b", re.I)


def is_opinion(title, link, cats=()):
    return bool(OPINION_TITLE.search(title or "") or OPINION_URL.search(unquote(urlparse(link or "").path))
                or any(re.fullmatch(OPINION_WORDS, (c or "").strip(), re.I) for c in cats))


def wp_as_rss(raw):
    """Turn a WordPress posts response into RSS items so both kinds go through the same filters."""
    root = ET.Element("rss")
    for post in json.loads(raw):
        item = ET.SubElement(root, "item")
        ET.SubElement(item, "title").text = (post.get("title") or {}).get("rendered", "")
        ET.SubElement(item, "link").text = post.get("link", "")
        ET.SubElement(item, "pubDate").text = (post.get("date_gmt") or "") + "+00:00"
        for c in post.get("class_list") or []:
            if isinstance(c, str) and c.startswith("category-"):
                ET.SubElement(item, "category").text = re.sub(r"-\d+$", "", c[9:]).replace("-", " ")
    return root


def articles(source, raw, now):
    root = wp_as_rss(raw) if source.get("feed_type") == "wp" else ET.fromstring(raw)
    f = source.get("filters") or {}
    out = []
    for item in list(root.iter("item")) + list(root.iter(ATOM + "entry")):
        atom = item.tag == ATOM + "entry"
        p = ATOM if atom else ""
        title = clean(item.findtext(p + "title"))
        if atom:
            link = next((l.get("href") for l in item.findall(p + "link") if l.get("rel", "alternate") == "alternate"), None)
            when = parse_date(item.findtext(p + "published"))
            cats = [c.get("term", "") for c in item.findall(p + "category")]
        else:
            link = (item.findtext("link") or "").strip()
            when = parse_date(item.findtext("pubDate"))
            cats = [clean(c.text) for c in item.findall("category")]
        if not title or not link or not when or urlparse(link).scheme not in ("http", "https"):
            continue
        if when > now + timedelta(hours=1) or now - when > timedelta(hours=source.get("max_age_hours", 48)):
            continue
        if f.get("include_url") and not re.search(f["include_url"], link):
            continue
        if f.get("exclude_url") and re.search(f["exclude_url"], link):
            continue
        if f.get("exclude_title") and re.search(f["exclude_title"], title, re.I):
            continue
        if f.get("include_category") and not set(f["include_category"]) & set(cats):
            continue
        if re.search(r"sponsored|patrocinad|publirreportaje|advertorial|classifieds", " ".join(cats), re.I):
            continue
        if is_opinion(title, link, cats) or is_puzzle(title, link) or is_blocked(title) or ROUTINE_NOTICE.search(title or ""):
            continue
        out.append({"title": title, "url": link, "published": when})
    return sorted(out, key=lambda a: a["published"], reverse=True)


def translate(text, lang, state, cfg, now):
    """Return (english or None, status). Cached; every submitted character counts against the monthly cutoff."""
    if lang == "en":
        return None, "not_needed"
    key = hashlib.sha256(f"{text}\0{lang}\0en".encode()).hexdigest()
    cache = state.setdefault("translations", {})
    if key in cache:
        cache[key]["used"] = iso(now)
        return cache[key]["text"], "translated"
    secret = os.environ.get("AZURE_TRANSLATOR_KEY")
    if not secret:
        return None, "unavailable"
    month = now.strftime("%Y-%m")
    used = state.setdefault("characters", {})
    if used.get(month, 0) + len(text) > cfg["monthly_character_cutoff"]:
        return None, "unavailable"
    used[month] = used.get(month, 0) + len(text)
    headers = {"Ocp-Apim-Subscription-Key": secret, "Content-Type": "application/json; charset=UTF-8"}
    if os.environ.get("AZURE_TRANSLATOR_REGION"):
        headers["Ocp-Apim-Subscription-Region"] = os.environ["AZURE_TRANSLATOR_REGION"]
    url = "https://api.cognitive.microsofttranslator.com/translate?api-version=3.0&to=en" + (f"&from={lang}" if lang else "")
    try:
        req = urllib.request.Request(url, data=json.dumps([{"Text": text}]).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=15) as r:
            english = json.load(r)[0]["translations"][0]["text"]
    except Exception as e:
        print(f"::warning::translation failed: {type(e).__name__}")
        return None, "unavailable"
    cache[key] = {"text": english, "used": iso(now)}
    return english, "translated"


def shuffled(items):
    items = list(items)
    RNG.shuffle(items)  # Fisher-Yates
    return items


def quick(url):
    url = with_categories(url)
    req = urllib.request.Request(url, headers={"User-Agent": "SomewhereToday/1.0 (+https://miguelpg.org)"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return r.read(8_000_000)


def probe(sources, state, now, get=quick):
    """Try candidate publications; only the ones that return recent stories from their own site join the rotation."""
    seen = state.setdefault("probes", {})
    due = [s for s in sources if s.get("probe") and (s["source_id"] not in seen or
           (not seen[s["source_id"]]["ok"] and parse_date(seen[s["source_id"]]["checked"]) < now - timedelta(days=7)))]
    due = due[:400]  # a big batch is spread over several runs

    def check(s):
        host = urlparse(s["homepage_url"]).netloc.removeprefix("www.")
        for url, kind in ((s["feed_url"], "wp"), (s["homepage_url"] + "/feed/", "rss"), (s["homepage_url"] + "/rss", "rss")):
            try:
                found = articles({**s, "feed_type": kind}, get(url), now)
            except Exception:
                continue
            if any(urlparse(a["url"]).netloc.removeprefix("www.").endswith(host) for a in found):
                return s["source_id"], {"ok": True, "feed_url": url, "feed_type": kind, "checked": iso(now)}
        return s["source_id"], {"ok": False, "checked": iso(now)}

    with ThreadPoolExecutor(max_workers=24) as pool:
        for sid, result in pool.map(check, due):
            seen[sid] = result
    out = []
    for s in sources:
        if not s.get("probe"):
            out.append(s)
        elif seen.get(s["source_id"], {}).get("ok"):
            p = seen[s["source_id"]]
            out.append({**s, "feed_url": p["feed_url"], "feed_type": p["feed_type"]})
    if due:
        print(f"checked {len(due)} candidates; {sum(1 for s in out if s['active'])} publications in rotation")
    return out


def eligible_cells(sources, cfg):
    cells = {}
    for s in sources:
        if s["active"] and s["feed_url"]:
            cells.setdefault(str(s["healpix_cell_id"]), []).append(s)
    for c, group in cells.items():
        group.sort(key=lambda s: not s["mandatory_representation_tags"])
        cells[c] = {s["source_id"]: s for s in group[: cfg["max_active_per_cell"]]}
    return cells


def try_cell(cell, pubs, state, feeds, now, get, reuse):
    q = state["pub_queues"].setdefault(cell, [])
    q[:] = [p for p in q if p in pubs]
    refill = shuffled(p for p in pubs if p not in q)
    if not q:
        q.extend(refill)
        order = list(q)
    else:
        order = list(q) + refill
    for pid in order:
        s = pubs[pid]
        health = state["health"].setdefault(pid, {"consecutive_failures": 0, "last_successful_fetch": None})
        if pid not in feeds:
            try:
                feeds[pid] = articles(s, get(s["feed_url"]), now)
                health.update(consecutive_failures=0, last_successful_fetch=iso(now))
            except Exception as e:
                feeds[pid] = []
                health["consecutive_failures"] += 1
                state["stats"]["failed_retrievals"] += 1
                print(f"::warning::{pid}: {type(e).__name__}: {e}")
        pool = feeds[pid]
        if reuse:  # nothing new anywhere in the cell: bring back the one shown longest ago
            pool = sorted(pool, key=lambda a: state["used"].get(a["url"], ""))
        for a in pool:
            if reuse or a["url"] not in state["used"]:
                if pid in q:
                    q.remove(pid)
                return s, a
    return None


def pick(cells, state, feeds, now, get):
    cyc = state["cycle"]
    cyc["queue"] = [c for c in cyc["queue"] if c in cells]
    cyc["done"] = [c for c in cyc["done"] if c in cells]
    for c in cells:  # newly eligible cells join the current cycle at a random position
        if c not in cyc["queue"] and c not in cyc["done"]:
            cyc["queue"].insert(RNG.randint(0, len(cyc["queue"])), c)

    def new_cycle():
        fresh = shuffled(c for c in cells if c not in cyc["queue"])
        last = state.get("last_cell")
        if len(fresh) > 1 and fresh[0] == last:
            fresh.append(fresh.pop(0))
        cyc["queue"] = fresh + cyc["queue"]
        cyc["done"] = []
        state["stats"]["cycles"] += 1

    if not cyc["queue"]:
        new_cycle()
    for reuse in (False, True):
        for round_ in (1, 2):
            for c in list(cyc["queue"]):
                b = state["backoff"].get(c)
                if not reuse and b and parse_date(b["until"]) > now:
                    continue
                found = try_cell(c, cells[c], state, feeds, now, get, reuse)
                if found:
                    cyc["queue"].remove(c)
                    cyc["done"].append(c)
                    state["backoff"].pop(c, None)
                    return c, found
                if not reuse:
                    failing = all(state["health"].get(p, {}).get("consecutive_failures", 0) for p in cells[c])
                    if failing:
                        n = (b or {}).get("failures", 0) + 1
                        state["backoff"][c] = {"failures": n, "until": iso(now + timedelta(minutes=min(360, 15 * 2 ** (n - 1))))}
            if round_ == 1 and cyc["done"]:
                new_cycle()  # the cells still waiting stay in the queue
    return None


def run(cfg, sources, state, public, now, get=fetch, preview=lambda url: (None, None), probe_get=quick):
    state.setdefault("cycle", {"queue": [], "done": []})
    for k in ("pub_queues", "backoff", "health", "used", "translations"):
        state.setdefault(k, {})
    state.setdefault("stats", {"cycles": 0, "headlines": 0, "failed_retrievals": 0})
    cells = eligible_cells(probe(sources, state, now, probe_get), cfg)
    horizon = now + timedelta(hours=cfg["prepare_hours_ahead"])
    slots = slot_times(cfg, now - timedelta(hours=3), horizon)
    past = [t for t in slots if t <= now]
    wanted = past[-1:] + [t for t in slots if t > now]
    have = {a["slot_id"]: a for a in public.get("slots", []) if not is_opinion(a.get("original_headline"), a.get("article_url"))
            and not is_puzzle(a.get("original_headline"), a.get("article_url"))
            and not is_blocked(a.get("original_headline"), a.get("english_headline"), a.get("excerpt"), a.get("english_excerpt"))}
    feeds = {}
    for t in wanted:
        sid = iso(t)
        if sid in have:
            continue  # idempotent: a prepared slot is never re-picked
        found = pick(cells, state, feeds, now, get)
        if not found:
            break
        cell, (s, a) = found
        lang = s["primary_language"]
        english, status = translate(a["title"], lang, state, cfg, now)
        nxt = slot_times(cfg, t + timedelta(seconds=1), t + timedelta(hours=5))
        have[sid] = {
            "article_id": hashlib.sha256(a["url"].encode()).hexdigest()[:16], "slot_id": sid,
            "display_from": sid, "display_until": iso(nxt[0]) if nxt else None,
            "cell_id": int(cell), "source_id": s["source_id"], "publication_name": s["publication_name"],
            "locality": s["primary_locality"], "administrative_region": s["administrative_region"],
            "country_or_territory": s["country_or_territory"], "latitude": s["latitude"], "longitude": s["longitude"],
            "original_language_code": lang, "original_language_name": LANGUAGES.get(lang, lang),
            "original_headline": a["title"], "english_headline": english, "translation_status": status,
            "article_url": a["url"], "published_at": iso(a["published"]), "retrieved_at": iso(now),
        }
        state["used"][a["url"]] = f"{iso(now)}#{state['stats']['headlines']:09d}"
        state["last_cell"] = cell
        state["stats"]["headlines"] += 1
    for a in have.values():  # once a key is added, translate headlines that are already queued
        if a["translation_status"] == "unavailable" and parse_date(a["display_until"] or iso(horizon)) > now:
            a["english_headline"], a["translation_status"] = translate(a["original_headline"], a["original_language_code"], state, cfg, now)
    for a in have.values():  # looked up once per headline, including ones queued before photos existed
        if parse_date(a["display_until"] or iso(horizon)) <= now:
            continue
        if a.get("lang_v") != 1 and a.get("excerpt"):
            a["lang_v"] = 1
            lang = language_of_text(a["original_headline"] + ". " + a["excerpt"], a["original_language_code"])
            if lang != a["original_language_code"]:
                a["original_language_code"], a["original_language_name"] = lang, LANGUAGES.get(lang, lang)
                a["english_excerpt"] = None
                a["english_headline"], a["translation_status"] = translate(a["original_headline"], lang, state, cfg, now)
        if a.get("preview_v") != 4:
            photo, text = preview(a["article_url"])
            a["image_url"] = photo or a.get("image_url")
            a["excerpt"] = text or a.get("excerpt")
            a["english_excerpt"] = None
            a["preview_v"] = 4
        a["excerpt"] = opening(a["excerpt"] or "")
        if a["excerpt"] and not a.get("english_excerpt") and a["original_language_code"] != "en":
            a["english_excerpt"] = translate(a["excerpt"], a["original_language_code"], state, cfg, now)[0]
    for a in have.values():
        if junk_text(a.get("excerpt")) or junk_text(a.get("english_excerpt")):
            a["excerpt"] = a["english_excerpt"] = None  # a keyword list got published as the description
    for k in [k for k, a in have.items() if is_blocked(a.get("original_headline"), a.get("english_headline"), a.get("excerpt"), a.get("english_excerpt"))]:
        del have[k]  # blocked once its text or translation is known; the slot is picked again next run
    old = lambda stamp, days: parse_date(stamp.split("#")[0]) < now - timedelta(days=days)
    state["used"] = {u: d for u, d in state["used"].items() if not old(d, 45)}
    state["translations"] = {k: v for k, v in state["translations"].items() if not old(v["used"], 45)}
    keep = sorted(have)
    live = [k for k in keep if parse_date(k) <= now]
    first = live[-12] if len(live) >= 12 else None
    public = {"generated_at": iso(now), "slots": [have[k] for k in keep if not first or k >= first]}
    return state, public


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save(path, data):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)


if __name__ == "__main__":
    if _BLOCKED is None:
        sys.exit("The blocked-word list is missing or unreadable. Add it as the SOMEWHERE_BLOCKED_WORDS secret "
                 "(Settings > Secrets and variables > Actions). Nothing was changed, so the published headlines stay as they are.")
    d, state_path, out_path = sys.argv[1:4]
    cfg = load(os.path.join(d, "config.json"), None)
    sources = load(os.path.join(d, "sources.json"), None)["sources"]
    import discover
    state = load(state_path, {})
    sources = discover.refresh(sources, state, datetime.now(UTC))
    state, public = run(cfg, sources, state, load(out_path, {}), datetime.now(UTC), preview=preview_of)
    if not public["slots"]:
        sys.exit("no headlines could be prepared; leaving the published data as it is")
    save(state_path, state)
    save(out_path, public)
    for a in public["slots"]:
        print(a["slot_id"], a["locality"], "|", a["original_headline"])
