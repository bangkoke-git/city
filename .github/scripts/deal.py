#!/usr/bin/env python3
"""아파트 실거래가 받아 오기 (3시간마다, GitHub Actions) → okjeong/deal.json, okjeong/deal_all.json
자료: 국토교통부 실거래가 공개시스템, 공공데이터포털 API(아파트 매매·전월세·분양권 전매). 인증키는 관리비와 같은 GitHub Secrets의 DATA_GO_KR_KEY.
- 최근 24달을 모두 다시 받음(늦게 신고되거나 취소되는 거래가 있음). 취소된 거래는 뺌. 한 달이라도 못 받으면 저장하지 않고 다음 차례에.
- 새 단지: 할 일 없음. fee_map.json에 관리비용 한 줄만 있으면 K-apt 주소의 땅 번호나 이름으로 저절로 이음(첫 거래가 나중에 신고돼도 그때 저절로 나옴). 안 이어지면 deal_map.json에 "지도 이름표 글자": ["법정동 땅번호" 또는 "법정동 실거래가에 적힌 이름(띄어쓰기 없이)", …].
  실행 기록의 '안 이은 거래' 줄에서 땅 번호와 이름을 볼 수 있음
- 분양권(입주 전 아파트를 살 권리, 2026-12-27 신청): 새 공사장은 할 일 없음. plan_map.json의 이름과 신고된 이름을 줄여서 견줘 저절로 이음. 이름이 바뀐 단지처럼 안 이어지면 plan_map.json의 그 줄에 "deal": ["법정동 땅번호"].
  실행 기록의 '안 이은 분양권' 줄에서 땅 번호와 이름을 볼 수 있음. 분양권만 못 받으면 지난 값을 두고 나머지는 저장
- 연립·다세대(파티오포레·라피아노 등)는 따로 활용신청한 자료(2026-12-23 신청). 신청이 풀려 거절되면 건너뜀
결과: {at 받은 날, from 첫 달, names {이름표: [[전용면적㎡, 공급면적㎡(모르면 0), 매매, 전세, 월세, [매매·전세·월세의 2년 치 건수]], …]}}, 거래는 새것부터 3건까지(매매가 null이면 자료를 아직 못 읽는 단지)
  매매 [만 원, 계약일, 층, 1이면 직거래, '동'(등기가 끝난 거래만, 지도에 있는 동만. 없으면 안 적음)] · 전세 [보증금 만 원, 계약일, 층, 1이면 갱신 계약] · 월세 [보증금, 월세, 계약일, 층, 1이면 갱신 계약]
  rank {이름표: [건수, 최고가, 보통 거래가]} (순위 메뉴용, 최근 거래 3건만으로는 셀 수 없어 여기서 셈)
    건수 [[매매 1달, 3달, 1년], [전월세 1달, 3달, 1년]] 계약일 기준(매매 자료를 아직 못 읽는 단지는 매매가 null) · 최고가 [[전용, 공급, 만 원, 계약일, 층, 1이면 직거래], …] 최근 1년(계약일) 안에서 평형마다 한 건
    보통 거래가 [[전용, 공급, 가운데 값 만 원, 건수, 1이면 모든 층으로 셈(1~3층도 들어감, 아니면 안 적음)], …] 최근 1년 매매에서 직거래와 1~3층을 빼고(2026-12-27 사용자: 저층은 값이 낮아 시세를 흐림), 화면에 같은 'N평형'으로 보이는 면적끼리 모아서(전용·공급은 그 가운데 거래가 가장 많은 면적)
      층이 낮은 단지(LOWTOP)와, 1~3층을 빼면 LEAST건이 안 되는 평형은 모든 층으로
    rank의 넷째 칸 = 1이면 층이 낮은 단지(없으면 안 적음). 시세 그래프의 선(sims/deal/block.html)과 내게 맞는 아파트(sims/home/block.html)도 이 기준을 씀
  pre {이름표: [[전용면적㎡, [[만 원, 계약일, 층, 1이면 직거래, 1이면 입주권(없으면 안 적음)], …]], …]} 분양권 2년 치 모두(새것부터). 입주 전 단지는 거래가 없어도 빈 목록으로 적음('거래 없음'을 보여 주려고).
    다 지어진 뒤 보통 매매가 처음 신고되면 저절로 빠짐. names·rank에는 절대 섞지 않음(가격 순위는 이미 지어진 아파트끼리)
  yr {이름표: [[전용, 공급, 전세, 월세, 다시 계약], …]} 최근 1년(계약일)의 전세·월세를 모두 본 값(2026-12-31 사용자 "어반센트럴 왜 최근 1년 거래가 1건뿐이라고 하는가". 그 전에는 화면이 names의 3건만 보고 셈). 화면에 같은 'N평형'으로 보이는 면적끼리 모음(보통 거래가와 같게)
    전세 [가운데 값, 건수, 갱신까지 모두 센 건수, 1이면 갱신 계약뿐이라 그 값] (없으면 0) · 월세 [[보증금, 월세], …] 새 계약만, 없으면 갱신 · 다시 계약 [건수, 오른 돈의 가운데 값, 그 %, 갱신요구권을 쓴 건수, 그대로이거나 내린 건수] (전세를 전세로 다시 맺은 것만, LEAST건이 안 되면 0)
  전세·월세 줄은 갱신이고 앞 계약이 신고됐으면 뒤에 [앞 보증금, 앞 월세, 1이면 갱신요구권 씀]이 더 붙음
  오피스텔(2026-12-31 신청)은 지도에 단지로 있는 곳(어반888·진산블루시엘 등)만 여기에, 나머지 건물은 offi.py → offi.json
  dg·fl = 비싸게 거래된 동과 한 층의 값(dong.py)
  jn {이름표: [달마다 새 전세 계약 수, from 달부터 받은 달까지 24개]} (2027-01-02 사용자 '새 전세 계약 수' 그래프). deal_all.json의 전세 줄에서 넷째 칸이 1(갱신)인 것만 뺀 수라 '지난 거래 더 보기'와 늘 같음. 갱신인지 안 적힌 계약은 새 계약으로 셈. 2년 동안 하나도 없으면 안 적음. 동네로 모으고 임대 단지를 빼는 일은 화면(sims/news/block.html @JN)이 함
  jw = jn과 같은 모양의 새 월세(2027-01-02 사용자 "월세도 저런 데이터 필요할거 같아"). wr {이름표: [전용, 보증금, 월세, 달 차례(jn의 몇째 칸), 전용, …]} 최근 RENT달의 새 월세 금액을 네 개씩 이어 적음('많이 맺은 금액'용)
  jr·wa = 달마다 전세·월세 재계약(갱신) 수(again)
    sn = jn과 같은 모양의 매매(직거래는 뺌, 분양권은 안 들어감). 의정부·경기도와 견주는 값은 gg.json(gg.py)
    jw·wr은 임대 회사가 정한 값으로 한꺼번에 빌려준 계약은 뺌(보증금이 500만 원으로 나눠떨어지지 않고 같은 넓이·보증금·월세가 SAME건 이상: 제이드웰의 8,096만 / 42만 같은 것)
deal_all.json {이름표: [[전용면적㎡, 매매, 전세, 월세], …]} 2년 치 모두(시세 칸의 '지난 거래 더 보기'를 누를 때만 받음). 줄 모양과 차례는 위와 같고, 사고판 적이 없는 임대 단지만 모든 칸이 같은 줄을 하나로
okjeong/new.json = 새로 신고된 거래와 신고가(2026-12-31 사용자) {at, d [[단지, 전용, 공급, 갈래 0 매매·1 전세·2 월세·3 분양권, 거래 줄(위와 같은 모양), 처음 본 날(YYYYMMDD), 신고가면 [그전 최고가, 그 계약일]], …] 최근 SHOW일 동안 새로 나타난 것, hi {단지: [[전용, 최고가, 계약일, 층, 그전 최고가, 그 계약일, 공급], …]} 1년 안에 나온 신고가}
  신고가 = 그 평형의 그전 매매(직거래 빼고, 2006년부터 모두, 옛것은 okjeong/old/)가 LEAST건은 있고 그 모두보다 비싼 것. 처음 거래된 평형은 견줄 것이 없어 안 셈. 취소되면 저절로 빠짐
기록(로그)은 누구나 볼 수 있으니 주소·인증키를 절대 찍지 말 것.
"""
import collections, concurrent.futures as cf, json, os, re, statistics, sys

