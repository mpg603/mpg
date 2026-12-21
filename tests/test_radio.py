import tempfile
import datetime as dt
"""Offline tests for scripts/update_radio.py. Run: python3 -m unittest tests.test_radio -v  (from the repo root)."""
import sys, os, json, tempfile, unittest, datetime as dt
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import update_radio as R

BASE = dict(countrycode='FO', country='Faroe Islands', url_resolved='https://example.fo/live.mp3', stationuuid='abc', codec='MP3',
            lastcheckok=1, hls=0, ssl_error=0, bitrate=128, clickcount=100, votes=5, name='Station', geo_lat=62, geo_long=-7, homepage='https://example.fo/', state='', language='faroese', languagecodes='fo', tags='')


def cat(codes):
    return {'fetched_epoch': 0, 'fetched_at': 'x', 'groups': {c: [{'id': c + str(i)} for i in range(3)] for c in codes}}


class TestReliability(unittest.TestCase):
    def kept(self, **kw):
        return 'FO' in R.simplify([dict(BASE, **kw)])

    def test_good_row_is_kept(self):
        self.assertTrue(self.kept())

    def test_expiring_or_nonaudio_addresses_are_dropped(self):
        for u in ('https://example.fo/live.mp3?zt=abc', 'https://example.fo/s?token=1', 'https://example.fo/s?x=179711',
                  'https://example.fo/logo.png', 'https://tinyurl.com/abc', 'https://example.fo/list.m3u'):
            self.assertFalse(self.kept(url_resolved=u), u)
        self.assertTrue(self.kept(url_resolved='https://example.fo/live?aggregator=web'))

    def test_low_or_unknown_bitrate_is_dropped(self):
        self.assertFalse(self.kept(bitrate=0))
        self.assertFalse(self.kept(bitrate=16))

    def test_junk_names_are_dropped(self):
        self.assertFalse(self.kept(name='Radio TEST stream'))
        self.assertTrue(self.kept(name='Radio Streymur'))

    def test_popular_stations_come_first_and_lesser_ones_only_fill_empty_countries(self):
        rows = [dict(BASE, stationuuid='p', url_resolved='https://a.example.fo/p.mp3', homepage='https://a.example.fo/', clickcount=500),
                dict(BASE, stationuuid='q', url_resolved='https://b.example.fo/q.mp3', homepage='https://b.example.fo/', clickcount=0, votes=0)]
        self.assertEqual([s['id'] for s in R.simplify(rows)['FO']], ['p'])
        self.assertEqual([s['id'] for s in R.simplify(rows[1:])['FO']], ['q'])

    def test_lesser_stations_are_capped_at_two(self):
        rows = [dict(BASE, stationuuid=f'u{i}', url_resolved=f'https://h{i}.example.fo/s.mp3', homepage=f'https://h{i}.example.fo/', clickcount=0, votes=0) for i in range(5)]
        self.assertEqual(len(R.simplify(rows)['FO']), 2)


class TestSelect(unittest.TestCase):
    def test_cycle_covers_everyone_then_restarts(self):
        catalog = cat(['US', 'FO', 'CW', 'GL'])
        state, seen = {}, []
        for i in range(1, 5):
            day = f'2026-12-{i:02}'
            state = R.select_day(catalog, state, day)
            seen.append(state['featured']['code'])
            self.assertEqual(state, R.select_day(catalog, state, day))   # same day, same answer
        self.assertEqual(len(set(seen)), 4)
        nxt = R.select_day(catalog, state, '2026-12-05')
        self.assertNotEqual(nxt['featured']['code'], seen[-1])          # no repeat across the cycle boundary
        self.assertEqual(len(nxt['seen']), 1)

    def test_same_day_survives_catalog_change(self):
        state = R.select_day(cat(['US', 'FO']), {}, '2026-12-01')
        again = R.select_day(cat(['DE', 'FR', 'GL']), state, '2026-12-01')
        self.assertEqual(again['featured'], state['featured'])

    def test_removed_and_added_territories(self):
        state = R.select_day(cat(['US', 'FO']), {}, '2026-12-01')
        got = set()
        s = state
        for i in range(2, 6):
            s = R.select_day(cat(['FO', 'US', 'GU', 'NC']), s, f'2026-12-{i:02}')
            got.add(s['featured']['code'])
        self.assertTrue({'GU', 'NC'} <= got)                              # territories added later still get their turn
        s2 = R.select_day(cat(['FO']), {'date': '2026-12-01', 'seen': ['US', 'FO'], 'featured': {'code': 'US'}}, '2026-12-02')
        self.assertEqual(s2['featured']['code'], 'FO')                    # removed territory is ignored

    def test_empty_catalog(self):
        with self.assertRaises(ValueError):
            R.select_day({'groups': {}}, {}, '2026-12-01')


