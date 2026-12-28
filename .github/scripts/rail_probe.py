# 1호선 덕계~덕정 구간을 14분 지켜보기(시험용, main에 합치지 않음). 키와 주소, 오류 원문은 찍지 않음
import json, os, time, urllib.request
from urllib.parse import quote
from datetime import datetime, timedelta, timezone
KST = timezone(timedelta(hours=9)); S = os.environ.get('SEOUL_SUBWAY_KEY', '').strip()
WATCH = {'녹양', '양주', '덕계', '덕정', '지행'}; ST = {'0': '진입', '1': '도착', '2': '출발', '3': '전역출발'}
seen = {}; bad = 0; end = time.time() + 14 * 60
while time.time() < end:
    t = datetime.now(KST).replace(tzinfo=None)
    try:
        with urllib.request.urlopen(f'http://swopenapi.seoul.go.kr/api/subway/{quote(S, safe="")}/json/realtimePosition/0/200/{quote("1호선")}', timeout=15) as r: L = json.loads(r.read()).get('realtimePositionList') or []
    except Exception as e: L = []; print(t.strftime('%H:%M:%S'), type(e).__name__, flush=True)
    bad += not L
    if L:
        cur = {x['trainNo']: x for x in L}
        for k, x in cur.items():
            v = (x['statnNm'], x['trainSttus'])
            if v != seen.get(k) and x['statnNm'].split('(')[0] in WATCH:
                a = datetime.strptime(x['recptnDt'], '%Y-%m-%d %H:%M:%S')
                print(t.strftime('%H:%M:%S'), k, '북쪽행' if x['updnLine'] == '0' else '남쪽행', x['statnTnm'], '|', x['statnNm'], ST.get(x['trainSttus'], x['trainSttus']), a.strftime('%H:%M:%S'), '본 때까지', int((t - a).total_seconds()), '초', flush=True)
        for k, v in seen.items():
            if k not in cur and v[0] in WATCH: print(t.strftime('%H:%M:%S'), k, '목록에서 사라짐, 마지막', v)
        seen = {k: (x['statnNm'], x['trainSttus']) for k, x in cur.items()}
    time.sleep(20)
print('빈 답', bad)
