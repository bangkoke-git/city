"""시험용(나중에 지움): 계약 자료 모양과 항목별 관리비 보기. 대표자 이름·전화·주소는 찍지 않음"""
import json, sys, collections, concurrent.futures as cf, time
import fee
from fee import call, items, item, num, ApiError
P, B = 'ApHusPrvCntrNoticeInfoOfferServiceV3', 'ApHusBidResultNoticeInfoOfferServiceV3'
want = json.load(open('.github/scripts/fee_map.json', encoding='utf-8'))
cur = json.load(open('okjeong/fee.json', encoding='utf-8'))
code = {k: w[0] for k, w in want.items()}
HIDE = ('companyOwner', 'companyTel', 'companyAddr', 'bidContent', 'bidReqDocs', 'bidFieldDesLoc', 'bidFieldDesDate')
def show(x): return json.dumps({k: str(v)[:80] for k, v in x.items() if k not in HIDE}, ensure_ascii=False)
def t(svc, **q):
    try:
        b = call(svc, 'getHsmpCdSearchV3', tries=3, numOfRows=q.pop('n', 5), pageNo=1, **q)
        return b
    except ApiError as e:
        return {'err': str(e)}
if not fee.reachable(): sys.exit(75)
if sys.argv[1] == 'a':
    c = code['옥정센트럴파크푸르지오']
    for svc in (P, B):
        for q in ({}, {'regDate': '20260501'}, {'regDate': '202605'}, {'regDate': '2026'}, {'pcDate': '20260501'}, {'pcDate': '202605'}, {'pcDate': '2026-05-01'}, {'startDate': '2026-01-01', 'endDate': '2026-12-31'}, {'searchYear': '2026'}):
            b = t(svc, kaptCode=c, **q)
            r = items(b) if 'err' not in b else []
            print(svc[:14], q, b.get('err') or b.get('totalCount'), len(r))
            if r and not q or r and 'startDate' in q: [print('   ', show(x)) for x in r[:5]]
    for svc in (P, B):
        by = collections.defaultdict(list)
        for k in list(code)[:12]:
            b = t(svc, kaptCode=code[k], n=100)
            r = items(b) if 'err' not in b else []
            print('==', svc[:14], k, b.get('err') or b.get('totalCount'), len(r))
            for x in r[:100]:
                by[x.get('codeClassifyType1'), x.get('codeClassifyType2'), x.get('codeClassifyType3')].append((x.get('pcTitle') or x.get('bidTitle'), x.get('pcAmount') or x.get('amount'), x.get('pcStDate') or x.get('contractPeriodSdate'), x.get('pcEdDate') or x.get('contractPeriodEdate'), x.get('companyName')))
        for g, v in sorted(by.items(), key=str): print(g, len(v), *[str(y)[:170] for y in v[:4]], sep='\n   ')
else:
    G = [(g[0], o) for g in (fee.COMMON, fee.INDIV, fee.RESERVE) for o in g[1]]
    def one(k):
        v = cur.get(k)
        if not v or time.time() > END: return k, None
        out = {}
        for s, o in G:
            for n in range(3):
                try: it = item(call(s, o, kaptCode=code[k], searchDate=v['ym']))
                except ApiError as e: it = {'err': str(e)}
                if it.get('kaptCode'): break
            out[o[7:-2]] = {a: num(b) for a, b in it.items() if a not in ('kaptCode', 'kaptName', 'searchDate') and num(b)} if 'err' not in it else it['err']
        return k, out
    END = time.time() + 25 * 60
    with cf.ThreadPoolExecutor(2) as ex:
        for k, o in ex.map(one, code): print('ITEM', json.dumps([k, (cur.get(k) or {}).get('ym'), o], ensure_ascii=False), flush=True)
