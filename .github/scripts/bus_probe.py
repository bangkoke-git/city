#!/usr/bin/env python3
"""시험용(올리기 전에 지움): 경기도 버스 자료가 오는지"""
import json, os, time, urllib.error, urllib.parse, urllib.request
KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()


def ask(path, **q):
    u = 'https://apis.data.go.kr/6410000/' + path + '?' + urllib.parse.urlencode({'serviceKey': KEY, 'format': 'json', **q})
    for n in range(3):
        try:
            with urllib.request.urlopen(u, timeout=20) as f:
                return f.status, f.read().decode('utf-8', 'replace').replace(KEY, '***')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'replace').replace(KEY, '***')[:300]
        except Exception as e:  # noqa: BLE001
            r = type(e).__name__
            time.sleep(3)
    return r, ''


def go(path, cut=1500, **q):
    t = time.time(); c, b = ask(path, **q); print('##', path, q, c, round(time.time() - t, 2), 's', len(b)); print(b[:cut], flush=True); return b


go('busrouteservice/v2/getBusRouteListv2', keyword='1100')
go('busstationservice/v2/getBusStationViaRouteListv2', stationId='235000602')
A = {}
for s in ('235000602', '235000117', '235000392', '235000244', '235000876', '235000577', '235000568'):
    b = go('busarrivalservice/v2/getBusArrivalListv2', 6000 if s == '235000602' else 300, stationId=s)
    try:
        for r in json.loads(b)['response']['msgBody']['busArrivalList']:
            if str(r.get('routeTypeCd')) not in ('13', '30', '23', '15'): A[r['routeName']] = (r['routeId'], r['routeTypeCd'], r['routeDestName'], r['staOrder'], r['turnSeq'])
    except Exception as e:  # noqa: BLE001
        print(type(e).__name__)
print(json.dumps(A, ensure_ascii=False))
for n in ('1100', '1101', 'G1300'):
    if n in A or int(n.isdigit() and n) in A:
        r = A.get(n) or A.get(int(n)); go('buslocationservice/v2/getBusLocationListv2', 3000, routeId=r[0])
        if n == '1100': go('busrouteservice/v2/getBusRouteStationListv2', 1500, routeId=r[0]); go('busrouteservice/v2/getBusRouteLineListv2', 800, routeId=r[0]); go('busrouteservice/v2/getBusRouteInfoItemv2', 1500, routeId=r[0])
