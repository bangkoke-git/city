"""모든 병원·의원 창의 전문의 수·검사 장비·주차·점심시간과 비급여 진료비(okjeong/hira.json, 2026-12-31 사용자). 지도는 sims/clin/block.html과 sch/block.html.
자료 = 건강보험심사평가원 병원정보서비스·의료기관별상세정보서비스·비급여진료비정보조회서비스(DATA_GO_KR_KEY). 신고하지 않은 칸은 안 적음(화면에서도 빠짐).
서버가 자주 끊으므로 한 병원은 WEEK일에 한 번만, 하루에 나눠서(오래된 것부터 많아야 DAY곳) 물음. 못 받은 병원은 지난 값을 그대로. 새 병원은 clinic.json에 들어오면 저절로.
{at, h: {이름: {sat 받은 날, sp [[과, 수]], lun, rcv, park, eq, bed}}, np: {이름: {at 받은 날, i: [[묶음, 항목, 가장 낮은 값, 가장 높은 값]]}}}. 비급여 값은 그대로 보여 주기만 함(싸다·비싸다 말을 넣지 않음)"""
import concurrent.futures, json, os, re, sys, time, xml.etree.ElementTree as ET
import kid
from kid import No, call, hread, HIRA, TODAY, TEST
OUT = 'okjeong/hira.json'; WEEK = 6; DAY = 60
NP = HIRA + 'nonPaymentDamtInfoService/getNonPaymentItemHospDtlList'
days = lambda d: (kid.datetime.date.fromisoformat(f'{TODAY[:4]}-{TODAY[4:6]}-{TODAY[6:]}') - kid.datetime.date.fromisoformat(f'{d[:4]}-{d[4:6]}-{d[6:]}')).days if d else 999
flat = lambda t: re.sub(r'\s+', '', t or '')

PART = [int(v) for v in os.environ.get('PART', '0/1').split('/')]   # 처음 한꺼번에 받을 때 여러 컴퓨터가 나눠 받음(한꺼번에 셋까지)


def ask1(op, **q):   # 절반 넘게 끊는 서버라 오래 기다리지 않고 짧게 여러 번(2026-12-31에 잼: kid.py의 hget 방식으로는 40분에 다 못 받음)
    if len(kid.DOWN) > 6:
        raise No('심평원 서버가 안 받아 줌')
    try:
        L = call(HIRA + op, 'DATA_GO_KR_KEY', 'serviceKey', hread, tries=12, wait=12, rest=.6, numOfRows='100', pageNo='1', **q)
    except No as e:
        kid.DOWN.append(str(e)); raise
    kid.DOWN.clear(); return L


hget = kid.hget = ask1


def listing():   # 양주시의 병원 모두 {이름: (번호, 갈래)}. 같은 이름이 둘이면 뺌
    i = [q for q in hget('hospInfoServicev2/getHospBasisList', yadmNm='양주예쓰병원') if q.get('addr', '').startswith('경기도 양주시')]; R = []
    if not i:   # 서버가 '0건'이라고 잘못 답한 날(2027-01-02). 고장이 아니라 못 받음
        raise No('빈 목록')
    i = i[0]
    for p in range(1, 9):
        L = call(HIRA + 'hospInfoServicev2/getHospBasisList', 'DATA_GO_KR_KEY', 'serviceKey', hread, tries=14, wait=15, rest=.8, numOfRows='100', pageNo=str(p), sgguCd=i['sgguCd']); R += L
        if len(L) < 100:
            break
    N = {}
    for q in R:
        N.setdefault(flat(q.get('yadmNm')), []).append((q['ykiho'], q.get('clCdNm', '')))
    print('심평원 양주 병원', len(R)); return {k: v[0] for k, v in N.items() if len(v) == 1}


