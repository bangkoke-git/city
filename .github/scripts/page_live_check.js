// 소개 페이지의 등수와 점수 검사(page.yml이 저장하기 전에 부름): node page_live_check.js
// 지도 코드가 바뀌어 떼어 온 코드가 안 돌거나, 항목의 합이 총점과 다르면 멈춤(틀린 숫자를 올리지 않게)
const fs = require('fs'), { make, APT } = require(require('path').resolve('apt/live.js'));
(async () => {
  const M = make(async f => ({ ok: true, json: async () => JSON.parse(fs.readFileSync('okjeong/' + f, 'utf8')) })), A = await M.all(), K = await M.kids(), bad = [], O = {}; let n = 0, r = 0;
  const ten = v => Math.round(v * 10), ok = (all, w, s) => s === Math.round(+(all / w * 100).toFixed(6));
  for (const [name, q] of Object.entries(A)) {
    if (q.s == null) continue; n++; const o = O[name] = await M.one(name); r += o.rank.length;
    if (q.I.reduce((a, i) => a + (i.p == null ? 0 : ten(i.p)), 0) !== ten(q.all) || !ok(q.all, q.w, q.s) || o.live.s !== q.s || o.rank.some(x => !x.soft && !/ ([1-9]|10)위$/.test(x.t)) || o.rank.some(x => x.soft) && o.rank.length > 1) bad.push([name, q.all, q.w, q.s, o]);
  }
  /* 속 점수(2026-12-26): 펼친 줄의 합 = 묶음 점수, 그 아래 줄의 합 = 속 점수, 배점을 넘지 않음. 새 항목 셋은 원래 자료에서 따로 셈 */
  { const F = JSON.parse(fs.readFileSync('okjeong/fee.json', 'utf8')), I = JSON.parse(fs.readFileSync('okjeong/info.json', 'utf8')).names, N = JSON.parse(fs.readFileSync('okjeong/south.json', 'utf8')), key = t => t.replace(/\s+/g, ''), of = (T, k) => { const e = Object.entries(T).find(e => key(e[0]) === key(k)); return e && e[1]; }, add = L => L.reduce((x, v) => x + ten(v), 0); let subs = 0;
    for (const [name, q] of Object.entries(A)) { const no = [], w = q.I.reduce((x, i) => x + i.w, 0); if (q.town ? q.I.some(i => i.k === 'size') || w >= 100 : w !== 100) no.push('배점 합 ' + w);
      for (const i of q.I) { if (i.p != null && (i.p < 0 || i.p > i.w)) no.push(i.name + ' 배점 넘음'); if (!i.sub) continue; subs++; if (add(i.sub.map(s => s.p)) !== ten(i.p)) no.push(i.name + ' 속 점수 합'); if (i.sub.every(s => s.w) && Math.abs(i.sub.reduce((x, s) => x + s.w, 0) - i.w) > 1e-6) no.push(i.name + ' 속 배점 합');
        for (const s of i.sub) { if (s.w && s.p > s.w + 1e-9) no.push(s.n + ' 배점 넘음'); if (s.L && s.L.length && add(s.L.map(z => z[1])) !== ten(s.p)) no.push(s.n + ' 아래 합'); } }
      const v = of(I, name) || {}, n = of(N, name), f = of(F, name), get = k => q.I.find(i => i.k === k), e = get('ev'), s = get('south'), g = get('fee');
      if ((e.p != null) !== !!(v.ev && v.n) || e.p != null && !e.t[0].includes(((v.ev[0] + v.ev[1]) / v.n * 100).toFixed(1) + '대')) no.push('충전기'); if ((s.p != null) !== !!n || n && ten(s.p) !== Math.round(s.w * 10 * n[0] / n[1])) no.push('정남향');
      if (g.p != null) { const a = (f.ty || []).reduce((x, t) => x + t[0] * t[2], 0) || f.area, u = +/1평당 ([\d,]+)원/.exec(g.t[0])[1].replace(/,/g, ''), m = +/\((\d+)월/.exec(g.t[0])[1], c = Object.entries(f.cms || { [f.ym]: f.cm }).find(e => +e[0].slice(4) === m); if (!c || Math.round(c[1] / a * 3.3058) !== u) no.push('관리비'); }
      if (no.length) bad.push([name, no]); }
    console.log('속 점수를 펼치는 줄', subs, '개'); if (!subs) bad.push('속 점수가 없음'); }
  /* 미래가치 점수(2026-12-26): 항목의 합 = 총점, 속 점수의 합, 오른 까닭의 합 = 두 점수의 차이, 등수. 거주 점수가 있는 곳은 모두 있어야 함 */
  { const F = await M.next(), N = Object.entries(F), r1 = v => Math.round(v * 10) / 10; let up = 0; for (const [name, q] of N) { const no = [], a = A[name], o = O[name] || await M.one(name);
      if (q.I.reduce((x, i) => x + (i.p == null ? 0 : ten(i.p)), 0) !== ten(q.all) || !ok(q.all, q.w, q.s) || q.s > 100) no.push('총점'); for (const i of q.I) { if (i.p != null && (i.p < 0 || i.p > i.w + 1e-9)) no.push(i.name + ' 배점 넘음'); if (i.sub && !i.avg && i.sub.reduce((x, s) => x + ten(s.p), 0) !== ten(i.p)) no.push(i.name + ' 속 점수'); }
      if (a && a.s != null) { up += q.s > a.s; if (q.up.reduce((x, u) => x + ten(u[2]), 0) !== ten(r1(q.v) - r1(a.v))) no.push('오른 까닭의 합'); } if (!o.fut || o.fut.s !== q.s || /undefined|NaN|null/.test(JSON.stringify(o.fut)) || !/^$| \d+위$/.test(o.fut.place)) no.push('소개 페이지 글'); if (no.length) bad.push([name, '미래가치', no]); }
    /* 공원 점수의 절대 규칙(2026-12-26 사용자): 옥정호수공원을 끼고 있는 단지만 만점, 나머지는 8점까지. 거주 점수와 미래가치는 같거나, 예정 공원(이름 끝 '(예정)')이 있을 때만 미래가치가 높음 */
    { let lake = 0; for (const T of [A, F]) for (const [name, q] of Object.entries(T)) { const e = q.I.find(i => i.k === 'env'); if (q.x.side !== (e.p === e.w) || !q.x.side && e.p > 8 || T === F && A[name] && (d => d < 0 || d > 0 && !(e.sub || []).some(s => /예정\)$/.test(s.n)))(ten(e.p) - ten(A[name].I.find(i => i.k === 'env').p)) || T === A && (e.sub || []).some(s => /예정\)$/.test(s.n))) bad.push([name, '공원 점수', e.p]); lake += T === F && q.x.side; } console.log('호수공원을 낀 단지', lake, '곳'); if (lake < 5) bad.push('호수공원을 낀 단지가 줄었음'); for (const T of [A, F]) { const q = T['세영리첼레이크파크']; if (!q || q.x.side || ten(q.I.find(i => i.k === 'env').p) !== 80) bad.push('세영리첼레이크파크 공원 8점(사용자)이 아님'); } }
    /* 공원 넓이(2026-12-27 사용자): 양주시 공식 넓이(전국도시공원정보표준데이터, 2026-08-18)와 화면 글이 같고, 넓이에 맞는 점수를 받음. 공식 목록에 없는 네 곳은 지도에서 잰 넓이. 지도의 live/park_src.json과 따로 적은 표 */
    { const PARK = { 옥정생태숲공원: 450169, 독바위공원: 316230, 옥정호수공원: 162293, 선돌근린공원: 159926, 하늘물공원: 75051, 자연나음근린공원: 74091, 꿈나래근린공원: 64935, 새빛뜰근린공원: 61131, 옥정생활체육공원: 52816, 가온길근린공원: 38576, 봉우근린공원: 27110, 덕계근린공원: 26723, 나리공원: 25053, 고암근린공원: 23484, 고읍생활체육공원: 22960, 규율근린공원: 19601, 푸르네근린공원: 11013, 덕정소공원: 9964, '회천 체육공원(예정)': 45150, 태봉공원: 33569, 회천중앙공원: 30836, 평화로근린공원: 28844 }, max = v => v >= 1e5 ? 8 : v >= 5e4 ? 6.5 : v >= 25e3 ? 5 : 3.5; let n = 0;
      for (const T of [A, F]) for (const [name, q] of Object.entries(T)) { const e = q.I.find(i => i.k === 'env'), L = e.sub || []; L.forEach((s, i) => { const t = s.n.replace('🌳 ', ''), v = PARK[t]; n++; if (!v) return bad.push([name, '공원 표에 없음', t]); if (q.x.side) return; const m = /\(([\d.]+)만㎡\)/.exec(s.t); if (!m || +m[1] !== Math.round(v / 1000) / 10 || !i && s.p > max(v) + 1e-9 || i && s.p > max(v) / 2 + .05) bad.push([name, '공원 넓이', t, s.t, s.p]); }); if (L.length && !q.x.side && !L.some(s => PARK[s.n.replace('🌳 ', '')] >= 1e5) && e.p > 7) bad.push([name, '아주 큰 공원 없이 7점 넘음', e.p]); }
      console.log('공원 넓이를 견준 줄', n, '개'); if (!n) bad.push('공원 줄이 없음'); }
    /* 마트·슈퍼와 약국(2026-12-26 사용자): 큰 마트 여섯 곳이 차로 10분(곧은 거리 3.5km, 건물 반쪽 30m를 뺀 거리, 같은 날 사용자가 걸어서 10분에서 바꿈) 안이면 3점, 없으면 540m 안의 수로(5곳 만점). 약국은 2곳이면 1.5점. 원래 자료에서 따로 셈 */
    { const S = JSON.parse(fs.readFileSync('okjeong/kid.json', 'utf8')).s, B = [[-3432, -1972], [-3561, -375], [-57, -377], [-1488, -1330], [-1888, 2562], [-2656, -2062]]; let big = 0; for (const T of [A, F]) for (const [name, q] of Object.entries(T)) { const c = APT.find(a => a[0] === name), d = (x, z) => Math.hypot(x - c[2], z - c[3]), cnt = k => S.filter(s => s[1] === k && d(s[2], s[3]) <= 540).length, L = q.I.find(i => i.k === 'life').sub, get = t => L.find(s => s.n.includes(t)).p, near = B.some(b => d(...b) <= 3530);
      big += T === F && near; if (ten(get('마트')) !== (near ? 30 : Math.round(30 * Math.sqrt(Math.min(1, cnt('m') / 5)))) || ten(get('약국')) !== Math.round(15 * Math.sqrt(Math.min(1, cnt('p') / 2)))) bad.push([name, '마트·약국', get('마트'), get('약국')]); } 
      /* 도서관·영화관 덤: 가장 가까운 한 곳, 540m까지 1점, 2.5km에서 0점, 생활 편의 12점에서 멈춤 */
      for (const T of [A, F]) for (const [name, q] of Object.entries(T)) { const c = APT.find(a => a[0] === name), l = q.I.find(i => i.k === 'life'); for (const [e, P] of [['📚', [[167, 203], [-2614, -2082], [-4081, 273], [-801, 3631], [1211, 3198]]], ['🎬', [[-91, 570]]]]) { const m = Math.min(...P.map(([x, z]) => Math.hypot(x - c[2], z - c[3]))), want = Math.round(10 * Math.max(0, Math.min(1, (2500 - m) / 1960))), got = ten((l.sub.find(s => s.n.startsWith(e)) || { p: 0 }).p); if (got > want || got < want && l.p < 12) bad.push([name, e, want, got]); } }
      console.log('큰 마트가 차로 10분 안인 단지', big, '곳'); if (!big) bad.push('큰 마트가 하나도 안 잡힘'); }
    for (const [name, a] of Object.entries(A)) if (a.s != null && !F[name]) bad.push([name, '미래가치 점수가 없음']); console.log('미래가치 점수', N.length, '곳, 거주 점수보다 오르는 곳', up); if (N.length < 100) bad.push('미래가치 점수가 너무 적음'); }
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
  /* 많이 본 순위와 오르내림(2026-12-27): 양주시와 지역마다 등수를 view.json에서 따로 매겨, 순위 창의 등수·▲▼와 소개 페이지 표시가 모두 같은지. 36시간 넘게 못 받았으면 오르내림이 없어야 함 */
  { const V = J('view'), t = V.t || '', on = !!V.was && Date.now() - Date.parse(t.replace(/(....)(..)(..)(..)(..)/, '$1-$2-$3T$4:$5:00+09:00')) < 36 * 36e5, spot = k => APT.find(a => key(a[0]) === key(k)), area = M.rank.calc.region; let c = 0, tags = 0;
    const no = (T, k, reg) => { const G = T.filter(q => spot(q[0]) && !/회암사지|후보지|커뮤니티센터/.test(q[0]) && (!reg || area(spot(q[0])) === reg)), me = G.find(q => key(q[0]) === key(k)); return me ? 1 + G.filter(q => q[1] < me[1]).length : null; };
    for (const [reg] of M.rank.calc.REG) for (const r of await M.rank.rank('view', { reg, all: 1 })) { c++; const n = no(V.names, r.name, reg), p = on && no(V.was.names, r.name, reg), up = on ? p ? p - n : null : undefined, say = up === undefined ? '' : up === null ? '새로 진입' : up > 0 ? '▲' + up : up < 0 ? '▼' + -up : '–'; if (r.no !== n || r.up !== up || r.v.replace(/<.*?>/g, '') !== say) bad.push([r.name, '많이 본 순위', reg, r.no, n, r.up, up]); }
    for (const a of APT) { const q = await M.rank.seen(a[0]), n = no(V.names, a[0], ''); tags += !!q; if (!!q !== !!(n && n <= 30) || q && (q.no !== n || on && q.up !== ((p => p ? p - n : null)(no(V.was.names, a[0], ''))))) bad.push([a[0], '소개 페이지의 많이 본 순위', q, n]); }
    console.log('많이 본 순위', c, '줄, 소개 페이지 표시', tags, '곳', on ? '(하루 전과 견줌)' : '(견줄 순위 없음)'); if (!tags) bad.push('많이 본 순위가 비었음'); }
  /* '이런 분께'·인구 한 줄·가성비(fit): 글에 적힌 숫자를 원래 자료에서 따로 셈해 견줌 */
  const N = J('south'), KD = J('kid'), I = J('info').names, U = {}; let f = 0, h = 0, w = 0, none = [];
  for (const sc of [0, 1, 2, 3]) { let was = 0; for (const r of await M.rank.rank('worth', { sc })) { w++; const q = A[r.name], t = of(D.rank, r.name)[2].filter(t => t[3] >= 3).sort((x, y) => y[3] - x[3] || y[2] - x[2])[0], s = t[1] && t[1] < t[0] * 1.9 ? t[1] : t[0] * 1.31, u = Math.round(t[2] / s * 3.3058), lo = [70, 60, 50, 0][sc], hi = [100, 69, 59, 49][sc]; U[key(r.name)] = u; if (num(r.v.replace(/<.*?>|1평당/g, '')) !== u || u < was || q.s < lo || q.s > hi || !r.sub.includes(`거주 점수 ${q.s}점`)) bad.push([r.name, '가성비', r.v, u]); was = u; } }
  for (const name of Object.keys(A)) {
    const L = await M.fit.good(name), p = await M.fit.pop(name), i = of(I, name) || {}, a = of(P.ages, name), say = t => (L.find(q => q.who === t) || {}).say, no = []; f += L.length; if (!L.length) none.push(name);
    const eq = (t, v) => { const s = say(t); if (s && !v(s)) no.push(t + ': ' + s); };
    eq('주차 걱정을 덜고 싶은 분', s => s.includes((i.pk / i.n).toFixed(2) + '대')); eq('큰 단지를 좋아하는 분', s => num(s) === i.n); eq('전철로 다니는 분', s => { const t = i.st2 || i.st; return s === `${t[0]}까지 약 ${t[1].toFixed(1)}km` && !t[2]; }); eq('집값을 아끼고 싶은 분', s => num(s.split('(')[1].replace('1평당', '')) === U[key(name)]); eq('서울로 버스를 타고 다니는 분', s => +/버스 (\d+)개/.exec(s)[1] === A[name].x.day); eq('가게와 병원이 가까워야 하는 분', s => +/의원 (\d+)곳/.exec(s)[1] === A[name].x.c[1]);
    eq('관리비를 아끼고 싶은 분', s => { const d = of(F, name), T = (d.ty || []).reduce((x, t) => x + t[0] * t[2], 0) || d.area, v = num(s.replace('1평당', '')); return [d.cm + d.iv + d.rs, (d.pre || [])[1]].some(c => Math.round(c / T * 3.3058) === v); });
    /* 새 장점(2026-12-25): 나들목·버스·슈퍼·어린이집·정남향·CCTV·승강기·찻길을 원래 자료에서 따로 셈 */
    { const Q = (of(Z, name) || []).filter(Array.isArray), to = (x, z) => Math.min(...Q.map(q => Math.hypot(q[1] - x, q[2] - z))), m10 = v => Math.max(1, Math.round(v / 10)) * 10, has = r => r[0].replace(/^공립\s*/, ''), s2 = of(N, name);
      eq('차로 다니는 분', s => num(/약 [\d,]+/.exec(s)[0]) === m10(Math.min(...[[-1146, -1566], [898, -1509], [-3749, -3624]].map(p => (a => Math.hypot(a[2] - p[0], a[3] - p[1]))(APT.find(a => key(a[0]) === key(name)))))) && (t => !t || num(t[1]) === num(/약 [\d,]+/.exec(s)[0]) || /km/.test(t[0]))(/나들목 (?:약 )?([\d,.]+)\s*k?m/.exec(A[name].I.find(i => i.k === 'move').t.join(' '))));   // 거주 점수와 같게 단지 가운데에서(2026-12-26)
      eq('어린이집에 보낼 아이가 있는 분', s => { const r = KD.c.find(r => r[5] === '국공립' && s.startsWith(`국공립 ${has(r)}이 `)); return r && +/정원 (\d+)명/.exec(s)[1] === r[6] && to(r[2], r[3]) <= 60 && (!/가장 커요/.test(s) || r[6] === Math.max(...KD.c.filter(r => r[5] === '국공립').map(r => r[6]))); });
      eq('유치원에 보낼 아이가 있는 분', s => KD.k.some(r => s.includes(r[0]) && to(r[2], r[3]) <= 80)); eq('장보기가 편해야 하는 분', s => { const d = Math.min(...KD.s.filter(r => r[1] === 'm').map(r => to(r[2], r[3]))); return /단지 안/.test(s) ? d <= 30 : d <= num(/약 [\d,]+/.exec(s)[0]) + 5; });
      eq('소아과가 가까워야 하는 분', s => num(/약 [\d,]+/.exec(s)[0]) === m10(Math.min(...KD.h.filter(r => r[8] === 1).map(r => to(r[2], r[3])))));
      eq('햇빛이 잘 드는 집을 찾는 분', s => /모든 집/.test(s) ? s2[0] === s2[1] : +/약 (\d+)집/.exec(s)[1] === Math.round(s2[0] / s2[1] * 100)); eq('안전을 꼼꼼히 보는 분', s => +/CCTV (\d+)/.exec(s)[1] === Math.round(i.cc / i.n * 100)); eq('승강기를 오래 기다리기 싫은 분', s => +/약 (\d+)세대/.exec(s)[1] === Math.round(i.n / i.el));
      eq('찻길에서 떨어진 집을 찾는 분', s => { const v = num(s); return Q.filter(q => q[3] >= v).length * 2 >= Q.length; }); eq('앞으로 생길 전철역을 보는 분', s => s.includes(`약 ${i.st[1].toFixed(1)}km (7호선, ${i.st[2]}년`)); eq('서울로 버스를 타고 출퇴근하는 분', s => { const L = /버스 (\d+)개 (?:모두|가운데 (\d+)개)/.exec(s); return +L[1] === A[name].x.day + A[name].x.rush && (!L[2] || +L[2] < +L[1]); });
      eq('학원이 가까워야 하는 분', s => { const c = APT.find(q => q[0].replace(/\s/g, '') === name.replace(/\s/g, '')), L = KD.a.filter(r => Math.hypot(r[2] - c[2], r[3] - c[3]) <= 500), y = L.filter(r => r[5] === '예체능').length; return s.includes(`공부 학원 ${L.length - y}곳, 예체능 학원 ${y}곳`); }); }
    if (a && p) { h++; const s = a.reduce((x, y) => x + y, 0), m = Math.max(...a), e = /, (\d+)%/.exec(p.L[0]), k = of(P.names, name); if (+e[1] !== Math.round(m / s * 100)) no.push('나이대'); if (p.L[2] && num(p.L[2]) !== +(k[0] / k[2]).toFixed(1)) no.push('한 집'); }
    if (no.length) bad.push([name, no]);
  }
  /* 정남향·유치원 순위(2026-12-25): 비율과 차례 */
  { let was = 101; for (const r of await M.rank.rank('south', { all: 1 })) { const v = of(N, r.name), p = v[0] / v[1] * 100; if (Math.abs(parseFloat(r.v) - p) > .051 || p > was + .051 || v[2].length > v[4] || (v[2].length === v[4]) !== (v[0] === v[1])) bad.push([r.name, '정남향', r.v]); was = p; }
    const G = J('kinder').k, s = r => r[5].reduce((x, y) => x + y, 0); for (const [k, f] of [['kroom', r => s(r) / r[4] * 100], ['kmany', s], ['kcls', r => (s(r) - r[5][4]) / (r[10][7] - r[10][8])], ['ktch', r => s(r) / r[10][3]]]) for (const q of await M.rank.rank(k, { all: 1 })) { const r = G.find(r => r[0] === q.name); if (Math.abs(parseFloat(q.v.replace(',', '')) - f(r)) > .051) bad.push([q.name, k, q.v]); } }
  console.log('장점', f, '개, 하나도 없는 곳', none.length, none.join(', '), '· 인구 한 줄', h, '곳, 가성비', w, '곳');
  console.log('이번 달 칸', m, '개, 1년 전 관리비', y1, '곳, 동', g, '개');
  console.log('거주 점수', n, '곳, 등수', r, '개, 표에 있는 이름', APT.length, '곳, 틀린 곳', bad.length); if (bad.length || n < 80 || !r || m < 200 || g < 800) { console.log(bad); process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });
