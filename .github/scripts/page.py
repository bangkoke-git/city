#!/usr/bin/env python3
"""단지별 소개 페이지 만들기 (하루 한 번, 그리고 지도를 게시할 때, GitHub Actions) → apt/<짧은 이름>/index.html, apt/index.html(전체 목록), sitemap.xml
자료: 지도의 바로가기 표와 이름 검색 목록(okjeong/index.html), info.json·deal.json·fee.json·pop.json. 새로 받는 것은 없음.
- 새 단지: 할 일 없음. 지도에 올라가면 page.yml이 3D 사진을 찍고(page_shot.js) 페이지를 만듦. 시세·관리비가 나중에 들어오면 다음 날 저절로 붙음
- 예정지·공사장이 완성 모습으로 바뀐 단지: 할 일 없음. 사진을 찍은 때의 모습(apt/img/look.json)과 지금 지도의 모습이 다르면 다시 찍음
- python3 page.py --need [짧은 이름 …]: 사진이 없거나 모습이 바뀐 단지(또는 다시 찍을 단지)를 사진 찍는 순서로 내보냄 {짧은 이름: 모습 0 완성, 1 예정지, 2 공사장}
- 등수와 점수: 여기서 셈하지 않고, 지도에 든 점수 코드를 떼어 apt/live.js를 만듦(틀 = page_live.js). 페이지를 열 때마다 방문자 화면에서 최신 자료로 계산
- '✏️ 수정 요청'은 지도에서 그 아파트(학원) 창을 열고 제보 창까지 띄움(주소의 fix=1, 지도의 deep/block.html)
- 학원 상권과 학원 소개 페이지(aca/)는 page_aca.py. 사진 찍을 곳과 sitemap.xml은 여기서 함께
- 소아과·유치원·돌봄센터·학교 모아보기(fac/)는 page_fac.py
- 날짜만 바뀐 페이지는 7일 동안 다시 쓰지 않음(저장소가 날마다 백여 개씩 바뀌지 않게)
- 사진을 다시 찍으면 파일 이름의 날짜가 바뀜(카카오톡·네이버가 옛 사진을 기억하기 때문)
"""
import datetime as dt, glob, hashlib, html, json, math, os, re, sys
import page_aca, page_fac

BASE = 'https://bangkoke-git.github.io/city/'
SITE = '양주 3D 지도'   # 구글·네이버 결과의 사이트 이름. sims/og_patch.py의 SITE, 맨 앞 주소의 첫 페이지와 같게
OUT, NOW = 'apt', dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
SKIP = re.compile(r'^.{1,4}역$|정류장|시청|지원센터|테크노밸리|산업단지|공원|마트|회암사지|후보지|^회천중앙역 공사장$')   # 아파트가 아닌 이름표(info.py의 SKIP + 회암사지·후보지)
PRE = {'옥정중앙역 디에트르'}   # 동 번호는 있지만 아직 짓는 중인 곳. 사용승인일이 들어오면 저절로 풀림
key = lambda t: re.sub(r'\s+', '', t)
esc = lambda t: html.escape(str(t), quote=True)
n = lambda v: f'{round(v):,}'


def load(f):
    with open(f, encoding='utf-8') as h:
        return json.load(h)


def table(s, pat):
    s = s[re.search(pat, s).start():]
    # 난독화하면 0.4가 .4로 줄어드는데 JSON은 못 읽음 → 따옴표 밖의 것만 0을 되돌림
    s = re.sub(r'("(?:[^"\\]|\\.)*")|(?<![\w.])\.(?=\d)', lambda k: k[1] or '0.', s)
    return json.JSONDecoder().raw_decode(s)[0]


def won(v):
    return (f'{v // 10000}억' + (f' {v % 10000:,}만' if v % 10000 else '')) if v >= 10000 else f'{v:,}만'


def size(t):   # 공급면적이 말이 안 되면(전용의 1.9배 넘음) 전용만
    return f'{round(t[1] / 3.3058)}평형' if t[1] and t[1] < t[0] * 1.9 else f'전용 {int(t[0] + 1e-6)}㎡'


def day(d):
    d = str(d)
    return f'{d[:4]}.{int(d[4:6])}.{int(d[6:])}.'   # 휴대폰 표 한 칸에 한 줄로


def look(a):
    """지도에 그려진 모습: 0 완성, 1 예정지, 2 공사장. 바로가기 표에서 공사장은 높이가 50이고, 완성 모습으로 바꾸면 실제 높이를 적음"""
    return 1 if '예정' in a[0] else 2 if a[5] and a[6][2] == 50 else 0


def area(x, z):
    """목록 묶음. 지도 자리(화면 m)로 나눔"""
    if x > -2200 and z > 2000:
        return '삼숭동' if x > -600 else '고읍지구'   # 화면의 순위 지역과 같은 경계(2026-12-25 사용자)
    if x < -2200 and z > 3500:
        return '양주역 둘레'
    if x < -1400 and z < -900 and x > -2600 or x < -2200 and x > -3700 and z < -1800:
        return '덕정·고암동'
    return '옥정신도시' if x > -2200 else '회천신도시·덕계동'


def places():
    s = open('okjeong/index.html', encoding='utf-8').read()
    alias = {f[0]: f[5] for f in table(s, r'\[\["[^"\]]+","아파트",-?[\d.]+') if len(f) > 5 and isinstance(f[5], list)}
    D = {}
    for f in ('deal_map.json', 'pop_map.json'):
        D.update({key(k): v[0].split()[0] for k, v in load(os.path.join(os.path.dirname(os.path.abspath(__file__)), f)).items() if isinstance(v, list) and v and isinstance(v[0], str)})
    out = []
    for a in table(s, r'\[\["[^"\]]+","[a-z0-9-]+",-?\d+,-?\d+,\d+'):
        if SKIP.search(a[0]):
            continue
        al = [t for t in alias.get(a[0], []) if key(t) != key(a[0])]
        out.append({'name': a[0], 'slug': a[1], 'x': a[2], 'z': a[3], 'site': bool(a[5]), 'plan': '예정' in a[0], 'look': look(a), 'area': area(a[2], a[3]), 'dong': D.get(key(a[0]), ''), 'alias': [t for i, t in enumerate(al) if key(t) not in map(key, al[:i])]})
    return out


def live():
    """지도의 점수 코드를 그대로 떼어 apt/live.js로. 못 찾으면 멈춤(옛 계산식으로 지도와 다른 점수가 나오는 일 없게)"""
    s = open('okjeong/index.html', encoding='utf-8').read()
    S, code = re.findall(r'<script>(.*?)</script>', s, re.S), []
    for k in ('__sch', '__find', '__rank', '__kid', '__live', '__near', '__cost', '__fit', '__rcp', '__shop'):   # 차례 = 뒤엣것이 앞엣것을 씀
        hit = [t for t in S if re.search(rf'window\.{k}\s*=[^=]', t)]
        if len(hit) != 1:
            raise SystemExit(f'지도에서 {k} 코드를 하나로 못 찾음: {len(hit)}개')
        if hit[0] not in code:
            code.append(hit[0])
    t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'page_live.js'), encoding='utf-8').read()
    t = re.sub(r'^/\*.*?\*/\n', '/* 저절로 만든 파일(.github/scripts/page.py). 고치려면 page_live.js를 고칠 것 */\n', t, count=1, flags=re.S)
    apt = json.dumps(table(s, r'\[\["[^"\]]+","[a-z0-9-]+",-?\d+,-?\d+,\d+'), ensure_ascii=False, separators=(',', ':'))
    stn = re.search(r'window\.__stn\s*=\s*(\{[^}]*\})', s)[1]   # 7호선 두 역 이름
    return t.replace('/*@STN*/{}/*@STN_E*/', stn).replace('/*@APT*/[]/*@APT_E*/', apt).replace('/*@CODE*/', '\n'.join(code))


def photo(slug):
    f = sorted(p for p in glob.glob(f'{OUT}/img/{slug}.*.jpg') if re.fullmatch(re.escape(slug) + r'\.\d+\.jpg', os.path.basename(p)))
    return os.path.basename(f[-1])[:-4] if f else ''


DUP = ' class="dup"'   # '이번 달' 세 칸이 채워지면 숨김(같은 숫자를 두 번 안 보이게). 검색 엔진과 칸을 못 채운 때를 위해 글은 남겨 둠
DIM = ' class="z"'
FACN = {'노인정': '경로당', '보육시설': '어린이집', '문고': '작은 도서관', '어린이놀이터': '놀이터', '커뮤니티공간': '커뮤니티 공간', '자전거보관소': '자전거 보관소', '주민공동시설': '주민 공동 시설'}   # 지도 단지 창(sims/fee/block.html)과 같게


def middle(i):
    """배정 초등학교로 찾은 (지원할 수 있는 중학교들, 설명). 공식 자료로 확인되지 않으면 None. 지도 단지 창(sims/fee/block.html mid)과 같은 규칙"""
    M = json.load(open('okjeong/info.json', encoding='utf-8')).get('mid') or {}
    g = {k for q in i.get('sc') or [] for k in [next((k for k, v in M.get('g', {}).items() if q in v['e']), '')]}
    if i.get('pick') or len(g) != 1 or '' in g:
        return None
    v = M['g'][g.pop()]
    return [q + (f" ({M['new'][q]})" if q in M['new'] else '') for q in v['m']], ('가고 싶은 순서대로 적어 내면 추첨으로 정해져요. ' if len(v['m']) > 1 else '') + v.get('w', '')


def far(km):
    """지도의 far()와 같은 글: 1km가 안 되면 10m 단위, 넘으면 소수 한 자리(반올림은 JS의 toFixed처럼)"""
    return f'약 {max(1, math.floor(km * 100 + 0.5)) * 10}m' if km < 0.995 else f'약 {km:.1f}km'.replace('.0', '')


RK = json.load(open('okjeong/info.json', encoding='utf-8')).get('rk') or {}   # 임대 종류의 뜻풀이. 지도의 기본 정보 칸(sims/fee/block.html)과 같은 글


def facts(p, I, F, P):
    k = key(p['name'])
    i, f, q = I.get(k, {}), F.get(k, {}), P.get(k)
    R, note = [], f.get('note', '')
    hh = i.get('n') or f.get('hh')
    if hh:
        R.append(('세대수', f'{n(hh)}세대', note))
    elif i.get('pn'):
        o = i.get('po')
        if o:
            R.append(('세대수', f"아파트 {n(i['pn'])}세대 + 오피스텔 {n(o['n'])}실 예정", f"오피스텔은 {o['b']}개 동, 전용 {o['s']}㎡에 방 {o['r']}개예요."))
        else:
            R.append(('세대수', f"{n(i['pn'])}세대 예정", i.get('pm', '')))
    if i.get('rk'):
        R.append(('임대 종류', i['rk'].replace('·', ' + '), ' '.join(RK.get(q, '') for q in i['rk'].split('·')).strip() or '세를 내고 빌려 사는 아파트예요.'))
    elif i.get('rent') or i.get('pr'):
        R.append(('임대 종류', '임대', '세를 내고 빌려 사는 아파트예요.'))
    if i.get('sc'):
        R.append(('가까운 초등학교' if i.get('pick') else '배정 초등학교', ' 또는 '.join(i['sc']),
                  '공식 통학구역 자료에 아직 없는 단지라 가장 가까운 학교를 적었어요. 실제 배정은 교육지원청에 확인해 주세요.' if i.get('pick') else '통학구역 경계에 붙어 있어 동에 따라 다를 수 있어요. 교육지원청에 꼭 확인해 주세요.' if i.get('near') else ''))
    if m := middle(i):
        R.append(('지원할 수 있는 중학교', ', '.join(m[0]), m[1].strip()))
    if i.get('use'):
        R.append(('입주 시작', f"{i['use'][:4]}년 {int(i['use'][4:6])}월쯤", '사용승인(살아도 된다는 허가)을 받은 달이에요'))
    for t, s in ((('가장 가까운 역' if len(i.get('st') or []) > 2 else '가까운 역'), i.get('st')), ('지금 탈 수 있는 역', i.get('st2'))):   # 지도 단지 창(sims/fee/block.html stn)과 같은 글
        if s:
            R.append((t, f'{s[0]} {far(s[1])}', f"{f'''{1 if s[0] == '회천중앙역' else 7}호선, {s[2]}년 개통 예정''' if len(s) > 2 else '1호선'} · 지도에서 곧게 잰 거리라 실제 길은 더 멀어요"))
    if i.get('pk') and i.get('n'):
        R.append(('주차', f"세대당 {i['pk'] / i['n']:.2f}대", ''))
    if i.get('care'):   # 지도 기본 정보 칸과 같은 숫자(2026-12-31)
        R.append(('우리 단지를 돌보는 사람', f"{n(sum(i['care']))}명", ', '.join(f'{t} {n(v)}명' for t, v in zip(('관리', '경비', '청소'), i['care']) if v)))
    if f.get('area') and f.get('hh') and f['cm'] + f['iv'] + f['rs']:
        R.append(('관리비', f"한 집 평균 약 {(f['cm'] + f['iv'] + f['rs']) / f['hh'] / 1e4:.1f}만 원".replace('.0만', '만'), f"{f['ym'][:4]}년 {int(f['ym'][4:])}월분. 난방·전기·수도까지 더한 금액이에요"))
    if q:
        R.append(('사는 사람', ('약 ' + n(round(q[0] / 10) * 10) if q[1] else n(q[0])) + '명', '행정안전부 주민등록 인구 기준'))
    if i.get('bld'):
        R.append(('시공사', i['bld'], ''))
    if i.get('fac'):
        R.append(('주민 시설', ', '.join(FACN.get(t, t) for t in i['fac']), ''))
    if i.get('tel'):
        R.append(('관리사무소', i['tel'], ''))
    return R


