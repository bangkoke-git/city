"""학원 상권과 학원 소개 페이지(2026-12-27 사용자). page.py가 단지 소개 페이지와 함께 부름 → aca/index.html(모두 모은 목록), aca/<상권 짧은 이름>/, aca/<학원 주소>/
자료: okjeong/aca.json(날마다 04:13에 새로 받음)과 지도의 상권 표(aca/block.html의 AREA, 게시된 okjeong/index.html에서 읽음). 새 학원·새 상권은 할 일 없음
- 학원 주소 = 이름을 셈한 일곱 글자(slug). 지도의 학원 창(aca/block.html의 slug)과 똑같은 셈이라 고치면 두 곳을 함께. 이름이 같으면 주소도 늘 같음
- 검색에 올리는 학원(rich) = 과목이 있고, 수강료·대상·전화 가운데 하나라도 있는 곳. 나머지는 페이지는 있지만 noindex이고 sitemap.xml에서도 빠짐. 자료가 채워지면 다음 날 저절로 올라감
- 자료에서 사라진 학원의 페이지는 지우지 않고 안내로 바꿈(카페에 올린 링크가 없는 페이지가 되지 않게)
- 사진: 상권과 건물마다 한 장(page_shot.js), 이름 = 자리로 셈한 글자. 지도에 건물이 없는 학원은 상권 사진, 그것도 아니면 가장 가까운 단지 사진
"""
import collections, glob, html, json, math, os, re

BASE = 'https://bangkoke-git.github.io/city/'
KIND = [('m', '수학'), ('e', '영어·외국어'), ('k', '국어·논술'), ('x', '과학·사회'), ('u', '음악'), ('a', '미술'), ('d', '무용·댄스'), ('o', '기타 예체능'), ('z', '과목 미표시')]
KN, LV = dict(KIND), {'유': '유아', '초': '초등', '중': '중등', '고': '고등'}
esc = lambda t: html.escape(str(t), quote=True)
OUT = 'aca'
ROAD = [('고암길', '덕정·고암동'), ('부흥로 2152', '삼숭동')]   # 지도의 네모난 지역 나누기로는 옥정신도시로 들어가지만 주소가 다른 동인 곳


def slug(name):
    """FNV-1a 32비트(UTF-16 글자마다) → 36진수 일곱 글자"""
    h = 2166136261
    b = name.encode('utf-16-le')
    for i in range(0, len(b), 2):
        h = (h ^ (b[i] | b[i + 1] << 8)) * 16777619 & 0xffffffff
    s = ''
    while h:
        h, r = divmod(h, 36)
        s = '0123456789abcdefghijklmnopqrstuvwxyz'[r] + s
    return s.rjust(7, '0')


def won(v):
    return f'{v:,}원'


def fee(F):   # 지도의 학원 목록과 같은 글: 17만~28만 원. 한 달이 아닌 짧은 과정(' · 기간 5일')은 한 달 과정이 있으면 뺌
    F = [f for f in F if ' · 기간 ' not in f[0]] or F
    m = lambda v: f'{v / 1e4:.1f}만' if v % 10000 else f'{v // 10000}만'
    a, b = min(f[1] for f in F), max(f[1] for f in F)
    return f'{m(a)} 원' if a == b else f'{m(a)}~{m(b)} 원'


class Data:
    def __init__(s, A, areas, region):
        s.at, s.fa, s.P = A['at'], A.get('fa', ''), A['p']
        s.L = [dict(i=i, n=r[0], at=r[1], p=A['p'][r[1]], s=r[2] or 'z', how=r[3], lv=r[4], u=r[5], f=r[6], cap=r[7], y=r[8], tel=r[9], fl=r[10] if isinstance(r[10], list) else [r[10]], ff=len(r) > 11, slug=slug(r[0])) for i, r in enumerate(A['a'])]
        s.B, s.T, no = A['b'], [], lambda q: q['p'][4].split('-')[0]
        for n, (a, b, c, d), k in areas:   # 지도의 make()와 같은 셈: 칸 안의 학원 + 자리를 모르지만 주소의 큰 번호가 같은 학원
            In = [q for q in s.L if q['p'][0] is not None and a <= q['p'][0] <= c and b <= q['p'][1] <= d]
            if len(In) < 5:
                continue
            S = {no(q) for q in In}
            L = [q for q in s.L if (no(q) in S if q['p'][0] is None else q in In)]
            X, Z = [q['p'][0] for q in In], [q['p'][1] for q in In]
            t = dict(n=n, k=k, L=L, x=(min(X) + max(X)) / 2, z=(min(Z) + max(Z)) / 2, w=(max(X) - min(X)) / 2 + 20, l=(max(Z) - min(Z)) / 2 + 20)
            t['reg'] = region(t['x'], t['z']); s.T.append(t)
            for q in L:
                q['area'] = t
        ids = [q['slug'] for q in s.L] + [t['k'] for t in s.T]
        if len(set(ids)) != len(ids):
            raise SystemExit(f'학원 주소가 겹침: {[k for k, v in collections.Counter(ids).items() if v > 1]}')
        for q in s.L:
            r = next((r for w, r in ROAD if q['p'][4].startswith(w)), '')
            q['reg'] = r or region(*q['p'][:2]) if q['p'][0] is not None else q['area']['reg'] if q.get('area') else ''


