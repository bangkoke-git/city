#!/usr/bin/env python3
"""단지 기본 정보와 초등학교 통학구역 받아 오기 (날마다 한 번, GitHub Actions) → okjeong/info.json
{지도 이름표: {pk 주차 대수, ev [지상, 지하] 전기차 충전기, cc CCTV, el 승강기, heat 난방, use 사용승인일, bld 시공사, bus 버스 정류장까지 걸어서, tel 관리사무소 전화, fac [주민 시설, …], bc 건폐율(%, 건축물대장. K-apt에 없는 주차 대수·세대수·사용승인일도 건축물대장으로), n 세대수, rent 1=임대 단지(매매 신고가 있으면 뺌), pn 예정 세대수(입주 전, n이 생기면 사라짐), pm 예정 세대수에 덧붙일 말, pt [[전용㎡, 세대수(모르면 0)], …]·ph 난방·pg 1=같은 지구를 보고 적은 난방·pr 1=임대(plan_map.json의 ty·heat·hs·rent, 예상 관리비·인구에 씀), st [가까운 역, 직선 km(, 아직 안 열린 역이면 개통 예정 해)], st2 [그때 지금 탈 수 있는 가장 가까운 역, 직선 km], sc [초등학교, …], near 1=통학구역 경계 옆, pick 1=통학구역 자료에 없어 가까운 학교를 적음}}
- 기본 정보: 국토교통부 공동주택 기본 정보(K-apt). 단지코드는 fee_map.json, 인증키는 fee.py와 같음
- 통학구역: 한국교육시설안전원 초등학교통학구역(SHP, 해마다 3월·9월). 단지 자리는 지도(okjeong/index.html)의 바로가기 표에서 읽으므로 새 단지도 저절로 붙음
- 예정 세대수: plan_map.json. LH 단지는 더주택 화면의 숫자를 먼저 씀. K-apt에 그 단지가 올라오면 단지코드를 fee_map.json에 저절로 적음(기본 정보·관리비·시세가 그때부터 저절로 붙음)
- 오늘 이미 다 받았으면(day) 바로 끝냄. 통학구역 파일(35MB)은 새 파일이 나왔거나(zid) 지도에 새 이름이 생겼을 때만 받음. push나 손으로 돌리면(--full) 날짜와 상관없이 받음
- 자료에 없는 값은 칸을 아예 안 만듦(화면에서 빠짐). 받다가 실패하면 지난 값을 그대로 둠
기록(로그)은 누구나 볼 수 있으니 주소·인증키를 절대 찍지 말 것.
"""
import concurrent.futures as cf, csv, datetime, hashlib, http.cookiejar, io, json, math, os, random, re, sys, urllib.parse, urllib.request, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fee
from steady import MISS, report

OUT = 'okjeong/info.json'
NAMES = dict(re.findall(r'(\w+):["\']([^"\']+)', re.search(r'window\.__stn\s*=\s*\{[^}]*\}', open('okjeong/index.html', encoding='utf-8').read())[0]))   # 짓고 있는 7호선 두 역의 이름은 지도에 적힌 한 줄(window.__stn)에서만 정함
STATIONS = {'양주역': (-4330, 5539, 0), '덕계역': (-3219, 625, 0), '덕정역': (-2743, -2131, 0), '회천중앙역': (-2686, -778, 2030),   # 지도 화면 x, z(m), 개통 예정 해(문을 연 역은 0)
            NAMES['mid']: (-131, 189, 2031), NAMES['go']: (-957, 2300, 2029)}   # 짓고 있는 역(7호선 둘과 1호선 회천중앙역). 자리와 해는 지도 거주 점수(sims/live/block.html)의 ST와 똑같게 둘 것: 다르면 단지 창과 점수에 적힌 거리가 어긋남(2026-12-27). 문을 열면 해를 0으로
