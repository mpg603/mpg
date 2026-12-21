#!/usr/bin/env python3
"""Radio Somewhere data job. Standard library only (Python 3.9+).

Weekly: download the Radio Browser directory once, keep at most 8 browser-friendly stations per country or territory.
Daily:  pick the featured place from all places of all countries (no repeats until every one has appeared), then a station in it.
The featured station of a day never changes once it is chosen, even if the directory is refreshed that day.

  python3 scripts/update_radio.py --state-dir .radio-state --output .radio-state/radio.json --timezone America/New_York

The state directory holds radio-state.json (the cycle), radio-catalog.json (last good directory snapshot) and radio-status.json
(retry cooldown). The workflow keeps that directory on the radio-data branch, so it survives between runs. Exit code 3: nothing to publish.
"""
import colorsys
import datetime as dt
import hashlib
import ipaddress
import json
import math
import os
import random
import re
import socket
import struct
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import zipfile
import zlib
import io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

USER_AGENT = 'miguelpg.org/1.0 (Radio Somewhere; https://miguelpg.org)'
DISCOVERY = 'https://all.api.radio-browser.info/json/servers'
UTC = dt.timezone.utc
RNG = random.SystemRandom()
WEEK = 7 * 86400
CATALOG_VERSION = 5                # raise this whenever the way the catalog is built changes, so a cached one is rebuilt at once
FAIL_COOLDOWN = 24 * 3600          # after a failed weekly download, do not try again for a day
MAX_PER_COUNTRY = 8
MAX_PER_PLACE = 8                  # stations offered for one city or region
MAX_PLACES = 50                    # places kept per country (cities first, then regions); every place gets the same odds of being picked
RECENT_DAYS = 3                    # Radio Browser must have seen the stream working within this many days
MIN_BITRATE = 32                   # kbit/s: lower or unknown bitrates are very often silence, test tones or static
POPULAR_CLICKS, POPULAR_VOTES = 25, 3   # a station people actually open; others are only used when a country has no such station
# A stream address that carries a token, a timestamp or a cache-buster usually stops working within hours or days.
EXPIRING_PARAMS = {'zt', 'token', 'tkn', 'exp', 'expires', 'expiry', 'sig', 'signature', 'auth', 'hash', 'nocache', 'x', 't', 'ts', 'time', 'timestamp'}
NOT_AUDIO_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.html', '.htm', '.json', '.pls', '.m3u', '.m3u8', '.asx', '.xml', '.txt')
SHORTENERS = {'tinyurl.com', 'bit.ly', 't.co', 'goo.gl', 'is.gd', 'ow.ly', 'cutt.ly'}
JUNK_NAME = re.compile(r'\b(test|testing|static|silence|silent|no signal|offline|off air|demo|noise|placeholder|jingle|sample)\b', re.I)
MAX_PER_BRAND = 2                  # and at most two stations sharing a name prefix (RRI Jakarta, RRI Pro 2 ...), whatever their websites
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


# Stations that present themselves as AI-made are not offered. "AI" must be in capitals, because "ai" is an ordinary word in several languages.
AI_NAME = re.compile(r'(?<![^\W\d_])(?:AI|A\.I\.)(?![^\W\d_])[ -]*(?i:radio|fm|music|hits|dj)\b|(?i:\bradio|\bfm)[ -]+(?:AI|A\.I\.)(?![^\W\d_])'
                     r'|(?i:artificial intelligence|\bAI[- ]generated|\bby an AI\b)')
AI_TAGS = {'ai', 'a.i.', 'ai music', 'ai radio', 'ai dj', 'ai generated', 'ai-generated', 'artificial intelligence'}

# The directory's language field is free text. Only languages listed here are passed on to the page, under their proper names.
LANGUAGES = dict(x.split(':') for x in (
    'sq:albanian am:amharic ar:arabic hy:armenian az:azerbaijani eu:basque be:belarusian bn:bengali bs:bosnian bg:bulgarian my:burmese '
    'ca:catalan zh:chinese hr:croatian cs:czech da:danish prs:dari nl:dutch en:english et:estonian fil:filipino fi:finnish fr:french '
    'gl:galician ka:georgian de:german el:greek gu:gujarati ht:haitian_creole ha:hausa haw:hawaiian he:hebrew hi:hindi hu:hungarian '
    'is:icelandic ig:igbo id:indonesian ga:irish it:italian ja:japanese jv:javanese kn:kannada kk:kazakh km:khmer rw:kinyarwanda '
    'ko:korean ku:kurdish ky:kyrgyz lo:lao lv:latvian lt:lithuanian lb:luxembourgish mk:macedonian mg:malagasy ms:malay ml:malayalam '
    'mt:maltese mi:maori mr:marathi mn:mongolian ne:nepali no:norwegian ps:pashto fa:persian pl:polish pt:portuguese pa:punjabi '
    'ro:romanian ru:russian sm:samoan sr:serbian si:sinhala sk:slovak sl:slovenian so:somali es:spanish su:sundanese sw:swahili '
    'sv:swedish tl:tagalog ty:tahitian tg:tajik ta:tamil te:telugu th:thai bo:tibetan ti:tigrinya to:tongan tr:turkish tk:turkmen '
    'uk:ukrainian ur:urdu uz:uzbek vi:vietnamese cy:welsh wo:wolof xh:xhosa yo:yoruba zu:zulu af:afrikaans pap:papiamento '
    'tpi:tok_pisin lg:luganda ceb:cebuano dv:dhivehi dz:dzongkha fo:faroese fj:fijian fy:frisian gn:guarani qu:quechua rm:romansh').split())
LANGUAGE_CODES = {name.replace('_', ' '): code for code, name in LANGUAGES.items()}
LANGUAGE_CODES.update({'castellano': 'es', 'espanol': 'es', 'francais': 'fr', 'francaise': 'fr', 'deutsch': 'de', 'italiano': 'it',
                       'portugues': 'pt', 'eesti': 'et', 'hrvatski': 'hr', 'nederlands': 'nl', 'hollands': 'nl', 'romana': 'ro',
                       'mandarin': 'zh', 'cantonese': 'yue', 'farsi': 'fa', 'sinhalese': 'si', 'montenegrin': 'cnr', 'papiamentu': 'pap'})


