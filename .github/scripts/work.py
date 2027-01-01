# 시험(이 브랜치에서만): 생활편의 자료에 양주가 몇 줄 있는지 셈. 저장하지 않음
import json, os, urllib.parse, urllib.request, collections, time
K = urllib.parse.unquote(os.environ['DATA_GO_KR_KEY']).strip()
def ask(u, **q):
    for n in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u + '?' + urllib.parse.urlencode({'serviceKey': K, **q}), headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as r: return r.status, r.read().decode('utf-8', 'replace').replace(K, '***')
        except urllib.error.HTTPError as e: b = e.read().decode('utf-8', 'replace').replace(K, '***')[:300]; return e.code, b
        except Exception as e: err = type(e).__name__; time.sleep(5)
    return 0, err
def items(t):
    try:
        B = json.loads(t); B = B.get('response', B).get('body', {}); I = B.get('items') or []; I = I.get('item', []) if isinstance(I, dict) else I
        return int(B.get('totalCount') or 0), [I] if isinstance(I, dict) else I
    except Exception: return None, t[:300]
A = 'https://apis.data.go.kr/1741000/'
Q = {'pageNo': 1, 'numOfRows': 100, 'returnType': 'json'}; G = {'cond[OPN_ATMY_GRP_CD::EQ]': '5590000'}
import re
IN = re.compile(r'양주시 (?:옥정|율정|회암|덕정|고암|봉양|덕계|회정|고읍|광사|만송|삼숭|남방|마전|유양|산북)동')
for n in ('public_restroom_info_v2', 'public_restroom_info_v2/info', 'public_restroom_info_v2/info_v2', 'public_restroom_info/info', 'kiosk_info', 'kiosk_info/info', 'kiosk_info/installation_info', 'kiosk_info/install_info', 'kiosk_info/installation', 'kiosk_info/certificate_info', 'kiosk_info/issue_info', 'household_waste_info/info', 'free_wifi_info/info', 'bicycle_parking_info/info', 'car_wash_info/info'):
    s, t = ask(A + n, **Q, **G); N, I = items(t) if s == 200 else (None, t); print('##', n, s, N, flush=True)
    if isinstance(I, str): print('   ', I[:300]); continue
    if (N or 0) > 100: I += items(ask(A + n, **{**Q, 'pageNo': 2}, **G)[1])[1]
    print('   지도 동네', sum(bool(IN.search(str(r))) for r in I))
    for r in I[:2] if 'waste' not in n else I: print('   ', json.dumps({k: v for k, v in r.items() if v not in ('', None)}, ensure_ascii=False)[:1500] if 'waste' not in n else [r.get(k) for k in ('MNG_ZONE_NM','MNG_ZONE_TRGT_RGN_NM','EMSN_PLC_TYPE','LF_WST_EMSN_DOW','LF_WST_EMSN_BGNG_TM','LF_WST_EMSN_END_TM','FOD_WST_EMSN_DOW','FOD_WST_EMSN_MTHD','RCYCL_EMSN_DOW','UNCLLT_DAY','MNG_DEPT_TELNO')])
    if 'wash' in n: print(collections.Counter(r.get('BPLC_TPBIZ_NM') for r in I)); print([r['BPLC_NM'] for r in I if IN.search(str(r))])
    if 'wifi' in n: print(collections.Counter(r.get('INSTL_FCLT_SE_NM') for r in I), [[r['INSTL_PLC_NM'], r.get('INSTL_PLC_DTL')] for r in I][:60])
    if 'bicy' in n: print([[r['BCCL_STRGE_NM'], r.get('KPNGBX_CNT'), r.get('AIRPMP_FRNSH_YN')] for r in I])
B = 'https://api.data.go.kr/openapi/'
for n in ('tn_pubr_public_auto_maintenance_company_api', 'tn_pubr_public_car_inspofc_api'):
    I = []
    for p in (1, 2): I += (items(ask(B + n, pageNo=p, numOfRows=100, type='json', instt_nm='경기도 양주시')[1])[1] or []) if p == 1 or len(I) == 100 else []
    Y = [r for r in I if IN.search(r['rdnmadr'] + r['lnmadr']) or re.search(r'\((?:옥정|율정|회암|덕정|고암|봉양|덕계|회정|고읍|광사|만송|삼숭|남방|마전|유양|산북)동', r['rdnmadr'])]
    print('##', n, len(I), '지도 동네', len(Y), collections.Counter((r.get('inspofcType'), r.get('bsnSttus')) for r in Y))
    for r in Y: print('   ', r['inspofcNm'], r['rdnmadr'], r.get('operOpenHm') or r.get('operTime'), r.get('referenceDate'))
