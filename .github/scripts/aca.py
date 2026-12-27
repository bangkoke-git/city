"""학원 창(sims/aca/block.html)의 자료 okjeong/aca.json. kid.py가 나이스에서 학원을 받을 때 함께 만듦(인증키를 따로 쓰지 않음).
학원 이름은 kid.json의 a와 똑같고 자리도 같음. 단지 상가(aca_spot.json)만 다름: 도로명주소가 단지 전체라 단지 한가운데(아파트 동)를 가리키던 것을 상가 건물 자리로 바꿈.
kid.json은 건물 상자(보러 가는 자리)만 함께 바꾸고 거리 셈에 쓰는 x, z는 그대로 둠(거주 점수가 안 바뀌게).
aca.json = {at: 받은 날,
  p 자리: [[x, z, 건물(kid.json과 같은 여덟 숫자, 없으면 0), 건물 이름, 주소, 상가 자리가 어림이면 1]],
  b 본사에서 확인한 이름: [[학원 이름을 찾는 글, 과목, 대상, 근거, 주소, 확인한 날]](aca_brand.json 그대로),
  a 학원: [[이름, 자리 번호, 과목, 과목을 어디서 알았는지, 대상, 층·호, [[과정, 원]], 정원, 연 해, 대표 전화, 층(지하 -1, 모르면 0), 수강료를 나이스가 아니라 분기 파일에서 채웠으면 1]],
  fa 분기 파일의 기준 날짜(aca_fee.py, 나이스에 금액이 없는 학원만 채움)}
과목 = m 수학 e 영어·외국어 k 국어·논술 x 과학·사회 u 음악 a 미술 d 무용·댄스 o 그 밖. 여러 과목이면 붙여 씀, 모르면 ''(추측하지 않음).
어디서 = n 이름 r 등록한 과정과 교습비 h 본사(b의 번호를 뒤에 붙임, 예 h0). 대상 = 유초중고 가운데 자료에 적힌 것만."""
import collections, json, os, re

import aca_fee

HERE = os.path.dirname(os.path.abspath(__file__)); BRAND = os.path.join(HERE, 'aca_brand.json')
SPOT = os.path.join(HERE, 'aca_spot.json')   # 단지 상가 자리: [주소, 상가 건물 여덟 숫자, 어림이면 1, 건물 이름(등록 주소에 없을 때), 근거]. 새 단지 상가는 한 줄 더하기
STUDY = [('m', r'수학|매쓰|매스|math|(?<!독)수리(?!에|부|점)|연산|플레이팩토|영수'),
         ('e', r'영어|잉글리[쉬시]|잉글루|잉글리시|english|영수|IGSE|링키|셀레나|알파벳|파닉스|phonics|reading|grammar|회화|EIE|키즈엔리딩|토셀|외국어|(?<!국)어학원|일본어|(?<!초)중국어'),
         ('k', r'한글|초중국어|(?<![외중])국어|(?<!수리)(?<!수리 )논술|국영수|독서(?!실)|문해|글쓰기|리터러시|독서토론|정독'), ('x', r'과학|물리|화학|역사|한국사|사회탐구|사탐|과탐')]
ART = [('u', r'음악|피아노|드럼|기타(?!\()|바이올린|보컬|첼로|플[룻루]|우쿨|칼림바|piano|뮤직|music|성악|국악'), ('a', r'미술|드로잉|화실|디자인|아트(?!음악|센터)'),
       ('d', r'무용|발레|댄스|댄싱'), ('o', r'공예|서예|연기|연극|뮤지컬|바둑|주산|도예|캘리|(?<!레)코딩|로봇')]
LV = [('유', r'유아|유치|유초|\b[5-7]세|[5-7]세'), ('초', r'초등|초중|유초|(?<!기)초[1-6]|초저|초고'), ('중', r'중등|중고|초중|중학|(?<![주집])중[1-3]'), ('고', r'고등|고교|중고|초중고|(?<!최)고[1-3]|수능|N수|재수')]
s = lambda r, k: '' if str(r.get(k) or '').strip().lower() == 'null' else re.sub(r'\s+', ' ', str(r.get(k) or '')).strip()