import dong
import fee
from steady import MISS

OUT, ALL = 'okjeong/deal.json', 'okjeong/deal_all.json'
MONTHS, KEEP = 24, 3
NEW, SHOW, LATE = 'okjeong/new.json', 30, 150   # 새 거래를 보여 줄 날수, 계약한 지 이보다 오래된 줄이 새로 보이면 새 단지를 이은 것 따위라 안 셈(일)
LOWF, LEAST, LOWTOP = 3, 3, 7   # 보통 거래가에서 뺄 층(이 층까지), 빼고 남아야 할 건수, 2년 동안 거래된 가장 높은 층이 이보다 높지 않으면 층이 낮은 단지로 봄
AREA = ('옥정동', '덕계동', '회정동', '율정동', '회암동', '고암동', '덕정동')   # '안 이은 거래' 기록에 보여 줄 법정동


def months():
    y, m = fee.NOW.year, fee.NOW.month
    for _ in range(MONTHS):
        yield f'{y}{m:02d}'
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)


def fetch(svc, ym):
    rows, page = [], 1
    while True:
        b = fee.call(svc, 'get' + svc, LAWD_CD=fee.SIGUNGU, DEAL_YMD=ym, numOfRows=1000, pageNo=page)
        got, total = fee.items(b), int(fee.num(b.get('totalCount')))
        rows += got
        if len(rows) >= total:
            return rows
        if not got:
            raise fee.ApiError(f'{svc} {ym}: {total}건 가운데 {len(rows)}건만 받음')
        page += 1


