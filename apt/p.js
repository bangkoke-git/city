/* 소개 페이지의 링크 복사와 통계. 방문은 지도와 같은 방법(sims/clk/head.html)으로 GoatCounter에 보냄: 한 기기에서 같은 것은 8시간에 한 번, 이 컴퓨터를 뺀다고 정한 기기(skipgc)와 시험용 주소는 안 셈.
   단추는 data-c 글자가 '소개 페이지 / …'로 쌓임 */
(() => {
  const K = 'city-gc', H = 288e5, PG = /\/aca\//.test(location.pathname) ? '학원 페이지' : /\/fac\//.test(location.pathname) ? '모아보기 페이지' : '소개 페이지';   // 학원 상권·학원 페이지(city/aca/)는 이름을 따로 셈
  let CAME = false; try { CAME = !!localStorage.getItem(K); } catch (e) {}   // 이번 방문을 적기 전에 읽음
  /* 들어온 주소도 꼬리표도 없을 때의 이름(2026-12-25 사용자): 앱 이름 → 새로고침 → 전에 온 기기(즐겨찾기·주소창 등) → 첫 방문. 지도(clk/head.html)와 소개 페이지(apt/p.js)에 똑같은 글자로 둠, 고치면 둘 다 */
  const where = (came => {
        const u = navigator.userAgent, phone = /Android|iPhone|iPad|iPod|Mobile/i.test(u) || /Macintosh/.test(u) && navigator.maxTouchPoints > 1;
        const A = [[/\bBAND\/|inapp; ?band/i, '밴드'], [/KAKAOTALK/i, '카카오톡'], [/KAKAOSTORY/i, '카카오스토리'], [/NAVER\s?\(/i, '네이버'], [/Instagram/i, '인스타그램'], [/Barcelona/, '스레드'], [/FBAN|FBAV|FB_IAB/, '페이스북'], [/\bLine\//i, '라인'], [/\bDaum/i, '다음'], [/Twitter/i, 'X(트위터)'], [/TikTok|musical_ly|BytedanceWebview/i, '틱톡'], [/TowneersApp|KarrotMarket/i, '당근'], [/\bGSA\//, '구글']].find(a => a[0].test(u));
        if (A) return A[1] + ' 앱';
        if (phone && !navigator.standalone && (/; wv\)/.test(u) || /iPhone|iPad|iPod/.test(u) && !/Safari\//.test(u))) return '휴대폰 (기타 앱)';   // 이름을 안 남기는 앱 속 화면
        const d = phone ? '휴대폰' : 'PC', n = performance.getEntriesByType && performance.getEntriesByType('navigation')[0];
        return n && n.type === 'reload' ? d + ' 새로고침' : d + (came ? ' (즐겨찾기·주소창 등)' : ' (첫 방문, 출처 모름)');
      });
  const once = n => { try { const o = JSON.parse(localStorage.getItem(K) || '{}'), ok = Date.now() - o.t < H && Array.isArray(o.n), L = ok ? o.n : []; if (L.includes(n)) return false; L.push(n); localStorage.setItem(K, JSON.stringify({ t: Date.now(), n: L })); return true; } catch (e) { return null; } };
  const send = (p, ev) => {
    try {
      if (self !== top || !/^https?:$/.test(location.protocol) || /^(localhost|127\.)/.test(location.hostname) && !window.__gcTest) return; try { if (localStorage.getItem('skipgc') === 't') return; } catch (e) {}
      const one = once(p); if (one === false) return;
      const o = { p, r: ev ? '' : document.referrer, t: ev ? '누름' : document.title, s: screen.width, b: navigator.webdriver ? 153 : 0, rnd: Math.random().toString(36).slice(2, 7) }; if (ev) o.e = true; else o.q = document.referrer || /[?&](utm_source|ref|src|source)=/.test(location.search) ? location.search : '?utm_source=' + encodeURIComponent(where(CAME)); if (one) o.ns = true;
      const u = 'https://sidoheba.goatcounter.com/count?' + Object.keys(o).filter(k => o[k] !== '').map(k => k + '=' + encodeURIComponent(o[k])).join('&');
      if (!(navigator.sendBeacon && navigator.sendBeacon(u))) new Image().src = u;
    } catch (e) {}
  };
  const visit = () => send(location.pathname.replace(/index\.html$/, ''));
  if (document.visibilityState === 'visible') visit(); else document.addEventListener('visibilitychange', function f() { if (document.visibilityState === 'visible') { document.removeEventListener('visibilitychange', f); visit(); } });
  document.addEventListener('click', e => { const b = e.target.closest('[data-c]'); if (b) send(PG + ' / ' + b.dataset.c, true); });
  { const u = navigator.userAgent, w = /KAKAOTALK/i.test(u) ? '카카오톡' : /NAVER\s?\(/i.test(u) ? '네이버 앱' : ''; if (w) send('유입 / ' + w, true); }   // 지도와 같은 이름(sims/clk/block.html)
  /* 머문 시간: 지도와 같은 구간과 셈법(화면이 가려졌거나 PC에서 다른 창을 쓰는 동안은 뺌). 지도의 '체류'와 섞이지 않게 이름을 따로 */
  const STAY = [[10, '10초'], [30, '30초'], [60, '1분'], [180, '3분'], [300, '5분'], [600, '10분']], pc = matchMedia('(hover:hover) and (pointer:fine)').matches; let away = false, ms = 0, at = performance.now();
  const stay = () => { const t = performance.now(), d = t - at; at = t; if (document.hidden || away) return; ms += Math.min(d, 15000); while (STAY.length && ms >= STAY[0][0] * 1000) send(PG + ' 체류 / ' + STAY.shift()[1] + ' 이상', true); if (!STAY.length) clearInterval(tick); };
  const tick = setInterval(stay, 1000);
  document.addEventListener('visibilitychange', () => { at = performance.now(); });
  if (pc) { addEventListener('blur', () => { stay(); away = true; }); addEventListener('focus', () => { at = performance.now(); away = false; }); }
  /* 점수를 못 받으면 도는 표시를 글로 바꿈(2026-12-28). live.js가 실패하면 바로 부르고, live.js를 아예 못 받았거나 답이 없으면 20초 뒤에. 그 뒤에라도 점수가 나오면 live.js가 이 자리를 점수로 채움 */
  const no = window.__wtNo = E => { const w = E.querySelector('.wt'); if (!w) return; w.textContent = '점수를 불러오지 못했어요. 잠시 뒤 페이지를 다시 열어 주세요.'; E.classList.add('ok'); };
  setTimeout(() => { for (const i of ['tp', 'lv']) { const E = document.getElementById(i); if (E) no(E); } }, 20000);
  const c = document.getElementById('cp');
  if (c) c.addEventListener('click', async () => {
    const u = document.querySelector('link[rel=canonical]').href; let ok = false;
    try { await navigator.clipboard.writeText(u); ok = true; } catch (e) { const t = document.createElement('textarea'); t.value = u; document.body.append(t); t.select(); try { ok = document.execCommand('copy'); } catch (x) {} t.remove(); c.focus(); }
    if (ok) { c.textContent = '복사했어요'; setTimeout(() => { c.textContent = '링크 복사'; }, 2000); } else prompt('아래 주소를 길게 눌러 복사해 주세요', u);
  });
})();
