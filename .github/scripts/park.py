#!/usr/bin/env python3
"""공영주차장의 자리·칸 수·요금(달마다, GitHub Actions park.yml) → okjeong/parking.json. 역 주차장 세 곳의 빈자리는 중계 서버(.github/live/worker.js의 /p)가 따로 알려 줌.
자리·주소·무료인지 = 전국주차장정보표준데이터(data.go.kr 15012896, 화면의 내려받기와 같은 주소), 요금·운영 시간 = 양주시 주차장 요금(15161746), 요금 파일에 없는 곳의 시간 = 15161812, 칸 수 = 15161746 → 15161468 → 표준데이터 차례.
열쇠가 필요 없음. 새 공영주차장은 저절로 더해짐(지도 안이고 지금 있는 동네만). 표준데이터의 운영 시간은 모두 00:00~23:59라 안 씀. 민영은 뺌(이름에 개인 이름이 섞이고 요금이 채운 값)
{at: '2026-11-04'(정부 자료의 기준일), s: [[이름, x, z, 주소, 칸 수, 1이면 길가(노상), 요금, 시간 ['08:00','20:00'] 또는 0, 전화, 관리하는 곳, 역 주차장이면 [[실시간 번호, 이름, 칸 수], …] 아니면 0], …]}
요금: 0 무료 · [처음 몇 분, 원, 더할 때 몇 분, 원, 하루 가장 많이(원, 0 모름), 달 정기권(원, 0 모름), 몇 분 안에 나가면 무료(0 모름)] · null 모름(역 주차장)"""
import csv, datetime, http.client, http.cookiejar, io, json, os, re, sys, time, urllib.parse, urllib.request

import kid
from steady import MISS

OUT, SITE = 'okjeong/parking.json', 'https://www.data.go.kr'
AREA = re.compile(r'양주시 (?:옥정|율정|회암|덕정|고암|봉양|덕계|회정|고읍|광사|만송|삼숭|남방|마전|유양|산북)동')
BOX = (-5600, 1800, -3700, 6700)   # 지도가 그려진 데(화면 m). kid.BOX보다 북쪽 끝과 양주역 남쪽이 조금 넓음
ALIAS = {'덕계공원타워': '덕계공원', '덕정화물자동차': '화물자동차', '여성보육비젼센터': '여성보육비젼센터'}
# 역 주차장(교통안전공단 실시간 자료 15099883의 번호). 양주역 두 곳은 정부 좌표와 주소가 같아 한 표시에 같이 적음
STATION = [['덕정역 주차장', 37.84326, 127.061524, '화합로 1356', [['11450-19299-00006-00-1', '덕정역 주차장', 87]]],
           ['양주역 주차장', 37.774194, 127.044824, '평화로 919', [['11496-19299-00001-00-1', '양주역 주차장', 44], ['11496-19299-00002-00-1', '양주역B 주차장', 67]]]]
web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def get(u, page):
    for n in range(5):
        if n:
            time.sleep(3 * n)
        try:
            with web.open(urllib.request.Request(SITE + u, headers={'User-Agent': 'Mozilla/5.0', 'Referer': SITE + page, 'X-Requested-With': 'XMLHttpRequest'}), timeout=90) as r:
                return r.read()
        except (OSError, http.client.HTTPException) as e:
            why = f"{type(e).__name__} {getattr(e, 'code', '')}"
    raise ConnectionError(why)


def standard():
    """표준데이터에서 양주시 공영주차장"""
    pg = '/data/15012896/standard.do'
    get(pg, pg)
    h = json.loads(get('/download/columList.json?pk=15012896&ext=CSV', pg))
    out, n, total = [], 0, int(h['totalCount'])
    q = {'colNmList': h['tableVO']['colNmList'], 'totalCount': total, 'svcTableNm': h['tableVO']['svcTableNm'], 'perPage': 10000}
    for i in range(1, -(-total // 10000) + 1):
        d = json.loads(get('/download/standard.json?publicDataPk=15012896&' + urllib.parse.urlencode({**q, 'page': i}, doseq=True), pg))
        L = d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))
        n += len(L)
        out += [{k.lower().replace('_', ''): '' if v is None else str(v).strip() for k, v in r.items()} for r in L]
    if n < total * .98:
        raise ConnectionError(f'{n}/{total}줄만 받음')
    Y = [r for r in out if '경기도 양주시' in r['rdnmadr'] + r['lnmadr']]
    print('표준데이터', total, '줄, 양주', len(Y))
    return [r for r in Y if r['prkplcese'] == '공영']


