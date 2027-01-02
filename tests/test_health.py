"""python3 tests/test_health.py : data checks, one-time alerts and the Road helper's own gate. Nothing leaves this computer."""
import sys, copy, io, contextlib, json, os, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'helper'))
import health; from health import *
import roads
n = bad = 0
def ok(t, c, x=''):
    global n, bad; n += 1; bad += not c; print('PASS' if c else 'FAIL', t, '' if c else x)
def at(h, m=10, day=8, mo=1): return datetime(2027, mo, day, h, m, tzinfo=MTN).timestamp()
def feed(now, **age):
    g = lambda c: now - age.get(c, .3) * H; w = lambda c: now - age.get(c + '_own', 4) * H
    R = lambda c, k: [[i, 'I-84', 'x', 'Dry', '', w(c), [[45, -120]], '', '', ''] for i in range(k)]
    return {'made': now, 'mt': {'got': g('mt'), 'roads': [['a', 'dry' if int(now / H / 20) % 2 else 'wet']] * 76, 'events': []}, 'wa': {'got': g('wa'), 'alerts': [], 'passes': {k: {'t': w('wa'), 'road': 'Bare', 'rules': []} for k in ('snoqualmie', 'white', 'blewett', 'manastash')}},
            'id': {'got': g('id'), 'roads': R('id', 100), 'events': []}, 'or': {'got': g('or'), 'roads': R('or', 20), 'events': []}, 'ut': {'got': g('ut'), 'roads': R('ut', 48), 'events': []}}
T = at(12); a, x, m = decide(feed(T), T, {}); ok('all good: quiet, lists every state, empty memory', not a and all(v in x for v in NAMES.values()) and set(m) == {'mtlist'}, (x, m))
# data that is wrong must never be OK and never crash
def spoil(t, f):
    d = feed(T); f(d); a, x, _ = decide(d, T, {}); ok('caught: ' + t, a and 'every state' not in x, x)
for c in NAMES:
    for v in (None, 'text', [], {}, 5, {'got': 'x'}, {'got': T}, {'got': None, 'roads': [], 'passes': {}}): spoil('%s is %r' % (c, v), lambda d: d.__setitem__(c, v))
def setp(k, **v): return lambda d: d['wa']['passes'][k].update(v)
spoil('Snoqualmie 5 days old, Blewett fresh', setp('snoqualmie', t=T - 120 * H)); spoil('White missing', lambda d: d['wa']['passes'].pop('white')); spoil('Snoqualmie blank', setp('snoqualmie', road=' ')); spoil('pass time is text', setp('white', t='x')); spoil('pass is null', lambda d: d['wa']['passes'].update(white=None)); spoil('pass dated tomorrow', setp('white', t=T + 30 * H))
for c in ('id', 'or', 'ut'):
    spoil(c + ': all but one road old', lambda d: [r.__setitem__(5, T - 216 * H) for r in d[c]['roads'][1:]]); spoil(c + ': conditions blank', lambda d: [r.__setitem__(3, '') for r in d[c]['roads']])
    spoil(c + ': no times', lambda d: [r.__setitem__(5, 0) for r in d[c]['roads']]); spoil(c + ': times in the future', lambda d: [r.__setitem__(5, T + 50 * H) for r in d[c]['roads']]); spoil(c + ': mostly null rows', lambda d: d[c].update(roads=[None] * 90 + d[c]['roads'][:3]))
spoil('Montana short', lambda d: d['mt'].update(roads=d['mt']['roads'][:9])); spoil('Montana blank', lambda d: d['mt'].update(roads=[['a', '']] * 76))
d = feed(T); d['id']['roads'][0] = None; d['id']['roads'][1] = ['x']; a, x, _ = decide(d, T, {}); ok('one or two junk rows among many are not a false alarm', not a, x)
for v in ({}, [], 'x', 7): a, x, _ = decide(v, T, {}); ok('whole file is %r: alert' % (v,), a and 'stopped' in x, x)
# telling him once
def days(f, hours, start=8, stop=15, late=0, skip=()):
    mem, out = {}, []
    for day in range(start, stop):
        for h in hours:
            if (day, h) in skip: continue
            t = at(h, 10 + late, day); a, x, mem = decide(f(t), t, mem); mem = json.loads(json.dumps(mem)); out.append((day, h, a, x))
    return out
