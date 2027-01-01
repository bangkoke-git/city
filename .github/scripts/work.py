#!/usr/bin/env python3
"""동네 공사 소식과 새로 지어질 건물 → okjeong/work.json (2027-01-01 사용자). 지도는 sims/today·over·work/block.html.
① 나라 공사 = 조달청 나라장터 계약정보(data.go.kr 15129427, 한 번에 7일치만 물을 수 있음)와 발주계획(15129462, 한 번에 한 달). ② 건물 = 국토교통부 건축인허가정보(15136267). 모두 DATA_GO_KR_KEY.
날마다 지난 12일 안에 맺은(바뀐) 계약만 물어 .github/scripts/work_state.json에 더하고, 아직 안 끝난 공사만 골라 적음. 못 받으면 지난 값 그대로.
빼는 것: 작은 수리·교체·도색·단가 계약(SMALL), LEAST억보다 작은 것, 남양주와 다른 도의 '양주'·'옥정'·'회천'. 한 곳에서 나눠 맺은 전기·소방·통신 공사는 큰 공사 하나로 묶음(site()).
★ 기록(log)과 자료에 담당자 이름·전화·건축주 이름을 적지 않음. 건물 이름의 괄호는 회사나 사람 이름이라 뺌.
work.json {at, w: [[이름, 맡긴 곳, 시작, 끝, 억, 자리 [x, z] 또는 0, 갈래(0 공사 중, 1 곧 시작, 2 업체를 고르는 중)]], b: [[이름, 용도, 층(땅 위), 지하, 넓이 ㎡, 세대, 공사 중 1 · 허가만 0, 착공일이나 허가일, 주소, 자리 또는 0, 자리가 옆 땅이면 1]]}"""
import collections, concurrent.futures, datetime, json, os, re, sys
import kid
from steady import MISS, PART
from kid import No, call, inside, place

OUT, STATE = 'okjeong/work.json', '.github/scripts/work_state.json'
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date(); DAY = str(NOW)
API = 'https://apis.data.go.kr/'
LEAST = 3   # 억
SMALL = re.compile(r'보수|교체|단가|도색|철거|환기|추락|방수|리모델링|청소|점검|준설|포장도|환경개선|공간조성|충전|케이블|배전|관사|보강|도장|BF|정비공사\(|네트워크|이설|해체')
BIG = re.compile(r'신축|건립|증축|부지조성|확포장|확·포장|확장|정비사업|철도|개설|개선사업|설치사업|조성|설치공사|이전|조경')
NEW = re.compile(r'신축|건립|증축')


def body(b):
    try:
        R = json.loads(b); B = R['response']['body']
    except (ValueError, KeyError, TypeError):
        raise No('응답 모양이 다름')
    I = B.get('items') or []; I = I.get('item', []) if isinstance(I, dict) else I
    return int(B.get('totalCount') or 0), [I] if isinstance(I, dict) else I


def every(u, **q):
    n, R = call(API + u, 'DATA_GO_KR_KEY', 'serviceKey', body, tries=5, rest=4, wait=45, pageNo=1, numOfRows=100, **q); p = 2
    while len(R) < n and p < 80:
        _, L = call(API + u, 'DATA_GO_KR_KEY', 'serviceKey', body, tries=5, rest=4, wait=45, pageNo=p, numOfRows=100, **q); p += 1
        if not L: break
        R += L
    if len(R) < n * .98: raise No(f'{n}줄 가운데 {len(R)}줄만 옴')
    return R


def asks(J, f):
    """여러 물음을 셋씩 나란히. (받은 것들, 못 받은 수)"""
    def one(j):
        try: return f(j)
        except No as e: print('  못 받음', str(e)[:80], flush=True); return None
    with concurrent.futures.ThreadPoolExecutor(3) as x: R = list(x.map(one, J))
    return [r for r in R if r is not None], sum(r is None for r in R)


ymd = lambda d: str(d).replace('-', '')
won = lambda r, *k: next((float(r[i]) for i in k if str(r.get(i) or '').strip() not in ('', '0', '0.0')), 0.0)