def city(no):
    """양주시 파일 하나. 새 판이 올라도 화면에서 지금 번호를 찾음"""
    pg = f'/data/{no}/fileData.do'
    u = re.search(r"fn_fileDataDown\('%s', '(uddi:[^']+)'" % no, get(pg, pg).decode('utf-8', 'replace'))[1]
    f = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', get('/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode(dict(publicDataPk=no, publicDataDetailPk=u, atchFileId='', fileDetailSn=1)), pg).decode())[1]
    b = get(f'/cmm/cmm/fileDownload.do?atchFileId={f}&fileDetailSn=1', pg)
    try:
        t = b.decode('utf-8-sig')
    except UnicodeDecodeError:
        t = b.decode('cp949')
    out = {}
    for r in csv.DictReader(io.StringIO(t)):
        r = {re.sub(r'\(.*', '', k): (v or '').strip() for k, v in r.items() if k}
        out.setdefault(key(r['주차장명']), r)   # 날마다 쌓인 파일은 새것이 위
    print(no, len(out), '곳')
    return out


def key(n):
    n = re.sub(r'\s|공영|주차장|주차|양주시(?=여성)', '', n)
    return ALIAS.get(n, n)


num = lambda v: int(float(v)) if re.fullmatch(r'\d+(?:\.0*)?', v or '') else 0


def main():
    try:
        S, FEE, USE, INFO = standard(), city(15161746), city(15161468), city(15161812)
    except (ConnectionError, ValueError, KeyError, TypeError, StopIteration) as e:
        print('못 받음', type(e).__name__, str(e)[:80])
        return MISS
    out, seen, at = [], set(), max((r['referencedate'] for r in S), default='')
    for r in S:
        a = (r['rdnmadr'] or r['lnmadr']).replace('경기도 양주시 ', '')
        if not AREA.search(r['lnmadr'] or r['rdnmadr']) or not r['latitude']:
            continue
        x, z = kid.place(float(r['latitude']), float(r['longitude']))
        k = key(r['prkplcenm'])
        if not (BOX[0] < x < BOX[1] and BOX[2] < z < BOX[3]) or (k, r['lnmadr']) in seen:
            continue
        seen.add((k, r['lnmadr']))
        f, u, i = FEE.get(k), USE.get(k), INFO.get(k)
        n = num(f['주차면수'] if f else '') or num(u['주차면수'] if u else '') or num(r['prkcmprt'])
        if r['parkingchrgeinfo'] == '무료' and not f:
            fee = 0
        elif f and num(f['기본주차요금']):
            fee = [num(f[c]) for c in ('기본주차시간', '기본주차요금', '추가단위시간', '추가단위요금', '일일최대주차요금', '월정기권요금', '무료주차시간')]
        elif num(r['basiccharge']) and num(r['addunittime']):
            fee = [num(r[c]) for c in ('basictime', 'basiccharge', 'addunittime', 'addunitcharge', 'daycmmtkt', 'monthcmmtkt')] + [0]
        else:
            fee = None
        o = f or (i if fee else None)
        o = [o['평일운영시작시간'][:5], o['평일운영종료시간'][:5]] if o and re.match(r'\d\d:\d\d', o['평일운영시작시간']) else 0
        out.append([r['prkplcenm'].replace('여성보육비젼', '여성보육비전'), x, z, a, n, int(r['prkplcetype'] == '노상'), fee, o, r['phonenumber'], r['institutionnm'].replace('경기도 ', ''), 0])
    out.sort(key=lambda p: (p[2], p[1]))
    for n, la, lo, a, L in STATION:
        out.append([n, *kid.place(la, lo), a, sum(q[2] for q in L), 0, None, 0, '', '', L])
    try:
        old = json.load(open(OUT, encoding='utf-8'))['s']
    except FileNotFoundError:
        old = []
    for p in out:
        print(p[0], p[4], '무료' if p[6] == 0 else p[6], p[7])
    gone = sorted({p[0] for p in old} - {p[0] for p in out})
    print(len(out), '곳. 새로', sorted({p[0] for p in out} - {p[0] for p in old}), '빠진 곳', gone)
    if len(out) < 20 or len(gone) > 5 or any(p[4] < 1 for p in out):   # 정부 파일이 일부만 온 때는 지난 자료를 그대로
        print('곳 수가 이상해 지난 자료를 그대로 둠')
        return MISS
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'at': at, 's': out}, f, ensure_ascii=False, separators=(',', ':'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
