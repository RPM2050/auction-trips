"""Road helper for Auction Trips (test copy).
Copies Washington's pass reports and traffic alerts, and Montana's road reports, and Idaho's road conditions, for our routes into one small file, roads.json, on the "data" branch.
Each state is handled on its own: if one is down, its last good copy stays, with its own time, so the page can say how old it is."""
import base64, html, json, os, re, signal, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

WA = os.environ.get('WA_BASE', 'https://data.wsdot.wa.gov/mobile')
MT = os.environ.get('MT_BASE', 'https://mt.cdn.iteris-atis.com')
PASSES = {11: 'snoqualmie', 'White': 'white', 'Manastash': 'manastash', 'Blewett': 'blewett'}
# Washington highways on our routes, with the mileposts we drive.
ROADS = {'090': (18, 300), '018': (0, 28), '005': (0, 143), '012': (66, 434), '014': (0, 20), '082': (0, 133), '395': (0, 100)}
ID = os.environ.get('ID_BASE', 'https://511.idaho.gov/api')
# Idaho highways on our routes.
IDROADS = {'I90', 'I84', 'I86', 'I15', 'US93', 'US95', 'US12', 'US26', 'US20', 'ID28', 'SH28', 'ID13', 'SH13'}
STRETCH = {'10443': 'Lookout Pass', '10444': 'Saltese and De Borgia', '10445': 'St. Regis', '10446': 'Superior', '10447': 'Tarkio', '10448': 'Alberton', '10449': 'Huson and Frenchtown', '10450': 'Missoula', '11502': 'US 93, Lolo to Missoula', '10851': 'US 93, Florence', '10703': 'US 12, Lolo Pass', '10704': 'US 12, Lolo Hot Springs', '10707': 'US 12, near Lolo', '10527': 'Highway 200, Heron', '10529': 'Highway 200, Trout Creek', '10533': 'Highway 200, Thompson Falls', '10535': 'Highway 200, Plains', '10538': 'Highway 200, Paradise', '10542': 'Highway 200, Ravalli',
           '10451': 'I-90, Clinton', '10452': 'I-90, Rock Creek', '10453': 'I-90, Bearmouth', '10454': 'I-90, Drummond to Garrison', '10455': 'I-90, Garrison', '10456': 'I-90, Deer Lodge', '10457': 'I-90, Warm Springs', '10458': 'I-90, west of Butte', '10421': 'I-90, Butte', '10459': 'I-90, Homestake Pass', '10460': 'I-90, Whitehall', '10461': 'I-90, Cardwell', '10462': 'I-90, Three Forks', '10463': 'I-90, Manhattan', '10464': 'I-90, Manhattan to Belgrade', '10465': 'I-90, Belgrade to Bozeman', '10466': 'I-90, Bozeman', '10467': 'I-90, Bear Canyon', '10468': 'I-90, Bozeman Pass', '10469': 'I-90, west of Livingston', '10470': 'I-90, Livingston', '10471': 'I-90, east of Livingston', '10472': 'I-90, Springdale to Big Timber', '10473': 'I-90, Greycliff', '10474': 'I-90, Reed Point to Columbus', '10475': 'I-90, east of Columbus', '10476': 'I-90, Laurel', '10477': 'I-90, Billings', '10420': 'I-15, Divide', '10419': 'I-15, north of Dillon', '10418': 'I-15, south of Dillon', '10416': 'I-15, Lima to Monida', '10415': 'I-15, Monida Pass', '10674': 'US 93, Stevensville', '10848': 'US 93, Victor', '10844': 'US 93, south of Hamilton', '10842': 'US 93, Darby to Sula', '10840': 'US 93, Lost Trail Pass', '10701': 'US 12, Garrison to Avon', '10706': 'US 12, Avon to Elliston', '10709': 'US 12, MacDonald Pass', '10712': 'US 12, west of Helena', '10713': 'US 12, East Helena', '10714': 'US 12, north of Townsend', '10794': 'US 287, Townsend to Toston', '10796': 'US 287, Toston to Three Forks', '10702': 'US 12, east of Townsend', '10705': 'US 12, Deep Creek Canyon', '10708': 'US 12, near White Sulphur Springs', '10711': 'US 12, east of White Sulphur Springs', '10681': 'US 12, Checkerboard', '10715': 'US 12, west of Harlowton', '10574': 'US 12, east of Harlowton', '10575': 'US 12, Ryegate', '10576': 'US 12, Lavina', '10570': 'Highway 3, Lavina to Broadview', '10565': 'Highway 3, Broadview to Billings'}

