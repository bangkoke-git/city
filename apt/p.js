/* 소개 페이지의 링크 복사와 통계. 방문은 지도와 같은 방법(sims/clk/head.html)으로 GoatCounter에 보냄: 한 기기에서 같은 것은 8시간에 한 번, 이 컴퓨터를 뺀다고 정한 기기(skipgc)와 시험용 주소는 안 셈.
   단추는 data-c 글자가 '소개 페이지 / …'로 쌓임 */
(() => {
  const K = 'city-gc', H = 288e5;
  const once = n => { try { const o = JSON.parse(localStorage.getItem(K) || '{}'), ok = Date.now() - o.t < H && Array.isArray(o.n), L = ok ? o.n : []; if (L.includes(n)) return false; L.push(n); localStorage.setItem(K, JSON.stringify({ t: Date.now(), n: L })); return true; } catch (e) { return null; } };
  const send = (p, ev) => {
    try {
      if (self !== top || !/^https?:$/.test(location.protocol) || /^(localhost|127\.)/.test(location.hostname) && !window.__gcTest) return; try { if (localStorage.getItem('skipgc') === 't') return; } catch (e) {}
      const one = once(p); if (one === false) return;
      const o = { p, r: ev ? '' : document.referrer, t: ev ? '누름' : document.title, s: screen.width, b: navigator.webdriver ? 153 : 0, rnd: Math.random().toString(36).slice(2, 7) }; if (ev) o.e = true; if (one) o.ns = true;
      const u = 'https://sidoheba.goatcounter.com/count?' + Object.keys(o).filter(k => o[k] !== '').map(k => k + '=' + encodeURIComponent(o[k])).join('&');
      if (!(navigator.sendBeacon && navigator.sendBeacon(u))) new Image().src = u;
    } catch (e) {}
  };
  const visit = () => send(location.pathname.replace(/index\.html$/, ''));
  if (document.visibilityState === 'visible') visit(); else document.addEventListener('visibilitychange', function f() { if (document.visibilityState === 'visible') { document.removeEventListener('visibilitychange', f); visit(); } });
  document.addEventListener('click', e => { const b = e.target.closest('[data-c]'); if (b) send('소개 페이지 / ' + b.dataset.c, true); });
  { const u = navigator.userAgent, w = /KAKAOTALK/i.test(u) ? '카카오톡' : /NAVER\s?\(/i.test(u) ? '네이버 앱' : ''; if (w) send('유입 / ' + w, true); }   // 지도와 같은 이름(sims/clk/block.html)
  /* 머문 시간: 지도와 같은 구간과 셈법(화면이 가려졌거나 PC에서 다른 창을 쓰는 동안은 뺌). 지도의 '체류'와 섞이지 않게 이름을 따로 */
  const STAY = [[10, '10초'], [30, '30초'], [60, '1분'], [180, '3분'], [300, '5분'], [600, '10분']], pc = matchMedia('(hover:hover) and (pointer:fine)').matches; let away = false, ms = 0, at = performance.now();
  const stay = () => { const t = performance.now(), d = t - at; at = t; if (document.hidden || away) return; ms += Math.min(d, 15000); while (STAY.length && ms >= STAY[0][0] * 1000) send('소개 페이지 체류 / ' + STAY.shift()[1] + ' 이상', true); if (!STAY.length) clearInterval(tick); };
  const tick = setInterval(stay, 1000);
  document.addEventListener('visibilitychange', () => { at = performance.now(); });
  if (pc) { addEventListener('blur', () => { stay(); away = true; }); addEventListener('focus', () => { at = performance.now(); away = false; }); }
  const c = document.getElementById('cp');
  if (c) c.addEventListener('click', async () => {
    const u = document.querySelector('link[rel=canonical]').href; let ok = false;
    try { await navigator.clipboard.writeText(u); ok = true; } catch (e) { const t = document.createElement('textarea'); t.value = u; document.body.append(t); t.select(); try { ok = document.execCommand('copy'); } catch (x) {} t.remove(); c.focus(); }
    if (ok) { c.textContent = '복사했어요'; setTimeout(() => { c.textContent = '링크 복사'; }, 2000); } else prompt('아래 주소를 길게 눌러 복사해 주세요', u);
  });
})();
