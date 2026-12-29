// 순위의 오르내림에 쓸 옛 순위 만들기(page.yml이 새벽 06:25와 자료가 바뀐 때 부름): node rank_log.js → okjeong/rank.json
// 2026-12-28 사용자: 모든 순위의 등락을 화살표와 숫자로, 까닭과 함께. 한 달 전과 견주고, 그만큼 없으면 가장 오래된 자료와
// - 옛 자료(이 저장소의 git 기록에 남은 json)를 '지금의 셈법'(apt/live.js = 지도의 순위 코드)으로 다시 매김 → 순위 매기는 법을 고쳐서 바뀐 것은 안 들어감. 지금 순위와 ▲▼는 화면이 셈(rank/block.html moved)
// - 순위마다 쓰는 파일이 달라서 견줄 날도 순위마다: BACK일 전 자료. 그때 자료에 지금 있는 단지나 칸이 많이 비어 있으면(SAME) 채워진 첫 자료까지 앞으로 당김(지도를 넓혀서 순위가 바뀐 것을 오르내림으로 세지 않게)
// - 학교 숫자는 json이 아니라 지도 안에 들어 있어(한 해에 한 번) 바뀔 때마다 그때의 목록을 sch_log.json에 적어 두고 견줌
// rank.json = { at, n: [이름…], t: { 열쇠: { d, L: [[이름 번호, 견줄 값, 더 자세한 값, 숫자 글, 점수가 바뀐 까닭]…], M, x: 그때 지도에 없던 아파트(견줄 때 뺌) } } }
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const OUT = 'okjeong/rank.json', LOG = '.github/scripts/sch_log.json', BACK = 30, SAME = 0.9, real = Date.now, now = real(), DAY = 864e5, git = (...a) => execFileSync('git', a, { encoding: 'utf8', maxBuffer: 1 << 28, stdio: ['ignore', 'pipe', 'pipe'] });
const ymd = t => new Date(t + 324e5).toISOString().slice(0, 10).replace(/-/g, ''), NEW = f => JSON.parse(fs.readFileSync('okjeong/' + f, 'utf8'));
/* 순위마다 쓰는 파일. ':' 뒤 = 그 순위가 보는 칸만(안 적으면 모든 칸) → 나중에 생긴 다른 칸 때문에 견줄 날이 늦어지지 않게 */
const LIVE = ['kid', 'info', 'fee:area', 'pop', 'south'], USE = { home: LIVE, fut: LIVE, live: ['kid', 'info:sc,n', 'pop', 'kinder'], deal: ['deal:0', 'fee:hh', 'info:n'], top: ['deal'], worth: [...LIVE, 'deal'], fee: ['fee:area,cm,ty'], park: ['info:pk,n', 'fee:hh'], ev: ['info:ev,n', 'fee:hh'], south: ['south:0,1,4'], built: ['info:use,n'], kid: ['pop'], age: ['pop'], snear: ['info:sc'] }, TURN = { 'info:ev,n': Date.UTC(2026, 11, 29, 3, 16) }, CARED = Date.UTC(2026, 11, 27, 14, 12), FILES = ['deal', 'fee', 'info', 'pop', 'kid', 'kinder', 'daycare', 'south'];
const useOf = k => USE[k] || (/^k/.test(k) ? ['kinder'] : /^d(tch|room|year|many)$/.test(k) ? ['daycare'] : null);   // null = 학교(지도 안의 숫자). 새 순위를 만들면 USE에 한 줄(없으면 학교처럼 목록을 적어 둠)
/* TURN = 자료를 받는 곳이 바뀐 때(그 앞과는 견주지 않음). 충전기: K-apt 신고 값 → 한국환경공단 등록 수(2026-12-29 12:15). 안 두면 '2.2대 → 7.5대, 68계단'처럼 세상이 바뀐 것처럼 나옴(2026-12-29 점검). CARED = 돌봄센터 자리를 바로잡은 때(12/27 23:11). 그 앞 자료는 지금 자리로 셈('돌봄센터 0점 → 10점, 40계단'이 새로 생긴 것이 아니라 자리를 고친 것이었음) */
/* 견줄 만한 자료인가: 지금 채워진 칸이 그때도 SAME만큼은 채워져 있는지 */
const count = L => { const c = { '': L.length }; for (const v of L) if (v && typeof v === 'object') for (const k in v) if (v[k] != null && v[k] !== '') c[k] = (c[k] || 0) + 1; return c; };
const rows = { deal: d => [Object.values(d.rank || {})], fee: d => [Object.values(d)], info: d => [Object.values(d.names || {})], pop: d => [Object.values(d.ages || {}).map(() => 1)], kinder: d => [d.k || []], daycare: d => [d.c || []], south: d => [Object.values(d)], kid: d => [(d.k || []).map(() => 1)] };
const NOTE = new Set(['rk', 'po', 'pn', 'pm', 'pt', 'ph', 'pg', 'pr', 'near', 'pick', 'note', 'pre', 'st2', 'tel', 'bus', 'bld', 'rent']);   // 순위에 안 쓰거나 달마다 있고 없는 칸
const fits = (f, o, F) => { try { const A = rows[f](o), B = rows[f](NEW(f + '.json')); return B.every((b, i) => { const x = count(A[i]), y = count(b); return Object.keys(y).every(k => (F ? k && !F.includes(k) : NOTE.has(k)) || y[k] < 5 || (x[k] || 0) >= y[k] * SAME); }); } catch { return false; } };
const SH = {}, key = t => t.replace(/\s+/g, '');
(async () => {
  if (git('rev-parse', '--is-shallow-repository').trim() === 'true') git('fetch', '-q', '--filter=blob:none', '--unshallow', 'origin');   // 커밋 목록만. 파일은 git show가 그때그때 받음
  const H = {}, from = {}; for (const f of FILES) H[f] = git('log', '--format=%H %ct', '--', `okjeong/${f}.json`).trim().split('\n').filter(Boolean).map(l => l.split(' ')).map(([h, t]) => [h, t * 1000]).reverse();   // 오래된 것부터
  for (const u of new Set([...Object.values(USE).flat(), 'kinder', 'daycare'])) {
    const [f, k] = u.split(':'); let i = Math.max(0, H[f].findLastIndex(e => e[1] <= now - BACK * DAY)); while (i < H[f].length - 1 && !fits(f, show(f, H[f][i][0]), k && k.split(','))) i++; from[u] = H[f].length ? Math.max(H[f][i][1], now - BACK * DAY) : now; if (TURN[u]) from[u] = Math.max(from[u], TURN[u]); console.log(u, '기록', H[f].length, '개, 견줄 수 있는 때', new Date(from[u] + 324e5).toISOString().slice(0, 16));
  }
  function show(f, h) { return SH[f + h] = SH[f + h] || JSON.parse(git('show', `${h}:okjeong/${f}.json`)); }
  const asOf = (f, t) => { const e = H[f].filter(e => e[1] <= t).pop() || H[f][0]; if (!e) return NEW(f + '.json'); const o = JSON.parse(JSON.stringify(show(f, e[0]))), q = NEW(f + '.json'); if (f === 'kid') for (const k of ['h', 'k', 'c', 'd', 'a', 's']) if (o[k] == null || (o.v || {})[k] !== (q.v || {})[k]) o[k] = q[k]; if (f === 'kid' && t < CARED) o.d = q.d; return o; };   // 받는 법이 달라진 것(지문 v)은 세상이 바뀐 것이 아니라 지금 값을 씀(score_log.js와 같음)
  const { make } = require(path.resolve('apt/live.js')), run = pick => make(async f => { const n = f.replace(/^.*\//, ''); if (n === 'score.json' || n === 'rank.json') return { ok: true, json: async () => ({}) }; return { ok: fs.existsSync('okjeong/' + n), json: async () => JSON.parse(JSON.stringify(pick(n))) }; }), at = async (t, f) => { Date.now = () => t; try { return await f(); } finally { Date.now = real; } };
  const M = run(NEW), slots = M.rank.slots(), N = [], id = n => { const i = N.indexOf(n); return i < 0 ? N.push(n) - 1 : i; }, T = {}, G = new Map(), sch = {}; let c = 0;
  const pack = L => L && L.map(r => r[4] ? [id(r[0]), ...r.slice(1)] : r[2] ? [id(r[0]), r[1], r[2], r[3]] : [id(r[0]), r[1], 0, r[3]]);
  for (const s of slots) { const u = useOf(s.k); if (!u) { const b = await M.rank.snap(s.k, s.o); sch[b.key] = b.L; continue; } const t = Math.max(...u.map(f => from[f])); if (!G.has(t)) G.set(t, []); G.get(t).push(s); }
  for (const [t, L] of G) { const old = {}, O = run(n => { const f = n.replace('.json', ''); return FILES.includes(f) ? old[f] = old[f] || asOf(f, t) : NEW(n); });
    const names = d => Object.keys(d.names), here = new Set(names(NEW('info.json')).map(key)), was = new Set(names(asOf('info', t)).map(key)), fresh = names(NEW('info.json')).filter(n => !was.has(key(n)));   // 그때 지도에 없던 아파트
    await at(t, async () => { for (const { k, o } of L) { const b = await O.rank.snap(k, o), apt = !/^(kin|day)/.test(useOf(k)[0]), had = r => !apt || here.has(key(r[0])); T[b.key] = { d: ymd(t), L: b.L.filter(had), ...(b.M ? { M: b.M.filter(had) } : {}), ...(apt && fresh.length ? { x: fresh } : {}), k, o }; c += b.L.length; } });
    /* 점수가 바뀐 까닭: 가장 크게 바뀐 칸 하나(총점이 바뀐 쪽과 같은 쪽에서) */
    for (const k of ['home', 'fut', 'live']) if (L.some(s => s.k === k)) {
      const [A, B] = k === 'home' ? [await at(t, () => O.live.all()), await M.live.all()] : k === 'fut' ? [await at(t, () => O.live.next()), await M.live.next()] : [await at(t, () => O.kids()), await M.kids()];
      for (const e of Object.values(T)) if (e.k === k) for (const r of [...e.L, ...(e.M || [])]) { let a = A[r[0]], b = B[r[0]]; if (k === 'live') { a = a && a[e.o.who]; b = b && b[e.o.who]; } if (!a || !b) continue;
        const L = k === 'live' ? b.I.map(i => { const j = a.I.find(j => j[0] === i[0]), p = Math.round((i[1] * i[2] - (j ? j[1] * j[2] : 0)) * 10) / 10, x = v => (Math.round(v * 10) / 10) + '점'; return [i[0], p, j ? x(j[1] * j[2]) : '', x(i[1] * i[2])]; }) : M.live.diff(a, b)[1].filter(l => !/다시 맞추기|만점으로/.test(l[0])), d = (k === 'live' ? b.all - a.all : b.v - a.v), top = L.filter(l => l[1] && Math.sign(l[1]) === Math.sign(d)).sort((x, y) => Math.abs(y[1]) - Math.abs(x[1]))[0];
        if (top) r[4] = `${top[0].replace(/^\S*[^\w가-힣\s(]\S*\s/u, '')} ${top[2] && top[3] && top[2] !== top[3] ? `${top[2]} → ${top[3]}` : `${top[1] > 0 ? '+' : '−'}${Math.abs(top[1])}점`}`; }
    } }
  for (const e of Object.values(T)) { e.L = pack(e.L); if (e.M) e.M = pack(e.M); if (e.x) e.x = e.x.map(id); delete e.k; delete e.o; }
  /* 학교 순위: 숫자가 바뀐 날의 목록만 쌓아 두고, BACK일 전(없으면 가장 오래된) 것과 견줌 */
  const S = fs.existsSync(LOG) ? JSON.parse(fs.readFileSync(LOG, 'utf8')) : [], last = S[S.length - 1]; if (!last || JSON.stringify(last.L) !== JSON.stringify(sch)) { if (last && last.d === ymd(now)) S.pop(); S.push({ d: ymd(now), L: sch }); }
  const cut = ymd(now - BACK * DAY), i = Math.max(0, S.findLastIndex(e => e.d <= cut)), keep = S.slice(i); fs.writeFileSync(LOG, '[' + keep.map(e => JSON.stringify(e)).join(',\n') + ']\n');
  for (const k of Object.keys(sch)) if (keep[0].L[k]) T[k] = { d: keep[0].d <= cut ? cut : keep[0].d, L: pack(keep[0].L[k]) };
  const txt = JSON.stringify({ at: ymd(now), n: N, t: T }); if (/undefined|NaN/.test(txt)) throw new Error('빈 값이 있음'); fs.writeFileSync(OUT, txt + '\n'); console.log('순위', Object.keys(T).length, '가지,', c, '줄,', Math.round(txt.length / 1024), 'KB');
  const days = {}; for (const [k, e] of Object.entries(T)) (days[e.d] = days[e.d] || []).push(k.split('|')[0]); for (const d in days) console.log('견줄 날', d, [...new Set(days[d])].join(' '));
})().catch(e => { console.error(e); process.exit(1); });