def clean_languages(codes, text):
    """(English names, codes) of at most two real languages. The directory's codes win; otherwise its text is matched to the list,
    allowing a regional description ("american english") or a cut-off name ("estoni"). Anything else is left out."""
    found = [c for c in (x.strip().lower() for x in str(codes or '').split(',')) if re.fullmatch(r'[a-z]{2,3}', c)]
    if not found:
        for part in re.split(r'[,;/]', str(text or '')):
            part = fold(part).strip(' .#-')
            code = LANGUAGE_CODES.get(part) or next((LANGUAGE_CODES[w] for w in re.split(r'[\s().-]+', part) if w in LANGUAGE_CODES), None)
            if not code and len(part) >= 5:
                close = {c for n, c in LANGUAGE_CODES.items() if n.startswith(part)}
                code = close.pop() if len(close) == 1 else None
            if code:
                found.append(code)
    found = list(dict.fromkeys(found))[:2]
    return ','.join(LANGUAGES.get(c, '').replace('_', ' ') for c in found if c in LANGUAGES), ','.join(found)


def load_blocklist(path):
    """Public list of problem stations and domains: {"domains": [...], "station_ids": [...]}. Missing file means an empty list."""
    d = read_json(path, {}) or {}
    return {'domains': [str(x).lower().lstrip('.') for x in d.get('domains', [])], 'ids': {str(x) for x in d.get('station_ids', [])}}


def load_word_filter(root=None):
    """The private blocked-word list shared with the news job: secrets SOMEWHERE_BLOCKED_WORDS and SOMEWHERE_BLOCKED_WORDS_2 (JSON),
    or somewhere/blocked-words.json when testing locally. Returns a function text -> True when it contains a blocked word, or None."""
    lists = []
    try:
        raw = os.environ.get('SOMEWHERE_BLOCKED_WORDS', '').strip()
        if raw:
            lists.append(json.loads(raw))
        else:
            base = root or Path(__file__).resolve().parent.parent
            lists.append(json.loads((Path(base) / 'somewhere' / 'blocked-words.json').read_text(encoding='utf-8')))
    except (OSError, ValueError):
        return None
    raw2 = os.environ.get('SOMEWHERE_BLOCKED_WORDS_2', '').strip()
    if raw2:
        try:
            lists.append(json.loads(raw2))
        except ValueError:
            print('SOMEWHERE_BLOCKED_WORDS_2 is not valid JSON and was ignored', file=sys.stderr)
    lists = [d for d in lists if isinstance(d, dict)]
    words = [w for d in lists for w in d.get('words', [])]
    subs = [unicodedata.normalize('NFC', x.lower()) for d in lists for x in d.get('substrings', [])]
    if not words and not subs:
        return None
    parts = [r'\s+'.join(re.escape(x).replace(r'\*', r'\w*') for x in unicodedata.normalize('NFC', w.lower()).split()) for w in words]
    rx = re.compile(r'(?<!\w)(?:' + '|'.join(parts) + r')(?!\w)', re.I) if parts else None

    def blocked(*texts):
        for t in texts:
            t = unicodedata.normalize('NFC', t or '').lower()
            if t and ((rx and rx.search(t)) or any(x in t for x in subs)):
                return True
        return False
    return blocked


def host_is_blocked(host, blocklist):
    return any(host == d or host.endswith('.' + d) for d in blocklist['domains'])


PRIVATE_SUFFIXES = ('.local', '.localhost', '.internal', '.lan', '.home', '.corp', '.intranet', '.test', '.invalid', '.example')
_dns = {}


def public_host(host, resolve=False):
    """True only for an ordinary public DNS name. Literal IP addresses, single-label and private-looking names are refused; with resolve=True
    every address the name points to must also be a public one (checked once at build time, not in the visitor's browser)."""
    host = (host or '').lower().rstrip('.')
    if not host or '.' not in host or host == 'localhost' or host.endswith(PRIVATE_SUFFIXES):
        return False
    try:
        ipaddress.ip_address(host.strip('[]'))
        return False
    except ValueError:
        pass
    if not re.fullmatch(r'[a-z0-9._-]+', host) or any(not label or len(label) > 63 for label in host.split('.')):
        return False
    if not resolve:
        return True
    if host not in _dns:
        try:
            infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
            _dns[host] = bool(infos) and all(ipaddress.ip_address(i[4][0]).is_global for i in infos)
        except (OSError, ValueError):
            _dns[host] = False
    return _dns[host]


