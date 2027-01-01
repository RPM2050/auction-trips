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
    return {'made': now, 'mt': {'got': g('mt'), 'roads': [['a', 'dry']] * 76, 'events': []}, 'wa': {'got': g('wa'), 'alerts': [], 'passes': {k: {'t': w('wa'), 'road': 'Bare', 'rules': []} for k in ('snoqualmie', 'white', 'blewett', 'manastash')}},
            'id': {'got': g('id'), 'roads': R('id', 100), 'events': []}, 'or': {'got': g('or'), 'roads': R('or', 20), 'events': []}, 'ut': {'got': g('ut'), 'roads': R('ut', 48), 'events': []}}
T = at(12); a, x, m = decide(feed(T), T, {}); ok('all good: quiet, lists every state, empty memory', not a and all(v in x for v in NAMES.values()) and m == {}, (x, m))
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
for v in ({}, [], 'x', None, 7): a, x, _ = decide(v, T, {}); ok('whole file is %r: alert' % (v,), a and 'stopped' in x, x)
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
o, m = prog(boom); ok('feed will not open: one alert, remembered', o.startswith('ALERT') and 'told' in m, o); o, m = prog(boom, m); ok('and not repeated that day', o.startswith('KNOWN'), o)
o, m = prog(lambda *a, **k: io.BytesIO(json.dumps(feed(time.time())).encode())); ok('good feed through the real program', o.startswith('OK'), o)
# the Road helper refuses bad downloads and keeps the old copy and old time
g = feed(time.time()); old = {c: {**g[c], 'got': 111} for c in NAMES}; keep = {c: getattr(roads, k) for c, k in (('wa', 'washington'), ('mt', 'montana'), ('id', 'idaho'), ('or', 'oregon'), ('ut', 'utah'))}
def build(**ch):
    for c, k in (('wa', 'washington'), ('mt', 'montana'), ('id', 'idaho'), ('or', 'oregon'), ('ut', 'utah')):
        v = {z: y for z, y in ch.get(c, g[c]).items() if z != 'got'}; setattr(roads, k, lambda v=v: v)
    roads.gas = lambda: {}; return roads.build(old)
d, b, k = build(); ok('helper: good downloads are all accepted', k == 0 and all(d[c]['got'] > 1e9 for c in NAMES), b)
w = copy.deepcopy(g['wa']); [p.update(t=time.time() - 61 * 24 * H, road='') for p in w['passes'].values()]; i = copy.deepcopy(g['id']); i['roads'] = [i['roads'][0][:3] + ['', '', time.time() - 216 * H, [[1, 1]]]]
d, b, k = build(wa=w, id=i); ok('helper: old blank passes and a single blank road are refused, old time kept', k == 2 and d['wa']['got'] == 111 and d['id']['got'] == 111 and d['mt']['got'] > 1e9, b)
real = json.load(open(Path(__file__).parent / 'fixtures/real.json')); ok('real saved reports pass the checks', all(quality(c, real['roads'][c], real['roads']['made']) is None for c in NAMES), [quality(c, real['roads'][c], real['roads']['made']) for c in NAMES])
print('%d of %d passed' % (n - bad, n)); sys.exit(bool(bad))
