// 소개 페이지의 등수와 점수 검사(page.yml이 저장하기 전에 부름): node page_live_check.js
// 지도 코드가 바뀌어 떼어 온 코드가 안 돌거나, 항목의 합이 총점과 다르면 멈춤(틀린 숫자를 올리지 않게)
const fs = require('fs'), { make, APT } = require(require('path').resolve('apt/live.js'));
(async () => {
  const M = make(async f => ({ ok: true, json: async () => JSON.parse(fs.readFileSync('okjeong/' + f, 'utf8')) })), A = await M.all(), K = await M.kids(), bad = []; let n = 0, r = 0;
  const ten = v => Math.round(v * 10), ok = (all, w, s) => s === Math.round(+(all / w * 100).toFixed(6));
  for (const [name, q] of Object.entries(A)) {
    if (q.s == null) continue; n++; const o = await M.one(name); r += o.rank.length;
    if (q.I.reduce((a, i) => a + (i.p == null ? 0 : ten(i.p)), 0) !== ten(q.all) || !ok(q.all, q.w, q.s) || o.live.s !== q.s || o.rank.some(x => !/ ([1-9]|10)위$/.test(x.t))) bad.push([name, q.all, q.w, q.s, o]);
  }
  for (const [name, L] of Object.entries(K)) for (const q of L) if (q.s != null && (q.I.reduce((a, i) => a + (i[2] == null ? 0 : ten(i[1] * i[2])), 0) !== ten(q.all) || !ok(q.all, q.w, q.s))) bad.push([name, '아이', q.all, q.s]);
  /* 이번 달·1년 비교·동네(near): 화면에 나올 숫자를 원래 자료에서 따로 셈해 견줌 */
  const J = f => JSON.parse(fs.readFileSync('okjeong/' + f + '.json', 'utf8')), key = t => t.replace(/\s+/g, ''), of = (T, k) => { const e = Object.entries(T || {}).find(e => key(e[0]) === key(k)); return e && e[1]; }, F = J('fee'), P = J('pop'), D = J('deal'), Z = J('near'), num = s => +s.replace(/[^\d.]/g, ''); let m = 0, g = 0, y1 = 0;
  for (const a of APT) {
    const T = await M.near.month(a[0]), y = await M.near.yearOf(a[0]), S = await M.near.soon(a[0]), G = await M.near.dong(a[0]), p = of(P.names, a[0]), d = of(F, a[0]), k = of(D.rank, a[0]), t = Object.fromEntries(T.map(q => [q.k, q])); m += T.length; g += G ? G.L.length : 0;
    const no = [];
    if (!!p !== !!t.pop || p && num(t.pop.b) !== (p[1] ? Math.round(p[0] / 10) * 10 : p[0])) no.push('주민');
    if (p && /한 달 새/.test(t.pop.s) && num(t.pop.s) !== Math.abs(p[0] - of(P.pre, a[0]))) no.push('주민 변화');
    if (k && num(t.price.b) !== (k[0][0] ? k[0][0][0] : 0) + k[0][1][0]) no.push('거래');
    if (y) { y1 += y.old != null; if (Math.abs(num(t.fee.b) - y.now) > 1e-9 || y.old != null && Math.abs(y.now - y.old - y.diff) > 1e-6 || y.mean != null && (y.mean > Math.max(...y.L.map(q => q.v || 0)) || y.mean < Math.min(...y.L.filter(q => q.v != null).map(q => q.v)))) no.push('관리비'); }
    if (S.length > 3 || S.some((q, i) => q.m > 3000 || i && q.m < S[i - 1].m)) no.push('생길 것');
    if (G && (G.L.length !== of(Z, a[0]).length || G.L.some(q => !(q.st > 0) || q.good.length > 3))) no.push('동');
    if (no.length) bad.push([a[0], no]);
  }
  console.log('이번 달 칸', m, '개, 1년 전 관리비', y1, '곳, 동', g, '개');
  console.log('거주 점수', n, '곳, 등수', r, '개, 표에 있는 이름', APT.length, '곳, 틀린 곳', bad.length); if (bad.length || n < 80 || !r || m < 200 || g < 800) { console.log(bad); process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });
