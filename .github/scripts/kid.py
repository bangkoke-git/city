"""'아이와 살기'(kid/block.html)의 자료 okjeong/kid.json을 새로 받음(kid.yml이 날마다 새벽에). 하나가 안 받아지면 그 칸만 옛 자료를 그대로 둠.
kid.json = {at: {h·k·c·d: 언제 자료인지}, v: {a·s…: 받은 코드의 지문. 받는 법을 고쳐서 달라진 값을 '바뀐 점수'로 세지 않게(score_log.js)},
  h 소아과: [[이름, 전화, x, z, 건물, 주소, [월~일·공휴일 '0900-1800' 또는 ''], 달빛어린이병원 1/0, 이름에 소아·어린이가 들었는지 1/0]],
  k 유치원 · c 어린이집 · d 돌봄센터: [[이름, 전화, x, z, 건물, 갈래, 정원, 다니는 아이(모르면 null)]],
  a 학원: [[이름, '', x, z, 건물, 교과·예체능, null, null, 과목]],
  s 생활 가게(거주 점수, live/block.html): [[이름, 갈래, x, z]], 갈래 = m 마트·슈퍼 / d 병원·의원 / p 약국 / f 카페. 소상공인 상가 자료(DATA_GO_KR_KEY)에서 학원 자리를 찾을 때 함께 뽑음}
x, z = 지도 화면 m(자리를 모르면 null). 건물 = [가운데 x, z, 가로 반, 세로 반, 돈 각, 높이, 볼 방향 th, 볼 높이 ph], 지도에 없는 건물이면 0.
병원 건물은 kid_bld.json(지도에 지어진 상가)에서 찾음. 유치원·어린이집은 이름이 같으면 앞 자료의 자리를 그대로 씀(단지 안 건물까지 맞춰 둔 것).
병원 = 국립중앙의료원(DATA_GO_KR_KEY), 유치원 = 유치원알리미(KINDER_KEY), 어린이집 = 어린이집정보공개포털(CHILDCARE_KEY), 학원 = 나이스(NEIS_KEY, 주소만 있어서 자리는 소상공인 상가 자료 DATA_GO_KR_KEY로 찾음). 인증키는 찍지 않음. 돌봄센터는 저절로 받을 곳이 없어 손으로 적음"""
import concurrent.futures, collections, datetime, hashlib, json, math, os, re, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

import aca, aca_fee
from steady import MISS
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../okjeong/kid.json'); BLD = os.path.join(HERE, 'kid_bld.json')
PED = re.compile('소아|아동|어린이|키즈'); TODAY = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).strftime('%Y%m%d')
BOX = (-4900, 1500, -2900, 6200)   # 지도가 있는 범위(x, x, z, z)


class No(Exception):
    pass


def call(url, env, name, read, tries=7, wait=40, rest=15, **q):
    k = urllib.parse.unquote(os.environ.get(env, '')).strip(); err = ''
    if not k:
        raise No('인증키가 아직 없음')
    u = url + '?' + urllib.parse.urlencode({name: k, **q})   # 인증키가 맨 앞이어야 함(어린이집 서버는 차례가 바뀌면 '필수 값 누락'이라고 답함)
    for n in range(tries):   # 정부 서버가 잠깐씩 연결이 안 되는 때가 있어 쉬었다가 다시(모두 6분쯤)
        time.sleep(n * rest)
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=wait) as r:
                return read(r.read())
        except No as e:
            err = str(e)
        except urllib.error.HTTPError as e:
            err = f'HTTP {e.code}'
        except Exception as e:   # 주소에 인증키가 들어 있으므로 오류 글은 종류만 적음
            err = type(e).__name__
        print(f'  {n + 1}번째 {err}', flush=True)
    raise No(err)


def rows(tag, code=None, ok='00'):
    def read(b):
        t = ET.fromstring(b)
        if code and t.findtext('.//' + code) != ok:
            raise No('응답 ' + str(t.findtext('.//' + code)))
        L = [{(c.tag.lower() if tag == 'item' and not code else c.tag): (c.text or '').strip() for c in i} for i in t.iter(tag)]
        if not L:   # 비었으면 서버가 보낸 안내 글을 보임(인증키는 가림)
            m = ' '.join(x.strip() for x in t.itertext() if x.strip())[:200]
            for e in ('DATA_GO_KR_KEY', 'CHILDCARE_KEY'):
                k = os.environ.get(e, '').strip(); m = m.replace(k, '***') if k else m
            raise No('빈 응답 ' + m)
        return L
    return read


def place(lat, lon):   # 경위도 → 지도 화면 m (info.py의 식을 거꾸로)
    a, b, c, d = 1.13349948e-05, 1.5142815e-07, 1.07527562e-07, -9.03342545e-06; p, q = lon - 127.093049132, lat - 37.824569705; D = a * d - b * c
    return round((p * d - b * q) / D), round((a * q - c * p) / D)


inside = lambda x, z: BOX[0] < x < BOX[1] and BOX[2] < z < BOX[3]


def gap(b, x, z):   # 건물 네모까지 거리 m
    c, s = math.cos(b[4]), math.sin(b[4]); u, v = (x - b[0]) * c + (z - b[1]) * s, -(x - b[0]) * s + (z - b[1]) * c
    return math.hypot(max(0, abs(u) - b[2]), max(0, abs(v) - b[3]))


def near(bld, x, z, m=20):
    b = min(bld, key=lambda b: gap(b, x, z), default=None)
    return b if b and gap(b, x, z) <= m else 0


def hospital(old, bld):
    url = 'https://apis.data.go.kr/B552657/HsptlAsembySearchService/'; q = dict(Q0='경기도', Q1='양주시', numOfRows='500', pageNo='1')
    get = lambda op, **o: [i for i in call(url + op, 'DATA_GO_KR_KEY', 'serviceKey', rows('item', 'resultCode'), **q, **o) if i.get('dutyAddr', '').startswith('경기도 양주시') and i.get('wgs84Lat') and i.get('wgs84Lon')]   # '양주시'로 찾으면 남양주시도 나옴
    return hosp(get('getHsptlMdcncListInfoInqire', QD='D002'), get('getBabyListInfoInqire'), bld, addr())


# ----- 지도의 병원 이름표와 창(okjeong/hosp.json, 지도는 sch/block.html) -----
# {hol: [쉬는 날], h: {이름: {at 받은 날, tel, addr, h [월~일·공휴일], er 응급실 운영 1/0(모르면 null), en 응급의료기관 갈래, et 응급실 전화, h24 병원이 '24시간 응급진료'라고 적어 냈는지 1/0, moon 달빛어린이병원으로 지정됐는지 1/0, d [진료과목 = 병원이 신고한 목록이라 그 과 전문의가 없을 수 있음],
#   아래는 심평원(hira) 자료, 없는 것은 칸이 없음: sat 받은 날, sp [[과, 전문의 수]], lun [평일, 토 점심시간 '1230-1330' 또는 ''], park [대수, 안내 글], eq [검사 장비], bed 입원 병상 수}}}
HOSP = {'양주예쓰병원': '양주예쓰병원', '드림365소아청소년과': '드림365소아청소년과의원', '더플러스24의원': '더플러스24의원'}   # 지도 이름표: 정부 자료의 이름. 새 병원은 여기에 한 줄 + 지도에 같은 이름의 이름표(SD.tag)
HOUT = 'okjeong/hosp.json'
KOUT = 'okjeong/kinder.json'
DOUT = 'okjeong/daycare.json'
HU = 'https://apis.data.go.kr/B552657/HsptlAsembySearchService/'


def holiday():   # 올해와 내년의 공휴일(대체공휴일 포함). '지금 열었는지'에 씀. 달력 꾸러미를 못 받으면 지난 것을 그대로
    try:
        import subprocess
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--target', '/tmp/hol', 'holidays'], check=True, timeout=120, stdout=subprocess.DEVNULL, env={'PATH': os.environ['PATH'], 'HOME': os.environ.get('HOME', '/tmp')}); sys.path.insert(0, '/tmp/hol'); import holidays
        y = int(TODAY[:4]); return sorted(d.strftime('%Y%m%d') for d in holidays.country_holidays('KR', years=[y, y + 1]))
    except Exception as e:
        print('공휴일 달력을 못 받음:', type(e).__name__); return json.load(open(HOUT, encoding='utf-8'))['hol']


def detail(W):   # W = {지도 이름: 정부 자료의 이름}. 병원 하나씩 자세히: 응급실 운영(dutyEryn 1 = 함, 2 = 안 함)·응급실 전화·진료과목·요일별 진료 시간
    f = lambda v: v.zfill(4) if v and v.isdigit() else ''; out = {}
    moon = {i['hpid'] for i in call(HU + 'getBabyListInfoInqire', 'DATA_GO_KR_KEY', 'serviceKey', rows('item', 'resultCode'), Q0='경기도', Q1='양주시', numOfRows='500', pageNo='1')}
    for lab, n in W.items():
        L = [i for i in call(HU + 'getHsptlMdcncListInfoInqire', 'DATA_GO_KR_KEY', 'serviceKey', rows('item', 'resultCode'), Q0='경기도', Q1='양주시', QN=n, numOfRows='20', pageNo='1') if i.get('dutyName', '').replace(' ', '') == n and i.get('dutyAddr', '').startswith('경기도 양주시')]
        if len(L) != 1:
            raise No(f'{n} 이름으로 {len(L)}곳')
        i = {**L[0], **{k: v for k, v in call(HU + 'getHsptlBassInfoInqire', 'DATA_GO_KR_KEY', 'serviceKey', rows('item', 'resultCode'), HPID=L[0]['hpid'], numOfRows='1', pageNo='1')[0].items() if v}}
        er = {'1': 1, '2': 0}.get(i.get('dutyEryn', ''))
        out[lab] = dict(tel=i.get('dutyTel1', ''), addr=re.sub(r'\s+', ' ', i['dutyAddr'][8:]).strip(), h=[f'{s}-{e}' if s and e and s != e else '' for s, e in ((f(i.get(f'dutyTime{k}s', '')), f(i.get(f'dutyTime{k}c', ''))) for k in range(1, 9))], er=er, en=i.get('dutyEmclsName', ''), et=i.get('dutyTel3', '') if er else '', h24=int(bool(er and '24시간' in i.get('dutyEtc', ''))), moon=int(i['hpid'] in moon), d=[v.strip() for v in i.get('dgidIdName', '').split(',') if v.strip()])
    return out


HIRA = 'https://apis.data.go.kr/B551182/'   # 건강보험심사평가원(DATA_GO_KR_KEY): 병원정보서비스로 병원 번호(ykiho)를 찾고 의료기관별상세정보서비스로 자세히
EQ = [('MRI', 'MRI'), ('CT', 'CT'), ('초음파영상진단기', '초음파'), ('일반엑스선촬영장치', '엑스레이'), ('유방촬영장치', '유방촬영'), ('골밀도검사기', '골밀도'), ('혈액투석을위한인공신장기', '혈액투석')]   # [자료의 이름, 창에 적을 이름]. 여기 없는 장비는 안 적음


def hread(b):   # 자료가 0건인 것(빈 목록)과 못 받은 것을 나눔
    t = ET.fromstring(b); c = t.findtext('.//resultCode')
    if c != '00':
        raise No(f'응답 {c}')
    return [{x.tag: (x.text or '').strip() for x in i} for i in t.iter('item')]


TEST = os.environ.get('GITHUB_REF_NAME', 'main') != 'main'   # 시험 가지에서는 저장하지 않으므로 받은 것을 기록에 찍음(공개 자료)
SAT = ('sat', 'sp', 'lun', 'rcv', 'park', 'eq', 'bed', 'et2')   # 심평원에서 받는 칸
DOWN = []   # 심평원 서버가 안 받아 주는 컴퓨터면 병원마다 오래 기다리지 않게, 이어서 다섯 번 못 받으면 그날은 더 안 물어봄

POOL = lambda f, L: list(concurrent.futures.ThreadPoolExecutor(4).map(f, L))   # 첫 물음을 자주 끊는 서버라 하나씩이면 30분이 걸림(2026-12-27) → 넷씩 함께


def hget(op, **q):
    if len(DOWN) > 4:
        raise No('심평원 서버가 안 받아 줌')
    try:
        L = call(HIRA + op, 'DATA_GO_KR_KEY', 'serviceKey', hread, tries=5, rest=4, numOfRows='100', pageNo='1', **q)
    except No as e:
        DOWN.append(str(e)); raise
    DOWN.clear(); return L


def ykiho(n):   # 심평원의 병원 번호
    L = [i for i in hget('hospInfoServicev2/getHospBasisList', yadmNm=n) if i.get('yadmNm', '').replace(' ', '') == n and i.get('addr', '').startswith('경기도 양주시')]
    if len(L) != 1:
        raise No(f'심평원에서 {n} 이름으로 {len(L)}곳')
    return L[0]['ykiho']


doctors = lambda y: sorted(([i['dgsbjtCdNm'], int(i['dtlSdrCnt'])] for i in hget('MadmDtlInfoService2.8/getSpcSbjtSdrInfo2.8', ykiho=y) if num(i.get('dtlSdrCnt'))), key=lambda r: (-r[1], r[0]))


def when(v, noon=False):   # '12시30분~13시30분(목요일12시30분~13시30분)' → '1230-1330', '오후1시~2시' → '1300-1400'. 요일마다 다르거나 모르는 꼴이면 안 적음
    T = set(); one = r'(오전|오후|낮)?\s*(\d{1,2})\s*[시:]\s*(?:(\d{1,2})\s*분?|(반))?'
    for a, h, m, x, b, g, n, y in re.findall(one + r'\s*(?:부터)?\s*[~\-]\s*' + one, v or ''):
        s, e = (int(q) * 60 + (int(w) if w else 30 if z else 0) + (720 if int(q) < 12 and (c == '오후' or noon and not c and int(q) < 7) else 0) for c, q, w, z in ((a, h, m, x), (b, g, n, y)))
        e += 720 if e <= s and not b and e < 720 else 0; T.add((s, e))
    s, e = T.pop() if len(T) == 1 else (0, 0)
    return f'{s // 60:02d}{s % 60:02d}-{e // 60:02d}{e % 60:02d}' if 0 < s < e <= 1440 and (not noon or 660 <= s and e <= 960) else ''


