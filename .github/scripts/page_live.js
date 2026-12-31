/* 소개 페이지의 등수와 점수(2026-12-25). 이 파일은 틀이고, page.py가 아래 두 자리를 채워 apt/live.js로 내보냄.
   - 보이는 것(2026-12-25 사용자): 지도 아파트 창 위쪽의 등수, 거주 점수, 아이와 살기 점수만. 까닭은 '상세보기'를 누르면 지도에서 그 칸이, 거주 점수나 등수를 누르면 거주 점수 순위가 바로 열림(주소 #apt=…&tab=…, 지도의 deep/block.html이 읽음)
   - 계산식을 따로 적지 않음: 지도(okjeong/index.html)에 들어 있는 점수·순위·아이와 살기·학교·이름 검색 코드를 글자 그대로 떼어 와 돌림 → 지도의 아파트 창과 늘 같은 숫자. 지도를 게시하면 page.yml이 다시 떼어 옴
   - 자료(kid·info·fee·pop·deal.json)는 페이지를 열 때마다 새로 확인해서 받음
   - 떼어 온 코드는 지도의 단추와 창도 만지려 하므로 아무 일도 안 하는 가짜 화면(FAKE)을 줌 */
{
  const APT = /*@APT*/[]/*@APT_E*/;
  /* 등수마다 지도에서 열 칸. 새 등수가 생겼는데 여기 없으면 기본 정보 칸 */
  const TAB = { deal: 'price', top: 'price', worth: 'price', fee: 'fee', kid: 'pop', age: 'pop' };
  const make = (fetch, facts) => {   // facts = 지난번 지도의 역·버스(score_log.js가 달라진 점수를 셀 때만 줌)
    const FAKE = new Proxy(function () {}, { get: (_, k) => k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? () => [][Symbol.iterator]() : k === 'then' ? undefined : FAKE, set: () => true, apply: () => FAKE, construct: () => FAKE });
    const none = () => {}, key = t => t.replace(/\s+/g, '').toLowerCase();
    const window = { __facts: facts, __stn: /*@STN*/{}/*@STN_E*/, __apt: { list: APT, find: t => APT.find(a => a[1] === key(t) || key(a[0]) === key(t)) || null }, __aptTab: none };
    ((window, document, fetch, addEventListener, dispatchEvent, requestAnimationFrame, matchMedia, localStorage, location, setInterval, MutationObserver) => {
/*@CODE*/
    })(window, FAKE, fetch, none, none, none, FAKE, FAKE, FAKE, none, FAKE);   // MutationObserver도 가짜: 학교 창의 등수(2026-12-28). setInterval도 가짜: 지도의 되풀이 시계(소아과 진료 상태)가 돌면 검사가 끝나지 않음(2026-12-27)
    /* 한 단지 → {rank 등수, live 거주 점수(없으면 null), fut 2032년 거주 점수(짓는 중인 곳도, 없으면 null), kid 나이대별 점수} */
    /* 순위의 오르내림(2026-12-28 사용자 "모든 순위의 등락을 화살표와 숫자로"): 지도의 순위 창과 같은 셈(rank/block.html moved). 바뀐 것만 {up 오른 계단 수(내리면 음수), d 견준 날} */
    const step = (k, o, name) => window.__rank.moved(k, { ...o, all: 1 }).then(L => { const r = L.find(r => key(r.name) === key(name)); return r && r.up ? { up: r.up, d: L.d } : null; }).catch(() => null);
    const one = async name => {
      const [R, A, K, B] = await Promise.all([window.__rank.badges(name), window.__live.all(), window.__kid.all(), window.__live.next()]), F = B[name], G = F && F.s != null && window.__live.place(B, name), q = A[name], p = q && q.s != null && window.__live.place(A, name);
      const [U, lu, fu] = await Promise.all([Promise.all(R.map(r => r.k && !/, /.test(r.say) ? step(r.k, r.o, name) : null)), p && /위$/.test(p.tag) ? step('home', { reg: p.reg }, name) : null, G && /위$/.test(G.tag) ? step('fut', { reg: G.reg }, name) : null]);
      return { rank: R.map((r, i) => ({ up: U[i], t: r.t, say: r.say, soft: !!r.soft, tab: r.tab || (r.k === 'live' ? 'kid' + r.o.who : TAB[r.k] || 'info') })), live: q && q.s != null ? { up: lu || 0, s: q.s, n: q.I.filter(i => i.p != null).length, place: p ? p.tag : '', say: [p && window.__live.feel(p, q.town), window.__live.MAXN(q), window.__live.moveS(name)].filter(Boolean).join('. ') } : null, fut: F && F.s != null ? { up: fu || 0, s: F.s, why: [window.__live.whyF(A, name, F), window.__live.moveS(name, 1)].filter(Boolean).join('. '), year: window.__live.FY, place: G ? G.tag : '' } : null, kid: (K[name] || []).map((k, i) => ({ t: window.__kid.SHORT[i], s: k.s, est: k.est })) };
    };
    return { one, live: window.__live, all: () => window.__live.all(), next: () => window.__live.next(), kids: () => window.__kid.all(), near: window.__near, cost: window.__cost, fit: window.__fit, rcp: window.__rcp, shop: window.__shop, rank: window.__rank, sch: window.__sch, find: window.__find };
  };
  if (typeof document === 'undefined') module.exports = { make, APT };   // 검사용(page_live_check.js)
  else {
    const M = make((f, o) => fetch('../../okjeong/' + f, o)), box = document.getElementById('lv'), $ = i => document.getElementById(i), N = M.near;
    /* 지도 단지 창의 '이번 달' 세 칸과 '동네' 칸을 짧게(2026-12-25 사용자: 소개 페이지는 함축적으로, 상세보기를 누르면 지도의 그 칸으로). 셈과 글은 지도의 near/block.html 그대로. 자료가 없거나 못 받으면 칸을 뺌 */
    const fill = (id, f) => { const E = $(id); if (E) f(E, E.dataset.n, t => `../../okjeong/#apt=${E.dataset.s}&tab=${t}`).then(ok => { if (ok) E.classList.add('ok'); else E.remove(); }).catch(e => { console.warn(id, e); if (id === 'tp' && window.__wtNo) window.__wtNo(E); else E.remove(); }); }, MORE = '<span class="lvB">상세보기 ›</span>', mv = u => u ? ` <i class="lvD${u.up < 0 ? ' dn' : ''}" role="img" aria-label="${u.d}보다 ${Math.abs(u.up)}계단 ${u.up > 0 ? '위' : '아래'}">${u.up > 0 ? '▲' : '▼'}${Math.abs(u.up)}</i>` : '', esc = s => String(s).replace(/[&<>"]/g, c => '&#' + c.charCodeAt(0) + ';');
    const key2 = t => t.replace(/\s+/g, ''), josa = t => { const s = t.replace(/\(.*?\)|\s+$/g, ''), c = s.charCodeAt(s.length - 1); return c >= 0xac00 && c <= 0xd7a3 ? ((c - 0xac00) % 28 ? '과' : '와') : '와'; };
    fill('nwM', async (E, name, url) => {
      const T = await N.month(name); if (T.length < 2) return false; E.style.gridTemplateColumns = `repeat(${T.length},1fr)`;
      E.innerHTML = T.map(t => `<a href="${url(t.k)}" data-c="이번 달 / ${{ pop: '주민', fee: '관리비', price: '거래' }[t.k]}"><small>${t.t}</small><b>${t.b}</b><small>${t.s}</small>${MORE}</a>`).join(''); return true;
    });
    /* 첫 화면(2026-12-25 사용자: 스크롤 없이 바로 보이게): 거주 점수와 '이런 분께 잘 맞아요'. 글은 지도의 fit/block.html 그대로, 좁은 화면에서 긴 까닭은 말줄임(누르면 지도에서 전부) */
    fill('tp', async (E, name, url) => {
      const [q, L] = await Promise.all([M.one(name), M.fit.best(name).catch(() => [])]); if (!q.live && !q.fut) return false;   // 짓는 중인 곳은 2032년 거주 점수만(2026-12-26 사용자: 모든 아파트에)
      const row = (c, e, t, r, tab, go) => `<div class="lvR lvL${c}"><a class="lvG" href="${url(go)}" data-c="${t} 순위 보기"><span class="lvE">${e} </span>${t.replace(/^(\d+년) (.+)$/, '<span class="lvM">$1 <span>$2</span></span>')} <b>${r.s}점</b>${r.place ? `<i class="lvN">${r.place}${mv(r.up)}</i>` : '<i class="lvO">순위</i>'}</a><a href="${url(tab)}" aria-label="${t} 상세보기" data-c="${t} 상세보기">${MORE}</a></div>`;
      E.innerHTML = (q.live ? `${row('', '🏡', '거주 점수', q.live, 'live', 'rank')}<p class="lvZ">${q.live.say}</p>` : '')
        + (q.fut ? `${row(' lvF', '🚀', `${q.fut.year}년 거주 점수`, q.fut, 'fut', 'frank')}<p class="lvZ">${q.fut.why}${q.live ? '' : '. 역과 학교가 일정대로 문을 연다고 보고 계산한 점수예요'}</p>` : '')
        + (q.live ? `<a class="lvU" href="${url('live')}" data-c="거주 점수 상세보기">👆 누르면 ${q.live.n}가지 항목 점수와 분석이 나와요</a>` : '')
        + (q.live && L.length ? `<a class="ftG" href="${url('info')}" data-c="이런 분께 상세보기"><b>👍 이런 분께 잘 맞아요</b>${L.map(r => `<span>${r.who}<small>${r.say}</small></span>`).join('')}${L.more ? `<em>장점 ${L.more}가지 더 보기 ›</em>` : ''}</a>` : ''); return true;
    });
    /* 이름 아래 오른쪽: 많이 본 순위와 오른 계단 수(2026-12-27 사용자). 양주시 30위 안만, 내린 것은 지도의 순위 창에서만 보임 */
    fill('vw', async (E, name, url) => {
      const q = await M.rank.seen(name); if (!q) return false; const up = q.up > 0 ? q.up : 0;
      E.innerHTML = `<a href="${url('vrank')}" aria-label="최근 7일 많이 본 아파트 ${q.no}위${up ? `, 하루 전보다 ${up}계단 위` : ''}. 순위 보기" data-c="많이 본 순위 보기">많이 본 아파트 <b>${q.no}위</b>${up ? ` <i>▲${up}</i>` : ''} ›</a>`; return true;
    });
    /* 사는 사람 한 줄(2026-12-25 사용자) */
    fill('ftM', async (E, name, url) => {
      const p = await M.fit.pop(name); if (!p) return false;
      E.innerHTML = `<a class="nwL" href="${url('pop')}" data-c="사는 사람 상세보기"><span><b>👨‍👩‍👧 어떤 사람들이 살까요?</b><small>${p.head}</small></span>${MORE}</a>`; return true;
    });
    /* 관리비가 같은 지역 평균보다 많은지 적은지 한 줄(2026-12-26 사용자). 셈과 글은 지도의 near/block.html vs 그대로, 지도의 관리비 칸을 처음 열었을 때와 같은 숫자 */
    fill('nwV', async (E, name, url) => {
      const q = N.vs(await M.rank.calc.fee(), name, -1); if (!q) return false; const [w, s] = N.vsHead(q);
      E.innerHTML = `<a class="nwL" href="${url('fee')}" data-c="관리비 견주기 상세보기"><span><b>💰 관리비가 ${w}${q.word ? '보다' : '과'} ${s}</b><small>${+q.m.slice(4)}월 우리 아파트 ${q.me}만 원, ${q.sort === 'same' ? `${q.reg} 전용 ${q.size}㎡ 평균` : `${q.reg} 평균`} ${q.av}만 원</small></span>${MORE}</a>`; return true;
    });
    /* 항목별 관리비와 지금 맡은 업체(2026-12-31). 셈은 지도의 cost/block.html 그대로. 경비·청소·승강기만 짧게, 나머지는 지도에서 */
    fill('coS', async (E, name, url) => {
      const Q = M.cost; await Q.load(); const F = await M.rank.calc.fee(), k = name.replace(/\s+/g, ''), D = {}; for (const a in F) D[a.replace(/\s+/g, '')] = F[a]; const d = D[k]; if (!d || !d.hh) return false;
      const R = Q.rows(D, name, 1 / d.hh, ((d.ty || []).reduce((a, t) => a + t[0] * t[2], 0) || d.area) / d.hh); if (!R) return false; const X = Q.deals(name, R), L = ['Guard', 'Cleaning', 'ElevatorMntnc'].map(i => R.find(r => r.k === i)).filter(r => r.all > 0); if (!L.length) return false;
      E.innerHTML = L.map(r => { const x = X && X.now[r.k]; return `<a class="nwL" href="${url('fee')}&to=${r.k}" data-c="관리비 항목 / ${Q.N[r.k][1]}"><span><b>${Q.N[r.k][0]} ${Q.N[r.k][1]} ${Q.won(r.v)}</b><small>${r.m ? `양주 가운데값 ${Q.won(r.m)}` : '한 집 한 달 평균'}${x && x.c[2] ? ` · ${esc(x.c[2])}` : ''}</small></span>${MORE}</a>`; }).join(''); return true;
    });
    /* 입주 전이거나 실제 자료가 아직 없는 아파트의 예상 관리비와 인구(2026-12-28 사용자). 셈은 지도의 near/block.html est 그대로, 실제 자료가 나오면 두 줄이 저절로 사라짐 */
    const est = N.est, EST = '<i class="esI">예상</i> ';
    fill('esF', async (E, name, url) => {
      const e = await est(name); if (!e || !e.fee) return false; const q = e.fee.size[e.fee.first];
      E.innerHTML = `<a class="nwL" href="${url('fee')}" data-c="예상 관리비 상세보기"><span><b>💰 ${e.inn ? '관리비는 얼마쯤 나올까요?' : '입주하면 관리비는 얼마일까요?'}</b><small>${EST}전용 ${q.s}㎡ 한 달 평균 약 ${q.avg}만 원, ${q.top + 1}월은 약 ${q.m[q.top]}만 원</small></span>${MORE}</a>`; return true;
    });
    fill('esP', async (E, name, url) => {
      const e = await est(name); if (!e || !e.pop) return false; const n = v => v.toLocaleString('ko-KR');
      E.innerHTML = `<a class="nwL" href="${url('pop')}" data-c="예상 인구 상세보기"><span><b>👨‍👩‍👧 입주가 끝나면 몇 명이 살까요?</b><small>${EST}약 ${n(e.pop.p)}명${e.pop.po ? '(오피스텔 포함)' : ''}, 0~9세 아이 약 ${n(e.pop.kid)}명</small></span>${MORE}</a>`; return true;
    });
    /* 집값 영수증(2026-12-29 사용자 "집값 영수증도 같은 맥락으로 지도 상세페이지에서"): 까닭의 몫은 가리고, 누르면 지도의 비교 화면에서 그 영수증이 바로 열림. 셈은 지도의 rcp/block.html 그대로 */
    fill('rcQ', async (E, name) => {
      const r = await M.rcp.pair(name); if (!r) return false; const up = key2(r.hi) === key2(name), won = M.rank.calc.won;
      E.innerHTML = `<a class="dgQ rcQ" href="../../okjeong/#apt=${E.dataset.s}&tab=vs&vs=${r.slug}&to=rcp&b=${r.band}" data-c="상세보기 / 집값 영수증"><b>🧾 ${esc(r.other)}${josa(r.other)} ${won(r.d)} 원 차이, 왜 날까요?</b><ul aria-hidden="true"><li>🚇 역<i>???만</i></li><li>🏗️ 지은 해<i>???만</i></li><li>🏢 세대수<i>???만</i></li><li>🎒 학교·학원<i>???만</i></li></ul><small>전용 ${Math.floor(Math.min(...r.a) + 1e-6)}㎡끼리 견주면 우리 단지가 더 ${up ? '비싸요' : '저렴해요'}. 집값 영수증 펼쳐 보기 ›</small></a>`; return true;
    });
    let jb = null;   // 일하는 사람 수(2026-12-31, 지도의 jobs/block.html과 같은 자료)
    fill('nwN', async (E, name, url) => {
      const [S, D, C] = await Promise.all([N.soon(name), N.dong(name).catch(() => null), M.sch.careOf(name).catch(() => null)]), R = []; { const h = await M.shop.line(name).catch(() => null); if (h) R.push(['🏪 우리 동네 가게', (h.near ? '걸어갈 만한 곳에 ' : '우리 동네는 ') + h.h.replace(/<\/?b>/g, ''), '우리 동네 가게']); } { const J = await (jb || (jb = fetch('../../okjeong/jobs.json', { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).catch(() => null))), s = J && J.site[name], d = J && J.apt[name], q = d && J.dong[d]; if (s) R.unshift(['👷 지금 짓는 중', `${s.n.toLocaleString('ko-KR')}명이 짓고 있어요`, '공사장 인원', 'info']); if (q && q.n) R.push(['💼 우리 동네 일자리', `${d}에서 ${q.n.toLocaleString('ko-KR')}명이 일해요`, '동네 일자리']); } if (C) R.push(['🤝 돌봄센터', C.in.length ? `단지 안에 있어요 (${esc(C.in[0].t)})` : C.plan ? `단지 안에 생길 예정${C.plan.at ? ` (${esc(C.plan.at)})` : ''}` : `${esc(C.near[0].c.s)} ${C.near[0].t} ${C.far(C.near[0].d)}`, '돌봄센터 상세보기', 'info']); if (S.length) R.push(['🚧 가까운 곳에 생겨요', `${esc(S[0].n)} ${S[0].d}${S.length > 1 ? ` 외 ${S.length - 1}곳` : ''}`, '생길 것 상세보기']); if (D) R.push(['🏢 우리 동은 어디와 가까울까요?', '초등학교, 역, 큰길까지 동마다 거리', '동 상세보기']); if (!R.length) return false;
      E.querySelector('div').innerHTML = R.map(r => `<a class="nwL" href="${url(r[3] || 'near')}" data-c="${r[2]}"><span><b>${r[0]}</b><small>${r[1]}</small></span>${MORE}</a>`).join(''); return true;
    });
    if (box) (async () => {
      const q = await M.one(box.dataset.n); if (!q.rank.length && !q.kid.length) { box.remove(); return; }   // 짓는 중인 곳은 칸을 뺌
      const url = t => `../../okjeong/#apt=${box.dataset.s}&tab=${t}`, more = '<span class="lvB">상세보기 ›</span>';
      box.querySelector('.lvW').outerHTML = (q.rank.length ? `<div class="lvC">${q.rank.map(r => `<a${r.soft ? ' class="lvS"' : ''} href="${url(r.tab)}" aria-label="${r.say}${r.up ? `, ${r.up.d}보다 ${Math.abs(r.up.up)}계단 ${r.up.up > 0 ? '위' : '아래'}` : ''}" data-c="등수 상세보기">${r.t}${mv(r.up)}</a>`).join('')}</div>` : '')
        + (q.kid.length ? `<h3>👶 아이와 살기 점수</h3><div class="lvK">${q.kid.map((k, i) => `<a href="${url('kid' + i)}" data-c="아이와 살기 상세보기"><span>${k.t}</span>${k.s == null ? '<b class="no">자료 없음</b>' : `<b>${k.s}점</b>`}${k.est && k.s != null ? '<small>예상</small>' : ''}${more}</a>`).join('')}</div>` : '')
        + '<p>참고용 점수예요. 누르면 3D 지도에서 순위와 이유를 볼 수 있어요.' + (u => u ? `<span class="lvX"> ▲▼는 ${u.d} 순위와 견준 변화예요.</span>` : '')([...q.rank, q.live, q.fut].map(r => r && r.up).find(Boolean)) + '</p>';
      box.classList.add('ok'); box.hidden = false;
      /* 등수는 지도의 아파트 창과 똑같이 높은 것부터 딱 한 줄(2026-12-25 사용자). 넘치는 것은 숨김 */
      const fit = () => { const E = [...box.querySelectorAll('.lvC a')]; for (const a of E) a.hidden = false; const i = E.findIndex(a => a.offsetTop > E[0].offsetTop); if (i > 0) for (const a of E.slice(i)) a.hidden = true; const x = box.querySelector('.lvX'); if (x) x.hidden = !document.querySelector('.tp .lvD,.lvC a:not([hidden]) .lvD'); };   // 안내 글은 ▲▼가 보일 때만
      fit(); addEventListener('resize', fit); if (document.fonts) document.fonts.ready.then(fit);
    })().catch(e => { console.warn('등수와 점수', e); box.classList.add('ok'); const w = box.querySelector('.lvW'); if (w) w.textContent = '점수를 불러오지 못했어요. 잠시 뒤 페이지를 다시 열어 주세요.'; });
  }
}