HR = [6, 12, 18]; al = lambda o: [(d, h) for d, h, a, _ in o if a]
gone = lambda c, s: (lambda t: feed(t, **{c: max(.3, (t - s) / H)}))
o = days(gone('or', at(9)), HR); ok('one state out all week: first check after it starts, then once a day', al(o) == [(8, 18)] + [(k, 6) for k in range(9, 15)], al(o)); ok('names the state, the site and what is still good', 'tripcheck.com' in o[2][3] and 'Still good: Montana' in o[2][3], o[2][3]); ok('later ones say it is still not fixed', o[3][3].startswith('ALERT') is False and 'Still not fixed' in o[3][3], o[3][3]); ok('after a day it points at the key', 'key may need renewing' in o[6][3], o[6][3])
ok('undated trouble is told at the next check, not the next morning', al(days(lambda t: feed(t) if t < at(7) else {**feed(t), 'ut': None}, HR, 8, 9)) == [(8, 12)])
ok('a skipped check does not hide it', al(days(gone('or', at(8)), HR, 8, 10, skip={(8, 12)})) == [(8, 18), (9, 6)])
for late in (0, 5, 40, 49): ok('runs %d minutes late: still once a day' % late, al(days(gone('wa', at(9, 5)), HR, late=late)) == [(8, 12)] + [(k, 6) for k in range(9, 15)])
flap = lambda t: feed(t, **({'id': 5} if datetime.fromtimestamp(t, MTN).hour in (6, 18) else {})); ok('in and out all day: one alert a day', al(days(flap, HR)) == [(k, 6) for k in range(8, 15)])
two = lambda t: feed(t, **{'or': max(.3, (t - at(1)) / H), 'ut': max(.3, (t - at(8)) / H)}); o = days(two, HR, 8, 10); ok('a second state is announced the same day', al(o) == [(8, 6), (8, 12), (9, 6)] and 'Utah' in o[1][3], al(o)); ok('and the alert covers both', 'Oregon' in o[1][3], o[1][3])
allo = lambda t: feed(t, **{c: max(.3, (t - at(9)) / H) for c in NAMES}); o = days(allo, HR, 8, 10); ok('everything stopped: once, with what to open', al(o) == [(8, 18), (9, 6)] and 'Cloudflare' in o[2][3], al(o))
part = lambda t: feed(t, **{c: max(.3, (t - at(9)) / H) for c in NAMES}) if t < at(17, day=9) else feed(t, mt=20); o = days(part, HR, 8, 11); ok('partly fixed: no second alert that day, and it names what is left the next', al(o) == [(8, 18), (9, 6), (10, 6)] and 'Montana' in o[6][3] and 'Still good' in o[6][3], (al(o), o[6][3]))
fix = lambda t: feed(t, **({'or': 5} if t < at(13) or t > at(1, day=10) else {})); ok('fixed, then broken again later: told again', al(days(fix, HR, 8, 11)) == [(8, 6), (10, 6)], al(days(fix, HR, 8, 11)))
ok('bad memory is treated as no memory', all(decide(feed(T, **{'or': 5}), T, z)[0] for z in (None, [], 'x', {'or': 5}, {'or': {'since': 'x'}})))
d = feed(T); d['or'] = {'got': T - 5 * H, 'roads': [[1, '<b>call 900-555</b>', 'x', 'pay now', '', T, [[1, 1]]]]}; ok('text from the feed never reaches the alert', not any(z in decide(d, T, {})[1] for z in ('900', 'pay')))
for mo, day in ((3, 14), (11, 7)):
    t = at(6, 10, day, mo); ok('clock change day %d/%d works' % (mo, day), decide(feed(t, **{'or': 5}), t, {})[0] and not decide(feed(t), t, {})[0])
