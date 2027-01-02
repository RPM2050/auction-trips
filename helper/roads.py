"""Road helper for Auction Trips (test copy).
Copies Washington's pass reports and traffic alerts, and Montana's road reports, and Idaho's road conditions, for our routes into one small file, roads.json, on the "data" branch.
Each state is handled on its own: if one is down, its last good copy stays, with its own time, so the page can say how old it is."""
import base64, html, json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
from health import quality, winter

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

def flat(v):
    """Any value as text. A list or a group of fields is read, never rejected."""
    if v is None or isinstance(v, bool): return ''
    if isinstance(v, str): return v
    if isinstance(v, dict): return ', '.join(filter(None, map(flat, v.values())))
    if isinstance(v, (list, tuple)): return ', '.join(filter(None, map(flat, v)))
    return str(v)

def plain(s, n=400):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', ' ', flat(s)))).strip()[:n]

def n0(v):
    """A time in Unix seconds, or 0 when it can't be read. A bad date never costs the notice it came with."""
    if isinstance(v, bool): return 0
    if isinstance(v, (int, float)): return int(v) if v == v and abs(v) < 1e11 else 0
    v = str(v or '').strip()
    if re.fullmatch(r'\d{9,11}(\.\d+)?', v): return int(float(v))
    try: return int(datetime.fromisoformat(v.replace('Z', '+00:00')).timestamp())
    except Exception: return 0

def ms(s):
    m = re.search(r'\((\d+)', s if isinstance(s, str) else ''); return int(m[1]) // 1000 if m else 0

ODD = []      # items that could not be read in the half being fetched: (id, does it mention a closure?)
def lost(x, a, b):
    """A notice whose place is missing or unreadable. Its last good copy is kept, and a garbled place is treated as a garbled notice."""
    if a not in (None, '', 0) or b not in (None, '', 0): raise ValueError('its place could not be read')
    i = x.get('ID') or x.get('incident-id')
    if i: ODD.append((str(i), False))

def odd1(x, e):
    i = None
    if isinstance(x, dict):
        for q in (x, x.get('properties') if isinstance(x.get('properties'), dict) else {}):
            for k in ('ID', 'Id', 'AlertID', 'incident-id', 'station-id', 'event_id'):
                if i is None and q.get(k) not in (None, ''): i = str(q[k])
    try: shut = bool(SHUT_.search(json.dumps(x)))
    except Exception: shut = True
    ODD.append((i, shut)); print('::warning::Could not read one item: %s' % type(e).__name__)

def both(roads, events, a='roads', b='events'):
    """Fetch the two halves on their own. If one fails, the other still counts, and "failed" says what went wrong."""
    out, failed, skipped = {}, {}, {}
    for k, f in ((a, roads), (b, events)):
        ODD.clear()
        try:
            out[k] = f()
            if ODD: skipped[k] = list(ODD)
        except Exception as e: failed[k] = '%s: %s' % (type(e).__name__, str(e)[:120]) if not isinstance(e, ValueError) else str(e)[:160]
    if failed: out['failed'] = failed
    if skipped: out['skipped'] = skipped
    return out

def washington():
    def passes():
        raw, _ = get(WA + '/MountainPassConditions.js'); out = {}
        for p in json.loads(raw)['GetMountainPassConditionsResult']['PassCondition']:
            # One odd pass is skipped, never the whole state
            try:
                for want, key in PASSES.items():
                    if p['MountainPassId'] == want or (isinstance(want, str) and p['MountainPassName'].startswith(want)):
                        try: t = int(datetime(*p['DateUpdated'][:5], tzinfo=ZoneInfo('America/Los_Angeles')).timestamp())
                        except Exception: t = 0
                        out[key] = {'t': t, 'temp': p.get('TemperatureInFahrenheit'), 'elev': p.get('ElevationInFeet'), 'road': plain(p.get('RoadCondition')), 'sky': plain(p.get('WeatherCondition')),
                                    'rules': [[(p[k].get('TravelDirection') or ''), plain(p[k].get('RestrictionText'))] for k in ('RestrictionOne', 'RestrictionTwo') if p.get(k)]}
            except Exception as e: odd1(p, e)
        return out
    def alerts():
        raw, _ = get(WA + '/HighwayAlerts.js'); items = json.loads(raw)['alerts']['items']
        al, now, odd = [], time.time(), 0
        for a in items:
            try:
                r, loc = a.get('StateRouteId'), a.get('StartRoadwayLocation') or {}
                mp = loc.get('MilePost')
                if r not in ROADS or not isinstance(mp, (int, float)) or not ROADS[r][0] <= mp <= ROADS[r][1]: continue
                if a.get('EventCategory') == 'Rest Area' or (ms(a.get('EndTime')) and ms(a.get('EndTime')) < now): continue
                al.append([a['AlertID'], r, mp, a.get('Priority') or '', a.get('EventCategory') or '', plain(a.get('HeadlineDescription'), 1500), ms(a.get('LastUpdatedTime')), ms(a.get('StartTime')), loc.get('Latitude'), loc.get('Longitude'), plain(a.get('ExtendedDescription'), 1200), ms(a.get('EndTime'))])
            except Exception as e: odd1(a, e); odd += 1
        if odd and odd == len(items): raise ValueError('no alerts could be read')
        return sorted(al, key=lambda x: (['Highest', 'High', 'Moderate', 'Low'] + [x[3]]).index(x[3]))
    return both(passes, alerts, 'passes', 'alerts')

