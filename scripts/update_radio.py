#!/usr/bin/env python3
"""Radio Somewhere data job. Standard library only (Python 3.9+).

Weekly: download the Radio Browser directory once, keep at most 8 browser-friendly stations per country or territory.
Daily:  pick the featured country (no repeats until every eligible one has appeared), then a station in it.
The featured station of a day never changes once it is chosen, even if the directory is refreshed that day.

  python3 scripts/update_radio.py --state-dir .radio-state --output .radio-state/radio.json --timezone America/New_York

The state directory holds radio-state.json (the cycle), radio-catalog.json (last good directory snapshot) and radio-status.json
(retry cooldown). The workflow keeps that directory on the radio-data branch, so it survives between runs. Exit code 3: nothing to publish.
"""
import datetime as dt
import json
import os
import random
import re
import sys
import urllib.error
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

USER_AGENT = 'miguelpg.org/1.0 (Radio Somewhere; https://miguelpg.org)'
DISCOVERY = 'https://all.api.radio-browser.info/json/servers'
UTC = dt.timezone.utc
RNG = random.SystemRandom()
WEEK = 7 * 86400
FAIL_COOLDOWN = 24 * 3600          # after a failed weekly download, do not try again for a day
MAX_PER_COUNTRY = 8
MAX_PER_HOST = 2                   # at most two stations of one website, so a single network cannot fill a country
CODECS = {'MP3', 'AAC', 'AAC+', 'HE-AAC', 'HEAAC'}
# Radio Browser cannot tell a local broadcaster from a music-only network. These weak signals only change the order inside a
# country; nothing here removes a country or territory.
GENERIC_TAGS = {'lofi', 'lo-fi', 'chillout', 'chill', 'edm', 'trance', 'techno', 'house', 'ambient', 'electronic', 'dance',
                'deep house', 'dubstep', 'drum and bass', 'minimal', 'relax', 'meditation', 'sleep', 'christmas', 'xmas'}
LOCAL_TAGS = {'news', 'talk', 'local', 'community', 'regional', 'public radio', 'public', 'cultural', 'culture', 'folk', 'traditional', 'university'}


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (FileNotFoundError, ValueError):
        return default


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    os.replace(temp, path)


class RateLimited(Exception):
    def __init__(self, wait):
        super().__init__(f'rate limited, retry in {wait}s')
        self.wait = wait


