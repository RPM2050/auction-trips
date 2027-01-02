"""python3 tests/test_rescue.py : a refused state keeps its last good copy untouched and only gains closures. Nothing leaves this computer."""
import sys, json, io, os, copy, contextlib, time
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'helper')); import roads
n = bad = 0
def ok(t, c, x=''):
    global n, bad; n += 1; bad += not c; print('PASS' if c else 'FAIL', t, '' if c else str(x)[:500])
def pts(a): # encode a two point line
    def e(v):
        v = ~(v << 1) if v < 0 else v << 1; o = ''
        while v >= 32: o += chr((32 | (v & 31)) + 63); v >>= 5
        return o + chr(v + 63)
    o, p = '', (0, 0)
    for la, lo in a: la, lo = round(la * 1e5), round(lo * 1e5); o += e(la - p[0]) + e(lo - p[1]); p = (la, lo)
    return o

NOW = int(time.time()); T = NOW - 600; ENC, UENC = pts([(43.6, -116.2), (43.7, -116.3)]), pts([(40.7, -111.9), (40.8, -112.0)]); iso = datetime.fromtimestamp(T).astimezone().isoformat()
for k in ('IDAHO_KEY', 'OREGON_KEY', 'UTAH_KEY'): os.environ[k] = 'SECRETKEY'
os.environ['WAIT'] = '0'
N = {'mt': 'montana', 'id': 'idaho', 'or': 'oregon', 'ut': 'utah', 'wa': 'washington'}
WD = list(datetime.now(roads.ZoneInfo('America/Los_Angeles')).timetuple()[:6]); PS = [{'MountainPassId': i, 'MountainPassName': m, 'DateUpdated': WD, 'RoadCondition': 'Bare'} for i, m in ((11, 'Snoqualmie'), (12, 'White Pass'), (1, 'Blewett Pass'))]
def note(c, i, text):
    if c == 'wa': return {'AlertID': i, 'StateRouteId': '090', 'StartRoadwayLocation': {'MilePost': 52, 'Latitude': 47.4, 'Longitude': -121.4}, 'Priority': 'Highest', 'EventCategory': 'Closure' if 'losed' in text else 'Construction', 'HeadlineDescription': text}
    if c == 'mt': return {'geometry': {'coordinates': [-114, 46.9]}, 'properties': {'event_id': i, 'headline': 'Notice', 'location_description': 'I-90', 'report': text, 'last_update': T}}
    if c == 'or': return {'incident-id': i, 'location': {'route-id': 'I84', 'location-name': 'x', 'start-location': {'start-lat': 45.6, 'start-long': -121}}, 'headline': 'Notice', 'impact-desc': text, 'update-time': iso}
    return {'ID': i, 'RoadwayName': 'I-84' if c == 'id' else 'I-80', 'EventType': 'notice', 'Description': text, 'Latitude': 43.6 if c == 'id' else 40.7, 'Longitude': -112, 'LastUpdated': T}
class Web:
    def __init__(s, notes, roadsok=True): s.notes, s.ok, s.hits = notes, roadsok, 0
    def body(s, u):
        c = 'wa' if 'wsdot' in u else 'mt' if 'iteris' in u else 'id' if 'idaho' in u else 'or' if 'odot' in u else 'ut'; v = s.notes.get(c, [])
        if 'Mountain' in u and c == 'wa': return {'GetMountainPassConditionsResult': {'PassCondition': PS if s.ok else PS[:1]}}
        if 'HighwayAlerts' in u: return {'alerts': {'items': v}}
        if 'kml' in u: return ''.join('<Placemark><name>dry %s</name>' % k for k in ([*roads.STRETCH, *range(90000, 90300)] if s.ok else [1]))
        if 'geojson' in u: return {'features': v}
        if 'winterroads' in u: return [{'Id': i, 'RoadwayName': 'I-84', 'EncodedPolyline': ENC, 'Overall Status': 'Dry', 'LastUpdated': T} for i in range(60)] if s.ok else []
        if 'roadconditions' in u: return [{'Id': i, 'RoadwayName': 'I-80 x', 'EncodedPolyline': UENC, 'RoadCondition': 'Dry', 'LastUpdated': T} for i in range(40)] if s.ok else []
        if 'get/event' in u: return v
        if 'mountainpasses' in u: return []
        if 'Metadata' in u: return {'road-weather-items': {'road-condition-list': [{'road-cond-id': 1, 'road-cond-desc': 'Dry'}]}}
        if 'RW/Reports' in u: return {'road-weather-reports': [{'station-id': i, 'location': {'route-id': 'I84', 'start-location': {'start-lat': 45.6, 'start-long': -121}, 'end-location': {'end-lat': 45.7, 'end-long': -121.2}}, 'road-conditions': {'road-cond-id': 1}, 'entry-time': iso} for i in range(12)] if s.ok else []}
        if 'Incidents' in u: return {'incidents': v}
        raise OSError(u)
    def __call__(s, req, timeout=0):
        s.hits += 1; b = s.body(req.full_url); b = b if isinstance(b, str) else json.dumps(b); r = io.BytesIO(b.encode()); r.headers = {}; return r