def text(r, k):
    return str(r.get(k) if r.get(k) is not None else '').strip()


def keys(r):
    umd = text(r, 'umdNm')
    return f"{umd} {text(r, 'jibun')}", umd + ' ' + re.sub(r'\s', '', text(r, 'aptNm') or text(r, 'mhouseNm') or text(r, 'offiNm'))


def short(t):
    """이름 견주기용: 띄어쓰기·기호와 어디에나 붙는 지역 이름을 뺌"""
    return re.sub(r'[^0-9A-Za-z가-힣]|양주|옥정|회천|신도시|아파트|주거행복지원센터|LH', '', t).replace('쳐', '처').lower()


def auto(name, code):
    """fee_map.json에만 있는 단지의 찾을 열쇠: K-apt 주소의 '법정동 땅번호'와 '법정동 ~줄인 이름'(지도 이름표, K-apt 이름)"""
    i = fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=code))
    m = re.search(r'(\S+[동리])(?:\s+([1-9]\d*(?:-[1-9]\d*)?))?(?=[\s-]|$)', i.get('kaptAddr') or '')
    if not m:
        return []
    return ([f'{m.group(1)} {m.group(2)}'] if m.group(2) else []) + sorted({f'{m.group(1)} ~{short(n)}' for n in (name, i.get('kaptName') or '') if short(n)})


def lots():
    """이름표 → 찾을 열쇠들(deal_map.json에 없는 단지는 저절로)과, 빠짐없이 알아냈는지"""
    here = lambda f: json.load(open(os.path.join(fee.HERE, f), encoding='utf-8'))
    want, path = here('deal_map.json'), os.path.join(fee.HERE, 'deal_lots.json')
    old = here('deal_lots.json') if os.path.exists(path) else {}
    new, ask, down = {}, fee.NOW.hour < 3, False   # 땅 번호는 거의 안 바뀌므로 이미 아는 단지는 하루 한 번만 다시 물음
    for name, w in here('fee_map.json').items():
        if name in want:
            continue
        k = f'{w[0]} {name}'
        if (ask or k not in old) and not down:
            try:
                new[k] = auto(name, w[0])
                print('저절로 이음', name, new[k])
            except fee.ApiError as e:
                down = True   # 정부 서버가 답을 안 하면 나머지는 적어 둔 것으로
                print('땅 번호는 적어 둔 것으로', e)
        if k in old:
            new.setdefault(k, old[k])
        if k in new:
            want[name] = new[k]
        else:
            print('땅 번호를 아직 모름', name)
    if new != old:
        with open(path, 'w', encoding='utf-8') as f:
            f.write('{\n' + ',\n'.join(f' {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}' for k, v in new.items()) + '\n}\n')
    return want, all(n in want for n in here('fee_map.json'))


def finder(want):
    """신고 한 건 → 이름표. 땅 번호·적힌 이름이 먼저, 줄인 이름은 한 단지만 가리킬 때만"""
    index = {k: name for name, ks in want.items() for k in ks if '~' not in k}
    loose = collections.defaultdict(set)
    for name, ks in want.items():
        for k in ks:
            if '~' in k:
                loose[k].add(name)

    def find(r):
        lot, nm = keys(r)
        umd, _, n = nm.partition(' ')
        near = loose.get(f'{umd} ~{short(n)}', ())
        return index.get(lot) or index.get(nm) or (next(iter(near)) if len(near) == 1 else None)
    return find


