// 날마다 바뀐 점수 적기(page.yml이 새벽 06:25와 지도를 게시한 때 부름): node score_log.js → okjeong/score.json
// 2026-12-27 사용자: 점수에 쓰는 자료를 매일 새벽 새로 받고, 바뀐 만큼 다시 계산해서 무엇이 달라졌는지 보여 주기
// - 지난번 자료(ref 커밋)와 오늘 자료를 '지금의 셈법'으로 함께 계산해, 달라진 칸만 단지마다 적음 → 배점이나 셈법을 고쳐서 바뀐 점수는 안 들어감
// - 견주는 것: 가게·학원(kid) · 단지 정보(info) · 관리비(fee) · 주민 나이대(pop) · 하루하루 먹는 건물 나이 · 지도에 적는 역(문 연 역)과 광역버스 노선(live의 facts)
// - 받는 법(kid.py·info.py)을 고친 뒤 처음 받은 값은 세상이 바뀐 것이 아니므로 세지 않음(자료 안의 지문 v가 다르면 오늘 값을 양쪽에 씀). 새로 생긴 단지도 세지 않음
// - 화면은 최근 30일만 더해 보여 주므로(live/block.html의 moved) KEEP일이 지난 줄은 지움. 옛 기록은 git에 남음
// score.json = { from 견주기 시작한 날, at 마지막으로 견준 날, t 그때(ms), ref 그때의 커밋, log: { 단지: [[날짜, 0 지금 | 1 앞날, 총점 차이, [[칸, 달라진 점수, 앞, 뒤]…]]…] } }
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const OUT = 'okjeong/score.json', KEEP = 62, now = Date.now(), git = (...a) => execFileSync('git', a, { encoding: 'utf8', maxBuffer: 1 << 28 });
const ymd = t => new Date(t + 324e5).toISOString().slice(0, 10).replace(/-/g, ''), read = f => fs.readFileSync(f, 'utf8'), ten = v => Math.round(v * 10);
(async () => {
  const S = fs.existsSync(OUT) ? JSON.parse(read(OUT)) : {}, head = git('rev-parse', 'HEAD').trim(), day = ymd(now);
  const save = (from, log) => fs.writeFileSync(OUT, JSON.stringify({ from, at: day, t: now, ref: head, log }));
  if (!S.ref) { save(day, {}); return console.log('처음이라 오늘 자료를 견줄 바탕으로 적음'); }
  try { git('cat-file', '-e', S.ref + '^{commit}'); } catch { git('fetch', '-q', '--depth=1', 'origin', S.ref); }
  const was = f => git('show', `${S.ref}:${f}`), NEW = f => JSON.parse(read('okjeong/' + f)), OLD = {};
  for (const f of ['kid.json', 'info.json', 'fee.json', 'pop.json']) {
    const o = JSON.parse(was('okjeong/' + f)), q = NEW(f), v = (d, k) => f === 'kid.json' ? (d.v || {})[k] : d.v, other = (a, b) => a && b && a !== b;   // 지문이 아직 없던 자료(2026-12-27 전)는 받는 법이 같았으므로 셈
    if (f === 'kid.json') { for (const k of ['h', 'k', 'c', 'd', 'a', 's']) if (other(v(o, k), v(q, k))) { o[k] = q[k]; console.log('받는 법이 바뀌어 이번은 세지 않음: kid', k); } }
    OLD[f] = f === 'info.json' && other(v(o), v(q)) ? (console.log('받는 법이 바뀌어 이번은 세지 않음: info'), q) : o;
  }
  /* 지난번 지도에 적혀 있던 역과 버스 노선 */
  const T = fs.mkdtempSync(path.join(os.tmpdir(), 'live')), real = Date.now, get = pick => async f => ({ ok: true, json: async () => JSON.parse(JSON.stringify(pick(f))) }); let facts;
  try { fs.writeFileSync(T + '/live.js', was('apt/live.js')); facts = require(T + '/live.js').make(get(NEW)).live.facts; } catch (e) { console.log('지난번 지도의 역·버스를 못 읽음', e.message); }
  const { make } = require(path.resolve('apt/live.js')), run = async (t, pick, F) => { Date.now = () => t; try { const M = make(get(f => f === 'score.json' ? {} : pick(f)), F); return [M, await M.all(), await M.next()]; } finally { Date.now = real; } };
  const [, ...O] = await run(S.t, f => OLD[f] || NEW(f), facts && JSON.parse(JSON.stringify(facts))), [M, ...Q] = await run(now, NEW), log = {}, cut = ymd(now - KEEP * 864e5); let c = 0;
  for (const [n, L] of Object.entries(S.log)) { const K = L.filter(r => r[0] > cut && Q[1][n]); if (K.length) log[n] = K; }
  for (const k of [0, 1]) for (const [n, q] of Object.entries(Q[k])) { const o = O[k][n]; if (!o || o.s == null || q.s == null) continue; const [d, L] = M.live.diff(o, q);
    if (!L.length) continue; if (L.reduce((x, l) => x + ten(l[1]), 0) !== ten(d) || /undefined|NaN/.test(JSON.stringify(L))) throw new Error(`${n}: 칸의 합이 총점 차이와 다름 ${d} ${JSON.stringify(L)}`);
    (log[n] = log[n] || []).push([day, k, d, L]); c++; if (c <= 40) console.log(n, k ? M.live.FY + '년' : '지금', d, JSON.stringify(L)); }
  save(S.from, log); console.log(`${ymd(S.t)} → ${day}: 달라진 점수 ${c}개, 남긴 단지 ${Object.keys(log).length}곳`);
})().catch(e => { console.error(e); process.exit(1); });