def haversine(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def iso6709(s):
    m = re.fullmatch(r'([+-])(\d{2})(\d{2})(\d{2})?([+-])(\d{3})(\d{2})(\d{2})?', s)
    if not m:
        return None
    lat = int(m[2]) + int(m[3]) / 60 + int(m[4] or 0) / 3600
    lon = int(m[6]) + int(m[7]) / 60 + int(m[8] or 0) / 3600
    return ((-lat if m[1] == '-' else lat), (-lon if m[5] == '-' else lon))


class Zones:
    """IANA time zone of a station, only where it is not a guess: a country with one zone, or a station whose own coordinates lie nearest
    to one of that country's zones. A country with several zones and a station without coordinates gets no time at all."""

    def __init__(self, root='/usr/share/zoneinfo'):
        self.by_iso = {}
        try:
            for line in Path(root, 'zone.tab').read_text(encoding='utf-8').splitlines():
                if line.startswith('#') or not line.strip():
                    continue
                p = line.split('\t')
                if len(p) >= 3 and iso6709(p[1]):
                    self.by_iso.setdefault(p[0], []).append((p[2], iso6709(p[1])))
        except OSError:
            pass

    def zone(self, code, coords):
        zs = self.by_iso.get(code)
        if not zs:
            return None
        if len(zs) == 1:
            return zs[0][0]
        if not coords:
            return None
        return min(zs, key=lambda z: haversine(coords, z[1]))[0]


GEONAMES_URL = 'https://download.geonames.org/export/dump/cities15000.zip'
CITY_RADIUS_KM = 25
ADMIN1_URL = 'https://download.geonames.org/export/dump/admin1CodesASCII.txt'
NAMED_CITY_KM = 50               # a city named in the text must be this close to the station's coordinates, when it has any
PLACEHOLDER_REPEATS = 3          # the same exact coordinates on this many stations of one country is a stand-in point, not a location


class Gazetteer:
    """Cities of 15,000 people or more (GeoNames, CC BY 4.0), downloaded by this job only when the directory is rebuilt.
    A station is given a city only when its own coordinates lie within CITY_RADIUS_KM of a city in the same country; the name is the
    city's, never guessed from the station's name. If the download fails every station simply stays at region level."""

    def __init__(self, loader=None, regions=None):
        self.loader, self.grid, self.ready = loader or self._download, None, False
        self.region_loader = regions or (self._download_regions if loader is None else list)
        self.regions, self.codes, self.alternates = {}, {}, {}
        self.names, self.failed = {}, False

    @staticmethod
    def _download():
        with urlopen(Request(GEONAMES_URL, headers={'User-Agent': 'RadioSomewhere/1.0 (miguelpg.org)'}), timeout=60) as r:
            data = r.read()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return z.read('cities15000.txt').decode('utf-8').splitlines()

    @staticmethod
    def _download_regions():
        with urlopen(Request(ADMIN1_URL, headers={'User-Agent': USER_AGENT}), timeout=60) as r:
            return r.read().decode('utf-8').splitlines()

    def _load(self):
        self.ready = True
        self.grid = {}
        try:
            lines = self.loader()
            region_lines = self.region_loader()
        except Exception as error:
            print(f'Gazetteer unavailable ({error}); places stay at region level.', file=sys.stderr)
            self.grid, self.failed = None, True
            return
        for line in region_lines:
            f = line.split('\t')
            if len(f) >= 4 and '.' in f[0]:
                cc, a1 = f[0].split('.', 1)
                self.codes[(cc, a1)] = f[3]
                for name in {fold(f[1]), fold(f[2])} - {''}:
                    self.regions[(cc, name)] = (f[3], a1)
        for line in lines:
            f = line.split('\t')
            if len(f) < 15 or f[7] == 'PPLX':          # a PPLX is a neighbourhood of a bigger city
                continue
            try:
                lat, lon, pop = float(f[4]), float(f[5]), int(f[14] or 0)
            except ValueError:
                continue
            record = (f[1], lat, lon, pop, f[0], f[10], f[7] == 'PPLC')
            self.alternates[f[0]] = {fold(x) for x in f[3].split(',') if x}
            self.grid.setdefault((country_key(f[8]), int(math.floor(lat)), int(math.floor(lon))), []).append(record)
            for name in {fold(f[1]), fold(f[2])} - {''}:
                self.names.setdefault((country_key(f[8]), name), []).append(record)

    def named(self, code, text, coords=None):
        """(name, lat, lon, population, id, region code, is capital) of the city of this country that the directory's own text names, or None.
        Among several of the same name the station's coordinates decide; without them one must clearly dwarf the rest."""
        if not self.ready:
            self._load()
        found = self.names.get((country_key(code), fold(text)))
        if not found:
            return None
        if coords:
            best = min(found, key=lambda c: haversine(coords, c[1:3]))
            return best if haversine(coords, best[1:3]) <= NAMED_CITY_KM else None
        ranked = sorted(found, key=lambda c: -c[3])
        return ranked[0] if len(ranked) == 1 or ranked[0][3] >= 5 * max(ranked[1][3], 1) else None

    def nearest(self, code, coords, radius=CITY_RADIUS_KM):
        """(name, lat, lon, distance_km, id, region code, is capital) of the best city within the radius, or None. Larger cities win over nearer small ones."""
        if not coords:
            return None
        if not self.ready:
            self._load()
        if not self.grid:
            return None
        la, lo = int(math.floor(coords[0])), int(math.floor(coords[1]))
        best = None
        for dla in (-1, 0, 1):
            for dlo in (-1, 0, 1):
                for name, clat, clon, pop, *extra in self.grid.get((country_key(code), la + dla, lo + dlo), ()):
                    d = haversine(coords, (clat, clon))
                    if d <= radius:
                        sc = (pop + 1000) / (d + 5) ** 2
                        if best is None or sc > best[0]:
                            best = (sc, name, clat, clon, d, *extra)
        return best[1:] if best else None

    def region(self, code, text):
        """(id, region code) when the text is the name of one of the country's first-level regions, else None."""
        if not self.ready:
            self._load()
        return self.regions.get((country_key(code), fold(text)))


def country_key(code):
    return str(code or '').upper()


def score(station, tags, code, clicks=0):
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
    s += min(1.3, math.log10(1 + max(0, clicks)) / 3)    # a little weight for what people actually tune in to
    return s + RNG.random()          # random tie-break, so the same few stations do not always win


GENERIC_WORDS = {'radio', 'radyo', 'rádio', 'rádió', 'the', 'fm', 'am', 'web', 'online', 'live', 'music', 'musica', 'música', 'station',
                 'national', 'nacional', 'community', 'city', 'new', 'top', 'hit', 'hits', 'super', 'real', 'free', 'best', 'love', 'one', 'all'}


def brand_of(name):
    """The first word of a station name, lower-cased (letters and digits only); '' when it is too short to mean a network."""
    m = re.match(r'\s*([^\W_]{2,})', name or '')
    word = m.group(1).lower() if m else ''
    return '' if word in GENERIC_WORDS or len(word) < 3 else word


def reliable_stream(stream, row):
    """Cheap checks for streams that are likely to be silent, static, expired or not audio at all."""
    parts = urlsplit(stream)
    host = (parts.hostname or '').lower()
    if host in SHORTENERS or parts.path.lower().endswith(NOT_AUDIO_EXT):
        return False
    for pair in parts.query.split('&'):
        if pair.split('=')[0].lower() in EXPIRING_PARAMS:
            return False
    try:
        bitrate = int(row.get('bitrate') or 0)
    except (TypeError, ValueError):
        bitrate = 0
    return bitrate >= MIN_BITRATE


def popular(row):
    try:
        return int(row.get('clickcount') or 0) >= POPULAR_CLICKS or int(row.get('votes') or 0) >= POPULAR_VOTES
    except (TypeError, ValueError):
        return False


def recent_ok(row, now):
    value = row.get('lastcheckoktime_iso8601') or ''
    if not value:
        return True                        # a field older mirrors may lack; lastcheckok already has to be 1
    try:
        when = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return False
    return (now - when).days <= RECENT_DAYS


def fold(text):
    """Lower case without accents, for comparing names."""
    return ''.join(c for c in unicodedata.normalize('NFKD', str(text or '')) if not unicodedata.combining(c)).casefold().strip()


# Text that names a nation or no place at all. A station with one of these as its "state" has no documented locality.
NOT_A_PLACE = {'uk', 'united kingdom', 'great britain', 'britain', 'england', 'scotland', 'wales', 'northern ireland', 'usa', 'us',
               'united states', 'united states of america', 'america', 'national', 'nationwide', 'nacional', 'online', 'internet',
               'web', 'worldwide', 'world', 'europe', 'africa', 'asia', 'all', 'none', 'n/a', 'unknown'}


def country_names(root='/usr/share/zoneinfo'):
    names = {}
    try:
        for line in Path(root, 'iso3166.tab').read_text(encoding='utf-8').splitlines():
            p = line.split('\t')
            if len(p) == 2 and not line.startswith('#'):
                names[p[0]] = fold(re.sub(r'\s*\(.*?\)', '', p[1]))
    except OSError:
        pass
    return names


COUNTRY_NAMES = country_names()


def place_name(region, code=None, country=None):
    """A station's documented region or city as the directory gives it, tidied; '' when there is none or it only names the nation."""
    name = re.sub(r'\s*\([^)]*\)\s*$', '', region or '').strip(' ,;-.')
    name = re.sub(r'^city of\s+|,\s*city of$', '', name, flags=re.I).strip()
    low = fold(name)
    if not low or low in NOT_A_PLACE or low in {fold(code), fold(country), COUNTRY_NAMES.get(code)}:
        return ''
    return name


def named_city(gaz, code, text, coords):
    """The city the region text stands for: the whole text, the text without a trailing "City", or its first comma part."""
    for candidate in (text, re.sub(r'\s+city$', '', text, flags=re.I), text.split(',')[0]):
        found = gaz.named(code, candidate, coords)
        if found:
            return found
    return None


# Words that are also town names somewhere but, in a station's name, almost always mean something else.
NOT_A_CITY_IN_A_NAME = {'best', 'star', 'nova', 'mega', 'hope', 'union', 'unity', 'liberty', 'victoria', 'maria', 'santa', 'central',
                        'paradise', 'sunshine', 'energy', 'galaxy', 'gold', 'power', 'vision', 'victory', 'metro', 'capital', 'classic',
                        'mission', 'harmony', 'freedom', 'friends', 'horizon', 'independence', 'university', 'progress', 'reading',
                        'mobile', 'nice', 'bath', 'most', 'man', 'male', 'kiss', 'mix', 'sol', 'mar', 'san', 'sun'}
NAME_ONLY_MIN_POPULATION = 50_000      # with no coordinates to confirm it, a name in a station's title must be a sizeable city


def city_in_name(gaz, code, title, coords):
    """A city of this country written out in the station's title and confirmed by GeoNames: by the station's coordinates when it has
    any, otherwise by being large and unambiguous. None when in doubt."""
    words = re.findall(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", title or '')
    for size in (3, 2, 1):
        for i in range(len(words) - size, -1, -1):
            text = ' '.join(words[i:i + size])
            low = fold(text)
            if len(low) < 4 or low in NOT_A_CITY_IN_A_NAME or low in GENERIC_WORDS or low in NOT_A_PLACE or low == COUNTRY_NAMES.get(code):
                continue
            found = gaz.named(code, text, coords)
            if found and (coords or found[3] >= NAME_ONLY_MIN_POPULATION):
                return found
    return None


def dual_name_city(gaz, code, text, coords):
    """A city whose directory text writes it under two of its own names, such as "Ōtautahi Christchurch"."""
    words = text.split()
    for i in range(len(words)):
        for j in range(len(words), i, -1):
            found = gaz.named(code, ' '.join(words[i:j]), coords) if j - i < len(words) else None
            rest = ' '.join(words[:i] + words[j:])
            if found and fold(rest) in gaz.alternates.get(found[4], ()):
                return (text,) + found[1:]
    return None


def locate(gaz, code, st, name, coords):
    """(city record or None, region (id, code) or None). Evidence in order: the region field naming a city, a city written in the
    station's title, the city at its coordinates."""
    region = gaz.region(code, name) if name else None
    city = (named_city(gaz, code, name, coords) or dual_name_city(gaz, code, name, coords)) if name else None
    if not city:
        titled = city_in_name(gaz, code, st.get('name'), coords)
        if titled and (coords or not region or titled[5] == region[1]):      # a title must not contradict the documented region
            city = titled
    if not city and coords:
        near = gaz.nearest(code, coords)
        # "England" or "Spain" as the region with a pin on the capital is how a nation gets geocoded, not where a station is.
        if near and not (near[6] and st.get('region') and not name):
            city = (near[0], near[1], near[2], 0) + near[4:]
    return city, region


def build_places(items, take, zones=None, gaz=None, code=None):
    """Groups a country's stations into places. In order of preference: the city the directory names, the city within reach of the
    station's own coordinates, the region the directory documents. A place holds only stations documented for it (up to MAX_PER_PLACE);
    nothing is padded with stations from elsewhere and no location is invented. Stations tagged as national serve no single place.
    A single nationwide place is made only when the country has no documented place at all. Level: 'city', 'region' or 'country'."""
    stand_in = {}
    for _, st in items:
        if st.get('coords'):
            stand_in[tuple(st['coords'])] = stand_in.get(tuple(st['coords']), 0) + 1
    buckets, ids = {}, {}
    for sc, st in items:
        if st.get('national'):
            continue
        c = st.get('coords')
        if c and stand_in[tuple(c)] >= PLACEHOLDER_REPEATS:
            c = None                                     # a stand-in point says nothing about where the station is
        name = place_name(st.get('region'), code, st.get('country'))
        city, region = locate(gaz, code, st, name, c) if gaz is not None else (None, None)
        if city:
            key, name, level = ('c', city[0].casefold(), round(city[1], 1), round(city[2], 1)), city[0], 'city'
        else:
            key, level = ('r', fold(name)), 'region'
        if name:
            bucket = buckets.setdefault(key, (name, level, [], city, []))
            if city:
                ids[key] = (city[4], gaz.codes.get((country_key(code), city[5])))
            elif region:
                ids[key] = (None, region[0])
            bucket[2].append((sc, st))
            if c:
                bucket[4].append(c)
    # One place must not be listed twice under two spellings (Tirana, Tiranë): that would double its odds.
    cities = [(k, b) for k, b in buckets.items() if b[1] == 'city']
    for key, bucket in [(k, b) for k, b in buckets.items() if b[1] == 'region']:
        for ck, city_bucket in cities:
            city, low = city_bucket[3], fold(bucket[0])
            if low != fold(city_bucket[0]) and low not in gaz.alternates.get(city[4], ()):
                continue
            if all(haversine(c, city[1:3]) <= NAMED_CITY_KM for c in bucket[4]):
                city_bucket[2].extend(bucket[2])
                city_bucket[2].sort(key=lambda x: -x[0])
                del buckets[key]
            elif low == fold(city_bucket[0]):
                del buckets[key]              # same label, somewhere else in the region: keep only the city
            break
    result = []
    for key, (name, level, seq, city, points) in sorted(buckets.items(), key=lambda b: (b[1][1] != 'city', -b[1][2][0][0])):
        stations = take(seq, MAX_PER_PLACE, local=True)
        if not stations:
            continue
        zones_seen = [s['tz'] for s in stations if s.get('tz')]
        tz = max(set(zones_seen), key=zones_seen.count) if zones_seen else None
        if city:
            coords = [round(city[1], 3), round(city[2], 3)]      # the city's own point, so the map link lands on it
        else:
            coords = [round(sorted(p[i] for p in points)[len(points) // 2], 3) for i in (0, 1)] if points else None
        result.append({'name': name[:60], 'coords': coords, 'tz': tz, 'level': level, 'stations': stations,
                       'gid': ids.get(key, (None, None))[0], 'rgid': ids.get(key, (None, None))[1]})
        if len(result) == MAX_PLACES:
            break
    if not result:
        stations = take(items, MAX_PER_PLACE)
        if stations:
            result.append({'name': None, 'coords': None, 'tz': None, 'level': 'country', 'stations': stations})
    return result


def png_colors(data):
    """Main colours of an 8-bit or palette PNG as "rrggbbSS rrggbbSS" (SS = share in percent), or '' if it cannot be read."""
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        return ''
    pos, chunks = 8, {}
    while pos + 8 <= len(data):
        length, kind = struct.unpack('>I4s', data[pos:pos + 8])
        chunks[kind] = chunks.get(kind, b'') + data[pos + 8:pos + 8 + length]
        pos += 12 + length
    w, h, depth, ctype, _, _, interlace = struct.unpack('>IIBBBBB', chunks[b'IHDR'])
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if not channels or interlace or w * h > 1_000_000 or (depth != 8 and ctype not in (0, 3)) or depth > 8:
        return ''
    stride, bpp = (w * channels * depth + 7) // 8, max(1, channels * depth // 8)
    raw, prev, counts = zlib.decompress(chunks[b'IDAT']), bytearray(stride), {}
    plte, trns = chunks.get(b'PLTE', b''), chunks.get(b'tRNS', b'')
    for y in range(h):
        kind, row = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a, b, c = row[i - bpp] if i >= bpp else 0, prev[i], prev[i - bpp] if i >= bpp else 0
            if kind == 1:
                row[i] = (row[i] + a) & 255
            elif kind == 2:
                row[i] = (row[i] + b) & 255
            elif kind == 3:
                row[i] = (row[i] + (a + b) // 2) & 255
            elif kind == 4:
                p = a + b - c
                row[i] = (row[i] + min((a, b, c), key=lambda v: abs(p - v))) & 255
        prev = row
        for x in range(w):
            if depth < 8:
                v = (row[x * depth // 8] >> (8 - depth - x * depth % 8)) & ((1 << depth) - 1)
            else:
                v = row[x * channels]
            if ctype == 3:
                if v < len(trns) and trns[v] < 128:
                    continue
                rgb = tuple(plte[v * 3:v * 3 + 3])
            elif ctype in (0, 4):
                if ctype == 4 and row[x * 2 + 1] < 128:
                    continue
                g = v * 255 // ((1 << depth) - 1)
                rgb = (g, g, g)
            else:
                if ctype == 6 and row[x * 4 + 3] < 128:
                    continue
                rgb = tuple(row[x * channels:x * channels + 3])
            counts[rgb] = counts.get(rgb, 0) + 1
    merged = []
    for rgb, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        for m in merged:
            if sum(abs(p - q) for p, q in zip(m[0], rgb)) < 60:
                m[1] += n
                break
        else:
            if len(merged) < 64:
                merged.append([rgb, n])
    total = sum(n for _, n in merged) or 1
    top = [(rgb, round(100 * n / total)) for rgb, n in sorted(merged, key=lambda m: -m[1])[:4]]
    return ' '.join('%02x%02x%02x%02d' % (*rgb, min(share, 99)) for rgb, share in top if share >= 4)


def flag_files(ids):
    """{GeoNames id: flag file address} from Wikidata (GeoNames ID P1566, flag image P41), matched by identifier, never by name."""
    query = 'SELECT ?g ?flag WHERE { VALUES ?g { %s } ?item wdt:P1566 ?g; wdt:P41 ?flag. }' % ' '.join(f'"{i}"' for i in ids)
    rows = get_json('https://query.wikidata.org/sparql?' + urlencode({'format': 'json', 'query': query}))['results']['bindings']
    return {r['g']['value']: r['flag']['value'].replace('http://', 'https://') for r in rows}


def flag_image(url):
    with urlopen(Request(url + '?width=60', headers={'User-Agent': USER_AGENT}), timeout=30) as r:
        return r.read(2_000_000)


def stable_colors(code, name):
    """Two colours that belong to a place with no verified flag: always the same for that place, and not the national ones."""
    n = int.from_bytes(hashlib.sha256(f'{code}|{fold(name)}'.encode()).digest()[:4], 'big')
    pair = [(n % 360, 60), ((n % 360 + 120 + (n >> 9) % 120) % 360, 30)]
    return ' '.join('%02x%02x%02x%02d' % (*(round(v * 255) for v in colorsys.hls_to_rgb(h / 360, .45, .5)), share) for h, share in pair)


def add_colors(places, cache_path, lookup=flag_files, image=flag_image, limit=2000, pause=.2):
    """Gives every named place its colours: the city's own flag, else its region's flag, else stable colours of its own.
    Country-level places get none, so the page uses the national flag only there. Results are cached on the data branch."""
    cache = read_json(cache_path, {}) or {}
    named = [(code, p) for code, pls in places.items() for p in pls if p.get('name')]
    want = list(dict.fromkeys(i for _, p in named for i in (p.get('gid'), p.get('rgid')) if i and i not in cache))[:limit]
    failures = 0
    for start in range(0, len(want), 150):
        batch = want[start:start + 150]
        try:
            found = lookup(batch)
        except Exception as error:
            print(f'Flag lookup unavailable ({error}); will retry on the next run.', file=sys.stderr)
            break
        for i in batch:
            if i not in found:
                cache[i] = ''
                continue
            if failures >= 5:
                continue
            try:
                cache[i] = png_colors(image(found[i]))
                failures = 0
            except Exception as error:
                failures += 1
                print(f'Flag image failed ({error})', file=sys.stderr)
            time.sleep(pause)
    atomic_json(cache_path, cache)
    for code, p in named:
        p['colors'] = cache.get(p.get('gid') or '') or cache.get(p.get('rgid') or '') or stable_colors(code, p['name'])
    return sum(1 for _, p in named if cache.get(p.get('gid') or '') or cache.get(p.get('rgid') or ''))


def place_levels(catalog):
    """Share of places, and of the stations in them, found at each level."""
    tally = {'city': [0, 0], 'region': [0, 0], 'country': [0, 0]}
    for places in (catalog.get('places') or {}).values():
        for p in places:
            lv = p.get('level') or ('country' if not p.get('name') else 'region')
            tally[lv][0] += 1
            tally[lv][1] += len(p['stations'])
    np_, ns = sum(v[0] for v in tally.values()) or 1, sum(v[1] for v in tally.values()) or 1
    return {k: {'places': v[0], 'places_pct': round(100 * v[0] / np_, 1), 'stations': v[1], 'stations_pct': round(100 * v[1] / ns, 1)} for k, v in tally.items()}


STREAM_PATH = re.compile(r'(/stream(/|$|\?)|/listen(/|$)|/live(/|$)|\.(mp3|aac|aacp|ogg|opus|m3u8?|pls|xspf)(\?|$)|[;?&]type=)', re.I)


def stream_like(url, stream=None):
    """True when an address looks like (or is) an audio stream rather than a station's web page."""
    p = urlsplit(url or '')
    host = (p.hostname or '').lower()
    return bool(url) and (url == stream or bool(STREAM_PATH.search(p.path + ('?' + p.query if p.query else '')))
                          or host.split('.')[0] in ('listen', 'stream', 'streams', 'play', 'radio-stream'))


PROBE_TTL = 3 * 86400
PROBE_MAX = 12000


class _Hops(urllib.request.HTTPRedirectHandler):
    """Follows at most four redirects, and only to public https addresses."""
    max_redirections = 4

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not https_url(newurl) or not public_host(urlsplit(newurl).hostname, True):
            raise urllib.error.URLError('redirect to an unsafe address')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def probe_stream(url, timeout=8):
    """False when a stream must not be offered: it asks for a login, answers with an error or a web page, or leaves https.
    None when it simply could not be reached from here (not proof of a fault). No credentials are ever sent."""
    try:
        if not https_url(url) or not public_host(urlsplit(url).hostname, True):
            return False
        opener = urllib.request.build_opener(_Hops())
        req = Request(url, headers={'User-Agent': 'RadioSomewhere/1.0 (miguelpg.org)', 'Icy-MetaData': '0', 'Range': 'bytes=0-0'})
        with opener.open(req, timeout=timeout) as r:
            final = r.geturl()
            kind = (r.headers.get('Content-Type') or '').lower()
            ok = r.status in (200, 206) and bool(https_url(final)) and not r.headers.get('WWW-Authenticate') and 'text/html' not in kind
            return ok
    except urllib.error.HTTPError as error:
        return False if error.code in (401, 403, 404, 407, 410, 451) or error.code >= 500 and error.code != 503 else None
    except Exception:
        return None


def verify_catalog(catalog, cache_path, now, probe=probe_stream, workers=32):
    """Drops stations whose streams fail the probe. Results are cached so each run only checks new or stale ones."""
    cache = read_json(cache_path, {}) or {}
    t = now.timestamp()
    stations = {}
    for lst in list(catalog['groups'].values()) + [x for pl in (catalog.get('places') or {}).values() for p in pl for x in [p['stations']]]:
        for st in lst:
            stations[st['id']] = st
    todo = [st for uid, st in stations.items() if t - (cache.get(uid) or {}).get('t', 0) > PROBE_TTL][:PROBE_MAX]
    if todo:
        with ThreadPoolExecutor(workers) as ex:
            for st, res in zip(todo, ex.map(lambda x: probe(x['stream']), todo)):
                if res is not None:
                    cache[st['id']] = {'ok': bool(res), 't': t}
    bad = {uid for uid, v in cache.items() if v.get('ok') is False}
    cache = {k: v for k, v in cache.items() if k in stations}
    atomic_json(cache_path, cache)
    if bad & set(stations):
        keep = lambda lst: [st for st in lst if st['id'] not in bad]
        catalog['groups'] = {c: keep(v) for c, v in catalog['groups'].items() if keep(v)}
        for c in list(catalog.get('places') or {}):
            pls = [dict(p, stations=keep(p['stations'])) for p in catalog['places'][c]]
            pls = [p for p in pls if p['stations']]
            if pls:
                catalog['places'][c] = pls
            else:
                del catalog['places'][c]
        for c in [c for c in catalog['groups'] if c not in (catalog.get('places') or {})] if catalog.get('places') else []:
            catalog['places'][c] = [{'name': None, 'coords': None, 'tz': None, 'level': 'country', 'stations': catalog['groups'][c]}]
    return len(bad & set(stations))


def simplify(rows, max_per_country=MAX_PER_COUNTRY, resolve=False, blocklist=None, blocked=None, zones=None, now=None, places=None, gaz=None):
    blocklist = blocklist or {'domains': [], 'ids': set()}
    now = now or dt.datetime.now(UTC)
    zones = zones or Zones('/nonexistent')
    groups, seen_urls = {}, set()
    for row in rows:
        code = str(row.get('countrycode') or '').upper()
        stream = https_url(row.get('url_resolved'))
        uid = str(row.get('stationuuid') or '')
        codec = str(row.get('codec') or '').upper()
        if (not re.fullmatch(r'[A-Z]{2}', code) or not stream or stream in seen_urls or not uid
                or row.get('lastcheckok') != 1 or row.get('hls') or row.get('ssl_error') not in (0, None, '0')
                or codec not in CODECS or uid in blocklist['ids'] or not recent_ok(row, now)):
            continue
        host = (urlsplit(stream).hostname or '').lower()
        if host_is_blocked(host, blocklist) or not public_host(host):
            continue
        name = clean(row.get('name'), 80)
        if not name or JUNK_NAME.search(name) or not reliable_stream(stream, row):
            continue
        home = https_url(row.get('homepage'))
        if home and stream_like(home, stream):
            home = None          # a station's website is never its raw audio address
        if home and (host_is_blocked((urlsplit(home).hostname or '').lower(), blocklist) or not public_host(urlsplit(home).hostname)):
            home = None
        if blocked and blocked(name, row.get('tags'), row.get('language'), row.get('state')):
            continue
        seen_urls.add(stream)
        tags = {t.strip().lower() for t in str(row.get('tags') or '').split(',') if t.strip()}
        if tags & AI_TAGS or AI_NAME.search(name):
            continue
        coords = coordinates(row)
        language, lc = clean_languages(row.get('languagecodes'), row.get('language'))
        st = {'id': uid, 'name': name, 'country': clean(row.get('country') or code, 60), 'region': clean(row.get('state'), 60),
              'language': language, 'lc': lc,
              'stream': stream, 'homepage': home, 'coords': coords, 'tz': zones.zone(code, coords)}
        if tags & {'national', 'nationwide'}:
            st['national'] = True
        try:
            clicks = int(row.get('clickcount') or 0)
        except (TypeError, ValueError):
            clicks = 0
        groups.setdefault(code, []).append((score(st, tags, code, clicks) + (10 if popular(row) else 0), st))   # popular stations always sort first
    out = {}
    for code, items in groups.items():
        items.sort(key=lambda x: -x[0])
        has_popular = items[0][0] >= 10

        def take(seq, limit, local=False):
            """local: every station in seq serves the same place, so after the varied, popular ones the rest may fill the list."""
            picked, per_host, per_brand = [], {}, {}
            for strict in ((True, False) if local else (True,)):
                for sc, st in seq:
                    if len(picked) == limit:
                        break
                    if st in picked or (strict and has_popular and sc < 10):
                        continue
                    host = (urlsplit(st['homepage'] or st['stream']).hostname or '').lower()
                    brand = brand_of(st['name'])
                    if strict and (per_host.get(host, 0) >= MAX_PER_HOST or (brand and per_brand.get(brand, 0) >= MAX_PER_BRAND)):
                        continue
                    if not public_host(urlsplit(st['stream']).hostname, resolve):     # DNS is only asked about stations that would be kept
                        continue
                    per_host[host] = per_host.get(host, 0) + 1
                    if brand:
                        per_brand[brand] = per_brand.get(brand, 0) + 1
                    picked.append(st)
            return picked

        limit = max_per_country if has_popular else min(2, max_per_country)     # a country with no well-used station gets at most two lesser ones
        picked = take(items, limit)
        if picked:
            out[code] = picked
        if places is not None and picked:
            places[code] = build_places(items, take, zones, gaz, code)
    return out


def update_catalog(path, status_path, now, **opts):
    """Returns the catalog. Keeps the last good catalog when the weekly download cannot improve on it."""
    old = read_json(path)
    status = read_json(status_path, {})
    t = now.timestamp()
    if old and old.get('version') == CATALOG_VERSION:
        age = t - old['fetched_epoch']
        if age < (WEEK if old.get('gazetteer', True) else FAIL_COOLDOWN):     # built without city data: try again tomorrow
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
                places = {}
                groups = simplify(rows, now=now, places=places, **opts)
                if len(groups) < 30:
                    raise ValueError('Unexpectedly small catalog; refusing to replace cache')
                if old and len(groups) < len(old['groups']) * .4:
                    raise ValueError('Large coverage drop; refusing to replace cache')
                catalog = {'version': CATALOG_VERSION, 'gazetteer': not getattr(opts.get('gaz'), 'failed', False),
                           'fetched_epoch': t, 'fetched_at': now.isoformat(), 'groups': groups, 'places': places}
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


def keep_old(path):
    old = read_json(path)
    if not old:
        raise RuntimeError('no previous catalog and no word filter')
    return old


def all_places(catalog):
    """{"CC|name": (country code, place)} for every place. A country with no known locality counts as one."""
    found = {}
    for code in sorted(catalog['groups']):
        spots = (catalog.get('places') or {}).get(code) or [{'name': None, 'stations': catalog['groups'][code]}]
        for p in spots:
            found.setdefault(f"{code}|{p['name'] or ''}", (code, p))
    return found


def select_day(catalog, state, day):
    places = all_places(catalog)
    if not places:
        raise ValueError('No eligible radio stations')
    if state.get('date') == day and state.get('featured'):
        f = state['featured']
        spots = (catalog.get('places') or {}).get(f['code']) or []
        holds = [p for p in spots if any(s['id'] == f['station']['id'] for s in p['stations'])]
        if not spots or ('place' in f and any(p['name'] == f['place'] for p in holds)):
            return state               # the day's choice is final
        # The catalog was rebuilt: keep today's station if it still has a place, else keep the country.
        spot = holds[0] if holds else RNG.choice(spots)
        station = next((s for s in spot['stations'] if s['id'] == f['station']['id']), None) or RNG.choice(spot['stations'])
        return dict(state, featured={'code': f['code'], 'place': spot['name'], 'station': station})
    seen = set(state.get('seen', [])) & set(places)      # places that have left the catalog no longer count
    pool = [k for k in places if k not in seen]
    if not pool:
        seen.clear()
        last = state.get('featured') or {}
        previous = f"{last.get('code')}|{last.get('place') or ''}"
        pool = [k for k in places if k != previous] or list(places)
    key = RNG.choice(pool)             # one ticket per place, so a country with nine places comes up nine times as often as one with one
    seen.add(key)
    code, spot = places[key]
    return {'date': day, 'seen': sorted(seen), 'featured': {'code': code, 'place': spot['name'], 'station': RNG.choice(spot['stations'])}}


def public(station):
    return {k: v for k, v in station.items() if k != 'national'}


def public_place(place):
    return dict({k: v for k, v in place.items() if k not in ('gid', 'rgid')}, stations=[public(s) for s in place['stations']])


def build_output(catalog, state, max_bytes=None):
    out = {'date': state['date'], 'catalog_updated': catalog['fetched_at'], 'count': len(catalog['groups']),
           'stations': sum(len(v) for v in catalog['groups'].values()),
           'featured': dict(state['featured'], station=public(state['featured']['station'])),
           'groups': {c: [public(s) for s in v] for c, v in catalog['groups'].items()}}
    if catalog.get('places'):
        out['groups'] = {c: v[:3] for c, v in out['groups'].items()}      # kept only so an older cached page still works; it keeps the file small
        for keep in range(MAX_PLACES, 0, -1):                             # fewer places per country if the file would be too large
            out['places'] = {c: [public_place(p) for p in v[:keep]] for c, v in catalog['places'].items()}
            f = out['featured']
            for p in catalog['places'].get(f['code'], [])[keep:]:        # today's place is never trimmed away
                if p['name'] == f.get('place'):
                    out['places'][f['code']].append(public_place(p))
            if not max_bytes or len(json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode()) <= max_bytes:
                break
    return out


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--state-dir', type=Path, required=True, help='persistent directory (the radio-data branch checkout)')
    ap.add_argument('--output', type=Path, required=True, help='public radio.json path')
    ap.add_argument('--timezone', default='America/New_York')
    ap.add_argument('--no-word-filter', action='store_true', help='testing only')
    ap.add_argument('--max-bytes', type=int, default=5_000_000)
    args = ap.parse_args(argv)
    now = dt.datetime.now(UTC)
    day = now.astimezone(ZoneInfo(args.timezone)).date().isoformat()
    opts = {'resolve': True, 'blocklist': load_blocklist(Path(__file__).with_name('radio_blocklist.json')), 'zones': Zones(), 'gaz': Gazetteer()}
    if not args.no_word_filter:
        opts['blocked'] = load_word_filter()
        if not opts['blocked']:
            print('The private blocked-word list is missing or unreadable (SOMEWHERE_BLOCKED_WORDS); not refreshing the directory.', file=sys.stderr)
            opts = None
    catalog = update_catalog(args.state_dir / 'radio-catalog.json', args.state_dir / 'radio-status.json', now, **(opts or {})) if opts else keep_old(args.state_dir / 'radio-catalog.json')
    dropped = verify_catalog(catalog, args.state_dir / 'radio-probe.json', now)
    if dropped:
        print(f'{dropped} stations failed the safety probe and were removed.')
        atomic_json(args.state_dir / 'radio-catalog.json', catalog)
    flagged = add_colors(catalog.get('places') or {}, args.state_dir / 'radio-flags.json')
    print(f'{flagged} places coloured from a verified local or regional flag.')
    state_path = args.state_dir / 'radio-state.json'
    state = select_day(catalog, read_json(state_path, {}), day)
    atomic_json(state_path, state)
    out = build_output(catalog, state, args.max_bytes)
    atomic_json(args.output, out)
    size = args.output.stat().st_size
    if not catalog.get('places'):
        print('WARNING: this catalog has no places; the page will show countries only.', file=sys.stderr)
    elif not catalog.get('gazetteer', True):
        print('WARNING: city data could not be downloaded; places are regions only. Will retry tomorrow.', file=sys.stderr)
    print('GB places: ' + str([(p['name'], p['level'], len(p['stations'])) for p in (catalog.get('places') or {}).get('GB', [])]))
    lv = place_levels(catalog)
    print('Places by level: ' + '; '.join(f"{k}: {v['places']} places ({v['places_pct']}%), {v['stations']} stations ({v['stations_pct']}%)" for k, v in lv.items()))
    print(f'{day}: {state["featured"]["code"]} - {out["count"]} countries and territories, {out["stations"]} stations, {size} bytes')
    if size > args.max_bytes:
        print('radio.json is larger than expected; not publishing', file=sys.stderr)
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
