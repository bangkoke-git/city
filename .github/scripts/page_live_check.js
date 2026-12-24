// 소개 페이지의 거주 점수 검사(page.yml이 저장하기 전에 부름): node page_live_check.js
// 지도 코드가 바뀌어 떼어 온 점수 코드가 안 돌거나, 적힌 항목의 합이 총점과 다르면 멈춤(틀린 숫자를 올리지 않게)
const fs = require('fs'), { make, APT } = require(require('path').resolve('apt/live.js'));
(async () => {
  const M = make(async f => ({ ok: true, json: async () => JSON.parse(fs.readFileSync('okjeong/' + f, 'utf8')) })), A = await M.all(), bad = []; let n = 0;
  for (const [name, q] of Object.entries(A)) {
    if (q.s == null) continue; n++; const el = {}; await M.draw(el, name); const t = el.innerHTML;
    const part = [...t.matchAll(/<em>([\d.]+) \/ (\d+)점<\/em>/g)], sum = part.reduce((a, m) => a + Math.round(m[1] * 10), 0) / 10, w = part.reduce((a, m) => a + +m[2], 0);
    const all = +/더하면 <b>([\d.]+)점/.exec(t)[1], top = +/<b>(\d+)점<\/b>100점 만점/.exec(t)[1];
    if (sum !== all || top !== q.s || Math.round(+(all / w * 100).toFixed(6)) !== top) bad.push([name, sum, all, w, top, q.s]);
  }
  console.log('거주 점수', n, '곳, 표에 있는 이름', APT.length, '곳, 틀린 곳', bad.length); if (bad.length || n < 80) { console.log(bad); process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });
