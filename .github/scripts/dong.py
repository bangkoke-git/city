#!/usr/bin/env python3
"""비싸게 거래된 동과 한 층의 값(2026-12-29 사용자). deal.py가 실거래가를 받을 때마다 불러 deal.json의 dong·floor 칸을 만듦. 새 단지는 할 일 없음(동 자리는 okjeong/near.json).
셈 = 거래 한 건의 값(로그)을 '단지·평형의 보통 값 + 그 지역의 때(달) + 층 + 동'으로 나눔. 그래서 고층이 많이 팔렸거나 값이 오른 뒤에 팔린 동이 비싸 보이지 않음.
- 2년 치 매매에서 직거래를 빼고, 동 셈에서는 1~3층도 뺌(층이 낮은 단지는 안 뺌). 동은 등기가 끝난 거래에만 있음
- 거래가 적은 동은 우연일 수 있어 차이를 0 쪽으로 당겨 적음(SD = 동끼리 진짜로 차이 나는 만큼, 잰 값). 당긴 값이 그 흔들림의 SURE배를 넘고 WON만 원·PCT 넘게 비싼 동만, 셋까지. 낮은 동은 적지 않음
- ★ 동은 같은 평형(전용면적) 거래끼리만 견줌(2026-12-29 사용자 "평형별로"). 단지의 모든 평형을 모으면 28평형만 팔린 동이 35평형 값으로 적히는 일이 있었음. 층은 모든 평형을 모아 재고(평형마다 나누면 거래가 모자람) 평형마다의 값으로 바꿔 적음
결과 dg {이름표: [[전용면적, [[동, 높은 만 원, 거래 수], …]], …]}, fl {이름표: [[전용면적, [[첫 층, 끝 층(0 = 그 위 모두), 기준과의 차이 만 원, 거래 수, 기준이면 1], …]], …]}. 둘 다 많이 거래된 평형이 먼저"""
import collections, math, re, statistics

MIN, SD, SURE, PCT, WON = 5, 0.0095, 1.0, 0.005, 300   # 동마다 있어야 할 거래 수, 동끼리 차이의 표준편차, 믿을 만한 정도, 가장 작은 차이
# SD는 2026-12-29에 거래를 반씩 나눠 잰 값(0.95%). 더 크게(1.3%·1.6%) 넣으면 단지는 늘지만 적는 금액이 나머지 반에서 잰 값보다 1.4~2배 부풀려짐.
# SURE는 SD 셋 x SURE 다섯 x PCT 둘 = 30가지를 견줘 고름. 이 값에서 반쪽으로 고른 동이 나머지 반에서도 비싼 비율 69%(우연이면 50%), 적은 차이 1.10% / 나머지 반 1.17%. 평형별로 나눈 뒤 다시 재어 71%, 1.09% / 1.68%(/tmp 시험, 60번). 확실한 순위가 아니니 화면에 '참고'라고 적을 것
BANDS = [(1, 3), (4, 9), (10, 19), (20, 0)]
AREA = {'옥정동': 'o', '율정동': 'o', '회암동': 'o', '덕계동': 'h', '회정동': 'h', '덕정동': 'd', '고암동': 'd', '봉양동': 'd'}   # 값이 함께 움직이는 지역. 나머지(고읍·삼숭·만송·광사)는 한 묶음


def label(t):
    """신고된 동 이름 → 숫자만('105동', '105', '금광아파트 제106동'). '주건축물제1'처럼 동 번호가 아닌 것은 ''"""
    m = re.search(r'(\d{1,4})\s*동?$', str(t or '').strip())
    return m.group(1) if m and '주건축물' not in str(t) else ''


def band(f):
    return next((i for i, (a, b) in enumerate(BANDS) if a <= f and (not b or f <= b)), 0)


