"""Offline tests for scripts/world_votes.py. Run: python3 -m unittest tests.test_world_votes -v  (from the repo root)."""
import sys, os, datetime as dt, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import world_votes as W


def a(title, text=None, red=False):
    return '<a href="/wiki/%s" title="%s"%s>%s</a>' % (title.replace(" ", "_"), title, ' class="new"' if red else "", text or title)


def page(*bits):
    return '<div class="mw-parser-output">' + "".join(bits) + "</div>"


NATIONAL_2027 = page(
    "<h2>January</h2><ul>",
    "<li><b>3 January</b>: %s, %s<sup class='reference'>[1]</sup></li>" % (a("Elections in Atlantis", "Atlantis"), a("2027 Atlantis presidential election", "President")),
    "<li>10\u201311 January: %s, %s and %s</li>" % (a("Elections in Borduria", "Borduria"), a("2027 Borduria parliamentary election", "Parliament"), a("2027 Borduria referendum", "Referendum")),
    "<li>30 January \u2013 1 February: %s, %s</li>" % (a("Elections in Cascadia", "Cascadia"), a("2027 Cascadia general election", "General election")),
    "</ul><h2>February</h2><ul>",
    "<li>7 February: %s, %s</li>" % (a("Elections in Atlantis", "Atlantis"), a("2027 Atlantis municipal elections", "Municipal elections")),
    "<li>14 February: %s, <s>%s</s></li>" % (a("Elections in Dorne", "Dorne"), a("2027 Dorne parliamentary election", "Parliament")),
    "<li>20 February: %s, %s (cancelled)</li>" % (a("Elections in Elbonia", "Elbonia"), a("2027 Elbonia presidential election", "President")),
    "<li>21 February: %s, %s (postponed)</li>" % (a("Elections in Freedonia", "Freedonia"), a("2027 Freedonia parliamentary election", "Parliament")),
    "<li>22 February: %s, %s (postponed from 8 February)</li>" % (a("Elections in Genovia", "Genovia"), a("2027 Genovia parliamentary election", "Parliament")),
    "<li>28 February: %s, %s (expected)</li>" % (a("Elections in Hyrule", "Hyrule"), a("2027 Hyrule presidential election", "President")),
    "</ul><h2>October</h2><ul><li>October: Oman, Parliament</li><li>Unknown date: Wakanda</li></ul>",
)
LOCAL_2027 = page(
    "<ul><li>7 February: %s<ul><li>%s, %s</li><li>%s, %s</li></ul></li>" % (a("Elections in Atlantis", "Atlantis"), a("Pacifica", "Pacifica"), a("2027 Pacifica mayoral election", "Mayor"), "Highlands", "by-election"),
    "<li>3 January: %s, %s</li></ul>" % (a("Elections in Atlantis", "Atlantis"), a("2027 Atlantis presidential election", "President (again)")),
)
NATIONAL_2026 = page(
    "<ul><li>30 December: %s, %s</li><li>31 December: %s, %s</li></ul>" % (
        a("Elections in Borduria", "Borduria"), a("2026 Borduria senate election", "Senate"), a("Elections in Kiribati", "Kiribati"), a("2026 Kiribati parliamentary election", "Parliament")))


# Markup copied from the live "2027 national electoral calendar" (January section and the Indirect elections section).
REAL_JAN = ('<div class="mw-content-ltr mw-parser-output" lang="en" dir="ltr"><div class="mw-heading mw-heading2"><h2 id="January">January</h2></div>\n'
  '<ul><li>16 January: <a href="/wiki/Elections_in_Nigeria" title="Elections in Nigeria">Nigeria</a>, <a href="/wiki/2027_Nigerian_general_election" title="2027 Nigerian general election">President, Senate and House of Representatives</a></li>\n'
  '<li>27 January: <a href="/wiki/Elections_in_Kyrgyzstan" title="Elections in Kyrgyzstan">Kyrgyzstan</a>, <a href="/wiki/2027_Kyrgyz_presidential_election" title="2027 Kyrgyz presidential election">President</a>'
  '<sup id="cite&#95;ref-1" class="reference"><a href="#cite_note-1"><span class="cite-bracket">&#91;</span>1<span class="cite-bracket">&#93;</span></a></sup></li></ul>\n'
  '<div class="mw-references-wrap"><ol class="references">\n<li id="cite&#95;note-1"><span class="mw-cite-backlink"><b><a href="#cite_ref-1">^</a></b></span> <span class="reference-text"><cite class="citation web cs1">Chipegin, Anton (16 April 2025). <a rel="nofollow" class="external text" href="https://timesca.com/x/">"Kyrgyzstan Sets Date"</a></cite></span>\n</li>\n</ol></div></div>')