def sizes(name, areas, ty):
    """평형 목록(전용면적). 관리비 창과 같은 건축물대장 평형을 쓰고, 거기 없는 면적은 1㎡ 안에서 묶어 더함. {면적: 평형}"""
    base, to = [t[0] for t in ty if t[0] < 400], {}   # 400㎡ 넘는 값은 대장 입력 실수
    left = []
    for a in sorted(areas):
        near = min(base, key=lambda b: abs(b - a), default=None)
        if near is not None and abs(near - a) <= 1.6:   # 면적을 정수로만 적은 신고가 많음(84.98 → 84)
            to[a] = near
        else:
            left.append(a)
    group = []
    for a in left + [None]:
        if group and (a is None or a - group[-1] > 1):
            for g in group:
                to[g] = group[-1]
            base.append(group[-1])
            group = []
        group.append(a)
    return sorted(base), to


def ago(m):
    """m달 전 같은 날(YYYYMMDD). 31일처럼 그 달에 없는 날이어도 숫자로 견주는 데는 문제없음"""
    y, k = divmod(fee.NOW.year * 12 + fee.NOW.month - 1 - m, 12)
    return int(f'{y}{k + 1:02d}{fee.NOW.day:02d}')


def once(rs):
    """모든 칸이 똑같은 신고는 한 건으로(같은 거래가 두 번 적힌 신고가 있음)"""
    return list({json.dumps(r, sort_keys=True, ensure_ascii=False): r for r in rs}.values())


def ranking(rs, base, to, sup, hide):
    """rows()의 줄들 → rank 한 칸"""
    count = [[sum(r[2] > ago(m) for r in rs if (r[1] > 0) == rent) for m in (1, 3, 12)] for rent in (False, True)]
    top = {}
    for a, kind, d, row in rs:
        if kind == 0 and d > ago(12) and row[0] > top.get(to[a], [0])[0]:
            top[to[a]] = row
    mid = collections.defaultdict(list)
    for a, kind, d, row in rs:
        if kind == 0 and d > ago(12) and not row[3]:
            b = to[a]
            big = sup.get(b, 0)
            mid[round((big if b < big < b * 1.9 else b * 1.31) / 3.3058)].append((b, row[0], row[2]))   # rank/block.html의 py(sup())와 같은 셈
    usual, flat = [], max((r[3][3 if r[1] == 2 else 2] for r in rs), default=0) <= LOWTOP
    for _, v in sorted(mid.items()):
        up = v if flat else [x for x in v if x[2] > LOWF]
        every = len(up) < LEAST or flat
        every, v = every and any(x[2] <= LOWF for x in v), v if every else up
        b = collections.Counter(x[0] for x in v).most_common(1)[0][0]
        usual.append([round(b, 2), sup.get(b, 0), round(statistics.median(x[1] for x in v)), len(v), *([1] if every else [])])
    return [[None if hide else count[0], count[1]], [[round(b, 2), sup.get(b, 0), *top[b]] for b in base if b in top], usual, *([1] if flat else [])]


def yearly(T):
    """한 단지의 모든 거래(names와 같은 모양, 자르기 전) → yr 한 칸"""
    G, mid = collections.defaultdict(list), lambda v: statistics.median(v)
    for x in T:
        b, big = x[0], x[1]
        G[round((big if b < big < b * 1.9 else b * 1.31) / 3.3058)].append(x)   # ranking()·화면의 py(sup())와 같은 셈
    out = []
    for _, L in sorted(G.items()):
        J, W = [r for x in L for r in x[3] if r[1] > ago(12)], [r for x in L for r in x[4] if r[2] > ago(12)]
        if not J and not W:
            continue
        a, w = [r for r in J if not r[3]], [r for r in W if not r[4]]
        up = [(r[0] - r[4], (r[0] - r[4]) / r[4] * 100, r[6]) for r in J if len(r) > 6 and r[4] > 0 and not r[5]]
        most = max(L, key=lambda x: sum(r[1] > ago(12) for r in x[3]) + sum(r[2] > ago(12) for r in x[4]))
        out.append([most[0], most[1], [round(mid([r[0] for r in a or J]) / 100) * 100, len(a or J), len(J), *([] if a else [1])] if J else 0,
                    sorted({(r[0], r[1]) for r in w or W}), [len(up), round(mid([u[0] for u in up])), round(mid([u[1] for u in up]), 1), sum(u[2] for u in up), sum(u[0] <= 0 for u in up)] if len(up) >= LEAST else 0])
    return out


def presale():
    """입주 전 단지: {이름: 땅 번호들}. 이름은 plan_map.json(지도 이름표와 같음)"""
    with open(os.path.join(fee.HERE, 'plan_map.json'), encoding='utf-8') as f:
        return {k: v.get('deal') or [] for k, v in json.load(f).items() if k != '_'}


