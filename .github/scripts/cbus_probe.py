#!/usr/bin/env python3
"""경기도 버스노선 조회(15080662)가 열렸는지 세 노선만 시험(합치기 전에 지움). 인증키는 절대 찍지 않음"""
import json, os, urllib.parse, urllib.request
K = os.environ['DATA_GO_KR_KEY']; KQ = K if '%' in K else urllib.parse.quote(K, safe='')
for i in ('235000113', '241451012', '235000021'):
    try:
        with urllib.request.urlopen(f'https://apis.data.go.kr/6410000/busrouteservice/v2/getBusRouteStationListv2?serviceKey={KQ}&format=json&routeId={i}', timeout=20) as r: L = json.loads(r.read())['response']['msgBody']['busRouteStationList']; print('@@' + json.dumps([i, [[a.get('stationSeq'), str(a.get('stationId')), a.get('turnYn')] for a in L]], separators=(',', ':')))
    except Exception as e: print('@@' + json.dumps([i, type(e).__name__ + str(getattr(e, 'code', ''))]))
