"""시설 모아보기 페이지(2026-12-28 사용자): 소아과·유치원·어린이집·돌봄센터·학교 → fac/ped/, fac/kinder/, fac/daycare/, fac/care/, fac/school/. page.py가 단지 소개 페이지와 함께 부름. 한 곳씩의 페이지는 만들지 않음(사용자 카드 "모아보기만")
자료는 지도와 같음: okjeong/hosp.json(소아과), kinder.json, daycare.json(어린이집, kid.py가 날마다 적음), care.json, 학교 숫자는 지도(sch/block.html의 S)와 이름 검색 목록에서 읽음. 새 시설·새 학교는 할 일 없음
- 지도로 가는 주소는 deep/block.html의 fac()이 읽음: #ov=종류&tab=ov(한눈에 보기) / #fac=종류.이름&at=x,z,40&tab=fac(그 시설의 창)
- 고르기와 소아과의 '지금 진료 중'은 fac/f.js. 안 켜져도 목록은 모두 보임
- 맨 위 사진: 지도의 한눈에 보기를 찍음(page_shot.js), 이름 = <종류>.<몇 곳>.jpg라 수가 바뀐 날만 다시 찍음
"""
import collections, glob, html, json, math, os
from urllib.parse import quote
from page_aca import ROAD

BASE = 'https://bangkoke-git.github.io/city/'
esc = lambda t: html.escape(str(t), quote=True)
AREA = [('옥정신도시', '옥정'), ('회천신도시·덕계동', '회천·덕계'), ('덕정·고암동', '덕정·고암'), ('고읍지구', '고읍'), ('삼숭동', '삼숭'), ('양주역 둘레', '양주역')]
KIND = {   # 주소에 쓰는 이름: (지도 안의 종류, 그림, 이름, 표시 색). 게시한 뒤 주소는 바꾸지 말 것
    'ped': ('ped', '🏥', '소아과', '#b3261e'), 'kinder': ('kin', '🐥', '유치원', '#7a5a00'), 'daycare': ('day', '🧸', '어린이집', '#c2306b'), 'care': ('care', '🤝', '돌봄센터', '#0b6e7f'), 'school': ('sch', '🎒', '학교', '#237a36')}
ten = lambda v: f'{math.floor(v * 10 + 0.5 + 1e-9) / 10:.1f}'   # 지도의 (v + 1e-9).toFixed(1)과 같게
n = lambda v: f'{v:,}'
mi = lambda v: int(v[:2]) * 60 + int(v[2:])


def tm(v):   # 지도의 tm()과 같은 글: 0830 → 오전 8시 30분
    h, q = divmod(mi(v), 60)
    return ('밤 12' if h == 24 else '낮 12' if h == 12 else f'오후 {h - 12}' if h > 12 else f'오전 {h}') + '시' + (f' {q}분' if q else '')


span = lambda t: ' ~ '.join(tm(v) for v in t.split('-')) if t else ''
row = lambda t, v, s='': f'<div><dt>{t}</dt><dd>{esc(v)}{f"<small>{esc(s)}</small>" if s else ""}</dd></div>' if v else ''
tel = lambda t: f'<a class="b v" href="tel:{"".join(c for c in t if c in "+0123456789")}" data-c="전화 걸기">📞 {esc(t)}</a>' if t else ''


class Item:
    """목록 한 줄. n 이름, x·z 지도 자리, sub 이름 아래 글, tag 오른쪽 표시, dl 펼친 요약, tel, more 지도에서 더 볼 수 있는 것, k 두 번째 고르기의 글자들, extra 줄에 더 적을 속성"""
    def __init__(s, name, x, z, reg, sub, dl, more, k='', tag='', phone='', extra=''):
        s.n, s.x, s.z, s.reg, s.sub, s.dl, s.more, s.k, s.tag, s.tel, s.extra = name, x, z, reg, sub, dl, more, k, tag, phone, extra


def peds(get, region):
    D, out = get('hosp'), []
    for name, h in D['h'].items():
        if not h.get('ped') or not h.get('p') or h.get('er') == 1:   # 지도의 isP와 같게
            continue
        H, wk = h['h'], []
        if len(set(H[:5])) == 1:
            wk.append(('월~금', H[0]))
        else:
            wk += [(d + '요일', H[i]) for i, d in enumerate('월화수목금')]
        wk += [('토요일', H[5]), ('일요일', H[6]), ('공휴일', H[7])]
        lun = ', '.join(f'{d} {span(v)}' for d, v, s in zip(('평일', '토요일'), h.get('lun') or [], (H[0], H[5])) if v and s and mi(v[5:]) < mi(s[5:]))
        sp = next((c for t, c in h.get('sp') or [] if t == '소아청소년과'), 0)
        fl = '·'.join(f'{v}층' if v > 0 else '지하' for v in h.get('fl') or [])
        at = {'h': H, 'lun': h.get('lun') or [], 'rcv': h.get('rcv') or []}
        out.append(Item(name, *h['p'], region(h['addr'], *h['p']),
                        f"월~금 {span(H[0])}" if len(set(H[:5])) == 1 and H[0] else '요일마다 시간이 달라요', ''.join(row(d, span(v) or '쉬어요') for d, v in wk) + row('점심시간', lun) + row('소아과 전문의', f'{sp}명' if sp else '') + row('위치', ' '.join(t for t in (h.get('bn'), fl) if t) or h['addr'], h['addr'] if h.get('bn') or fl else ''),
                        '가까운 약국, 접수 시간, 주차', ' '.join(k for k, v in (('sat', H[5]), ('sun', H[6] or H[7]), ('night', any(v and mi(v[5:]) >= 1200 for v in H[:5]))) if v), '', h.get('tel', ''), f' data-h="{esc(json.dumps(at, separators=(",", ":")))}"'))
    at = max(h['at'] for h in D['h'].values() if h.get('ped'))
    return sorted(out, key=lambda q: q.n), dict(D=D, at=f'{int(at[4:6])}월 {int(at[6:])}일', src='출처: 국립중앙의료원, 건강보험심사평가원. 진료 시간은 바뀔 수 있으니 가기 전에 병원에 전화로 확인해 주세요. 이름에 소아청소년과가 들어가고 소아청소년과 전문의가 있는 병원을 모았어요.')


def kinders(get, region):
    D, out = get('kinder'), []
    T = {'초등학교 병설': ('p', '공립 병설', '초등학교 안에 있는 공립 유치원'), '공립 단설': ('p', '공립 단설', '건물을 따로 쓰는 공립 유치원')}
    for r in D['k']:
        X, al = (r[10] if len(r) > 10 else None) or [], sum(r[5])
        g = lambda i: X[i] if len(X) > i and X[i] else 0
        cl, body = g(7) - g(8), al - r[5][4]   # 한 반 아이 = 특수반을 뺀 아이 ÷ 특수반을 뺀 반(지도의 KM과 같게)
        room = ten(body / cl) if body and cl > 0 else ''
        k, t, s = T.get(r[1], ('s', '사립', ''))
        age = ', '.join(f'{a} {v}명' for a, v in zip(('만 3세', '만 4세', '만 5세', '섞인 반', '특수반'), r[5]) if v)
        out.append(Item(r[0], r[7], r[8], region(r[3].replace('경기도 양주시 ', ''), r[7], r[8]), f'아이 {n(al)}명' + (f' · 한 반 {room}명' if room else ''),
                        row('다니는 아이', f'{n(al)}명', age) + row('정원', f'{n(r[4])}명' if r[4] else '', f'{n(r[4] - al)}자리가 남아 있어요. 달마다 바뀌니 유치원에 물어보세요' if r[4] > al else '') + row('한 반 아이', f'{room}명' if room else '', '특수반은 빼고 셌어요' if g(8) else '') + row('종류', t, s) + row('운영 시간', span(r[6])) + row('주소', r[3].replace('경기도 양주시 ', '')),
                        '같은 종류 평균과 견준 분석, 선생님, 안전 점검', k, f'<em class="t {k}">{t}</em>', r[2]))
        out[-1].v = al
    return sorted(out, key=lambda q: (-q.v, q.n)), dict(src=f"출처: 유치원알리미 {D['at'][:4]}년 {D['at'][4:]}차 공시. 원비는 정부 공개 자료로 받을 수 없어 적지 않았어요.")


def daycares(get, region):   # 숫자와 글은 지도의 어린이집 창(sch/block.html openD)과 같게. 줄의 뜻도 거기에
    D, out = get('daycare'), []
    T = {'국공립': ('dg', '나라나 시가 세운 곳'), '민간': ('dm', '개인이나 단체가 운영하는 곳'), '가정': ('dh', '아파트 같은 집에서 운영하는 작은 곳(정원 20명까지)'), '직장': ('dj', '회사가 직원의 아이를 위해 만든 곳')}
    SP = {'야간연장형': '야간 연장', '장애아통합': '장애아 통합', '장애아전문': '장애아 전문', '시간제보육': '시간제'}
    who = '만 0세,만 1세,만 2세,만 3세,만 4세,만 5세,영아 섞인 반,유아 섞인 반,특수반'.split(',')
    for r in D['c']:
        k, say = T[r[1]]
        al, t, left, w = r[5], r[14] + r[15], r[4] - r[5], sum(r[13]) if r[13] else None
        per = ten(al / t) if al >= 5 and t else ''
        out.append(Item(r[0], r[6], r[7], region(r[3], r[6], r[7]), (f'아이 {n(al)}명' if al else '아직 다니는 아이가 없어요') + (f' · 선생님 한 명당 {per}명' if per else ''),
                        row('다니는 아이', f'{n(al)}명' if al else '', ', '.join(f'{a} {v}명' for a, v in zip(who, r[12]) if v)) + row('정원', f'{n(r[4])}명' if r[4] else '', f'{n(left)}자리가 남아 있어요. 그 나이 반은 찼을 수 있으니 입소는 전화로 확인하세요' if left > 0 else '남은 자리가 없어요') + row('입소 대기', f'{n(w)}명' if w else '', '한 아이가 여러 곳에 함께 신청할 수 있어요') + row('선생님', f'{t}명' if t else '', f'한 명이 아이 {per}명을 돌보는 셈이에요' if per else '')
                        + row('보육실', f'{r[18]}개' if r[18] else '', f'아이 한 명당 {ten(r[19] / al)}㎡' if al >= 5 and r[19] else '') + row('특별한 보육', ', '.join(SP[v] for v in r[10].split(',') if v in SP)) + row('종류', r[1], say) + row('주소', r[3]),
                        '같은 종류 평균과 견준 분석, 선생님 근속, 놀이터와 CCTV', k, f'<em class="t {k}">{r[1]}</em>', r[2]))
        out[-1].v = al
    return sorted(out, key=lambda q: (-q.v, q.n)), dict(at=f"{int(D['at'][4:6])}월 {int(D['at'][6:])}일", src='출처: 어린이집정보공개포털. 날마다 새벽에 새로 확인해요. 통학차량과 여는 시간은 정부 공개 자료로 받을 수 없어 적지 않았어요.')


def cares(get, region):
    D, out = get('care'), []
    for c in D['c']:
        d = c['k'] == 'd'
        out.append(Item(c['n'], c['p'][0], c['p'][1], region(c['a'], *c['p'][:2]), c['a'].split(' (')[0],
                        row('다닐 수 있는 아이', '만 6~12세 초등학생' if d else '돌봄이 필요한 18세 미만', '부모의 소득은 보지 않아요' if d else '중위소득 100% 이하(나라에서 정한 중간 소득) 가정의 초·중학생이 먼저예요') + row('비용', '한 달 10만 원 이내' if d else '무료가 원칙', '급식·간식비는 따로 내요' if d else '소득 기준을 넘는 가정은 한 달 10만 원 안에서 낼 수 있어요') + row('학기 중 평일', span(c.get('tm')) or '전화로 확인') + row('방학 평일', span(c.get('va')) or '전화로 확인') + row('토요일', span(c.get('sat') or '0900-1500') if c.get('sat') or c.get('hub') else '', '급할 때 맡기는 긴급돌봄이에요') + row('정원', f"{c['cap']}명" if c.get('cap') else '') + row('위치', c['a'], c.get('ap', '')) + ('' if c.get('tel') else row('전화', D['ask'][1], f"센터 번호를 찾지 못해 {D['ask'][0]} 번호를 적었어요")),
                        '신청하는 방법, 가까운 초등학교와 아파트', c['k'], f'<em class="t {c["k"]}">{"다함께돌봄" if d else "지역아동센터"}</em>', c.get('tel', '')))
    y, m, d = D['at'].split('-')
    return sorted(out, key=lambda q: ([a for a, _ in AREA].index(q.reg), q.k, q.n)), dict(src=f'출처: 양주시, 경기도, 언론 보도({y}년 {int(m)}월 {int(d)}일에 확인). 시간과 비용은 바뀔 수 있으니 가기 전에 전화로 확인해 주세요.')


def schools(S, SCH, region):
    out = []
    for name, x, z in SCH:
        s = S.get(name)
        if s is None:
            continue
        k = 'e' if name.endswith('초등학교') else 'h1' if name.endswith('고등학교') else 'm1' if name.endswith('중학교') else 's1'
        more = '급식, 학사일정, 선생님과 도서관' + {'e': ', 배정 아파트', 'm1': ', 졸업생이 간 학교', 'h1': ', 졸업생이 간 대학 종류'}.get(k, '')
        if isinstance(s, str):
            it = Item(name, x, z, region('', x, z), s, row('학생 수', '아직 공시 전', s), more, k); it.v = -1
        else:
            all_, over = len(s) > 5 and s[5] == 1, k != 's1' and s[2] >= 28   # 과밀 = 한 반 28명부터(지도의 LIMIT)
            it = Item(name, x, z, region('', x, z), f'학생 {n(s[0])}명 · 한 반 {ten(s[2])}명',
                      row('전교생', f'{n(s[0])}명', ', '.join(f'{i + 1}학년 {n(v)}명' for i, v in enumerate(s[3]))) + row('학급', f'{s[1]}개', '특수학급까지 넣은 수예요' if all_ else '' if k == 's1' else '특수학급은 뺀 수예요') + row('한 반 평균', f'{ten(s[2])}명', '특수학교는 기준이 달라 과밀을 따지지 않아요' if k == 's1' else '한 반 평균이 28명을 넘거나 같으면 과밀이에요(교육부 기준)' if over else ''), more, k, '<em class="t o">과밀</em>' if over else '')
            it.v = s[0]
        out.append(it)
    return sorted(out, key=lambda q: (-q.v, q.n)), dict(src='출처: 학교알리미 2026년 공시. 한 반 평균은 학교에 따라 특수학급을 넣거나 뺀 숫자라 조금 다를 수 있어요.')


