#!/usr/bin/env python3
"""아파트 관리비 받아 오기 (하루 네 번 확인, GitHub Actions) → okjeong/fee.json
자료: 국토교통부 공동주택관리정보시스템(K-apt) 공개 자료, 공공데이터포털 API. 인증키는 GitHub Secrets의 DATA_GO_KR_KEY 에만 있음.
- 단지 더하기: fee_map.json 에 "지도 이름표 글자": ["K-apt 단지코드", "덧붙일 말(없어도 됨)"] 한 줄. 코드 찾기: Actions '관리비 받아 오기' 실행 기록의 '안 이은 단지' 줄
  관리비와 평형 목록은 다음 차례에 저절로 채워짐
- 공개된 가장 최근 달을 찾아 새 달이면 받음(1·11·21일에는 고친 숫자가 있을 수 있어 모두 다시 받음).
- pre = [바로 앞 달, 그 달 전체 금액(원, 공개 안 됐으면 0)]: 단지마다 공개되는 때가 달라서, 순위 메뉴가 모두 같은 달로 견주려고 둠. 달이 바뀌면 지난 값이 옮겨 오고, 없으면 한 번 받음
- mon = {달: 그 달 단지 전체 금액(원, 공개 안 됐으면 0)}: 가장 최근 달부터 13달. 관리비 칸의 '1년 전 같은 달'과 '1년 평균'에 씀(2026-12-25). 새 단지는 past()가 지난 달을 저절로 채움
- cms = {달: 그 달 공용관리비(원)}: 최근 세 달. 거주 점수가 모든 단지의 공용관리비를 같은 달로 견주는 데 씀(2026-12-26). 앞 달이 비어 있으면 한 번 받음
- no = 공개 기한이 지났는데 K-apt에 아직 없는 달(확인한 것만). 새 달이 올라오면 저절로 사라짐
- 항목마다의 금액(경비비, 청소비 …)은 okjeong/cost.json(2026-12-31, 관리비 칸의 '항목별 관리비'): names {이름: {ym, i: [KEYS 차례의 금액(원)]}}. ym과 합(공용·개별·장기수선)이 fee.json과 꼭 같을 때만 화면에 나옴. 비었거나 달이 다르면 다시 받음
- 한 단지라도 받다가 실패하면 그 단지는 지난 값을 그대로 둠.
기록(로그)은 누구나 볼 수 있으니 주소·인증키를 절대 찍지 말 것.
"""
import concurrent.futures as cf, datetime, http.client, json, os, re, sys, threading, time, urllib.parse

from steady import MISS, report

HERE = os.path.dirname(os.path.abspath(__file__))
OUT, COST = 'okjeong/fee.json', 'okjeong/cost.json'
KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)
SIGUNGU = '41630'   # 양주시
COMMON = ('AptCmnuseManageCostServiceV3', [f'getHsmp{n}V3' for n in (
    'LaborCostInfo OfcrkCostInfo TaxdueInfo ClothingCostInfo EduTraingCostInfo VhcleMntncCostInfo EtcCostInfo CleaningCostInfo GuardCostInfo '
    'DisinfectionCostInfo ElevatorMntncCostInfo HomeNetworkMntncCostInfo RepairsCostInfo FacilityMntncCostInfo SafetyCheckUpCostInfo '
    'DisasterPreventionCostInfo ConsignManageFeeInfo').split()])
INDIV = ('AptIndvdlzManageCostServiceV3', [f'getHsmp{n}V3' for n in (
    'HeatCostInfo HotWaterCostInfo GasRentalFeeInfo ElectricityCostInfo WaterCostInfo WaterPurifierTankFeeInfo DomesticWasteFeeInfo '
    'MovingInRepresentationMtgInfo BuildingInsuranceFeeInfo ElectionOrpnsInfo').split()])
RESERVE = ('AptRepairsCostServiceV3', ['getHsmpMonthFeeInfoV3'])   # 장기수선충당금 그 달 부과액(sLevy). MonthRetalFee는 이름과 달리 쓴 돈(sUse)이라 안 씀

GROUPS = (('cm', COMMON), ('iv', INDIV), ('rs', RESERVE))
KEYS = [re.sub(r'^getHsmp|(Cost|Fee)?InfoV3$', '', op) for _, g in GROUPS for op in g[1]]   # cost.json의 금액 차례
PART = {}   # {단지 코드: (달, [항목마다의 금액])} 이번에 받은 것


class ApiError(Exception):
    pass


