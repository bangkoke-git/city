/* 시설 모아보기: 동네와 종류 고르기, 소아과의 지금 진료 상태. 안 켜져도 목록은 모두 보임.
   pdNow와 그 도구는 지도(sch/block.html)의 것과 같은 셈·같은 글. 다르면 page_live_check.js가 멈춤 */
const pd = (HOL, clock) => {
  const NW = () => clock() + 9 * 36e5, mi = v => +v.slice(0, 2) * 60 + +v.slice(2);
  const tm = m => { const h = Math.floor(m / 60), q = m % 60; return `${h === 24 ? '밤 12' : h === 12 ? '낮 12' : h > 12 ? '오후 ' + (h - 12) : '오전 ' + h}시${q ? ` ${q}분` : ''}`; };
  const dayI = n => { const t = new Date(NW() + n * 864e5), hol = HOL.has(t.toISOString().slice(0, 10).replace(/-/g, '')); return { i: hol ? 7 : (t.getUTCDay() + 6) % 7, t }; };
  const nextOpen = h => { for (let n = 1; n < 15; n++) { const { i, t } = dayI(n), s = h.h[i]; if (s) return `${n === 1 ? '내일' : n === 2 ? '모레' : n < 7 ? '일월화수목금토'[t.getUTCDay()] + '요일' : `${t.getUTCMonth() + 1}월 ${t.getUTCDate()}일`} ${tm(mi(s.slice(0, 4)))}부터`; } return ''; };
  return h => {
    const { i } = dayI(0), T = new Date(NW()), m = T.getUTCHours() * 60 + T.getUTCMinutes(), s = h.h[i], g = i < 5 ? 0 : i === 5 ? 1 : 2, l = (h.lun || [])[g], r = (h.rcv || [])[g];
    if (!s) return { k: 'off', t: h.h.some(Boolean) ? '오늘 쉬는 날' : '진료 시간은 전화로', s: nextOpen(h) };
    const a = mi(s.slice(0, 4)), b = mi(s.slice(5)), L = l && mi(l.slice(0, 4)) >= a && mi(l.slice(5)) < b ? [mi(l.slice(0, 4)), mi(l.slice(5))] : null, R = r && mi(r.slice(5)) > a && mi(r.slice(5)) < b ? mi(r.slice(5)) : 0;
    if (m < a) return a - m <= 60 ? { k: 'pre', t: `${a - m}분 뒤 시작`, s: '' } : { k: 'pre', t: '진료 전', s: `${tm(a)}부터` };
    if (m >= b) return { k: 'off', t: '진료 끝', s: nextOpen(h) };
    if (L && m >= L[0] && m < L[1]) return { k: 'nap', t: '점심시간', s: `${tm(L[1])}부터` };
    if (R && m >= R) return { k: 'soon', t: '접수 마감', s: `진료는 ${tm(b)}까지` };
    const e = R || b, c = e - m; return c <= 60 ? { k: 'soon', t: '진료 중', s: `${c}분 뒤 ${R ? '접수 마감' : '마감'}` } : { k: 'on', t: '진료 중', s: `${tm(b)}까지` };
  };
};
if (typeof module !== 'undefined') module.exports = pd; else (() => {
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)], U = $('.fa'), L = [...U.children], H = $('#hd'), hol = $('#hol'), M = $('#mp'), href = M.getAttribute('href'); let a = '', k = '';
  const show = () => {
    let n = 0; for (const l of L) { l.hidden = !!a && l.dataset.a !== a || !!k && !(k === 'now' ? l.dataset.now : l.dataset.k.split(' ').includes(k)); n += !l.hidden; }
    const p = $('#ar [aria-pressed=true]'), q = $('#ki [aria-pressed=true]'), t = b => b.firstChild.textContent;
    H.textContent = `${[a && t(p), k && t(q)].filter(Boolean).join(', ')} ${H.dataset.n} ${n}곳`.trim(); $('#em').hidden = !!n;
    /* 지도도 고른 동네에서 열리고, 학교와 어린이집은 고른 종류만 */
    M.setAttribute('href', href.replace(/at=-?\d+,-?\d+/, 'at=' + p.dataset.at) + (/#ov=(sch|day)/.test(href) && k ? '&lv=' + k : ''));
  };
  const pick = (box, f) => $$(box + ' button').forEach(b => b.addEventListener('click', () => { $$(box + ' button').forEach(o => o.setAttribute('aria-pressed', o === b)); f(b); show(); }));
  pick('#ar', b => { a = b.dataset.a; }); pick('#ki', b => { k = b.dataset.k; });
  if (hol) {
    const now = pd(new Set(JSON.parse(hol.textContent)), Date.now), D = L.map(l => { const e = document.createElement('em'); l.querySelector('summary').append(e); return { l, e, h: JSON.parse(l.dataset.h), s: l.querySelector('summary small') }; });
    const tick = () => { for (const o of D) { const q = now(o.h); o.e.className = 't ' + q.k; o.e.textContent = q.t; o.s.textContent = q.s || o.s.textContent; o.l.dataset.now = q.t === '진료 중' ? 1 : ''; } show(); };
    $('#ki [data-k=now]').hidden = false; tick(); setInterval(tick, 20000); document.addEventListener('visibilitychange', () => { if (!document.hidden) tick(); });
  }
})();