class TestFilter(unittest.TestCase):
    def test_keeps_good_station(self):
        g = R.simplify([BASE])
        self.assertEqual(g['FO'][0]['coords'], [62.0, -7.0])
        self.assertEqual(g['FO'][0]['lc'], 'fo')

    def test_rejects(self):
        for change in [dict(lastcheckok=0), dict(url_resolved='http://example.fo/live'), dict(codec='OGG'), dict(hls=1), dict(ssl_error=1),
                       dict(countrycode=''), dict(countrycode='ZZZ'), dict(stationuuid=''), dict(name='  '), dict(url_resolved='https://u:p@example.fo/x')]:
            self.assertEqual(R.simplify([{**BASE, **change}]), {}, change)

    def test_missing_coordinates_kept(self):
        self.assertIsNone(R.simplify([{**BASE, 'geo_lat': None}])['FO'][0]['coords'])
        self.assertIsNone(R.simplify([{**BASE, 'geo_lat': 0, 'geo_long': 0}])['FO'][0]['coords'])

    def test_limits_per_country_and_host(self):
        rows = [{**BASE, 'stationuuid': f'u{i}', 'url_resolved': f'https://s{i}.example.fo/x.mp3', 'name': f'N{i}', 'homepage': 'https://same.example.fo/'} for i in range(6)]
        self.assertEqual(len(R.simplify(rows)['FO']), R.MAX_PER_HOST)
        rows = [{**BASE, 'stationuuid': f'u{i}', 'url_resolved': f'https://s{i}.example.fo/x.mp3', 'name': f'N{i}', 'homepage': f'https://h{i}.example.fo/'} for i in range(20)]
        self.assertEqual(len(R.simplify(rows)['FO']), R.MAX_PER_COUNTRY)

    def test_rare_country_never_dropped_for_being_generic(self):
        g = R.simplify([{**BASE, 'tags': 'lofi,chillout', 'geo_lat': None, 'language': '', 'homepage': None}])
        self.assertIn('FO', g)

    def test_local_beats_generic(self):
        generic = {**BASE, 'stationuuid': 'g', 'url_resolved': 'https://a.example.com/g.mp3', 'homepage': 'https://a.example.com/', 'tags': 'lofi', 'name': 'G'}
        local = {**BASE, 'stationuuid': 'l', 'url_resolved': 'https://b.example.fo/l.mp3', 'name': 'L', 'tags': 'news'}
        for _ in range(20):
            self.assertEqual(R.simplify([generic, local], max_per_country=1)['FO'][0]['id'], 'l')