def fees(t):   # '과정:금액, 과정:금액'. 과정 이름에 쉼표가 들어 있기도 함. 0원과 재료비는 뺌
    out = []
    for n, w in re.findall(r'\s*(.+?)\s*:\s*(\d+)\s*(?:,|$)', t):
        r = [re.sub(r'\s+', ' ', n).strip(), int(w)]
        if r[1] >= 1000 and not re.search('재료비|교재비', r[0]) and r not in out:
            out.append(r)
    return out


def subject(r, B, W):   # W = 과정과 교습비
    n, z = s(r, 'ACA_NM'), s(r, 'REALM_SC_NM'); T = ART if re.search('예능|기예', z) else STUDY if re.search('입시|국제', z) else STUDY + ART
    F = ' '.join(q[0] for q in W); got, how = '', []
    for h, t in (('n', n), ('r', re.sub('보습·논술', '', ' '.join((F, s(r, 'LE_CRSE_LIST_NM'), s(r, 'LE_CRSE_NM'), s(r, 'LE_ORD_NM')))))):   # '보습·논술'은 보습 학원이면 다 붙는 등록 이름이라 국어로 보지 않음
        L = [k for k, p in T if k not in got and re.search(p, t, re.I)]
        if T is not ART and '독해' in t and not {'k', 'e'} & set(got + ''.join(L)):   # 영어 학원의 '독해'는 영어
            L.append('k')
        if L:
            got += ''.join(L); how.append(h)
        if h == 'r' and T is not ART:   # '국영수과사 종합', '초등(국,수,사,과)'처럼 줄여 적은 과목
            for q in re.findall(r'(?<![가-힣])(?:초등?|중등?|고등?|초중고?|종합)*((?:[국영수사과역]\s*[,·/]?\s*){3,}|(?:[국영수사과역]\s*[,·/]\s*)+[국영수사과역](?![가-힣]))', t.replace('단과', ' ')):
                got += ''.join({v for c, v in zip('국영수사과역', 'kemxxx') if c in q} - set(got)); how = how if 'r' in how else how + ['r']
    lv = level(n + ' ' + re.sub(r'\(유아/초·중·고\)', '', F + ' ' + s(r, 'LE_CRSE_LIST_NM')))
    for i, b in enumerate(B):
        if re.search(b[0], n):
            if not got:
                got, how = b[1], [f'h{i}']
            lv = lv or b[2]; break
    return ''.join(k for k in 'mekxuado' if k in got), ''.join(how), lv


level = lambda t: ''.join(k for k, p in LV if re.search(p, t))


BLD = r'(?:프라자|플라자|타워|빌딩|스퀘어|시티|투|CENTER656|아파트|오피스텔|노블랜드|메트로포레|레이크스카이|레이크파크|타운|[Ⅰ-Ⅹ]|\d(?!\d))'


def room(t):   # ', 스카이타워 702호(스카이타워) (옥정동)' → ('702호', '스카이타워'). 아파트 집 주소(동·호)는 건물 이름만
    t = re.sub(r'\s*\((?:[^()]*[동읍면리])\)\s*$', '', re.sub(r'\s+', ' ', t)).strip(' ,'); P = re.findall(r'\(([^()]*)\)', t); u = re.sub(r'\([^()]*\)?', ' ', t); u = re.sub(r'\s*,\s*', ', ', re.sub(r'\s+', ' ', u)).strip(' ,')
    name = next((re.sub(r'^[^,]*[동읍면리],\s*', '', p).strip() for p in P if re.search('[가-힣A-Za-z]', p) and not re.fullmatch(r'.*[동읍면리]', p)), '')
    m = re.match(rf'(.*?{BLD}),?\s*(?=(?:제|지하|상가|단지|근린|[A-Z]|나동|\d+동)?\s*\d)', u)   # 층·호 앞에 적힌 건물 이름
    if m and not re.search(r'상가|근린|단지내|^\d', m[1]):
        name = name or m[1].strip(); u = u[m.end():].strip(' ,')
    elif name and u.startswith(name):
        u = u[len(name):].strip(' ,')
    if re.match(r'\d+동 \d+호', u) and not re.search('상가|근린', u + name):
        u = ''
    return re.sub(r'제(?=\d)', '', u), name


