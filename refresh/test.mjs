// node refresh/test.mjs : runs the worker against a pretend GitHub. Nothing leaves this computer.
import { check, age } from './worker.js';
const NOW = Date.UTC(2027, 0, 8, 12), env = { GH_TOKEN: 'test' }; let n = 0, bad = 0;
const ok = (t, c, x = '') => { n++; if (!c) bad++; console.log(c ? 'PASS' : 'FAIL', t, c ? '' : x); };
const world = o => { const log = []; let tries = 0; globalThis.fetch = async (u, q = {}) => {
  const m = q.method || 'GET'; if (!u.includes('raw.github')) log.push(m + ' ' + u.split('roads.yml')[1]);
  if (o.auth === undefined && u.includes('raw.github') && q.headers.Authorization) throw new Error('token sent to the public feed');
  const R = (s, b) => new Response(s === 204 ? null : typeof b === 'string' ? b : JSON.stringify(b), { status: s });
  if (u.includes('raw.github')) { if (o.feed === 'down') throw new Error('net'); return o.feed === 404 ? R(404, '') : R(206, o.feed ?? `{"made":${NOW / 1000 - o.min * 60},"wa":{"got":17988`); }
  if (u.includes('/runs')) return o.runs === 401 ? R(401, {}) : R(200, { workflow_runs: o.runs || [] });
  if (u.endsWith('/dispatches')) { const s = [].concat(o.disp ?? 204)[tries++] ?? 204; if (JSON.parse(q.body).ref !== 'main') throw new Error('wrong branch'); return R(s, {}); }
  if (u.endsWith('/enable')) return R(o.en ?? 204, {});
  return R(200, { state: o.state || 'active' }); }; return log; };
const run = async o => { const log = world(o); let r; try { r = await check(env, NOW); } catch (e) { r = 'ERR ' + e.message; } return [r, log.join(' | ')]; };
const sent = l => (l.match(/POST \/dispatches/g) || []).length, at = m => new Date(NOW - m * 6e4).toISOString();
let r, l;
[r, l] = await run({ min: 10 }); ok('fresh reports: does nothing, no GitHub call', /^fresh/.test(r) && !l, r + l);
[r, l] = await run({ min: 24.9 }); ok('just under 25 minutes: nothing', !l);
[r, l] = await run({ min: 40 }); ok('old reports: one refresh', sent(l) === 1 && /40 minutes/.test(r), r + l);
for (const f of ['down', 404, '{"made":"x"', '<html>']) { [r, l] = await run({ feed: f }); ok('unreadable feed counts as old: ' + f, sent(l) === 1 && /unreadable/.test(r), r); }
[r, l] = await run({ min: 40, runs: [{ status: 'in_progress', created_at: at(2) }] }); ok('already running: no duplicate', !sent(l), r);
[r, l] = await run({ min: 40, runs: [{ status: 'queued', created_at: at(1) }] }); ok('already waiting: no duplicate', !sent(l), r);
[r, l] = await run({ min: 40, runs: [{ status: 'queued', created_at: at(50) }] }); ok('a stuck run does not block forever', sent(l) === 1, r);
[r, l] = await run({ min: 40, runs: [{ status: 'completed', created_at: at(2) }] }); ok('a finished run does not block', sent(l) === 1, r);
[r, l] = await run({ min: 40, disp: [422], state: 'disabled_inactivity' }); ok('switched off by GitHub for quiet: back on, then one refresh', /PUT \/enable/.test(l) && sent(l) === 2 && /asked/.test(r), r + l);
[r, l] = await run({ min: 40, disp: [422], state: 'disabled_manually' }); ok('switched off by Rob: stays off', !/enable/.test(l) && /by hand/.test(r), r + l);
[r, l] = await run({ min: 40, disp: [403] }); ok('refused for another reason: fails loudly, no retry storm', /^ERR.*403/.test(r) && sent(l) === 1, r + l);
[r, l] = await run({ min: 40, runs: 401 }); ok('expired token: fails loudly, sends nothing', /^ERR.*401/.test(r) && !sent(l), r + l);
ok('error text never holds the token', !/test/.test(r.replace('pretest', '')), r);
world({ min: 5 }); ok('a clock slightly behind is not negative', await age(NOW - 6e5) === 0);
env.GH_TOKEN = ''; [r] = await run({ min: 40 }); ok('no token: says so', /not set/.test(r), r);
console.log(`${n - bad} of ${n} passed`); process.exit(bad ? 1 : 0);
