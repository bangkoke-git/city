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

first = get('4163000000', 1, lv=3)
if isinstance(first, str): print('첫 물음 실패:', first); sys.exit(1)
it, h = items(first)
print('머리', json.dumps(h, ensure_ascii=False)[:300])
print('예', json.dumps(it[:1], ensure_ascii=False))
codes = {x.get('stdgCd'): x.get('stgNm') or x.get('stdgNm') for x in it}
for c in [f'41630{n:03d}00' for n in range(101, 125)]: codes.setdefault(c, None)
for cd in sorted(c for c in codes if c and c.startswith('416301')):
    agg = collections.OrderedDict(); page = 1; n = 0
    while True:
        j = get(cd, page)
        if isinstance(j, str): print('실패', cd, page, j); break
        it, h = items(j)
        if page == 1 and n == 0 and it and cd.endswith('1400'): print('통반 예', json.dumps(it[:2], ensure_ascii=False))
        for x in it:
            k = (x.get('stdgNm') or x.get('stgNm'), x.get('dongNm'), x.get('tong'))
            a = agg.setdefault(k, [0, 0, 0]); a[0] += int(x.get('totNmprCnt') or 0); a[1] += int(x.get('hhCnt') or 0); a[2] += 1
        n += len(it)
        if len(it) < 100: break
        page += 1
    for k, a in agg.items(): print('T', cd, *[str(v) for v in k], *a, sep='|')
