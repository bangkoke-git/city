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
J = [('public_restroom_info_v2', ['LCTN_ROAD_NM_ADDR', 'SGG_NM']), ('kiosk_info', ['SGG_NM', 'x']), ('kiosk_info/info', ['SGG_NM', 'x']), ('household_waste_info', ['SGG_NM', 'x']), ('free_wifi_info', ['LCTN_ROAD_NM_ADDR', 'SGG_NM']), ('bicycle_parking_info', ['LCTN_ROAD_NM_ADDR']), ('car_wash_info', ['SGG_NM'])]
for n, C in J:
  for suf in (['', '/info', '/history'] if '/' not in n else ['']):
    for c in C:
        q = {'pageNo': 1, 'numOfRows': 100, 'returnType': 'json'}
        if c != 'x': q[f'cond[{c}::LIKE]'] = '양주시'
        s, t = ask(A + n + suf, **q); N, I = items(t); print('##', n + suf, c, s, N, '' if isinstance(I, str) else len(I), flush=True)
        if isinstance(I, str): print('   ', I[:250]); continue
        Y = [r for r in I if '남양주' not in json.dumps(r, ensure_ascii=False)]
        for r in (Y or I)[:2]: print('   ', json.dumps({k: v for k, v in r.items() if v not in ('', None)}, ensure_ascii=False)[:1800])
B = 'https://api.data.go.kr/openapi/'
for n in ('tn_pubr_public_auto_maintenance_company_api', 'tn_pubr_public_car_inspofc_api'):
    for q in ({}, {'rdnmadr': '경기도 양주시'}, {'instt_nm': '경기도 양주시'}, {'insttNm': '경기도 양주시'}):
        s, t = ask(B + n, pageNo=1, numOfRows=100, type='json', **q); N, I = items(t); print('##', n, q, s, N, flush=True)
        if isinstance(I, str): print('   ', I[:250]); continue
        for r in I[:2]: print('   ', json.dumps(r, ensure_ascii=False)[:1200])
