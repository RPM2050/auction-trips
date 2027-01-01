"""python3 tests/test_health.py : checks the one-time alert rules. Nothing leaves this computer."""
import sys, copy
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'helper'))
from health import *
n = bad = 0
def ok(t, c, x=''):
    global n, bad; n += 1; bad += not c; print('PASS' if c else 'FAIL', t, '' if c else x)
def at(h, m=10, day=8): return datetime(2027, 1, day, h, m, tzinfo=MTN).timestamp()
def feed(now, **age):
    g = lambda c: now - age.get(c, .3) * H
    R = lambda c, k: [[i, 'I-84', 'x', 'Dry', '', now - age.get(c + '_own', 2) * H, []] for i in range(k)]
    return {'made': now, 'mt': {'got': g('mt'), 'roads': [['a', 'dry']] * 76}, 'wa': {'got': g('wa'), 'passes': {k: {'t': now - age.get('wa_own', 2) * H} for k in 'abcd'}},
            'id': {'got': g('id'), 'roads': R('id', 100)}, 'or': {'got': g('or'), 'roads': R('or', 20)}, 'ut': {'got': g('ut'), 'roads': R('ut', 48)}}
HR = [6, 12, 18]; go = lambda t, **a: report(feed(t, **a), t, HR)
a, x = go(at(12)); ok('all good: quiet, lists every state', not a and all(v in x for v in NAMES.values()), x)
a, x = go(at(12), **{'or': 4}); ok('one state just failed: alert names it and what to use', a and 'Oregon' in x and 'tripcheck.com' in x and 'other states are fine' in x, x)
a, x = go(at(18), **{'or': 10}); ok('same problem at the next check: not repeated', not a and x.startswith('KNOWN'), x)
a, x = go(at(6, day=9), **{'or': 22}); ok('still broken next morning: one reminder', a and x.startswith('Still not fixed'), x)
a, x = go(at(12, day=9), **{'or': 28}); ok('and quiet again that day', not a, x)
a, x = go(at(6, day=10), **{'or': 46}); ok('over a day: points at the state key', a and 'key may need renewing' in x, x)
al = dict(mt=4, wa=4, id=4, ut=4, **{'or': 4}); a, x = go(at(12), **al); ok('everything stopped: what to open and what it means', a and 'Cloudflare' in x and '401' in x, x)
a, x = go(at(12), **{'or': 28, 'ut': 4}); ok('a new problem is announced even with an old one open', a and 'Utah' in x, x)
a, x = go(at(12), id_own=40); ok('a state resending old data is caught', a and 'Idaho' in x and 'same old data' in x, x)
d = feed(at(6)); d['mt']['roads'] = d['mt']['roads'][:3]; a, x = report(d, at(6), HR); ok('far too few roads is caught', a and 'Montana' in x, x)
d = feed(at(6)); d['ut'] = None; a, x = report(d, at(6), HR); ok('a missing state is caught', a and 'Utah: no data' in x, x)
d = feed(at(6)); d['wa']['got'] = at(6) + 9 * H; a, x = report(d, at(6), HR); ok('a time in the future is not good data', a and 'Washington' in x, x)
a, x = report(None, at(12), HR); ok('file will not open at noon: quiet', not a, x)
a, x = report(None, at(6), HR); ok('file will not open in the morning: one alert', a and 'would not open' in x, x)
c = 0
for day in range(8, 15):
    for h in HR:
        t = at(h, day=day); c += go(t, **{'or': max(.3, (t - at(9, day=8)) / H)})[0]
ok('a week-long outage: one alert and one reminder a day, 7 in all', c == 7, c)
c = 0
for h0 in range(24):
    f = at(h0, 0, day=8); hits = [1 for day in (8, 9) for h in HR if at(h, day=day) > f and go(at(h, day=day), **{'wa': max(.3, (at(h, day=day) - f) / H)})[0]]; c += bool(hits)
ok('a failure at any hour of the day is announced', c == 24, c)
print('%d of %d passed' % (n - bad, n)); sys.exit(bool(bad))