REAL_INDIRECT = ('<div class="mw-parser-output"><div class="mw-heading mw-heading2"><h2 id="Indirect_elections">Indirect elections</h2></div>\n<ul>'
  '<li>30 January: <a href="/wiki/Elections_in_Germany" title="Elections in Germany">Germany</a>, <a href="/wiki/2027_German_presidential_election" title="2027 German presidential election">President</a></li>\n'
  '<li>April and October: <a href="/wiki/Elections_in_India" title="Elections in India">India</a>, <a href="/wiki/2027_Rajya_Sabha_elections" title="2027 Rajya Sabha elections">Council of States</a></li>\n'
  '<li>May-June: <a href="/wiki/Elections_in_Albania" title="Elections in Albania">Albania</a>, <a href="/wiki/2027_Albanian_presidential_election" title="2027 Albanian presidential election">President</a></li>\n'
  '<li>24 May: <a href="/wiki/Netherlands" title="Netherlands">Netherlands</a>, <a href="/wiki/Senate_(Netherlands)" title="Senate (Netherlands)">Senate</a></li>\n'
  '<li>July: <a href="/wiki/Elections_in_India" title="Elections in India">India</a>, <a href="/wiki/2027_Indian_presidential_election" class="mw-redirect" title="2027 Indian presidential election">President</a></li></ul></div>')


REAL_LOCAL = ('<div class="mw-parser-output"><div class="mw-heading mw-heading2"><h2 id="January">January</h2></div>\n<ul><li>24 January: <a href="/wiki/Elections_in_Japan" title="Elections in Japan">Japan</a>\n'
  '<ul><li><a href="/wiki/Yamanashi_Prefecture" title="Yamanashi Prefecture">Yamanashi Prefecture</a>, <a href="/w/index.php?title=2027_Yamanashi_gubernatorial_election&amp;action=edit&amp;redlink=1" class="new" title="2027 Yamanashi gubernatorial election (page does not exist)">Governor</a></li>\n'
  '<li><a href="/wiki/K%C5%8Dfu" title="K\u014dfu">K\u014dfu</a>, <a href="/w/index.php?title=2027_K%C5%8Dfu_mayoral_election&amp;action=edit&amp;redlink=1" class="new" title="2027 K\u014dfu mayoral election (page does not exist)">Mayor</a></li></ul></li></ul></div>')

class Fake(W.Api):
    def __init__(self, pages, wd=None, ext=None, qid=None):
        self.pages, self.wd, self.ext, self.q = pages, wd or {}, ext or {}, qid or {}
        self.text = {}

    def wikitext(self, title, host="en.wikipedia.org"):
        return self.text.get(title)

    def parse(self, title, host="en.wikipedia.org"):
        return self.pages.get(title)

    def qids(self, titles, host="en.wikipedia.org"):
        return {t: self.q[t] for t in titles if t in self.q}

    def entities(self, ids):
        return {i: self.wd[i] for i in ids if i in self.wd}

    def extracts(self, titles, host="en.wikipedia.org"):
        return {t: self.ext[t] for t in titles if t in self.ext}


def ent(label_en, label_es=None, claims=None, sitelinks=None):
    return {"labels": {"en": {"value": label_en}, **({"es": {"value": label_es}} if label_es else {})}, "claims": claims or {}, "sitelinks": sitelinks or {}}


def claim(v, q=None):
    return {"mainsnak": {"datavalue": {"value": v}}, "qualifiers": q or {}, "rank": "normal"}


def item(i):
    return {"entity-type": "item", "id": i}


def t(date):
    y, m, d = date.split("-")
    return {"time": "+%s-%s-%sT00:00:00Z" % (y, m, d), "precision": 11}


class Parse(unittest.TestCase):
    def setUp(self):
        self.raw = W.parse_calendar(NATIONAL_2027, 2027, "n")

    def find(self, article):
        return [r for r in self.raw if r["article"] == article]

    def test_single_day(self):
        r = self.find("2027 Atlantis presidential election")[0]
        self.assertEqual((r["start"], r["end"], r["precision"], r["type"]), (dt.date(2027, 1, 3), dt.date(2027, 1, 3), "day", "presidential"))
        self.assertEqual(r["country_text"], "Atlantis")

    def test_footnote_is_not_text(self):
        self.assertNotIn("[1]", self.find("2027 Atlantis presidential election")[0]["raw"])

    def test_range_and_two_elections_on_one_line(self):
        p = self.find("2027 Borduria parliamentary election")[0]
        r = self.find("2027 Borduria referendum")[0]
        self.assertEqual((p["start"], p["end"]), (dt.date(2027, 1, 10), dt.date(2027, 1, 11)))
        self.assertEqual((r["type"], p["type"]), ("referendum", "parliamentary"))

    def test_cross_month_range(self):
        r = self.find("2027 Cascadia general election")[0]
        self.assertEqual((r["start"], r["end"]), (dt.date(2027, 1, 30), dt.date(2027, 2, 1)))

    def test_month_only_never_gets_a_day(self):
        m = [r for r in self.raw if r["precision"] == "month"]
        self.assertTrue(m and all(r["start"].day == 1 for r in m))
        self.assertFalse([r for r in self.raw if "Wakanda" in (r["raw"] or "") and r["precision"] == "day"])

    def test_flags(self):
        self.assertTrue(self.find("2027 Elbonia presidential election")[0]["cancelled"])
        self.assertTrue(self.find("2027 Freedonia parliamentary election")[0]["postponed"])
        self.assertFalse(self.find("2027 Genovia parliamentary election")[0]["postponed"])  # postponed *from* means this is the new date
        self.assertTrue(self.find("2027 Dorne parliamentary election")[0]["struck"])
        self.assertTrue(self.find("2027 Hyrule presidential election")[0]["tentative"])
        self.assertFalse(self.find("2027 Atlantis presidential election")[0]["tentative"])

    def test_nested_local_calendar(self):
        raw = W.parse_calendar(LOCAL_2027, 2027, "l")
        m = [r for r in raw if r["article"] == "2027 Pacifica mayoral election"][0]
        self.assertEqual((m["start"], m["country_text"], m["place"], m["type"]), (dt.date(2027, 2, 7), "Atlantis", "Pacifica", "mayoral"))
        b = [r for r in raw if r["article"] is None and r["type"] == "byelection"]
        self.assertTrue(b and b[0]["country_text"] == "Atlantis")

    def test_table_layout(self):
        h = "<table><tr><th>Date</th><th>Country</th><th>Type</th></tr><tr><td>5 March</td><td>%s</td><td>%s</td></tr></table>" % (a("Atlantis"), a("2027 Atlantis presidential election", "President"))
        raw = W.parse_calendar(h, 2027, "t")
        self.assertEqual(len(raw), 1)
        self.assertEqual(raw[0]["start"], dt.date(2027, 3, 5))

    def test_us_style_dates(self):
        raw = W.parse_calendar("<ul><li>March 4\u20135: Atlantis, President</li></ul>", 2027, "u")
        self.assertEqual((raw[0]["start"], raw[0]["end"]), (dt.date(2027, 3, 4), dt.date(2027, 3, 5)))

    def test_classify(self):
        for s, k in [("2027 X by-election", "byelection"), ("Constitutional referendum", "referendum"), ("Presidential and parliamentary", "presidential"),
                     ("Municipal elections", "local"), ("Senate", "parliamentary"), ("State legislature", "parliamentary"), ("Gubernatorial", "gubernatorial"), ("???", "other")]:
            self.assertEqual(W.classify(s), k, s)


class RealMarkup(unittest.TestCase):
    def test_january(self):
        raw = W.parse_calendar(REAL_JAN, 2027, "n")
        self.assertEqual([(r["article"], str(r["start"]), r["country_text"], r["type"]) for r in raw],
                         [("2027 Nigerian general election", "2027-01-16", "Nigeria", "presidential"), ("2027 Kyrgyz presidential election", "2027-01-27", "Kyrgyzstan", "presidential")])

    def test_references_are_not_elections(self):
        self.assertEqual(len(W.parse_calendar(REAL_JAN, 2027, "n")), 2)

    def test_indirect_section(self):
        raw = W.parse_calendar(REAL_INDIRECT, 2027, "n")
        by = {(r["country_text"], r["precision"]): r for r in raw}
        self.assertEqual(str(by[("Germany", "day")]["start"]), "2027-01-30")
        self.assertEqual(by[("Germany", "day")]["article"], "2027 German presidential election")
        self.assertEqual(str(by[("Netherlands", "day")]["start"]), "2027-05-24")
        self.assertEqual(by[("Netherlands", "day")]["type"], "parliamentary")      # Senate
        self.assertFalse([r for r in raw if r["precision"] == "day" and r["country_text"] in ("India", "Albania")])   # no single day given

    def test_real_nested_local_calendar_with_unwritten_pages(self):
        raw = W.parse_calendar(REAL_LOCAL, 2027, "l")
        self.assertEqual([(r["article"], r["country_text"], r["place"], r["type"], str(r["start"])) for r in raw],
                         [(None, "Japan", "Yamanashi Prefecture", "gubernatorial", "2027-01-24"), (None, "Japan", "K\u014dfu", "mayoral", "2027-01-24")])

    def test_name_fallback_covers_countries_without_a_resolved_item(self):
        z = W.Zones()
        for n in ("Nigeria", "Kyrgyzstan", "Germany", "Netherlands", "United States", "United Kingdom", "South Korea", "Czech Republic", "Ivory Coast", "Eswatini"):
            self.assertTrue(z.iso_by_name(n), n)


