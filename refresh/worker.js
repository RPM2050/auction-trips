// Keeps road reports fresh. Every 20 minutes Cloudflare runs this. If the road reports are older than 40 minutes, it asks GitHub to run
// the existing Road helper. It has no web address, stores nothing, and can't change the app. Its only secret is GH_TOKEN, which Rob
// enters himself in Cloudflare: a GitHub token limited to the auction-trips repository, with "Actions: read and write" and nothing else.
const REPO = 'RPM2050/auction-trips', FLOW = `https://api.github.com/repos/${REPO}/actions/workflows/roads.yml`;
const FEED = `https://raw.githubusercontent.com/${REPO}/data/roads.json`, STALE = 40 * 60, BUSY = 15 * 60, LATE = 3 * 3600;

// Never follow a redirect with the key attached
const api = (env, url, method = 'GET', body) => fetch(url, {
  redirect: 'manual', method, body: body && JSON.stringify(body), signal: AbortSignal.timeout(15000),
  headers: { Authorization: `Bearer ${env.key}`, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'pass-runner-refresh' },
});

// The age of the file and of each state inside it, in seconds. Read with patterns, not JSON.parse, to stay inside the free plan's time limit.
// Unreadable, missing or dated in the future means unknown, never fresh.
export const ages = async now => {
  const old = t => { const a = now / 1000 - t; return a < -600 ? Infinity : Math.max(0, a); };
  let text = '';
  try { const r = await fetch(FEED, { signal: AbortSignal.timeout(15000) }); if (r.ok) text = await r.text(); } catch { /* unknown */ }
  const m = text.match(/^\s*\{\s*"made"\s*:\s*(\d{10})\b/), st = {};
  for (const c of ['wa', 'mt', 'id', 'or', 'ut']) { const q = text.match(new RegExp(`"${c}"\\s*:\\s*\\{\\s*"got"\\s*:\\s*(\\d{10})\\b`)); st[c] = q ? old(+q[1]) : Infinity; }
  return { file: m ? old(+m[1]) : Infinity, st };
};
const say = a => a === Infinity ? 'unknown' : a < 5400 ? Math.round(a / 60) + ' minutes' : Math.round(a / 3600) + ' hours';

export const check = async (env, now = Date.now()) => {
  // Check the key's shape first and never print it: a key pasted with a line break would otherwise show up in an error
  const key = String(env.GH_TOKEN || '').trim();
  if (!key) throw new Error('GH_TOKEN is not set');
  if (!/^github_pat_[A-Za-z0-9_]{20,255}$/.test(key)) throw new Error('GH_TOKEN does not look like a GitHub key. Paste it again, all on one line');
  env = { key };
  const a = await ages(now), late = Object.entries(a.st).filter(([, v]) => v > LATE).map(([c, v]) => `${c} ${say(v)}`), warn = late.length ? `. PROBLEM, old inside the file: ${late.join(', ')}` : '';
  if (a.file < STALE) return `fresh: ${say(a.file)} old${warn}`;
  const r = await api(env, FLOW + '/runs?per_page=6');
  if (!r.ok) throw new Error(`GitHub refused the run list: ${r.status}`);
  const runs = (await r.json()).workflow_runs, since = q => now - Date.parse(q.created_at);
  if (runs.some(q => q.status !== 'completed' && since(q) < BUSY * 1000)) return 'a refresh is already running';
  // How many of the latest finished runs did not work? Ask less often as that grows, so a broken helper isn't hammered.
  const done = runs.filter(q => q.status === 'completed'), good = done.findIndex(q => q.conclusion === 'success'), failed = good < 0 ? done.length : good;
  // A run that worked moments ago means the public copy just hasn't caught up
  if (!failed && done[0] && since(done[0]) < STALE * 1000) return `a refresh just finished, waiting for the public copy${warn}`;
  const wait = failed >= 5 ? 4 * 3600 : failed >= 3 ? 2 * 3600 : 0;
  if (wait && since(done[0]) < wait * 1000) throw new Error(`PROBLEM: the last ${failed} refreshes failed. Next try within ${wait / 3600} hours. Reports are ${say(a.file)} old`);
  let d = await api(env, FLOW + '/dispatches', 'POST', { ref: 'main' });
  if (!d.ok) {
    // GitHub switches off quiet schedules after 60 days. Undo only that. If Rob switched it off by hand, leave it off.
    const f = await api(env, FLOW), named = f.ok ? (await f.json()).state : '', state = ['active', 'disabled_manually', 'disabled_inactivity', 'disabled_fork', 'deleted'].includes(named) ? named : 'unknown';
    if (state === 'disabled_manually') return 'switched off by hand, leaving it off';
    if (state !== 'disabled_inactivity') throw new Error(`GitHub refused the refresh: ${d.status}, helper is ${state}`);
    const on = await api(env, FLOW + '/enable', 'PUT');
    if (!on.ok) throw new Error(`Could not switch the helper back on: ${on.status}`);
    d = await api(env, FLOW + '/dispatches', 'POST', { ref: 'main' });
    if (!d.ok) throw new Error(`GitHub refused the refresh: ${d.status}`);
  }
  return `asked for a refresh: reports were ${say(a.file)} old${failed ? `. The last ${failed} failed` : ''}${warn}`;
};

export default { async scheduled(event, env) { const said = await check(env); (/PROBLEM/.test(said) ? console.error : console.log)(said); } };