rich = lambda q: q['s'] != 'z' and bool(q['f'] or q['lv'] or q['tel'])
kinds = lambda L: [(k, t, c) for k, t in KIND for c in [sum(k in q['s'] for q in L)] if c]
lv = lambda q: '·'.join(LV[c] for c in q['lv'])
sub = lambda q: ', '.join(KN[k] for k in q['s'])   # 과목 이름에 가운뎃점이 있어 쉼표로 나눔
floor = lambda v: f'{v}층' if v > 0 else '지하' if v < 0 else ''
where = lambda q: ' '.join(t for t in (q['p'][3] or q['p'][4], q['u']) if t)
pid = lambda p: 'p' + slug(f'{p[0]},{p[1]}')
up = lambda q: (-(q['fl'][0] or -9), q['n'])


def shots(D):
    """사진 찍을 곳 {이름: page_shot.js에 줄 값}"""
    J = {f"aca/{t['k']}": {'b': [round(t['x']), round(t['z']), round(t['w']), round(t['l']), 0, 30, 0, 0.8], 'k': 0.95, 't': t['n'], 'c': '#6741d9', 's': 1} for t in D.T}
    for p in {q['at']: q['p'] for q in D.L if q['p'][0] is not None and q['p'][2]}.values():
        J['aca/' + pid(p)] = {'b': p[2], 'k': 1.5, 't': p[3] or p[4]}
    J['aca/all'] = {'n': len(D.L), 'L': [[t['k'], t['n']] for t in D.T]}   # 전체 목록의 대표 사진. 학원 수가 바뀐 날만 다시 만듦(need)
    return J


def photo(k):
    f = sorted(p for p in glob.glob(f'{OUT}/img/{k}.*.jpg') if re.fullmatch(re.escape(k) + r'\.\d+\.jpg', os.path.basename(p)))
    return os.path.basename(f[-1])[:-4] if f else ''


ymd = lambda at: f'{at[:4]}년 {int(at[4:6])}월 {int(at[6:])}일'
feesrc = lambda q, D: '학원이 교육청에 신고한 금액이에요. 출처는 ' + (f'경기도교육청 학원 정보 파일({ymd(D.fa)} 기준)이라, 그 뒤에 바뀐 금액은 다를 수 있어요. ' if q['ff'] else f'나이스 학원 정보({ymd(D.at)} 자료)예요. ') + '실제 금액은 학원에 확인해 주세요.'
need = lambda D, want: {k: v for k, v in shots(D).items() if k in want or (photo('all') != f'all.{len(D.L)}' if k == 'aca/all' else not photo(k[4:]))}
day = lambda at: f'{int(at[4:6])}월 {int(at[6:])}일'
src = lambda D: f'<footer>출처: 경기도교육청 학원 정보(나이스), <time>{day(D.at)}</time> 자료예요. 여기에 수강료가 없는 학원은 경기도교육청이 석 달마다 올리는 학원 정보 파일({ymd(D.fa)} 기준)로 채웠어요. 수강료는 학원이 교육청에 신고한 금액이라 실제와 다를 수 있으니 학원에 꼭 확인해 주세요. 태권도·수영처럼 체육시설로 등록된 곳은 이 자료에 없어요.</footer>'
go = lambda h, tel='': f'<p class="go"><a class="b" href="../../okjeong/#{h}" data-c="지도로 보기">3D 지도로 보기</a><button type="button" data-c="링크 복사" id="cp">링크 복사</button></p>' + (f'\n<p class="go"><a class="b v" href="tel:{tel}" data-c="전화 걸기">📞 {tel}</a></p>' if tel else '')
fig = lambda f, alt, cap='': f'<figure><img src="{f}" width="1200" height="630" alt="{esc(alt)}"><figcaption>{cap or "3D 지도에서 찍은 그림이에요. 실제 모습과 조금 다를 수 있어요."}</figcaption></figure>'
mapto = lambda q, tab='ac': f"../../okjeong/#aca={q['slug']}" + (f"&amp;at={q['p'][0]},{q['p'][1]},20" if q['p'][0] is not None else '') + f'&amp;tab={tab}'   # 지도에서 그 학원 창이 열리는 주소(af = 수강료를 펼친 채로)
tags = lambda q: f'<span class="k{" z" if q["s"] == "z" else ""}">{sub(q)}</span>' + (f'<span class="k l">{lv(q)}</span>' if q['lv'] else '')
item = lambda q, up='../', b='', to='': f'<li data-k="{q["s"]}"' + (f' data-b="{esc(b)}" data-f="{q["fl"][0]}"' if b else '') + f'><a href="{to or up + q["slug"] + "/"}" data-c="{"지도에서 학원 보기" if to else "학원 고르기"}"><b>{esc(q["n"])}</b><small>{" · ".join(t for t in ("·".join(floor(v) for v in q["fl"] if v), sub(q), lv(q)) if t)}</small>' + (f'<small class="f">수강료 {fee(q["f"])}</small>' if q['f'] else '') + (f'<small class="at">{esc(b)}</small>' if b else '') + '</a></li>'


def blds(L):   # 지도의 blds()와 같게: 건물은 이름이 아니라 자리로 나누고, 이름이 같으면 주소를 붙임
    G = collections.OrderedDict()
    for q in L:
        G.setdefault(q['at'], []).append(q)
    N = [dict(Q=sorted(Q, key=up), n=Q[0]['p'][3] or Q[0]['p'][4], ad=Q[0]['p'][4]) for Q in G.values()]
    c = collections.Counter(b['n'] for b in N)
    for b in N:
        b['t'] = f"{b['n']} ({b['ad']})" if c[b['n']] > 1 else b['n']
    return sorted(N, key=lambda b: (-len(b['Q']), b['t']))


def apts(x, z, APT, n, far):
    L = sorted(((math.hypot(p['x'] - x, p['z'] - z), p) for p in APT), key=lambda o: o[0])[:n]
    return '<ul class="near">' + ''.join(f'<li><a href="../../apt/{p["slug"]}/" data-c="가까운 아파트 고르기"><img src="../../apt/img/{p["img"]}.s.jpg" width="480" height="252" loading="lazy" alt="">{esc(p["name"])}<small>{far(m / 1000)}</small></a></li>' for m, p in L) + '</ul>'


def area_page(t, D, APT, far, shell):
    L, B, K = t['L'], blds(t['L']), kinds(t['L'])
    T = {b['Q'][0]['at']: b['t'] for b in B}   # 건물 이름(같은 이름이 둘이면 주소를 붙임)
    top3 = [n for k, n, c in sorted(K, key=lambda k: -k[2]) if k != 'z'][:4]
    title = f"{t['n']} 학원 {len(L)}곳 | {'·'.join(re.split('·', n)[0] for n in top3[:3])} 과목별, 건물별 목록"
    desc = f"양주시 {t['reg']} {t['n']}에 있는 학원 {len(L)}곳을 과목별, 건물별로 모았어요. " + ', '.join(f'{n} {c}곳' for k, n, c in K if k != 'z') + '. 층과 등록된 수강료, 전화번호도 볼 수 있어요.'
    img = photo(t['k'])
    here = f"aca={t['k']}&amp;at={round(t['x'])},{round(t['z'])},{round(max(t['w'], t['l']))}&amp;tab=ac"
    body = f'''<header><a href="../" data-c="전체 목록 보기">양주 학원 전체 목록</a><a class="fx" href="../../okjeong/#{here}&amp;fix=1" data-c="수정 요청">✏️ 수정 요청</a></header>
<main>
<h1>{esc(t['n'])} 학원 {len(L)}곳</h1>
<p class="w">양주시 {esc(t['reg'])} · 건물 {len(B)}곳</p>
{fig(f'../img/{img}.jpg', t['n'] + '를 3D 지도에서 내려다본 모습')}
{go(here)}
<div class="md" role="group" aria-label="보는 방법"><button type="button" data-m="s" data-c="보는 방법 / 과목으로" aria-pressed="true">📖 과목으로</button><button type="button" data-m="b" data-c="보는 방법 / 건물로" aria-pressed="false">🏢 건물로</button></div>
<section class="pick"><h2>과목을 골라 보세요</h2>
<div class="ch" role="group" aria-label="과목 고르기"><button type="button" data-s="" data-c="과목 / 전체" aria-pressed="true">전체<small>{len(L)}</small></button>{''.join(f'<button type="button" data-s="{k}" data-c="과목 / {n}" aria-pressed="false">{n}<small>{c}</small></button>' for k, n, c in K)}</div>
<p>여러 과목을 가르치는 곳은 과목마다 세고, 전체에서는 한 번만 셌어요.</p></section>
<section id="ls"><h2 id="hd" role="status">전체 학원 {len(L)}곳</h2>
<p class="so">학원을 누르면 3D 지도에서 자세히 볼 수 있어요. 수강료가 등록된 곳이 먼저, 가나다순이에요.</p>
<ul class="li">{chr(10).join(item(q, '../', T[q['at']], mapto(q)) for q in sorted(L, key=lambda q: (not q['f'], q['n'])))}</ul></section>
<section><h2>가까운 아파트</h2>
{apts(t['x'], t['z'], APT, 6, far)}
<p>거리는 상가 한가운데에서 곧게 잰 값이라 실제 걷는 길은 더 멀어요.</p></section>
<section><h2>다른 상가의 학원</h2>
{cards(D, '../', t)}</section>
</main>
{src(D)}'''
    ld = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': f"{t['n']} 학원", 'numberOfItems': len(L), 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': q['n'], 'url': f"{BASE}aca/{q['slug']}/"} for i, q in enumerate(q for b in B for q in b['Q'])]}
    return shell(title, desc, f"{BASE}aca/{t['k']}/", f'aca/img/{img}.jpg', t['n'] + ' 3D', body, ld)


cards = lambda D, up, me=None: '<ul class="near">' + ''.join(f'<li><a href="{up}{o["k"]}/" data-c="상가 고르기"><img src="{up}img/{photo(o["k"])}.s.jpg" width="480" height="252" loading="lazy" alt="">{esc(o["n"])}<small>학원 {len(o["L"])}곳</small></a></li>' for o in D.T if o is not me) + '</ul>'


def aca_page(q, D, APT, SCH, far, shell):
    p, t, here = q['p'], q.get('area'), q['p'][0] is not None
    pl, at = where(q), f"양주시 {t['n'] if t else q['reg']}".strip()
    near = min(APT, key=lambda a: math.hypot(a['x'] - p[0], a['z'] - p[1])) if here else None
    img, cap = (photo(pid(p)), '') if here and p[2] else ('', '')
    f = f'aca/img/{img}.jpg' if img else ''
    if not f and t:
        f, cap = f"aca/img/{photo(t['k'])}.jpg", f"이 학원이 있는 {t['n']}를 3D 지도에서 찍은 그림이에요."
    elif not f and near:
        f, cap = f"apt/img/{near['img']}.jpg", f"가장 가까운 아파트 {near['name']} 둘레를 3D 지도에서 찍은 그림이에요. 학원 건물 사진은 아니에요."
    subj = '' if q['s'] == 'z' else sub(q)
    title = q['n'] + ' | ' + ' '.join(x for x in (t['n'] if t else q['reg'], subj and '·'.join(KN[k].split('·')[0] for k in q['s']), '학원' if not q['n'].endswith('학원') or subj else '', '· 수강료·위치' if q['f'] else '· 위치·층') if x)
    bits = [f'과목 {subj}' if subj else '', f'대상 {lv(q)}' if q['lv'] else '', f"수강료 {fee(q['f'])}" if q['f'] else '', f"정원 {q['cap']}명" if q['cap'] else '', f"전화 {q['tel']}" if q['tel'] else '']
    desc = f"{at} {pl}에 있는 {q['n']}. " + ' · '.join(b for b in bits if b) + ('. ' if any(bits) else '') + ('가까운 아파트와 같은 건물 학원도 3D 지도로 볼 수 있어요.' if here else '')
    h = re.search(r'h(\d+)', q['how'])
    b = D.B[int(h[1])] if h else None
    R = [('과목', subj or '등록된 과목이 없어요', f"{'본사 안내' if '본사' in b[3] else b[3]} 기준이에요. 지점마다 다를 수 있어요." if b else '' if subj else '교육청 자료에 과목이 적혀 있지 않아요. 아시는 분은 지도의 학원 창에서 알려 주세요.'),
         ('대상', lv(q), ''), ('위치', pl, (f"{p[4]}" if p[3] else '') + (' · 단지 상가의 정확한 자리를 확인하지 못해 가까운 상가 자리예요' if len(p) > 5 and p[5] else '')), ('정원', f"{q['cap']}명" if q['cap'] else '', '한 번에 배울 수 있는 사람 수로 신고한 숫자예요'), ('문을 연 해', f"{q['y']}년" if q['y'] else '', '')]
    body = f'''<header><a href="../{t['k'] if t else ''}{'/' if t else ''}" data-c="목록 보기">{esc(t['n'] + ' 학원 ' + str(len(t['L'])) + '곳') if t else '양주 학원 전체 목록'}</a><a class="fx" href="{mapto(q)}&amp;fix=1" data-c="수정 요청">✏️ 수정 요청</a></header>
<main>
<h1>{esc(q['n'])}</h1>
<p class="w">{esc(at)}{''.join(f' {x}' for x in [tags(q)])}</p>
{fig('../../' + f, (p[3] or q['n']) + ' 둘레를 3D 지도에서 내려다본 모습', cap) if f else ''}
{go(f"aca={q['slug']}" + (f"&amp;at={p[0]},{p[1]},20" if here else '') + '&amp;tab=ac', q['tel'])}
<section><h2>학원 정보</h2>
<dl>{''.join(f'<div><dt>{k}</dt><dd>{esc(v)}{f"<small>{esc(s)}</small>" if s else ""}</dd></div>' for k, v, s in R if v)}</dl></section>
'''
    if q['f']:
        tb = lambda F: '<table class="fe"><tbody>' + ''.join(f'<tr><th scope="row">{esc(n)}</th><td>{won(v)}</td></tr>' for n, v in F) + '</tbody></table>'
        F = q['f']; more = len(F) > 2   # 세 개부터는 두 줄만 또렷이, 셋째 줄은 흐리게. 모두 보는 곳은 지도의 학원 창(2026-12-27 사용자 "일부만 있고 상세히 봐야 다 나온다는 모양, 항상 지도로")
        body += f'<section><h2>수강료 <small>{fee(F)}</small></h2>\n<div{" class=\"fd\"" if more else ""}>{tb(F[:3])}</div>\n' + (f'<p class="go"><a class="b" href="{mapto(q, "af")}" data-c="수강료 상세보기">수강료 {len(F)}개 모두 보기<small>3D 지도에서 학원 위치와 함께 보여 드려요</small></a></p>' if more else f'<p class="go"><a class="b" href="{mapto(q)}" data-c="지도로 보기">3D 지도에서 위치 보기</a></p>') + f"\n<p>{feesrc(q, D)}</p></section>\n"
    S = sorted((o for o in D.L if here and o['at'] == q['at'] and o is not q), key=up)
    if S:
        body += f"<section><h2>{esc(p[3] or '같은 건물')}의 다른 학원 {len(S)}곳</h2>\n<ul class=\"li\">" + '\n'.join(item(o, to=mapto(o)) for o in S) + '</ul></section>\n'
    if here:
        body += f"<section><h2>가까운 아파트</h2>\n{apts(p[0], p[1], APT, 4, far)}</section>\n"
        sc = sorted((math.hypot(s[1] - p[0], s[2] - p[1]), s[0]) for s in SCH)[:3]
        body += '<section><h2>가까운 학교</h2>\n<dl>' + ''.join(f'<div><dd>{esc(n)}<small>{far(m / 1000)}</small></dd></div>' for m, n in sc) + '</dl>\n<p>거리는 곧게 잰 값이라 실제 걷는 길은 더 멀어요.</p></section>\n'
    body += (f"<p class=\"go\"><a class=\"b v\" href=\"../{t['k']}/\" data-c=\"상가 고르기\">📚 {esc(t['n'])} 학원 {len(t['L'])}곳 모두 보기</a></p>\n" if t else '') + '</main>\n' + src(D)
    ld = {'@context': 'https://schema.org', '@type': 'EducationalOrganization', 'name': q['n'], 'url': f"{BASE}aca/{q['slug']}/", 'address': {'@type': 'PostalAddress', 'addressCountry': 'KR', 'addressRegion': '경기도', 'addressLocality': '양주시', 'streetAddress': ' '.join(x for x in (p[4], q['u'], p[3]) if x)}}
    if q['tel']:
        ld['telephone'] = q['tel']
    return shell(title, desc, f"{BASE}aca/{q['slug']}/", f or 'okjeong/og.jpg', q['n'] + ' 위치', body, ld, not rich(q))


