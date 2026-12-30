#!/usr/bin/env python3
"""정류장마다 어떤 노선이 몇째로 서는지 한 번씩 물음(합치기 전에 지움). 인증키는 절대 찍지 않음"""
import json, os, time, urllib.parse, urllib.request
def read(s):
    x = json.loads(s)['response']; b = x.get('msgBody') or {}; L = b.get('busArrivalList') or [] if isinstance(b, dict) else []
    L = [L] if isinstance(L, dict) else L
    return int(x['msgHeader']['resultCode']), [[str(a.get('routeId')), str(a.get('routeName')), a.get('routeTypeCd'), a.get('staOrder'), a.get('turnSeq'), str(a.get('routeDestId')), a.get('routeDestName'), a.get('flag'), a.get('crowded1'), a.get('remainSeatCnt1'), a.get('predictTime1')] for a in L]
def main():
    K = os.environ['DATA_GO_KR_KEY']; U = 'https://apis.data.go.kr/6410000/busarrivalservice/v2/getBusArrivalListv2?serviceKey=' + (K if '%' in K else urllib.parse.quote(K, safe='')) + '&format=json&stationId='; bad = 0
    for i in open('.github/scripts/cbus_ids.txt').read().split():
        try:
            with urllib.request.urlopen(U + i, timeout=15) as r: s = r.read()
        except Exception as e: r = [i, type(e).__name__ + str(getattr(e, 'code', '')), []]; bad += 1
        else: r = [i, *read(s)]
        print('@@' + json.dumps(r, ensure_ascii=False, separators=(',', ':')), flush=True)
        if bad > 5: break   # 자꾸 안 되면 더 묻지 않음
        time.sleep(0.5)
if __name__ == '__main__': main()
