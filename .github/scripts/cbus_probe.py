#!/usr/bin/env python3
"""국토부 버스 자료(TAGO)가 받아지는지 시험(합치기 전에 지움). 인증키는 절대 찍지 않음"""
import os, time, urllib.parse, urllib.request, urllib.error
K = os.environ['DATA_GO_KR_KEY']; KQ = K if '%' in K else urllib.parse.quote(K, safe='')
def get(p, **q):
    u = 'https://apis.data.go.kr/' + p + '?serviceKey=' + KQ + '&' + urllib.parse.urlencode({**q, '_type': 'json'})
    for n in range(4):
        try:
            with urllib.request.urlopen(u, timeout=20) as r: s = r.read().decode('utf-8', 'replace'); break
        except urllib.error.HTTPError as e: s = 'HTTP %d ' % e.code + e.read().decode('utf-8', 'replace').replace('\n', ' '); break
        except Exception as e: s = 'ERR ' + type(e).__name__; time.sleep(3)
    print(p.split('/')[-2:], s.replace(K, '*').replace(KQ, '*')[:900], flush=True)
get('1613000/BusRouteInfoInqireService/getRouteNoList', cityCode='31260', numOfRows='200')
get('1613000/BusRouteInfoInqireService/getRouteAcctoThrghSttnList', cityCode='31260', routeId='GGB235000004', numOfRows='300')
get('1613000/ArvlInfoInqireService/getSttnAcctoArvlPrearngeInfoList', cityCode='31260', nodeId='GGB235000868', numOfRows='30')
get('1613000/BusLcInfoInqireService/getRouteAcctoBusLcList', cityCode='31260', routeId='GGB235000113', numOfRows='30')
get('1613000/BusSttnInfoInqireService/getSttnThrghRouteList', cityCode='31260', nodeid='GGB235000868', numOfRows='30')