HOST, ROOT = 'apis.data.go.kr', '/1613000/'
LOC = threading.local()


def get(path):
    """같은 연결을 계속 씀(부를 때마다 새로 연결하면 정부 서버가 자주 끊음)"""
    c = getattr(LOC, 'c', None) or http.client.HTTPSConnection(HOST, timeout=25)
    LOC.c = c
    try:
        c.request('GET', path, headers={'Accept': 'application/json'})
        r = c.getresponse()
        return r.status, r.read().decode('utf-8', 'replace')
    except Exception:
        LOC.c = None
        c.close()
        raise


def call(svc, op, tries=6, **q):
    key = os.environ.get('DATA_GO_KR_KEY', '').strip()
    if not key:
        raise SystemExit('인증키(DATA_GO_KR_KEY)가 없음')
    key = key if '%' in key else urllib.parse.quote(key, safe='')
    path = f'{ROOT}{svc}/{op}?serviceKey={key}&' + urllib.parse.urlencode({**q, '_type': 'json'})
    why = ''
    for n in range(tries):
        if n:
            time.sleep(min(20, 3 * n))
        try:
            st, raw = get(path)
        except Exception as e:
            why = type(e).__name__; continue
        m = re.search(r'returnReasonCode"?\s*[:>]\s*"?(\d+)', raw)
        if m:
            why = '오류 코드 ' + m.group(1)
            if m.group(1) in ('12', '20', '22', '30', '31'):   # 다시 해도 같은 오류(없는 주소·권한·하루 횟수·키)
                break
            continue
        try:
            res = json.loads(raw)['response']
        except Exception:
            why = f'알 수 없는 답(HTTP {st})'; continue
        if str(res['header'].get('resultCode')) not in ('00', '0', '000'):
            why = '결과 코드 ' + str(res['header'].get('resultCode')); continue
        return res.get('body') or {}
    raise ApiError(f'{op}: {why}')


def reachable():
    """GitHub 서버는 돌 때마다 주소가 달라 정부 서버에 연결이 안 되는 날이 있음 → 먼저 두드려 보고, 안 되면 바로 끝냄(steady.py가 새 컴퓨터에서 다시 받음)"""
    for rest in (0, 5, 15, 30):   # 끊기면 점점 길게 쉬었다가 다시
        time.sleep(rest)
        try:
            get(ROOT + 'AptListService4/getSigunguAptList4')
            return True
        except Exception:
            pass
    return False


def item(body):
    it = body.get('item') or (body.get('items') or {})
    it = it.get('item', it) if isinstance(it, dict) else it
    return (it[0] if it else {}) if isinstance(it, list) else (it or {})


def items(body):
    it = body.get('items') or []
    it = it.get('item', []) if isinstance(it, dict) else it
    return it if isinstance(it, list) else [it]


def num(v):
    try:
        return float(str(v).replace(',', ''))
    except (TypeError, ValueError):
        return 0.0


def won(svc, op, code, ym, sure=False):
    """한 항목의 금액 = 답에 든 금액 칸을 모두 더한 값(인건비처럼 여러 칸인 항목이 있음)"""
    for n in range(3 if sure else 1):   # sure: 공개된 달인데 빈 답이면(가끔 있음) 두 번 더 물어봄
        it = item(call(svc, op, kaptCode=code, searchDate=ym))
        if it.get('kaptCode'):
            break
        if n < 2 and sure:
            time.sleep(1)
    return sum(num(v) for k, v in it.items() if k not in ('kaptCode', 'kaptName', 'searchDate'))


def group(g, code, ym):
    return round(sum(won(g[0], op, code, ym, True) for op in g[1]))


def parts(code, ym):
    """그 달의 {cm, iv, rs}. 항목마다의 금액은 PART에 남김(합 = 항목들의 합)"""
    L = [[round(won(g[0], op, code, ym, True)) for op in g[1]] for _, g in GROUPS]
    PART[code] = (ym, sum(L, []))
    return {k: sum(v) for (k, _), v in zip(GROUPS, L)}


def months():
    y, m = NOW.year, NOW.month
    for _ in range(6):
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
        yield f'{y}{m:02d}'


def before(ym):
    y, m = int(ym[:4]), int(ym[4:])
    return f'{y - 1}12' if m == 1 else f'{y}{m - 1:02d}'


def total(code, ym):
    """그 달 단지 전체 금액. 공개 안 됐거나 덜 올라온 달은 0"""
    if empty(code, ym, True):
        return 0
    return sum(group(g, code, ym) for g in (COMMON, INDIV, RESERVE))


def empty(code, ym, sure=False, seen=None):
    """아직 덜 올라온 달(인건비나 전기료가 0). seen에 본 금액을 적어 둠(실행 기록용)"""
    a = won(COMMON[0], COMMON[1][0], code, ym, sure)
    b = won(INDIV[0], 'getHsmpElectricityCostInfoV3', code, ym, sure) if a > 0 or seen is not None else 0
    if seen is not None:
        seen.append(f'{ym} 인건비 {a:.0f}원 전기료 {b:.0f}원')
    return a <= 0 or b <= 0


def due():
    """공개 기한이 지난 가장 새 달. 관리비는 다음 달 말일까지 공개하므로 두 달 앞(12월이면 10월분)"""
    return before(before(f'{NOW:%Y%m}'))


def fetch(code, old, full):
    """(값, 까닭). 새 달이 없으면 지난 값. 아직 덜 올라온 달(인건비나 전기료가 0)은 건너뜀.
    기한이 지난 달이 비어 있으면 세 번까지 다시 묻고, 그래도 비면 no = 그 달(창에 '○월분은 아직 공개되지 않았어요'). 물어보다 실패한 달은 no로 적지 않음(2026-12-25)"""
    err, seen, no = None, [], ''
    for ym in months():
        if old and old['ym'] >= ym and not full:
            break
        try:
            if empty(code, ym, ym <= due(), seen if ym <= due() else None):
                no = max(no, ym) if ym <= due() else no
                continue
        except ApiError as e:   # 새 달을 못 물어봤어도 그 앞 달은 이어서 물어봄(전에는 여기서 멈춰 10월분까지 놓칠 수 있었음)
            err = err or e
            continue
        old = {k: v for k, v in (old or {}).items() if k != 'no'}
        pre = {'pre': [old['ym'], old['cm'] + old['iv'] + old['rs']]} if old and old['ym'] == before(ym) else {}
        return {**old, **pre, **({'no': no} if no else {}), 'ym': ym, **parts(code, ym)}, '새로 받음'
    if err:
        raise err
    if old and no:
        old = {**old, 'no': no}
    return old, ' '.join(['그대로' if old else '공개된 달 없음', *seen])


def size(code, v):
    """세대수(hoCnt, kaptdaCnt는 두 배로 적힌 단지가 많아 안 씀)·전용면적 합: 단지마다 한 번만 받으면 됨"""
    i = item(call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=code))
    v['hh'], v['area'] = int(num(i.get('hoCnt'))), round(num(i.get('privArea')), 2)


KEEP = 13   # 이번 달 + 지난 열두 달


def back(ym, k):
    for _ in range(k):
        ym = before(ym)
    return ym


def tidy(v):
    """이미 받은 두 달을 mon에 옮기고, 13달보다 오래된 달은 뺌"""
    m = v.setdefault('mon', {})
    m[v['ym']] = v['cm'] + v['iv'] + v['rs']
    p = v.get('pre')
    if p and p[1]:
        m[p[0]] = p[1]
    v['mon'] = {k: m[k] for k in sorted(m) if k >= back(v['ym'], KEEP - 1)}


def common(v):
    """공용관리비를 달마다 적어 둠(최근 세 달). 새 달이 올라오면 지난 값이 그대로 남음"""
    m = {**v.get('cms', {}), v['ym']: v['cm']}
    v['cms'] = {k: m[k] for k in sorted(m) if k >= back(v['ym'], 2)}


def past(got, end):
    """비어 있는 지난 달 채우기. 1년 전 같은 달부터 받고, 시간이 다 되면 나머지는 다음 차례에"""
    todo = [(c, back(v['ym'], k)) for k in (12, *range(1, 12)) for c, v in got.items() if back(v['ym'], k) not in v['mon']]
    bad, new = [], {}

    def one(q):
        if time.time() > end or len(bad) >= 20 and len(bad) > len(new):   # 거의 다 실패하면 그만
            return
        try:
            new[q] = total(*q)
        except ApiError as e:
            bad.append(str(e))
    with cf.ThreadPoolExecutor(2) as ex:   # 셋만 함께 물어도 절반이 오류 코드 04(2026-12-25에 재 봄, 둘은 290개 모두 받음)
        list(ex.map(one, todo))
    for (c, ym), t in new.items():
        got[c]['mon'][ym] = t
    for v in got.values():
        v['mon'] = {k: v['mon'][k] for k in sorted(v['mon'])}
    if todo:
        print('지난 달 채움', len(new), '/', len(todo), '실패', len(bad), sorted(set(bad))[:3])


