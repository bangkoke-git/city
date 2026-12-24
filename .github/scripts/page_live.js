/* 소개 페이지의 거주 점수(2026-12-25). 이 파일은 틀이고, page.py가 아래 두 자리를 채워 apt/live.js로 내보냄.
   - 계산식을 따로 적지 않음: 지도(okjeong/index.html)에 들어 있는 점수·순위·아이와 살기·학교·이름 검색 코드를 글자 그대로 떼어 와 돌림 → 지도의 아파트 창과 늘 같은 숫자. 지도를 게시하면 page.yml이 다시 떼어 옴
   - 자료(kid·info·fee·pop·deal.json)는 페이지를 열 때마다 새로 확인해서 받음
   - 떼어 온 코드는 지도의 단추와 창도 만지려 하므로 아무 일도 안 하는 가짜 화면(FAKE)을 줌. 점수 글은 지도 창의 '거주 점수' 칸이 쓰는 함수(tab)가 만든 것을 그대로 씀 */
{
  const APT = /*@APT*/[]/*@APT_E*/;
  const make = fetch => {
    const FAKE = new Proxy(function () {}, { get: (_, k) => k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? () => [][Symbol.iterator]() : k === 'then' ? undefined : FAKE, set: () => true, apply: () => FAKE, construct: () => FAKE });
    const none = () => {}, key = t => t.replace(/\s+/g, '').toLowerCase(); let tab = null;
    const window = { __apt: { list: APT, find: t => APT.find(a => a[1] === key(t) || key(a[0]) === key(t)) || null }, __aptTab: (k, f) => { if (k === 'live') tab = f; } };
    ((window, document, fetch, addEventListener, dispatchEvent, requestAnimationFrame, matchMedia, localStorage, location) => {
/*@CODE*/
    })(window, FAKE, fetch, none, none, none, FAKE, FAKE, FAKE);
    return { all: () => window.__live.all(), draw: (el, name) => tab(el, name) };
  };
  if (typeof document === 'undefined') module.exports = { make, APT };   // 검사용(page_live_check.js)
  else {
    const box = document.getElementById('lv'), name = box && box.dataset.n;
    if (box) (async () => {
      const M = make((f, o) => fetch('../../okjeong/' + f, o)), q = (await M.all())[name];
      if (!q || q.s == null) { box.remove(); return; }   // 짓는 중이거나 자료가 모자란 곳은 칸을 뺌
      const d = document.createElement('div'); await M.draw(d, name);
      const more = document.createElement('details'), s = document.createElement('summary'), h = d.querySelector('.lvH'); s.textContent = '점수를 매기는 법'; s.dataset.c = '거주 점수 매기는 법'; more.append(s);
      while (h.nextSibling) more.append(h.nextSibling); h.remove();
      const p = document.createElement('p'); p.textContent = '이 페이지를 열 때마다 최신 자료로 다시 계산해요. 3D 지도의 아파트 창과 같은 점수예요.';
      box.querySelector('.lvW').remove(); box.append(...d.childNodes, p, more); box.classList.add('ok'); box.hidden = false;
    })().catch(e => { console.warn('거주 점수', e); box.classList.add('ok'); const w = box.querySelector('.lvW'); if (w) w.textContent = '점수를 불러오지 못했어요. 잠시 뒤 페이지를 다시 열어 주세요.'; });
  }
}