SKIP = re.compile(r'^.{1,4}역$|정류장|시청|지원센터|테크노밸리|산업단지|공원|마트|^회천중앙역 공사장$')   # 아파트가 아닌 이름표. 역 = 네 글자까지 + '역'만(지웰엘리움양주덕계역처럼 '역'으로 끝나는 아파트가 있음)
EDGE = {'힐스테이트 파티오포레 1단지', '힐스테이트 파티오포레 2단지', '힐스테이트 파티오포레 6단지', '라피아노 스위첸 양주옥정 1단지', '라피아노 스위첸 양주옥정 2단지', '범양마더빌 2단지'}   # 동이 통학구역 경계에서 20m 안(2026-12-23 동마다 재 봄)
num = fee.num
UNITS = {'A10021987': 420}   # 덕정 한국아파트: K-apt에는 1~4동(216세대)만 적혀 있음. 건축물대장의 8개 동을 더한 값(2026-12-24)
HOMES = 'https://the-housing.vercel.app/citizen/projects?id=PRJ-41630-0098&sido=metro'   # progress.py의 A22와 같은 화면(목록에 다른 LH 단지도 있음)
NEAR = {'제일풍경채 옥정': '옥빛초등학교'}   # 통학구역 자료에 없는 단지에 적을 가까운 학교(2026-12-23 사용자). 공식 자료가 생기면 저절로 그쪽을 씀


def lonlat(x, z):
    """지도 화면 m → 경위도. 국가 GIS건물통합정보의 단지 가운데와 맞춘 식(어긋남 가운데값 3m)"""
    return 127.093049132 + 1.13349948e-05 * x + 1.5142815e-07 * z, 37.824569705 + 1.07527562e-07 * x - 9.03342545e-06 * z


def spots():
    """{지도 이름표: 지도 화면 (x, z) m}"""
    s = open('okjeong/index.html', encoding='utf-8').read()
    m = re.search(r'\[\["[^"\]]+","[a-z0-9-]+",-?\d+,-?\d+,\d+', s)
    return {a[0]: (a[2], a[3]) for a in json.JSONDecoder().raw_decode(s, m.start())[0] if not SKIP.search(a[0])}


def places():
    return {n: lonlat(*p) for n, p in spots().items()}


def nearest(x, z):
    """가장 가까운 역 st = [이름, km] 또는 아직 안 열렸으면 [이름, km, 개통 예정 해]와, 지금 탈 수 있는 가장 가까운 역 st2"""
    d = sorted((math.hypot(x - a, z - b) / 1000, s, y) for s, (a, b, y) in STATIONS.items())
    row = lambda q: [q[1], round(q[0], 4)] + ([q[2]] if q[2] else [])   # 0.1m까지(1m로 줄여 적으면 두 번 반올림돼 점수 칸과 10m 어긋나는 곳이 생김). 화면이 점수 칸과 같은 규칙(10m 단위)으로 줄여 적음
    return {'st': row(d[0]), **({'st2': row(next(q for q in d if not q[2]))} if d[0][2] else {})}


def company(t):
    t = re.sub(r'\(?주\)|주식회사|㈜', '', t or '')
    return re.sub(r'\s*,\s*', ', ', t).strip()


def kapt(code):
    b = fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=code))
    WHERE[code] = where(code, b)
    ROAD[code] = road((b.get('doroJuso') or '').partition('양주시')[2])
    try:
        d = fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusDtlInfoV6', kaptCode=code))
    except fee.ApiError as e:   # 자세한 정보만 없는 단지가 있음
        print(code, '자세한 정보 못 받음', e)
        d = {}
    n, v, ok = UNITS.get(code) or int(num(b.get('hoCnt'))), {}, bool(d)
    if not n:
        return v, ok
    v['n'] = n
    v['rent'] = int(str(b.get('codeSaleNm') or '').strip() == '임대')   # 분양 형태(분양·임대·혼합). 두 점수의 순위에 '임대'라고 적음. 0은 main()이 지움
    pk = int(num(d.get('kaptdPcnt')) + num(d.get('kaptdPcntu')))   # 지상 + 지하. 두 칸을 바꿔 적은 단지가 있어 합만 씀
    if 0.3 <= pk / n <= 4:
        v['pk'] = pk
    ev = [int(num(d.get('groundElChargerCnt'))), int(num(d.get('undergroundElChargerCnt')))]
    if sum(ev):
        v['ev'] = ev
    if num(d.get('kaptdCccnt')) >= 10:   # 1대로 적힌 단지는 잘못 적은 것
        v['cc'] = int(num(d['kaptdCccnt']))
    care = [int(num(d.get(k))) for k in ('kaptMgrCnt', 'kaptdScnt', 'kaptdClcnt')]   # 관리·경비·청소하는 사람(2026-12-31 사용자). 아래보다 많거나 적은 단지는 잘못 적은 것이라 안 씀
    if care[0] and all(x <= max(6, n / 25) for x in care) and sum(care) >= n / 250:
        v['care'] = care
    dong, el, rider = num(b.get('kaptDongCnt')), int(num(d.get('kaptdEcnt'))), int(num(b.get('kaptdEcntp')))
    if rider >= dong and el >= 1.3 * rider:   # 같은 승강기를 승객용·비상용으로 두 번 센 단지
        el = rider
    if el >= dong:
        v['el'] = el
    for k, t in (('heat', b.get('codeHeatNm')), ('bld', company(b.get('kaptBcompany'))), ('use', b.get('kaptUsedate')), ('bus', d.get('kaptdWtimebus'))):
        t = str(t or '').strip()
        if t and t != b.get('kaptName'):
            v[k] = t
    tel = re.sub(r'\D', '', str(b.get('kaptTel') or ''))
    if re.fullmatch(r'0(2\d{7,8}|[3-7]\d{8,9})', tel) and not re.search(r'(\d)\1{6}', tel):   # 0000000처럼 채워 넣은 것은 뺌
        v['tel'] = re.sub(r'^(02|0\d\d)(\d{3,4})(\d{4})$', r'\1-\2-\3', tel)
    fac = [re.sub(r'\s+', ' ', t).strip(' .') for t in re.split(r'[,/·]', str(d.get('welfareFacility') or ''))]
    fac = list(dict.fromkeys(t for t in fac if t and t not in ('없음', '관리사무소', '기타')))
    if fac:
        v['fac'] = fac
    return v, ok