def hira(n):   # 병원 하나의 전문의 수·점심시간·주차·검사 장비·병상 수. 값이 있는 것만
    y = ykiho(n); of = lambda op: hget('MadmDtlInfoService2.8/' + op, ykiho=y); one = lambda R: R[0] if R else {}
    d, e, out = one(of('getDtlInfo2.8')), one(of('getEqpInfo2.8')), {'sat': TODAY}
    out['sp'] = doctors(y)

    for k, t in (('lun', 'lunch'), ('rcv', 'rcv')):   # [평일, 토요일] 점심시간, 접수 시간
        v = [when(d.get(t + 'Week'), k == 'lun'), when(d.get(t + 'Sat'), k == 'lun')]
        if any(v):
            out[k] = v
    if num(d.get('parkQty')):
        out['park'] = [num(d['parkQty']), re.sub(r'\s*,\s*', ', ', d.get('parkEtc', '')).replace(n, '병원').strip()]
    M = {i['oftCdNm']: num(i.get('oftCnt')) for i in of('getMedOftInfo2.8')}; eq = [t + (f' {M[k]}대' if t == '혈액투석' else '') for k, t in EQ if M.get(k)]
    if eq:
        out['eq'] = eq
    if num(e.get('permSbdCnt')):
        out['bed'] = num(e['permSbdCnt'])
    if d.get('emyNgtYn') == 'Y' and d.get('emyNgtTelNo1'):
        out['et2'] = d['emyNgtTelNo1']   # 응급실 바로 가는 전화
    return out


# ----- 소아과(2026-12-27 사용자 "소아과도 모두 찾아서 표기"). 새로 문을 열거나 닫으면 저절로 더해지고 빠짐 -----
# 소아과 = 이름에 소아·어린이가 든 곳 + 소아청소년과 전문의가 있는 곳(심평원). 그 병원 칸에 ped 1, p [x, z], b 건물(kid.json과 같은 여덟 숫자, 없으면 0), fl 층, bn 건물 이름, ph 가까운 약국 [[이름, 전화, 거리 m, [월~일·공휴일]]]을 더함
PED_AT = {'더트라움소아청소년과의원': [-3303, 547, 22, 20, 0.45, 21, 0, 0.7], '민소아청소년과의원': [1080, 3170, 38, 14, 0.27, 21, 0, 0.7]}   # kid_bld.json에 없는 건물(공식 건물 자료로 잼): 센트럴휴티스 상가, 양주자이프라자
short = lambda n: re.sub(r'(?<=소아청소년과)의원$', '', n)   # 지도에 적을 이름


fresh = lambda d: bool(d) and (datetime.date.fromisoformat(f'{TODAY[:4]}-{TODAY[4:6]}-{TODAY[6:]}') - datetime.date.fromisoformat(f'{d[:4]}-{d[4:6]}-{d[6:]}')).days < 7   # 심평원 자료는 천천히 바뀌고 서버가 자주 끊으므로 병원마다 7일에 한 번만 다시 물음


def peds(rows_h, old, nop):   # nop = {소아과 전문의가 없던 병원: 물어본 날}   # rows_h = kid.json의 h(소아청소년과를 본다고 신고한 병원 모두) → {지도 이름: 줄}
    def is_ped(r):
        n = r[0].replace(' ', '')
        if r[8] or r[7]:
            return True
        was = old.get(short(n), {})
        if fresh(nop.get(n)) or was.get('ped') and fresh(was.get('sat')):
            return was.get('ped')
        try:
            if any(k == '소아청소년과' for k, _ in doctors(ykiho(n))):
                nop.pop(n, None); return True
            nop[n] = TODAY; return False
        except No as e:   # 못 물어봤으면 어제 있던 곳만 그대로
            print(f'  {n}: {e}'); return was.get('ped')
    L = {short(r[0].replace(' ', '')): r for r, y in zip(rows_h, POOL(is_ped, rows_h)) if y}
    was = [n for n, v in old.items() if v.get('ped')]
    if len(L) < max(3, len(was) * .7):
        raise No(f'소아과가 갑자기 줄어 적지 않음({len(L)}곳)')
    return L


def pharmacy(shops):   # 약국 [이름, 전화, x, z, 시간]. 국립중앙의료원 약국 자료가 안 열리면 상가 자료의 이름과 자리만
    f = lambda v: v.zfill(4) if v and v.isdigit() else ''
    try:
        L = call('https://apis.data.go.kr/B552657/ErmctInsttInfoInqireService/getParmacyListInfoInqire', 'DATA_GO_KR_KEY', 'serviceKey', rows('item', 'resultCode'), tries=3, Q0='경기도', Q1='양주시', numOfRows='500', pageNo='1')
        L = [i for i in L if i.get('dutyAddr', '').startswith('경기도 양주시') and i.get('wgs84Lat') and i.get('wgs84Lon')]
        return [[i['dutyName'], aca.tel(i.get('dutyTel1', '')), *place(*map(float, (addr().get(way(i['dutyAddr'])) or (i['wgs84Lat'], i['wgs84Lon'])))), [f'{s}-{e}' if s and e and s != e else '' for s, e in ((f(i.get(f'dutyTime{k}s', '')), f(i.get(f'dutyTime{k}c', ''))) for k in range(1, 9))]] for i in L]
    except No as e:
        print('약국 시간:', e, '→ 이름과 자리만'); return [[n, '', x, z, []] for n, k, x, z in shops if k == 'p']


def hospitals(D):   # D = kid.json. 병원 창 자료 모두. 심평원만 못 받으면 그 칸은 앞 자료를 그대로 → (자료, 모두 받았는지)
    F = json.load(open(HOUT, encoding='utf-8')); old, ok, out, nop = F['h'], True, {}, F.get('np', {}); K = peds(D['h'], old, nop); W = {**HOSP, **{n: r[0].replace(' ', '') for n, r in K.items()}}; PH = pharmacy(D['s'])
    print(f'소아과 {len(K)}곳, 약국 {len(PH)}곳', flush=True)
    def ask(n):
        if 'sp' in old.get(n, {}) and fresh(old[n].get('sat')):
            return {k: old[n][k] for k in SAT if k in old[n]}
        try:
            v = hira(W[n])
            if TEST:
                print('HIRA', n, json.dumps(v, ensure_ascii=False), flush=True)
            return v
        except No as e:
            return e
    V = detail(W); MORE = dict(zip(V, POOL(ask, V)))
    for n, v in V.items():
        if n in K:
            r = K[n]; b = r[4] or PED_AT.get(W[n], 0); x, z = (b[0], b[1]) if W[n] in PED_AT else r[2:4]; u, bn = aca.room(r[5].split(' ', 2)[2] if len(r[5].split(' ', 2)) > 2 else ''); fl = aca.floor(u, bn, b[5] if b else 0)
            m = re.match(r'(?:\S+동[.,]\s*)?(\S.*?)\s*(\d{1,2})층', bn)   # '덕정동.두리테크 4층 403호'처럼 건물 이름 칸에 층까지 적힌 곳
            if m:
                bn, fl = m.group(1), fl or int(m.group(2))
                v['addr'] = re.sub(r' \((\S+동), \(\1[.,]\s*(.+)\)\)$', r', \2 (\1)', v['addr'])
            v.update(ped=1, p=[x, z], b=b, fl=fl if isinstance(fl, list) else [fl] if fl else [], bn=bn, ph=[[q[0], q[1], round(math.dist((x, z), q[2:4])), q[4]] for q in sorted(PH, key=lambda q: math.dist((x, z), q[2:4]))[:3] if math.dist((x, z), q[2:4]) <= 500])
        more = MORE[n]
        if isinstance(more, No):
            print(f'병원 창 {n}: 심평원 {more} → 전문의 수 등은 앞 자료를 그대로 둠'); ok = False
            more = {k: old[n][k] for k in SAT if k in old.get(n, {})}
        out[n] = {'at': TODAY, **v, **more}
    return out, ok, nop


