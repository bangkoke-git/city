# 1호선 실시간 자료 시험(시험용, main에 합치지 않음). 키와 주소, 오류 원문은 찍지 않음
import json, os, time, urllib.request, urllib.error
from urllib.parse import quote, unquote, urlencode
from datetime import datetime, timedelta, timezone
KST = timezone(timedelta(hours=9))
S = os.environ.get('SEOUL_SUBWAY_KEY', '').strip()
D = unquote(os.environ.get('DATA_GO_KR_KEY', '').strip())
NORTH = ['연천', '전곡', '청산', '소요산', '동두천', '보산', '동두천중앙', '지행', '덕정', '덕계', '양주', '녹양', '가능', '의정부']
now = lambda: datetime.now(KST).replace(tzinfo=None)
def get(u):
    try:
        with urllib.request.urlopen(u, timeout=20) as r: b = r.read()
    except urllib.error.HTTPError as e: return None, f'HTTP {e.code}'
    except Exception as e: return None, type(e).__name__
    try: return json.loads(b), 'ok'
    except Exception: return None, f'JSON 아님({len(b)}바이트)'
def seoul(kind, last):
    d, why = get(f'http://swopenapi.seoul.go.kr/api/subway/{quote(S, safe="")}/json/{kind}/0/200/{quote(last)}')
    if d is None: return [], why
    m = d.get('errorMessage') or d
    return d.get('realtimePositionList') or d.get('realtimeArrivalList') or [], f"{m.get('code')} {str(m.get('message')).replace(S, '***')} total={m.get('total')}"
print('키 있음:', 'SEOUL', bool(S), len(S), '/ DATA', bool(D))
prev = {}
for n in range(5):
    if n: time.sleep(35)
    L, why = seoul('realtimePosition', '1호선')
    t = now(); print(f'\n== 위치 {n+1}회 {t:%H:%M:%S} {why} 열차 {len(L)}')
    if n == 0 and L: print('항목:', sorted(L[0]))
    lag = []
    cur = {}
    for x in L:
        try: a = (t - datetime.strptime(x['recptnDt'], '%Y-%m-%d %H:%M:%S')).total_seconds()
        except Exception: a = None
        if a is not None: lag.append(a)
        cur[x['trainNo']] = (x['statnNm'], x['trainSttus'], x['recptnDt'])
        if any(x['statnNm'].split('(')[0] == k for k in NORTH):
            print(' ', x['statnNm'], '상하행', x['updnLine'], '종착', x['statnTnm'], '번호', x['trainNo'], '상태', x['trainSttus'], '급행', x.get('directAt'), '막차', x.get('lstcarAt'), x['recptnDt'], '늦음', a, '초')
    if lag: lag.sort(); print('늦음 초: 최소', lag[0], '가운데', lag[len(lag)//2], '최대', lag[-1])
    if prev: print('앞과 견줌: 자리·상태 바뀜', sum(k in prev and prev[k][:2] != v[:2] for k, v in cur.items()), '시각만 바뀜', sum(k in prev and prev[k][:2] == v[:2] and prev[k][2] != v[2] for k, v in cur.items()), '그대로', sum(prev.get(k) == v for k, v in cur.items()))
    prev = cur
    if n in (0, 3):
        for s in ['양주', '덕계', '덕정', '의정부']:
            A, why = seoul('realtimeStationArrival', s)
            print(f'-- 도착 {s} {why} 줄 {len(A)}')
            for x in A[:8]: print('   ', x.get('subwayId'), x.get('updnLine'), x.get('trainLineNm'), '| barvlDt', x.get('barvlDt'), '|', x.get('arvlMsg2'), '|', x.get('arvlMsg3'), '| arvlCd', x.get('arvlCd'), x.get('btrainNo'), x.get('recptnDt'))
print('\n== TAGO')
def tago(ops, **q):
    why = ''
    for base in ops:
        d, why = get('https://apis.data.go.kr/1613000/' + base + '?' + urlencode({'serviceKey': D, '_type': 'json', 'numOfRows': 300, 'pageNo': 1, **q}))
        r = (d or {}).get('response') or {}
        if r.get('header'):
            b = r.get('body') or {}; i = (b.get('items') or {})
            i = i.get('item', []) if isinstance(i, dict) else []
            return (i if isinstance(i, list) else [i]), f"{base.split('/')[0]} {r['header'].get('resultCode')} {r['header'].get('resultMsg')} total={b.get('totalCount')}"
        print('  ', base, why, list((d or {}).keys()))
    return [], why
for s in ['양주', '덕계', '덕정', '의정부']:
    I, why = tago(['SubwayInfo/GetKwrdFndSubwaySttnList', 'SubwayInfoService/getKwrdFndSubwaySttnList'], subwayStationName=s)
    print('역', s, why, [(i.get('subwayStationId'), i.get('subwayStationName'), i.get('subwayRouteName')) for i in I])
    for i in I:
        if i.get('subwayStationName') not in (s, s + '역') or '1호선' not in str(i.get('subwayRouteName')): continue
        for day in ('01', '02', '03'):
            for ud in 'UD':
                T, why = tago(['SubwayInfo/GetSubwaySttnAcctoSchdulList', 'SubwayInfoService/getSubwaySttnAcctoSchdulList'], subwayStationId=i['subwayStationId'], dailyTypeCode=day, upDownTypeCode=ud)
                T.sort(key=lambda x: str(x.get('depTime')))
                print('  시간표', s, day, ud, why, '받음', len(T), [(x.get('arrTime'), x.get('depTime'), x.get('endSubwayStationNm')) for x in T[:2] + T[-2:]], '종착', sorted({str(x.get('endSubwayStationNm')) for x in T}))
