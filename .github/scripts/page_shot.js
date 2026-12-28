// 단지 소개 페이지에 쓸 3D 사진 찍기 (page.yml이 새 단지와 모습이 바뀐 단지에만 부름): node page_shot.js '{"prugio":0,"hca3":1}'   값 0 = 완성 모습, 1 = 예정지(위에서 바로 내려다봄), 2 = 공사장. 0이 아닌 것은 apt/img/look.json에 적어 두어, 모습이 바뀌면 page.py가 다시 찍게 함
// 저장소의 지도(okjeong/)를 그대로 띄워 단지마다 한 장 → apt/img/<짧은 이름>.<날짜>.jpg(1200x630) + .s.jpg(480x252). 통계 서버 등 바깥 주소는 three.js 말고 모두 막음
// 학원 페이지(page_aca.py)의 사진은 이름이 'aca/…'이고 값이 {b: 건물이나 상권 상자 [x, z, 가로 반, 세로 반, 각, 높이, 0, 기울기], k: 거리 배수, t: 표시에 쓸 글, c: 표시 색(없으면 분홍), s: 작은 사진도} → aca/img/<이름>.<날짜>.jpg. 표시는 지도의 분홍 표시(aca/block.html의 #acPin)와 같은 뜻
// 이름이 'aca/all'이면 지도를 띄우지 않고, 상권 사진을 한 장에 모아 전체 목록의 대표 사진을 만듦 {n: 학원 수, L: [[상권 짧은 이름, 이름]]} → aca/img/all.<학원 수>.jpg
// 이름이 'fac/…'이면 시설 모아보기(page_fac.py)의 사진: 지도의 한눈에 보기를 열어 점과 이름이 보이는 화면에 제목을 얹음 {ov: 종류, n: 몇 곳, t: 제목, c: 제목 색, P: [[x, z], …]} → fac/img/<이름>.<몇 곳>.jpg. 소아과 점은 지금 상태로 색이 바뀌므로 늘 화요일 오전 10시로 맞춰 찍음
// 필요: playwright-core와 크롬. CHROME=실행 파일(없으면 깔려 있는 크롬), THREE=three.min.js 파일(없으면 cdnjs에서 받음)
const { chromium } = require('playwright-core'), fs = require('fs'), path = require('path'), http = require('http');
const ROOT = 'okjeong', OUT = 'apt/img', ALL = JSON.parse(process.argv[2]), SUM = ALL['aca/all'], FAC = Object.entries(ALL).filter(j => j[0].startsWith('fac/')), JOB = Object.entries(ALL).filter(j => j[0] !== 'aca/all' && !j[0].startsWith('fac/')), DAY = new Date(Date.now() + 324e5).toISOString().slice(0, 10).replace(/-/g, '');
const TYPE = { '.html': 'text/html', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png' };
const LAUNCH = { ...(process.env.CHROME ? { executablePath: process.env.CHROME } : { channel: 'chrome' }), args: ['--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader'] };
async function sum({ n, L }) {   // 위 줄 넷, 아래 줄 나머지. 이름은 바깥쪽 모서리, 가운데에 큰 제목
  const D = 'aca/img', b = await chromium.launch(LAUNCH), p = await b.newPage({ viewport: { width: 1200, height: 630 } }), up = Math.ceil(L.length / 2), F = fs.readdirSync(D);
  const cell = ([k, t], i) => { const f = F.filter(f => new RegExp(`^${k}\\.\\d+\\.s\\.jpg$`).test(f)).sort().pop(); if (!f) throw new Error(k + ' 상권 사진이 없음'); return `<div style="flex:1 1 ${Math.floor(1200 / (i < up ? up : L.length - up)) - 6}px;background-image:url(data:image/jpeg;base64,${fs.readFileSync(path.join(D, f), 'base64')})"><span style="${i < up ? 'top' : 'bottom'}:16px">${t}</span></div>`; };
  await p.setContent(`<style>*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;display:flex;flex-wrap:wrap;gap:4px;background:#fff;overflow:hidden;font-family:"Noto Sans CJK KR","Noto Sans KR","NanumGothic",sans-serif;font-weight:800;color:#fff}div{position:relative;height:313px;background-size:cover;background-position:center}span{position:absolute;left:50%;transform:translateX(-50%);padding:6px 16px 8px;border-radius:99px;background:rgba(20,20,40,.78);font-size:26px;white-space:nowrap}main{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);padding:24px 56px 30px;border:6px solid #fff;border-radius:32px;background:#6741d9;text-align:center;white-space:nowrap;font-size:92px;line-height:1.2;letter-spacing:-.03em}small{display:block;margin-top:6px;font-size:34px;letter-spacing:-.01em}</style>${L.map(cell).join('')}<main>양주 학원 ${n}곳<small>상가별 · 과목별로 모아보기</small></main>`);
  await p.evaluate(() => document.fonts.ready); const d = await p.screenshot({ type: 'jpeg', quality: 82 }); await b.close();
  for (const f of F) if (/^all\.\d+\.jpg$/.test(f)) fs.unlinkSync(path.join(D, f)); fs.writeFileSync(`${D}/all.${n}.jpg`, d); console.log('aca/all ok');
}
(async () => {
  for (const d of [OUT, 'aca/img']) fs.mkdirSync(d, { recursive: true }); if (!JOB.length && !FAC.length) { if (SUM) await sum(SUM); return; }
  const srv = http.createServer((q, r) => { const f = decodeURIComponent(q.url.split(/[?#]/)[0]); fs.readFile(path.join(ROOT, f), (e, b) => { r.writeHead(e ? 404 : 200, { 'Content-Type': TYPE[path.extname(f)] || 'application/octet-stream' }); r.end(b); }); }).listen(0, '127.0.0.1');
  await new Promise(r => srv.once('listening', r)); const U = `http://127.0.0.1:${srv.address().port}/`;
  let bad = 0; for (let at = 0; at < JOB.length; at += 12) {   // 여러 곳을 돌면 메모리가 계속 늘어 12곳마다 브라우저를 새로 엶(한 번에 45곳이면 10GB 넘음)
  const part = JOB.slice(at, at + 12);
  const b = await chromium.launch(LAUNCH);
  const p = await (await b.newContext({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 2 })).newPage(); p.on('pageerror', e => { bad++; console.log('페이지 오류', e.message.slice(0, 200)); });
  await p.route('**/*', r => { const u = r.request().url(); if (u.startsWith(U)) return r.continue(); if (!u.endsWith('/three.min.js')) return r.abort(); return process.env.THREE ? r.fulfill({ body: fs.readFileSync(process.env.THREE), contentType: 'text/javascript' }) : r.continue(); });
  await p.addInitScript(() => { window.__noLoop = true; });
  await p.goto(U + 'index.html', { waitUntil: 'commit' }); await p.waitForFunction(() => window.__sim && window.__sim.ready, null, { timeout: 120000 }); await p.evaluate(() => window.__sim.ready());
  await p.waitForFunction(() => window.__mtOK !== undefined, null, { timeout: 30000, polling: 200 }).catch(() => console.log('먼 산이 안 들어와 산 없이 찍음'));   // 먼 산은 몇 초 늦게 들어와, 기다리지 않으면 첫 몇 곳의 뒤가 빈 초록 땅으로 찍힘
  for (const [s, plan] of part) {
    const D = s.startsWith('aca/') ? 'aca/img' : OUT, f0 = s.replace('aca/', '');
    if (!await p.evaluate(([s, plan]) => { if (plan.b) { const v = window.__kid.view(plan.b, { top: innerHeight * 0.95, up: 0.8 }); window.__sim.view(v.tx, v.tz, v.dist * plan.k, v.ph, 0); return true; } const a = window.__apt.list.find(a => a[1] === s); if (!a) return false;
      const V = plan === 1 ? [0.58, 0, 1] : plan === 2 ? [0.85, 0.5, 1.25] : a[6] && Math.max(a[6][0], a[6][1]) <= 75 ? [0.65, 0.5, 1.15] : [0.95, 0.5, 0.95];   // [기울기, 방향, 거리 배수] 예정지 / 공사장 / 작은 단지(앞 건물에 가리지 않게 더 위에서) / 보통
      const v = window.__apt.view(a); window.__sim.view(v.tx, v.tz, v.dist * V[2], V[0], V[1]); return true; }, [s, plan])) { console.log(s, '지도에 없음'); bad++; continue; }
    let ok = false; for (let i = 0; i < 600 && !(ok && i > 8); i++) { ok = await p.evaluate(() => { for (let q = 0; q < 6; q++) window.__sim.tick(0.03); return window.__region.idle(); }); await p.waitForTimeout(20); }
    if (!ok) { console.log(s, '다 지어지지 않아 건너뜀'); bad++; continue; }
    const d = await p.evaluate(j => { window.__sim.render(); const c = document.querySelector('#c');
      const pin = g => { if (!j.t) return; const v = window.__feeG.cam.position.clone().set(j.b[0], j.b[5] + 2, j.b[1]).project(window.__feeG.cam), x = (v.x + 1) * 600, y = (1 - v.y) * 315 - 12; g.font = '800 34px "Apple SD Gothic Neo","Noto Sans CJK KR","Noto Sans KR","NanumGothic",sans-serif'; const w = g.measureText(j.t).width + 52; g.fillStyle = j.c || '#d6336c'; g.strokeStyle = '#fff'; g.lineWidth = 5; g.lineJoin = 'round'; g.beginPath(); g.roundRect(x - w / 2, y - 76, w, 60, 30); g.stroke(); g.beginPath(); g.moveTo(x - 15, y - 18); g.lineTo(x, y); g.lineTo(x + 15, y - 18); g.stroke(); g.fill(); g.beginPath(); g.roundRect(x - w / 2, y - 76, w, 60, 30); g.fill(); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(j.t, x, y - 45); };
      return [[1200, 630, j.b ? 0.7 : 0.8], [480, 252, 0.72]].slice(0, j.b && !j.s ? 1 : 2).map(([w, h, q], i) => { const k = document.createElement('canvas'); k.width = w; k.height = h; const g = k.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(c, 0, 0, w, h); if (!i) pin(g); return k.toDataURL('image/jpeg', q).split(',')[1]; }); }, plan);
    for (const f of fs.readdirSync(D)) if (new RegExp(`^${f0}\\.\\d+\\.(s\\.)?jpg$`).test(f)) fs.unlinkSync(path.join(D, f));
    d.forEach((x, i) => fs.writeFileSync(`${D}/${f0}.${DAY}${i ? '.s' : ''}.jpg`, Buffer.from(x, 'base64'))); console.log(s, 'ok');
    if (D === OUT) { const K = `${OUT}/look.json`, k = JSON.parse(fs.readFileSync(K, 'utf8')); if (plan) k[s] = plan; else delete k[s]; fs.writeFileSync(K, JSON.stringify(k, null, 1) + '\n'); }
  }
  await b.close(); }
  for (const [s, j] of FAC) { const b = await chromium.launch(LAUNCH); try {
    const p = await (await b.newContext({ viewport: { width: 800, height: 420 }, deviceScaleFactor: 1.5 })).newPage(); p.on('pageerror', e => { bad++; console.log('페이지 오류', e.message.slice(0, 200)); });
    await p.route('**/*', r => { const u = r.request().url(); if (u.startsWith(U)) return r.continue(); if (!u.endsWith('/three.min.js')) return r.abort(); return process.env.THREE ? r.fulfill({ body: fs.readFileSync(process.env.THREE), contentType: 'text/javascript' }) : r.continue(); });
    await p.addInitScript(() => { const N = Date.now.bind(Date), d = Date.UTC(2026, 11, 29, 1) - N(); Date.now = () => N() + d; });
    // 주소로 들어온 사람과 똑같이 열어 다 지어질 때까지 기다림(시험용 멈춤 __noLoop로 찍으면 회천·고읍이 빈 땅으로, 점은 옛 자리로 나왔음)
    const mid = A => A.slice().sort((a, b) => a - b)[A.length >> 1], x = mid(j.P.map(e => e[0])), z = mid(j.P.map(e => e[1])), still = () => p.waitForFunction(() => window.__ov && window.__ov.on() && !window.__tpAt().fly && !window.__region.left().length && !document.querySelector("#ovM").classList.contains('mv'), null, { timeout: 180000, polling: 500 });
    await p.goto(`${U}index.html#ov=${j.ov}&at=${Math.round(x)},${Math.round(z)},600&tab=ov`, { waitUntil: 'commit' }); await still();
    // 모두 들어오게. 위 26%는 제목 자리
    await p.evaluate(([x, h, b]) => { document.querySelector('#ovB').style.cssText = 'visibility:hidden'; window.__glide({ ...window.__tpAt(), tx: x, tz: b - h * 0.42, dist: h / (2 * Math.tan(window.__feeG.cam.fov * Math.PI / 360)), ph: 0.06, th: 0 }); }, [(Math.min(...j.P.map(e => e[0])) + Math.max(...j.P.map(e => e[0]))) / 2, (Math.max(...j.P.map(e => e[1])) - Math.min(...j.P.map(e => e[1]))) / 0.64, Math.max(...j.P.map(e => e[1]))]); await p.waitForTimeout(1000); await still();
    await p.evaluate(j => { const c = document.createElement('style'); c.textContent = 'body>*:not(canvas):not(#c):not(#ovM):not(#facT){visibility:hidden!important}'; document.head.append(c); const e = document.createElement('div'); e.id = 'facT'; e.textContent = j.t; e.style.cssText = `position:fixed;z-index:99;left:50%;top:14px;transform:translateX(-50%);padding:6px 24px 9px;border:4px solid #fff;border-radius:22px;background:${j.c};color:#fff;font:800 34px/1.2 "Noto Sans CJK KR","Noto Sans KR","NanumGothic",sans-serif;white-space:nowrap`; document.body.append(e); }, j); await p.waitForTimeout(1500);
    const d = await p.screenshot({ type: 'jpeg', quality: 82 }), k = s.slice(4); fs.mkdirSync('fac/img', { recursive: true }); for (const f of fs.readdirSync('fac/img')) if (new RegExp(`^${k}\\.\\d+\\.jpg$`).test(f)) fs.unlinkSync('fac/img/' + f);
    fs.writeFileSync(`fac/img/${k}.${j.n}.jpg`, d); console.log(s, 'ok');
  } catch (e) { bad++; console.log(s, '못 찍어 옛 사진을 그대로 둠', e.message.slice(0, 200)); } await b.close(); }   // 사진 하나 때문에 날마다 하는 갱신이 멈추지 않게
  srv.close(); if (SUM) await sum(SUM); console.log('사진', JOB.length, '곳, 문제', bad);
})().catch(e => { console.error(e); process.exit(1); });