FILL = 3   # 사용승인(입주 시작) 달부터 이만큼은 빈집이 많아 관리비가 적게 나옴


def young(F):
    """새 단지의 입주 초기 달을 0(자료 없음)으로: 반만 찬 달과 견주면 '1년 새 크게 올랐다'처럼 틀리게 보임. 가장 최근 달은 그대로"""
    key = lambda t: re.sub(r'\s', '', t)
    try:
        use = {key(k): str(v.get('use') or '')[:6] for k, v in json.load(open('okjeong/info.json', encoding='utf-8'))['names'].items()}
    except Exception:
        return
    for k, v in F.items():
        u = use.get(key(k)) or '0'
        for ym in v.get('mon', {}):
            if ym != v['ym'] and u != '0' and (int(ym[:4]) - int(u[:4])) * 12 + int(ym[4:]) - int(u[4:]) < FILL:
                v['mon'][ym] = 0


# 땅 번호가 여럿이거나(파티오포레 1·4·6단지) K-apt 주소에 땅 번호가 빠진 단지만. 나머지는 K-apt 주소에서 읽음
LOTS = {
    'A10020228': ['904-1', '909-1', '911-1'],   # 파티오포레 1·4·6단지
    'A10023328': ['1032'],   # 양주회천 14단지
    'A10022729': ['1036'],   # 양주회천 15단지
    'A10022665': ['939'],    # 양주회천 10단지
    'A10022547': ['1049'],   # 회천 트루엘 시그니처
    'A48273713': ['853', '854'],   # 범양마더빌 1·2단지(K-apt에는 한 단지)
    'A48271106': ['235', '236'],   # 봉우마을 주공5단지(땅 번호 둘)
    'A10021987': ['286-9', '218-1', '221-1', '221-6', '173-4'],   # 덕정 한국아파트(동마다 땅 번호가 다름)
    'A10020747': ['1022'],   # 엘리프옥정시그니처(K-apt 주소에 땅 번호가 없음)
    'A10026014': ['943'],    # 양주옥정LH3단지(K-apt에는 옛 땅 번호)
    'A10022544': ['906-1'],  # 파티오포레 3단지(K-apt에는 906-2)
    'A10020564': ['543'],    # 덕정역 서희스타힐스 에듀포레뷰(덕정동 543, 실거래 자료의 땅 번호)
}

# 디에트르 에듀포레는 건축물대장 API가 301·306동 집을 일부만 줌. 받은 집은 301동이 모두 84㎡, 306동이 모두 75㎡라 동 세대수(146·114)로 채움(면적 합 87,312㎡ = K-apt 87,315㎡)
FIXED = {'A10023212': [[75.12, 99.8, 502], [84.93, 113.0, 584]]}


BIG = 400   # 전용면적이 이보다 큰 집은 없음


def homes_area(u):
    """집 하나의 (전용, 공급). 대장에 소수점이 빠진 면적(양주현대 한 채가 84.978을 84978로, 신우아파트는 벽체·계단을 그렇게 적음)은 1000으로 나눔"""
    own = sum(a / 1000 if a > BIG and 10 <= a / 1000 <= BIG else a for a in u['own'].values())
    return own, own + sum(a / 1000 if a > BIG else a for a in u['pub'].values())


def whole(code, v):
    """항목마다의 금액이 그 단지의 달·합계와 꼭 같은지"""
    ym, i = PART.get(code) or ('', [])
    n = [len(g[1]) for _, g in GROUPS]
    return ym == v['ym'] and [sum(i[:n[0]]), sum(i[n[0]:n[0] + n[1]]), sum(i[n[0] + n[1]:])] == [v['cm'], v['iv'], v['rs']]


def odd(v):
    """평형 목록이 아직 없거나 말이 안 되는 면적이 든 단지 → 다시 받음"""
    return not v.get('ty') or any(t[0] > BIG or t[1] > t[0] * 2 for t in v['ty'])


