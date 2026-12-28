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


import concurrent.futures as cf
def tago(p, **q):
    u = 'https://apis.data.go.kr/1613000/' + p + '?' + urllib.parse.urlencode({'serviceKey': KEY, '_type': 'json', 'numOfRows': 200, 'pageNo': 1, **q})
    try:
        with urllib.request.urlopen(u, timeout=20) as f: b = f.read().decode()
    except urllib.error.HTTPError as e: b = str(e.code)
    except Exception as e: b = type(e).__name__  # noqa: BLE001
    print('## tago', p, q, len(b), b.replace(KEY, '***')[:1500], flush=True)
tago('BusRouteInfoInqireService/getRouteNoList', cityCode=31260, routeNo='1100')
tago('BusRouteInfoInqireService/getRouteAcctoThrghSttnList', cityCode=31260, routeId='GGB235000085')
IDS = """117 133 66 73 602 599 948 967 860 1240 1491 541 48 392 409 1042 1041 243 244 139 146 568 107 211 394 108 115 1004 1755 549 901 744 747 595 597 1015 1602 688 868 876 877 885 887 660 767 603 577 576 78 1120 1663 1603 539 1052 519 86 81 83 79 848 391 410 1029 1030 242 245""".split()
def arr(k):
    c, b = ask('busarrivalservice/v2/getBusArrivalListv2', stationId='235' + k.zfill(6))
    try: L = json.loads(b)['response'].get('msgBody', {}).get('busArrivalList', [])
    except Exception: return k, c, b[:200]  # noqa: BLE001
    L = L if isinstance(L, list) else [L]
    return k, c, [[r['routeName'], r['routeId'], r['routeTypeCd'], r['routeDestName'], r['staOrder'], r['turnSeq'], r['flag'], r['locationNo1'], r['predictTimeSec1'], r['remainSeatCnt1'], r['vehId1'], r['locationNo2'], r['predictTimeSec2'], r['remainSeatCnt2'], r['vehId2']] for r in L if str(r['routeTypeCd']) in ('11', '12', '14', '16', '17', '21', '22', '41', '42', '43', '51', '52', '53') or str(r['routeName']).startswith('서울')]
R = {}
with cf.ThreadPoolExecutor(6) as ex:
    for k, c, L in ex.map(arr, IDS):
        print('A', k, c, json.dumps(L, ensure_ascii=False))
        if isinstance(L, list):
            for r in L: R[r[1]] = r[0]
print('R', json.dumps(R, ensure_ascii=False))
def loc(i):
    c, b = ask('buslocationservice/v2/getBusLocationListv2', routeId=i)
    try: x = json.loads(b)['response']; return i, c, x['msgHeader'], x.get('msgBody', {}).get('busLocationList', [])
    except Exception: return i, c, b[:200], []  # noqa: BLE001
with cf.ThreadPoolExecutor(4) as ex:
    for i, c, h, L in ex.map(loc, R): print('L', i, R[i], c, json.dumps(h, ensure_ascii=False), json.dumps([[r['stationSeq'], r['stationId'], r['stateCd'], r['remainSeatCnt'], r['crowded'], r['lowPlate'], r['plateNo'], r['vehId'], r['taglessCd']] for r in (L if isinstance(L, list) else [L])], ensure_ascii=False))