def get(url, head=None):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'AuctionTrips-test/1.0 (github.com/RPM2050)', **(head or {})}), timeout=40) as r:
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
                out[key] = {'t': int(t.timestamp()), 'temp': p.get('TemperatureInFahrenheit'), 'elev': p.get('ElevationInFeet'), 'road': plain(p.get('RoadCondition')), 'sky': plain(p.get('WeatherCondition')),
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
    if len(found) < len(STRETCH) * .7: raise ValueError('Only %d of our %d Montana stretches found' % (len(found), len(STRETCH)))
    ev, raw = [], json.loads(get(MT + '/geojson/icons/metadata/icons.events.geojson')[0])
    for f in raw['features']:
        lon, lat = map(float, f['geometry']['coordinates'][:2]); p = f['properties']
        if -116.1 < lon < -108.2 and 44.4 < lat < 48.2: ev.append([str(p.get('event_id')), plain(p.get('headline')) or 'Notice', plain(p.get('location_description')), plain(p.get('report')), int(p.get('last_update') or 0), round(lat, 3), round(lon, 3)])
    return {'roads': [[STRETCH[k], found[k]] for k in STRETCH if k in found], 'events': ev}

def points(lines):
    """Up to nine spots along an encoded road line, so the page can tell which route it is on."""
    out = []
    for s in [lines] if isinstance(lines, str) else lines or []:
        i = la = lo = 0
        while i < len(s):
            v = []
            for _ in (0, 1):
                sh = r = 0
                while True:
                    b = ord(s[i]) - 63; i += 1; r |= (b & 31) << sh; sh += 5
                    if b < 32: break
                v.append(~(r >> 1) if r & 1 else r >> 1)
            la += v[0]; lo += v[1]; out.append([round(la / 1e5, 3), round(lo / 1e5, 3)])
    n = len(out)
    return [out[round(k * (n - 1) / 8)] for k in range(9)] if n > 9 else out

def idaho():
    key = os.environ.get('IDAHO_KEY', '').strip()
    if not key: raise ValueError('no IDAHO_KEY saved yet')
    def ask(path):
        try: d = json.loads(get('%s/%s?key=%s&format=json' % (ID, path, key))[0])
        except urllib.error.HTTPError as e: raise ValueError('Idaho answered %s for %s' % (e.code, path)) from None
        except Exception as e: raise ValueError('Idaho %s: %s' % (path, type(e).__name__)) from None
        if not isinstance(d, list): raise ValueError('Idaho sent something unexpected for ' + path)
        return d
    ours = lambda n: any(x in IDROADS for x in re.split(r'[/,& ]+', re.sub(r'(?<=[A-Z])[- ](?=\d)', '', n or '')))
    f = lambda x, *names: next((x[n] for n in names if x.get(n) not in (None, '')), None)
    rows = []
    for x in ask('v3/get/winterroads'):
        name = f(x, 'RoadwayName') or ''
        try: pts = points(x.get('EncodedPolyline'))
        except Exception: continue
        if not ours(name) or not pts: continue
        rows.append([x.get('Id'), name, plain(f(x, 'LocationDescription'), 160), plain(f(x, 'Overall Status', 'OverallStatus', 'PrimaryCondition')), plain(', '.join(str(q) for z in (f(x, 'Weather Conditions', 'WeatherConditions'), f(x, 'Special Conditions', 'SpecialConditions')) if z for q in (z if isinstance(z, list) else [z]))), int(x.get('LastUpdated') or 0), pts])
    if not rows: raise ValueError('No Idaho roads came back')
    ev, now = [], time.time()
    for x in ask('v2/get/event'):
        if not ours(x.get('RoadwayName')) or not x.get('Latitude') or (x.get('PlannedEndDate') and x['PlannedEndDate'] < now): continue
        ev.append([x.get('ID'), x.get('RoadwayName'), x.get('EventType') or '', plain(x.get('Description'), 900), int(x.get('LastUpdated') or 0), int(x.get('StartDate') or 0), int(x.get('PlannedEndDate') or 0), round(x['Latitude'], 3), round(x['Longitude'], 3), bool(x.get('IsFullClosure'))])
    ps = []
    try:
        for x in ask('v2/get/mountainpasses'):
            if x.get('Latitude') and x.get('Name'): ps.append([plain(x['Name'], 60), round(x['Latitude'], 3), round(x['Longitude'], 3), x.get('MaxElevation'), x.get('MaxGradePercentage')])
    except Exception as e: print('::warning::Idaho passes: %s' % e)
    return {'roads': rows, 'events': ev, 'passes': ps}

OR = os.environ.get('OR_BASE', 'https://api.odot.state.or.us/tripcheck')
UT = os.environ.get('UT_BASE', 'https://udottraffic.utah.gov/api')
num = lambda v: float(v) if isinstance(v, (int, float)) or re.fullmatch(r'-?\d+(\.\d+)?', str(v or '')) else None

def when(s):
    try: t = datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    except ValueError: return 0
    return int((t if t.tzinfo else t.replace(tzinfo=ZoneInfo('America/Los_Angeles'))).timestamp())

def oregon():
    key = os.environ.get('OREGON_KEY', '').strip()
    if not key: raise ValueError('no OREGON_KEY saved yet')
    def ask(path):
        try: return json.loads(get('%s/%s' % (OR, path), {'Ocp-Apim-Subscription-Key': key, 'Accept': 'application/json'})[0])
        except urllib.error.HTTPError as e: raise ValueError('Oregon answered %s for %s' % (e.code, path.split('?')[0])) from None
        except Exception as e: raise ValueError('Oregon %s: %s' % (path.split('?')[0], type(e).__name__)) from None
    many = lambda v: v if isinstance(v, list) else [v] if v else []
    m = ask('RW/Metadata').get('road-weather-items') or {}
    words = lambda name, i, d: {str(x.get(i)): plain(x.get(d), 200) for x in many(m.get(name))}
    wx, rc = words('weather-condition-list', 'weather-id', 'weather-desc'), words('road-condition-list', 'road-cond-id', 'road-cond-desc')
    dr, cv = words('driving-restriction-list', 'restriction-id', 'restriction-desc'), words('commercial-vehicle-restriction-list', 'restriction-id', 'restriction-desc')
    def say(table, v, i):
        # An id with no matching words is kept as "code N", so nothing goes missing quietly.
        out = []
        for x in many(v):
            for c in many(x.get(i) if isinstance(x, dict) else x):
                c = str(c)[:-2] if str(c).endswith('.0') else str(c)
                w = table.get(c, 'code ' + c)
                if c != 'None' and w and w not in out: out.append(w)
        return ', '.join(out)
    rows, now = [], time.time()
    for x in many(ask('RW/Reports?RouteId=I84,I82,I205').get('road-weather-reports')):
        loc = x.get('location') or {}; a, b = loc.get('start-location') or {}, loc.get('end-location') or {}
        p, q = (num(a.get('start-lat')), num(a.get('start-long'))), (num(b.get('end-lat')), num(b.get('end-long')))
        ends = [z for z in (p, q) if z[0] and z[1]]
        if not ends or (when(x.get('expiry-time')) and when(x['expiry-time']) < now): continue
        if len(ends) == 2: ends = [(p[0] + (q[0] - p[0]) * k / 4, p[1] + (q[1] - p[1]) * k / 4) for k in range(5)]
        rows.append([x.get('station-id'), re.sub(r'^I-?', 'I-', str(loc.get('route-id') or '')), plain(loc.get('location-name'), 160), say(rc, x.get('road-conditions'), 'road-cond-id'), say(wx, x.get('weather-conditions'), 'weather-id'), when(x.get('entry-time')), [[round(z[0], 3), round(z[1], 3)] for z in ends],
                     say(dr, x.get('driving-restriction'), 'restriction-id'), say(cv, x.get('commercial-vehicle-restriction'), 'restriction-id'), plain(x.get('comments'), 400)])
    if not rows: raise ValueError('No Oregon roads came back')
    ev, d = [], ask('Incidents?RouteId=I84,I82,I205')
    for x in many(d.get('incidents')) or many((d.get('response-groups') or {}).get('events')) :
        loc = x.get('location') or {}; a = loc.get('start-location') or {}; la, lo = num(a.get('start-lat')), num(a.get('start-long'))
        sc = (x.get('schedule') or {}).get('project-schedule') or {}
        if not la or not lo or x.get('is-active') is False: continue
        ev.append([x.get('incident-id'), re.sub(r'^I-?', 'I-', str(loc.get('route-id') or '')), plain(x.get('headline'), 120), plain(' '.join(filter(None, [loc.get('location-name'), x.get('impact-desc'), x.get('comments')])), 900), when(x.get('update-time')), when(sc.get('start-date-time')), when(sc.get('end-date-time')), round(la, 3), round(lo, 3), False])
    return {'roads': rows, 'events': ev}

def utah():
    key = os.environ.get('UTAH_KEY', '').strip()
    if not key: raise ValueError('no UTAH_KEY saved yet')
    def ask(path):
        try: d = json.loads(get('%s/%s?key=%s&format=json' % (UT, path, key))[0])
        except urllib.error.HTTPError as e: raise ValueError('Utah answered %s for %s' % (e.code, path)) from None
        except Exception as e: raise ValueError('Utah %s: %s' % (path, type(e).__name__)) from None
        if not isinstance(d, list): raise ValueError('Utah sent something unexpected for ' + path)
        return d
    rows = []
    for x in ask('v3/get/roadconditions'):
        m = re.match(r'(I-(?:15|80|84|215))\b\s*(.*)', x.get('RoadwayName') or '')
        try: pts = points(x.get('EncodedPolyline'))
        except Exception: continue
        if not m or not pts or max(p[0] for p in pts) < 40.6: continue
        rule = plain(x.get('Restriction'), 200)
        rows.append([x.get('Id'), m[1], plain(m[2], 160), plain(x.get('RoadCondition')), plain(x.get('WeatherCondition')), int(x.get('LastUpdated') or 0), pts, '' if rule.lower() == 'none' else rule, '', ''])
    if not rows: raise ValueError('No Utah roads came back')
    ev, now = [], time.time()
    for x in ask('v2/get/event'):
        n = x.get('RoadwayName') or ''
        if not re.search(r'I-(15|80|84|215)\b', n) or not x.get('Latitude') or x['Latitude'] < 40.6 or (x.get('PlannedEndDate') and x['PlannedEndDate'] < now): continue
        ev.append([x.get('ID'), n, x.get('EventType') or '', plain(x.get('Description'), 900), int(x.get('LastUpdated') or 0), int(x.get('StartDate') or 0), int(x.get('PlannedEndDate') or 0), round(x['Latitude'], 3), round(x['Longitude'], 3), bool(x.get('IsFullClosure'))])
    return {'roads': rows, 'events': ev}

def gas():
    """Weekly average regular gas prices from the U.S. Energy Information Administration. Public page, no key."""
    t = get('https://www.eia.gov/petroleum/gasdiesel/')[0]
    t = t if isinstance(t, str) else t.decode('utf-8', 'replace')
    t = t[t.index('U.S. Regular Gasoline Prices'):]
    rows = {}
    for m in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S):
        c = [plain(x, 60) for x in re.findall(r'<td[^>]*>(.*?)</td>', m, re.S)]
        if len(c) > 3: rows.setdefault(re.sub(r'\W', '', c[0]).lower(), c[3])
    def row(n):
        v = float(rows[n])
        if not 1 < v < 12: raise ValueError('odd price for ' + n)
        return v
    return {'rm': row('rockymountainpadd4'), 'wc': row('westcoastlesscalifornia'), 'wa': row('washington'), 'week': re.findall(r'<th[^>]*>(\d\d/\d\d/\d\d)</th>', t)[2]}