def hub(D, shell):
    n, R = len(D.L), collections.OrderedDict((g, []) for g in ('옥정신도시', '회천신도시·덕계동', '덕정·고암동', '고읍지구', '삼숭동', '양주역 둘레', ''))
    for q in D.L:
        if not q.get('area'):
            R[q['reg']].append(q)
    K = kinds(D.L)
    body = f'''<header><a href="../apt/" data-c="아파트 목록 보기">양주 아파트 목록</a></header>
<main>
<h1>양주 학원 {n}곳 모아보기</h1>
<p class="w">옥정·회천·덕정·고읍·삼숭동의 학원을 상가별로 모았어요.</p>
<p class="cn">{''.join(f'<span class="k{" z" if k == "z" else ""}">{t} {c}곳</span>' for k, t, c in K)}</p>
<p class="go"><a class="b" href="../okjeong/#ov=aca&amp;at=-1352,620,600&amp;tab=ov" data-c="지도로 보기">3D 지도에서 한눈에 보기</a><button type="button" data-c="링크 복사" id="cp">링크 복사</button></p>
<section><h2>학원이 모인 상가 {len(D.T)}곳</h2>
{cards(D, '')}</section>
<section><h2>학원 이름으로 찾기</h2>
''' + ''.join(f'<details class="bd"><summary data-c="동네 펼치기"><span>{g or "자리를 찾지 못한 곳"}</span><b>{len(L)}곳</b></summary>\n<ul class="li">' + '\n'.join(item(q, '') for q in sorted(L, key=lambda q: q['n'])) + '</ul></details>\n' for g, L in [(t['n'], t['L']) for t in D.T] + [(g + (' 그 밖의 곳' if g else ''), L) for g, L in R.items()] if L) + f'</section>\n</main>\n{src(D)}'
    return shell(f'양주 학원 {n}곳 | 옥정·회천·덕정·고읍 과목별 모아보기', f"양주 옥정신도시, 회천신도시, 덕정, 고읍, 삼숭동 학원 {n}곳을 상가별, 과목별로 모았어요. " + ', '.join(f'{t} {c}곳' for k, t, c in K if k != 'z') + '.', f'{BASE}aca/', f"aca/img/{photo('all') or photo(D.T[0]['k'])}.jpg", '양주 학원이 모인 상가들을 3D 지도에서 내려다본 모습', body)


