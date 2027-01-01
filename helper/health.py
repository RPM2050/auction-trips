"""Is the road data really arriving? Reads the public roads.json and checks every state by itself. It changes nothing and needs no key.
  python3 helper/health.py 6 12 18     the hours (Montana time) this check runs each day
Prints ALERT with what happened and what to do, or OK. It keeps no memory: a problem is announced by the first check after it starts,
then once each morning while it lasts, so the same problem is never repeated all day."""
import json, sys, time, urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

FEED = 'https://raw.githubusercontent.com/RPM2050/auction-trips/data/roads.json'
MTN, LATE, FROZEN, H = ZoneInfo('America/Denver'), 3, 36, 3600
NAMES = {'mt': 'Montana', 'wa': 'Washington', 'id': 'Idaho', 'or': 'Oregon', 'ut': 'Utah'}
SITE = {'mt': '511mt.net', 'wa': 'wsdot.com/travel/real-time', 'id': '511.idaho.gov', 'or': 'tripcheck.com', 'ut': 'udottraffic.utah.gov'}
LEAST = {'mt': 50, 'wa': 2, 'id': 20, 'or': 5, 'ut': 10}

def when(t): return datetime.fromtimestamp(t, MTN).strftime('%a %b %-d, %-I:%M %p')

def look(d, now):
    """One row a state: (code, problem or None, when the problem became a problem, last good time)."""
    out = []
    for c in NAMES:
        s = d.get(c) or {}; got = s.get('got') or 0
        rows = s.get('passes' if c == 'wa' else 'roads') or []
        own = [p.get('t', 0) for p in rows.values()] if isinstance(rows, dict) else [r[5] for r in rows if len(r) > 5 and isinstance(r[5], (int, float))]
        own = max([t for t in own if t and t <= now + H] or [0])
        if not got: out.append((c, 'missing', 0, 0))
        elif got > now + 600: out.append((c, 'clock', 0, 0))
        elif now - got > LATE * H: out.append((c, 'old', got + LATE * H, got))
        elif len(rows) < LEAST[c]: out.append((c, 'thin', 0, got))
        elif own and now - own > FROZEN * H: out.append((c, 'frozen', own + FROZEN * H, own))
        else: out.append((c, None, 0, got))
    return out

def before(now, hours):
    """When the check before this one ran."""
    n = datetime.fromtimestamp(now, MTN); t = [datetime(n.year, n.month, n.day, h, tzinfo=MTN) + timedelta(days=k) for k in (-1, 0) for h in hours]
    past = [x.timestamp() for x in t if x.timestamp() < now - 45 * 60]
    return max(past) if past else 0

def report(d, now, hours):
    if d is None:
        st, bad = [], [('all', 'unreachable', 0, 0)]
    else:
        st = look(d, now); bad = [q for q in st if q[1]]
    if not bad: return False, 'OK: every state sent good data. ' + '. '.join('%s %s' % (NAMES[c], when(g)) for c, _, _, g in st)
    morning = datetime.fromtimestamp(now, MTN).hour <= min(hours) + 1
    # A problem with no start time can't be dated, so it waits for the morning check, or the first check after the file was made
    fresh = [q for q in bad if (q[2] and q[2] > before(now, hours))]
    undated = [q for q in bad if not q[2]]
    stopped = d is None or all(q[1] in ('old', 'missing') for q in st)
    # Can't read the file at all: it may only be this check's own connection, so say it once, in the morning. The app shows it right away.
    if d is None and not morning: return False, 'COULD NOT CHECK: the road file did not open. Reported in the morning if it still does not.'
    if not fresh and not morning: return False, 'KNOWN: still not fixed, already reported. ' + ', '.join('%s (%s)' % (NAMES.get(c, 'all'), p) for c, p, _, _ in bad) + ('. Undated: reported each morning' if undated else '')
    again = '' if fresh else 'The road file would not open. ' if d is None else 'Still not fixed. '
    if stopped:
        last = max([g for *_, g in bad] or [0])
        return True, (again + 'Road updates have stopped%s. Until they are back, call 511 or check each state site before driving. To fix: open Cloudflare, Workers, pass-runner-refresh, Logs. '
                      '"refused the run list: 401" means the GitHub key expired, so make a new one. "last refreshes failed" means the helper is broken, so tell the Pass Runner chat.' % (': last good data ' + when(last) if last else ''))
    say = []
    for c, p, _, g in bad:
        why = {'old': 'no good data since %s' % when(g) if g else '', 'missing': 'no data at all', 'thin': 'far fewer roads than normal', 'frozen': 'sending the same old data since %s' % when(g) if g else '', 'clock': 'a time in the future'}[p]
        say.append('%s: %s. Use %s or 511 for that state' % (NAMES[c], why, SITE[c]))
    long = [NAMES[c] for c, p, _, g in bad if p == 'old' and now - g > 24 * H and c in ('id', 'or', 'ut')]
    return True, again + '. '.join(say) + '. The other states are fine.' + (' %s has been out over a day, so its state data key may need renewing. Tell the Pass Runner chat.' % ' and '.join(long) if long else ' Nothing for you to fix yet; it usually comes back by itself.')

if __name__ == '__main__':
    hours = sorted({int(x) for x in sys.argv[1:]} or {6, 12, 18}); d = None
    for i in range(3):
        try:
            with urllib.request.urlopen(FEED + '?t=%d' % time.time(), timeout=30) as r: d = json.load(r)
            break
        except Exception: time.sleep(5)
    alert, text = report(d if isinstance(d, dict) else None, time.time(), hours)
    print(('ALERT: ' if alert else '') + text)
