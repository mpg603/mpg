"""Builds wikipedia/speakers.json, the speaker-population table behind wikipedia.html.

Rules the table follows (they are also shown to visitors on the page):
  * One row per Wikipedia language code (the code in the edition's address, e.g. eo.wikipedia.org). Codes are matched by
    ISO 639 code, never by name. Where Wikipedia's edition covers a macrolanguage but the source counts only one variety,
    the row says so in `note` and carries unc=True.
  * `n` is a number of people, or absent when there is no reliable estimate. The page shows "N/A", never zero.
  * `basis`: "L1+L2" (native plus second-language speakers), "L1" (native only), "fluent" (people who say they speak it well),
    "census" (people who reported it in a national census).
  * `st` is the verification status of the row:
        "checked"     the figure was read from the cited source while this table was assembled
        "provisional" a rounded (2 significant figures) estimate compiled from Ethnologue, national censuses and the language's
                      English Wikipedia article, NOT re-read line by line. Shown with a "~" and can be hidden on the page.
  * `unc=True` flags an estimate whose published range is wide, or whose definition of "speaker" is disputed.
  * `lo`/`hi` give the published range when there is one.
Add or fix a row, then run:  python3 scripts/speakers_catalog.py
"""
import json, os, datetime

SRC = {
 "ETH26": {"t": "Ethnologue 2026, as tabulated in Wikipedia's \u201cList of languages by total number of speakers\u201d", "u": "https://en.wikipedia.org/wiki/List_of_languages_by_total_number_of_speakers"},
 "ETH26L1": {"t": "Ethnologue 2026, as tabulated in Wikipedia's \u201cList of languages by number of native speakers\u201d", "u": "https://en.wikipedia.org/wiki/List_of_languages_by_number_of_native_speakers"},
 "CONLANG": {"t": "Conlang speaker survey compiled from each language's Wikipedia article", "u": "https://tmh.conlang.org/conlang-speakers"},
 "ESPE": {"t": "Wikipedia, \u201cEsperanto\u201d (c. 100,000 fluent speakers); Wandel 2015 (Facebook-based estimate of up to about 2 million)", "u": "https://en.wikipedia.org/wiki/Esperanto"},
 "VOLA": {"t": "Paul La Farge, 2000 (about 20 speakers), as cited by Wikipedia and Springer's Esperanto and Volap\u00fck discussion", "u": "https://en.wikipedia.org/wiki/Volap%C3%BCk"},
 "SANS": {"t": "Census of India 2011: people who named Sanskrit as their mother tongue (about 2.36 million report some knowledge)", "u": "https://ar.wal.unesco.org/countries/india/languages/sanskrit"},
 "HAWA": {"t": "Discover magazine: more than 18,600 people speak Hawaiian as fluently as English", "u": "https://www.discovermagazine.com/planet-earth/how-to-resurrect-dying-languages"},
 "REVI": {"t": "Wikipedia, \u201cList of revived languages\u201d: about 500 people with some fluency", "u": "https://en.wikipedia.org/wiki/List_of_revived_languages"},
 "NZ2023": {"t": "Stats NZ, 2023 Census: people who said they can hold a conversation about a lot of everyday things in te reo M\u0101ori (213,849)", "u": "https://www.stats.govt.nz/information-releases/2023-census-population-dwelling-and-housing-highlights/"},
 "PROV": {"t": "Compiled from Ethnologue (2023\u20132026 editions), national censuses and the language's English Wikipedia article; rounded to 2 significant figures; not re-checked line by line", "u": ""},
}