def plan_finder(plan):
    """분양권 신고 한 건 → 입주 전 단지 이름. 땅 번호가 먼저, 다음은 줄인 이름이 같거나 한쪽이 다른 쪽으로 시작할 때('파라곤'과 '파라곤 1단지'), 한 단지만 가리킬 때만"""
    lot = {k: name for name, ks in plan.items() for k in ks}
    names = {name: re.sub('분양예정$', '', short(name)) for name in plan}

    def find(r):
        k, n = keys(r)[0], short(text(r, 'aptNm'))
        same = [name for name, t in names.items() if t == n] or [name for name, t in names.items() if min(len(t), len(n)) >= 4 and (t.startswith(n) or n.startswith(t))]
        return lot.get(k) or (same[0] if len(same) == 1 else None)
    return find


def presales(yms, done, old):
    """deal.json의 pre 한 칸. done = 이미 보통 매매가 있는 단지(뺌), old = 지난 값"""
    plan = {k: v for k, v in presale().items() if k not in done}
    find, by, seen = plan_finder(plan), {k: [] for k in plan}, collections.Counter()
    with cf.ThreadPoolExecutor(3) as ex:
        for ym, got in zip(yms, ex.map(lambda ym: fetch('RTMSDataSvcSilvTrade', ym), yms)):
            print('분양권', ym, len(got), flush=True)
            for r in got:
                name = find(r)
                if name:
                    by[name].append(r)
                else:
                    seen[' | '.join(keys(r))] += 1
    for k, n in sorted(seen.items()):
        print('안 이은 분양권', k, n)
    out = {}
    for name, got in by.items():
        got = [r for r in once(got) if not text(r, 'cdealType')]   # 'O' = 취소된 거래
        base, to = sizes(name, {fee.num(r.get('excluUseAr')) for r in got}, [])
        t = {b: [] for b in base}
        for r in got:
            t[to[fee.num(r.get('excluUseAr'))]].append([int(fee.num(r.get('dealAmount'))), day(r), int(fee.num(r.get('floor'))), int(text(r, 'dealingGbn') == '직거래'), *([1] if text(r, 'ownershipGbn') == '입' else [])])
        out[name] = [[int(b * 100 + 1e-6) / 100, sorted(v, key=lambda x: (-x[1], x[2], x[0]))] for b, v in t.items()]   # 넓이는 버림(59.998㎡가 60㎡로 보이지 않게)
        print('분양권', name, [[a, len(v)] for a, v in out[name]])
    count = lambda d: sum(len(v) for k, T in d.items() if k in plan for _, v in T)
    if count(out) < count(old) * 0.5:
        raise fee.ApiError(f'분양권이 {count(old)}건에서 {count(out)}건으로 갑자기 줄어 저장하지 않음')   # 정부 서버가 일부만 준 때일 수 있음
    return out


def day(r):
    return int(f"{int(fee.num(r.get('dealYear')))}{int(fee.num(r.get('dealMonth'))):02d}{int(fee.num(r.get('dealDay'))):02d}")


def rows(sale, rent, dongs=()):
    """(전용면적, 매매 0·전세 1·월세 2, 계약일, 저장할 줄)"""
    for r in sale:
        if not text(r, 'cdealType'):   # 'O' = 취소된 거래
            yield fee.num(r.get('excluUseAr')), 0, day(r), [int(fee.num(r.get('dealAmount'))), day(r), int(fee.num(r.get('floor'))), int(text(r, 'dealingGbn') == '직거래'), *([g] if (g := dong.label(r.get('aptDong'))) in dongs else [])]
    for r in rent:
        dep, mon, tail = int(fee.num(r.get('deposit'))), int(fee.num(r.get('monthlyRent'))), [day(r), int(fee.num(r.get('floor'))), int(text(r, 'contractType') == '갱신')]
        if tail[2] and int(fee.num(r.get('preDeposit'))) + int(fee.num(r.get('preMonthlyRent'))) > 0:   # 앞 계약 값
            tail += [int(fee.num(r.get('preDeposit'))), int(fee.num(r.get('preMonthlyRent'))), int(text(r, 'useRRRight') == '사용')]
        yield fee.num(r.get('excluUseAr')), 2 if mon else 1, day(r), [dep, mon, *tail] if mon else [dep, *tail]


def sid():
    s = open('okjeong/index.html', encoding='utf-8').read()
    m = re.search(r'\[\["[^"\]]+","[a-z0-9-]+",-?\d+,-?\d+,\d+', s)
    return {a[0]: a[1] for a in json.JSONDecoder().raw_decode(s, m.start())[0]}