class TestSafety(unittest.TestCase):
    def test_public_host(self):
        for bad in ['localhost', '127.0.0.1', '10.0.0.5', '[::1]', 'intranet', 'radio.local', 'a.internal', '192.168.1.1', 'bad host.com', '', 'a..b.com']:
            self.assertFalse(R.public_host(bad), bad)
        self.assertTrue(R.public_host('stream.example.fo'))

    def test_dns_must_be_public(self):
        real = R.socket.getaddrinfo
        try:
            R._dns.clear()
            R.socket.getaddrinfo = lambda *a, **k: [(2, 1, 6, '', ('10.1.2.3', 443))]
            self.assertFalse(R.public_host('sneaky.example.fo', resolve=True))
            R._dns.clear()
            R.socket.getaddrinfo = lambda *a, **k: [(2, 1, 6, '', ('8.8.8.8', 443)), (2, 1, 6, '', ('169.254.1.1', 443))]
            self.assertFalse(R.public_host('mixed.example.fo', resolve=True))
            R._dns.clear()
            R.socket.getaddrinfo = lambda *a, **k: [(2, 1, 6, '', ('8.8.8.8', 443))]
            self.assertTrue(R.public_host('fine.example.fo', resolve=True))
            R._dns.clear()
            def boom(*a, **k):
                raise OSError('nx')
            R.socket.getaddrinfo = boom
            self.assertFalse(R.public_host('dead.example.fo', resolve=True))
        finally:
            R.socket.getaddrinfo = real
            R._dns.clear()

    def test_private_and_literal_streams_rejected(self):
        for url in ['https://127.0.0.1/live.mp3', 'https://10.0.0.1/x', 'https://radio.local/x', 'https://localhost/x']:
            self.assertEqual(R.simplify([{**BASE, 'url_resolved': url}]), {}, url)

    def test_blocklist(self):
        bl = {'domains': ['bad.fo'], 'ids': {'zzz'}}
        self.assertEqual(R.simplify([{**BASE, 'url_resolved': 'https://x.bad.fo/a.mp3'}], blocklist=bl), {})
        self.assertEqual(R.simplify([{**BASE, 'stationuuid': 'zzz'}], blocklist=bl), {})
        g = R.simplify([{**BASE, 'homepage': 'https://www.bad.fo/'}], blocklist=bl)
        self.assertIsNone(g['FO'][0]['homepage'])            # a blocked website is dropped, the stream itself is fine

    def test_word_filter(self):
        blocked = lambda *t: any('badword' in (x or '').lower() for x in t)
        self.assertEqual(R.simplify([{**BASE, 'name': 'Badword FM'}], blocked=blocked), {})
        self.assertEqual(R.simplify([{**BASE, 'tags': 'news,badword'}], blocked=blocked), {})
        self.assertIn('FO', R.simplify([BASE], blocked=blocked))

    def test_recent_check_required(self):
        now = dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc)
        old = {**BASE, 'lastcheckoktime_iso8601': '2026-11-01T00:00:00Z'}
        new = {**BASE, 'lastcheckoktime_iso8601': '2026-12-19T00:00:00Z'}
        self.assertEqual(R.simplify([old], now=now), {})
        self.assertIn('FO', R.simplify([new], now=now))
        self.assertEqual(R.simplify([{**BASE, 'lastcheckoktime_iso8601': 'junk'}], now=now), {})

    def test_popularity_nudges_order(self):
        quiet = {**BASE, 'stationuuid': 'q', 'url_resolved': 'https://a.example.com/q.mp3', 'homepage': 'https://a.example.com/', 'clickcount': 0, 'name': 'Q'}
        busy = {**BASE, 'stationuuid': 'b', 'url_resolved': 'https://b.example.com/b.mp3', 'homepage': 'https://b.example.com/', 'clickcount': 100000, 'name': 'B'}
        wins = sum(R.simplify([quiet, busy], max_per_country=1)['FO'][0]['id'] == 'b' for _ in range(60))
        self.assertGreater(wins, 40)