def ours(name, inst):
    """경기도 양주시의 공사인가"""
    n, i = name.replace('남양주', ''), inst.replace('남양주', '')
    if re.search(r'경상|전라|충청|강원|제주|대구|부산|울산|대전|광주|인천|전남|전북|경남|경북|충남|충북|양산|서울특별시|한국전력|가스공사', i): return False
    if '양주' in i and '동두천양주' not in i: return True
    return bool(re.search(r'양주(?!중|동)|(?<![가-힣])옥정|도봉산|회천\d|회천동|덕정|고읍', n)) and not re.search(r'옥회천|선인|남양주', name)


def state(days):
    S = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}
    J = []
    for w in range((days + 6) // 7):
        e = NOW - datetime.timedelta(7 * w); b = e - datetime.timedelta(6)
        for q in ({'insttDivCd': '1', 'insttNm': '양주'}, {'insttDivCd': '2', 'insttNm': '양주'}, *({'cnstwkNm': n} for n in ('양주', '옥정', '회천', '덕정', '고읍'))):
            J.append(dict(inqryDiv='1', type='json', inqryBgnDate=ymd(b), inqryEndDate=ymd(e), **q))
    R, bad = asks(J, lambda q: every('1230000/ao/CntrctInfoService/getCntrctInfoListCnstwkPPSSrch', **q))
    if bad > len(J) * .3: raise No(f'계약 {len(J)}번 가운데 {bad}번을 못 받음')
    add([r for L in R for r in L], S)
    return S, bad


def add(R, S):
    """계약 줄 → S{공사 이름: [맡긴 곳, 계약한 날, 시작, 끝, 원]}. 같은 공사를 고친 계약은 가장 새것만"""
    for r in R:
        n, i = re.sub(r'\s+', ' ', r.get('cnstwkNm') or '').strip(), ' '.join([r.get('cntrctInsttNm') or '', *re.findall(r'\^([^\^\]]*[가-힣][^\^\]]*)\^', r.get('dminsttList') or '')])
        if not n or not ours(n, i): continue
        d = r.get('cntrctCnclsDate') or r.get('cntrctDate') or ''; end = r.get('ttalCcmpltDate') or r.get('thtmCcmpltDate') or ''; own = re.search(r'\^\d+\^([^\^]*)\^', r.get('dminsttList') or '')
        q = [own[1] if own else r.get('cntrctInsttNm') or '', d, r.get('cbgnDate') or '', end, int(won(r, 'totCntrctAmt', 'thtmCntrctAmt'))]
        if n not in S or S[n][1] <= d: S[n] = q
    old = str(NOW - datetime.timedelta(60))
    for n in [n for n, q in S.items() if q[3] < old]: del S[n]   # 끝난 지 두 달이 지난 것은 지움


# 이름이 여러 가지로 적히는 큰 공사는 하나로: [식, 보일 이름, 지도 자리]. 자리는 공사 이름으로 맞춤. 그 밖의 공사는 아래 SPOT에서 낱말로 찾고, 없으면 글로만
SITE = [   # 회천4중 = 도둔중, 양주2고 = 도둔고로 봄: 둘 다 2027년 3월에 여는 중·고 한 쌍이고 이 지원청이 지금 짓는 학교가 이 둘뿐(2027-01-01, 이름을 바꿨다는 공고는 못 찾음)
    (r'도봉산\s*[-~∼]\s*옥정', '7호선 도봉산~옥정 연장', (-52, 595)), (r'옥정\s*[-~∼]\s*포천', '7호선 옥정~포천 연장', 0),
    (r'테크노밸리', '경기양주 테크노밸리', (-3500, 5400)), (r'은남', '양주은남 일반산업단지', 0), (r'양주2고', '도둔고등학교 새로 짓기', (-3120, 999)), (r'회천4중', '도둔중학교 새로 짓기', (-3226, 946)),
    (r'옥정2동 행정복지센터', '옥정2동 행정복지센터 신축', (76, 1126)), (r'생활자원회수센터', '양주시 생활자원회수센터 관리동', 0), (r'노후하수관로', '양주시 낡은 하수관 바꾸기', 0), (r'수소도시', '양주 수소도시 진입도로', 0),
    (r'옥정중심상가 상습정체', '옥정 중심상가 막히는 길 고치기', (-60, 640)), (r'백석\s*[-~∼]\s*양주역', '백석~양주역 도로 넓히기(1구간)', 0), (r'백석파출소', '백석파출소 새로 짓기', 0), (r'용수구', '양주시 수돗물 용수구 설치', 0),
]


def site(n):
    for p, t, xz in SITE:
        if re.search(p, n): return t, xz
    t = re.sub(r'\(가칭\)|\[[^\]]*\]|\((?:[^)]*(?:차|분|총괄|구역|계속비|건축|토목|전기|통신|소방|기계|건설|조경)[^)]*)\)|조달계약 요청|^20\d\d년?\s*', ' ', n)
    t = re.sub(r'\s*(?:건축|전기|소방|통신|기계|조경|토목|정보통신|설비)?\s*공사\s*$', '', re.sub(r'\s+', ' ', t).strip()); return t, 0


def works(S, plans):
    G = {}
    for n, (who, d, a, b, w) in S.items():
        t, xz = site(n); g = G.setdefault(t, dict(w=0, L=[], xz=xz)); g['L'].append((w, n, who, a, b))
    out = []
    for t, g in G.items():
        L = [q for q in g['L'] if q[4] >= DAY]
        if not L: continue
        one = {}   # '(2차분)'·'(총괄)'처럼 같은 공사를 나눠 맺은 계약은 전체 금액이 되풀이해 적히므로 큰 것 하나만 더함
        for q in L: k = re.sub(r'\((?:[^)]*(?:차|분|총괄)[^)]*)\)|\s', '', q[1]); one[k] = max(one.get(k, 0), q[0])
        tot = sum(one.values()) / 1e8; L.sort(key=lambda q: -q[0]); _, n, who, a, b = L[0]; known = any(re.search(p, n) for p, *_ in SITE)
        if tot < LEAST or not known and (SMALL.search(n) or not BIG.search(n)): continue
        out.append([t, short(who), ymd(a), ymd(b), round(tot, 1), list(g['xz']) if g['xz'] else 0, 1 if a > DAY else 0])
    have = {q[0] for q in out} | {site(n)[0] for n in S}
    for n, who, m, w in plans:
        t, xz = site(n)
        if t in have or w < LEAST * 1e8 or SMALL.search(n) or not BIG.search(n): continue
        have.add(t); out.append([t, short(who), m, '', round(w / 1e8, 1), list(xz) if xz else 0, 2])
    return sorted(out, key=lambda q: (q[6], q[3] or '9', q[0]))


def short(w):
    w = re.sub(r' 도시환경사업소.*$|^경기도교육청 경기도|^경기도교육청 |^국토교통부 서울지방국토관리청 |^경찰청 |^경기도 (?=경기도|양주)', '', w); return {'경기도청 북부청사': '경기도', '경기도건설본부': '경기도 건설본부'}.get(w, '조달청 계약' if w.startswith('조달청') else w)


def plan():
    """업체를 고르려고 올라온 공사 [이름, 맡길 곳, 달, 원]: 지난 석 달과 다음 석 달"""
    J, y = [], NOW.year * 12 + NOW.month - 1; mon = lambda k: (k // 12, k % 12 + 1)
    for k in range(y - 3, y + 4):
        o = '%d%02d' % mon(k)
        for j in range(y - 3, y + 1):
            a = datetime.date(*mon(j), 1); b = min(datetime.date(*mon(j + 1), 1) - datetime.timedelta(1), NOW)
            for q in ({'orderInsttNm': '양주'}, {'bizNm': '양주'}): J.append(dict(type='json', orderBgnYm=o, orderEndYm=o, inqryBgnDt=ymd(a) + '0000', inqryEndDt=ymd(b) + '2359', **q))
    R, bad = asks(J, lambda q: every('1230000/ao/OrderPlanSttusService/getOrderPlanSttusListCnstwkPPSSrch', **q)); P = {}
    for r in (r for L in R for r in L):
        n = re.sub(r'\s+', ' ', r.get('bizNm') or '').strip()
        if n and ours(n, r.get('orderInsttNm') or ''): P[n] = [n, r.get('orderInsttNm') or '', f"{r.get('orderYear')}{int(r.get('orderMnth') or 0):02d}", won(r, 'sumOrderAmt')]
    return list(P.values()), bad


# ---------- 건물
DONG = {101: '유양동', 102: '어둔동', 103: '남방동', 104: '마전동', 105: '산북동', 106: '광사동', 107: '만송동', 108: '삼숭동', 109: '고읍동', 110: '덕계동', 111: '덕정동', 112: '율정동', 113: '옥정동', 114: '봉양동', 115: '회암동', 116: '고암동', 117: '회정동'}   # 지도에 있는 동네(읍·면은 지도 밖)
AREA = 660   # ㎡보다 작은 건물은 뺌(한 층 약 200평)
SKIP = re.compile(r'군사|자원순환|동물및식물|위험물|묘지|발전|공장|가설')
s = lambda r, k: str(r.get(k) or '').strip()
USE = {'제1종근린생활시설': '상가', '제2종근린생활시설': '상가', '업무시설': '사무실·오피스텔(업무시설)', '공동주택': '빌라·아파트(공동주택)', '단독주택': '단독주택', '판매시설': '큰 가게(판매시설)', '노유자시설': '어린이·어르신 시설', '자동차관련시설': '주차장·자동차 시설', '창고시설': '창고', '숙박시설': '숙박시설', '종교시설': '종교시설', '교육연구시설': '학교·교육 시설', '의료시설': '병원', '운동시설': '운동시설', '문화및집회시설': '문화시설', '운수시설': '역·터미널'}


def nice(r):
    """건물 이름. 땅 번호나 회사·사람 이름만 적힌 것은 '옥정동 967-5 새 건물'처럼"""
    t = re.sub(r'\(.*?\)|\(.*$|#\w|주건축물제?\d*동?|일반건축물|신축공사|증축공사', ' ', s(r, 'bldNm')); t = re.sub(r'[가-힣]+동\s*(?:산?\d[\d-]*)?(?:번지)?\s*', ' ', t) if re.search(r'[가-힣]동\s*산?\d', t) else t; t = re.sub(r'\s+', ' ', t).strip(' -,')
    bare = re.fullmatch(r'(?:제?\d종?)?(?:근린생활시설|근생|업무시설|창고시설|교육연구시설|공장|오피스텔|숙박시설|운동시설|판매시설|건물|및|주차장|\s|\d|[,·])*', t)
    return '' if bare or len(t) < 3 else t


def lots(L):
    """상가 자료의 땅 번호 → 자리. {(동, 본번): {부번: [(x, z)]}}"""
    A = collections.defaultdict(lambda: collections.defaultdict(list))
    for i in L:
        m = re.search(r'양주시\s+([가-힣0-9]+동)\s+(\d+)(?:-(\d+))?', i.get('lnoAdr') or '')
        if m and i.get('lat'): A[m[1], int(m[2])][int(m[3] or 0)].append(place(float(i['lat']), float(i['lon'])))
    return A


def spot(A, d, b, j):
    """([x, z], 옆 땅이면 1). 같은 땅이 없으면 번호가 가장 가까운 옆 땅(3번 차이까지)"""
    L = A.get((d, b))
    if not L: return 0, 0
    k = min(L, key=lambda q: (abs(q - j), q))
    if abs(k - j) > 3: return 0, 0
    P = L[k]; q = [sorted(p[i] for p in P)[len(P) // 2] for i in (0, 1)]; return (q, int(k != j)) if inside(*q) else (0, 0)


def houses(old):
    def one(c):
        return every('1613000/ArchPmsHubService/getApBasisOulnInfo', sigunguCd='41630', bjdongCd=f'{c}00', _type='json', startDate=f'{NOW.year - 3}0101', endDate=ymd(DAY))
    R, bad = asks(list(DONG), one)
    if bad: raise No(f'건축 허가 {len(DONG)}동 가운데 {bad}동을 못 받음')
    D = {}
    for r in (r for L in R for r in L):
        k = s(r, 'platPlc')
        if s(r, 'archGbCdNm') and (k not in D or s(r, 'crtnDay') > s(D[k], 'crtnDay')): D[k] = r
    two, four = ymd(NOW - datetime.timedelta(730)), ymd(NOW - datetime.timedelta(1460)); K = []
    for k, r in D.items():
        use, real = s(r, 'mainPurpsCdNm'), s(r, 'realStcnsDay')
        if s(r, 'archGbCdNm') not in ('신축', '재축') or s(r, 'useAprDay') or float(r.get('totArea') or 0) < AREA or SKIP.search(use): continue
        if (real or '0') < four and s(r, 'archPmsDay') < two: continue   # 허가받고 두 해가 지나도록 시작 안 한 것, 시작한 지 네 해가 지난 것은 멈췄을 수 있어 뺌
        K.append(r)
    print('짓는 중이거나 허가받은 건물', len(K), flush=True)
    F = {q[8]: q[2:4] for q in old if q[2]}
    def floor(r):
        ad = where(r)
        if ad in F: return ad, F[ad]
        try: L = every('1613000/ArchPmsHubService/getApDongOulnInfo', sigunguCd='41630', bjdongCd=s(r, 'bjdongCd'), bun=s(r, 'bun'), ji=s(r, 'ji'), _type='json')
        except No: return ad, [0, 0]
        L = [q for q in L if s(q, 'mgmPmsrgstPk') == s(r, 'mgmPmsrgstPk')] or L
        return ad, [max([int(float(q.get('grndFlrCnt') or 0)) for q in L] or [0]), max([int(float(q.get('ugrndFlrCnt') or 0)) for q in L] or [0])]
    with concurrent.futures.ThreadPoolExecutor(3) as x: F.update(dict(x.map(floor, K)))
    try: kid.stores(); A = lots(kid.LIFE)
    except No as e: print('자리 자료를 못 받음', e); A = {}
    P = {q[8]: q[9:11] for q in old if q[9]}; out = []
    for r in K:
        ad = where(r); m = re.search(r'([가-힣]+동) 산?(\d+)(?:-(\d+))?', ad); xz, side = spot(A, m[1], int(m[2]), int(m[3] or 0)) if m and A else (0, 0)
        if not xz and ad in P: xz, side = P[ad]
        real = s(r, 'realStcnsDay'); use = s(r, 'mainPurpsCdNm'); nm = nice(r)
        out.append([nm, USE.get(use, use), *F.get(ad, [0, 0]), round(float(r['totArea'])), int(r.get('hhldCnt') or 0), int(bool(real)), real or s(r, 'archPmsDay'), ad, xz, side])
    return sorted(out, key=lambda q: (-q[6], -int(q[7] or 0), q[8]))


def where(r):
    return re.sub(r'^경기도 양주시\s*|번지$', '', s(r, 'platPlc')).strip()


def main():
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {'w': [], 'b': []}; code = 0
    try:
        S, bad = state(int(os.environ.get('WORK_DAYS') or 12)); P, b2 = plan(); W = works(S, P); code = PART if bad or b2 else 0
        if len(W) < len(old['w']) * .5: raise No(f"공사가 갑자기 줄어 안 씀({len(old['w'])} → {len(W)})")
        json.dump(dict(sorted(S.items())), open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    except No as e: print('나라장터를 못 받음(지난 값 그대로):', e); W, code = [q for q in old['w'] if not q[3] or q[3] >= ymd(DAY)], PART
    try:
        B = houses(old['b'])
        if len(B) < len(old['b']) * .5: raise No(f"건물이 갑자기 줄어 안 씀({len(old['b'])} → {len(B)})")
    except No as e: print('건축 허가를 못 받음(지난 값 그대로):', e); B, code = old['b'], MISS if code else PART
    print('공사', len(W), '자리', sum(bool(q[5]) for q in W), '건물', len(B), '공사 중', sum(q[6] for q in B), '자리', sum(bool(q[9]) for q in B), '옆 땅', sum(q[10] for q in B), '층', sum(bool(q[2]) for q in B))
    new = {'at': ymd(DAY), 'w': W, 'b': B}
    if os.environ.get('GITHUB_REF_NAME', 'main') != 'main': print('WORK', json.dumps(new, ensure_ascii=False, separators=(',', ':')))
    if W or B: json.dump(new, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return code


if __name__ == '__main__':
    sys.exit(main())
