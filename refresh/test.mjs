// node refresh/test.mjs : runs the worker against a pretend GitHub. Nothing leaves this computer.
import { check, ages } from './worker.js';
const NOW = Date.UTC(2027, 0, 8, 12), KEY = 'github_pat_' + 'A1b2'.repeat(12), env = { GH_TOKEN: KEY }; let n = 0, bad = 0;
const ok = (t, c, x = '') => { n++; if (!c) bad++; console.log(c ? 'PASS' : 'FAIL', t, c ? '' : x); };
const feed = o => '{"made":' + (NOW / 1000 - o.min * 60) + ',' + ['wa', 'mt', 'id', 'or', 'ut'].map(c => `"${c}":{"got":${NOW / 1000 - ((o.st || {})[c] ?? o.min) * 60},"x":1}`).join(',') + '}';
const world = o => { const log = []; let tries = 0; globalThis.fetch = async (u, q = {}) => {
  const m = q.method || 'GET'; if (!u.includes('raw.github')) log.push(m + ' ' + u.split('roads.yml')[1]);
  if (o.auth === undefined && u.includes('raw.github') && q.headers?.Authorization) throw new Error('token sent to the public feed');
  const R = (s, b) => new Response(s === 204 ? null : typeof b === 'string' ? b : JSON.stringify(b), { status: s });
  if (u.includes('raw.github')) { if (o.feed === 'down') throw new Error('net'); return o.feed === 404 ? R(404, '') : R(206, o.feed ?? feed(o)); }
  if (u.includes('/runs')) return o.runs === 401 ? R(401, {}) : R(200, { workflow_runs: o.runs || [] });
  if (u.endsWith('/dispatches')) { const s = [].concat(o.disp ?? 204)[tries++] ?? 204; if (JSON.parse(q.body).ref !== 'main') throw new Error('wrong branch'); return R(s, {}); }
  if (u.endsWith('/enable')) return R(o.en ?? 204, {});
  return R(200, { state: o.state || 'active' }); }; return log; };