# When a state is refused, its last good copy stays exactly as it was. Then this looks through that state's notices one at a time
# and ADDS any closure it can read. It never removes or changes anything, so it can only make the app more careful, never less.
SHUT = re.compile(r'clos|impass|blocked|chains? (?:are )?required|not advised|no travel|detour', re.I)
REFUSED = []
LEFT = [75.0]       # seconds it may spend in one run, so a slow state can't stop the others from being saved

def once(url, head=None):
    """One try, with a hard stop at 15 seconds even if the server drips its answer out slowly."""
    if LEFT[0] <= 1: raise ValueError('out of time')
    def stop(*a): raise TimeoutError('took too long')
    t = time.time(); was = signal.signal(signal.SIGALRM, stop); signal.setitimer(signal.ITIMER_REAL, min(15, LEFT[0]))
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'AuctionTrips-test/1.0 (github.com/RPM2050)', **(head or {})}), timeout=15) as r: return json.loads(r.read().decode('utf-8-sig'))
    finally: signal.setitimer(signal.ITIMER_REAL, 0); signal.signal(signal.SIGALRM, was); LEFT[0] -= time.time() - t

def clean(v):
    """Broken characters and impossible numbers would stop the file from saving or from opening on a phone."""
    if isinstance(v, str): return v.encode('utf-8', 'replace').decode()
    if isinstance(v, float): return v if v == v and abs(v) != float('inf') else None
    if isinstance(v, dict): return {clean(str(k)): clean(x) for k, x in v.items()}
    return [clean(x) for x in v] if isinstance(v, (list, tuple)) else v

