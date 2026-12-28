#!/usr/bin/env python3
"""시험용(합치기 전에 지움): ① 시간표에서 급행이 녹양·가능을 어떻게 지나는지 ② 덕계역에서 열차가 언제 서고 언제 떠나는지(도착 자료의 '출발' 표시)"""
import json, os, time, types, urllib.parse, urllib.request
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rail.py'); rail = types.ModuleType('rail'); rail.__file__ = F; exec(open(F, encoding='utf-8').read().split('def main():')[0], rail.__dict__)
for code, nm in (('MTRKR1105', '덕정'), ('MTRKR1107', '양주'), ('MTRKR1108', '녹양'), ('MTRKR1109', '가능'), ('MTRKR1110', '의정부'), ('MTRKR1113', '도봉산?')):
    for day in ('01', '03'):
        for w in 'UD':
            L = rail.ask(code, day, w) or []; time.sleep(.4)
            print('TT', nm, day, w, len(L), ' '.join(f"{a.get('arrTime')}/{a.get('depTime')}/{a.get('endSubwayStationNm')}" for a in sorted(L, key=lambda a: rail.sec(a.get('depTime')) or rail.sec(a.get('arrTime')))), flush=True)
K = os.environ.get('SEOUL_SUBWAY_KEY', '').strip()
def get(u):
    try:
        return json.loads(urllib.request.urlopen(u, timeout=15).read())
    except Exception as e:
        print('ERR', type(e).__name__); return {}
for s in ('SearchSTNTimeTableByFRCodeService/1/3/107/1/1/', 'SearchSTNTimeTableByIDService/1/3/1907/1/1/'):
    print('SEOUL', s, json.dumps(get(f'http://openapi.seoul.go.kr:8088/{K}/json/{s}'), ensure_ascii=False).replace(K, '***')[:900], flush=True)
B, st, t0, nx, seen, n = 'http://swopenapi.seoul.go.kr/api/subway/' + K + '/json/', urllib.parse.quote('덕계'), time.time(), 0, {}, 0
while time.time() - t0 < 21 * 60:
    r = get(B + 'realtimeStationArrival/0/20/' + st); n += 1; now = time.strftime('%H:%M:%S', time.gmtime(time.time() + 32400))
    for a in r.get('realtimeArrivalList', []):
        v = [a.get(k) for k in ('btrainNo', 'updnLine', 'btrainSttus', 'bstatnNm', 'arvlCd', 'arvlMsg2', 'arvlMsg3', 'barvlDt', 'recptnDt')]
        if seen.get('A' + v[0]) != v[4:]: seen['A' + v[0]] = v[4:]; print('ARR', now, json.dumps(v, ensure_ascii=False), flush=True)
    if time.time() > nx:
        nx = time.time() + 21; r = get(B + 'realtimePosition/0/200/' + urllib.parse.quote('1호선')); n += 1
        for a in r.get('realtimePositionList', []):
            if a['statnNm'] in ('지행', '덕정', '덕계', '양주', '녹양', '가능'):
                v = [a.get(k) for k in ('trainNo', 'statnNm', 'updnLine', 'statnTnm', 'trainSttus', 'recptnDt', 'directAt')]
                if seen.get(v[0]) != v: seen[v[0]] = v; print('POS', now, json.dumps(v, ensure_ascii=False), flush=True)
    time.sleep(12)
print('CALLS', n)