class Build(unittest.TestCase):
    NOW = dt.datetime(2027, 1, 2, 12, 0, tzinfo=dt.timezone.utc)

    def pages(self):
        return {"2027 national electoral calendar": NATIONAL_2027, "2027 local electoral calendar": LOCAL_2027, "2026 national electoral calendar": NATIONAL_2026}

    def country_world(self):
        q = {"Elections in Atlantis": "Q10", "Elections in Borduria": "Q11", "Elections in Cascadia": "Q12", "Elections in Kiribati": "Q13", "Elections in Hyrule": "Q14",
             "Elections in Genovia": "Q15"}
        wd = {"Q10": ent("Elections in the US", claims={"P1001": [claim(item("Q30"))]}), "Q30": ent("United States", "Estados Unidos", {"P297": [claim("US")], "P41": [claim("Flag of the United States.svg")]}),
              "Q11": ent("Elections in France", claims={"P1001": [claim(item("Q142"))]}), "Q142": ent("France", "Francia", {"P297": [claim("FR")], "P41": [claim("Flag of France.svg")]}),
              "Q12": ent("Elections in NZ", claims={"P1001": [claim(item("Q664"))]}), "Q664": ent("New Zealand", "Nueva Zelanda", {"P297": [claim("NZ")]}),
              "Q13": ent("Kiribati", claims={"P297": [claim("KI")]}), "Q14": ent("Japan", claims={"P297": [claim("JP")]}), "Q15": ent("Italy", claims={"P297": [claim("IT")]})}
        return q, wd

    def build(self, now=None, prev=None, **kw):
        q, wd = self.country_world()
        q.update(kw.pop("qid", {}))
        wd.update(kw.pop("wd", {}))
        api = Fake(self.pages(), wd, kw.pop("ext", {}), q)
        return W.finish(W.build(api, now or self.NOW, prev, log=lambda *a: None))

    def by(self, doc, article_or_id):
        return [e for e in doc["elections"] if article_or_id in (e["article"], e["id"])]

    def test_excluded_and_kept(self):
        d = self.build()
        ids = {e["article"] for e in d["elections"]}
        for gone in ("2027 Elbonia presidential election", "2027 Freedonia parliamentary election", "2027 Dorne parliamentary election"):
            self.assertNotIn(gone, ids)
        for kept in ("2027 Atlantis presidential election", "2027 Genovia parliamentary election", "2027 Hyrule presidential election"):
            self.assertIn(kept, ids)
        self.assertFalse([e for e in d["elections"] if e["date_start"].endswith("-01") and "Oman" in str(e)])
        self.assertGreaterEqual(d["stats"]["month_only"], 2)

    def test_dedup_across_calendars(self):
        d = self.build()
        self.assertEqual(len(self.by(d, "2027 Atlantis presidential election")), 1)

    def test_same_vote_listed_with_and_without_an_article(self):
        # crashed every run on GitHub: the copy without an article was removed twice
        named = "<li>9 March: %s, %s</li>" % (a("Elections in Atlantis", "Atlantis"), a("2027 Atlantis mayoral election", "Mayor"))
        bare = "<li>9 March: %s, Mayor</li>" % a("Elections in Atlantis", "Atlantis")
        for lines in (named + bare, bare + named, bare + named + bare):
            api = Fake({"2027 local electoral calendar": page("<ul>", lines, "</ul>")}, self.country_world()[1], {}, self.country_world()[0])
            d = W.finish(W.build(api, self.NOW, log=lambda *x: None))
            self.assertEqual([e["article"] for e in d["elections"]], ["2027 Atlantis mayoral election"])

    def test_tentative_status(self):
        d = self.build()
        self.assertEqual(self.by(d, "2027 Hyrule presidential election")[0]["status"], "tentative")
        self.assertEqual(self.by(d, "2027 Atlantis presidential election")[0]["status"], "scheduled")

    def test_time_zones_span_the_country(self):
        d = self.build()
        us = self.by(d, "2027 Atlantis presidential election")[0]
        self.assertEqual(us["tz"][0], "America/New_York")
        self.assertIn(us["tz"][1], ("Pacific/Honolulu", "America/Adak"))
        d = self.build(now=dt.datetime(2026, 12, 31, 9, tzinfo=dt.timezone.utc))
        ki = [e for e in d["elections"] if e["country"]["iso"] == "KI"][0]
        self.assertEqual(ki["tz"][0], "Pacific/Kiritimati")      # UTC+14: first place on Earth to see the date
        self.assertEqual(ki["tz"][1], "Pacific/Tarawa")

    def test_december_to_january(self):
        d = self.build(now=dt.datetime(2026, 12, 31, 9, tzinfo=dt.timezone.utc))
        starts = sorted(e["date_start"] for e in d["elections"])
        self.assertIn("2026-12-30", starts)      # still in the file the day after: it may be live in the far west
        self.assertIn("2026-12-31", starts)
        self.assertIn("2027-01-03", starts)
        # a year-end election listed in both years' calendars is one election
        d2 = self.build(now=dt.datetime(2027, 1, 5, tzinfo=dt.timezone.utc))
        self.assertNotIn("2026-12-30", [e["date_start"] for e in d2["elections"]])

    def test_enrichment_and_missing_data(self):
        wd = {"Q100": ent("2027 Atlantis presidential election", "Elecciones presidenciales de Atlantis de 2027",
                          {"P585": [claim(t("2027-01-03"))], "P726": [claim(item("Q201"), {"P102": [{"datavalue": {"value": item("Q301")}}]}), claim(item("Q202")), claim(item("Q203"), {"P582": [{}]})]},
                          {"eswiki": {"title": "Elecciones presidenciales de Atlantis de 2027"}}),
              "Q201": ent("Ann Example", None, {"P31": [claim(item("Q5"))], "P18": [claim("Ann.jpg")]}),
              "Q202": ent("Bo Nophoto", "Bo Sinfoto", {"P31": [claim(item("Q5"))]}),
              "Q203": ent("Withdrawn Person", None, {"P31": [claim(item("Q5"))]}),
              "Q301": ent("Blue Party", "Partido Azul", {"P31": [claim(item("Q7278"))], "P154": [claim("Blue.svg")]})}
        d = self.build(wd=wd, qid={"2027 Atlantis presidential election": "Q100"}, ext={"2027 Atlantis presidential election": "The election will be held on 3 January 2027."})
        e = self.by(d, "2027 Atlantis presidential election")[0]
        p = e["participants"]
        self.assertEqual(p["kind"], "candidates")
        self.assertFalse(p["complete"])
        self.assertEqual([x["name"]["en"] for x in p["items"]], ["Ann Example", "Bo Nophoto"])   # the withdrawn one is left out
        self.assertEqual(p["items"][0]["party"]["name"]["es"], "Partido Azul")
        self.assertEqual(p["items"][0]["image"], "Ann.jpg")
        self.assertIsNone(p["items"][1].get("image"))
        self.assertEqual(e["names"]["es"], "Elecciones presidenciales de Atlantis de 2027")
        self.assertEqual(e["status"], "scheduled")
        self.assertEqual(e["summary"]["en"], "The election will be held on 3 January 2027.")

    def test_unenriched_has_no_participants_key(self):
        d = self.build()
        self.assertNotIn("participants", self.by(d, "2027 Hyrule presidential election")[0])

    def test_party_list_election(self):
        wd = {"Q100": ent("X", None, {"P726": [claim(item("Q301")), claim(item("Q302"))]}),
              "Q301": ent("Blue Party", None, {"P31": [claim(item("Q7278"))]}), "Q302": ent("Red Party", None, {"P154": [claim("Red.svg")]})}
        d = self.build(wd=wd, qid={"2027 Atlantis presidential election": "Q100"})
        self.assertEqual(self.by(d, "2027 Atlantis presidential election")[0]["participants"]["kind"], "parties")

    def test_wikidata_disagrees_makes_it_tentative(self):
        wd = {"Q100": ent("X", None, {"P585": [claim(t("2027-01-17"))]})}
        d = self.build(wd=wd, qid={"2027 Atlantis presidential election": "Q100"})
        e = self.by(d, "2027 Atlantis presidential election")[0]
        self.assertEqual((e["status"], e["date_start"], e.get("note")), ("tentative", "2027-01-03", "dates_differ"))

    def test_lead_says_postponed_or_cancelled(self):
        wd = {"Q100": ent("X"), "Q101": ent("Y")}
        d = self.build(wd=wd, qid={"2027 Atlantis presidential election": "Q100", "2027 Cascadia general election": "Q101"},
                       ext={"2027 Atlantis presidential election": "The election was postponed indefinitely.", "2027 Cascadia general election": "The election has been cancelled."})
        self.assertEqual(self.by(d, "2027 Atlantis presidential election")[0]["status"], "tentative")
        self.assertEqual(self.by(d, "2027 Cascadia general election"), [])

    def test_multi_day_end_from_wikidata(self):
        wd = {"Q100": ent("X", None, {"P580": [claim(t("2027-01-03"))], "P582": [claim(t("2027-01-04"))]})}
        d = self.build(wd=wd, qid={"2027 Atlantis presidential election": "Q100"})
        e = self.by(d, "2027 Atlantis presidential election")[0]
        self.assertEqual((e["date_start"], e["date_end"], e["status"]), ("2027-01-03", "2027-01-04", "scheduled"))

    def test_earlier_enrichment_survives_a_failed_lookup(self):
        prev = {"elections": [{"id": "2027-atlantis-presidential-election", "participants": {"kind": "candidates", "complete": False, "total_known": 1, "items": [{"name": {"en": "Kept"}, "kind": "person"}]}}]}
        d = self.build(prev=prev)
        self.assertEqual(self.by(d, "2027 Atlantis presidential election")[0]["participants"]["items"][0]["name"]["en"], "Kept")