def same(k, x):
    """What makes two notices the same one: its ID, its words, and anything that says how closed it is or for how long."""
    tail = [x[4], words(x[10]), x[11]] if k == 'wa' else [] if k == 'mt' else [sec(x[5]), sec(x[6]), *[bool(v) for v in x[9:10]]]
    return json.dumps([str(x[0]), re.sub(r'^Road closed\. ', '', words(x[5] if k == 'wa' else x[3])).lower(), *tail], default=str)

def words(*v):
    """Any values as one line of text, whatever shape they came in."""
    out = []
    for x in v: out += [words(*(x.values() if isinstance(x, dict) else x))] if isinstance(x, (dict, list, tuple)) else [] if x is None or isinstance(x, bool) else [str(x)]
    return plain(' '.join(q for q in out if q), 1500)

def fl(v):
    try: v = None if isinstance(v, bool) else float(v); return v if v is not None and abs(v) < 1e12 else None
    except Exception: return None
def sec(v): return int(fl(v) or 0) if isinstance(v, (int, float)) else 0

def found(k):
    """The state's closures that can be read, as rows in the same shape the app already uses."""
    rows, now = [], time.time(); many = lambda v: v if isinstance(v, list) else [v] if v else []
    sub = lambda x, *ks: sub(x.get(ks[0]), *ks[1:]) if ks and isinstance(x, dict) else {} if ks else x
    def each(items, f):
        for x in many(items):
            try: r = f(x)
            except Exception: r = None
            if r and SHUT.search(words(r[4], r[5], r[10]) if k == 'wa' else words(r[1], r[2], r[3])): rows.append([str(r[0]) if not isinstance(r[0], (int, str)) else r[0], *r[1:]])
    if k == 'wa':
        def f(a):
            r, loc = str(a['StateRouteId']).zfill(3), a['StartRoadwayLocation']; mp = fl(loc['MilePost'])
            if r not in ROADS or mp is None or not ROADS[r][0] <= mp <= ROADS[r][1]: return
            end = ms(a['EndTime']) if isinstance(a.get('EndTime'), str) else 0
            if words(a.get('EventCategory')) == 'Rest Area' or 0 < end < now: return
            up, st = [ms(a[q]) if isinstance(a.get(q), str) else 0 for q in ('LastUpdatedTime', 'StartTime')]
            return [a.get('AlertID'), r, mp, words(a.get('Priority')), words(a.get('EventCategory')), words(a.get('HeadlineDescription')), up, st, fl(loc.get('Latitude')), fl(loc.get('Longitude')), words(a.get('ExtendedDescription'))[:1200], end]
        each(once(WA + '/HighwayAlerts.js')['alerts']['items'], f)
    elif k == 'mt':
        def f(x):
            lon, lat = map(fl, x['geometry']['coordinates'][:2]); p = x['properties']
            if -116.1 < lon < -108.2 and 44.4 < lat < 48.2: return [str(p.get('event_id')), words(p.get('headline')) or 'Notice', words(p.get('location_description')), words(p.get('report'))[:400], sec(p.get('last_update')), round(lat, 3), round(lon, 3)]
        each(once(MT + '/geojson/icons/metadata/icons.events.geojson')['features'], f)
    elif k in ('id', 'ut'):
        def f(x):
            n = words(x['RoadwayName']); la, lo, end = fl(x['Latitude']), fl(x['Longitude']), sec(x.get('PlannedEndDate'))
            mine = any(q in IDROADS for q in re.split(r'[/,& ]+', re.sub(r'(?<=[A-Z])[- ](?=\d)', '', n))) if k == 'id' else re.search(r'I-(15|80|84|215)\b', n) and la >= 40.6
            if not mine or not la or not lo or 0 < end < now: return
            full = x.get('IsFullClosure') is True; text = words(x.get('Description'))[:900]
            return [x.get('ID'), n, words(x.get('EventType')), text if not full or SHUT.search(text) else 'Road closed. ' + text, sec(x.get('LastUpdated')), sec(x.get('StartDate')), end, round(la, 3), round(lo, 3), full]
        each(once('%s/v2/get/event?key=%s&format=json' % ((ID, os.environ.get('IDAHO_KEY', '').strip()) if k == 'id' else (UT, os.environ.get('UTAH_KEY', '').strip()))), f)
    else:
        def f(x):
            loc = x['location']; a = sub(loc, 'start-location'); la, lo = fl(a['start-lat']), fl(a['start-long']); sc = sub(x, 'schedule', 'project-schedule')
            if not la or not lo or x.get('is-active') is False: return
            t = lambda v: when(v) if isinstance(v, str) else 0
            return [x.get('incident-id'), re.sub(r'^I-?', 'I-', words(loc.get('route-id'))), words(x.get('headline'))[:120], words(loc.get('location-name'), x.get('impact-desc'), x.get('comments'))[:900], t(x.get('update-time')), t(sc.get('start-date-time')), t(sc.get('end-date-time')), round(la, 3), round(lo, 3), False]
        d = once('%s/Incidents?RouteId=I84,I82,I205' % OR, {'Ocp-Apim-Subscription-Key': os.environ.get('OREGON_KEY', '').strip(), 'Accept': 'application/json'})
        each(d.get('incidents') or sub(d, 'response-groups', 'events'), f)
    return rows

