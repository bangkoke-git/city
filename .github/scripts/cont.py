#!/usr/bin/env python3
"""아파트가 업체와 맺은 계약 받아 오기(하루 두 번, GitHub Actions) → okjeong/cont.json
자료: 국토교통부 공동주택관리정보시스템(K-apt) 공개 자료. 수의계약 15057758(계약 전체, 입찰로 고른 업체의 계약도 많이 들어 있음), 입찰결과 15059177. 인증키는 GitHub Secrets의 DATA_GO_KR_KEY 에만 있음.
- names {이름: {"t": 받은 날, "c": [[갈래, 계약 이름, 업체, 시작, 끝, 금액(원), 입찰이면 1], …], "w": {입찰 번호: 뽑힌 업체}}}. 날짜는 20261231 꼴, 아직 안 끝난 계약만. 금액은 업체가 신고된 그대로라 한 달 치만 적힌 것도 있음 → 화면(fee/block.html)이 실제 관리비와 견주어 맞을 때만 '한 집에 한 달'을 보임
- ★ 대표자 이름·전화·주소는 받아도 읽지도 적지도 찍지도 않음. 업체 이름이 사람 이름 같으면 비움
- 정부 서버가 열 곳쯤 답한 뒤 10분쯤 오류 04만 줌(2026-12-31에 재 봄) → 끊기면 1분씩 쉬며 같은 곳을 다시 물음. 한 차례에 다 못 받으니 오래된 곳부터, 받은 지 6일이 안 된 곳은 건너뜀
- 입찰결과는 연도(regDate=2026)를 꼭 물어야 하고, 뽑힌 업체 이름은 입찰 번호로 따로 물음
- 한 단지라도 받다가 실패하면 그 단지는 지난 값을 그대로 둠.
기록(로그)은 누구나 볼 수 있으니 주소·인증키를 절대 찍지 말 것.
"""
import datetime, json, os, re, sys, time

from fee import ApiError, HERE, NOW, call, items, num, reachable
from steady import MISS, report

OUT, FRESH, YEARS = 'okjeong/cont.json', 6, 5
CONT, BID = 'ApHusPrvCntrNoticeInfoOfferServiceV3', 'ApHusBidResultNoticeInfoOfferServiceV3'
END = time.time() + (int(os.environ.get('CONT_MIN') or 24)) * 60
TODAY = f'{NOW:%Y%m%d}'
# 갈래: 계약 이름(빈칸 뺌)이나 분류 번호로. 위에서부터 먼저 맞는 것. 화면의 이름표는 fee/block.html의 CAT
CAT = [
    ('x', r'소송|변호사|법무|위임|하자', ''),   # 넣지 않음
    ('ins', r'보험', '020516'), ('ev', r'전기(자동)?차|충전', ''), ('rent', r'정수기|복사기|복합기|복합프린터|프린트|프린터|사무기기|렌탈|RENTAL|공기청정기', ''), ('food', r'종량|음식물', ''), ('safe', r'기계설비|정밀안전|안전점검|장기수선계획|장.충', '020311'),
    ('comm', r'커뮤니티.*운영|주민공동시설|주민운동|헬스.*운영|골프.*운영', '020314'),
    ('mng', r'위[.,·ㆍ/\s]*수탁|주택관리업자|^(?!.*주차).*위탁관리', ''), ('ad', r'광고|중계기|게시판|미디어보드|타운보드|엘리베이터TV|푸드트럭|장터|임대차계약서\(|부동산임대', ''),
    ('rec', r'재활용|폐식용유|헌옷|의류수거', '020414'), ('tree', r'수목|조경|예초|전정|제초|방제|재선충|나무', ''), ('tank', r'저수조|물탱크', '020310'),
    ('fire', r'소방|화재감지|연기감지|열감지', ''), ('net', r'인터넷|홈네트워크|유선방송|월패드|회선|방송|통신', '020307'), ('elec', r'전기설비|전기안전|전기직무', '020308'),
    ('acc', r'전산|XPERP|세무|회계|소프트웨어|프로그램', '020315'),
    ('fix', r'교체|수리|보수공사|긴급|설치공사|부품', '0202'), ('dis', r'소독|방역', '020313'), ('lift', r'승강기|엘리베이터', '020306'),
    ('etcc', r'드레인|배수|외벽|유리|카페트|정화조|하수', ''), ('clean', r'청소|미화', '020305'), ('guard', r'경비', '020304'),
]


def cat(title, code):
    t = re.sub(r'\s', '', title)
    for k, r, c in CAT:
        if re.search(r, t, re.I) or c and code.startswith(c):
            return k
    return 'etc'


def day(v):
    s = re.sub(r'\D', '', str(v or ''))[:8]
    return int(s) if len(s) == 8 else 0


