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
    J = []
    for i in range(-1, 13):   # 발주 달 하나 × 등록 기간 한 달
        y, x = divmod(2026 * 12 + i, 12); s = dt.date(y, x + 1, 1); e = (s + dt.timedelta(32)).replace(day=1) - dt.timedelta(1); m = f'{y}{x + 1:02d}'
        for b, e2 in ((s, e), ((s - dt.timedelta(1)).replace(day=1), s - dt.timedelta(1)), (dt.date(2026, 1, 1), dt.date(2026, 1, 31)), (dt.date(2026, 2, 1), dt.date(2026, 2, 28))):
            for q in ({'orderInsttNm': '양주'}, {'bizNm': '양주'}): J.append(dict(type='json', orderBgnYm=m, orderEndYm=m, inqryBgnDt=f(b) + '0000', inqryEndDt=f(min(e2, T)) + '2359', **q))
    r = pages(U, type='json', orderBgnYm='202603', orderEndYm='202603', inqryBgnDt='202601010000', inqryEndDt='202603312359'); print('이름 없이', len(r), str(r[:2])[:900])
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
    FK = os.environ.get('FOODSAFETY_KEY', '').strip(); print('키 길이', len(FK)); YJ = urllib.parse.quote('양주시')
    def fq(s, a, b, more=''):
        r = get(f'http://openapi.foodsafetykorea.go.kr/api/{FK}/{s}/json/{a}/{b}' + more, tries=3).replace(FK or '~', '*')
        try: j = json.loads(r)[s]; return int(j.get('total_count') or 0), j.get('row') or [], j.get('RESULT')
        except Exception: return None, [], r[:300]
    O = {}
    for s, mores in (('I0490', ['']), ('C004', ['/ADDR=' + YJ]), ('I2630', ['/ADDR=' + YJ, '/DSPS_INSTTCD_NM=' + YJ]), ('I0470', ['/ADDR=' + YJ, '/DSPS_INSTTCD_NM=' + YJ])):
        for m in mores:
            n, L, r = fq(s, 1, 1000, m); a = 1001
            while n and len(L) < n and a < 12000:
                _, K2, r2 = fq(s, a, a + 999, m); a += 1000
                if not K2: print('멈춤', s, a, r2); break
                L += K2
            print(s, urllib.parse.unquote(m), n, len(L), r, '양주', sum('경기도 양주시' in x.get('ADDR', '') for x in L)); O[s + m[:6]] = [{k: v for k, v in x.items() if k not in ('TELNO', 'PRSDNT_NM', 'WRKR_REG_NO', 'IMG_FILE_PATH') and v} for x in L if s == 'I0490' or '경기도 양주시' in x.get('ADDR', '')]
    out('fs', O)
