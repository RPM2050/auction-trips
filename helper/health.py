"""Is good road data really arriving from each state? Reads the public roads.json and changes nothing in the app. Needs no key.
  python3 helper/health.py last.json     last.json is its memory of what Rob was already told
Prints ALERT with what happened and what to do, or a quiet line. One alert when a state's problem starts, one reminder on each later day
until it's fixed, and never two alerts about the same state in one day. Anything it can't understand counts as a problem."""
import json, statistics, sys, time, urllib.request, zlib
from datetime import datetime
from zoneinfo import ZoneInfo

FEED = 'https://raw.githubusercontent.com/RPM2050/auction-trips/data/roads.json'
MTN, H = ZoneInfo('America/Denver'), 3600
NAMES = {'mt': 'Montana', 'wa': 'Washington', 'id': 'Idaho', 'or': 'Oregon', 'ut': 'Utah'}
SITE = {'mt': '511mt.net', 'wa': 'wsdot.com/travel/real-time', 'id': '511.idaho.gov', 'or': 'tripcheck.com', 'ut': 'udottraffic.utah.gov'}
LEAST = {'mt': 50, 'id': 40, 'or': 4, 'ut': 15}
num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
def when(t): return datetime.fromtimestamp(t, MTN).strftime('%a %b %-d, %-I:%M %p')
def winter(now): return datetime.fromtimestamp(now, MTN).month in (11, 12, 1, 2, 3, 4)

def quality(c, s, now, limit=None, least=None):
    """What is wrong with one state's data, or None. Also used by the Road helper before it accepts a download.
    limit is how many hours old the state's own report times may be."""
    limit = limit or (96 if winter(now) else 24 * 120)
    if not isinstance(s, dict): return 'missing'
    if c == 'wa':
        p = s.get('passes')
        if not isinstance(p, dict): return 'missing'
        if not isinstance(s.get('alerts'), list): return 'missing'
        for k in ('snoqualmie', 'white') if winter(now) else ():
            q = p.get(k)
            if q is None: return 'nopass'
            if not isinstance(q, dict) or not isinstance(q.get('road'), str) or not num(q.get('t')): return 'broken'
            if not q['road'].strip() and winter(now): return 'blank'
            if q['t'] > now + H: return 'clock'
            if now - q['t'] > limit * H: return 'frozen'
        return None
    if not isinstance(s.get('events'), list): return 'missing'
    rows = s.get('roads')
    if not isinstance(rows, list): return 'missing'
    good = [r for r in rows if isinstance(r, list) and len(r) >= (2 if c == 'mt' else 7) and isinstance(r[1], str)]
    if len(good) < (least or LEAST[c]): return 'thin'
    cond = [r[1] if c == 'mt' else r[3] for r in good]
    if sum(isinstance(x, str) and bool(x.strip()) for x in cond) < len(good) * .6: return 'blank'
    if c == 'mt': return None      # Montana gives no time per road. The Road helper checks the date on the state's file instead.
    t = [r[5] for r in good if num(r[5]) and r[5] > 0]
    if len(t) < len(good) * .5: return 'undated'
    mid = statistics.median(t)
    return 'clock' if mid > now + H else 'frozen' if now - mid > limit * H else None

def look(d, now):
    out = {}
    for c in NAMES:
        s = d.get(c); got = s.get('got') if isinstance(s, dict) else None
        if not isinstance(s, dict): out[c] = ('missing', 0)
        elif not num(got) or got <= 0: out[c] = ('broken', 0)
        elif got > now + 600: out[c] = ('clock', 0)
        elif now - got > 3 * H: out[c] = ('old', got)
        else:
            q = quality(c, s, now)
            if q: out[c] = (q, got)
    return out

WHY = {'missing': 'no data at all', 'nopass': 'no report for Snoqualmie or White Pass', 'broken': 'data that makes no sense', 'clock': 'a time in the future', 'thin': 'far fewer roads than normal',
       'blank': 'roads with no conditions listed', 'undated': 'roads with no report times', 'frozen': 'the same old reports over and over'}

def lost(now, mem):
    """The file would not open. That may only be this check's own connection, so never call it a full stop, and keep it apart in memory."""
    today = datetime.fromtimestamp(now, MTN).strftime('%Y-%m-%d'); mem = dict(mem) if isinstance(mem, dict) else {}; q = mem.get('net'); q = q if isinstance(q, dict) else {}
    told, twice = q.get('told') == today, bool(q.get('since')); mem['net'] = {'since': q.get('since') or int(now), 'told': today if twice else q.get('told') or ''}
    if told or not twice: return False, 'KNOWN: the road file would not open this time. Rob is told if the next check cannot open it either.', mem
    return True, 'The road data check could not open the road file twice in a row, so updates are not being watched. Look at the road line at the top of the app: green means updates are fine. If this comes back tomorrow, tell the Pass Runner chat.', mem