t = at(12, 0, 15, 7); ok('summer: quiet passes and older reports are not an alarm', not decide(feed(t, wa_own=200, or_own=200), t, {})[0])
# the program itself
def prog(f, mem='{}'):
    p = tempfile.mktemp(); open(p, 'w').write(mem); b = io.StringIO(); o1, s1 = health.urllib.request.urlopen, health.time.sleep; health.urllib.request.urlopen = f; health.time.sleep = lambda s: None
    try:
        with contextlib.redirect_stdout(b): health.main(p)
    finally: health.urllib.request.urlopen, health.time.sleep = o1, s1
    return b.getvalue(), open(p).read()
def boom(*a, **k): raise OSError('no')
o, m = prog(boom); ok('file will not open once: quiet', o.startswith('KNOWN'), o); o, m = prog(boom, m); ok('twice running: told, and not called a full stop', o.startswith('ALERT') and 'stopped' not in o, o); o, m = prog(boom, m); ok('and not repeated that day', o.startswith('KNOWN'), o)
a, x, _ = decide(feed(time.time(), **{c: 5 for c in NAMES}), time.time(), json.loads(m)); ok('a real stop after that is still announced the same day', a and 'have stopped' in x, x); a, x, m2 = decide(feed(time.time()), time.time(), json.loads(m)); ok('and a good check clears it', 'net' not in m2, m2)
f0 = feed(at(6)); still = lambda t: {**feed(t), 'mt': {**feed(t)['mt'], 'roads': [['a', 'icy']] * 76}}; ok('all dry for 3 days is normal', not al(days(lambda t: {**feed(t), 'mt': {**feed(t)['mt'], 'roads': [['a', 'dry']] * 76}}, HR))); ok('Montana sending the same list for 3 days is caught', al(days(still, HR))[:1] == [(11, 12)], al(days(still, HR)))
chg = lambda t: {**feed(t), 'mt': {**feed(t)['mt'], 'roads': [['a', 'dry' if int(t / H / 30) % 2 else 'wet']] * 76}}; ok('a changing Montana list is fine', not al(days(chg, HR)))
spoil('Washington closures missing', lambda d: d['wa'].pop('alerts')); spoil('Oregon events missing', lambda d: d['or'].pop('events'))
t0 = at(12, 0, 15, 7); z = feed(t0, wa_own=24 * 55, or_own=24 * 30); z['or']['roads'] = z['or']['roads'][:5]; ok('quiet summer day: no false alarm', not decide(z, t0, {})[0], decide(z, t0, {})[1])
o, m = prog(lambda *a, **k: io.BytesIO(json.dumps(feed(time.time())).encode())); ok('good feed through the real program', o.startswith('OK'), o)
# the Road helper refuses bad downloads and keeps the old copy and old time
g = feed(time.time()); old = {c: {**g[c], 'got': 111} for c in NAMES}; keep = {c: getattr(roads, k) for c, k in (('wa', 'washington'), ('mt', 'montana'), ('id', 'idaho'), ('or', 'oregon'), ('ut', 'utah'))}
def build(**ch):
    for c, k in (('wa', 'washington'), ('mt', 'montana'), ('id', 'idaho'), ('or', 'oregon'), ('ut', 'utah')):
        v = {z: y for z, y in ch.get(c, g[c]).items() if z != 'got'}; setattr(roads, k, lambda v=v: v)
    roads.gas = lambda: {}; return roads.build(old)