class TestZones(unittest.TestCase):
    def test_zones(self):
        z = R.Zones()
        if not z.by_iso:
            self.skipTest('no zone.tab on this machine')
        self.assertEqual(z.zone('FO', None), 'Atlantic/Faroe')           # a territory with one zone
        self.assertEqual(z.zone('GL', None) is None, len(z.by_iso['GL']) > 1)
        self.assertEqual(z.zone('BG', None), 'Europe/Sofia')
        self.assertIsNone(z.zone('US', None))                             # several zones and no coordinates: no time
        self.assertEqual(z.zone('US', [40.7, -74.0]), 'America/New_York')
        self.assertEqual(z.zone('US', [34.0, -118.2]), 'America/Los_Angeles')
        self.assertIsNone(z.zone('XX', [0, 0]))

    def test_simplify_attaches_tz(self):
        g = R.simplify([BASE], zones=R.Zones())
        self.assertEqual(g['FO'][0]['tz'], 'Atlantic/Faroe')


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.now = dt.datetime(2026, 12, 21, 12, tzinfo=dt.timezone.utc)

    def test_fresh_catalog_is_reused_without_network(self):
        R.atomic_json(self.d / 'c.json', {'version': R.CATALOG_VERSION, 'fetched_epoch': self.now.timestamp() - 3600, 'fetched_at': 'a', 'groups': {'FO': [{}]}})
        R.get_json = lambda url: (_ for _ in ()).throw(AssertionError('network used'))
        self.assertEqual(R.update_catalog(self.d / 'c.json', self.d / 's.json', self.now)['fetched_at'], 'a')

    def test_failure_keeps_old_and_cools_down(self):
        old = {'fetched_epoch': self.now.timestamp() - 9 * 86400, 'fetched_at': 'old', 'groups': {'FO': [{}]}}
        R.atomic_json(self.d / 'c.json', old)
        calls = []
        def boom(url):
            calls.append(url)
            raise OSError('down')
        R.get_json = boom
        self.assertEqual(R.update_catalog(self.d / 'c.json', self.d / 's.json', self.now), old)
        n = len(calls)
        self.assertEqual(R.update_catalog(self.d / 'c.json', self.d / 's.json', self.now + dt.timedelta(hours=1)), old)
        self.assertEqual(len(calls), n)                                   # no retry inside the cooldown

    def test_first_run_failure_raises(self):
        R.get_json = lambda url: (_ for _ in ()).throw(OSError('down'))
        with self.assertRaises(OSError):
            R.update_catalog(self.d / 'c.json', self.d / 's.json', self.now)

    def test_rate_limit_is_honoured(self):
        old = {'fetched_epoch': 0, 'fetched_at': 'old', 'groups': {'FO': [{}]}}
        R.atomic_json(self.d / 'c.json', old)
        def limited(url):
            raise R.RateLimited(7200)
        R.get_json = limited
        R.update_catalog(self.d / 'c.json', self.d / 's.json', self.now)
        self.assertEqual(json.loads((self.d / 's.json').read_text())['retry_after_epoch'], self.now.timestamp() + 7200)

    def test_small_or_shrunken_catalog_refused(self):
        old = {'fetched_epoch': 0, 'fetched_at': 'old', 'groups': {f'{chr(65 + i // 26)}{chr(65 + i % 26)}': [{}] for i in range(60)}}
        R.atomic_json(self.d / 'c.json', old)
        def servers_or_rows(url):
            if url.endswith('/servers'):
                return [{'name': 'de1.api.radio-browser.info'}]
            return [{**BASE, 'stationuuid': 'x'}]
        R.get_json = servers_or_rows
        self.assertEqual(R.update_catalog(self.d / 'c.json', self.d / 's.json', self.now)['fetched_at'], 'old')


if __name__ == '__main__':
    unittest.main()


class TestBrandCap(unittest.TestCase):
    def test_brand_of(self):
        self.assertEqual(R.brand_of('RRI Jakarta'), 'rri')
        self.assertEqual(R.brand_of('Radio Zet'), '')
        self.assertEqual(R.brand_of('FM 1'), '')