BOOK = {'라피아노 스위첸 양주옥정 1단지': ['11400', '890-1'], '라피아노 스위첸 양주옥정 3단지': ['11400', '891-1'], '월드메르디앙 라피네트 더테라스': ['11400', '880-1', '880-2', '880-3', '880-4', '880-5'],
        '센트럴휴티스': ['11600', '928-2'], '진산블루시엘': ['11600', '928-9']}   # K-apt에 없는 단지의 [법정동 번호, 땅 번호…]. K-apt에 올라오면 그쪽 값이 먼저

WHERE = {}   # 단지코드 → where(). kapt()가 채움(같은 자료를 두 번 묻지 않게)
ROAD = {}   # {단지코드: 길 이름과 번호}, 임대 종류를 LH 목록과 맞춤


def road(t):
    """주소에서 길 이름과 건물 번호만: '경기도 양주시 회천중앙로 282(덕계동)' → '회천중앙로282' """
    m = re.search(r'([가-힣]+\d*(?:로|길)(?:\d+번?길)?)\s*(\d+(?:-\d+)?)', t or '')
    return m.group(1) + m.group(2) if m else ''


def leases():
    """임대 종류: {길 이름과 번호: '국민임대' …}. 한국토지주택공사_전국 LH아파트 단지정보(공공데이터포털 15080989, 해마다 새로 올라옴). 새 LH 임대 단지는 다음 목록에 실리면 저절로 구분됨.
    민간 임대는 단지마다 종류를 알려 주는 공개 자료가 없어 rent_map.json에 한 줄씩(없으면 화면에 '임대'로만)"""
    pk = '15080989'
    ua = {'User-Agent': 'Mozilla/5.0', 'Referer': f'https://www.data.go.kr/data/{pk}/fileData.do'}
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    get = lambda u: o.open(urllib.request.Request(u, headers=ua), timeout=60).read()
    d = re.search(rf"fn_fileDataDown\('{pk}', '(uddi:[^']+)'", get(ua['Referer']).decode()).group(1)
    a = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', get('https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode({'publicDataPk': pk, 'publicDataDetailPk': d, 'atchFileId': '', 'fileDetailSn': '1'})).decode()).group(1)
    b = get(f'https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={a}&fileDetailSn=1')
    out = {}
    for r in csv.DictReader(io.StringIO(b.decode('utf-8-sig' if b[:3] == b'\xef\xbb\xbf' else 'cp949', 'replace'))):
        k = road((r.get('주소') or '').partition('양주시')[2]) if ' 양주시' in (r.get('주소') or '') and r.get('임대유형') == '건설임대' else ''
        t = [{'공공임대(10년)': '10년 공공임대', '공공임대(5년)': '5년 공공임대'}.get(q, q) for q in (r.get('주택유형') or '').split('+') if '임대' in q and q != '임대상가' or q == '행복주택']
        if k and t:
            out[k] = '·'.join(t)
    if len(out) < 15:
        raise ValueError('LH 단지 목록이 너무 적음')
    return out


