"""건물 층별 가게 안내와 가게 검색(okjeong/store.json), 음식점 종류별(okjeong/eat.json), 새로 허가받은 가게(okjeong/permit.json). 2026-12-31 사용자. 지도는 sims/flr·shop·today/block.html.
가게 = 소상공인시장진흥공단 상가정보(kid.stores와 같은 자료, 지금 문을 연 곳만 올라옴), 허가 = 행정안전부 지방행정 인허가정보 10가지(DATA_GO_KR_KEY).
허가 자료로 하는 일: ①가게 이름과 주소가 맞으면 허가받은 해를 적고 ②문 닫은 것으로 신고된 가게는 빼고 ③최근에 허가받은 가게를 모음 ④상가 자료에 없는 동물병원·헬스장·수영장·목욕탕을 더함.
★ 사장 이름·전화·문 닫은 수는 어디에도 안 적음. 못 받은 업종은 지난 값(permit.json의 s)을 그대로 씀 → 허가 자료가 하루 끊겨도 화면은 그대로.
store.json {at, g 갈래 묶음, k [[짧은 갈래, 묶음 번호]], b [[x, z, 반폭, 반깊이, 각도, 높이, 건물 이름, 주소, [[층, 이름, 갈래, 해]]]]} / eat.json {at, q {종류: [[이름, x, z]]}} / permit.json {at, new [[이름, 갈래, 층, x, z, 허가 날짜, 건물이나 주소]]}"""
import collections, concurrent.futures, json, math, os, re, sys, time
import aca, kid
from steady import PART, report
from kid import No, call, place, near, gap, inside, way, TODAY, TEST
OUT, EAT, PER, STATE = 'okjeong/store.json', 'okjeong/eat.json', 'okjeong/permit.json', '.github/scripts/permit_state.json'   # STATE = 업종마다 마지막으로 받은 허가 줄(하루 못 받아도 이어 쓰려고)
HERE = os.path.dirname(os.path.abspath(__file__)); GRP = '5590000'   # 양주시
# 업종 = (주소 이름, 짧은 갈래, 상가 자료에 없으면 더할지)
PERMIT = [('general_restaurants_v2', '음식점', 0), ('rest_cafes_v2', '카페', 0), ('bakeries', '빵집', 0), ('beauty_salons_v2', '미용', 0), ('laundries', '세탁', 0), ('optical_shops', '안경', 0), ('animal_hospitals', '동물병원', 1), ('fitness_centers', '헬스장', 1), ('swimming_pools', '수영장', 1), ('public_baths', '목욕탕', 1)]
GROUP = ['음식점', '카페·간식', '쇼핑', '학원·배움', '병원·약국', '생활·운동', '부동산·법률']
flat = lambda t: re.sub(r'\(.*?\)|주식회사|㈜|[^0-9A-Za-z가-힣]', '', t or '').lower()
core = lambda t: re.sub(r'(?:양주)?(?:옥정|덕정|고읍|덕계|삼숭|회천|고암|신도시|중앙|본)*(?:직영)?점$', '', flat(t)) or flat(t)
like = lambda a, b: a == b or min(len(a), len(b)) > 2 and (a in b or b in a)


def ll(X, Y):   # EPSG:5174(보정 중부원점, 베셀) → 경위도
    a = 6377397.155; f = 1 / 299.1528128; e2 = 2 * f - f * f; e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2)); ep = e2 / (1 - e2); s = math.pi / 180 / 3600; P0 = math.radians(38)
    M = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64) * P0 - (3 * e2 / 8 + 3 * e2 ** 2 / 32) * math.sin(2 * P0) + 15 * e2 ** 2 / 256 * math.sin(4 * P0)) + Y - 500000; m = M / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64)); p = m + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * m) + 21 * e1 ** 2 / 16 * math.sin(4 * m)
    C = ep * math.cos(p) ** 2; T = math.tan(p) ** 2; N = a / math.sqrt(1 - e2 * math.sin(p) ** 2); R = a * (1 - e2) / (1 - e2 * math.sin(p) ** 2) ** 1.5; D = (X - 200000) / N
    lat = p - N * math.tan(p) / R * (D * D / 2 - (5 + 3 * T + 10 * C - 4 * C * C - 9 * ep) * D ** 4 / 24); lon = math.radians(127.0028902777778) + (D - (1 + 2 * T + C) * D ** 3 / 6) / math.cos(p)
    N = a / math.sqrt(1 - e2 * math.sin(lat) ** 2); x, y, z = N * math.cos(lat) * math.cos(lon), N * math.cos(lat) * math.sin(lon), N * (1 - e2) * math.sin(lat); rx, ry, rz, k = 1.16 * s, -2.31 * s, -1.63 * s, 1 + 6.43e-6
    x, y, z = -115.80 + k * (x - rz * y + ry * z), 474.99 + k * (rz * x + y - rx * z), 674.11 + k * (-ry * x + rx * y + z); a = 6378137.0; f = 1 / 298.257223563; e2 = 2 * f - f * f; r = math.hypot(x, y); q = math.atan2(z, r * (1 - e2))
    for _ in range(5):
        N = a / math.sqrt(1 - e2 * math.sin(q) ** 2); q = math.atan2(z + e2 * N * math.sin(q), r)
    return math.degrees(q), math.degrees(math.atan2(y, x))


def permits(u):   # 한 업종의 양주시 줄 모두
    def read(b):
        B = json.loads(b)['response']; h = B.get('header', {})
        if str(h.get('resultCode')) not in ('0', '00'):
            raise No('응답 ' + str(h.get('resultCode')))
        B = B['body']; I = B['items']['item'] if B.get('items') else []; return int(B['totalCount']), [I] if isinstance(I, dict) else I
    ask = lambda p: call(f'https://apis.data.go.kr/1741000/{u}/info{"_v2" if u.endswith("_v2") else ""}', 'DATA_GO_KR_KEY', 'serviceKey', read, tries=5, rest=4, wait=60, pageNo=p, numOfRows=100, returnType='json', **{'cond[OPN_ATMY_GRP_CD::EQ]': GRP})
    n, R = ask(1)
    for p in range(2, (n + 99) // 100 + 1):
        R += ask(p)[1]
    if len(R) < n * .98 or n < 1:
        raise No(f'{n}줄 가운데 {len(R)}줄만 옴')
    return R


# 상가 자료의 갈래(대, 중, 소) → (짧은 말, 묶음 번호). 맨 처음 맞는 것. None이면 안 보임
KIND = [('유흥|무도|단란|전당|복권|마사지|안마|모텔|여관|카지노|성인|장례|화장터|오락장|게임장|유사 의료|결혼 상담', None), ('독서실|스터디', '독서실', 3), ('요가|필라테스', '필라테스', 5), ('의료기기', '의료기기', 4), ('애완|반려|펫', '반려동물', 5), ('뷔페', '뷔페', 0), ('주유소', '주유소', 5), ('철물', '철물점', 2), ('노래방', '노래방', 5), ('PC방', 'PC방', 5), ('골프', '골프', 5), ('헬스', '헬스장', 5), ('가전제품 소매|컴퓨터/소프트', '가전', 2), ('운동용품|스포츠/레크', '운동용품', 2), ('사진기|사무기기', '가게', 2), ('약국', '약국', 4), ('치과', '치과', 4), ('한의원|한방', '한의원', 4), ('동물병원|수의', '동물병원', 5), ('의원|병원', '병원', 4),
    ('카페|커피|다방|찻집', '카페', 1), ('빵|도넛|제과', '빵집', 1), ('아이스크림|빙수|떡/|떡·|주스', '간식', 1), ('치킨', '치킨', 0), ('피자', '피자', 0), ('버거', '버거', 0), ('김밥|분식|만두|떡볶이|국수', '분식', 0), ('중국집|중식|마라', '중식', 0), ('일식|초밥|횟집|돈가스|회/|참치|해산물', '일식·회', 0), ('서양|파스타|스테이크|패밀리', '양식', 0), ('베트남|동남아|쌀국수|인도|태국|기타 외국', '아시안', 0), ('돼지고기|소고기|곱창|족발|구이|찜|닭/오리', '고기', 0), ('^음식.*(주점|호프|맥주|요리 주점|선술)', '술집', 0), ('^음식.*(샌드위치|토스트)', '간식', 1), ('^음식.*구내', '구내식당', 0), ('^음식.*한식|백반|국/탕|해장국|냉면|전/부침', '한식', 0), ('^음식', '음식점', 0),
    ('편의점', '편의점', 2), ('슈퍼|마트|백화점', '마트', 2), ('정육', '정육점', 2), ('안경', '안경점', 2), ('반찬|식료품|과일|채소|수산물|곡물|건강보조|건어물', '먹거리', 2), ('의류|옷|신발|가방|한복', '옷', 2), ('화장품', '화장품', 2), ('핸드폰|휴대폰|통신', '휴대폰', 2), ('꽃', '꽃집', 2), ('문구|서점|장난감', '문구·책', 2), ('가구|침구|커튼|인테리어', '가구·인테리어', 2), ('^소매', '가게', 2),
    ('태권도|무술', '태권도', 3), ('^교육.*(유아|어린이|유치원)', '유아 교육', 3), ('^교육.*(음악|미술|무용|예술)', '예체능', 3), ('^교육', '학원', 3),
    ('미용실|이발|헤어|두발', '미용실', 5), ('네일|피부|미용|체형|왁싱', '뷰티', 5), ('세탁|빨래', '세탁소', 5), ('수영', '수영장', 5), ('목욕|사우나|찜질', '목욕탕', 5), ('당구|볼링|골프|스크린|탁구|테니스|배드민턴|스포츠|체육', '운동', 5), ('노래|PC방|오락|만화|게임|비디오', '놀이', 5), ('반려|애완|펫', '반려동물', 5), ('사진', '사진', 5), ('자동차|카센터|세차|타이어|오토바이|모터사이클', '자동차', 5), ('수리|수선|열쇠', '수리', 5), ('예식|장례|결혼|돌봄|요양|복지', '생활', 5), ('숙박|호텔|펜션', '숙박', 5), ('^수리|^예술', '생활', 5), ('부동산', '부동산', 6), ('법무|변호|세무|회계|변리|노무', '법률·세무', 6), ('', None)]   # 광고·경영 컨설팅·청소업 같은 사무실은 가게가 아니라서 뺌(한 건물에 주소만 둔 곳이 150곳인 경우도 있음)
def kind(i):
    t = '|'.join(i.get(k) or '' for k in ('indsMclsNm', 'indsSclsNm')); a = (i.get('indsLclsNm') or '') + '|' + t   # ^로 시작하는 것만 대분류까지 봄
    return next((q[1:] if q[1] else None for q in KIND if re.search(q[0], a if q[0].startswith('^') else t)), None)


def low(i):   # 층: 상가 자료의 층 칸 → 없으면 호수(301호 → 3층, B101 → 지하)
    f = (i.get('flrNo') or '').strip(); h = (i.get('hoNo') or '').strip()
    if re.search('지|[Bb]', f):
        return -int((re.search(r'\d+', f) or ['1'])[0] or 1)
    if re.fullmatch(r'-?\d+', f) and int(f):
        return int(f)
    return aca.floor(h, i.get('bldNm') or '', 0) if h and type(aca.floor(h, i.get('bldNm') or '', 0)) is int else 0


EATS = {'한식': 'kor', '고기': 'meat2', '중식': 'cn', '일식·회': 'jp', '양식': 'west', '분식': 'bun', '치킨': 'chi', '피자': 'fast', '버거': 'fast', '아시안': 'asia'}
JUNK = re.compile(r'일부|번째|우측|좌측|\d호|\d층|^현대$|^상가$|^[가-힣]{1,4}동$|^.$|외\d*필지|지번')
OPEN = lambda r: '영업' in (r.get('SALS_STTS_NM') or '') or str(r.get('SALS_STTS_CD')) == '01'
day8 = lambda t: re.sub(r'\D', '', t or '')[:8]


def digest(u, R):   # 업종 하나의 허가 줄 → 저장할 것만. y 영업 중 [[이름, 길과 번지, 허가 날짜, 층, 경도위도 자리]], x 문 닫은 곳 [[이름, 길과 번지]]
    y, x = [], []
    for r in R:
        n = re.sub(r'\s+', ' ', r.get('BPLC_NM') or '').strip(); a = r.get('ROAD_NM_ADDR') or ''; w = way(a)
        if not n or not w:
            continue
        if not OPEN(r):
            x.append([n, w]); continue
        try:
            p = list(place(*ll(float(r['CRD_INFO_X']), float(r['CRD_INFO_Y']))))
        except (KeyError, TypeError, ValueError):
            p = None
        f = aca.floor(aca.room(a.split(',', 1)[1])[0], '', 0) if ',' in a else 0; y.append([n, w, day8(r.get('LCPMT_YMD')), f if type(f) is int else f[0], p])
    keep = {(flat(n), w) for n, w, *_ in y}; return {'at': TODAY, 'y': y, 'x': [q for q in x if (flat(q[0]), q[1]) not in keep]}


fk = lambda t: re.sub('의원$', '', core(t))   # 병원은 '의원'이 붙고 안 붙고가 자료마다 다름


def full(n, b):   # '투썸플레이스양주' + '옥정점' → '투썸플레이스 양주옥정점'
    R = '양주|옥정|덕정|고읍|덕계|회천|삼숭|고암'
    if b and b not in n:
        n = n.replace(' ', '') + b.replace(' ', '') if re.search(f'({R})[A-Za-z가-힣]{{0,2}}$', n) else n + ' ' + b
    m = re.match(rf'^(\S{{2,}}?)((?:{R})+[0-9A-Za-z가-힣]{{0,7}}점)$', n); return m[1] + ' ' + m[2] if m else n


NEWK = lambda n, t: '편의점' if re.search(r'GS\)?25|지에스25|씨유|\bCU\b|세븐일레븐|이마트24', n) else 'PC방' if re.search(r'PC|피씨|피시방', n) else t

MOVE = {('365시티약국', '화합로 1361'): '화합로 1363'}   # 등록 주소는 옆집인데 실제로는 이 건물에 있는 가게(2027-01-01 사용자 사진: 아트시티 1층)


def main():
    code = 0; S = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}; bld = json.load(open(kid.BLD)); A = kid.stores()
    L = [i for i in kid.LIFE if (i.get('bizesNm') or '').strip() and not re.search('업소명', i['bizesNm'])]; print('상가', len(L), '주소', len(A), flush=True)
    if len(L) < 3000:
        raise No(f'상가 자료가 {len(L)}줄뿐')
    now = {(core(i['bizesNm']), way(i.get('rdnmAdr'))) for i in L}   # 문 닫은 줄은 지금 상가 자료와 겹치는 것만 남김
    def get(q):
        try:
            return q[0], digest(q[0], permits(q[0]))
        except No as e:
            print(f'허가 {q[0]}: {e} → 앞 자료를 그대로'); return q[0], None
    late = []
    with concurrent.futures.ThreadPoolExecutor(2) as X:
        for u, v in X.map(get, PERMIT):
            if v:
                v['x'] = sorted(q for q in v['x'] if (core(q[0]), q[1]) in now)
            if v and len(v['y']) >= len(S.get(u, {}).get('y', [])) * .7:
                S[u] = v; print('허가', u, '영업', len(v['y']), '층을 아는 곳', sum(1 for q in v['y'] if q[3]), flush=True)
            else:
                code = PART; late.append(u)   # 열 업종 가운데 일부만 빠진 것은 '하루 내내 못 받음'으로 세지 않음(메일이 헛가지 않게, 2026-12-31)
    report(late)   # 같은 업종만 7일 내내 빠지면 그때 알림(steady.py)
    ON, OFF = collections.defaultdict(list), collections.defaultdict(list)
    for u, *_ in PERMIT:
        for q in S.get(u, {}).get('y', []):
            ON[q[1]].append([core(q[0]), q, u])
        for n, w in S.get(u, {}).get('x', []):
            OFF[w].append(core(n))
    SP = {q[0]: q[1:] for q in json.load(open(aca.SPOT, encoding='utf-8'))}; G, used, drop, bn = {}, set(), 0, {}
    # 학원·병원 창이 이미 아는 것: 주소의 건물 상자와 이름, 가게의 층
    AC = json.load(open('okjeong/aca.json', encoding='utf-8')); HB = {q[4]: q for q in AC['p'] if q[2]}; FL = {}
    for r in AC['a']:
        FL[fk(r[0]), AC['p'][r[1]][4]] = r[10] if isinstance(r[10], int) else r[10][0]
    for n, a in [(r[0], r[6]) for r in json.load(open('okjeong/clinic.json', encoding='utf-8'))['c']] + [(n, h['addr']) for n, h in json.load(open('okjeong/hosp.json', encoding='utf-8'))['h'].items()]:
        if ',' in a:
            f = aca.floor(*aca.room(a.split(',', 1)[1]), 0); FL.setdefault((fk(n), way(a)), f if isinstance(f, int) else f[0])
    def spot(w, x, z):   # 주소와 자리 → (묶음 열쇠, 건물 상자)
        if w in SP:
            return w, SP[w][0]
        b = HB[w][2] if w in HB else near(bld, x, z, 20); return (tuple(b[:2]), b) if b else (w, [x, z, 9, 9, 0, 9, 0, .7])
    def put(w, x, z, f, n, k, y, name=''):
        w = MOVE.get((n.split(' ')[0], w), w)
        if not inside(x, z):
            return
        key, b = spot(w, x, z); g = G.setdefault(key, {'b': b, 'n': collections.Counter(), 'w': collections.Counter(), 'L': []}); g['w'][w] += 1
        name = SP[w][2] if w in SP and SP[w][2] else HB[w][3] if w in HB and HB[w][3] else name
        if f > b[5] / 3 + 2 and b[5] > 9:   # 건물보다 높은 층은 잘못 적힌 것
            f = 0
        name = re.sub(r'^(옥정|덕정|고암|덕계|회정|고읍|만송|삼숭|광사|율정)동\s*(?=\S{3})', '', name)
        name = {'스퀘어양주점': 'LF스퀘어 양주점'}.get(name, name)
        if name and not JUNK.search(name):
            g['n'][name] += 1
        for e in g['L']:   # 같은 가게가 두 번 올라온 것은 하나로(층을 아는 쪽)
            if like(core(e[1]), core(n)) and (e[0] == f or not e[0] or not f) and e[2][1] == k[1]:
                e[0] = e[0] or f; e[3] = e[3] or y; return
        g['L'].append([f, n, k, y])
    desk = collections.Counter((way(i.get('rdnmAdr')), low(i)) for i in L if low(i) and i.get('indsLclsNm') in ('과학·기술', '시설관리·임대') and not kind(i))
    for i in sorted(L, key=lambda i: (i['bizesNm'], i.get('bizesId') or '')):
        k = kind(i)
        if not k or '**' in i['bizesNm'] or re.search('유흥|단란|룸싸롱', i['bizesNm']) or low(i) and desk[way(i.get('rdnmAdr')), low(i)] > 9 and k[1] in (2, 5):   # 뒤 = 주소만 두는 함께 쓰는 사무실이 있는 층의 판매·수리업
            continue
        n = re.sub(r'\s+', ' ', i['bizesNm']).strip(); w = way(i.get('rdnmAdr')); c = core(n); hit = next((q for q in ON[w] if like(q[0], c)), None)
        if not hit and c in OFF[w]:   # 같은 자리에서 같은 이름으로 문 닫았다고 신고된 곳
            drop += 1; continue
        if hit:
            used.add((hit[2], hit[1][0], w))
        put(w, *place(float(i['lat']), float(i['lon'])), low(i) or FL.get((fk(n), w), 0) or (hit[1][3] if hit else 0), full(n, (i.get('brchNm') or '').strip()), k, int(hit[1][2][:4]) if hit and hit[1][2] else 0, re.sub(r'\s+', ' ', i.get('bldNm') or '').strip())
    for u, t, add in PERMIT:   # 상가 자료에 없는 동물병원·헬스장·수영장·목욕탕
        for n, w, d, f, p in S.get(u, {}).get('y', []) if add else []:
            at = place(*A[w]) if w in A else p
            if (u, n, w) not in used and at:
                put(w, *at, f, n, (t, 5), int(d[:4] or 0))
    K, B = [], []
    for g in G.values():
        for e in g['L']:
            if list(e[2]) not in K:
                K.append(list(e[2]))
            e[2] = K.index(list(e[2]))
        w = g['w'].most_common(1)[0][0]; name = g['n'].most_common(1)[0][0] if g['n'] else ''; b = g['b']; B.append([*(round(v, 1) for v in b[:4]), round(b[4], 3), round(b[5]), name, w, sorted(g['L'], key=lambda e: (-(e[0] or -99), e[1]))])
    B.sort(key=lambda b: (b[0], b[1])); n = sum(len(b[8]) for b in B); fl = sum(1 for b in B for e in b[8] if e[0]); yr = sum(1 for b in B for e in b[8] if e[3])
    print(f'건물 {len(B)}곳, 가게 {n}곳, 층을 아는 곳 {fl}({fl * 100 // max(1, n)}%), 해를 아는 곳 {yr}, 문 닫아 뺀 곳 {drop}, 갈래', collections.Counter(K[e[2]][0] for b in B for e in b[8]).most_common(60), flush=True)
    was = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {'b': []}
    if n < sum(len(b[8]) for b in was['b']) * .7:
        raise No(f'가게가 갑자기 줄어 적지 않음({n}곳)')
    Q = {k: [] for k in dict.fromkeys(EATS.values())}
    for b in B:
        for e in b[8]:
            k = EATS.get(K[e[2]][0])
            if k:
                Q[k].append([e[1], round(b[0]), round(b[1])])
    # 새로 허가받은 가게: 최근 31일. 다섯 곳이 안 되면 60일
    N = lambda m: sorted(([n, NEWK(n, t), f, *(place(*A[w]) if w in A else p), d, w] for u, t, _ in PERMIT for n, w, d, f, p in S.get(u, {}).get('y', []) if d and '**' not in n and kid.datetime.timedelta(0) <= kid.datetime.date.fromisoformat(f'{TODAY[:4]}-{TODAY[4:6]}-{TODAY[6:]}') - kid.datetime.date.fromisoformat(f'{d[:4]}-{d[4:6]}-{d[6:]}') <= kid.datetime.timedelta(m) and (w in A or p)), key=lambda r: (r[5], r[0]), reverse=True)
    names = {b[7]: b[6] for b in B if b[6]}; new, word = N(31), '최근 한 달'
    if sum(inside(r[3], r[4]) for r in new) < 5:
        new, word = N(62), '최근 두 달'
    new = [[*r[:6], names.get(r[6]) or r[6]] for r in new if inside(r[3], r[4])]; mon = collections.Counter(q[2][:6] for v in S.values() for q in v['y'] if q[2][:4] == TODAY[:4]); print('새 허가', word, len(new), '달마다', sorted(mon.items()))
    w = lambda f, v: json.dump(v, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    w(OUT, {'at': TODAY, 'g': GROUP, 'k': K, 'b': B}); w(EAT, {'at': TODAY, 'q': Q}); w(PER, {'at': TODAY, 'word': word, 'new': new}); w(STATE, S); print('음식점', {k: len(v) for k, v in Q.items()})
    if TEST or '--dump' in sys.argv:
        import base64, gzip
        for f in (OUT, EAT, PER, STATE):
            t = base64.b64encode(gzip.compress(open(f, 'rb').read())).decode()
            for i in range(0, len(t), 30000):
                print('@@', os.path.basename(f), i // 30000, t[i:i + 30000], flush=True)
    return code


if __name__ == '__main__':
    try:
        sys.exit(main())
    except No as e:
        print('가게:', e, '→ 앞 자료를 그대로 둠'); sys.exit(kid.MISS)