const run = async o => { const log = world(o); let r; try { r = await check(env, NOW); } catch (e) { r = 'ERR ' + e.message; } return [r, log.join(' | ')]; };
const sent = l => (l.match(/POST \/dispatches/g) || []).length, at = m => new Date(NOW - m * 6e4).toISOString();
let r, l;
[r, l] = await run({ min: 10 }); ok('fresh reports: does nothing, no GitHub call', /^fresh/.test(r) && !l, r + l);
[r, l] = await run({ min: 39.9 }); ok('just under 40 minutes: nothing', !l);
[r, l] = await run({ min: 50 }); ok('old reports: one refresh', sent(l) === 1 && /50 minutes/.test(r), r + l);
for (const f of ['down', 404, '{"made":"x"', '<html>']) { [r, l] = await run({ feed: f }); ok('unreadable feed counts as old: ' + f, sent(l) === 1 && /unknown/.test(r), r); }
[r, l] = await run({ min: 50, runs: [{ status: 'in_progress', created_at: at(2) }] }); ok('already running: no duplicate', !sent(l), r);
[r, l] = await run({ min: 50, runs: [{ status: 'queued', created_at: at(1) }] }); ok('already waiting: no duplicate', !sent(l), r);
[r, l] = await run({ min: 50, runs: [{ status: 'queued', created_at: at(50) }] }); ok('a stuck run does not block forever', sent(l) === 1, r);
[r, l] = await run({ min: 50, runs: [{ status: 'completed', created_at: at(2) }] }); ok('a finished run does not block', sent(l) === 1, r);
[r, l] = await run({ min: 50, disp: [422], state: 'disabled_inactivity' }); ok('switched off by GitHub for quiet: back on, then one refresh', /PUT \/enable/.test(l) && sent(l) === 2 && /asked/.test(r), r + l);
[r, l] = await run({ min: 50, disp: [422], state: 'disabled_manually' }); ok('switched off by Rob: stays off', !/enable/.test(l) && /by hand/.test(r), r + l);
[r, l] = await run({ min: 50, disp: [403] }); ok('refused for another reason: fails loudly, no retry storm', /^ERR.*403/.test(r) && sent(l) === 1, r + l);
[r, l] = await run({ min: 50, runs: 401 }); ok('expired token: fails loudly, sends nothing', /^ERR.*401/.test(r) && !sent(l), r + l);
ok('error text never holds the token', !r.includes(KEY), r);
world({ min: 5 }); ok('a clock slightly behind is not negative', (await ages(NOW - 5e5)).file === 0);
const F = (n, m, c = 'failure') => Array.from({ length: n }, (_, i) => ({ status: 'completed', conclusion: c, created_at: at(m + i * 20) }));
[r, l] = await run({ min: 5, st: { or: 300 } }); ok('one state old inside a fresh file: named as a problem', /PROBLEM.*or 5 hours/.test(r), r);
[r, l] = await run({ min: 5 }); ok('all states fresh: no problem named', !/PROBLEM/.test(r), r);
[r, l] = await run({ min: 60, runs: F(2, 20) }); ok('two failures: still tries, and says so', sent(l) === 1 && /last 2 failed/.test(r), r);
[r, l] = await run({ min: 90, runs: F(3, 20) }); ok('three failures: backs off loudly', !sent(l) && /^ERR PROBLEM.*3/.test(r), r);
[r, l] = await run({ min: 300, runs: F(3, 125) }); ok('tries again after two hours', sent(l) === 1, r);
[r, l] = await run({ min: 600, runs: F(6, 130) }); ok('five or more failures: waits four hours', !sent(l), r);
[r, l] = await run({ feed: 'down', runs: F(1, 10, 'success') }); ok('feed unreadable but the helper just worked: no extra run', !sent(l), r);
[r, l] = await run({ min: -1440 }); ok('a date in the future is not fresh', sent(l) === 1, r);
{ // a whole day, GitHub's own timer working at :11 and :41
  let made = -20, n = 0; for (let t = 0; t < 1440; t++) { if (t % 60 === 11 || t % 60 === 41) made = t; if (t % 20 === 0) { const [q, g] = await run({ min: t - made }); n += sent(g); } } ok('GitHub timer healthy: no duplicate runs in a day', n === 0, n);
  let m2 = 0, worst = 0, k = 0, rs = []; for (let t = 0; t < 1440; t++) { worst = Math.max(worst, t - m2); if (t % 20 === 0) { const [q, g] = await run({ min: t - m2, runs: rs.map(z => ({ status: 'completed', conclusion: 'success', created_at: at(t - z) })) }); if (sent(g)) { k++; m2 = t + 1; rs = [t, ...rs].slice(0, 6); } } } ok('GitHub timer dead all day: never over 65 minutes old', worst <= 65 && k >= 20, [worst, k]);
  let e = 0; rs = []; for (let t = 0; t < 1440; t += 20) { const [q, g] = await run({ min: 60 + t, runs: rs.map(z => ({ status: 'completed', conclusion: 'failure', created_at: at(t - z) })) }); if (sent(g)) { e++; rs = [t, ...rs].slice(0, 6); } } ok('helper broken all day: at most 12 tries', e <= 12, e);
}
for (const k of [KEY.slice(0, 30) + '\n' + KEY.slice(30), 'ghp_abc', KEY + ' x', KEY + '\u0000']) { env.GH_TOKEN = k; [r, l] = await run({ min: 50 }); ok('badly pasted key: refused, nothing sent, never printed', /^ERR GH_TOKEN does not look/.test(r) && !l && !r.includes('A1b2') && !r.includes('abc'), r); }
env.GH_TOKEN = '  ' + KEY + '\n'; [r, l] = await run({ min: 50 }); ok('spaces around the key are fine', sent(l) === 1, r);
{ world({ min: 50 }); const f0 = globalThis.fetch; let red = []; globalThis.fetch = (u, q) => { if (u.includes('api.')) red.push(q.redirect); return f0(u, q); }; await check(env, NOW); ok('redirects are never followed with the key', red.length && red.every(v => v === 'manual'), red); }
[r, l] = await run({ min: 50, disp: [422], state: 'x\nFAKE LOG' }); ok('text from GitHub is not copied into the log', /helper is unknown/.test(r) && !/FAKE/.test(r), r);
env.GH_TOKEN = ''; [r] = await run({ min: 50 }); ok('no token: says so', /not set/.test(r), r);
console.log(`${n - bad} of ${n} passed`); process.exit(bad ? 1 : 0);