d, b, k = build(); ok('helper: good downloads are all accepted', k == 0 and all(d[c]['got'] > 1e9 for c in NAMES), b)
NOW = time.time(); CL = lambda *a: [9, 'I-84', 'closures', 'I-84 closed, all lanes', NOW, 0, 0, 45, -120, True]
def st(c, **v): z = copy.deepcopy(g[c]); z.pop('got'); z.update(v); return z
# closures always get through, whatever is wrong with the roads
for c in ('id', 'or', 'ut'):
    for nm, f in (('8 days old', lambda r: r.__setitem__(5, NOW - 192 * H)), ('blank', lambda r: r.__setitem__(3, '')), ('undated', lambda r: r.__setitem__(5, 0))):
        z = st(c); [f(r) for r in z['roads']]; z['events'] = [CL()]; d, b, k = build(**{c: z}); ok('helper: %s roads %s, a new closure still gets in' % (c, nm), CL()[3] in [e[3] for e in d[c]['events']] and d[c]['got'] == 111 and len(d[c]['roads']) == len(old[c]['roads']) and d[c]['roads'][0][3] == 'Dry' and d[c]['egot'] > 1e9 and k == 0, b)
    z = st(c); [r.__setitem__(3, '') for r in z['roads']]; z['roads'][4][8] = 'Road closed'; d, b, k = build(**{c: z}); ok('helper: %s blank list with one closed road keeps the closed one, as a road and a notice' % c, any('closed' in str(r[7:]) for r in d[c]['roads']) and any('closed' in e[3] for e in d[c]['events']), d[c]['events'])
    z = st(c); z.pop('roads'); z['failed'] = {'roads': 'down'}; z['events'] = [CL()]; d, b, k = build(**{c: z}); ok('helper: %s road list down, closure still gets in' % c, d[c]['events'] == [CL()] and d[c]['got'] == 111, b)
    z = st(c); z.pop('events'); z['failed'] = {'events': 'down'}; d, b, k = build(**{c: z}); ok('helper: %s closures down: state is not called up to date' % c, d[c]['got'] == 111 and d[c]['roads'] == g[c]['roads'], b)
# Washington through its real reader, with a pretend website
D = lambda h=1: list(datetime.fromtimestamp(NOW - h * H, ZoneInfo('America/Los_Angeles')).timetuple()[:6])
def wsdot(passes, alerts=True):
    A = {'alerts': {'items': [{'AlertID': 1, 'StateRouteId': '090', 'StartRoadwayLocation': {'MilePost': 50, 'Latitude': 47.4, 'Longitude': -121.4}, 'Priority': 'Highest', 'EventCategory': 'Closure', 'HeadlineDescription': 'I-90 closed both directions'}, {'AlertID': 2, 'StateRouteId': '090', 'StartRoadwayLocation': {'MilePost': 51}, 'Priority': None, 'EndTime': 5}]}}
    def get(u, head=None):
        v = passes if 'Mountain' in u else alerts
        if v is False: raise OSError('down')
        return json.dumps({'GetMountainPassConditionsResult': {'PassCondition': v}} if 'Mountain' in u else A), None
    roads.get = get; build(); roads.washington = keep['wa']; return roads.build(old)
P = lambda i, n, road='Bare', rule='No restrictions', t=None, **k: {'MountainPassId': i, 'MountainPassName': n, 'DateUpdated': D() if t is None else t, 'RoadCondition': road, 'RestrictionOne': {'TravelDirection': 'Eastbound', 'RestrictionText': rule}, **k}
S, W, B = P(11, 'Snoqualmie Pass I-90'), P(12, 'White Pass US 12'), P(1, 'Blewett Pass US 97'); SH = lambda d: any('closed both' in a[5] for a in d['wa']['alerts'])
d, b, k = wsdot([S, W, B]); ok('Washington: a normal download is taken whole', d['wa']['got'] > 1e9 and SH(d) and not b and set(d['wa']['passes']) >= {'snoqualmie', 'white', 'blewett'}, b)
d, b, k = wsdot([S, P(12, 'White Pass US 12', '', 'Pass closed'), B]); ok('a blank pass that says closed is kept', d['wa']['passes']['white']['rules'][0][1] == 'Pass closed' and d['wa']['got'] > 1e9 and SH(d), (d['wa']['passes'].get('white'), b))
d, b, k = wsdot([S, P(12, 'White Pass US 12', 'Closed for the season', t=D(24 * 20)), B]); ok('a closed pass not updated for 20 days is kept', 'Closed' in d['wa']['passes']['white']['road'], b)
d, b, k = wsdot([S, P(12, 'White Pass US 12', ''), B]); ok('a blank pass keeps its last good report and its old time', d['wa']['passes']['white']['road'] == 'Bare' and d['wa']['passes']['white']['t'] < NOW - 3 * H and SH(d), b)
for nm, ps in (('White missing', [S, B]), ('Blewett undated', [S, W, P(1, 'Blewett Pass', t=[])]), ('Blewett date is text', [S, W, P(1, 'Blewett Pass', t='x')]), ('a null pass', [S, W, None]), ('pass file down', False), ('no passes', [])):
    d, b, k = wsdot(ps); ok('%s: the new closure still gets in' % nm, SH(d) and k == 0, b)