# From the live "2026 Serbian presidential election" article (December 2026), when Wikidata named no candidates.
SERBIA = """{{Short description|none}}
{{Infobox election
| type = presidential
| before_election = {{nowrap|[[Aleksandar Čupić]] {{small|(acting)}}}}
<!-- Bogoljub Karić -->| candidate1 = [[Bogoljub Karić]]
| image1 = Bogoljub Karić (2017).jpg
| party1 = [[Strength of Serbia Movement|PSS]]
| colour1 = #0C4076
<!-- Ivica Dačić -->| candidate2 = [[Ivica Dačić]]
| image2 = Ivica Dačić (2023).jpg
| party2 = [[Socialist Party of Serbia|SPS]]
| alliance2 = [[Ivica Dačić – Factor of Stability!|No Surrender, Long Live Serbia]]
| colour2 = {{party color|Socialist Party of Serbia}}
<!-- Radomir Saičić -->| candidate3 = [[Radomir Saičić]]
| image3 = Radomir Saičić (2026-11).png
| party3 = [[Independent politician|Independent]]
| alliance3 = [[Student List|Students Are Winning Again]]
}}
A presidential election will be held."""


class Infobox(unittest.TestCase):
    def test_candidates_parties_and_portraits(self):
        p = W.infobox_participants(SERBIA)
        self.assertEqual((p["kind"], p["total_known"], p["source"]), ("candidates", 3, "wikipedia"))
        self.assertEqual([(x["name"]["en"], x["party"]["name"]["en"], x["image"]) for x in p["items"]],
                         [("Bogoljub Karić", "Strength of Serbia Movement", "Bogoljub Karić (2017).jpg"),
                          ("Ivica Dačić", "Socialist Party of Serbia", "Ivica Dačić (2023).jpg"),
                          ("Radomir Saičić", "Students Are Winning Again", "Radomir Saičić (2026-11).png")])

    def test_parties_only_and_nothing(self):
        p = W.infobox_participants("{{Infobox legislative election|leader1=[[A B]]|party1=[[Blue Party (Fiji)|Blue Party]]|party2=TBD}}")
        self.assertEqual((p["kind"], [x["name"]["en"] for x in p["items"]]), ("parties", ["Blue Party"]))
        self.assertIsNone(W.infobox_participants("No infobox here."))
        self.assertIsNone(W.infobox_participants("{{Infobox election|candidate1=TBD}}"))

    def test_country_tags_are_dropped_but_real_names_kept(self):
        for raw, clean in [("People's Alliance (Fiji)", "People's Alliance"), ("Democratic Party (US)", "Democratic Party"),
                           ("[[John Smith (politician)]]", "John Smith"), ("[[Communist Party of India (Marxist)]]", "Communist Party of India (Marxist)"),
                           ("Coalition", "")]:
            self.assertEqual(W.plain_name(raw), clean, raw)

    def test_used_when_wikidata_names_nobody(self):
        b = Build()
        q, wd = b.country_world()
        api = Fake(b.pages(), wd, {}, q)
        api.text = {"2027 Atlantis presidential election": SERBIA}
        d = W.finish(W.build(api, Build.NOW, log=lambda *x: None))
        e = [e for e in d["elections"] if e["article"] == "2027 Atlantis presidential election"][0]
        self.assertEqual(len(e["participants"]["items"]), 3)