def hosp(ped, baby, bld, A={}):
    f = lambda v: v.zfill(4) if v and v.isdigit() else ''
    hours = lambda i: [f'{s}-{e}' if s and e and s != e else '' for s, e in ((f(i.get(f'dutyTime{k}s', '')), f(i.get(f'dutyTime{k}c', ''))) for k in range(1, 9))]
    night = {i['hpid'] for i in baby}; L = list({i['hpid']: i for i in [*baby, *ped]}.values()); out = []
    road = lambda i: (lambda m: (m.group(1), int(m.group(2))) if m else None)(re.search(r'(\S*(?:로|길)) (\d+)', i['dutyAddr'][8:])); at = {i['hpid']: place(*map(float, A.get(way(i['dutyAddr'])) or (i['wgs84Lat'], i['wgs84Lon']))) for i in L}   # 상가 자료에 같은 주소가 있으면 그 자리(더 정확함)
    fix = {}
    for i in L:   # 자료의 좌표가 엉뚱한 곳(몇 km)인 병원이 있음 → 같은 길에서 번지가 가까운 이웃 둘 이상과 멀리 떨어졌으면 이웃 자리로
        r = road(i); N = sorted((abs(road(j)[1] - r[1]), at[j['hpid']]) for j in L if j is not i and road(j) and r and road(j)[0] == r[0] and abs(road(j)[1] - r[1]) <= 30)
        if way(i['dutyAddr']) not in A and len(N) > 1 and sum(math.dist(p, at[i['hpid']]) > 700 for _, p in N) > len(N) / 2:
            fix[i['hpid']] = (N[0][1], N[0][0] == 0)
    for i in L:
        (x, z), same = fix.get(i['hpid'], (at[i['hpid']], True)); n = i['dutyName']
        if inside(x, z):
            out.append([n, i.get('dutyTel1', ''), x, z, near(bld, x, z) if same else 0, re.sub(r'\s+', ' ', i['dutyAddr'][8:]).strip(), hours(i), int(i['hpid'] in night), int(bool(PED.search(n)) or i['hpid'] in night)])
    return sorted(out, key=lambda r: (-r[7], -r[8], r[0])), TODAY


# ----- 병원·약국(okjeong/clinic.json, 2026-12-29 사용자 "병원·약국" 한눈에 보기. 지도는 sims/clin/block.html). 새로 문을 열거나 닫으면 저절로 -----
# {at, c: [[이름, 종류 글자들(p 약국, n 내과, e 이비인후과, t 치과), 전화, x, z, 건물 높이, 주소, [월~일·공휴일 '0900-1800' 또는 '']]]}. 소아과는 hosp.json, 응급실은 er.json에 따로
# 종류 = 이름에 그 과가 있거나, 이름에 다른 과가 없는 의원·병원이 그 과를 본다고 신고한 곳(이름이 '정형외과'인데 내과도 신고한 곳이 많아서)
COUT, SOUT = 'okjeong/clinic.json', 'okjeong/shop.json'
CKIND = {'n': ('내과', {'QD': 'D001'}), 'e': ('이비인후과', {'QD': 'D013'}), 't': ('치과', {'QZ': 'N'}, {'QZ': 'M'})}   # 치과는 과 번호로는 하나도 안 나와서 기관 종류(치과의원, 치과병원)로 받음
OTHER = re.compile('내과|소아|어린이|아동|외과|안과|피부|산부인|여성|비뇨|이비인후|정신|마음|재활|통증|신경|성형|치과|영상|한의|한방|요양|투석|항문|유외|맘|여의')
GENERAL = re.compile('의원|병원|클리닉')