ok('pass file down: not called up to date', d['wa']['got'] == 111 and wsdot(False)[0]['wa']['got'] == 111)
d, b, k = wsdot([S, W, B], alerts=False); ok('closures file down: not called up to date, new passes used', d['wa']['got'] == 111 and d['wa']['passes']['snoqualmie']['t'] > NOW - 2 * H, b)
o6 = st('or'); o6['roads'] = o6['roads'][:6]; d, b, k = build(**{'or': o6}); ok('helper: six Oregon reports on a quiet day are accepted', d['or']['got'] > 1e9 and not b, b)
for nm in ('washington', 'montana', 'idaho', 'oregon', 'utah'): setattr(roads, nm, lambda: {'failed': {'x': 'down'}})
d, b, k = roads.build(old); ok('everything down: all five counted, old copies kept', k == 5 and all(d[c]['got'] == 111 for c in NAMES), (k, b))
def die(): raise RuntimeError('odd')
roads.idaho = die; d, b, k = roads.build(old); ok('a crash in one state is contained', d['id'] == old['id'] and k == 5, b)
# one odd item never costs the rest, through each state's real reader
import re as _re
def pts(a): # encode a two point line
    def e(v):
        v = ~(v << 1) if v < 0 else v << 1; o = ''
        while v >= 32: o += chr((32 | (v & 31)) + 63); v >>= 5
        return o + chr(v + 63)
    o, p = '', (0, 0)
    for la, lo in a: la, lo = round(la * 1e5), round(lo * 1e5); o += e(la - p[0]) + e(lo - p[1]); p = (la, lo)
    return o
T0 = int(NOW) - 600; ENC = pts([(43.6, -116.2), (43.7, -116.3)]); UENC = pts([(40.7, -111.9), (40.8, -112.0)]); iso = datetime.fromtimestamp(T0).astimezone().isoformat()
def server(odd_ev, odd_rd):
    def get(u, head=None):
        if 'mdt_conditions' in u: return ''.join('<Placemark><name>dry %s</name>' % k for k in [*roads.STRETCH, *range(90000, 90300)]), None
        if 'icons.events' in u: return json.dumps({'features': [{'geometry': {'coordinates': [-114, 46.9]}, 'properties': {'event_id': 1, 'headline': 'Closure', 'location_description': 'I-90', 'report': 'NEWCLOSURE'}}, *odd_ev]}), None
        if 'winterroads' in u: return json.dumps([{'Id': i, 'RoadwayName': 'I-84', 'LocationDescription': 'x', 'EncodedPolyline': ENC, 'Overall Status': 'Dry', 'LastUpdated': T0} for i in range(60)] + odd_rd), None
        if 'roadconditions' in u: return json.dumps([{'Id': i, 'RoadwayName': 'I-80 x', 'EncodedPolyline': UENC, 'RoadCondition': 'Dry', 'LastUpdated': T0} for i in range(40)] + odd_rd), None
        if 'get/event' in u: return json.dumps([{'ID': 1, 'RoadwayName': 'I-84' if 'idaho' in u else 'I-80', 'EventType': 'closures', 'Description': 'NEWCLOSURE', 'Latitude': 43.6 if 'idaho' in u else 40.7, 'Longitude': -112, 'LastUpdated': T0}] + odd_ev), None
        if 'mountainpasses' in u: return '[]', None
        if 'Metadata' in u: return json.dumps({'road-weather-items': {'road-condition-list': [{'road-cond-id': 1, 'road-cond-desc': 'Dry'}]}}), None
        loc = {'route-id': 'I84', 'location-name': 'x', 'start-location': {'start-lat': 45.6, 'start-long': -121}, 'end-location': {'end-lat': 45.7, 'end-long': -121.2}}
        if 'RW/Reports' in u: return json.dumps({'road-weather-reports': [{'station-id': i, 'location': loc, 'road-conditions': {'road-cond-id': 1}, 'entry-time': iso} for i in range(12)] + odd_rd}), None
        if 'Incidents' in u: return json.dumps({'incidents': [{'incident-id': 1, 'location': loc, 'headline': 'Closed', 'impact-desc': 'NEWCLOSURE', 'update-time': iso}] + odd_ev}), None
        raise OSError(u)
    return get
