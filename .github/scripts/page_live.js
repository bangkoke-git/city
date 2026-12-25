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
    return { one, all: () => window.__live.all(), kids: () => window.__kid.all(), near: window.__near };
  };
  if (typeof document === 'undefined') module.exports = { make, APT };   // 검사용(page_live_check.js)
  else {
    const M = make((f, o) => fetch('../../okjeong/' + f, o)), box = document.getElementById('lv'), $ = i => document.getElementById(i), N = M.near;
    /* 지도 단지 창의 '이번 달' 세 칸, 관리비 1년 비교, '동네' 칸과 같은 것(2026-12-25). 셈과 글은 지도의 near/block.html 그대로. 자료가 없거나 못 받으면 칸을 뺌 */
    const fill = (id, f) => { const E = $(id); if (E) f(E, E.dataset.n, t => `../../okjeong/#apt=${E.dataset.s}&tab=${t}`).then(ok => { if (ok) E.classList.add('ok'); else E.remove(); }).catch(e => { console.warn(id, e); E.remove(); }); };
    fill('nwM', async (E, name, url) => {
      const T = await N.month(name); if (T.length < 2) return false; E.style.gridTemplateColumns = `repeat(${T.length},1fr)`;
      E.innerHTML = T.map(t => `<a href="${url(t.k)}" data-c="이번 달 / ${{ pop: '주민', fee: '관리비', price: '거래' }[t.k]}"><small>${t.t}</small><b>${t.b}</b><small>${t.s}</small></a>`).join(''); return true;
    });
    fill('nwF', async (E, name) => { const y = await N.yearOf(name), h = y && N.yearHTML(y), D = E.querySelector('div'); if (!h) return false; D.innerHTML = `<p class="nwC">${y.ym.slice(0, 4)}년 ${+y.ym.slice(4)}월분 한 집 평균 <b>${y.now}만 원</b></p>` + h; D.querySelector('.nwB').dataset.c = '관리비 달 고르기'; N.bars(D); return true; });
    fill('nwN', async (E, name, url) => {
      const [S, D] = await Promise.all([N.soon(name), N.dong(name).catch(() => null)]), B = E.querySelector('div'), esc = s => String(s).replace(/[&<>"]/g, c => '&#' + c.charCodeAt(0) + ';'); if (!S.length && !D) return false;
      B.innerHTML = (S.length ? `<h3 class="nwH">🚧 가까운 곳에 생겨요</h3><ul class="nwS">${S.map(q => `<li><a href="${url('near')}" data-c="생길 것 보기"><i>${q.i}</i><span>${esc(q.n)}<small>${q.s}</small></span><em>${q.d} ›</em></a></li>`).join('')}</ul>` : '')
        + (D ? `<h3 class="nwH" id="nwL">🏢 우리 동은 어디와 가까울까요?</h3><div class="nwD" role="group" aria-labelledby="nwL" data-c="동 고르기">${D.L.map(q => `<button type="button" aria-pressed="false">${esc(q.d)}동</button>`).join('')}</div><div class="nwO" aria-live="polite"><p>동을 누르면 초등학교, 역, 큰길까지 거리가 나와요.</p></div>` : '') + '<p>곧게 잰 거리라 실제 걷는 길은 더 멀어요.</p>';
      const L = [...B.querySelectorAll('.nwD button')]; L.forEach((b, i) => { b.onclick = () => { for (const q of L) q.setAttribute('aria-pressed', q === b); B.querySelector('.nwO').innerHTML = N.dongHTML(D, D.L[i]); }; }); return true;
    });
    if (box) (async () => {
      const q = await M.one(box.dataset.n); if (!q.live && !q.rank.length && !q.kid.length) { box.remove(); return; }   // 짓는 중인 곳은 칸을 뺌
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
