/* 소개 페이지의 등수와 점수(2026-12-25). 이 파일은 틀이고, page.py가 아래 두 자리를 채워 apt/live.js로 내보냄.
   - 보이는 것(2026-12-25 사용자): 지도 아파트 창 위쪽의 등수, 거주 점수, 아이와 살기 점수만. 까닭은 '상세보기'를 누르면 지도에서 그 칸이, 거주 점수나 등수를 누르면 거주 점수 순위가 바로 열림(주소 #apt=…&tab=…, 지도의 deep/block.html이 읽음)
   - 계산식을 따로 적지 않음: 지도(okjeong/index.html)에 들어 있는 점수·순위·아이와 살기·학교·이름 검색 코드를 글자 그대로 떼어 와 돌림 → 지도의 아파트 창과 늘 같은 숫자. 지도를 게시하면 page.yml이 다시 떼어 옴
   - 자료(kid·info·fee·pop·deal.json)는 페이지를 열 때마다 새로 확인해서 받음
   - 떼어 온 코드는 지도의 단추와 창도 만지려 하므로 아무 일도 안 하는 가짜 화면(FAKE)을 줌 */
{
  const APT = /*@APT*/[]/*@APT_E*/;
  /* 등수마다 지도에서 열 칸. 새 등수가 생겼는데 여기 없으면 기본 정보 칸 */
  const TAB = { deal: 'price', top: 'price', fee: 'fee', kid: 'pop', age: 'pop' };
  const make = fetch => {
    const FAKE = new Proxy(function () {}, { get: (_, k) => k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? () => [][Symbol.iterator]() : k === 'then' ? undefined : FAKE, set: () => true, apply: () => FAKE, construct: () => FAKE });
    const none = () => {}, key = t => t.replace(/\s+/g, '').toLowerCase();
    const window = { __stn: /*@STN*/{}/*@STN_E*/, __apt: { list: APT, find: t => APT.find(a => a[1] === key(t) || key(a[0]) === key(t)) || null }, __aptTab: none };
    ((window, document, fetch, addEventListener, dispatchEvent, requestAnimationFrame, matchMedia, localStorage, location) => {
/*@CODE*/
    })(window, FAKE, fetch, none, none, none, FAKE, FAKE, FAKE);
    /* 한 단지 → {rank 등수, live 거주 점수(없으면 null), kid 나이대별 점수} */
    const one = async name => {
      const [R, A, K] = await Promise.all([window.__rank.badges(name), window.__live.all(), window.__kid.all()]), q = A[name], p = q && q.s != null && window.__live.place(A, name);
      return { rank: R.map(r => ({ t: r.t, say: r.say, tab: r.k === 'live' ? 'kid' + r.o.who : TAB[r.k] || 'info' })), live: q && q.s != null ? { s: q.s, place: p ? `${p.t.replace(' 단지', '')} ${p.no}위` : '' } : null, kid: (K[name] || []).map((k, i) => ({ t: window.__kid.SHORT[i], s: k.s, est: k.est })) };
    };
    return { one, all: () => window.__live.all(), kids: () => window.__kid.all() };
  };
  if (typeof document === 'undefined') module.exports = { make, APT };   // 검사용(page_live_check.js)
  else {
    const box = document.getElementById('lv');
    if (box) (async () => {
      const q = await make((f, o) => fetch('../../okjeong/' + f, o)).one(box.dataset.n); if (!q.live && !q.rank.length && !q.kid.length) { box.remove(); return; }   // 짓는 중인 곳은 칸을 뺌
      const url = t => `../../okjeong/#apt=${box.dataset.s}&tab=${t}`, more = '<span class="lvB">상세보기 ›</span>';
      box.querySelector('.lvW').outerHTML = (q.rank.length ? `<div class="lvC">${q.rank.map(r => `<a href="${url(r.tab)}" aria-label="${r.say}" data-c="등수 상세보기">${r.t}</a>`).join('')}</div>` : '')
        + (q.live ? `<div class="lvR lvL"><a class="lvG" href="${url('rank')}" data-c="거주 점수 순위 보기"><span class="lvE">🏡 </span>거주 점수 <b>${q.live.s}점</b>${q.live.place ? `<i class="lvN">${q.live.place}</i>` : '<i class="lvO">순위</i>'}</a><a href="${url('live')}" aria-label="거주 점수 상세보기" data-c="거주 점수 상세보기">${more}</a></div>` : '')
        + (q.kid.length ? `<h3>👶 아이와 살기 점수</h3><div class="lvK">${q.kid.map((k, i) => `<a href="${url('kid' + i)}" data-c="아이와 살기 상세보기"><span>${k.t}</span>${k.s == null ? '<b class="no">자료 없음</b>' : `<b>${k.s}점</b>`}${k.est && k.s != null ? '<small>예상</small>' : ''}${more}</a>`).join('')}</div>` : '')
        + '<p>참고용 점수예요. 거주 점수를 누르면 3D 지도에서 순위를, 상세보기를 누르면 이유를 볼 수 있어요.</p>';
      box.classList.add('ok'); box.hidden = false;
      /* 등수는 지도의 아파트 창과 똑같이 높은 것부터 딱 한 줄(2026-12-25 사용자). 넘치는 것은 숨김 */
      const fit = () => { const E = [...box.querySelectorAll('.lvC a')]; for (const a of E) a.hidden = false; const i = E.findIndex(a => a.offsetTop > E[0].offsetTop); if (i > 0) for (const a of E.slice(i)) a.hidden = true; };
      fit(); addEventListener('resize', fit); if (document.fonts) document.fonts.ready.then(fit);
    })().catch(e => { console.warn('등수와 점수', e); box.classList.add('ok'); const w = box.querySelector('.lvW'); if (w) w.textContent = '점수를 불러오지 못했어요. 잠시 뒤 페이지를 다시 열어 주세요.'; });
  }
}