def types(code, v):
    """평형 목록 v['ty'] = [[전용면적㎡, 공급면적㎡, 세대수], …]: 건축물대장의 집마다 적힌 면적을 모음. 단지마다 한 번만 받으면 됨.
    전용이 1㎡ 안으로 비슷한 집(84A·84B 등)은 한 평형으로 묶음. 세대수 합이 K-apt와 1% 넘게 다르면 덜 받은 것이라 안 씀.
    못 채우면 까닭을 돌려줌(실행 기록에 남김)"""
    if code in FIXED:
        v['ty'] = FIXED[code]
        return ''
    i = item(call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=code))
    m, b = re.search(r'[동리]\s+(\d+(?:-\d+)?)(?:\s|$)', i.get('kaptAddr') or ''), str(i.get('bjdCode') or '')
    lots = LOTS.get(code) or ([m.group(1)] if m and m.group(1) != '0' else [])
    if not lots:
        return ' / 평형 못 채움: K-apt 주소에 땅 번호가 없음(LOTS에 넣을 것)'
    for by_pk in (False, True):   # 대장에 동 이름이 없으면(양주윤중) 두 동의 같은 호수가 한 집으로 합쳐짐 → 대장 번호로 다시 나눔
        units = {}
        for lot in lots:
            read_lot(units, lot, b, by_pk)
        homes = sorted(homes_area(u) for u in units.values() if u['home'])
        if abs(len(homes) - v['hh']) <= v['hh'] * 0.01:
            break
    else:
        return f" / 평형 세대수가 안 맞음(대장 {len(homes)}, K-apt {v['hh']})"
    if homes[-1][0] > BIG:
        return f' / 대장에 말이 안 되는 면적이 있음({homes[-1][0]}㎡)'
    groups = []
    for own, sup in homes:
        if not groups or own - groups[-1][-1][0] > 1:
            groups.append([])
        groups[-1].append((own, sup))
    v['ty'] = [[round(sum(x[0] for x in g) / len(g), 2), round(sum(x[1] for x in g) / len(g), 1), len(g)] for g in groups]
    if odd(v):
        return f" / 대장에 말이 안 되는 공급면적이 있음({v.pop('ty')})"
    return ''