def firm(v):
    """업체 이름. '주식회사'와 (주)는 빼고, 사람 이름 같으면 비움"""
    s = re.sub(r'\s+', ' ', re.sub(r'주식회사|\(\s*주\s*\)|㈜|^주\)', ' ', str(v or ''))).strip(' ,')
    return '' if re.fullmatch(r'[김이박최정강조윤장임권황송홍][가-힣]{2}', s) else s[:24]


def pages(svc, **q):
    out, n = [], 1
    while True:
        b = call(svc, 'getHsmpCdSearchV3', tries=3, numOfRows=100, pageNo=n, **q)
        r = items(b); out += r
        if not r or len(out) >= num(b.get('totalCount')):
            return out
        n += 1


def winner(no):
    for x in items(call(BID, 'getBidEntrpsInfoSearchV3', tries=3, numOfRows=100, pageNo=1, bidNum=no)):
        if x.get('bidSuccessfulYn') == 'Y':
            return firm(x.get('companyName'))
    return ''


def pack(P, B, won, look):
    """계약 줄들. won = {입찰 번호: 업체}(지난번에 물어본 것), look = 새로 물어보는 함수"""
    code = lambda x: ''.join(str(x.get(f'codeClassifyType{i}') or '') for i in (1, 2, 3))
    name = lambda v: re.sub(r'\s+', ' ', str(v or '')).strip()[:40]
    L, W = {}, {}
    for x in sorted(P, key=lambda x: (str(x.get('regDate') or ''), str(x.get('pcNum') or ''))):   # 같은 계약을 고쳐 올린 것은 나중 것만
        s, e, k = day(x.get('pcStDate')), day(x.get('pcEdDate')), cat(name(x.get('pcTitle')), code(x))
        if k != 'x' and e >= int(TODAY) and s:
            L[k, name(x.get('pcTitle')), firm(x.get('companyName')), s, e] = [int(num(x.get('pcAmount'))), 0]
    for x in {str(x.get('bidNum')): x for x in B}.values():
        a, s, e, k = int(num(x.get('amount'))), day(x.get('contractPeriodSdate')), day(x.get('contractPeriodEdate')), cat(name(x.get('bidTitle')), code(x))
        if k == 'x' or not a or not s or e < int(TODAY):
            continue
        twin = [q for q in L if q[0] == k and (L[q][0] == a or q[3] == s and q[4] == e)]
        if twin:   # 같은 계약이 양쪽에 있음
            for q in twin: L[q][1] = 1
            continue
        no = str(x.get('bidNum'))
        W[no] = won[no] if no in won else look(no)
        L[k, name(x.get('bidTitle')), W[no], s, e] = [a, 1]
    return [[*q, *v] for q, v in sorted(L.items(), key=lambda q: (q[0][0], -q[0][3], q[0][1]))], W


def one(code, old):
    P = pages(CONT, kaptCode=code)
    B = [x for y in range(NOW.year - YEARS + 1, NOW.year + 1) for x in pages(BID, kaptCode=code, regDate=str(y))]
    c, w = pack(P, B, (old or {}).get('w', {}), winner)
    return {'t': f'{NOW:%Y-%m-%d}', 'c': c, 'w': w}


def main():
    want = json.load(open(os.path.join(HERE, 'fee_map.json'), encoding='utf-8'))
    try:
        cur = {k: v for k, v in json.load(open(OUT, encoding='utf-8'))['names'].items() if k in want}
    except Exception:
        cur = {}
    age = lambda k: (NOW.date() - datetime.date.fromisoformat(cur[k]['t'])).days if k in cur else 999
    todo = sorted((k for k in want if age(k) >= FRESH), key=lambda k: -age(k))
    if not todo:
        print('모두 6일 안에 받음'); return 0
    if not reachable():
        print('정부 서버에 연결 안 됨 → 이번에는 건너뜀'); return MISS
    got, code2 = {}, {}
    for k in todo:
        c = want[k][0]
        while c not in code2 and time.time() < END:
            try:
                code2[c] = one(c, cur.get(k))
            except ApiError as e:
                print(k, e, '→ 1분 쉼', flush=True); time.sleep(min(60, max(0, END - time.time())))
        if c not in code2:
            break
        got[k] = code2[c]
        print(k, len(got[k]['c']), '건', flush=True)
        time.sleep(1)
    cur.update(got)
    left = [k for k in todo if k not in got]
    print('받음', len(got), '남음(다음 차례에)', len(left))
    report([k for k in left if age(k) > 14], [k for k in left if age(k) <= 14])   # 2주 넘게 못 받은 곳만 빠진 곳으로 셈
    if got:
        with open(OUT, 'w', encoding='utf-8') as f:
            f.write('{"names":{\n' + ',\n'.join(json.dumps(k, ensure_ascii=False) + ':' + json.dumps(cur[k], ensure_ascii=False, separators=(',', ':')) for k in sorted(cur)) + '\n}}\n')
    return 0 if got else MISS


if __name__ == '__main__':
    sys.exit(main())
