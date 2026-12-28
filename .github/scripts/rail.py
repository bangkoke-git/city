#!/usr/bin/env python3
"""1호선 양주역·덕계역·덕정역의 하루 시간표 → okjeong/rail.json (rail.yml, 일주일에 한 번). 출처 = 국토교통부 TAGO 지하철정보(공공데이터포털, 비밀값 DATA_GO_KR_KEY)
{ at: 받은 날, hol: [쉬는 날](hosp.json에서), s: { 역: { w|h: { U|D: [[그 역을 떠나는 때 초(자정 뒤는 86400을 더함), 종착역, 들어오는 때 초, 0 · 1 이 역에서 떠남 · 2 이 역이 끝, 급행이면 1], …] } } }, r: { U|D: [[역, 역, 들어온 때부터 다음 역에 들어올 때까지 초], …] } }
급행 = 서울시 '역별 열차 시간표'(SearchSTNTimeTableByFRCodeService, EXPRESS_YN이 G가 아닌 것, 비밀값 SEOUL_SUBWAY_KEY). TAGO에는 급행 표시가 없어서 시각과 종착역으로 짝지음. 못 받으면 지난번 급행 표시를 그대로 둠
w 평일, h 토·일·공휴일(토요일 자료는 따로 없음). U 북쪽(덕정·소요산·연천), D 남쪽(서울·인천)"""
import collections, datetime, json, os, statistics, sys, time, urllib.parse, urllib.request
KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../okjeong/rail.json')
SEOUL = os.environ.get('SEOUL_SUBWAY_KEY', '').strip()
FR = {'양주': '107', '덕계': '106', '덕정': '105'}
STN = {'양주': 'MTRKR1107', '덕계': 'MTRKR1106', '덕정': 'MTRKR1105'}
NEXT = {'U': [('녹양', '양주'), ('양주', '덕계'), ('덕계', '덕정'), ('덕정', '지행')], 'D': [('지행', '덕정'), ('덕정', '덕계'), ('덕계', '양주'), ('양주', '녹양')]}


def ask(code, day, way):
    q = urllib.parse.urlencode({'serviceKey': KEY, '_type': 'json', 'numOfRows': 400, 'pageNo': 1, 'subwayStationId': code, 'dailyTypeCode': day, 'upDownTypeCode': way})
    last = None
    for n in range(5):   # 연결이 끊기는 때가 있음
        try:
            with urllib.request.urlopen('https://apis.data.go.kr/1613000/SubwayInfo/GetSubwaySttnAcctoSchdulList?' + q, timeout=40) as f:
                r = json.loads(f.read().decode())['response']['body']['items']
            r = r.get('item', []) if isinstance(r, dict) else []
            return r if isinstance(r, list) else [r]
        except Exception as e:   # noqa: BLE001 — 주소에 열쇠가 들어 있으므로 이름만 찍음
            last = type(e).__name__
            time.sleep(8 * (n + 1))
    print('못 받음', code, day, way, last)
    return None


def express(st, day, way):
    """그 역의 급행 [[들어오는 때, 떠나는 때, 종착역], …]. 못 받으면 None. day 1 평일 · 2 토 · 3 일(공휴일), way 1 북쪽 · 2 남쪽"""
    for n in range(3):
        try:
            with urllib.request.urlopen(f'http://openapi.seoul.go.kr:8088/{SEOUL}/json/SearchSTNTimeTableByFRCodeService/1/400/{FR[st]}/{day}/{way}/', timeout=30) as f:
                R = json.loads(f.read().decode())['SearchSTNTimeTableByFRCodeService']['row']
            if R[0]['STATION_NM'].removesuffix('역') != st or len(R) < 30:
                print('역 번호가 바뀜', st, R[0]['STATION_NM'], len(R))
                return None
            s = lambda v: sec(v.replace(':', '')) if v != '00:00:00' else 0
            L = [[s(a['ARRIVETIME']), s(a['LEFTTIME']), a['SUBWAYENAME'].removesuffix('역'), a['TRAIN_NO'], a['EXPRESS_YN']] for a in R]
            print('서울시', st, day, way, len(L), collections.Counter(x[4] for x in L), [x for x in L if x[4] != 'G'])
            return [x for x in L if x[4] not in ('G', '')]
        except Exception as e:   # noqa: BLE001 — 주소에 열쇠가 들어 있으므로 이름만 찍음
            last = type(e).__name__
            time.sleep(5 * (n + 1))
    print('급행을 못 받음', st, day, way, last)
    return None