def floor(u, name, H):   # 층(지하 -1, 모르면 0, 두 층 넘게 쓰면 [3, 5]). '상가동 1203호'나 '양주자이프라자 2301호'처럼 앞자리가 동인 네 자리 호수는 둘째 자리가 층
    t = re.sub(r'\d+(?:단지|동)', ' ', u)
    if re.search(r'지하|지\d층|(?:^|[\s,])[Bb비]\s*\d', t):
        return -1
    F = [int(v) for v in re.findall(r'(\d+)\s*층', t)]
    if not F:
        N = [int(v) // 100 for v in re.findall(r'(?<![\d-])\d{3,4}(?!\d)', t)]
        F = [n % 10 if n > 9 and (re.search('상가|근린|아파트', u + name) or n > (H / 3 + 2 if H else 9)) else n for n in N]
    F = sorted(set(F)); return F if len(F) > 1 else F[0] if F else 0


def tel(t):   # 대표 전화만. 휴대폰 번호(개인)는 넣지 않음
    d = re.sub(r'\D', '', t); return '' if not 8 <= len(d) <= 12 or re.match(r'01[016789]', d) else re.sub(r'^(02|0\d\d\d(?=\d{8}$)|0\d\d)?(\d{3,4})(\d{4})$', lambda m: '-'.join(q for q in m.groups() if q), d)


home = lambda t: re.search(r'\d+동 \d+호', t) and not re.search('상가|근린', t)   # 아파트 집(동·호)에 등록한 교습소는 상가로 옮기지 않음


def build(R, K, at):   # R = 나이스 줄, K = kid.json의 a(지도 안의 교과·예체능 학원)
    B = json.load(open(BRAND, encoding='utf-8')); by = {}
    for r in R:
        if s(r, 'REG_STTUS_NM') == '개원':
            by.setdefault(r['ACA_NM'], r)
    X = aca_fee.load()
    P, at_, A, nm = [], {}, [], collections.defaultdict(collections.Counter); SP = {q[0]: q[1:] for q in json.load(open(SPOT, encoding='utf-8'))}
    for k in K:
        r = by.get(k[0])
        if not r:
            continue
        addr = re.sub(r'^경기도 양주시\s*', '', s(r, 'FA_RDNMA')); x, z, box, sp = k[2], k[3], k[4], SP.get(addr)
        if sp and not home(s(r, 'FA_RDNDA')):
            box = k[4] = sp[0]; x, z = map(round, box[:2])
        else:
            sp = None
        key = (x, z) if x is not None else addr
        if key not in at_:
            at_[key] = len(P); P.append([x, z, box, sp[2] if sp else '', addr] + [1] * bool(sp and sp[1]))
        i = at_[key]; u, b = room(s(r, 'FA_RDNDA')); u = u[len(sp[2]):].strip() if sp and sp[2] and u.startswith(sp[2]) else u; f = floor(u, b, 0 if sp else k[4][5] if k[4] else 0); nm[i][b] += bool(b); W = fees(s(r, 'PSNBY_THCC_CNTNT')); V = [] if W else aca_fee.find(X, k[0]); g, how, lv = subject(r, B, W or V)
        A.append([k[0], i, g, how, lv, u, W or V, int(r.get('TOFOR_SMTOT') or 0), int(s(r, 'ESTBL_YMD')[:4] or 0), tel(s(r, 'FA_TELNO')), f] + [1] * bool(V))
    for i, c in nm.items():
        P[i][3] = next((n for n, v in c.most_common(1) if v), P[i][3])
    return {'at': at, 'fa': X.get('at', ''), 'p': P, 'b': B, 'a': sorted(A, key=lambda r: r[0])}