TEXT = {   # 두 번째 고르기 [(글자, 이름)], 차례 설명, 설명 글
    'ped': ([('', '전체'), ('now', '지금 진료 중'), ('night', '평일 밤 8시 이후'), ('sat', '토요일'), ('sun', '일요일·공휴일')], '언제 갈 수 있나요?', '가나다순이에요.', '지금 진료 중인지, 토요일과 일요일에 여는지 바로 확인하세요.'),
    'kinder': ([('', '전체'), ('p', '공립'), ('s', '사립')], '어떤 유치원을 찾으세요?', '아이가 많은 순서예요.', '아이 수와 한 반 아이 수, 공립인지 사립인지 비교해 보세요.'),
    'daycare': ([('', '전체'), ('dg', '국공립'), ('dm', '민간'), ('dh', '가정'), ('dj', '직장')], '어떤 어린이집을 찾으세요?', '아이가 많은 순서예요.', '다니는 아이와 남은 자리, 선생님 한 명당 아이 수를 비교해 보세요.'),
    'care': ([('', '전체'), ('d', '다함께돌봄센터'), ('j', '지역아동센터')], '어떤 센터를 찾으세요?', '동네별로 모은 순서예요.', '학교가 끝난 뒤 아이를 돌봐 주는 곳이에요.'),
    'school': ([('', '전체'), ('e', '초등학교'), ('m1', '중학교'), ('h1', '고등학교')], '어떤 학교를 찾으세요?', '학생이 많은 순서예요.', '학생 수와 한 반 학생 수를 비교해 보세요.')}


def photo(k):
    f = glob.glob(f'fac/img/{k}.*.jpg')
    return f[-1].replace(os.sep, '/') if f else ''


def data(get, S, SCH, area):
    region = lambda ad, x, z: next((r for w, r in ROAD if ad.startswith(w)), '') or area(x, z)
    return {'ped': peds(get, region), 'kinder': kinders(get, region), 'daycare': daycares(get, region), 'care': cares(get, region), 'school': schools(S, SCH, region)}


def shots(D):   # {이름: page_shot.js에 줄 값}. 사진 이름에 몇 곳인지가 들어 있어 수가 바뀌면 다시 찍음
    return {f'fac/{k}': {'ov': KIND[k][0], 'n': len(L), 't': f'양주 {KIND[k][2]} {len(L)}곳', 'c': KIND[k][3], 'P': [[q.x, q.z] for q in L]} for k, (L, _) in D.items()}


need = lambda D, want: {k: v for k, v in shots(D).items() if k in want or photo(k[4:]) != f"fac/img/{k[4:]}.{v['n']}.jpg"}


def mid(L):   # 그 동네 시설들의 한가운데(지도가 거기서 열림)
    X, Z = [q.x for q in L], [q.z for q in L]
    return f'{round((min(X) + max(X)) / 2)},{round((min(Z) + max(Z)) / 2)}'