def leases(D):
    """달마다 매매·새 전세·새 월세 계약 수(deal.json의 sn·jn·jw, 2027-01-02 사용자) → (달 이름들, 다 모인 마지막 달의 차례). 지도(sims/news/block.html의 계약 수 창)와 같은 기준: 그 달이 끝나고 30일이 안 지났으면 '집계 중'"""
    m0, at = int(D['from'][:4]) * 12 + int(D['from'][4:]) - 1, dt.date(int(D['at'][:4]), int(D['at'][4:6]), int(D['at'][6:]))
    n = int(D['at'][:4]) * 12 + int(D['at'][4:6]) - m0
    end = n - 1
    while end > 0 and dt.date((m0 + end + 1) // 12, (m0 + end + 1) % 12 + 1, 1) + dt.timedelta(29) > at:
        end -= 1
    return [f'{(m0 + i) % 12 + 1}월' for i in range(n)], end


def rent_top(name, T, D):
    """요즘 많이 맺은 월세 금액 한 줄. 지도(sims/news/block.html의 amount·lead)와 글자까지 같아야 함: 크기마다 가장 많이 쓴 보증금, 그 보증금 계약을 월세 순서로 세운 한가운데 것"""
    w, e, G = (D.get('wr') or {}).get(name) or [], leases(D)[1], {}
    for a, d, m, i in zip(*[iter(w)] * 4):
        if i >= e - 11:
            t = next((t for t in T if t[0] == a), [a, 0])
            G.setdefault(size(t), [int(re.sub(r'\D', '', size(t))), {}])[1].setdefault(d, []).append(m)
    B = []
    for t, (k, M) in G.items():
        n, q = sum(map(len, M.values())), sorted((-len(m), d) for d, m in M.items() if len(m) >= 3)
        if n >= 5 and q:
            m = sorted(M[q[0][1]])
            B.append((-n, k, f'{t} 월세는 보증금 {won(q[0][1])} 원에 월 {won(m[(len(m) - 1) // 2])} 원이 가장 흔해요.'))
    return min(B)[2] if B else ''


def lease_say(v, use, D, kind=1):
    """kind 0 매매, 1 전세, 2 월세. 전세 글을 만들고 낱말만 바꿈(지도의 word와 같은 차례)"""
    L = lease_word(v, use if kind else '', D)
    for a, b in [(), [('새 전세', '매매'), ('전세', '매매'), ('나가고', '이뤄지고'), ('나갔어요', '이뤄졌어요')]][kind == 0] or [('전세', ['', '전세', '월세'][kind])]:
        L = [t.replace(a, b) for t in L]
    return L


def lease_word(v, use, D):
    """총평 한 줄과 까닭. 지도(sims/news/block.html의 say1)와 글자까지 같아야 함: 한쪽을 고치면 다른 쪽도"""
    M, e = leases(D)
    E = int(D['from'][:4]) * 12 + int(D['from'][4:]) - 1 + e
    u = int(use[:4]) * 12 + int(use[4:6]) - 1 if use else -10 ** 6
    a, b, c = (sum(v[i - 2:i + 1]) for i in (e, e - 3, e - 12))
    more = lambda p, q: p > q and p - q >= max(.2 * q, 1.5 * math.sqrt(p + q))
    s0 = f'최근 석 달({M[e - 2][:-1]}~{M[e]}) 동안 새 전세 {a}건이 계약됐어요.'
    if u > E - 12:
        return ('입주와 함께 전세가 활발하게 나가고 있어요' if a >= 5 else '입주가 시작되고 전세가 나가고 있어요', f'{s0} 입주할 때는 전세 계약이 한꺼번에 몰리는 편이에요.') if a else ('새 전세 계약이 쌓이기를 기다리고 있어요', '입주한 지 얼마 안 된 아파트예요. 계약이 신고되면 저절로 바뀌어요.')
    if a + b + c < 12:
        return f'최근 석 달 동안 새 전세 {a}건이 나갔어요' if a else '새 전세가 가끔 나오는 아파트예요', f'바로 앞 석 달은 {b}건, 1년 전 이맘때는 {c}건이었어요. 계약이 적은 아파트는 한두 건에도 달라 보여서 흐름은 더 지켜봐야 해요.'
    t = '전세가 활발하게 나가고 있어요' if more(a, b) and more(a, c) else '전세가 다시 활발해지고 있어요' if more(a, b) else '1년 전보다 전세가 활발하게 나가고 있어요' if more(a, c) else ('입주 때 몰렸던 계약이 지나고 차분해졌어요' if u > E - 24 else '요즘은 전세 계약이 차분한 편이에요') if more(b, a) or more(c, a) else '전세가 꾸준히 나가고 있어요'
    return t, s0 + ' ' + (f'바로 앞 석 달보다 {a - b}건 많아요.' if a > b else '바로 앞 석 달과 같아요.' if a == b else f'바로 앞 석 달은 {b}건이었어요.') + ' ' + (f'1년 전 이맘때보다 {a - c}건 많아요.' if a > c else '1년 전 이맘때와 같아요.' if a == c else f'1년 전 이맘때는 {c}건이었어요.')


def deals(T, D, name='', slug='', top=(), rent=False, use=''):
    if not T:
        return ''
    # '1년 보통'(2026-12-28): 지도의 순위·시세 칸과 같은 보통 거래가(deal.json rank의 셋째 칸). 지도(rank/block.html LEAST)처럼 3건이 안 되면 안 적음
    U = {q[0]: q for q in ((D.get('rank') or {}).get(name) or [0, 0, []])[2] if q[3] >= 3}
    Y = {size(q): q[2] for q in (D.get('yr') or {}).get(name) or [] if q[2]}   # 전세 1년 보통(2026-12-31, deal.json yr)

    def cell(r, w=0):
        if r is None:
            return '<td class="no">자료 준비 중</td>'
        if not r:
            return '<td class="no">거래 없음</td>'
        r = r[0]
        v = f'{won(r[0])} / {won(r[1])}' if w else won(r[0])
        tag = '' if not r[3 + w] else '<i>갱신</i>' if w else None
        return f'<td><b>{v}</b>%s<small>{day(r[1 + w])}{f"<br>{r[4]}동 {r[2]}층" if not w and len(r) > 4 else ""}</small></td>' % (tag if tag is not None else '@@')
    rows = ''
    for t in T:
        rows += f'<tr><th scope="row">{size(t)}</th>' + cell(t[2]).replace('@@', '<i>직거래</i>').replace('</td>', f'<small class="u">1년 보통 <b>{won(U[t[0]][2])}</b><br>{U[t[0]][3]}건</small></td>' if t[0] in U and t[2] else '</td>') + cell(t[3]).replace('@@', '<i>갱신</i>').replace('</td>', f'<small class="u">1년 보통 <b>{won(Y[size(t)][0])}</b><br>{Y[size(t)][1]}건</small></td>' if size(t) in Y and t[3] else '</td>') + cell(t[4], 1) + '</tr>'
    sold = any(t[2] is None or t[2] for t in T)
    tips = [('' if sold else '이 단지는 매매 신고가 없어요. 임대 아파트라면 사고팔 수 없고, 임대료도 주변 시세와 다를 수 있어요. '),
            ('<b>직거래</b>는 부동산을 거치지 않은 거래라 시세보다 쌀 수 있어요. ' if '직거래' in rows else ''), ('<b>갱신</b>은 살던 사람이 다시 맺은 계약이에요. ' if '갱신' in rows else '')]
    # 비싸게 거래된 동(2026-12-29 사용자 "눌러서 지도의 상세페이지에서 볼 수 있게 근질근질하게"): 동 번호와 값은 여기 적지 않음. 올릴 동이 있는 단지에만
    H = (D.get('dg') or {}).get(name); F = (D.get('fl') or {}).get(name); extra = ''
    py = lambda a: next((size(t) for t in T if t[0] == a), f'전용 {int(a + 1e-6)}㎡')
    if H:
        extra += f'<a class="dgQ" href="../../okjeong/#apt={slug}&amp;tab=price&amp;to=dong" data-c="상세보기 / 비싸게 거래된 동"><b>👑 우리 단지 {"·".join(py(h[0]) for h in sorted(H)).replace("평형·", "·")}에서 더 비싸게 팔린 동은?</b><span aria-hidden="true"><i>?</i>동<em>+???만</em></span><small>같은 평형끼리 층과 때를 맞춰 견줘 보니 {sum(len(h[1]) for h in H)}개 동이 눈에 띄었어요. 지도에서 확인하기 ›</small></a>'
    if any(U.get(t[0]) for t in T):   # 집값 영수증(2026-12-29 사용자): 답은 가리고 지도에서. 견줄 짝이 없으면 live.js가 칸을 지움
        extra += f'<div class="ftM" id="rcQ" data-n="{esc(name)}" data-s="{slug}"></div>'
    if F:
        F, many = F[0], len(F) > 1; sign = lambda v: '비슷' if not v else ('+' if v > 0 else '−') + f'{abs(v):,}만'
        extra += f'<h3 class="flH">{py(F[0])} 층에 따른 값 차이 <small>매매 · 참고</small></h3><table class="flT"><tbody>' + ''.join(f'<tr><th scope="row">{f"{r[0]}~{r[1]}층" if r[1] else f"{r[0]}층 이상"}</th><td>{"기준" if len(r) > 4 else sign(r[2])}</td><td>{r[3]}건</td></tr>' for r in F[1]) + '</tbody></table>' + ('<p class="flP">모든 평형의 거래로 층 차이를 재고 이 평형 값으로 바꿨어요. 다른 평형은 지도의 시세 칸에 있어요.</p>' if many else '')
    # 가격 그래프와 신고가(2026-12-31 사용자): 그래프는 지도에서 보게 이끔. 신고가 = new.json의 hi(deal.py), 지도 시세 칸과 같은 값
    if name and any(t[2] or t[3] or t[4] for t in T):
        q = max(top, key=lambda q: q[2], default=None)
        extra = f'<a class="nwL" href="../../okjeong/#apt={slug}&amp;tab=price" data-c="상세보기 / 가격 그래프"><span><b>{f"🎉 {py(q[0])} 신고가 {won(q[1])} 원" if q else "📈 가격 그래프"}</b><small>{f"{q[2] // 10000}년 {q[2] // 100 % 100}월 · " if q else ""}그동안 매매·전세·월세가 어떻게 움직였는지 봐요</small></span><span class="lvB">상세보기 ›</span></a>' + extra
    for k, (q, w) in enumerate((('sn', '매매'), ('jn', '새 전세'), ('jw', '새 월세'))):
        v = (D.get(q) or {}).get(name)
        if v and not rent:   # 임대 단지는 지도에서도 뺌
            t, why = lease_say(v, use, D, k); m = rent_top(name, T, D) if k == 2 else ''
            extra += f'<a class="nwL" href="../../okjeong/#apt={slug}&amp;tab=price&amp;to={q}" data-c="상세보기 / {w} 계약 수"><span><b>{"📊📝💰"[k]} {t}</b><small>{why}{" " + m if m else ""}</small></span><span class="lvB">상세보기 ›</span></a>'
    return f'''<section><h2>최근 실거래가</h2>
<table><thead><tr><th scope="col">크기</th><th scope="col">매매</th><th scope="col">전세</th><th scope="col">월세</th></tr></thead><tbody>{rows}</tbody></table>
{extra}
<p>평형마다 가장 최근에 신고된 거래 한 건씩이에요. 월세는 보증금 / 한 달 월세예요. {''.join(tips)}{'<b>1년 보통</b>은 최근 1년 동안 거래된 값을 순서대로 세웠을 때 한가운데 값이에요(1~3층과 직거래는 빼고 셌어요). 순위에는 이 값을 써요. ' if 'class="u"' in rows else ''}</p>
<p><time>{int(D['at'][4:6])}월 {int(D['at'][6:])}일</time>에 확인 · 출처 <a href="https://rt.molit.go.kr" target="_blank" rel="noopener">국토교통부 실거래가 공개시스템</a></p></section>'''


def presale(V, D, name, slug, after):
    """입주 전 아파트의 분양권(deal.json의 pre). 지도 시세 칸(sims/deal/block.html drawPre)과 같은 숫자. 그래프와 지난 거래는 지도에서 보게 이끔. after = 이미 입주해 실거래가 표가 위에 있음"""
    if V is None or after and not V:
        return ''
    at = f'<p><time>{int(D["at"][4:6])}월 {int(D["at"][6:])}일</time>에 확인 · 출처 <a href="https://rt.molit.go.kr" target="_blank" rel="noopener">국토교통부 실거래가 공개시스템</a></p></section>'
    if not V:
        why = '아직 분양하기 전이라 사고팔 분양권이 없어요.' if '예정' in name else '최근 2년 동안 신고된 분양권 거래가 없어요. 분양하고 얼마 동안은 분양권을 팔 수 없는 단지도 있어요(전매 제한).'
        return f'<section><h2>최근 분양권 거래 없음</h2>\n<p>{why} 거래가 신고되면 여기에 저절로 나와요. 분양권은 아직 짓고 있는 아파트에 들어가 살 권리예요.</p>\n{at}'
    tag = lambda r: ('<i>직거래</i>' if r[3] else '') + ('<i>입주권</i>' if len(r) > 4 else '')
    floor = lambda f: f' · {f"지하 {-f}" if f < 0 else f}층' if f else ''
    rows = ''.join(f'<tr><th scope="row">전용 {int(a + 1e-6)}㎡</th><td><b>{won(v[0][0])}</b>{tag(v[0])}</td><td>{day(v[0][1])}{floor(v[0][2])}</td></tr>' for a, v in V)
    more = sum(len(v) for _, v in V)
    return f'''<section><h2>{"입주 전 분양권 거래" if after else "최근 분양권 거래"}</h2>
<table><thead><tr><th scope="col" style="width:29%">크기</th><th scope="col">분양권 가격</th><th scope="col">계약한 날</th></tr></thead><tbody>{rows}</tbody></table>
<p class="go"><a class="b v" href="../../okjeong/#apt={slug}&amp;tab=price" data-c="상세보기 / 분양권">신고된 거래 {more}건과 가격 그래프 보기 ›</a></p>
<p>평형마다 가장 최근에 신고된 거래 한 건씩이에요. <b>분양권</b>은 아직 짓고 있는 아파트에 들어가 살 권리예요. 분양가에 웃돈(프리미엄)이 붙거나 깎인 값이라 처음 분양가와 다를 수 있어요.{" <b>직거래</b>는 부동산을 거치지 않은 거래라 시세와 다를 수 있어요." if "직거래" in rows else ""}{" <b>입주권</b>은 재개발·재건축 조합원이 새 아파트를 받을 권리예요." if "입주권" in rows else ""}</p>
{at}'''


def shell(title, desc, url, img, alt, body, ld='', hide=False):   # hide = 검색에 올리지 않음(내용이 적은 학원)
    v = lambda f: hashlib.md5(open(f'{OUT}/{f}', 'rb').read()).hexdigest()[:8]
    up = '../' if url.count('/') > BASE.count('/') + 1 else ''
    sub, css = url[len(BASE):].split('/')[0], up if url.startswith(BASE + 'apt/') else up + '../apt/'
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{'<meta name="robots" content="noindex,follow">' + chr(10) if hide else ''}<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:locale" content="ko_KR">
<meta property="og:site_name" content="{SITE}">
<meta property="og:title" content="{esc(title.split(' | ')[0])}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}{img}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(alt)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}../okjeong/icon-192.png">
<link rel="stylesheet" href="{css}p.css?{v('p.css')}">
{f'<link rel="stylesheet" href="{up}a.css?{v("../aca/a.css")}">' + chr(10) if sub == 'aca' else f'<link rel="stylesheet" href="{up}f.css?{v("../fac/f.css")}">' + chr(10) if sub == 'fac' else ''}<script defer src="{css}p.js?{v('p.js')}"></script>
{f'<script defer src="{up}a.js?{v("../aca/a.js")}"></script>' + chr(10) if 'class="ch"' in body and sub == 'aca' else f'<script defer src="{up}f.js?{v("../fac/f.js")}"></script>' + chr(10) if sub == 'fac' else ''}{f'<script defer src="{up}live.js?{v("live.js")}"></script>' + chr(10) if 'id="lv"' in body else ''}{ld}</head>
<body>
{body}
</body>
</html>
'''


KIND = [('m', '수학'), ('e', '영어·외국어'), ('k', '국어·논술'), ('x', '과학·사회'), ('u', '음악'), ('a', '미술'), ('d', '무용·댄스'), ('o', '기타 예체능'), ('z', '과목 미표시')]   # 지도의 aca/block.html과 같게


def academies(p, A):   # 걸어갈 거리(직선 500m) 안의 학원 → (모두 몇 곳, [(글자, 과목, 몇 곳)]). 지도의 아파트 창 '학원' 칸과 같은 셈
    L = [a[2] or 'z' for a in A['a'] if A['p'][a[1]][0] is not None and math.hypot(A['p'][a[1]][0] - p['x'], A['p'][a[1]][1] - p['z']) <= 500]
    return len(L), [(k, t, c) for k, t in KIND for c in [sum(k in s for s in L)] if c]


def types(name, slug):   # 타입별 세대수와 '타입 색으로 보기'·'커뮤니티 보기'(2026-12-27). 자료 okjeong/types.json은 지도를 게시할 때 함께 옴(sims/ty/ty_make.py), 없는 단지는 칸이 안 생김
    try:
        d = load('okjeong/types.json').get(name)
    except FileNotFoundError:
        d = None
    if not d:
        return ''
    G = {}
    for a, c, m, u, g, _ in d['types'].values():
        G.setdefault(g, []).append((a, c, m, u))
    b = '\n<section><h2>타입별 세대수</h2>'
    for g, L in G.items():
        s = sum(m for _, _, m, _ in L)
        b += f'\n<p class="tyG"><b>{esc(g)}</b> {n(s)}{L[0][3]}</p>\n<ul class="ty">' + ''.join(f'<li><i style="background:{c}"></i><b>{esc(a)}</b> {n(m)}{u}</li>' for a, c, m, u in L) + '</ul>'
    b += f'\n<p class="go"><a class="b v" href="../../okjeong/#apt={slug}&amp;tab=type" data-c="타입 색으로 보기">🎨 어느 호가 무슨 타입인지 색으로 보기</a>'
    if d.get('comm'):
        b += f'<a class="b v" href="../../okjeong/#apt={slug}&amp;tab=comm" data-c="커뮤니티 보기">🏊 커뮤니티를 3D로 보기</a>'
    return b + '</p></section>'


def wv(name, slug):   # '우리 집 창밖 보기'(2026-12-31). 명단 okjeong/wv.json은 지도를 게시할 때 함께 옴(sims/fav/tools/wvlist.js), 명단에 없는 단지는 단추가 안 생김
    try:
        ok = key(name) in load('okjeong/wv.json')
    except FileNotFoundError:
        ok = False
    return f'<a class="b v" href="../../okjeong/#apt={slug}&amp;tab=wv" data-c="우리 집 창밖 보기">🏙️ 우리 집 창밖 보기</a>' if ok else ''


def page(p, L, I, F, P, D, A, AC):
    name, slug, k = p['name'], p['slug'], key(p['name'])
    R, T, V = facts(p, I, F, P), D['names'].get(k), D['pre'].get(k)
    pre = (p['site'] or name in PRE) and not I.get(k, {}).get('use')
    where = f"양주시 {p['dong']}" if p['dong'] else '양주시 ' + p['area']
    stage = '분양 예정' if p['plan'] else '입주 전' if pre else ''
    acn, acs = academies(p, A)
    bits = [v if t == '세대수' else f'{t} {v}' for t, v, _ in R if t in ('세대수', '배정 초등학교', '가까운 초등학교', '입주 시작')]
    desc = f"{where} {name}" + (f" ({stage})" if stage else '') + (': ' + ' · '.join(bits) if bits else '') + (f'. 걸어갈 수 있는 학원 {acn}곳' if acn else '') + '. 3D 지도로 단지와 둘레를 둘러보세요.'
    img = photo(slug)
    near = sorted((q for q in L if q is not p and photo(q['slug'])), key=lambda q: math.hypot(q['x'] - p['x'], q['z'] - p['z']))[:4]
    ty = (F.get(k) or {}).get('ty') or []
    title = f'{name} | ' + ('실거래가·배정 초등학교·세대수' if T else '분양권 실거래가·세대수' if V else '세대수·배정 초등학교' if any(t == '세대수' for t, _, _ in R) else '3D 지도·배정 초등학교' if any('초등' in t for t, _, _ in R) else '3D 지도')
    body = f'''<header><a href="../" data-c="전체 목록 보기">양주 아파트 목록</a><a class="fx" href="../../okjeong/#apt={slug}&amp;tab=info&amp;fix=1" data-c="수정 요청">✏️ 수정 요청</a></header>
<main>
<h1>{esc(name)}</h1>
<p class="w">{esc(where)}{f' <em>{stage}</em>' if stage else ''}<span id="vw" data-n="{esc(name)}" data-s="{slug}"></span></p>
<figure><img src="../img/{img}.jpg" width="1200" height="630" alt="{esc(name)}을 3D 지도에서 내려다본 모습"><figcaption>3D 지도에서 찍은 그림이에요. 실제 모습과 조금 다를 수 있어요.</figcaption></figure>
<p class="go"><a class="b" href="../../okjeong/#apt={slug}" data-c="지도로 보기">3D 지도로 보기</a><button type="button" data-c="링크 복사" id="cp">링크 복사</button></p>
<div class="tp{' tpP' if pre else ''}" id="tp" data-n="{esc(name)}" data-s="{slug}"><p class="wt" role="status"><i></i><span><b>거주 점수를 계산하고 있어요.</b><small>잠시만 기다려 주세요</small></span></p></div>
<p class="go">{wv(name, slug)}<a class="b v" href="../../okjeong/#apt={slug}&amp;tab=vs" data-c="비교하기">⚖️ 다른 아파트와 비교하기</a></p>
'''
    body += f'<section id="lv" data-n="{esc(name)}" data-s="{slug}"{" hidden" if pre else ""}><h2>등수와 점수</h2><p class="lvW wt" role="status"><i></i><span><b>등수와 점수를 계산하고 있어요.</b><small>잠시만 기다려 주세요</small></span></p></section>\n'   # 채우는 것은 live.js. 점수가 없는 단지는 칸이 사라짐. 거주 점수와 '이런 분께'는 첫 화면(#tp)에(2026-12-25 사용자)
    if R:
        body += '<section><h2>기본 정보</h2>\n' + ('' if pre else f'<div class="nwM" id="nwM" data-n="{esc(name)}" data-s="{slug}"></div><div class="ftM" id="ftM" data-n="{esc(name)}" data-s="{slug}"></div><div class="ftM" id="nwV" data-n="{esc(name)}" data-s="{slug}"></div><div class="ftM" id="coS" data-n="{esc(name)}" data-s="{slug}"></div>') + f'<div class="ftM" id="esF" data-n="{esc(name)}" data-s="{slug}"></div><div class="ftM" id="esP" data-n="{esc(name)}" data-s="{slug}"></div>' + '<dl>' + ''.join(f'<div{DUP if t in ("관리비", "사는 사람") else ""}><dt>{t}</dt><dd>{esc(v)}{f"<small>{esc(s)}</small>" if s else ""}</dd></div>' for t, v, s in R) + '</dl></section>\n'
    body += f'<section id="nwN" data-n="{esc(name)}" data-s="{slug}"><h2>동네</h2><div></div></section>\n'   # 이번 달 칸과 함께 live.js가 채움. 자료가 없으면 칸이 사라짐
    if acn:   # 지도의 아파트 창 '학원' 칸을 짧게(2026-12-27). 누르면 지도에서 그 과목이 펼쳐진 목록이 열림
        top = max(c for _, _, c in acs)
        body += f'<section><h2>걸어갈 수 있는 학원 {acn}곳</h2>\n<ul class="ac">' + ''.join(f'<li{DIM if k == "z" else ""}><a href="../../okjeong/#apt={slug}&amp;tab=aca&amp;sub={k}" data-c="학원 / {t}"><span>{t}</span><i><u style="width:{round(c / top * 100)}%"></u></i><b>{c}곳</b></a></li>' for k, t, c in acs) + '</ul>\n<p>직선 500m 안, 걸어서 10분쯤이에요. 과목을 누르면 지도에서 가까운 순서로 볼 수 있어요. 여러 과목을 가르치는 곳은 과목마다 셌어요.</p>'
        t = min(AC.T, key=lambda t: math.hypot(t['x'] - p['x'], t['z'] - p['z']))
        if math.hypot(t['x'] - p['x'], t['z'] - p['z']) <= 1000:   # 걸어갈 만한 상권이면 그 모아보기 페이지로(2026-12-27)
            body += f'<p class="go"><a class="b v" href="../../aca/{t["k"]}/" data-c="학원 상가 보기">📚 {esc(t["n"])} 학원 {len(t["L"])}곳 모아보기</a></p>'
        body += '</section>\n'
    if pre:
        body += f'<p class="n">아직 입주 전이라 {"매매·전월세와" if V is not None else "실거래가와"} 실제 관리비 자료가 없어요. 입주한 뒤 자료가 나오면 저절로 채워져요.</p>\n'
    elif not T and V is None:
        body += '<p class="n">실거래가 자료가 아직 없어요. 자료가 들어오면 저절로 채워져요.</p>\n'
    body += deals(T, D, k, slug, D['hi'].get(k, []), bool(I.get(k, {}).get('rent')), I.get(k, {}).get('use') or '') + presale(V, D, name, slug, bool(T))
    if len(ty) > 1:
        body += '\n<section><h2>평형별 세대수</h2>\n<ul class="ty">' + ''.join(f'<li><b>{size(t)}</b> {n(t[2])}세대<small>전용 {int(t[0] + 1e-6)}㎡</small></li>' for t in ty) + '</ul></section>'
    body += types(name, slug)
    if p['alias']:
        body += f'\n<p class="n">이렇게도 불러요: {esc(", ".join(p["alias"]))}</p>'
    if near:
        body += '\n<section><h2>가까운 단지</h2>\n<ul class="near">' + ''.join(f'<li><a href="../{q["slug"]}/" data-c="가까운 단지 고르기"><img src="../img/{photo(q["slug"])}.s.jpg" width="480" height="252" loading="lazy" alt="">{esc(q["name"])}</a></li>' for q in near) + '</ul></section>'
    body += '\n</main>\n<footer>숫자는 K-apt, 국토교통부, 행정안전부, 경기도교육청, 학구도의 공개 자료예요. 중요한 결정은 원래 자료에서 한 번 더 확인해 주세요.</footer>'
    ld = {'@context': 'https://schema.org', '@type': 'ApartmentComplex', 'name': name, 'url': f'{BASE}apt/{slug}/', 'image': f'{BASE}apt/img/{img}.jpg', 'address': {'@type': 'PostalAddress', 'addressCountry': 'KR', 'addressRegion': '경기도', 'addressLocality': '양주시', **({'streetAddress': p['dong']} if p['dong'] else {})}}
    if p['alias']:
        ld['alternateName'] = p['alias']
    return shell(title, desc, f'{BASE}apt/{slug}/', f'apt/img/{img}.jpg', name + ' 3D', body, '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c') + '</script>\n')


def listing(L, I, F, ac, fac):
    G = {}
    for p in L:
        G.setdefault(p['area'], []).append(p)
    body = '<header><a href="../okjeong/" data-c="목록에서 지도 열기">3D 지도 열기</a></header>\n<main>\n<h1>양주 아파트 한눈에 보기</h1>\n<p class="w">단지를 누르면 3D 사진과 세대수, 배정 초등학교, 최근 실거래가가 나와요.</p>\n<p class="go"><a class="b v" href="../aca/" data-c="학원 모아보기">📚 양주 학원 ' + str(ac) + '곳 모아보기</a></p>\n<p class="go"><a class="b v" href="../okjeong/#jn=&amp;tab=jn" data-c="목록에서 새 전세 계약 수">📝 동네마다 매매·전세·월세 계약 수 보기</a></p>\n' + fac
    for g in ('옥정신도시', '회천신도시·덕계동', '덕정·고암동', '고읍지구', '삼숭동', '양주역 둘레'):
        q = sorted(G.get(g, []), key=lambda p: (p['plan'], p['site'], p['name']))
        if q:
            hh = lambda p: (I.get(key(p['name']), {}).get('n') or (F.get(key(p['name'])) or {}).get('hh'))
            soon = lambda p: (lambda v: f" · {n(v['pn'])}세대" + (f" + 오피스텔 {n(v['po']['n'])}실" if v.get('po') else '') + ' 예정' if v.get('pn') else '')(I.get(key(p['name']), {}))
            small = lambda p: '분양 예정' + soon(p) if p['plan'] else '입주 전' + soon(p) if (p['site'] or p['name'] in PRE) and not I.get(key(p['name']), {}).get('use') else f'{n(hh(p))}세대' if hh(p) and not (F.get(key(p['name'])) or {}).get('note') else ''
            body += f'<section><h2>{g}</h2>\n<ul class="near">' + ''.join(f'<li><a href="{p["slug"]}/" data-c="목록에서 고르기"><img src="img/{photo(p["slug"])}.s.jpg" width="480" height="252" loading="lazy" alt="">{esc(p["name"])}<small>{small(p)}</small></a></li>' for p in q) + '</ul></section>\n'
    img = photo('detre') or photo(L[0]['slug'])
    return shell(f'양주 아파트 목록 | 옥정·회천·덕정·고읍·삼숭 {len(L)}곳', '옥정신도시, 회천신도시, 덕정, 고읍, 삼숭동, 양주역 둘레 아파트의 3D 사진과 세대수, 배정 초등학교, 최근 실거래가를 모았어요.', f'{BASE}apt/', f'apt/img/{img}.jpg', '양주 아파트 3D', body + '</main>\n<footer>숫자는 K-apt, 국토교통부, 행정안전부, 학구도의 공개 자료예요.</footer>')


def save(f, t):
    """날짜 말고 바뀐 것이 있거나 7일이 지났으면 씀. 돌려줌 = 1이면 씀"""
    cut = lambda s: re.sub(r'<time>[^<]*</time>', '', s)
    if os.path.exists(f):
        o = open(f, encoding='utf-8').read()
        if o == t:
            return 0
        m = re.search(r'<time>(\d+)월 (\d+)일</time>', o)
        if m and cut(o) == cut(t):
            w = dt.date(NOW.year, int(m[1]), int(m[2]))
            w = w.replace(year=NOW.year - 1) if w > NOW.date() else w
            if (NOW.date() - w).days < 7:
                return 0
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, 'w', encoding='utf-8').write(t)
    return 1


def academy_data():
    s = open('okjeong/index.html', encoding='utf-8').read()
    return page_aca.Data(load('okjeong/aca.json'), table(s, r'\[\["[^"]+",\[[-\d.e,]+\],"[a-z0-9]+"\]'), area), [(f[0], f[2], f[3]) for f in table(s, r'\[\["[^"\]]+","아파트",-?[\d.]+') if f[1] == '학교']


def facility_data(SCH):   # 학교 숫자 = 지도의 S 표
    s = open('okjeong/index.html', encoding='utf-8').read()
    return page_fac.data(lambda f: load(f'okjeong/{f}.json'), table(s, r'\{"옥정초등학교":\['), SCH, area)


def main():
    L, (AC, SCH) = places(), academy_data()
    FC = facility_data(SCH)
    if '--need' in sys.argv:
        want = set(sys.argv[sys.argv.index('--need') + 1:])
        was = load(f'{OUT}/img/look.json')   # 완성되지 않은 모습으로 찍은 사진만 적혀 있음. page_shot.js가 찍을 때마다 고침
        J = {**page_aca.need(AC, want), **page_fac.need(FC, want)}
        print(json.dumps({**{p['slug']: p['look'] for p in L if p['slug'] in want or not photo(p['slug']) or p['look'] != was.get(p['slug'], 0)}, **J}, ensure_ascii=False, separators=(',', ':')))
        return
    get = lambda f: load(f'okjeong/{f}.json')
    I, F, P, D = get('info')['names'], get('fee'), get('pop')['names'], get('deal')
    A = get('aca')
    I, F, P, D['names'] = ({key(k): v for k, v in m.items()} for m in (I, F, P, D['names']))
    D['pre'], D['dg'], D['fl'], D['rank'], D['sn'], D['jn'], D['jw'], D['wr'] = ({key(k): v for k, v in D.get(q, {}).items()} for q in ('pre', 'dg', 'fl', 'rank', 'sn', 'jn', 'jw', 'wr'))   # rank도(2026-12-29): 이름에 띄어쓰기가 있는 단지는 '1년 보통'이 빠져 있었음
    D['hi'] = {key(k): v for k, v in (get('new').get('hi') or {}).items()}   # 1년 안의 신고가(2026-12-31)
    no = [p['name'] for p in L if not photo(p['slug'])]
    if no:
        print('사진이 없어 이번에 뺀 곳:', no)
    L = [p for p in L if photo(p['slug'])]
    save(f'{OUT}/live.js', live())
    new = {p['slug'] for p in L if save(f'{OUT}/{p["slug"]}/index.html', page(p, L, I, F, P, D, A, AC))}
    top = save(f'{OUT}/index.html', listing(L, I, F, len(AC.L), page_fac.links(FC)))
    put = lambda title, desc, url, img, alt, body, ld=None, hide=False: shell(title, desc, url, img, alt, body, '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c') + '</script>\n' if ld else '', hide)
    acs = page_aca.make(AC, [{**p, 'img': photo(p['slug'])} for p in L if not p['plan']], SCH, far, put, save) + page_fac.make(FC, len(AC.L), put, save)
    old = dict(re.findall(r'<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>', open('sitemap.xml', encoding='utf-8').read())) if os.path.exists('sitemap.xml') else {}
    today, rows = NOW.strftime('%Y-%m-%d'), []
    for u, ch in [(BASE + 'okjeong/', 0), (BASE + 'apt/', top), *((f'{BASE}apt/{p["slug"]}/', p['slug'] in new) for p in L), *acs]:
        rows.append(f'<url><loc>{u}</loc><lastmod>{today if ch or u not in old else old[u]}</lastmod></url>')
    open('sitemap.xml', 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(rows) + '\n</urlset>\n')
    print('단지', len(L), '곳, 새로 쓴 페이지', len(new))


if __name__ == '__main__':
    main()