def tops(full):
    """{(단지, 전용, 매매 줄의 글): [그전 최고가, 그 계약일]}(그 거래가 나왔을 때 신고가였던 것), hi"""
    S, was, hi = sid(), {}, {}
    for n, T in full.items():
        past = {a[0]: a[4] for a in read(f'okjeong/old/{S.get(n)}.json').get('a', []) if a[4]}
        for t in T:
            old = past.get(t[0]) or [0, 0, 0, 0]
            best, seen = old[:2], old[3]
            last = None
            for r in sorted((r for r in t[1] if not r[3]), key=lambda r: (r[1], r[0])):
                if r[1] // 100 <= old[1] // 100 and r[0] <= best[0]:   # 옛 파일에 이미 든 달
                    continue
                if seen >= LEAST and r[0] > best[0]:
                    was[n, t[0], json.dumps(r[:4])] = best
                    last = [t[0], *r[:3], *best]
                if r[0] > best[0]:
                    best = r[:2]
                seen += 1
            if last and last[2] > ago(12):
                hi.setdefault(n, []).append(last)
    return was, hi


def fresh(full, pre, cur_all, cur_pre, sup, today):
    """새로 신고된 거래: 지난번 파일에 없던 줄. 처음 본 날은 new.json이 기억함"""
    if not os.path.isdir('okjeong/old'):
        return None
    old = read(NEW)
    key = lambda n, k, r: json.dumps([n, k, r[:4 + (k == 2)]], ensure_ascii=False)   # 등기가 끝나 동이 붙어도 같은 거래
    day_no = lambda d: __import__('datetime').date(d // 10000, d // 100 % 100, d % 100).toordinal()
    seen, now = collections.defaultdict(list), day_no(int(today))
    for x in old.get('d', []):
        seen[key(x[0], x[3], x[4])].append(x[5])
    was, hi = tops(full)
    out = []
    for A, B, kinds in ((full, cur_all, (0, 1, 2)), (pre, cur_pre, (3,))):
        for n, T in A.items():
            if n not in B:
                continue
            had = collections.Counter(key(n, k, r) for t in B[n] for k in kinds for r in (t[1] if k == 3 else t[k + 1]))
            for t in T:
                for k in kinds:
                    for r in (t[1] if k == 3 else t[k + 1]):
                        q = key(n, k, r)
                        when = r[2] if k == 2 else r[1]
                        if seen[q]:
                            s = seen[q].pop()
                            had[q] -= 1
                        elif had[q] > 0:
                            had[q] -= 1
                            continue
                        else:
                            s = int(today)
                        if now - day_no(s) > SHOW or now - day_no(when) > LATE:
                            continue
                        w = was.get((n, t[0], json.dumps(r[:4]))) if k == 0 else None
                        out.append([n, t[0], sup.get((n, t[0]), 0), k, r, s, *([w] if w else [])])
    out.sort(key=lambda x: (-x[5], len(x) < 7, -(x[4][2] if x[3] == 2 else x[4][1]), x[0], x[1]))
    for n, L in hi.items():
        for x in L:
            x.append(sup.get((n, x[0]), 0))
    return {'d': out, 'hi': hi}


def save_new(q, today):
    old = read(NEW)
    if q is None or q == {k: old.get(k) for k in q}:
        return
    with open(NEW, 'w', encoding='utf-8') as f:
        f.write(f'{{"at": "{today}", "d": [\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in q['d']) + f'\n], "hi": {lines(q["hi"])}}}\n')
    print('새 거래', len(q['d']), '신고가', sum(len(x) > 6 for x in q['d']), '/ 1년 신고가', sum(map(len, q['hi'].values())))


def read(f):
    try:
        return json.load(open(f, encoding='utf-8'))
    except Exception:
        return {}


def lines(d):
    """단지마다 한 줄(바뀐 단지만 저장소에 새로 쌓이게)"""
    return '{\n' + ',\n'.join(f' {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False, separators=(",", ":"))}' for k, v in d.items()) + '\n}'


RENT, SAME = 15, 5


def newly(full, yms, wage=False, kind=1):
    """달마다 새 전세 계약 수(머리말의 jn). yms = months()의 차례(새 달부터). wage면 새 월세의 (jw, wr), kind 0이면 매매(직거래 뺌)"""
    if wage:
        cnt, amt, at = {}, {}, {ym: i for i, ym in enumerate(reversed(yms))}
        for name, T in full.items():
            L = [(t[0], r[0], r[1], at[str(r[2])[:6]]) for t in T for r in t[3] if not r[4] and str(r[2])[:6] in at]
            same = collections.Counter(q[:3] for q in L)
            L = [q for q in L if q[1] % 500 == 0 or same[q[:3]] < SAME]
            c = collections.Counter(q[3] for q in L)
            if L:
                cnt[name] = [c[i] for i in range(len(yms))]
            if L := [q for q in L if q[3] >= len(yms) - RENT]:
                amt[name] = [v for q in L for v in q]
        return cnt, amt
    out = {}
    for name, T in full.items():
        c = collections.Counter(str(r[1])[:6] for t in T for r in t[2 if kind else 1] if not r[3])
        row = [c[ym] for ym in reversed(yms)]
        if any(row):
            out[name] = row
    return out


