import json, os, sys, urllib.parse, urllib.request, time
key = os.environ['DATA_GO_KR_KEY'].strip(); key = key if '%' in key else urllib.parse.quote(key, safe='')
def get(u):
    for n in range(3):
        try:
            with urllib.request.urlopen(u, timeout=20) as r: return r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e: return f'HTTP {e.code} ' + e.read().decode('utf-8', 'replace').replace(key, '')[:300]
        except Exception as e: why = type(e).__name__; time.sleep(3)
    raise SystemExit(why)
import urllib.error
page = 1
while True:
    t = get(f'https://apis.data.go.kr/1741000/rnPpltnHhStus/selectRnPpltnHhStus?serviceKey={key}&roadNmCd=416300000000&srchFrYm=202611&srchToYm=202611&type=JSON&numOfRows=100&pageNo={page}')
    try: j = json.loads(t)
    except Exception: print('X', t.replace(key, '')[:300]); break
    j = j.get('Response') or j.get('response') or j
    it = (j.get('items') or {}).get('item') or []
    if page == 1: print('H', j.get('head'))
    for x in it:
        if any(k in x['roadNm'] for k in ('덕정', '회정', '독바위', '화합', '평화', '고암', '봉우', '칠봉', '엄상')): print('R', x['roadNm'], x['hhCnt'], x['totNmprCnt'])
    if len(it) < 100: break
    page += 1
print('쪽', page)