def rescue(k, o):
    """The last good copy, plus any new closure that can be read. "base" is how many notices were in the last good copy, so additions are made fresh each run and never pile up."""
    try:
        half = 'alerts' if k == 'wa' else 'events'; n = o.get('base', len(o[half])); base = o[half][:n]; known = {same(k, x) for x in base}
        out = {q: v for q, v in o.items() if q not in ('base', 'egot')}; out[half] = base
        try: new = [clean(x) for x in found(k) if same(k, x) not in known]
        except Exception as e: print('::warning::%s closures could not be checked: %s' % (k, type(e).__name__)); return {**o}
        if new: print('::warning::%s: added %d closures to the last good copy' % (k, len(new))); return {**out, half: base + new, 'base': n, 'egot': int(time.time())}
        return out
    except Exception: return o

def build(old):
    """Never raises. A state that fails keeps its old copy and old time."""
    d, bad = {'made': int(time.time())}, []
    for k, f in (('wa', washington), ('mt', montana), ('id', idaho), ('or', oregon), ('ut', utah)):
        try: d[k] = {'got': int(time.time()), **f()}
        except Exception as e: bad.append('%s: %s' % (k, e)); d[k] = old.get(k); REFUSED.append(k)
    states = len(bad)
    try: d['gas'] = {'got': int(time.time()), **gas()}
    except Exception as e: bad.append('gas: %s' % e); d['gas'] = old.get('gas')
    return d, bad, states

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
    REFUSED.clear(); d, bad, states = build(old)
    for b in bad: print('::warning::Kept the last good copy. ' + b)
    def save(d, sha):
        text = json.dumps(clean(d), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        if out: open(out, 'w', encoding='utf-8').write(text); return sha
        return api('PUT', 'contents/roads.json', {'message': 'Road reports', 'branch': 'data', 'content': base64.b64encode(text.encode()).decode(), **({'sha': sha} if sha else {})})['content']['sha']
    # Save what every state sent first. Only then look for closures in the states that were refused, and save again if there are any.
    if states < 5: sha = save(d, sha)
    try:
        more = {k: rescue(k, d.get(k)) for k in REFUSED}; added = [k for k in REFUSED if more[k] != d.get(k)]
        if added: d.update({k: more[k] for k in added}); save({**d, 'made': old.get('made', d['made'])} if states == 5 else d, sha)
    except Exception as e: print('::warning::The extra look for closures stopped: %s' % type(e).__name__)
    if states == 5: sys.exit('Every state failed. The last good copies were kept.')
    print(len((d['wa'] or {}).get('alerts', [])), 'Washington alerts,', len((d['mt'] or {}).get('roads', [])), 'Montana stretches,', len((d['id'] or {}).get('roads', [])), 'Idaho,', len((d['or'] or {}).get('roads', [])), 'Oregon,', len((d['ut'] or {}).get('roads', [])), 'Utah')
