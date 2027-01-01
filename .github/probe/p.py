import base64, concurrent.futures as cf, datetime as dt, gzip, json, os, re, sys, time, urllib.parse, urllib.request
K = os.environ['DATA_GO_KR_KEY']; K = urllib.parse.unquote(K)
NOPE = re.compile(r'(OfclNm|TelNo|FaxNo|ofclNm|telNo)$')
def get(u, tries=4, **q):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), headers={'User-Agent': 'Mozilla/5.0'}), timeout=40) as r: return r.read().decode('utf-8', 'replace')
        except Exception as e: err = type(e).__name__ + ' ' + str(getattr(e, 'code', '')) + ((' ' + e.read().decode('utf-8', 'replace')[:150]) if hasattr(e, 'read') else '')
        time.sleep(2 + 3 * i)
    return 'ERR ' + err
def rows(t):
    try: B = json.loads(t)['response']['body']
    except Exception: return None, t[:300].replace(K, '*')
    I = B.get('items') or []; I = I.get('item', []) if isinstance(I, dict) else I
    return int(B.get('totalCount') or 0), [{k: v for k, v in i.items() if v not in ('', None) and not NOPE.search(k)} for i in ([I] if isinstance(I, dict) else I)]
def pages(u, **q):
    n, R = rows(get(u, serviceKey=K, pageNo=1, numOfRows=100, **q))
    if n is None: return ['!', R]
    p = 2
    while len(R) < n and p < 60:
        m, L = rows(get(u, serviceKey=K, pageNo=p, numOfRows=100, **q)); p += 1
        if not m or not L: break
        R += L
    return R
def out(name, d):
    b = base64.b64encode(gzip.compress(json.dumps(d, ensure_ascii=False).encode(), 9)).decode()
    for i in range(0, len(b), 30000): print(f'@@{name}@{b[i:i+30000]}', flush=True)
W = sys.argv[1]; T = dt.date.today(); f = lambda d: d.strftime('%Y%m%d')
if W == 'cn':
    U = 'https://apis.data.go.kr/1230000/ao/CntrctInfoService/getCntrctInfoListCnstwkPPSSrch'; J = []
    for w in range(53):
        e = T - dt.timedelta(7 * w); b = e - dt.timedelta(6)
        for q in ({'insttDivCd': '1', 'insttNm': '양주'}, {'insttDivCd': '2', 'insttNm': '양주'}, *({'cnstwkNm': n} for n in ('양주', '옥정', '회천', '덕정', '고읍'))): J.append(dict(inqryDiv='1', type='json', inqryBgnDate=f(b), inqryEndDate=f(e), **q))
    with cf.ThreadPoolExecutor(6) as x: R = list(x.map(lambda q: pages(U, **q), J))
    bad = [r for r in R if r and r[0] == '!']; print('물음', len(J), '실패', len(bad), bad[:3])
    D = {}
    for r in R:
        if r and r[0] == '!': continue
        for i in r: D[i.get('untyCntrctNo') or i.get('dcsnCntrctNo')] = i
    print('계약', len(D)); out('cn', list(D.values()))
if W == 'op':
    U = 'https://apis.data.go.kr/1230000/ao/OrderPlanSttusService/getOrderPlanSttusListCnstwkPPSSrch'; D = {}
    for a, b, c, d in (('202601', '202612', '202612010000', '202612312359'), ('202701', '202712', '202612010000', '202701012359'), ('202612', '202612', '202612010000', '202612312359'), ('202612', '202612', '202612010000', '202612072359'), ('202701', '202701', '202612260000', '202701012359')):
        r = rows(get(U, serviceKey=K, type='json', numOfRows=10, pageNo=1, orderBgnYm=a, orderEndYm=b, inqryBgnDt=c, inqryEndDt=d, orderInsttNm='양주')); print(a, b, c, d, r[0], str(r[1])[:200])
    J = []; m = []
    for k in range(13): y, x = divmod(2026 * 12 + k, 12); m.append(dt.date(y, x + 1, 1))
    for s in m:
        e = (s + dt.timedelta(32)).replace(day=1) - dt.timedelta(1)
        for oy in (('202601', '202612'), ('202701', '202712')):
            for q in ({'orderInsttNm': '양주'}, {'bizNm': '양주'}, {'bizNm': '옥정'}, {'bizNm': '회천'}): J.append(dict(type='json', orderBgnYm=oy[0], orderEndYm=oy[1], inqryBgnDt=f(s) + '0000', inqryEndDt=f(min(e, T)) + '2359', **q))
    with cf.ThreadPoolExecutor(3) as x: R = list(x.map(lambda q: pages(U, **q), J))
    bad = [r for r in R if r and r[0] == '!']; print('물음', len(J), '실패', len(bad), bad[:2])
    for r in R:
        if r and r[0] == '!': continue
        for i in r: D[i.get('orderPlanUntyNo') or json.dumps(i, sort_keys=True)] = i
    print('계획', len(D)); out('op', list(D.values()))
if W == 'ap':
    U = 'https://apis.data.go.kr/1613000/ArchPmsHubService/getApBasisOulnInfo'; R = []
    for c in range(101, 125):
        r = pages(U, sigunguCd='41630', bjdongCd=f'{c}00', _type='json', startDate='20240101', endDate=f(T)); print(c, len(r), r if r and r[0] == '!' else ''); R += [] if r and r[0] == '!' else r
        if c == 103 and not R and r and r[0] == '!': break
    for c in ('25021', '25022', '25023', '25024', '25025', '25026', '25027', '25028', '25029', '25030', '31021', '31022', '31023', '31024', '31025', '31026', '31027', '31028', '32021', '32022', '32023', '32024', '33021', '33022', '33023', '33024', '33025', '33026', '33027', '33028'):
        if not R: break
        r = pages(U, sigunguCd='41630', bjdongCd=c, _type='json', startDate='20240101', endDate=f(T)); R += [] if r and r[0] == '!' else r
    out('ap', R)
if W == 'fs':
    for s in ('I0490', 'C004', 'I2630', 'I0470'):
        print(s, get(f'http://openapi.foodsafetykorea.go.kr/api/sample/{s}/json/1/5', tries=2)[:3500])
    print(s, get('http://openapi.foodsafetykorea.go.kr/api/sample/C004/json/1/5/ADDR=' + urllib.parse.quote('양주시'), tries=2)[:2500])
    print('gg', get('https://openapi.gg.go.kr/Resrestrtgradefaclt?Type=json&pIndex=1&pSize=5&SIGUN_NM=' + urllib.parse.quote('양주시'), tries=2)[:2000])
    print('gg2', get('https://data.gg.go.kr/portal/data/service/selectServicePage.do?infId=OH5KE3OU2PUXZS5R7AVY29593228&infSeq=1', tries=2)[:300])