def montana():
    def roads():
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
        return [[STRETCH[k], found[k]] for k in STRETCH if k in found]
    def events():
        ev, raw = [], json.loads(get(MT + '/geojson/icons/metadata/icons.events.geojson')[0])
        seen = odd = 0
        for f in raw['features']:
            seen += 1
            try:
                lon, lat = map(float, f['geometry']['coordinates'][:2]); p = f['properties']
                if -116.1 < lon < -108.2 and 44.4 < lat < 48.2: ev.append([str(p.get('event_id')), plain(p.get('headline')) or 'Notice', plain(p.get('location_description')), plain(p.get('report')), n0(p.get('last_update')), round(lat, 3), round(lon, 3)])
            except Exception as e: odd += 1; odd1(f, e)
        if odd and (odd == seen or (odd > 3 and odd > seen / 2)): raise ValueError('most notices could not be read')
        return ev
    return both(roads, events)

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
    ours = lambda n: any(x in IDROADS for x in re.split(r'[/,& ]+', re.sub(r'(?<=[A-Z])[- ](?=\d)', '', flat(n))))
    f = lambda x, *names: next((x[n] for n in names if x.get(n) not in (None, '')), None)
    def roads():
        rows = []
        seen = odd = 0
        for x in ask('v3/get/winterroads'):
            seen += 1
            try:
                name = flat(f(x, 'RoadwayName'))
                try: pts = points(x.get('EncodedPolyline'))
                except Exception: continue
                if not ours(name) or not pts: continue
                rows.append([x.get('Id'), name, plain(f(x, 'LocationDescription'), 160), plain(f(x, 'Overall Status', 'OverallStatus', 'PrimaryCondition')), plain(', '.join(str(q) for z in (f(x, 'Weather Conditions', 'WeatherConditions'), f(x, 'Special Conditions', 'SpecialConditions')) if z for q in (z if isinstance(z, list) else [z]))), n0(x.get('LastUpdated')), pts])
            except Exception as e: odd += 1; odd1(x, e)
        if odd and (odd == seen or (odd > 3 and odd > seen / 2)): raise ValueError('most roads could not be read')
        if not rows: raise ValueError('No Idaho roads came back')
        return rows
    def events():
        ev, now = [], time.time()
        seen = odd = 0
        for x in ask('v2/get/event'):
            seen += 1
            try:
                la, lo = num(x.get('Latitude')), num(x.get('Longitude'))
                if ours(x.get('RoadwayName')) and (not la or lo is None): lost(x, x.get('Latitude'), x.get('Longitude'))
                if not ours(x.get('RoadwayName')) or not la or lo is None or 0 < n0(x.get('PlannedEndDate')) < now: continue
                ev.append([x.get('ID'), flat(x.get('RoadwayName')), flat(x.get('EventType')), plain(x.get('Description'), 900), n0(x.get('LastUpdated')), n0(x.get('StartDate')), n0(x.get('PlannedEndDate')), round(la, 3), round(lo, 3), bool(x.get('IsFullClosure'))])
            except Exception as e: odd += 1; odd1(x, e)
        if odd and (odd == seen or (odd > 3 and odd > seen / 2)): raise ValueError('most notices could not be read')
        return ev
    ps = []
    try:
        for x in ask('v2/get/mountainpasses'):
            if x.get('Latitude') and x.get('Name'): ps.append([plain(x['Name'], 60), round(x['Latitude'], 3), round(x['Longitude'], 3), x.get('MaxElevation'), x.get('MaxGradePercentage')])
    except Exception as e: print('::warning::Idaho passes: %s' % e)
    return {**both(roads, events), 'passes': ps}