class TestPlaces(unittest.TestCase):
    def rows(self, spec):
        return [dict(BASE, stationuuid=f'u{i}', name=f'Name{i} Radio', url_resolved=f'https://h{i}.example.fo/s.mp3', homepage=f'https://h{i}.example.fo/',
                     state=state, geo_lat=lat, geo_long=lon) for i, (state, lat, lon) in enumerate(spec)]

    def test_stations_group_by_documented_region_without_padding(self):
        places = {}
        R.simplify(self.rows([('Streymoy', 62.0, -6.8), ('Streymoy (Faroe)', 62.0, -6.8), ('Eysturoy', 62.2, -6.9), ('', 62, -7)]), places=places)
        names = {p['name']: sorted(s['id'] for s in p['stations']) for p in places['FO']}
        self.assertEqual(names, {'Streymoy': ['u0', 'u1'], 'Eysturoy': ['u2']})      # the station with no region is not used as filler

    def test_country_without_any_region_gets_one_nationwide_place(self):
        places = {}
        R.simplify(self.rows([('', 62, -7), ('', 62, -7)]), places=places)
        self.assertEqual([p['name'] for p in places['FO']], [None])

    def test_place_coordinates_come_from_its_stations_only(self):
        places = {}
        R.simplify(self.rows([('Streymoy', 62.0, -6.8)]), places=places)
        self.assertEqual(places['FO'][0]['coords'], [62.0, -6.8])

    def test_place_is_capped_at_eight_stations(self):
        places = {}
        R.simplify(self.rows([('Streymoy', 62, -7)] * 12), places=places)
        self.assertEqual(len(places['FO'][0]['stations']), R.MAX_PER_PLACE)

    def test_featured_station_comes_from_a_place_of_its_country(self):
        places = {'FO': [{'name': 'Streymoy', 'coords': None, 'tz': None, 'stations': [{'id': 'a'}]}, {'name': 'Eysturoy', 'coords': None, 'tz': None, 'stations': [{'id': 'b'}]}]}
        catalog = {'fetched_epoch': 0, 'fetched_at': 'x', 'groups': {'FO': [{'id': 'a'}, {'id': 'b'}]}, 'places': places}
        f = R.select_day(catalog, {}, '2026-12-21')['featured']
        self.assertIn((f['place'], f['station']['id']), {('Streymoy', 'a'), ('Eysturoy', 'b')})


class TestStreamSafety(unittest.TestCase):
    def test_stream_like(self):
        S = R.stream_like
        self.assertTrue(S('https://listen.radioking.com/radio/400576/stream/452719'))
        self.assertTrue(S('https://example.org/live.mp3'))
        self.assertTrue(S('https://example.org/a', 'https://example.org/a'))
        self.assertFalse(S('https://www.example.org/'))
        self.assertFalse(S('https://example.org/about'))

    def test_homepage_never_the_stream(self):
        row = {'countrycode': 'ID', 'stationuuid': 'u1', 'name': 'Radio Satu', 'url_resolved': 'https://s.example.org/live',
               'homepage': 'https://listen.radioking.com/radio/400576/stream/452719', 'codec': 'MP3', 'lastcheckok': 1,
               'lastcheckoktime_iso8601': '2999-01-01T00:00:00Z', 'ssl_error': 0, 'clickcount': 50, 'bitrate': 128}
        out = R.simplify([row], now=R.dt.datetime(2026, 12, 1, tzinfo=R.UTC))
        for lst in out.values():
            for st in lst:
                self.assertIsNone(st['homepage'])

    def test_probe_rejects_unsafe_addresses(self):
        self.assertIs(R.probe_stream('http://example.org/live'), False)
        self.assertIs(R.probe_stream('https://user:pw@example.org/live'), False)
        self.assertIs(R.probe_stream('https://127.0.0.1/live'), False)

    def test_verify_drops_failed_and_keeps_unreachable(self):
        import tempfile
        cat = {'groups': {'ID': [{'id': 'a', 'stream': 'https://a.example.org/x'}, {'id': 'b', 'stream': 'https://b.example.org/x'},
                                 {'id': 'c', 'stream': 'https://c.example.org/x'}]}, 'places': {}}
        cat['places']['ID'] = [{'name': 'Jakarta', 'coords': None, 'tz': None, 'stations': list(cat['groups']['ID'])}]
        res = {'a': False, 'b': None, 'c': True}
        with tempfile.TemporaryDirectory() as d:
            n = R.verify_catalog(cat, R.Path(d) / 'p.json', R.dt.datetime(2026, 12, 1, tzinfo=R.UTC), probe=lambda u: res[u[8]])
            self.assertEqual(n, 1)
            self.assertEqual([s['id'] for s in cat['groups']['ID']], ['b', 'c'])
            self.assertEqual([s['id'] for s in cat['places']['ID'][0]['stations']], ['b', 'c'])
            # a cached failure stays removed on the next run without probing again
            cat2 = {'groups': {'ID': [{'id': 'a', 'stream': 'https://a.example.org/x'}]}, 'places': {}}
            R.verify_catalog(cat2, R.Path(d) / 'p.json', R.dt.datetime(2026, 12, 2, tzinfo=R.UTC), probe=lambda u: 1 / 0)
            self.assertEqual(cat2['groups'], {})