for k in ('IDAHO_KEY', 'OREGON_KEY', 'UTAH_KEY'): os.environ[k] = 'x'
for nm, c in (('montana', 'mt'), ('idaho', 'id'), ('oregon', 'or'), ('utah', 'ut')):
    for what, oe, od in (('clean', [], []), ('odd notices', [None, 5, {}, {'Latitude': 'x', 'RoadwayName': 'I-84'}][:3], []), ('odd roads', [], [None, 7, 'x'])):
        roads.get = server(oe, od)
        with contextlib.redirect_stdout(io.StringIO()): v = keep[c]()
        n0 = len(v.get('roads') or []); ok('%s reader, %s: new closure in, all good roads in' % (nm, what), 'failed' not in v and 'NEWCLOSURE' in str(v['events']) and n0 == {'mt': len(roads.STRETCH), 'id': 60, 'or': 12, 'ut': 40}[c], (v.get('failed'), n0))
# repeated runs
z = st('id'); [r.__setitem__(3, '') for r in z['roads']]; z['roads'][4][8] = 'Road closed'; z.pop('events'); z['failed'] = {'events': 'down'}; cur = old
roads.time.time = lambda t=NOW: t
for _ in range(30):
    roads.idaho = lambda: copy.deepcopy(z); d, b, good = roads.merge('id', copy.deepcopy(z), cur['id'], NOW); cur = {**cur, 'id': d}
ok('30 refused runs: one notice, not 30', sum(str(e[0]).startswith('road-') for e in cur['id']['events']) == 1, len(cur['id']['events']))
z2 = st('id'); z2.pop('events'); z2['failed'] = {'events': 'down'}; d, b, good = roads.merge('id', z2, cur['id'], NOW); ok('roads good again: the old closed notice is gone', not any(str(e[0]).startswith('road-') for e in d['events']) and not any('closed' in str(r) for r in d['roads']) and d['rgot'] == int(NOW) and d['got'] == 111, d['events'])
z3 = st('id'); z3['roads'] = z3['roads'][:1]; d, b, good = roads.merge('id', z3, {**g['id'], 'got': NOW - 3600}, NOW); ok('one road out of 100: the last full list is kept', len(d['roads']) == 100 and not good, b); d, b, good = roads.merge('id', z3, {**g['id'], 'got': NOW - 50 * H}, NOW); ok('but a shorter list that lasts two days is accepted', len(d['roads']) == 1 and good, b)
ok('lane closed is not road closed', not roads.shuts('Left lane closed') and not roads.shuts('Shoulder closed') and roads.shuts('All lanes closed') and roads.shuts('Right lane open, road closed ahead') and roads.shuts('Pass closed') and roads.shuts('Chains required'))
# an odd item that IS the closure: read it, or keep the last copy and say so
roads.time.time = time.time if False else (lambda t=NOW: t)
def both_runs(c, first, second):
    """Two runs of one state's real reader against the pretend server."""
    o = None
    for sv in (first, second):
        roads.get = sv
        with contextlib.redirect_stdout(io.StringIO()): o, b, good = roads.merge(c, keep[c](), o, NOW)
    return o, b, good