OR = os.environ.get('OR_BASE', 'https://api.odot.state.or.us/tripcheck')
UT = os.environ.get('UT_BASE', 'https://udottraffic.utah.gov/api')
num = lambda v: None if isinstance(v, bool) else float(v) if isinstance(v, (int, float)) or re.fullmatch(r'-?\d+(\.\d+)?', str(v or '')) else None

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
    def roads():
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
        seen = odd = 0
        for x in many(ask('RW/Reports?RouteId=I84,I82,I205').get('road-weather-reports')):
            seen += 1
            try:
                loc = x.get('location') or {}; a, b = loc.get('start-location') or {}, loc.get('end-location') or {}
                p, q = (num(a.get('start-lat')), num(a.get('start-long'))), (num(b.get('end-lat')), num(b.get('end-long')))
                ends = [z for z in (p, q) if z[0] and z[1]]
                if not ends or (when(x.get('expiry-time')) and when(x['expiry-time']) < now): continue
                if len(ends) == 2: ends = [(p[0] + (q[0] - p[0]) * k / 4, p[1] + (q[1] - p[1]) * k / 4) for k in range(5)]
                rows.append([x.get('station-id'), re.sub(r'^I-?', 'I-', str(loc.get('route-id') or '')), plain(loc.get('location-name'), 160), say(rc, x.get('road-conditions'), 'road-cond-id'), say(wx, x.get('weather-conditions'), 'weather-id'), when(x.get('entry-time')), [[round(z[0], 3), round(z[1], 3)] for z in ends],
                             say(dr, x.get('driving-restriction'), 'restriction-id'), say(cv, x.get('commercial-vehicle-restriction'), 'restriction-id'), plain(x.get('comments'), 400)])
            except Exception as e: odd += 1; odd1(x, e)
        if odd and (odd == seen or (odd > 3 and odd > seen / 2)): raise ValueError('most roads could not be read')
        if not rows: raise ValueError('No Oregon roads came back')
        return rows
    def events():
        ev, d = [], ask('Incidents?RouteId=I84,I82,I205')
        seen = odd = 0
        for x in many(d.get('incidents')) or many((d.get('response-groups') or {}).get('events')) :
            seen += 1
            try:
                loc = x.get('location') or {}; a = loc.get('start-location') or {}; la, lo = num(a.get('start-lat')), num(a.get('start-long'))
                sc = (x.get('schedule') or {}).get('project-schedule') or {}
                if x.get('is-active') is False: continue
                if not la or not lo: lost(x, a.get('start-lat'), a.get('start-long')); continue
                ev.append([x.get('incident-id'), re.sub(r'^I-?', 'I-', str(loc.get('route-id') or '')), plain(x.get('headline'), 120), plain(' '.join(filter(None, map(flat, [loc.get('location-name'), x.get('impact-desc'), x.get('comments')]))), 900), when(x.get('update-time')), when(sc.get('start-date-time')), when(sc.get('end-date-time')), round(la, 3), round(lo, 3), False])
            except Exception as e: odd += 1; odd1(x, e)
        if odd and (odd == seen or (odd > 3 and odd > seen / 2)): raise ValueError('most notices could not be read')
        return ev
    return both(roads, events)

