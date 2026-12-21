"""Offline tests for scripts/update_radio.py. Run: python3 -m unittest tests.test_radio -v  (from the repo root)."""
import sys, os, json, tempfile, unittest, datetime as dt
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import update_radio as R

BASE = dict(countrycode='FO', country='Faroe Islands', url_resolved='https://example.fo/live.mp3', stationuuid='abc', codec='MP3',
            lastcheckok=1, hls=0, ssl_error=0, name='Station', geo_lat=62, geo_long=-7, homepage='https://example.fo/', state='', language='faroese', languagecodes='fo', tags='')


def cat(codes):
    return {'fetched_epoch': 0, 'fetched_at': 'x', 'groups': {c: [{'id': c + str(i)} for i in range(3)] for c in codes}}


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


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.now = dt.datetime(2026, 12, 21, 12, tzinfo=dt.timezone.utc)

    def test_fresh_catalog_is_reused_without_network(self):
        R.atomic_json(self.d / 'c.json', {'fetched_epoch': self.now.timestamp() - 3600, 'fetched_at': 'a', 'groups': {'FO': [{}]}})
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