def where(code, b):
    """단지코드, K-apt 기본 정보 → [법정동 번호, 땅 번호…]"""
    m, d = re.search(r'[동리]\s+(\d+(?:-\d+)?)(?:\s|$)', b.get('kaptAddr') or ''), str(b.get('bjdCode') or '')
    return [d[5:], *(fee.LOTS.get(code) or ([m.group(1)] if m and m.group(1) != '0' else []))]


def book(dong, *lots):
    """건축물대장: bc 건폐율(%, 단지 땅에서 건물이 덮은 넓이 = 건축면적 ÷ 대지면적. 거주 점수의 '조경 여유'), pk 주차 대수, n 세대수, use 사용승인일.
    총괄표제부(단지 전체)로, 없으면(한 동짜리 단지) 동마다 적힌 표제부를 더해서. 땅 번호가 여럿이면 모두 더함"""
    land = built = pk = n = 0
    use = ''
    for lot in lots:
        bun, _, ji = lot.partition('-')
        q = dict(sigunguCd=fee.SIGUNGU, bjdongCd=dong, platGbCd='0', bun=bun.zfill(4), ji=(ji or '0').zfill(4), numOfRows=100, pageNo=1)
        T = fee.items(fee.call('BldRgstHubService', 'getBrRecapTitleInfo', **q))
        x = max(T, key=lambda t: num(t.get('platArea')), default={})
        p, a, c, h = num(x.get('platArea')), num(x.get('archArea')), num(x.get('totPkngCnt')), num(x.get('hhldCnt'))
        a = a or p * num(x.get('bcRat')) / 100
        if not (p and a):   # 총괄표제부가 없거나 넓이 칸이 빈 단지
            S = fee.items(fee.call('BldRgstHubService', 'getBrTitleInfo', **q))
            T = T + S
            p, a, h = p or max((num(t.get('platArea')) for t in S), default=0), sum(num(t.get('archArea')) for t in S), h or sum(num(t.get('hhldCnt')) for t in S)
            c = c or sum(num(t.get(k)) for t in S for k in ('indrMechUtcnt', 'oudrMechUtcnt', 'indrAutoUtcnt', 'oudrAutoUtcnt'))
            p = p or (a / num(S[0].get('bcRat')) * 100 if len(S) == 1 and num(S[0].get('bcRat')) else 0)   # 한 동짜리인데 땅 넓이가 비면 적힌 건폐율로
        if p and a:
            land, built = land + p, built + a
        pk, n = pk + c, n + h
        use = max([use, *(re.sub(r'\D', '', str(t.get('useAprDay') or '')) for t in T)])
    r = built / land * 100 if land else 0
    return {**({'bc': round(r, 1)} if 3 <= r <= 80 else {}), **({'n': int(n)} if n else {}), **({'pk': int(pk)} if n and 0.3 <= pk / n <= 4 else {}), **({'use': use} if re.fullmatch(r'(19|20)\d{6}', use) else {})}


def zones(have):
    """[(학교들, 도형 고리들)], 기준일, 파일 번호. have와 파일 번호가 같으면 받지 않고 None. 좌표는 파일 그대로(중부원점 TM, m)"""
    import shapefile   # pop.py도 이 파일의 places()를 쓰므로 여기서만 부름
    ua = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.data.go.kr/data/15159265/fileData.do'}
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    get = lambda u: o.open(urllib.request.Request(u, headers=ua), timeout=120).read()
    pk = re.search(r"fn_fileDataDown\('15159265', '(uddi:[^']+)'", get(ua['Referer']).decode()).group(1)
    if pk == have:
        return None, '', pk
    q = {'publicDataPk': '15159265', 'publicDataDetailPk': pk, 'atchFileId': '', 'fileDetailSn': '1'}
    f = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', get('https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode(q)).decode()).group(1)
    z = zipfile.ZipFile(io.BytesIO(get(f'https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={f}&fileDetailSn=1')))
    p = {n[-3:].lower(): io.BytesIO(z.read(n)) for n in z.namelist()}
    r = shapefile.Reader(shp=p['shp'], shx=p['shx'], dbf=p['dbf'], encoding='cp949')
    out, date = [], ''
    for s in r.iterShapeRecords(bbox=[*tm(126.95, 37.70), *tm(127.17, 37.90)]):
        a, pts, cut = s.record.as_dict(), s.shape.points, [*s.shape.parts, len(s.shape.points)]
        names = [n + '초등학교' for n in re.sub(r'(공동)?통학구역$', '', a['HAKGUDO_NM']).split('초') if n]
        out.append((names, [pts[i:j] for i, j in zip(cut, cut[1:])]))
        date = max(date, str(a['BASE_DT']))
    if len(out) < 20:
        raise ValueError('통학구역이 너무 적음')
    return out, date, pk