def utah():
    key = os.environ.get('UTAH_KEY', '').strip()
    if not key: raise ValueError('no UTAH_KEY saved yet')
    def ask(path):
        try: d = json.loads(get('%s/%s?key=%s&format=json' % (UT, path, key))[0])
        except urllib.error.HTTPError as e: raise ValueError('Utah answered %s for %s' % (e.code, path)) from None
        except Exception as e: raise ValueError('Utah %s: %s' % (path, type(e).__name__)) from None
        if not isinstance(d, list): raise ValueError('Utah sent something unexpected for ' + path)
        return d
    def roads():
        rows = []
        seen = odd = 0
        for x in ask('v3/get/roadconditions'):
            seen += 1
            try:
                m = re.match(r'(I-(?:15|80|84|215))\b\s*(.*)', flat(x.get('RoadwayName')))
                try: pts = points(x.get('EncodedPolyline'))
                except Exception: continue
                if not m or not pts or max(p[0] for p in pts) < 40.6: continue
                rule = plain(x.get('Restriction'), 200)
                rows.append([x.get('Id'), m[1], plain(m[2], 160), plain(x.get('RoadCondition')), plain(x.get('WeatherCondition')), n0(x.get('LastUpdated')), pts, '' if rule.lower() == 'none' else rule, '', ''])
            except Exception as e: odd += 1; odd1(x, e)
        if odd and (odd == seen or (odd > 3 and odd > seen / 2)): raise ValueError('most roads could not be read')
        if not rows: raise ValueError('No Utah roads came back')
        return rows
    def events():
        ev, now = [], time.time()
        seen = odd = 0
        for x in ask('v2/get/event'):
            seen += 1
            try:
                n = flat(x.get('RoadwayName')); la, lo = num(x.get('Latitude')), num(x.get('Longitude'))
                if re.search(r'I-(15|80|84|215)\b', n) and (not la or lo is None): lost(x, x.get('Latitude'), x.get('Longitude'))
                if not re.search(r'I-(15|80|84|215)\b', n) or not la or lo is None or la < 40.6 or 0 < n0(x.get('PlannedEndDate')) < now: continue
                ev.append([x.get('ID'), n, flat(x.get('EventType')), plain(x.get('Description'), 900), n0(x.get('LastUpdated')), n0(x.get('StartDate')), n0(x.get('PlannedEndDate')), round(la, 3), round(lo, 3), bool(x.get('IsFullClosure'))])
            except Exception as e: odd += 1; odd1(x, e)
        if odd and (odd == seen or (odd > 3 and odd > seen / 2)): raise ValueError('most notices could not be read')
        return ev
    return both(roads, events)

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

SHUT_ = re.compile(r'clos|impass|blocked|chains? (?:are )?required|not advised', re.I)
# Only phrases that say a single lane, a shoulder, a ramp or an exit is the thing closed. They are taken out, and anything left still counts.
SMALL = re.compile(r'\b(?:left|right|center|middle|turn|one|single|1) (?:\w+bound )?lane (?:(?:is|has been|will be) )?(?:closed|blocked|closure)\b|\bshoulders? (?:(?:is|are) )?(?:closed|blocked|closure)\b|\b(?:(?:on|off|exit|entrance)[- ]?)?ramp (?:(?:is) )?(?:closed|blocked|closure)\b|\bexit \d+ (?:is )?closed\b', re.I)
def shuts(t): return bool(SHUT_.search(SMALL.sub(' ', t)))