roads.gas = lambda: {}; LOG = io.StringIO()
def run(web, old):
    roads.urllib.request.urlopen = web; roads.LEFT[0] = 75
    with contextlib.redirect_stdout(LOG):
        roads.REFUSED.clear(); d, b, k = roads.build(old)
        for c in roads.REFUSED: d[c] = roads.rescue(c, d[c])
        return d, b, k
half = lambda c: 'alerts' if c == 'wa' else 'events'
A = {c: [note(c, 1, 'I-90 closed by slide'), note(c, 2, 'Paving')] for c in N}; good, b, k = run(Web(A), {})
ok('a clean run reads all five states', k == 0 and all(len(good[c][half(c)]) == 2 and 'base' not in good[c] for c in N), (b, k))
old = copy.deepcopy(good); [old[c].update(got=111) for c in N]
NEW = 'Road closed, new slide'
for c in N:
    strip = lambda s: {q: v for q, v in s.items() if q not in ('base', 'egot', half(c))}
    def check(t, web, want=1):
        d, b, k = run(web, old); o = d[c]; ok('%s, %s' % (c, t), strip(o) == strip(old[c]) and o[half(c)][:2] == old[c][half(c)] and sum('new slide' in json.dumps(x) for x in o[half(c)]) == want and o['got'] == 111, (o[half(c)], b)); return d
    with_ = lambda *v: Web({**A, c: [*A[c], note(c, 3, NEW), *v]})
    check('garbled notice beside a new closure', with_(None, 5, {}, 'x'))
    if c in ('wa', 'mt', 'id', 'or', 'ut'):
        w = Web({**A, c: [note(c, 3, NEW)]}); w.ok = False; d = check('road list refused, known closure gone from the feed: both are kept', w)
        for _ in range(20): d, _, _ = run(w, d)
        ok('%s, 20 refused runs do not pile up' % c, len(d[c][half(c)]) == 3 and d[c]['base'] == 2, len(d[c][half(c)])); d2, b, k = run(Web({**A, c: [note(c, 2, 'Paving')]}), d); ok('%s, a good run replaces everything' % c, len(d2[c][half(c)]) == 1 and 'base' not in d2[c] and d2[c]['got'] > 111, d2[c][half(c)])
        w = Web({**A, c: [None, note(c, 2, 'Paving')]}); w.ok = False; d3, _, _ = run(w, d); ok('%s, an added closure that ends is taken off, the last good copy is not' % c, d3[c][half(c)] == old[c][half(c)], d3[c][half(c)])
    w = with_(None); w.ok = False; d, _, _ = run(w, {c: None}); ok('%s, no last good copy: nothing invented' % c, d[c] is None, d[c])
def down(*a, **k): raise OSError('https://x?key=SECRETKEY')
d, b, k = run(down, old); ok('everything down: all kept exactly, run stops', k == 5 and all(d[c] == old[c] for c in N), k)
ok('odd shapes of a closure are still read', all(run(Web({**A, c: [None, {**note(c, 3, NEW), **v}]}), old)[0][c]['events'][2:] for c, v in (('id', {'LastUpdated': 'x', 'StartDate': 'soon'}), ('id', {'PlannedEndDate': '2020-01-01'}), ('id', {'Description': ['Road closed']}), ('ut', {'Description': '', 'IsFullClosure': True, 'Latitude': '40.7'}), ('or', {'update-time': 5}))))
d, b, k = run(Web({**A, 'id': [None, {**note('id', 3, NEW), 'PlannedEndDate': NOW - 99}]}), old); ok('a closure already over is not added', d['id'] == old['id'])
roads.LEFT[0] = 75; t = time.time
def slow(req, timeout=0): clock[0] += 15; raise OSError('slow')
clock = [1e9 + 0]; roads.time.time = lambda: clock[0]; roads.urllib.request.urlopen = slow; roads.LEFT[0] = 75; c0 = clock[0]
with contextlib.redirect_stdout(LOG): [roads.rescue(c, old[c]) for c in N for _ in range(4)]
ok('slow states: the extra look stops after 75 seconds', clock[0] - c0 <= 90, clock[0] - c0); roads.time.time = t
base = {**note('id', 3, 'Bridge work near Exit 62'), 'IsFullClosure': False, 'PlannedEndDate': NOW + 3600}; g3, _, _ = run(Web({**A, 'id': [base]}), {}); g3['id']['got'] = 111
for nm, ch in (('becomes a full closure', {'IsFullClosure': True}),): d, _, _ = run(Web({**A, 'id': [None, {**base, **ch}]}), g3); ok('a known notice that %s with the same words is added' % nm, len(d['id']['events']) == 2 and 'Road closed' in d['id']['events'][1][3], d['id']['events'])
cb = {**base, 'Description': 'Road closed at Exit 62'}; g4, _, _ = run(Web({**A, 'id': [cb]}), {}); d, _, _ = run(Web({**A, 'id': [None, {**cb, 'PlannedEndDate': NOW + 3 * 86400}]}), g4); ok('a closure whose end moves later is added', len(d['id']['events']) == 2, d['id']['events'])
ok('no key in any message', 'SECRETKEY' not in LOG.getvalue(), LOG.getvalue()[-300:])
# the real program: saves first, looks second
import runpy, tempfile
def program(web, old, late=None):
    """Runs helper/roads.py as GitHub does, saving to a file. Returns (what was saved each time, how it ended)."""
    p = tempfile.mktemp(); open(p, 'w').write(json.dumps(old)); saves = []; ro = open; sys.argv = ['roads.py', p]
    import builtins, urllib.request as U
    U.urlopen = web if not late else late(web, saves)
    class W(io.StringIO):
        def write(s, t): ro(p, 'w', encoding='utf-8').write(t); saves.append(json.loads(ro(p, encoding='utf-8').read(), parse_constant=lambda c: 1 / 0)); return len(t)
    builtins.open = lambda f, m='r', *a, **k: W() if f == p and 'w' in m else ro(f, m, *a, **k)
    try:
        with contextlib.redirect_stdout(LOG): runpy.run_path(str(Path(__file__).parent.parent / 'helper/roads.py'), run_name='__main__')
        end = 'ok'
    except SystemExit as e: end = str(e.code)
    except BaseException as e: end = 'CRASH ' + repr(e)
    finally: builtins.open = ro
    return saves, end