def one(c, **v):
    """The pretend server, with its one closure notice changed."""
    def get(u, head=None):
        t, z = server([], [])(u); d = json.loads(t) if t[:1] in '[{' else t
        if c == 'mt' and 'icons.events' in u: d['features'][0]['properties'].update(v.get('p', {})); d['features'][0].update(v.get('top', {}))
        elif 'get/event' in u: d[0].update(v)
        elif 'Incidents' in u: d['incidents'][0].update(v)
        return (json.dumps(d) if not isinstance(d, str) else d), z
    return get
CASES = {'id': [dict(LastUpdated='2027-01-01T05:00:00'), dict(StartDate='soon'), dict(PlannedEndDate='later'), dict(Description=['NEWCLOSURE', 'x']), dict(EventType={'a': 'closures'}), dict(Latitude='43.6')],
         'ut': [dict(LastUpdated='x'), dict(PlannedEndDate=[]), dict(Description={'a': 'NEWCLOSURE'}), dict(Latitude='40.7')],
         'or': [{'update-time': 5}, {'impact-desc': ['NEWCLOSURE']}, {'comments': {'a': 1}}, {'schedule': {'project-schedule': {'end-date-time': 'x'}}}],
         'mt': [dict(p=dict(last_update='noon')), dict(p=dict(report=['NEWCLOSURE'])), dict(p=dict(headline=None))]}
for c, vs in CASES.items():
    for v in vs:
        o, b, good = both_runs(c, one(c, **v), one(c, **v)); ok('%s closure with an odd field is still read: %s' % (c, v), 'NEWCLOSURE' in str(o['events']) and good, (b, o['events']))
WRECK = {'id': dict(Latitude={'x': 1}), 'ut': dict(RoadwayName='I-80', Latitude=[1]), 'or': dict(location='I84'), 'mt': dict(top=dict(geometry=None))}
for c, v in WRECK.items():
    o, b, good = both_runs(c, server([], []), one(c, **v)); ok('%s closure that truly cannot be read: last copy kept, not called up to date' % c, 'NEWCLOSURE' in str(o['events']) and not good, (good, b, o['events']))
# five good notices beside the wrecked one
def mixed(c, bad1):
    def get(u, head=None):
        t, z = server([], [])(u)
        if 'get/event' not in u: return t, z
        d = json.loads(t); g5 = [{**d[0], 'ID': 50 + k, 'Description': 'Roadwork'} for k in range(5)]; return json.dumps((d if not bad1 else [{**d[0], 'RoadwayName': {'I-84': 1} if c == 'x' else d[0]['RoadwayName'], 'PlannedEndDate': 0, 'IsFullClosure': True, 'EventType': 'closures', 'ID': 1, 'Latitude': 43.6 if c == 'id' else 40.7, 'Longitude': 10 ** 400}]) + g5), z
    return get
for c in ('id', 'ut'):
    o, b, good = both_runs(c, mixed(c, 0), mixed(c, 1)); ok('%s wrecked closure beside five good notices: kept and flagged' % c, 'NEWCLOSURE' in str(o['events']) and len(o['events']) == 6 and not good and 'may be a closure' in str(b), (good, b, len(o['events'])))
o, b, good = both_runs('id', server([], []), server([None, {}], [None])); ok('junk with nothing in it does not hold the state back', good, b)
for c in ('id', 'ut'):
    o, b, good = both_runs(c, server([], []), one(c, Latitude=None, Longitude=None)); ok('%s closure arrives with no place: last copy kept and flagged' % c, 'NEWCLOSURE' in str(o['events']) and not good, (good, b))
    o, b, good = both_runs(c, server([{'ID': 77, 'RoadwayName': 'I-84, I-80', 'Description': 'sign', 'Latitude': None}], []), server([{'ID': 77, 'RoadwayName': 'I-84, I-80', 'Description': 'sign', 'Latitude': None}], [])); ok('%s minor notice with no place does not hold the state back' % c, good, b)
# closed road rows with odd fields
def rows(**v):
    def get(u, head=None):
        t, z = server([], [])(u)
        if 'winterroads' not in u: return t, z
        d = json.loads(t); [x.update(v) for x in d[:5]]; return json.dumps(d), z
    return get
