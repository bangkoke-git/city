#!/usr/bin/env python3
"""정류장마다 어떤 노선이 몇째로 서는지 한 번씩 물음(합치기 전에 지움). 인증키는 절대 찍지 않음"""
import concurrent.futures, json, os, time, urllib.parse, urllib.request
K = os.environ['DATA_GO_KR_KEY']; U = 'https://apis.data.go.kr/6410000/busarrivalservice/v2/getBusArrivalListv2?serviceKey=' + (K if '%' in K else urllib.parse.quote(K, safe='')) + '&format=json&stationId='
def one(i):
    for n in range(2):
        try:
            with urllib.request.urlopen(U + i, timeout=20) as r: x = json.loads(r.read())['response']
            return [i, int(x['msgHeader']['resultCode']), [[str(a['routeId']), str(a['routeName']), a['routeTypeCd'], a['staOrder'], a['turnSeq'], str(a['routeDestId']), a['routeDestName'], a['flag'], a['crowded1'], a['remainSeatCnt1'], a['predictTime1']] for a in [].concat((x.get('msgBody') or {}).get('busArrivalList') or [])]]
        except Exception as e: w = type(e).__name__ + str(getattr(e, 'code', ''))
        time.sleep(1)
    return [i, w, []]
with concurrent.futures.ThreadPoolExecutor(4) as p:
    for r in p.map(one, open('.github/scripts/cbus_ids.txt').read().split()): print('@@' + json.dumps(r, ensure_ascii=False, separators=(',', ':')), flush=True)