def tm(lon, lat):
    """경위도 → 한국 중부원점 TM(GRS80, 원점 127°E 38°N, +200000/+600000)"""
    a, f, k = 6378137.0, 1 / 298.257222101, math.pi / 180
    e2 = f * (2 - f); ep = e2 / (1 - e2)

    def m(p):
        return a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * p - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * p) + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * p) - 35 * e2 ** 3 / 3072 * math.sin(6 * p))
    p, l = lat * k, (lon - 127) * k
    n, t, c, A = a / math.sqrt(1 - e2 * math.sin(p) ** 2), math.tan(p) ** 2, ep * math.cos(p) ** 2, l * math.cos(p)
    x = n * (A + (1 - t + c) * A ** 3 / 6)
    y = m(p) - m(38 * k) + n * math.tan(p) * (A * A / 2 + (5 - t + 9 * c + 4 * c * c) * A ** 4 / 24)
    return 200000 + x, 600000 + y


def inside(rings, x, y):
    c = False
    for r in rings:
        for (x1, y1), (x2, y2) in zip(r, r[1:]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
    return c


def homes(plan):
    """더주택(LH 공공주택 현황)에 적힌 세대수 {지도 이름표: 수}. 못 받으면 빈 값"""
    try:
        with urllib.request.urlopen(urllib.request.Request(HOMES, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as r:
            t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', r.read().decode('utf-8', 'replace')))
    except Exception as e:
        print('더주택 못 받음(적어 둔 예정 세대수를 씀)', type(e).__name__)
        return {}
    got = {k: re.search(re.escape(p['lh']) + r' 경기 양주시 ([\d,]+)호', t) for k, p in plan.items() if p.get('lh')}
    return {k: int(num(m[1])) for k, m in got.items() if m and num(m[1])}


def opened(plan, want):
    """입주해서 K-apt에 올라온 단지 {지도 이름표: 단지코드}. 이름에 정한 낱말이 다 있고 세대수가 1% 안으로 같은 곳이 하나뿐일 때만"""
    key = lambda t: re.sub(r'\s+', '', t)
    used, have, out = {w[0] for w in want.values()}, {key(n) for n in want}, {}
    todo = {k: p for k, p in plan.items() if p.get('n') and key(k) not in have}
    try:
        L = [r for r in fee.items(fee.call('AptListService4', 'getSigunguAptList4', sigunguCode=fee.SIGUNGU, numOfRows=1000, pageNo=1)) if r.get('kaptCode') not in used] if todo else []
        size = {}
        for k, p in todo.items():
            hit = []
            for r in L:
                c = r['kaptCode']
                if not all(w in key(r.get('kaptName') or '') for w in p['kapt']):
                    continue
                if c not in size:
                    size[c] = num(fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=c)).get('hoCnt'))
                if abs(size[c] - p['n']) <= p['n'] * 0.01:
                    hit.append(c)
            if len(hit) == 1:
                out[k] = hit[0]
    except fee.ApiError as e:
        print('새로 입주한 단지 찾기 실패(다음 차례에)', e)
    return {k: c for k, c in out.items() if list(out.values()).count(c) == 1}


def chargers(names):
    """충전기 대수는 한국환경공단에 등록된 것(ev.json, 지금 비었는지도 나오는 자료)이 있으면 그것으로 [지상, 지하]. K-apt는 관리사무소가 적어 늦을 때가 있음.
    단지 창의 '기본 정보'와 '지금 몇 대 비어 있음', 순위, 비교가 모두 같은 수를 쓰게(2026-12-29)"""
    try:
        got = {re.sub(r'\s+', '', s[1]): s[9] for s in json.load(open('okjeong/ev.json', encoding='utf-8'))['s'] if s[1]}
    except Exception:
        return
    for n, v in names.items():
        U = got.get(re.sub(r'\s+', '', n))
        if U and v:
            low = sum(len(u[3].split()) for u in U if u[2] < 0)
            v['ev'] = [sum(len(u[3].split()) for u in U) - low, low]


def main():
    try:
        cur = json.load(open(OUT, encoding='utf-8'))
    except Exception:
        cur = {'names': {}}
    day = fee.NOW.strftime('%Y%m%d')
    if '--full' not in sys.argv and cur.get('day') == day:
        print('오늘 이미 받음')
        return
    want = json.load(open(os.path.join(fee.HERE, 'fee_map.json'), encoding='utf-8'))
    key = lambda t: re.sub(r'\s+', '', t)
    plan = {k: p for k, p in json.load(open(os.path.join(fee.HERE, 'plan_map.json'), encoding='utf-8')).items() if k != '_'}
    for k, c in homes(plan).items():
        plan[k]['n'] = c
    up = fee.reachable()
    new_code = opened(plan, want) if up else {}
    if new_code:
        print('입주한 단지를 K-apt에서 찾음', new_code)
        want.update({k: [c] for k, c in new_code.items()})
        with open(os.path.join(fee.HERE, 'fee_map.json'), 'w', encoding='utf-8') as f:
            f.write('{\n' + ',\n'.join(f' {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}' for k, v in want.items()) + '\n}\n')
    at, pos = spots(), places()
    old, PLACE, SC = {key(k): v for k, v in cur['names'].items()}, {'st', 'st2', 'sc', 'near', 'pick'}, {'sc', 'near', 'pick'}
    new = {n: {} for n in {**{n: 0 for n in pos}, **{n: 0 for n in want if key(n) not in {key(p) for p in pos}}}}
    PLAN, plans = {'pn', 'pm', 'po', 'ph', 'pg', 'pt', 'pr'}, {key(k): p for k, p in plan.items()}
    code = {key(n): w[0] for n, w in want.items()}
    got, miss, lost, bad = {}, 0, False, set()
    if up:
        line = sorted(set(code.values()))
        random.shuffle(line)   # 뒤쪽 스무 곳쯤은 오류 코드 04로 빠지는 날이 있어(2026-12-27), 날마다 같은 단지가 빠지지 않게 차례를 섞음. 둘씩만 물으면 15분을 넘김
        with cf.ThreadPoolExecutor(3) as ex:
            jobs = {c: ex.submit(kapt, c) for c in line}
        for c, j in jobs.items():
            try:
                got[c], ok = j.result()
                miss += not ok
                bad |= set() if ok else {c}
            except fee.ApiError as e:
                miss += 1
                bad.add(c)
                print(c, '실패(지난 값 유지)', e)
    else:
        miss, lost = miss + 1, True
        print('정부 서버에 연결 안 됨 → 기본 정보는 지난 값 유지')
    lots, have = {key(k): v for k, v in BOOK.items()}, {key(n) for n in want if 'bc' in old.get(key(n), {})}   # 건축물대장은 안 바뀌므로 건폐율이 없는 단지만
    todo = {**{c: None for k, c in code.items() if got.get(c) and k not in have}, **{k: v for k, v in lots.items() if k not in code and 'bc' not in old.get(k, {})}} if up else {}
    with cf.ThreadPoolExecutor(3) as ex:
        for c, j in {c: ex.submit(book, *(w or WHERE[c])) for c, w in todo.items()}.items():
            try:
                r = j.result()
                print('건축물대장', c, r)
                got[c] = {**r, **got.get(c, {})}   # K-apt에 있는 값이 먼저
            except fee.ApiError as e:   # 다음 차례에 다시
                print('건축물대장', c, '못 받음', e)
    try:
        zs, date, zid = zones(None if any(key(n) not in old or (key(n) in code and 'sc' not in old[key(n)]) for n in pos) else cur.get('zid'))   # 새 단지, 또는 지난번에 통학구역을 못 받아 학교가 빈 아파트가 있으면 다시 받음
        date = date or cur['zone']
    except Exception as e:
        print('통학구역 못 받음(지난 값 유지)', type(e).__name__)
        zs, date, zid = None, cur.get('zone', ''), cur.get('zid', '')
        miss, lost = miss + 1, True
    try:
        sold = {key(k) for k, r in json.load(open('okjeong/deal.json', encoding='utf-8'))['rank'].items() if r[0][0][2]}   # 1년 동안 매매 신고가 있던 단지
    except Exception:
        sold = set()
    kinds = json.load(open(os.path.join(fee.HERE, 'rent_map.json'), encoding='utf-8'))
    try:
        lh = leases()
    except Exception as e:   # 지난 종류를 그대로
        print('LH 임대 단지 목록 못 받음', type(e).__name__)
        lh = {}
    for n, v in new.items():
        o = old.get(key(n), {})
        g = got.get(code.get(key(n), key(n)))
        v.update({**{k: x for k, x in o.items() if k not in PLACE and k not in PLAN}, **(g or {})})   # 이번에 빠진 칸은 지난 값
        if not v.get('rent') or key(n) in sold:   # 분양으로 바뀐 단지는 K-apt가 늦게 고칠 수 있어 매매 신고가 있으면 임대가 아님
            v.pop('rent', None)
            v.pop('rk', None)
        p = plans.get(key(n), {})
        if p.get('n') and not v.get('n'):
            v['pn'] = p['n']
            if p.get('m'):
                v['pm'] = p['m']
            if p.get('of'):   # 한 단지 안의 오피스텔(아파트 세대수와 따로): {n 실, b 동, s 전용㎡, r 방}
                v['po'] = p['of']
        if p.get('ty'):   # 예상 관리비·인구(지도 near/block.html의 est). 입주한 뒤에도 실제 자료가 나올 때까지 쓰므로 세대수와 상관없이 남김
            v['pt'] = p['ty']
            v.update({a: p[b] for a, b in (('ph', 'heat'), ('pg', 'hs'), ('pr', 'rent')) if p.get(b)})
        if v.get('rent') or v.get('pr'):   # 임대 종류(국민임대, 행복주택, 민간임대 …)
            rk = kinds['names'].get(n) or lh.get(ROAD.get(code.get(key(n), ''), '')) or o.get('rk')
            if rk:
                v['rk'] = rk
        if n not in pos:
            continue
        lon, lat = pos[n]
        v.update(nearest(*at[n]))
        if zs is None:
            v.update({k: x for k, x in o.items() if k in SC})
            continue
        sc = sorted({q for names, rings in zs if inside(rings, *tm(lon, lat)) for q in names})
        if sc:
            v['sc'] = sc
            if n in EDGE:
                v['near'] = 1
        else:
            print('통학구역 자료에 없는 자리', n)
            if n in NEAR:
                v['sc'], v['pick'] = [NEAR[n]], 1
    chargers(new)
    mid = {k: v for k, v in json.load(open(os.path.join(fee.HERE, 'mid_map.json'), encoding='utf-8')).items() if k != '_'}   # 중학군: 배정 초등학교로 지원할 수 있는 중학교를 찾음(지도의 단지 창·학교 창, page.py)
    head = {'zone': date, 'zid': zid, 'day': cur.get('day', '') if miss else day, 'v': cur.get('v', '') if lost else hashlib.sha1(open(__file__, 'rb').read()).hexdigest()[:8], 'mid': mid, 'rk': {k: t for k, t in kinds['mean'].items() if any(k in (v.get('rk') or '').split('·') for v in new.values())}}   # 하나라도 못 받았으면 다음 차례에 다시. v = 받는 코드의 지문: 받는 법을 고쳐서 달라진 값을 '바뀐 점수'로 세지 않게(score_log.js)
    new = {**head, 'names': {n: v for n, v in new.items() if v}}
    print(json.dumps(new, ensure_ascii=False))
    print('채워진 칸', {k: sum(k in v for v in got.values()) for k in ('n', 'pk', 'heat', 'tel', 'fac', 'bc')}, '/', len(got), '단지')
    if new != cur:
        with open(OUT, 'w', encoding='utf-8') as f:
            f.write(json.dumps(head, ensure_ascii=False)[:-1] + ', "names": {\n' + ',\n'.join(f' {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}' for k, v in new['names'].items()) + '\n}}\n')
        print('바뀜', len(new['names']), '곳')
    if up:
        report(n for n, w in want.items() if w[0] in bad)
    return MISS if lost or sum(c in got for c in set(code.values())) < len(set(code.values())) / 2 else 0   # 몇 곳만 빠진 것은 흔한 일이라 다음 차례에


if __name__ == '__main__':
    sys.exit(main())
