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
  console.log('거주 점수', n, '곳, 등수', r, '개, 표에 있는 이름', APT.length, '곳, 틀린 곳', bad.length); if (bad.length || n < 80 || !r) { console.log(bad); process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });
