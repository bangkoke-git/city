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
M, O = ['235000092', '235000085', '235000115', '235000104'], ['235000118', '235000123', '235000131', '235000120', '235000103', '233000371', '233000373', '235000127', '109000002']
last, n = {}, {'loc': 0, 'arr': 0}
def loc(i):
    n['loc'] += 1
    try:
        x = json.loads(ask1('buslocationservice/v2/getBusLocationListv2', routeId=i))['response']; L = x.get('msgBody', {}).get('busLocationList', []); return i, x['msgHeader']['queryTime'][11:21], L if isinstance(L, list) else [L]
    except Exception as e: return i, type(e).__name__, None  # noqa: BLE001
def arr(k):
    n['arr'] += 1
    try:
        x = json.loads(ask1('busarrivalservice/v2/getBusArrivalListv2', stationId=k))['response']; return k, x['msgHeader']['queryTime'][11:21], [[r['routeId'], r['staOrder'], r['vehId1'], r['locationNo1'], r['predictTimeSec1'], r.get('stateCd1'), r['remainSeatCnt1'], r['vehId2'], r['locationNo2'], r['predictTimeSec2']] for r in x['msgBody']['busArrivalList'] if str(r['routeTypeCd']) in ('11', '14') and r['vehId1']]
    except Exception as e: return k, type(e).__name__, None  # noqa: BLE001
def ask1(path, **q):
    u = 'https://apis.data.go.kr/6410000/' + path + '?' + urllib.parse.urlencode({'serviceKey': KEY, 'format': 'json', **q})
    with urllib.request.urlopen(u, timeout=12) as f: return f.read().decode('utf-8', 'replace')
t0 = time.time(); k = 0
with cf.ThreadPoolExecutor(8) as ex:
    while time.time() - t0 < 33 * 60:
        t = time.time(); J = M + (O[:5] if k % 2 == 0 else O[5:]); A = ex.map(arr, ['235000860', '235000599'] if k % 2 == 0 else [])
        for i, q, L in ex.map(loc, J):
            if L is None: print('E', i, q); continue
            for r in L:
                v = (r['stationSeq'], r['stationId'], r['stateCd'], r['remainSeatCnt'])
                if last.get((i, r['vehId'])) != v: last[(i, r['vehId'])] = v; print('V', q, i, r['vehId'], *v, r['crowded'], r['lowPlate'], sep=' ')
        for a in A: print('P', a[0], a[1], json.dumps(a[2], separators=(',', ':')))
        print('T', time.strftime('%H:%M:%S', time.gmtime(time.time() + 32400)), k, flush=True); k += 1; time.sleep(max(0, 30 - (time.time() - t)))
print('N', n)