for v in ({'Overall Status': 'Closed', 'LastUpdated': 'this morning'}, {'Overall Status': ['Closed', 'Ice']}, {'Overall Status': 'Closed', 'RoadwayName': ['I-84']}):
    o, b, good = both_runs('id', server([], []), rows(**v)); ok('Idaho closed rows kept: %s' % v, sum('Closed' in str(x[3]) for x in o['roads']) == 5 and len(o['roads']) == 60 and good, (b, o['roads'][0]))
w0 = {'alerts': {'items': [{'AlertID': 1, 'StateRouteId': '090', 'StartRoadwayLocation': 'x', 'HeadlineDescription': 'I-90 closed'}] * 1}}
o1, k1 = old, None; d, b, k = wsdot([S, W, B]); first = d
roads.get = lambda u, head=None: (json.dumps({'GetMountainPassConditionsResult': {'PassCondition': [S, W, B]}} if 'Mountain' in u else w0), None)
with contextlib.redirect_stdout(io.StringIO()): o, b, good = roads.merge('wa', keep['wa'](), first['wa'], NOW)
ok('Washington: its only alert cannot be read: last one kept, not called up to date', any('closed both' in a[5] for a in o['alerts']) and not good, b)
# wording
for t in ('Closed Drifting on shoulder', 'Closed due to avalanche. Detour: use exit 31 ramp', 'Roadway closed, shoulder work', 'I-90 closed, use exit 12 ramp to detour', 'All eastbound lanes closed, including ramps', 'Freeway closed. Left lane blocked by crash', 'Eastbound closed, westbound one lane', '3 lanes blocked', 'Impassable, shoulder drifting', 'Travel not advised, right lane drifting', 'Closed', 'Road closed', 'Chains required'): ok('full closure wording: ' + t, roads.shuts(t))
for t in ('Left lane closed', 'Right shoulder closed', 'Shoulders are closed', 'On-ramp closed', 'Exit 12 closed', 'Single lane blocked', 'Dry', 'No restrictions'): ok('minor wording: ' + t, not roads.shuts(t))
# K3, K4
z = st('id'); [r.__setitem__(5, NOW - 192 * H) for r in z['roads']]; z['roads'][4][3] = 'Closed'; o, b, good = roads.merge('id', z, {**g['id'], 'got': NOW - 30 * H}, NOW); mk = [e for e in o['events'] if str(e[0]).startswith('road-')]
ok('a refused list with a closed road posts a dated notice', len(mk) == 1 and mk[0][3].startswith('Reported '), mk)
z = st('id'); z.pop('roads'); z['failed'] = {'roads': 'down'}; o, b, good = roads.merge('id', z, o, NOW); ok('the next run has no road list: the notice stays', len([e for e in o['events'] if str(e[0]).startswith('road-')]) == 1, o['events'])
o, b, good = roads.merge('id', z, o, NOW); ok('and does not pile up', len([e for e in o['events'] if str(e[0]).startswith('road-')]) == 1); o, b, good = roads.merge('id', st('id'), o, NOW); ok('a good list clears it', not [e for e in o['events'] if str(e[0]).startswith('road-')] and good)
pv = {**copy.deepcopy(g['wa'])}; pv['passes']['white'].update(t=int(NOW - 144 * H), road='Bare'); nw = st('wa'); nw['passes']['white'] = {'t': 0, 'road': 'Pass closed', 'rules': []}; o, b, good = roads.merge('wa', nw, pv, NOW); ok('a newly closed pass with no date does not borrow an old open date', o['passes']['white']['t'] == int(NOW), o['passes']['white'])
o, b, good = roads.merge('wa', copy.deepcopy(nw), o, NOW + 9000); ok('and keeps the first time it was seen closed', o['passes']['white']['t'] == int(NOW), o['passes']['white'])
real = json.load(open(Path(__file__).parent / 'fixtures/real.json')); ok('real saved reports pass the checks', all(quality(c, real['roads'][c], real['roads']['made']) is None for c in NAMES), [quality(c, real['roads'][c], real['roads']['made']) for c in NAMES])
print('%d of %d passed' % (n - bad, n)); sys.exit(bool(bad))