w = Web({**A, 'id': [None, note('id', 3, NEW)], 'wa': [note('wa', 9, 'I-90 closed, WA new')]}); sv, end = program(w, old)
ok('program: other states are saved first, then the added closure', end == 'ok' and len(sv) == 2 and 'WA new' in json.dumps(sv[0]) and 'new slide' not in json.dumps(sv[0]) and 'new slide' in json.dumps(sv[1]['id']) and 'WA new' in json.dumps(sv[1]), (end, len(sv)))
sv, end = program(Web(A), old); ok('program: a clean run saves once', end == 'ok' and len(sv) == 1, (end, len(sv)))
for nm, x in (('half an emoji', {'Description': 'Road closed \ud83d now'}), ('NaN as its ID', {'ID': float('nan')}), ('endless number', {'LastUpdated': float('inf')})):
    sv, end = program(Web({**A, 'id': [None, {**note('id', 3, NEW), **x}], 'wa': [note('wa', 9, 'I-90 closed, WA new')]}), old); ok('program: closure with %s: everything saved and readable' % nm, end == 'ok' and len(sv) == 2 and 'losed' in json.dumps(sv[-1]['id']['events'][2:]) and 'WA new' in json.dumps(sv[-1]), (end, len(sv)))
sv, end = program(Web({**A, 'id': [*A['id'], note('id', 3, 'Slide \ud83d')]}), old); ok('program: a broken character in an accepted state no longer stops the save', end == 'ok' and len(sv) == 1, end)
w = Web({c: [None, note(c, 3, NEW)] for c in N}); w.ok = False; sv, end = program(w, old); ok('program: all five refused: added closures saved, run still reports failure', len(sv) == 1 and all('new slide' in json.dumps(sv[0][c]) for c in N) and end.startswith('Every state') and sv[0]['made'] == old['made'], (end, len(sv)))
sv, end = program(down, old); ok('program: everything down: nothing saved, reports failure', not sv and end.startswith('Every state'), (end, len(sv)))
def killer(web, saves): # the job is stopped during the extra look
    def g(req, timeout=0):
        if timeout == 15: raise KeyboardInterrupt
        return web(req, timeout)
    return g
sv, end = program(Web({**A, 'id': [None]}), old, killer); ok('program: stopped during the extra look: the first save is already done', len(sv) == 1 and sv[0]['wa']['got'] > 111, (end, len(sv)))
class Drip:
    headers = {}
    def __enter__(s): return s
    def __exit__(s, *a): pass
    def read(s): time.sleep(40)
roads.urllib.request.urlopen = lambda *a, **k: Drip(); roads.LEFT[0] = 2.5; t1 = time.time()
with contextlib.redirect_stdout(LOG): r0 = roads.rescue('id', old['id'])
ok('a server that drips is cut off on time', time.time() - t1 < 4 and r0 == old['id'], time.time() - t1)
for c in N:
    d, _, _ = run(Web({**A, c: [None, *A[c]]}), old); ok('%s: a closure already known is not added twice' % c, len(d[c][half(c)]) == 2, d[c][half(c)])
print('%d of %d passed' % (n - bad, n)); sys.exit(bool(bad))
