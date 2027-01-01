// Keeps road reports fresh. Every 20 minutes Cloudflare runs this. If the road reports are older than 25 minutes, it asks GitHub to run
// the existing Road helper. It has no web address, stores nothing, and can't change the app. Its only secret is GH_TOKEN, which Rob
// enters himself in Cloudflare: a GitHub token limited to the auction-trips repository, with "Actions: read and write" and nothing else.
const REPO = 'RPM2050/auction-trips', FLOW = `https://api.github.com/repos/${REPO}/actions/workflows/roads.yml`;
const FEED = `https://raw.githubusercontent.com/${REPO}/data/roads.json`, STALE = 25 * 60, BUSY = 15 * 60;

const api = (env, url, method = 'GET', body) => fetch(url, {
  method, body: body && JSON.stringify(body), signal: AbortSignal.timeout(15000),
  headers: { Authorization: `Bearer ${env.GH_TOKEN}`, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'pass-runner-refresh' },
});

// Age in seconds. Only the first bytes are needed, because the file starts with the time it was made. Unknown counts as old.
export const age = async now => {
  try {
    const r = await fetch(FEED, { headers: { Range: 'bytes=0-99' }, signal: AbortSignal.timeout(15000) });
    if (!r.ok) return Infinity;
    const m = (await r.text()).match(/^\s*\{\s*"made"\s*:\s*(\d{10})\b/);
    return m ? Math.max(0, now / 1000 - m[1]) : Infinity;
  } catch { return Infinity; }
};

export const check = async (env, now = Date.now()) => {
  if (!env.GH_TOKEN) throw new Error('GH_TOKEN is not set');
  const old = await age(now);
  if (old < STALE) return `fresh: ${Math.round(old / 60)} minutes old`;
  const r = await api(env, FLOW + '/runs?per_page=3');
  if (!r.ok) throw new Error(`GitHub refused the run list: ${r.status}`);
  const going = (await r.json()).workflow_runs.find(q => q.status !== 'completed' && now - Date.parse(q.created_at) < BUSY * 1000);
  if (going) return 'a refresh is already running';
  let d = await api(env, FLOW + '/dispatches', 'POST', { ref: 'main' });
  if (!d.ok) {
    // GitHub switches off quiet schedules after 60 days. Undo only that. If Rob switched it off by hand, leave it off.
    const f = await api(env, FLOW), state = f.ok ? (await f.json()).state : 'unknown';
    if (state === 'disabled_manually') return 'switched off by hand, leaving it off';
    if (state !== 'disabled_inactivity') throw new Error(`GitHub refused the refresh: ${d.status}, helper is ${state}`);
    const on = await api(env, FLOW + '/enable', 'PUT');
    if (!on.ok) throw new Error(`Could not switch the helper back on: ${on.status}`);
    d = await api(env, FLOW + '/dispatches', 'POST', { ref: 'main' });
    if (!d.ok) throw new Error(`GitHub refused the refresh: ${d.status}`);
  }
  return `asked for a refresh: reports were ${old === Infinity ? 'unreadable' : Math.round(old / 60) + ' minutes old'}`;
};

export default { async scheduled(event, env) { console.log(await check(env)); } };