class Sanity(unittest.TestCase):
    def test_refuses_empty_and_shrunken(self):
        self.assertIn("only 0", W.sane({"elections": []}, None))
        prev = {"elections": [{}] * 100}
        self.assertTrue(W.sane({"elections": [{}] * 30}, prev))
        self.assertIsNone(W.sane({"elections": [{}] * 80}, prev))

    def test_every_page_down_publishes_nothing(self):
        doc = W.finish(W.build(Fake({}), dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc), None, log=lambda *a: None))
        self.assertTrue(W.sane(doc, None))


class NestedInfobox(unittest.TestCase):
    """Laid out like the 2027 Nigerian general election page: each race's box sits inside the one before."""
    BOX = """{{Infobox election
| country = Nigeria
| module = {{Infobox election
| embed = yes
| image1 = Bola Tinubu portrait.jpg
| nominee1 = {{nowrap|[[Bola Tinubu]]}}
| party1 = All Progressives Congress
| image2 =
| nominee2 = {{nowrap|[[Sandy Onor]]}}
| party2 = People's Democratic Party (Nigeria)
| nominee4 = {{nowrap|[[Peter Obi]]}}
| party4 = [[Nigeria Democratic Congress|NDC]]
| module = {{Infobox legislative election
| party1 = All Progressives Congress | leader1 = [[Godswill Akpabio]]
}}
}}
}}"""

    def test_presidential_nominees_found_inside_module(self):
        r = W.infobox_participants(self.BOX)
        self.assertEqual(r["kind"], "candidates")
        self.assertEqual([i["name"]["en"] for i in r["items"]], ["Bola Tinubu", "Sandy Onor", "Peter Obi"])
        self.assertEqual(r["items"][2]["party"]["name"]["en"], "Nigeria Democratic Congress")

    def test_general_election_with_a_president_is_presidential(self):
        self.assertEqual(W.classify("2027 Nigerian general election", "President, Senate and House of Representatives"), "presidential")
        self.assertEqual(W.classify("2027 Cascadia general election", "General election"), "parliamentary")


if __name__ == "__main__":
    unittest.main()
