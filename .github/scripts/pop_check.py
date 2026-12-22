"""양주시 통별 인구·세대수를 받아 기록에 찍음(시험). 주소·인증키는 절대 찍지 말 것."""
import collections, json, os, re, sys, time, urllib.parse, urllib.request
KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
KEY = KEY if '%' in KEY else urllib.parse.quote(KEY, safe='')
YM = '202611'

def get(cd, page, lv=4, tries=5):
    u = 'https://apis.data.go.kr/1741000/stdgPpltnHhStus/selectStdgPpltnHhStus?serviceKey=' + KEY + '&' + urllib.parse.urlencode(
        dict(stdgCd=cd, srchFrYm=YM, srchToYm=YM, lv=lv, regSeCd=1, type='JSON', numOfRows=100, pageNo=page))
    why = ''
    for n in range(tries):
        if n: time.sleep(2 * n)
        try:
            with urllib.request.urlopen(u, timeout=20) as r: raw = r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            why = f'HTTP {e.code}'; body = e.read().decode('utf-8', 'replace')
            m = re.search(r'(returnAuthMsg|returnReasonCode)>?([^<]{1,60})', body); why += ' ' + (m.group(2) if m else ''); continue
        except Exception as e:
            why = type(e).__name__; continue
        try: j = json.loads(raw)
        except Exception:
            why = '글: ' + re.sub(r'<[^>]+>', ' ', raw.replace(KEY, '***'))[:200]; continue
        return j
    return why

def items(j):
    r = j.get('Response') or j.get('response') or j
    b = r.get('items') or (r.get('body') or {}).get('items') or {}
    it = b.get('item') if isinstance(b, dict) else b
    h = r.get('head') or r.get('header') or r.get('body') or {}
    return ([it] if isinstance(it, dict) else it or []), h

WANT = {'4163011400': {('옥정1동', t) for t in ('1', '11', '12', '24')} | {('옥정2동', t) for t in ('1', '2', '31', '32', '33', '34')},
        '4163011500': None, '4163011600': None, '4163011700': None}
if isinstance(get('4163000000', 1, lv=3, tries=2), str): print('연결 안 됨'); sys.exit(1)
for cd, w in WANT.items():
    page = 1
    while True:
        j = get(cd, page)
        if isinstance(j, str): print('실패', cd, page, j); break
        it, h = items(j)
        for x in it:
            k = (x['dongNm'], x['tong'])
            if (w and k in w) or (w is None and x['dongNm'] == '회천2동' and (not x['tong'] or int(x['tong']) > 14)):
                print('B', x['stdgNm'], *k, x['ban'], x['totNmprCnt'], x['hhCnt'], sep='|')
        if len(it) < 100: break
        page += 1