def sec(v):
    v = str(v or 0).zfill(6)
    s = int(v[:2]) * 3600 + int(v[2:4]) * 60 + int(v[4:])
    return s + 86400 if 0 < s < 3 * 3600 else s


def main():
    out, miss = {'at': datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y-%m-%d'), 's': {}, 'r': {}}, 0
    if os.environ.get('RAW'):
        print(json.dumps(ask(STN['덕계'], '01', 'U')[:3], ensure_ascii=False))
    for st, code in STN.items():
        out['s'][st] = {}
        for k, day in (('w', '01'), ('h', '03')):
            out['s'][st][k] = {}
            for way in 'UD':
                R = ask(code, day, way)
                if not R or len(R) < 30:
                    print('줄이 적음', st, day, way, len(R or []))
                    miss = 1
                    continue
                L = []
                for a in R:
                    i, o = sec(a.get('arrTime')), sec(a.get('depTime'))
                    L.append([o or i, str(a.get('endSubwayStationNm') or '').removesuffix('역'), i or o, 1 if not i else 2 if not o else 0])
                out['s'][st][k][way] = sorted(L)
                print(st, day, way, len(L), L and min(L)[0] // 60, max(L)[0] // 60, collections.Counter(x[1] for x in L).most_common(6), collections.Counter(x[3] for x in L))
                time.sleep(1.5)
    try:
        was = json.load(open(OUT, encoding='utf-8'))['s']
    except (OSError, ValueError, KeyError):
        was = {}
    for st in out['s']:   # 급행 표시. 토요일과 일요일이 다르면 TAGO의 휴일 줄과 시각이 맞는 것만 붙음
        for k, days in (('w', (1,)), ('h', (3, 2))):
            for way, w in (('U', 1), ('D', 2)):
                L, X = out['s'][st][k].get(way, []), [express(st, d, w) for d in days] if SEOUL else [None]
                if any(x is None for x in X):
                    X = [[[r[2], r[0], r[1]] for r in was.get(st, {}).get(k, {}).get(way, []) if len(r) > 4]]
                hit = 0
                for x in [x for q in X for x in q]:
                    r = next((r for r in L if r[1] == x[2] and abs((x[0] or x[1]) - r[2]) <= 60), None)
                    if r and len(r) < 5:
                        r.append(1)
                        hit += 1
                    elif not r:
                        print('짝이 없는 급행', st, k, way, x)
                print('급행', st, k, way, hit)
    if miss:
        sys.exit(75)   # 하나라도 빠지면 지난 시간표를 그대로 둠
    # 역 사이 걸리는 때: 같은 열차(종착이 같고 알맞은 사이)끼리 견준 가운데 값
    for way, P in NEXT.items():
        out['r'][way] = []
        for a, b in P:
            if a not in STN or b not in STN:
                continue
            A, B, D = out['s'][a]['w'][way], out['s'][b]['w'][way], []
            for x in A:
                c = [y[2] - x[2] for y in B if y[1] == x[1] and 90 < y[2] - x[2] < 600]
                if c:
                    D.append(min(c))
            out['r'][way].append([a, b, round(statistics.median(D)), min(D), max(D), len(D)])
    print(out['r'])
    try:
        out['hol'] = json.load(open(os.path.join(os.path.dirname(OUT), 'hosp.json'), encoding='utf-8'))['hol']   # kid.py가 해마다 받는 공휴일
    except (OSError, ValueError, KeyError):
        out['hol'] = []
    try:
        old = json.load(open(OUT, encoding='utf-8'))
    except (OSError, ValueError):
        old = {}
    if all(old.get(k) == out[k] for k in ('s', 'r', 'hol')) and (datetime.date.fromisoformat(out['at']) - datetime.date.fromisoformat(old['at'])).days < 27:
        print('바뀐 것 없음')
        return 0   # 같은 시간표면 한 달에 한 번만 받은 날을 새로 적음
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('rail.json', os.path.getsize(OUT))
    return 0


sys.exit(main())