def again(full, yms):
    """달마다 재계약(갱신) 수 → (전세 jr, 월세 wa). 회사가 똑같은 값으로 빌려준 계약은 새 월세처럼 뺌(2027-01-02 사용자: 새 계약만으로는 2년차 아파트가 인기 없어 보임)"""
    out, at = ({}, {}), {ym: i for i, ym in enumerate(reversed(yms))}
    for name, T in full.items():
        L = [[(t[0], r[0], 0, at[str(r[1])[:6]]) for t in T for r in t[2] if r[3] and str(r[1])[:6] in at],
             [(t[0], r[0], r[1], at[str(r[2])[:6]]) for t in T for r in t[3] if r[4] and str(r[2])[:6] in at]]
        same = collections.Counter(q[:3] for q in L[1])
        L[1] = [q for q in L[1] if q[1] % 500 == 0 or same[q[:3]] < SAME]
        for o, q in zip(out, L):
            c = collections.Counter(r[3] for r in q)
            if q:
                o[name] = [c[i] for i in range(len(yms))]
    return out


def main():
    cur, cur_all = read(OUT), read(ALL)
    today = fee.NOW.strftime('%Y%m%d')
    if not fee.reachable():
        print('정부 서버에 연결 안 됨 → 이번에는 건너뜀')
        return MISS
    (want, ok), yms = lots(), list(months())
    jobs = [(s, ym) for s in ('RTMSDataSvcAptTradeDev', 'RTMSDataSvcAptRent') for ym in yms]
    for s in ('RTMSDataSvcRHTrade2', 'RTMSDataSvcRHRent'):
        try:
            fetch(s, yms[0])
            jobs += [(s, ym) for ym in yms]
        except fee.ApiError as e:
            if '오류 코드 30' not in str(e) and '오류 코드 20' not in str(e):
                raise
            print('연립·다세대 자료는 활용신청 전이라 건너뜀', s)
    for s in ('RTMSDataSvcOffiTrade', 'RTMSDataSvcOffiRent'):   # 오피스텔: 지도에 단지로 있는 곳만 이어짐
        jobs += [(s, ym) for ym in yms]
    blind = 'RTMSDataSvcRHTrade2' not in {s for s, _ in jobs}   # 연립·다세대 매매를 못 읽는 동안에는 '매매 없음'이라고 하면 안 됨
    low = set()
    by, seen = {'sale': collections.defaultdict(list), 'rent': collections.defaultdict(list)}, collections.Counter()
    find = finder(want)
    with cf.ThreadPoolExecutor(3) as ex:
        for (s, ym), got in zip(jobs, ex.map(lambda j: fetch(*j), jobs)):
            print(s, ym, len(got), flush=True)
            for r in got:
                lot, nm = keys(r)
                name = find(r)
                if name:
                    if 'RH' in s:
                        low.add(name)
                    by['rent' if s.endswith('Rent') else 'sale'][name].append(r)
                elif text(r, 'umdNm') in AREA and 'Offi' not in s:
                    seen[lot + ' | ' + nm] += 1
    for k, n in sorted(seen.items()):
        print('안 이은 거래', k, n)
    try:
        ty = {k: v.get('ty') or [] for k, v in json.load(open(fee.OUT, encoding='utf-8')).items()}
    except Exception:
        ty = {}
    names, rank, full, year, deals, flat = {}, {}, {}, {}, [], set()
    near = {k: {str(d[0]) for d in v} for k, v in read('okjeong/near.json').items()}   # 지도에 있는 동
    for name in want:
        both = [once(by['sale'][name]), by['rent'][name]]
        if both[0]:   # 사고판 적이 없는 임대 단지는 같은 날 같은 층 여러 집이 같은 값에 계약하므로 전월세를 줄이지 않음
            both[1] = once(both[1])
        rs = sorted(rows(*both, near.get(name, ())), key=lambda x: -x[2])
        if not rs:
            print('거래 없음', name)
            continue
        base, to = sizes(name, {r[0] for r in rs}, ty.get(name, []))
        sup = {x[0]: x[1] for x in ty.get(name, [])}
        t = {b: [round(b, 2), sup.get(b, 0), [], [], []] for b in base}
        for a, kind, _, row in rs:
            box = t[to[a]][kind + 2]
            if both[0] or row[:4 + (kind == 2)] not in [q[:4 + (kind == 2)] for q in box]:   # 두 번 적힌 똑같은 신고는 위의 once()가 이미 뺌. 같은 날 같은 층의 다른 집이 같은 값에 거래된 것은 따로 셈(순위의 건수와 같게, 2026-12-29 점검). 임대 단지는 그런 계약이 많아 화면에 적은 대로 한 줄로
                box.append(row)
        hide = blind and name in low and not by['sale'][name]
        if hide:
            for x in t.values():
                x[2] = None
        full[name] = [[x[0], *(y or [] for y in x[2:])] for x in t.values()]
        year[name] = yearly([[*x[:2], *(y or [] for y in x[2:5])] for x in t.values()])
        names[name] = [[*x[:2], *(y and y[:KEEP] for y in x[2:]), [len(y or []) for y in x[2:]]] for x in t.values()]
        rank[name] = ranking(rs, base, to, sup, hide)
        if len(rank[name]) > 3:
            flat.add(name)
        umd = next((text(r, 'umdNm') for r in by['sale'][name]), '')
        deals += [{'n': name, 's': to[a], 'p': row[0], 'd': d, 'f': row[2], 'g': (row[4:] or [''])[0], 'a': dong.AREA.get(umd, 'g')} for a, kind, d, row in rs if kind == 0 and not row[3] and row[0] > 0]
        print(name, len(by['sale'][name]), len(by['rent'][name]), [[x[0], *x[5]] for x in names[name]], '똑같은 신고', [len(by[k][name]) - len(b) for k, b in zip(('sale', 'rent'), both)])
        print('순위', json.dumps({name: rank[name]}, ensure_ascii=False))
    if len(names) < len(cur.get('names', {})) * 0.8:
        print('이어진 단지가 갑자기 줄어 저장하지 않음')   # 정부 서버가 일부만 준 때일 수 있어 고장으로 안 침
        return MISS
    pre, done = cur.get('pre', {}), {n for n in names if by['sale'][n]}
    try:
        pre = presales(yms, done, pre)
    except fee.ApiError as e:   # 분양권만 못 받으면 지난 값을 두고 나머지는 저장. 새 컴퓨터에서 다시 받고, 3일 내내 못 받으면 메일(steady.py)
        print('분양권은 지난 값 유지', e)
        pre, ok = {k: v for k, v in pre.items() if k not in done}, False
    high, step = dong.make(deals, flat)   # 빈 dong·floor = 12/29 낮에 열어 둔 옛 화면이 멈추지 않게. 2027년에는 빼도 됨
    print('비싸게 거래된 동', len(high), '단지', json.dumps(high, ensure_ascii=False))
    print('한 층의 값', len(step), '단지')
    sale, lease, (wage, rents) = newly(full, yms, kind=0), newly(full, yms), newly(full, yms, True)
    jr, wa = again(full, yms)
    save_new(fresh(full, pre, cur_all, cur.get('pre', {}), {(n, t[0]): t[1] for n, T in names.items() for t in T}, today), today)
    if [cur, cur_all] == json.loads(json.dumps([{'at': today, 'from': yms[-1], 'names': names, 'rank': rank, 'yr': year, 'pre': pre, 'dong': {}, 'floor': {}, 'dg': high, 'fl': step, 'sn': sale, 'jn': lease, 'jw': wage, 'wr': rents, 'jr': jr, 'wa': wa}, full])):
        print('그대로')
        return 0 if ok else MISS
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(f'{{"at": "{today}", "from": "{yms[-1]}", "names": {lines(names)}, "rank": {lines(rank)}, "yr": {lines(year)}, "pre": {lines(pre)}, "dong": {{}}, "floor": {{}}, "dg": {lines(high)}, "fl": {lines(step)}, "sn": {lines(sale)}, "jn": {lines(lease)}, "jw": {lines(wage)}, "wr": {lines(rents)}, "jr": {lines(jr)}, "wa": {lines(wa)}}}\n')
    with open(ALL, 'w', encoding='utf-8') as f:
        f.write(lines(full) + '\n')
    print('저장', len(names), '단지')
    return 0 if ok else MISS


if __name__ == '__main__':
    try:
        sys.exit(main())
    except fee.ApiError as e:   # 정부 서버 오류는 자주 있음: 지난 값을 두고 새 컴퓨터에서 다시
        print('받다가 멈춤(지난 값 유지)', e)
        sys.exit(MISS)
