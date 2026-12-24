"""'아이와 살기'의 소아과·야간 어린이병원(이름·전화·진료 시간·자리)을 국립중앙의료원 병의원 찾기 서비스에서 받아 okjeong/kid.json에 적음(kid.yml이 한 주에 한 번).
kid.json = {at: 확인한 날, h: [[이름, 전화, [월~일·공휴일 '0900-1800' 또는 ''], 달빛어린이병원 1/0, 이름에 소아·어린이가 든 소아과 1/0, x, z(지도 화면 m), 주소, 건물 또는 0]]}
건물 = kid_bld.json의 한 줄 [가운데 x, z, 가로 반, 세로 반, 돈 각, 높이, 볼 방향 th, 볼 높이 ph](지도에 지어진 상가만 있음). 0이면 지도에 없는 곳이라 이름과 거리만 보임. 인증키는 찍지 않음"""
import datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../okjeong/kid.json'); BLD = os.path.join(HERE, 'kid_bld.json')
API = 'https://apis.data.go.kr/B552657/HsptlAsembySearchService/'
PED = re.compile('소아|아동|어린이|키즈')


def get(op, **q):
    key = urllib.parse.unquote(os.environ.get('DATA_GO_KR_KEY', '')); err = ''
    u = API + op + '?' + urllib.parse.urlencode({'Q0': '경기도', 'Q1': '양주시', 'numOfRows': '500', 'pageNo': '1', **q, 'serviceKey': key})
    for n in range(7):   # 정부 서버가 잠깐씩 연결이 안 되는 때가 있어 쉬었다가 다시(모두 6분쯤)
        time.sleep(n * 15)
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40) as r:
                t = ET.fromstring(r.read())
            if t.findtext('.//resultCode') == '00':
                return [{c.tag: (c.text or '').strip() for c in i} for i in t.iter('item')]
            err = t.findtext('.//resultCode') or '응답 모양이 다름'
        except urllib.error.HTTPError as e:
            err = f'HTTP {e.code}'
        except Exception as e:   # 주소에 인증키가 들어 있으므로 오류 글은 종류만 적음
            err = type(e).__name__
    sys.exit(f'{op}: 받지 못함({err})')


def fetch():
    return {'ped': get('getHsptlMdcncListInfoInqire', QD='D002'), 'baby': get('getBabyListInfoInqire')}


def place(lat, lon):   # 경위도 → 지도 화면 m (info.py의 식을 거꾸로)
    a, b, c, d = 1.13349948e-05, 1.5142815e-07, 1.07527562e-07, -9.03342545e-06; p, q = lon - 127.093049132, lat - 37.824569705; D = a * d - b * c
    return (p * d - b * q) / D, (a * q - c * p) / D


def hours(i):
    f = lambda v: v.zfill(4) if v and v.isdigit() else ''
    return [f'{s}-{e}' if s and e else '' for s, e in ((f(i.get(f'dutyTime{k}s', '')), f(i.get(f'dutyTime{k}c', ''))) for k in range(1, 9))]


def build(raw, bld):
    night = {i['hpid']: i for i in raw['baby'] if i.get('dutyAddr', '').startswith('경기도 양주시')}; seen, out = set(), []
    for i in [*night.values(), *raw['ped']]:
        if i['hpid'] in seen or not i.get('dutyAddr', '').startswith('경기도 양주시') or not i.get('wgs84Lat') or not i.get('wgs84Lon'):   # '양주시'로 찾으면 남양주시도 나옴
            continue
        seen.add(i['hpid']); x, z = place(float(i['wgs84Lat']), float(i['wgs84Lon'])); n = i['dutyName']
        b = min(range(len(bld)), key=lambda k: gap(bld[k], x, z), default=-1)
        if b >= 0 and gap(bld[b], x, z) > 12:
            b = -1
        out.append([n, i.get('dutyTel1', ''), hours(i), int(i['hpid'] in night), int(bool(PED.search(n)) or i['hpid'] in night), round(x), round(z), re.sub(r'^경기도 양주시 ', '', i['dutyAddr']), bld[b] if b >= 0 else 0])
    return sorted(out, key=lambda r: (-r[3], -r[4], r[0]))


def gap(b, x, z):   # 건물 네모(가운데 x, z, 가로 반, 세로 반, 돈 각)까지 거리 m
    import math
    c, s = math.cos(b[4]), math.sin(b[4]); u, v = (x - b[0]) * c + (z - b[1]) * s, -(x - b[0]) * s + (z - b[1]) * c
    return math.hypot(max(0, abs(u) - b[2]), max(0, abs(v) - b[3]))


if __name__ == '__main__':
    raw = fetch()
    if '--raw' in sys.argv:   # 받은 그대로 보기(시험용)
        print(json.dumps(raw, ensure_ascii=False)); sys.exit()
    h = build(raw, json.load(open(BLD, encoding='utf-8')))
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {'h': []}
    if sum(r[4] for r in h) < max(3, sum(r[4] for r in old['h']) * .6):
        sys.exit(f'병원이 갑자기 줄어 적지 않음({len(h)}곳)')
    if h == old['h']:
        print('바뀐 것 없음'); sys.exit()
    json.dump({'at': (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).strftime('%Y%m%d'), 'h': h}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(h)}곳 적음')