class TestLocalities(unittest.TestCase):
    CITIES = ['1\tPalembang\tPalembang\t\t-2.9167\t104.7458\tP\tPPLA\tID\t\t32\t\t\t\t1500000',
              '2\tBogor\tBogor\t\t-6.5944\t106.7892\tP\tPPLA2\tID\t\t30\t\t\t\t950000',
              '3\tTiny Town\tTiny Town\t\t10.0\t10.0\tP\tPPL\tID\t\t30\t\t\t\t16000']

    def items(self, spec):
        out = []
        for i, (c, region) in enumerate(spec):
            out.append((100 - i, {'id': f's{i}', 'name': f'Radio {i}', 'region': region, 'coords': c, 'tz': None}))
        return out

    def take(self, seq, limit, local=False):
        return [st for _, st in seq[:limit]]

    def test_city_from_coordinates(self):
        g = R.Gazetteer(loader=lambda: self.CITIES)
        near = g.nearest('ID', [-2.95, 104.76])
        self.assertEqual(near[0], 'Palembang')
        self.assertIsNone(g.nearest('MY', [-2.95, 104.76]))          # never a city of another country
        self.assertIsNone(g.nearest('ID', [-4.5, 106.0]))            # nothing within reach: no invented city

    def test_places_levels(self):
        g = R.Gazetteer(loader=lambda: self.CITIES)
        spec = [([-2.95, 104.76], 'Sumatera Selatan'), ([-2.90, 104.70], 'Sumatera Selatan'), ([-6.60, 106.80], 'Jawa Barat'),
                (None, 'Bali'), (None, '')]
        places = R.build_places(self.items(spec), self.take, None, g, 'ID')
        by = {p['name']: p for p in places}
        self.assertEqual(by['Palembang']['level'], 'city')
        self.assertEqual(len(by['Palembang']['stations']), 2)
        self.assertEqual(by['Bogor']['level'], 'city')
        self.assertEqual(by['Bali']['level'], 'region')
        self.assertEqual(by['Palembang']['coords'], [-2.917, 104.746])
        lv = R.place_levels({'places': {'ID': places}})
        self.assertEqual(lv['city']['places'], 2)
        self.assertEqual(lv['region']['places'], 1)

    def test_stand_in_coordinates_are_not_a_location(self):
        g = R.Gazetteer(loader=lambda: self.CITIES)
        spec = [([-2.95, 104.76], 'Sumatera Selatan')] * 3
        places = R.build_places(self.items(spec), self.take, None, g, 'ID')
        self.assertEqual([p['level'] for p in places], ['region'])

    def test_no_gazetteer_falls_back_to_regions(self):
        def boom():
            raise OSError('offline')
        g = R.Gazetteer(loader=boom)
        places = R.build_places(self.items([([-2.95, 104.76], 'Sumatera Selatan')]), self.take, None, g, 'ID')
        self.assertEqual((places[0]['name'], places[0]['level']), ('Sumatera Selatan', 'region'))


