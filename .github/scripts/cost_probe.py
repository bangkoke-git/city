"""시험용(나중에 지움): 모든 단지의 계약. 대표자 이름·전화·주소는 찍지 않음"""
import json, sys, concurrent.futures as cf, time
import fee
from fee import call, items, num, ApiError
P, B = 'ApHusPrvCntrNoticeInfoOfferServiceV3', 'ApHusBidResultNoticeInfoOfferServiceV3'
want = json.load(open('.github/scripts/fee_map.json', encoding='utf-8'))
codes = sorted({w[0] for w in want.values()})
if not fee.reachable(): sys.exit(75)
END = time.time() + 20 * 60
def pages(svc, op='getHsmpCdSearchV3', **q):
    out, n = [], 1
    while True:
        b = call(svc, op, tries=5, numOfRows=100, pageNo=n, **q)
        r = items(b); out += r
        if not r or len(out) >= num(b.get('totalCount')): return out
        n += 1
def one(c):
    if time.time() > END: return c, None, None
    try:
        p = [[x.get(k) for k in ('pcTitle', 'companyName', 'pcDate', 'pcStDate', 'pcEdDate', 'pcAmount', 'codeClassifyType1', 'codeClassifyType2', 'codeClassifyType3', 'regDate', 'pcNum')] for x in pages(P, kaptCode=c) if (x.get('pcEdDate') or '') >= '2026-07' or (x.get('pcDate') or '') >= '2026']
    except ApiError as e: p = str(e)
    b = []
    try:
        for y in range(2022, 2027):
            for x in pages(B, kaptCode=c, regDate=str(y)):
                b.append([x.get(k) for k in ('bidTitle', 'bidNum', 'bidRegdate', 'contractPeriodSdate', 'contractPeriodEdate', 'amount', 'codeClassifyType1', 'codeClassifyType2', 'codeClassifyType3', 'bidState', 'bidReason', 'codeKind')])
    except ApiError as e: b = str(e)
    return c, p, b
me = codes[int(sys.argv[1])::2]
first = 1
with cf.ThreadPoolExecutor(1) as ex:
    for c, p, b in ex.map(one, me):
        print('CONT', json.dumps([c, p, b], ensure_ascii=False), flush=True)
        if first and isinstance(b, list) and b:
            first = 0
            for q in ({'bidNum': b[-1][1]}, {'bidNum': b[-1][1], 'kaptCode': c}):
                try: r = call(B, 'getBidEntrpsInfoSearchV3', tries=2, numOfRows=20, pageNo=1, **q); print('ENT', list(q), [{k: v for k, v in x.items() if k not in ('companyTel', 'competentName')} for x in items(r)])
                except ApiError as e: print('ENT', list(q), e)