def clinics(bld):
    q = dict(Q0='경기도', Q1='양주시', numOfRows='500', pageNo='1'); ok = lambda i: i.get('dutyAddr', '').startswith('경기도 양주시') and i.get('wgs84Lat') and i.get('wgs84Lon') and i.get('hpid'); M = {}; see = {}
    def add(k, L):
        for r in hosp(L, [], bld, addr())[0]:
            e = M.setdefault((r[0], r[5]), [r[0], '', aca.tel(r[1]), round(r[2]), round(r[3]), round(r[4][5]) if r[4] else 0, r[5], r[6]]); e[1] += k
    for k, (word, *ask) in CKIND.items():
        A = [i for g in ask for i in call(HU + 'getHsptlMdcncListInfoInqire', 'DATA_GO_KR_KEY', 'serviceKey', rows('item', 'resultCode'), **q, **g) if ok(i)]
        L = [i for i in A if word in i['dutyName'] or k == 't' or not OTHER.search(i['dutyName']) and GENERAL.search(i['dutyName'])]
        see[word] = [len(A), len(L), sorted(i['dutyName'] for i in A if i not in L)]; add(k, L)
    P = [i for i in call('https://apis.data.go.kr/B552657/ErmctInsttInfoInqireService/getParmacyListInfoInqire', 'DATA_GO_KR_KEY', 'serviceKey', rows('item', 'resultCode'), **q) if ok(i)]
    add('p', P); see['약국'] = len(P); C = sorted(M.values(), key=lambda r: (r[1], r[0])); n = {k: sum(k in r[1] for r in C) for k in 'pnet'}; print('병원·약국', n)
    if TEST:
        print('SEE', json.dumps(see, ensure_ascii=False)); print('CLINIC', json.dumps(C, ensure_ascii=False, separators=(',', ':')))
    was = json.load(open(COUT, encoding='utf-8'))['c'] if os.path.exists(COUT) else []
    for k in n:
        if n[k] < max(3, sum(k in r[1] for r in was) * .7):
            raise No(f'병원·약국이 갑자기 줄어 적지 않음({k} {n[k]}곳)')
    json.dump({'at': TODAY, 'c': C}, open(COUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


def keep(old, bld, L, at={}):   # [이름, 전화, 위도, 경도, 갈래, 정원, 현원] → kid.json 줄. at = {이름: (x, z)} 자료의 좌표가 틀린 곳
    base = lambda n: re.sub(r'^공립|\s', '', n)   # '공립 해밀어린이집' = '해밀어린이집'
    was = {base(r[0]): r for r in old}; out = []
    for n, tel, la, lo, t, c, u in L:
        try:
            x, z = place(float(la), float(lo)); b = near(bld, x, z)
        except ValueError:
            x = z = None; b = 0
        if n in at:
            x, z = at[n]; b = near(bld, x, z)
        elif base(n) in was:   # 자리와 건물은 손으로 맞춰 둔 것을 그대로
            _, _, x, z, b = was[base(n)][:5]
        if x is None or inside(x, z):
            out.append([n, tel, x, z, b, t, c, u])
    return sorted(out, key=lambda r: r[0])


num = lambda v: int(float(v)) if re.fullmatch(r'\d+(\.0+)?', str(v or '').strip()) else None


KMORE = ('schoolBus', 'afterSchoolPresent', 'teachersInfo', 'yearOfWork', 'schoolMeal', 'classArea', 'safetyEdu', 'building', 'lessonDay', 'environmentHygiene')   # 유치원 창과 순위에 더 쓰는 공시(2026-12-25 사용자)


def kmore(i, g):
    """kinder.json의 열한째 칸 [통학버스 대수, 방과후 아이, 방과후 시간, 선생님 수, 급식, 교실 수, 교실 넓이(㎡), 반 수, 특수반 수, [근속 1년 안, 1~2년, 2~4년, 4~6년, 6년 넘음]]. 자료가 없으면 None.
    선생님 = 보직·일반·특수 교사(원장·원감·영양·강사는 뺌). 근속은 이 유치원에서 일한 기간. 둘 중 큰 수를 씀(한쪽이 0으로 비어 있는 곳이 있음)"""
    v = lambda s, *K: None if s not in g else sum(num(re.sub(r'[^\d.]', '', str(g[s].get(k) or ''))) or 0 for k in K); C = [num(i.get(k)) or 0 for k in ('clcnt3', 'clcnt4', 'clcnt5', 'mixclcnt', 'shclcnt')]
    Y = [v('yearOfWork', k) or 0 for k in ('yy1_undr_thcnt', 'yy1_abv_yy2_undr_thcnt', 'yy2_abv_yy4_undr_thcnt', 'yy4_abv_yy6_undr_thcnt', 'yy6_abv_thcnt')]; T = max(v('teachersInfo', 'hdst_thcnt', 'asps_thcnt', 'gnrl_thcnt', 'spcn_thcnt') or 0, sum(Y))
    tm = [f'{int(a):02d}{b or "00"}' for a, b in re.findall(r'(\d{1,2})시\s*(?:(\d{2})분)?', (g.get('afterSchoolPresent') or {}).get('oper_time') or '')]; bus = g.get('schoolBus') or {}
    return [None if not bus.get('vhcl_oprn_yn') else v('schoolBus', 'opra_vhcnt') if bus['vhcl_oprn_yn'] == 'Y' else 0, v('afterSchoolPresent', 'inor_ptcn_kpcnt', 'pm_rrgn_ptcn_kpcnt'), '-'.join(tm) if len(tm) == 2 else '', T or None,
            (g.get('schoolMeal') or {}).get('mlsr_oprn_way_tp_cd') or '', v('classArea', 'crcnt') or None, v('classArea', 'clsrarea') or None, sum(C) or None, C[4], Y if sum(Y) else None]


def ksafe(g):
    """kinder.json의 열두째 칸(2026-12-26 사용자 "유치원에 더 추가할 정보") = 안전과 건물: [실내 CCTV, 실외 CCTV, 지은 해, 지상 층, 지하 층, [날짜 여덟: 대피 훈련, 소방 점검, 가스, 전기, 놀이터, 소독, 공기질, 미세먼지], [수업일수: 만 3세, 4세, 5세, 섞인 반, 특수반, 방과후]].
    안 했거나 안 적힌 것은 '' 또는 None(화면에서 그 줄을 뺌. '점검 안 함'처럼 보이지 않게)"""
    S, B, L, E = (g.get(k) or {} for k in KMORE[6:]); d = lambda q, k, yn=None: str(q.get(k) or '') if re.fullmatch(r'20\d\d[01]\d[0-3]\d', str(q.get(k) or '')) and (not yn or q.get(yn) == 'Y') else ''
    y = re.match(r'(19|20)\d\d', str(B.get('archyy') or '')); f = re.match(r'지상\s*(\d+)층\s*/\s*지하\s*(\d+)층', str(B.get('floorcnt') or '')); cc = S.get('cctv_ist_yn') == 'Y'
    return [num(S.get('cctv_ist_in')) if cc else None, num(S.get('cctv_ist_out')) if cc else None, int(y[0]) if y else None, int(f[1]) if f else None, int(f[2]) if f else None,
            [d(S, k + '_dt', k + '_yn') for k in ('fire_avd', 'fire_safe', 'gas_ck', 'elect_ck', 'plyg_ck')] + [d(E, k + '_dt') for k in ('fxtm_dsnf_chk', 'arql_chk', 'mdst_chk')], [num(L.get(k)) or 0 for k in ('ag3_lsn_dcnt', 'ag4_lsn_dcnt', 'ag5_lsn_dcnt', 'mix_age_lsn_dcnt', 'spcl_lsn_dcnt', 'afsc_pros_lsn_dcnt')]]


def kinder(old, bld):
    J = call('https://e-childschoolinfo.moe.go.kr/api/notice/basicInfo2.do', 'KINDER_KEY', 'key', json.loads, sidoCode='41', sggCode='41630', pageCnt='200', currentPage='1')
    L = J.get('kinderInfo') or []
    if '--raw' in sys.argv:
        print({k: v for k, v in J.items() if k != 'kinderInfo'}); print(len(L), sorted(L[0]) if L else ''); print(json.dumps([[i.get(k) for k in ('kindername', 'establish', 'telno', 'addr', 'prmstfcnt', 'ppcnt3', 'ppcnt4', 'ppcnt5', 'mixppcnt', 'shppcnt', 'lttdcdnt', 'lngtcdnt', 'opertime', 'pbnttmng')] for i in L], ensure_ascii=False))
    T = lambda i: '초등학교 병설' if '병설' in i.get('establish', '') else '공립 단설' if '공립' in i.get('establish', '') or '단설' in i.get('establish', '') else '사립'
    out = keep(old, bld, [(re.sub(r'\s', '', i['kindername']).replace('초등학교병설', '초 병설'), i.get('telno') or '', i.get('lttdcdnt'), i.get('lngtcdnt'), T(i), num(i.get('prmstfcnt')), sum(num(i.get(k)) or 0 for k in ('ppcnt3', 'ppcnt4', 'ppcnt5', 'mixppcnt', 'shppcnt'))) for i in L])
    # 유치원 창(지도의 노란 이름표, sims/fac/block.html): kid.json은 커서 처음에 안 받으므로 작은 파일을 따로
    A = {re.sub(r'^공립|\s', '', re.sub(r'\s', '', i['kindername']).replace('초등학교병설', '초 병설')): i for i in L}; T2 = lambda s: re.sub(r'\s+', ' ', s or '').strip(); K = []; X = {}
    was = {k[0]: k for k in json.load(open(KOUT, encoding='utf-8'))['k']} if os.path.exists(KOUT) else {}; bad = set(); prev = lambda n, j: (was.get(n) or [])[j] if len(was.get(n) or []) > j else None
    for j, s in enumerate(KMORE):
        try:
            for q in call(f'https://e-childschoolinfo.moe.go.kr/api/notice/{s}.do', 'KINDER_KEY', 'key', json.loads, tries=3, sidoCode='41', sggCode='41630', pageCnt='200', currentPage='1').get('kinderInfo') or []: X.setdefault(q.get('kindercode') or q.get('kindername'), {})[s] = q
        except No as e:   # 못 받은 묶음(10 = 아이·선생님, 11 = 안전·건물)만 앞의 것을 그대로 둠
            print('유치원 더 자세한 자료는 앞의 것을 그대로', s, e); bad.add(10 if j < 6 else 11)
    for r in out:
        i = A.get(re.sub(r'^공립|\s', '', r[0]))
        if i and r[2] is not None:
            tm = [f'{int(a):02d}{b or "00"}' for a, b in re.findall(r'(\d{1,2})시\s*(?:(\d{2})분)?', i.get('opertime') or '')]; g = X.get(i.get('kindercode')) or X.get(i.get('kindername')) or {}
            K.append([r[0], r[5], r[1], T2(i.get('addr')), r[6], [num(i.get(k)) or 0 for k in ('ppcnt3', 'ppcnt4', 'ppcnt5', 'mixppcnt', 'shppcnt')], '-'.join(tm) if len(tm) == 2 else '', round(r[2]), round(r[3]), round(r[4][5]) if r[4] else 0, prev(r[0], 10) if 10 in bad else kmore(i, g), prev(r[0], 11) if 11 in bad else ksafe(g)])
    if len(K) >= 20:
        json.dump({'at': max((str(i.get('pbnttmng') or '') for i in L), default=''), 'k': K}, open(KOUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(f'유치원 창 {len(K)}곳')
    return out, max((str(i.get('pbnttmng') or '') for i in L), default='')


def neis():   # 양주시에 등록된 학원·교습소(개원한 곳만). 주소만 있고 자리는 없음
    def read(b):
        J = json.loads(b); T = J.get('acaInsTiInfo')
        if not T:
            raise No('응답 ' + str(J.get('RESULT', {}).get('CODE')))
        return T[1]['row']
    L = []
    for n in range(1, 5):
        P = call('https://open.neis.go.kr/hub/acaInsTiInfo', 'NEIS_KEY', 'KEY', read, Type='json', pIndex=n, pSize=1000, ATPT_OFCDC_SC_CODE='J10', ADMST_ZONE_NM='양주시'); L += P
        if len(P) < 1000:
            break
    if '--raw' in sys.argv:
        print(len(L), sorted(L[0])); print(json.dumps([[i.get(k) for k in ('ACA_NM', 'ACA_INSTI_SC_NM', 'REG_STTUS_NM', 'REALM_SC_NM', 'LE_ORD_NM', 'LE_CRSE_NM', 'FA_RDNMA', 'FA_RDNDA')] for i in L], ensure_ascii=False))
    return L


ROAD = re.compile(r'(\S*(?:로|길))\s*(\d+(?:-\d+)?)')
way = lambda t: (lambda m: m.group(1) + ' ' + m.group(2) if m else '')(ROAD.search(re.sub(r'^경기도 양주시\s*|\S+[읍면]\s+', '', t or '')))


def stores():   # 소상공인 상가 자료 → {길 이름과 번지: [위도, 경도]}. 자리가 없는 자료(학원·돌봄센터)의 주소를 지도 자리로 바꿀 때 씀
    def read(b):
        J = json.loads(b); h = J.get('header', {})
        if h.get('resultCode') not in ('00', '03'):
            raise No('응답 ' + str(h.get('resultCode')))
        return J.get('body', {}).get('items', [])
    A = {}; LIFE.clear()
    for n in range(1, 30):
        P = call('https://apis.data.go.kr/B553077/api/open/sdsc2/storeListInDong', 'DATA_GO_KR_KEY', 'serviceKey', read, divId='signguCd', key='41630', numOfRows=1000, pageNo=n, type='json')
        for i in P:
            if i.get('lat') and i.get('lon'):
                LIFE.append(i)
                A.setdefault(way(i.get('rdnmAdr')), []).append((float(i['lat']), float(i['lon'])))
        if len(P) < 1000:
            break
    A.pop('', None); A = {k: [round(sorted(q[j] for q in v)[len(v) // 2], 6) for j in (0, 1)] for k, v in A.items()}
    if '--raw' in sys.argv:
        print('쪽', n, '주소', len(A)); print(json.dumps(A, ensure_ascii=False))
    return A


SHOPS = None; LIFE = []   # LIFE = 상가 자료 원래 줄


MART = re.compile('마트|슈퍼|수퍼|노브랜드|마켓|하나로|홈플러스|에브리데이|식자재|익스프레스|프레시|프레쉬|후레쉬|후레시|FRESH|fresh|한살림|초록마을|장보는집|마켙')
MART_ALSO = {'지에스25옥정린파밀리에점'}   # 이름은 편의점이지만 실제로 장을 보는 가게(2026-12-24 사용자: 린파밀리에 상가의 GS 프레시마켓. 상가 자료의 갈래도 슈퍼마켓)


def life_kind(i):
    m, s = i.get('indsMclsNm') or '', i.get('indsSclsNm') or ''
    n = i.get('bizesNm') or ''   # 슈퍼마켓 갈래에는 아이스크림 할인점·매점·옷 할인점도 섞여 있어 이름으로 거름
    if n in MART_ALSO:
        return 'm'
    return 'm' if re.search('슈퍼마켓|대형마트|백화점', s) and MART.search(n) and not re.search('아이스|매점|무인|신성통상|펫|유통$', n) else 'p' if s == '약국' else 'f' if s == '카페' else 'd' if re.search('병원|의원', m + s) and not re.search('동물|수의|산후', m + s) else ''


# ----- 우리 동네 가게(okjeong/shop.json, 2026-12-29 사용자. 지도는 sims/shop/block.html) {at, q: {종류: [[이름, x, z]…]}}. 치과와 약국은 clinic.json이 더 정확해서 거기서 -----
# 종류 = [글자, 상가 자료의 갈래, 이름에 있어야 할 말, 이름에 있으면 뺄 말]. '반찬/식료품' 갈래는 도매·식자재가 반쯤 섞여 있어 뺌(2026-12-29에 46곳을 읽어 봄)
SKIND = [('cafe', '카페', '', '네일|스터디'), ('bread', '빵/도넛', '', '와플|핫도그|꽈배기|꽈베기|꽈도|꽈백|호두|도로케|고로케|마카롱|푸드$|지게차|초코'), ('hair', '미용실', '', '네일|왁싱|태닝'), ('wash', '세탁소', '', '유모차|카시트|식품|슈즈'), ('cvs', '편의점', '세븐|씨유|CU|GS|지에스|이마트24|미니스톱', '마트$|슈퍼'), ('meat', '정육점', '', '도매|디앤씨|푸드|생닭|유통$'), ('eye', '안경렌즈 소매업', '', '아이마트')]
BRAND = [('세븐', '세븐'), ('씨유|CU', '씨유'), ('GS|지에스', '지에스'), ('이마트24', '이마트24'), ('파리바게', '파리'), ('뚜레', '뚜레'), ('크린토피아', '크린토피아')]


def shops():
    Q = {}
    for k, kind, yes, no in SKIND:
        out = []
        for i in sorted(LIFE, key=lambda i: (i.get('bizesNm') or '', i.get('bizesId') or '')):
            n = (i.get('bizesNm') or '').strip()
            if i.get('indsSclsNm') != kind or not n or re.search(r'업소명|\d호$|^빵/도넛$', n) or yes and not re.search(yes, n) or no and re.search(no, n):
                continue
            x, z = place(float(i['lat']), float(i['lon'])); b = next((v for r, v in BRAND if re.search(r, n)), re.sub(r'\W|양주|옥정|덕정|고읍|덕계', '', n)[:3])
            if inside(x, z) and not any(b == q[3] and math.hypot(x - q[1], z - q[2]) < 40 for q in out):   # 같은 가게가 두 이름으로 올라온 것은 하나로
                out.append([n, x, z, b])
        Q[k] = [q[:3] for q in out]
    was = json.load(open(SOUT, encoding='utf-8'))['q'] if os.path.exists(SOUT) else {}; print('동네 가게', {k: len(v) for k, v in Q.items()})
    for k, v in Q.items():
        if len(v) < max(10, len(was.get(k, [])) * .7):
            raise No(f'동네 가게가 갑자기 줄어 적지 않음({k} {len(v)}곳)')
    if TEST:
        print('SHOPQ', json.dumps(Q, ensure_ascii=False, separators=(',', ':')))
    json.dump({'at': TODAY, 'q': Q}, open(SOUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


def life(old, bld):   # 거주 점수의 생활 편의: 마트·병원·약국·카페
    addr()
    if not LIFE:
        raise No('상가 자료를 못 받음')
    out = set()
    for i in LIFE:
        k = life_kind(i); x, z = place(float(i['lat']), float(i['lon']))
        if k and inside(x, z):
            out.add((i['bizesNm'], k, x, z))
    see = collections.Counter((i.get('indsMclsNm'), i.get('indsSclsNm')) for i in LIFE if re.search('소매|의|병|약|커피|카페|비알', (i.get('indsMclsNm') or '') + (i.get('indsSclsNm') or '')))
    print('  갈래', dict(collections.Counter(r[1] for r in out)))
    if os.environ.get('GITHUB_REF_NAME', 'main') != 'main':   # 시험 가지에서는 저장하지 않으므로 받은 것을 기록에 찍음(공개 자료)
        print('LIFE', json.dumps(sorted(out), ensure_ascii=False, separators=(',', ':'))); print('KIND', see.most_common(70))
        print('SHOP', json.dumps(sorted([i.get('bizesNm'), i.get('brchNm') or '', i.get('indsSclsNm'), i.get('rdnmAdr') or '', life_kind(i), *place(float(i['lat']), float(i['lon']))] for i in LIFE if re.search('슈퍼마켓|대형마트|백화점', i.get('indsSclsNm') or '') or re.search('프레시|프레쉬|FRESH|GS수퍼|지에스리테일|더프레', (i.get('bizesNm') or '') + (i.get('brchNm') or ''))), ensure_ascii=False, separators=(',', ':')))
    return [list(r) for r in sorted(out)], TODAY


def addr():   # 상가 자료는 한 번만 받아 병원과 학원이 함께 씀. 안 받아지면 빈 표
    global SHOPS
    if SHOPS is None:
        try:
            SHOPS = stores()
        except No as e:
            print('상가 자리:', e); SHOPS = {}
    return SHOPS


ACA = {}


def academy(old, bld):
    A = addr()
    if not A:
        raise No('상가 자리를 못 받음')
    L = neis(); K = acad(L, A, bld)
    try:   # 수강료의 빠진 곳을 채우는 분기 파일: 새 파일이 올라온 날만 내려받음
        aca_fee.update()
    except Exception as e:
        ACA['fee'] = 1; print(f'수강료 파일: {type(e).__name__} {e} → 앞 자료를 그대로 둠')
    ACA['d'] = aca.build(L, K, TODAY)   # 같은 줄에서 학원 창 자료도(과목·수강료·층, okjeong/aca.json)
    return K, TODAY


def acad(L, A, bld):   # 공부(보습·종합·외국어)와 예체능만. 직업 학원·독서실 등은 뺌
    out = []
    for i in L:
        r = i.get('REALM_SC_NM') or ''; t = '교과' if re.search('입시|종합|국제', r) or '기타' in r and re.search('수학|영어|국어|논술', i['ACA_NM']) else '예체능' if re.search('예능|기예', r) or '기타' in r and re.search('바둑|공예|연극|서예|뮤지컬|연기', i['ACA_NM'] + (i.get('LE_CRSE_NM') or '')) else ''; p = A.get(way(i.get('FA_RDNMA')))
        if not t or i.get('REG_STTUS_NM') != '개원':
            continue
        x, z = place(*p) if p else (None, None)
        if p and not inside(x, z) or not p and re.search(r'\S+[읍면] ', i.get('FA_RDNMA') or ''):   # 지도 밖(자리를 모르는 읍·면 포함)
            continue
        c = (i.get('LE_CRSE_NM') or '').split('(')[0]; out.append([i['ACA_NM'], '', x, z, near(bld, x, z) if p else 0, t, None, None, c if c and c not in ('보습', '예능') else ''])
    return sorted(out, key=lambda r: r[0])


def daycare(old, bld):
    L = call('http://api.childcare.go.kr/mediate/rest/cpmsapi030/cpmsapi030/request', 'CHILDCARE_KEY', 'key', rows('item'), tries=3, wait=150, arcode='41630')   # stcode는 빈 값으로도 보내면 안 됨(ERROR-100)
    if not L:
        raise No('빈 응답')
    L = list({i.get('stcode') or i['crname']: i for i in sorted(L, key=lambda i: i.get('datastdrdt') or '')}.values())   # 같은 곳이 두 번 오면 새 줄만
    if '--raw' in sys.argv:
        print(len(L), sorted(L[0]) if L else ''); print(json.dumps([[i.get(k) for k in ('crname', 'crtypename', 'crstatusname', 'crtelno', 'craddr', 'crcapat', 'crchcnt', 'la', 'lo')] for i in L], ensure_ascii=False))
    see = lambda k: dict(collections.Counter(str(i.get(k) or '')[:12] for i in L).most_common(4))
    print(f'  받은 줄 {len(L)}', {k: see(k) for k in ('crstatusname', 'crabldt', 'crtypename')}, [(i.get('la'), i.get('lo')) for i in L[:2]])
    day = lambda v: re.sub(r'\D', '', v or '')
    L = [i for i in L if not re.search('폐지|휴지', i.get('crstatusname') or '') and not '19000101' < day(i.get('crabldt')) <= TODAY]   # 쉬거나 문 닫은 곳은 뺌
    name = lambda i: i['crname'] if i['crname'].endswith('어린이집') else i['crname'] + '어린이집'
    phone = lambda i: '' if re.match(r'01\d', re.sub(r'\D', '', i.get('crtelno') or '')) else i.get('crtelno') or ''   # 휴대폰 번호는 개인 번호일 수 있어 적지 않음(창에는 어린이집정보공개포털에서 찾으라고 나옴)
    out = keep(old, bld, [(name(i), phone(i), *sorted((i.get('la') or '', i.get('lo') or ''), key=lambda v: v.startswith('12')), i.get('crtypename') or '', num(i.get('crcapat')), num(i.get('crchcnt'))) for i in L], day_at(L, name))
    A = {re.sub(r'^공립|\s', '', name(i)): i for i in L}
    D = [dayrow(r, A[re.sub(r'^공립|\s', '', r[0])]) for r in out if r[2] is not None]
    if len(D) >= 100:
        json.dump({'at': TODAY, 'c': D}, open(DOUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(f'어린이집 창 {len(D)}곳')
    return out, TODAY


DAY_AT = {   # 자료의 좌표가 틀린 어린이집: 이름: (주소가 이렇게 시작할 때만, x, z). 주소가 바뀌면 저절로 안 씀. 동 자리는 지도의 그 동
    '시온어린이집': ('덕계로 100 1707동', -3045, 645), '선재꼬마어린이집': ('덕계로 111 1802동', -3138, 811),   # 좌표가 단지로 옮기기 전 자리(백석읍 쪽)로 남아 있음
    '공립 고운빛어린이집': ('회천중앙로 340', -2983, -302)}   # 좌표가 서울시청으로 적힘. 회천중앙로의 짝수 쪽 새 단지 가운데 입주한 곳은 회천중앙역 로제비앙 그랜드센텀뿐이라 그 단지 한가운데로(동 자리는 어림)
NOWHERE = ('37.566470', '126.977963')   # 자리를 모르는 곳에 정부 자료가 넣어 두는 좌표(서울시청)


def day_at(L, name):
    out = {}; road = lambda i: re.sub(r'^경기도? 양주시\s*', '', i.get('craddr') or '')
    for i in L:
        n, f = name(i), DAY_AT.get(name(i))
        if f and road(i).startswith(f[0]):
            out[n] = f[1:]
        elif (i.get('la'), i.get('lo')) == NOWHERE:   # 같은 주소의 가게 자리가 있으면 그것으로
            p = addr().get(way(i.get('craddr')))
            if p:
                out[n] = place(*p)
            print('  어린이집 자리가 자료에 없음:', n, road(i), '→', out.get(n))
    return out


AGES = ('00', '01', '02', '03', '04', '05', 'm2', 'm5', 'sp')   # 만 0~5세 반, 영아 섞인 반, 유아 섞인 반, 특수반


def dayrow(r, i):
    """daycare.json의 한 줄 = 어린이집 창(지도의 분홍 이름표, sch/block.html의 openD)과 순위: [이름, 갈래, 전화, 주소, 정원, 다니는 아이, x, z, 건물 높이, 문 연 날, 하는 일(일반·야간연장형…), 홈페이지,
    [아이 수: AGES 차례], [대기: 만 0~5세, 6세 넘음] 또는 null(안 적힌 곳), 보육교사, 특수교사, 일하는 사람 모두, [근속 %: 1년 안, 1~2년, 2~4년, 4~6년, 6년 넘음] 또는 null, 보육실 수, 보육실 넓이 ㎡, 놀이터 수, CCTV 수].
    자료에 없는 것: 통학차량·여는 시간·보육료. 반 수(class_cnt)는 아이보다 반이 많은 곳이 100곳 넘게 나와(등록만 해 둔 반까지 센 듯) 안 씀. 대표자 이름은 받아도 적지 않음"""
    v = lambda k: num(i.get(k)) or 0; f = lambda k: float(i[k]) if re.fullmatch(r'\d+(\.\d+)?', i.get(k) or '') else 0
    home = i.get('crhome') or ''; Y = [f(f'em_cnt_{k}y') for k in (0, 1, 2, 4, 6)]
    return [r[0], r[5], r[1], re.sub(r'\s+', ' ', re.sub(r'^경기도? 양주시\s*', '', i.get('craddr') or '')).strip(), r[6] or 0, r[7] or 0, round(r[2]), round(r[3]), round(r[4][5]) if r[4] else 0, re.sub(r'\D', '', i.get('crcnfmdt') or ''), i.get('crspec') or '',
            home if re.match(r'https?://[\w.-]+\.\w+', home) and 'cyworld' not in home else '', [v('child_cnt_' + k) for k in AGES],
            [v('ew_cnt_' + k) for k in (*AGES[:6], 'm6')] if i.get('ew_cnt_tot') else None, v('em_cnt_a2'), v('em_cnt_a3'), v('chcrtescnt'), Y if 99 < sum(Y) < 101 else None, v('nrtrroomcnt'), f('nrtrroomsize'), v('plgrdco'), v('cctvinstlcnt')]


if __name__ == '__main__':
    if '--neis' in sys.argv or '--stores' in sys.argv:
        for f in [neis] * ('--neis' in sys.argv) + [stores] * ('--stores' in sys.argv):
            try:
                f()
            except No as e:
                print(f.__name__, e)
        sys.exit()
    load = lambda p, d: json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d
    D = load(OUT, {'at': {}, 'h': [], 'k': [], 'c': [], 'd': [], 'a': [], 's': []}); D.setdefault('s', []); bld = load(BLD, []); was = json.dumps(D, ensure_ascii=False); only = [a for a in sys.argv[1:] + os.environ.get('ONLY', '').split() if len(a) == 1]; code = 0
    for k, f, name in (('h', hospital, '병원'), ('k', kinder, '유치원'), ('c', daycare, '어린이집'), ('a', academy, '학원'), ('s', life, '생활 가게')):
        if only and k not in only:
            continue
        try:
            L, at = f(D[k], bld)
            if len(L) < max(3, len(D[k]) * .7):
                raise No(f'갑자기 줄어 적지 않음({len(L)}곳)')
            if L != D[k]:
                D[k], D['at'][k] = L, at
            D.setdefault('v', {})[k] = hashlib.sha1(open(__file__, 'rb').read()).hexdigest()[:8]
            if k == 'a' and '--raw' not in sys.argv:   # 학원 이름과 자리는 kid.json과 늘 같음. 받은 날이 창에 보이므로 그대로여도 새로 적음
                json.dump(ACA['d'], open('okjeong/aca.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            print(f'{name} {len(L)}곳')
            if ACA.pop('fee', 0):
                code = MISS
        except No as e:
            print(f'{name}: {e} → 앞 자료를 그대로 둠')
            if k != 'c' or D['at'].get('c') != '20250725':   # 어린이집은 운영 인증키 승인을 기다리는 중 → 한 번 받은 뒤부터 셈
                code = MISS
    if not only or 'e' in only:
        try:   # 받은 날은 내용이 그대로여도 새로 적음(창에 '언제 확인한 자료인지' 보이므로)
            h, ok, nop = hospitals(D); code = code if ok else MISS
            json.dump({'hol': holiday(), 'h': h, 'np': nop}, open(HOUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(f'병원 창 {len(h)}곳, 그 가운데 소아과 {sum(1 for v in h.values() if v.get("ped"))}곳')
            if TEST:   # 시험 가지에서는 저장하지 않으므로 기록에 찍음(공개 자료)
                print('NOPED', json.dumps(nop, ensure_ascii=False)); print('HOSP', json.dumps(h, ensure_ascii=False, separators=(',', ':')))
        except No as e:
            print(f'병원 창: {e} → 앞 자료를 그대로 둠'); code = MISS
    if not only or 'm' in only:
        try:
            clinics(bld)
        except No as e:
            print(f'병원·약국: {e} → 앞 자료를 그대로 둠'); code = MISS
    if not only or 's' in only:
        try:
            if not LIFE:
                raise No('상가 자료를 못 받음')
            shops()
        except No as e:
            print(f'동네 가게: {e} → 앞 자료를 그대로 둠'); code = MISS
    if json.dumps(D, ensure_ascii=False) != was and '--raw' not in sys.argv:
        json.dump(D, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('적음')
    sys.exit(code)
