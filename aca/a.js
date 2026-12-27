/* 상권 페이지의 보는 방법. 지도의 상권 창(aca/block.html)과 같게: 과목으로 = 수강료가 있는 곳 먼저, 그 안에서 가나다순(만들어진 차례 그대로) / 건물로 = 학원이 많은 건물부터, 높은 층부터. 안 켜져도 목록은 모두 보임 */
(() => {
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)], U = $('#ls .li'), L = [...U.children], H = $('#hd'), O = $('.so'), so = O.textContent, box = document.createElement('div'); let k = '', D = null;
  const press = (B, b) => B.forEach(o => o.setAttribute('aria-pressed', o === b)), el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x) e.textContent = x; return e; };
  U.after(box);
  const subj = () => { U.append(...L); let n = 0; for (const l of L) { l.hidden = !!k && !l.dataset.k.includes(k); n += !l.hidden; } H.textContent = `${k ? $(`.ch [data-s="${k}"]`).firstChild.textContent : '전체'} 학원 ${n}곳`; O.textContent = so; };
  const build = () => {
    if (!D) {
      const G = new Map(); for (const l of L) { if (!G.has(l.dataset.b)) G.set(l.dataset.b, []); G.get(l.dataset.b).push(l); }
      D = [...G].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0], 'ko')).map(([t, Q], i) => { const d = el('details', 'bd'), s = el('summary'), u = el('ul', 'li'); d.open = i === 0; s.dataset.c = '건물 펼치기'; s.append(el('span', '', t), el('b', '', Q.length + '곳')); d.append(s, u); return { d, u, Q: Q.sort((a, b) => (+b.dataset.f || -9) - (+a.dataset.f || -9)) }; });
      box.append(...D.map(o => o.d));
    }
    for (const o of D) { o.u.append(...o.Q); for (const l of o.Q) l.hidden = false; } H.textContent = `건물 ${D.length}곳`; O.textContent = '학원이 많은 건물부터예요. 건물을 누르면 높은 층부터 보여 드려요.';
  };
  const C = $$('.ch button'), M = $$('.md button');
  C.forEach(b => b.addEventListener('click', () => { k = b.dataset.s; press(C, b); subj(); }));
  M.forEach(b => b.addEventListener('click', () => { press(M, b); const s = b.dataset.m === 's'; $('.pick').hidden = !s; U.hidden = !s; box.hidden = s; if (s) subj(); else build(); }));
})();
