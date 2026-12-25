// 소개 페이지의 등수와 점수 검사(page.yml이 저장하기 전에 부름): node page_live_check.js
// 지도 코드가 바뀌어 떼어 온 코드가 안 돌거나, 항목의 합이 총점과 다르면 멈춤(틀린 숫자를 올리지 않게)
const fs = require('fs'), { make, APT } = require(require('path').resolve('apt/live.js'));
(async () => {
  const M = make(async f => ({ ok: true, json: async () => JSON.parse(fs.readFileSync('okjeong/' + f, 'utf8')) })), A = await M.all(), K = await M.kids(), bad = []; let n = 0, r = 0;
  const ten = v => Math.round(v * 10), ok = (all, w, s) => s === Math.round(+(all / w * 100).toFixed(6));
  for (const [name, q] of Object.entries(A)) {
    if (q.s == null) continue; n++; const o = await M.one(name); r += o.rank.length;
    if (q.I.reduce((a, i) => a + (i.p == null ? 0 : ten(i.p)), 0) !== ten(q.all) || !ok(q.all, q.w, q.s) || o.live.s !== q.s || o.rank.some(x => !x.soft && !/ ([1-9]|10)위$/.test(x.t)) || o.rank.some(x => x.soft) && o.rank.length > 1) bad.push([name, q.all, q.w, q.s, o]);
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
  /* '이런 분께'·인구 한 줄·가성비(fit): 글에 적힌 숫자를 원래 자료에서 따로 셈해 견줌 */
  const I = J('info').names, U = {}; let f = 0, h = 0, w = 0, none = [];
  for (const sc of [0, 1, 2, 3]) { let was = 0; for (const r of await M.rank.rank('worth', { sc })) { w++; const q = A[r.name], t = of(D.rank, r.name)[2].filter(t => t[3] >= 3).sort((x, y) => y[3] - x[3] || y[2] - x[2])[0], s = t[1] && t[1] < t[0] * 1.9 ? t[1] : t[0] * 1.31, u = Math.round(t[2] / s * 3.3058), lo = [70, 60, 50, 0][sc], hi = [100, 69, 59, 49][sc]; U[key(r.name)] = u; if (num(r.v.replace(/<.*?>|1평당/g, '')) !== u || u < was || q.s < lo || q.s > hi || !r.sub.includes(`거주 점수 ${q.s}점`)) bad.push([r.name, '가성비', r.v, u]); was = u; } }
  for (const name of Object.keys(A)) {
    const L = await M.fit.good(name), p = await M.fit.pop(name), i = of(I, name) || {}, a = of(P.ages, name), say = t => (L.find(q => q.who === t) || {}).say, no = []; f += L.length; if (!L.length) none.push(name);
    const eq = (t, v) => { const s = say(t); if (s && !v(s)) no.push(t + ': ' + s); };
    eq('주차 걱정을 덜고 싶은 분', s => s.includes((i.pk / i.n).toFixed(2) + '대')); eq('큰 단지를 좋아하는 분', s => num(s) === i.n); eq('전철로 다니는 분', s => { const t = i.st2 || i.st; return s === `${t[0]}까지 약 ${t[1].toFixed(1)}km` && !t[2]; }); eq('집값을 아끼고 싶은 분', s => num(s.split('(')[1].replace('1평당', '')) === U[key(name)]); eq('서울로 버스를 타고 다니는 분', s => +/버스 (\d+)개/.exec(s)[1] === A[name].x.day); eq('가게와 병원이 가까워야 하는 분', s => +/의원 (\d+)곳/.exec(s)[1] === A[name].x.c[1]);
    eq('관리비를 아끼고 싶은 분', s => { const d = of(F, name), T = (d.ty || []).reduce((x, t) => x + t[0] * t[2], 0) || d.area, v = num(s.replace('1평당', '')); return [d.cm + d.iv + d.rs, (d.pre || [])[1]].some(c => Math.round(c / T * 3.3058) === v); });
    if (a && p) { h++; const s = a.reduce((x, y) => x + y, 0), m = Math.max(...a), e = /, (\d+)%/.exec(p.L[0]), k = of(P.names, name); if (+e[1] !== Math.round(m / s * 100)) no.push('나이대'); if (p.L[2] && num(p.L[2]) !== +(k[0] / k[2]).toFixed(1)) no.push('한 집'); }
    if (no.length) bad.push([name, no]);
  }
  console.log('장점', f, '개, 하나도 없는 곳', none.length, none.join(', '), '· 인구 한 줄', h, '곳, 가성비', w, '곳');
  console.log('이번 달 칸', m, '개, 1년 전 관리비', y1, '곳, 동', g, '개');
  console.log('거주 점수', n, '곳, 등수', r, '개, 표에 있는 이름', APT.length, '곳, 틀린 곳', bad.length); if (bad.length || n < 80 || !r || m < 200 || g < 800) { console.log(bad); process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });
