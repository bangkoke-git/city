#!/usr/bin/env python3
"""시내버스 자료가 받아지는지 한 번 보는 시험(지도에는 안 쓰임, 합치기 전에 지움). 인증키는 절대 찍지 않음"""
import json, os, urllib.parse, urllib.request, urllib.error
K = os.environ['DATA_GO_KR_KEY']; B = 'https://apis.data.go.kr/'
D = json.load(open('okjeong/bus.json', encoding='utf-8'))
def get(p, **q):
    q.update(format='json', _type='json'); u = B + p + '?serviceKey=' + (K if '%' in K else urllib.parse.quote(K, safe='')) + '&' + urllib.parse.urlencode(q)
    try:
        with urllib.request.urlopen(u, timeout=25) as r: s = r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e: s = 'HTTP %d ' % e.code + e.read().decode('utf-8', 'replace')
    except Exception as e: s = 'ERR ' + type(e).__name__
    return s.replace(K, '***').replace(urllib.parse.quote(K, safe=''), '***')
def show(t, s, n=1500): print('=====', t, len(s)); print(s[:n], flush=True)
S = [s for s in D['S'] if s[0].startswith('235')]
mid = [s[0] for s in S][len(S) // 2]
show('도착 ' + mid, get('6410000/busarrivalservice/v2/getBusArrivalListv2', stationId=mid), 5000)
show('정류장 지나는 노선 ' + mid, get('6410000/busstationservice/v2/getBusStationViaRouteListv2', stationId=mid), 5000)
show('노선 이름 찾기', get('6410000/busrouteservice/v2/getBusRouteListv2', keyword='78'), 3000)
show('노선 정류장', get('6410000/busrouteservice/v2/getBusRouteStationListv2', routeId='235000085'), 1500)
show('노선 길', get('6410000/busrouteservice/v2/getBusRouteLineListv2', routeId='235000085'), 1500)
show('노선 정보', get('6410000/busrouteservice/v2/getBusRouteInfoItemv2', routeId='235000085'), 1500)
show('기초 자료', get('6410000/baseinfoservice/v2/getBaseInfoItemv2'), 2500)
show('국토부 정류장', get('1613000/BusSttnInfoInqireService/getCrdntPrxmtSttnList', gpsLati='37.8245', gpsLong='127.0930', numOfRows='5'), 1500)
show('국토부 노선', get('1613000/BusRouteInfoInqireService/getRouteNoList', cityCode='31260', numOfRows='100', routeNo='78'), 1500)
