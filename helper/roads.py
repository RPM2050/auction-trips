"""Road helper for Auction Trips (test copy).
Copies Washington's pass reports and traffic alerts, and Montana's road reports, for our five routes into one small file, roads.json, on the "data" branch.
Each state is handled on its own: if one is down, its last good copy stays, with its own time, so the page can say how old it is."""
import base64, html, json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

WA = os.environ.get('WA_BASE', 'https://data.wsdot.wa.gov/mobile')
MT = os.environ.get('MT_BASE', 'https://mt.cdn.iteris-atis.com')
PASSES = {11: 'snoqualmie', 'White': 'white', 'Manastash': 'manastash', 'Blewett': 'blewett'}
# Washington highways on our routes, with the mileposts we drive.
ROADS = {'090': (18, 300), '018': (0, 28), '005': (0, 143), '012': (66, 205), '082': (0, 133), '395': (0, 100)}
STRETCH = {'10443': 'Lookout Pass', '10444': 'Saltese and De Borgia', '10445': 'St. Regis', '10446': 'Superior', '10447': 'Tarkio', '10448': 'Alberton', '10449': 'Huson and Frenchtown', '10450': 'Missoula', '11502': 'US 93, Lolo to Missoula', '10851': 'US 93, Florence', '10703': 'US 12, Lolo Pass', '10704': 'US 12, Lolo Hot Springs', '10707': 'US 12, near Lolo', '10527': 'Highway 200, Heron', '10529': 'Highway 200, Trout Creek', '10533': 'Highway 200, Thompson Falls', '10535': 'Highway 200, Plains', '10538': 'Highway 200, Paradise', '10542': 'Highway 200, Ravalli'}

def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'AuctionTrips-test/1.0 (github.com/RPM2050)'}), timeout=40) as r:
                lm = r.headers.get('Last-Modified'); return r.read().decode('utf-8-sig'), parsedate_to_datetime(lm) if lm else None
        except Exception:
            if i == 2: raise
            time.sleep(float(os.environ.get('WAIT', 6)))

def plain(s, n=400):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', ' ', s or ''))).strip()[:n]

def ms(s):
    m = re.search(r'\((\d+)', s or ''); return int(m[1]) // 1000 if m else 0

def washington():
    raw, _ = get(WA + '/MountainPassConditions.js'); rows = json.loads(raw)['GetMountainPassConditionsResult']['PassCondition']
    out = {}
    for p in rows:
        for want, key in PASSES.items():
            if p['MountainPassId'] == want or (isinstance(want, str) and p['MountainPassName'].startswith(want)):
                t = datetime(*p['DateUpdated'][:5], tzinfo=ZoneInfo('America/Los_Angeles'))
                out[key] = {'t': int(t.timestamp()), 'temp': p.get('TemperatureInFahrenheit'), 'road': plain(p.get('RoadCondition')), 'sky': plain(p.get('WeatherCondition')),
                            'rules': [[p[k]['TravelDirection'], plain(p[k]['RestrictionText'])] for k in ('RestrictionOne', 'RestrictionTwo') if p.get(k)]}
    if 'snoqualmie' not in out or 'white' not in out: raise ValueError('Snoqualmie or White Pass is missing')
    raw, _ = get(WA + '/HighwayAlerts.js'); items = json.loads(raw)['alerts']['items']
    al, now = [], time.time()
    for a in items:
        r, loc = a.get('StateRouteId'), a.get('StartRoadwayLocation') or {}
        mp = loc.get('MilePost')
        if r not in ROADS or not isinstance(mp, (int, float)) or not ROADS[r][0] <= mp <= ROADS[r][1]: continue
        if a.get('EventCategory') == 'Rest Area' or (ms(a.get('EndTime')) and ms(a.get('EndTime')) < now): continue
        al.append([a['AlertID'], r, mp, a.get('Priority') or '', a.get('EventCategory') or '', plain(a.get('HeadlineDescription'), 1500), ms(a.get('LastUpdatedTime')), ms(a.get('StartTime')), loc.get('Latitude'), loc.get('Longitude'), plain(a.get('ExtendedDescription'), 1200), ms(a.get('EndTime'))])
    return {'passes': out, 'alerts': sorted(al, key=lambda x: (['Highest', 'High', 'Moderate', 'Low'] + [x[3]]).index(x[3]))}

def montana():
    kml, when = get(MT + '/kml/mdt_conditions.kml')
    if when and (datetime.now(timezone.utc) - when).total_seconds() > 3 * 3600: raise ValueError('Montana file is old: %s' % when)
    found, total = {}, 0
    for p in kml.split('<Placemark')[1:]:
        m = re.search(r'<name>\s*([a-z_,]+)\s+(\d+)\s*</name>', p)
        if not m: continue
        total += 1
        if m[2] in STRETCH: found[m[2]] = m[1]
    if total < 300: raise ValueError('Only %d stretches in the Montana file' % total)
    if len(found) < 14: raise ValueError('Only %d of our %d Montana stretches found' % (len(found), len(STRETCH)))
    ev, raw = [], json.loads(get(MT + '/geojson/icons/metadata/icons.events.geojson')[0])
    for f in raw['features']:
        lon, lat = map(float, f['geometry']['coordinates'][:2]); p = f['properties']
        if -116.1 < lon < -113.85 and 46.5 < lat < 48.2: ev.append([str(p.get('event_id')), plain(p.get('headline')) or 'Notice', plain(p.get('location_description')), plain(p.get('report')), int(p.get('last_update') or 0)])
    return {'roads': [[STRETCH[k], found[k]] for k in STRETCH if k in found], 'events': ev}

def build(old):
    """Never raises. A state that fails keeps its old copy and old time."""
    d, bad = {'made': int(time.time())}, []
    for k, f in (('wa', washington), ('mt', montana)):
        try: d[k] = {'got': int(time.time()), **f()}
        except Exception as e: bad.append('%s: %s' % (k, e)); d[k] = old.get(k)
    return d, bad

def api(method, path, body=None):
    r = urllib.request.Request('https://api.github.com/repos/%s/%s' % (os.environ['GITHUB_REPOSITORY'], path), method=method, data=json.dumps(body).encode() if body else None, headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'], 'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=40) as x: return json.loads(x.read() or b'{}')

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None
    old, sha = {}, None
    try:
        if out: old = json.load(open(out))
        else: cur = api('GET', 'contents/roads.json?ref=data'); sha = cur['sha']; old = json.loads(base64.b64decode(cur['content']))
    except FileNotFoundError: pass
    except urllib.error.HTTPError as e:
        if e.code != 404: raise
    d, bad = build(old)
    for b in bad: print('::warning::Kept the last good copy. ' + b)
    text = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
    if len(bad) == 2: sys.exit('Both states failed, so nothing was changed.')
    if out: open(out, 'w').write(text)
    else: api('PUT', 'contents/roads.json', {'message': 'Road reports', 'branch': 'data', 'content': base64.b64encode(text.encode()).decode(), **({'sha': sha} if sha else {})})
    print(len((d['wa'] or {}).get('alerts', [])), 'Washington alerts,', len((d['mt'] or {}).get('roads', [])), 'Montana stretches')