# code: kind. Anything not listed is a natural (living, naturally evolved) language.
KIND = {
 "eo": "constructed", "io": "constructed", "ia": "constructed", "vo": "constructed", "avk": "constructed", "ie": "constructed",
 "lfn": "constructed", "nov": "constructed", "jbo": "constructed", "tok": "constructed", "isv": "constructed",
 "la": "historical", "ang": "historical", "got": "historical", "lzh": "historical", "cu": "historical", "arc": "historical",
 "pi": "historical", "sa": "historical",
}
TAGS = {  # extra labels shown next to the language
 "kw": ["revived"], "gv": ["revived"], "haw": ["revitalized"], "he": ["revived"], "mi": ["revitalized"],
 "chr": ["endangered"], "smn": ["endangered"], "stq": ["endangered"], "vep": ["endangered"], "atj": ["endangered"],
 "cy": ["revitalized"], "ga": ["revitalized"], "br": ["endangered"],
 "simple": ["simplified English"], "sa": ["classical", "liturgical"], "la": ["classical", "liturgical"], "cu": ["liturgical"],
}
NOTE = {
 "simple": "Simple English is a controlled register of English; it has no separate population of speakers.",
 "zh": "Wikipedia's Chinese edition is written in Standard Chinese. The figure is Ethnologue's for Mandarin Chinese; Wu, Cantonese, Min Nan, Hakka and other varieties have their own editions.",
 "ar": "Ethnologue counts Modern Standard Arabic as 335 million second-language speakers and none as native; counting the spoken varieties would give a larger total.",
 "hi": "Hindi excluding Urdu, as Ethnologue counts it.",
 "en": "English excluding creoles.", "es": "Spanish excluding creoles.",
 "bh": "Bhojpuri native speakers only (Ethnologue lists about 53 million; second-language speakers are under 1 million).",
 "eo": "Estimates run from about 30,000 to about 2 million depending on who counts as a speaker; about 1,000 to 2,000 people grew up speaking it natively.",
 "io": "Published estimates run from 1,000 to 5,000.",
 "ia": "Estimate from 2000; counts people able to write it.",
 "vo": "The figure dates from 2000 and counts people who can hold a conversation.",
 "tok": "Self-reported intermediate, advanced and fluent speakers in the 2021 Toki Pona census: a floor, since not everyone took part.",
 "isv": "Interslavic estimate from 2020; learners and users, since there are no native speakers.",
 "sa": "People who named Sanskrit as their mother tongue in India's 2011 census. India has no consistently reported native community; the census figure is self-reported.",
 "haw": "Revitalization programs since the 1980s; the figure counts people who speak it as fluently as English.",
 "kw": "Revived language; the number of people with some fluency is hard to pin down.",
}
# code: (kind override or None, n, basis, source id, year, status, unc, lo, hi)
R = {
 "en": (1493000000, "L1+L2", "ETH26", 2026, "checked", False),
 "zh": (1183000000, "L1+L2", "ETH26", 2026, "checked", True),
 "hi": (611000000, "L1+L2", "ETH26", 2026, "checked", False),
 "es": (561000000, "L1+L2", "ETH26", 2026, "checked", False),
 "ar": (335000000, "L1+L2", "ETH26", 2026, "checked", True),
 "bh": (53000000, "L1", "ETH26L1", 2026, "checked", False),
 "eo": (100000, "fluent", "ESPE", 2017, "checked", True, 30000, 2000000),
 "io": (3000, "fluent", "CONLANG", None, "checked", True, 1000, 5000),
 "ia": (1500, "fluent", "CONLANG", 2000, "checked", True),
 "tok": (408, "fluent", "CONLANG", 2021, "checked", True),
 "vo": (20, "fluent", "VOLA", 2000, "checked", True),
 "isv": (7000, "fluent", "CONLANG", 2020, "checked", True),
 "sa": (24821, "census", "SANS", 2011, "checked", True),
 "haw": (18600, "fluent", "HAWA", None, "checked", True),
 "kw": (500, "fluent", "REVI", None, "checked", True),
 # --- provisional: well-documented, large or medium languages (2 significant figures)
 "pt": (260000000, "L1+L2"), "fr": (310000000, "L1+L2"), "ru": (255000000, "L1+L2"), "bn": (284000000, "L1+L2"),
 "ur": (230000000, "L1+L2"), "id": (200000000, "L1+L2"), "de": (134000000, "L1+L2"), "ja": (123000000, "L1+L2"),
 "mr": (99000000, "L1+L2"), "te": (96000000, "L1+L2"), "tr": (90000000, "L1+L2"), "ta": (87000000, "L1+L2"),
 "vi": (86000000, "L1+L2"), "ko": (82000000, "L1+L2"), "it": (68000000, "L1+L2"), "th": (61000000, "L1+L2"),
 "gu": (62000000, "L1+L2"), "kn": (59000000, "L1+L2"), "fa": (83000000, "L1+L2", True), "pl": (45000000, "L1+L2"),
 "uk": (41000000, "L1+L2"), "my": (43000000, "L1+L2"), "ml": (36000000, "L1+L2"), "uz": (35000000, "L1+L2"),
 "nl": (25000000, "L1+L2"), "ro": (28000000, "L1+L2"), "az": (24000000, "L1+L2", True), "kk": (13000000, "L1+L2"),
 "sw": (98000000, "L1+L2"), "ha": (80000000, "L1+L2"), "yo": (47000000, "L1+L2"), "ig": (31000000, "L1+L2"),
 "am": (57000000, "L1+L2"), "ne": (25000000, "L1+L2"), "si": (17000000, "L1+L2"), "pa": (113000000, "L1+L2", True),
 "ceb": (28000000, "L1+L2"), "tl": (83000000, "L1+L2", True), "jv": (82000000, "L1+L2"), "su": (42000000, "L1+L2"),
 "mg": (26000000, "L1+L2"), "zu": (28000000, "L1+L2"), "xh": (19000000, "L1+L2"), "af": (17000000, "L1+L2"),
 "el": (13000000, "L1+L2"), "hu": (13000000, "L1+L2"), "sv": (13000000, "L1+L2"), "cs": (11000000, "L1+L2"),
 "he": (9500000, "L1+L2"), "bg": (8000000, "L1+L2"), "sr": (9000000, "L1+L2", True), "hr": (5500000, "L1+L2"),
 "da": (6000000, "L1+L2"), "fi": (5400000, "L1+L2"), "no": (5300000, "L1+L2", True), "sk": (5200000, "L1+L2"),
 "lt": (3000000, "L1+L2"), "sl": (2500000, "L1+L2"), "lv": (1700000, "L1+L2"), "et": (1100000, "L1+L2"),
 "ka": (3700000, "L1+L2"), "hy": (3700000, "L1+L2"), "ca": (10000000, "L1+L2"), "gl": (2400000, "L1+L2"),
 "eu": (800000, "L1+L2", True), "cy": (540000, "census"), "ga": (1900000, "census", True), "mi": (213849, "conv", "NZ2023", 2023, "checked", False),
 "gv": (1800, "census", True), "br": (210000, "L1", True), "nv": (170000, "L1"), "chr": (2000, "fluent", True),
 "smn": (400, "L1", True), "stq": (2000, "L1", True), "vep": (3000, "L1", True), "oc": (1900000, "L1+L2", True),
 "is": (350000, "L1+L2"), "fo": (72000, "L1"), "lb": (390000, "L1"), "mt": (520000, "L1"), "sq": (7500000, "L1+L2"),
 "be": (7500000, "L1+L2"), "mk": (2100000, "L1+L2"), "bs": (2600000, "L1+L2"), "tt": (5200000, "L1"), "ba": (1100000, "L1"),
 "cv": (1000000, "L1"), "ce": (1700000, "L1"), "ps": (60000000, "L1+L2", True), "sd": (35000000, "L1+L2", True), "ku": (26000000, "L1+L2", True),
 "ckb": (8000000, "L1", True), "mn": (6000000, "L1+L2"), "km": (17000000, "L1+L2"), "lo": (7000000, "L1+L2"), "ms": (290000000, "L1+L2", True),
 "so": (24000000, "L1+L2"), "rw": (13000000, "L1+L2"), "sn": (15000000, "L1+L2"), "qu": (7000000, "L1"), "gn": (6000000, "L1+L2"),
 "ay": (2000000, "L1"), "ht": (13000000, "L1+L2"), "yi": (1000000, "L1"), "wo": (12000000, "L1+L2"), "ln": (45000000, "L1+L2"),
}
for code, row in list(R.items()):
    if len(row) == 2 or (len(row) == 3 and isinstance(row[2], bool)):
        n, basis, *u = row
        R[code] = (n, basis, "PROV", None, "provisional", bool(u and u[0]))

def build():
    langs = {}
    for code in sorted(set(KIND) | set(TAGS) | set(R) | set(NOTE)):
        e = {"k": KIND.get(code, "natural")}
        if code in TAGS: e["tags"] = TAGS[code]
        if code in R:
            row = R[code]
            n, basis, src, yr, st, unc = row[:6]
            e.update({"n": n, "basis": basis, "src": src, "st": st})
            if yr: e["yr"] = yr
            if unc: e["unc"] = True
            if len(row) > 6: e["lo"], e["hi"] = row[6], row[7]
        if code in NOTE: e["note"] = NOTE[code]
        langs[code] = e
    return langs

if __name__ == "__main__":
    langs = build()
    withn = [c for c, v in langs.items() if "n" in v]
    out = {"version": 1, "updated": datetime.date.today().isoformat(), "sources": SRC, "languages": langs}
    path = os.path.join(os.path.dirname(__file__), "..", "wikipedia", "speakers.json")
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
    ck = sum(1 for c in withn if langs[c]["st"] == "checked")
    print(len(langs), "rows,", len(withn), "with a speaker figure,", ck, "checked,", len(withn) - ck, "provisional")
