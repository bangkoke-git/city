"""숫자 점검용(2026-12-29, 끝나면 지움): 정부 자료를 원래 모습 그대로 받아 파일로. 우리 받는 코드(deal.py 등)를 쓰지 않고 따로 받음. 전화번호 칸은 버림. 인증키는 찍지 않음"""
import base64, lzma, concurrent.futures as cf, datetime, json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
OUT = 'raw'; os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0', 'Accept': '*/*', 'Origin': 'https://bangkoke-git.github.io', 'Referer': 'https://bangkoke-git.github.io/'}
def key(env):
    return urllib.parse.quote(urllib.parse.unquote(os.environ[env].strip()), safe='')
def get(u, tries=6, wait=40):
    why = ''
    for n in range(tries):
        time.sleep(min(20, 3 * n))
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=wait) as r:
                b = r.read().decode('utf-8', 'replace')
            m = re.search(r'returnReasonCode"?\s*[:>]\s*"?(\d+)', b)
            if m: why = 'code' + m[1]; continue
            return b
        except Exception as e:
            why = type(e).__name__ + str(getattr(e, 'code', ''))
    raise RuntimeError(why)
def go(path, env='DATA_GO_KR_KEY', nm='serviceKey', **q):
    return get(f'{path}?{nm}={key(env)}&' + urllib.parse.urlencode(q))
def save(n, d):
    b = base64.b64encode(lzma.compress(json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode())).decode()
    print('저장', n, len(d), len(b), flush=True)
    for i in range(0, len(b), 30000): print(f'B64 {n} {i // 30000:05d} {b[i:i + 30000]}', flush=True)
def its(b):
    j = json.loads(b); j = j.get('response') or j.get('Response') or j; b = j.get('body') or j; it = b.get('items') or b.get('item') or []
    if isinstance(it, dict): it = it.get('item', it)
    return ([it] if isinstance(it, dict) else it), int(b.get('totalCount') or 0)
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
def yms(n, back=0):
    y, m = NOW.year, NOW.month
    for i in range(n + back):
        if i >= back: yield f'{y}{m:02d}'
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
def deal():
    B = 'https://apis.data.go.kr/1613000/'; D = {}
    def one(q):
        s, ym = q; L, p = [], 1
        while True:
            it, t = its(go(f'{B}{s}/get{s}', LAWD_CD='41630', DEAL_YMD=ym, numOfRows=1000, pageNo=p, _type='json')); L += it; p += 1
            if len(L) >= t or not it: return q, L, t
    J = [(s, y) for s in ('RTMSDataSvcAptTradeDev', 'RTMSDataSvcAptRent', 'RTMSDataSvcRHTrade2', 'RTMSDataSvcRHRent', 'RTMSDataSvcSilvTrade') for y in yms(24)]; bad = 0
    with cf.ThreadPoolExecutor(3) as ex:
        for f in cf.as_completed([ex.submit(one, q) for q in J]):
            try: (s, y), L, t = f.result(); D[f'{s}|{y}'] = L; assert len(L) == t, (s, y, len(L), t)
            except Exception as e: bad += 1; print('못 받음', type(e).__name__, str(e)[:80])
    K = 'aptNm mhouseNm umdNm jibun excluUseAr dealYear dealMonth dealDay dealAmount floor cdealType cdealDay dealingGbn aptDong deposit monthlyRent contractType buildYear ownershipGbn rgstDate'.split(); print('실패', bad, '/', len(J)); save('deal', {'K': K, 'D': {k: [[str(r.get(q) if r.get(q) is not None else '').strip() for q in K] for r in L] for k, L in D.items()}})
def kapt():
    B = 'https://apis.data.go.kr/1613000/'; D = {'basis': {}, 'dtl': {}, 'fee': {}}
    W = json.load(open('.github/scripts/fee_map.json')); codes = sorted({w[0] for w in W.values()})
    L, _ = its(go(B + 'AptListService4/getSigunguAptList4', sigunguCode='41630', numOfRows=1000, pageNo=1, _type='json')); D['list'] = L
    def one(q):
        k, c, op, ym = q; u = B + {'basis': 'AptBasisInfoServiceV6/getAphusBassInfoV6', 'dtl': 'AptBasisInfoServiceV6/getAphusDtlInfoV6'}.get(k, op)
        a = dict(kaptCode=c, _type='json');  a.update({'searchDate': ym} if ym else {})
        for n in range(3):
            it, _ = its(go(u, **a)); r = it[0] if it else {}
            if r.get('kaptCode'): break
            time.sleep(1)
        for t in list(r):
            if re.search('Tel|Fax|tel|fax', t): r.pop(t)
        return q, r
    J = [(k, c, '', '') for c in codes for k in ('basis', 'dtl')]
    OPS = [f'AptCmnuseManageCostServiceV3/getHsmp{n}V3' for n in 'LaborCostInfo OfcrkCostInfo TaxdueInfo ClothingCostInfo EduTraingCostInfo VhcleMntncCostInfo EtcCostInfo CleaningCostInfo GuardCostInfo DisinfectionCostInfo ElevatorMntncCostInfo HomeNetworkMntncCostInfo RepairsCostInfo FacilityMntncCostInfo SafetyCheckUpCostInfo DisasterPreventionCostInfo ConsignManageFeeInfo'.split()] + [f'AptIndvdlzManageCostServiceV3/getHsmp{n}V3' for n in 'HeatCostInfo HotWaterCostInfo GasRentalFeeInfo ElectricityCostInfo WaterCostInfo WaterPurifierTankFeeInfo DomesticWasteFeeInfo MovingInRepresentationMtgInfo BuildingInsuranceFeeInfo ElectionOrpnsInfo'.split()] + ['AptRepairsCostServiceV3/getHsmpMonthFeeInfoV3']
    pick = ['옥정센트럴파크푸르지오', 'e편한세상 옥정메트로포레', '옥정린파밀리에', '세영리첼레이크파크', '회천 디에트르 센트럴시티', '덕계역 금강펜테리움 센트럴파크', '양주자이 7단지', '봉우마을 주공5단지', '고읍 우미린', '옥정천년나무16단지', '양주덕계푸르지오', '고읍 휴먼시아 7단지']
    F = json.load(open('okjeong/fee.json'))
    for n in pick:
        if n not in F: print('관리비 없음', n); continue
        y = F[n]['ym']; J += [('fee', W[n][0], op, ym) for ym in (y, f'{int(y[:4]) - 1}{y[4:]}') for op in OPS]
    bad = 0; end = time.time() + 22 * 60
    def safe(q):
        if time.time() > end: return q, None
        try: return one(q)
        except Exception as e: return q, None
    with cf.ThreadPoolExecutor(3) as ex:
        for (k, c, op, ym), r in ex.map(safe, J):
            if r is None: bad += 1; continue
            if k == 'fee': D['fee'][f'{c}|{ym}|{op.split("/")[1]}'] = r
            else: D[k][c] = r
    print('실패', bad, '/', len(J)); save('kapt', D)
def pop():
    B = 'https://apis.data.go.kr/1741000/'; D = {}; DONG = {'옥정동': '4163011400', '덕계동': '4163011600', '회정동': '4163011700', '고암동': '4163011500', '덕정동': '4163011000', '율정동': '4163011300', '회암동': '4163011200', '고읍동': '4163010900', '만송동': '4163010700', '광사동': '4163010600', '삼숭동': '4163010800'}
    end = time.time() + 14 * 60; S = {}
    def one(q):
        op, y, d, p = q
        if time.time() > end: return q, None
        try: return q, its(go(B + op, stdgCd=DONG[d], srchFrYm=y, srchToYm=y, lv=4, regSeCd=1, type='JSON', numOfRows=100, pageNo=p))
        except Exception as e: return q, None
    OP = (('stdgPpltnHhStus/selectStdgPpltnHhStus', '202611'), ('stdgSexdAgePpltn/selectStdgSexdAgePpltn', '202611'), ('stdgPpltnHhStus/selectStdgPpltnHhStus', '202610'))
    with cf.ThreadPoolExecutor(4) as ex:
        for op, y in OP:
            p, left = 1, list(DONG)
            while left and time.time() < end:
                R = list(ex.map(one, [(op, y, d, k) for d in left for k in range(p, p + 3)])); full = {}
                for (o, yy, d, k), r in R:
                    if r is None: S[f'{o}|{yy}|{d}|{k}'] = 1; full.setdefault(d, []).append(0); continue
                    D.setdefault(f'{o.split("/")[0]}|{yy}|{d}', []).extend(r[0]); full.setdefault(d, []).append(len(r[0]))
                left = [d for d in left if full.get(d) and full[d][-1] == 100]; p += 3; print(op[:12], y, p, left, flush=True)
                if p > 40: break
    print('실패', len(S), list(S)[:8]); save('pop', D)
def tel():
    B = 'https://apis.data.go.kr/1613000/'; W = json.load(open('.github/scripts/fee_map.json')); F = json.load(open('okjeong/fee.json')); D = {}
    for n in ('옥정센트럴파크푸르지오', '세영리첼레이크파크', '옥정천년나무16단지', 'e편한세상 옥정메트로포레', '옥정린파밀리에', '회천 디에트르 센트럴시티', '덕계역 금강펜테리움 센트럴파크', '양주덕계푸르지오', '고읍 우미린', '봉우마을 주공5단지', '고읍 휴먼시아 7단지', '양주자이 7단지'):
        y = F[n]['ym']
        for ym in (y, f'{int(y[:4]) - 1}{y[4:]}'):
            try: r = its(go(B + 'AptCmnuseManageCostServiceV3/getHsmpTaxdueInfoV3', kaptCode=W[n][0], searchDate=ym, _type='json'))[0]; D[f'{n}|{ym}'] = {k.replace('tel', 't_e_l'): v for k, v in (r[0] if r else {}).items() if k not in ('kaptCode', 'kaptName')}
            except Exception as e: print(n, ym, type(e).__name__)
    save('tel', D)
def xml(b, tag='item'):
    return [{c.tag: (c.text or '').strip() for c in i} for i in ET.fromstring(b).iter(tag)]
def kid():
    H = 'https://apis.data.go.kr/B552657/HsptlAsembySearchService/'; D = {}; nt = lambda L: [{k: v for k, v in r.items() if not re.search('tel|TEL|Tel|fax|FAX', k)} for r in L]
    def t(n, f):
        try: D[n] = nt(f()); print(n, len(D[n]), flush=True)
        except Exception as e: print(n, '못 받음', type(e).__name__, str(e)[:60])
    q = dict(Q0='경기도', Q1='양주시', numOfRows=1000, pageNo=1)
    t('hosp', lambda: xml(go(H + 'getHsptlMdcncListInfoInqire', **q)))
    for c in ('D001', 'D002', 'D013', 'D026'): t('hosp_' + c, lambda: xml(go(H + 'getHsptlMdcncListInfoInqire', QD=c, **q)))
    for c in 'ABCGNMR': t('hospz_' + c, lambda: xml(go(H + 'getHsptlMdcncListInfoInqire', QZ=c, **q)))
    t('phar', lambda: xml(go('https://apis.data.go.kr/B552657/ErmctInsttInfoInqireService/getParmacyListInfoInqire', **q)))
    def st():
        L = []
        for p in range(1, 30):
            it, _ = its(go('https://apis.data.go.kr/B553077/api/open/sdsc2/storeListInDong', divId='signguCd', key='41630', numOfRows=1000, pageNo=p, type='json')); L += [{k: r.get(k) for k in ('bizesNm', 'indsMclsNm', 'indsSclsNm', 'rdnmAdr', 'lat', 'lon', 'flrNo')} for r in it]
            if len(it) < 1000: return L
    t('store', st)
    def ne():
        L = []
        for p in range(1, 6):
            P = json.loads(go('https://open.neis.go.kr/hub/acaInsTiInfo', 'NEIS_KEY', 'KEY', Type='json', pIndex=p, pSize=1000, ATPT_OFCDC_SC_CODE='J10', ADMST_ZONE_NM='양주시'))['acaInsTiInfo'][1]['row']; L += P
            if len(P) < 1000: return L
    t('neis', ne)
    t('day', lambda: xml(go('http://api.childcare.go.kr/mediate/rest/cpmsapi030/cpmsapi030/request', 'CHILDCARE_KEY', 'key', arcode='41630')))
    for s in ('basicInfo2',): t('kinder', lambda: json.loads(go(f'https://e-childschoolinfo.moe.go.kr/api/notice/{s}.do', 'KINDER_KEY', 'key', sidoCode='41', sggCode='41630', pageCnt=200, currentPage=1))['kinderInfo'])
    save('kid', D)
def ev():
    D = {}
    for n, u in (('w_e', 'https://yangju-live.yangju3d.workers.dev/e'), ('w_h', 'https://yangju-live.yangju3d.workers.dev/h'), ('w_rail', 'https://yangju-rail.yangju3d.workers.dev/')):
        try: D[n] = get(u, 3)
        except Exception as e: print(n, '못 받음', e)
    P = {'numOfRows': 9999, 'pageNo': 1, 'zcode': '41', 'zscode': '41630', 'dataType': 'JSON'}
    for n, a in (('info', {}), ('status', {'period': 10})):
        try: D[n] = its(go('https://apis.data.go.kr/B552584/EvCharger/get' + ('ChargerInfo' if n == 'info' else 'ChargerStatus'), **P, **a))[0]; print(n, len(D[n]))
        except Exception as e: print(n, '못 받음', type(e).__name__, str(e)[:60])
    for r in D.get('info', []): r.pop('busiCall', None)
    for y in ('41', '11'):
        try: D['beds' + y] = xml(go('https://apis.data.go.kr/B552657/ErmctInfoInqireService/getEmrrmRltmUsefulSckbdInfoInqire', STAGE1='경기도' if y == '41' else '서울특별시', numOfRows=300, pageNo=1))
        except Exception as e: print('beds', y, type(e).__name__)
    save('ev', D)
def ndeal():
    import subprocess
    r = subprocess.run([sys.executable, '.github/scripts/deal.py'], capture_output=True, text=True); print(r.returncode, r.stderr[-300:]); print('\n'.join(l[:150] for l in r.stdout.splitlines() if '안 이은' in l or '저장' in l or '그대로' in l))
    save('ndeal', {f: open(f'okjeong/{f}.json', encoding='utf-8').read() for f in ('deal', 'deal_all')})
try: {'ndeal': ndeal, 'deal': deal, 'kapt': kapt, 'pop': pop, 'tel': tel, 'kid': kid, 'ev': ev}[sys.argv[1]]()
except Exception as e: print('멈춤', type(e).__name__, str(e)[:100])   # 실패로 끝내면 사용자에게 메일이 감