def fit(deals, floors=True):
    """deals = [{n 단지, s 평형, p 만 원, d 계약일, f 층, g 동 또는 '', a 지역}] → 거래마다 남은 차이 e(동 효과가 들어 있음), 층을 뺀 나머지 q"""
    ym = lambda r: r['d'] // 10000 * 12 + r['d'] // 100 % 100
    M0 = min(map(ym, deals)); M1 = max(map(ym, deals))
    for r in deals:
        r['y'], r['m'], r['b'] = math.log(r['p']), ym(r) - M0, min(5, max(0, (r['f'] - 4) // 5 + 1)) if r['f'] > 3 else 0
    T = collections.defaultdict(float); F = collections.defaultdict(float); FC = collections.defaultdict(float); G = collections.defaultdict(float); A = {}; SL = collections.defaultdict(float)
    by = collections.defaultdict(list); cx = collections.defaultdict(list); mm = collections.defaultdict(list); fb = collections.defaultdict(list); fc = collections.defaultdict(list); gg = collections.defaultdict(list)
    for r in deals:
        by[r['n'], r['s']].append(r); cx[r['n']].append(r); mm[r['a'], r['m']].append(r); fb[r['b']].append(r); fc[r['n'], r['b']].append(r)
        if r['g']: gg[r['n'], r['g']].append(r)
    mid = (M1 - M0) / 2; t = lambda r: (r['m'] - mid) / 12
    part = lambda r: (A.get((r['n'], r['s']), 0), T[r['a'], r['m']] + SL[r['n']] * t(r), F[r['b']] + FC[r['n'], r['b']], G[r['n'], r['g']] if r['g'] else 0)
    left = lambda r, skip: r['y'] - sum(v for i, v in enumerate(part(r)) if i != skip)
    for _ in range(40):
        for k, L in by.items(): A[k] = statistics.median(left(r, 0) for r in L) if _ < 5 else sum(left(r, 0) for r in L) / len(L)
        raw = {k: (sum(left(r, 1) + SL[r['n']] * 0 - SL[r['n']] * t(r) for r in L), len(L)) for k, L in mm.items()}
        for a in {k[0] for k in raw}:   # 달마다의 값은 앞뒤 한 달과 함께(거래가 적은 달이 튀지 않게)
            for m in range(M1 - M0 + 1):
                W = [(raw[a, m + j], w) for j, w in ((-1, .5), (0, 1), (1, .5)) if (a, m + j) in raw]
                if W: T[a, m] = sum(v[0] * w for v, w in W) / sum(v[1] * w for v, w in W)
        for n, L in cx.items():   # 단지마다 지역보다 더 오르거나 덜 오른 만큼(거래가 적으면 0 쪽으로)
            SL[n] = sum(t(r) * (left(r, 1) - T[r['a'], r['m']]) for r in L) / (sum(t(r) ** 2 for r in L) + 8)
        for b, L in fb.items(): F[b] = sum(left(r, 2) - FC[r['n'], b] for r in L) / len(L)
        for k, L in fc.items(): FC[k] = sum(left(r, 2) - F[k[1]] for r in L) / (len(L) + 6)
        for k, L in gg.items(): G[k] = sum(left(r, 3) for r in L) / (len(L) + 6)
        z = F[2]
        for b in list(F): F[b] -= z
    for r in deals:
        r['e'] = left(r, 3); r['q'] = left(r, 2); r['c'] = F[r['b']]   # c = 양주 전체의 층값
    return deals


def clean(L):
    """눈에 띄게 동떨어진 거래(잘못 적힌 값 등)는 뺌"""
    m = statistics.median(r['e'] for r in L); w = statistics.median(abs(r['e'] - m) for r in L) * 1.4826 or 1
    return [r for r in L if abs(r['e'] - m) < 3.5 * w]


def effects(L):
    """한 단지의 거래들 → [(동, 다른 동보다 얼마나(로그, 당긴 값), 믿을 만한 정도, 거래 수)]"""
    L = clean([r for r in L if r['g']]) if any(r['g'] for r in L) else []
    by = collections.defaultdict(list)
    for r in L: by[r['g']].append(r)
    if len(by) < 3 or len(L) < 20: return []   # 견줄 동이 모자람
    av = {g: sum(r['e'] for r in v) / len(v) for g, v in by.items()}
    s2 = sum((r['e'] - av[r['g']]) ** 2 for r in L) / max(1, len(L) - len(by)); out = []
    for g, v in by.items():
        rest = [r for r in L if r['g'] != g]; o = {}
        for r in rest: o.setdefault(r['g'], []).append(r['e'])
        d = av[g] - sum(r['e'] for r in rest) / len(rest); e2 = s2 / len(v) + s2 / len(rest); k = SD ** 2 / (SD ** 2 + e2)
        out.append((g, d * k, d * k / math.sqrt(k * e2), len(v)))   # 뒤의 것 = 당긴 값 ÷ 그 값의 흔들림
    return sorted(out, key=lambda x: -x[1])


def won(v, p):
    return round(p * (math.exp(v) - 1) / 100) * 100   # 100만 원 단위


def usual(V, last):
    """한 평형의 1년 가운데 값"""
    y = [r['p'] for r in V if r['d'] > last - 10000 and r['f'] > 3]
    return statistics.median(y if len(y) >= 3 else [r['p'] for r in V])


def make(deals, flat=()):
    """→ (dg, fl). flat = 층이 낮은 단지 이름들"""
    D, FL = {}, {}
    if len(deals) < 300: return D, FL
    fit(deals); by = collections.defaultdict(list); last = max(r['d'] for r in deals)
    for r in deals: by[r['n']].append(r)
    for n, L in sorted(by.items()):
        for i, (s, c) in enumerate(sorted(collections.Counter(r['s'] for r in L).items(), key=lambda x: (-x[1], x[0]))):
            V = [r for r in L if r['s'] == s]; p = usual(V, last)
            top = [[g, won(v, p), k] for g, v, z, k in effects([r for r in V if r['f'] > 3 or n in flat]) if k >= MIN and z > SURE and v >= PCT and won(v, p) >= WON][:3]
            if top: D.setdefault(n, []).append([round(s, 2), top])
            q = floors(L, p) if not i or c >= 3 else None   # 거래가 두 건뿐인 평형은 보통 값을 모름
            if q: FL.setdefault(n, []).append([round(s, 2), q])
    return D, FL


def floors(L, p):
    """층 묶음마다 기준 묶음과의 차이. 묶음마다 MIN건 넘을 때만, 저층 말고도 둘 넘게 있어야 함"""
    m = statistics.median(r['q'] for r in L); w = statistics.median(abs(r['q'] - m) for r in L) * 1.4826 or 1; B = collections.defaultdict(list)
    for r in L:
        if abs(r['q'] - m) < 4 * w: B[band(r['f'])].append((r['q'], r['c']))
    B = {b: v for b, v in B.items() if len(v) >= MIN}
    if len(B) < 2 or 0 not in B and len(B) < 3 or sum(map(len, B.values())) < 25: return None
    z = 2 if 2 in B else 1 if 1 in B else None
    if z is None: return None
    av = {b: (sum(q for q, c in v) + 6 * sum(c for q, c in v) / len(v)) / (len(v) + 6) for b, v in B.items()}   # 거래가 적은 묶음은 양주 전체의 층값 쪽으로 당김(6건어치)
    return [[*BANDS[b], 0 if b == z else won(av[b] - av[z], p), len(B[b]), *([1] if b == z else [])] for b in sorted(B, reverse=True)]