def decide(d, now, mem):
    """Returns (alert?, text, new memory). Memory: {state: {"since": seconds, "told": "2027-01-08"}}."""
    if d is None: return lost(now, mem)
    today = datetime.fromtimestamp(now, MTN).strftime('%Y-%m-%d')
    mem = {k: v for k, v in mem.items() if isinstance(v, dict) and k != 'net'} if isinstance(mem, dict) else {}
    told = lambda k: (mem.get(k) or {}).get('told') == today
    was = lambda k: bool((mem.get(k) or {}).get('since'))
    bad = look(d, now) if isinstance(d, dict) else {'all': ('unreadable', 0)}
    fp = mem.pop('mtlist', {}); mt = d.get('mt') if isinstance(d, dict) else None; sig = zlib.crc32(json.dumps(mt.get('roads')).encode()) if isinstance(mt, dict) else 0
    fp = fp if fp.get('sig') == sig and num(fp.get('at')) and fp['at'] <= now else {'sig': sig, 'at': int(now)}
    if 'mt' not in bad and 'all' not in bad and winter(now) and now - fp['at'] > (240 if all(isinstance(r, list) and r[1:2] == ['dry'] for r in mt['roads']) else 72) * H: bad['mt'] = ('frozen', fp['at'])
    stopped = 'all' in bad or len(bad) == len(NAMES)
    keys = ['all'] if stopped else sorted(bad)
    new = {'mtlist': fp}
    for k in {*mem, *keys, *(bad if stopped else ())} - ({'all'} if not stopped else set()):
        # A fixed problem keeps only today's date, so a state that goes in and out can't alert twice in a day
        if k in keys or k in bad: new[k] = {'since': (mem.get(k) or {}).get('since') or int(now), 'told': (mem.get(k) or {}).get('told') or ''}
        elif told(k): new[k] = {'told': today}
    if not stopped and told('all'): new['all'] = {'told': today}
    if not bad: return False, 'OK: every state sent good data. ' + '. '.join('%s %s' % (NAMES[c], when(d[c]['got'])) for c in NAMES), new
    speak = [k for k in keys if not told(k)]
    if not speak: return False, 'KNOWN: already told Rob today. ' + ', '.join('%s (%s)' % (NAMES.get(k, 'all states'), (bad.get(k) or ('stopped',))[0]) for k in keys), new
    for k in keys: new[k]['told'] = today
    if stopped:
        for k in bad: new.setdefault(k, {'since': int(now)})['told'] = today
    again = 'Still not fixed. ' if all(was(k) for k in speak) else ''
    if stopped:
        last = max([g for _, g in bad.values() if num(g)] or [0])
        return True, again + ('Road updates have stopped%s. Until they are back, call 511 or check each state site before driving. To fix: open Cloudflare, Workers, pass-runner-refresh, Logs. '
            '"refused the run list: 401" means the GitHub key expired, so make a new one. Anything else, tell the Pass Runner chat.' % (': last good data ' + when(last) if last else '')), new
    say = ['%s: %s. Use %s or 511 for that state' % (NAMES[c], 'no good data since ' + when(bad[c][1]) if bad[c][0] == 'old' else WHY[bad[c][0]], SITE[c]) for c in keys]
    fine = [NAMES[c] for c in NAMES if c not in bad]
    long = [NAMES[c] for c in keys if c in ('id', 'or', 'ut') and bad[c][0] == 'old' and now - bad[c][1] > 24 * H]
    return True, again + '. '.join(say) + '. Still good: %s.' % ', '.join(fine) + (' %s has been out over a day, so its state data key may need renewing. Tell the Pass Runner chat.' % ' and '.join(long) if long else ' Nothing for you to fix yet. It usually comes back by itself.'), new

def main(path):
    d = None; now = time.time()
    for _ in range(3):
        try:
            with urllib.request.urlopen(FEED + '?t=%d' % now, timeout=30) as r: d = json.load(r)
            break
        except Exception: time.sleep(5)
    try: mem = json.load(open(path))
    except Exception: mem = {}
    alert, text, new = decide(d, now, mem)
    with open(path, 'w') as f: json.dump(new, f)
    print(('ALERT: ' if alert else '') + text)

if __name__ == '__main__':
    try: main(sys.argv[1])
    except Exception as e:
        print('ALERT: The road data check itself failed (%s), so road updates are not being watched. Look at the road line in the app, and tell the Pass Runner chat.' % type(e).__name__)