def gone(old, k, shell):
    m = re.search(r'<h1>(.*?)</h1>', old)
    n = html.unescape(m[1]) if m else '학원'
    body = f'<header><a href="../" data-c="전체 목록 보기">양주 학원 전체 목록</a></header>\n<main>\n<h1>{esc(n)}</h1>\n<p class="n" data-gone>지금 교육청 자료에는 이 이름의 학원이 없어요. 문을 닫았거나 이름이 바뀌었을 수 있어요.</p>\n<p class="go"><a class="b" href="../" data-c="전체 목록 보기">다른 학원 찾아보기</a></p>\n</main>'
    return shell(f'{n} | 양주 학원', '지금 교육청 자료에는 이 이름의 학원이 없어요.', f'{BASE}aca/{k}/', 'okjeong/og.jpg', n, body, None, True)


def make(D, APT, SCH, far, shell, save):
    """→ 사이트맵에 넣을 [(주소, 바뀌었는지)]"""
    out = [(f'{BASE}aca/', save(f'{OUT}/index.html', hub(D, shell)))]
    out += [(f"{BASE}aca/{t['k']}/", save(f"{OUT}/{t['k']}/index.html", area_page(t, D, APT, far, shell))) for t in D.T]
    for q in D.L:
        ch = save(f"{OUT}/{q['slug']}/index.html", aca_page(q, D, APT, SCH, far, shell))
        if rich(q):
            out.append((f"{BASE}aca/{q['slug']}/", ch))
    keep = {q['slug'] for q in D.L} | {t['k'] for t in D.T}
    for f in glob.glob(f'{OUT}/*/index.html'):
        k = f.split(os.sep)[-2]
        if k not in keep:
            old = open(f, encoding='utf-8').read()
            if 'data-gone' not in old:
                save(f, gone(old, k, shell))
    print('학원', len(D.L), '곳, 상권', len(D.T), '곳, 검색에 올리는 학원', len(out) - 1 - len(D.T), '곳, 새로 쓴 페이지', sum(c for _, c in out))
    return out