def money(y):   # 비급여: 같은 항목이 여러 줄이면 가장 낮은 값과 높은 값
    R, G = [], {}
    for p in range(1, 9):
        L = call(NP, 'DATA_GO_KR_KEY', 'serviceKey', hread, tries=14, wait=15, rest=.8, numOfRows='300', pageNo=str(p), ykiho=y); R += L
        if len(L) < 300:
            break
    for i in R:
        v = int(float(i.get('curAmt') or 0)); t = [re.sub(r'\s+', ' ', q).strip() for q in (i.get('npayKorNm') or '').split('/')]
        if v > 0 and t[0]:
            G.setdefault((t[0], re.sub(r'\s+-\s*', ' · ', ' '.join(t[1:])) or t[0]), []).append(v)
    return [[a, b, min(v), max(v)] for (a, b), v in G.items()]


def keep(o, v):   # 서버가 '0건'이라고 잘못 답하는 때가 있어, 있던 칸이 사라지면 한 번은 지난 값을 두고(chk) 다음에도 없을 때만 지움
    return {**o, **v, 'chk': 1} if set(o) - set(v) - {'chk'} and not o.get('chk') else v


def main():
    F = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {'at': '', 'h': {}, 'np': {}}; H, M, was = F['h'], F['np'], json.dumps(F, ensure_ascii=False); hosp = json.load(open('okjeong/hosp.json', encoding='utf-8'))['h']
    C = [r[0] for r in json.load(open('okjeong/clinic.json', encoding='utf-8'))['c'] if set(r[1]) - {'p'}]; mine = sorted({n for n in C if n not in hosp and n + '의원' not in hosp}); ID = listing(); no = [n for n in mine if flat(n) not in ID]; print('창이 있는 병원', len(mine), '심평원에서 못 찾은 곳', len(no), no[:40]); bad = 0
    kid.ykiho = lambda n: ID[flat(n)][0]
    ask = sorted((n for n in mine if flat(n) in ID and days(H.get(n, {}).get('sat')) >= WEEK), key=lambda n: (H.get(n, {}).get('sat', ''), n))[:400 if '--all' in sys.argv or not H else DAY][PART[0]::PART[1]]
    T0, late = time.monotonic(), 0   # 서버가 느린 날은 22분까지만 묻고 받은 만큼 저장. 나머지는 다음 날(오래된 것부터)
    def one(n):
        if time.monotonic() - T0 > 1320:
            return n, 0
        try:
            v = kid.hira(n); print(f'  {n} 받음 {int(time.monotonic() - T0)}초', flush=True); return n, v
        except No as e:
            print(f'  {n}: {e}', flush=True); return n, None
    with concurrent.futures.ThreadPoolExecutor(3 if PART[1] < 2 else 1) as X:
        for n, v in X.map(one, ask):
            if v:
                H[n] = keep(H.get(n, {}), v)
            elif v == 0:
                late += 1
            else:
                bad += 1
    names = {flat(n): n for n in [*C, *hosp, *(kid.HOSP.values())]}; big = {k: v for k, v in ID.items() if not re.search('의원$|약국|보건', v[1])}; print('병원급', {k: v[1] for k, v in big.items()})
    for k, (y, cl) in list(big.items())[PART[0]::PART[1]]:
        n = next((l for l, r in kid.HOSP.items() if flat(r) == k), names.get(k))
        if not n or days(M.get(n, {}).get('at')) < WEEK or time.monotonic() - T0 > 1680:
            continue
        try:
            L = money(y)
            if L or n not in M:
                M[n] = {'at': TODAY, 'i': L}
            print('비급여', n, len(L), flush=True)
        except No as e:
            print(f'  비급여 {n}: {e}', flush=True); bad += 1
    for D in (H, M):   # 지도에서 사라진 병원은 뺌
        for n in [n for n in D if n not in C and n not in hosp]:
            del D[n]
    n = {k: sum(1 for v in H.values() if v.get(k)) for k in ('sp', 'eq', 'park', 'lun', 'rcv', 'bed')}; print('모두', len(H), n, '이번에 물은 곳', len(ask), '못 받은 곳', bad, '시간이 없어 미룬 곳', late)
    if TEST:
        print('HIRAX', json.dumps(F, ensure_ascii=False, separators=(',', ':')))
    if json.dumps(F, ensure_ascii=False) != was:
        F['at'] = TODAY; json.dump(F, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return kid.MISS if ask and bad > len(ask) * .5 else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except No as e:
        print('심평원:', e, '→ 앞 자료를 그대로 둠'); sys.exit(kid.MISS)