def merge(c, new, old, now):
    """Put one state's fresh download together with the last good copy. Returns (state, problems, good?).
    Rules: fresh closures and notices always get in. Roads that come back blank, old or too few keep the last good copy, but a road or pass
    that says closed or chains required is never dropped. "got" only moves when both halves are good, so the app can say what it's missing."""
    old = old if isinstance(old, dict) else {}; a, b = ('passes', 'alerts') if c == 'wa' else ('roads', 'events')
    failed, out, bad, good = dict(new.get('failed') or {}), dict(old), [], True
    limit = (24 * 7 if winter(now) else 24 * 120) * 3600
    made = lambda v: [e for e in v or [] if str(e[0]).startswith('road-')]          # notices made from a refused road list
    posted = lambda v: [e for e in v or [] if not str(e[0]).startswith('road-')]
    carried = [] if c == 'wa' or a in new else made(out.get(b))                      # they stay until another road list arrives, and are never piled up
    sk = new.get('skipped') or {}
    def keep(half, rows):
        # An item that could not be read keeps its last good copy
        have, ids = {str(x[0]) for x in rows}, {str(i) for i, _ in sk.get(half, []) if i}
        return rows + [x for x in posted(old.get(half)) if str(x[0]) in ids - have]
    for half, v in sk.items():
        hot = sum(1 for i, z in v if z or any(str(x[0]) == str(i) and shuts(' '.join(map(str, x))) for x in (old.get(half) or [] if half != 'passes' else [])))
        bad.append('%s: %d could not be read%s' % (half, len(v), ', and %d may be a closure' % hot if hot else ''))
        if hot or half == 'passes': good = False
    if b in new: out[b] = keep(b, new[b]) + carried; out['egot'] = int(now)
    else: out[b] = posted(old.get(b)) + carried if c != 'wa' else old.get(b) or []; good = False; bad.append('%s: %s' % (b, failed.get(b, 'did not arrive')))
    if a not in new: good = False; bad.append('%s: %s' % (a, failed.get(a, 'did not arrive')))
    elif c == 'wa':
        kept = {k: v for k, v in (old.get('passes') or {}).items() if now - (v.get('t') or 0) < limit}
        for k, v in new['passes'].items():
            shut = shuts(v['road'] + ' ' + ' '.join(r[1] for r in v['rules'])); odd = not 0 <= now + 3600 - v['t'] < limit or not (v['road'].strip() or not winter(now))
            if not odd: kept[k] = v
            elif shut: kept[k] = {**v, 't': v['t'] if 0 < v['t'] <= now + 3600 else (lambda o: o.get('t') if o and shuts(o.get('road', '') + ' ' + ' '.join(z[1] for z in o.get('rules') or [])) else 0)(kept.get(k)) or int(now)}; bad.append('passes: %s looked odd but says closed or chains, so it was kept' % k)
            else: bad.append('passes: %s came back blank, old or misdated' % k)
        out['passes'] = kept
        if not new['passes']: good = False
        else: out['rgot'] = int(now)
    else:
        wrong = quality(c, {a: new[a], 'events': []}, now, limit // 3600, least=1)
        if not wrong and len(new[a]) < len(out.get(a) or []) / 2 and now - (out.get('rgot') or out.get('got') or 0) < 48 * 3600: wrong = 'much shorter than the last one'
        if not wrong: out[a] = keep(a, new[a]); out['rgot'] = int(now)
        else:
            good = False; bad.append('roads: came back %s, so the last good copy was kept' % wrong)
            shut = [r for r in new[a] if shuts(' '.join(str(x) for x in (r[1:2] if c == 'mt' else r[3:5] + r[7:10])))]
            ids = {r[0] for r in shut}; out[a] = [r for r in out.get(a) or [] if r[0] not in ids] + shut
            # Also post them as notices, which the app shows however old the road list gets
            if c != 'mt': out[b] = list(out.get(b) or []) + [['road-%s' % r[0], r[1], 'closures', plain(('Reported %s. ' % datetime.fromtimestamp(r[5], ZoneInfo('America/Denver')).strftime('%b %-d') if r[5] and now - r[5] > 12 * 3600 else '') + ' '.join(str(x) for x in [r[2], r[3], r[4]] + r[7:10] if x), 900), int(now), 0, 0, r[6][0][0], r[6][0][1]] + ([True] if c == 'ut' and re.search('clos', str(r[3:]), re.I) else []) for r in shut]
    for k in new:
        if k not in (a, b, 'failed', 'skipped') and new[k]: out[k] = new[k]
    out['got'] = int(now) if good else out.get('got') or 0
    return (out if out.get(a) or out.get(b) else None), bad, good

def build(old):
    """Never raises. Each half of each state that fails keeps its last good copy."""
    d, bad, down = {'made': int(time.time())}, [], 0
    for k, f in (('wa', washington), ('mt', montana), ('id', idaho), ('or', oregon), ('ut', utah)):
        try: d[k], b, good = merge(k, f(), old.get(k), time.time())
        except Exception as e: d[k], b, good = old.get(k), [str(e) or type(e).__name__], False
        bad += ['%s: %s' % (k, x) for x in b]
        if not good and max((d[k] or {}).get('egot') or 0, (d[k] or {}).get('rgot') or 0) < d['made']: down += 1      # nothing new at all from this state
    states = down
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
    d, bad, states = build(old)
    for b in bad: print('::warning::Kept the last good copy. ' + b)
    text = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
    if states == 5: sys.exit('Every state failed, so nothing was changed.')
    if out: open(out, 'w').write(text)
    else: api('PUT', 'contents/roads.json', {'message': 'Road reports', 'branch': 'data', 'content': base64.b64encode(text.encode()).decode(), **({'sha': sha} if sha else {})})
    print(len((d['wa'] or {}).get('alerts', [])), 'Washington alerts,', len((d['mt'] or {}).get('roads', [])), 'Montana stretches,', len((d['id'] or {}).get('roads', [])), 'Idaho,', len((d['or'] or {}).get('roads', [])), 'Oregon,', len((d['ut'] or {}).get('roads', [])), 'Utah')