def page(k, L, M, D, aca, shell):
    kind, ic, name, _ = KIND[k]
    opts, ask, order, intro = TEXT[k]
    R = [(a, t, [q for q in L if q.reg == a]) for a, t in AREA]
    R = [r for r in R if r[2]]
    has = lambda q, o: o in q.k.split()
    btn = lambda attr, v, t, c, cat, on, more='': f'<button type="button" data-{attr}="{v}" data-c="{cat} / {t}" aria-pressed="{"true" if on else "false"}"{more}>{t}{f"<small>{c}</small>" if c != "" else ""}</button>'
    li = lambda q: f'''<li data-a="{esc(q.reg)}" data-k="{q.k}"{q.extra}><details><summary data-c="요약 펼치기"><span><b>{esc(q.n)}</b><small>{esc(q.sub)}</small></span>{q.tag}</summary>
<dl>{q.dl}</dl>
<p class="go">{tel(q.tel)}<a class="b" href="../../okjeong/#fac={kind}.{quote(q.n)}&amp;at={round(q.x)},{round(q.z)},40&amp;tab=fac" data-c="지도에서 자세히 보기">3D 지도에서 자세히 보기<small>{esc(q.more)}</small></a></p></details></li>'''
    img = photo(k)
    others = [(o, f'{KIND[o][1]} {KIND[o][2]} {len(D[o][0])}곳') for o in KIND if o != k]
    body = f'''<header><a href="../../apt/" data-c="아파트 목록 보기">양주 아파트 목록</a></header>
<main>
<h1>{ic} 양주 {name} {len(L)}곳</h1>
<p class="w">{intro}</p>
<figure><img src="../../{img}" width="1200" height="630" alt="양주 {name} {len(L)}곳의 위치를 3D 지도에 표시한 모습"></figure>
<p class="go"><a class="b" id="mp" href="../../okjeong/#ov={kind}&amp;at={mid(L)},600&amp;tab=ov" data-c="한눈에 보기">3D 지도에서 한눈에 보기</a><button type="button" data-c="링크 복사" id="cp">링크 복사</button></p>
<section class="pick"><h2>어느 동네를 볼까요?</h2>
<div class="ch" id="ar" role="group" aria-label="동네 고르기">{btn('a', '', '전체', len(L), '동네', True, f' data-at="{mid(L)}"')}{''.join(btn('a', esc(a), t, len(q), '동네', False, f' data-at="{mid(q)}"') for a, t, q in R)}</div>
<h2>{ask}</h2>
<div class="ch" id="ki" role="group" aria-label="{ask}">{''.join(btn('k', o, t, '' if o == 'now' else len(L) if not o else sum(has(q, o) for q in L), '고르기', not o, ' hidden' if o == 'now' else '') for o, t in opts)}</div></section>
<section id="ls"><h2 id="hd" role="status" data-n="{name}">{name} {len(L)}곳</h2>
<p class="so">{order} 누르면 요약이 펼쳐져요.</p>
<ul class="fa">
{chr(10).join(li(q) for q in L)}
</ul><p class="no" id="em" hidden>고른 조건에 맞는 곳이 없어요. 다른 동네나 조건을 골라 보세요.</p></section>
<section><h2>다른 시설도 모아 봤어요</h2>
<ul class="ot">{''.join(f'<li><a href="../{o}/" data-c="다른 모아보기">{t}</a></li>' for o, t in others)}<li><a href="../../aca/" data-c="다른 모아보기">📚 학원 {aca}곳</a></li></ul></section>
</main>
<footer>{f"<time>{M['at']}</time>에 확인한 자료예요. " if M.get('at') else ''}{esc(M['src'])}</footer>'''
    if k == 'ped':
        body += f'\n<script type="application/json" id="hol">{json.dumps(M["D"]["hol"])}</script>'
    c = collections.Counter(q.reg for q in L)
    title = f'양주 {name} {len(L)}곳 | ' + {'ped': '지금 진료 중·토요일·일요일 여는 곳', 'kinder': '아이 수·한 반 인원·공립 사립', 'daycare': '국공립·민간·가정 정원과 남은 자리', 'care': '다함께돌봄·지역아동센터 위치와 시간', 'school': '초등·중등·고등 학생 수와 한 반 인원'}[k]
    desc = intro + ' ' + ', '.join(f'{t} {c[a]}곳' for a, t in AREA if c[a]) + '. 3D 지도에서 위치까지 한눈에 볼 수 있어요.'
    ld = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': f'양주 {name}', 'numberOfItems': len(L), 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': q.n} for i, q in enumerate(L)]}
    return shell(title, desc, f'{BASE}fac/{k}/', img, f'양주 {name} 위치를 표시한 3D 지도', body, ld)


def links(D):   # 아파트 목록에서 모아보기로 가는 단추
    return '<p class="go fcL">' + ''.join(f'<a class="b v" href="../fac/{k}/" data-c="{KIND[k][2]} 모아보기">{KIND[k][1]} {KIND[k][2]} {len(L)}곳</a>' for k, (L, _) in D.items()) + '</p>\n'


def make(D, aca, shell, save):
    """→ 사이트맵에 넣을 [(주소, 바뀌었는지)]. 사진이 아직 없는 종류는 다음에"""
    return [(f'{BASE}fac/{k}/', save(f'fac/{k}/index.html', page(k, L, M, D, aca, shell))) for k, (L, M) in D.items() if photo(k)]