def get_json(url):
    req = Request(url, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'})
    try:
        with urlopen(req, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code in (429, 503):
            try:
                wait = int(error.headers.get('Retry-After', ''))
            except ValueError:
                wait = FAIL_COOLDOWN
            raise RateLimited(min(max(wait, 60), 7 * 86400)) from error
        raise


def https_url(value):
    try:
        p = urlsplit(str(value or '').strip())
        return p.geturl() if p.scheme == 'https' and p.hostname and not p.username and not p.password else None
    except ValueError:
        return None


def coordinates(row):
    try:
        lat, lon = float(row['geo_lat']), float(row['geo_long'])
        if -90 <= lat <= 90 and -180 <= lon <= 180 and (lat, lon) != (0, 0):
            return [round(lat, 4), round(lon, 4)]
    except (TypeError, ValueError, KeyError):
        pass
    return None


def clean(value, limit):
    return re.sub(r'\s+', ' ', str(value or '')).strip()[:limit]


def score(station, tags, code):
    """Higher means more likely to be a genuine local broadcaster. Only used for ordering inside one country."""
    s = 0.0
    host = (urlsplit(station['homepage'] or '').hostname or '').lower()
    if host.endswith('.' + code.lower()):
        s += 2                       # a website under the country's own domain
    if station['coords']:
        s += 1
    if station['region']:
        s += 1
    if station['language']:
        s += 1
    if tags & LOCAL_TAGS:
        s += 1
    if tags & GENERIC_TAGS:
        s -= 2
    return s + RNG.random()          # random tie-break, so the same few stations do not always win


def simplify(rows, max_per_country=MAX_PER_COUNTRY):
    groups, seen_urls = {}, set()
    for row in rows:
        code = str(row.get('countrycode') or '').upper()
        stream = https_url(row.get('url_resolved'))
        uid = str(row.get('stationuuid') or '')
        codec = str(row.get('codec') or '').upper()
        if (not re.fullmatch(r'[A-Z]{2}', code) or not stream or stream in seen_urls or not uid
                or row.get('lastcheckok') != 1 or row.get('hls') or row.get('ssl_error') not in (0, None, '0')
                or codec not in CODECS):
            continue
        name = clean(row.get('name'), 80)
        if not name:
            continue
        seen_urls.add(stream)
        tags = {t.strip().lower() for t in str(row.get('tags') or '').split(',') if t.strip()}
        st = {'id': uid, 'name': name, 'country': clean(row.get('country') or code, 60), 'region': clean(row.get('state'), 60),
              'language': clean(row.get('language'), 60), 'lc': clean(row.get('languagecodes'), 30),
              'stream': stream, 'homepage': https_url(row.get('homepage')), 'coords': coordinates(row)}
        groups.setdefault(code, []).append((score(st, tags, code), st))
    out = {}
    for code, items in groups.items():
        items.sort(key=lambda x: -x[0])
        picked, per_host = [], {}
        for _, st in items:
            host = (urlsplit(st['homepage'] or st['stream']).hostname or '').lower()
            if per_host.get(host, 0) >= MAX_PER_HOST:
                continue
            per_host[host] = per_host.get(host, 0) + 1
            picked.append(st)
            if len(picked) == max_per_country:
                break
        if picked:
            out[code] = picked
    return out


def update_catalog(path, status_path, now):
    """Returns the catalog. Keeps the last good catalog when the weekly download cannot improve on it."""
    old = read_json(path)
    status = read_json(status_path, {})
    t = now.timestamp()
    if old and t - old['fetched_epoch'] < WEEK:
        return old
    if old and t < status.get('retry_after_epoch', 0):
        print('Radio directory refresh is cooling down; keeping the previous catalog.', file=sys.stderr)
        return old
    try:
        servers = get_json(DISCOVERY)
        hosts = sorted({s['name'] for s in servers if re.fullmatch(r'[a-z0-9-]+\.api\.radio-browser\.info', str(s.get('name', '')))})
        RNG.shuffle(hosts)
        last = None
        for host in hosts[:2]:         # one alternate mirror at most
            try:
                rows = get_json(f'https://{host}/json/stations?hidebroken=true&limit=100000')
                groups = simplify(rows)
                if len(groups) < 30:
                    raise ValueError('Unexpectedly small catalog; refusing to replace cache')
                if old and len(groups) < len(old['groups']) * .7:
                    raise ValueError('Large coverage drop; refusing to replace cache')
                catalog = {'fetched_epoch': t, 'fetched_at': now.isoformat(), 'groups': groups}
                atomic_json(path, catalog)
                atomic_json(status_path, {})
                return catalog
            except RateLimited:
                raise
            except Exception as error:
                last = error
                print(f'Radio mirror {host} failed: {error}', file=sys.stderr)
        raise RuntimeError(f'No usable Radio Browser mirror ({last})')
    except Exception as error:
        wait = error.wait if isinstance(error, RateLimited) else FAIL_COOLDOWN
        atomic_json(status_path, {'retry_after_epoch': t + wait, 'last_error': str(error)[:200]})
        if not old:
            raise
        print(f'Keeping previous catalog: {error}', file=sys.stderr)
        return old


def select_day(catalog, state, day):
    groups = catalog['groups']
    codes = sorted(groups)
    if not codes:
        raise ValueError('No eligible radio stations')
    if state.get('date') == day and state.get('featured'):
        return state                   # the day's choice is final, whatever happened to the catalog since
    seen = set(state.get('seen', [])) & set(codes)      # territories that have left the catalog no longer count
    pool = [c for c in codes if c not in seen]
    if not pool:
        seen.clear()
        pool = codes
        previous = state.get('featured', {}).get('code')
        if len(pool) > 1:
            pool = [c for c in pool if c != previous]
    code = RNG.choice(pool)
    seen.add(code)
    return {'date': day, 'seen': sorted(seen), 'featured': {'code': code, 'station': RNG.choice(groups[code])}}


def build_output(catalog, state):
    return {'date': state['date'], 'catalog_updated': catalog['fetched_at'], 'count': len(catalog['groups']),
            'stations': sum(len(v) for v in catalog['groups'].values()),
            'featured': state['featured'], 'groups': catalog['groups']}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--state-dir', type=Path, required=True, help='persistent directory (the radio-data branch checkout)')
    ap.add_argument('--output', type=Path, required=True, help='public radio.json path')
    ap.add_argument('--timezone', default='America/New_York')
    ap.add_argument('--max-bytes', type=int, default=1_500_000)
    args = ap.parse_args(argv)
    now = dt.datetime.now(UTC)
    day = now.astimezone(ZoneInfo(args.timezone)).date().isoformat()
    catalog = update_catalog(args.state_dir / 'radio-catalog.json', args.state_dir / 'radio-status.json', now)
    state_path = args.state_dir / 'radio-state.json'
    state = select_day(catalog, read_json(state_path, {}), day)
    atomic_json(state_path, state)
    out = build_output(catalog, state)
    atomic_json(args.output, out)
    size = args.output.stat().st_size
    print(f'{day}: {state["featured"]["code"]} - {out["count"]} countries and territories, {out["stations"]} stations, {size} bytes')
    if size > args.max_bytes:
        print('radio.json is larger than expected; not publishing', file=sys.stderr)
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