class TestNationsAndCache(unittest.TestCase):
    CITIES = ['1\tManchester\tManchester\t\t53.4809\t-2.2374\tP\tPPLA2\tGB\t\tENG\t\t\t\t550000',
              '2\tGlasgow\tGlasgow\t\t55.8652\t-4.2576\tP\tPPLA2\tGB\t\tSCT\t\t\t\t590000']

    def build(self, spec, **extra):
        items = [(100 - i, {'id': f's{i}', 'name': f'N{i}', 'region': r, 'coords': c, 'tz': None, **extra}) for i, (r, c) in enumerate(spec)]
        return R.build_places(items, lambda seq, limit, local=False: [s for _, s in seq[:limit]], None, R.Gazetteer(loader=lambda: self.CITIES), 'GB')

    def test_a_nation_is_not_a_place(self):
        for name in ('England', 'UK', 'United Kingdom', 'Scotland'):
            self.assertEqual(self.build([(name, None)])[0]['level'], 'country')

    def test_city_named_in_text(self):
        places = self.build([('Glasgow City', None), ('Manchester, England', None), ('England', [53.48, -2.24])])
        self.assertEqual({p['name']: len(p['stations']) for p in places}, {'Glasgow': 1, 'Manchester': 2})

    def test_national_stations_serve_no_city(self):
        self.assertEqual(self.build([('Manchester', None)], national=True)[0]['level'], 'country')

    def test_cache_without_places_is_rebuilt(self):
        now = dt.datetime(2026, 12, 21, tzinfo=R.UTC)
        real = R.get_json
        try:
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / 'c.json'
                R.atomic_json(path, {'fetched_epoch': now.timestamp(), 'fetched_at': 'old', 'groups': {'GB': [{}]}})
                calls = []
                def boom(url):
                    calls.append(url)
                    raise OSError('down')
                R.get_json = boom
                R.update_catalog(path, Path(d) / 's.json', now)
                self.assertTrue(calls)
        finally:
            R.get_json = real

    def test_todays_pick_gains_a_place(self):
        cat = {'fetched_at': 'x', 'groups': {'GB': [{'id': 'a'}]},
               'places': {'GB': [{'name': 'Dorset', 'level': 'region', 'stations': [{'id': 'a'}]},
                                 {'name': 'Manchester', 'level': 'city', 'stations': [{'id': 'b'}]}]}}
        state = {'date': 'd', 'seen': ['GB'], 'featured': {'code': 'GB', 'station': {'id': 'a'}}}
        new = R.select_day(cat, state, 'd')
        self.assertEqual((new['featured']['place'], new['featured']['station']['id'], new['seen']), ('Dorset', 'a', ['GB']))
        self.assertIs(R.select_day(cat, new, 'd'), new)


class TestAiAndLanguages(unittest.TestCase):
    def test_ai_stations_are_left_out(self):
        for name in ('Hot Fields AI Radio', 'Seoul AI Radio', '김경진 AI RADIO', 'Longwave - ambient by an AI agent'):
            self.assertTrue(R.AI_NAME.search(name), name)
        for name in ('Radio Ai Confini', 'RAI Radio 1', 'Thai FM', 'Radio Dubai'):
            self.assertFalse(R.AI_NAME.search(name), name)

    def test_languages_are_real_ones(self):
        self.assertEqual(R.clean_languages('', 'estoni'), ('estonian', 'et'))
        self.assertEqual(R.clean_languages('', 'american english'), ('english', 'en'))
        self.assertEqual(R.clean_languages('', 'willemstad'), ('', ''))
        self.assertEqual(R.clean_languages('et', 'estoni'), ('estonian', 'et'))