def read_lot(units, lot, b, by_pk=False):
    bun, _, ji = lot.partition('-')
    q = dict(sigunguCd=b[:5], bjdongCd=b[5:], platGbCd='0', bun=bun.zfill(4), ji=(ji or '0').zfill(4), numOfRows=100)
    n = pages = 1
    while n <= pages:
        r = call('BldRgstHubService', 'getBrExposPubuseAreaInfo', pageNo=n, **q)
        pages, n = -(-int(num(r.get('totalCount'))) // 100), n + 1
        for x in items(r):
            u = units.setdefault((lot, x.get('dongNm'), x.get('hoNm'), x.get('mgmBldrgstPk') if by_pk else ''), {'home': False, 'own': {}, 'pub': {}})
            what, a = str(x.get('etcPurps') or ''), num(x.get('area'))
            if x.get('exposPubuseGbCdNm') == '전유':
                u['home'] |= bool(re.search('아파트|연립|다세대', str(x.get('mainPurpsCdNm'))))   # 상가는 뺌
                u['own'][x.get('flrNoNm'), a] = a
            elif x.get('mainAtchGbCdNm') == '주건축물' and re.search('벽체|계단|코어|승강기|복도|ELEV', what) and not re.search('주차|기계|전기|펌프|지하(?!계단)', what):
                u['pub'][x.get('flrNoNm'), what, a] = a


def main():
    if not reachable():
        print('정부 서버에 연결 안 됨 → 이번에는 건너뜀')
        return MISS
    want = json.load(open(os.path.join(HERE, 'fee_map.json'), encoding='utf-8'))
    try:   # 새 단지를 만들 때 코드를 찾는 목록(실행 기록에서 '안 이은 단지'를 보면 됨)
        for r in items(call('AptListService4', 'getSigunguAptList4', sigunguCode=SIGUNGU, numOfRows=1000, pageNo=1)):
            if '--list' in sys.argv or r.get('kaptCode') not in {w[0] for w in want.values()}:
                print('안 이은 단지', r.get('kaptCode'), r.get('as3'), r.get('kaptName'))
    except ApiError as e:
        print('단지 목록 못 받음', e)
    if '--list' in sys.argv:
        return
    try:
        cur = json.load(open(OUT, encoding='utf-8'))
    except Exception:
        cur = {}
    try:
        cost = {k: v for k, v in json.load(open(COST, encoding='utf-8'))['names'].items() if k in want}
    except Exception:
        cost = {}
    PART.update({want[k][0]: (v['ym'], v['i']) for k, v in cost.items() if len(v['i']) == len(KEYS)})
    full = '--full' in sys.argv or (NOW.day in (1, 11, 21) and NOW.hour < 6)   # 그날 첫 차례에만
    got = {want[k][0]: {x: y for x, y in v.items() if x != 'note'} for k, v in cur.items() if k in want}
    only = '--past' in sys.argv   # 지난 달만 채우기(처음 한 번에 많이 받을 때)
    end, down = time.time() + (30 if only else 14) * 60, []

    def one(code):
        old = got.get(code)
        if time.time() > end or len(down) >= 6:   # 연결이 계속 끊기면 받은 데까지만 저장하고 다음 차례에
            return code, '다음 차례에'
        why = ''
        try:
            v, why = fetch(code, old, full)
            if v:
                got[code] = v
        except ApiError as e:
            why = '실패(지난 값 유지) ' + str(e); down.append(code)
        v = got.get(code)
        if v and not whole(code, v) and why.startswith('그대로') and time.time() < end and len(down) < 6:   # 항목마다의 금액이 아직 없음(처음 한 번). 고친 숫자가 있으면 합계도 함께 바뀜
            try:
                v.update(parts(code, v['ym']))
            except ApiError as e:
                why += ' / 항목 못 받음 ' + str(e)
        if v and not v.get('area'):
            try:
                size(code, v)
            except ApiError as e:
                why += ' / 면적 못 받음 ' + str(e)
        if v and v.get('hh') and odd(v) and time.time() < end:
            v.pop('ty', None)   # 못 받아도 틀린 목록은 남기지 않음(창은 단지 전체 면적으로 계산)
            try:
                why += types(code, v)
            except ApiError as e:
                why += ' / 평형 못 받음 ' + str(e)
        if v and (v.get('pre') or [''])[0] != before(v['ym']) and time.time() < end and len(down) < 6:
            try:
                v['pre'] = [before(v['ym']), total(code, before(v['ym']))]
            except ApiError as e:
                why += ' / 앞 달 못 받음 ' + str(e)
        if v:
            common(v)
            p = v.get('pre') or ['', 0]
            if p[1] and p[0] not in v['cms'] and time.time() < end and len(down) < 6:
                try:
                    v['cms'][p[0]] = group(COMMON, code, p[0])
                except ApiError as e:
                    why += ' / 앞 달 공용관리비 못 받음 ' + str(e)
                common(v)
        return code, why
    codes = sorted({w[0] for w in want.values()}, key=lambda c: (not odd(got.get(c) or {}), (got.get(c) or {}).get('ym', '')))   # 평형이 빈 단지 먼저, 그다음 오래된 것부터
    skip = set()   # 이번에 못 물어본 단지
    with cf.ThreadPoolExecutor(2) as ex:
        for code, why in ex.map(one, [] if only else codes):
            print(code, why, got.get(code), flush=True)
            skip |= {code} if why == '다음 차례에' else set()
    for v in got.values():
        tidy(v)
    past(got, end)   # 이번 달이 아직 안 나온 단지는 위에서 오류(코드 04)가 나므로 그 수와 상관없이 받음
    if os.environ.get('GITHUB_REF') != 'refs/heads/main':   # 시험은 저장하지 않으니 기록에서 볼 수 있게
        for code, v in got.items():
            print('MON', code, json.dumps(v['mon']))
    new = {k: {**got[w[0]], **({'note': w[1]} if len(w) > 1 else {})} for k, w in want.items() if got.get(w[0])}
    young(new)
    price = {k: {'ym': v['ym'], 'i': PART[want[k][0]][1]} for k, v in new.items() if whole(want[k][0], v)}
    if price and price != cost:
        with open(COST, 'w', encoding='utf-8') as f:
            f.write(f'{{"keys": {json.dumps(KEYS)}, "names": {{\n' + ',\n'.join(f' {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, separators=(",", ":"))}' for k, v in price.items()) + '\n}}\n')
        print('항목별 관리비', len(price), '단지')
    if new and new != cur:
        with open(OUT, 'w', encoding='utf-8') as f:
            f.write('{\n' + ',\n'.join(f' {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}' for k, v in new.items()) + '\n}\n')
        print('바뀜', len(new), '단지')
    else:
        print('그대로')
    if not only:   # 아직 공개 기한 전인 달을 못 물어본 것은 빠진 것으로 안 침
        late = {c for c in down if (got.get(c) or {}).get('ym', '') < due()}
        report(*([n for n, w in want.items() if w[0] in s] for s in (late, skip)))
    return MISS if len(down) >= 6 else 0   # 받다가 멈췄으면 나머지는 새 컴퓨터에서


if __name__ == '__main__':
    sys.exit(main())