class TestLocationFirst(unittest.TestCase):
    def line(self, i, name, lat, lon, cc, a1, pop, code='PPL', alt=''):
        return '\t'.join([i, name, name, alt, str(lat), str(lon), 'P', code, cc, '', a1, '', '', '', str(pop)])

    def gaz(self):
        cities = [self.line('1', 'Palembang', -2.9167, 104.7458, 'ID', '32', 1500000),
                  self.line('2', 'Christchurch', -43.53, 172.63, 'NZ', 'E9', 363000, alt='Otautahi'),
                  self.line('3', 'London', 51.5085, -0.1257, 'GB', 'ENG', 8900000, 'PPLC')]
        return R.Gazetteer(loader=lambda: cities, regions=lambda: ['ID.32\tSouth Sumatra\tSouth Sumatra\t90', 'ID.04\tJambi\tJambi\t91'])

    def place(self, code, name, region, coords):
        st = {'id': 'a', 'name': name, 'region': region, 'coords': coords, 'tz': None}
        return R.build_places([(1, st)], lambda seq, limit, local=False: [s for _, s in seq], None, self.gaz(), code)[0]

    def test_city_from_station_name(self):
        p = self.place('ID', 'RRI Pro 3 Palembang', 'South Sumatra', None)
        self.assertEqual((p['name'], p['level'], p['gid'], p['rgid']), ('Palembang', 'city', '1', '90'))

    def test_name_may_not_contradict_region(self):
        self.assertEqual(self.place('ID', 'Radio Palembang', 'Jambi', None)['name'], 'Jambi')

    def test_dual_name(self):
        self.assertEqual(self.place('NZ', 'Plains FM', 'Ōtautahi Christchurch', None)['name'], 'Ōtautahi Christchurch')

    def test_capital_is_never_assumed_from_a_national_pin(self):
        self.assertEqual(self.place('GB', 'Some FM', 'England', [51.508, -0.127])['level'], 'country')
        self.assertEqual(self.place('GB', 'Capital FM London', 'England', [51.508, -0.127])['name'], 'London')


class TestColors(unittest.TestCase):
    def png(self):
        rows = b''.join(b'\x00' + (b'\xff\x00\x00' if y < 2 else b'\x00\x00\xff') * 4 for y in range(4))
        chunk = lambda k, d: R.struct.pack('>I', len(d)) + k + d + R.struct.pack('>I', R.zlib.crc32(k + d))
        return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', R.struct.pack('>IIBBBBB', 4, 4, 8, 2, 0, 0, 0)) + chunk(b'IDAT', R.zlib.compress(rows)) + chunk(b'IEND', b'')

    def test_png_colors(self):
        self.assertEqual(sorted(R.png_colors(self.png()).split()), ['0000ff50', 'ff000050'])

    def test_city_then_region_then_own_colors(self):
        places = {'ES': [{'name': 'A', 'gid': '1', 'rgid': '9'}, {'name': 'B', 'gid': '2', 'rgid': '9'}, {'name': 'C'}, {'name': None}]}
        with tempfile.TemporaryDirectory() as d:
            R.add_colors(places, Path(d) / 'f.json', lookup=lambda ids: {'1': 'u', '9': 'u'}, image=lambda u: self.png(), pause=0)
        a, b, c, country = places['ES']
        self.assertTrue(a['colors'] and b['colors'])
        self.assertEqual(c['colors'], R.stable_colors('ES', 'C'))
        self.assertNotIn('colors', country)


class TestEveryPlaceHasEqualOdds(unittest.TestCase):
    def test_cycle_covers_each_place_once(self):
        spot = lambda n: {'name': n, 'level': 'city', 'stations': [{'id': n}]}
        cat = {'groups': {'AA': [{'id': 'x'}], 'BB': [{'id': 'y'}]}, 'places': {'AA': [spot(f'c{i}') for i in range(9)], 'BB': [spot('only')]}}
        state, picks = {}, []
        for d in range(10):
            state = R.select_day(cat, state, f'day{d}')
            picks.append(state['featured']['code'])
        self.assertEqual((picks.count('AA'), picks.count('BB'), len(state['seen'])), (9, 1, 10))
        self.assertIn(R.select_day(cat, state, 'next')['featured']['place'], {p['name'] for c in cat['places'].values() for p in c})


class TestNoDoubleListing(unittest.TestCase):
    def test_second_spelling_joins_the_city(self):
        line = '1\tTirana\tTirana\tTirane,Tiranë\t41.3275\t19.8189\tP\tPPLC\tAL\t\t50\t\t\t\t370000'
        items = [(2, {'id': 'a', 'name': 'A', 'region': 'Tirana', 'coords': None, 'tz': None}),
                 (1, {'id': 'b', 'name': 'B', 'region': 'Tiranë', 'coords': None, 'tz': None})]
        places = R.build_places(items, lambda q, n, local=False: [s for _, s in q], None, R.Gazetteer(loader=lambda: [line]), 'AL')
        self.assertEqual([(p['name'], len(p['stations'])) for p in places], [('Tirana', 2)])
